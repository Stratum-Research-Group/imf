"""
imf/cuda_clutch_op.py
=====================
Registers `build/libfused_symplectic_clutch.so` (Blackwell SM 12.0 warp-shuffle
Pade-(2,2) kernel) as a `torch.library.custom_op` with autograd support so it
can be called cleanly inside `IMFNextGenPolytopeLM` and `torch.compile`.
"""

import ctypes
from pathlib import Path
from typing import Optional

import torch

_SO_PATH = Path(__file__).resolve().parent.parent / "build" / "libfused_symplectic_clutch.so"
_LIB: Optional[ctypes.CDLL] = None


def _get_lib() -> Optional[ctypes.CDLL]:
    global _LIB
    if _LIB is None and _SO_PATH.exists():
        lib = ctypes.CDLL(str(_SO_PATH))
        lib.launch_fused_symplectic_clutch_f32.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_void_p,
        ]
        lib.launch_fused_symplectic_clutch_bf16.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_void_p,
        ]
        lib.launch_fused_symplectic_clutch_transposed_f32.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_void_p,
        ]
        _LIB = lib
    return _LIB


@torch.library.custom_op("imf::fused_symplectic_clutch", mutates_args=())
def fused_symplectic_clutch_op(z: torch.Tensor, a_mat: torch.Tensor) -> torch.Tensor:
    N, D = z.shape
    lib = _get_lib()
    if lib is not None and z.is_cuda and D <= 32:
        stream = torch.cuda.current_stream(z.device).cuda_stream
        if z.dtype == torch.bfloat16:
            z_c = z.contiguous()
            a_c = a_mat.contiguous().bfloat16()
            out = torch.empty_like(z_c)
            lib.launch_fused_symplectic_clutch_bf16(
                z_c.data_ptr(), a_c.data_ptr(), out.data_ptr(), N, D, stream
            )
            return out
        z_c = z.contiguous().float()
        a_c = a_mat.contiguous().float()
        out = torch.empty_like(z_c)
        lib.launch_fused_symplectic_clutch_f32(
            z_c.data_ptr(), a_c.data_ptr(), out.data_ptr(), N, D, stream
        )
        return out.to(z.dtype)
    az = z @ a_mat.T
    a2z = az @ a_mat.T
    a3z = a2z @ a_mat.T
    return z + 2.0 * (az + a2z + a3z)


@fused_symplectic_clutch_op.register_fake
def _fused_symplectic_clutch_fake(z: torch.Tensor, a_mat: torch.Tensor) -> torch.Tensor:
    return torch.empty_like(z)


def _setup_context(ctx, inputs, output):
    z, a_mat = inputs
    ctx.save_for_backward(z, a_mat)


def _backward(ctx, grad_out: torch.Tensor):
    z, a_mat = ctx.saved_tensors
    g = grad_out.contiguous().float()
    zf = z.contiguous().float()
    af = a_mat.contiguous().float()
    grad_z = fused_symplectic_clutch_op(g, -af).to(z.dtype)
    z1 = zf @ af.T
    z2 = z1 @ af.T
    g1 = g @ af
    g2 = g1 @ af
    grad_a = 2.0 * (
        (g.T @ zf)
        + (g.T @ z1 + g1.T @ zf)
        + (g.T @ z2 + g1.T @ z1 + g2.T @ zf)
    )
    return grad_z, grad_a.to(a_mat.dtype)


fused_symplectic_clutch_op.register_autograd(_backward, setup_context=_setup_context)


def fused_symplectic_clutch_transposed(
    z_blocks: torch.Tensor,
    a_mat: torch.Tensor,
    num_blocks: int,
    b_high: int,
    b_low: int,
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Fused SM 12.0 Pade-(2,2) step + global (num_blocks, b_dim) transpose write.
    z_blocks: (N_batch * num_blocks, b_high + b_low)
    Returns (hh_perm: (N_batch, num_blocks * b_high), hl_perm: (N_batch, num_blocks * b_low)).
    """
    N_rows, D = z_blocks.shape
    N_batch = N_rows // num_blocks
    lib = _get_lib()
    if (
        lib is not None
        and z_blocks.is_cuda
        and not (z_blocks.requires_grad or a_mat.requires_grad)
        and D <= 32
    ):
        z_c = z_blocks.contiguous().float()
        a_c = a_mat.contiguous().float()
        hh_out = torch.empty((N_batch, b_high * num_blocks), device=z_blocks.device, dtype=torch.float32)
        hl_out = torch.empty((N_batch, b_low * num_blocks), device=z_blocks.device, dtype=torch.float32)
        stream = torch.cuda.current_stream(z_blocks.device).cuda_stream
        lib.launch_fused_symplectic_clutch_transposed_f32(
            z_c.data_ptr(), a_c.data_ptr(), hh_out.data_ptr(), hl_out.data_ptr(),
            N_rows, num_blocks, b_high, b_low, stream
        )
        return hh_out.to(z_blocks.dtype), hl_out.to(z_blocks.dtype)

    out = fused_symplectic_clutch_op(z_blocks, a_mat).view(N_batch, num_blocks, D)
    hh_p = out[:, :, :b_high].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_high)
    hl_p = out[:, :, b_high:].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_low)
    return hh_p, hl_p
