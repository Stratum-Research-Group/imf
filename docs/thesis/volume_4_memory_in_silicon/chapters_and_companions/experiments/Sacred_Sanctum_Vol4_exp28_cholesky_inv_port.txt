# IVX-28: numpy port of fused_blackwell_bit_cholesky_inv.cu (IMF d35ba310), DIM=8. CPU only.
# 'seq' follows the kernel's arithmetic with each dependent value visible when needed.
# 'snap' is a HYPOTHETICAL schedule for the L^-1 phase in which, in each iteration j, every lane reads the
# values as they were at the start of that iteration (writes by other lanes in the same iteration not yet visible).
# It is not a measured GPU behaviour; it only shows how much the result depends on that visibility.
import numpy as np, json
def chol_inv(A,f,mode="seq"):
    D=8;S=A.astype(f).copy()
    for j in range(D):
        sm=f(0)
        for k in range(j): sm+=S[j,k]*S[j,k]
        d=S[j,j]-sm; S[j,j]=np.sqrt(d) if d>f(1e-6) else f(1e-3)
        ljj=S[j,j]
        for i in range(j+1,D):
            sm=f(0)
            for k in range(j): sm+=S[i,k]*S[j,k]
            S[i,j]=(S[i,j]-sm)/ljj
    # L^-1 phase: lane i handles row i, columns j=0..i, in place
    if mode=="seq":
        for i in range(D):
            for j in range(i+1):
                if i==j: S[i,j]=f(1)/S[i,i]
                else:
                    sm=f(0)
                    for k in range(j,i): sm+=S[i,k]*S[k,j]
                    S[i,j]=-sm/S[i,i]
    else:
        for j in range(D):
            snap=S.copy()
            for i in range(j,D):
                if i==j: S[i,j]=f(1)/snap[i,i]
                else:
                    sm=f(0)
                    for k in range(j,i): sm+=snap[i,k]*snap[k,j]
                    S[i,j]=-sm/snap[i,i]
    L=np.tril(S);return L.T@L
rng=np.random.default_rng(28);res={}
def spd(cond):
    Q,_=np.linalg.qr(rng.standard_normal((8,8)));ev=np.logspace(0,np.log10(cond),8);return (Q*ev)@Q.T
for cond in (1e1,1e3,1e5):
    for f in (np.float64,np.float32):
        e=[];r=[]
        for t in range(100):
            A=spd(cond);I=chol_inv(A,f);ref=np.linalg.inv(A)
            e.append(np.abs(I-ref).max()/np.abs(ref).max());r.append(np.abs(A@I-np.eye(8)).max())
        res[f"cond={cond:g},{f.__name__}"]={"max_rel_err_vs_inv":max(e),"max_|A.Inv-I|":max(r)}
snap=[];seq=[]
for t in range(100):
    A=spd(1e2);ref=np.linalg.inv(A);snap.append(np.abs(chol_inv(A,np.float64,"snap")-ref).max()/np.abs(ref).max());seq.append(np.abs(chol_inv(A,np.float64,"seq")-ref).max()/np.abs(ref).max())
res["hypothetical_snapshot_schedule_cond1e2_max_rel_err"]=max(snap);res["sequential_cond1e2_max_rel_err"]=max(seq)
# non-SPD input: indefinite matrix, no flag
M=rng.standard_normal((8,8));A=(M+M.T)/2;I=chol_inv(A,np.float32)
res["indefinite_A_min_eig"]=float(np.linalg.eigvalsh(A).min());res["indefinite_finite_output"]=bool(np.isfinite(I).all());res["indefinite_|A.Inv-I|_max"]=float(np.abs(A@I-np.eye(8)).max())
print(json.dumps(res,indent=1));json.dump(res,open("exp28_cholesky_inv_port.result.json","w"),indent=1)
