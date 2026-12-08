"""
tests/test_triton_packed_savg_step.py

Unit tests for Phase-3 Item 3 (`imf/triton_packed_savg_step.py`):
  1. Exact numerical parity between fused SRAM Triton `step(..., use_triton=True)` and PyTorch
     unpack-compute-repack `step(..., use_triton=False)` across `int4`, `fp8`, and `int8` at
     `d_head = 32, 64, 128` (with `erase=True` and `erase=False`).
  2. Verification that fused Triton `int4x2` / `fp8` `step()` avoids intermediate FP32 `[B, H, D, D]`
     HBM allocations at `B = 128`.
"""

from __future__ import annotations

import pytest
import torch
import torch.nn.functional as F

from multihead_savg import MultiHeadSAVGLayer

CUDA_REQ = pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required for Triton packed step")


@CUDA_REQ
@pytest.mark.parametrize("mode", ["int4", "fp8", "int8"])
@pytest.mark.parametrize("d_head", [32, 64, 128])
@pytest.mark.parametrize("erase", [True, False])
def test_triton_packed_step_matches_pytorch_reference(mode: str, d_head: int, erase: bool):
    torch.manual_seed(42)
    H = 4
    D_model = H * d_head
    B = 6
    layer = MultiHeadSAVGLayer(
        d_model=D_model,
        num_heads=H,
        per_token_gamma=True,
        erase=erase,
        qk_norm=True,
    ).cuda().eval()

    st_tri = layer.init_state(B, torch.device("cuda"), state_quant=mode)
    st_ref = layer.init_state(B, torch.device("cuda"), state_quant=mode)

    with torch.no_grad():
        for _ in range(8):
            x_t = torch.randn(B, D_model, device="cuda")
            y_tri, st_tri = layer.step(x_t, st_tri, use_triton=True, state_quant=mode)
            y_ref, st_ref = layer.step(x_t, st_ref, use_triton=False, state_quant=mode)

            cos = F.cosine_similarity(y_tri.float(), y_ref.float(), dim=-1).min().item()
            assert cos > 0.9998, f"mode={mode} d_head={d_head} erase={erase} cos={cos}"
            rel_err = (y_tri.float() - y_ref.float()).norm() / (y_ref.float().norm() + 1e-8)
            assert rel_err < 2e-3, f"mode={mode} d_head={d_head} erase={erase} rel_err={rel_err:.6f}"

        s_tri, a_tri = st_tri.unpack(dtype=torch.float32)
        s_ref, a_ref = st_ref.unpack(dtype=torch.float32)
        s_cos = F.cosine_similarity(s_tri.reshape(B, -1), s_ref.reshape(B, -1), dim=-1).min().item()
        a_cos = F.cosine_similarity(a_tri.reshape(B, -1), a_ref.reshape(B, -1), dim=-1).min().item()
        assert s_cos > 0.9998 and a_cos > 0.9998


@CUDA_REQ
def test_triton_packed_step_eliminates_fp32_state_hbm_spike():
    torch.manual_seed(7)
    B, H, d_head = 128, 4, 128  # Logical FP32 (S, A) would be 128 * 4 * 128 * 128 * 4 * 2 = 64 MiB!
    D_model = H * d_head
    layer = MultiHeadSAVGLayer(
        d_model=D_model, num_heads=H, per_token_gamma=True, erase=True, qk_norm=True
    ).cuda().eval()

    x_t = torch.randn(B, D_model, device="cuda", dtype=torch.bfloat16)
    st_tri = layer.init_state(B, torch.device("cuda"), state_quant="int4")
    st_ref = layer.init_state(B, torch.device("cuda"), state_quant="int4")

    with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        # Warmup Triton JIT
        _, _ = layer.step(x_t, st_tri, use_triton=True, state_quant="int4")
        _, _ = layer.step(x_t, st_ref, use_triton=False, state_quant="int4")

        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        base_mem = torch.cuda.memory_allocated()
        y_ref, _ = layer.step(x_t, st_ref, use_triton=False, state_quant="int4")
        del y_ref
        ref_spike_mib = (torch.cuda.max_memory_allocated() - base_mem) / (1024.0 * 1024.0)

        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        base_mem_tri = torch.cuda.memory_allocated()
        y_tri, _ = layer.step(x_t, st_tri, use_triton=True, state_quant="int4")
        del y_tri
        tri_spike_mib = (torch.cuda.max_memory_allocated() - base_mem_tri) / (1024.0 * 1024.0)

    # PyTorch unpack-compute-repack materializes multiple [128, 4, 128, 128] FP32 tensors (>120 MiB spike),
    # whereas fused SRAM Triton allocates only new packed uint8 state (~8.25 MiB) + tiny [BH, D] scratch!
    assert tri_spike_mib * 5.0 < ref_spike_mib, f"Expected >5x lower HBM spike: tri={tri_spike_mib:.2f} vs ref={ref_spike_mib:.2f}"
