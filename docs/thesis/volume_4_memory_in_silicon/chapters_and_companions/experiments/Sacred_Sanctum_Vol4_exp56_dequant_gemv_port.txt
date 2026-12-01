import numpy as np, json
rng=np.random.default_rng(56)
def kern(Wp,X,sc,bs,mut=None):
    M,h=Wp.shape;Y=np.zeros(M,np.float32)
    lo=(Wp&15).astype(np.int32)-8;hi=((Wp>>4)&15).astype(np.int32)-8
    for r in range(M):
        s=sc[0] if mut=='scale0' else sc[r]
        b=bs[0] if mut=='bias0' else bs[r]
        w0=lo[r]*s+b;w1=hi[r]*s+b
        Y[r]=np.sum(w0*X[0::2]+w1*X[1::2],dtype=np.float32)
    return Y
def ref(Wp,X,sc,bs):
    M,h=Wp.shape;W=np.zeros((M,2*h),np.float64)
    W[:,0::2]=((Wp&15).astype(int)-8)*sc[:,None]+bs[:,None];W[:,1::2]=(((Wp>>4)&15).astype(int)-8)*sc[:,None]+bs[:,None]
    return W@X.astype(np.float64)
M,K=64,128
Wp=rng.integers(0,256,(M,K//2)).astype(np.uint8);X=rng.standard_normal(K).astype(np.float32)
sc=np.full(M,0.1,np.float32);bs=np.zeros(M,np.float32)
res={}
res['uniform_scale_max_err']=float(np.abs(kern(Wp,X,sc,bs)-ref(Wp,X,sc,bs)).max())
res['test_like_mutant_scale0_max_err']=float(np.abs(kern(Wp,X,sc,bs,'scale0')-ref(Wp,X,sc,bs)).max())
res['test_like_mutant_bias0_max_err']=float(np.abs(kern(Wp,X,sc,bs,'bias0')-ref(Wp,X,sc,bs)).max())
sc2=rng.uniform(0.05,0.2,M).astype(np.float32);bs2=rng.uniform(-0.3,0.3,M).astype(np.float32)
res['varied_scale_bias_max_err']=float(np.abs(kern(Wp,X,sc2,bs2)-ref(Wp,X,sc2,bs2)).max())
res['varied_mutant_scale0_max_err']=float(np.abs(kern(Wp,X,sc2,bs2,'scale0')-ref(Wp,X,sc2,bs2)).max())
res['varied_mutant_bias0_max_err']=float(np.abs(kern(Wp,X,sc2,bs2,'bias0')-ref(Wp,X,sc2,bs2)).max())
res['output_scale_for_tolerance_context']=float(np.abs(ref(Wp,X,sc,bs)).mean())
# bench arithmetic
Mb=Kb=4096
b4=Mb*Kb//2+Kb*4+Mb*4;us=128.64;bf=Mb*Kb*4+Kb*4+Mb*4;usr=167.43
res.update(kernel_bytes=b4,kernel_GBps=b4/us/1e3,kernel_frac_of_448=b4/us/1e3/448,
 ref_bytes=bf,ref_GBps=bf/usr/1e3,ref_frac_of_448=bf/usr/1e3/448,
 byte_ratio_ref_over_kernel=bf/b4,time_ratio_ref_over_kernel=usr/us,
 ideal_us_at_448=b4/448e3,headroom_over_ideal=us/(b4/448e3),
 stride_between_adjacent_threads_bytes=Kb//2)
json.dump(res,open('exp56_dequant_gemv_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
