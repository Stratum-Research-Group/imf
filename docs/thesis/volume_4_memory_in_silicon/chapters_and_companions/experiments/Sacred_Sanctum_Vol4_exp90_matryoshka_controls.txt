# Vol IV exp90: controls for scripts/bench_matryoshka_4bit_scaling.py (d35ba31). Imports the repo functions; read-only.
import sys, importlib.util, json, math, itertools
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("bm","/downloads/imf/scripts/bench_matryoshka_4bit_scaling.py"); bm=importlib.util.module_from_spec(spec); spec.loader.exec_module(bm)
import numpy as np
rng=np.random.default_rng(1)
W=rng.standard_normal((10000,8)); U=W/np.linalg.norm(W,axis=1,keepdims=True)
R240=bm.generate_e8_roots_np(); R64=R240[:64]
def cos(R): return float((U@R.T).max(1).mean())
out={}
# a) directions used by the lattice regime
dirs=set()
for w in W:
    q=bm.closest_e8(w/(np.linalg.norm(w)/4.0)); dirs.add(tuple(np.round(q/np.linalg.norm(q),6)))
out["lattice_distinct_directions_in_10000"]=len(dirs)
out["lattice_log2_distinct"]=round(math.log2(len(dirs)),2)
# b) the 'pruned' 64
sup=[tuple(int(i) for i in np.nonzero(r)[0]) for r in R64]
out["pruned64_all_type1_two_nonzero"]=all(len(s)==2 for s in sup)
out["pruned64_min_coordinate_of_each_pair_values"]=sorted({s[0] for s in sup})
out["pruned64_pairs_count"]=len(set(sup))
out["cos_first64"]=round(cos(R64),4)
rs=[cos(R240[np.random.default_rng(s).choice(240,64,replace=False)]) for s in range(20)]
out["cos_random64_subsets_mean_min_max"]=[round(float(np.mean(rs)),4),round(min(rs),4),round(max(rs),4)]
out["cos_all240"]=round(cos(R240),4)
# c) same-size random unit codebooks
def rc(n,s):
    g=np.random.default_rng(s).standard_normal((n,8)); return g/np.linalg.norm(g,axis=1,keepdims=True)
out["cos_random_unit_240_mean_over_5"]=round(float(np.mean([cos(rc(240,s)) for s in range(5)])),4)
out["cos_random_unit_64_mean_over_5"]=round(float(np.mean([cos(rc(64,s)) for s in range(5)])),4)
out["cos_random_unit_16_mean_over_5"]=round(float(np.mean([cos(rc(16,s)) for s in range(5)])),4)
out["bits_per_weight_with_4bit_radial"]={"1.00":(4+8)/8,"0.75":(4+6)/8,"0.58":(4+4)/8}
out["bits_per_weight_direction_only"]={"1.00":8/8,"0.75":6/8,"0.58":4/8}
print(json.dumps(out,indent=1))
