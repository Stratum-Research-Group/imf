# IVX-48: numpy ports of fused_blackwell_bit_transpose.cu and fused_blackwell_bit_maxpool.cu (IMF d35ba310), with a reference bit-matrix transpose, and arithmetic on paper_381. CPU only.
import numpy as np, json
rng=np.random.default_rng(48);res={}
M32=0xffffffff
def stage(v,lane,xor,lo_mask,hi_mask,sh):
    partner=[v[l^xor] for l in range(32)];out=[]
    for l in range(32):
        if l&xor: out.append(((v[l]&lo_mask)|((partner[l]&hi_mask)>>sh))&M32)   # lines 53,61,69,77,85
        else:     out.append((((partner[l]&lo_mask)<<sh)|(v[l]&hi_mask))&M32)   # lines 55,63,71,79,87
    return out
def kernel(rows):
    v=list(rows)
    for xor,lo,hi,sh in ((1,0x55555555,0xaaaaaaaa,1),(2,0x33333333,0xcccccccc,2),(4,0x0f0f0f0f,0xf0f0f0f0,4),(8,0x00ff00ff,0xff00ff00,8),(16,0x0000ffff,0xffff0000,16)):
        v=stage(v,range(32),xor,lo,hi,sh)
    return v
def true_transpose(rows):
    out=[0]*32
    for i in range(32):
        for j in range(32):
            if (rows[j]>>i)&1: out[i]|=1<<j        # output word i, bit j = input word j, bit i
    return out
def pc(ws): return sum(bin(w).count("1") for w in ws)
N=500;ok=0;same_pc=0;lost=[];wrong_bits=[]
for _ in range(N):
    rows=[int(x) for x in rng.integers(0,2**32,32,dtype=np.uint64)]
    k=kernel(rows);t=true_transpose(rows)
    ok+= (k==t);same_pc+=(pc(k)==pc(rows));lost.append(pc(rows)-pc(k));wrong_bits.append(sum(bin(a^b).count("1") for a,b in zip(k,t)))
res["random_matrices"]=N;res["matches_true_transpose"]=ok;res["popcount_preserved"]=same_pc
res["mean_bits_lost_(input popcount - output popcount)"]=float(np.mean(lost));res["mean_input_popcount"]=512.0
res["mean_differing_bits_vs_true_transpose_of_1024"]=float(np.mean(wrong_bits))
# identity matrix and single-bit probes
ident=[1<<i for i in range(32)];res["identity_matrix_maps_to_identity"]=kernel(ident)==ident
single=[0]*32;single[5]=1<<9;ks=kernel(single);res["single_bit_(row5,col9)_output_nonzero_words"]=[i for i,w in enumerate(ks) if w];res["single_bit_expected_(row9,col5)"]=[9]
allones=[M32]*32;res["all_ones_maps_to_all_ones"]=kernel(allones)==allones
# a corrected stage, for comparison: keep own half, take partner's half shifted into the vacated half
def stage_ok(v,xor,lo,hi,sh):
    out=[]
    for l in range(32):
        p=v[l^xor]
        out.append(((v[l]&lo)|((p&lo)<<sh))&M32 if not (l&xor) else (((p&hi)>>sh)|(v[l]&hi))&M32)
    return out
def kernel_fixed(rows):
    v=list(rows)
    for xor,lo,hi,sh in ((16,0x0000ffff,0xffff0000,16),(8,0x00ff00ff,0xff00ff00,8),(4,0x0f0f0f0f,0xf0f0f0f0,4),(2,0x33333333,0xcccccccc,2),(1,0x55555555,0xaaaaaaaa,1)):
        v=stage_ok(v,xor,lo,hi,sh)
    return v
rows=[int(x) for x in rng.integers(0,2**32,32,dtype=np.uint64)];res["reference_butterfly_with_corrected_stage_matches_true_transpose"]=kernel_fixed(rows)==true_transpose(rows)
# maxpool: OR over window words, bitwise
def maxpool(inw,B,window,out_words):
    out=np.zeros((B,out_words),dtype=np.uint64)
    for b in range(B):
        for o in range(out_words):
            acc=0
            for w in range(window): acc|=int(inw[b,o*window+w])
            out[b,o]=acc
    return out
B,ow,wd=4,64,4;inw=rng.integers(0,2**32,(B,ow*wd),dtype=np.uint64);o=maxpool(inw,B,wd,ow)
ref=np.zeros_like(o)
for b in range(B):
    for o_i in range(ow):
        bits=0
        for i in range(32):
            if any((int(inw[b,o_i*wd+w])>>i)&1 for w in range(wd)): bits|=1<<i
        ref[b,o_i]=bits
res["maxpool_matches_per_bit_boolean_max"]=bool((o==ref).all())
# paper_381 arithmetic
for win in (2,4):
    for mb in (16e6,16*2**20):
        tot=mb*(1+1/win);res[f"p381_GBps_if_16MB_{int(mb)}_is_input_window_{win}"]=tot/0.08e-3/1e9
res["p381_bytes_needed_for_438.4GBps_at_0.08ms"]=438.4e9*0.08e-3
res["p381_fraction_of_448"]=438.4/448;res["p381_claimed_pct_implies_peak"]=438.4/0.978
res["p381_16MB_in_plus_16MB_out_max_GBps_at_0.08ms"]=2*16*2**20/0.08e-3/1e9
print(json.dumps(res,indent=1));json.dump(res,open("exp48_maxpool_transpose_port.result.json","w"),indent=1)
