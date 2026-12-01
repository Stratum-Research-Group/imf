import numpy as np, json
f=np.float32
def gelu(x): x=x.astype(f);return f(0.5)*x*(f(1)+np.tanh(f(0.79788456)*(x+f(0.044715)*x*x*x)))
x=np.linspace(-10,10,2000001).astype(f)
g=gelu(x);bit0=np.abs(g)>f(0.5);bit1=g>0
code=(bit1.astype(int)<<1)|bit0.astype(int)  # sign<<1 | mag
res=dict(code_counts={str(k):int((code==k).sum()) for k in range(4)})
res['code_sign0_mag1_reachable']=int(((~bit1)&bit0).sum())
res['bit1_equals_x_gt_0_mismatches']=int((bit1!=(x>0)).sum())
xs=float(x[bit0&(x>0)].min());res['mag_threshold_x_star']=xs
res['bit0_equals_x_gt_xstar_mismatches']=int((bit0!=(x>=f(xs))).sum())
res['gelu_min']=float(g.min());res['gelu_min_abs_lt_half']=bool(abs(g.min())<0.5)
# ballot packing: tail handling
N=70;v=np.concatenate([np.linspace(-2,2,N),np.zeros(26)]).astype(f)
res['tail_words']=(N+31)//32
# throughput bounds
claim=2.14e11
res['claim_in_GBps']=claim*4/1e9;res['claim_in_out_GBps']=claim*(4+0.25)/1e9
res['ratio_in_to_448']=claim*4/448e9;res['ratio_in_out_to_448']=claim*4.25/448e9
res['max_activations_per_s_at_448']=448e9/4.25
res['claim_tiles_per_s']=claim/32;res['implied_ns_per_tile_throughput']=32/claim*1e9
res['claim_latency_ns']=2.8;res['concurrent_tiles_implied']=2.8e-9*claim/32
res['compression']=128/8
json.dump(res,open('exp59_activations_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
