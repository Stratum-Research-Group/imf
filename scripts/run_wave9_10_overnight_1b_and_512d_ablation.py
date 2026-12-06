#!/usr/bin/env python3
"""
Overnight Waves 9 & 10 Unified GPU Pipeline:
  - Wave 9A: Deep `1.054B` (`1280D/12L`) Multi-Domain + Doctest/Algorithmic + `0.Leanmathlibs` Maturation
    (`750` steps @ `B=10, T=512` = `3.84M` token-steps, `SpectralMonitor`-gated `collapse_free: True`)
    -> `checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf`.
  - Wave 9B: `1.054B` Sparse Top-64 KL Mixed `2/4-Bit` E8 QAT (`240` steps) + Forward-Only FWSP Calibration
    (`O1/O3` `OrthGate` + `Protected FisherGate`, `< 2.5 GiB` VRAM) + Wave-9-Matched `15.28M` (`7.30 MiB`)
    Mixed-E8 Symplectic Drafter (`550` steps) -> `imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf` &
    `imf_symplectic_drafter_15m_1b_wave9_mixed_e8.imf` (`379.51 MiB` dual coprocessor VRAM).
  - Wave 10A: Deep `2,000`-Step `512D / 8-Layer` (`~89M` Params, `4.10M` token-steps/variant) 4-Way Polytope
    Router Scaling Ablation (`LinearSoftmaxTopK` vs `ProductOfE8_32D` vs `Leech24_FullShell_24D` vs `ProductOfLeech_48D`).
  - Wave 10B: Canonical Held-Out Benchmark Suite (`LeanBench-30` with Unicode-fixed context prover, `HumanEval-164`
    closed-loop public-doctest self-debug, `MBPP-25`, `Python-15`, `GSM8K-20` PAL, Sparse-MoE `CUDAGraph`,
    pooled `SpectralMonitor`, & Coupled-8D E8 parity).
"""

from __future__ import annotations

import gc
import glob
import json
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn.functional as F

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.cognitive_state_store import CognitiveStateStore
from imf.lean4_interactive_prover import CompilerGuidedLean4Prover
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import SpectralMonitor, check_collapse
from scripts.eval_all_8_upgrades import eval_lean4_long, eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.eval_wave2_humaneval_gsm8k_1b import eval_strict_gsm8k_20_pal, eval_strict_mbpp_25
from scripts.eval_wave3_isotropy_corpus_drafter import pooled_pca_audit
from scripts.eval_wave4_leanmathlibs_sparse_moe import benchmark_cudagraph_coprocessor
from scripts.run_all_8_clutch_upgrades import mixed_e8_qat_export, set_model_rope_base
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
from scripts.run_wave4_leanmathlibs_rlvr import build_or_load_leanbench_30_and_leanmathlibs_pairs
from scripts.run_wave5_prover_slerp_drafter import harvest_dual_format_signature_pairs
from scripts.run_wave6_fwsp_leech24_prover import fwsp_calibrate_mixed_e8_checkpoint
from scripts.run_wave8_product_leech_prover_doctest_audit import (
    eval_humaneval_164_closed_loop_doctest,
    harvest_wave8_doctest_and_repair_curriculum,
)
from train_nextgen_polytope_lm import _stratified_chunk_split


