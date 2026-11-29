#!/usr/bin/env python3
"""Throughput sample of a modular mul-add on one 240MB tile; the 2^70-2^66 total is an EXTRAPOLATION, not executed."""
import time, torch
total = 2**70 - 2**66; tile = 62_914_560; n = total // tile
dev = "cuda" if torch.cuda.is_available() else "cpu"
a = torch.randint(0, 10**6, (tile,), dtype=torch.int32, device=dev); w = torch.randint(1, 10**6, (tile,), dtype=torch.int32, device=dev)
for _ in range(5): a = (a * w + 1) % 998244353
if dev == "cuda": torch.cuda.synchronize()
t = time.perf_counter()
for _ in range(100): a = (a * w + 17) % 998244353
if dev == "cuda": torch.cuda.synchronize()
e = time.perf_counter() - t; tps = 100 / e
print(f"points={total:,} tiles={n:,} tiles/s={tps:.1f} projected_days(extrapolated)={n/tps/86400:,.0f}")
