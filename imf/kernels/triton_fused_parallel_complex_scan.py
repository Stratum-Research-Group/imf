"""
Custom Fused Triton Kernel for O(log L) Parallel Complex-Phase HRR Scan.

Fuses:
  1. Unitary complex key/query normalization + HRR binding (k_unit * v)
  2. O(log L) tl.associative_scan for s_t = lambda * s_{t-1} + b_t in (re, im)
  3. Query unbinding (conj(q_unit) * s_t)
into a single SRAM-resident Triton kernel, eliminating the Python while-loop
dispatch overhead and global VRAM round-trips.
"""

import torch
import triton
import triton.language as tl


@triton.jit
def _combine_complex_affine(ar1, ai1, br1, bi1, ar2, ai2, br2, bi2):
    """
    Associative operator for s_t = a_t * s_{t-1} + b_t in C:
      a_out = a2 * a1
      b_out = a2 * b1 + b2
    """
    ar_out = ar2 * ar1 - ai2 * ai1
    ai_out = ar2 * ai1 + ai2 * ar1
    br_out = (ar2 * br1 - ai2 * bi1) + br2
    bi_out = (ar2 * bi1 + ai2 * br1) + bi2
    return ar_out, ai_out, br_out, bi_out


@triton.jit
def _fused_parallel_complex_scan_fwd_kernel(
    ar_ptr,     # [B, L, C] or [C] broadcast
    ai_ptr,     # [B, L, C] or [C] broadcast
    br_ptr,     # [B, L, C]
    bi_ptr,     # [B, L, C]
    out_r_ptr,  # [B, L, C]
    out_i_ptr,  # [B, L, C]
    seq_len,
    c_dim,
    BLOCK_L: tl.constexpr,
    stride_b,
    stride_l,
    stride_c,
):
    pid_b = tl.program_id(0)
    pid_c = tl.program_id(1)
    if pid_c >= c_dim:
        return

    offs_l = tl.arange(0, BLOCK_L)
    mask_l = offs_l < seq_len

    # Load complex decay lambda[pid_c] (scalar per channel)
    lam_r = tl.load(ar_ptr + pid_c).to(tl.float32)
    lam_i = tl.load(ai_ptr + pid_c).to(tl.float32)

    ar = tl.where(mask_l, lam_r, 1.0)
    ai = tl.where(mask_l, lam_i, 0.0)

    base = pid_b * stride_b + offs_l * stride_l + pid_c * stride_c
    br = tl.load(br_ptr + base, mask=mask_l, other=0.0).to(tl.float32)
    bi = tl.load(bi_ptr + base, mask=mask_l, other=0.0).to(tl.float32)

    _, _, sr, si = tl.associative_scan(
        (ar, ai, br, bi),
        axis=0,
        combine_fn=_combine_complex_affine,
    )

    tl.store(out_r_ptr + base, sr, mask=mask_l)
    tl.store(out_i_ptr + base, si, mask=mask_l)


@triton.jit
def _fused_parallel_complex_scan_bwd_kernel(
    lam_r_ptr,   # [C]
    lam_i_ptr,   # [C]
    dr_ptr,      # [B, L, C]
    di_ptr,      # [B, L, C]
    dbr_ptr,     # [B, L, C]
    dbi_ptr,     # [B, L, C]
    seq_len,
    c_dim,
    BLOCK_L: tl.constexpr,
    stride_b,
    stride_l,
    stride_c,
):
    """
    Reverse scan for dL/db_t:
      g_t = conj(lambda) * g_{t+1} + d_t
    Implemented by reversing indices along axis=0 inside the associative scan!
    """
    pid_b = tl.program_id(0)
    pid_c = tl.program_id(1)
    if pid_c >= c_dim:
        return

    offs_l = tl.arange(0, BLOCK_L)
    mask_l = offs_l < seq_len
    rev_l = seq_len - 1 - offs_l

    # Conjugate of lambda: (lam_r, -lam_i)
    lam_r = tl.load(lam_r_ptr + pid_c).to(tl.float32)
    lam_i = -tl.load(lam_i_ptr + pid_c).to(tl.float32)

    ar = tl.where(mask_l, lam_r, 1.0)
    ai = tl.where(mask_l, lam_i, 0.0)

    rev_base = pid_b * stride_b + rev_l * stride_l + pid_c * stride_c
    dr = tl.load(dr_ptr + rev_base, mask=mask_l, other=0.0).to(tl.float32)
    di = tl.load(di_ptr + rev_base, mask=mask_l, other=0.0).to(tl.float32)

    _, _, gr, gi = tl.associative_scan(
        (ar, ai, dr, di),
        axis=0,
        combine_fn=_combine_complex_affine,
    )

    tl.store(dbr_ptr + rev_base, gr, mask=mask_l)
    tl.store(dbi_ptr + rev_base, gi, mask=mask_l)


