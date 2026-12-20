#!/usr/bin/env python3
"""
scripts/run_from_scratch_router_dc_vs_rand_ablation.py
======================================================
From-Scratch `381M` (`768D / 12-Layer`) Pretraining Causal Ablation (`3` Seeds x `1,500` Steps,
`B=8, T=256` = `3.072M` token-steps/run on the `42.3M`-token stratified multi-domain corpus).

Strict Experimental Controls:
  1. Single causal factor ONLY:
     - `blk.norm2` (`BlackwellDualVortexRMSNorm`), `router.logit_scale` (untouched default learnable
       parameter, NO extra clamp/freeze/temperature regulariser), `isotropy_weight = 0.0` (so
       `SpectralMonitor` does not mask deep-layer collapse), centred `update_router_biases(gamma=0.12)`,
       initial parameter weights, optimizer, LR schedule, and exact step-by-step training batches
       are 100% IDENTICAL per seed across arms.
     - Only the rank-1 router-input operator inside `layers[l].router` (`l = 0..11`) differs:
           h_router^(l) = h^(l) - alpha * <h^(l), u^(l)> * u^(l),   ||u^(l)||_2 = 1.
  2. Alpha-scaled Random-Ray Causal Null (`arm_rand_alpha1`), plus Unmodified `alpha=0` Reference:
     - `arm_dc_alpha1` (`alpha = 1.0`, `ray_kind = "dc"`):
         Removes `1.0 * <h^(l), mu_ema^(l)> * mu_ema^(l)` inside all 12 routers (`L0..L11`) from
         step 1 of from-scratch pretraining (with `W_proj^(l) <- W_proj^(l) (I - mu_ema^(l) mu_ema^(l)^T)`).
     - `arm_rand_alpha1` (`alpha = 1.0`, `ray_kind = "rand"`):
         Primary causal null control: removes `1.0 * <h^(l), u_rand^(l)> * u_rand^(l)` (`||u_rand^(l)||_2 = 1`,
         seeded independently per `(seed, layer)`) with the exact same hook and `W_proj^(l)` orthogonal
         projection across all 12 routers, touching the exact same 1D subspace norm per layer as `arm_dc_alpha1`.
     - `arm_unmodified_alpha0` (`alpha = 0.0`, unmodified `HEAD` router):
         Zero ray removal (`I`), verifying how unmodified from-scratch `381M` (`isotropy_weight = 0.0`,
         centred bias rule) behaves across `L0..L11` and confirming `arm_rand_alpha1` vs `alpha = 0.0`.

Evaluates at milestones `steps in {500, 1000, 1500}`:
  - Validation LM Cross-Entropy & Perplexity (`eval_lm_ppl` on held-out `val_tokens` at `T=256`),
  - Full 12-layer (`L0..L11`) routing & geometry on the fixed `4,096`-token real validation probe set:
      `active_experts (/8)`, `modal_pair_token_share`, `distinct_top2_pairs_used (/28)`,
      `normalized_bank_load_entropy`, `raw_logit_token_std_mean`, `live_logit_token_std_mean`,
      upstream `h_moe` pairwise token cosine (`cos`), `mean_to_token_norm_ratio`, and
      `router.proj` alignment with `mean(h_moe)` (`proj_mean_ray_alignment`), plus `router.logit_scale`.
  - Paired seed-by-seed causal contrast `arm_dc_alpha1 - arm_rand_alpha1` (and vs `alpha = 0.0`).

Does NOT write or overwrite any `.imf` checkpoint on disk.
"""

from __future__ import annotations

import gc
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.clutch_inspector import _load_real_validation_token_batches
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import SpectralMonitor
from scripts.run_l8_router_4arm_ablation import _compute_exact_raw_logits, _stat_summary
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus, eval_lm_ppl
from train_nextgen_polytope_lm import _stratified_chunk_split


SEEDS: Tuple[int, ...] = (101, 202, 303)
STEPS_PER_RUN: int = 1500
EVAL_MILESTONES: Tuple[int, ...] = (500, 1000, 1500)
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


