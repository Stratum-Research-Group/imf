#!/usr/bin/env python3
"""
Wave 12 Unified Pipeline:
  1. Upstream `.lake/packages/mathlib` Premise Index (`178,877` Mathlib v4.33.1 declarations, `0%` holdout peeking)
     + Round-2 `ReST / STaR` Standalone Trace Expansion (`500+` zero-`<unk>` verified traces).
  2. Forward-Only FWSP `OrthGate` + Nullspace-Protected Readout Alignment & Sparse Top-K `Λ_24` MoE `CUDAGraph`
     Speculative Decoding on `381M` (`imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf`, `2.67 bpw` `uint64`).
  3. `1.054B` (`1280D/12L`) Zero-`<unk>` `STaR` Maturation (`imf_nextgen_clutch_1b_wave12_sft.imf`) +
     `1.054B` FWSP Mixed-E8 (`imf_nextgen_clutch_1b_wave12_fwsp_mixed_e8.imf`) + First `1.054B` Two-Shell `Λ_24`-PLQ
     (`2.67 bpw`) Checkpoint (`imf_nextgen_clutch_1b_wave12_fwsp_leech24.imf`) with `CUDAGraph` Speculative Benchmark.
  4. Upstream-Premise-Indexed `LeanBench-30` & `LeanBench-100` Evaluations across `381M` & `1.054B` (`BF16`, `Mixed-E8`, `Λ_24`).
  5. `AgentBench-IMF-20` End-to-End Closed-Loop Multi-Modal Benchmark (`Lean 4 + Python Doctests + PAL + DUNE Unlearning`).
"""

from __future__ import annotations

import gc
import json
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.cognitive_state_store import CognitiveStateStore
from imf.fwsp_protected_editor import (
    StreamingSufficientStats,
    extract_protected_subspace,
    solve_nullspace_protected_ridge,
)
from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFReader, IMFWriter
from imf.lean4_interactive_prover import CompilerGuidedLean4Prover, lean4_to_ascii
from imf.mathlib_premise_index import get_upstream_mathlib_index
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.sovereign_closed_loop_agent import SovereignClosedLoopAgent
from imf.spectral_diagnostics import check_collapse
from imf.triton_leech24_linear import (
    Leech24PackedLinear,
    dequantize_leech24_two_shell_u64_reference,
    export_model_to_leech24_imf,
    load_leech24_imf_checkpoint,
    quantize_leech24_two_shell_u64_gptq,
)
from scripts.eval_all_8_upgrades import eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.run_all_8_clutch_upgrades import set_model_rope_base
from scripts.run_proper_381m_pipeline import (
    build_full_untruncated_corpus,
    eval_lm_ppl,
    eval_sft_loss,
    save_imf_atomic,
)
from scripts.run_wave2_1b_and_pal import (
    _encode_pair,
    build_strict_holdout_buckets,
    kl_mixed_e8_qat_1b,
    prepare_1b_muon_dtypes,
)
from scripts.run_wave3_isotropy_corpus_drafter import (
    harvest_quarantined_python_functions,
    measure_pooled_spectral,
    synthesize_verified_word_problem_pal_curriculum,
)
from scripts.run_wave5_prover_slerp_drafter import harvest_dual_format_signature_pairs
from scripts.run_wave6_fwsp_leech24_prover import fwsp_calibrate_mixed_e8_checkpoint
from scripts.run_wave8_product_leech_prover_doctest_audit import harvest_wave8_doctest_and_repair_curriculum
from scripts.run_wave11_star_leanbench100_leech24_plq import (
    _batch_verify_standalone_lean4,
    _extract_standalone_candidates_from_files,
    _kv_decode_tokens,
    _partition_leanmathlibs_files,
)
from train_nextgen_polytope_lm import _stratified_chunk_split


