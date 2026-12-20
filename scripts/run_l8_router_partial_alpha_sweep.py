#!/usr/bin/env python3
"""
scripts/run_l8_router_partial_alpha_sweep.py
============================================
Partial DC-Ray Damping Sweep (`alpha in {0.0, 0.25, 0.50, 0.75, 1.00}`) x 3 Seeds (`101, 202, 303`)
x 1,000 Matched SFT Steps on `checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf` (`381M`),
with Alpha-Scaled Random-Ray Causal Control and Matched `arm4_control_old_rule` Reference.

Design:
  - Router-only (`layers.8.router` pre-hook; `blk.norm2` and backbone residual stream untouched).
  - For a unit direction `u` (`||u||_2 = 1`) — either the EMA-tracked DC carrier ray `mu_ema`
    (`ray_kind="dc"`) or a seeded unit-norm random vector `u_rand` (`ray_kind="rand"`,
    `seed + 17000`) — applies the rank-1 partial contraction:
        h_router = (I - alpha * u u^T) h = h - alpha * <h, u> * u
     Notice:
      1. Both `dc` and `rand` scale identically by `alpha` (`0, 0.25, 0.50, 0.75, 1.00`), so at
         every `alpha` the two arms touch the EXACT same amount of 1D subspace (singular value
         `1 - alpha` along `u` and `1` on `u^perp`).
      2. At `alpha = 0.0`, `(I - 0 * u u^T) = I`, so `dc` and `rand` coincide identically
         (centred-bias SFT with zero router-ray removal; executed once per seed and shared by
         both `dc_alpha_0.00` and `rand_alpha_0.00` without duplicating GPU time).
      3. At `alpha = 1.0`, `I - u u^T` is full orthogonal projection (plus orthogonal weight
         re-projection `W <- W (I - u u^T)`), matching `arm5_null_only` (`dc`) and
         `arm7_random_ray_control` (`rand`) from `benchmark_results/l8_router_nulling_1000step_3seed.json`
         on the exact same seeds, batches, LR schedule, and milestones (`120, 500, 1000`),
         which are loaded directly alongside `arm4_control_old_rule`.
  - Reports `L8` and `L11` strictly separately at every `(ray_kind, alpha)` milestone (`120, 500, 1000`),
    alongside SFT/LM Val PPL deltas against BOTH `arm4_control_old_rule` (old bias rule) and
    `alpha = 0.0` (centred bias rule, zero ray removal — isolating the pure ray-damping effect
    from `L11` bias-centring!), plus paired `dc - rand` causal contrast at each `alpha`.

Does NOT modify any `.imf` checkpoint on disk.
"""

from __future__ import annotations

import copy
import gc
import json
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.clutch_inspector import _load_real_validation_token_batches
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from scripts.run_l8_router_4arm_ablation import (
    _build_seeded_batches,
    _old_uncentered_update,
    _stat_summary,
)
from scripts.run_l8_router_nulling_1000step_ablation import (
    BATCH_SIZE,
    BIAS_GAMMA,
    EVAL_MILESTONES,
    LR_ADAMW,
    LR_MUON,
    SEEDS,
    STEPS_PER_RUN,
    _measure_step0_l8_std,
    calibrate_l8_mean_ray_on_train_tokens,
    evaluate_with_router_proj_input,
)
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus
from scripts.run_wave2_1b_and_pal import build_strict_holdout_buckets
from train_nextgen_polytope_lm import _stratified_chunk_split


ALPHAS: Tuple[float, ...] = (0.00, 0.25, 0.50, 0.75, 1.00)


