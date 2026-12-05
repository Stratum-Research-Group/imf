"""
imf/triton_e8_linear.py
=======================
On-GPU symmetric 2-bit & 4-bit Gosset E8-PLQ packed linear layers (`E8PackedLinear`)
and fused SwiGLU expert kernels with Triton register-dequantization GEMV (M <= 8)
and tiled GEMM (M > 8).

Supports:
  1. Coupled 8D Gosset E8 2-bit spinor coset quantization (`{-1.5, -0.5, +0.5, +1.5}`,
     `code - 1.5`, with Conway-Sloane even-sum parity projection `(sum_i c_i) % 2 == 0`
     proved in `lean/IMF/SymplecticClutchSpec.lean::e8_8d_spinor_coset_parity_repair`).
  2. Symmetric 4-bit Gosset coset quantization (`{-7.5, -6.5, ..., +6.5, +7.5}`,
     `code - 7.5`, 2 nibbles/byte with coupled 8D parity projection, proved lossless in
     `lean/IMF/SymplecticClutchSpec.lean::e8_u8_4bit_pack_unpack_roundtrip`) for
     quantization-sensitive output projections (`o_proj`, `w_down`).
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

try:
    import triton
    import triton.language as tl
    HAS_TRITON = True
except Exception:
    HAS_TRITON = False


def _enforce_8d_coset_parity(codes_i: torch.Tensor, normed_flat: torch.Tensor, max_code: int, offset: float) -> torch.Tensor:
    """
    Enforces exact Gosset E8 half-integer spinor coset parity:
      `sum_{j=0..7} (codes_j - offset) in 2Z`  <=>  `(sum_{j=0..7} codes_j) % 2 == 0`
    by flipping the single coordinate in each odd-sum 8D block whose continuous value
    had the smallest margin to an adjacent quantization cell (Conway-Sloane decoding).
    """
    assert codes_i.numel() % 8 == 0
    c8 = codes_i.view(-1, 8).clone()
    x8 = normed_flat.view(-1, 8)
    odd_mask = (c8.to(torch.int64).sum(dim=-1) & 1) != 0
    if not bool(odd_mask.any().item()):
        return c8.reshape_as(codes_i)

    c_odd = c8[odd_mask]
    x_odd = x8[odd_mask]
    cur_q = c_odd - offset

    # Candidate 1-step neighbor (`+1` when possible and closer, else `-1`; bounded in `[0, max_code]`)
    up_c = torch.clamp(c_odd + 1, 0, max_code)
    dn_c = torch.clamp(c_odd - 1, 0, max_code)
    # Guarantee parity flip (`|alt_c - c_odd| == 1`): if clamped at 0 -> 1; if clamped at max_code -> max_code - 1
    can_up = c_odd < max_code
    can_dn = c_odd > 0
    err_cur = (x_odd - cur_q).square()
    err_up = torch.where(can_up, (x_odd - (up_c - offset)).square(), torch.full_like(err_cur, 1e9))
    err_dn = torch.where(can_dn, (x_odd - (dn_c - offset)).square(), torch.full_like(err_cur, 1e9))

    use_up = err_up <= err_dn
    best_alt_c = torch.where(use_up, up_c, dn_c)
    best_delta_err = torch.minimum(err_up, err_dn) - err_cur
    flip_idx = best_delta_err.argmin(dim=-1, keepdim=True)
    repaired = c_odd.scatter(1, flip_idx, best_alt_c.gather(1, flip_idx))
    c8[odd_mask] = repaired
    return c8.reshape_as(codes_i)


def quantize_symmetric_2bit_codes(
    w: torch.Tensor,
    block_size: int = 512,
    enforce_e8_parity: bool = True,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Projects `w` onto zero-mean symmetric 2-bit Gosset half-integer levels
    `{-1.5, -0.5, +0.5, +1.5} * scale` (`code in {0, 1, 2, 3}`, `q = code - 1.5`),
    optionally enforcing coupled 8-tuple Gosset E8 even-sum parity (`sum_{i=1}^8 q_i in 2Z`).
    Returns `(recon_w, packed_u8_cpu, scales_fp16_cpu)`.
    """
    assert block_size % 8 == 0, f"block_size must be a multiple of 8, got {block_size}"
    orig_shape = w.shape
    flat = w.detach().float().reshape(-1)
    numel = flat.numel()
    pad_b = (block_size - (numel % block_size)) % block_size
    if pad_b > 0:
        flat = F.pad(flat, (0, pad_b))
    blocks = flat.view(-1, block_size)
    scales = (blocks.pow(2).mean(dim=-1, keepdim=True).sqrt().clamp(min=1e-6)) * 0.90
    scales_fp16 = scales.half()
    normed = blocks / scales_fp16.float().clamp(min=1e-6)
    codes_i = torch.clamp(torch.round(normed + 1.5), 0, 3)
    if enforce_e8_parity:
        codes_i = _enforce_8d_coset_parity(codes_i, normed, max_code=3, offset=1.5)
    q_sym = codes_i - 1.5
    recon = (q_sym * scales_fp16.float()).reshape(-1)[:numel].view(orig_shape)

    codes_u8 = codes_i.to(torch.uint8).reshape(-1, 4)
    packed_u8 = (
        codes_u8[:, 0]
        | (codes_u8[:, 1] << 2)
        | (codes_u8[:, 2] << 4)
        | (codes_u8[:, 3] << 6)
    ).cpu()
    return recon.to(w.dtype), packed_u8, scales_fp16.squeeze(-1).cpu()


