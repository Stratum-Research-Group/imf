# IVX-26: numpy port of the gate arithmetic in fused_blackwell_bit_cross_attention_gate.cu (IMF d35ba310). CPU only, float64.
import numpy as np, json, itertools
sig=lambda x:1/(1+np.exp(-x))
def poly(x):
    z=np.clip(x,-6,6);return 0.5+0.197*z-0.004*z**3
xs=np.linspace(-12,12,24001);err=np.abs(poly(xs)-sig(xs))
res={"poly_max_abs_err_on_[-12,12]":float(err.max()),"argmax_x":float(xs[err.argmax()]),
 "poly_value_at_6":float(poly(6.0)),"sigmoid_at_6":float(sig(6.0)),"poly_value_at_-6":float(poly(-6.0)),
 "max_err_on_[-2,2]":float(np.abs(poly(np.linspace(-2,2,4001))-sig(np.linspace(-2,2,4001))).max()),
 "polynomial_terms":"x^0, x^1, x^3 (degree 3, odd part)"}
# gate range given q_accum in [-24,24] (16 values of -1.5..+1.5), *0.1, plus bias in {-1,0,1}
res["q_accum_bounds"]=[-24.0,24.0]
res["gate_range_bias0"]=[float(poly(-2.4)),float(poly(2.4))]
# output quantisation: combined = g*kv + (1-g)*q, round(combined+1.5) clipped to 0..3
rng=np.random.default_rng(26);n=0;same_as_q=0;same_as_kv=0
for _ in range(20000):
    q=rng.integers(0,4,16);kv=rng.integers(0,4,16);qv=q-1.5;kvv=kv-1.5
    g=poly(qv.sum()*0.1+rng.uniform(-1,1))
    out=np.clip(np.round(g*kvv+(1-g)*qv+1.5),0,3).astype(int)
    n+=1;same_as_q+=int((out==q).all());same_as_kv+=int((out==kv).all())
res["trials"]=n;res["out_equals_q_all16"]=same_as_q;res["out_equals_kv_all16"]=same_as_kv
print(json.dumps(res,indent=1));json.dump(res,open("exp26_cross_attention_gate_port.result.json","w"),indent=1)