class RouterPartialRayDamper:
    """
    Contained, reversible forward-pre-hook on `layers[8].router` ONLY (`blk.norm2` untouched):
        x_router = x - alpha * <x, u> * u
    where `||u||_2 = 1` is either `mu_ema` (`track_ema=True`) or `u_rand` (`track_ema=False`).
    When `alpha == 1.0`, also projects `router.proj.weight` orthogonal to `u` after `opt.step()`
    (matching `RouterContainedMeanRayNuller` at `alpha = 1.0`); for `0 < alpha < 1`, the hook
    alone enforces `(1 - alpha)` transmission along `u` in both forward and backward (`W_eff = W (I - alpha u u^T)`)
    without cumulatively zeroing `W u` across steps.
    """

    def __init__(
        self,
        router: nn.Module,
        init_u: torch.Tensor,
        alpha: float,
        ema_decay: float = 0.99,
        track_ema: bool = True,
    ):
        self.router = router
        self.u = F.normalize(init_u.detach().float().clone(), dim=0)
        self.alpha = float(alpha)
        self.ema_decay = ema_decay
        self.track_ema = track_ema
        self.handle = router.register_forward_pre_hook(self._pre_hook) if self.alpha > 0.0 else None

    def _pre_hook(self, module: nn.Module, args: Tuple[torch.Tensor, ...]):
        x = args[0]
        orig_dtype = x.dtype
        xf = x.float()
        if self.track_ema and module.training:
            with torch.no_grad():
                batch_mean = xf.reshape(-1, xf.size(-1)).mean(dim=0)
                bn = batch_mean.norm()
                if bn > 1e-6:
                    b_unit = batch_mean / bn
                    if float((b_unit @ self.u).item()) < 0.0:
                        b_unit = -b_unit
                    self.u = F.normalize(
                        self.ema_decay * self.u + (1.0 - self.ema_decay) * b_unit,
                        dim=0,
                    )
        u = self.u
        proj_coeff = torch.matmul(xf, u)  # [B, T]
        x_damped = xf - (self.alpha * proj_coeff).unsqueeze(-1) * u
        return (x_damped.to(orig_dtype),) + args[1:]

    @torch.no_grad()
    def post_step_projection_if_full_null(self) -> None:
        if self.alpha >= 1.0 - 1e-9:
            w = self.router.proj.weight
            wf = w.detach().float()
            u = self.u.to(wf.device)
            wf_perp = wf - torch.outer(wf @ u, u)
            w.copy_(wf_perp.to(w.dtype))

    def remove(self) -> None:
        if self.handle is not None:
            self.handle.remove()
            self.handle = None


def _cell_key(ray_kind: str, alpha: float) -> str:
    return f"{ray_kind}_alpha_{alpha:.2f}"


