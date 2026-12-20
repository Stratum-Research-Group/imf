#!/usr/bin/env python3
"""
scripts/run_l8_router_4arm_ablation.py
======================================
4-Arm x 3-Seed (`12` runs total) Matched-Step Factorial Repair Ablation for
Layer 8 (`layers.8.router`) on `checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf` (`381M`).

Arms (all matched on exact SFT step count and per-seed batch sequence):
  1. `arm1_reinit_only`:
       Orthogonal re-init of `layers.8.router.proj.weight` (seeded per run seed),
       no router/spectral regulariser, mean-centred `update_router_biases(gamma=0.06)`.
  2. `arm2_regulariser_only`:
       `layers.8.router.proj.weight` untouched; SpectralMonitor/variance regulariser
       (`isotropic_spectral_covariance_loss` on model latents + per-layer router
       projections `z` and block-normalized spherical latents `z_blocks`),
       mean-centred `update_router_biases(gamma=0.06)`.
  3. `arm3_both`:
       Exact same seeded orthogonal re-init of `layers.8.router.proj.weight` as Arm 1
       PLUS exact same SpectralMonitor/variance regulariser as Arm 2,
       mean-centred `update_router_biases(gamma=0.06)`.
  4. `arm4_control_old_rule`:
       Untouched checkpoint, no regulariser, OLD uncentred bias update rule
       (`router.expert_bias.add_(step).clamp_(-8.0, 8.0)`), exact same SFT step count
       and per-seed batch sequence so PPL and routing comparisons are step-matched.

Also records full upstream `h_moe = blk.norm2(x_mid, -0.1 * x)` diagnostics across
`L0..L11` (token norm, mean-vector norm, coordinate std, mean pairwise cosine, PCA
`effective_rank` and `top1_ratio`) on both `381M` and `1.054B` (`wave12_sft`) so that
if `L8` `logit_std` remains `< 0.06`, the upstream feed into `layers.8.router` is
quantified directly.

Does NOT modify any `.imf` checkpoint on disk.
"""

from __future__ import annotations

import gc
import json
import math
import random
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.clutch_inspector import _load_real_validation_token_batches
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_blackwell_ops import blackwell_cross_entropy, matryoshka_e8_ste_quantize
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM, isotropic_spectral_covariance_loss
from imf.spectral_diagnostics import SpectralMonitor
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus, eval_lm_ppl, eval_sft_loss
from scripts.run_wave2_1b_and_pal import build_strict_holdout_buckets
from train_nextgen_polytope_lm import _stratified_chunk_split


SEEDS: Tuple[int, ...] = (101, 202, 303)
STEPS_PER_RUN: int = 120
BATCH_SIZE: int = 8
LR_MUON: float = 0.0008
LR_ADAMW: float = 8.0e-5
BIAS_GAMMA: float = 0.06
MODEL_ISOTROPY_WEIGHT: float = 0.25
ROUTER_ISOTROPY_WEIGHT: float = 0.25


def _old_uncentered_update(router: nn.Module, gamma: float = BIAS_GAMMA) -> None:
    total = float(router.last_expert_counts.sum().item())
    if total <= 0.0:
        return
    avg = total / router.num_experts
    rel_err = ((avg - router.last_expert_counts) / (avg + 1e-6)).clamp(-1.0, 1.0)
    scale = float(router.logit_scale.abs().clamp(min=1.0, max=32.0).item())
    denom = math.sqrt(float(router.r_dim)) if getattr(router, "r_dim", 32) != 32 else 2.8284271247461903
    step = gamma * (scale / denom) * rel_err
    router.expert_bias.add_(step).clamp_(-8.0, 8.0)
    router.last_expert_counts.zero_()


