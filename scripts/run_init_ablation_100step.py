#!/usr/bin/env python3
"""
scripts/run_init_ablation_100step.py
====================================
Matched 100-Step Causal Initialization Ablation (`--init-mode {both,prefix_n01,fixed}`):
Reproduces the exact 100-step (`steps 0, 1, 20, 50, 100`) `h_moe` DC-carrier cosine and
self-token copy-logit contrast on `381M` (`768D / 12-Layer`) inside a single shared harness,
at the exact same seed (`101`), batch sequence (`seed + 900000`), and learning rate
(`lr_muon = 0.006`, `lr_adamw = 4.0e-4`, `warmup = 20`).

Arms (`--init-mode both` runs both back-to-back in ~95s; `--init-mode fixed` or `prefix_n01` runs one in ~47s):
  - `prefix_n01`:
      Pre-fix PyTorch default initialization (`nn.Linear.reset_parameters()` Kaiming uniform,
      followed by `tok_embed ~ N(0, 1)` tied to `lm_head.weight`), demonstrating the step-0
      self-token residual copy logit (`~696.4` vs target `~43.6`, mean CE `~652.8`) and the
      monotone `L8 / L11` `h_moe` cosine climb into the `0.9757 / 0.9852` DC-carrier lock by step 100.
  - `fixed`:
      Current `IMFNextGenPolytopeLM._init_weights` (`N(0, 0.02)` on embeddings and linears,
      `0.02 / sqrt(2 * num_layers)` on `o_proj` and expert `w_down`, preserving `lm_head` tie),
      demonstrating step-1 CE `~8.18` (`~ln 4096 = 8.32`), a brief early-unigram cosine peak at
      step 20 (`0.9058 / 0.9201`), and immediate relaxation down to `0.4090 / 0.4255` by step 100.
"""

from __future__ import annotations

import argparse
import gc
import json
import time
import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.clutch_inspector import _load_real_validation_token_batches
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus
from train_nextgen_polytope_lm import _stratified_chunk_split


@torch.no_grad()
def _measure_h_moe_cosines(
    model: IMFNextGenPolytopeLM,
    probe_xb: torch.Tensor,
    layers_to_probe: tuple[int, ...] = (0, 8, 11),
) -> Dict[str, float]:
    model.eval()
    out: Dict[str, float] = {}
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=probe_xb.is_cuda):
        x = model.tok_embed(probe_xb)
        p = torch.zeros_like(x)
        for li, blk in enumerate(model.layers):
            cap: Dict[str, torch.Tensor] = {}
            hd = blk.norm2.register_forward_hook(lambda _m, _i, o: cap.__setitem__("h", o.detach().float()))
            xn, _ = blk(x, -0.1 * p)
            hd.remove()
            if li in layers_to_probe:
                u = F.normalize(cap["h"].reshape(-1, model.d_model)[:256], dim=-1)
                cos_val = ((u @ u.T).sum().item() - 256.0) / (256.0 * 255.0)
                out[f"L{li}"] = round(float(cos_val), 4)
            p, x = x, xn
    model.train()
    return out


@torch.no_grad()
def _measure_step0_logit_decomposition(
    model: IMFNextGenPolytopeLM,
    val_tokens: torch.Tensor,
    seq_len: int,
    batch_size: int,
    device: torch.device,
) -> Dict[str, float]:
    model.eval()
    vx = val_tokens[: batch_size * seq_len].view(batch_size, seq_len).to(device)
    vy = val_tokens[1 : batch_size * seq_len + 1].view(batch_size, seq_len).to(device)
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        lg, mt = model(vx, targets=vy)
    lgf = lg.float()
    pt_ce = float(F.cross_entropy(lgf.reshape(-1, lgf.size(-1)), vy.reshape(-1)).item())
    self_logits = lgf.gather(-1, vx.unsqueeze(-1)).squeeze(-1)
    targ_logits = lgf.gather(-1, vy.unsqueeze(-1)).squeeze(-1)
    max_logits = lgf.max(dim=-1).values
    model.train()
    return {
        "blackwell_val_ce": round(float(mt["ce_loss"].item()), 4),
        "pytorch_val_ce": round(pt_ce, 4),
        "logit_std": round(float(lgf.std().item()), 4),
        "max_logit_mean": round(float(max_logits.mean().item()), 4),
        "self_token_copy_logit_mean": round(float(self_logits.mean().item()), 4),
        "next_token_target_logit_mean": round(float(targ_logits.mean().item()), 4),
        "tok_embed_std": round(float(model.tok_embed.weight.detach().float().std().item()), 4),
    }


