#!/usr/bin/env python3
"""Vol IV - run record IVX-24: byte accounting for three benchmarks under benchmarks/ (IMF d35ba310):
benchmark_iouring_double_buffering_ring.py, benchmark_iouring_bidirectional_splice.py, benchmark_iouring_mmap_splice_ring.py.
Each adds os.path.getsize(file) (x2 in the duplex one) to total_bytes but moves at most 16384 bytes per file (f.read(16384) or mm[:16384]).
This script sums both quantities over the files of dist/parquet_lake in the checkout and counts io_uring / splice calls in the three scripts' code.
Static + file-size arithmetic only; the benchmarks themselves were not run."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = sorted(glob.glob(os.path.join(root, "dist/parquet_lake/*.parquet")))
sizes = [os.path.getsize(f) for f in files]
moved = sum(min(s, 16384) for s in sizes)
r = {"parquet_files": len(files), "sum_getsize_bytes": sum(sizes), "sum_bytes_moved_per_pass": moved,
     "counted_over_moved_single": round(sum(sizes) / moved, 2), "counted_over_moved_duplex_script_if_one_direction_moved": round(2 * sum(sizes) / moved, 2),
     "files_larger_than_16384": sum(s > 16384 for s in sizes)}
for n in ("benchmark_iouring_double_buffering_ring.py", "benchmark_iouring_bidirectional_splice.py", "benchmark_iouring_mmap_splice_ring.py"):
    t = open(os.path.join(root, "benchmarks", n)).read()
    code = re.sub(r'""".*?"""', "", t, flags=re.S); code = re.sub(r"print\(.*\)", "", code); code = re.sub(r"#.*", "", code)
    r[n] = {"io_uring_in_code": len(re.findall(r"io_uring|liburing", code)), "splice_in_code": len(re.findall(r"splice", code)),
            "uses_os_pipe_write_read": all(k in code for k in ("os.pipe", "os.write", "os.read"))}
print(json.dumps(r, indent=1)); json.dump(r, open("exp24_pipe_benchmark_accounting.result.json", "w"), indent=1)