def distill_wave9_1b_matched_15m_drafter(
    teacher_1b_path: Path,
    train_tokens: torch.Tensor,
    buckets: dict,
    w8_enc: list[tuple[list[int], list[int]]],
    device: torch.device,
    steps: int = 550,
    batch_size: int = 8,
) -> dict:
    """Distills Wave-9-matched `15.28M` (`7.30 MiB` VRAM) Mixed-E8 drafter against `1.054B` Wave 9 BF16."""
    print("\n=== [Wave 9C] Distilling Wave-9-Matched 1.054B -> 15.28M Mixed-E8 Drafter ===", flush=True)
    rng = random.Random(202609)
    T = 512
    batches_x: list[torch.Tensor] = []
    batches_y: list[torch.Tensor] = []
    for stp in range(steps):
        if stp % 4 != 0:
            b = []
            for _ in range(batch_size):
                u = rng.random()
                if u < 0.35 and w8_enc:
                    pool = w8_enc
                elif u < 0.65:
                    pool = buckets["code"]
                elif u < 0.85:
                    pool = buckets["math_pal"]
                else:
                    pool = buckets["lean_instr"]
                b.append(pool[rng.randrange(len(pool))])
            batches_x.append(torch.tensor([it[0] for it in b], dtype=torch.long))
            batches_y.append(torch.tensor([it[1] for it in b], dtype=torch.long))
        else:
            ix = torch.randint(0, train_tokens.numel() - T - 1, (batch_size,))
            batches_x.append(torch.stack([train_tokens[i : i + T] for i in ix]))
            batches_y.append(torch.stack([train_tokens[i + 1 : i + T + 1] for i in ix]))

    t1b = IMFNextGenPolytopeLM.from_imf_checkpoint(str(teacher_1b_path), device=device)
    t1b.eval()
    cached_top: list[tuple[torch.Tensor, torch.Tensor]] = []
    temp = 2.0
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for xb_cpu, yb_cpu in zip(batches_x, batches_y):
            xb = xb_cpu.to(device)
            yb = yb_cpu.to(device)
            vm = yb != -100
            lg, _ = t1b(xb)
            v_lg = lg[vm].float() / temp
            tk_v, tk_i = torch.topk(v_lg, k=64, dim=-1)
            tk_p = torch.softmax(tk_v, dim=-1).half().cpu()
            cached_top.append((tk_i.to(torch.int16).cpu(), tk_p))
    del t1b
    gc.collect()
    torch.cuda.empty_cache()

    drafter = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_symplectic_drafter_15m_1b_wave5_sft.imf", device="cpu"
    ).float().to(device)
    set_model_rope_base(drafter, rope_base=50000.0, max_seq_len=2048)
    d_opt = drafter.make_optimizer(lr_muon=0.0038, lr_adamw=3.2e-4)

    drafter.train()
    for stp in range(1, steps + 1):
        lr_m = (stp / 35.0) if stp <= 35 else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp - 35) / (steps - 35)))))
        for pg in d_opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = 0.0038 * lr_m
            else:
                pg["lr_adamw"] = 3.2e-4 * lr_m
                if "lr" in pg:
                    pg["lr"] = 3.2e-4 * lr_m

        xb = batches_x[stp - 1].to(device)
        yb = batches_y[stp - 1].to(device)
        vm = yb != -100
        tk_i_cpu, tk_p_cpu = cached_top[stp - 1]
        tk_i = tk_i_cpu.long().to(device)
        tk_p = tk_p_cpu.float().to(device)

        d_opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            s_lg, mt = drafter(xb)
            ce = blackwell_cross_entropy(s_lg, yb, ignore_index=-100)
            s_logp = F.log_softmax(s_lg[vm].float() / temp, dim=-1).gather(-1, tk_i)
            kl = (tk_p * (torch.log(tk_p.clamp(min=1e-12)) - s_logp)).sum(dim=-1).mean() * (temp * temp)
            (0.30 * (ce + mt["aux_loss"]) + 0.70 * kl).backward()
        torch.nn.utils.clip_grad_norm_(drafter.parameters(), 1.0)
        d_opt.step()
        drafter.update_router_biases(gamma=0.08)

    del d_opt, cached_top
    gc.collect()
    torch.cuda.empty_cache()

    _, d_sft_ppl = eval_sft_loss(drafter, buckets["val"], device)
    d_bf16_path = Path("checkpoints/imf_symplectic_drafter_15m_1b_wave9_sft.imf")
    d_e8_path = Path("checkpoints/imf_symplectic_drafter_15m_1b_wave9_mixed_e8.imf")
    save_imf_atomic(
        drafter,
        d_bf16_path,
        {
            "architecture": "IMFNextGenPolytopeLM",
            "d_model": drafter.d_model,
            "num_layers": len(drafter.layers),
            "num_heads": drafter.layers[0].num_heads,
            "num_experts": drafter.layers[0].num_experts,
            "top_k": drafter.layers[0].top_k,
            "vocab_size": drafter.vocab_size,
            "max_seq_len": 2048,
            "rope_base": 50000.0,
            "use_symplectic_clutch": True,
            "use_block_diagonal_clutch": True,
            "stage": "wave9_1b_matched_drafter_15m",
            "sft_val_ppl": round(d_sft_ppl, 3),
        },
    )
    drafter.eval()
    for p in drafter.parameters():
        p.requires_grad_(False)
    flat_sft = w8_enc + buckets["code"] + buckets["math_pal"] + buckets["lean_instr"]
    d_e8_res = mixed_e8_qat_export(
        src_path=d_bf16_path,
        dst_path=d_e8_path,
        teacher_ref=drafter,
        train_sft=flat_sft,
        val_sft=buckets["val"],
        device=device,
        steps=220,
        lr_muon=0.0018,
        lr_adamw=1.6e-4,
        batch_size=12,
        block_size=64,
        rope_base=50000.0,
        max_seq_len=2048,
    )
    del drafter
    gc.collect()
    torch.cuda.empty_cache()
    return {"drafter_bf16_sft_ppl": round(d_sft_ppl, 3), **d_e8_res}


