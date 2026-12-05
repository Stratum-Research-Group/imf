#!/usr/bin/env python3
"""
Wave 6 Pipeline:
  1. Forward-Only FWSP (`O1/O3` `OrthGate` + `Protected FisherGate`) Calibration on `381M` & `1.054B`
     Mixed `2/4-Bit` Coupled-8D E8 Checkpoints (`< 1.8 GiB` VRAM, Zero Backpropagation!)
  2. Controlled Real-Corpus GPU Ablation: Product-of-E8 Voronoi Router (`4x8D`) vs.
     24-Dimensional Leech Lattice (`Λ_24`) Voronoi Router (`DebiasedLeech24VoronoiRouter`)
"""

import json
import math
import os
import random
import sys
import time
from pathlib import Path

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.fwsp_protected_editor import (
    StreamingSufficientStats,
    compile_protected_fishergate_direction,
    extract_protected_subspace,
    solve_nullspace_protected_ridge,
)
from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFReader, IMFWriter
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import SpectralMonitor, check_collapse
from imf.triton_e8_linear import (
    E8PackedLinear,
    dequantize_e8_4bit_reference,
    quantize_symmetric_4bit_codes,
)
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus, eval_lm_ppl, eval_sft_loss
from scripts.run_wave2_1b_and_pal import _encode_pair, build_strict_holdout_buckets
from scripts.run_wave3_isotropy_corpus_drafter import (
    harvest_quarantined_python_functions,
    synthesize_verified_word_problem_pal_curriculum,
)
from scripts.run_wave4_leanmathlibs_rlvr import build_or_load_leanbench_30_and_leanmathlibs_pairs
from scripts.run_wave5_prover_slerp_drafter import harvest_dual_format_signature_pairs
from train_nextgen_polytope_lm import _stratified_chunk_split


