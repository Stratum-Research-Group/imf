"""
imf/kernels/triton_fused_plq_fp4_tc_gemm.py
Blackwell SM 12.0 Tensor Core (tl.dot) Triton Kernels for E8 PLQ & Hybrid FP4/PLQ GEMM.
Replaces scalar SIMT global nibble loops with block-tiled in-SRAM nibble dequantization
followed by native SM 12.0 FP16 Tensor Core matrix multiply-accumulate (tl.dot).
"""

import torch
import triton
import triton.language as tl


@triton.jit
def _triton_plq_tc_gemm_kernel(
    A_ptr,          # [M, K] fp16
    B_quant_ptr,    # [K // 2, N] uint8
    CB_ptr,         # [16] fp16
    C_ptr,          # [M, N] fp16
    M: tl.constexpr,
    N: tl.constexpr,
    K: tl.constexpr,
    BLOCK_M: tl.constexpr,
    BLOCK_N: tl.constexpr,
    BLOCK_K: tl.constexpr,  # must be even and >= 32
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

        a_ptrs = A_ptr + offs_m[:, None] * K + offs_k[None, :]
        a = tl.load(a_ptrs, mask=mask_m[:, None] & mask_k[None, :], other=0.0)

        kb = offs_k >> 1
        b_ptrs = B_quant_ptr + kb[:, None] * N + offs_n[None, :]
        packed = tl.load(b_ptrs, mask=mask_k[:, None] & mask_n[None, :], other=0)
        is_hi = (offs_k & 1)[:, None]
        nib = tl.where(is_hi != 0, (packed >> 4) & 0x0F, packed & 0x0F)
        b = tl.load(CB_ptr + nib.to(tl.int32), mask=mask_k[:, None] & mask_n[None, :], other=0.0)

        acc = tl.dot(a.to(tl.float16), b.to(tl.float16), acc)

    c_ptrs = C_ptr + offs_m[:, None] * N + offs_n[None, :]
    tl.store(c_ptrs, acc.to(tl.float16), mask=mask_m[:, None] & mask_n[None, :])


@triton.jit
def _triton_fp4_plq_tc_gemm_kernel(
    A_fp4_ptr,      # [M, K // 2] uint8
    W_plq_ptr,      # [K // 2, N] uint8
    FP4_lut_ptr,    # [16] fp16
    CB_ptr,         # [16] fp16
    C_ptr,          # [M, N] fp16
    M: tl.constexpr,
    N: tl.constexpr,
    K: tl.constexpr,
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
    k_half = K // 2

    acc = tl.zeros((BLOCK_M, BLOCK_N), dtype=tl.float32)

    for k0 in range(0, K, BLOCK_K):
        offs_k = k0 + tl.arange(0, BLOCK_K)
        mask_k = offs_k < K
        kb = offs_k >> 1

        a_ptrs = A_fp4_ptr + offs_m[:, None] * k_half + kb[None, :]
        a_pk = tl.load(a_ptrs, mask=mask_m[:, None] & mask_k[None, :], other=0)
        a_hi = (offs_k & 1)[None, :]
        a_nib = tl.where(a_hi != 0, (a_pk >> 4) & 0x0F, a_pk & 0x0F)
        a = tl.load(FP4_lut_ptr + a_nib.to(tl.int32), mask=mask_m[:, None] & mask_k[None, :], other=0.0)

        w_ptrs = W_plq_ptr + kb[:, None] * N + offs_n[None, :]
        w_pk = tl.load(w_ptrs, mask=mask_k[:, None] & mask_n[None, :], other=0)
        w_hi = (offs_k & 1)[:, None]
        w_nib = tl.where(w_hi != 0, (w_pk >> 4) & 0x0F, w_pk & 0x0F)
        b = tl.load(CB_ptr + w_nib.to(tl.int32), mask=mask_k[:, None] & mask_n[None, :], other=0.0)

        acc = tl.dot(a.to(tl.float16), b.to(tl.float16), acc)

    c_ptrs = C_ptr + offs_m[:, None] * N + offs_n[None, :]
    tl.store(c_ptrs, acc.to(tl.float16), mask=mask_m[:, None] & mask_n[None, :])


_FP4_LUT_CACHE = {}


def _get_fp4_lut(device: torch.device) -> torch.Tensor:
    key = str(device)
    if key not in _FP4_LUT_CACHE:
        _FP4_LUT_CACHE[key] = torch.tensor(
            [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0,
             -0.0, -0.5, -1.0, -1.5, -2.0, -3.0, -4.0, -6.0],
            device=device,
            dtype=torch.float16,
        )
    return _FP4_LUT_CACHE[key]


def triton_plq_tc_gemm(a: torch.Tensor, b_quant: torch.Tensor, codebook: torch.Tensor) -> torch.Tensor:
    assert a.is_cuda and b_quant.is_cuda and codebook.is_cuda
    M, K = a.shape
    Kh, N = b_quant.shape
    assert K % 2 == 0 and Kh == K // 2, f"Shape mismatch: A={a.shape}, B_quant={b_quant.shape}"
    assert codebook.numel() == 16
    a_c = a.contiguous().half()
    b_c = b_quant.contiguous()
    cb_c = codebook.contiguous().half()
    out = torch.empty((M, N), device=a.device, dtype=torch.float16)

    BLOCK_M = 64 if M >= 64 else 16
    BLOCK_N = 64 if N >= 64 else 16
    BLOCK_K = 64 if K >= 64 else 32
    grid = (triton.cdiv(M, BLOCK_M), triton.cdiv(N, BLOCK_N))
    _triton_plq_tc_gemm_kernel[grid](
        a_c, b_c, cb_c, out,
        M=M, N=N, K=K,
        BLOCK_M=BLOCK_M, BLOCK_N=BLOCK_N, BLOCK_K=BLOCK_K,
        num_warps=4,
    )
    return out


def triton_fp4_plq_tc_gemm(act_fp4: torch.Tensor, weight_plq: torch.Tensor, codebook: torch.Tensor) -> torch.Tensor:
    assert act_fp4.is_cuda and weight_plq.is_cuda and codebook.is_cuda
    M, Kh_a = act_fp4.shape
    Kh_w, N = weight_plq.shape
    assert Kh_a == Kh_w, f"K mismatch: act_fp4={act_fp4.shape}, weight_plq={weight_plq.shape}"
    assert codebook.numel() == 16
    K = Kh_a * 2
    out = torch.empty((M, N), device=act_fp4.device, dtype=torch.float16)
    fp4_lut = _get_fp4_lut(act_fp4.device)

    BLOCK_M = 64 if M >= 64 else 16
    BLOCK_N = 64 if N >= 64 else 16
    BLOCK_K = 64 if K >= 64 else 32
    grid = (triton.cdiv(M, BLOCK_M), triton.cdiv(N, BLOCK_N))
    _triton_fp4_plq_tc_gemm_kernel[grid](
        act_fp4.contiguous(), weight_plq.contiguous(), fp4_lut, codebook.contiguous().half(), out,
        M=M, N=N, K=K,
        BLOCK_M=BLOCK_M, BLOCK_N=BLOCK_N, BLOCK_K=BLOCK_K,
        num_warps=4,
    )
    return out