def run_100step_arm(
    init_mode: str,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    probe_xb: torch.Tensor,
    vocab_size: int,
    device: torch.device,
    seed: int = 101,
    steps: int = 100,
    lr_muon: float = 0.006,
    lr_adamw: float = 4.0e-4,
    warmup: int = 20,
    batch_size: int = 8,
    seq_len: int = 256,
) -> Dict[str, object]:
    t0 = time.perf_counter()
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
    )
    if init_mode == "prefix_n01":
        # Exact pre-fix initialization order: Kaiming uniform on Linear, N(0,1) on tok_embed, then tie lm_head
        for mod in model.modules():
            if isinstance(mod, nn.Linear):
                mod.reset_parameters()
        nn.init.normal_(model.tok_embed.weight, mean=0.0, std=1.0)
        model.lm_head.weight = model.tok_embed.weight
    elif init_mode != "fixed":
        raise ValueError(f"Unsupported init_mode: {init_mode}")

    model = model.to(device)
    model.isotropy_weight = 0.0

    step0_decomp = _measure_step0_logit_decomposition(model, val_tokens, seq_len, batch_size, device)
    step0_cos = _measure_h_moe_cosines(model, probe_xb)
    print(f"[{init_mode:10s}] step   0: val_ce={step0_decomp['blackwell_val_ce']:.4f} "
          f"(self_logit={step0_decomp['self_token_copy_logit_mean']:.2f}, "
          f"target_logit={step0_decomp['next_token_target_logit_mean']:.2f}, "
          f"lg_std={step0_decomp['logit_std']:.2f}) cos={step0_cos}", flush=True)

    opt = model.make_optimizer(lr_muon=lr_muon, lr_adamw=lr_adamw)
    g = torch.Generator(device="cpu").manual_seed(seed + 900000)
    high = train_tokens.numel() - seq_len - 1

    trajectory: List[Dict[str, object]] = [
        {"step": 0, "h_moe_cos": step0_cos, "step0_val_decomposition": step0_decomp}
    ]
    step1_train_ce = 0.0

    model.train()
    for stp in range(1, steps + 1):
        lr_m = min(1.0, stp / float(max(1, warmup)))
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = lr_muon * lr_m
            else:
                pg["lr_adamw"] = lr_adamw * lr_m
                if "lr" in pg:
                    pg["lr"] = lr_adamw * lr_m

        ix = torch.randint(0, high, (batch_size,), generator=g)
        xb = torch.stack([train_tokens[i : i + seq_len] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + seq_len + 1] for i in ix]).to(device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            _, mt = model(xb, targets=yb)
        cur_ce = float(mt["ce_loss"].detach().item())
        if stp == 1:
            step1_train_ce = round(cur_ce, 4)
            print(f"[{init_mode:10s}] step   1: train_ce={step1_train_ce:.4f}", flush=True)

        mt["total_loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        model.update_router_biases(gamma=0.12)

        if stp in (20, 50, 100) or stp == steps:
            cos_now = _measure_h_moe_cosines(model, probe_xb)
            emb_std = round(float(model.tok_embed.weight.detach().float().std().item()), 4)
            rec = {
                "step": stp,
                "train_ce": round(cur_ce, 4),
                "tok_embed_std": emb_std,
                "h_moe_cos": cos_now,
            }
            if not any(int(r["step"]) == stp for r in trajectory):
                trajectory.append(rec)
            print(
                f"[{init_mode:10s}] step {stp:3d}: train_ce={cur_ce:.4f} emb_std={emb_std:.4f} cos={cos_now}",
                flush=True,
            )

    elapsed_s = round(time.perf_counter() - t0, 2)
    del opt, model
    gc.collect()
    if device.type == "cuda":
        torch.cuda.empty_cache()

    return {
        "init_mode": init_mode,
        "seed": seed,
        "steps": steps,
        "lr_muon": lr_muon,
        "lr_adamw": lr_adamw,
        "warmup": warmup,
        "batch_size": batch_size,
        "seq_len": seq_len,
        "step1_train_ce": step1_train_ce,
        "elapsed_sec": elapsed_s,
        "trajectory": trajectory,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Matched 100-step causal initialization ablation on 381M (768D/12L).")
    ap.add_argument("--init-mode", choices=("both", "prefix_n01", "fixed"), default="both")
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--steps", type=int, default=100)
    ap.add_argument("--lr-muon", type=float, default=0.006)
    ap.add_argument("--lr-adamw", type=float, default=4.0e-4)
    ap.add_argument("--warmup", type=int, default=20)
    ap.add_argument(
        "--out",
        type=str,
        default="benchmark_results/init_ablation_100step_matched.json",
    )
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    eval_toks, probe_src = _load_real_validation_token_batches(128, 4096, tok.vocab_size)
    probe_xb = eval_toks[:4].to(device)

    modes = ["prefix_n01", "fixed"] if args.init_mode == "both" else [args.init_mode]
    arms: Dict[str, object] = {}
    t_all = time.perf_counter()
    for mode in modes:
        arms[mode] = run_100step_arm(
            init_mode=mode,
            train_tokens=train_tokens,
            val_tokens=val_tokens,
            probe_xb=probe_xb,
            vocab_size=tok.vocab_size,
            device=device,
            seed=args.seed,
            steps=args.steps,
            lr_muon=args.lr_muon,
            lr_adamw=args.lr_adamw,
            warmup=args.warmup,
        )

    out_p = Path(args.out)
    payload = {
        "experiment": "matched_100step_381m_init_ablation_dc_carrier_reproduction",
        "probe_source": probe_src,
        "total_elapsed_sec": round(time.perf_counter() - t_all, 2),
        "arms": arms,
    }
    out_p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[✓] Saved {out_p} in {payload['total_elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