def run_wave9_1b_maturation_qat_fwsp(
    tok: CodeBPETokenizer,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    thresh_1280: dict,
    device: torch.device,
) -> dict:
    """
    Deep `1.054B` (`1280D/12L`) Wave 9 Multi-Domain + Doctest/Algorithmic + `0.Leanmathlibs` Maturation:
      - `750` steps (`B=10, T=512` = `3.84M` token-steps) with `0.25 * isotropy_loss` (`SpectralMonitor`-gated)
      - `240`-step Sparse Top-64 KL Mixed `2/4-Bit` E8 QAT
      - Forward-only FWSP (`O1/O3` `OrthGate` + `Protected FisherGate`) calibration
      - `550`-step Wave-9-matched `15.28M` Mixed-E8 drafter distillation
    """
    print("\n=== [Wave 9A] Deep 1.054B Multi-Domain + Doctest/Algorithmic Maturation (750 steps) ===", flush=True)
    w9_bf16 = Path("checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf")
    w9_e8 = Path("checkpoints/imf_nextgen_clutch_1b_wave9_mixed_e8.imf")
    w9_fwsp_e8 = Path("checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf")

    _, leanmathlibs_pairs = build_or_load_leanbench_30_and_leanmathlibs_pairs(max_train_pairs=12000)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    w8_pairs, w8_audit = harvest_wave8_doctest_and_repair_curriculum()
    py_extra = harvest_quarantined_python_functions()
    sig_pairs = harvest_dual_format_signature_pairs()
    pal_extra = synthesize_verified_word_problem_pal_curriculum(n_problems=3600)

    w8_enc = [ep for q, a in w8_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    py_enc = [ep for q, a in (py_extra + sig_pairs) if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    pal_enc = [ep for q, a in pal_extra if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    lean_enc = [ep for q, a in leanmathlibs_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    buckets["code"].extend(py_enc)
    buckets["math_pal"].extend(pal_enc)
    buckets["lean_instr"].extend(lean_enc)

    if not w9_bf16.exists():
        m1b = IMFNextGenPolytopeLM.from_imf_checkpoint(
            "checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf", device=device
        )
        prepare_1b_muon_dtypes(m1b)
        set_model_rope_base(m1b, rope_base=50000.0, max_seq_len=2048)
        m1b.gradient_checkpointing = True
        m1b.isotropy_weight = 0.25

        opt1b = m1b.make_optimizer(lr_muon=0.0011, lr_adamw=1.0e-4)
        rng1 = random.Random(105409)
        steps1 = 750
        m1b.train()

        for stp in range(1, steps1 + 1):
            lr_m = (stp / 45.0) if stp <= 45 else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp - 45) / (steps1 - 45)))))
            for pg in opt1b.param_groups:
                if pg.get("kind") == "muon":
                    pg["lr_muon"] = 0.0011 * lr_m
                else:
                    pg["lr_adamw"] = 1.0e-4 * lr_m
                    if "lr" in pg:
                        pg["lr"] = 1.0e-4 * lr_m

            batch = []
            for _ in range(10):
                u = rng1.random()
                if u < 0.40 and w8_enc:
                    pool = w8_enc
                elif u < 0.65:
                    pool = buckets["code"]
                elif u < 0.85:
                    pool = buckets["math_pal"]
                else:
                    pool = buckets["lean_instr"]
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

            if stp % 250 == 0 or stp == steps1:
                opt1b.zero_grad(set_to_none=True)
                del xb, yb, lg, mt, ce
                torch.cuda.empty_cache()
                _, svp = eval_sft_loss(m1b, buckets["val"], device)
                sp = measure_pooled_spectral(m1b, val_tokens, device)
                print(
                    f"  [1.054B Wave 9 {stp:3d}/{steps1}] sft_ppl={svp:.3f} | eff_rank={sp['effective_rank']:.1f} | "
                    f"PR={sp['participation_ratio']:.1f} | top1={sp['top1_ratio']:.4f}",
                    flush=True,
                )
                m1b.train()

        opt1b.zero_grad(set_to_none=True)
        del opt1b
        gc.collect()
        torch.cuda.empty_cache()

        _, fin1b_lm = eval_lm_ppl(m1b, val_tokens, device, seq_len=512)
        _, fin1b_sft = eval_sft_loss(m1b, buckets["val"], device)
        sp1b = measure_pooled_spectral(m1b, val_tokens, device)
        col1b = check_collapse({k: sp1b[k] for k in thresh_1280}, thresh_1280)
        assert not any(col1b.values()), f"SpectralMonitor blocked collapse on 1.054B Wave 9: {col1b}"

        save_imf_atomic(
            m1b,
            w9_bf16,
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
                "stage": "wave9_overnight_maturation_1b",
                "lm_val_ppl": round(fin1b_lm, 3),
                "sft_val_ppl": round(fin1b_sft, 3),
            },
        )
        del m1b
        gc.collect()
        torch.cuda.empty_cache()
    else:
        m_chk = IMFNextGenPolytopeLM.from_imf_checkpoint(str(w9_bf16), device=device)
        _, fin1b_lm = eval_lm_ppl(m_chk, val_tokens, device, seq_len=512)
        _, fin1b_sft = eval_sft_loss(m_chk, buckets["val"], device)
        sp1b = measure_pooled_spectral(m_chk, val_tokens, device)
        col1b = check_collapse({k: sp1b[k] for k in thresh_1280}, thresh_1280)
        del m_chk
        gc.collect()
        torch.cuda.empty_cache()

    buckets_w9 = dict(buckets)
    buckets_w9["code"] = buckets["code"] + w8_enc
    if not w9_e8.exists():
        e8_qat_res = kl_mixed_e8_qat_1b(
            src_path=w9_bf16,
            dst_path=w9_e8,
            buckets=buckets_w9,
            device=device,
            steps=240,
            batch_size=3,
            block_size=64,
        )
    else:
        e8_qat_res = {"reloaded_From_existing": str(w9_e8)}

    all_calib = w8_enc + buckets["code"] + buckets["math_pal"] + buckets["lean_instr"]
    rng_c = random.Random(202609)
    calib_batches = [
        torch.tensor([all_calib[rng_c.randrange(len(all_calib))][0] for _ in range(4)], dtype=torch.long)
        for _ in range(48)
    ]
    fwsp_res = fwsp_calibrate_mixed_e8_checkpoint(
        bf16_teacher_path=w9_bf16,
        e8_student_path=w9_e8,
        dst_e8_path=w9_fwsp_e8,
        tok=tok,
        calib_batches=calib_batches,
        val_sft=buckets["val"],
        thresholds=thresh_1280,
        device=device,
        protected_rank=64,
        ridge=80.0,
    )

    drafter_res = distill_wave9_1b_matched_15m_drafter(
        teacher_1b_path=w9_bf16,
        train_tokens=train_tokens,
        buckets=buckets,
        w8_enc=w8_enc,
        device=device,
        steps=550,
        batch_size=8,
    )

    return {
        "curriculum_quarantine_audit": w8_audit,
        "bf16_lm_ppl": round(fin1b_lm, 3),
        "bf16_sft_ppl": round(fin1b_sft, 3),
        "bf16_spectral": sp1b,
        "bf16_collapse_free": not any(col1b.values()),
        "mixed_e8_qat": e8_qat_res,
        "fwsp_calibration": fwsp_res,
        "matched_15m_drafter": drafter_res,
    }


