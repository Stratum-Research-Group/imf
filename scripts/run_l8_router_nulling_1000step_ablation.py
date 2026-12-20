#!/usr/bin/env python3
"""
scripts/run_l8_router_nulling_1000step_ablation.py
==================================================
Router-Contained Mean-Ray Nulling + 1,000-Step SFT Tail Ablation (3 Seeds x 3 Matched Arms)
on `checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf` (`381M`).

Design constraints:
  - Router-only, NOT `norm2`: `blk.norm2(x_mid, -0.1 * x)` is completely untouched so what the
    backbone computes at inference is preserved and the `1.054B` (`0.2374` at `L8`) reference
    comparison stays valid.
  - Inside `layers.8.router` ONLY (via `register_forward_pre_hook` on `model.layers[8].router`),
    projects out the cross-token DC carrier ray before `router.proj`:
      - During training: updates `mu_ema <- normalize(0.99 * mu_ema + 0.01 * normalize(mean(h)))`
        (seeded from `4,096` disjoint `train_tokens` calibration tokens at step 0) and feeds
        `h_null = h - <h, mu_ema> * mu_ema` into `layers.8.router`.
      - During evaluation: freezes `mu_ema` (zero batch-statistics leakage across eval tokens)
        and feeds `h_null = h - <h, mu_ema> * mu_ema` into `layers.8.router`.
      - Also re-projects `layers.8.router.proj.weight` orthogonal to `mu_ema` after each step
        so weight decay / Muon updates stay strictly inside `mu_ema^perp`.

Matched 1,000-step x 3-seed (`101, 202, 303`, `B=8, T=512`) arms:
  - `arm4_control_old_rule`:
      Untouched checkpoint, no router nulling, old uncentred bias rule, `1,000` matched steps.
  - `arm5_null_only`:
      `layers.8.router.proj` untouched (except projecting out `mu_ema`), router-internal
      mean-ray nulling on `layers.8.router`, centred `update_router_biases(gamma=0.06)`,
      `1,000` matched steps.
  - `arm6_reinit_plus_null`:
      Same seeded orthogonal re-init of `layers.8.router.proj` as Arm 1/3 (`seed + 8000`)
      + router-internal mean-ray nulling on `layers.8.router`, centred
      `update_router_biases(gamma=0.06)`, `1,000` matched steps.
  - `arm7_random_ray_control`:
      Causal negative control for `arm5_null_only`: `layers.8.router.proj` untouched,
      exact same router-contained rank-1 projection hook + weight orthogonal projection +
      centred `update_router_biases(gamma=0.06)` + `1,000` matched steps, EXCEPT projecting
      out a seeded unit-norm random direction `u_rand` (`||u_rand||_2 = 1`) instead of the
      DC carrier ray `mu_ema`. Tests whether removing the DC ray specifically causes expert
      revival versus removing an arbitrary 1D subspace of the same unit norm.

Evaluates full per-layer routing (`L0..L11`), `L8` vs `1.054B`'s `0.2374` reference,
and SFT/LM Val PPL against matched-step `arm4_control_old_rule` at steps `120, 500, 1000`
(where step `120` ties back directly to the earlier 120-step 4-arm table).

Does NOT modify any `.imf` checkpoint on disk.
"""

from __future__ import annotations

import gc
import json
import math
import statistics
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
    _compute_exact_raw_logits,
    _old_uncentered_update,
    _orthogonal_reinit_l8_proj,
    _stat_summary,
    evaluate_routing_upstream_and_ppl,
)
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus
from scripts.run_wave2_1b_and_pal import build_strict_holdout_buckets
from train_nextgen_polytope_lm import _stratified_chunk_split


SEEDS: Tuple[int, ...] = (101, 202, 303)
STEPS_PER_RUN: int = 1000
EVAL_MILESTONES: Tuple[int, ...] = (120, 500, 1000)
BATCH_SIZE: int = 8
LR_MUON: float = 0.0006
LR_ADAMW: float = 6.0e-5
BIAS_GAMMA: float = 0.06
REF_1054B_L8_LOGIT_STD: float = 0.2374