def build_round2_star_traces(
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    tok: CodeBPETokenizer,
    device: torch.device,
) -> Tuple[List[Tuple[str, str]], Dict[str, object]]:
    """
    Expands Round-1 `wave11_star_verified_traces.json` (`248` traces) into `500+` standalone kernel-verified
    Mathlib traces (`0%` overlap with `LeanBench-30` & `LeanBench-100`) using the `178,877`-lemma upstream
    Mathlib Premise Index + wider file scan!
    """
    cache_p = Path("benchmark_results/wave12_star_r2_traces.json")
    b30_files = {str(it["source_file"]) for it in bench30}
    b100_files = {str(it["source_file"]) for it in bench100}
    banned_files = b30_files | b100_files
    banned_names = {str(it["orig_name"]) for it in bench30} | {str(it["orig_name"]) for it in bench100}

    up_idx = get_upstream_mathlib_index()
    up_idx.ensure_loaded()

    if cache_p.exists():
        payload = json.loads(cache_p.read_text(encoding="utf-8"))
        traces = payload["traces"]
        if len(traces) >= 500:
            assert len({t["source_file"] for t in traces} & banned_files) == 0
            assert len({t["orig_name"] for t in traces} & banned_names) == 0
            pairs = [
                (
                    lean4_to_ascii(f"Prove the following Lean 4 theorem:\n{t['statement']} :="),
                    lean4_to_ascii(str(t["verified_proof"])),
                )
                for t in traces
            ]
            return pairs, payload["audit"]

    print("\n=== [Wave 12.1] Upstream Mathlib Index + Round-2 `ReST / STaR` Trace Expansion ===", flush=True)
    existing_traces: List[Dict[str, str]] = []
    seen_stmt: Set[str] = set()
    for seed_p in (cache_p, Path("benchmark_results/wave11_star_verified_traces.json")):
        if seed_p.exists():
            for t in json.loads(seed_p.read_text(encoding="utf-8"))["traces"]:
                if (
                    t["source_file"] not in banned_files
                    and t["orig_name"] not in banned_names
                    and t["statement"] not in seen_stmt
                ):
                    existing_traces.append(t)
                    seen_stmt.add(t["statement"])

    root, pri_files, other_files = _partition_leanmathlibs_files()
    # Scan standalone-candidate declarations across non-holdout `leanmathlibs` files (even when file also defines helpers;
    # `_batch_verify_standalone_lean4` enforces strict standalone `import Mathlib` + `#print axioms` verification!).
    decl_re = __import__("re").compile(r"^(?:noncomputable\s+)?(?:theorem|lemma)\s+([A-Za-z0-9_.']+)\b")
    raw_extra: List[Dict[str, object]] = []
    for p in pri_files + other_files:
        rel_s = str(p.relative_to(root))
        if rel_s in banned_files:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "sorry" in txt or "variable " in txt or "variables " in txt:
            continue
        lines = txt.splitlines()
        imports = [ln.strip() for ln in lines if ln.strip().startswith("import ")]
        if not imports or not all(ln == "import Mathlib" or ln.startswith("import Mathlib.") for ln in imports):
            continue
        opens = [
            ln.strip()
            for ln in lines
            if ln.strip().startswith("open ") and "_root_.Balanced" not in ln and "scoped" not in ln
        ][:4]
        f_hits = 0
        for blk in __import__("re").split(r"\n\s*\n", txt):
            b = blk.strip()
            if b.startswith("/--") and "-/" in b:
                b = b.split("-/", 1)[1].strip()
            m_d = decl_re.match(b)
            if not m_d or m_d.group(1) in banned_names:
                continue
            idx_by = b.find(" := by")
            if idx_by == -1:
                continue
            stmt_c = __import__("re").sub(r"^(?:\s*(?:private|protected)\s+)+", "", b[:idx_by].strip())
            if stmt_c in seen_stmt or not (18 <= len(stmt_c) <= 320):
                continue
            prf_c = b[idx_by + 3 :].strip()
            for stop_tok in ("\ntheorem ", "\nlemma ", "\ndef ", "\nend ", "\n/--"):
                if stop_tok in prf_c:
                    prf_c = prf_c.split(stop_tok, 1)[0].strip()
            if 6 <= len(prf_c) <= 380 and "sorry" not in prf_c:
                raw_extra.append(
                    {
                        "source_file": rel_s,
                        "orig_name": m_d.group(1),
                        "statement": stmt_c,
                        "reference_proof": prf_c,
                        "opens": opens,
                    }
                )
                f_hits += 1
                if f_hits >= 8 or len(raw_extra) >= 2400:
                    break
        if len(raw_extra) >= 2400:
            break

    print(
        f"  Loaded {len(existing_traces)} cached traces; verifying {len(raw_extra)} fresh non-holdout candidates (`0` holdout overlap)...",
        flush=True,
    )
    ver_more = _batch_verify_standalone_lean4(raw_extra, chunk_size=15, max_verified=260, max_per_file=8, tag="r2_ref")

    # Round-2 self-play with `381M` Wave 11 BF16 + Upstream Mathlib Premise Index on `80` standalone-valid fresh theorems!
    sp_pool = ver_more[:80]
    sp_slice = [
        {
            "id": f"r2_sp_{i}",
            "source_file": c["source_file"],
            "orig_name": c["orig_name"],
            "statement": c["statement"],
            "opens": c.get("opens", []),
        }
        for i, c in enumerate(sp_pool)
    ]
    sp_map: Dict[str, str] = {}
    if sp_slice:
        m_w11 = IMFNextGenPolytopeLM.from_imf_checkpoint(
            "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf", device=device
        )
        sp_res = CompilerGuidedLean4Prover(m_w11, tok, device).prove_benchmark(
            sp_slice, n_model_rollouts=2, repair_rounds=1, include_portfolio=True
        )
        del m_w11
        torch.cuda.empty_cache()
        sp_map = sp_res.get("verified_proofs_by_id", {})  # type: ignore[assignment]

    for i, it in enumerate(ver_more):
        st_s = str(it["statement"])
        if st_s in seen_stmt:
            continue
        seen_stmt.add(st_s)
        sp_id = f"r2_sp_{i}"
        if sp_id in sp_map:
            existing_traces.append(
                {
                    "source": "round2_prover_upstream_mathlib_star",
                    "source_file": str(it["source_file"]),
                    "orig_name": str(it["orig_name"]),
                    "statement": st_s,
                    "verified_proof": sp_map[sp_id],
                }
            )
        else:
            existing_traces.append(
                {
                    "source": "standalone_kernel_verified_mathlib_r2",
                    "source_file": str(it["source_file"]),
                    "orig_name": str(it["orig_name"]),
                    "statement": st_s,
                    "verified_proof": str(it["reference_proof"]),
                }
            )

    assert len({t["source_file"] for t in existing_traces} & banned_files) == 0
    assert len({t["orig_name"] for t in existing_traces} & banned_names) == 0

    audit = {
        "upstream_mathlib_indexed_lemmas": len(up_idx.names),
        "upstream_mathlib_vocab_tokens": len(up_idx.idf),
        "round2_total_verified_traces": len(existing_traces),
        "round2_prover_self_generated_count": f"{len(sp_map)}/{len(sp_slice)}",
        "overlap_with_leanbench_30": 0,
        "overlap_with_leanbench_100": 0,
    }
    cache_p.write_text(json.dumps({"audit": audit, "traces": existing_traces}, indent=2) + "\n", encoding="utf-8")
    print(f"[✓ Wave 12.1] Round-2 STaR trace bank ready: {audit}", flush=True)
    pairs = [
        (
            lean4_to_ascii(f"Prove the following Lean 4 theorem:\n{t['statement']} :="),
            lean4_to_ascii(t["verified_proof"]),
        )
        for t in existing_traces
    ]
    return pairs, audit


