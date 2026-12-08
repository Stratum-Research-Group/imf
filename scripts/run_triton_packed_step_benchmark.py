#!/usr/bin/env python3
"""
scripts/run_triton_packed_step_benchmark.py

Benchmarks fused SRAM Triton `INT4x2` & `FP8` recurrent `step()` (`use_triton=True`) vs.
PyTorch unpack-compute-repack (`use_triton=False`) and FP32 state across multi-batch serving
sizes `B = 32, 64, 128, 256` at both `H=16, d_head=32` (`512d`) and `H=4, d_head=128` (`512d` high-rank).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from multihead_savg import MultiHeadSAVGLayer


def bench_config(num_heads: int, d_head: int, batch_sizes=(32, 64, 128, 256)) -> dict:
    d_model = num_heads * d_head
    layer = MultiHeadSAVGLayer(
        d_model=d_model, num_heads=num_heads, per_token_gamma=True, erase=True, qk_norm=True
    ).cuda().eval()

    out_cfg = {}
    for B in batch_sizes:
        x_t = torch.randn(B, d_model, device="cuda", dtype=torch.bfloat16)
        b_res = {}
        for label, mode, use_tri in [
            ("fp32_eager", "none", False),
            ("fp8_pytorch_unpack", "fp8", False),
            ("fp8_triton_sram", "fp8", True),
            ("int4x2_pytorch_unpack", "int4", False),
            ("int4x2_triton_sram", "int4", True),
        ]:
            torch.cuda.empty_cache()
            st = layer.init_state(B, torch.device("cuda"), state_quant=mode)
            state_mib = (
                st.nbytes() / (1024.0 * 1024.0)
                if hasattr(st, "nbytes")
                else sum(t.element_size() * t.nelement() for t in st) / (1024.0 * 1024.0)
            )
            with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
                for _ in range(5):
                    _, st = layer.step(x_t, st, use_triton=use_tri, state_quant=mode)
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                base_mem = torch.cuda.memory_allocated()
                iters = 30
                t0 = time.perf_counter()
                for _ in range(iters):
                    _, st = layer.step(x_t, st, use_triton=use_tri, state_quant=mode)
                torch.cuda.synchronize()
                ms = (time.perf_counter() - t0) * 1000.0 / iters
                peak_delta_mib = (torch.cuda.max_memory_allocated() - base_mem) / (1024.0 * 1024.0)
            b_res[label] = {
                "ms_per_step": round(ms, 3),
                "tokens_per_sec": round((B * 1000.0) / ms, 1),
                "persistent_state_mib": round(state_mib, 3),
                "step_temp_hbm_spike_mib": round(peak_delta_mib, 3),
            }
            del st

        b_res["int4x2_speedup_vs_pytorch_unpack_x"] = round(
            b_res["int4x2_pytorch_unpack"]["ms_per_step"] / b_res["int4x2_triton_sram"]["ms_per_step"], 2
        )
        b_res["fp8_speedup_vs_pytorch_unpack_x"] = round(
            b_res["fp8_pytorch_unpack"]["ms_per_step"] / b_res["fp8_triton_sram"]["ms_per_step"], 2
        )
        b_res["int4x2_hbm_spike_reduction_x"] = round(
            b_res["int4x2_pytorch_unpack"]["step_temp_hbm_spike_mib"]
            / max(0.01, b_res["int4x2_triton_sram"]["step_temp_hbm_spike_mib"]),
            2,
        )
        print(
            f"[H={num_heads:2d}, D={d_head:3d}, B={B:3d}] "
            f"INT4x2: unpack={b_res['int4x2_pytorch_unpack']['ms_per_step']:.3f}ms "
            f"(+{b_res['int4x2_pytorch_unpack']['step_temp_hbm_spike_mib']:.1f}MiB) -> "
            f"Triton={b_res['int4x2_triton_sram']['ms_per_step']:.3f}ms "
            f"(+{b_res['int4x2_triton_sram']['step_temp_hbm_spike_mib']:.1f}MiB) "
            f"[{b_res['int4x2_speedup_vs_pytorch_unpack_x']:.2f}x speed, {b_res['int4x2_hbm_spike_reduction_x']:.1f}x lower HBM spike] | "
            f"FP8: unpack={b_res['fp8_pytorch_unpack']['ms_per_step']:.3f}ms -> "
            f"Triton={b_res['fp8_triton_sram']['ms_per_step']:.3f}ms "
            f"[{b_res['fp8_speedup_vs_pytorch_unpack_x']:.2f}x]",
            flush=True,
        )
        out_cfg[f"B_{B}"] = b_res
    return out_cfg


def main() -> None:
    report = {
        "512d_H16_D32": bench_config(16, 32),
        "512d_H4_D128": bench_config(4, 128),
    }
    out_p = Path("benchmark_results/triton_packed_step_serving_benchmark.json")
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[+] Wrote {out_p}", flush=True)


if __name__ == "__main__":
    main()
