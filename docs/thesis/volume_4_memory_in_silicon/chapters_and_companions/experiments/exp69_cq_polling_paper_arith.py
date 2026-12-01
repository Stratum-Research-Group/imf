# paper 434 table typed from the paper (d35ba31); repo manual figure 13,586 IOPS QD1 O_DIRECT
import json
rows=[(4096,8.8,3.4,61.4),(16384,11.4,4.9,57.0),(65536,18.2,8.1,55.5)]
o={}
for sz,a,b,r in rows:
    o[f"{sz//1024}KB"]=dict(red=round((a-b)/a*100,2),paper=r,gb_s_polled=round(sz/(b*1e-6)/1e9,2),gb_s_irq=round(sz/(a*1e-6)/1e9,2),polled_over_pcie4x4=round(sz/(b*1e-6)/1e9/7.877,2))
o["manual_qd1_odirect_us"]=round(1e6/13586,1)
o["paper_4KB_polled_vs_manual_qd1"]=round(o["manual_qd1_odirect_us"]/3.4,1)
print(json.dumps(o));json.dump(o,open("exp69_cq_polling_paper_arith.result.json","w"),indent=1)