def run_partial_alpha_1000steps(
    ray_kind: str,
    alpha: float,
    seed: int,
    ckpt_path: str,
    init_mu_l8: torch.Tensor,
    seeded_batches: List[List[Tuple[List[int], List[int]]]],
    eval_toks_4096: torch.Tensor,
    val_tokens: torch.Tensor,
    val_sft: list,
    device: torch.device,
) -> Dict[str, object]:
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_path, device=device)
    model.gradient_checkpointing = False
    model.isotropy_weight = 0.0

    damper: Optional[RouterPartialRayDamper] = None
    init_cos_dc = 0.0
    if alpha > 0.0:
        if ray_kind == "dc":
            init_u = init_mu_l8
            track_ema = True
            init_cos_dc = 1.0
        elif ray_kind == "rand":
            gen_r = torch.Generator(device="cpu").manual_seed(seed + 17000)
            init_u = F.normalize(
                torch.randn(model.d_model, generator=gen_r, dtype=torch.float32), dim=0
            ).to(device)
            track_ema = False
            init_cos_dc = round(float((init_u @ init_mu_l8).item()), 6)
        else:
            raise ValueError(f"Unknown ray_kind: {ray_kind}")
        damper = RouterPartialRayDamper(
            model.layers[8].router,
            init_u=init_u,
            alpha=alpha,
            ema_decay=0.99 if track_ema else 1.0,
            track_ema=track_ema,
        )
        damper.post_step_projection_if_full_null()

    step0_raw, step0_live = _measure_step0_l8_std(model, eval_toks_4096, device)

    opt = model.make_optimizer(lr_muon=LR_MUON, lr_adamw=LR_ADAMW)
    steps = len(seeded_batches)
    milestones: Dict[str, Dict[str, object]] = {}
    step1_grad = 0.0
    final_ce = 0.0

    label = _cell_key(ray_kind, alpha)
    model.train()
    for stp_idx, batch in enumerate(seeded_batches, start=1):
        warmup = 40
        lr_m = (
            (stp_idx / float(warmup))
            if stp_idx <= warmup
            else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp_idx - warmup) / max(1, steps - warmup)))))
        )
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = LR_MUON * lr_m
            else:
                pg["lr_adamw"] = LR_ADAMW * lr_m
                if "lr" in pg:
                    pg["lr"] = LR_ADAMW * lr_m

        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            lg, mt = model(xb)
            ce = blackwell_cross_entropy(lg, yb, ignore_index=-100)
            (ce + mt["aux_loss"]).backward()

        if stp_idx == 1 and model.layers[8].router.proj.weight.grad is not None:
            step1_grad = round(float(model.layers[8].router.proj.weight.grad.detach().float().norm().item()), 6)

        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if damper is not None:
            damper.post_step_projection_if_full_null()

        model.update_router_biases(gamma=BIAS_GAMMA)
        final_ce = float(ce.detach().item())

        if stp_idx in EVAL_MILESTONES:
            ev = evaluate_with_router_proj_input(model, eval_toks_4096, val_tokens, val_sft, device)
            milestones[f"step_{stp_idx}"] = ev
            l8m = ev["layers"][8]
            l11m = ev["layers"][11]
            print(
                f"    [{label:15s} seed={seed} step={stp_idx:4d}] SFT={ev['sft_val_ppl']:.4f} LM={ev['lm_val_ppl']:.4f} | "
                f"L8: active={l8m['active_experts']}/8 raw_std={l8m['raw_logit_token_std_mean']:.4f} "
                f"modal={l8m['modal_top2_pair']}({l8m['modal_pair_token_share']:.3f}) pairs={l8m['distinct_top2_pairs_used']} | "
                f"L11: active={l11m['active_experts']}/8 raw_std={l11m['raw_logit_token_std_mean']:.4f} "
                f"modal={l11m['modal_top2_pair']}({l11m['modal_pair_token_share']:.3f})",
                flush=True,
            )
            model.train()

    u_cos_end = init_cos_dc
    if damper is not None:
        u_cos_end = round(float((damper.u @ init_mu_l8).item()), 6)
        damper.remove()

    del opt, model
    gc.collect()
    torch.cuda.empty_cache()

    return {
        "cell": label,
        "ray_kind": ray_kind,
        "alpha": alpha,
        "seed": seed,
        "steps": steps,
        "step0_l8_raw_logit_std": step0_raw,
        "step0_l8_live_logit_std": step0_live,
        "step1_l8_proj_grad_norm": step1_grad,
        "init_ray_cos_with_step0_dc": init_cos_dc,
        "end_ray_cos_with_step0_dc": u_cos_end,
        "final_train_ce": round(final_ce, 4),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "milestones": milestones,
        "final": milestones[f"step_{steps}"],
    }


