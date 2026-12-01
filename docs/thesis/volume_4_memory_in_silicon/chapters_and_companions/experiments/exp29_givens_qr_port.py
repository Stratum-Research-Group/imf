# IVX-29: numpy port of fused_blackwell_bit_givens_qr.cu (IMF d35ba310), QR_DIM=16, float32/float64. CPU only.
import numpy as np, json
def qr(A,f):
    N=16;R=A.astype(f).copy();Q=np.eye(N,dtype=f)
    for j in range(N-1):
        for i in range(N-1,j,-1):
            c=f(1);s=f(0);a=R[i-1,j];b=R[i,j]
            if abs(b)>f(1e-7):
                r=np.hypot(a,b);c=a/r;s=-b/r
            top=R[i-1].copy();bot=R[i].copy();R[i-1]=c*top-s*bot;R[i]=s*top+c*bot
            l=Q[:,i-1].copy();rt=Q[:,i].copy();Q[:,i-1]=c*l-s*rt;Q[:,i]=s*l+c*rt
    return Q,R
rng=np.random.default_rng(29);res={}
for f in (np.float64,np.float32):
    for scale in (1.0,1e-6,1e-8):
        rec=[];orth=[];low=[]
        for t in range(100):
            A=rng.standard_normal((16,16))*scale;Q,R=qr(A,f);Q=Q.astype(float);R=R.astype(float)
            rec.append(np.abs(Q@R-A.astype(f).astype(float)).max()/scale);orth.append(np.abs(Q.T@Q-np.eye(16)).max());low.append(np.abs(np.tril(R,-1)).max()/scale)
        res[f"{f.__name__},scale={scale:g}"]={"max_|QR-A|/scale":max(rec),"max_|Q^TQ-I|":max(orth),"max_|strict_lower(R)|/scale":max(low)}
print(json.dumps(res,indent=1));json.dump(res,open("exp29_givens_qr_port.result.json","w"),indent=1)