class RouterContainedMeanRayNuller:
    """
    Contained, reversible forward-pre-hook on `layers[layer_idx].router` ONLY:
    leaves `blk.norm2` and the residual stream untouched, subtracting only the
    router's own calibrated/EMA mean carrier ray `mu_ema` from the tensor entering
    `router.forward(x)`:
        x_router = x - <x, mu_ema> * mu_ema
    """

    def __init__(
        self,
        router: nn.Module,
        init_mu: torch.Tensor,
        ema_decay: float = 0.99,
        track_ema: bool = True,
    ):
        self.router = router
        self.mu_ema = F.normalize(init_mu.detach().float().clone(), dim=0)
        self.ema_decay = ema_decay
        self.track_ema = track_ema
        self.handle = router.register_forward_pre_hook(self._pre_hook)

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
                    # Keep consistent sign orientation with mu_ema
                    if float((b_unit @ self.mu_ema).item()) < 0.0:
                        b_unit = -b_unit
                    self.mu_ema = F.normalize(
                        self.ema_decay * self.mu_ema + (1.0 - self.ema_decay) * b_unit,
                        dim=0,
                    )
        mu = self.mu_ema
        proj_coeff = torch.matmul(xf, mu)  # [B, T]
        x_null = xf - proj_coeff.unsqueeze(-1) * mu
        return (x_null.to(orig_dtype),) + args[1:]

    @torch.no_grad()
    def project_weights_orthogonal(self) -> None:
        w = self.router.proj.weight
        wf = w.detach().float()
        mu = self.mu_ema.to(wf.device)
        wf_perp = wf - torch.outer(wf @ mu, mu)
        w.copy_(wf_perp.to(w.dtype))

    def remove(self) -> None:
        if self.handle is not None:
            self.handle.remove()
            self.handle = None


@torch.no_grad()
def calibrate_l8_mean_ray_on_train_tokens(
    ckpt_path: str,
    train_tokens: torch.Tensor,
    device: torch.device,
    layer_idx: int = 8,
) -> torch.Tensor:
    """
    Computes initial unit DC carrier ray `mu_0` for `layers[layer_idx].router`
    on `4,096` disjoint `train_tokens` (`32 x 128`).
    """
    m = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_path, device=device)
    m.eval()
    calib_xb = train_tokens[:4096].view(32, 128).to(device)
    acc = torch.zeros(m.d_model, dtype=torch.float64, device=device)
    n_tok = 0
    for s in range(0, calib_xb.size(0), 8):
        xb = calib_xb[s : s + 8]
        x = m.tok_embed(xb)
        prev = torch.zeros_like(x)
        for li, blk in enumerate(m.layers):
            cap: Dict[str, torch.Tensor] = {}
            if li == layer_idx:
                hd = blk.router.register_forward_hook(lambda _m, inp, _o: cap.__setitem__("h", inp[0].detach()))
                xn, _ = blk(x, -0.1 * prev if m.use_nextgen_geometry else None)
                hd.remove()
                hm = cap["h"].reshape(-1, m.d_model).double()
                acc += hm.sum(dim=0)
                n_tok += hm.size(0)
                break
            xn, _ = blk(x, -0.1 * prev if m.use_nextgen_geometry else None)
            prev, x = x, xn
    mu0 = F.normalize((acc / max(1, n_tok)).float(), dim=0)
    del m
    gc.collect()
    torch.cuda.empty_cache()
    return mu0


@torch.no_grad()
def _measure_step0_l8_std(
    model: IMFNextGenPolytopeLM,
    eval_toks_4096: torch.Tensor,
    device: torch.device,
) -> Tuple[float, float]:
    """Measures step-0 L8 `raw_logit_std` and `live_logit_std` using the actual input seen by `router.proj`."""
    model.eval()
    xb0 = eval_toks_4096[:8].to(device)
    x0 = model.tok_embed(xb0)
    p0 = torch.zeros_like(x0)
    for li, blk in enumerate(model.layers):
        cap0: Dict[str, torch.Tensor] = {}
        # Hook `router.proj` input so any `router` forward_pre_hook (`RouterContainedMeanRayNuller`) IS included!
        hd0 = blk.router.proj.register_forward_hook(lambda _m, inp, _o: cap0.__setitem__("h_proj_in", inp[0].detach()))
        xn0, _ = blk(x0, -0.1 * p0 if model.use_nextgen_geometry else None)
        hd0.remove()
        if li == 8:
            rln, rll, _ = _compute_exact_raw_logits(blk.router, cap0["h_proj_in"])
            return (
                round(float(rln.std(dim=0).mean().item()), 4),
                round(float(rll.std(dim=0).mean().item()), 4),
            )
        p0, x0 = x0, xn0
    return 0.0, 0.0


