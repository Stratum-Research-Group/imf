#!/usr/bin/env python3
"""
Weft-to-IMF Symplectic Clutch Bridge
====================================
Loads a real `.weft` sub-bit bitboard container (`weft2_foundation_5k.weft`),
evaluates its LittleBit-2 dual-path bitboard projection as the inner shaft,
lifts the rolling trajectory via `ImpedanceMatchedAmplifierCodec` into 24D/64D
IMF space, and couples both tiers through `SymplecticCayleyClutch`.
"""

import os
import sys
from pathlib import Path

import numpy as np
import torch

from imf.symplectic_clutch import ImpedanceMatchedAmplifierCodec, SymplecticCayleyClutch
from imf.weft_to_imf_converter import _load_weft_format_module, reconstruct_weight_matrix


def main() -> None:
    weft_ckpt = Path("/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_foundation_5k.weft")
    if not weft_ckpt.exists():
        raise FileNotFoundError(f"Missing WEFT checkpoint: {weft_ckpt}")

    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    WeftModelContainer, _ = _load_weft_format_module()

    container = WeftModelContainer.load(str(weft_ckpt))
    # Pick the first factorized LittleBit-2 linear layer
    first_name = next(iter(container.tensors.keys()))
    tdata = container.tensors[first_name]
    w_hat = reconstruct_weight_matrix(tdata, dtype=torch.float64)  # (out_features, in_features)
    out_f, in_f = w_hat.shape
    print(f"Loaded WEFT layer '{first_name}': shape=({out_f}, {in_f}), rank={tdata['rank']}, paths={tdata['num_paths']}")

    # Run a 16-step inner shaft trajectory through the WEFT bitboard operator
    torch.manual_seed(42)
    B, T = 4, 16
    d_low = 8
    d_high = 24  # Leech Lambda_24 dimension

    x_in = torch.randn(B, T, in_f, dtype=torch.float64) * (1.0 / np.sqrt(in_f))
    # Evaluate bitboard linear projection: (B, T, out_f)
    y_weft = x_in @ w_hat.T

    # Project WEFT inner shaft output into 8D E8/SO(4)^2 manifold
    proj_inner = torch.empty(d_low, out_f, dtype=torch.float64)
    torch.nn.init.orthogonal_(proj_inner)
    h_low_seq = y_weft @ proj_inner.T  # (B, T, 8)

    # Lift 8D rolling window -> 24D IMF higher-dimensional space via ImpedanceMatchedAmplifierCodec
    codec = ImpedanceMatchedAmplifierCodec(d_low=d_low, d_high=d_high, window_size=4).double()
    h_high_seq = codec.encode(h_low_seq)  # (B, T, 24)

    # Couple 24D IMF space and 8D WEFT inner shaft via SymplecticCayleyClutch
    clutch = SymplecticCayleyClutch(d_high=d_high, d_low=d_low, dt=0.1).double()

    pre_norm = torch.sqrt((h_high_seq ** 2).sum(dim=-1) + (h_low_seq ** 2).sum(dim=-1))
    h_high_next, h_low_next, k_gate = clutch(h_high_seq, h_low_seq)
    post_norm = torch.sqrt((h_high_next ** 2).sum(dim=-1) + (h_low_next ** 2).sum(dim=-1))

    norm_drift = float((post_norm - pre_norm).detach().abs().max())
    decoded_low = codec.decode(h_high_next)

    assert norm_drift < 1e-12, f"Symplectic norm drift too high: {norm_drift}"
    assert decoded_low.shape == (B, T, d_low)

    print(
        f"[PASS] WEFT -> IMF Symplectic Bridge: "
        f"h_low={tuple(h_low_seq.shape)}, h_high={tuple(h_high_seq.shape)}, "
        f"k_gate={float(k_gate):.3f}, max_norm_drift={norm_drift:.2e}, "
        f"amp_gain={codec.amp_gain:.3f}x"
    )


if __name__ == "__main__":
    main()
