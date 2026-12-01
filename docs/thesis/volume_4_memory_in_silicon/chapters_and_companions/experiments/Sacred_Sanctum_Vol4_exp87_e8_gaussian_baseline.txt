# Vol IV exp87: the quantizer in imf/scaffold_7b_gosset_architecture.py (d35ba31) copied in logic: 240 E8 roots,
# scale = ||w||/sqrt(2), nearest root by dot product. Applied to GAUSSIAN 8-vectors (no model weights).
import numpy as np, json, itertools
roots=[]
for i in range(8):
    for j in range(i+1,8):
        for s1 in (-1,1):
            for s2 in (-1,1):
                v=np.zeros(8); v[i]=s1; v[j]=s2; roots.append(v)
for bits in range(256):
    s=[1.0 if bits&(1<<k) else -1.0 for k in range(8)]
    if sum(1 for x in s if x<0)%2==0: roots.append(np.array(s)*0.5)
R=np.stack(roots[:240]); assert R.shape==(240,8)
rng=np.random.default_rng(0)
W=rng.standard_normal((200000,8))
sc=np.linalg.norm(W,axis=1,keepdims=True)/1.4142
Wn=W/sc
idx=np.argmax(Wn@R.T,axis=1)
rec=R[idx]*sc.astype(np.float16).astype(np.float64)
cos=float((W*rec).sum()/(np.linalg.norm(W)*np.linalg.norm(rec)))
rel=float(np.linalg.norm(rec-W)/np.linalg.norm(W))
out={"n_vectors":200000,"cosine_global":round(cos,4),"rel_frobenius":round(rel,4),
     "sqrt_2_minus_2cos":round(float(np.sqrt(2-2*cos)),4),
     "bytes_per_weight":3/8,"ratio_fp16":round(2/(3/8),3),
     "repo_committed_real_qwen":{"mean_cosine":0.8499,"mean_rel_frob":0.5479,"ratio":5.33}}
print(json.dumps(out,indent=1))
