#!/usr/bin/env python3
"""
scripts/run_norm2_centering_long_horizon_ablation.py
====================================================
Phase 2 Controlled Longer-Horizon `norm2` Centring Ablation on `381M` (`768D/12L`, `8` experts, `top_k=2`).

Answers the standalone architectural question deferred from the router DC-nulling audit:
  "Should `blk.norm2` itself centre (`BlackwellCenteredDualVortexRMSNorm`) before feeding both
   `blk.router` and the `8` SwiGLU experts, or should `blk.norm2` remain uncentred (`BlackwellDualVortexRMSNorm`)?"

Single-Factor Experimental Design (`3,000` steps/run @ `B=8, T=256` = `6.144M` token-steps/run,
`2.0x` the `1,500`-step horizon, `3` seeds `101, 202, 303` = `12` runs = `73.73M` total token-steps):

  1. `arm_uncentered_norm2_alpha0`:
     Unmodified `BlackwellDualVortexRMSNorm` (`norm2` uncentred, `alpha = 0.0`).
  2. `arm_centered_norm2_alpha0`:
     `BlackwellCenteredDualVortexRMSNorm` (`diff = x_pos - x_neg` mean-centred across `dim=-1` inside
     `blk.norm2` ONLY; `blk.norm1`, `model.norm_f`, `router.logit_scale`, and `_init_weights` untouched;
     `alpha = 0.0`). Single-factor test of `norm2` centring!
  3. `arm_uncentered_router_dc_alpha1`:
     Unmodified `norm2` + contained router-only DC-ray removal (`h_router = h - 1.0 * <h, u_dc> u_dc`,
     `norm2` output to experts untouched).
  4. `arm_uncentered_router_rand_alpha1`:
     Unmodified `norm2` + contained router-only alpha-scaled unit-norm random-ray causal null
     (`h_router = h - 1.0 * <h, u_rand> u_rand`, `||u_rand||_2 = 1`).

Hard Verification Gates on Every Run:
  - Step-2 train CE asserted strictly inside `[0.9 * ln(V), 1.5 * ln(V)]` (`[7.4859, 12.4765]` for `V = 4096`).
  - Phase-4 `audit_router_and_init_gate` (`tok_embed_std <= 0.25`, `upstream_h_moe_cos < 0.90`,
    `active_experts > 2`, `modal_pair_token_share < 0.90`, `raw_logit_token_std_mean >= 0.03`)
    evaluated and recorded at every milestone (`1,000`, `2,000`, `3,000`).
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from imf.clutch_inspector import _load_real_validation_token_batches, audit_router_and_init_gate
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import SpectralMonitor
from scripts.run_from_scratch_router_dc_vs_rand_ablation import (
    PerLayerRouterRayDamper,
    evaluate_from_scratch_model,
)
from scripts.run_l8_router_4arm_ablation import _stat_summary
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus, eval_lm_ppl
from imf.code_bpe_tokenizer import CodeBPETokenizer
from train_nextgen_polytope_lm import _stratified_chunk_split


SEEDS: Tuple[int, ...] = (101, 202, 303)
DEFAULT_STEPS_PER_RUN: int = 3000
DEFAULT_MILESTONES: Tuple[int, ...] = (1000, 2000, 3000)

D_MODEL: int = 768
NUM_LAYERS: int = 12
NUM_HEADS: int = 8
NUM_EXPERTS: int = 8
BATCH_SIZE: int = 8
SEQ_LEN: int = 256
LR_MUON: float = 0.0033
LR_ADAMW: float = 3.0e-4
BIAS_GAMMA: float = 0.12
JEPA_TAU: float = 0.995
WARMUP_STEPS: int = 150


class BlackwellCenteredDualVortexRMSNorm(nn.Module):
    """
    Mean-centred antipodal RMSNorm (`LayerNorm` without additive shift bias, preserving exact
    parameter count and `weight` buffer shape of `BlackwellDualVortexRMSNorm`):
        diff = x_pos - x_neg
        diff_c = diff - mean_{d}(diff)
        out = (diff_c / sqrt(mean_{d}(diff_c^2) + eps)) * weight
    """

    def __init__(self, base_norm: nn.Module):
        super().__init__()
        self.weight = nn.Parameter(base_norm.weight.detach().clone())
        self.eps = float(getattr(base_norm, "eps", 1e-6))

    def forward(self, x_pos: torch.Tensor, x_neg: Optional[torch.Tensor] = None) -> torch.Tensor:
        orig_dtype = x_pos.dtype
        xp = x_pos.float()
        diff = xp if x_neg is None else (xp - x_neg.float())
        diff_c = diff - diff.mean(dim=-1, keepdim=True)
        inv_rms = torch.rsqrt(diff_c.pow(2).mean(dim=-1, keepdim=True) + max(self.eps, 1e-12))
        out = diff_c * inv_rms * self.weight.float()
        return out.to(orig_dtype)


def run_single_arm_seed(
    arm_name: str,
    center_norm2: bool,
    ray_kind: str,
    alpha: float,
    seed: int,
    steps_per_run: int,
    milestones_cfg: Tuple[int, ...],
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    eval_toks_4096: torch.Tensor,
    vocab_size: int,
    device: torch.device,
) -> Dict[str, object]:
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    model = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=D_MODEL,
        num_layers=NUM_LAYERS,
        num_heads=NUM_HEADS,
        num_experts=NUM_EXPERTS,
        top_k=2,
        max_seq_len=SEQ_LEN,
        use_nextgen_geometry=True,
        jepa_weight=0.05,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    model.gradient_checkpointing = False
    model.isotropy_weight = 0.0

    # Single-factor replacement of `blk.norm2` when `center_norm2=True` (zero extra parameters, identical RNG state!)
    if center_norm2:
        for blk in model.layers:
            blk.norm2 = BlackwellCenteredDualVortexRMSNorm(blk.norm2).to(device)

    dampers: List[PerLayerRouterRayDamper] = []
    if alpha > 0.0:
        for li, blk in enumerate(model.layers):
            dm = PerLayerRouterRayDamper(
                router=blk.router,
                d_model=D_MODEL,
                alpha=alpha,
                ray_kind=ray_kind,
                seed=seed,
                layer_idx=li,
                device=device,
                ema_decay=0.98,
            )
            if ray_kind == "rand":
                dm.post_step_projection_if_full_null()
            dampers.append(dm)

    n_params = sum(p.numel() for p in model.parameters())
    opt = model.make_optimizer(lr_muon=LR_MUON, lr_adamw=LR_ADAMW)
    batch_gen = torch.Generator(device="cpu").manual_seed(seed + 900000)
    high = train_tokens.numel() - SEQ_LEN - 1

    milestones: Dict[str, Dict[str, object]] = {}
    final_ce = 0.0
    step1_ce = 0.0
    step2_ce = 0.0
    step50_ce = 0.0
    log_v = math.log(float(vocab_size))
    lo_step2 = 0.9 * log_v
    hi_step2 = 1.5 * log_v

    model.train()
    for stp in range(1, steps_per_run + 1):
        lr_m = (
            (stp / float(WARMUP_STEPS))
            if stp <= WARMUP_STEPS
            else (
                0.12
                + 0.88 * 0.5 * (1.0 + math.cos(math.pi * ((stp - WARMUP_STEPS) / max(1, steps_per_run - WARMUP_STEPS))))
            )
        )
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = LR_MUON * lr_m
            else:
                pg["lr_adamw"] = LR_ADAMW * lr_m
                if "lr" in pg:
                    pg["lr"] = LR_ADAMW * lr_m

        ix = torch.randint(0, high, (BATCH_SIZE,), generator=batch_gen)
        xb = torch.stack([train_tokens[i : i + SEQ_LEN] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + SEQ_LEN + 1] for i in ix]).to(device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _, mt = model(xb, targets=yb)
        cur_ce = float(mt["ce_loss"].detach().item())
        if stp == 1:
            step1_ce = round(cur_ce, 4)
        elif stp == 2:
            step2_ce = round(cur_ce, 4)
            if not (lo_step2 <= cur_ce <= hi_step2):
                raise AssertionError(
                    f"[{arm_name} seed={seed}] Step-2 CE={cur_ce:.4f} outside [0.9*log(V)={lo_step2:.4f}, "
                    f"1.5*log(V)={hi_step2:.4f}] (log(V)={log_v:.4f}) — head/init saturation detected!"
                )
        elif stp == 50:
            step50_ce = round(cur_ce, 4)
            print(
                f"    [{arm_name:32s} seed={seed} warmup50] step1_ce={step1_ce:.4f} "
                f"step2_ce={step2_ce:.4f} (logV={log_v:.4f} PASS) step50_ce={step50_ce:.4f}",
                flush=True,
            )

        mt["total_loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        for dm in dampers:
            if dm.ray_kind == "rand" or dm.initialized_dc:
                dm.post_step_projection_if_full_null()

        model.update_router_biases(gamma=BIAS_GAMMA)
        model.update_jepa_ema(tau=JEPA_TAU)
        final_ce = cur_ce

        if stp in milestones_cfg:
            ev = evaluate_from_scratch_model(model, dampers, eval_toks_4096, val_tokens, device)
            rg = audit_router_and_init_gate(
                model=model,
                eval_token_batches=eval_toks_4096,
                probe_n=int(eval_toks_4096.numel()),
                seq_len=int(eval_toks_4096.size(1)),
                raise_on_fail=False,
                device=device,
            )
            ev["router_gate_passed"] = bool(rg["passed"])
            ev["router_gate_violation_count"] = int(rg["summary"]["violation_count"])
            ev["tok_embed_std"] = float(rg["tok_embed_std"])
            ev["max_upstream_h_moe_cos_all_layers"] = float(rg["summary"]["max_upstream_h_moe_cos"])
            milestones[f"step_{stp}"] = ev

            l8 = ev["layers"][8]
            l11 = ev["layers"][11]
            print(
                f"    [{arm_name:32s} seed={seed} step={stp:4d}] val_PPL={ev['val_lm_ppl']:.4f} (ce={ev['val_lm_ce']:.4f}) | "
                f"gate={'PASS' if ev['router_gate_passed'] else 'FAIL'} (max_cos={ev['max_upstream_h_moe_cos_all_layers']:.4f}) | "
                f"L8: act={l8['active_experts']}/8 std={l8['raw_logit_token_std_mean']:.4f} mod={l8['modal_pair_token_share']:.3f} cos={l8['upstream_h_moe_cos']:.4f} | "
                f"L11: act={l11['active_experts']}/8 std={l11['raw_logit_token_std_mean']:.4f} mod={l11['modal_pair_token_share']:.3f} cos={l11['upstream_h_moe_cos']:.4f}",
                flush=True,
            )
            model.train()

    for dm in dampers:
        dm.remove()
    del opt, model
    gc.collect()
    torch.cuda.empty_cache()

    return {
        "arm": arm_name,
        "center_norm2": center_norm2,
        "ray_kind": ray_kind,
        "alpha": alpha,
        "seed": seed,
        "params": n_params,
        "steps": steps_per_run,
        "token_steps": steps_per_run * BATCH_SIZE * SEQ_LEN,
        "step1_train_ce": step1_ce,
        "step2_train_ce": step2_ce,
        "step2_log_v_band": [round(lo_step2, 4), round(hi_step2, 4)],
        "step50_train_ce": step50_ce,
        "final_train_ce": round(final_ce, 4),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "milestones": milestones,
        "final": milestones[f"step_{steps_per_run}"],
    }


def summarize_ablation(
    runs_by_arm: Dict[str, List[Dict[str, object]]],
    milestones_cfg: Tuple[int, ...],
) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for m_step in milestones_cfg:
        mk = f"step_{m_step}"
        base_ce = {
            int(r["seed"]): float(r["milestones"][mk]["val_lm_ce"])
            for r in runs_by_arm["arm_uncentered_norm2_alpha0"]
        }
        base_ppl = {
            int(r["seed"]): float(r["milestones"][mk]["val_lm_ppl"])
            for r in runs_by_arm["arm_uncentered_norm2_alpha0"]
        }
        rand_ce = {
            int(r["seed"]): float(r["milestones"][mk]["val_lm_ce"])
            for r in runs_by_arm["arm_uncentered_router_rand_alpha1"]
        }
        rand_ppl = {
            int(r["seed"]): float(r["milestones"][mk]["val_lm_ppl"])
            for r in runs_by_arm["arm_uncentered_router_rand_alpha1"]
        }

        step_summary: Dict[str, object] = {}
        for arm_name, runs in runs_by_arm.items():
            rs = sorted(runs, key=lambda r: int(r["seed"]))
            evs = [r["milestones"][mk] for r in rs]
            ces = [float(e["val_lm_ce"]) for e in evs]
            ppls = [float(e["val_lm_ppl"]) for e in evs]
            d_ce_vs_uncentered = [float(evs[i]["val_lm_ce"]) - base_ce[int(rs[i]["seed"])] for i in range(len(rs))]
            d_ppl_vs_uncentered = [float(evs[i]["val_lm_ppl"]) - base_ppl[int(rs[i]["seed"])] for i in range(len(rs))]
            d_ce_vs_rand = [float(evs[i]["val_lm_ce"]) - rand_ce[int(rs[i]["seed"])] for i in range(len(rs))]
            d_ppl_vs_rand = [float(evs[i]["val_lm_ppl"]) - rand_ppl[int(rs[i]["seed"])] for i in range(len(rs))]

            per_layer_stats = {}
            for li in range(NUM_LAYERS):
                per_layer_stats[f"L{li}"] = {
                    "active_experts": _stat_summary([float(e["layers"][li]["active_experts"]) for e in evs], 2),
                    "modal_pair_token_share": _stat_summary(
                        [float(e["layers"][li]["modal_pair_token_share"]) for e in evs], 4
                    ),
                    "distinct_top2_pairs_used": _stat_summary(
                        [float(e["layers"][li]["distinct_top2_pairs_used"]) for e in evs], 2
                    ),
                    "normalized_bank_load_entropy": _stat_summary(
                        [float(e["layers"][li]["normalized_bank_load_entropy"]) for e in evs], 4
                    ),
                    "raw_logit_token_std_mean": _stat_summary(
                        [float(e["layers"][li]["raw_logit_token_std_mean"]) for e in evs], 4
                    ),
                    "upstream_h_moe_cos": _stat_summary(
                        [float(e["layers"][li]["upstream_h_moe_cos"]) for e in evs], 4
                    ),
                    "proj_mean_ray_alignment": _stat_summary(
                        [float(e["layers"][li]["proj_mean_ray_alignment"]) for e in evs], 4
                    ),
                }

            step_summary[arm_name] = {
                "val_lm_ce": _stat_summary(ces, 4),
                "val_lm_ppl": _stat_summary(ppls, 4),
                "val_ce_delta_vs_uncentered_norm2": _stat_summary(d_ce_vs_uncentered, 4),
                "val_ppl_delta_vs_uncentered_norm2": _stat_summary(d_ppl_vs_uncentered, 4),
                "val_ce_delta_vs_router_rand_alpha1": _stat_summary(d_ce_vs_rand, 4),
                "val_ppl_delta_vs_router_rand_alpha1": _stat_summary(d_ppl_vs_rand, 4),
                "router_gate_pass_count": sum(1 for e in evs if bool(e["router_gate_passed"])),
                "router_gate_total_runs": len(evs),
                "tok_embed_std": _stat_summary([float(e["tok_embed_std"]) for e in evs], 5),
                "max_upstream_h_moe_cos_all_layers": _stat_summary(
                    [float(e["max_upstream_h_moe_cos_all_layers"]) for e in evs], 4
                ),
                "min_active_experts_all_12_layers": _stat_summary(
                    [float(e["min_active_experts_all_12_layers"]) for e in evs], 2
                ),
                "min_active_experts_L8_to_L11": _stat_summary(
                    [float(e["min_active_experts_L8_to_L11"]) for e in evs], 2
                ),
                "max_modal_share_L8_to_L11": _stat_summary(
                    [float(e["max_modal_share_L8_to_L11"]) for e in evs], 4
                ),
                "mean_raw_logit_std_L8_to_L11": _stat_summary(
                    [float(e["mean_raw_logit_std_L8_to_L11"]) for e in evs], 4
                ),
                "effective_rank": _stat_summary(
                    [float(e["final_latent_spectral_monitor"]["effective_rank"]) for e in evs], 2
                ),
                "per_layer": per_layer_stats,
            }
        out[mk] = step_summary
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Controlled longer-horizon norm2 centring 4-arm x 3-seed 381M ablation.")
    ap.add_argument("--steps", type=int, default=DEFAULT_STEPS_PER_RUN)
    ap.add_argument(
        "--out",
        type=str,
        default="benchmark_results/norm2_centering_381m_3000step_3seed.json",
    )
    args = ap.parse_args()

    steps_per_run = int(args.steps)
    if steps_per_run == DEFAULT_STEPS_PER_RUN:
        milestones_cfg = DEFAULT_MILESTONES
    else:
        m1 = max(1, steps_per_run // 3)
        m2 = max(1, (2 * steps_per_run) // 3)
        milestones_cfg = tuple(sorted(set((m1, m2, steps_per_run))))

    t_all = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    eval_toks_4096, probe_src = _load_real_validation_token_batches(128, 4096, tok.vocab_size)

    arms_cfg = [
        # (arm_name, center_norm2, ray_kind, alpha)
        ("arm_uncentered_norm2_alpha0", False, "none", 0.00),
        ("arm_centered_norm2_alpha0", True, "none", 0.00),
        ("arm_uncentered_router_dc_alpha1", False, "dc", 1.00),
        ("arm_uncentered_router_rand_alpha1", False, "rand", 1.00),
    ]
    runs_by_arm: Dict[str, List[Dict[str, object]]] = {a[0]: [] for a in arms_cfg}

    if out_path.exists():
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        if prev.get("config", {}).get("steps_per_run") == steps_per_run:
            for a_name, prev_list in prev.get("runs_by_arm", {}).items():
                if a_name in runs_by_arm and isinstance(prev_list, list):
                    runs_by_arm[a_name] = prev_list

    cfg_meta = {
        "d_model": D_MODEL,
        "num_layers": NUM_LAYERS,
        "num_heads": NUM_HEADS,
        "num_experts": NUM_EXPERTS,
        "seeds": list(SEEDS),
        "steps_per_run": steps_per_run,
        "milestones": list(milestones_cfg),
        "batch_size": BATCH_SIZE,
        "seq_len": SEQ_LEN,
        "token_steps_per_run": steps_per_run * BATCH_SIZE * SEQ_LEN,
        "lr_muon": LR_MUON,
        "lr_adamw": LR_ADAMW,
        "warmup_steps": WARMUP_STEPS,
        "bias_gamma": BIAS_GAMMA,
        "isotropy_weight": 0.0,
        "logit_scale_modified": False,
        "single_factor_contrasts": {
            "norm2_centering_vs_uncentered": "arm_centered_norm2_alpha0 vs arm_uncentered_norm2_alpha0 (alpha=0, router untouched)",
            "router_dc_vs_scaled_random_null": "arm_uncentered_router_dc_alpha1 vs arm_uncentered_router_rand_alpha1 (norm2 uncentred, alpha=1.0)",
        },
    }

    for arm_name, center_norm2, ray_kind, alpha in arms_cfg:
        done_seeds = {int(r["seed"]) for r in runs_by_arm[arm_name]}
        for seed in SEEDS:
            if seed in done_seeds:
                print(f"[*] Skipping already-completed {arm_name} | seed={seed}", flush=True)
                continue
            print(
                f"\n>>> Phase-2 Norm2 Centring Ablation (381M 768D/12L) | {arm_name} | "
                f"seed={seed} | steps={steps_per_run} ({steps_per_run * BATCH_SIZE * SEQ_LEN:,} tok) ...",
                flush=True,
            )
            res = run_single_arm_seed(
                arm_name=arm_name,
                center_norm2=center_norm2,
                ray_kind=ray_kind,
                alpha=alpha,
                seed=seed,
                steps_per_run=steps_per_run,
                milestones_cfg=milestones_cfg,
                train_tokens=train_tokens,
                val_tokens=val_tokens,
                eval_toks_4096=eval_toks_4096,
                vocab_size=tok.vocab_size,
                device=device,
            )
            runs_by_arm[arm_name].append(res)
            print(f"    [FINISHED {arm_name} seed={seed} in {res['elapsed_sec']}s]", flush=True)

            partial = {
                "experiment": "norm2_centering_vs_uncentered_vs_router_dc_rand_381m_3seed",
                "probe_source": probe_src,
                "config": cfg_meta,
                "runs_by_arm": runs_by_arm,
            }
            out_path.write_text(json.dumps(partial, indent=2) + "\n", encoding="utf-8")

    summaries = summarize_ablation(runs_by_arm, milestones_cfg)
    final_payload = {
        "experiment": "norm2_centering_vs_uncentered_vs_router_dc_rand_381m_3seed",
        "probe_source": probe_src,
        "total_elapsed_sec": round(time.perf_counter() - t_all, 2),
        "config": cfg_meta,
        "milestone_summaries": summaries,
        "runs_by_arm": runs_by_arm,
    }
    out_path.write_text(json.dumps(final_payload, indent=2) + "\n", encoding="utf-8")

    print(
        f"\n[DONE] Saved Phase-2 norm2 centring 4-arm x 3-seed ablation to {out_path} "
        f"in {final_payload['total_elapsed_sec']}s",
        flush=True,
    )
    s_end = summaries[f"step_{steps_per_run}"]
    for arm_name, _, _, _ in arms_cfg:
        s = s_end[arm_name]
        print(
            f"  {arm_name:32s} | Val PPL={s['val_lm_ppl']['mean']:.4f}±{s['val_lm_ppl']['std']:.4f} "
            f"(ΔUncent={s['val_ppl_delta_vs_uncentered_norm2']['mean']:+.4f}±{s['val_ppl_delta_vs_uncentered_norm2']['std']:.4f}, "
            f"ΔRand={s['val_ppl_delta_vs_router_rand_alpha1']['mean']:+.4f}±{s['val_ppl_delta_vs_router_rand_alpha1']['std']:.4f}) | "
            f"Val CE={s['val_lm_ce']['mean']:.4f}±{s['val_lm_ce']['std']:.4f} "
            f"(ΔUncent={s['val_ce_delta_vs_uncentered_norm2']['mean']:+.4f}±{s['val_ce_delta_vs_uncentered_norm2']['std']:.4f}) | "
            f"gate={s['router_gate_pass_count']}/{s['router_gate_total_runs']} "
            f"max_cos={s['max_upstream_h_moe_cos_all_layers']['mean']:.4f} "
            f"L8..11_act={s['min_active_experts_L8_to_L11']['mean']:.2f}/8 "
            f"eff_rank={s['effective_rank']['mean']:.1f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
