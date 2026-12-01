# IVX-39: numpy port of fused_blackwell_bit_glru.cu (IMF d35ba310): sigmoid polynomial degree and range, stationary variance vs the paper's "unit-variance" claim, negative lambda, output level use, lane-utilisation bound on paper_516 TFLOPS, 32-bit offset limit. CPU only.
import numpy as np, json
res={}
def sig(z):
    z=np.clip(z,-6,6);return 0.5+0.197*z-0.004*z**3
levels=np.array([0,1,2,3])-1.5
res["gate_values_reachable"]=levels.tolist()
res["sigmoid_poly_at_reachable_gates"]=sig(levels).tolist()
res["true_sigmoid_at_reachable_gates"]=(1/(1+np.exp(-levels))).tolist()
res["polynomial_degree_in_source"]=3
# stationary variance of h vs variance of u, port with random 2-bit inputs
rng=np.random.default_rng(39)
T=200000;D=128
def run(lam,T=20000,D=128,seed=0):
    r=np.random.default_rng(seed)
    x=r.integers(0,4,(T,D))-1.5;g=r.integers(0,4,(T,D))-1.5
    u=x*sig(g);h=np.zeros(D);H=np.empty((T,D))
    for t in range(T):
        h=lam*h+(1-np.abs(lam))*u[t];H[t]=h
    q=np.clip(np.round(H+1.5),0,3).astype(int)
    return u,H,q
out={}
for lam in (0.5,0.9,0.99,-0.9):
    lamv=np.full(128,lam);u,H,q=run(lamv)
    Hs=H[2000:]
    th=(1-abs(lam))**2/(1-lam**2)*u.var()
    out[str(lam)]={"var_u":float(u.var()),"var_h_measured":float(Hs.var()),"var_h_theory_(1-|l|)^2/(1-l^2)*var_u":float(th),"ratio_h_over_u":float(Hs.var()/u.var()),
      "output_level_fractions":[float((q[2000:]==k).mean()) for k in range(4)],"h_min":float(Hs.min()),"h_max":float(Hs.max())}
res["by_lambda"]=out
# lag-1 autocorrelation sign for negative lambda
u,H,q=run(np.full(128,-0.9));res["lambda_-0.9_lag1_autocorr_of_h"]=float(np.corrcoef(H[2000:-1,0],H[2001:,0])[0,1])
# variance-preserving alternative: scale sqrt(1-l^2)
res["variance_preserving_scale_sqrt(1-l^2)_vs_(1-|l|)_at_lam_0.9"]=[float(np.sqrt(1-0.81)),0.1]
# lane-utilisation bound on paper_516
peak=23.70;lanes=8/32
res["block_threads"]=8;res["max_lane_fraction_of_a_warp"]=lanes
res["fp32_peak_TFLOPS_card"]=peak;res["bound_TFLOPS_if_every_warp_is_one_8_thread_block"]=peak*lanes
res["paper_TFLOPS"]=15.24;res["paper_over_bound"]=15.24/(peak*lanes)
# paper arithmetic: flops per step implied
res["implied_flops_per_step_at_0.11us_and_15.24TFLOPS"]=15.24e12*0.11e-6
# 32-bit offset
words=8
res["batch_at_which_b*(seq*8)_exceeds_2^31_for_seq_65536"]=int(np.ceil(2**31/(65536*words)))
res["seq_at_which_t*8_alone_exceeds_2^31"]=int(np.ceil(2**31/words))
# per-thread loads of lambda per step
res["lambda_loads_per_thread_per_step_in_source"]=16
res["distinct_gate_factor_values"]=4
print(json.dumps(res,indent=1));json.dump(res,open("exp39_glru_port.result.json","w"),indent=1)
