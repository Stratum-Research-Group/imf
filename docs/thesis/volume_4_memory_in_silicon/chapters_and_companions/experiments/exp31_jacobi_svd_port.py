# IVX-31: numpy port of fused_blackwell_bit_jacobi_svd.cu (IMF d35ba310). 16x16, CPU only.
import numpy as np, json
def jac(A,f,sweeps=5):
    N=16;A=A.astype(f).copy();V=np.eye(N,dtype=f)
    for sw in range(sweeps):
        for p in range(N-1):
            for q in range(p+1,N):
                pp=f(np.sum(A[:,p]*A[:,p]));qq=f(np.sum(A[:,q]*A[:,q]));pq=f(np.sum(A[:,p]*A[:,q]))
                if abs(pq)>f(1e-6):
                    tau=(qq-pp)/(f(2)*pq)
                    t=f(1)/(tau+np.hypot(f(1),tau)) if tau>=0 else f(-1)/(-tau+np.hypot(f(1),tau))
                    c=f(1)/np.hypot(f(1),t);s=t*c
                    ap=A[:,p].copy();aq=A[:,q].copy();A[:,p]=c*ap-s*aq;A[:,q]=s*ap+c*aq
                    vp=V[:,p].copy();vq=V[:,q].copy();V[:,p]=c*vp-s*vq;V[:,q]=s*vp+c*vq
    sig=np.sqrt((A*A).sum(0));inv=np.where(sig>f(1e-6),f(1)/np.maximum(sig,f(1e-30)),f(0)).astype(f)
    return A*inv,sig,V
rng=np.random.default_rng(31);res={}
def stats(gen,f,sweeps=5,n=100):
    rec=[];ort=[];orth_off=[];sv=[];vo=[]
    for _ in range(n):
        A=gen();U,S,V=jac(A,f,sweeps);U=U.astype(float);S=S.astype(float);V=V.astype(float);A0=A.astype(f).astype(float)
        rec.append(np.abs(U@np.diag(S)@V.T-A0).max());vo.append(np.abs(V.T@V-np.eye(16)).max())
        G=(U*S)*0;Ac=U*S;g=Ac.T@Ac;orth_off.append(np.abs(g-np.diag(np.diag(g))).max()/max(np.abs(np.diag(g)).max(),1e-300))
        ref=np.linalg.svd(A0,compute_uv=False);sv.append(np.abs(np.sort(S)[::-1]-ref).max()/ref.max())
    return {"max_|U S V^T - A|":max(rec),"max_|V^TV-I|":max(vo),"max_rel_offdiag_of_A^TA_after":max(orth_off),"max_rel_sv_err_vs_reference":max(sv)}
g=lambda: rng.standard_normal((16,16))
for f in (np.float64,np.float32):
    res[f"gaussian_{f.__name__}_5sweeps"]=stats(g,f)
res["gaussian_float64_10sweeps_(not in kernel, diagnostic)"]=stats(g,np.float64,10)
# U orthogonality
for f in (np.float64,np.float32):
    uo=[]
    for _ in range(100):
        U,S,V=jac(g(),f);U=U.astype(float);uo.append(np.abs(U.T@U-np.eye(16)).max())
    res[f"U^TU-I_max_{f.__name__}"]=max(uo)
# U orthogonality distribution, float64: 5 sweeps (kernel) vs 10 and 15 sweeps (diagnostic)
for sw in (5,10,15):
    uo=[]
    for _ in range(100):
        U,S,V=jac(g(),np.float64,sw);U=U.astype(float);uo.append(np.abs(U.T@U-np.eye(16)).max())
    res[f"U^TU-I_float64_{sw}sweeps"]={"median":float(np.median(uo)),"max":float(max(uo)),"count_over_1e-3_of_100":int(sum(x>1e-3 for x in uo))}
# ill-conditioned: singular values 1..1e-4 and scale tests
def cond(k):
    def h():
        Q1,_=np.linalg.qr(rng.standard_normal((16,16)));Q2,_=np.linalg.qr(rng.standard_normal((16,16)))
        return Q1@np.diag(np.logspace(0,-k,16))@Q2.T
    return h
for k in (2,4,6):
    res[f"cond_1e{k}_float32"]=stats(cond(k),np.float32)
for sc in (1e-2,1e-3,1e-4):
    res[f"scale_{sc}_float32"]=stats(lambda:g()*sc,np.float32)
# rank-deficient: U zero columns
A=g();A[:,5]=0;U,S,V=jac(A,np.float64)
res["zero_column_input_float64"]={"min_sigma":float(S.min()),"U_col_norms_min":float(np.linalg.norm(U,axis=0).min())}
# sorted?
U,S,V=jac(g(),np.float64);res["sigma_sorted_descending_example"]=bool(np.all(np.diff(S)<=0))
print(json.dumps(res,indent=1));json.dump(res,open("exp31_jacobi_svd_port.result.json","w"),indent=1)