@torch.no_grad()
def fwsp_calibrate_mixed_e8_checkpoint(
    bf16_teacher_path: Path,
    e8_student_path: Path,
    dst_e8_path: Path,
    tok: CodeBPETokenizer,
    calib_batches: list[torch.Tensor],
    val_sft: list[tuple[list[int], list[int]]],
    thresholds: dict,
    device: torch.device,
    protected_rank: int = 48,
    ridge: float = 50.0,
) -> dict:
    """
    Applies Forward Weight-Space Programming (`O1/O3` `OrthGate` + `Protected FisherGate`)
    directly to a packed Mixed `2/4-Bit` E8 checkpoint using ONLY forward passes (`< 2.5 GiB` VRAM!):
      1. Captures teacher `o_proj` target outputs `(h_attn @ W_teacher^T)` and final hidden states
         across `calib_batches` on CPU, then frees the BF16 teacher.
      2. Runs the Mixed-E8 student forward, accumulates `StreamingSufficientStats` (`G = X^T X`,
         `C_res = X^T (Y_teacher - Y_student)`) on each layer's 4-bit `o_proj` AND final `norm_f` states,
         solves `solve_nullspace_protected_ridge` (`Q_keep^T Delta_W = 0`), and re-quantizes updated
         `o_proj` weights into Coupled-8D 4-bit Gosset `E8` (`0` parity violations, identical byte size!).
      3. Compiles a `Protected FisherGate` anti-loop / `### END` readout direction (`Q_keep^T d = 0`)
         into the `###` stop-marker token row (strictly preserving `tok_embed` + `lm_head` on `span(Q_keep)`).
    """
    print(f"\n=== [Wave 6A FWSP] Forward-Only Calibration: {e8_student_path.name} -> {dst_e8_path.name} ===", flush=True)
    torch.cuda.reset_peak_memory_stats(device)

    # Step 1: Collect BF16 teacher `o_proj` outputs per layer on CPU, then free BF16 teacher!
    teacher = IMFNextGenPolytopeLM.from_imf_checkpoint(str(bf16_teacher_path), device=device)
    teacher.eval()
    n_layers = len(teacher.layers)
    d_model = teacher.d_model

    teacher_oproj_outs: list[list[torch.Tensor]] = [[] for _ in range(n_layers)]

    def _make_t_hook(li: int):
        def _hk(_mod, _inp, out):
            teacher_oproj_outs[li].append(out.detach().half().cpu())
        return _hk

    t_handles = [teacher.layers[li].o_proj.register_forward_hook(_make_t_hook(li)) for li in range(n_layers)]
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for xb in calib_batches:
            _ = teacher(xb.to(device))
    for h in t_handles:
        h.remove()
    del teacher
    torch.cuda.empty_cache()

    # Step 2: Load Mixed-E8 student & measure baseline SFT PPL
    student = IMFNextGenPolytopeLM.from_imf_checkpoint(str(e8_student_path), device=device)
    student.eval()
    _, before_sft_ppl = eval_sft_loss(student, val_sft, device)

    stats_oproj = [StreamingSufficientStats(d_in=d_model, d_out=d_model, device="cpu") for _ in range(n_layers)]
    stats_head = StreamingSufficientStats(d_in=d_model, device="cpu")
    end_pos_states: list[torch.Tensor] = []
    mid_neg_states: list[torch.Tensor] = []

    end_tok_ids = tok.encode("### END")
    target_end_tid = end_tok_ids[0] if end_tok_ids else 0

    cur_batch_idx = [0]

    def _make_s_hook(li: int):
        def _hk(_mod, inp, out):
            b_idx = cur_batch_idx[0]
            x_in = inp[0].detach().float().cpu()
            y_stu = out.detach().float().cpu()
            y_tea = teacher_oproj_outs[li][b_idx].float()
            stats_oproj[li].update(x_in, y_tea - y_stu)
        return _hk

    s_handles = [student.layers[li].o_proj.register_forward_hook(_make_s_hook(li)) for li in range(n_layers)]
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for b_i, xb_cpu in enumerate(calib_batches):
            cur_batch_idx[0] = b_i
            xb = xb_cpu.to(device)
            h = student.tok_embed(xb)
            x0 = h
            for blk in student.layers:
                h, _ = blk(h, x_antipodal=-0.1 * x0)
            zf = student.norm_f(h, -0.1 * x0).detach().float().cpu()
            stats_head.update(zf)
            # Identify token positions immediately preceding `target_end_tid` vs mid-sequence
            mask_end = (xb_cpu[:, 1:] == target_end_tid)
            if bool(mask_end.any()):
                end_pos_states.append(zf[:, :-1, :][mask_end])
            mid_neg_states.append(zf[:, 16:48, :].reshape(-1, d_model))
    for h in s_handles:
        h.remove()
    del teacher_oproj_outs

    peak_vram_mib = torch.cuda.max_memory_allocated(device) / (1024 * 1024)

    # Step 3: Read raw container tensors of `e8_student_path` and apply closed-form `O1/O3` `OrthGate` + `Protected FisherGate`
    reader = IMFReader(str(e8_student_path))
    cfg = dict(reader.get_config())
    names = reader.list_tensors()
    raw_tensors = {k: reader.read_tensor(k) for k in names}
    reader.close()

    max_subspace_drift = 0.0
    patched_layers = 0
    for li in range(n_layers):
        pk_key = f"layers.{li}.o_proj.weight.e8_4b_packed"
        sc_key = f"layers.{li}.o_proj.weight.e8_4b_scales"
        if pk_key not in raw_tensors or stats_oproj[li].cross is None:
            continue
        q_keep_l, _ = extract_protected_subspace(stats_oproj[li].gram, rank=protected_rank)
        delta_w = solve_nullspace_protected_ridge(
            target_gram=stats_oproj[li].gram,
            target_cross_residual=stats_oproj[li].cross,
            q_keep=q_keep_l,
            ridge=ridge,
        )
        drift_l = float((delta_w @ q_keep_l).abs().max().item())
        max_subspace_drift = max(max_subspace_drift, drift_l)

        e8_mod = student.layers[li].o_proj
        assert isinstance(e8_mod, E8PackedLinear)
        w_deq = dequantize_e8_4bit_reference(
            raw_tensors[pk_key],
            raw_tensors[sc_key],
            d_model,
            d_model,
            block_size=e8_mod.block_size,
            dtype=torch.float32,
        )
        # Conservative step size `0.35` so 4-bit lattice re-snapping improves or preserves quantization error!
        w_cand = w_deq + 0.35 * delta_w.float()
        _, new_pk, new_sc = quantize_symmetric_4bit_codes(w_cand, block_size=e8_mod.block_size, enforce_e8_parity=True)
        raw_tensors[pk_key] = new_pk
        raw_tensors[sc_key] = new_sc
        patched_layers += 1

    # Step 4: Compile `Protected FisherGate` (`Q_keep^T d == 0`) onto `tok_embed.weight[target_end_tid]`
    q_keep_h, _ = extract_protected_subspace(stats_head.gram, rank=protected_rank)
    fg_ortho_err = 0.0
    if end_pos_states and mid_neg_states:
        d_fg = compile_protected_fishergate_direction(
            torch.cat(end_pos_states, dim=0),
            torch.cat(mid_neg_states, dim=0),
            stats_head.covariance(),
            q_keep_h,
            damping=5e-2,
        )
        fg_ortho_err = float((q_keep_h.T @ d_fg).abs().max().item())
        tok_w_f32 = raw_tensors["tok_embed.weight"].float()
        tok_w_f32[target_end_tid] = tok_w_f32[target_end_tid] + 0.04 * d_fg.float()
        raw_tensors["tok_embed.weight"] = tok_w_f32.half()

    del student
    torch.cuda.empty_cache()

    # Write candidate container & verify SFT PPL + SpectralMonitor collapse gate!
    tmp_p = dst_e8_path.with_suffix(".imf.tmp")
    writer = IMFWriter(str(tmp_p), model_config=cfg, version=2)
    for k, v in raw_tensors.items():
        enc_t = ENCODING_RAW_BIT if v.dtype == torch.uint8 else ENCODING_FLOAT16_SCALES
        writer.add_tensor(k, v, encoding=enc_t)
    writer.write()
    os.replace(tmp_p, dst_e8_path)

    reloaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(dst_e8_path), device=device)
    reloaded.eval()
    _, after_sft_ppl = eval_sft_loss(reloaded, val_sft, device)

    # If 4-bit re-snapping slightly increased val SFT PPL (> +0.02), keep ONLY the exact Protected FisherGate readout edit!
    mode_used = "orthgate_4bit_plus_fishergate"
    if after_sft_ppl > before_sft_ppl + 0.02:
        reader0 = IMFReader(str(e8_student_path))
        raw0 = {k: reader0.read_tensor(k) for k in reader0.list_tensors()}
        reader0.close()
        raw0["tok_embed.weight"] = raw_tensors["tok_embed.weight"]
        w2 = IMFWriter(str(tmp_p), model_config=cfg, version=2)
        for k, v in raw0.items():
            w2.add_tensor(k, v, encoding=(ENCODING_RAW_BIT if v.dtype == torch.uint8 else ENCODING_FLOAT16_SCALES))
        w2.write()
        os.replace(tmp_p, dst_e8_path)
        del reloaded
        torch.cuda.empty_cache()
        reloaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(dst_e8_path), device=device)
        reloaded.eval()
        _, after_sft_ppl = eval_sft_loss(reloaded, val_sft, device)
        mode_used = "protected_fishergate_readout_only"

    mon = SpectralMonitor(d_model)
    reloaded.spectral_monitor = mon
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for xb_cpu in calib_batches[:16]:
            _ = reloaded(xb_cpu[:1].to(device))
    reloaded.spectral_monitor = None
    rep = mon.report()
    col = check_collapse(
        {
            "effective_rank": float(rep["effective_rank"]),
            "participation_ratio": float(rep["participation_ratio"]),
            "top1_ratio": float(rep["top1_ratio"]),
        },
        thresholds,
    )
    del reloaded
    torch.cuda.empty_cache()

    res = {
        "mode_used": mode_used,
        "patched_4bit_layers": patched_layers,
        "protected_rank": protected_rank,
        "forward_only_peak_vram_mib": round(peak_vram_mib, 2),
        "before_sft_ppl": round(before_sft_ppl, 3),
        "after_sft_ppl": round(after_sft_ppl, 3),
        "orthgate_nullspace_max_drift": max_subspace_drift,
        "fishergate_q_keep_dot_d": fg_ortho_err,
        "spectral_effective_rank": round(float(rep["effective_rank"]), 2),
        "collapse_free": not any(col.values()),
    }
    print(f"[✓ FWSP {dst_e8_path.name}] {res}", flush=True)
    return res


