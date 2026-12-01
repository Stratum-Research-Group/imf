# IVX-34: lane-level numpy port of fused_blackwell_bit_gated_delta_net.cu (IMF d35ba310), update loop lines 77-81, vs the delta rule in its header (line 6). CPU only.
import numpy as np, json
N=16
def run(K,V,beta,fixed=False):
    T=len(K);S=np.zeros((N,N));out=np.zeros((T,N))
    for t in range(T):
        k=K[t];pred=S@k;out[t]=pred
        err=np.zeros(32);err[:N]=V[t]-pred
        for lane in range(32):
            for i in range(N*N//32):
                idx=lane+32*i;r=idx//N;c=idx%N
                S[r,c]+=beta[t]*(err[r] if fixed else err[lane])*k[c]
    return out,S
def ref(K,V,beta):
    T=len(K);S=np.zeros((N,N));out=np.zeros((T,N))
    for t in range(T):
        pred=S@K[t];out[t]=pred;S+=beta[t]*np.outer(V[t]-pred,K[t])
    return out,S
rng=np.random.default_rng(34);res={}
lut=np.array([-0.25,-0.25/3,0.25/3,0.25])   # chosen table; extremes give |k|^2 = 1 exactly
T=64
sym=rng.choice([0,3],size=(T,N));K=lut[sym];V=rng.standard_normal((T,N));beta=np.full(T,0.5)
o,S=run(K,V,beta);ro,RS=ref(K,V,beta);fo,FS=run(K,V,beta,True)
res["table_norm_sq_per_key"]=float((K**2).sum(1).mean())
res["kernel_vs_reference_max_abs_output_diff"]=float(np.abs(o-ro).max())
res["kernel_vs_reference_max_abs_state_diff"]=float(np.abs(S-RS).max())
res["kernel_state_odd_rows_max_abs"]=float(np.abs(S[1::2]).max())
res["kernel_state_even_rows_max_abs"]=float(np.abs(S[0::2]).max())
res["reference_state_odd_rows_max_abs"]=float(np.abs(RS[1::2]).max())
res["kernel_output_odd_lanes_max_abs_all_steps"]=float(np.abs(o[:,1::2]).max())
res["fixed_update_(err[r])_vs_reference_max_abs_output_diff"]=float(np.abs(fo-ro).max())
res["fixed_update_vs_reference_max_abs_state_diff"]=float(np.abs(FS-RS).max())
# repeated association: same (k,v) every step, 30 steps
k0=K[0];v0=rng.standard_normal(N);Kr=np.tile(k0,(30,1));Vr=np.tile(v0,(30,1));br=np.full(30,0.5)
o2,_=run(Kr,Vr,br);r2,_=ref(Kr,Vr,br)
res["repeat_30_steps_readout_error_norm_kernel"]=float(np.linalg.norm(o2[-1]-v0))
res["repeat_30_steps_readout_error_norm_reference_delta_rule"]=float(np.linalg.norm(r2[-1]-v0))
res["repeat_initial_error_norm"]=float(np.linalg.norm(v0))
# stability of the delta rule itself vs |k|^2*beta (reference)
for scale in (1.0,4.0):
    Ks=K*scale
    r3,_=ref(Ks,V,beta);res[f"reference_delta_rule_key_scale_{scale}_(beta*|k|^2={0.5*scale*scale})_max_abs_output_t63"]=float(np.abs(r3[-1]).max())
# update index map: which rows does lane l write, and with which lane's error
rows_updated=sorted({(lane+32*i)//N for lane in range(16) for i in range(N*N//32)})
res["rows_updated_by_lanes_0_to_15"]=rows_updated
res["rows_updated_by_lanes_16_to_31_use_err_lane_(always zero)"]=sorted({(lane+32*i)//N for lane in range(16,32) for i in range(N*N//32)})
print(json.dumps(res,indent=1));json.dump(res,open("exp34_gated_delta_net_port.result.json","w"),indent=1)
