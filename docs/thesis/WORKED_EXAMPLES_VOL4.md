# Volume IV Worked Examples (Memory in Silicon)

1. **EX 1.1 — Roofline Ridge Point:** Verifies the compute-to-bandwidth ridge point ($\approx 52.90\text{ FLOP/byte}$) for dense FP16 on GDDR7 (`448 GB/s`).
2. **EX 2.1 — NVMe-to-VRAM Zero-Copy Speedup:** Verifies the measured $2.23\times$ speedup (`2133.9 MB/s` vs. `957.0 MB/s`) from `io_uring` `QD=8` + `cudaHostRegister`.

Run with:
```bash
uv run python scripts/verify_vol4_worked_examples.py
```
