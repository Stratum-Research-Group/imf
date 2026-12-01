# IVX-44: numpy port of fused_blackwell_bit_gated_rmsnorm.cu (IMF d35ba310): per-warp sum of squares in a multi-warp block (hidden_dim > 512), the cubic gate beyond |z|=4, output level use, arithmetic on paper_498's table. CPU only; float64 unless noted.
import numpy as np, json
rng=np.random.default_rng(44);res={}
def sigp(x):
    z=np.clip(x,-6,6);return 0.5+0.197*z-0.004*z**3
def kernel(x2,r2,gamma,bias,eps,d):
    # x2,r2 integer codes 0..3 per channel; block = max(d/16,32) threads; each warp reduces ONLY its own 32 words (lines 53-56)
    wpt=d//16;xv=x2-1.5;rv=r2-1.5;s=xv+rv
    out=np.zeros(d);scale_used=np.zeros(d)
    nwarps=(max(wpt,32)+31)//32
    for w in range(nwarps):
        lo=w*32*16;hi=min((w+1)*32*16,d)
        if lo>=d: break
        ss=(s[lo:hi]**2).sum()                       # sum over this warp's words only
        sc=1/np.sqrt(ss/d+eps)                       # divided by hidden_dim (line 58)
        scale_used[lo:hi]=sc
        nv=s[lo:hi]*sc*gamma[lo:hi]
        g=sigp(nv+bias[lo:hi]);out[lo:hi]=np.clip(np.round(nv*g+1.5),0,3)
    return out,scale_used
def correct(x2,r2,gamma,bias,eps,d):
    s=(x2-1.5)+(r2-1.5);sc=1/np.sqrt((s**2).mean()+eps);nv=s*sc*gamma;g=sigp(nv+bias);return np.clip(np.round(nv*g+1.5),0,3),sc
for d in (256,512,1024,4096):
    N=300;mism=[];ratio=[]
    for _ in range(N):
        x2=rng.integers(0,4,d).astype(float);r2=rng.integers(0,4,d).astype(float);ga=np.ones(d);bi=np.zeros(d)
        o,su=kernel(x2,r2,ga,bi,1e-6,d);c,sc=correct(x2,r2,ga,bi,1e-6,d)
        mism.append((o!=c).mean());ratio.append(su.mean()/sc)
    res[f"d_{d}_fraction_of_output_codes_differing_from_correct"]=float(np.mean(mism))
    res[f"d_{d}_mean_scale_used_over_correct_scale"]=float(np.mean(ratio))
    res[f"d_{d}_warps_in_block"]=max(d//16,32)//32
# theory for one-warp-of-W: scale ratio sqrt(W)
res["theory_scale_ratio_for_d4096_(8 warps)_sqrt(8)"]=float(np.sqrt(8))
# polynomial beyond +-4
z=np.linspace(-6,6,120001);p=sigp(z);lg=1/(1+np.exp(-z))
res["poly_max_abs_error_vs_logistic_on_[-6,6]"]=float(np.abs(p-lg).max());res["argmax_z"]=float(z[np.abs(p-lg).argmax()])
res["poly_min_value_on_[-6,6]"]=float(p.min());res["poly_max_value_on_[-6,6]"]=float(p.max())
neg=z[p<0];res["interval_where_poly_negative"]=[float(neg.min()),float(neg.max())] if len(neg) else None
gt=z[p>1];res["interval_where_poly_above_1"]=[float(gt.min()),float(gt.max())] if len(gt) else None
res["poly_error_at_|z|=3"]=float(abs(sigp(3.0)-1/(1+np.exp(-3.0))))
res["derivative_zero_at_|z|"]=float(np.sqrt(0.197/(3*0.004)))
zz=np.linspace(-6,6,1200001);yy=zz*sigp(zz)
res["min_of_z*gate_for_z>-5"]=float(yy[zz>-5].min());res["z_at_that_min"]=float(zz[zz>-5][yy[zz>-5].argmin()])
res["largest_z_where_z*gate_below_-1_(level_0_needs_this)"]=float(zz[yy<-1].max())
# output level use for random 2-bit x, r; gamma 1; bias 0; d=512 (kernel correct there)
d=512;cnt=np.zeros(4)
for _ in range(400):
    x2=rng.integers(0,4,d).astype(float);r2=rng.integers(0,4,d).astype(float)
    c,_=correct(x2,r2,np.ones(d),np.zeros(d),1e-6,d)
    for k in range(4): cnt[k]+=(c==k).sum()
res["output_level_fractions_d512_gamma1_bias0"]=(cnt/cnt.sum()).tolist()
# paper_498 arithmetic
d=4096;B=64
inb=B*(d//16)*4*2;outb=B*(d//16)*4;par=2*d*4
res["packed_bytes_in_out_for_B64_d4096"]=inb+outb;res["gamma_bias_bytes"]=par
res["min_time_us_at_448GBps_incl_params_once"]=(inb+outb+par)/448e9*1e6
res["paper_latency_us"]=1.92
res["elements"]=B*d
print(json.dumps(res,indent=1));json.dump(res,open("exp44_gated_rmsnorm_port.result.json","w"),indent=1)
