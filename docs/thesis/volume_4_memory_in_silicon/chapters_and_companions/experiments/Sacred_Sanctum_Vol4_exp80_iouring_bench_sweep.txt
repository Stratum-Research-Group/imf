# Vol IV exp80: run every benchmarks/benchmark_iouring_*.py of IMF d35ba31 from a scratch directory
# (cwd outside the repository, 15 s timeout each, 3 in parallel) and summarise exit codes and printed text.
# Shell used (hand-run, kept here for the record):
#   mkdir -p /tmp/e81/out && cd /tmp/e81
#   ls /downloads/imf/benchmarks/benchmark_iouring_*.py | xargs -P3 -I{} sh -c 'b=$(basename {} .py); timeout 15 python3 {} > out/$b.txt 2>&1; echo $? > out/$b.rc'
# Static token census (regex over file text), run in the repository's benchmarks directory:
import glob,re,collections
fs=sorted(glob.glob('benchmark_iouring_*'));c=collections.Counter()
for f in fs:
    s=open(f,errors='ignore').read()
    for k,p in dict(ring=r'liburing|io_uring_setup|IORING|syscall\(|ctypes|io_uring_enter',readloop=r'\.read\(|readinto|os\.pread|np\.fromfile|torch\.load',loop_py=r'for\s+\w+\s+in\s+range').items():
        if re.search(p,s):c[k]+=1
print(len(fs),dict(c),"disclaimer files:",sum('DOES NOT CALL io_uring' in open(f,errors='ignore').read() for f in fs))
