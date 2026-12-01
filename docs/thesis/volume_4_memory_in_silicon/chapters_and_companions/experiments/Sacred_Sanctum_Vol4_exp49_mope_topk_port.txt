import numpy as np, json
rng=np.random.default_rng(49)
E,K,D=64,4,128;W=D//16
def pack(v):  # v [n,128] in 0..3 -> uint32 [n,8]
    v=v.reshape(v.shape[0],W,16).astype(np.uint64); out=np.zeros((v.shape[0],W),np.uint64)
    for i in range(16): out|=v[:,:,i]<<np.uint64(2*i)
    return out.astype(np.uint32)
def unpack(p):
    p=p.astype(np.uint64); return np.stack([((p>>np.uint64(2*i))&3) for i in range(16)],-1).reshape(p.shape[0],-1).astype(np.float32)-1.5
def shfl_reduce(x):  # x[32], mirror of shfl_down loop (lane+off>=32 returns own value)
    x=x.copy()
    for off in (16,8,4,2,1):
        y=x.copy()
        for l in range(32):
            y[l]=x[l]+(x[l+off] if l+off<32 else x[l])
        x=y
    return x[0]
def kernel(h,rw):
    hv=unpack(h[None])[0].reshape(W,16); sc=np.zeros(E,np.float32)
    for e in range(E):
        r=unpack(rw[e][None])[0].reshape(W,16)
        lane=np.zeros(32,np.float32)
        for t in range(W): 
            d=np.float32(0)
            for i in range(16): d+=hv[t,i]*r[t,i]
            lane[t]=d
        sc[e]=shfl_reduce(lane)
    bv=[-1e20]*K;bi=[-1]*K
    for e in range(E):
        s=sc[e]
        for k in range(K):
            if s>bv[k]:
                for j in range(K-1,k,-1): bv[j]=bv[j-1];bi[j]=bi[j-1]
                bv[k]=s;bi[k]=e;break
    ex=[np.exp(np.float32(v-bv[0])) for v in bv]; z=sum(ex)
    return bi,[x/z for x in ex],sc
agree=0;wok=0;N=300;maxerr=0;ties=0
for n in range(N):
    h=pack(rng.integers(0,4,(1,D)))[0];rw=pack(rng.integers(0,4,(E,D)))
    bi,bw,sc=kernel(h,rw)
    ref=(unpack(rw)@unpack(h[None])[0])
    ord_=np.argsort(-ref,kind='stable')[:K]
    # tie-aware: compare score values of selected
    if np.allclose(np.sort(ref[bi])[::-1],np.sort(ref)[::-1][:K]): agree+=1
    if len(set(np.sort(ref)[::-1][:K+1]))<K+1: ties+=1
    maxerr=max(maxerr,float(np.abs(sc-ref).max()))
    if abs(sum(bw)-1)<1e-5: wok+=1
# tie order: equal scores keep lower index first
# ops count
fma=E*16; decode_per=E*16*3  # shift,and,cvt per rw element (+sub)
res=dict(N=N,topk_value_agree=agree,weights_sum1=wok,score_maxabs_err=maxerr,runs_with_ties_in_top5=ties,
 active_lanes=W,lane_util=W/32,fma_per_active_lane=fma,shuffles_per_block=E*6,
 claim_us_per_token=0.18,claim_total_us=0.18*1024,
 issue_lb_us=None)
# issue-rate lower bound, labelled model: per active lane ~ E*(16*(4 decode+1 fma)+6)=...
inst=E*(16*5+8)
res['warp_instr_per_block_model']=inst
res['model_note']='5 inst per element (shift,and,cvt,sub,fma) plus 8 per expert; MODEL, not SASS'
json.dump(res,open('exp49_mope_topk_port.result.json','w'),indent=1);print(res)
