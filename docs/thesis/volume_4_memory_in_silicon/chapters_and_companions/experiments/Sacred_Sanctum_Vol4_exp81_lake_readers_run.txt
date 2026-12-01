# Vol IV exp81: run the 13 lake-reading benchmark_iouring_* scripts of IMF d35ba31 from a scratch cwd whose dist is a
# symlink to the repository's dist (read only), then check two scripts with an instrumented copy.
#   mkdir -p /tmp/e82/out && cd /tmp/e82 && ln -sfn /downloads/imf/dist dist
#   for b in bidirectional_splice direct_splice_ring direct_splice_v2 double_buffering_ring fixed_buffers mmap_splice_ring \
#            multishot_read parquet_zero_copy registered_files registered_splice splice_pipe sqpoll_ring vectored_reader; do
#       timeout 40 python3 /downloads/imf/benchmarks/benchmark_iouring_$b.py > out/$b.txt 2>&1; done
# Instrumented copies (parquet_zero_copy, registered_files): after the throughput line, print
#   total_bytes, iters, elapsed, total_bytes/elapsed in MB/s.
# Lake size check:
import os,glob
fs=glob.glob('/downloads/imf/dist/parquet_lake/*');sz=[os.path.getsize(f) for f in fs]
print(len(fs),sum(sz),min(sz),max(sz))
