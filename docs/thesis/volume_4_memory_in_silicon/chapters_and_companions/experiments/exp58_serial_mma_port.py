import numpy as np, json
rng=np.random.default_rng(58)
def popc(x): return np.array([bin(int(v)).count('1') for v in x])
def kern(a0,a1,b0,b1,grid=4,block=64):
    N=len(a0);tot=0;stride=grid*block;C=0
    for blk in range(grid):
        for w in range(block//32):
            lanes=[]
            for l in range(32):
                idx=blk*block+w*32+l;acc=0;i=idx
                while i<N:
                    c00=bin(int(a0[i]&b0[i])).count('1');c01=bin(int(a0[i]&b1[i])).count('1')
                    c10=bin(int(a1[i]&b0[i])).count('1');c11=bin(int(a1[i]&b1[i])).count('1')
                    acc+=c00+2*(c01+c10)+4*c11;i+=stride
                lanes.append(acc)
            C+=sum(lanes)   # shfl_down reduction -> lane0 -> atomicAdd
    return C
def ref(a0,a1,b0,b1):
    s=0
    for i in range(len(a0)):
        for bit in range(32):
            a=((int(a1[i])>>bit)&1)*2+((int(a0[i])>>bit)&1);b=((int(b1[i])>>bit)&1)*2+((int(b0[i])>>bit)&1);s+=a*b
    return s
res={}
for N in (7,100,1000):
    r=lambda:rng.integers(0,2**32,N,dtype=np.uint64).astype(np.uint32)
    a0,a1,b0,b1=r(),r(),r(),r()
    res[f'N{N}_kernel_eq_scalar_dot']=bool(kern(a0,a1,b0,b1)==ref(a0,a1,b0,b1))
# int32 overflow bound: max per word 32*9
res['max_per_word']=32*9;res['int32_overflow_words']=(2**31)//(32*9);res['int32_overflow_elements']=res['int32_overflow_words']*32
# bandwidth bound if streaming from DRAM
bytes_per_word=16;words_s=448e9/bytes_per_word
res['stream_words_per_s_at_448']=words_s
res['input_bits_per_s_at_448']=448e9*8
res['and_ops_per_s_at_448_4_per_bitposition']=words_s*32*4
res['claim_bitops_per_s']=5.94e12
res['claim_over_input_bit_bound']=5.94e12/(448e9*8)
res['claim_over_and_bound']=5.94e12/(words_s*32*4)
res['min_thread_instr_per_word_model']=4+4+4+4+4  # 4 ld, 4 and, 4 popc, 4 add/mad..., loop
res['sub_clock_ns_at_2.572GHz']=1/2.572
json.dump(res,open('exp58_serial_mma_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
