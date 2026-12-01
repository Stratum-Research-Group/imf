# IVX-30: numpy ports of fused_blackwell_bit_hessenberg.cu and fused_blackwell_bit_shifted_qr.cu (IMF d35ba310). 16x16, CPU only.
import numpy as np, json, warnings
warnings.filterwarnings("ignore")
def hess(A,f):
    N=16;H=A.astype(f).copy();Q=np.eye(N,dtype=f)
    for j in range(N-2):
        for i in range(N-1,j+1,-1):
            c=f(1);s=f(0);a=H[i-1,j];b=H[i,j]
            if abs(b)>f(1e-7): r=np.hypot(a,b);c=a/r;s=-b/r
            t=H[i-1].copy();u=H[i].copy();H[i-1]=c*t-s*u;H[i]=s*t+c*u
            l=H[:,i-1].copy();rt=H[:,i].copy();H[:,i-1]=c*l-s*rt;H[:,i]=s*l+c*rt
            l=Q[:,i-1].copy();rt=Q[:,i].copy();Q[:,i-1]=c*l-s*rt;Q[:,i]=s*l+c*rt
    return H,Q
def sqr(H0,f,iters=15):
    N=16;H=H0.astype(f).copy()
    for it in range(iters):
        for m in range(N-1,0,-1):
            d=(H[m-1,m-1]-H[m,m])/f(2);b2=H[m,m-1]*H[m-1,m];sg=f(1) if d>=0 else f(-1)
            s=H[m,m]-b2/(d+sg*np.sqrt(d*d+b2+f(1e-8)))
            for k in range(m):
                c=f(1);sn=f(0);a=H[k,k]-s;b=H[k+1,k]
                if abs(b)>f(1e-7): r=np.hypot(a,b);c=a/r;sn=-b/r
                t=H[k].copy();u=H[k+1].copy();H[k]=c*t-sn*u;H[k+1]=sn*t+c*u
                l=H[:,k].copy();rt=H[:,k+1].copy();H[:,k]=c*l-sn*rt;H[:,k+1]=sn*l+c*rt
    return H
rng=np.random.default_rng(30);res={}
# Hessenberg reduction
for f in (np.float64,np.float32):
    sim=[];orth=[];sub=[];eig=[]
    for t in range(100):
        A=rng.standard_normal((16,16));H,Q=hess(A,f);Hf=H.astype(float);Qf=Q.astype(float)
        sim.append(np.abs(Qf@Hf@Qf.T-A.astype(f).astype(float)).max());orth.append(np.abs(Qf.T@Qf-np.eye(16)).max())
        sub.append(np.abs(np.tril(Hf,-2)).max())
        e1=np.sort_complex(np.linalg.eigvals(A));e2=np.sort_complex(np.linalg.eigvals(Hf));eig.append(np.abs(e1-e2).max())
    res[f"hessenberg_{f.__name__}"]={"max_|QHQ^T-A|":max(sim),"max_|Q^TQ-I|":max(orth),"max_|below_subdiag|":max(sub),"max_eig_diff":max(eig)}
# Shifted QR: general Hessenberg input (mostly complex eigenvalue pairs)
for f in (np.float64,np.float32):
    nan=0;conv=0;n=100
    for t in range(n):
        H=np.triu(rng.standard_normal((16,16)),-1);S=sqr(H,f)
        if not np.isfinite(S).all(): nan+=1;continue
        conv+=int(np.abs(np.diag(S,-1)).max()<1e-3)
    res[f"shifted_qr_general_hessenberg_{f.__name__}"]={"trials":n,"outputs_with_nonfinite":nan,"finite_and_subdiag_below_1e-3":conv}
# symmetric tridiagonal (real spectrum)
for f in (np.float64,np.float32):
    err=[];sub=[];nf=0;simd=[]
    for t in range(100):
        d=rng.standard_normal(16);e=rng.standard_normal(15);T=np.diag(d)+np.diag(e,1)+np.diag(e,-1)
        S=sqr(T,f).astype(float)
        if not np.isfinite(S).all(): nf+=1;continue
        ev=np.sort(np.linalg.eigvalsh(T));err.append(np.abs(np.sort(np.diag(S))-ev).max());sub.append(np.abs(np.diag(S,-1)).max())
        simd.append(abs(np.trace(S)-np.trace(T)))
    res[f"shifted_qr_symmetric_tridiagonal_{f.__name__}"]={"trials":100,"nonfinite":nf,"median_max_diag_vs_eigvalsh":float(np.median(err)) if err else None,"median_max_subdiag":float(np.median(sub)) if sub else None,"max_trace_diff":float(max(simd)) if simd else None}
# single-step diagnostic: how many (iter,m) steps until first non-finite, float64
T=np.diag(rng.standard_normal(16))+np.diag(rng.standard_normal(15),1)+np.diag(rng.standard_normal(15),-1)
for it in (1,2,3,5,15):
    S=sqr(T,np.float64,it);res[f"tridiag_one_matrix_iters_{it}"]={"finite":bool(np.isfinite(S).all()),"max_abs":float(np.nanmax(np.abs(S))) if np.isfinite(S).any() else None}
# diagnostics
up=[];nf0=0
for t in range(100):
    d=rng.standard_normal(16);e=rng.standard_normal(15);T=np.diag(d)+np.diag(e,1)+np.diag(e,-1);S=sqr(T,np.float64)
    up.append(np.abs(np.triu(S,1)).max())
res["symmetric_tridiagonal_float64_max_|strict_upper|_after_15_iters_median"]=float(np.median(up))
neg=0
for t in range(100):
    H=np.triu(rng.standard_normal((16,16)),-1);m=15
    dd=(H[m-1,m-1]-H[m,m])/2;b2=H[m,m-1]*H[m-1,m];neg+=int(dd*dd+b2+1e-8<0)
res["general_hessenberg_first_shift_radicand_negative_count_of_100"]=neg
# symmetric tridiagonal, nonsymmetric-ordering-free check: sorted diag vs eigvalsh, median over trials of sum|diff|
res["imag_eig_out"]="always written as 0.0 by the kernel (line 108)"
print(json.dumps(res,indent=1));json.dump(res,open("exp30_hessenberg_shifted_qr_port.result.json","w"),indent=1)
