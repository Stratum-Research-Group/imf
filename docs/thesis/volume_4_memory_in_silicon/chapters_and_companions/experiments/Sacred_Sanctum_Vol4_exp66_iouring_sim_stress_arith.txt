import json
d=json.load(open("/downloads/imf/benchmark_results/iouring_dma_benchmark.json"))
s=json.load(open("/downloads/imf/docs/benchmarks/iouring_stress_test_report.json"))
MiB=1<<20
o={}
o["posix_ms"]=d["posix"]["latency_ms"];o["ring_arm_ms"]=d["iouring"]["latency_ms"]
o["speedup_recomputed"]=round(d["posix"]["latency_ms"]/d["iouring"]["latency_ms"],4)
o["posix_mib_s_recomputed"]=round(32/(d["posix"]["latency_ms"]/1e3),1)
o["posix_calls"]=32*MiB//(64*1024); o["ring_arm_calls"]=32*MiB//(64*1024*64)
o["posix_us_per_call"]=round(d["posix"]["latency_ms"]*1e3/o["posix_calls"],2)
o["ring_arm_us_per_call"]=round(d["iouring"]["latency_ms"]*1e3/o["ring_arm_calls"],1)
o["ring_arm_bytes_per_call_mib"]=4
for k in("p50_us","p95_us","p99_us","max_us"):
    o["stress_"+k+"_gb_s_if_64KiB"]=round(65536/(s[k]*1e-6)/1e9,2)
o["pcie4_x4_ceiling_gb_s"]=7.877
o["stress_p50_over_ceiling"]=round(o["stress_p50_us_gb_s_if_64KiB"]/7.877,2) if False else round(65536/(s["p50_us"]*1e-6)/1e9/7.877,2)
o["stress_max_over_p50"]=round(s["max_us"]/s["p50_us"],2)
o["stress_distinct_file_bytes"]=65536
print(json.dumps(o,indent=1));json.dump(o,open("exp66_iouring_sim_stress_arith.result.json","w"),indent=1)
