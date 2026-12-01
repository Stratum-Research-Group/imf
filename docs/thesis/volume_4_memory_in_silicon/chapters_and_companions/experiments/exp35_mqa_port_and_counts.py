# IVX-35: numpy port of fused_blackwell_bit_mqa.cu (IMF d35ba310) vs a +-1 dot-product reference, plus source-level operation counts at the paper_453 shape. CPU only.
import numpy as np, json
def popc(x): return np.array([bin(int(v)).count("1") for v in np.ravel(x)]).reshape(np.shape(x))
def kernel(Qb,Kb,V,scale):
    B,H,S,W=Qb.shape;D=V.shape[-1];out=np.zeros((B,H,S,D),np.float16)
    for b in range(B):
        for h in range(H):
            for i in range(S):
                ham=popc(Qb[b,h,i][None,:]^Kb[b,:i+1]).sum(1);dot=W*32-2.0*ham;s=dot*scale
                m=s.max();e=np.exp(s-m);gs=e.sum();p=e/(gs+1e-8)
                out[b,h,i]=(p[:,None]*V[b,:i+1].astype(np.float32)).sum(0).astype(np.float16)
    return out
def ref(Qb,Kb,V,scale):
    B,H,S,W=Qb.shape;D=V.shape[-1]
    def pm(x): return np.unpackbits(x.view(np.uint8),axis=-1).astype(float)*-2+1   # bit 1 -> -1
    q=pm(Qb);k=pm(Kb);o=np.zeros((B,H,S,D))
    for b in range(B):
        for h in range(H):
            s=(q[b,h]@k[b].T)*scale;s=np.where(np.tril(np.ones((S,S),bool)),s,-np.inf);s-=s.max(1,keepdims=True);e=np.exp(s);p=e/e.sum(1,keepdims=True);o[b,h]=p@V[b].astype(float)
    return o
rng=np.random.default_rng(35);res={}
B,H,S,W,D=1,4,24,4,128
Qb=rng.integers(0,2**32,(B,H,S,W),dtype=np.uint64).astype(np.uint32);Kb=rng.integers(0,2**32,(B,S,W),dtype=np.uint64).astype(np.uint32)
V=rng.standard_normal((B,S,D)).astype(np.float16);scale=1/np.sqrt(D)
k=kernel(Qb,Kb,V,scale).astype(float);r=ref(Qb,Kb,V,scale)
res["port_vs_reference_max_abs_diff_(fp16_output)"]=float(np.abs(k-r).max());res["reference_output_rms"]=float(np.sqrt((r**2).mean()))
# counts at paper_453 shape: B=1, H=32, N=4096, D=128 (hidden_words 4)
Bq,Hq,N,Dq=1,32,4096,128;hw=Dq//32
pos=N*(N+1)//2
c={}
c["score_evaluations_pass1_per_(b,h)_sum_over_positions"]=pos
c["score_evaluations_pass2"]=pos
c["score_evaluations_pass3_(each_of_head_dim_threads_recomputes)"]=pos*Dq
c["total_expf_calls_(pass2+pass3)_B1"]=Hq*(pos+pos*Dq)
c["pass3_fma_calls_(accum+=p*v)_B1"]=Hq*pos*Dq
c["pass3_popc_calls_B1"]=Hq*pos*Dq*hw
c["ideal_expf_calls_once_per_score_B1"]=Hq*pos
c["redundancy_factor_pass3_vs_once"]=Dq
c["blocks_launched_B1_(seq_len*H)"]=N*Hq
res["counts_at_paper_shape_B1_H32_N4096_D128"]=c
peak_fma=4608*2.572e9   # CUDA cores x boost clock (NVIDIA / TechPowerUp, see chapter)
res["peak_fp32_fma_per_s_(4608 cores x 2.572 GHz)"]=peak_fma
res["lower_bound_seconds_if_each_pass3_fma_costs_one_peak_slot"]=c["pass3_fma_calls_(accum+=p*v)_B1"]/peak_fma
res["paper_latency_seconds"]=62e-6
res["lower_bound_over_paper_latency"]=c["pass3_fma_calls_(accum+=p*v)_B1"]/peak_fma/62e-6
res["if_only_final_position_is_computed_lower_bound_seconds"]=Hq*N*Dq/peak_fma
# paper table bytes at stated shape
kv_fp16_per_head=2*N*Dq*2
res["bytes_fp16_K_plus_V_one_head"]=kv_fp16_per_head
res["bytes_MHA_fp16_KV_32_heads"]=kv_fp16_per_head*Hq;res["bytes_MQA_fp16_KV_one_shared_head"]=kv_fp16_per_head
res["bytes_bit_mqa_K_bitplane"]=N*Dq//8;res["bytes_bit_mqa_V_fp16_(source_dtype_half)"]=N*Dq*2
res["bytes_bit_mqa_K_plus_V"]=N*Dq//8+N*Dq*2
res["paper_table_traffic_bytes"]={"MHA":1024*1024,"MQA":32*1024,"bit_MQA":2*1024}
res["ratios_computed_over_paper"]={"MHA":kv_fp16_per_head*Hq/(1024*1024),"MQA":kv_fp16_per_head/(32*1024),"bit_MQA":(N*Dq//8+N*Dq*2)/(2*1024)}
res["paper_arith_intensity_ratio_bit_over_MQA_row"]=614.4/38.4;res["paper_traffic_ratio_MQA_over_bit"]=32/2
print(json.dumps(res,indent=1));json.dump(res,open("exp35_mqa_port_and_counts.result.json","w"),indent=1)