def quantize_symmetric_4bit_codes(
    w: torch.Tensor,
    block_size: int = 64,
    enforce_e8_parity: bool = True,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Projects `w` onto zero-mean symmetric 4-bit Gosset half-integer levels
    `{-7.5, -6.5, ..., +6.5, +7.5} * scale` (`code in {0..15}`, `q = code - 7.5`),
    packing two 4-bit codes per `uint8` (`c0 | (c1 << 4)`) with coupled 8D E8 parity.
    """
    assert block_size % 8 == 0, f"block_size must be a multiple of 8, got {block_size}"
    orig_shape = w.shape
    flat = w.detach().float().reshape(-1)
    numel = flat.numel()
    pad_b = (block_size - (numel % block_size)) % block_size
    if pad_b > 0:
        flat = F.pad(flat, (0, pad_b))
    blocks = flat.view(-1, block_size)
    # Max abs / 7.25 gives crisp coverage across [-7.5, +7.5] without tail clipping
    amax = blocks.abs().amax(dim=-1, keepdim=True).clamp(min=1e-6)
    scales = amax / 7.25
    scales_fp16 = scales.half()
    normed = blocks / scales_fp16.float().clamp(min=1e-6)
    codes_i = torch.clamp(torch.round(normed + 7.5), 0, 15)
    if enforce_e8_parity:
        codes_i = _enforce_8d_coset_parity(codes_i, normed, max_code=15, offset=7.5)
    q_sym = codes_i - 7.5
    recon = (q_sym * scales_fp16.float()).reshape(-1)[:numel].view(orig_shape)

    codes_u8 = codes_i.to(torch.uint8).reshape(-1, 2)
    packed_u8 = (codes_u8[:, 0] | (codes_u8[:, 1] << 4)).cpu()
    return recon.to(w.dtype), packed_u8, scales_fp16.squeeze(-1).cpu()


if HAS_TRITON:
    @triton.jit
    def _e8_2bit_gemv_kernel(
        x_ptr,
        packed_ptr,
        scales_ptr,
        out_ptr,
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
        SPLIT_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        pid_k = tl.program_id(2)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        acc = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for k0 in range(pid_k * BLOCK_K, K, SPLIT_K * BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_vals = tl.load(x_ptr + pid_m * stride_xm + offs_k * stride_xk, mask=mask_k, other=0.0).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            mask_nk = mask_n[:, None] & mask_k[None, :]
            byte_idx = flat_idx >> 2
            bit_shift = (flat_idx & 3) * 2
            packed_byte = tl.load(packed_ptr + byte_idx, mask=mask_nk, other=0)
            code = (packed_byte >> bit_shift) & 3
            scale_idx = flat_idx // BLOCK_SIZE
            scale_val = tl.load(scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)

            w_val = tl.where(mask_nk, (code.to(tl.float32) - 1.5) * scale_val, 0.0)
            acc += tl.sum(w_val * x_vals[None, :], axis=1)

        if SPLIT_K == 1:
            tl.store(out_ptr + pid_m * stride_om + offs_n * stride_on, acc.to(out_ptr.dtype.element_ty), mask=mask_n)
        else:
            tl.atomic_add(out_ptr + pid_m * stride_om + offs_n * stride_on, acc, mask=mask_n)

    @triton.jit
    def _e8_4bit_gemv_kernel(
        x_ptr,
        packed_ptr,
        scales_ptr,
        out_ptr,
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
        SPLIT_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        pid_k = tl.program_id(2)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        acc = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for k0 in range(pid_k * BLOCK_K, K, SPLIT_K * BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_vals = tl.load(x_ptr + pid_m * stride_xm + offs_k * stride_xk, mask=mask_k, other=0.0).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            mask_nk = mask_n[:, None] & mask_k[None, :]
            byte_idx = flat_idx >> 1
            bit_shift = (flat_idx & 1) * 4
            packed_byte = tl.load(packed_ptr + byte_idx, mask=mask_nk, other=0)
            code = (packed_byte >> bit_shift) & 15
            scale_idx = flat_idx // BLOCK_SIZE
            scale_val = tl.load(scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)

            w_val = tl.where(mask_nk, (code.to(tl.float32) - 7.5) * scale_val, 0.0)
            acc += tl.sum(w_val * x_vals[None, :], axis=1)

        if SPLIT_K == 1:
            tl.store(out_ptr + pid_m * stride_om + offs_n * stride_on, acc.to(out_ptr.dtype.element_ty), mask=mask_n)
        else:
            tl.atomic_add(out_ptr + pid_m * stride_om + offs_n * stride_on, acc, mask=mask_n)

    @triton.jit
    def _e8_2bit_gate_up_swiglu_gemv_kernel(
        x_ptr,
        gate_packed_ptr,
        gate_scales_ptr,
        up_packed_ptr,
        up_scales_ptr,
        out_ptr,
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        acc_gate = tl.zeros((BLOCK_N,), dtype=tl.float32)
        acc_up = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_vals = tl.load(x_ptr + pid_m * stride_xm + offs_k * stride_xk, mask=mask_k, other=0.0).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            mask_nk = mask_n[:, None] & mask_k[None, :]
            byte_idx = flat_idx >> 2
            bit_shift = (flat_idx & 3) * 2
            scale_idx = flat_idx // BLOCK_SIZE

            g_byte = tl.load(gate_packed_ptr + byte_idx, mask=mask_nk, other=0)
            g_code = (g_byte >> bit_shift) & 3
            g_sc = tl.load(gate_scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)
            w_gate = tl.where(mask_nk, (g_code.to(tl.float32) - 1.5) * g_sc, 0.0)

            u_byte = tl.load(up_packed_ptr + byte_idx, mask=mask_nk, other=0)
            u_code = (u_byte >> bit_shift) & 3
            u_sc = tl.load(up_scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)
            w_up = tl.where(mask_nk, (u_code.to(tl.float32) - 1.5) * u_sc, 0.0)

            acc_gate += tl.sum(w_gate * x_vals[None, :], axis=1)
            acc_up += tl.sum(w_up * x_vals[None, :], axis=1)

        silu_gate = acc_gate * tl.sigmoid(acc_gate)
        out_val = silu_gate * acc_up
        tl.store(out_ptr + pid_m * stride_om + offs_n * stride_on, out_val.to(out_ptr.dtype.element_ty), mask=mask_n)

    @triton.jit
    def _e8_4bit_gate_up_swiglu_gemv_kernel(
        x_ptr,
        gate_packed_ptr,
        gate_scales_ptr,
        up_packed_ptr,
        up_scales_ptr,
        out_ptr,
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        acc_gate = tl.zeros((BLOCK_N,), dtype=tl.float32)
        acc_up = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_vals = tl.load(x_ptr + pid_m * stride_xm + offs_k * stride_xk, mask=mask_k, other=0.0).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            mask_nk = mask_n[:, None] & mask_k[None, :]
            byte_idx = flat_idx >> 1
            bit_shift = (flat_idx & 1) * 4
            scale_idx = flat_idx // BLOCK_SIZE

            g_byte = tl.load(gate_packed_ptr + byte_idx, mask=mask_nk, other=0)
            g_code = (g_byte >> bit_shift) & 15
            g_sc = tl.load(gate_scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)
            w_gate = tl.where(mask_nk, (g_code.to(tl.float32) - 7.5) * g_sc, 0.0)

            u_byte = tl.load(up_packed_ptr + byte_idx, mask=mask_nk, other=0)
            u_code = (u_byte >> bit_shift) & 15
            u_sc = tl.load(up_scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)
            w_up = tl.where(mask_nk, (u_code.to(tl.float32) - 7.5) * u_sc, 0.0)

            acc_gate += tl.sum(w_gate * x_vals[None, :], axis=1)
            acc_up += tl.sum(w_up * x_vals[None, :], axis=1)

        silu_gate = acc_gate * tl.sigmoid(acc_gate)
        out_val = silu_gate * acc_up
        tl.store(out_ptr + pid_m * stride_om + offs_n * stride_on, out_val.to(out_ptr.dtype.element_ty), mask=mask_n)

    @triton.jit
    def _e8_2bit_gemm_kernel(
        x_ptr,
        packed_ptr,
        scales_ptr,
        out_ptr,
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_M: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        offs_m = pid_m * BLOCK_M + tl.arange(0, BLOCK_M)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_m = offs_m < M
        mask_n = offs_n < N

        acc = tl.zeros((BLOCK_M, BLOCK_N), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_tile = tl.load(
                x_ptr + offs_m[:, None] * stride_xm + offs_k[None, :] * stride_xk,
                mask=mask_m[:, None] & mask_k[None, :],
                other=0.0,
            ).to(tl.float32)

            flat_idx = offs_n[None, :] * K + offs_k[:, None]
            mask_kn = mask_k[:, None] & mask_n[None, :]
            byte_idx = flat_idx >> 2
            bit_shift = (flat_idx & 3) * 2
            packed_byte = tl.load(packed_ptr + byte_idx, mask=mask_kn, other=0)
            code = (packed_byte >> bit_shift) & 3
            scale_idx = flat_idx // BLOCK_SIZE
            scale_val = tl.load(scales_ptr + scale_idx, mask=mask_kn, other=0.0).to(tl.float32)

            wt_tile = tl.where(mask_kn, (code.to(tl.float32) - 1.5) * scale_val, 0.0)
            acc += tl.dot(x_tile, wt_tile, allow_tf32=True)

        out_mask = mask_m[:, None] & mask_n[None, :]
        tl.store(
            out_ptr + offs_m[:, None] * stride_om + offs_n[None, :] * stride_on,
            acc.to(out_ptr.dtype.element_ty),
            mask=out_mask,
        )

    @triton.jit
    def _e8_4bit_gemm_kernel(
        x_ptr,
        packed_ptr,
        scales_ptr,
        out_ptr,
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_M: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        offs_m = pid_m * BLOCK_M + tl.arange(0, BLOCK_M)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_m = offs_m < M
        mask_n = offs_n < N

        acc = tl.zeros((BLOCK_M, BLOCK_N), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_tile = tl.load(
                x_ptr + offs_m[:, None] * stride_xm + offs_k[None, :] * stride_xk,
                mask=mask_m[:, None] & mask_k[None, :],
                other=0.0,
            ).to(tl.float32)

            flat_idx = offs_n[None, :] * K + offs_k[:, None]
            mask_kn = mask_k[:, None] & mask_n[None, :]
            byte_idx = flat_idx >> 1
            bit_shift = (flat_idx & 1) * 4
            packed_byte = tl.load(packed_ptr + byte_idx, mask=mask_kn, other=0)
            code = (packed_byte >> bit_shift) & 15
            scale_idx = flat_idx // BLOCK_SIZE
            scale_val = tl.load(scales_ptr + scale_idx, mask=mask_kn, other=0.0).to(tl.float32)

            wt_tile = tl.where(mask_kn, (code.to(tl.float32) - 7.5) * scale_val, 0.0)
            acc += tl.dot(x_tile, wt_tile, allow_tf32=True)

        out_mask = mask_m[:, None] & mask_n[None, :]
        tl.store(
            out_ptr + offs_m[:, None] * stride_om + offs_n[None, :] * stride_on,
            acc.to(out_ptr.dtype.element_ty),
            mask=out_mask,
        )

    @triton.jit
    def _e8_2bit_grouped_moe_gate_up_swiglu_kernel(
        x_ptr,          # [M, K]
        topk_idx_ptr,   # [M, TOP_K] int64
        gate_ptrs_ptr,  # [E] int64 device pointers to each expert's gate.e8_packed
        gsc_ptrs_ptr,   # [E] int64 device pointers to each expert's gate.e8_scales
        up_ptrs_ptr,    # [E] int64 device pointers to each expert's up.e8_packed
        usc_ptrs_ptr,   # [E] int64 device pointers to each expert's up.e8_scales
        out_ptr,        # [M, TOP_K, N]
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_os,
        stride_on,
        TOP_K: tl.constexpr,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        """
        CUDA-Graph-Safe Sparse Top-K MoE Gate+Up+SwiGLU Kernel (`E=8, TOP_K=2`):
        Reads `e_id = topk_idx[m, slot]` dynamically on GPU and dereferences only the `TOP_K=2`
        active experts' packed 2-bit E8 pointers (`4x` less DRAM read than evaluating all `E=8` experts!).
        """
        pid_ms = tl.program_id(0)
        pid_n = tl.program_id(1)
        m_idx = pid_ms // TOP_K
        s_idx = pid_ms % TOP_K
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        e_id = tl.load(topk_idx_ptr + m_idx * TOP_K + s_idx)
        g_pack_ptr = tl.load(gate_ptrs_ptr + e_id).to(tl.pointer_type(tl.uint8))
        g_sc_ptr = tl.load(gsc_ptrs_ptr + e_id).to(tl.pointer_type(tl.float16))
        u_pack_ptr = tl.load(up_ptrs_ptr + e_id).to(tl.pointer_type(tl.uint8))
        u_sc_ptr = tl.load(usc_ptrs_ptr + e_id).to(tl.pointer_type(tl.float16))

        acc_gate = tl.zeros((BLOCK_N,), dtype=tl.float32)
        acc_up = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K
            x_vals = tl.load(x_ptr + m_idx * stride_xm + offs_k * stride_xk, mask=mask_k, other=0.0).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            mask_nk = mask_n[:, None] & mask_k[None, :]
            byte_idx = flat_idx >> 2
            bit_shift = (flat_idx & 3) * 2
            scale_idx = flat_idx // BLOCK_SIZE

            g_byte = tl.load(g_pack_ptr + byte_idx, mask=mask_nk, other=0)
            g_code = (g_byte >> bit_shift) & 3
            g_sc = tl.load(g_sc_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)
            w_gate = tl.where(mask_nk, (g_code.to(tl.float32) - 1.5) * g_sc, 0.0)

            u_byte = tl.load(u_pack_ptr + byte_idx, mask=mask_nk, other=0)
            u_code = (u_byte >> bit_shift) & 3
            u_sc = tl.load(u_sc_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)
            w_up = tl.where(mask_nk, (u_code.to(tl.float32) - 1.5) * u_sc, 0.0)

            acc_gate += tl.sum(w_gate * x_vals[None, :], axis=1)
            acc_up += tl.sum(w_up * x_vals[None, :], axis=1)

        out_val = (acc_gate * tl.sigmoid(acc_gate)) * acc_up
        tl.store(
            out_ptr + m_idx * stride_om + s_idx * stride_os + offs_n * stride_on,
            out_val.to(out_ptr.dtype.element_ty),
            mask=mask_n,
        )

    @triton.jit
    def _e8_grouped_moe_down_weighted_kernel(
        mid_ptr,        # [M, TOP_K, K]
        topk_idx_ptr,   # [M, TOP_K] int64
        topk_w_ptr,     # [M, TOP_K]
        down_ptrs_ptr,  # [E] int64 device pointers to each expert's w_down.e8_packed
        dsc_ptrs_ptr,   # [E] int64 device pointers to each expert's w_down.e8_scales
        out_ptr,        # [M, N]
        M,
        N,
        K,
        stride_mm,
        stride_ms,
        stride_mk,
        stride_om,
        stride_on,
        TOP_K: tl.constexpr,
        BITS: tl.constexpr,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        """
        CUDA-Graph-Safe Sparse Top-K MoE Weighted `w_down` Reduction Kernel (`2-bit` or `4-bit`):
        Projects `[M, TOP_K, d_ff] -> [M, d_model]` across only the `TOP_K=2` selected experts and
        fuses the weighted sum `sum_{s=0..TOP_K-1} w[m, s] * w_down_{e[m, s]}(mid[m, s])` in registers!
        """
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        acc_total = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for s_idx in tl.static_range(0, TOP_K):
            e_id = tl.load(topk_idx_ptr + pid_m * TOP_K + s_idx)
            w_scale = tl.load(topk_w_ptr + pid_m * TOP_K + s_idx).to(tl.float32)
            d_pack_ptr = tl.load(down_ptrs_ptr + e_id).to(tl.pointer_type(tl.uint8))
            d_sc_ptr = tl.load(dsc_ptrs_ptr + e_id).to(tl.pointer_type(tl.float16))

            acc_s = tl.zeros((BLOCK_N,), dtype=tl.float32)
            for k0 in range(0, K, BLOCK_K):
                offs_k = k0 + tl.arange(0, BLOCK_K)
                mask_k = offs_k < K
                x_vals = tl.load(
                    mid_ptr + pid_m * stride_mm + s_idx * stride_ms + offs_k * stride_mk,
                    mask=mask_k,
                    other=0.0,
                ).to(tl.float32)

                flat_idx = offs_n[:, None] * K + offs_k[None, :]
                mask_nk = mask_n[:, None] & mask_k[None, :]
                scale_idx = flat_idx // BLOCK_SIZE
                d_sc = tl.load(d_sc_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)

                if BITS == 4:
                    byte_idx = flat_idx >> 1
                    bit_shift = (flat_idx & 1) * 4
                    d_byte = tl.load(d_pack_ptr + byte_idx, mask=mask_nk, other=0)
                    d_code = (d_byte >> bit_shift) & 15
                    w_d = tl.where(mask_nk, (d_code.to(tl.float32) - 7.5) * d_sc, 0.0)
                else:
                    byte_idx = flat_idx >> 2
                    bit_shift = (flat_idx & 3) * 2
                    d_byte = tl.load(d_pack_ptr + byte_idx, mask=mask_nk, other=0)
                    d_code = (d_byte >> bit_shift) & 3
                    w_d = tl.where(mask_nk, (d_code.to(tl.float32) - 1.5) * d_sc, 0.0)

                acc_s += tl.sum(w_d * x_vals[None, :], axis=1)
            acc_total += w_scale * acc_s

        tl.store(out_ptr + pid_m * stride_om + offs_n * stride_on, acc_total.to(out_ptr.dtype.element_ty), mask=mask_n)


def dequantize_e8_2bit_reference(
    packed_u8: torch.Tensor,
    scales_fp16: torch.Tensor,
    out_features: int,
    in_features: int,
    block_size: int = 512,
    dtype: torch.dtype = torch.float32,
) -> torch.Tensor:
    """Reference PyTorch unpacker matching `quantize_symmetric_2bit_codes` (`code - 1.5`)."""
    numel = out_features * in_features
    c0 = (packed_u8 & 3).to(torch.float32) - 1.5
    c1 = ((packed_u8 >> 2) & 3).to(torch.float32) - 1.5
    c2 = ((packed_u8 >> 4) & 3).to(torch.float32) - 1.5
    c3 = ((packed_u8 >> 6) & 3).to(torch.float32) - 1.5
    codes_flat = torch.stack([c0, c1, c2, c3], dim=-1).reshape(-1)
    n_blocks = scales_fp16.numel()
    total_padded = n_blocks * block_size
    codes_padded = codes_flat[:total_padded].view(n_blocks, block_size)
    recon = (codes_padded * scales_fp16.to(torch.float32).unsqueeze(-1)).reshape(-1)[:numel]
    return recon.view(out_features, in_features).to(dtype)


def dequantize_e8_4bit_reference(
    packed_u8: torch.Tensor,
    scales_fp16: torch.Tensor,
    out_features: int,
    in_features: int,
    block_size: int = 64,
    dtype: torch.dtype = torch.float32,
) -> torch.Tensor:
    """Reference PyTorch unpacker matching `quantize_symmetric_4bit_codes` (`code - 7.5`)."""
    numel = out_features * in_features
    c0 = (packed_u8 & 15).to(torch.float32) - 7.5
    c1 = ((packed_u8 >> 4) & 15).to(torch.float32) - 7.5
    codes_flat = torch.stack([c0, c1], dim=-1).reshape(-1)
    n_blocks = scales_fp16.numel()
    total_padded = n_blocks * block_size
    codes_padded = codes_flat[:total_padded].view(n_blocks, block_size)
    recon = (codes_padded * scales_fp16.to(torch.float32).unsqueeze(-1)).reshape(-1)[:numel]
    return recon.view(out_features, in_features).to(dtype)


def fused_e8_2bit_linear(
    x: torch.Tensor,
    packed_u8: torch.Tensor,
    scales_fp16: torch.Tensor,
    out_features: int,
    in_features: int,
    block_size: int = 512,
    bias: torch.Tensor | None = None,
    bits: int = 2,
) -> torch.Tensor:
    orig_shape = x.shape
    x_2d = x.reshape(-1, in_features).contiguous()
    M = x_2d.shape[0]

    if HAS_TRITON and x_2d.is_cuda:
        if M <= 8:
            BLOCK_N = 16 if out_features >= 1024 else 32
            BLOCK_K = 256
            SPLIT_K = 2 if (in_features >= 2048 and M == 1) else 1
            kern = _e8_4bit_gemv_kernel if bits == 4 else _e8_2bit_gemv_kernel
            if SPLIT_K > 1:
                out_f32 = torch.zeros((M, out_features), device=x_2d.device, dtype=torch.float32)
                grid = (M, triton.cdiv(out_features, BLOCK_N), SPLIT_K)
                kern[grid](
                    x_2d,
                    packed_u8,
                    scales_fp16,
                    out_f32,
                    M,
                    out_features,
                    in_features,
                    x_2d.stride(0),
                    x_2d.stride(1),
                    out_f32.stride(0),
                    out_f32.stride(1),
                    BLOCK_SIZE=block_size,
                    BLOCK_N=BLOCK_N,
                    BLOCK_K=BLOCK_K,
                    SPLIT_K=SPLIT_K,
                    num_warps=4,
                )
                out = out_f32.to(x_2d.dtype)
            else:
                out = torch.empty((M, out_features), device=x_2d.device, dtype=x_2d.dtype)
                grid = (M, triton.cdiv(out_features, BLOCK_N), 1)
                kern[grid](
                    x_2d,
                    packed_u8,
                    scales_fp16,
                    out,
                    M,
                    out_features,
                    in_features,
                    x_2d.stride(0),
                    x_2d.stride(1),
                    out.stride(0),
                    out.stride(1),
                    BLOCK_SIZE=block_size,
                    BLOCK_N=BLOCK_N,
                    BLOCK_K=BLOCK_K,
                    SPLIT_K=1,
                    num_warps=4,
                )
        else:
            out = torch.empty((M, out_features), device=x_2d.device, dtype=x_2d.dtype)
            BLOCK_M = 16 if M <= 16 else 32
            BLOCK_N = 64
            BLOCK_K = 64
            grid = (triton.cdiv(M, BLOCK_M), triton.cdiv(out_features, BLOCK_N))
            kern_m = _e8_4bit_gemm_kernel if bits == 4 else _e8_2bit_gemm_kernel
            kern_m[grid](
                x_2d,
                packed_u8,
                scales_fp16,
                out,
                M,
                out_features,
                in_features,
                x_2d.stride(0),
                x_2d.stride(1),
                out.stride(0),
                out.stride(1),
                BLOCK_SIZE=block_size,
                BLOCK_M=BLOCK_M,
                BLOCK_N=BLOCK_N,
                BLOCK_K=BLOCK_K,
            )
        if bias is not None:
            out = out + bias.to(out.dtype)
        return out.view(*orig_shape[:-1], out_features)

    deq_fn = dequantize_e8_4bit_reference if bits == 4 else dequantize_e8_2bit_reference
    w_deq = deq_fn(
        packed_u8, scales_fp16, out_features, in_features, block_size=block_size, dtype=x_2d.dtype
    )
    out = F.linear(x_2d, w_deq, bias.to(x_2d.dtype) if bias is not None else None)
    return out.view(*orig_shape[:-1], out_features)


def fused_e8_2bit_gate_up_swiglu(
    x: torch.Tensor,
    gate_lin: "E8PackedLinear",
    up_lin: "E8PackedLinear",
) -> torch.Tensor:
    """
    Fuses `silu(gate_lin(x)) * up_lin(x)` into a single Triton GEMV launch when M <= 8
    and both projections use 2-bit E8 packing, reusing `x` from L1/registers.
    """
    orig_shape = x.shape
    in_f = gate_lin.in_features
    out_f = gate_lin.out_features
    x_2d = x.reshape(-1, in_f).contiguous()
    M = x_2d.shape[0]
    if (
        HAS_TRITON
        and x_2d.is_cuda
        and M <= 8
        and gate_lin.bits == up_lin.bits
        and gate_lin.bits in (2, 4)
        and gate_lin.block_size == up_lin.block_size
    ):
        out = torch.empty((M, out_f), device=x_2d.device, dtype=x_2d.dtype)
        BLOCK_N = 16 if out_f >= 1024 else 32
        BLOCK_K = 256
        grid = (M, triton.cdiv(out_f, BLOCK_N))
        kern = _e8_4bit_gate_up_swiglu_gemv_kernel if gate_lin.bits == 4 else _e8_2bit_gate_up_swiglu_gemv_kernel
        kern[grid](
            x_2d,
            gate_lin.e8_packed,
            gate_lin.e8_scales,
            up_lin.e8_packed,
            up_lin.e8_scales,
            out,
            M,
            out_f,
            in_f,
            x_2d.stride(0),
            x_2d.stride(1),
            out.stride(0),
            out.stride(1),
            BLOCK_SIZE=gate_lin.block_size,
            BLOCK_N=BLOCK_N,
            BLOCK_K=BLOCK_K,
            num_warps=4,
        )
        return out.view(*orig_shape[:-1], out_f)
    g = gate_lin(x)
    u = up_lin(x)
    return F.silu(g) * u


class E8PackedLinear(nn.Module):
    """Drop-in replacement for `nn.Linear` storing compressed 2-bit or 4-bit Gosset E8 buffers."""

    def __init__(
        self,
        in_features: int,
        out_features: int,
        packed_u8: torch.Tensor,
        scales_fp16: torch.Tensor,
        block_size: int = 512,
        bias: torch.Tensor | None = None,
        bits: int = 2,
    ):
        super().__init__()
        assert bits in (2, 4), f"Unsupported E8 bit-width: {bits}"
        self.in_features = in_features
        self.out_features = out_features
        self.block_size = block_size
        self.bits = bits
        self.register_buffer("e8_packed", packed_u8.contiguous().to(torch.uint8))
        self.register_buffer("e8_scales", scales_fp16.contiguous().to(torch.float16))
        if bias is not None:
            self.register_buffer("bias", bias.contiguous())
        else:
            self.bias = None

    @classmethod
    def from_float(cls, linear: nn.Linear, block_size: int = 512, bits: int = 2) -> "E8PackedLinear":
        q_fn = quantize_symmetric_4bit_codes if bits == 4 else quantize_symmetric_2bit_codes
        _, packed_u8, scales_fp16 = q_fn(linear.weight.data, block_size=block_size)
        b = linear.bias.detach().clone() if linear.bias is not None else None
        mod = cls(
            in_features=linear.in_features,
            out_features=linear.out_features,
            packed_u8=packed_u8,
            scales_fp16=scales_fp16,
            block_size=block_size,
            bias=b,
            bits=bits,
        )
        return mod.to(linear.weight.device)

    def packed_nbytes(self) -> int:
        nb = self.e8_packed.numel() * self.e8_packed.element_size()
        nb += self.e8_scales.numel() * self.e8_scales.element_size()
        if self.bias is not None:
            nb += self.bias.numel() * self.bias.element_size()
        return nb

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return fused_e8_2bit_linear(
            x,
            self.e8_packed,
            self.e8_scales,
            self.out_features,
            self.in_features,
            block_size=self.block_size,
            bias=self.bias,
            bits=self.bits,
        )


def build_e8_moe_ptr_table(experts: nn.ModuleList) -> dict | None:
    """
    Builds cached GPU `int64` device-pointer tables for a `ModuleList` of `NextGenPolytopeExpert`
    modules when every `w_gate`/`w_up` is 2-bit `E8PackedLinear` and `w_down` is 2-bit or 4-bit
    `E8PackedLinear` with uniform `block_size`. Returns `None` for float/non-CUDA experts.
    """
    if not HAS_TRITON or len(experts) == 0:
        return None
    e0 = experts[0]
    if not (
        isinstance(getattr(e0, "w_gate", None), E8PackedLinear)
        and isinstance(getattr(e0, "w_up", None), E8PackedLinear)
        and isinstance(getattr(e0, "w_down", None), E8PackedLinear)
    ):
        return None
    if not e0.w_gate.e8_packed.is_cuda:
        return None
    bs = e0.w_gate.block_size
    down_bits = e0.w_down.bits
    g_ptrs, gs_ptrs, u_ptrs, us_ptrs, d_ptrs, ds_ptrs = [], [], [], [], [], []
    for ex in experts:
        wg, wu, wd = ex.w_gate, ex.w_up, ex.w_down
        if not (isinstance(wg, E8PackedLinear) and isinstance(wu, E8PackedLinear) and isinstance(wd, E8PackedLinear)):
            return None
        if wg.bits != 2 or wu.bits != 2 or wd.bits != down_bits:
            return None
        if wg.block_size != bs or wu.block_size != bs or wd.block_size != bs:
            return None
        if wg.bias is not None or wu.bias is not None or wd.bias is not None:
            return None
        g_ptrs.append(wg.e8_packed.data_ptr())
        gs_ptrs.append(wg.e8_scales.data_ptr())
        u_ptrs.append(wu.e8_packed.data_ptr())
        us_ptrs.append(wu.e8_scales.data_ptr())
        d_ptrs.append(wd.e8_packed.data_ptr())
        ds_ptrs.append(wd.e8_scales.data_ptr())
    dev = e0.w_gate.e8_packed.device
    return {
        "gate_ptrs": torch.tensor(g_ptrs, dtype=torch.int64, device=dev),
        "gsc_ptrs": torch.tensor(gs_ptrs, dtype=torch.int64, device=dev),
        "up_ptrs": torch.tensor(u_ptrs, dtype=torch.int64, device=dev),
        "usc_ptrs": torch.tensor(us_ptrs, dtype=torch.int64, device=dev),
        "down_ptrs": torch.tensor(d_ptrs, dtype=torch.int64, device=dev),
        "dsc_ptrs": torch.tensor(ds_ptrs, dtype=torch.int64, device=dev),
        "d_model": e0.w_gate.in_features,
        "d_ff": e0.w_gate.out_features,
        "block_size": bs,
        "down_bits": down_bits,
        "first_ptr": g_ptrs[0],
    }


def fused_e8_sparse_moe_topk(
    h_flat: torch.Tensor,         # [M, d_model]
    topk_idx: torch.Tensor,       # [M, top_k]
    topk_weights: torch.Tensor,   # [M, top_k]
    ptr_table: dict,
) -> torch.Tensor:
    """
    Zero-CPU-Sync, CUDA-Graph-Safe Sparse Top-K E8 MoE Execution (`M <= 16`, `top_k == 2`):
    Evaluates ONLY the `top_k = 2` selected experts per token in 2 Triton launches instead of
    looping over all `E = 8` experts (`24` launches/layer -> `2` launches/layer, `4x` less DRAM!).
    """
    M, d_model = h_flat.shape
    top_k = int(topk_idx.size(1))
    d_ff = int(ptr_table["d_ff"])
    bs = int(ptr_table["block_size"])
    down_bits = int(ptr_table["down_bits"])

    h_c = h_flat.contiguous()
    idx_c = topk_idx.contiguous().to(torch.int64)
    w_c = topk_weights.contiguous()

    mid = torch.empty((M, top_k, d_ff), device=h_c.device, dtype=h_c.dtype)
    BLOCK_N1 = 16 if d_ff >= 1024 else 32
    BLOCK_K1 = 256
    _e8_2bit_grouped_moe_gate_up_swiglu_kernel[(M * top_k, triton.cdiv(d_ff, BLOCK_N1))](
        h_c,
        idx_c,
        ptr_table["gate_ptrs"],
        ptr_table["gsc_ptrs"],
        ptr_table["up_ptrs"],
        ptr_table["usc_ptrs"],
        mid,
        M,
        d_ff,
        d_model,
        h_c.stride(0),
        h_c.stride(1),
        mid.stride(0),
        mid.stride(1),
        mid.stride(2),
        TOP_K=top_k,
        BLOCK_SIZE=bs,
        BLOCK_N=BLOCK_N1,
        BLOCK_K=BLOCK_K1,
        num_warps=4,
    )

    out = torch.empty((M, d_model), device=h_c.device, dtype=h_c.dtype)
    BLOCK_N2 = 16 if d_model >= 1024 else 32
    BLOCK_K2 = 256
    _e8_grouped_moe_down_weighted_kernel[(M, triton.cdiv(d_model, BLOCK_N2))](
        mid,
        idx_c,
        w_c,
        ptr_table["down_ptrs"],
        ptr_table["dsc_ptrs"],
        out,
        M,
        d_model,
        d_ff,
        mid.stride(0),
        mid.stride(1),
        mid.stride(2),
        out.stride(0),
        out.stride(1),
        TOP_K=top_k,
        BITS=down_bits,
        BLOCK_SIZE=bs,
        BLOCK_N=BLOCK_N2,
        BLOCK_K=BLOCK_K2,
        num_warps=4,
    )
    return out
