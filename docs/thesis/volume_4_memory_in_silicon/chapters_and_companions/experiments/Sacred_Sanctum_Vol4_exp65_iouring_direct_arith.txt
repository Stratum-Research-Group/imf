import json,math
r=json.load(open("/downloads/imf/benchmark_results/iouring_direct_read.json"))["results"]
out={"rows":[{k:x[k] for k in("req_direct","req_fixed","req_sqpoll","qd","rc","direct_active","fixed_active","sqpoll_active","GB_per_s","seconds","verified","corrupt")} for x in r]}
out["bytes_per_row"]=4096*(1<<20)
out["recomputed_gb_s"]=[round(x["bytes"]/x["seconds"]/1e9,3) if x["seconds"] else 0 for x in r]
out["sampled_bytes_per_block"]=math.ceil((1<<20)/509)
out["sampled_fraction"]=round(out["sampled_bytes_per_block"]/(1<<20),5)
mx=max(x["GB_per_s"] for x in r)
out["max_gb_s"]=mx
out["paper594_10_6_over_max"]=round(10.6/mx,2)
out["paper594_5_1_readv_claim_over_max"]=round(5.1/mx,2)
out["fixed_requested_not_active_rows"]=[i for i,x in enumerate(r) if x["req_fixed"] and x["rc"]==0 and not x["fixed_active"]]
out["fixed_buffer_bytes_qd32_mib"]=32
out["failed_rows"]=[i for i,x in enumerate(r) if x["rc"]!=0]
print(json.dumps(out,indent=1));json.dump(out,open("exp65_iouring_direct_arith.result.json","w"),indent=1)
