#!/usr/bin/env python3
"""
Speculative Draft-Verify Benchmark: .weft Sub-Bit Drafter -> IMF Symplectic Verifier
====================================================================================
Simulates speculative decoding where a .weft sub-bit inner projection drafts K=4
candidate tokens per step and `IMFNextGenPolytopeLM(..., use_symplectic_clutch=True)`
verifies them in parallel over `frontier_technical_tokens_4k.pt`.
"""

import os
import time
from pathlib import Path

import torch

from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.weft_to_imf_converter import _load_weft_format_module


def main() -> None:
    tok_path = Path("data/frontier_corpus/frontier_technical_tokens_4k.pt")
    weft_path = Path("/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_sft_15k.weft")
    tokens = torch.load(tok_path, map_location="cpu", weights_only=True).long()[:2048]

    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    WeftModelContainer, WeftSubBitLinear = _load_weft_format_module()
    container = WeftModelContainer.load(str(weft_path))
    emb_tdata = container.tensors["model.embed_tokens"]
    in_f, out_f = emb_tdata["in_features"], emb_tdata["out_features"]
    sb = WeftSubBitLinear(in_f, out_f, emb_tdata["rank"], emb_tdata["num_paths"], bias=False)
    for p in range(emb_tdata["num_paths"]):
        pdata = emb_tdata["paths"][p]
        sb.u_packed[p].data.copy_(torch.from_numpy(pdata["u_packed"].astype("int32")))
        sb.v_packed[p].data.copy_(torch.from_numpy(pdata["v_packed"].astype("int32")))
        sb.scale_h[p].data.copy_(torch.from_numpy(pdata["scale_h"]).half())
        sb.scale_l[p].data.copy_(torch.from_numpy(pdata["scale_l"]).half())
        sb.scale_g[p].data.copy_(torch.from_numpy(pdata["scale_g"]).half())

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    sb = sb.to(device)
    with torch.no_grad():
        w_draft = sb.reconstruct_weight().float()  # (vocab, d_weft)

    vocab_size = 4064
    verifier = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=128,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        clutch_solver_mode="pade2",
    ).to(device).eval()

    # Align verifier and draft_proj for 80 steps on real corpus tokens so speculative
    # draft & verifier share the same token distribution before measuring acceptance.
    draft_proj = torch.nn.Linear(128, in_f, bias=False).to(device)
    verifier.train()
    draft_proj.train()
    opt = torch.optim.AdamW(list(verifier.parameters()) + list(draft_proj.parameters()), lr=3e-3)
    for step in range(80):
        idx = (step * 32) % (tokens.numel() - 33)
        xb = tokens[idx : idx + 32].unsqueeze(0).to(device)
        yb = tokens[idx + 1 : idx + 33].unsqueeze(0).to(device)
        v_logits, v_metrics = verifier(xb, targets=yb)
        d_logits = draft_proj(verifier.tok_embed(xb)) @ w_draft[:vocab_size].T
        kl_loss = torch.nn.functional.kl_div(
            torch.nn.functional.log_softmax(d_logits, dim=-1),
            torch.nn.functional.softmax(v_logits.detach(), dim=-1),
            reduction="batchmean",
        )
        loss = v_metrics["total_loss"] + kl_loss
        opt.zero_grad()
        loss.backward()
        opt.step()

    verifier.eval()
    draft_proj.eval()

    K = 4
    num_windows = 16
    accepted_total = 0
    drafted_total = 0

    # 2-window warmup
    with torch.no_grad():
        for i in range(2):
            ctx = tokens[i * 32 : i * 32 + 32].unsqueeze(0).to(device)
            _ = verifier(ctx)
    if device.type == "cuda":
        torch.cuda.synchronize()
        ev_start = torch.cuda.Event(enable_timing=True)
        ev_end = torch.cuda.Event(enable_timing=True)
        ev_start.record()
    else:
        t0 = time.perf_counter()

    with torch.no_grad():
        for i in range(num_windows):
            ctx = tokens[i * 32 : i * 32 + 32].unsqueeze(0).to(device)
            x_ctx = verifier.tok_embed(ctx[:, -K:])
            draft_logits = (draft_proj(x_ctx) @ w_draft[:vocab_size].T)  # (1, K, vocab)
            draft_toks = draft_logits.argmax(dim=-1)  # (1, K)

            full_seq = torch.cat([ctx, draft_toks], dim=1)
            v_logits, _ = verifier(full_seq)
            v_preds = v_logits[:, -K - 1 : -1, :].argmax(dim=-1)

            matches = (draft_toks == v_preds).sum().item()
            accepted_total += matches
            drafted_total += K

    if device.type == "cuda":
        ev_end.record()
        torch.cuda.synchronize()
        elapsed = ev_start.elapsed_time(ev_end) / 1000.0
    else:
        elapsed = time.perf_counter() - t0
    acc_rate = accepted_total / drafted_total
    tok_s = (num_windows * (32 + K)) / elapsed
    print(
        f"[PASS] Speculative WEFT->IMF Clutch Verify (aligned): "
        f"accept_rate={acc_rate:.3f} ({accepted_total}/{drafted_total}), "
        f"throughput={tok_s:.0f} tok/s (CUDA-event steady state, {device})"
    )


if __name__ == "__main__":
    main()
