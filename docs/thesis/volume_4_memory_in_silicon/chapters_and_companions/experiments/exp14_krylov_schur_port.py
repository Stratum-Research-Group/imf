# IVX-14: numpy port of fused_blackwell_bit_krylov_schur.cu (IMF d35ba310), float64, CPU only.
import numpy as np, json
def kernel(A,v0,iters):
    N=16;K=8;V=np.zeros((K+1,N));al=np.zeros(K);be=np.zeros(K)
    n=np.linalg.norm(v0); n=1.0 if n<1e-8 else n; V[0]=v0/n
    for it in range(iters):
        for j in range(K):
            w=A@V[j];a=V[j]@w;al[j]=a;w=w-a*V[j]
            if j>0:w=w-be[j-1]*V[j-1]
            for k in range(j+1): w=w-(V[k]@w)*V[k]
            b=np.linalg.norm(w);be[j]=b;V[j+1]=w/b if b>1e-7 else 0
    return al[:4].copy(),V[:4].copy()
rng=np.random.default_rng(14);res={}
same=[];top_gap=[];resid=[]
for t in range(200):
    M=rng.standard_normal((16,16));A=(M+M.T)/2;v=rng.standard_normal(16)
    a1,V1=kernel(A,v,1);a5,V5=kernel(A,v,5)
    same.append(max(np.abs(a1-a5).max(),np.abs(V1-V5).max()))
    ev=np.linalg.eigvalsh(A)
    top_gap.append(np.abs(np.sort(a1)[::-1]-ev[::-1][:4]).max())
    # residual of first output vector as eigenvector
    x=V1[0];resid.append(np.linalg.norm(A@x-(x@A@x)*x))
res["max_diff_iter1_vs_iter5"]=float(max(same))
res["median_max_abs_gap_alpha_vs_top4_eig"]=float(np.median(top_gap))
res["median_residual_of_output_vec0"]=float(np.median(resid))
res["min_residual_of_output_vec0"]=float(np.min(resid))
print(json.dumps(res,indent=1));json.dump(res,open("exp14_krylov_schur_port.result.json","w"),indent=1)
