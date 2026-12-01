#!/usr/bin/env python3
"""Vol IV - run record IVX-10. CPU-only arithmetic over the committed result file
docs/benchmarks/reproducible_iouring_hardware_benchmark.json at IMF @ d35ba310, using the formulas visible in
scripts/benchmark_iouring_hardware.py: gather/scatter bandwidth = (total_bytes/2**20)/time ; rollback bandwidth = size_mb/time,
where the rollback read length is min(size_bytes, 16 MiB) (script line 97). Recomputes each row from its latency_us and
reports the bytes the script actually requested per iteration. Nothing is measured; the file's numbers are taken as given."""
import json, sys
p = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/docs/benchmarks/reproducible_iouring_hardware_benchmark.json"
d = json.load(open(p))
rows = []
for k, v in d["gather_scatter_engine"].items():
    t = v["latency_us"] / 1e6
    rows.append({"row": "gather_scatter/" + k, "reported_MiB_s": v["bandwidth_mb_per_sec"],
                 "recomputed_MiB_s_from_total_bytes": round((v["total_bytes"] / 2**20) / t, 2),
                 "bytes_requested_per_iter": v["total_bytes"]})
for k, v in d["checkpoint_rollback_engine"].items():
    t = v["latency_us"] / 1e6
    req = min(v["size_mb"] * 2**20, 16 * 2**20)
    rows.append({"row": "checkpoint_rollback/" + k, "reported_MiB_s": v["bandwidth_mb_per_sec"],
                 "recomputed_MiB_s_from_size_mb": round(v["size_mb"] / t, 2),
                 "bytes_requested_per_iter": req,
                 "MiB_s_if_requested_bytes_were_transferred": round((req / 2**20) / t, 2),
                 "reported_over_requested_ratio": round(v["bandwidth_mb_per_sec"] / ((req / 2**20) / t), 3)})
print(json.dumps({"source": p, "rows": rows}, indent=1))
