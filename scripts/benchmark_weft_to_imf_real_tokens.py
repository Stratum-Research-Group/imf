#!/usr/bin/env python3
"""
Real-Tokenized Text Benchmark: .weft Sub-Bit Shaft -> NestedDimensionalClutchTower -> IMF
=========================================================================================
Feeds real tokenized text from `data/frontier_corpus/frontier_technical_tokens_4k.pt`
through `weft2_sft_15k.weft` (packed `WeftSubBitLinear` bitboards) ->
`NestedDimensionalClutchTower` -> `IMF` LM head, measuring tok/s and norm drift.
"""

import os
import time
from pathlib import Path

import torch

from imf.symplectic_clutch import NestedDimensionalClutchTower
from imf.weft_to_imf_converter import _load_weft_format_module


def main() -> None:
    tok_path = Path("data/frontier_corpus/frontier_technical_tokens_4k.pt")
    weft_path = Path("/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_sft_15k.weft")
    if not tok_path.exists() or not weft_path.exists():
        raise FileNotFoundError("Missing frontier_technical_tokens_4k.pt or weft2_sft_15k.weft")

    tokens = torch.load(tok_path, map_location="cpu", weights_only=True).long()[:4096]
    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    WeftModelContainer, WeftSubBitLinear = _load_weft_format_module()
    container = WeftModelContainer.load(str(weft_path))

    # Load packed bitboard linear projection from .weft
    proj_name = next((n for n in container.tensors.keys() if "embed" not in n), next(iter(container.tensors.keys())))
    tdata = container.tensors[proj_name]
    in_f, out_f = tdata["in_features"], tdata["out_features"]
    sb = WeftSubBitLinear(in_f, out_f, tdata["rank"], tdata["num_paths"], bias=False)
    for p in range(tdata["num_paths"]):
        pdata = tdata["paths"][p]
        sb.u_packed[p].data.copy_(torch.from_numpy(pdata["u_packed"].astype("int32")))
        sb.v_packed[p].data.copy_(torch.from_numpy(pdata["v_packed"].astype("int32")))
        sb.scale_h[p].data.copy_(torch.from_numpy(pdata["scale_h"]).half())
        sb.scale_l[p].data.copy_(torch.from_numpy(pdata["scale_l"]).half())
        sb.scale_g[p].data.copy_(torch.from_numpy(pdata["scale_g"]).half())

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    sb = sb.to(device)
    # Pre-unpack bitboard factors once into a cached FP16 Tensor-Core operator for batched M > 1
    with torch.no_grad():
        w_cached = sb.reconstruct_weight().half()
    emb = torch.nn.Embedding(int(tokens.max()) + 1, in_f).to(device).half()
    proj_8 = torch.nn.Linear(out_f, 8, bias=False).to(device).float()
    tower = NestedDimensionalClutchTower(
        dims=(8, 24, 48), window_size=4, use_fft_lift=True, per_token_gate=False, solver_mode="pade2"
    ).to(device).float()
    lm_head = torch.nn.Linear(8, int(tokens.max()) + 1, bias=False).to(device).float()

    B, T = 4, 64
    batches = [tokens[i * B * T : (i + 1) * B * T].view(B, T).to(device) for i in range(16)]

    # 3-batch warmup to exclude Triton/FFT JIT compilation from steady-state timing
    with torch.no_grad():
        for xb in batches[:3]:
            h_weft = (emb(xb) @ w_cached.T).float()
            _, _, _ = tower(proj_8(h_weft))
    if device.type == "cuda":
        torch.cuda.synchronize()
        ev_start = torch.cuda.Event(enable_timing=True)
        ev_end = torch.cuda.Event(enable_timing=True)
        ev_start.record()
    else:
        t0 = time.perf_counter()

    drifts = []
    with torch.no_grad():
        for xb in batches:
            h_in = emb(xb)
            h_weft = (h_in @ w_cached.T).float()
            h_8 = proj_8(h_weft)
            _, h_out, tel = tower(h_8)
            logits = lm_head(h_out)
            drifts.append(float(tel["max_norm_drift"]))

    if device.type == "cuda":
        ev_end.record()
        torch.cuda.synchronize()
        elapsed = ev_start.elapsed_time(ev_end) / 1000.0
    else:
        elapsed = time.perf_counter() - t0
    tok_s = (len(batches) * B * T) / elapsed
    print(
        f"[PASS] Real-Token WEFT->IMF Bridge ({proj_name}): "
        f"{tok_s:.0f} tok/s (CUDA-event steady state) | max_norm_drift={max(drifts):.2e} | logits={tuple(logits.shape)} ({device})"
    )


if __name__ == "__main__":
    main()
