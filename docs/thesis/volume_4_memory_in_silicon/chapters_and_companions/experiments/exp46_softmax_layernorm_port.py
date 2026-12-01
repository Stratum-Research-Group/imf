# IVX-46: numpy ports of fused_blackwell_bit_softmax.cu and fused_blackwell_bit_layernorm.cu (IMF d35ba310) and arithmetic on paper_395 and paper_388. CPU only.
import numpy as np, json
rng=np.random.default_rng(46);res={}
def popc(a): return np.array([bin(int(v)).count("1") for v in a])
def softmax_kernel(words,wpr,tau):
    lanes=np.full(32,-1e20);
    for l in range(min(32,wpr)): lanes[l]=(popc([words[l]])[0]-16)/tau
    m=lanes.max();e=np.where(np.arange(32)<wpr,np.exp(lanes-m),0.0);s=e.sum();p=e/s if s>1e-12 else e*0
    return p[:min(32,wpr)]
def softmax_ref(words,wpr,tau):
    z=(popc(words)-16)/tau;z-=z.max();e=np.exp(z);return e/e.sum()
for wpr in (16,32,64,1024):
    w=rng.integers(0,2**32,wpr,dtype=np.uint64);p=softmax_kernel(w,wpr,1.0);r=softmax_ref(w,wpr,1.0)
    res[f"softmax_wpr_{wpr}_outputs_written"]=int(len(p));res[f"softmax_wpr_{wpr}_prob_mass_written_by_kernel"]=float(p.sum())
    res[f"softmax_wpr_{wpr}_true_mass_of_first_32_words"]=float(r[:32].sum())
    if wpr<=32: res[f"softmax_wpr_{wpr}_max_abs_diff_vs_reference"]=float(np.abs(p-r[:len(p)]).max())
res["softmax_logit_range_tau_1"]=[-16,16];res["softmax_distinct_logit_levels"]=33
with np.errstate(all="ignore"):
    w=rng.integers(0,2**32,8,dtype=np.uint64);res["softmax_tau_0_result"]=[float(x) if np.isfinite(x) else str(x) for x in softmax_kernel(w,8,0.0)][:4]
# paper_395 arithmetic
N=32768
res["p395_rows_reading_bytes_in_out"]=N*32*4*2;res["p395_GBps_if_N_is_rows_at_12.1us"]=N*32*4*2/12.1e-6/1e9
res["p395_bytes_implied_by_0.38GBps_x_12.1us"]=0.38e9*12.1e-6;res["p395_row_of_32768_bits_bytes"]=32768//8
res["p395_ratios"]=[142.6/12.1,4.2/0.38,38/16]
# layernorm
def ln_kernel(mag,sign,N):
    pos=np.logical_and(mag,sign).sum();neg=np.logical_and(mag,~sign).sum()
    mean=(pos-neg)/N;var_k=1/np.sqrt((pos+neg)/N+1e-5)
    val=np.where(mag,np.where(sign,1.0,-1.0),0.0);return (val-mean)*var_k,mean,(pos+neg)/N
def ln_ref(mag,sign,N):
    val=np.where(mag,np.where(sign,1.0,-1.0),0.0);return (val-val.mean())/np.sqrt(val.var()+1e-5)
N=4096;rows=[]
for pa,pp in ((0.5,0.5),(0.5,0.7),(0.5,0.9),(0.9,0.9),(0.9,0.5)):
    sd=[];dd=[]
    for _ in range(50):
        mag=rng.random(N)<pa;sign=rng.random(N)<pp
        o,mu,e2=ln_kernel(mag,sign,N);r=ln_ref(mag,sign,N);sd.append(o.std());dd.append(np.abs(o-r).max())
    res[f"layernorm_p_active_{pa}_p_pos_{pp}_output_std_mean"]=float(np.mean(sd));res[f"layernorm_p_active_{pa}_p_pos_{pp}_max_abs_diff_vs_true_layernorm"]=float(np.mean(dd))
res["layernorm_output_mean"]=float(o.mean())
# paper_388 arithmetic
M,Nn=2048,4096;el=M*Nn
res["p388_elements"]=el;res["p388_elements_per_s_from_0.22ms"]=el/0.22e-3;res["p388_claimed_elements_per_s"]=7.82e11;res["p388_claim_over_recomputed"]=7.82e11/(el/0.22e-3)
res["p388_time_us_implied_by_claimed_rate"]=el/7.82e11*1e6
res["p388_output_bytes_float32"]=el*4;res["p388_min_time_us_writes_only_at_448GBps"]=el*4/448e9*1e6
res["p388_claimed_rate_implied_write_GBps"]=el*4/(el/7.82e11)/1e9
res["p388_input_bytes_2_planes"]=el//4
print(json.dumps(res,indent=1));json.dump(res,open("exp46_softmax_layernorm_port.result.json","w"),indent=1)
