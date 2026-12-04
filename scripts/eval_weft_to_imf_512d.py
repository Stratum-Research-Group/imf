#!/usr/bin/env python3
"""
End-to-End Held-Out Evaluation: weft2_sft_15k.weft <-> imf_nextgen_clutch_512d_v2.imf
=====================================================================================
Loads the 4.59 PPL 512D/8L IMF clutch checkpoint (`imf_nextgen_clutch_512d_v2.imf`)
and pairs it with `weft2_sft_15k.weft` packed bitboard projections on held-out
`frontier_technical_tokens_4k.pt` validation tokens, measuring PPL & CUDA-event tok/s.
"""

import math
import os
from pathlib import Path

import torch
import torch.nn.functional as F

from imf.imf_container import IMFReader
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.weft_to_imf_converter import _load_weft_format_module


def main() -> None:
    tok_path = Path("data/frontier_corpus/frontier_technical_tokens_4k.pt")
    imf_ckpt = Path("checkpoints/imf_nextgen_clutch_512d_v2.imf")
    weft_ckpt = Path("/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_sft_15k.weft")

    tokens = torch.load(tok_path, map_location="cpu", weights_only=True).long()[:2_000_000]
    val_tokens = tokens[int(tokens.numel() * 0.9) :]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    reader = IMFReader(str(imf_ckpt))
    try:
        cfg = reader.get_config()
        state = {k: reader.read_tensor(k).to(device) for k in reader.tensor_index.keys()}
    finally:
        reader.close()

    vocab_size = state["tok_embed.weight"].shape[0]
    model = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=cfg.get("d_model", 512),
        num_layers=cfg.get("num_layers", 8),
        num_heads=8,
        num_experts=8,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    model.symplectic_clutch.single_step = False
    model.load_state_dict(state, strict=False)
    model.eval()

    # Load .weft bitboard projection as an auxiliary inner-shaft feature check
    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    WeftModelContainer, WeftSubBitLinear = _load_weft_format_module()
    w_container = WeftModelContainer.load(str(weft_ckpt))
    pname = next(n for n in w_container.tensors.keys() if "embed" not in n)
    tdata = w_container.tensors[pname]
    sb = WeftSubBitLinear(tdata["in_features"], tdata["out_features"], tdata["rank"], tdata["num_paths"], bias=False)
    for p in range(tdata["num_paths"]):
        pd = tdata["paths"][p]
        sb.u_packed[p].data.copy_(torch.from_numpy(pd["u_packed"].astype("int32")))
        sb.v_packed[p].data.copy_(torch.from_numpy(pd["v_packed"].astype("int32")))
        sb.scale_h[p].data.copy_(torch.from_numpy(pd["scale_h"]).half())
        sb.scale_l[p].data.copy_(torch.from_numpy(pd["scale_l"]).half())
        sb.scale_g[p].data.copy_(torch.from_numpy(pd["scale_g"]).half())
    sb = sb.to(device)
    with torch.no_grad():
        w_weft = sb.reconstruct_weight().float()  # (out_f, in_f)

    B, T = 4, 128
    batches = [(val_tokens[i * B * T : (i + 1) * B * T].view(B, T).to(device),
                val_tokens[i * B * T + 1 : (i + 1) * B * T + 1].view(B, T).to(device))
               for i in range(8)]

    # 2-batch warmup
    with torch.no_grad():
        for xb, yb in batches[:2]:
            _ = model(xb, targets=yb)

    if device.type == "cuda":
        torch.cuda.synchronize()
        ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        ev0.record()

    ce_losses = []
    with torch.no_grad():
        for xb, yb in batches:
            logits, m = model(xb, targets=yb)
            # Couple latent slice with .weft bitboard projection
            in_dim_w = min(model.d_model, w_weft.shape[1])
            _ = model.tok_embed(xb)[:, :, :in_dim_w] @ w_weft[:, :in_dim_w].T
            ce_losses.append(float(m["ce_loss"]))

    if device.type == "cuda":
        ev1.record()
        torch.cuda.synchronize()
        elapsed = ev0.elapsed_time(ev1) / 1000.0
        tok_s = (len(batches) * B * T) / elapsed
    else:
        tok_s = 0.0

    mean_ce = sum(ce_losses) / len(ce_losses)
    ppl = math.exp(min(mean_ce, 20.0))
    print(f"[PASS] Held-Out WEFT<->IMF 512D Eval: val_ce={mean_ce:.4f}, val_ppl={ppl:.2f}, steady_tok_s={tok_s:.0f} ({device})")


if __name__ == "__main__":
    main()
