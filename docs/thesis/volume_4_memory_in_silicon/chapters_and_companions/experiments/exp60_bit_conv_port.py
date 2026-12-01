import numpy as np, json
rng=np.random.default_rng(60)
M=0xFFFFFFFF
def fshr(lo,hi,k): k&=31;return ((((hi<<32)|lo)>>k)&M)
def kern(inw,filt,N,K):
    out=[]
    for i in range(N):
        cur=inw[i];nxt=inw[i+1] if i+1<N else 0;s=0
        for k in range(K):
            sh=fshr(int(cur),int(nxt),k);m=(~(sh^int(filt[k])))&M;mc=bin(m).count('1');s+=mc-(32-mc)
        out.append(s)
    return out
def ref(inw,filt,N,K):
    bits=[]
    for w in inw: bits+= [(int(w)>>b)&1 for b in range(32)]
    bits+= [0]*64
    out=[]
    for i in range(N):
        s=0
        for k in range(K):
            for j in range(32):
                a=bits[i*32+k+j];f=(int(filt[k])>>j)&1;s+= 1 if a==f else -1
        out.append(s)
    return out
res={}
for N,K in ((8,4),(40,16),(10,31)):
    inw=rng.integers(0,2**32,N,dtype=np.uint64);filt=rng.integers(0,2**32,K,dtype=np.uint64)
    res[f'N{N}_K{K}_equal_to_bit_reference']=kern(inw,filt,N,K)==ref(inw,filt,N,K)
# K>32 wraps shift
inw=rng.integers(0,2**32,6,dtype=np.uint64);filt=rng.integers(0,2**32,40,dtype=np.uint64)
res['K40_equals_bit_reference']=kern(inw,filt,6,40)==ref(inw,filt,6,40)
# at K=16: what is output? number of distinct summed windows
res['outputs_per_word']=1
# paper arithmetic
N=1048576;K=16;t=0.14e-3;claim=1.42e13
res['claim_ops_in_run']=claim*t
res['NxK']=N*K;res['ratio_claim_to_NxK']=claim*t/(N*K)
res['bitcomparisons_if_N_words']=N*K*32;res['ratio_claim_to_bitcmp_words']=claim*t/(N*K*32)
nw=N//32;res['bitcomparisons_if_N_bits']=nw*K*32;res['ratio_claim_to_bitcmp_bits']=claim*t/(nw*K*32)
res['actual_rate_words_reading_bitcmp_per_s']=N*K*32/t
res['bytes_in_if_words_MB']=N*4/1e6;res['GBps_if_words']=(N*4*2)/t/1e9
res['model_warp_instr_if_words']=N*K*8/32;res['model_us_issue_bound']=N*K*8/32/(144*2.572e9)*1e6
json.dump(res,open('exp60_bit_conv_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
