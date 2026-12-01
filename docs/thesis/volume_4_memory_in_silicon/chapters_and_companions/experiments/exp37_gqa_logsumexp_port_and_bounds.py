# IVX-37: numpy port of fused_blackwell_bit_gqa_logsumexp.cu (IMF d35ba310) with a model of the warp reduction at different head_dim, plus arithmetic on paper_491. CPU only.
import numpy as np, json
def unpack(words):  # words uint32 [...,Wd] -> float [...,Wd*16] values {-1.5..1.5}
    sh=np.arange(16)*2;return (((words[...,None]>>sh)&3).astype(float)-1.5).reshape(*words.shape[:-1],-1)
def shfl_reduce(partial,fill):
    # partial: per-thread dot (len = words_per_head = blockDim). Lanes of the first warp beyond blockDim: modelled as `fill`.
    # Each warp reduces its own 32 lanes with shfl_down offsets 16..1 and lane 0 broadcasts (as lines 65-69); a second warp is never combined.
    n=len(partial);out=np.zeros(n)
    for w0 in range(0,n,32):
        lane=np.full(32,fill,float);m=min(32,n-w0);lane[:m]=partial[w0:w0+m]
        for off in (16,8,4,2,1):
            nxt=lane.copy()
            for l in range(32): nxt[l]=lane[l]+(lane[l+off] if l+off<32 else lane[l]*0+0)  # out-of-range reads return own value in HW; kernel adds it - modelled below
            lane=nxt
        out[w0:w0+m]=lane[0]
    return out
def shfl_down_hw(lane,off):
    # __shfl_down_sync: lane l reads lane l+off if l+off<32 else its own value
    return np.array([lane[l+off] if l+off<32 else lane[l] for l in range(32)])
def reduce_warp(partial,fill):
    lane=np.full(32,fill,float);m=len(partial);lane[:m]=partial
    for off in (16,8,4,2,1): lane=lane+shfl_down_hw(lane,off)
    return lane[0]
def kernel_scores(q,K,head_dim,fill):
    # q [D], K [T,D] floats; returns per-key score as lane 0 of warp 0 sees it
    Wd=head_dim//16;sc=1/np.sqrt(head_dim);out=[]
    for k in K:
        part=(q*k).reshape(Wd,16).sum(1)
        out.append(reduce_warp(part[:32],fill)*sc)   # only the first warp's 32 lanes feed lane 0 of warp 0
    return np.array(out)
def run(head_dim,fill,T=24,rng=None):
    Wd=head_dim//16
    qw=rng.integers(0,2**32,(Wd,),dtype=np.uint64).astype(np.uint32);kw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32);vw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32)
    q=unpack(qw);K=unpack(kw);V=unpack(vw)
    s_ref=(K@q)/np.sqrt(head_dim);s=kernel_scores(q,K,head_dim,fill)
    def out(sc):
        e=np.exp(sc-sc.max());return (e[:,None]*V).sum(0)/e.sum()
    o_ref=out(s_ref);o=out(s)
    return {"max_abs_score_diff":float(np.abs(s-s_ref).max()),"max_abs_normalized_output_diff":float(np.abs(o-o_ref).max()),"fraction_of_2bit_output_symbols_changed":float(np.mean(np.clip(np.round(o+1.5),0,3)!=np.clip(np.round(o_ref+1.5),0,3)))}
rng=np.random.default_rng(37);res={}
res["head_dim_512_words32_one_full_warp"]=run(512,0.0,rng=rng)
res["head_dim_128_words8_inactive_lanes_read_as_0.0_(best case)"]=run(128,0.0,rng=rng)
res["head_dim_128_words8_inactive_lanes_hold_1.0_(arbitrary stale value)"]=run(128,1.0,rng=rng)
res["head_dim_64_words4_inactive_lanes_hold_1.0"]=run(64,1.0,rng=rng)
res["head_dim_1024_words64_two_warps_each_reducing_only_own_lanes"]=run(1024,0.0,rng=rng)
# 2-bit re-quantization of a softmax average (lines 95-102): how often are the extreme symbols 0 and 3 produced
def sym_hist(T,reps=200,hd=512):
    cnt=np.zeros(4);Wd=hd//16
    for _ in range(reps):
        qw=rng.integers(0,2**32,(Wd,),dtype=np.uint64).astype(np.uint32);kw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32);vw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32)
        q=unpack(qw);K=unpack(kw);V=unpack(vw);sc=(K@q)/np.sqrt(hd);e=np.exp(sc-sc.max());o=(e[:,None]*V).sum(0)/e.sum()
        sy=np.clip(np.round(o+1.5),0,3).astype(int);cnt+=np.bincount(sy,minlength=4)
    return (cnt/cnt.sum()).tolist()
res["output_symbol_distribution_T1_(symbols_0..3)"]=sym_hist(1)
res["output_symbol_distribution_T16"]=sym_hist(16)
res["output_symbol_distribution_T256"]=sym_hist(256)
# paper_491 arithmetic
Hq,S,d=32,32768,128
pos=S*(S+1)//2
flops_causal=Hq*pos*d*2*2   # QK^T and PV, 2 flops per multiply-add
res["paper_shape"]={"Hq":Hq,"S":S,"d":d,"batch_assumed":1}
res["causal_attention_flops_Hq32_S32768_d128_B1"]=flops_causal
res["paper_latency_s"]=0.84e-3;res["paper_tflops"]=14.8
res["flops_implied_by_paper_latency_x_tflops"]=14.8e12*0.84e-3
res["algorithmic_flops_over_flops_implied_by_paper"]=flops_causal/(14.8e12*0.84e-3)
res["flops_per_s_implied_by_algorithmic_flops_and_paper_latency_TFLOPS"]=flops_causal/0.84e-3/1e12
res["card_fp32_peak_TFLOPS_(TechPowerUp_16GB_page)"]=23.70
res["lower_bound_seconds_at_card_fp32_peak"]=flops_causal/23.70e12
res["lower_bound_over_paper_latency"]=flops_causal/23.70e12/0.84e-3
res["serial_iterations_in_longest_block"]=S
res["paper_latency_per_iteration_ns_if_longest_block_must_finish_inside_it"]=0.84e-3/S*1e9
res["clocks_per_iteration_at_2.572GHz"]=0.84e-3/S*2.572e9
print(json.dumps(res,indent=1));json.dump(res,open("exp37_gqa_logsumexp_port_and_bounds.result.json","w"),indent=1)
