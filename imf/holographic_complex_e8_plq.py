"""
Direction 4: Phase-Preserving Complex E8 Sub-Bit Quantization (Complex-PLQ).

Generates the 240 minimal roots of the Gosset E8 lattice in R^8 and compares:
  1. Naive real E8 quantization (quantizing Re and Im independently).
  2. Phase-preserving polar E8 quantization: quantizes 8D magnitudes onto E8
     roots while quantizing complex phases onto a uniform B_theta-bit PSK grid,
     preserving constructive/destructive interference for HRR & Cayley operators.
"""

import itertools
import math
import torch
import torch.nn as nn


def generate_e8_minimal_roots() -> torch.Tensor:
    """
    Constructs all 240 minimal norm^2=2 roots of Lambda(E8) in R^8:
      - 112 integer roots: (+-1, +-1, 0^6)
      - 128 half-integer spinor roots: (+-1/2)^8 with even number of minus signs
    Returns:
        Tensor of shape [240, 8], dtype float32, each row normalized to unit norm.
    """
    roots = []
    # 112 integer roots
    for i, j in itertools.combinations(range(8), 2):
        for s1 in (-1.0, 1.0):
            for s2 in (-1.0, 1.0):
                v = [0.0] * 8
                v[i] = s1
                v[j] = s2
                roots.append(v)

    # 128 spinor roots
    for bits in itertools.product((-0.5, 0.5), repeat=8):
        if sum(1 for b in bits if b < 0) % 2 == 0:
            roots.append(list(bits))

    t = torch.tensor(roots, dtype=torch.float32)  # [240, 8], norm = sqrt(2)
    return t / math.sqrt(2.0)


class ComplexE8Quantizer(nn.Module):
    """
    Sub-bit E8 lattice quantizer for complex-valued holographic tensors.
    """

    def __init__(self, phase_bits: int = 3):
        super().__init__()
        self.phase_bits = phase_bits
        self.phase_levels = 1 << phase_bits
        self.register_buffer("e8_roots", generate_e8_minimal_roots())  # [240, 8]

    def quantize_real_e8(self, x: torch.Tensor) -> torch.Tensor:
        """
        Quantizes real tensor [..., 8] onto scaled E8 minimal roots.
        """
        orig_shape = x.shape
        flat = x.reshape(-1, 8)
        norms = flat.norm(dim=-1, keepdim=True).clamp_min(1e-8)
        unit = flat / norms
        idx = torch.matmul(unit, self.e8_roots.T).argmax(dim=-1)
        chosen = self.e8_roots[idx]
        # Optimal per-8D-block scalar scale <x, r> (since ||r|| = 1)
        scale = torch.sum(flat * chosen, dim=-1, keepdim=True)
        return (chosen * scale).reshape(orig_shape)

    def quantize_naive_complex(self, z: torch.Tensor) -> torch.Tensor:
        """Quantizes Re(z) and Im(z) independently onto E8 roots."""
        q_re = self.quantize_real_e8(z.real)
        q_im = self.quantize_real_e8(z.imag)
        return torch.complex(q_re, q_im)

    def quantize_phase_preserving(self, z: torch.Tensor) -> torch.Tensor:
        """
        Quantizes |z| onto E8 roots and arg(z) onto a uniform 2^phase_bits PSK grid.
        """
        mag = z.abs()
        phase = torch.angle(z)  # (-pi, pi]

        q_mag = self.quantize_real_e8(mag).abs()
        step = (2.0 * math.pi) / self.phase_levels
        q_phase = torch.round(phase / step) * step
        return q_mag * torch.exp(1j * q_phase)


def compress_state_dict_int8(state_dict: dict[str, torch.Tensor]) -> dict[str, object]:
    """
    Compresses >=2D weight tensors in a checkpoint state_dict to symmetric int8 + fp16
    per-row scales (~2x smaller than bf16, ~4x smaller than fp32) for disk-safe saving.
    """
    compressed: dict[str, object] = {}
    for k, v in state_dict.items():
        if torch.is_tensor(v) and v.ndim >= 2 and v.numel() >= 4096 and v.is_floating_point():
            v_f = v.detach().float()
            scale = v_f.abs().amax(dim=-1, keepdim=True).clamp_min(1e-8) / 127.0
            q = torch.round(v_f / scale).clamp(-127, 127).to(torch.int8)
            compressed[k] = {"__qint8__": True, "q": q.cpu(), "s": scale.half().cpu(), "dtype": str(v.dtype)}
        else:
            compressed[k] = v.detach().cpu() if torch.is_tensor(v) else v
    return compressed


def decompress_state_dict_int8(compressed: dict[str, object]) -> dict[str, torch.Tensor]:
    """Restores a state_dict compressed with compress_state_dict_int8."""
    restored: dict[str, torch.Tensor] = {}
    for k, v in compressed.items():
        if isinstance(v, dict) and v.get("__qint8__"):
            dtype_str = v.get("dtype", "torch.bfloat16")
            target_dtype = getattr(torch, dtype_str.split(".")[-1], torch.bfloat16)
            restored[k] = (v["q"].float() * v["s"].float()).to(target_dtype)
        else:
            restored[k] = v
    return restored