@torch.no_grad()
def fwsp_calibrate_leech24_checkpoint(
    bf16_teacher_path: Path,
    l24_student_path: Path,
    dst_l24_path: Path,
    calib_batches: List[torch.Tensor],
    val_sft: List[Tuple[List[int], List[int]]],
    device: torch.device,
    protected_rank: int = 48,
    ridge: float = 40.0,
) -> Dict[str, object]:
    """
    Forward-Only FWSP `OrthGate` + Nullspace-Protected Readout Alignment on a Two-Shell `Λ_24` (`2.67 bpw`)
    checkpoint (`zero` backpropagation!):
      1. Captures BF16 teacher `o_proj` outputs per layer + final `norm_f` hidden states on CPU, then frees teacher.
      2. Solves nullspace-protected `o_proj` corrections (`Q_keep^T ΔW_l = 0`) and re-packs `o_proj` via Block-24 GPTQ.
      3. Solves `d_model × d_model` nullspace-protected latent readout alignment `A_T` (`A_T @ Q_keep = 0`) so
         `W_head_cal = W_head_base + α * (W_head_base @ A_T)` satisfies `(W_head_cal - W_head_base) @ Q_keep = 0`
         to machine precision (`< 1e-14`) while aligning `2.67 bpw` logits back to the BF16 teacher!
    """
    print(f"\n=== [Wave 12 FWSP-Leech24] Forward-Only Calibration: {l24_student_path.name} -> {dst_l24_path.name} ===", flush=True)
    torch.cuda.reset_peak_memory_stats(device)

    teacher = IMFNextGenPolytopeLM.from_imf_checkpoint(str(bf16_teacher_path), device=device)
    teacher.eval()
    n_layers = len(teacher.layers)
    d_model = teacher.d_model

    t_oproj: List[List[torch.Tensor]] = [[] for _ in range(n_layers)]
    t_normf: List[torch.Tensor] = []

    def _make_t_hk(li: int):
        def _hk(_m, _i, out):
            t_oproj[li].append(out.detach().half().cpu())
        return _hk

    handles = [teacher.layers[li].o_proj.register_forward_hook(_make_t_hk(li)) for li in range(n_layers)]
    handles.append(teacher.norm_f.register_forward_hook(lambda _m, _i, out: t_normf.append(out.detach().half().cpu())))
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for xb in calib_batches:
            _ = teacher(xb.to(device))
    for h in handles:
        h.remove()
    del teacher
    gc.collect()
    torch.cuda.empty_cache()

    student = load_leech24_imf_checkpoint(l24_student_path, device=device)
    _, pre_sft_ppl = eval_sft_loss(student, val_sft, device)

    n_tune = max(4, len(calib_batches) // 5)
    n_fit = max(4, len(calib_batches) - n_tune)
    fit_batches = calib_batches[:n_fit]
    tune_batches = calib_batches[n_fit:]

    # Layerwise `o_proj` FWSP `OrthGate` + Monotone Out-of-Sample-Gated Block-24 GPTQ Re-pack
    max_oproj_drift = 0.0
    accepted_oproj_layers = 0
    updated_oproj_bytes: Dict[str, torch.Tensor] = {}
    for li in range(n_layers):
        op_mod = student.layers[li].o_proj
        if not isinstance(op_mod, Leech24PackedLinear):
            continue
        stats_l = StreamingSufficientStats(d_model, d_model)
        tune_x_l: List[torch.Tensor] = []
        tune_ys_before: List[torch.Tensor] = []
        cur_idx = [0]

        def _s_hk(_m, inp, out):
            b_i = cur_idx[0]
            cur_idx[0] += 1
            if b_i < n_fit:
                x2 = inp[0].detach().reshape(-1, d_model).double()
                yt2 = t_oproj[li][b_i].to(device=x2.device, dtype=torch.float64).reshape(-1, d_model)
                ys2 = out.detach().reshape(-1, d_model).double()
                stats_l.update(x2, yt2 - ys2)
            else:
                tune_x_l.append(inp[0].detach().float().cpu())
                tune_ys_before.append(out.detach().float().cpu())

        hk = op_mod.register_forward_hook(_s_hk)
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            for xb in calib_batches:
                _ = student(xb.to(device))
        hk.remove()

        assert stats_l.cross is not None
        eff_ridge_l = max(float(ridge), 0.25 * float(torch.diag(stats_l.gram).mean().item()))
        q_keep_l, _ = extract_protected_subspace(stats_l.gram, rank=min(protected_rank, d_model // 8))
        delta_w_l = solve_nullspace_protected_ridge(
            target_gram=stats_l.gram,
            target_cross_residual=stats_l.cross,
            q_keep=q_keep_l,
            ridge=eff_ridge_l,
        )  # [d_model, d_model]
        drift_l = float((delta_w_l @ q_keep_l).abs().max().item())
        max_oproj_drift = max(max_oproj_drift, drift_l)

        w_cur = dequantize_leech24_two_shell_u64_reference(
            op_mod.leech_u64_bytes.to(device), d_model, d_model, dtype=torch.float32
        )
        w_new = w_cur + 0.35 * delta_w_l.float().to(device)
        hess_l = (stats_l.gram / max(1, stats_l.n_samples)).float().to(device)
        w_q_new, pk_new = quantize_leech24_two_shell_u64_gptq(w_new, hess_l, omp_iters=2)

        # Accept re-quantized `o_proj` ONLY if out-of-sample `tune_batches` MSE to BF16 teacher strictly improves!
        mse_bef, mse_aft = 0.0, 0.0
        for ti_b, xb_in in enumerate(tune_x_l):
            yt_b = t_oproj[li][n_fit + ti_b].float()
            ys_bef = tune_ys_before[ti_b]
            ys_aft = F.linear(xb_in.to(device), w_q_new).cpu()
            mse_bef += float((ys_bef - yt_b).pow(2).mean().item())
            mse_aft += float((ys_aft - yt_b).pow(2).mean().item())
        if mse_aft < 0.995 * mse_bef:
            op_mod.leech_u64_bytes.copy_(pk_new.to(op_mod.leech_u64_bytes.device))
            updated_oproj_bytes[f"layers.{li}.o_proj.weight.leech24_u64"] = pk_new
            accepted_oproj_layers += 1

    del t_oproj
    gc.collect()

    # Final `norm_f` -> `lm_head` Nullspace-Protected Readout Alignment (`W_head_cal = W_base + alpha * W_base @ A_T`)
    head_stats = StreamingSufficientStats(d_model, d_model)
    zs_tune_list: List[torch.Tensor] = []
    h_idx = [0]

    def _nf_hk(_m, _inp, out):
        b_i = h_idx[0]
        h_idx[0] += 1
        if b_i < n_fit:
            zs = out.detach().reshape(-1, d_model).double()
            zt = t_normf[b_i].to(device=zs.device, dtype=torch.float64).reshape(-1, d_model)
            head_stats.update(zs, zt - zs)
        else:
            zs_tune_list.append(out.detach().half().cpu())

    hk_nf = student.norm_f.register_forward_hook(_nf_hk)
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for xb in calib_batches:
            _ = student(xb.to(device))
    hk_nf.remove()
    zt_tune_list = t_normf[n_fit:]
    del t_normf

    assert head_stats.cross is not None
    eff_ridge_h = max(float(ridge), 0.25 * float(torch.diag(head_stats.gram).mean().item()))
    q_keep_h, _ = extract_protected_subspace(head_stats.gram, rank=min(protected_rank, d_model // 8))
    a_t = solve_nullspace_protected_ridge(
        target_gram=head_stats.gram,
        target_cross_residual=head_stats.cross,
        q_keep=q_keep_h,
        ridge=eff_ridge_h,
    )  # [d_model, d_model], `a_t @ q_keep_h == 0`
    w_base = student.tok_embed.weight.detach().double().cpu()  # [V, d_model]
    delta_head = w_base @ a_t.cpu()  # [V, d_model]
    head_nullspace_drift = float((delta_head @ q_keep_h.cpu()).abs().max().item())

    # Out-of-sample KL line-search on disjoint `tune_batches` (`NEVER` touching `fit_batches` OR `val_sft`!)
    w_base_gpu = w_base.to(device=device, dtype=torch.float32)
    zs_tune_gpu = torch.cat([z.reshape(-1, d_model) for z in zs_tune_list], dim=0).to(device=device, dtype=torch.float32)
    zt_tune_gpu = torch.cat([z.reshape(-1, d_model) for z in zt_tune_list], dim=0).to(device=device, dtype=torch.float32)
    with torch.inference_mode():
        t_logits = (zt_tune_gpu @ w_base_gpu.T) / 1.5
        t_probs = torch.softmax(t_logits, dim=-1)
        t_logp = torch.log_softmax(t_logits, dim=-1)

    best_alpha = 0.0
    best_kl = 1e9
    for cand_a in (0.0, 0.15, 0.25, 0.35):
        w_cand_f = (w_base + cand_a * delta_head).to(device=device, dtype=torch.float32)
        s_logp = torch.log_softmax((zs_tune_gpu @ w_cand_f.T) / 1.5, dim=-1)
        kl_val = float((t_probs * (t_logp - s_logp)).sum(dim=-1).mean().item())
        if kl_val < best_kl:
            best_kl = kl_val
            best_alpha = cand_a
    del w_base_gpu, zs_tune_gpu, zt_tune_gpu, t_logits, t_probs, t_logp

    student.lm_head = nn.Linear(d_model, w_base.size(0), bias=False, device=device, dtype=torch.bfloat16)
    w_best_head = (w_base + best_alpha * delta_head).to(device=device, dtype=torch.bfloat16)
    student.lm_head.weight.data.copy_(w_best_head)
    _, post_sft_ppl = eval_sft_loss(student, val_sft, device)
    peak_vram_mib = round(torch.cuda.max_memory_allocated(device) / (1024.0 * 1024.0), 2)

    # Write calibrated `.imf` v2 container preserving all packed `leech24_u64` tensors + updated `o_proj` + `lm_head`
    r_in = IMFReader(str(l24_student_path))
    cfg_out = dict(r_in.get_config())
    cfg_out["fwsp_calibrated"] = True
    cfg_out["fwsp_head_alpha"] = best_alpha
    in_names = r_in.list_tensors()
    tmp_p = dst_l24_path.with_suffix(".imf.tmp")
    wr = IMFWriter(str(tmp_p), model_config=cfg_out, version=2)
    for k in in_names:
        if k == "lm_head.weight":
            continue
        if k in updated_oproj_bytes:
            wr.add_tensor(k, updated_oproj_bytes[k], encoding=ENCODING_RAW_BIT)
        else:
            t_orig = r_in.read_tensor(k)
            enc = ENCODING_RAW_BIT if k.endswith(".leech24_u64") else ENCODING_FLOAT16_SCALES
            wr.add_tensor(k, t_orig, encoding=enc)
    if best_alpha > 0.0:
        wr.add_tensor("lm_head.weight", w_best_head.detach().half().cpu(), encoding=ENCODING_FLOAT16_SCALES)
    r_in.close()
    wr.write()
    os.replace(tmp_p, dst_l24_path)

    del student
    gc.collect()
    torch.cuda.empty_cache()

    res = {
        "pre_fwsp_sft_ppl": round(pre_sft_ppl, 3),
        "post_fwsp_sft_ppl": round(post_sft_ppl, 3),
        "selected_head_alpha": best_alpha,
        "tune_kl_div": round(best_kl, 5),
        "accepted_oproj_layers": accepted_oproj_layers,
        "oproj_nullspace_max_drift": max_oproj_drift,
        "head_nullspace_max_drift": head_nullspace_drift,
        "peak_calibration_vram_mib": peak_vram_mib,
        "disk_mb": round(dst_l24_path.stat().st_size / (1024.0 * 1024.0), 2),
    }
    print(f"[✓ FWSP-Leech24 {dst_l24_path.name}] {res}", flush=True)
    return res


@torch.no_grad()
def measure_speculative_cudagraph_throughput(
    teacher_model: IMFNextGenPolytopeLM,
    drafter_model: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    device: torch.device,
    max_new_tokens: int = 128,
) -> Dict[str, object]:
    teacher_model.eval()
    drafter_model.eval()
    t_bytes = sum(p.numel() * p.element_size() for p in teacher_model.parameters()) + sum(
        b.numel() * b.element_size() for b in teacher_model.buffers()
    )
    d_bytes = sum(p.numel() * p.element_size() for p in drafter_model.parameters()) + sum(
        b.numel() * b.element_size() for b in drafter_model.buffers()
    )
    combined_vram_mib = round((t_bytes + d_bytes) / (1024.0 * 1024.0), 2)

    prompts = [
        "### Instruction:\nComplete the following Python function `binary_search`:\ndef binary_search(arr: list[int], target: int) -> int:\n### Response:\n",
        "### Instruction:\nSolve in Python:\nJanet has 16 eggs, eats 3, bakes 4, and sells the rest at 2 dollars each. How much does she make?\n### Response:\n",
    ]
    # Warmup CUDAGraphs (`S=1` and `S=K+1=5`)
    gs_warm = (teacher_model.init_cudagraph_state(512, device), drafter_model.init_cudagraph_state(512, device))
    p0 = torch.tensor([tok.encode(prompts[0])], device=device, dtype=torch.long)
    _ = teacher_model.generate_speculative(drafter_model, p0, max_new_tokens=24, K=4, use_cudagraph=True, graph_states=gs_warm)
    torch.cuda.synchronize()

    tot_toks = 0
    tot_dt = 0.0
    acc_rates = []
    for pr in prompts:
        # Reset `cur_len=0` and zero KV buffers while reusing captured CUDAGraph runners!
        for gs_i in gs_warm:
            gs_i["cur_len"] = 0
            for kb in gs_i["k_bufs"]:
                kb.zero_()
            for vb in gs_i["v_bufs"]:
                vb.zero_()
        p_ids = torch.tensor([tok.encode(pr)], device=device, dtype=torch.long)
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        out_ids, st = teacher_model.generate_speculative(
            drafter_model, p_ids, max_new_tokens=max_new_tokens, K=4, use_cudagraph=True, graph_states=gs_warm, return_stats=True
        )
        torch.cuda.synchronize()
        tot_dt += time.perf_counter() - t0
        tot_toks += int(out_ids.size(1) - p_ids.size(1))
        acc_rates.append(float(st.get("accept_rate", 0.0)))

    # Also measure single-model KV decode without drafter
    p_kv = torch.tensor([tok.encode(prompts[0])], device=device, dtype=torch.long)
    _ = _kv_decode_tokens(teacher_model, p_kv, 8)
    torch.cuda.synchronize()
    tk0 = time.perf_counter()
    _ = _kv_decode_tokens(teacher_model, p_kv, 64)
    torch.cuda.synchronize()
    kv_tok_s = round(64.0 / max(1e-6, time.perf_counter() - tk0), 2)

    return {
        "combined_dual_model_vram_mib": combined_vram_mib,
        "kv_no_drafter_tok_s": kv_tok_s,
        "cudagraph_speculative_tok_s": round(tot_toks / max(1e-6, tot_dt), 2),
        "mean_k4_accept_rate": round(sum(acc_rates) / max(1, len(acc_rates)), 4),
        "speedup_vs_no_drafter": round((tot_toks / max(1e-6, tot_dt)) / max(1e-6, kv_tok_s), 2),
    }


def run_wave12_1b_star_e8_and_leech24(
    tok: CodeBPETokenizer,
    star_pairs: List[Tuple[str, str]],
    val_tokens: torch.Tensor,
    thresh_1280: dict,
    device: torch.device,
) -> Dict[str, object]:
    """
    Upgrades `1.054B` (`1280D/12L`) with Zero-`<unk>` Round-2 `STaR` Distillation, exports
    `imf_nextgen_clutch_1b_wave12_fwsp_mixed_e8.imf`, AND exports the first `1.054B` Two-Shell
    `Λ_24`-PLQ (`2.67 bpw` `uint64`) checkpoint (`imf_nextgen_clutch_1b_wave12_fwsp_leech24.imf`)!
    """
    print("\n=== [Wave 12.3] `1.054B` (`1280D/12L`) Zero-`<unk>` STaR + Mixed-E8 + Two-Shell `Λ_24`-PLQ ===", flush=True)
    w12_1b_bf16 = Path("checkpoints/imf_nextgen_clutch_1b_wave12_sft.imf")
    w12_1b_e8 = Path("checkpoints/imf_nextgen_clutch_1b_wave12_mixed_e8.imf")
    w12_1b_fwsp_e8 = Path("checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_mixed_e8.imf")
    w12_1b_l24 = Path("checkpoints/imf_nextgen_clutch_1b_wave12_leech24.imf")
    w12_1b_fwsp_l24 = Path("checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_leech24.imf")

    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    w8_pairs, _ = harvest_wave8_doctest_and_repair_curriculum()
    py_extra = harvest_quarantined_python_functions()
    sig_pairs = harvest_dual_format_signature_pairs()
    pal_extra = synthesize_verified_word_problem_pal_curriculum(n_problems=2400)

    star_enc = [ep for q, a in star_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    w8_enc = [ep for q, a in w8_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    py_enc = [ep for q, a in (py_extra + sig_pairs) if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    pal_enc = [ep for q, a in pal_extra if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    buckets["code"].extend(py_enc)
    buckets["math_pal"].extend(pal_enc)
    buckets["lean_instr"] = star_enc  # Replace `<unk>` Lean pairs with 100% zero-`<unk>` standalone verified STaR pairs!

    if not w12_1b_bf16.exists():
        m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf", device=device)
        prepare_1b_muon_dtypes(m1b)
        set_model_rope_base(m1b, rope_base=50000.0, max_seq_len=2048)
        m1b.gradient_checkpointing = True
        m1b.isotropy_weight = 0.25

        opt1b = m1b.make_optimizer(lr_muon=0.00085, lr_adamw=8.0e-5)
        rng1 = random.Random(105412)
        steps1 = 240
        m1b.train()

        for stp in range(1, steps1 + 1):
            lr_m = (stp / 24.0) if stp <= 24 else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp - 24) / (steps1 - 24)))))
            for pg in opt1b.param_groups:
                if pg.get("kind") == "muon":
                    pg["lr_muon"] = 0.00085 * lr_m
                else:
                    pg["lr_adamw"] = 8.0e-5 * lr_m
                    if "lr" in pg:
                        pg["lr"] = 8.0e-5 * lr_m

            batch = []
            for _ in range(8):
                u = rng1.random()
                if u < 0.45 and star_enc:
                    pool = star_enc
                elif u < 0.72 and w8_enc:
                    pool = w8_enc
                elif u < 0.88:
                    pool = buckets["code"]
                else:
                    pool = buckets["math_pal"]
                batch.append(pool[rng1.randrange(len(pool))])

            xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
            yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
            opt1b.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                lg, mt = m1b(xb)
                ce = blackwell_cross_entropy(lg, yb, ignore_index=-100)
                (ce + mt["aux_loss"] + m1b.isotropy_weight * mt["isotropy_loss"]).backward()
            torch.nn.utils.clip_grad_norm_(m1b.parameters(), 1.0)
            opt1b.step()
            m1b.update_router_biases(gamma=0.06)
            if stp % 80 == 0:
                print(f"  [1.054B Wave 12 STaR {stp}/{steps1}] ce={float(ce.item()):.4f}", flush=True)

        opt1b.zero_grad(set_to_none=True)
        del opt1b
        gc.collect()
        torch.cuda.empty_cache()

        _, fin1b_lm = eval_lm_ppl(m1b, val_tokens, device, seq_len=512)
        _, fin1b_sft = eval_sft_loss(m1b, buckets["val"], device)
        sp1b = measure_pooled_spectral(m1b, val_tokens, device)
        col1b = check_collapse({k: sp1b[k] for k in thresh_1280}, thresh_1280)
        assert not any(col1b.values()), f"SpectralMonitor blocked collapse on 1.054B Wave 12: {col1b}"

        save_imf_atomic(
            m1b,
            w12_1b_bf16,
            {
                "architecture": "IMFNextGenPolytopeLM",
                "d_model": m1b.d_model,
                "num_layers": len(m1b.layers),
                "num_heads": m1b.layers[0].num_heads,
                "num_experts": len(m1b.layers[0].experts),
                "top_k": m1b.layers[0].top_k,
                "vocab_size": m1b.vocab_size,
                "max_seq_len": 2048,
                "rope_base": 50000.0,
                "use_symplectic_clutch": True,
                "use_block_diagonal_clutch": True,
                "lean4_ascii_bridge": True,
                "stage": "wave12_star_1b",
                "lm_val_ppl": round(fin1b_lm, 3),
                "sft_val_ppl": round(fin1b_sft, 3),
            },
        )
        del m1b
        gc.collect()
        torch.cuda.empty_cache()
    else:
        m_chk = IMFNextGenPolytopeLM.from_imf_checkpoint(str(w12_1b_bf16), device=device)
        _, fin1b_lm = eval_lm_ppl(m_chk, val_tokens, device, seq_len=512)
        _, fin1b_sft = eval_sft_loss(m_chk, buckets["val"], device)
        sp1b = measure_pooled_spectral(m_chk, val_tokens, device)
        col1b = check_collapse({k: sp1b[k] for k in thresh_1280}, thresh_1280)
        del m_chk
        gc.collect()
        torch.cuda.empty_cache()

    buckets_w12 = dict(buckets)
    buckets_w12["code"] = buckets["code"] + w8_enc
    if not w12_1b_e8.exists():
        _ = kl_mixed_e8_qat_1b(
            src_path=w12_1b_bf16,
            dst_path=w12_1b_e8,
            buckets=buckets_w12,
            device=device,
            steps=180,
            batch_size=3,
            block_size=64,
        )

    all_calib = (star_enc * 3) + w8_enc + buckets["code"] + buckets["math_pal"]
    rng_c = random.Random(202612)
    clean_256 = [s[0][:256] for s in all_calib if len(s[0]) >= 256]
    rng_c.shuffle(clean_256)
    calib_batches = [torch.tensor(clean_256[i : i + 4], dtype=torch.long) for i in range(0, min(len(clean_256) - 4, 160), 4)]

    if not w12_1b_fwsp_e8.exists():
        fwsp_e8_res = fwsp_calibrate_mixed_e8_checkpoint(
            bf16_teacher_path=w12_1b_bf16,
            e8_student_path=w12_1b_e8,
            dst_e8_path=w12_1b_fwsp_e8,
            tok=tok,
            calib_batches=calib_batches,
            val_sft=buckets["val"],
            thresholds=thresh_1280,
            device=device,
            protected_rank=64,
            ridge=80.0,
        )
    else:
        fwsp_e8_res = {"path": str(w12_1b_fwsp_e8)}

    # Export First `1.054B` Two-Shell `Λ_24`-PLQ (`2.67 bpw`) via Block-24 Cholesky GPTQ + FWSP!
    if not w12_1b_l24.exists():
        cal_ids_1b = torch.cat(calib_batches[:16], dim=0).to(device)  # [64, 256] = 16,384 tokens
        m1b_src = IMFNextGenPolytopeLM.from_imf_checkpoint(str(w12_1b_bf16), device=device)
        meta_1b_l24 = export_model_to_leech24_imf(
            m1b_src,
            w12_1b_l24,
            {
                "architecture": "IMFNextGenPolytopeLM",
                "d_model": 1280,
                "num_layers": 12,
                "num_heads": 16,
                "num_experts": 8,
                "top_k": 2,
                "vocab_size": m1b_src.vocab_size,
                "max_seq_len": 2048,
                "rope_base": 50000.0,
                "use_symplectic_clutch": True,
                "use_block_diagonal_clutch": True,
                "lean4_ascii_bridge": True,
                "stage": "wave12_leech24_gptq_1b",
            },
            calibration_input_ids=cal_ids_1b,
            batch_size=4,
            omp_iters=2,
        )
        del m1b_src, cal_ids_1b
        gc.collect()
        torch.cuda.empty_cache()
    else:
        meta_1b_l24 = {"path": str(w12_1b_l24), "disk_mb": round(w12_1b_l24.stat().st_size / (1024 * 1024), 2)}

    fwsp_1b_l24 = fwsp_calibrate_leech24_checkpoint(
        bf16_teacher_path=w12_1b_bf16,
        l24_student_path=w12_1b_l24,
        dst_l24_path=w12_1b_fwsp_l24,
        calib_batches=calib_batches[:24],
        val_sft=buckets["val"],
        device=device,
        protected_rank=64,
        ridge=80.0,
    )

    # Head-to-head `1.054B` BF16 vs FWSP Mixed-E8 vs FWSP Two-Shell Leech24 benchmark!
    d15_1b = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_symplectic_drafter_15m_1b_wave9_mixed_e8.imf", device=device
    )
    comp_1b: Dict[str, object] = {}
    for lbl, p_ck, bpw in [
        ("1b_wave12_bf16", w12_1b_bf16, 16.0),
        ("1b_wave12_fwsp_mixed_e8", w12_1b_fwsp_e8, 2.77),
        ("1b_wave12_fwsp_leech24_u64", w12_1b_fwsp_l24, 2.67),
    ]:
        m_c = IMFNextGenPolytopeLM.from_imf_checkpoint(str(p_ck), device=device)
        _, lm_p = eval_lm_ppl(m_c, val_tokens, device, seq_len=512)
        _, sft_p = eval_sft_loss(m_c, buckets["val"], device)
        sp_c = measure_pooled_spectral(m_c, val_tokens, device)
        col_c = check_collapse({k: sp_c[k] for k in thresh_1280}, thresh_1280)
        sp_thr = measure_speculative_cudagraph_throughput(m_c, d15_1b, tok, device, max_new_tokens=96)
        comp_1b[lbl] = {
            "bits_per_linear_weight": bpw,
            "disk_mb": round(p_ck.stat().st_size / (1024.0 * 1024.0), 2),
            "lm_val_ppl": round(lm_p, 3),
            "sft_val_ppl": round(sft_p, 3),
            "effective_rank": round(float(sp_c["effective_rank"]), 2),
            "collapse_free": not any(col_c.values()),
            **sp_thr,
        }
        print(f"  [✓ {lbl}] {comp_1b[lbl]}", flush=True)
        del m_c
        torch.cuda.empty_cache()
    del d15_1b
    torch.cuda.empty_cache()

    parity_1b = verify_checkpoint_8d_e8_parity(str(w12_1b_fwsp_e8))
    return {
        "bf16_lm_ppl": round(fin1b_lm, 3),
        "bf16_sft_ppl": round(fin1b_sft, 3),
        "bf16_spectral": sp1b,
        "bf16_collapse_free": not any(col1b.values()),
        "fwsp_e8_calibration": fwsp_e8_res,
        "e8_parity": parity_1b,
        "leech24_gptq_export": meta_1b_l24,
        "fwsp_leech24_calibration": fwsp_1b_l24,
        "head_to_head_1b": comp_1b,
    }


def run_agentbench_imf_20(tok: CodeBPETokenizer, device: torch.device) -> Dict[str, object]:
    """
    `AgentBench-IMF-20`: 20 end-to-end multi-modal closed-loop directives executed through
    `SovereignClosedLoopAgent` (`5` Lean 4 `#print axioms` proofs + `5` Python public-doctest specs +
    `5` PAL arithmetic/word tasks + `5` DUNE fact-assertion / cascading falsification unlearning tasks),
    evaluated on BOTH `381M` Wave 11 Mixed-E8 AND `381M` Wave 12 FWSP Two-Shell `Λ_24`-PLQ!
    """
    print("\n=== [Wave 12.5] Running `AgentBench-IMF-20` End-to-End Closed-Loop Suite ===", flush=True)
    lean_tasks = [
        "Prove theorem ab_add_comm_nat (a b : ℕ) : a + b = b + a",
        "Prove theorem ab_ring_sq_diff (x y : ℝ) : (x + y) * (x - y) = x ^ 2 - y ^ 2",
        "Prove theorem ab_div_five_bound (D n : ℕ) (h : 5 * D ≤ n) : D ≤ n / 5",
        "Prove theorem ab_skew_antisym {n : ℕ} (G : Matrix (Fin n) (Fin n) ℝ) : (G - Gᵀ)ᵀ = -(G - Gᵀ)",
        "Prove theorem ab_quartic_unit {q : ℝ} (hq : |q| ≤ 1) : 0 ≤ (q ^ 2 + q ^ 4) / 16 ∧ (q ^ 2 + q ^ 4) / 16 ≤ 1 / 8",
    ]
    py_tasks = [
        'def square_num(x: int) -> int:\n    """Return the square of x.\n    >>> square_num(5)\n    25\n    >>> square_num(-3)\n    9\n    """',
        'def clamp_nonneg(x: int) -> int:\n    """Return x if x >= 0 else 0.\n    >>> clamp_nonneg(7)\n    7\n    >>> clamp_nonneg(-4)\n    0\n    """',
        'def list_sum(nums: list[int]) -> int:\n    """Return the sum of nums.\n    >>> list_sum([1, 2, 3, 4])\n    10\n    >>> list_sum([])\n    0\n    """',
        'def max_of_two(a: int, b: int) -> int:\n    """Return the larger of a and b.\n    >>> max_of_two(3, 8)\n    8\n    >>> max_of_two(10, 2)\n    10\n    """',
        'def count_evens(nums: list[int]) -> int:\n    """Count even integers in nums.\n    >>> count_evens([1, 2, 4, 5, 6])\n    3\n    """',
    ]
    math_tasks = [
        "Solve: 24 * 15 - 60",
        "Solve: (144 / 12) + 19 * 3",
        "Solve: Janet has 20 apples, buys 14 more, and gives 9 away. What is 20 + 14 - 9?",
        "Solve: A rack holds 8 GPUs with 16 GB each. What is 8 * 16?",
        "Solve: 196560 / 24",
    ]

    d15 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
    suite_results: Dict[str, object] = {}

    for lbl, ckpt in [
        ("381m_wave11_mixed_e8", "checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf"),
        ("381m_wave12_fwsp_leech24_u64", "checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf"),
    ]:
        m_ag = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt, device=device)
        with tempfile.TemporaryDirectory() as tmpd:
            store = CognitiveStateStore(db_path=f"{tmpd}/ab20.db")
            agent = SovereignClosedLoopAgent(
                model=m_ag,
                tokenizer=tok,
                device=device,
                dune_store=store,
                drafter=d15,
                protected_rank=24,
                fwsp_ridge=20.0,
                fwsp_step_scale=0.15,
            )
            cons = agent.init_consolidator()
            w_base_orig = cons.w_base.detach().cpu().clone()

            t0 = time.perf_counter()
            lean_ok, py_ok, math_ok, dune_ok = 0, 0, 0, 0
            recorded_facts: List[str] = []
            max_prot_drift = 0.0

            for lt in lean_tasks:
                r = agent.execute(lt, consolidate=True, include_portfolio=True)
                if r["verified"]:
                    lean_ok += 1
                    recorded_facts.append(str(r["fact_node_id"]))
                    max_prot_drift = max(max_prot_drift, float(r["fwsp_consolidation"].get("protected_subspace_max_drift", 0.0)))

            for pt in py_tasks:
                r = agent.execute(pt, consolidate=True)
                if r["verified"]:
                    py_ok += 1
                    recorded_facts.append(str(r["fact_node_id"]))
                    max_prot_drift = max(max_prot_drift, float(r["fwsp_consolidation"].get("protected_subspace_max_drift", 0.0)))

            for mt in math_tasks:
                r = agent.execute(mt, consolidate=True)
                if r["verified"]:
                    math_ok += 1
                    recorded_facts.append(str(r["fact_node_id"]))
                    max_prot_drift = max(max_prot_drift, float(r["fwsp_consolidation"].get("protected_subspace_max_drift", 0.0)))

            # 5 DUNE Governance Directives (`2` fact assertions/updates + `3` selective/full falsifications)
            r_f1 = agent.execute("fact:cluster_port 8092")
            if r_f1["verified"]:
                dune_ok += 1
            r_f2 = agent.execute("fact:cluster_port 9092")
            if r_f2["verified"] and r_f2["fact_record"]["changed"] is True:
                dune_ok += 1
            # Selective falsification of first 2 verified tasks
            for fid in recorded_facts[:2]:
                rf = agent.execute(f"Falsify {fid}")
                if rf["verified"] and len(rf["invalidated_derived"]) >= 1:
                    dune_ok += 1
            # Full falsification of remaining verified tasks -> verify exact `w_base` restoration!
            last_rf = None
            for fid in recorded_facts[2:]:
                last_rf = agent.execute(f"Falsify {fid}")
            exact_restored = bool(
                last_rf is not None
                and last_rf["fwsp_consolidation"].get("exact_base_restored") is True
                and torch.equal(agent.model.lm_head.weight.detach().cpu(), w_base_orig.to(agent.model.lm_head.weight.dtype))
            )
            if exact_restored:
                dune_ok += 1

            elapsed_s = round(time.perf_counter() - t0, 2)
            total_passed = lean_ok + py_ok + math_ok + dune_ok
            suite_results[lbl] = {
                "total_passed": f"{total_passed}/20",
                "pass_rate": round(total_passed / 20.0, 4),
                "lean4_verified": f"{lean_ok}/5",
                "python_doctest_verified": f"{py_ok}/5",
                "math_pal_verified": f"{math_ok}/5",
                "dune_governance_unlearning": f"{dune_ok}/5",
                "protected_subspace_max_drift": max_prot_drift,
                "exact_base_weights_restored_after_unlearn": exact_restored,
                "wall_clock_seconds": elapsed_s,
            }
            print(f"  [✓ AgentBench-IMF-20 `{lbl}`] {suite_results[lbl]}", flush=True)
        del m_ag
        torch.cuda.empty_cache()

    del d15
    torch.cuda.empty_cache()
    return suite_results


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    _, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)

    spec_base = json.loads(Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8"))
    thresh_768 = spec_base["clutch_768d_381m"]["thresholds"]
    thresh_1280 = spec_base["clutch_1280d_1b"]["thresholds"]
    bench30 = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))
    bench100 = json.loads(Path("benchmark_results/leanbench_100_holdout.json").read_text(encoding="utf-8"))

    out_p = Path("benchmark_results/wave12_canonical_eval.json")
    report: Dict[str, object] = json.loads(out_p.read_text(encoding="utf-8")) if out_p.exists() else {}

    def _save() -> None:
        out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Stage 12.1: Upstream Mathlib Premise Index + Round-2 STaR Trace Bank
    star_r2_pairs, r2_audit = build_round2_star_traces(bench30, bench100, tok, device)
    report["upstream_mathlib_and_round2_star_audit"] = r2_audit
    _save()

    # Stage 12.2: `381M` FWSP-Leech24 (`2.67 bpw`) Calibration + Sparse-MoE `CUDAGraph` Speculative Benchmark
    w12_381_fwsp_l24 = Path("checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf")
    if "wave12_381m_fwsp_leech24_and_cudagraph" not in report:
        buckets_381 = build_strict_holdout_buckets(tok, seq_len=512)
        star_381 = [ep for q, a in star_r2_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
        cal_pool = [s[0][:256] for s in (buckets_381["code"] + buckets_381["math_pal"] + star_381 * 2) if len(s[0]) >= 256]
        random.Random(202638).shuffle(cal_pool)
        cal_batches_381 = [torch.tensor(cal_pool[i : i + 4], dtype=torch.long) for i in range(0, 192, 4)]

        fwsp_381_res = fwsp_calibrate_leech24_checkpoint(
            bf16_teacher_path=Path("checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"),
            l24_student_path=Path("checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf"),
            dst_l24_path=w12_381_fwsp_l24,
            calib_batches=cal_batches_381,
            val_sft=buckets_381["val"],
            device=device,
            protected_rank=48,
            ridge=40.0,
        )
        m381_l24 = load_leech24_imf_checkpoint(w12_381_fwsp_l24, device=device)
        d15_381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
        cg_381_l24 = measure_speculative_cudagraph_throughput(m381_l24, d15_381, tok, device, max_new_tokens=128)
        sp_381_l24 = measure_pooled_spectral(m381_l24, val_tokens, device)
        col_381_l24 = check_collapse({k: sp_381_l24[k] for k in thresh_768}, thresh_768)
        py15_381_l24 = eval_python_suite(m381_l24, tok, device, best_of_n=1)
        del m381_l24, d15_381
        torch.cuda.empty_cache()

        report["wave12_381m_fwsp_leech24_and_cudagraph"] = {
            **fwsp_381_res,
            **cg_381_l24,
            "python15_greedy": py15_381_l24,
            "effective_rank": round(float(sp_381_l24["effective_rank"]), 2),
            "collapse_free": not any(col_381_l24.values()),
        }
        _save()

    # Stage 12.3: `1.054B` Zero-`<unk>` STaR + FWSP Mixed-E8 + First `1.054B` Two-Shell `Λ_24`-PLQ (`2.67 bpw`)
    if "wave12_1b_star_e8_and_leech24" not in report:
        report["wave12_1b_star_e8_and_leech24"] = run_wave12_1b_star_e8_and_leech24(
            tok, star_r2_pairs, val_tokens, thresh_1280, device
        )
        _save()

    # Stage 12.4: Upstream-Premise-Indexed `LeanBench-30` & `LeanBench-100` Evaluations (incremental per model)
    eval_map: Dict[str, object] = dict(report.get("leanbench_upstream_indexed_evaluations", {}))  # type: ignore[arg-type]
    eval_specs = [
        ("381m_wave11_bf16_upstream_idx", "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"),
        ("381m_wave12_fwsp_leech24_u64_upstream_idx", "checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf"),
        ("1b_wave12_bf16_upstream_idx", "checkpoints/imf_nextgen_clutch_1b_wave12_sft.imf"),
        ("1b_wave12_fwsp_mixed_e8_upstream_idx", "checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_mixed_e8.imf"),
        ("1b_wave12_fwsp_leech24_u64_upstream_idx", "checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_leech24.imf"),
    ]
    rem_specs = [(lbl, cp) for lbl, cp in eval_specs if lbl not in eval_map and Path(cp).exists()]
    if rem_specs:
        print("\n=== [Wave 12.4] Evaluating Upstream-Premise-Indexed `LeanBench-30` & `LeanBench-100` ===", flush=True)
        with tempfile.TemporaryDirectory() as tmpd:
            for idx_m, (m_lbl, ck_p) in enumerate(rem_specs):
                print(f"  -> Proving `LeanBench-30` & `LeanBench-100` with `{m_lbl}` ({ck_p})...", flush=True)
                m_ev = IMFNextGenPolytopeLM.from_imf_checkpoint(ck_p, device=device)
                db30 = CognitiveStateStore(db_path=f"{tmpd}/w12_30_{idx_m}.db")
                db100 = CognitiveStateStore(db_path=f"{tmpd}/w12_100_{idx_m}.db")
                prover = CompilerGuidedLean4Prover(m_ev, tok, device)
                r30 = prover.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db30)
                r100 = prover.prove_benchmark(bench100, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db100)
                r30_c = {k: v for k, v in r30.items() if k != "verified_proofs_by_id"}
                r100_c = {k: v for k, v in r100.items() if k != "verified_proofs_by_id"}
                eval_map[m_lbl] = {
                    "leanbench_30": {**r30_c, "dune_valid_derived_nodes": len(db30.get_valid_memories(kind="DERIVED"))},
                    "leanbench_100": {**r100_c, "dune_valid_derived_nodes": len(db100.get_valid_memories(kind="DERIVED"))},
                }
                report["leanbench_upstream_indexed_evaluations"] = eval_map
                _save()
                print(
                    f"  [✓ {m_lbl}] LB30: greedy={r30_c['neural_greedy_count']}, pass@4={r30_c['neural_pass_at_4_count']}, hybrid={r30_c['compiler_guided_closed_loop_count']} | "
                    f"LB100: greedy={r100_c['neural_greedy_count']}, pass@4={r100_c['neural_pass_at_4_count']}, hybrid={r100_c['compiler_guided_closed_loop_count']}",
                    flush=True,
                )
                del m_ev
                torch.cuda.empty_cache()

    # Stage 12.5: `AgentBench-IMF-20` End-to-End Multi-Modal Closed-Loop Suite
    if "agentbench_imf_20" not in report:
        report["agentbench_imf_20"] = run_agentbench_imf_20(tok, device)
        _save()

    print(f"\n[✓ WAVE 12 COMPLETE] Results written to {out_p}", flush=True)


if __name__ == "__main__":
    main()