@torch.no_grad()
def evaluate_with_router_proj_input(
    model: IMFNextGenPolytopeLM,
    eval_toks_4096: torch.Tensor,
    val_tokens: torch.Tensor,
    val_sft: list,
    device: torch.device,
) -> Dict[str, object]:
    """
    Wraps `evaluate_routing_upstream_and_ppl` AND overrides any hooked router's
    `raw_logit_token_std_mean` / `live_logit_token_std_mean` with the EXACT post-prehook
    input entering `blk.router.proj` (so `RouterContainedMeanRayNuller` is reflected in
    both `topk_idx` AND `raw_logit_token_std_mean`!).
    """
    base_res = evaluate_routing_upstream_and_ppl(
        model, eval_toks_4096, val_tokens, val_sft, device, include_upstream_h_moe=False
    )
    model.eval()
    n_layers = len(model.layers)
    n_experts = model.layers[0].router.num_experts
    nosnap_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    live_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    z_mean_acc = [0.0 for _ in range(n_layers)]
    z_std_acc = [0.0 for _ in range(n_layers)]
    n_chunks = 0

    for s in range(0, eval_toks_4096.size(0), 8):
        xb = eval_toks_4096[s : s + 8].to(device)
        x = model.tok_embed(xb)
        prev = torch.zeros_like(x)
        n_chunks += 1
        for li, blk in enumerate(model.layers):
            cap: Dict[str, torch.Tensor] = {}
            hd = blk.router.proj.register_forward_hook(lambda _m, inp, _o: cap.__setitem__("h_in", inp[0].detach()))
            x_next, _ = blk(x, -0.1 * prev if model.use_nextgen_geometry else None)
            hd.remove()
            rln, rll, z = _compute_exact_raw_logits(blk.router, cap["h_in"])
            nosnap_acc[li] += rln.double().std(dim=0).cpu()
            live_acc[li] += rll.double().std(dim=0).cpu()
            z_mean_acc[li] += float(z.mean(dim=0).norm().item())
            z_std_acc[li] += float(z.std(dim=0).mean().item())
            prev, x = x, x_next

    for li in range(n_layers):
        base_res["layers"][li]["raw_logit_token_std_mean"] = round(
            float((nosnap_acc[li] / max(1, n_chunks)).mean().item()), 4
        )
        base_res["layers"][li]["live_logit_token_std_mean"] = round(
            float((live_acc[li] / max(1, n_chunks)).mean().item()), 4
        )
        base_res["layers"][li]["z_mean_norm"] = round(z_mean_acc[li] / max(1, n_chunks), 4)
        base_res["layers"][li]["z_coord_std"] = round(z_std_acc[li] / max(1, n_chunks), 4)

    l8_raw = float(base_res["layers"][8]["raw_logit_token_std_mean"])
    base_res["l8_raw_std_ratio_vs_1054b_0p2374"] = round(l8_raw / REF_1054B_L8_LOGIT_STD, 4)
    base_res["l8_raw_std_diff_vs_1054b_0p2374"] = round(l8_raw - REF_1054B_L8_LOGIT_STD, 4)
    return base_res


