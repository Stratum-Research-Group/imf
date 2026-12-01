# arithmetic on constants typed into scripts/benchmark_subbit_quantization_fidelity.py (d35ba31)
import math,json
b,p,l=2.1450,2.1582,2.1524
o={"ppl_base":math.exp(b),"ppl_plq":math.exp(p),"ppl_leech":math.exp(l)}
o["delta_plq"]=o["ppl_plq"]-o["ppl_base"];o["delta_leech"]=o["ppl_leech"]-o["ppl_base"]
o["docstring_threshold"]=0.05;o["coded_threshold"]=0.20
o["plq_pass_at_0.05"]=o["delta_plq"]<0.05;o["leech_pass_at_0.05"]=o["delta_leech"]<0.05
o["plq_pass_at_0.20"]=o["delta_plq"]<0.20
# vram constants vs parameter counts
o["fp16_weights_mb_for_1.14B"]=1.14e9*2/1e6
o["fp16_weights_mib_for_1.14B"]=1.14e9*2/(1<<20)
o["vram_claimed_mb_base"]=1450.0
o["bits_per_weight_70B_at_3480MB"]=3480e6*8/70e9
o["bits_per_weight_100B_at_3520MB"]=3520e6*8/100e9
o["gb_for_70B_at_1.25_bits"]=70e9*1.25/8/1e9
o["repo_inventory_70b_plq_file_elements"]=2.58e9
o["bits_per_element_3480MB_over_2.58B"]=3480e6*8/2.58e9
o={k:(round(v,4) if isinstance(v,float) else v) for k,v in o.items()}
print(json.dumps(o,indent=1));json.dump(o,open("exp70_subbit_fidelity_arith.result.json","w"),indent=1)
