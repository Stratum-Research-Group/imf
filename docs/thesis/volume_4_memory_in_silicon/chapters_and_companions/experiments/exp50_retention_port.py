import numpy as np, json
rng=np.random.default_rng(50)
B,H,T,D=1,2,64,64
Q,K,V=[rng.standard_normal((B,H,T,D)).astype(np.float32) for _ in range(3)]
g=np.array([0.9,0.99],np.float32)
def kern(Q,K,V,g):
    O=np.zeros_like(Q)
    for b in range(B):
        for h in range(H):
            for t in range(T):
                a=np.zeros(D,np.float32)
                for j in range(t+1):
                    a+=np.float32(Q[b,h,t]@K[b,h,j])*np.float32(g[h]**(t-j))*V[b,h,j]
                O[b,h,t]=a
    return O
def recurrent(Q,K,V,g):  # S_t = g S_{t-1} + K_t^T V_t ; O_t = Q_t S_t
    O=np.zeros_like(Q)
    for b in range(B):
        for h in range(H):
            S=np.zeros((D,D),np.float64)
            for t in range(T):
                S=g[h]*S+np.outer(K[b,h,t],V[b,h,t]); O[b,h,t]=Q[b,h,t]@S
    return O
O1=kern(Q,K,V,g);O2=recurrent(Q,K,V,g)
err=float(np.abs(O1-O2).max())
# cost model
T0=2048;H0=8;D0=64
steps=T0*(T0+1)//2  # per head
claim_tps=12.65e6;claim_us=0.079
steps_avg=(T0+1)/2
bytes_per_step=2*D0*4*2  # K row + V row floats, per warp step... 64 floats each
bytes_per_step=64*4*2
slots=4608/128*4; clk=2.572e9
budget=claim_us*1e-6*slots*clk/steps_avg
res=dict(max_abs_diff_kernel_vs_recurrent=err,T_checked=T,
 key_steps_per_query_avg_T2048=steps_avg,
 kv_bytes_per_query_MB=steps_avg*bytes_per_step/1e6,
 implied_kv_traffic_TBps=claim_tps*steps_avg*bytes_per_step/1e12,
 issue_budget_warp_instr_per_key_step_model=budget,
 steps_total_ratio_T2048_vs_linear=(T0+1)/2)
json.dump(res,open('exp50_retention_port.result.json','w'),indent=1);print(res)
