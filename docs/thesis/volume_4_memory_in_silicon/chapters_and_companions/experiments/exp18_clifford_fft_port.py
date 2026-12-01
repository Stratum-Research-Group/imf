# IVX-18: numpy port of fused_blackwell_bit_clifford_fft.cu (IMF d35ba310), float32/float64, CPU only.
import numpy as np, json
def brev4(x): return int(format(x,'04b')[::-1],2)
def kern(inp,f):
    N=16;s=np.zeros((N,2),f)
    for t in range(N): s[brev4(t)]=inp[t]
    ln=2
    while ln<=N:
        ang=f(-2*np.pi)/f(ln);half=ln>>1
        for t in range(N//2):
            blk=t//half;off=t%half;i=blk*ln+off;th=ang*f(off)
            w=(np.cos(th),np.sin(th));u=s[i].copy();x=s[i+half]
            v=np.array([x[0]*w[0]-x[1]*w[1],x[0]*w[1]+x[1]*w[0]],f)
            s[i]=u+v;s[i+half]=u-v
        ln<<=1
    return s
rng=np.random.default_rng(18);res={}
for f in (np.float64,np.float32):
    e=[]
    for t in range(200):
        z=rng.standard_normal(16)+1j*rng.standard_normal(16)
        out=kern(np.stack([z.real,z.imag],1).astype(f),f)
        ref=np.fft.fft(z);e.append(np.abs((out[:,0]+1j*out[:,1])-ref).max())
    res[f.__name__+"_max_abs_err_vs_numpy_fft"]=float(max(e))
res["bit_reversal_table_matches_comment"]=[brev4(i) for i in range(16)]
# Parseval
z=rng.standard_normal(16)+1j*rng.standard_normal(16)
out=kern(np.stack([z.real,z.imag],1),np.float64);Z=out[:,0]+1j*out[:,1]
res["parseval_rel_err"]=float(abs(np.sum(abs(Z)**2)-16*np.sum(abs(z)**2))/(16*np.sum(abs(z)**2)))
print(json.dumps(res,indent=1));json.dump(res,open("exp18_clifford_fft_port.result.json","w"),indent=1)
