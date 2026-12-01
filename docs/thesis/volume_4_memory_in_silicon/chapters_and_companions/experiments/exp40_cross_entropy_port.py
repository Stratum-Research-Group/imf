# IVX-40: numpy port of fused_blackwell_bit_cross_entropy.cu (IMF d35ba310): per-thread dot product indexing, uninitialised local_h for tid>=8, warp-0-only reduction, and arithmetic on paper_512's figures. CPU only.
import numpy as np, json
HD=128;HW=8;BLK=128
rng=np.random.default_rng(40)
def unpack(w): return np.array([((int(w)>>(2*b))&3)-1.5 for b in range(16)])
def make(V,ntok):
    hid=rng.integers(0,2**32,(ntok,HW),dtype=np.uint64);voc=rng.integers(0,2**32,(V,HW),dtype=np.uint64)
    tgt=rng.integers(0,V,ntok);return hid,voc,tgt
def coords(row): return np.concatenate([unpack(w) for w in row])
def correct(hid,voc,tgt,t):
    h=coords(hid[t]);Vf=np.stack([coords(r) for r in voc]);z=Vf@h
    m=z.max();return m+np.log(np.exp(z-m).sum())-z[tgt[t]],z
def kernel(hid,voc,tgt,t,uninit="zeros"):
    V=len(voc);Vf=np.stack([unpack_row(r) for r in voc])   # [V,8,16]
    loc=np.zeros((BLK,16))
    for tid in range(BLK):
        if tid<HW: loc[tid]=unpack(hid[t][tid])
        else: loc[tid]=0.0 if uninit=="zeros" else rng.uniform(-1.5,1.5,16)
    mx=np.full(BLK,-1e20);sm=np.zeros(BLK);tl=np.zeros(BLK)
    for tid in range(BLK):
        for v in range(tid,V,BLK):
            dot=0.0
            for hw in range(HW): dot+=float(loc[tid]@Vf[v,hw])   # local_h[b] * v_coord of word hw, bit b
            if v==tgt[t]: tl[tid]=dot
            nm=max(mx[tid],dot);sm[tid]=sm[tid]*np.exp(mx[tid]-nm)+np.exp(dot-nm);mx[tid]=nm
    # warp-0 shuffle-down tree, lane 0 result (lanes 0..31 only)
    M=mx[:32].copy();S=sm[:32].copy();T=tl[:32].copy()
    for off in (16,8,4,2,1):
        for l in range(32):
            om=M[l+off] if l+off<32 else M[l];os_=S[l+off] if l+off<32 else S[l]
            c=max(M[l],om);S[l]=S[l]*np.exp(M[l]-c)+os_*np.exp(om-c);M[l]=c
            T[l]=T[l]+(T[l+off] if l+off<32 else T[l])
    # lane l reads lane l+off, which a later iteration of the l loop updates, so this matches simultaneous shuffle semantics for lane 0
    return M[0]+np.log(max(S[0],1e-8))-T[0],tid_of_target(tgt[t])
def tid_of_target(v): return v%BLK
def unpack_row(r): return np.stack([unpack(w) for w in r])
res={}
V=1024;N=40
hid,voc,tgt=make(V,N)
rows=[]
for t in range(N):
    c,z=correct(hid,voc,tgt,t)
    kz,tt=kernel(hid,voc,tgt,t,"zeros");kr,_=kernel(hid,voc,tgt,t,"random")
    rows.append((c,kz,kr,tt<32))
a=np.array(rows,dtype=float)
res["tokens"]=N;res["vocab"]=V
res["mean_abs_err_kernel_vs_correct_uninit_zero"]=float(np.abs(a[:,1]-a[:,0]).mean())
res["mean_abs_err_kernel_vs_correct_uninit_random"]=float(np.abs(a[:,2]-a[:,0]).mean())
res["correct_loss_mean"]=float(a[:,0].mean());res["kernel_loss_mean_zero"]=float(a[:,1].mean())
res["fraction_targets_whose_logit_is_held_by_a_warp0_thread"]=float(a[:,3].mean())
res["theory_fraction_32_of_128"]=0.25
# single effects: dot using only own word vs correct dot
h=coords(hid[0]);Vf=np.stack([coords(r) for r in voc]);zc=Vf@h
Vw=np.stack([unpack_row(r) for r in voc]);zk=np.array([sum(unpack(hid[0][0])@Vw[v,hw] for hw in range(HW)) for v in range(V)])
res["thread0_dot_vs_correct_dot_corr"]=float(np.corrcoef(zc,zk)[0,1])
# bit-width: 8 words x 16 coords; correct dot uses word i against word i
# paper_512 arithmetic
B=1024;Vp=32768;d=4096
res["paper_logit_bytes_fp32_B_x_V"]=B*Vp*4;res["paper_claim_GB"]=12.8
res["paper_claim_over_fp32_logits_B_x_V"]=12.8e9/(B*Vp*4)
res["tokens_needed_for_12.8GB_at_fp32_V32768"]=12.8e9/(Vp*4)
fl=2*B*Vp*d;res["paper_flops_at_d4096"]=fl;res["implied_TFLOPS_at_0.48ms"]=fl/0.48e-3/1e12;res["peak_time_ms_at_23.7TFLOPS"]=fl/23.7e12*1e3
fl2=2*B*Vp*128;res["flops_at_kernel_HEAD_DIM128"]=fl2;res["peak_time_ms_d128"]=fl2/23.7e12*1e3
coords_=B*Vp*128;res["coordinate_ops_d128"]=coords_
for k in (3,4):
    res[f"min_time_ms_if_{k}_instr_per_coordinate_at_4608_lanes_2.572GHz"]=coords_*k/(4608*2.572e9)*1e3
print(json.dumps(res,indent=1));json.dump(res,open("exp40_cross_entropy_port.result.json","w"),indent=1)