class PerLayerRouterRayDamper:
    """
    Attaches `h_router = h - alpha * <h, u_l> * u_l` (`||u_l||_2 = 1`) as a forward-pre-hook
    to `model.layers[l].router` (`blk.norm2` completely untouched).
    For `ray_kind == "dc"`, `u_l` initializes from the first training batch mean ray and updates
    via EMA (`0.98 * u_l + 0.02 * batch_mean_unit`) during `module.training`, freezing automatically
    during `model.eval()`. For `ray_kind == "rand"`, `u_l` is a fixed seeded unit-norm random vector.
    """

    def __init__(
        self,
        router: nn.Module,
        d_model: int,
        alpha: float,
        ray_kind: str,
        seed: int,
        layer_idx: int,
        device: torch.device,
        ema_decay: float = 0.98,
    ):
        self.router = router
        self.alpha = float(alpha)
        self.ray_kind = ray_kind
        self.ema_decay = ema_decay
        self.initialized_dc = False

        gen = torch.Generator(device="cpu").manual_seed(seed * 100 + layer_idx + 50000)
        u_init = F.normalize(torch.randn(d_model, generator=gen, dtype=torch.float32), dim=0).to(device)
        self.u = u_init
        self.handle = router.register_forward_pre_hook(self._pre_hook) if self.alpha > 0.0 else None

    def _pre_hook(self, module: nn.Module, args: Tuple[torch.Tensor, ...]):
        x = args[0]
        orig_dtype = x.dtype
        xf = x.float()
        if self.ray_kind == "dc" and module.training:
            with torch.no_grad():
                batch_mean = xf.reshape(-1, xf.size(-1)).mean(dim=0)
                bn = batch_mean.norm()
                if bn > 1e-6:
                    b_unit = batch_mean / bn
                    if not self.initialized_dc:
                        self.u = b_unit.clone()
                        self.initialized_dc = True
                    else:
                        if float((b_unit @ self.u).item()) < 0.0:
                            b_unit = -b_unit
                        self.u = F.normalize(
                            self.ema_decay * self.u + (1.0 - self.ema_decay) * b_unit,
                            dim=0,
                        )
        u = self.u
        proj_coeff = torch.matmul(xf, u)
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


