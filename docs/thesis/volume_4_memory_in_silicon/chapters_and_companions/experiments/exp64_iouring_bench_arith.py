import json
MiB=1<<20
# committed result: reproducible_iouring_hardware_benchmark.json (repo d35ba31)
ck={1:25.49,4:115.95,16:1182.54,64:1482.88}   # latency_us
rep={1:39228.45,4:34498.67,16:13530.2,64:43159.37}
out={}
for s,l in ck.items():
    read_mib=min(s,16)
    out[f"ck_{s}MB"]=dict(reported_mb_s=rep[s],recomputed_from_size=round(s/(l/1e6),2),
        bytes_actually_read_mib=read_mib,corrected_mib_s=round(read_mib/(l/1e6),1),
        overstatement=round(s/read_mib,2))
paper={1:(98.79,10122.61),4:(192.10,20822.62),16:(2846.24,5621.46),64:(2254.13,28392.35)}
for s,(l,b) in paper.items():
    out[f"paper597_{s}MB"]=dict(latency_us=l,reported=b,size_over_latency=round(s/(l/1e6),2),
        committed_latency_us=ck[s],ratio_paper_to_committed=round(l/ck[s],2))
gs={16:(228.58,273.42),64:(408.3,612.29),256:(1492.89,669.84),1024:(3392.39,1179.11)}
for n,(l,b) in gs.items():
    tb=n*4096
    out[f"gs_{n}"]=dict(recomputed_mib_s=round(tb/MiB/(l/1e6),2),reported=b,gb_s_decimal=round(tb/(l/1e6)/1e9,3))
out["pcie4_x4_ceiling_gb_s"]=round(16e9*4*128/130/8/1e9,3)
out["paper594_claim_gb_s"]=10.6
out["paper594_over_ceiling"]=round(10.6/out["pcie4_x4_ceiling_gb_s"],2)
out["paper594_over_committed_max"]=round(10.6/out["gs_1024"]["gb_s_decimal"],2)
dr=[2.135,0.903,0,1.719,2.33,1.816]
out["direct_read_max_gb_s"]=max(dr)
out["direct_read_bytes_check"]=round(4294967296/2.0117/1e9,3)
print(json.dumps(out,indent=1));json.dump(out,open("exp64_iouring_bench_arith.result.json","w"),indent=1)