def run_arm_1000steps(
    arm_name: str,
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

    do_reinit = arm_name == "arm6_reinit_plus_null"
    do_dc_null = arm_name in ("arm5_null_only", "arm6_reinit_plus_null")
    do_rand_null = arm_name == "arm7_random_ray_control"
    use_old_bias_rule = arm_name == "arm4_control_old_rule"

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_path, device=device)
    model.gradient_checkpointing = False
    model.isotropy_weight = 0.0

    if do_reinit:
        _orthogonal_reinit_l8_proj(model, seed=seed)

    nuller: Optional[RouterContainedMeanRayNuller] = None
    null_ray_cos_with_dc = 0.0
    if do_dc_null:
        nuller = RouterContainedMeanRayNuller(
            model.layers[8].router, init_mu=init_mu_l8, ema_decay=0.99, track_ema=True
        )
        nuller.project_weights_orthogonal()
        null_ray_cos_with_dc = 1.0
    elif do_rand_null:
        gen_r = torch.Generator(device="cpu").manual_seed(seed + 17000)
        u_rand = F.normalize(
            torch.randn(model.d_model, generator=gen_r, dtype=torch.float32), dim=0
        ).to(device)
        null_ray_cos_with_dc = round(float((u_rand @ init_mu_l8).item()), 6)
        nuller = RouterContainedMeanRayNuller(
            model.layers[8].router, init_mu=u_rand, ema_decay=1.0, track_ema=False
        )
        nuller.project_weights_orthogonal()

    step0_raw, step0_live = _measure_step0_l8_std(model, eval_toks_4096, device)

    opt = model.make_optimizer(lr_muon=LR_MUON, lr_adamw=LR_ADAMW)
    steps = len(seeded_batches)
    milestones: Dict[str, Dict[str, object]] = {}
    step1_grad = 0.0
    final_ce = 0.0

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
        if nuller is not None:
            nuller.project_weights_orthogonal()

        if use_old_bias_rule:
            for blk in model.layers:
                _old_uncentered_update(blk.router, gamma=BIAS_GAMMA)
        else:
            model.update_router_biases(gamma=BIAS_GAMMA)

        final_ce = float(ce.detach().item())

        if stp_idx in EVAL_MILESTONES:
            ev = evaluate_with_router_proj_input(model, eval_toks_4096, val_tokens, val_sft, device)
            milestones[f"step_{stp_idx}"] = ev
            l8m = ev["layers"][8]
            l11m = ev["layers"][11]
            print(
                f"    [{arm_name} seed={seed} step={stp_idx:4d}] SFT_PPL={ev['sft_val_ppl']:.4f} LM_PPL={ev['lm_val_ppl']:.4f} | "
                f"L8: active={l8m['active_experts']}/8 raw_std={l8m['raw_logit_token_std_mean']:.4f} "
                f"(vs 0.2374: {ev['l8_raw_std_diff_vs_1054b_0p2374']:+.4f}) "
                f"modal={l8m['modal_top2_pair']}({l8m['modal_pair_token_share']:.3f}) pairs={l8m['distinct_top2_pairs_used']} | "
                f"L11: active={l11m['active_experts']}/8 modal={l11m['modal_top2_pair']}({l11m['modal_pair_token_share']:.3f})",
                flush=True,
            )
            model.train()

    mu_cos_drift = 1.0
    if nuller is not None:
        mu_cos_drift = round(float((nuller.mu_ema @ init_mu_l8).item()), 6)
        nuller.remove()

    del opt, model
    gc.collect()
    torch.cuda.empty_cache()

    final_ev = milestones[f"step_{steps}"]
    return {
        "arm": arm_name,
        "seed": seed,
        "steps": steps,
        "step0_l8_raw_logit_std": step0_raw,
        "step0_l8_live_logit_std": step0_live,
        "step1_l8_proj_grad_norm": step1_grad,
        "init_null_ray_cos_with_step0_dc": null_ray_cos_with_dc,
        "mu_ema_cos_with_step0_calib": mu_cos_drift,
        "final_train_ce": round(final_ce, 4),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "milestones": milestones,
        "final": final_ev,
    }


