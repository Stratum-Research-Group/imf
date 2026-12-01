# bytes counted vs bytes read by benchmark_iouring_fixed_buffers.py (readinto 65536-byte buffer per file)
import os,json
os.chdir("/downloads/imf/dist/parquet_lake")
s=[os.path.getsize(f) for f in os.listdir('.') if f.endswith('.parquet')];cap=65536
o=dict(files=len(s),total_bytes=sum(s),min=min(s),max=max(s),files_over_64KiB=sum(x>cap for x in s),bytes_read_per_pass=sum(min(x,cap) for x in s))
o["counted_over_read"]=round(o["total_bytes"]/o["bytes_read_per_pass"],2)
print(o);json.dump(o,open("/downloads/vol4/expansion/experiments/exp68_fixed_buffer_bench_bytes.result.json","w"),indent=1)
