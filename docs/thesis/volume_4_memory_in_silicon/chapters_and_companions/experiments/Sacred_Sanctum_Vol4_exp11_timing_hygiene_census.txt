#!/usr/bin/env python3
"""Vol IV - run record IVX-11: timing-hygiene token census over Python files under scripts/ and benchmarks/ (static text search).
A file 'times' if it contains time.perf_counter or time.time or timeit; 'touches CUDA' if it contains 'cuda' (case-insens.)
or '.so' loads via ctypes.CDLL; 'syncs' if it contains cuda.synchronize / torch.cuda.Event / cudaDeviceSynchronize / cudaEvent.
'warms up' if it contains 'warm'. Limits: a file may synchronize in an imported helper; presence is not correct use."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = [f for sub in ("scripts", "benchmarks") for f in glob.glob(os.path.join(root, sub, "**", "*.py"), recursive=True)]
rows = {"files": len(files), "time": 0, "time_and_cuda": 0, "time_cuda_no_sync": 0, "time_cuda_no_warmup": 0,
        "time_cuda_no_sync_no_warmup": 0, "ctypes_cdll_files": 0, "writes_json": 0}
bad = []
for f in files:
    t = open(f, errors="replace").read()
    tm = re.search(r"perf_counter|time\.time\(|timeit", t) is not None
    cu = re.search(r"cuda|CDLL", t, re.I) is not None
    sy = re.search(r"synchronize|cuda\.Event|cudaEvent|torch\.cuda\.Event", t) is not None
    wu = re.search(r"warm", t, re.I) is not None
    rows["time"] += tm
    rows["ctypes_cdll_files"] += ("CDLL" in t)
    rows["writes_json"] += ("json.dump" in t)
    if tm and cu:
        rows["time_and_cuda"] += 1
        rows["time_cuda_no_sync"] += (not sy)
        rows["time_cuda_no_warmup"] += (not wu)
        if not sy and not wu: rows["time_cuda_no_sync_no_warmup"] += 1
        if not sy: bad.append(os.path.relpath(f, root))
rows["files_time_cuda_no_sync"] = sorted(bad)[:40]
print(json.dumps(rows, indent=1))