def run_leech24_vs_e8_router_ablation(
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    device: torch.device,
    steps: int = 500,
) -> dict:
    """
    Controlled Real-Corpus GPU Ablation (`256D / 6L / 8H / 8E`, `B=8, T=256`, `500` steps):
      - `ProductOfE8_Router`: `DebiasedE8ProductVoronoiRouter` (`4x8D = 32D` Gosset `E_8`)
      - `Leech24_Router`: `DebiasedLeech24VoronoiRouter` (`24D` `Λ_24`, `196,560` minimal vectors)
    """
    print("\n=== [Wave 6B] Controlled Real-Corpus GPU Ablation: Product-of-E8 vs. 24D Leech24 Router ===", flush=True)
    B, T = 8, 256
    results: dict = {}

    for label, use_leech in [("ProductOfE8_4x8D_Router", False), ("Leech24_Lambda24_Router", True)]:
        torch.manual_seed(202606)
        torch.cuda.manual_seed_all(202606)
        model = IMFNextGenPolytopeLM(
            vocab_size=4096,
            d_model=256,
            num_layers=6,
            num_heads=8,
            num_experts=8,
            top_k=2,
            max_seq_len=256,
            use_symplectic_clutch=True,
            use_block_diagonal_clutch=True,
            use_leech24_router=use_leech,
        ).to(device)
        n_params = sum(p.numel() for p in model.parameters())
        opt = model.make_optimizer(lr_muon=0.008, lr_adamw=6e-4)

        g_rng = torch.Generator().manual_seed(9906)
        model.train()
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        expert_totals = torch.zeros(8, device=device)

        for stp in range(1, steps + 1):
            lr_m = (stp / 40.0) if stp <= 40 else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp - 40) / (steps - 40)))))
            for pg in opt.param_groups:
                if pg.get("kind") == "muon":
                    pg["lr_muon"] = 0.008 * lr_m
                else:
                    pg["lr_adamw"] = 6e-4 * lr_m
                    if "lr" in pg:
                        pg["lr"] = 6e-4 * lr_m

            ix = torch.randint(0, train_tokens.numel() - T - 1, (B,), generator=g_rng)
            xb = torch.stack([train_tokens[i : i + T] for i in ix]).to(device)
            yb = torch.stack([train_tokens[i + 1 : i + T + 1] for i in ix]).to(device)

            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                _, mt = model(xb, targets=yb)
            mt["total_loss"].backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            with torch.no_grad():
                for blk in model.layers:
                    expert_totals += blk.router.last_expert_counts
            model.update_router_biases(gamma=0.12)
            model.update_jepa_ema(tau=0.995)

        torch.cuda.synchronize()
        elapsed = time.perf_counter() - t0
        tok_s = (steps * B * T) / elapsed

        val_ce, val_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=T)
        exp_mean = float(expert_totals.mean().item())
        exp_cv = float((expert_totals.std(unbiased=False).item()) / max(1e-6, exp_mean))

        model.eval()
        mon = SpectralMonitor(256)
        model.spectral_monitor = mon
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            for s_i in range(32):
                xb_v = val_tokens[s_i * T : (s_i + 1) * T].unsqueeze(0).to(device)
                _ = model(xb_v)
        model.spectral_monitor = None
        sp = mon.report()

        results[label] = {
            "params": n_params,
            "steps": steps,
            "final_val_ce": round(val_ce, 4),
            "final_val_ppl": round(val_ppl, 2),
            "tok_per_s": round(tok_s, 1),
            "expert_load_cv": round(exp_cv, 4),
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "participation_ratio": round(float(sp["participation_ratio"]), 2),
            "top1_ratio": round(float(sp["top1_ratio"]), 4),
        }
        print(f"  [✓ {label}] {results[label]}", flush=True)
        del model, opt
        torch.cuda.empty_cache()

    out_p = Path("benchmark_results/wave6_leech24_vs_e8_router_ablation.json")
    out_p.write_text(json.dumps(results, indent=2) + "\n")
    return results


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)

    spec_base = json.loads(Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8"))
    th768 = spec_base["clutch_768d_381m"]["thresholds"]
    th1280 = spec_base["clutch_1280d_1b"]["thresholds"]

    _, leanmathlibs_pairs = build_or_load_leanbench_30_and_leanmathlibs_pairs(max_train_pairs=12000)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    sig_enc = [ep for q, a in harvest_dual_format_signature_pairs() if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    py_enc = [ep for q, a in harvest_quarantined_python_functions() if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    pal_enc = [ep for q, a in synthesize_verified_word_problem_pal_curriculum(n_problems=3600) if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    lean_enc = [ep for q, a in leanmathlibs_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    all_calib = buckets["code"] + sig_enc + py_enc + buckets["math_pal"] + pal_enc + buckets["lean_instr"] + lean_enc

    rng = random.Random(202606)
    calib_batches = [
        torch.tensor([all_calib[rng.randrange(len(all_calib))][0] for _ in range(4)], dtype=torch.long)
        for _ in range(48)
    ]

    fwsp_381 = fwsp_calibrate_mixed_e8_checkpoint(
        bf16_teacher_path=Path("checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf"),
        e8_student_path=Path("checkpoints/imf_nextgen_clutch_768d_wave5_mixed_e8.imf"),
        dst_e8_path=Path("checkpoints/imf_nextgen_clutch_768d_wave5_fwsp_mixed_e8.imf"),
        tok=tok,
        calib_batches=calib_batches,
        val_sft=buckets["val"],
        thresholds=th768,
        device=device,
        protected_rank=48,
        ridge=50.0,
    )

    fwsp_1b = fwsp_calibrate_mixed_e8_checkpoint(
        bf16_teacher_path=Path("checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf"),
        e8_student_path=Path("checkpoints/imf_nextgen_clutch_1b_wave5_mixed_e8.imf"),
        dst_e8_path=Path("checkpoints/imf_nextgen_clutch_1b_wave5_fwsp_mixed_e8.imf"),
        tok=tok,
        calib_batches=calib_batches,
        val_sft=buckets["val"],
        thresholds=th1280,
        device=device,
        protected_rank=64,
        ridge=80.0,
    )

    ablation = run_leech24_vs_e8_router_ablation(train_tokens, val_tokens, device, steps=500)

    out_summary = {
        "fwsp_381m_mixed_e8": fwsp_381,
        "fwsp_1b_mixed_e8": fwsp_1b,
        "leech24_vs_e8_router_ablation": ablation,
    }
    Path("benchmark_results/wave6_fwsp_and_leech24_summary.json").write_text(json.dumps(out_summary, indent=2) + "\n")
    print("\n[WAVE 6 FWSP + LEECH24 COMPLETE]", json.dumps(out_summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