def summarize_sweep(
    runs_by_cell: Dict[str, List[Dict[str, object]]],
    arm4_runs: List[Dict[str, object]],
) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for m_step in EVAL_MILESTONES:
        mk = f"step_{m_step}"
        arm4_sft = {int(r["seed"]): float(r["milestones"][mk]["sft_val_ppl"]) for r in arm4_runs}
        arm4_lm = {int(r["seed"]): float(r["milestones"][mk]["lm_val_ppl"]) for r in arm4_runs}
        alpha0_sft = {
            int(r["seed"]): float(r["milestones"][mk]["sft_val_ppl"])
            for r in runs_by_cell[_cell_key("dc", 0.00)]
        }
        alpha0_lm = {
            int(r["seed"]): float(r["milestones"][mk]["lm_val_ppl"])
            for r in runs_by_cell[_cell_key("dc", 0.00)]
        }

        step_cells: Dict[str, object] = {}
        # Summarize arm4 reference first
        a4_sorted = sorted(arm4_runs, key=lambda r: int(r["seed"]))
        a4_evs = [r["milestones"][mk] for r in a4_sorted]
        step_cells["arm4_control_old_rule"] = {
            "sft_val_ppl": _stat_summary([float(e["sft_val_ppl"]) for e in a4_evs], 4),
            "lm_val_ppl": _stat_summary([float(e["lm_val_ppl"]) for e in a4_evs], 4),
            "L8": {
                "active_experts": _stat_summary([float(e["layers"][8]["active_experts"]) for e in a4_evs], 2),
                "modal_pair_token_share": _stat_summary([float(e["layers"][8]["modal_pair_token_share"]) for e in a4_evs], 4),
                "distinct_top2_pairs_used": _stat_summary([float(e["layers"][8]["distinct_top2_pairs_used"]) for e in a4_evs], 2),
                "raw_logit_token_std_mean": _stat_summary([float(e["layers"][8]["raw_logit_token_std_mean"]) for e in a4_evs], 4),
                "live_logit_token_std_mean": _stat_summary([float(e["layers"][8]["live_logit_token_std_mean"]) for e in a4_evs], 4),
                "normalized_bank_load_entropy": _stat_summary([float(e["layers"][8]["normalized_bank_load_entropy"]) for e in a4_evs], 4),
            },
            "L11": {
                "active_experts": _stat_summary([float(e["layers"][11]["active_experts"]) for e in a4_evs], 2),
                "modal_pair_token_share": _stat_summary([float(e["layers"][11]["modal_pair_token_share"]) for e in a4_evs], 4),
                "distinct_top2_pairs_used": _stat_summary([float(e["layers"][11]["distinct_top2_pairs_used"]) for e in a4_evs], 2),
                "raw_logit_token_std_mean": _stat_summary([float(e["layers"][11]["raw_logit_token_std_mean"]) for e in a4_evs], 4),
                "live_logit_token_std_mean": _stat_summary([float(e["layers"][11]["live_logit_token_std_mean"]) for e in a4_evs], 4),
                "normalized_bank_load_entropy": _stat_summary([float(e["layers"][11]["normalized_bank_load_entropy"]) for e in a4_evs], 4),
            },
        }

        for ray_kind in ("dc", "rand"):
            for alpha in ALPHAS:
                ck = _cell_key(ray_kind, alpha)
                rs = sorted(runs_by_cell[ck], key=lambda r: int(r["seed"]))
                evs = [r["milestones"][mk] for r in rs]
                sft_ppls = [float(e["sft_val_ppl"]) for e in evs]
                lm_ppls = [float(e["lm_val_ppl"]) for e in evs]
                d_sft_arm4 = [float(evs[i]["sft_val_ppl"]) - arm4_sft[int(rs[i]["seed"])] for i in range(len(rs))]
                d_lm_arm4 = [float(evs[i]["lm_val_ppl"]) - arm4_lm[int(rs[i]["seed"])] for i in range(len(rs))]
                d_sft_a0 = [float(evs[i]["sft_val_ppl"]) - alpha0_sft[int(rs[i]["seed"])] for i in range(len(rs))]
                d_lm_a0 = [float(evs[i]["lm_val_ppl"]) - alpha0_lm[int(rs[i]["seed"])] for i in range(len(rs))]

                step_cells[ck] = {
                    "ray_kind": ray_kind,
                    "alpha": alpha,
                    "sft_val_ppl": _stat_summary(sft_ppls, 4),
                    "sft_delta_vs_arm4_old_rule": _stat_summary(d_sft_arm4, 4),
                    "sft_delta_vs_alpha0_centred": _stat_summary(d_sft_a0, 4),
                    "lm_val_ppl": _stat_summary(lm_ppls, 4),
                    "lm_delta_vs_arm4_old_rule": _stat_summary(d_lm_arm4, 4),
                    "lm_delta_vs_alpha0_centred": _stat_summary(d_lm_a0, 4),
                    "L8": {
                        "active_experts": _stat_summary([float(e["layers"][8]["active_experts"]) for e in evs], 2),
                        "modal_pair_token_share": _stat_summary([float(e["layers"][8]["modal_pair_token_share"]) for e in evs], 4),
                        "distinct_top2_pairs_used": _stat_summary([float(e["layers"][8]["distinct_top2_pairs_used"]) for e in evs], 2),
                        "raw_logit_token_std_mean": _stat_summary([float(e["layers"][8]["raw_logit_token_std_mean"]) for e in evs], 4),
                        "live_logit_token_std_mean": _stat_summary([float(e["layers"][8]["live_logit_token_std_mean"]) for e in evs], 4),
                        "normalized_bank_load_entropy": _stat_summary([float(e["layers"][8]["normalized_bank_load_entropy"]) for e in evs], 4),
                        "z_mean_norm": _stat_summary([float(e["layers"][8]["z_mean_norm"]) for e in evs], 4),
                    },
                    "L11": {
                        "active_experts": _stat_summary([float(e["layers"][11]["active_experts"]) for e in evs], 2),
                        "modal_pair_token_share": _stat_summary([float(e["layers"][11]["modal_pair_token_share"]) for e in evs], 4),
                        "distinct_top2_pairs_used": _stat_summary([float(e["layers"][11]["distinct_top2_pairs_used"]) for e in evs], 2),
                        "raw_logit_token_std_mean": _stat_summary([float(e["layers"][11]["raw_logit_token_std_mean"]) for e in evs], 4),
                        "live_logit_token_std_mean": _stat_summary([float(e["layers"][11]["live_logit_token_std_mean"]) for e in evs], 4),
                        "normalized_bank_load_entropy": _stat_summary([float(e["layers"][11]["normalized_bank_load_entropy"]) for e in evs], 4),
                        "z_mean_norm": _stat_summary([float(e["layers"][11]["z_mean_norm"]) for e in evs], 4),
                    },
                }

        # Paired seed-by-seed DC minus Scaled-Random contrast at each alpha
        paired_dc_minus_rand: Dict[str, object] = {}
        for alpha in ALPHAS:
            dc_rs = sorted(runs_by_cell[_cell_key("dc", alpha)], key=lambda r: int(r["seed"]))
            rd_rs = sorted(runs_by_cell[_cell_key("rand", alpha)], key=lambda r: int(r["seed"]))
            d_sft = [
                float(dc_rs[i]["milestones"][mk]["sft_val_ppl"]) - float(rd_rs[i]["milestones"][mk]["sft_val_ppl"])
                for i in range(len(dc_rs))
            ]
            d_lm = [
                float(dc_rs[i]["milestones"][mk]["lm_val_ppl"]) - float(rd_rs[i]["milestones"][mk]["lm_val_ppl"])
                for i in range(len(dc_rs))
            ]
            d_l8_std = [
                float(dc_rs[i]["milestones"][mk]["layers"][8]["raw_logit_token_std_mean"])
                - float(rd_rs[i]["milestones"][mk]["layers"][8]["raw_logit_token_std_mean"])
                for i in range(len(dc_rs))
            ]
            d_l8_act = [
                float(dc_rs[i]["milestones"][mk]["layers"][8]["active_experts"])
                - float(rd_rs[i]["milestones"][mk]["layers"][8]["active_experts"])
                for i in range(len(dc_rs))
            ]
            d_l8_mod = [
                float(dc_rs[i]["milestones"][mk]["layers"][8]["modal_pair_token_share"])
                - float(rd_rs[i]["milestones"][mk]["layers"][8]["modal_pair_token_share"])
                for i in range(len(dc_rs))
            ]
            paired_dc_minus_rand[f"alpha_{alpha:.2f}"] = {
                "sft_ppl_dc_minus_rand": _stat_summary(d_sft, 4),
                "lm_ppl_dc_minus_rand": _stat_summary(d_lm, 4),
                "l8_raw_std_dc_minus_rand": _stat_summary(d_l8_std, 4),
                "l8_active_dc_minus_rand": _stat_summary(d_l8_act, 2),
                "l8_modal_share_dc_minus_rand": _stat_summary(d_l8_mod, 4),
            }

        out[mk] = {
            "cells": step_cells,
            "paired_dc_minus_scaled_rand": paired_dc_minus_rand,
        }
    return out