def run_wave10_512d_4way_router_ablation(
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    device: torch.device,
    steps: int = 2000,
) -> dict:
    """
    Deep `2,000`-Step `512D / 8-Layer` (`~89M` Params, `B=8, T=256` = `4.10M` token-steps/variant)
    4-Way Matched-Seed (`202610`) Polytope Router Scaling Ablation:
      1. `LinearSoftmaxTopK_NoPolytope` (standard `nn.Linear` MoE gate + standard aux loss)
      2. `ProductOfE8_4x8D_32D` (SM 12.0 Gosset `E_8^4` `.so`)
      3. `Leech24_FullShell196560_24D` (SM 12.0 `Λ_24` `196,560`-root `.so`)
      4. `ProductOfLeech_2x24D_48D` (SM 12.0 `Λ_24 ⊕ Λ_24` `38.6B`-cell `.so`)
    """
    print("\n=== [Wave 10A] Deep 2,000-Step 512D/8L (~89M Params) 4-Way Router Scaling Ablation ===", flush=True)
    ab_path = Path("benchmark_results/wave10_512d_router_scaling_ablation.json")
    results: dict = json.loads(ab_path.read_text(encoding="utf-8")) if ab_path.exists() else {}

    variants = [
        ("LinearSoftmaxTopK_NoPolytope", False, False, 1),
        ("ProductOfE8_4x8D_32D", True, False, 1),
        ("Leech24_FullShell196560_24D", True, True, 1),
        ("ProductOfLeech_2x24D_48D", True, True, 2),
    ]
    B, T = 8, 256

    for label, use_polytope, use_leech, n_sub in variants:
        if label in results:
            print(f"  [Skip cached {label}] {results[label]}", flush=True)
            continue
        torch.manual_seed(202610)
        torch.cuda.manual_seed_all(202610)
        model = IMFNextGenPolytopeLM(
            vocab_size=4096,
            d_model=512,
            num_layers=8,
            num_heads=8,
            num_experts=8,
            top_k=2,
            max_seq_len=256,
            use_nextgen_geometry=True,
            use_symplectic_clutch=True,
            use_block_diagonal_clutch=True,
            use_leech24_router=use_leech,
            leech_num_subspaces=n_sub,
        ).to(device)
        if not use_polytope:
            # Keep Cayley + DualVortex + JEPA identical; replace ONLY the router with standard Linear Softmax Top-K!
            for blk in model.layers:
                blk.use_debiased_e8 = False
                blk.use_leech24_router = False
                if hasattr(blk, "router"):
                    delattr(blk, "router")
                blk.baseline_gate = torch.nn.Linear(512, 8, bias=False).to(device)

        n_params = sum(p.numel() for p in model.parameters())
        opt = model.make_optimizer(lr_muon=0.006, lr_adamw=4.5e-4)
        g_rng = torch.Generator().manual_seed(9910)

        model.train()
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        expert_totals = torch.zeros(8, device=device)
        gate_hooks = []
        if not use_polytope:
            def _cnt_hk(_mod, _inp, out):
                with torch.no_grad():
                    _, tk = torch.topk(out, k=2, dim=-1)
                    expert_totals.add_(torch.bincount(tk.reshape(-1), minlength=8).float())

            for blk in model.layers:
                gate_hooks.append(blk.baseline_gate.register_forward_hook(_cnt_hk))

        for stp in range(1, steps + 1):
            lr_m = (stp / 100.0) if stp <= 100 else (0.12 + 0.88 * 0.5 * (1.0 + math.cos(math.pi * ((stp - 100) / (steps - 100)))))
            for pg in opt.param_groups:
                if pg.get("kind") == "muon":
                    pg["lr_muon"] = 0.006 * lr_m
                else:
                    pg["lr_adamw"] = 4.5e-4 * lr_m
                    if "lr" in pg:
                        pg["lr"] = 4.5e-4 * lr_m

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
                if use_polytope:
                    for blk in model.layers:
                        expert_totals += blk.router.last_expert_counts
            if use_polytope:
                model.update_router_biases(gamma=0.12)
            model.update_jepa_ema(tau=0.996)

            if stp % 500 == 0:
                print(f"    [{label} {stp:4d}/{steps}] loss={float(mt['total_loss'].item()):.4f}", flush=True)

        for gh in gate_hooks:
            gh.remove()
        torch.cuda.synchronize()
        elapsed = time.perf_counter() - t0
        tok_s = (steps * B * T) / elapsed

        val_ce, val_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=T)
        exp_mean = float(expert_totals.mean().item())
        exp_cv = float((expert_totals.std(unbiased=False).item()) / max(1e-6, exp_mean))

        model.eval()
        mon = SpectralMonitor(512)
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
            "token_steps": steps * B * T,
            "final_val_ce": round(val_ce, 4),
            "final_val_ppl": round(val_ppl, 2),
            "tok_per_s": round(tok_s, 1),
            "expert_load_cv": round(exp_cv, 4),
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "participation_ratio": round(float(sp["participation_ratio"]), 2),
            "top1_ratio": round(float(sp["top1_ratio"]), 4),
        }
        ab_path.write_text(json.dumps(results, indent=2) + "\n")
        print(f"  [✓ {label}] {results[label]}", flush=True)
        del model, opt
        gc.collect()
        torch.cuda.empty_cache()

    return results


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)

    spec_base = json.loads(Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8"))
    thresh_1280 = spec_base["clutch_1280d_1b"]["thresholds"]
    bench30 = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))

    lean_files = sorted(glob.glob("lean/IMF/*.lean") + glob.glob("lean/*.lean")[:12])
    ids = []
    for p in lean_files:
        ids.extend(tok.encode(Path(p).read_text(encoding="utf-8", errors="ignore") + "\n\n"))
    pca_batches = [torch.tensor(ids[i * 512 : (i + 1) * 512], dtype=torch.long, device=device).unsqueeze(0) for i in range(16)]

    out_path = Path("benchmark_results/wave9_10_overnight_eval.json")
    report: dict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    def _save() -> None:
        out_path.write_text(json.dumps(report, indent=2) + "\n")

    # 1. Wave 9: Deep 1.054B Maturation + Mixed-E8 QAT + FWSP + Wave-9-Matched 15.28M Drafter
    if "wave9_1b_training_and_fwsp" not in report:
        report["wave9_1b_training_and_fwsp"] = run_wave9_1b_maturation_qat_fwsp(
            tok, train_tokens, val_tokens, thresh_1280, device
        )
        _save()

    # 2. Wave 10A: Deep 2,000-Step 512D/8L (~89M Params) 4-Way Router Scaling Ablation
    if "wave10_512d_router_ablation" not in report:
        report["wave10_512d_router_ablation"] = run_wave10_512d_4way_router_ablation(
            train_tokens, val_tokens, device, steps=2000
        )
        _save()

    with tempfile.TemporaryDirectory() as tmpd:
        # 3. Unicode-Fixed + Drop0-Safe `LeanBench-30` on `381M` Wave 8 (BF16 & Mixed-E8)
        if "leanbench_30_wave8_381m_unicode_fixed" not in report:
            print("\n=== [Wave 10B.1] Evaluating Unicode-Fixed Prover on 381M Wave 8 BF16 & Mixed-E8 ===", flush=True)
            db_a = CognitiveStateStore(db_path=f"{tmpd}/d_381_bf16.db")
            m_a = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf", device=device)
            res_a = CompilerGuidedLean4Prover(m_a, tok, device).prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db_a)
            del m_a
            torch.cuda.empty_cache()

            db_b = CognitiveStateStore(db_path=f"{tmpd}/d_381_e8.db")
            m_b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf", device=device)
            res_b = CompilerGuidedLean4Prover(m_b, tok, device).prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db_b)
            del m_b
            torch.cuda.empty_cache()

            report["leanbench_30_wave8_381m_unicode_fixed"] = {
                "381m_wave8_bf16": {**res_a, "dune_valid_derived_nodes": len(db_a.get_valid_memories(kind="DERIVED"))},
                "381m_wave8_mixed_e8": {**res_b, "dune_valid_derived_nodes": len(db_b.get_valid_memories(kind="DERIVED"))},
            }
            _save()
            print("[✓ 381M Unicode-Fixed LeanBench-30]", json.dumps(report["leanbench_30_wave8_381m_unicode_fixed"]), flush=True)

        # 4. Evaluate `1.054B` Wave 9 BF16 (`imf_nextgen_clutch_1b_wave9_sft.imf`)
        if "eval_1b_wave9_bf16" not in report:
            print("\n=== [Wave 10B.2] Evaluating 1.054B Wave 9 BF16 ===", flush=True)
            db_1b = CognitiveStateStore(db_path=f"{tmpd}/d_1b_bf16.db")
            m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf", device=device)
            lean_1b = CompilerGuidedLean4Prover(m1b, tok, device).prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db_1b)
            report["eval_1b_wave9_bf16"] = {
                "leanbench_30": {**lean_1b, "dune_valid_derived_nodes": len(db_1b.get_valid_memories(kind="DERIVED"))},
                "python15_greedy": eval_python_suite(m1b, tok, device, best_of_n=1),
                "python15_pass_at_4": eval_python_suite(m1b, tok, device, best_of_n=4),
                **eval_strict_mbpp_25(m1b, tok, device),
                **eval_strict_gsm8k_20_pal(m1b, tok, device),
                "humaneval_164": eval_humaneval_164_closed_loop_doctest(m1b, tok, device, n_candidates=4),
                **eval_lean4_long(m1b, tok, device, T=512),
                "spectral_pca_pooled": pooled_pca_audit(m1b, pca_batches, thresh_1280),
            }
            _save()
            print("[✓ 1.054B Wave 9 BF16]", json.dumps(report["eval_1b_wave9_bf16"]), flush=True)
            del m1b
            gc.collect()
            torch.cuda.empty_cache()

        # 5. Evaluate `1.054B` Wave 9 FWSP Mixed-E8 + Wave-9-Matched `15.28M` Mixed-E8 (`379.51 MiB` VRAM)
        if "eval_1b_wave9_fwsp_mixed_e8_coprocessor" not in report:
            print("\n=== [Wave 10B.3] Evaluating 1.054B Wave 9 FWSP Mixed-E8 + 15.28M Coprocessor (`379.51 MiB`) ===", flush=True)
            db_1be = CognitiveStateStore(db_path=f"{tmpd}/d_1b_e8.db")
            mem0 = torch.cuda.memory_allocated()
            t1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf", device=device)
            v_t = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
            mem_d = torch.cuda.memory_allocated()
            d15 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_1b_wave9_mixed_e8.imf", device=device)
            v_d = (torch.cuda.memory_allocated() - mem_d) / (1024 * 1024)

            lean_1be = CompilerGuidedLean4Prover(t1b, tok, device).prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db_1be)
            report["eval_1b_wave9_fwsp_mixed_e8_coprocessor"] = {
                "dual_coprocessor_vram_mib": round(v_t + v_d, 2),
                **benchmark_cudagraph_coprocessor(t1b, d15, tok, device),
                "leanbench_30": {**lean_1be, "dune_valid_derived_nodes": len(db_1be.get_valid_memories(kind="DERIVED"))},
                "python15_greedy": eval_python_suite(t1b, tok, device, drafter=d15, best_of_n=1),
                "python15_pass_at_4": eval_python_suite(t1b, tok, device, drafter=d15, best_of_n=4),
                **eval_strict_mbpp_25(t1b, tok, device),
                **eval_strict_gsm8k_20_pal(t1b, tok, device),
                "humaneval_164": eval_humaneval_164_closed_loop_doctest(t1b, tok, device, n_candidates=4),
                **eval_lean4_long(t1b, tok, device, T=512),
                "spectral_pca_pooled": pooled_pca_audit(t1b, pca_batches, thresh_1280),
                **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf"),
            }
            _save()
            print("[✓ 1.054B Wave 9 FWSP Mixed-E8]", json.dumps(report["eval_1b_wave9_fwsp_mixed_e8_coprocessor"]), flush=True)
            del t1b, d15
            gc.collect()
            torch.cuda.empty_cache()

    print("\n[OVERNIGHT WAVES 9 & 10 COMPLETE]", json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
