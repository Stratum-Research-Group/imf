import numpy as np, json
rng=np.random.default_rng(62)
def popc(a): return np.array([bin(int(v)).count('1') for v in np.ravel(a)]).reshape(np.shape(a))
def kern(x,Wg,Wu,Wd,hw,F,fw,D):
    tb=hw*32;sw=np.zeros(F,np.float16)
    for f in range(F):
        gp=sum(bin(int(x[w])^int(Wg[f][w])).count('1') for w in range(hw))
        up=sum(bin(int(x[w])^int(Wu[f][w])).count('1') for w in range(hw))
        g=1-2*gp/tb;u=1-2*up/tb;sw[f]=np.float16((g/(1+np.exp(-g)))*u)
    out=np.zeros(D,np.float16)
    for d in range(D):
        a=0.0
        for f in range(F):
            s=1.0 if (int(Wd[d][f//32])>>(f%32))&1 else -1.0
            a+=float(sw[f])*s
        out[d]=np.float16(a*0.015625)
    return out
def ref(xb,Gb,Ub,Db,D):
    g=(Gb==xb).mean(1)*2-1  # 1-2*ham/total == 2*match-1
    u=(Ub==xb).mean(1)*2-1
    sw=g/(1+np.exp(-g))*u
    return (np.where(Db==1,1.0,-1.0)@sw)*0.015625
hw,F,D=4,64,32;fw=F//32
r=lambda *s: rng.integers(0,2**32,s,dtype=np.uint64).astype(np.uint32)
x=r(hw);Wg=r(F,hw);Wu=r(F,hw);Wd=r(D,fw)
bits=lambda a: np.array([[(int(w)>>i)&1 for w in row for i in range(32)] for row in np.atleast_2d(a)])
xb=bits(x)[0];Gb=bits(Wg);Ub=bits(Wu);Db=bits(Wd)
res={'max_abs_err_vs_reference':float(np.abs(kern(x,Wg,Wu,Wd,hw,F,fw,D).astype(float)-ref(xb,Gb,Ub,Db,D)).max())}
res['output_abs_max_in_example']=float(np.abs(ref(xb,Gb,Ub,Db,D)).max())
# paper config arithmetic
B=16;H=4096;Fd=11008;hw=H//32;fw=Fd//32
ph1_iter=Fd*hw*2;ph2_iter=H*Fd
res.update(blocks=B,ph1_iters_per_block=ph1_iter,ph2_iters_per_block=ph2_iter)
for ipi in (4,6,10):
    warp_instr=(ph1_iter*4+ph2_iter*ipi)/32
    cyc=warp_instr/4   # 4 schedulers per SM, 1 warp-instr/cycle each (assumption)
    res[f'model_ms_per_block_at_{ipi}_instr_per_down_iter']=cyc/2.572e9*1e3
res['claim_ms']=0.161
res['ratio_floor4_to_claim']=res['model_ms_per_block_at_4_instr_per_down_iter']/0.161
# bytes
wb=Fd*hw*4*2+H*fw*4
res['weight_bytes_MB']=wb/1e6;res['claim_bytes_MB']=0.071*448e9*0.161e-3/1e6
res['weights_GBps_at_claim_time']=wb/0.161e-3/1e9;res['weights_frac_448']=wb/0.161e-3/1e9/448
res['torch_fp16_weight_bytes_MB']=3*H*Fd*2/1e6;res['torch_min_ms_at_448']=3*H*Fd*2/448e9*1e3
res['torch_claim_bytes_MB']=0.882*448e9*1.428e-3/1e6
res['speedup']=1.428/0.161
res['scale_0.015625_equals_1_over_sqrt_4096']=bool(abs(0.015625-1/np.sqrt(4096))<1e-12)
res['scale_if_hidden_2048']=1/np.sqrt(2048)
res['shared_bytes_paper']=Fd*2;res['max_ffn_for_48KB_shared']=48*1024//2
json.dump(res,open('exp62_bit_ffn_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