def summarize_milestones(runs_by_arm: Dict[str, List[Dict[str, object]]]) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for m_step in EVAL_MILESTONES:
        m_key = f"step_{m_step}"
        arm4_sft = {
            int(r["seed"]): float(r["milestones"][m_key]["sft_val_ppl"])
            for r in runs_by_arm["arm4_control_old_rule"]
        }
        arm4_lm = {
            int(r["seed"]): float(r["milestones"][m_key]["lm_val_ppl"])
            for r in runs_by_arm["arm4_control_old_rule"]
        }
        step_summary: Dict[str, object] = {}
        for arm_name, runs in runs_by_arm.items():
            rs = sorted(runs, key=lambda r: int(r["seed"]))
            evs = [r["milestones"][m_key] for r in rs]
            sft_ppls = [float(e["sft_val_ppl"]) for e in evs]
            lm_ppls = [float(e["lm_val_ppl"]) for e in evs]
            sft_deltas = [float(evs[i]["sft_val_ppl"]) - arm4_sft[int(rs[i]["seed"])] for i in range(len(rs))]
            lm_deltas = [float(evs[i]["lm_val_ppl"]) - arm4_lm[int(rs[i]["seed"])] for i in range(len(rs))]

            l8_raw = [float(e["layers"][8]["raw_logit_token_std_mean"]) for e in evs]
            l8_live = [float(e["layers"][8]["live_logit_token_std_mean"]) for e in evs]
            l8_diff_0237 = [float(e["l8_raw_std_diff_vs_1054b_0p2374"]) for e in evs]
            l8_ratio_0237 = [float(e["l8_raw_std_ratio_vs_1054b_0p2374"]) for e in evs]
            l8_act = [float(e["layers"][8]["active_experts"]) for e in evs]
            l8_mod = [float(e["layers"][8]["modal_pair_token_share"]) for e in evs]
            l8_pairs = [float(e["layers"][8]["distinct_top2_pairs_used"]) for e in evs]

            l11_raw = [float(e["layers"][11]["raw_logit_token_std_mean"]) for e in evs]
            l11_act = [float(e["layers"][11]["active_experts"]) for e in evs]
            l11_mod = [float(e["layers"][11]["modal_pair_token_share"]) for e in evs]

            per_layer_raw = {
                f"L{li}": _stat_summary([float(e["layers"][li]["raw_logit_token_std_mean"]) for e in evs], 4)
                for li in range(12)
            }

            step_summary[arm_name] = {
                "sft_val_ppl": _stat_summary(sft_ppls, 4),
                "sft_val_ppl_delta_vs_arm4": _stat_summary(sft_deltas, 4),
                "lm_val_ppl": _stat_summary(lm_ppls, 4),
                "lm_val_ppl_delta_vs_arm4": _stat_summary(lm_deltas, 4),
                "L8": {
                    "active_experts": _stat_summary(l8_act, 2),
                    "modal_pair_token_share": _stat_summary(l8_mod, 4),
                    "distinct_top2_pairs_used": _stat_summary(l8_pairs, 2),
                    "raw_logit_token_std_mean": _stat_summary(l8_raw, 4),
                    "live_logit_token_std_mean": _stat_summary(l8_live, 4),
                    "diff_vs_1054b_0p2374": _stat_summary(l8_diff_0237, 4),
                    "ratio_vs_1054b_0p2374": _stat_summary(l8_ratio_0237, 4),
                },
                "L11": {
                    "active_experts": _stat_summary(l11_act, 2),
                    "modal_pair_token_share": _stat_summary(l11_mod, 4),
                    "raw_logit_token_std_mean": _stat_summary(l11_raw, 4),
                },
                "per_layer_raw_logit_std": per_layer_raw,
            }
        out[m_key] = step_summary
    return out