def main() -> None:
    t_all = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_381m = "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"
    prev_1000_path = Path("benchmark_results/l8_router_nulling_1000step_3seed.json")
    out_path = Path("benchmark_results/l8_router_partial_alpha_sweep_1000step_3seed.json")

    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    sft_pool = buckets["code"] + buckets["math_pal"]
    eval_toks_4096, probe_src = _load_real_validation_token_batches(128, 4096, tok.vocab_size)

    print("[*] Calibrating L8 DC carrier ray mu_0 on 4,096 disjoint train_tokens...", flush=True)
    init_mu_l8 = calibrate_l8_mean_ray_on_train_tokens(ckpt_381m, train_tokens, device, layer_idx=8)

    batches_by_seed = {
        s: _build_seeded_batches(sft_pool, seed=s, steps=STEPS_PER_RUN, batch_size=BATCH_SIZE)
        for s in SEEDS
    }

    all_cells = [_cell_key(rk, a) for rk in ("dc", "rand") for a in ALPHAS]
    runs_by_cell: Dict[str, List[Dict[str, object]]] = {ck: [] for ck in all_cells}
    arm4_runs: List[Dict[str, object]] = []

    # 1. Load any already-saved partial progress from out_path
    if out_path.exists():
        saved = json.loads(out_path.read_text(encoding="utf-8"))
        for ck, prev_list in saved.get("runs_by_cell", {}).items():
            if ck in runs_by_cell and isinstance(prev_list, list):
                runs_by_cell[ck] = prev_list
        if isinstance(saved.get("arm4_control_old_rule_runs"), list):
            arm4_runs = saved["arm4_control_old_rule_runs"]

    # 2. Reuse exact matched 1,000-step alpha=1.0 (`arm5_null_only`, `arm7_random_ray_control`) & `arm4_control_old_rule`
    if prev_1000_path.exists():
        prev_d = json.loads(prev_1000_path.read_text(encoding="utf-8"))
        prev_arms = prev_d.get("runs_by_arm", {})
        if not arm4_runs and "arm4_control_old_rule" in prev_arms:
            arm4_runs = prev_arms["arm4_control_old_rule"]
            print(f"[*] Reused 3/3 seeds of arm4_control_old_rule from {prev_1000_path}", flush=True)
        if not runs_by_cell[_cell_key("dc", 1.00)] and "arm5_null_only" in prev_arms:
            for r in prev_arms["arm5_null_only"]:
                rc = copy.deepcopy(r)
                rc["cell"] = _cell_key("dc", 1.00)
                rc["ray_kind"] = "dc"
                rc["alpha"] = 1.00
                rc["reused_from"] = "l8_router_nulling_1000step_3seed.json:arm5_null_only"
                runs_by_cell[_cell_key("dc", 1.00)].append(rc)
            print(f"[*] Reused 3/3 seeds of dc_alpha_1.00 (arm5_null_only) from {prev_1000_path}", flush=True)
        if not runs_by_cell[_cell_key("rand", 1.00)] and "arm7_random_ray_control" in prev_arms:
            for r in prev_arms["arm7_random_ray_control"]:
                rc = copy.deepcopy(r)
                rc["cell"] = _cell_key("rand", 1.00)
                rc["ray_kind"] = "rand"
                rc["alpha"] = 1.00
                rc["reused_from"] = "l8_router_nulling_1000step_3seed.json:arm7_random_ray_control"
                runs_by_cell[_cell_key("rand", 1.00)].append(rc)
            print(f"[*] Reused 3/3 seeds of rand_alpha_1.00 (arm7_random_ray_control) from {prev_1000_path}", flush=True)

    def _save_partial() -> None:
        payload = {
            "experiment": "L8_router_partial_alpha_sweep_1000step_x_3seed",
            "checkpoint_inspected": ckpt_381m,
            "probe_source": probe_src,
            "config": {
                "alphas": list(ALPHAS),
                "ray_kinds": ["dc", "rand"],
                "seeds": list(SEEDS),
                "steps_per_run": STEPS_PER_RUN,
                "eval_milestones": list(EVAL_MILESTONES),
                "batch_size": BATCH_SIZE,
                "seq_len": 512,
                "lr_muon": LR_MUON,
                "lr_adamw": LR_ADAMW,
                "bias_gamma": BIAS_GAMMA,
                "norm2_modified": False,
                "operator": "h_router = h - alpha * <h, u> * u inside layers.8.router (||u||_2 = 1 for both dc and rand)",
            },
            "arm4_control_old_rule_runs": arm4_runs,
            "runs_by_cell": runs_by_cell,
        }
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    # 3. Run alpha = 0.00 once per seed (identical operator `I` for both dc and rand!)
    done_a0 = {int(r["seed"]) for r in runs_by_cell[_cell_key("dc", 0.00)]}
    for seed in SEEDS:
        if seed in done_a0:
            if seed not in {int(r["seed"]) for r in runs_by_cell[_cell_key("rand", 0.00)]}:
                r_match = [r for r in runs_by_cell[_cell_key("dc", 0.00)] if int(r["seed"]) == seed][0]
                rc = copy.deepcopy(r_match)
                rc["cell"] = _cell_key("rand", 0.00)
                rc["ray_kind"] = "rand"
                runs_by_cell[_cell_key("rand", 0.00)].append(rc)
            print(f"[*] Skipping already-completed alpha=0.00 (shared dc/rand identity) | seed={seed}", flush=True)
            continue

        print(f"\n>>> Running shared alpha=0.00 (centred bias, 0 ray removal) | seed={seed} | steps={STEPS_PER_RUN} ...", flush=True)
        res0 = run_partial_alpha_1000steps(
            ray_kind="dc",
            alpha=0.00,
            seed=seed,
            ckpt_path=ckpt_381m,
            init_mu_l8=init_mu_l8,
            seeded_batches=batches_by_seed[seed],
            eval_toks_4096=eval_toks_4096,
            val_tokens=val_tokens,
            val_sft=buckets["val"],
            device=device,
        )
        runs_by_cell[_cell_key("dc", 0.00)].append(res0)
        res0_rand = copy.deepcopy(res0)
        res0_rand["cell"] = _cell_key("rand", 0.00)
        res0_rand["ray_kind"] = "rand"
        res0_rand["shared_identity_with"] = _cell_key("dc", 0.00)
        runs_by_cell[_cell_key("rand", 0.00)].append(res0_rand)
        print(f"    [FINISHED alpha=0.00 seed={seed} in {res0['elapsed_sec']}s]", flush=True)
        _save_partial()

    # 4. Run intermediate alphas (0.25, 0.50, 0.75) for both `dc` and alpha-scaled `rand`
    for alpha in (0.25, 0.50, 0.75, 1.00):
        for ray_kind in ("dc", "rand"):
            ck = _cell_key(ray_kind, alpha)
            done_seeds = {int(r["seed"]) for r in runs_by_cell[ck]}
            for seed in SEEDS:
                if seed in done_seeds:
                    print(f"[*] Skipping already-completed {ck} | seed={seed}", flush=True)
                    continue
                print(f"\n>>> Running {ck} | seed={seed} | steps={STEPS_PER_RUN} ...", flush=True)
                res = run_partial_alpha_1000steps(
                    ray_kind=ray_kind,
                    alpha=alpha,
                    seed=seed,
                    ckpt_path=ckpt_381m,
                    init_mu_l8=init_mu_l8,
                    seeded_batches=batches_by_seed[seed],
                    eval_toks_4096=eval_toks_4096,
                    val_tokens=val_tokens,
                    val_sft=buckets["val"],
                    device=device,
                )
                runs_by_cell[ck].append(res)
                print(f"    [FINISHED {ck} seed={seed} in {res['elapsed_sec']}s]", flush=True)
                _save_partial()

    summaries = summarize_sweep(runs_by_cell, arm4_runs)
    final_payload = {
        "experiment": "L8_router_partial_alpha_sweep_1000step_x_3seed",
        "checkpoint_inspected": ckpt_381m,
        "probe_source": probe_src,
        "total_elapsed_sec": round(time.perf_counter() - t_all, 2),
        "config": {
            "alphas": list(ALPHAS),
            "ray_kinds": ["dc", "rand"],
            "seeds": list(SEEDS),
            "steps_per_run": STEPS_PER_RUN,
            "eval_milestones": list(EVAL_MILESTONES),
            "batch_size": BATCH_SIZE,
            "seq_len": 512,
            "lr_muon": LR_MUON,
            "lr_adamw": LR_ADAMW,
            "bias_gamma": BIAS_GAMMA,
            "norm2_modified": False,
            "operator": "h_router = h - alpha * <h, u> * u inside layers.8.router (||u||_2 = 1 for both dc and rand)",
        },
        "milestone_summaries": summaries,
        "arm4_control_old_rule_runs": arm4_runs,
        "runs_by_cell": runs_by_cell,
    }
    out_path.write_text(json.dumps(final_payload, indent=2) + "\n", encoding="utf-8")

    print(f"\n[✓] Saved full 5-alpha x 2-ray x 3-seed sweep to {out_path} in {final_payload['total_elapsed_sec']}s", flush=True)
    s1000 = summaries["step_1000"]["cells"]
    p1000 = summaries["step_1000"]["paired_dc_minus_scaled_rand"]
    print("\n=== STEP 1,000 SUMMARY (L8 & L11 SEPARATED) ===", flush=True)
    for alpha in ALPHAS:
        dc = s1000[_cell_key("dc", alpha)]
        rd = s1000[_cell_key("rand", alpha)]
        pr = p1000[f"alpha_{alpha:.2f}"]
        print(
            f"alpha={alpha:.2f} | "
            f"DC  : SFT={dc['sft_val_ppl']['mean']:.4f} (ΔArm4={dc['sft_delta_vs_arm4_old_rule']['mean']:+.4f}, Δa0={dc['sft_delta_vs_alpha0_centred']['mean']:+.4f}) "
            f"| L8 act={dc['L8']['active_experts']['mean']:.2f}/8 mod={dc['L8']['modal_pair_token_share']['mean']:.4f} std={dc['L8']['raw_logit_token_std_mean']['mean']:.4f} "
            f"| L11 act={dc['L11']['active_experts']['mean']:.2f}/8 mod={dc['L11']['modal_pair_token_share']['mean']:.4f} std={dc['L11']['raw_logit_token_std_mean']['mean']:.4f}\n"
            f"           "
            f"RAND: SFT={rd['sft_val_ppl']['mean']:.4f} (ΔArm4={rd['sft_delta_vs_arm4_old_rule']['mean']:+.4f}, Δa0={rd['sft_delta_vs_alpha0_centred']['mean']:+.4f}) "
            f"| L8 act={rd['L8']['active_experts']['mean']:.2f}/8 mod={rd['L8']['modal_pair_token_share']['mean']:.4f} std={rd['L8']['raw_logit_token_std_mean']['mean']:.4f} "
            f"| L11 act={rd['L11']['active_experts']['mean']:.2f}/8 mod={rd['L11']['modal_pair_token_share']['mean']:.4f} std={rd['L11']['raw_logit_token_std_mean']['mean']:.4f}\n"
            f"           "
            f"DC-RAND: ΔSFT={pr['sft_ppl_dc_minus_rand']['mean']:+.4f} | ΔL8_std={pr['l8_raw_std_dc_minus_rand']['mean']:+.4f} | ΔL8_mod={pr['l8_modal_share_dc_minus_rand']['mean']:+.4f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
