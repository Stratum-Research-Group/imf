# IVX-38: numpy port of fused_blackwell_bit_neural_jump_ode.cu (IMF d35ba310): RK4 order, event handling, float32 time loop, shared-memory W load, paper_568 arithmetic. CPU only.
import numpy as np, json
D=16
f32=np.float32
def drift(y,W): return W@np.tanh(y)-0.1*y
def rk4(y,W,h):
    k1=drift(y,W);k2=drift(y+0.5*h*k1,W);k3=drift(y+0.5*h*k2,W);k4=drift(y+h*k3,W);return y+(h/6)*(k1+2*k2+2*k3+k4)
def kernel(y0,W,events,t0,t1,dt,max_iters=100000,time_f32=True):
    """events: list of (time, intensity, vec); mirrors lines 65-133. returns (y, iterations, hung, applied)"""
    F=f32 if time_f32 else float
    y=y0.copy();t=F(t0);ev=0;n=len(events);it=0;applied=0
    while t<F(t1):
        it+=1
        if it>max_iters: return y,it,True,applied
        step=F(dt)
        if t+step>F(t1): step=F(t1)-t
        jump=False
        if ev<n:
            et,inten,vec=events[ev]
            if F(et)>=t and F(et)<t+step: jump=True;step=F(et)-t
        if step>F(1e-6):
            y=rk4(y,W,float(step));t=F(t+step)
        if jump: y=y+inten*vec;ev+=1;applied+=1
    return y,it,False,applied
rng=np.random.default_rng(38);res={}
W=rng.standard_normal((D,D))*0.3;y0=rng.standard_normal(D)
# 1) RK4 order, no events (float64 time to isolate the integrator)
def ref(y0,W,T,h):
    y=y0.copy();n=int(round(T/h))
    for _ in range(n): y=rk4(y,W,h)
    return y
T=1.0;yr=ref(y0,W,T,1/1024)
errs={}
for n in (10,20,40,80):
    y,_,_,_=kernel(y0,W,[],0.0,T,T/n,time_f32=False);errs[n]=float(np.abs(y-yr).max())
res["rk4_error_vs_fine_reference_by_steps"]=errs
res["rk4_observed_order_20_to_40"]=float(np.log2(errs[20]/errs[40]));res["rk4_observed_order_40_to_80"]=float(np.log2(errs[40]/errs[80]))
# 2) jump split: event at 0.37 in float64 time; reference splits exactly there
ev=[(0.37,0.8,rng.standard_normal(D))]
ya,_,_,ap=kernel(y0,W,ev,0.0,T,0.1,time_f32=False)
yb=ref(y0,W,0.37,0.37/370)+0.8*ev[0][2];yb=ref(yb,W,0.63,0.63/630)
res["jump_event_kernel_vs_fine_reference_max_abs_diff_dt0.1"]=float(np.abs(ya-yb).max());res["jump_applied_count"]=ap
# 3) event ordering: event earlier than t_start, then a later event
evs=[(-0.5,1.0,np.ones(D)),(0.4,1.0,np.ones(D))]
yc,_,_,ap=kernel(y0,W,evs,0.0,T,0.1,time_f32=False)
yn,_,_,_=kernel(y0,W,[],0.0,T,0.1,time_f32=False)
res["stale_first_event_(time<t_start)_jumps_applied_of_2"]=ap
res["stale_first_event_output_equals_no_event_output"]=bool(np.allclose(yc,yn))
# 4) float32 time accumulation: which (t_end, dt) hang? (step <= 1e-6 and no jump -> t never advances, line 87)
hang=[];ok=0
for t1 in (0.3,0.5,0.7,1.0,2.0,3.0,5.0,10.0,100.0):
    for dt in (0.1,0.05,0.02,0.01,0.005,0.001,0.003,0.007):
        _,it,h,_=kernel(y0,W,[],0.0,t1,dt,max_iters=int(t1/dt)+20)
        if h: hang.append((t1,dt))
        else: ok+=1
res["float32_time_loop_cases_tested"]=ok+len(hang);res["float32_time_loop_cases_that_do_not_terminate_within_expected_steps_plus_20"]=len(hang);res["non_terminating_cases_(t_end,dt)"]=hang
# the same grid in float64 time
h64=0
for t1 in (0.3,0.5,0.7,1.0,2.0,3.0,5.0,10.0,100.0):
    for dt in (0.1,0.05,0.02,0.01,0.005,0.001,0.003,0.007):
        _,it,h,_=kernel(y0,W,[],0.0,t1,dt,max_iters=int(t1/dt)+20,time_f32=False);h64+=h
res["float64_time_loop_non_terminating_cases_same_grid"]=h64
# paper's own configuration: t 0 -> 1, dt 0.01
_,it,h,_=kernel(y0,W,[],0.0,1.0,0.01,max_iters=1000);res["paper_config_t0_1_dt0.01_float32_time_hangs"]=h;res["paper_config_iterations"]=it
# 5) shared-memory W staging: only threadIdx.x<256 with blockDim=128 loads (lines 52-56)
Wflat=W.ravel().copy();loaded=Wflat.copy();loaded[128:]=0.0
Wz=loaded.reshape(D,D)
yg,_,_,_=kernel(y0,W,[],0.0,T,0.01,time_f32=False);yz,_,_,_=kernel(y0,Wz,[],0.0,T,0.01,time_f32=False)
res["half_loaded_W_(rows_8_15_zero)_vs_full_W_max_abs_output_diff"]=float(np.abs(yg-yz).max());res["output_rms_full_W"]=float(np.sqrt((yg**2).mean()))
Wr=loaded.copy();Wr[128:]=rng.standard_normal(128)*0.3;yr2,_,_,_=kernel(y0,Wr.reshape(D,D),[],0.0,T,0.01,time_f32=False)
res["half_loaded_W_(rows_8_15_unrelated_values)_vs_full_W_max_abs_output_diff"]=float(np.abs(yg-yr2).max())
# 6) paper_568 arithmetic
B=16384;us={"torchdiffeq":1840.0,"multi_kernel":215.4,"fused":8.82}
res["paper_throughput_recomputed_traj_per_s"]={k:B/(v*1e-6) for k,v in us.items()}
res["paper_throughput_as_printed"]={"torchdiffeq":8.9e3,"multi_kernel":7.6e4,"fused":1.86e6,"abstract_claim":">1.8e7"}
res["printed_over_recomputed"]={k:p/(B/(us[k]*1e-6)) for k,p in {"torchdiffeq":8.9e3,"multi_kernel":7.6e4,"fused":1.86e6}.items()}
res["speedups_recomputed"]={"vs_multi_kernel":215.4/8.82,"vs_torchdiffeq":1840/8.82}
macs_per_stage=256;stages=4;steps=100
macs_thread=macs_per_stage*stages*steps
res["fma_instructions_per_thread_per_trajectory_(256 x 4 x 100)"]=macs_thread
res["min_time_if_one_fma_issue_per_clock_per_thread_us_at_2.572GHz"]=macs_thread/2.572e9*1e6
res["paper_fused_time_us"]=8.82;res["ratio_bound_over_paper"]=macs_thread/2.572e9*1e6/8.82
flops=B*macs_thread*2
res["total_flops_MACs_only"]=flops;res["implied_TFLOPS_at_8.82us"]=flops/8.82e-6/1e12;res["card_fp32_peak_TFLOPS"]=23.70;res["peak_bound_us"]=flops/23.70e12*1e6
print(json.dumps(res,indent=1));json.dump(res,open("exp38_neural_jump_ode_port.result.json","w"),indent=1)
