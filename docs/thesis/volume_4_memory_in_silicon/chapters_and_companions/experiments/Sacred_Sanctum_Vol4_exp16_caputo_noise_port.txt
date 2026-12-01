# IVX-16: numpy port of fused_blackwell_bit_caputo_sde.cu update (IMF d35ba310), W=0 so only noise acts. CPU only, float64.
import numpy as np, json
rng=np.random.default_rng(16)
def run(noise_fn,N,dt,alpha,trials=20000,W=None):
    y=np.zeros(trials); h=np.zeros(trials)
    beta=alpha/(1-alpha+1e-6); dec=np.exp(-beta*dt)
    fixed=rng.standard_normal(trials)
    for s in range(N):
        drift=np.zeros(trials)
        h=dec*h+(1-dec)*drift
        n=fixed if noise_fn=="kernel_fixed" else rng.standard_normal(trials)
        y+=(1-alpha)*drift*dt+alpha*h*dt+n*np.sqrt(dt)
    return float(y.var())
res={}
for N,dt in ((100,0.01),(400,0.0025)):
    res[f"N={N},dt={dt}"]={"T":N*dt,"var_kernel_fixed_noise":run("kernel_fixed",N,dt,0.5),
      "var_fresh_noise_each_step":run("fresh",N,dt,0.5),"expected_fixed_N2dt":N*N*dt,"expected_fresh_Ndt":N*dt}
print(json.dumps(res,indent=1));json.dump(res,open("exp16_caputo_noise_port.result.json","w"),indent=1)
