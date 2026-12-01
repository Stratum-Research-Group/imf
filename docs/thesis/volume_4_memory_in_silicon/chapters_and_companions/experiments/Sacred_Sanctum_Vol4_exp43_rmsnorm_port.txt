# IVX-43: ports of fused_blackwell_bit_rmsnorm.cu and fused_blackwell_bit_residual_rmsnorm.cu (IMF d35ba310); tolerance of tests/test_fused_blackwell_kernels.py::test_rmsnorm_residual_correctness; bandwidth arithmetic on forensic_csrc_so_kernels.json; paper_402 arithmetic. CPU only.
import numpy as np, json
rng=np.random.default_rng(43);res={}
f32=np.float32
def rms_kernel(X,R,G,eps,bd=512):
    x=X.astype(f32);r=R.astype(f32);val=x+r;n=X.shape[1]
    # per-thread partial sums (stride bd), then tree reduction as in lines 35-52
    out=np.empty_like(val)
    for i in range(X.shape[0]):
        part=np.zeros(bd,f32)
        for t in range(bd): part[t]=(val[i,t::bd]*val[i,t::bd]).sum(dtype=f32)
        s=bd//2
        while s>0:
            part[:s]+=part[s:2*s];s//=2
        rr=f32(1)/np.sqrt(part[0]/f32(n)+f32(eps))
        out[i]=val[i]*rr*G
    return out,val
def ref(X,R,G,eps):
    v=X.astype(np.float64)+R;return v*(1/np.sqrt((v**2).mean(1,keepdims=True)+eps))*G,v
for (nr,hd) in ((32,128),(64,4096)):
    X=rng.standard_normal((nr,hd)).astype(f32);R=rng.standard_normal((nr,hd)).astype(f32);G=rng.standard_normal(hd).astype(f32)
    o,v=rms_kernel(X,R,G,1e-6);ro,rv=ref(X,R,G,1e-6)
    res[f"port_vs_float64_max_abs_diff_{nr}x{hd}"]=float(np.abs(o-ro).max());res[f"port_residual_max_abs_diff_{nr}x{hd}"]=float(np.abs(v-rv).max())
# test tolerance, 32x128
nr,hd=32,128;X=rng.standard_normal((nr,hd));R=rng.standard_normal((nr,hd));G=rng.standard_normal(hd);ro,rv=ref(X,R,G,1e-6)
N=nr*hd
res["test_out_threshold_on_frobenius_error"]=1e-4*N;res["test_res_threshold_on_frobenius_error"]=1e-5*N
res["allowed_rms_error_per_element_out"]=1e-4*N/np.sqrt(N);res["allowed_rms_error_per_element_residual"]=1e-5*N/np.sqrt(N)
res["paper_652_elementwise_bounds_out_res"]=[1e-4,1e-5]
# a deliberately wrong kernel that the test accepts: scale rrms by (1+d)
for d in (1e-3,3e-3,5e-3,1e-2):
    bad=ro*(1+d);res[f"test_diff_out_if_output_scaled_by_1+{d}"]=float(np.linalg.norm(bad-ro)/N);res[f"passes_test_{d}"]=bool(np.linalg.norm(bad-ro)/N<1e-4)
    res[f"max_abs_elem_error_{d}"]=float(np.abs(bad-ro).max())
# bandwidth arithmetic from the repository's forensic result
us=736.55;Rr=4096;H=4096;b4=Rr*H*4*4
res["bytes_counted_by_suite_(4 arrays)"]=b4;res["GBps_recomputed"]=b4/us/1e3;res["GBps_repo_reported"]=364.45
res["fraction_of_448GBps"]=b4/us/1e3/448
res["min_time_us_4_arrays_at_448"]=b4/448e9*1e6
b5=Rr*H*4*5;res["GBps_if_5_arrays_moved_at_736.55us"]=b5/us/1e3;res["min_time_us_5_arrays_at_448"]=b5/448e9*1e6
res["suite_ref_gbps_uses_same_byte_count"]=True;res["ref_us"]=1746.19;res["speedup_recomputed"]=1746.19/736.55
# bit variant (residual_rmsnorm.cu)
def popc(w): return bin(int(w)).count("1")
def bit_kernel(inw,resw,gamma,wpr,eps=1e-6):
    lanes=32;val=np.zeros(lanes);out=np.full(wpr,np.nan)
    for l in range(min(lanes,wpr)): val[l]=(popc(inw[l])-16)+(popc(resw[l])-16)
    ss=(val**2).sum();rms=1/np.sqrt(ss/wpr+eps)
    for l in range(min(lanes,wpr)): out[l]=val[l]*rms*gamma[l]
    return out
for wpr in (32,128,4096):
    inw=rng.integers(0,2**32,wpr,dtype=np.uint64);resw=rng.integers(0,2**32,wpr,dtype=np.uint64);g=np.ones(wpr)
    o=bit_kernel(inw,resw,g,wpr);res[f"bit_variant_words_per_row_{wpr}_outputs_written"]=int((~np.isnan(o)).sum())
vals=[(popc(a)-16)+(popc(b)-16) for a,b in zip(rng.integers(0,2**32,20000,dtype=np.uint64),rng.integers(0,2**32,20000,dtype=np.uint64))]
res["bit_variant_value_range_observed"]=[int(min(vals)),int(max(vals))];res["bit_variant_possible_levels"]=65
res["bit_variant_bits_of_information_per_32_bit_word_out_of_32"]=float(np.log2(33))
# paper_402 arithmetic
M=N=4096;res["paper_402_latency_ratio"]=178.4/14.2;res["paper_402_bw_ratio"]=5.8/0.44
res["paper_402_bytes_implied_by_0.44GBps_x_14.2us"]=0.44e9*14.2e-6
words=32;minbytes=M*words*4*2+M*words*4
res["min_bytes_for_4096_rows_x_32_words_(2 reads+1 write)"]=minbytes;res["GBps_for_that_in_14.2us"]=minbytes/14.2e-6/1e9
res["gbps_paper_over_minimum_for_32_word_rows"]=0.44/(minbytes/14.2e-6/1e9)
print(json.dumps(res,indent=1));json.dump(res,open("exp43_rmsnorm_port.result.json","w"),indent=1)
