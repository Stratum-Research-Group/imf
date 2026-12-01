# CPU re-run of the four non-IMF arms of scripts/run_architecture_ablations.py (d35ba31), seed 42, 250 steps.
# Imports the repository script as a module; IMFOmniBlock arm is not run (needs triton/GPU stack).
import sys,json,time,importlib.util,torch
torch.set_num_threads(4)
spec=importlib.util.spec_from_file_location("abl","/downloads/imf/scripts/run_architecture_ablations.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
archs=[("standard_transformer",lambda:m.build_wrapper(m.StandardTransformerBlock(64,nhead=4,d_ffn=212))),
("plain_linear_attention",lambda:m.build_wrapper(m.Generic2LayerBlock(m.PlainLinearAttention,64,d_ffn=212))),
("sym2_tensor_attention",lambda:m.build_wrapper(m.Generic2LayerBlock(m.Sym2TensorAttention,64,d_ffn=214))),
("wedge2_tensor_attention",lambda:m.build_wrapper(m.Generic2LayerBlock(m.Wedge2TensorAttention,64,d_ffn=214)))]
out=[]
for n,f in archs:
    t=time.time();r=m.train_and_eval(n,f,seed=42,steps=250,device="cpu");r["sec"]=round(time.time()-t,1);print(r,flush=True);out.append(r)
json.dump(out,open("exp73_mqar_baselines_cpu.result.json","w"),indent=1)
