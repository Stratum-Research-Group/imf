#!/usr/bin/env python3
"""
scripts/audit_router_bias_before_after.py
=========================================
Measures per-layer MoPE expert usage, token-level logit std, modal expert-pair
concentration, LM validation PPL, and SFT validation PPL on the EXACT SAME batches
before and after the zero-mean `update_expert_biases` fix on `381M`
(`checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf`).

Does NOT modify any `.imf` checkpoint on disk.
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn.functional as F

from imf.clutch_inspector import _load_real_validation_token_batches
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus, eval_lm_ppl, eval_sft_loss
from scripts.run_wave2_1b_and_pal import build_strict_holdout_buckets
from train_nextgen_polytope_lm import _stratified_chunk_split


@torch.no_grad()
def evaluate_routing_and_ppl_on_fixed_batches(
    model: IMFNextGenPolytopeLM,
    eval_toks_4096: torch.Tensor,
    val_tokens: torch.Tensor,
    val_sft: list,
    device: torch.device,
) -> Dict[str, object]:
    model.eval()
    n_layers = len(model.layers)
    n_experts = model.layers[0].router.num_experts
    counts_per_layer = [torch.zeros(n_experts, dtype=torch.long) for _ in range(n_layers)]
    logit_stds_acc = [torch.zeros(n_experts, dtype=torch.float64) for _ in range(n_layers)]
    pair_counters = [Counter() for _ in range(n_layers)]
    n_chunks = 0

    for s in range(0, eval_toks_4096.size(0), 8):
        xb = eval_toks_4096[s : s + 8].to(device)
        x = model.tok_embed(xb)
        prev = torch.zeros_like(x)
        n_chunks += 1
        for li, blk in enumerate(model.layers):
            r = blk.router
            h_moe = blk.norm2(x)
            z = r.proj(h_moe.reshape(-1, model.d_model)).float()
            zb = F.normalize(z.view(-1, 8), dim=-1, eps=1e-6)
            cn = F.normalize(r.centroids.float(), dim=-1, eps=1e-6)
            rl = (F.normalize(zb.view(-1, r.r_dim), dim=-1, eps=1e-6) @ cn.T) * r.logit_scale.float().abs().clamp(1.0, 32.0)
            logit_stds_acc[li] += rl.double().std(dim=0).cpu()

            x_next, bm = blk(x, -0.1 * prev if model.use_nextgen_geometry else None)
            tk = bm["topk_idx"].reshape(-1, 2).detach().cpu()
            counts_per_layer[li] += torch.bincount(tk.reshape(-1), minlength=n_experts)
            for p0, p1 in tk.tolist():
                a, b = (p0, p1) if p0 <= p1 else (p1, p0)
                pair_counters[li][(a, b)] += 1
            prev, x = x, x_next

    _, lm_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=512)
    _, sft_ppl = eval_sft_loss(model, val_sft, device)
    model.eval()

    total_tokens = int(eval_toks_4096.numel())
    per_layer: List[Dict[str, object]] = []
    for li in range(n_layers):
        c = counts_per_layer[li]
        b = model.layers[li].router.expert_bias.detach().float().cpu()
        mean_std = float((logit_stds_acc[li] / max(1, n_chunks)).mean().item())
        top_pair, top_pair_cnt = pair_counters[li].most_common(1)[0]
        probs = c.double() / max(1, int(c.sum().item()))
        nz = probs[probs > 0]
        load_ent_norm = float(-(nz * torch.log2(nz)).sum().item() / math.log2(n_experts))
        per_layer.append(
            {
                "layer": li,
                "active_experts": int((c > 0).sum().item()),
                "top2_counts": c.tolist(),
                "expert_bias": [round(float(v), 3) for v in b.tolist()],
                "expert_bias_mean": round(float(b.mean().item()), 4),
                "raw_logit_token_std_mean": round(mean_std, 4),
                "modal_top2_pair": list(top_pair),
                "modal_pair_token_share": round(top_pair_cnt / max(1, total_tokens), 4),
                "distinct_top2_pairs_used": len(pair_counters[li]),
                "normalized_bank_load_entropy": round(load_ent_norm, 4),
            }
        )

    return {
        "eval_tokens": total_tokens,
        "top2_assignments_total": total_tokens * 2,
        "lm_val_ppl": round(lm_ppl, 4),
        "sft_val_ppl": round(sft_ppl, 4),
        "layers": per_layer,
    }


def _old_uncentered_update(router, gamma: float = 0.06) -> None:
    total = router.last_expert_counts.sum().item()
    if total <= 0:
        return
    avg = total / router.num_experts
    rel_err = ((avg - router.last_expert_counts) / (avg + 1e-6)).clamp(-1.0, 1.0)
    scale = float(router.logit_scale.abs().clamp(min=1.0, max=32.0).item())
    step = gamma * (scale / 2.8284271247461903) * rel_err
    router.expert_bias.add_(step).clamp_(-8.0, 8.0)
    router.last_expert_counts.zero_()


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt = "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)

    eval_toks_4096, probe_src = _load_real_validation_token_batches(128, 4096, tok.vocab_size)
    # Fixed 64 adaptation batches [8, 128] drawn deterministically from train_tokens (disjoint from eval_toks_4096 & val)
    adapt_batches = [
        torch.stack([train_tokens[(step * 8 + b) * 128 : (step * 8 + b + 1) * 128] for b in range(8)], dim=0)
        for step in range(64)
    ]

    # 1. BEFORE: Checkpoint as saved (0 updates)
    m_base = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt, device=device)
    res_before_static = evaluate_routing_and_ppl_on_fixed_batches(
        m_base, eval_toks_4096, val_tokens, buckets["val"], device
    )

    # 2. BEFORE (64 bias-only adaptation steps with OLD uncentered rule on adapt_batches)
    m_old_bias = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt, device=device)
    m_old_bias.train()
    with torch.no_grad():
        for xb in adapt_batches:
            _ = m_old_bias(xb.to(device))
            for blk in m_old_bias.layers:
                _old_uncentered_update(blk.router, gamma=0.06)
    res_before_64_bias = evaluate_routing_and_ppl_on_fixed_batches(
        m_old_bias, eval_toks_4096, val_tokens, buckets["val"], device
    )
    del m_old_bias
    torch.cuda.empty_cache()

    # 3. AFTER (0 steps, immediate mean-subtraction only — verifies translation invariance of topk)
    for blk in m_base.layers:
        blk.router.expert_bias.sub_(blk.router.expert_bias.mean())
    res_after_0step_recenter = evaluate_routing_and_ppl_on_fixed_batches(
        m_base, eval_toks_4096, val_tokens, buckets["val"], device
    )
    del m_base
    torch.cuda.empty_cache()

    # 4. AFTER (64 bias-only adaptation steps with NEW zero-mean update_expert_biases on identical adapt_batches)
    m_new_bias = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt, device=device)
    m_new_bias.train()
    with torch.no_grad():
        for xb in adapt_batches:
            _ = m_new_bias(xb.to(device))
            m_new_bias.update_router_biases(gamma=0.06)
    res_after_64_bias = evaluate_routing_and_ppl_on_fixed_batches(
        m_new_bias, eval_toks_4096, val_tokens, buckets["val"], device
    )
    del m_new_bias
    torch.cuda.empty_cache()

    # 5. AFTER (64 SFT gradient + zero-mean bias steps on deterministic SFT batches, no SpectralMonitor vs router.proj std)
    m_new_sft = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt, device=device)
    m_new_sft.gradient_checkpointing = True
    opt = m_new_sft.make_optimizer(lr_muon=0.0005, lr_adamw=5e-5)
    rng = random.Random(20261220)
    sft_pool = buckets["code"] + buckets["math_pal"]
    m_new_sft.train()
    for _ in range(64):
        batch = [sft_pool[rng.randrange(len(sft_pool))] for _ in range(8)]
        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            lg, mt = m_new_sft(xb)
            ce = blackwell_cross_entropy(lg, yb, ignore_index=-100)
            (ce + mt["aux_loss"]).backward()
        torch.nn.utils.clip_grad_norm_(m_new_sft.parameters(), 1.0)
        opt.step()
        m_new_sft.update_router_biases(gamma=0.06)
    del opt
    torch.cuda.empty_cache()
    res_after_64_sft = evaluate_routing_and_ppl_on_fixed_batches(
        m_new_sft, eval_toks_4096, val_tokens, buckets["val"], device
    )
    del m_new_sft
    torch.cuda.empty_cache()

    out = {
        "checkpoint_inspected": ckpt,
        "probe_source": probe_src,
        "before_static_checkpoint": res_before_static,
        "before_old_uncentered_64_bias_steps": res_before_64_bias,
        "after_0step_mean_subtract_only": res_after_0step_recenter,
        "after_centered_64_bias_only_steps": res_after_64_bias,
        "after_centered_64_sft_plus_bias_steps": res_after_64_sft,
    }
    out_p = Path("benchmark_results/router_bias_centering_before_after.json")
    out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print(f"Saved {out_p}")
    for key in (
        "before_static_checkpoint",
        "before_old_uncentered_64_bias_steps",
        "after_centered_64_bias_only_steps",
        "after_centered_64_sft_plus_bias_steps",
    ):
        r = out[key]
        print(f"\n=== {key} | LM PPL={r['lm_val_ppl']} | SFT PPL={r['sft_val_ppl']} ===")
        for l_info in r["layers"]:
            li = l_info["layer"]
            if li in (0, 7, 8, 9, 10, 11):
                print(
                    f"  L{li:2d}: active={l_info['active_experts']}/8 std={l_info['raw_logit_token_std_mean']:.4f} "
                    f"modal_pair={l_info['modal_top2_pair']}({l_info['modal_pair_token_share']:.3f}) "
                    f"pairs={l_info['distinct_top2_pairs_used']:2d} counts={l_info['top2_counts']}"
                )


if __name__ == "__main__":
    main()
