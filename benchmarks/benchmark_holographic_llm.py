"""
Reproducible Benchmark Suite for the Holographic LLM Prototype (Phases 1-3).
Measures:
  1. Phase 1 HRR "cut-in-half" superposition recall across erasure levels.
  2. Phase 1 HolographicSequenceBlock vs. IMFCayleySequenceLayer latency & VRAM.
  3. Phase 2 HolographicMERABulk latency & subregion boundary-masking retention.
  4. Phase 3 HolographicGolayECC (G_24) erasure recovery rate & latency.

Saves structured JSON output to benchmark_results/holographic_llm_benchmark.json.
"""

import json
import os
import platform
import time

import torch
import torch.nn.functional as F

from imf.cayley_sequence_layer import IMFCayleySequenceLayer
from imf.holographic_hrr_layer import HolographicSequenceBlock, hrr_bind, hrr_unbind
from imf.holographic_leech_ecc import HolographicGolayECC
from imf.holographic_mera_bulk import HolographicMERABulk


def _sync(device: str) -> None:
    if device == "cuda":
        torch.cuda.synchronize()


def _bench_module(fn, device: str, warmup: int = 3, iters: int = 10) -> tuple[float, float]:
    """Returns (mean_latency_ms, peak_vram_mb)."""
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    for _ in range(warmup):
        _ = fn()
    _sync(device)

    times = []
    for _ in range(iters):
        t0 = time.perf_counter()
        _ = fn()
        _sync(device)
        times.append((time.perf_counter() - t0) * 1000.0)

    peak_mb = (
        torch.cuda.max_memory_allocated() / (1024.0 * 1024.0)
        if device == "cuda"
        else 0.0
    )
    return sum(times) / len(times), peak_mb


def bench_hrr_cut_in_half(device: str) -> list[dict]:
    torch.manual_seed(42)
    dim = 1024
    results = []
    for num_items in (4, 8, 16):
        keys = torch.randn(num_items, dim, device=device)
        vals = torch.randn(num_items, dim, device=device)
        state = hrr_bind(keys, vals, unitary_keys=True).sum(dim=0)

        row = {"num_items": num_items, "dim": dim, "cosine_by_keep_frac": {}}
        for keep_frac in (1.0, 0.75, 0.50, 0.25):
            keep_n = int(dim * keep_frac)
            masked = state.clone()
            if keep_n < dim:
                masked[keep_n:] = 0.0
            recalled = hrr_unbind(keys, masked.unsqueeze(0).expand_as(keys), unitary_keys=True)
            cos = F.cosine_similarity(recalled, vals, dim=-1).mean().item()
            row["cosine_by_keep_frac"][str(keep_frac)] = round(cos, 4)
        results.append(row)
    return results


def bench_sequence_layers(device: str) -> list[dict]:
    torch.manual_seed(0)
    bsz, dim = 4, 256
    hrr_block = HolographicSequenceBlock(dim=dim).to(device).eval()
    cayley_block = IMFCayleySequenceLayer(dim=dim).to(device).eval()
    mera_block = HolographicMERABulk(dim=dim, num_scales=3).to(device).eval()

    results = []
    with torch.no_grad():
        for seq_len in (128, 512, 1024):
            x = torch.randn(bsz, seq_len, dim, device=device)
            cayley_ms, cayley_mb = _bench_module(lambda: cayley_block(x), device)
            hrr_ms, hrr_mb = _bench_module(lambda: hrr_block(x), device)
            mera_ms, mera_mb = _bench_module(lambda: mera_block(x), device)

            # Subregion masking retention ratio on MERA bulk
            x_masked = x.clone()
            x_masked[:, : seq_len // 4, :] = 0.0
            out_masked, scales_masked = mera_block(x_masked, return_scales=True)
            _, scales_clean = mera_block(x, return_scales=True)
            bulk_retention = (
                scales_masked[-1][:, 0, :].norm() / scales_clean[-1][:, 0, :].norm().clamp_min(1e-8)
            ).item()

            results.append(
                {
                    "seq_len": seq_len,
                    "batch_size": bsz,
                    "dim": dim,
                    "imf_cayley_ms": round(cayley_ms, 3),
                    "imf_cayley_vram_mb": round(cayley_mb, 2),
                    "holographic_hrr_ms": round(hrr_ms, 3),
                    "holographic_hrr_vram_mb": round(hrr_mb, 2),
                    "holographic_mera_ms": round(mera_ms, 3),
                    "holographic_mera_vram_mb": round(mera_mb, 2),
                    "mera_25pct_masked_bulk_retention": round(bulk_retention, 4),
                }
            )
    return results


def bench_golay_ecc(device: str) -> dict:
    torch.manual_seed(17)
    bsz, dim = 64, 384  # 16 G_24 blocks per sample
    ecc = HolographicGolayECC(dim=dim).to(device).eval()
    x = torch.randn(bsz, dim, device=device)

    with torch.no_grad():
        clean_blocks = ecc.encode_blocks(x)  # [64, 16, 24]
        ecc_ms, ecc_vram_mb = _bench_module(lambda: ecc(x, hard=True), device)

        erasure_curve = []
        for erased_coords in (0, 3, 6, 8, 10):
            corrupted = clean_blocks.clone()
            if erased_coords > 0:
                corrupted[..., :erased_coords] = 0.0
            recovered = ecc.denoise_blocks(corrupted, hard=True)

            exact_match = torch.all(
                torch.isclose(recovered, clean_blocks, atol=1e-5), dim=-1
            ).float().mean().item()
            cos_before = F.cosine_similarity(corrupted, clean_blocks, dim=-1).mean().item()
            cos_after = F.cosine_similarity(recovered, clean_blocks, dim=-1).mean().item()
            erasure_curve.append(
                {
                    "erased_coords_of_24": erased_coords,
                    "erasure_pct": round(100.0 * erased_coords / 24.0, 1),
                    "exact_block_recovery_rate": round(exact_match, 4),
                    "cosine_before": round(cos_before, 4),
                    "cosine_after": round(cos_after, 4),
                }
            )

    return {
        "dim": dim,
        "num_blocks": dim // 24,
        "batch_size": bsz,
        "forward_ms": round(ecc_ms, 3),
        "vram_mb": round(ecc_vram_mb, 2),
        "erasure_curve": erasure_curve,
    }


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    env = {
        "device": device,
        "gpu_name": torch.cuda.get_device_name(0) if device == "cuda" else "cpu",
        "torch_version": torch.__version__,
        "python_version": platform.python_version(),
        "os": platform.platform(),
    }

    report = {
        "environment": env,
        "phase1_hrr_cut_in_half": bench_hrr_cut_in_half(device),
        "phase1_2_sequence_layers": bench_sequence_layers(device),
        "phase3_golay_ecc": bench_golay_ecc(device),
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_llm_benchmark.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))
    print(f"\n[✓] Saved benchmark report to {out_path}")


if __name__ == "__main__":
    main()
