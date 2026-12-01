# IVX-17: numpy port of fused_blackwell_bit_polar_svd.cu (IMF d35ba310), float32 and float64, CPU only.
import numpy as np, json
def svd(A,sweeps,f):
    A=A.astype(f).copy();N=16;V=np.eye(N,dtype=f)
    for s in range(sweeps):
        for p in range(N-1):
            for q in range(p+1,N):
                a=np.sum(A[:,p]*A[:,p]);b=np.sum(A[:,q]*A[:,q]);c=np.sum(A[:,p]*A[:,q])
                if abs(c)>f(1e-7):
                    z=(b-a)/(f(2)*c)
                    t=f(1)/(z+np.sqrt(f(1)+z*z)) if z>=0 else f(-1)/(-z+np.sqrt(f(1)+z*z))
                    cs=f(1)/np.sqrt(f(1)+t*t);sn=cs*t
                    ap=A[:,p].copy();aq=A[:,q].copy();A[:,p]=cs*ap-sn*aq;A[:,q]=sn*ap+cs*aq
                    vp=V[:,p].copy();vq=V[:,q].copy();V[:,p]=cs*vp-sn*vq;V[:,q]=sn*vp+cs*vq
    S=np.sqrt(np.sum(A*A,axis=0));U=np.where(S>f(1e-7),A/np.where(S>f(1e-7),S,1),0)
    return U,S,V
rng=np.random.default_rng(17);res={}
for f in (np.float64,np.float32):
    for sw in (3,5,8):
        er=[];ou=[];sv=[]
        for t in range(100):
            A=rng.standard_normal((16,16));U,S,V=svd(A,sw,f)
            er.append(np.abs(U.astype(float)*S.astype(float)@V.astype(float).T-A).max())
            sv.append(np.abs(np.sort(S.astype(float))[::-1]-np.linalg.svd(A,compute_uv=False)).max())
            ou.append(np.abs(U.astype(float).T@U.astype(float)-np.eye(16)).max())
        res[f"{f.__name__}_sweeps{sw}"]={"max_recon_err":max(er),"max_sv_err":max(sv),"max_U_orth_err":max(ou)}
# rank-deficient: rank 8
B=rng.standard_normal((16,8))@rng.standard_normal((8,16));U,S,V=svd(B,5,np.float32)
res["rank8_float32_sweeps5"]={"num_S_below_1e-4":int((S<1e-4).sum()),"U_orth_err":float(np.abs(U.astype(float).T@U.astype(float)-np.eye(16)).max())}
# polar factor availability: kernel never forms H = V S V^T
res["note"]="kernel outputs U,S,V only; polar factors (Q=U V^T, H=V S V^T) are not formed in the file"
print(json.dumps(res,indent=1));json.dump(res,open("exp17_polar_svd_port.result.json","w"),indent=1)
