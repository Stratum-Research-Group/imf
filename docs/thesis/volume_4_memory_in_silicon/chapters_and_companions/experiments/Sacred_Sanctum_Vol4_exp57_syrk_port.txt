import numpy as np, json
rng=np.random.default_rng(57)
N=16
def kern(pack,lut,K,alpha,beta,Cin):
    nb=K//4;C=(beta*Cin if beta!=0 else np.zeros((N,N),np.float64)).astype(np.float64)
    for bk in range(nb):
        for p in range(4):
            a=np.array([lut[(int(pack[bk,r])>>(2*p))&3] for r in range(N)],np.float64)
            for idx in range(N*(N+1)//2):
                r=0;c=idx
                while c>r: c-=(r+1);r+=1
                prod=alpha*a[r]*a[c];C[r,c]+=prod
                if r!=c:C[c,r]+=prod
    return C
def unpack(pack,lut,K):
    A=np.zeros((N,K))
    for bk in range(K//4):
        for p in range(4):
            for r in range(N):A[r,bk*4+p]=lut[(int(pack[bk,r])>>(2*p))&3]
    return A
lut=np.array([-1.5,-0.5,0.5,1.5]);res={}
for K in (64,):
    pack=rng.integers(0,256,(K//4,N)).astype(np.uint8);Cin=rng.standard_normal((N,N));Cin=Cin+Cin.T
    for al,be in ((1,0),(0.5,0),(1,1),(0.5,0.25)):
        C=kern(pack,lut,K,al,be,Cin);A=unpack(pack,lut,K);R=al*A@A.T+be*Cin
        res[f'K{K}_alpha{al}_beta{be}_max_err']=float(np.abs(C-R).max())
    res['symmetric_exact']=bool(np.allclose(C,C.T))
# non-symmetric beta C input: kernel copies beta*Cin into both triangles as-is, updates both
Cn=rng.standard_normal((N,N));C=kern(pack,lut,64,1.0,1.0,Cn);A=unpack(pack,lut,64)
res['nonsymmetric_Cin_preserved_max_err']=float(np.abs(C-(A@A.T+Cn)).max())
# K not multiple of 4: tail dropped
K=62;nb=K//4;res['K62_columns_processed']=nb*4
# triangular index mapping: unique, covers all 136
seen=set()
for idx in range(136):
    r=0;c=idx
    while c>r:c-=(r+1);r+=1
    seen.add((r,c))
res['tri_map_unique']=len(seen);res['tri_map_all_c_le_r']=all(c<=r for r,c in seen)
# while-loop iterations total over 136 idx
iters=0
for idx in range(136):
    r=0;c=idx
    while c>r:c-=(r+1);r+=1;iters+=1
res['while_iterations_total_per_rank1']=iters;res['while_iterations_per_idx_avg']=iters/136
# cycle/instruction bound at paper config (MODEL)
K=64
inst_step=16*3+ (136/32)*(8+iters/136*3+8)  # load/shift/lut + per-lane tri work (approx)
res['model_warp_instr_per_rank1_step']=inst_step
res['model_warp_instr_per_update']=inst_step*K
res['model_cycles_single_warp_per_update_at_1ipc']=inst_step*K
res['model_us_single_warp_at_2.572GHz']=inst_step*K/2.572e9*1e6
res['claimed_latency_us']=0.071;res['claimed_cycles']=0.071e-6*2.572e9;res['claimed_cycles_per_rank1_step']=0.071e-6*2.572e9/K
# traffic counts
inb=N*K//4;fl=N*K*4;c=N*N*4
res['bytes_ours_beta0']=inb+c;res['bytes_fp32_beta0']=fl+c;res['ratio_beta0']=(fl+c)/(inb+c)
res['bytes_ours_beta1']=inb+2*c;res['bytes_fp32_beta1']=fl+2*c;res['ratio_beta1']=(fl+2*c)/(inb+2*c)
res['input_only_ratio']=fl/inb
res['paper_ratio']=1.94
res['claim_updates_per_s']=1.428e7;res['implied_input_GBps']=1.428e7*inb/1e9;res['implied_total_GBps_beta0']=1.428e7*(inb+c)/1e9
json.dump(res,open('exp57_syrk_port.result.json','w'),indent=1,default=float);print(json.dumps(res,indent=1,default=float))
