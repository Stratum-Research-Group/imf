# IVX-27: numpy port of fused_blackwell_bit_cross_attention.cu (IMF d35ba310). CPU only; three-pass structure kept, with per-pass operation counters.
import numpy as np, json
def kernel(qw,kw,V,scale,head_dim,threads=128):
    hw=qw.shape[0];seq_kv=kw.shape[0]
    pc=lambda x:np.array([bin(int(v)).count("1") for v in x])
    cnt={"popc_words":0,"expf":0}
    def score(kv):
        h=int(pc(qw^kw[kv]).sum());cnt["popc_words"]+=hw;return (hw*32-2*h)*scale
    lm=[-1e20]*threads
    for t in range(threads):
        for kv in range(t,seq_kv,threads): lm[t]=max(lm[t],score(kv))
    gm=max(lm);ls=[0.0]*threads
    for t in range(threads):
        for kv in range(t,seq_kv,threads): ls[t]+=np.exp(score(kv)-gm);cnt["expf"]+=1
    gs=sum(ls);out=np.zeros(head_dim)
    for d in range(head_dim):          # d plays the thread-per-output-dim role (head_dim <= threads)
        acc=0.0
        for kv in range(seq_kv):
            p=np.exp(score(kv)-gm)/(gs+1e-8);cnt["expf"]+=1;acc+=p*float(np.float16(V[kv,d]))
        out[d]=acc
    return out,cnt
rng=np.random.default_rng(27);res={}
head_dim=64;hw=head_dim//32;seq_kv=48;scale=1/np.sqrt(head_dim)
qb=rng.integers(0,2**32,hw,dtype=np.uint64);kb=rng.integers(0,2**32,(seq_kv,hw),dtype=np.uint64)
V=rng.standard_normal((seq_kv,head_dim)).astype(np.float16)
out,cnt=kernel(qb,kb,V,scale,head_dim)
def bits(w): return np.array([[(int(x)>>i)&1 for i in range(32)] for x in w]).reshape(-1)*2-1
q=bits(qb);K=np.stack([bits(r) for r in kb]);s=(K@q)*scale
p=np.exp(s-s.max());p/=p.sum();ref=p@V.astype(np.float64)
res["max_abs_diff_vs_reference_softmax"]=float(np.abs(out-ref).max())
res["counters_one_query"]=cnt;res["seq_kv"]=seq_kv;res["head_dim"]=head_dim;res["hidden_words"]=hw
res["expf_per_query_ratio_to_minimal_seq_kv"]=cnt["expf"]/seq_kv
res["popc_words_ratio_to_minimal"]=cnt["popc_words"]/(seq_kv*hw)
# scale sensitivity: max softmax weight for random bit vectors, head_dim 64
for sc in (1.0,1/np.sqrt(64),1/64):
    s=(K@q)*sc;p=np.exp(s-s.max());p/=p.sum();res[f"max_weight_scale_{sc:.4f}"]=float(p.max())
print(json.dumps(res,indent=1));json.dump(res,open("exp27_bit_cross_attention_port.result.json","w"),indent=1)
