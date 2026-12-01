# IVX-33: numpy port of fused_blackwell_bit_causal_sdpa.cu (IMF d35ba310), operation counts, and the tolerance of tests/test_fused_blackwell_kernels.py::test_causal_sdpa_correctness. CPU only.
import numpy as np, json
def kernel(Q,K,V,leak=0,drop=False,scale=None):
    B,H,S,D=Q.shape;sc=1/np.sqrt(D) if scale is None else scale;out=np.zeros_like(Q)
    for b in range(B):
        for h in range(H):
            for q in range(S):
                hi=min(q+leak,S-1);idx=list(range(0,hi+1))
                if drop and q>0: idx=idx[:-1] if q>1 else idx
                s=(K[b,h,idx]@Q[b,h,q])*sc;m=s.max();e=np.exp(s-m)
                out[b,h,q]=(e[:,None]*V[b,h,idx]).sum(0)/e.sum()
    return out
def ref(Q,K,V):
    D=Q.shape[-1];S=Q.shape[2];s=np.einsum("bhqd,bhkd->bhqk",Q,K)/np.sqrt(D)
    s=np.where(np.tril(np.ones((S,S),bool)),s,-np.inf);s=s-s.max(-1,keepdims=True);e=np.exp(s);p=e/e.sum(-1,keepdims=True)
    return np.einsum("bhqk,bhkd->bhqd",p,V)
rng=np.random.default_rng(33);res={}
B,H,S,D=2,4,16,32
Q,K,V=[rng.standard_normal((B,H,S,D)) for _ in range(3)]
R=ref(Q,K,V);O=kernel(Q,K,V)
res["port_vs_reference_max_abs_diff_f64"]=float(np.abs(O-R).max())
metric=lambda o:float(np.linalg.norm(o-R)/(B*H*S*D))   # as in the test (line 253)
res["test_threshold"]=1e-4;res["test_threshold_as_L2_norm"]=1e-4*B*H*S*D
res["test_threshold_as_rms_per_element"]=1e-4*B*H*S*D/np.sqrt(B*H*S*D)
res["output_rms"]=float(np.sqrt((R**2).mean()))
for eps in (1e-3,6e-3,1e-2,5e-2):
    n=R+eps*rng.standard_normal(R.shape);res[f"noise_std_{eps}_test_metric"]=metric(n)
res["bug_leak_one_future_key_metric"]=metric(kernel(Q,K,V,leak=1))
res["bug_drop_newest_key_metric"]=metric(kernel(Q,K,V,drop=True))
res["bug_wrong_scale_1_over_D_metric"]=metric(kernel(Q,K,V,scale=1/D))
res["bug_scale_applied_with_5pct_error_metric"]=metric(kernel(Q,K,V,scale=1.05/np.sqrt(D)))
res["bug_scale_applied_with_1pct_error_metric"]=metric(kernel(Q,K,V,scale=1.01/np.sqrt(D)))
# source-level operation counts (not measured)
def counts(S,D):
    kern=S*(S+1)*D*D        # FMAs: each of D threads, per query q does 2*(q+1)*D FMAs for scores
    ideal=S*(S+1)*D          # FMAs: QK^T causal S(S+1)/2*D plus PV S(S+1)/2*D
    return kern,ideal,kern/ideal
for (s,d) in ((16,32),(256,64)):
    k,i,r=counts(s,d);res[f"fma_count_S{s}_D{d}_per_head"]={"kernel_scores_fma":k,"ideal_causal_fma":i,"ratio":r}
res["benchmark_shape_B4_H8_S256_D64_total_kernel_fma"]=4*8*counts(256,64)[0]
res["benchmark_gflops_formula_in_suite_flops"]=4*4*8*256*256*64
res["json_kernel_gpu_us"]=11916.72;res["doc_table_kernel_gpu_us"]=12100.94
res["json_gflops_check_(4BHS^2D/us)"]=4*4*8*256*256*64/11916.72/1e3
print(json.dumps(res,indent=1));json.dump(res,open("exp33_causal_sdpa_port.result.json","w"),indent=1)