def _compute_exact_raw_logits(router: nn.Module, h_moe: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Computes BOTH:
      - `rl_no_snap`: block-normalized pre-Matryoshka raw logits (matches `audit_router_bias_before_after.py` metric)
      - `rl_live`: exact forward-path post-Matryoshka raw logits used by `DebiasedE8ProductVoronoiRouter.forward`
      - `z`: pre-normalization linear projection `router.proj(h_moe)`
    """
    d_model = router.d_model
    z = router.proj(h_moe.reshape(-1, d_model).to(router.proj.weight.dtype)).float()
    block_dim = 24 if getattr(router, "r_dim", 32) % 24 == 0 and hasattr(router, "_leech_snap_unit") else 8
    zb = F.normalize(z.view(-1, block_dim), dim=-1, eps=1e-6)
    cn = F.normalize(router.centroids.float(), dim=-1, eps=1e-6)
    scale = router.logit_scale.float().abs().clamp(min=1.0, max=32.0)

    zlat_nosnap = F.normalize(zb.view(-1, router.r_dim), dim=-1, eps=1e-6)
    rl_no_snap = (zlat_nosnap @ cn.T) * scale

    if block_dim == 8:
        q_ste, _ = matryoshka_e8_ste_quantize(zb * 1.4142135, shells=router.matryoshka_shells)
        zq = 0.5 * zb + 0.5 * (q_ste / 1.4142135)
    else:
        q_ste, _ = router._leech_snap_unit(zb)
        zq = 0.5 * zb + 0.5 * q_ste
    zlat_live = F.normalize(zq.view(-1, router.r_dim), dim=-1, eps=1e-6)
    rl_live = (zlat_live @ cn.T) * scale
    return rl_no_snap, rl_live, z


@torch.no_grad()
def evaluate_routing_upstream_and_ppl(
    model: IMFNextGenPolytopeLM,
    eval_toks_4096: torch.Tensor,
    val_tokens: torch.Tensor,
    val_sft: list,
    device: torch.device,
    include_upstream_h_moe: bool = False,
) -> Dict[str, object]:
    """
    Evaluates exact live routing across all 32 sequences (`32 x 128 = 4,096` tokens,
    `8,192` top-2 expert assignments) using hooks on `blk.router` so `h_moe` is the
    TRUE `blk.norm2(x_mid, -0.1 * x)` input fed to `blk.router` during `model(xb)`!
    Also computes both `raw_logit_token_std_mean` (pre-snap, matching prior audit script)
    and `live_logit_token_std_mean` (exact post-Matryoshka forward logits), plus LM & SFT Val PPL.
    """
    model.eval()
    n_layers = len(model.layers)
    n_experts = model.layers[0].router.num_experts
    counts_per_layer = [torch.zeros(n_experts, dtype=torch.long) for _ in range(n_layers)]
    nosnap_stds_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    live_stds_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    z_mean_norm_acc = [0.0 for _ in range(n_layers)]
    z_coord_std_acc = [0.0 for _ in range(n_layers)]
    pair_counters = [Counter() for _ in range(n_layers)]
    h_moe_samples: List[List[torch.Tensor]] = [[] for _ in range(n_layers)]
    n_chunks = 0

    for s in range(0, eval_toks_4096.size(0), 8):
        xb = eval_toks_4096[s : s + 8].to(device)
        x = model.tok_embed(xb)
        prev = torch.zeros_like(x)
        n_chunks += 1
        for li, blk in enumerate(model.layers):
            captured: Dict[str, torch.Tensor] = {}

            def _hk(_mod, inp, _out):
                captured["h_moe"] = inp[0].detach()

            hd = blk.router.register_forward_hook(_hk)
            x_next, bm = blk(x, -0.1 * prev if model.use_nextgen_geometry else None)
            hd.remove()

            h_moe = captured["h_moe"]
            if include_upstream_h_moe and n_chunks <= 2:
                # Pool 2,048 tokens for exact upstream PCA / cosine diagnostics
                h_moe_samples[li].append(h_moe.reshape(-1, model.d_model).float().cpu())

            rl_nosnap, rl_live, z = _compute_exact_raw_logits(blk.router, h_moe)
            nosnap_stds_acc[li] += rl_nosnap.double().std(dim=0).cpu()
            live_stds_acc[li] += rl_live.double().std(dim=0).cpu()
            z_mean_norm_acc[li] += float(z.mean(dim=0).norm().item())
            z_coord_std_acc[li] += float(z.std(dim=0).mean().item())

            tk = bm["topk_idx"].reshape(-1, 2).detach().cpu()
            counts_per_layer[li] += torch.bincount(tk.reshape(-1), minlength=n_experts)
            for p0, p1 in tk.tolist():
                a, b = (p0, p1) if p0 <= p1 else (p1, p0)
                pair_counters[li][(a, b)] += 1
            prev, x = x, x_next

    _, lm_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=512)
    _, sft_ppl = eval_sft_loss(model, val_sft, device)

    # Pooled final-latent SpectralMonitor report across 8 x 512 = 4,096 validation tokens
    mon = SpectralMonitor(model.d_model)
    n_seq = min(8, val_tokens.numel() // 512)
    for i in range(n_seq):
        seq = val_tokens[i * 512 : (i + 1) * 512].unsqueeze(0).to(device)
        x_s = model.tok_embed(seq)
        p_s = torch.zeros_like(x_s)
        for blk in model.layers:
            x_n, _ = blk(x_s, -0.1 * p_s if model.use_nextgen_geometry else None)
            p_s, x_s = x_s, x_n
        lat = model.norm_f(x_s).reshape(-1, model.d_model).float()
        mon.update(lat)
    spec_rep = mon.report()

    total_tokens = int(eval_toks_4096.numel())
    per_layer: List[Dict[str, object]] = []
    for li in range(n_layers):
        c = counts_per_layer[li]
        b = model.layers[li].router.expert_bias.detach().float().cpu()
        nosnap_std = float((nosnap_stds_acc[li] / max(1, n_chunks)).mean().item())
        live_std = float((live_stds_acc[li] / max(1, n_chunks)).mean().item())
        top_pair, top_pair_cnt = pair_counters[li].most_common(1)[0]
        probs = c.double() / max(1, int(c.sum().item()))
        nz = probs[probs > 0]
        load_ent_norm = float(-(nz * torch.log2(nz)).sum().item() / math.log2(n_experts))

        entry: Dict[str, object] = {
            "layer": li,
            "active_experts": int((c > 0).sum().item()),
            "top2_counts": c.tolist(),
            "expert_bias": [round(float(v), 3) for v in b.tolist()],
            "expert_bias_mean": round(float(b.mean().item()), 4),
            "raw_logit_token_std_mean": round(nosnap_std, 4),
            "live_logit_token_std_mean": round(live_std, 4),
            "z_mean_norm": round(z_mean_norm_acc[li] / max(1, n_chunks), 4),
            "z_coord_std": round(z_coord_std_acc[li] / max(1, n_chunks), 4),
            "modal_top2_pair": list(top_pair),
            "modal_pair_token_share": round(top_pair_cnt / max(1, total_tokens), 4),
            "distinct_top2_pairs_used": len(pair_counters[li]),
            "normalized_bank_load_entropy": round(load_ent_norm, 4),
        }

        if include_upstream_h_moe and h_moe_samples[li]:
            hm = torch.cat(h_moe_samples[li], dim=0)  # [2048, D]
            hm_mean = hm.mean(dim=0)
            hm_c = hm - hm_mean
            u = F.normalize(hm[:512], dim=-1)
            cos_off = float(((u @ u.T).sum().item() - 512.0) / (512.0 * 511.0))
            sv = torch.linalg.svdvals(hm_c)
            eig = sv.pow(2)
            p = eig / eig.sum().clamp(min=1e-12)
            erank = float(torch.exp(-(p * (p + 1e-12).log()).sum()).item())
            pr = float((eig.sum().pow(2) / eig.pow(2).sum().clamp(min=1e-12)).item())
            w_proj = model.layers[li].router.proj.weight.detach().float().cpu()
            w_sv = torch.linalg.svdvals(w_proj)
            # Alignment of router.proj row space with the constant mean direction of h_moe:
            mean_unit = F.normalize(hm_mean.unsqueeze(0), dim=-1).squeeze(0)
            proj_on_mean = float((w_proj @ mean_unit).norm().item() / w_proj.norm().clamp(min=1e-12).item())
            entry["upstream_h_moe"] = {
                "token_rms_norm": round(float(hm.norm(dim=-1).mean().item()), 4),
                "mean_vec_norm": round(float(hm_mean.norm().item()), 4),
                "mean_to_token_norm_ratio": round(float(hm_mean.norm().item() / hm.norm(dim=-1).mean().item()), 4),
                "centered_coord_std": round(float(hm_c.std(dim=0).mean().item()), 4),
                "pairwise_token_cosine": round(cos_off, 4),
                "centered_effective_rank": round(erank, 2),
                "centered_participation_ratio": round(pr, 2),
                "centered_top1_ratio": round(float(p[0].item()), 4),
                "proj_weight_frob": round(float(w_proj.norm().item()), 4),
                "proj_sv_max": round(float(w_sv[0].item()), 4),
                "proj_sv_min": round(float(w_sv[-1].item()), 4),
                "proj_mean_ray_alignment": round(proj_on_mean, 4),
            }

        per_layer.append(entry)

    return {
        "eval_tokens": total_tokens,
        "top2_assignments_total": total_tokens * 2,
        "lm_val_ppl": round(lm_ppl, 4),
        "sft_val_ppl": round(sft_ppl, 4),
        "final_latent_spectral_monitor": {
            "effective_rank": round(float(spec_rep["effective_rank"]), 2),
            "participation_ratio": round(float(spec_rep["participation_ratio"]), 2),
            "top1_ratio": round(float(spec_rep["top1_ratio"]), 4),
        },
        "layers": per_layer,
    }


def _orthogonal_reinit_l8_proj(model: IMFNextGenPolytopeLM, seed: int) -> None:
    """Deterministic seeded orthogonal re-init of `layers.8.router.proj.weight` (`[32, 768]`)."""
    with torch.no_grad():
        gen = torch.Generator(device="cpu").manual_seed(seed + 8000)
        w_param = model.layers[8].router.proj.weight
        w_fp32 = torch.empty(w_param.shape, dtype=torch.float32, device="cpu")
        nn.init.orthogonal_(w_fp32, generator=gen)
        w_param.copy_(w_fp32.to(device=w_param.device, dtype=w_param.dtype))


def _router_spectral_variance_loss(z_list: List[torch.Tensor]) -> torch.Tensor:
    """
    Per-router SpectralMonitor / variance + isotropy regulariser:
      1. `isotropic_spectral_covariance_loss(z_l, var_target=0.50)` on pre-norm `z = router.proj(h_moe)`
         (prevents variance & rank collapse of `router.proj` outputs).
      2. `isotropic_spectral_covariance_loss(z_blocks_l, var_target=0.18)` on block-normalized
         `z_blocks = F.normalize(z.view(-1, 8), dim=-1).view(-1, 32)` (directly spreads tokens across
         distinct directions on `(S^7)^4`, where `raw_logits` lives!).
    """
    terms = []
    for z_l in z_list:
        zf = z_l.float()
        zb = F.normalize(zf.view(-1, 8), dim=-1, eps=1e-6).view(-1, zf.size(-1))
        terms.append(
            isotropic_spectral_covariance_loss(zf, max_tokens=512, var_target=0.50)
            + isotropic_spectral_covariance_loss(zb, max_tokens=512, var_target=0.18)
        )
    return torch.stack(terms).mean()


def _build_seeded_batches(
    sft_pool: List[Tuple[List[int], List[int]]],
    seed: int,
    steps: int,
    batch_size: int,
) -> List[List[Tuple[List[int], List[int]]]]:
    rng = random.Random(seed)
    return [
        [sft_pool[rng.randrange(len(sft_pool))] for _ in range(batch_size)]
        for _ in range(steps)
    ]


def run_single_arm_seed(
    arm_name: str,
    seed: int,
    ckpt_path: str,
    seeded_batches: List[List[Tuple[List[int], List[int]]]],
    eval_toks_4096: torch.Tensor,
    val_tokens: torch.Tensor,
    val_sft: list,
    device: torch.device,
) -> Dict[str, object]:
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    do_reinit = arm_name in ("arm1_reinit_only", "arm3_both")
    do_reg = arm_name in ("arm2_regulariser_only", "arm3_both")
    use_old_bias_rule = arm_name == "arm4_control_old_rule"

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_path, device=device)
    model.gradient_checkpointing = False
    model.isotropy_weight = MODEL_ISOTROPY_WEIGHT if do_reg else 0.0

    if do_reinit:
        _orthogonal_reinit_l8_proj(model, seed=seed)

    # Record step-0 L8 logit_std right after setup (before step 1)
    model.eval()
    with torch.no_grad():
        xb0 = eval_toks_4096[:8].to(device)
        x0 = model.tok_embed(xb0)
        p0 = torch.zeros_like(x0)
        step0_l8_nosnap_std = 0.0
        step0_l8_live_std = 0.0
        for li, blk in enumerate(model.layers):
            cap0: Dict[str, torch.Tensor] = {}
            hd0 = blk.router.register_forward_hook(lambda _m, inp, _o: cap0.__setitem__("h", inp[0].detach()))
            xn0, _ = blk(x0, -0.1 * p0 if model.use_nextgen_geometry else None)
            hd0.remove()
            if li == 8:
                rln, rll, _ = _compute_exact_raw_logits(blk.router, cap0["h"])
                step0_l8_nosnap_std = round(float(rln.std(dim=0).mean().item()), 4)
                step0_l8_live_std = round(float(rll.std(dim=0).mean().item()), 4)
                break
            p0, x0 = x0, xn0

    opt = model.make_optimizer(lr_muon=LR_MUON, lr_adamw=LR_ADAMW)
    z_captures: List[torch.Tensor] = []
    handles = []
    if do_reg:
        handles = [
            blk.router.proj.register_forward_hook(lambda _m, _inp, out: z_captures.append(out))
            for blk in model.layers
        ]

    model.train()
    steps = len(seeded_batches)
    final_ce = 0.0
    final_router_reg = 0.0
    final_model_iso = 0.0
    l8_grad_norm_step1 = 0.0

    for stp_idx, batch in enumerate(seeded_batches, start=1):
        # Cosine schedule with 12-step warmup matched identically across all 4 arms
        lr_m = (
            (stp_idx / 12.0)
            if stp_idx <= 12
            else (0.20 + 0.80 * 0.5 * (1.0 + math.cos(math.pi * ((stp_idx - 12) / max(1, steps - 12)))))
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
        z_captures.clear()
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            lg, mt = model(xb)
            ce = blackwell_cross_entropy(lg, yb, ignore_index=-100)
            loss = ce + mt["aux_loss"]
            if do_reg:
                r_reg = _router_spectral_variance_loss(z_captures)
                loss = loss + MODEL_ISOTROPY_WEIGHT * mt["isotropy_loss"] + ROUTER_ISOTROPY_WEIGHT * r_reg
                final_router_reg = float(r_reg.detach().item())
                final_model_iso = float(mt["isotropy_loss"].detach().item())
            loss.backward()

        if stp_idx == 1 and model.layers[8].router.proj.weight.grad is not None:
            l8_grad_norm_step1 = round(
                float(model.layers[8].router.proj.weight.grad.detach().float().norm().item()), 6
            )

        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if use_old_bias_rule:
            for blk in model.layers:
                _old_uncentered_update(blk.router, gamma=BIAS_GAMMA)
        else:
            model.update_router_biases(gamma=BIAS_GAMMA)
        final_ce = float(ce.detach().item())

    for h in handles:
        h.remove()
    z_captures.clear()
    del opt
    torch.cuda.empty_cache()

    eval_res = evaluate_routing_upstream_and_ppl(
        model,
        eval_toks_4096,
        val_tokens,
        val_sft,
        device,
        include_upstream_h_moe=(seed == SEEDS[0]),
    )
    elapsed_s = round(time.perf_counter() - t0, 2)

    del model
    gc.collect()
    torch.cuda.empty_cache()

    eval_res.update(
        {
            "arm": arm_name,
            "seed": seed,
            "steps": steps,
            "step0_l8_raw_logit_std": step0_l8_nosnap_std,
            "step0_l8_live_logit_std": step0_l8_live_std,
            "step1_l8_proj_grad_norm": l8_grad_norm_step1,
            "final_train_ce": round(final_ce, 4),
            "final_router_reg_loss": round(final_router_reg, 4),
            "final_model_isotropy_loss": round(final_model_iso, 4),
            "elapsed_sec": elapsed_s,
        }
    )
    return eval_res


def _stat_summary(vals: List[float], ndigits: int = 4) -> Dict[str, float]:
    m = statistics.mean(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return {
        "mean": round(m, ndigits),
        "std": round(sd, ndigits),
        "min": round(min(vals), ndigits),
        "median": round(statistics.median(vals), ndigits),
        "max": round(max(vals), ndigits),
        "per_seed": [round(v, ndigits) for v in vals],
    }


def summarize_arms(runs_by_arm: Dict[str, List[Dict[str, object]]]) -> Dict[str, object]:
    arm4_sft_by_seed = {
        int(r["seed"]): float(r["sft_val_ppl"]) for r in runs_by_arm["arm4_control_old_rule"]
    }
    arm4_lm_by_seed = {
        int(r["seed"]): float(r["lm_val_ppl"]) for r in runs_by_arm["arm4_control_old_rule"]
    }

    summary: Dict[str, object] = {}
    for arm_name, runs in runs_by_arm.items():
        runs_sorted = sorted(runs, key=lambda r: int(r["seed"]))
        sft_ppls = [float(r["sft_val_ppl"]) for r in runs_sorted]
        lm_ppls = [float(r["lm_val_ppl"]) for r in runs_sorted]
        sft_deltas = [float(r["sft_val_ppl"]) - arm4_sft_by_seed[int(r["seed"])] for r in runs_sorted]
        lm_deltas = [float(r["lm_val_ppl"]) - arm4_lm_by_seed[int(r["seed"])] for r in runs_sorted]

        l8_active = [float(r["layers"][8]["active_experts"]) for r in runs_sorted]
        l8_modal = [float(r["layers"][8]["modal_pair_token_share"]) for r in runs_sorted]
        l8_pairs = [float(r["layers"][8]["distinct_top2_pairs_used"]) for r in runs_sorted]
        l8_std_raw = [float(r["layers"][8]["raw_logit_token_std_mean"]) for r in runs_sorted]
        l8_std_live = [float(r["layers"][8]["live_logit_token_std_mean"]) for r in runs_sorted]

        l11_active = [float(r["layers"][11]["active_experts"]) for r in runs_sorted]
        l11_modal = [float(r["layers"][11]["modal_pair_token_share"]) for r in runs_sorted]
        l11_pairs = [float(r["layers"][11]["distinct_top2_pairs_used"]) for r in runs_sorted]
        l11_std_raw = [float(r["layers"][11]["raw_logit_token_std_mean"]) for r in runs_sorted]
        l11_std_live = [float(r["layers"][11]["live_logit_token_std_mean"]) for r in runs_sorted]

        per_layer_logit_std_raw = {}
        per_layer_logit_std_live = {}
        per_layer_active = {}
        per_layer_modal_share = {}
        for li in range(12):
            per_layer_logit_std_raw[f"L{li}"] = _stat_summary(
                [float(r["layers"][li]["raw_logit_token_std_mean"]) for r in runs_sorted], 4
            )
            per_layer_logit_std_live[f"L{li}"] = _stat_summary(
                [float(r["layers"][li]["live_logit_token_std_mean"]) for r in runs_sorted], 4
            )
            per_layer_active[f"L{li}"] = _stat_summary(
                [float(r["layers"][li]["active_experts"]) for r in runs_sorted], 2
            )
            per_layer_modal_share[f"L{li}"] = _stat_summary(
                [float(r["layers"][li]["modal_pair_token_share"]) for r in runs_sorted], 4
            )

        summary[arm_name] = {
            "sft_val_ppl": _stat_summary(sft_ppls, 4),
            "sft_val_ppl_delta_vs_arm4_matched_seed": _stat_summary(sft_deltas, 4),
            "lm_val_ppl": _stat_summary(lm_ppls, 4),
            "lm_val_ppl_delta_vs_arm4_matched_seed": _stat_summary(lm_deltas, 4),
            "L8": {
                "active_experts": _stat_summary(l8_active, 2),
                "modal_pair_token_share": _stat_summary(l8_modal, 4),
                "distinct_top2_pairs_used": _stat_summary(l8_pairs, 2),
                "raw_logit_token_std_mean": _stat_summary(l8_std_raw, 4),
                "live_logit_token_std_mean": _stat_summary(l8_std_live, 4),
            },
            "L11": {
                "active_experts": _stat_summary(l11_active, 2),
                "modal_pair_token_share": _stat_summary(l11_modal, 4),
                "distinct_top2_pairs_used": _stat_summary(l11_pairs, 2),
                "raw_logit_token_std_mean": _stat_summary(l11_std_raw, 4),
                "live_logit_token_std_mean": _stat_summary(l11_std_live, 4),
            },
            "per_layer_raw_logit_std": per_layer_logit_std_raw,
            "per_layer_live_logit_std": per_layer_logit_std_live,
            "per_layer_active_experts": per_layer_active,
            "per_layer_modal_share": per_layer_modal_share,
        }
    return summary


def main() -> None:
    t_all = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_381m = "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"
    ckpt_1b = "checkpoints/imf_nextgen_clutch_1b_wave12_sft.imf"
    out_path = Path("benchmark_results/l8_router_4arm_3seed_ablation.json")

    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    _, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    sft_pool = buckets["code"] + buckets["math_pal"]
    eval_toks_4096, probe_src = _load_real_validation_token_batches(128, 4096, tok.vocab_size)

    print(f"[*] Evaluating static untouched 381M baseline + upstream h_moe diagnostics ({ckpt_381m})...", flush=True)
    m_base = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_381m, device=device)
    static_381m = evaluate_routing_upstream_and_ppl(
        m_base, eval_toks_4096, val_tokens, buckets["val"], device, include_upstream_h_moe=True
    )
    del m_base
    gc.collect()
    torch.cuda.empty_cache()

    ref_1b_upstream = None
    if Path(ckpt_1b).exists():
        print(f"[*] Evaluating 1.054B reference upstream h_moe + router profile ({ckpt_1b})...", flush=True)
        m_1b = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_1b, device=device)
        ref_1b_upstream = evaluate_routing_upstream_and_ppl(
            m_1b, eval_toks_4096, val_tokens, buckets["val"], device, include_upstream_h_moe=True
        )
        del m_1b
        gc.collect()
        torch.cuda.empty_cache()

    # Pre-build exact per-seed SFT batch sequences so all 4 arms see identical data per seed
    batches_by_seed = {
        s: _build_seeded_batches(sft_pool, seed=s, steps=STEPS_PER_RUN, batch_size=BATCH_SIZE)
        for s in SEEDS
    }

    arm_order = [
        "arm1_reinit_only",
        "arm2_regulariser_only",
        "arm3_both",
        "arm4_control_old_rule",
    ]
    runs_by_arm: Dict[str, List[Dict[str, object]]] = {a: [] for a in arm_order}

    for arm_name in arm_order:
        for seed in SEEDS:
            print(f"\n>>> Running {arm_name} | seed={seed} | steps={STEPS_PER_RUN} ...", flush=True)
            res = run_single_arm_seed(
                arm_name=arm_name,
                seed=seed,
                ckpt_path=ckpt_381m,
                seeded_batches=batches_by_seed[seed],
                eval_toks_4096=eval_toks_4096,
                val_tokens=val_tokens,
                val_sft=buckets["val"],
                device=device,
            )
            runs_by_arm[arm_name].append(res)
            l8 = res["layers"][8]
            l11 = res["layers"][11]
            print(
                f"    [DONE {res['elapsed_sec']}s] SFT_PPL={res['sft_val_ppl']:.4f} LM_PPL={res['lm_val_ppl']:.4f} | "
                f"L8: active={l8['active_experts']}/8 raw_std={l8['raw_logit_token_std_mean']:.4f} "
                f"live_std={l8['live_logit_token_std_mean']:.4f} modal={l8['modal_top2_pair']}({l8['modal_pair_token_share']:.3f}) "
                f"pairs={l8['distinct_top2_pairs_used']} | "
                f"L11: active={l11['active_experts']}/8 raw_std={l11['raw_logit_token_std_mean']:.4f} "
                f"modal={l11['modal_top2_pair']}({l11['modal_pair_token_share']:.3f})",
                flush=True,
            )
            # Incremental checkpoint of JSON results
            partial_payload = {
                "experiment": "L8_router_4arm_x_3seed_factorial_ablation",
                "checkpoint_inspected": ckpt_381m,
                "reference_1b_checkpoint": ckpt_1b,
                "probe_source": probe_src,
                "config": {
                    "seeds": list(SEEDS),
                    "steps_per_run": STEPS_PER_RUN,
                    "batch_size": BATCH_SIZE,
                    "seq_len": 512,
                    "lr_muon": LR_MUON,
                    "lr_adamw": LR_ADAMW,
                    "bias_gamma": BIAS_GAMMA,
                    "model_isotropy_weight": MODEL_ISOTROPY_WEIGHT,
                    "router_isotropy_weight": ROUTER_ISOTROPY_WEIGHT,
                },
                "static_untouched_381m_baseline": static_381m,
                "reference_1054m_wave12_profile": ref_1b_upstream,
                "runs_by_arm": runs_by_arm,
            }
            out_path.write_text(json.dumps(partial_payload, indent=2) + "\n", encoding="utf-8")

    arm_summaries = summarize_arms(runs_by_arm)
    arm3_l8_mean_std = float(arm_summaries["arm3_both"]["L8"]["raw_logit_token_std_mean"]["mean"])
    final_payload = {
        "experiment": "L8_router_4arm_x_3seed_factorial_ablation",
        "checkpoint_inspected": ckpt_381m,
        "reference_1b_checkpoint": ckpt_1b,
        "probe_source": probe_src,
        "total_elapsed_sec": round(time.perf_counter() - t_all, 2),
        "config": {
            "seeds": list(SEEDS),
            "steps_per_run": STEPS_PER_RUN,
            "batch_size": BATCH_SIZE,
            "seq_len": 512,
            "lr_muon": LR_MUON,
            "lr_adamw": LR_ADAMW,
            "bias_gamma": BIAS_GAMMA,
            "model_isotropy_weight": MODEL_ISOTROPY_WEIGHT,
            "router_isotropy_weight": ROUTER_ISOTROPY_WEIGHT,
        },
        "arm3_l8_logit_std_under_0p06_diagnostic_triggered": bool(arm3_l8_mean_std < 0.06),
        "arm_summaries": arm_summaries,
        "static_untouched_381m_baseline": static_381m,
        "reference_1054m_wave12_profile": ref_1b_upstream,
        "runs_by_arm": runs_by_arm,
    }
    out_path.write_text(json.dumps(final_payload, indent=2) + "\n", encoding="utf-8")

    print(f"\n[✓] Saved full 4-arm x 3-seed results to {out_path} in {final_payload['total_elapsed_sec']}s", flush=True)
    for arm_name in arm_order:
        s = arm_summaries[arm_name]
        print(
            f"  {arm_name:24s} | SFT PPL={s['sft_val_ppl']['mean']:.4f}±{s['sft_val_ppl']['std']:.4f} "
            f"(ΔArm4={s['sft_val_ppl_delta_vs_arm4_matched_seed']['mean']:+.4f}) | "
            f"L8 active={s['L8']['active_experts']['mean']:.2f}/8 "
            f"modal={s['L8']['modal_pair_token_share']['mean']:.4f} "
            f"raw_std={s['L8']['raw_logit_token_std_mean']['mean']:.4f}±{s['L8']['raw_logit_token_std_mean']['std']:.4f} "
            f"live_std={s['L8']['live_logit_token_std_mean']['mean']:.4f} | "
            f"L11 active={s['L11']['active_experts']['mean']:.2f}/8 "
            f"modal={s['L11']['modal_pair_token_share']['mean']:.4f} "
            f"raw_std={s['L11']['raw_logit_token_std_mean']['mean']:.4f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
