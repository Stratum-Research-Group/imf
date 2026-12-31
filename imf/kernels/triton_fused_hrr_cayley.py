"""
Phase 4 Fused Triton Kernel for Holographic HRR + Cayley SO(D) Rolling Scan.

Eliminates the Python per-timestep kernel launch overhead in:
    state[t] = gamma * (state[t-1] @ rotor) + bound[t]
by executing the entire temporal scan inside a single Triton kernel per batch item.
"""

import torch
import triton
import triton.language as tl


@triton.jit
def _fused_cayley_scan_kernel(
    bound_ptr,       # [B, L, D]
    rotor_ptr,       # [D, D]
    init_ptr,        # [B, D]
    out_states_ptr,  # [B, L, D]
    final_state_ptr, # [B, D]
    gamma,           # float32 scalar
    seq_len,         # int32
    dim: tl.constexpr,
    BLOCK_D: tl.constexpr,
    stride_b_b,
    stride_b_l,
    stride_b_d,
    stride_r_row,
    stride_r_col,
    stride_i_b,
    stride_i_d,
):
    pid_b = tl.program_id(0)
    offs_d = tl.arange(0, BLOCK_D)
    mask_d = offs_d < dim

    # Load initial state [BLOCK_D] into registers
    state = tl.load(
        init_ptr + pid_b * stride_i_b + offs_d * stride_i_d,
        mask=mask_d,
        other=0.0,
    ).to(tl.float32)

    # Sequential scan over t = 0 .. seq_len - 1 inside SRAM/registers
    for t in range(seq_len):
        # Compute state @ rotor without materializing [D, D] all at once if needed,
        # or tile over input dimension k in chunks of 32 for register efficiency.
        acc = tl.zeros([BLOCK_D], dtype=tl.float32)
        for k_start in range(0, dim, 32):
            offs_k = k_start + tl.arange(0, 32)
            mask_k = offs_k < dim
            # Extract slice of state via mask + sum? Better: load state_k from registers
            # is not indexed dynamically in Triton, so use 2D outer-product reduction
            # when BLOCK_D <= 256, or compute via dot/broadcast.
            # Actually, for k_start..k_start+32 we can mask state & sum:
            s_mask = (offs_d >= k_start) & (offs_d < k_start + 32) & mask_d
            s_slice = tl.where(s_mask, state, 0.0)
            # Reduce s_slice into [32] by reshaping [BLOCK_D // 32, 32] -> sum axis 0
            s_32 = tl.sum(tl.reshape(s_slice, [BLOCK_D // 32, 32]), axis=0)  # [32]

            r_tile = tl.load(
                rotor_ptr + offs_k[:, None] * stride_r_row + offs_d[None, :] * stride_r_col,
                mask=mask_k[:, None] & mask_d[None, :],
                other=0.0,
            ).to(tl.float32)  # [32, BLOCK_D]
            acc += tl.sum(s_32[:, None] * r_tile, axis=0)

        b_vec = tl.load(
            bound_ptr + pid_b * stride_b_b + t * stride_b_l + offs_d * stride_b_d,
            mask=mask_d,
            other=0.0,
        ).to(tl.float32)

        state = gamma * acc + b_vec
        tl.store(
            out_states_ptr + pid_b * stride_b_b + t * stride_b_l + offs_d * stride_b_d,
            state,
            mask=mask_d,
        )

    tl.store(
        final_state_ptr + pid_b * stride_i_b + offs_d * stride_i_d,
        state,
        mask=mask_d,
    )


@triton.jit
def _fused_cayley_bwd_scan_kernel(
    d_states_ptr,    # [B, L, D]
    d_final_ptr,     # [B, D]
    rotor_ptr,       # [D, D] (we multiply by rotor.T, so we load rotor[d_out, k]!)
    d_bound_ptr,     # [B, L, D]
    d_init_ptr,      # [B, D]
    gamma,           # float32 scalar
    seq_len,         # int32
    dim: tl.constexpr,
    BLOCK_D: tl.constexpr,
    stride_b_b,
    stride_b_l,
    stride_b_d,
    stride_r_row,
    stride_r_col,
    stride_i_b,
    stride_i_d,
):
    pid_b = tl.program_id(0)
    offs_d = tl.arange(0, BLOCK_D)
    mask_d = offs_d < dim

    carry = tl.load(
        d_final_ptr + pid_b * stride_i_b + offs_d * stride_i_d,
        mask=mask_d,
        other=0.0,
    ).to(tl.float32)

    for step in range(seq_len):
        t = seq_len - 1 - step
        ds = tl.load(
            d_states_ptr + pid_b * stride_b_b + t * stride_b_l + offs_d * stride_b_d,
            mask=mask_d,
            other=0.0,
        ).to(tl.float32)

        g_t = ds + carry
        tl.store(
            d_bound_ptr + pid_b * stride_b_b + t * stride_b_l + offs_d * stride_b_d,
            g_t,
            mask=mask_d,
        )

        # carry_next = gamma * (g_t @ rotor.T)
        acc = tl.zeros([BLOCK_D], dtype=tl.float32)
        for k_start in range(0, dim, 32):
            offs_k = k_start + tl.arange(0, 32)
            mask_k = offs_k < dim
            g_mask = (offs_d >= k_start) & (offs_d < k_start + 32) & mask_d
            g_slice = tl.where(g_mask, g_t, 0.0)
            g_32 = tl.sum(tl.reshape(g_slice, [BLOCK_D // 32, 32]), axis=0)

            # Transpose access: rotor.T[k, d] = rotor[d, k]
            rt_tile = tl.load(
                rotor_ptr + offs_d[None, :] * stride_r_row + offs_k[:, None] * stride_r_col,
                mask=mask_k[:, None] & mask_d[None, :],
                other=0.0,
            ).to(tl.float32)
            acc += tl.sum(g_32[:, None] * rt_tile, axis=0)

        carry = gamma * acc

    tl.store(
        d_init_ptr + pid_b * stride_i_b + offs_d * stride_i_d,
        carry,
        mask=mask_d,
    )


def fused_cayley_hrr_scan(
    bound: torch.Tensor,
    rotor: torch.Tensor,
    gamma: float,
    initial_state: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Fused Triton scan for:
        state[t] = gamma * (state[t-1] @ rotor) + bound[t]

    Args:
        bound: [B, L, D] on CUDA (float32)
        rotor: [D, D] on CUDA (float32)
        gamma: scalar float in (0, 1]
        initial_state: optional [B, D] on CUDA
    Returns:
        (out_states [B, L, D], final_state [B, D])
    """
    bsz, seq_len, dim = bound.shape
    if not bound.is_cuda:
        raise ValueError("fused_cayley_hrr_scan requires CUDA tensors")
    if dim > 512:
        raise ValueError(f"fused_cayley_hrr_scan supports dim <= 512, got {dim}")

    bound_f32 = bound.contiguous().float()
    rotor_f32 = rotor.contiguous().float()
    init_f32 = (
        torch.zeros(bsz, dim, device=bound.device, dtype=torch.float32)
        if initial_state is None
        else initial_state.contiguous().float()
    )

    out_states = torch.empty_like(bound_f32)
    final_state = torch.empty_like(init_f32)

    block_d = max(32, triton.next_power_of_2(dim))
    _fused_cayley_scan_kernel[(bsz,)](
        bound_f32,
        rotor_f32,
        init_f32,
        out_states,
        final_state,
        float(gamma),
        seq_len,
        dim=dim,
        BLOCK_D=block_d,
        stride_b_b=bound_f32.stride(0),
        stride_b_l=bound_f32.stride(1),
        stride_b_d=bound_f32.stride(2),
        stride_r_row=rotor_f32.stride(0),
        stride_r_col=rotor_f32.stride(1),
        stride_i_b=init_f32.stride(0),
        stride_i_d=init_f32.stride(1),
    )
    return out_states.to(bound.dtype), final_state.to(bound.dtype)


class FusedCayleyHRRScan(torch.autograd.Function):
    """Differentiable Triton-accelerated forward + backward Cayley-HRR scan."""

    @staticmethod
    def forward(ctx, bound: torch.Tensor, rotor: torch.Tensor, gamma: torch.Tensor, initial_state: torch.Tensor):
        gamma_val = float(gamma.item())
        out_states, final_state = fused_cayley_hrr_scan(bound, rotor, gamma_val, initial_state=initial_state)
        ctx.save_for_backward(rotor, gamma, initial_state, out_states)
        ctx.orig_dtype = bound.dtype
        return out_states, final_state

    @staticmethod
    def backward(ctx, d_states: torch.Tensor, d_final_state: torch.Tensor | None):
        rotor, gamma, initial_state, out_states = ctx.saved_tensors
        bsz, seq_len, dim = out_states.shape
        gamma_val = float(gamma.item())

        ds_f32 = (
            torch.zeros_like(out_states, dtype=torch.float32)
            if d_states is None
            else d_states.contiguous().float()
        )
        df_f32 = (
            torch.zeros(bsz, dim, device=out_states.device, dtype=torch.float32)
            if d_final_state is None
            else d_final_state.contiguous().float()
        )
        rotor_f32 = rotor.contiguous().float()
        d_bound = torch.empty_like(ds_f32)
        d_init = torch.empty_like(df_f32)

        block_d = max(32, triton.next_power_of_2(dim))
        _fused_cayley_bwd_scan_kernel[(bsz,)](
            ds_f32,
            df_f32,
            rotor_f32,
            d_bound,
            d_init,
            gamma_val,
            seq_len,
            dim=dim,
            BLOCK_D=block_d,
            stride_b_b=ds_f32.stride(0),
            stride_b_l=ds_f32.stride(1),
            stride_b_d=ds_f32.stride(2),
            stride_r_row=rotor_f32.stride(0),
            stride_r_col=rotor_f32.stride(1),
            stride_i_b=df_f32.stride(0),
            stride_i_d=df_f32.stride(1),
        )

        # Previous states: [initial_state, out_states[:, :-1, :]]
        s_prev = torch.cat([initial_state.unsqueeze(1).float(), out_states[:, :-1, :].float()], dim=1)
        s_prev_flat = s_prev.reshape(-1, dim)
        d_bound_flat = d_bound.reshape(-1, dim)

        d_rotor = gamma_val * torch.matmul(s_prev_flat.T, d_bound_flat)
        d_gamma = torch.sum(torch.matmul(s_prev_flat, rotor_f32) * d_bound_flat).reshape_as(gamma)

        return (
            d_bound.to(ctx.orig_dtype),
            d_rotor.to(rotor.dtype),
            d_gamma.to(gamma.dtype),
            d_init.to(initial_state.dtype),
        )


def fused_cayley_hrr_scan_autograd(
    bound: torch.Tensor,
    rotor: torch.Tensor,
    gamma: torch.Tensor,
    initial_state: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor]:
    return FusedCayleyHRRScan.apply(bound, rotor, gamma, initial_state)
