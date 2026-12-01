# arithmetic on paper 427's table (figures typed from the paper, d35ba31)
import json
MiB=1<<20
rows=[(64*1024,14.2,8.6,39.4,6.92),(256*1024,38.1,26.4,30.7,7.18),(MiB,148.5,112.2,24.4,7.24)]
o={}
for sz,u,f,red,bw in rows:
    o[f"{sz//1024}KiB"]=dict(red_recomputed=round((u-f)/u*100,2),red_paper=red,gb_s_from_fixed_latency=round(sz/(f*1e-6)/1e9,2),gb_s_from_unreg_latency=round(sz/(u*1e-6)/1e9,2),paper_bw=bw,fixed_over_pcie4x4=round(sz/(f*1e-6)/1e9/7.877,2))
print(json.dumps(o));json.dump(o,open("exp67_fixed_buffer_paper_arith.result.json","w"),indent=1)
