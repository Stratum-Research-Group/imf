import numpy as np, json
f=np.float32
def kern(r0,r1,t):
    r0=r0.astype(f);r1=r1.astype(f);t=f(t)
    dot=f(np.sum(r0*r1))
    if dot<0: dot=-dot; r1=-r1
    if dot>f(0.9995): return (f(1)-t)*r0+t*r1
    th=f(np.arccos(dot)); s=f(np.sin(th)); inv=f(1)/s
    return f(np.sin((f(1)-t)*th))*inv*r0+f(np.sin(t*th))*inv*r1
def ref(r0,r1,t):  # float64 slerp, shortest path
    r0=r0/np.linalg.norm(r0);r1=r1/np.linalg.norm(r1)
    d=r0@r1
    if d<0: r1=-r1;d=-d
    th=np.arccos(min(d,1)); 
    if th<1e-12: return r0
    return (np.sin((1-t)*th)*r0+np.sin(t*th)*r1)/np.sin(th)
rng=np.random.default_rng(52)
def unit(v): return v/np.linalg.norm(v)
# 1 random unit pairs
me=0;mn=0
for _ in range(2000):
    a=unit(rng.standard_normal(4));b=unit(rng.standard_normal(4));t=rng.uniform()
    o=kern(a,b,t);e=ref(a,b,t);me=max(me,float(np.abs(o-e).max()));mn=max(mn,abs(float(np.linalg.norm(o.astype(np.float64)))-1))
# 2 the test case
o=kern(np.array([1,0,0,0.]),np.array([0,1,0,0.]),0.5); tc=[float(x) for x in o]; tc_err=abs(tc[0]-2**-0.5)
# 3 fallback region: angle at threshold
th=np.arccos(0.9995)
a=np.array([1,0,0,0.]);b=np.array([np.cos(th*0.999),np.sin(th*0.999),0,0])
fb_err=0;fb_norm=0;fb_ang=0
for t in np.linspace(0,1,101):
    o=kern(a,b,t).astype(np.float64);e=ref(a,b,t)
    fb_err=max(fb_err,float(np.abs(o-e).max()));fb_norm=max(fb_norm,abs(np.linalg.norm(o)-1))
    ang=np.arccos(np.clip(o@e/np.linalg.norm(o),-1,1));fb_ang=max(fb_ang,float(ang))
# 4 antipodal: r1=-r0 -> dot=-1 -> flip -> dot=1 -> lerp
o4=kern(np.array([1,0,0,0.]),np.array([-1,0,0,0.]),0.5)
# 5 non-unit inputs, scale 2 and 0.5, same direction orth
o5=kern(2*np.array([1,0,0,0.]),2*np.array([0,1,0,0.]),0.5)  # dot=0
o6=kern(np.array([2.,0,0,0]),np.array([2.,0.1,0,0]),0.5)    # dot=4 -> fallback
o7=kern(np.array([0.5,0,0,0]),np.array([0,0.5,0,0]),0.5)    # dot 0 -> slerp then scaled
# 8 near-orthogonal and near-antipodal precision: float32 vs float64, dot ~ 0.999 region
me2=0
for _ in range(2000):
    a=unit(rng.standard_normal(4));d=rng.uniform(0.99,0.9995);p=unit(rng.standard_normal(4)-a*(rng.standard_normal(4)@a))
    p=unit(p-a*(p@a));b=d*a+np.sqrt(1-d*d)*p;t=rng.uniform()
    me2=max(me2,float(np.abs(kern(a,b,t)-ref(a,b,t)).max()))
B=65536;by=B*4*4*3;us=2.39
res=dict(random_unit_max_abs_err=me,random_unit_max_norm_dev=mn,test_case_out=tc,test_case_err0=tc_err,
 fallback_max_abs_err_at_threshold=fb_err,fallback_max_norm_dev=fb_norm,fallback_max_angle_rad=fb_ang,
 theta_threshold_rad=float(th),theta_threshold_deg=float(np.degrees(th)),
 antipodal_out=[float(x) for x in o4],scaled2_orth_out=[float(x) for x in o5],scaled2_out_norm=float(np.linalg.norm(o5)),
 nonunit_dot4_out=[float(x) for x in o6],half_scale_orth_out_norm=float(np.linalg.norm(o7)),
 near_threshold_f32_max_err=me2,
 bench_bytes=by,bench_us=us,implied_GBps=by/us/1e3,dram_ratio=by/us/1e3/448,
 flat_time_ratio_65536_over_1024=2.40/2.44,work_ratio=65536/1024)
json.dump(res,open('exp52_rotor_slerp_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
