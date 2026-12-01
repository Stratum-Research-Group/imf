import numpy as np, json
rng=np.random.default_rng(55)
def unp(w):  # uint32 words -> codes
    return np.stack([(w>>np.uint32(2*i))&3 for i in range(16)],-1)
def swish(x):
    z=np.clip(x,-6,6);return x*(0.5+0.197*z-0.004*z**3)
def kernel(x_w,Wg,Wu,Wd,hid,inter):
    hw=hid//16;iw_n=inter//16;out=np.zeros(hw,np.uint32);
    for h in range(hw):
        acc=np.zeros(16)
        for iw in range(iw_n):
            g=u=0.0
            for k in range(4):
                xw=int(x_w[k%hw]);gw=int(Wg[k][iw]);uw=int(Wu[k][iw])
                for b in range(8):
                    xv=((xw>>(2*b))&3)-1.5;gv=((gw>>(2*b))&3)-1.5;uv=((uw>>(2*b))&3)-1.5
                    g+=xv*gv;u+=xv*uv
            act=swish(np.float64(g*0.1))*u
            dw=int(Wd[iw][h])
            for b in range(16): acc[b]+=act*(((dw>>(2*b))&3)-1.5)*0.05
        w=0
        for b in range(16):
            q=int(min(max(np.round(acc[b]+1.5),0),3));w|=q<<(2*b)
        out[h]=w
    return out
def mk(hid,inter):
    hw=hid//16;iw=inter//16
    r=lambda *s: rng.integers(0,2**32,s,dtype=np.uint64).astype(np.uint32)
    return r(hw),r(hid,iw),r(hid,iw),r(inter,hw)
hid,inter=256,512
x,Wg,Wu,Wd=mk(hid,inter)
o1=kernel(x,Wg,Wu,Wd,hid,inter)
x2=x.copy();x2[4:]=rng.integers(0,2**32,len(x2)-4,dtype=np.uint64).astype(np.uint32)
o2=kernel(x2,Wg,Wu,Wd,hid,inter)
# also change upper 8 codes of the first 4 words
x3=x.copy();x3[:4]=(x3[:4]&np.uint32(0xFFFF))|(rng.integers(0,2**16,4).astype(np.uint32)<<np.uint32(16))
o3=kernel(x3,Wg,Wu,Wd,hid,inter)
# weight rows beyond 4 for gate/up are unused:
Wg2=Wg.copy();Wg2[4:]=0;Wu2=Wu.copy();Wu2[4:]=0
o4=kernel(x,Wg2,Wu2,Wd,hid,inter)
# down rows beyond inter_words unused
Wd2=Wd.copy();Wd2[inter//16:]=0
o5=kernel(x,Wg,Wu,Wd2,hid,inter)
res=dict(out_same_when_x_words_ge4_change=bool((o1==o2).all()),
 out_same_when_x_codes_8to15_change=bool((o1==o3).all()),
 out_same_when_gate_up_rows_ge4_zeroed=bool((o1==o4).all()),
 down_rows_total=inter,down_rows_read=inter//16)
# intended SwiGLU, same constants, declared layouts
def intended(x_w,Wg,Wu,Wd,hid,inter):
    xv=unp(x_w).reshape(-1)-1.5
    G=(unp(Wg).reshape(hid,inter)-1.5);U=(unp(Wu).reshape(hid,inter)-1.5);D=(unp(Wd).reshape(inter,hid)-1.5)
    g=xv@G;u=xv@U;a=swish(g*0.1)*u
    y=a@D*0.05
    return np.clip(np.round(y+1.5),0,3).astype(int).reshape(-1),y
_,y=intended(x,Wg,Wu,Wd,hid,inter)
oi=np.clip(np.round(y+1.5),0,3).astype(int)
ok=unp(o1).reshape(-1).astype(int)
res['codes_equal_fraction_vs_intended']=float((ok==oi).mean())
res['intended_code_hist']=np.bincount(oi,minlength=4).tolist();res['kernel_code_hist']=np.bincount(ok,minlength=4).tolist()
res['intended_pre_quant_std']=float(y.std())
# sigmoid poly
z=np.linspace(-6,6,12001);s=1/(1+np.exp(-z));p=0.5+0.197*z-0.004*z**3
e=np.abs(p-s);res['sigmoid_poly_max_err']=float(e.max());res['sigmoid_poly_err_at']=float(z[e.argmax()])
res['poly_at_6']=float(0.5+0.197*6-0.004*216);res['sigmoid_at_6']=float(1/(1+np.exp(-6)))
res['poly_max_value']=float(p.max());res['poly_argmax_z']=float(z[p.argmax()])
res['poly_monotone_on_pm6']=bool((np.diff(p)>=0).all())
# op counts at paper config
d,f=4096,14336
res['true_flops_per_token']=3*2*d*f
res['implied_TFLOPS_at_128p4us']=3*2*d*f/128.4e-6/1e12
res['paper_flops_at_15p2TF']=15.2e12*128.4e-6
res['ratio_paper_flops_to_true']=15.2e12*128.4e-6/(3*2*d*f)
hw=d//16;iwn=f//16
res['kernel_MACs_per_token']=hw*iwn*(4*8*2+16)
res['true_MACs_per_token']=3*d*f
res['kernel_fraction_of_true_work']=res['kernel_MACs_per_token']/res['true_MACs_per_token']
res['gate_up_MACs_redundancy_across_threads']=hw
json.dump(res,open('exp55_swiglu_ffn_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