def main() -> None:
    t_all = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_381m = "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"
    out_path = Path("benchmark_results/l8_router_nulling_1000step_3seed.json")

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

    arm_order = [
        "arm4_control_old_rule",
        "arm5_null_only",
        "arm6_reinit_plus_null",
        "arm7_random_ray_control",
    ]
    runs_by_arm: Dict[str, List[Dict[str, object]]] = {a: [] for a in arm_order}
    if out_path.exists():
        existing = json.loads(out_path.read_text(encoding="utf-8"))
        for a, prev_runs in existing.get("runs_by_arm", {}).items():
            if a in runs_by_arm and isinstance(prev_runs, list):
                runs_by_arm[a] = prev_runs

    for arm_name in arm_order:
        done_seeds = {int(r["seed"]) for r in runs_by_arm[arm_name]}
        for seed in SEEDS:
            if seed in done_seeds:
                print(f"[*] Skipping already-completed {arm_name} | seed={seed}", flush=True)
                continue
            print(f"\n>>> Running {arm_name} | seed={seed} | steps={STEPS_PER_RUN} ...", flush=True)
            res = run_arm_1000steps(
                arm_name=arm_name,
                seed=seed,
                ckpt_path=ckpt_381m,
                init_mu_l8=init_mu_l8,
                seeded_batches=batches_by_seed[seed],
                eval_toks_4096=eval_toks_4096,
                val_tokens=val_tokens,
                val_sft=buckets["val"],
                device=device,
            )
            runs_by_arm[arm_name].append(res)
            print(f"    [FINISHED {arm_name} seed={seed} in {res['elapsed_sec']}s]", flush=True)

            partial = {
                "experiment": "L8_router_mean_ray_nulling_1000step_x_3seed",
                "checkpoint_inspected": ckpt_381m,
                "reference_1054b_l8_logit_std": REF_1054B_L8_LOGIT_STD,
                "probe_source": probe_src,
                "config": {
                    "seeds": list(SEEDS),
                    "steps_per_run": STEPS_PER_RUN,
                    "eval_milestones": list(EVAL_MILESTONES),
                    "batch_size": BATCH_SIZE,
                    "seq_len": 512,
                    "lr_muon": LR_MUON,
                    "lr_adamw": LR_ADAMW,
                    "bias_gamma": BIAS_GAMMA,
                    "norm2_modified": False,
                    "router_nulling_scope": "layers.8.router forward_pre_hook + proj weight orthogonal projection",
                },
                "runs_by_arm": runs_by_arm,
            }
            out_path.write_text(json.dumps(partial, indent=2) + "\n", encoding="utf-8")

    milestone_summaries = summarize_milestones(runs_by_arm)
    final_payload = {
        "experiment": "L8_router_mean_ray_nulling_1000step_x_3seed",
        "checkpoint_inspected": ckpt_381m,
        "reference_1054b_l8_logit_std": REF_1054B_L8_LOGIT_STD,
        "probe_source": probe_src,
        "total_elapsed_sec": round(time.perf_counter() - t_all, 2),
        "config": {
            "seeds": list(SEEDS),
            "steps_per_run": STEPS_PER_RUN,
            "eval_milestones": list(EVAL_MILESTONES),
            "batch_size": BATCH_SIZE,
            "seq_len": 512,
            "lr_muon": LR_MUON,
            "lr_adamw": LR_ADAMW,
            "bias_gamma": BIAS_GAMMA,
            "norm2_modified": False,
            "router_nulling_scope": "layers.8.router forward_pre_hook + proj weight orthogonal projection",
        },
        "milestone_summaries": milestone_summaries,
        "runs_by_arm": runs_by_arm,
    }
    out_path.write_text(json.dumps(final_payload, indent=2) + "\n", encoding="utf-8")

    print(f"\n[✓] Saved 1,000-step x 3-seed router nulling ablation to {out_path} in {final_payload['total_elapsed_sec']}s", flush=True)
    for m_step in EVAL_MILESTONES:
        mk = f"step_{m_step}"
        print(f"\n=== Milestone {mk} ===", flush=True)
        for arm_name in arm_order:
            s = milestone_summaries[mk][arm_name]
            print(
                f"  {arm_name:22s} | SFT={s['sft_val_ppl']['mean']:.4f}±{s['sft_val_ppl']['std']:.4f} "
                f"(ΔArm4={s['sft_val_ppl_delta_vs_arm4']['mean']:+.4f}) | "
                f"L8 active={s['L8']['active_experts']['mean']:.2f}/8 "
                f"modal={s['L8']['modal_pair_token_share']['mean']:.4f} "
                f"raw_std={s['L8']['raw_logit_token_std_mean']['mean']:.4f}±{s['L8']['raw_logit_token_std_mean']['std']:.4f} "
                f"(vs 0.2374: {s['L8']['diff_vs_1054b_0p2374']['mean']:+.4f}, {s['L8']['ratio_vs_1054b_0p2374']['mean']:.2f}x) | "
                f"L11 active={s['L11']['active_experts']['mean']:.2f}/8 modal={s['L11']['modal_pair_token_share']['mean']:.4f}",
                flush=True,
            )


if __name__ == "__main__":
    main()
