#!/usr/bin/env python3
"""Run benchmark scripts, emit benchmarks/results.json with measured/extrapolated flags."""
import json, subprocess, sys, time
B = [("stokes_kernel","benchmarks/benchmark_warp_wild_stokes_sm120.py","measured"),
     ("ramified_hecke","benchmarks/benchmark_warp_ramified_hecke_sm120.py","measured"),
     ("ntt_tile_1106e18","benchmarks/benchmark_ntt_1106_sextillion_sm120.py","sample measured; total EXTRAPOLATED")]
out = {}
for n, p, kind in B:
    t = time.time(); r = subprocess.run([sys.executable, p], capture_output=True, text=True)
    out[n] = dict(kind=kind, rc=r.returncode, wall_s=round(time.time()-t, 2), stdout=r.stdout.strip()[-600:])
json.dump(out, open("benchmarks/results.json", "w"), indent=2); print(json.dumps({k: v["rc"] for k, v in out.items()}))
