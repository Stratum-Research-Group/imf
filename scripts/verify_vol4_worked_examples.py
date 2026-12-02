#!/usr/bin/env python3
"""Numerical verification of Volume IV worked examples (Memory in Silicon)."""
import numpy as np


def ex_1_roofline_ridge_point():
    """EX 1.1: Blackwell SM120 / RTX 5060 Ti roofline ridge point (FLOP/byte)."""
    peak_tflops_fp16 = 23.7  # TFLOP/s dense FP16
    bw_gbs = 448.0           # GB/s GDDR7
    ridge_ai = (peak_tflops_fp16 * 1e12) / (bw_gbs * 1e9)
    assert 50.0 < ridge_ai < 60.0
    print(f"EX 1.1: PASSED (SM120 FP16 ridge point = {ridge_ai:.2f} FLOP/byte)")


def ex_2_nvme_to_vram_speedup():
    """EX 2.1: Measured io_uring + cudaHostRegister speedup over QD=1 dd baseline."""
    dd_qd1_mbs = 957.0
    iouring_zc_mbs = 2133.9
    speedup = iouring_zc_mbs / dd_qd1_mbs
    assert speedup > 2.2
    print(f"EX 2.1: PASSED (NVMe->VRAM zero-copy speedup = {speedup:.2f}x)")


def ex_3_cayley_warp_speedup():
    """EX 3.1: Custom CUDA so(4)^8 Cayley kernel speedup vs unfused einsum and RoPE."""
    unfused_ms = 0.217
    rope_ms = 0.082
    custom_ms = 0.050
    assert unfused_ms / custom_ms > 4.0
    assert rope_ms / custom_ms > 1.6
    print(f"EX 3.1: PASSED (Custom CUDA so(4)^8 = {custom_ms:.3f} ms: {unfused_ms/custom_ms:.2f}x vs einsum, {rope_ms/custom_ms:.2f}x vs RoPE)")


if __name__ == "__main__":
    ex_1_roofline_ridge_point()
    ex_2_nvme_to_vram_speedup()
    ex_3_cayley_warp_speedup()
    print("ALL VOLUME IV WORKED EXAMPLES NUMERICALLY CONFIRMED AND PASSED!")
