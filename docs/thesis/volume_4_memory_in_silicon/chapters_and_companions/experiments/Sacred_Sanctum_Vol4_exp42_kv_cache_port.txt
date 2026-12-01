# IVX-42: numpy port of fused_blackwell_bit_kv_cache.cu (IMF d35ba310): 1-bit sign quantise / dequantise, reconstruction error with the paper's per-vector scale and with one global scale, attention-output fidelity on synthetic Gaussians, and arithmetic on paper_456's table. CPU only.
import numpy as np, json
rng=np.random.default_rng(42);res={}
def quant(x):  # line 31: val>=0 -> bit set
    return x>=0
def dequant(bits,s): return np.where(bits,s,-s)
# edge cases
res["minus_zero_bit"]=bool(quant(np.array([-0.0]))[0]);res["nan_bit"]=bool(quant(np.array([np.nan]))[0])
# 1) reconstruction, gaussian vectors D=128
X=rng.standard_normal((20000,128))
s_vec=np.abs(X).mean(1,keepdims=True)
R=dequant(quant(X),s_vec)
res["gauss_relative_mse_per_vector_scale"]=float(((X-R)**2).sum()/ (X**2).sum())
res["gauss_cosine_per_vector_scale"]=float((X*R).sum()/np.sqrt((X**2).sum()*(R**2).sum()))
res["theory_rel_mse_1-2/pi"]=1-2/np.pi;res["theory_cosine_sqrt(2/pi)"]=float(np.sqrt(2/np.pi))
for g in (0.5,1.0,2.0):
    Rg=dequant(quant(X),g);res[f"gauss_relative_mse_global_scale_{g}_(sigma=1)"]=float(((X-Rg)**2).sum()/(X**2).sum())
# heavy tail (student t, df=3), per-vector scale
T=rng.standard_t(3,(20000,128));sT=np.abs(T).mean(1,keepdims=True);RT=dequant(quant(T),sT)
res["student_t3_relative_mse_per_vector_scale"]=float(((T-RT)**2).sum()/(T**2).sum())
# 2) attention fidelity, N=1024 keys, D=128, queries 256, per-vector scale for K and V
N=1024;Q=rng.standard_normal((256,128));K=rng.standard_normal((N,128));V=rng.standard_normal((N,128))
def attn(Q,K,V):
    S=Q@K.T/np.sqrt(128);S-=S.max(1,keepdims=True);P=np.exp(S);P/=P.sum(1,keepdims=True);return P@V,P
O,P=attn(Q,K,V)
def qd(A): s=np.abs(A).mean(1,keepdims=True);return dequant(quant(A),s)
Ok,Pk=attn(Q,qd(K),V);Ov,_=attn(Q,K,qd(V));Ob,Pb=attn(Q,qd(K),qd(V))
rel=lambda A,B:float(np.linalg.norm(A-B)/np.linalg.norm(A))
res["attn_rel_err_keys_quantised_only"]=rel(O,Ok);res["attn_rel_err_values_quantised_only"]=rel(O,Ov);res["attn_rel_err_both"]=rel(O,Ob)
res["attn_top1_key_agreement_keys_quantised"]=float((P.argmax(1)==Pk.argmax(1)).mean())
res["attn_note"]="random Gaussian q,k,v: attention is nearly flat, which makes this a weak test; not a statement about a trained model"
# 3) paper_456 arithmetic
N_=131072;D=128;L=32
per_head=2*N_*D*2*L
res["fp16_kv_bytes_per_kv_head_at_N131072_D128_L32"]=per_head
res["heads_implied_by_16.38GB"]=16.38e9/per_head;res["bytes_at_8_heads_GB"]=8*per_head/1e9
res["table_ratios_(fp8,int4,1bit)_over_fp16"]=[8.19/16.38,4.10/16.38,1.02/16.38]
res["packed_bytes_per_128d_vector"]=16;res["fp16_bytes_per_128d_vector"]=256
res["compression_if_one_fp16_scale_per_vector_stored"]=256/(16+2)
res["dequant_bw_claims_GB_s"]={"fp8":840,"int4":1240,"1bit":2410};res["card_memory_bandwidth_GB_s"]=448
res["claims_over_card_bandwidth"]={k:v/448 for k,v in {"fp8":840,"int4":1240,"1bit":2410}.items()}
res["fp16_output_bytes_per_packed_byte_(line_61)"]=16
res["if_2410_counts_packed_bytes_read_output_write_GB_s"]=2410*16
res["tokens_at_which_token_idx*head_dim_overflows_int32_(D=128)"]=2**31//128
print(json.dumps(res,indent=1));json.dump(res,open("exp42_kv_cache_port.result.json","w"),indent=1)
