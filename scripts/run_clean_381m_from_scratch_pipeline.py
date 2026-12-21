#!/usr/bin/env python3
"""
scripts/run_clean_381m_from_scratch_pipeline.py
===============================================
Phase 1 Full-Horizon Clean From-Scratch `381M` (`768D/12L`, `8` experts, `top_k=2`) Pretraining,
Quarantined SFT + Zero-`<unk>` `STaR`, `2.67 bpw` Two-Shell `Λ_24`-PLQ + FWSP Export, and
Head-to-Head Benchmark vs. Legacy `wave11_sft.imf` & `wave12_fwsp_leech24.imf`.

Incorporates every verified architectural & diagnostic fix from Phases 2, 3, and 4:
  1. `IMFNextGenPolytopeLM._init_weights` (`N(0, 0.02)` on `nn.Embedding`/`nn.Linear`,
     `0.02 / sqrt(2 * num_layers)` on `blk.o_proj` and expert `w_down`, preserving tied
     `self.lm_head.weight = self.tok_embed.weight`) + hard step-2 `[0.9 * ln(V), 1.5 * ln(V)]`
     train CE assertion (`[7.4859, 12.4765]` for `V = 4096`).
  2. Zero-mean `update_expert_biases` (`expert_bias.sub_(expert_bias.mean()).clamp_(-8, 8)`).
  3. Phase-2 winner: unmodified `BlackwellDualVortexRMSNorm` (`norm2` uncentred, `alpha = 0.0`),
     plus `SpectralMonitor` isotropy regularisation (`isotropy_weight = 0.15` during SFT + STaR).
  4. Phase-4 mandatory pre-export gate (`audit_router_and_init_gate(raise_on_fail=True)`):
     enforces `tok_embed_std <= 0.25`, `upstream_h_moe_cos < 0.90`, `active_experts > 2`,
     `modal_pair_token_share < 0.90`, and `raw_logit_token_std_mean >= 0.03` across ALL 12 layers
     before exporting ANY clean `.imf` container!
  5. Writes strictly to NEW checkpoint paths (NEVER overwriting legacy `wave11_sft.imf` or
     `wave12_fwsp_leech24.imf`):
       - `checkpoints/imf_nextgen_clutch_768d_clean_pretrain.imf`
       - `checkpoints/imf_nextgen_clutch_768d_clean_sft.imf`
       - `checkpoints/imf_nextgen_clutch_768d_clean_leech24.imf`
       - `checkpoints/imf_nextgen_clutch_768d_clean_fwsp_leech24.imf`
  6. Benchmarks `381M` Clean BF16 & Clean `2.67 bpw` FWSP-`Λ_24` head-to-head against legacy
     `wave11_sft.imf` and `wave12_fwsp_leech24.imf` on:
       - `--router-gate` (`tok_embed_std`, `active_experts`, `modal_pair_token_share`,
         `raw_logit_token_std_mean`, `upstream_h_moe_cos` across `L0..L11`),
       - `LM Val PPL` (`T = 512`), `SFT Val PPL` (`buckets["val"]`), `SpectralMonitor` `effective_rank`,
       - Quarantined `HumanEval-164` (`0/164` overlap), `MBPP-25` (`0/25` overlap), `Python-15`,
         `GSM8K-20` PAL (`0/20` overlap), `LeanBench-30` (`0/30` overlap), and `LeanBench-100`
         (`0/100` overlap: pure unassisted neural `pass@1` & `pass@4` + hybrid closed-loop).
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.clutch_inspector import audit_router_and_init_gate
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.cognitive_state_store import CognitiveStateStore
from imf.lean4_interactive_prover import CompilerGuidedLean4Prover
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import check_collapse
from imf.triton_leech24_linear import export_model_to_leech24_imf, load_leech24_imf_checkpoint
from scripts.eval_all_8_upgrades import eval_python_suite
from scripts.eval_wave2_humaneval_gsm8k_1b import (
    eval_humaneval_164,
    eval_strict_gsm8k_20_pal,
    eval_strict_mbpp_25,
)
from scripts.run_all_8_clutch_upgrades import set_model_rope_base
from scripts.run_proper_381m_pipeline import (
    build_full_untruncated_corpus,
    eval_lm_ppl,
    eval_sft_loss,
    save_imf_atomic,
)
from scripts.run_wave2_1b_and_pal import _encode_pair, build_strict_holdout_buckets
from scripts.run_wave3_isotropy_corpus_drafter import (
    harvest_quarantined_python_functions,
    measure_pooled_spectral,
    synthesize_verified_word_problem_pal_curriculum,
)
from scripts.run_wave5_prover_slerp_drafter import harvest_dual_format_signature_pairs
from scripts.run_wave8_product_leech_prover_doctest_audit import (
    harvest_wave8_doctest_and_repair_curriculum,
)
from scripts.run_wave11_star_leanbench100_leech24_plq import _measure_model_vram_and_tok_s
from scripts.run_wave12_mathlib_moe_1b_agentbench import (
    build_round2_star_traces,
    fwsp_calibrate_leech24_checkpoint,
)
from train_nextgen_polytope_lm import _stratified_chunk_split


CLEAN_PRETRAIN_IMF = Path("checkpoints/imf_nextgen_clutch_768d_clean_pretrain.imf")
CLEAN_PRETRAIN_RESUME = Path("checkpoints/imf_nextgen_clutch_768d_clean_pretrain_resume.pt")
CLEAN_SFT_IMF = Path("checkpoints/imf_nextgen_clutch_768d_clean_sft.imf")
CLEAN_LEECH24_RAW_IMF = Path("checkpoints/imf_nextgen_clutch_768d_clean_leech24.imf")
CLEAN_FWSP_LEECH24_IMF = Path("checkpoints/imf_nextgen_clutch_768d_clean_fwsp_leech24.imf")

LEGACY_W11_BF16_IMF = Path("checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf")
LEGACY_W12_LEECH24_IMF = Path("checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf")


def stage1_clean_pretrain(
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    vocab_size: int,
    device: torch.device,
    pretrain_steps: int = 5000,
    batch_size: int = 12,
    seq_len: int = 512,
    seed: int = 202612,
) -> Dict[str, object]:
    """
    Stage 1: Clean from-scratch `381M` (`768D/12L`) full-corpus `T = 512` pretraining
    (`5,000` steps @ `B=12, T=512` = `30,720,000` token-steps) under `_init_weights`,
    zero-mean `update_expert_biases`, unmodified `BlackwellDualVortexRMSNorm`, hard step-2
    `[0.9 ln V, 1.5 ln V]` CE assertion, crash-safe resume every `500` steps, and mandatory
    `audit_router_and_init_gate(raise_on_fail=True)` before saving `CLEAN_PRETRAIN_IMF`.
    """
    if CLEAN_PRETRAIN_IMF.exists() and not CLEAN_PRETRAIN_RESUME.exists():
        print(f"[Stage 1] Found completed clean pretrain checkpoint: {CLEAN_PRETRAIN_IMF}", flush=True)
        m_chk = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_PRETRAIN_IMF), device=device)
        rg = audit_router_and_init_gate(m_chk, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
        val_ce, val_ppl = eval_lm_ppl(m_chk, val_tokens, device, seq_len=seq_len)
        del m_chk
        torch.cuda.empty_cache()
        return {
            "status": "loaded_existing",
            "checkpoint": str(CLEAN_PRETRAIN_IMF),
            "val_lm_ce": round(val_ce, 4),
            "val_lm_ppl": round(val_ppl, 4),
            "router_gate": rg["summary"],
            "tok_embed_std": rg["tok_embed_std"],
        }

    print(
        f"\n=== [Phase 1 / Stage 1] Clean From-Scratch 381M Pretraining "
        f"({pretrain_steps} steps @ B={batch_size}, T={seq_len} = {pretrain_steps * batch_size * seq_len:,} tokens) ===",
        flush=True,
    )
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    model = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=768,
        num_layers=12,
        num_heads=8,
        num_experts=8,
        top_k=2,
        max_seq_len=seq_len,
        use_nextgen_geometry=True,
        jepa_weight=0.05,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    model.gradient_checkpointing = False
    model.isotropy_weight = 0.05

    lr_muon_base = 0.0033
    lr_adamw_base = 3.0e-4
    warmup = 200
    opt = model.make_optimizer(lr_muon=lr_muon_base, lr_adamw=lr_adamw_base)

    log_v = math.log(float(vocab_size))
    lo_step2 = 0.9 * log_v
    hi_step2 = 1.5 * log_v

    start_step = 1
    best_val_ce = 1e9
    step1_ce = 0.0
    step2_ce = 0.0
    history: List[Dict[str, object]] = []

    if CLEAN_PRETRAIN_RESUME.exists():
        saved = torch.load(CLEAN_PRETRAIN_RESUME, map_location=device, weights_only=False)
        model.load_state_dict(saved["model"])
        opt.load_state_dict(saved["opt"])
        start_step = int(saved["step"]) + 1
        best_val_ce = float(saved["best_val_ce"])
        step1_ce = float(saved.get("step1_ce", 0.0))
        step2_ce = float(saved.get("step2_ce", 0.0))
        history = list(saved.get("history", []))
        print(f"[*] Resumed clean Stage 1 from step {start_step - 1} (best_val_ce={best_val_ce:.4f})", flush=True)

    batch_gen = torch.Generator(device="cpu").manual_seed(seed + 777)
    if start_step > 1:
        for _ in range(start_step - 1):
            _ = torch.randint(0, train_tokens.numel() - seq_len - 1, (batch_size,), generator=batch_gen)

    t0 = time.perf_counter()
    high = train_tokens.numel() - seq_len - 1
    model.train()

    for step in range(start_step, pretrain_steps + 1):
        if step <= warmup:
            lr_m = step / float(warmup)
        else:
            prog = (step - warmup) / max(1, pretrain_steps - warmup)
            lr_m = 0.12 + 0.88 * 0.5 * (1.0 + math.cos(math.pi * prog))
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = lr_muon_base * lr_m
            else:
                pg["lr_adamw"] = lr_adamw_base * lr_m
                if "lr" in pg:
                    pg["lr"] = lr_adamw_base * lr_m

        ix = torch.randint(0, high, (batch_size,), generator=batch_gen)
        xb = torch.stack([train_tokens[i : i + seq_len] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + seq_len + 1] for i in ix]).to(device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _, mt = model(xb, targets=yb)
            tot_loss = mt["total_loss"] + model.isotropy_weight * mt["isotropy_loss"]
        cur_ce = float(mt["ce_loss"].detach().item())

        if step == 1:
            step1_ce = round(cur_ce, 4)
        elif step == 2:
            step2_ce = round(cur_ce, 4)
            if not (lo_step2 <= cur_ce <= hi_step2):
                raise AssertionError(
                    f"[Clean 381M Stage 1] Step-2 CE={cur_ce:.4f} outside [{lo_step2:.4f}, {hi_step2:.4f}]!"
                )
            print(
                f"  [Step-2 Init Gate PASS] step1_ce={step1_ce:.4f} step2_ce={step2_ce:.4f} "
                f"(expected band [{lo_step2:.4f}, {hi_step2:.4f}], ln(V)={log_v:.4f})",
                flush=True,
            )

        tot_loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        model.update_router_biases(gamma=0.12)
        model.update_jepa_ema(tau=0.995)

        if step % 500 == 0 or step == pretrain_steps:
            val_ce, val_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
            rg = audit_router_and_init_gate(model, probe_n=4096, seq_len=128, raise_on_fail=False, device=device)
            elapsed = time.perf_counter() - t0
            tps = ((step - start_step + 1) * batch_size * seq_len) / max(elapsed, 1e-6)
            improved = (val_ce < best_val_ce) and bool(rg["passed"])
            if improved:
                best_val_ce = val_ce
                cfg_p = {
                    "architecture": "IMFNextGenPolytopeLM",
                    "d_model": 768,
                    "num_layers": 12,
                    "num_heads": 8,
                    "num_experts": 8,
                    "top_k": 2,
                    "vocab_size": vocab_size,
                    "max_seq_len": seq_len,
                    "use_symplectic_clutch": True,
                    "use_block_diagonal_clutch": True,
                    "clean_from_scratch": True,
                    "stage": "clean_stage1_pretrain_381m",
                    "step": step,
                    "val_ppl": round(val_ppl, 4),
                    "router_gate_passed": True,
                }
                save_imf_atomic(model, CLEAN_PRETRAIN_IMF, cfg_p)

            rec = {
                "step": step,
                "val_lm_ce": round(val_ce, 4),
                "val_lm_ppl": round(val_ppl, 4),
                "tok_s": round(tps, 1),
                "router_gate_passed": bool(rg["passed"]),
                "min_active_experts": rg["summary"]["min_active_experts"],
                "max_modal_pair_share": rg["summary"]["max_modal_pair_token_share"],
                "min_raw_logit_std": rg["summary"]["min_raw_logit_token_std_mean"],
                "max_upstream_h_moe_cos": rg["summary"]["max_upstream_h_moe_cos"],
                "tok_embed_std": rg["tok_embed_std"],
            }
            history.append(rec)
            tmp_res = CLEAN_PRETRAIN_RESUME.with_suffix(".pt.tmp")
            torch.save(
                {
                    "model": model.state_dict(),
                    "opt": opt.state_dict(),
                    "step": step,
                    "best_val_ce": best_val_ce,
                    "step1_ce": step1_ce,
                    "step2_ce": step2_ce,
                    "history": history,
                },
                tmp_res,
            )
            os.replace(tmp_res, CLEAN_PRETRAIN_RESUME)
            print(
                f"  [Stage 1 step {step:4d}/{pretrain_steps}] val_ppl={val_ppl:.4f} (ce={val_ce:.4f}) | "
                f"gate={'PASS' if rg['passed'] else 'FAIL'} (act>={rg['summary']['min_active_experts']}/8, "
                f"max_cos={rg['summary']['max_upstream_h_moe_cos']:.4f}, emb_std={rg['tok_embed_std']:.4f}) | "
                f"{tps:,.0f} tok/s {'*BEST*' if improved else ''}",
                flush=True,
            )
            model.train()

    del opt, model
    gc.collect()
    torch.cuda.empty_cache()

    # Final hard verification on saved best Stage-1 checkpoint before removing resume state
    m_best = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_PRETRAIN_IMF), device=device)
    rg_final = audit_router_and_init_gate(m_best, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
    final_ce, final_ppl = eval_lm_ppl(m_best, val_tokens, device, seq_len=seq_len)
    del m_best
    torch.cuda.empty_cache()
    if CLEAN_PRETRAIN_RESUME.exists():
        CLEAN_PRETRAIN_RESUME.unlink()

    return {
        "status": "trained_from_scratch",
        "checkpoint": str(CLEAN_PRETRAIN_IMF),
        "pretrain_steps": pretrain_steps,
        "token_steps": pretrain_steps * batch_size * seq_len,
        "step1_train_ce": step1_ce,
        "step2_train_ce": step2_ce,
        "step2_log_v_band": [round(lo_step2, 4), round(hi_step2, 4)],
        "best_val_lm_ce": round(final_ce, 4),
        "best_val_lm_ppl": round(final_ppl, 4),
        "tok_embed_std": rg_final["tok_embed_std"],
        "router_gate_summary": rg_final["summary"],
        "history": history,
    }


def stage2_clean_sft_and_star(
    tok: CodeBPETokenizer,
    val_tokens: torch.Tensor,
    thresh_768: dict,
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    device: torch.device,
    sft_steps: int = 1800,
    batch_size: int = 12,
    seq_len: int = 512,
) -> Dict[str, object]:
    """
    Stage 2: Quarantined response-masked SFT + Doctest/PAL/Signature + `638` zero-`<unk>` `STaR`
    distillation (`0%` overlap with `HumanEval-164`, `MBPP-25`, `GSM8K-20`, `LeanBench-30`, and
    `LeanBench-100`), NTK-RoPE `rope_base = 50,000` (`max_seq_len = 2048`), `SpectralMonitor`
    `check_collapse()` gate, and mandatory `audit_router_and_init_gate(raise_on_fail=True)` before
    saving `CLEAN_SFT_IMF`.
    """
    if CLEAN_SFT_IMF.exists():
        print(f"[Stage 2] Found completed clean SFT+STaR checkpoint: {CLEAN_SFT_IMF}", flush=True)
        m_s = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_SFT_IMF), device=device)
        rg = audit_router_and_init_gate(m_s, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
        buckets = build_strict_holdout_buckets(tok, seq_len=seq_len)
        _, lm_ppl = eval_lm_ppl(m_s, val_tokens, device, seq_len=seq_len)
        _, sft_ppl = eval_sft_loss(m_s, buckets["val"], device)
        sp = measure_pooled_spectral(m_s, val_tokens, device)
        del m_s
        torch.cuda.empty_cache()
        return {
            "status": "loaded_existing",
            "checkpoint": str(CLEAN_SFT_IMF),
            "val_lm_ppl": round(lm_ppl, 4),
            "val_sft_ppl": round(sft_ppl, 4),
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "router_gate_summary": rg["summary"],
            "tok_embed_std": rg["tok_embed_std"],
        }

    print(
        f"\n=== [Phase 1 / Stage 2] Clean Quarantined SFT + Zero-<unk> STaR ({sft_steps} steps @ B={batch_size}, T={seq_len}) ===",
        flush=True,
    )
    buckets = build_strict_holdout_buckets(tok, seq_len=seq_len)
    w8_pairs, w8_audit = harvest_wave8_doctest_and_repair_curriculum()
    py_extra = harvest_quarantined_python_functions()
    sig_pairs = harvest_dual_format_signature_pairs()
    pal_extra = synthesize_verified_word_problem_pal_curriculum(n_problems=2400)
    star_pairs, star_audit = build_round2_star_traces(bench30, bench100, tok, device)

    w8_enc = [ep for q, a in w8_pairs if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]
    py_enc = [ep for q, a in (py_extra + sig_pairs) if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]
    pal_enc = [ep for q, a in pal_extra if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]
    star_enc = [ep for q, a in star_pairs if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]

    code_pool = buckets["code"] + py_enc + w8_enc
    pal_pool = buckets["math_pal"] + pal_enc
    lean_pool = buckets["lean_instr"] + (star_enc * 3)
    gen_pool = buckets["general"] if buckets.get("general") else buckets["code"]

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_PRETRAIN_IMF), device="cpu").float().to(device)
    set_model_rope_base(model, rope_base=50000.0, max_seq_len=2048)
    model.isotropy_weight = 0.15

    lr_muon_sft = 0.0018
    lr_adamw_sft = 1.5e-4
    warmup_sft = 120
    opt = model.make_optimizer(lr_muon=lr_muon_sft, lr_adamw=lr_adamw_sft)

    init_sft_ce, init_sft_ppl = eval_sft_loss(model, buckets["val"], device)
    best_sft_ce = 1e9
    best_state = None
    history_sft: List[Dict[str, object]] = []
    rng = random.Random(202613)

    print(
        f"  Pools: code={len(code_pool):,}, pal={len(pal_pool):,}, lean+STaR={len(lean_pool):,} "
        f"(star_enc={len(star_enc)}), val={len(buckets['val']):,} | init_sft_ppl={init_sft_ppl:.3f}",
        flush=True,
    )

    model.train()
    for stp in range(1, sft_steps + 1):
        lr_m = (
            (stp / float(warmup_sft))
            if stp <= warmup_sft
            else (0.10 + 0.90 * 0.5 * (1.0 + math.cos(math.pi * ((stp - warmup_sft) / max(1, sft_steps - warmup_sft)))))
        )
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = lr_muon_sft * lr_m
            else:
                pg["lr_adamw"] = lr_adamw_sft * lr_m
                if "lr" in pg:
                    pg["lr"] = lr_adamw_sft * lr_m

        # Stratified multi-domain batching: 6 code/doctest, 3 math PAL, 3 Lean+STaR = 12
        n_code = max(1, batch_size // 2)
        n_pal = max(1, (batch_size - n_code) // 2)
        n_lean = max(1, batch_size - n_code - n_pal)
        batch = (
            [code_pool[rng.randrange(len(code_pool))] for _ in range(n_code)]
            + [pal_pool[rng.randrange(len(pal_pool))] for _ in range(n_pal)]
            + [lean_pool[rng.randrange(len(lean_pool))] for _ in range(n_lean)]
        )[:batch_size]

        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            lg, mt = model(xb)
            ce = blackwell_cross_entropy(lg, yb, ignore_index=-100)
            loss = ce + mt["aux_loss"] + model.isotropy_weight * mt["isotropy_loss"]
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        model.update_router_biases(gamma=0.08)

        if stp % 300 == 0 or stp == sft_steps:
            s_ce, s_ppl = eval_sft_loss(model, buckets["val"], device)
            l_ce, l_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
            rg = audit_router_and_init_gate(model, probe_n=4096, seq_len=128, raise_on_fail=False, device=device)
            improved = (s_ce < best_sft_ce) and bool(rg["passed"])
            if improved:
                best_sft_ce = s_ce
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            rec = {
                "step": stp,
                "sft_val_ce": round(s_ce, 4),
                "sft_val_ppl": round(s_ppl, 4),
                "lm_val_ppl": round(l_ppl, 4),
                "router_gate_passed": bool(rg["passed"]),
                "min_active_experts": rg["summary"]["min_active_experts"],
                "max_modal_pair_share": rg["summary"]["max_modal_pair_token_share"],
                "min_raw_logit_std": rg["summary"]["min_raw_logit_token_std_mean"],
                "max_upstream_h_moe_cos": rg["summary"]["max_upstream_h_moe_cos"],
                "tok_embed_std": rg["tok_embed_std"],
            }
            history_sft.append(rec)
            print(
                f"  [Stage 2 step {stp:4d}/{sft_steps}] sft_ppl={s_ppl:.4f} lm_ppl={l_ppl:.4f} | "
                f"gate={'PASS' if rg['passed'] else 'FAIL'} (act>={rg['summary']['min_active_experts']}/8, "
                f"max_cos={rg['summary']['max_upstream_h_moe_cos']:.4f}, emb_std={rg['tok_embed_std']:.4f}) "
                f"{'*BEST*' if improved else ''}",
                flush=True,
            )
            model.train()

    del opt
    if best_state is not None:
        model.load_state_dict(best_state)
        model.lm_head.weight = model.tok_embed.weight
    del best_state
    gc.collect()
    torch.cuda.empty_cache()

    # Enforce BOTH Phase-4 Router & Init Gate (`raise_on_fail=True`) AND `SpectralMonitor` collapse gate before export!
    rg_final = audit_router_and_init_gate(model, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
    sp = measure_pooled_spectral(model, val_tokens, device)
    col = check_collapse({k: sp[k] for k in thresh_768}, thresh_768)
    assert not any(col.values()), f"SpectralMonitor blocked collapse on Clean 381M SFT: {col}"

    _, final_lm_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
    _, final_sft_ppl = eval_sft_loss(model, buckets["val"], device)

    cfg_sft = {
        "architecture": "IMFNextGenPolytopeLM",
        "d_model": 768,
        "num_layers": 12,
        "num_heads": 8,
        "num_experts": 8,
        "top_k": 2,
        "vocab_size": model.vocab_size,
        "max_seq_len": 2048,
        "rope_base": 50000.0,
        "use_symplectic_clutch": True,
        "use_block_diagonal_clutch": True,
        "lean4_ascii_bridge": True,
        "clean_from_scratch": True,
        "stage": "clean_stage2_sft_star_381m",
        "lm_val_ppl": round(final_lm_ppl, 4),
        "sft_val_ppl": round(final_sft_ppl, 4),
        "router_gate_passed": True,
    }
    save_imf_atomic(model, CLEAN_SFT_IMF, cfg_sft)
    del model
    gc.collect()
    torch.cuda.empty_cache()

    return {
        "status": "trained",
        "checkpoint": str(CLEAN_SFT_IMF),
        "sft_steps": sft_steps,
        "w8_quarantine_audit": w8_audit,
        "star_audit": star_audit,
        "val_lm_ppl": round(final_lm_ppl, 4),
        "val_sft_ppl": round(final_sft_ppl, 4),
        "spectral_monitor": {
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "participation_ratio": round(float(sp["participation_ratio"]), 2),
            "top1_ratio": round(float(sp["top1_ratio"]), 4),
            "collapse_free": True,
        },
        "tok_embed_std": rg_final["tok_embed_std"],
        "router_gate_summary": rg_final["summary"],
        "history": history_sft,
    }


def stage3_clean_leech24_plq_export(
    tok: CodeBPETokenizer,
    device: torch.device,
) -> Dict[str, object]:
    """
    Stage 3: Post-training `2.67 bpw` Two-Shell `Λ_24`-PLQ (`uint64`) Block-24 Cholesky GPTQ +
    forward-only FWSP `OrthGate` & readout alignment (`zero` backprop), enforcing
    `audit_router_and_init_gate(raise_on_fail=True)` on the reloaded quantized `2.67 bpw` model!
    """
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    rng_cal = random.Random(202626)
    cal_pool = buckets["code"] + buckets["math_pal"] + buckets["lean_instr"]
    rng_cal.shuffle(cal_pool)
    cal_rows = []
    for x_seq, _ in cal_pool:
        if len(x_seq) >= 256:
            cal_rows.append(x_seq[:256])
        if len(cal_rows) >= 64:
            break
    cal_ids = torch.tensor(cal_rows, dtype=torch.long, device=device)
    calib_batches = [cal_ids[i : i + 8].cpu() for i in range(0, cal_ids.size(0), 8)]

    if not CLEAN_LEECH24_RAW_IMF.exists():
        print(f"\n=== [Phase 1 / Stage 3a] Exporting Clean 381M Two-Shell Λ_24-PLQ (2.67 bpw GPTQ) ===", flush=True)
        m_clean = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_SFT_IMF), device=device)
        cfg_l24 = {
            "architecture": "IMFNextGenPolytopeLM",
            "d_model": 768,
            "num_layers": 12,
            "num_heads": 8,
            "num_experts": 8,
            "top_k": 2,
            "vocab_size": m_clean.vocab_size,
            "max_seq_len": 2048,
            "rope_base": 50000.0,
            "use_symplectic_clutch": True,
            "use_block_diagonal_clutch": True,
            "lean4_ascii_bridge": True,
            "clean_from_scratch": True,
            "stage": "clean_leech24_gptq_381m",
        }
        raw_meta = export_model_to_leech24_imf(
            m_clean,
            CLEAN_LEECH24_RAW_IMF,
            cfg_l24,
            calibration_input_ids=cal_ids,
            batch_size=8,
            omp_iters=2,
        )
        del m_clean
        gc.collect()
        torch.cuda.empty_cache()
    else:
        raw_meta = {
            "path": str(CLEAN_LEECH24_RAW_IMF),
            "disk_mb": round(CLEAN_LEECH24_RAW_IMF.stat().st_size / (1024.0 * 1024.0), 2),
            "status": "loaded_existing",
        }

    if not CLEAN_FWSP_LEECH24_IMF.exists():
        fwsp_meta = fwsp_calibrate_leech24_checkpoint(
            bf16_teacher_path=CLEAN_SFT_IMF,
            l24_student_path=CLEAN_LEECH24_RAW_IMF,
            dst_l24_path=CLEAN_FWSP_LEECH24_IMF,
            calib_batches=calib_batches,
            val_sft=buckets["val"],
            device=device,
            protected_rank=48,
            ridge=40.0,
        )
    else:
        fwsp_meta = {
            "path": str(CLEAN_FWSP_LEECH24_IMF),
            "disk_mb": round(CLEAN_FWSP_LEECH24_IMF.stat().st_size / (1024.0 * 1024.0), 2),
            "status": "loaded_existing",
        }

    # Verify reloaded `2.67 bpw` FWSP-Leech24 checkpoint passes `--router-gate` (`raise_on_fail=True`)!
    m_l24 = load_leech24_imf_checkpoint(CLEAN_FWSP_LEECH24_IMF, device=device)
    rg_l24 = audit_router_and_init_gate(m_l24, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
    del m_l24
    gc.collect()
    torch.cuda.empty_cache()

    return {
        "raw_leech24_gptq": raw_meta,
        "fwsp_leech24": fwsp_meta,
        "reloaded_router_gate_passed": rg_l24["passed"],
        "reloaded_router_gate_summary": rg_l24["summary"],
        "reloaded_tok_embed_std": rg_l24["tok_embed_std"],
    }


def stage4_head_to_head_benchmark(
    tok: CodeBPETokenizer,
    val_tokens: torch.Tensor,
    thresh_768: dict,
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    device: torch.device,
    existing_evals: Dict[str, object],
    save_cb,
) -> Dict[str, object]:
    """
    Head-to-head evaluation on identical held-out tokens and quarantined suites (`0%` overlap):
      1. `clean_381m_bf16` (`checkpoints/imf_nextgen_clutch_768d_clean_sft.imf`)
      2. `clean_381m_fwsp_leech24_2_67bpw` (`checkpoints/imf_nextgen_clutch_768d_clean_fwsp_leech24.imf`)
      3. `legacy_381m_wave11_bf16` (`checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf`)
      4. `legacy_381m_wave12_fwsp_leech24_2_67bpw` (`checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf`)
    """
    print("\n=== [Phase 1 / Stage 4] Head-to-Head Benchmark: Clean 381M vs. Legacy Wave 11/12 ===", flush=True)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    out_evals = dict(existing_evals)

    specs = [
        ("clean_381m_bf16", CLEAN_SFT_IMF, 16.0, False),
        ("clean_381m_fwsp_leech24_2_67bpw", CLEAN_FWSP_LEECH24_IMF, 2.67, True),
        ("legacy_381m_wave11_bf16", LEGACY_W11_BF16_IMF, 16.0, False),
        ("legacy_381m_wave12_fwsp_leech24_2_67bpw", LEGACY_W12_LEECH24_IMF, 2.67, True),
    ]

    with tempfile.TemporaryDirectory() as tmpd:
        for idx_m, (label, ckpt_p, bpw, is_l24) in enumerate(specs):
            if label in out_evals:
                print(f"  [*] Skipping already-evaluated `{label}`", flush=True)
                continue
            if not ckpt_p.exists():
                print(f"  [!] Missing checkpoint `{ckpt_p}`, skipping `{label}`", flush=True)
                continue

            print(f"\n  -> Evaluating `{label}` ({ckpt_p})...", flush=True)
            t_m = time.perf_counter()
            m_ev = (
                load_leech24_imf_checkpoint(ckpt_p, device=device)
                if is_l24
                else IMFNextGenPolytopeLM.from_imf_checkpoint(str(ckpt_p), device=device)
            )
            m_ev.eval()

            rg = audit_router_and_init_gate(m_ev, probe_n=4096, seq_len=128, raise_on_fail=False, device=device)
            vram_mib, tok_s = _measure_model_vram_and_tok_s(m_ev, device, gen_tokens=64)
            lm_ce, lm_ppl = eval_lm_ppl(m_ev, val_tokens, device, seq_len=512)
            sft_ce, sft_ppl = eval_sft_loss(m_ev, buckets["val"], device)
            sp = measure_pooled_spectral(m_ev, val_tokens, device)
            col = check_collapse({k: sp[k] for k in thresh_768}, thresh_768)

            py15_g = eval_python_suite(m_ev, tok, device, best_of_n=1)
            py15_b4 = eval_python_suite(m_ev, tok, device, best_of_n=4)
            he164 = eval_humaneval_164(m_ev, tok, device, n_samples=4)
            mbpp25 = eval_strict_mbpp_25(m_ev, tok, device)
            gsm20 = eval_strict_gsm8k_20_pal(m_ev, tok, device)

            db30 = CognitiveStateStore(db_path=f"{tmpd}/d30_{idx_m}.db")
            db100 = CognitiveStateStore(db_path=f"{tmpd}/d100_{idx_m}.db")
            prover = CompilerGuidedLean4Prover(m_ev, tok, device)
            r30 = prover.prove_benchmark(
                bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db30
            )
            r100 = prover.prove_benchmark(
                bench100, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db100
            )
            r30_clean = {k: v for k, v in r30.items() if k != "verified_proofs_by_id"}
            r100_clean = {k: v for k, v in r100.items() if k != "verified_proofs_by_id"}

            out_evals[label] = {
                "checkpoint": str(ckpt_p),
                "bits_per_linear_weight": bpw,
                "disk_mb": round(ckpt_p.stat().st_size / (1024.0 * 1024.0), 2),
                "model_vram_mib": vram_mib,
                "b1_decode_tok_s": tok_s,
                "lm_val_ce": round(lm_ce, 4),
                "lm_val_ppl": round(lm_ppl, 4),
                "sft_val_ce": round(sft_ce, 4),
                "sft_val_ppl": round(sft_ppl, 4),
                "spectral_monitor": {
                    "effective_rank": round(float(sp["effective_rank"]), 2),
                    "participation_ratio": round(float(sp["participation_ratio"]), 2),
                    "top1_ratio": round(float(sp["top1_ratio"]), 4),
                    "collapse_free": not any(col.values()),
                },
                "router_and_init_gate": {
                    "passed": rg["passed"],
                    "tok_embed_std": rg["tok_embed_std"],
                    "summary": rg["summary"],
                    "L8": rg["layers"][8],
                    "L11": rg["layers"][11],
                    "per_layer_active_experts": [int(l["active_experts"]) for l in rg["layers"]],
                    "per_layer_upstream_cos": [float(l["upstream_h_moe_cos"]) for l in rg["layers"]],
                    "per_layer_raw_logit_std": [float(l["raw_logit_token_std_mean"]) for l in rg["layers"]],
                },
                "python15_greedy": py15_g,
                "python15_pass_at_4": py15_b4,
                "humaneval_164": he164,
                "mbpp_25": mbpp25,
                "gsm8k_20_pal": gsm20,
                "leanbench_30": r30_clean,
                "leanbench_100": r100_clean,
                "eval_elapsed_sec": round(time.perf_counter() - t_m, 2),
            }
            save_cb(out_evals)
            print(
                f"  [DONE `{label}` in {out_evals[label]['eval_elapsed_sec']}s] "
                f"gate={'PASS' if rg['passed'] else 'FAIL'} (act={rg['summary']['min_active_experts']}/8, "
                f"max_cos={rg['summary']['max_upstream_h_moe_cos']:.4f}, emb_std={rg['tok_embed_std']:.4f}) | "
                f"LM_PPL={lm_ppl:.3f} SFT_PPL={sft_ppl:.3f} | "
                f"HE164={he164['humaneval_pass_at_1_count']} (pass@4={he164['humaneval_pass_at_4_count']}) | "
                f"MBPP25={mbpp25.get('mbpp_25_greedy_hits', mbpp25)} | "
                f"GSM8K20={gsm20['gsm8k_20_pal_sc4_hits']} (exec={gsm20['gsm8k_20_pal_exec_rate_at_1']:.2f}) | "
                f"LB100: greedy={r100_clean['neural_greedy_count']} pass@4={r100_clean['neural_pass_at_4_count']} "
                f"hybrid={r100_clean['compiler_guided_closed_loop_count']}",
                flush=True,
            )

            del m_ev
            gc.collect()
            torch.cuda.empty_cache()

    return out_evals


def main() -> None:
    ap = argparse.ArgumentParser(description="Phase 1 Clean From-Scratch 381M Pretrain + SFT/STaR + Leech24 + Benchmark.")
    ap.add_argument("--pretrain-steps", type=int, default=5000)
    ap.add_argument("--sft-steps", type=int, default=1800)
    ap.add_argument("--out", type=str, default="benchmark_results/clean_381m_from_scratch_head_to_head.json")
    args = ap.parse_args()

    t_all = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)

    spec_base = json.loads(
        Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8")
    )
    thresh_768 = spec_base["clutch_768d_381m"]["thresholds"]
    bench30 = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))
    bench100 = json.loads(Path("benchmark_results/leanbench_100_holdout.json").read_text(encoding="utf-8"))

    report: Dict[str, object] = json.loads(out_p.read_text(encoding="utf-8")) if out_p.exists() else {}

    def _save() -> None:
        out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Stage 1: Clean From-Scratch Pretraining
    if "stage1_clean_pretrain" not in report or not CLEAN_PRETRAIN_IMF.exists():
        report["stage1_clean_pretrain"] = stage1_clean_pretrain(
            train_tokens=train_tokens,
            val_tokens=val_tokens,
            vocab_size=tok.vocab_size,
            device=device,
            pretrain_steps=int(args.pretrain_steps),
            batch_size=12,
            seq_len=512,
        )
        _save()
    else:
        print(f"[Stage 1] Reusing recorded clean pretrain entry ({CLEAN_PRETRAIN_IMF})", flush=True)

    # Stage 2: Clean Quarantined SFT + Zero-<unk> STaR
    if "stage2_clean_sft_star" not in report or not CLEAN_SFT_IMF.exists():
        report["stage2_clean_sft_star"] = stage2_clean_sft_and_star(
            tok=tok,
            val_tokens=val_tokens,
            thresh_768=thresh_768,
            bench30=bench30,
            bench100=bench100,
            device=device,
            sft_steps=int(args.sft_steps),
            batch_size=12,
            seq_len=512,
        )
        _save()
    else:
        print(f"[Stage 2] Reusing recorded clean SFT+STaR entry ({CLEAN_SFT_IMF})", flush=True)

    # Stage 3: Clean 2.67 bpw Two-Shell Leech24 GPTQ + FWSP Export
    report["stage3_clean_leech24_export"] = stage3_clean_leech24_plq_export(tok=tok, device=device)
    _save()

    # Stage 4: Head-to-Head Benchmark vs Legacy Wave 11 BF16 & Wave 12 FWSP-Leech24
    def _save_evals(ev_dict: Dict[str, object]) -> None:
        report["head_to_head_evaluations"] = ev_dict
        _save()

    report["head_to_head_evaluations"] = stage4_head_to_head_benchmark(
        tok=tok,
        val_tokens=val_tokens,
        thresh_768=thresh_768,
        bench30=bench30,
        bench100=bench100,
        device=device,
        existing_evals=dict(report.get("head_to_head_evaluations", {})),  # type: ignore[arg-type]
        save_cb=_save_evals,
    )
    report["total_elapsed_sec"] = round(time.perf_counter() - t_all, 2)
    _save()
    print(f"\n[PHASE 1 COMPLETE] Saved full head-to-head report to {out_p} in {report['total_elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
