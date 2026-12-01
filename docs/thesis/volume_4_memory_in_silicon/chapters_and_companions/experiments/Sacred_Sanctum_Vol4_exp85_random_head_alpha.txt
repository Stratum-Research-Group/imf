# Vol IV exp85: stand-in simulation. Two independently random linear heads (no training) over a vocabulary V,
# same acceptance rule as benchmark_speculative_acceptance_real_text.py (alpha=min(1,pv/pd), first token forced).
# STAND-IN: d=64, logit std set to sqrt(1/3) (default nn.Linear init on N(0,1) inputs), verifier = another random head.
# This is NOT the repository model; the verifier stack and soliton act are not reproduced. Needs-measurement for the real one.
import numpy as np, json
rng=np.random.default_rng(0)
V=151936; d=64; K=4; rounds=20000
E=rng.standard_normal((200,d)).astype(np.float32)
bound=1/np.sqrt(d)
Wd=rng.uniform(-bound,bound,(V,d)).astype(np.float32)
Wv=rng.uniform(-bound,bound,(V,d)).astype(np.float32)
def sm(x):
    x=x-x.max(1,keepdims=True); e=np.exp(x); return e/e.sum(1,keepdims=True)
n=200
pd=sm(E@Wd.T); pv=sm(E@Wv.T)
tok=rng.integers(0,V,n)   # stand-in "true next token": unrelated to either head
a=np.minimum(1,pv[np.arange(n),tok]/np.maximum(pd[np.arange(n),tok],1e-7))
# acceptance chain with forced first token
acc=[]
for r in range(rounds):
    c=0
    for i in range(K):
        al=a[rng.integers(0,n)]
        if rng.random()<=al or i==0: c+=1
        else: break
    acc.append(c)
res={"V":V,"d_standin":d,"mean_alpha":round(float(a.mean()),4),
 "mean_accepted_per_round":round(float(np.mean(acc)),3),
 "acceptance_rate":round(float(np.mean(acc))/K,4),
 "forced_first_floor":0.25,
 "repo_committed":{"mean_alpha":0.7199,"mean_accepted_per_round":2.96,"acceptance_rate":0.74}}
print(json.dumps(res,indent=1))