@torch.no_grad()
def evaluate_from_scratch_model(
    model: IMFNextGenPolytopeLM,
    dampers: List[PerLayerRouterRayDamper],
    eval_toks_4096: torch.Tensor,
    val_tokens: torch.Tensor,
    device: torch.device,
) -> Dict[str, object]:
    """
    Evaluates:
      1. Held-out validation LM CE & PPL (`T = SEQ_LEN = 256`).
      2. Per-layer (`L0..L11`) live routing (`active_experts`, `modal_pair_token_share`,
         `distinct_top2_pairs_used`, `normalized_bank_load_entropy`), post-hook `raw_logit_std` &
         `live_logit_std`, `router.logit_scale`, AND upstream `h_moe` (pre-hook output of `blk.norm2`)
         pairwise cosine + `router.proj` alignment with `mean(h_moe)` + `cos(u_l, mean(h_moe))`.
      3. Final-latent `SpectralMonitor` (`effective_rank`, `participation_ratio`, `top1_ratio`).
    """
    model.eval()
    val_ce, val_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=SEQ_LEN)

    n_layers = len(model.layers)
    n_experts = model.layers[0].router.num_experts
    counts_per_layer = [torch.zeros(n_experts, dtype=torch.long) for _ in range(n_layers)]
    nosnap_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    live_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    z_mean_acc = [0.0 for _ in range(n_layers)]
    z_std_acc = [0.0 for _ in range(n_layers)]
    pair_counters = [Counter() for _ in range(n_layers)]
    h_pre_samples: List[List[torch.Tensor]] = [[] for _ in range(n_layers)]
    n_chunks = 0

    for s in range(0, eval_toks_4096.size(0), 8):
        xb = eval_toks_4096[s : s + 8].to(device)
        x = model.tok_embed(xb)
        prev = torch.zeros_like(x)
        n_chunks += 1
        for li, blk in enumerate(model.layers):
            cap: Dict[str, torch.Tensor] = {}
            # `blk.norm2` output = true upstream `h_moe` BEFORE router pre-hook
            hd_pre = blk.norm2.register_forward_hook(lambda _m, _i, out: cap.__setitem__("h_pre", out.detach()))
            # `blk.router.proj` input = actual tensor entering `router.proj` AFTER router pre-hook
            hd_in = blk.router.proj.register_forward_hook(lambda _m, inp, _o: cap.__setitem__("h_in", inp[0].detach()))
            x_next, bm = blk(x, -0.1 * prev if model.use_nextgen_geometry else None)
            hd_pre.remove()
            hd_in.remove()

            if n_chunks <= 2:
                h_pre_samples[li].append(cap["h_pre"].reshape(-1, model.d_model).float().cpu())

            rln, rll, z = _compute_exact_raw_logits(blk.router, cap["h_in"])
            nosnap_acc[li] += rln.double().std(dim=0).cpu()
            live_acc[li] += rll.double().std(dim=0).cpu()
            z_mean_acc[li] += float(z.mean(dim=0).norm().item())
            z_std_acc[li] += float(z.std(dim=0).mean().item())

            tk = bm["topk_idx"].reshape(-1, 2).detach().cpu()
            counts_per_layer[li] += torch.bincount(tk.reshape(-1), minlength=n_experts)
            for p0, p1 in tk.tolist():
                a, b = (p0, p1) if p0 <= p1 else (p1, p0)
                pair_counters[li][(a, b)] += 1
            prev, x = x, x_next

    mon = SpectralMonitor(model.d_model)
    for i in range(16):
        seq = val_tokens[i * SEQ_LEN : (i + 1) * SEQ_LEN].unsqueeze(0).to(device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            x_s = model.tok_embed(seq)
            p_s = torch.zeros_like(x_s)
            for blk in model.layers:
                x_n, _ = blk(x_s, -0.1 * p_s if model.use_nextgen_geometry else None)
                p_s, x_s = x_s, x_n
            lat = model.norm_f(x_s).reshape(-1, model.d_model).float()
        mon.update(lat)
    sp = mon.report()

    total_tokens = int(eval_toks_4096.numel())
    per_layer: List[Dict[str, object]] = []
    for li in range(n_layers):
        c = counts_per_layer[li]
        r = model.layers[li].router
        b = r.expert_bias.detach().float().cpu()
        nosnap_std = float((nosnap_acc[li] / max(1, n_chunks)).mean().item())
        live_std = float((live_acc[li] / max(1, n_chunks)).mean().item())
        top_pair, top_pair_cnt = pair_counters[li].most_common(1)[0]
        probs = c.double() / max(1, int(c.sum().item()))
        nz = probs[probs > 0]
        load_ent_norm = float(-(nz * torch.log2(nz)).sum().item() / math.log2(n_experts))

        hm = torch.cat(h_pre_samples[li], dim=0)  # [2048, D]
        hm_mean = hm.mean(dim=0)
        hm_c = hm - hm_mean
        u512 = F.normalize(hm[:512], dim=-1)
        cos_off = float(((u512 @ u512.T).sum().item() - 512.0) / (512.0 * 511.0))
        mean_unit = F.normalize(hm_mean.unsqueeze(0), dim=-1).squeeze(0)
        w_proj = r.proj.weight.detach().float().cpu()
        proj_mean_align = float((w_proj @ mean_unit).norm().item() / w_proj.norm().clamp(min=1e-12).item())
        ray_cos_with_eval_dc = (
            round(float((dampers[li].u.detach().float().cpu() @ mean_unit).abs().item()), 5)
            if li < len(dampers) and dampers[li].alpha > 0.0
            else 0.0
        )

        per_layer.append(
            {
                "layer": li,
                "active_experts": int((c > 0).sum().item()),
                "top2_counts": c.tolist(),
                "modal_top2_pair": list(top_pair),
                "modal_pair_token_share": round(top_pair_cnt / max(1, total_tokens), 4),
                "distinct_top2_pairs_used": len(pair_counters[li]),
                "normalized_bank_load_entropy": round(load_ent_norm, 4),
                "raw_logit_token_std_mean": round(nosnap_std, 4),
                "live_logit_token_std_mean": round(live_std, 4),
                "logit_scale": round(float(r.logit_scale.detach().float().abs().item()), 4),
                "z_mean_norm": round(z_mean_acc[li] / max(1, n_chunks), 4),
                "z_coord_std": round(z_std_acc[li] / max(1, n_chunks), 4),
                "expert_bias_span": round(float((b.max() - b.min()).item()), 4),
                "upstream_h_moe_cos": round(cos_off, 4),
                "upstream_h_moe_mean_to_tok_ratio": round(
                    float(hm_mean.norm().item() / hm.norm(dim=-1).mean().clamp(min=1e-12).item()), 4
                ),
                "upstream_h_moe_centered_std": round(float(hm_c.std(dim=0).mean().item()), 4),
                "proj_mean_ray_alignment": round(proj_mean_align, 4),
                "damped_ray_abs_cos_with_eval_dc": ray_cos_with_eval_dc,
            }
        )

    deep_layers = per_layer[8:12]
    min_active_all = min(int(l["active_experts"]) for l in per_layer)
    min_active_deep = min(int(l["active_experts"]) for l in deep_layers)
    max_modal_deep = max(float(l["modal_pair_token_share"]) for l in deep_layers)
    mean_std_deep = sum(float(l["raw_logit_token_std_mean"]) for l in deep_layers) / 4.0

    return {
        "eval_tokens": total_tokens,
        "val_lm_ce": round(val_ce, 4),
        "val_lm_ppl": round(val_ppl, 4),
        "min_active_experts_all_12_layers": min_active_all,
        "min_active_experts_L8_to_L11": min_active_deep,
        "max_modal_share_L8_to_L11": round(max_modal_deep, 4),
        "mean_raw_logit_std_L8_to_L11": round(mean_std_deep, 4),
        "final_latent_spectral_monitor": {
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "participation_ratio": round(float(sp["participation_ratio"]), 2),
            "top1_ratio": round(float(sp["top1_ratio"]), 4),
        },
        "layers": per_layer,
    }


def run_single_from_scratch(
    arm_name: str,
    ray_kind: str,
    alpha: float,
    seed: int,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    eval_toks_4096: torch.Tensor,
    vocab_size: int,
    device: torch.device,
) -> Dict[str, object]:
    t0 = time.perf_counter()
    # Identical model initialization across all arms for a given seed!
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
    # Disable output isotropy_weight so router dynamics are tested cleanly without confounding regularisers
    model.isotropy_weight = 0.0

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
    # Dedicated batch RNG seeded strictly by `seed` so all arms see identical token batches at every step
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
    for stp in range(1, STEPS_PER_RUN + 1):
        warmup = 120
        lr_m = (
            (stp / float(warmup))
            if stp <= warmup
            else (0.12 + 0.88 * 0.5 * (1.0 + math.cos(math.pi * ((stp - warmup) / max(1, STEPS_PER_RUN - warmup)))))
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
                f"    [{arm_name:22s} seed={seed} warmup50] step1_ce={step1_ce:.4f} "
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
        final_ce = float(mt["ce_loss"].detach().item())

        if stp in EVAL_MILESTONES:
            ev = evaluate_from_scratch_model(model, dampers, eval_toks_4096, val_tokens, device)
            milestones[f"step_{stp}"] = ev
            l8 = ev["layers"][8]
            l11 = ev["layers"][11]
            print(
                f"    [{arm_name:22s} seed={seed} step={stp:4d}] val_PPL={ev['val_lm_ppl']:.3f} (ce={ev['val_lm_ce']:.4f}) | "
                f"min_act(L8..11)={ev['min_active_experts_L8_to_L11']}/8 max_mod(L8..11)={ev['max_modal_share_L8_to_L11']:.3f} | "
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
        "ray_kind": ray_kind,
        "alpha": alpha,
        "seed": seed,
        "params": n_params,
        "steps": STEPS_PER_RUN,
        "token_steps": STEPS_PER_RUN * BATCH_SIZE * SEQ_LEN,
        "step1_train_ce": step1_ce,
        "step2_train_ce": step2_ce,
        "step2_log_v_band": [round(lo_step2, 4), round(hi_step2, 4)],
        "step50_train_ce": step50_ce,
        "final_train_ce": round(final_ce, 4),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "milestones": milestones,
        "final": milestones[f"step_{STEPS_PER_RUN}"],
    }


def summarize_from_scratch(runs_by_arm: Dict[str, List[Dict[str, object]]]) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for m_step in EVAL_MILESTONES:
        mk = f"step_{m_step}"
        rand_ce = {int(r["seed"]): float(r["milestones"][mk]["val_lm_ce"]) for r in runs_by_arm["arm_rand_alpha1"]}
        rand_ppl = {int(r["seed"]): float(r["milestones"][mk]["val_lm_ppl"]) for r in runs_by_arm["arm_rand_alpha1"]}
        a0_ce = {int(r["seed"]): float(r["milestones"][mk]["val_lm_ce"]) for r in runs_by_arm["arm_unmodified_alpha0"]}
        a0_ppl = {int(r["seed"]): float(r["milestones"][mk]["val_lm_ppl"]) for r in runs_by_arm["arm_unmodified_alpha0"]}

        step_summary: Dict[str, object] = {}
        for arm_name, runs in runs_by_arm.items():
            rs = sorted(runs, key=lambda r: int(r["seed"]))
            evs = [r["milestones"][mk] for r in rs]
            ces = [float(e["val_lm_ce"]) for e in evs]
            ppls = [float(e["val_lm_ppl"]) for e in evs]
            d_ce_vs_rand = [float(evs[i]["val_lm_ce"]) - rand_ce[int(rs[i]["seed"])] for i in range(len(rs))]
            d_ppl_vs_rand = [float(evs[i]["val_lm_ppl"]) - rand_ppl[int(rs[i]["seed"])] for i in range(len(rs))]
            d_ce_vs_a0 = [float(evs[i]["val_lm_ce"]) - a0_ce[int(rs[i]["seed"])] for i in range(len(rs))]
            d_ppl_vs_a0 = [float(evs[i]["val_lm_ppl"]) - a0_ppl[int(rs[i]["seed"])] for i in range(len(rs))]

            per_layer_stats = {}
            for li in range(NUM_LAYERS):
                per_layer_stats[f"L{li}"] = {
                    "active_experts": _stat_summary([float(e["layers"][li]["active_experts"]) for e in evs], 2),
                    "modal_pair_token_share": _stat_summary([float(e["layers"][li]["modal_pair_token_share"]) for e in evs], 4),
                    "distinct_top2_pairs_used": _stat_summary([float(e["layers"][li]["distinct_top2_pairs_used"]) for e in evs], 2),
                    "normalized_bank_load_entropy": _stat_summary([float(e["layers"][li]["normalized_bank_load_entropy"]) for e in evs], 4),
                    "raw_logit_token_std_mean": _stat_summary([float(e["layers"][li]["raw_logit_token_std_mean"]) for e in evs], 4),
                    "logit_scale": _stat_summary([float(e["layers"][li]["logit_scale"]) for e in evs], 4),
                    "upstream_h_moe_cos": _stat_summary([float(e["layers"][li]["upstream_h_moe_cos"]) for e in evs], 4),
                    "proj_mean_ray_alignment": _stat_summary([float(e["layers"][li]["proj_mean_ray_alignment"]) for e in evs], 4),
                    "damped_ray_abs_cos_with_eval_dc": _stat_summary(
                        [float(e["layers"][li]["damped_ray_abs_cos_with_eval_dc"]) for e in evs], 4
                    ),
                }

            step_summary[arm_name] = {
                "val_lm_ce": _stat_summary(ces, 4),
                "val_lm_ppl": _stat_summary(ppls, 4),
                "val_ce_delta_vs_rand_alpha1": _stat_summary(d_ce_vs_rand, 4),
                "val_ppl_delta_vs_rand_alpha1": _stat_summary(d_ppl_vs_rand, 4),
                "val_ce_delta_vs_unmodified_alpha0": _stat_summary(d_ce_vs_a0, 4),
                "val_ppl_delta_vs_unmodified_alpha0": _stat_summary(d_ppl_vs_a0, 4),
                "min_active_experts_L8_to_L11": _stat_summary(
                    [float(e["min_active_experts_L8_to_L11"]) for e in evs], 2
                ),
                "max_modal_share_L8_to_L11": _stat_summary(
                    [float(e["max_modal_share_L8_to_L11"]) for e in evs], 4
                ),
                "mean_raw_logit_std_L8_to_L11": _stat_summary(
                    [float(e["mean_raw_logit_std_L8_to_L11"]) for e in evs], 4
                ),
                "per_layer": per_layer_stats,
            }
        out[mk] = step_summary
    return out


def main() -> None:
    t_all = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_path = Path("benchmark_results/from_scratch_381m_router_dc_vs_rand_3seed.json")

    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    eval_toks_4096, probe_src = _load_real_validation_token_batches(128, 4096, tok.vocab_size)

    arms_cfg = [
        ("arm_dc_alpha1", "dc", 1.00),
        ("arm_rand_alpha1", "rand", 1.00),
        ("arm_unmodified_alpha0", "none", 0.00),
    ]
    runs_by_arm: Dict[str, List[Dict[str, object]]] = {a[0]: [] for a in arms_cfg}

    if out_path.exists():
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        for a_name, prev_list in prev.get("runs_by_arm", {}).items():
            if a_name in runs_by_arm and isinstance(prev_list, list):
                runs_by_arm[a_name] = prev_list

    for arm_name, ray_kind, alpha in arms_cfg:
        done_seeds = {int(r["seed"]) for r in runs_by_arm[arm_name]}
        for seed in SEEDS:
            if seed in done_seeds:
                print(f"[*] Skipping already-completed {arm_name} | seed={seed}", flush=True)
                continue
            print(f"\n>>> From-Scratch 381M (768D/12L) | {arm_name} | seed={seed} | steps={STEPS_PER_RUN} ...", flush=True)
            res = run_single_from_scratch(
                arm_name=arm_name,
                ray_kind=ray_kind,
                alpha=alpha,
                seed=seed,
                train_tokens=train_tokens,
                val_tokens=val_tokens,
                eval_toks_4096=eval_toks_4096,
                vocab_size=tok.vocab_size,
                device=device,
            )
            runs_by_arm[arm_name].append(res)
            print(f"    [FINISHED {arm_name} seed={seed} in {res['elapsed_sec']}s]", flush=True)

            partial = {
                "experiment": "from_scratch_381m_768d_12l_router_dc_vs_scaled_rand_3seed",
                "probe_source": probe_src,
                "config": {
                    "d_model": D_MODEL,
                    "num_layers": NUM_LAYERS,
                    "num_heads": NUM_HEADS,
                    "num_experts": NUM_EXPERTS,
                    "seeds": list(SEEDS),
                    "steps_per_run": STEPS_PER_RUN,
                    "batch_size": BATCH_SIZE,
                    "seq_len": SEQ_LEN,
                    "token_steps_per_run": STEPS_PER_RUN * BATCH_SIZE * SEQ_LEN,
                    "lr_muon": LR_MUON,
                    "lr_adamw": LR_ADAMW,
                    "bias_gamma": BIAS_GAMMA,
                    "isotropy_weight": 0.0,
                    "norm2_modified": False,
                    "logit_scale_modified": False,
                    "single_varied_factor": "h_router^(l) = h^(l) - alpha * <h^(l), u^(l)> * u^(l) across L0..L11 (dc vs alpha-scaled rand vs alpha=0)",
                },
                "runs_by_arm": runs_by_arm,
            }
            out_path.write_text(json.dumps(partial, indent=2) + "\n", encoding="utf-8")

    summaries = summarize_from_scratch(runs_by_arm)
    final_payload = {
        "experiment": "from_scratch_381m_768d_12l_router_dc_vs_scaled_rand_3seed",
        "probe_source": probe_src,
        "total_elapsed_sec": round(time.perf_counter() - t_all, 2),
        "config": {
            "d_model": D_MODEL,
            "num_layers": NUM_LAYERS,
            "num_heads": NUM_HEADS,
            "num_experts": NUM_EXPERTS,
            "seeds": list(SEEDS),
            "steps_per_run": STEPS_PER_RUN,
            "batch_size": BATCH_SIZE,
            "seq_len": SEQ_LEN,
            "token_steps_per_run": STEPS_PER_RUN * BATCH_SIZE * SEQ_LEN,
            "lr_muon": LR_MUON,
            "lr_adamw": LR_ADAMW,
            "bias_gamma": BIAS_GAMMA,
            "isotropy_weight": 0.0,
            "norm2_modified": False,
            "logit_scale_modified": False,
            "single_varied_factor": "h_router^(l) = h^(l) - alpha * <h^(l), u^(l)> * u^(l) across L0..L11 (dc vs alpha-scaled rand vs alpha=0)",
        },
        "milestone_summaries": summaries,
        "runs_by_arm": runs_by_arm,
    }
    out_path.write_text(json.dumps(final_payload, indent=2) + "\n", encoding="utf-8")

    print(f"\n[✓] Saved from-scratch 381M 3-seed ablation to {out_path} in {final_payload['total_elapsed_sec']}s", flush=True)
    s_end = summaries[f"step_{STEPS_PER_RUN}"]
    for arm_name, _, _ in arms_cfg:
        s = s_end[arm_name]
        print(
            f"  {arm_name:22s} | Val PPL={s['val_lm_ppl']['mean']:.4f}±{s['val_lm_ppl']['std']:.4f} "
            f"(ΔRand={s['val_ppl_delta_vs_rand_alpha1']['mean']:+.4f}, Δa0={s['val_ppl_delta_vs_unmodified_alpha0']['mean']:+.4f}) | "
            f"Val CE={s['val_lm_ce']['mean']:.4f}±{s['val_lm_ce']['std']:.4f} (ΔRand={s['val_ce_delta_vs_rand_alpha1']['mean']:+.4f}) | "
            f"L8..11 min_act={s['min_active_experts_L8_to_L11']['mean']:.2f}/8 "
            f"max_mod={s['max_modal_share_L8_to_L11']['mean']:.4f} "
            f"mean_std={s['mean_raw_logit_std_L8_to_L11']['mean']:.4f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
