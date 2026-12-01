import numpy as np, json
T=16
def kernel(inp):
    R,C=inp.shape; out=np.zeros((C,R),dtype=inp.dtype)
    for by in range((R+T-1)//T):
        for bx in range((C+T-1)//T):
            tile=np.zeros((T,T+1),dtype=inp.dtype)
            for ty in range(T):
                for tx in range(T):
                    r=by*T+ty;c=bx*T+tx
                    if r<R and c<C: tile[ty,tx]=inp[r,c]
            for ty in range(T):
                for tx in range(T):
                    ro=bx*T+ty;co=by*T+tx
                    if ro<C and co<R: out[ro,co]=tile[tx,ty]
    return out
rng=np.random.default_rng(0);res={}
for R,C in [(16,16),(32,48),(37,53),(5,70),(64,64)]:
    a=rng.integers(0,256,(R,C),dtype=np.uint8)
    res[f"{R}x{C}"]=float((kernel(a)!=a.T).mean())
print(res);json.dump(res,open("exp63_transpose_plq_port.result.json","w"))
