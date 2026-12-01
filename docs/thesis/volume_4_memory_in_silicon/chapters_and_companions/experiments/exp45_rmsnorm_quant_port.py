# IVX-45: numpy port of fused_blackwell_bit_residual_rmsnorm_quant.cu (IMF d35ba310): block reduction correctness, dependence of the packed sign bits on the RMS scale, and traffic/latency arithmetic on paper_460's table. CPU only.
import numpy as np, json
rng=np.random.default_rng(45);res={}
f16=np.float16;f32=np.float32
def kernel(inp,resd,gam,eps,bd=128):
    D=inp.shape[1];hw=D//32;outs=[];bits=[]
    for t in range(inp.shape[0]):
        z=inp[t].astype(f32)+resd[t].astype(f32)
        part=np.zeros(bd,f32)
        for k in range(bd): part[k]=(z[k::bd]**2).sum(dtype=f32)
        w=part.reshape(-1,32).sum(1,dtype=f32)       # warp sums then loop over warps (lines 51-62)
        tot=w.sum(dtype=f32);rms=f32(1)/np.sqrt(tot/f32(D)+f32(eps))
        normed=(z*rms)*gam.astype(f32);outs.append(normed.astype(f16));bits.append(normed>=0)
    return np.array(outs),np.array(bits)
D=4096;T=64
inp=rng.standard_normal((T,D)).astype(f16);rs=rng.standard_normal((T,D)).astype(f16);gam=(rng.standard_normal(D)).astype(f16)
o,b=kernel(inp,rs,gam,1e-6)
z=inp.astype(np.float64)+rs.astype(np.float64);ref=z/np.sqrt((z**2).mean(1,keepdims=True)+1e-6)*gam.astype(np.float64)
res["port_fp16_output_max_abs_diff_vs_float64"]=float(np.abs(o.astype(np.float64)-ref).max())
res["port_fp16_output_max_rel_diff_(|ref|>0.1)"]=float((np.abs(o.astype(np.float64)-ref)/np.abs(ref))[np.abs(ref)>0.1].max())
# sign bits equal sign(z*gamma), independent of rms
sg=(z*gam.astype(np.float64))>=0
res["bits_equal_to_sign_of_z_times_gamma_fraction"]=float((b==sg).mean())
res["bits_equal_to_sign_of_float64_reference_fraction"]=float((b==(ref>=0)).mean())
o2,b2=kernel(inp,rs,gam,1e6)   # absurd eps changes the output scale a lot
res["bits_unchanged_when_eps_1e6_fraction"]=float((b==b2).mean());res["fp16_output_changed_when_eps_1e6"]=bool((o!=o2).any())
# paper_460 arithmetic
el=T*D;res["elements"]=el
a=el*2;res["bytes_per_fp16_array"]=a
res["kernel_minimum_bytes_(2 fp16 reads + 1 fp16 write + packed bits)"]=3*a+el//8
res["paper_fused_row_bytes"]=0.52e6;res["paper_unquantised_row_bytes"]=1.57e6;res["paper_disjoint_row_bytes"]=3.14e6
res["paper_rows_in_units_of_one_fp16_array"]=[0.52e6/a,1.57e6/a,3.14e6/a]
res["min_time_us_at_448GBps_for_kernel_bytes"]=(3*a+el//8)/448e9*1e6
res["fused_latency_us"]=32;res["GBps_implied_by_kernel_minimum_bytes"]=(3*a+el//8)/32e-6/1e9
res["speedup_recomputed_0.218_over_0.032"]=0.218/0.032;res["speedup_in_abstract"]=6.84
res["paper_498_latency_us_same_shape_64x4096"]=1.92;res["ratio_paper460_fused_over_paper498"]=32/1.92
res["token_offset_overflow_tokens_D4096"]=2**31//4096
print(json.dumps(res,indent=1));json.dump(res,open("exp45_rmsnorm_quant_port.result.json","w"),indent=1)