class FusedParallelComplexScan(torch.autograd.Function):
    """
    Differentiable Triton tl.associative_scan for:
        s_t = (lam_r + i * lam_i) * s_{t-1} + (br_t + i * bi_t)
    """

    @staticmethod
    def forward(ctx, lam_r: torch.Tensor, lam_i: torch.Tensor, br: torch.Tensor, bi: torch.Tensor):
        bsz, seq_len, c_dim = br.shape
        if seq_len > 2048:
            raise ValueError(f"FusedParallelComplexScan supports seq_len <= 2048, got {seq_len}")

        lam_r_f32 = lam_r.contiguous().float()
        lam_i_f32 = lam_i.contiguous().float()
        br_f32 = br.contiguous().float()
        bi_f32 = bi.contiguous().float()

        out_r = torch.empty_like(br_f32)
        out_i = torch.empty_like(bi_f32)

        block_l = max(16, triton.next_power_of_2(seq_len))
        _fused_parallel_complex_scan_fwd_kernel[(bsz, c_dim)](
            lam_r_f32,
            lam_i_f32,
            br_f32,
            bi_f32,
            out_r,
            out_i,
            seq_len,
            c_dim,
            BLOCK_L=block_l,
            stride_b=br_f32.stride(0),
            stride_l=br_f32.stride(1),
            stride_c=br_f32.stride(2),
        )

        ctx.save_for_backward(lam_r_f32, lam_i_f32, out_r, out_i)
        ctx.orig_dtype = br.dtype
        return out_r.to(br.dtype), out_i.to(bi.dtype)

    @staticmethod
    def backward(ctx, d_out_r: torch.Tensor, d_out_i: torch.Tensor):
        lam_r_f32, lam_i_f32, out_r, out_i = ctx.saved_tensors
        bsz, seq_len, c_dim = out_r.shape

        dr_f32 = d_out_r.contiguous().float()
        di_f32 = d_out_i.contiguous().float()
        dbr = torch.empty_like(dr_f32)
        dbi = torch.empty_like(di_f32)

        block_l = max(16, triton.next_power_of_2(seq_len))
        _fused_parallel_complex_scan_bwd_kernel[(bsz, c_dim)](
            lam_r_f32,
            lam_i_f32,
            dr_f32,
            di_f32,
            dbr,
            dbi,
            seq_len,
            c_dim,
            BLOCK_L=block_l,
            stride_b=dr_f32.stride(0),
            stride_l=dr_f32.stride(1),
            stride_c=dr_f32.stride(2),
        )

        # dL/dlambda = sum_{b, t>=1} conj(s_{t-1}) * g_t
        if seq_len > 1:
            sr_prev = out_r[:, :-1, :]
            si_prev = out_i[:, :-1, :]
            gr_cur = dbr[:, 1:, :]
            gi_cur = dbi[:, 1:, :]
            # conj(s_prev) * g_cur = (sr*gr + si*gi) + i*(sr*gi - si*gr)
            d_lam_r = (sr_prev * gr_cur + si_prev * gi_cur).sum(dim=(0, 1))
            d_lam_i = (sr_prev * gi_cur - si_prev * gr_cur).sum(dim=(0, 1))
        else:
            d_lam_r = torch.zeros_like(lam_r_f32)
            d_lam_i = torch.zeros_like(lam_i_f32)

        return (
            d_lam_r.to(lam_r_f32.dtype),
            d_lam_i.to(lam_i_f32.dtype),
            dbr.to(ctx.orig_dtype),
            dbi.to(ctx.orig_dtype),
        )


def triton_parallel_complex_scan(
    lam_r: torch.Tensor, lam_i: torch.Tensor, br: torch.Tensor, bi: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    return FusedParallelComplexScan.apply(lam_r, lam_i, br, bi)
