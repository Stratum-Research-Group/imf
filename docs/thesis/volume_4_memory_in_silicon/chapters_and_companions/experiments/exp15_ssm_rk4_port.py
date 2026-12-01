# IVX-15: numpy port of the per-state RK4 recurrence in fused_blackwell_bit_ssm_ode_solver.cu (IMF d35ba310). CPU only.
import numpy as np, json
def step(x,a,b,u,dt,f=np.float64):
    x,a,b,u,dt=map(f,(x,a,b,u,dt)); h=f(0.5)
    k1=a*x+b*u;k2=a*(x+h*dt*k1)+b*u;k3=a*(x+h*dt*k2)+b*u;k4=a*(x+dt*k3)+b*u
    return x+(dt/f(6))*(k1+f(2)*k2+f(2)*k3+k4)
def exact(x,a,b,u,dt): return np.exp(a*dt)*x+(np.exp(a*dt)-1)/a*b*u
res={}
a,b,u,x0=-1.5,0.8,0.7,0.3
errs=[]
for dt in (0.4,0.2,0.1,0.05):
    # integrate to T=0.8 with constant u (zero-order hold)
    n=int(round(0.8/dt));x=x0
    for _ in range(n): x=step(x,a,b,u,dt)
    errs.append(abs(x-exact(x0,a,b,u,0.8)))
res["global_errors_dt_0.4_0.2_0.1_0.05"]=errs
res["observed_orders"]=[float(np.log2(errs[i]/errs[i+1])) for i in range(3)]
# stability: x'=a x, u=0, 50 steps
st={}
for adt in (-2.0,-2.7,-2.8,-3.0):
    x=1.0
    for _ in range(50): x=step(x,adt,0,0,1.0)
    st[str(adt)]=abs(x)
res["abs_x_after_50_steps_by_a_dt"]=st
# float32 vs float64, 1000 steps
x64=x32=0.3
for i in range(1000):
    uu=[-1.0,-0.3,0.3,1.0][i%4]
    x64=step(x64,-0.5,0.8,uu,0.05); x32=step(x32,-0.5,0.8,uu,0.05,np.float32)
res["f32_vs_f64_rel_diff_1000_steps"]=float(abs(x32-x64)/abs(x64))
print(json.dumps(res,indent=1));json.dump(res,open("exp15_ssm_rk4_port.result.json","w"),indent=1)
