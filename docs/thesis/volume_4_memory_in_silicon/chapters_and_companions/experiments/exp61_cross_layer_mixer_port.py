import numpy as np, json
rng=np.random.default_rng(61)
f=np.float32
def sig(x):
    z=np.clip(x,-6,6);return f(0.5)+f(0.197)*z-f(0.004)*z**3
z=np.linspace(-20,20,400001).astype(f);a=sig(z)
res=dict(alpha_max=float(a.max()),alpha_argmax=float(z[a.argmax()]),alpha_min=float(a.min()),alpha_argmin=float(z[a.argmin()]),
 z_range_alpha_gt1=[float(z[a>1].min()),float(z[a>1].max())],z_range_alpha_lt0=[float(z[a<0].min()),float(z[a<0].max())],
 alpha_at_pm6=[float(sig(f(6))),float(sig(f(-6)))],alpha_at_pm20=[float(sig(f(20))),float(sig(f(-20)))])
# output effect: mixed outside [-1.5,1.5]? clamp after round
cv=np.array([-1.5,-0.5,0.5,1.5]);sv=cv.copy()
over=0;tot=0;chg=0
for c in cv:
    for s in sv:
        for zz in np.linspace(-8,8,1601):
            al=float(sig(f(zz)));m=al*c+(1-al)*s;tot+=1
            if m>1.5 or m<-1.5: over+=1
            # alpha clamped to [0,1] counterpart
            alc=min(max(al,0),1);mc=alc*c+(1-alc)*s
            if int(np.clip(np.round(m+1.5),0,3))!=int(np.clip(np.round(mc+1.5),0,3)): chg+=1
res['mixed_outside_range_cases']=over;res['cases']=tot;res['quantised_code_differs_from_clamped_alpha_cases']=chg
# launcher coverage
def covered(hidden_dim):
    wpt=hidden_dim//16;block=128 if wpt>128 else wpt
    return min(wpt,block)/wpt,wpt,block
for d in (1024,2048,4096,8192):
    c,w,b=covered(d);res[f'hidden{d}']=dict(words=w,block=b,fraction_words_written=c)
# arithmetic on paper config
d=4096;B=64;w=d//16;by=B*w*4*3+B*d*4*2  # tokens each read gate w,b (from L2/global) counted per block
res['paper_bytes_in_out_packed']=B*w*4*3;res['paper_gate_bytes_per_block']=d*8;res['paper_bytes_total_with_gate_per_block']=by
res['GBps_packed_only_at_1.42us']=B*w*4*3/1.42e-6/1e9;res['GBps_with_gate']=by/1.42e-6/1e9
res['repo_log_slerp_us_range']=[2.38,2.58]
json.dump(res,open('exp61_cross_layer_mixer_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
