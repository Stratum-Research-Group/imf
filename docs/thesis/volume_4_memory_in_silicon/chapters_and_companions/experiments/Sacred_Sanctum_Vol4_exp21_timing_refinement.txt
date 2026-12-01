#!/usr/bin/env python3
"""Vol IV - run record IVX-21: refinement of IVX-11's 54 files that time, mention CUDA, and have no sync token.
Splits them by whether the file shows a GPU-executing token (.cuda( / device='cuda' / torch.cuda.* call other than is_available / CDLL / launch_)
or only mentions cuda in text. Static text search; presence is not correct use."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = [f for sub in ("scripts", "benchmarks") for f in glob.glob(os.path.join(root, sub, "**", "*.py"), recursive=True)]
EXEC = r"\.cuda\(|device\s*=\s*[\"']cuda|\.to\([\"']cuda|CDLL|torch\.cuda\.(?!is_available|get_device|device_count|manual_seed)|\blaunch_\w+\("
rows = {"no_sync_files": 0, "gpu_exec_token": 0, "mention_only": 0}; ex = []; mo = []
for f in files:
    t = open(f, errors="replace").read()
    tm = re.search(r"perf_counter|time\.time\(|timeit", t); cu = re.search(r"cuda|CDLL", t, re.I)
    sy = re.search(r"synchronize|cuda\.Event|cudaEvent|torch\.cuda\.Event", t)
    if tm and cu and not sy:
        rows["no_sync_files"] += 1
        if re.search(EXEC, t): rows["gpu_exec_token"] += 1; ex.append(os.path.relpath(f, root))
        else: rows["mention_only"] += 1; mo.append(os.path.relpath(f, root))
rows["gpu_exec_files"] = sorted(ex); rows["mention_only_files"] = sorted(mo)
allpy = glob.glob(os.path.join(root, "**", "*.py"), recursive=True)
def where(pat):
    out = []
    for f in allpy:
        for i, l in enumerate(open(f, errors="replace"), 1):
            if pat in l: out.append(f"{os.path.relpath(f, root)}:{i}")
    return sorted(out)
rows["py_files_searched"] = len(allpy)
rows["mean_target_entropy_occurrences"] = where("mean_target_entropy")
rows["literal_1.82e-6_occurrences"] = where("1.82e-6")
rows["context_retention_100_literal"] = where("Context Retention:      100.0%")
print(json.dumps(rows, indent=1)); json.dump(rows, open("exp21_timing_refinement.result.json", "w"), indent=1)
