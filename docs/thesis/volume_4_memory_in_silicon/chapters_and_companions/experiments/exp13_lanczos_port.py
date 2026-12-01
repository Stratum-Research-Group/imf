# IVX-13: numpy port of fused_blackwell_bit_lanczos.cu (IMF d35ba310). CPU only.
import numpy as np, json
def lanczos(A,v0,steps,dt):
    A=A.astype(dt); N=16; V=np.zeros((9,N),dt); al=np.zeros(8,dt); be=np.zeros(8,dt)
    n=np.sqrt(np.sum(v0.astype(dt)**2)); n=dt(1) if n<dt(1e-8) else n
    V[0]=v0.astype(dt)/n
    for j in range(min(steps,8)):
        w=A@V[j]; a=np.sum(V[j]*w); al[j]=a
        w=w-a*V[j]
        if j>0: w=w-be[j-1]*V[j-1]
        for k in range(j+1):
            p=np.sum(V[k]*w); w=w-p*V[k]
        b=np.sqrt(np.sum(w*w)); be[j]=b
        V[j+1]= w/b if b>dt(1e-7) else 0
    return al,be,V
rng=np.random.default_rng(13); res={}
for dt in (np.float64,np.float32):
    errs=[];orth=[];ext=[]
    for t in range(200):
        M=rng.standard_normal((16,16)); A=(M+M.T)/2; v=rng.standard_normal(16)
        al,be,V=lanczos(A,v,8,dt)
        T=np.diag(al.astype(float))+np.diag(be[:7].astype(float),1)+np.diag(be[:7].astype(float),-1)
        Vk=V[:8].astype(float); orth.append(np.abs(Vk@Vk.T-np.eye(8)).max())
        errs.append(np.abs(Vk@A.astype(float)@Vk.T-T).max())
        ev=np.linalg.eigvalsh(A); te=np.linalg.eigvalsh(T)
        ext.append((abs(te[-1]-ev[-1]),abs(te[0]-ev[0])))
    ext=np.array(ext)
    res[dt.__name__]={"max_orth_err":max(orth),"max_|V^TAV-T|":max(errs),
      "median_top_eig_err_8steps":float(np.median(ext[:,0])),"median_bottom_eig_err_8steps":float(np.median(ext[:,1])),"max_top_eig_err":float(ext[:,0].max())}
# nonsymmetric A (kernel has no symmetry check)
M=rng.standard_normal((16,16)); al,be,V=lanczos(M,rng.standard_normal(16),8,np.float64)
Vk=V[:8]; res["nonsym_|V^TAV-T|_max"]=float(np.abs(Vk@M@Vk.T-(np.diag(al)+np.diag(be[:7],1)+np.diag(be[:7],-1))).max())
# zero v0
al,be,V=lanczos(np.eye(16),np.zeros(16),8,np.float32); res["zero_v0_alpha"]=al.tolist();res["zero_v0_beta"]=be.tolist()
# breakdown: A=I
al,be,V=lanczos(np.eye(16),rng.standard_normal(16),8,np.float64); res["identity_beta"]=be.tolist()
# static float count per thread
res["static_float_array_elems"]=256+9*16+8+8+16
print(json.dumps(res,indent=1))
json.dump(res,open("exp13_lanczos_port.result.json","w"),indent=1)
