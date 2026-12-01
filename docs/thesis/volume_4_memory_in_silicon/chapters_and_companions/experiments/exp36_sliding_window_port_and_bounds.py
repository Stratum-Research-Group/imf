# IVX-36: numpy port of fused_blackwell_bit_sliding_window_attention.cu (IMF d35ba310), checks of paper_446's table arithmetic, 32-bit index thresholds. CPU only.
import numpy as np, json
def popc(x): return np.array([bin(int(v)).count("1") for v in np.ravel(x)]).reshape(np.shape(x))
def kernel(Qb,Kb,V,win,scale):
    BH,S,W=Qb.shape;D=V.shape[-1];out=np.zeros((BH,S,D),np.float16)
    for bh in range(BH):
        for i in range(S):
            s0=i-win if i>win else 0;ham=popc(Qb[bh,i][None,:]^Kb[bh,s0:i+1]).sum(1)
            s=(W*32-2.0*ham)*scale;e=np.exp(s-s.max());p=e/(e.sum()+1e-8)
            out[bh,i]=(p[:,None]*V[bh,s0:i+1].astype(np.float32)).sum(0).astype(np.float16)
    return out
def ref(Qb,Kb,V,win,scale):
    BH,S,W=Qb.shape;D=V.shape[-1];pm=lambda x:np.unpackbits(x.view(np.uint8),axis=-1).astype(float)*-2+1
    q=pm(Qb);k=pm(Kb);o=np.zeros((BH,S,D));idx=np.arange(S)
    mask=(idx[None,:]<=idx[:,None])&(idx[None,:]>=idx[:,None]-win)
    for bh in range(BH):
        s=np.where(mask,(q[bh]@k[bh].T)*scale,-np.inf);s-=s.max(1,keepdims=True);e=np.exp(s);o[bh]=(e/e.sum(1,keepdims=True))@V[bh].astype(float)
    return o
rng=np.random.default_rng(36);res={}
BH,S,W,D=2,40,4,128
Qb=rng.integers(0,2**32,(BH,S,W),dtype=np.uint64).astype(np.uint32);Kb=rng.integers(0,2**32,(BH,S,W),dtype=np.uint64).astype(np.uint32);V=rng.standard_normal((BH,S,D)).astype(np.float16)
for win in (3,10,100):
    res[f"port_vs_reference_win{win}_max_abs_diff"]=float(np.abs(kernel(Qb,Kb,V,win,1/np.sqrt(D)).astype(float)-ref(Qb,Kb,V,win,1/np.sqrt(D))).max())
res["keys_attended_for_window_size_512_(interior_query)"]=513
# paper_446 table arithmetic
tab=[(16384,1.82,0.18,10.11),(65536,7.44,0.69,10.78),(262144,30.12,2.74,10.99),(1048576,124.60,10.92,11.41)]
Wn=512;Dd=128;peak=4608*2.572e9
rows=[]
for N,std,bit,sp in tab:
    items=N*(Wn+1)*Dd   # pass-3 (query, key, dim) items per head, batch 1
    rows.append({"N":N,"speedup_recomputed":round(std/bit,2),"speedup_paper":sp,"pass3_items_per_head":items,"strict_bound_ms_(1 peak FMA slot/item)":items/peak*1e3,"paper_bit_ms":bit,"paper_over_strict_bound":bit/(items/peak*1e3),"fraction_of_peak_FMA_rate_implied_(1 slot/item)":(items/peak*1e3)/bit,"latency_ratio_to_previous_N":None})
for i in range(1,len(rows)): rows[i]["latency_ratio_to_previous_N"]=tab[i][2]/tab[i-1][2]
res["paper_table_checks"]=rows
res["source_ops_per_pass3_item_(4 xor,4 popc,4 load,expf,div,fma,half cvt,load v)"]=">= 12 distinct instructions on the stated W=4"
# 32-bit index thresholds (lines 35-38): bh*seq_len*head_dim as int
thr={}
for N in (16384,65536,262144,1048576):
    thr[N]={"V_and_out_offset_overflows_int32_when_bh_>=":int(np.ceil(2**31/(N*128))),"K_offset_overflows_when_bh_>=":int(np.ceil(2**31/(N*4)))}
res["int32_overflow_thresholds_head_dim128_hidden_words4"]=thr
print(json.dumps(res,indent=1));json.dump(res,open("exp36_sliding_window_port_and_bounds.result.json","w"),indent=1)
