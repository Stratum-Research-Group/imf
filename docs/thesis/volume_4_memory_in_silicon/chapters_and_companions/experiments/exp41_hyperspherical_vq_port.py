# IVX-41: numpy port of fused_blackwell_bit_hyperspherical_vq.cu (IMF d35ba310): argmax of x_hat.c_k with and without codeword normalisation, degenerate inputs, and issue/traffic arithmetic on paper_533's throughput. CPU only; float32.
import numpy as np, json
f=np.float32
rng=np.random.default_rng(41);D=128;K=256;B=4000
def kern(X,C):
    n=np.sqrt((X.astype(f)**2).sum(1,dtype=f)+f(1e-8));Xh=X/ (n[:,None]) if False else X*(f(1)/np.sqrt((X**2).sum(1,dtype=f)+f(1e-8)))[:,None]
    S=(Xh.astype(f)@C.T.astype(f));return S.argmax(1)  # first maximum, as the strict > test keeps the earliest
def true_cos(X,C):
    Xn=X/np.linalg.norm(X,axis=1,keepdims=True);Cn=C/np.linalg.norm(C,axis=1,keepdims=True);return (Xn@Cn.T).argmax(1)
res={}
X=rng.standard_normal((B,D)).astype(f)
base=rng.standard_normal((K,D)).astype(f)
unit=(base/np.linalg.norm(base,axis=1,keepdims=True)).astype(f)
res["agreement_with_cosine_unit_norm_codebook"]=float((kern(X,unit)==true_cos(X,unit)).mean())
for s in (0.05,0.1,0.3,0.5):
    sc=np.exp(rng.standard_normal(K)*s).astype(f);C=(unit*sc[:,None]).astype(f)
    res[f"agreement_with_cosine_lognormal_norm_sigma_{s}"]=float((kern(X,C)==true_cos(X,C)).mean())
# raw gaussian codebook (norms ~ sqrt(128)=11.3, spread ~ 1/sqrt(2*128)=6%)
C=base;res["agreement_raw_gaussian_codebook"]=float((kern(X,C)==true_cos(X,C)).mean())
res["raw_gaussian_codebook_norm_min_max"]=[float(np.linalg.norm(C,axis=1).min()),float(np.linalg.norm(C,axis=1).max())]
# a codebook after plain k-means style averaging has shorter norms for broad clusters: illustrate with mean of m unit vectors
for m in (1,2,4,8):
    C=np.stack([unit[rng.integers(0,K,m)].mean(0) for _ in range(K)]).astype(f)
    nn=np.linalg.norm(C,axis=1);res[f"mean_of_{m}_unit_vectors_codebook_norm_mean"]=float(nn.mean());res[f"agreement_mean_of_{m}_codebook"]=float((kern(X,C)==true_cos(X,C)).mean())
# degenerate inputs
z=np.zeros((1,D),f);res["zero_input_index"]=int(kern(z,unit)[0])
big=(rng.standard_normal((1,D))*1e20).astype(f)
with np.errstate(over="ignore"):
    sq=(big**2).sum(1,dtype=f);res["input_scale_1e20_sumsq_is_inf"]=bool(np.isinf(sq[0]))
    res["input_scale_1e20_index_vs_cos"]=[int(kern(big,unit)[0]),int(true_cos(big.astype(np.float64),unit)[0])]
# arithmetic on the paper figures
tps=[1.52e7,1.538e7,1.54e7];res["paper_throughput_variants_tokens_per_s"]=tps;res["0.065us_implies_tokens_per_s"]=1/0.065e-6
res["spread_of_variants_pct"]=(max(tps)-min(tps))/min(tps)*100
fma=K*D;res["fma_per_vector"]=fma
sh=K*6+6;res["shuffles_per_vector_(5 reduce + 1 broadcast per codeword, +6 for norm)"]=sh
SM=36;clk=2.572e9
res["shuffle_bound_vectors_per_s_if_1_warp_shuffle_per_clk_per_SM_(assumption)"]=SM*clk/sh
res["claimed_over_shuffle_bound"]=1.54e7/(SM*clk/sh)
res["codebook_bytes_read_per_vector"]=K*D*4
res["L1_like_traffic_TB_per_s_at_1.54e7_vectors_per_s"]=1.54e7*K*D*4/1e12
res["assumed_L1_bandwidth_TB_per_s_128B_clk_SM"]=128*SM*clk/1e12
print(json.dumps(res,indent=1));json.dump(res,open("exp41_hyperspherical_vq_port.result.json","w"),indent=1)
