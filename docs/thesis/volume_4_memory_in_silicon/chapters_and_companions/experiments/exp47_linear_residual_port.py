# IVX-47: numpy port of fused_blackwell_bit_linear_residual.cu (IMF d35ba310): code map, float32 accumulation error at the paper's and the suite's shapes, and traffic arithmetic on paper_722 and the repository's forensic result (190.47 us vs 61.54 us). CPU only.
import numpy as np, json
f32=np.float32;rng=np.random.default_rng(47);res={}
LUT=np.array([0,1,0,-1],dtype=f32)   # code 0->0, 1->+1, 2->0, 3->-1 (line 47)
def run(B,I,O,lane=32):
    x=rng.standard_normal((B,I)).astype(f32);sc=(rng.random(O)+0.5).astype(f32);r=rng.standard_normal((B,O)).astype(f32)
    pw=rng.integers(0,256,(O,I//4),dtype=np.uint8)
    W=np.zeros((O,I),f32)
    for i in range(4): W[:,i::4]=LUT[(pw>>(2*i))&3]
    y=np.empty((B,O),f32)
    # per-lane strided partial sums over packed words, then shuffle-down tree (lines 40-56)
    for b in range(B):
        for o in range(O):
            part=np.zeros(lane,f32)
            for t in range(lane):
                for p in range(t,I//4,lane):
                    for i in range(4): part[t]=part[t]+W[o,4*p+i]*x[b,4*p+i]
            s=lane//2
            while s>0: part[:s]=part[:s]+part[s:2*s];s//=2
            y[b,o]=part[0]*sc[o]+r[b,o]
    ref=(x.astype(np.float64)@W.T.astype(np.float64))*sc.astype(np.float64)+r
    return float(np.abs(y-ref).max()),float(np.abs(ref).max())
e,m=run(8,64,32);res["max_abs_err_vs_float64_B8_I64_O32"]=e;res["max_abs_value"]=m
e,m=run(2,2048,64);res["max_abs_err_vs_float64_B2_I2048_O64_(subset of suite shape)"]=e;res["max_abs_value_2048"]=m
res["codes_mapping_to_zero"]=[0,2];res["fraction_of_random_codes_that_are_zero"]=0.5
# paper_722 arithmetic: B=8, D=64 (taken as in=64; out=32 is the test's shape)
B,I,O=8,64,32
b=O*I//4+B*I*4+B*O*4+B*O*4+O*4
res["p722_bytes_B8_I64_O32_(w+x+res+y+scales)"]=b
res["p722_GBps_at_7.8us"]=b/7.8e-6/1e9
res["p722_bytes_needed_for_2.1TBps_at_7.8us"]=2.1e12*7.8e-6
res["p722_claimed_over_card_bandwidth_448"]=2100/448
# repository forensic shape
B,I,O=32,2048,2048
wb=O*I//4;xb=B*I*4;rb=B*O*4;yb=B*O*4;tot=wb+xb+rb+yb+O*4
res["suite_unique_bytes"]=tot;res["suite_GBps_at_190.47us"]=tot/190.47e-6/1e9;res["suite_min_time_us_at_448"]=tot/448e9*1e6
xre=B*O*I*4;res["suite_x_bytes_re-read_by_every_output_row"]=xre;res["suite_x_reread_TBps_at_190.47us"]=xre/190.47e-6/1e12
res["suite_flops"]=2*B*I*O;res["suite_gflops_recomputed"]=2*B*I*O/190.47e-6/1e9;res["ref_gflops_recomputed"]=2*B*I*O/61.54e-6/1e9
res["suite_kernel_over_torch_time"]=190.47/61.54;res["suite_speedup_recomputed"]=61.54/190.47
res["p722_claim_speedup_over_unfused_baseline"]=3.64
res["blocks_launched_suite"]=(O+3)//4*B;res["threads_per_block"]=128
print(json.dumps(res,indent=1));json.dump(res,open("exp47_linear_residual_port.result.json","w"),indent=1)
