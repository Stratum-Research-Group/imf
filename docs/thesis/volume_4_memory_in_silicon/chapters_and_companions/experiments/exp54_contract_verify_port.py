import numpy as np, json
rng=np.random.default_rng(54)
VW=256;DL=4
def kernel_logit(h,Wrows,token,hdim,bd=128):
    """h:[hdim] codes0-3, Wrows[row][vocab_entry] codes0-3 for rows < hidden_words; emulates strided loop, warp0 reduce only"""
    hw_n=hdim//16; w_col=token//16; w_bit=token%16
    partial=np.zeros(bd)
    for tid in range(bd):
        a=0.0
        for hw in range(tid,hw_n,bd):
            wcode=Wrows[hw][(w_col%VW)*16+w_bit]
            for bit in range(16):
                a+=(h[hw*16+bit]-1.5)*(wcode-1.5)
        partial[tid]=a
    return partial[:32].sum(), partial.sum()   # warp-0 only (what tid0 gets) vs all threads
def run(hdim,vocab,token):
    h=rng.integers(0,4,hdim)
    Wfull=rng.integers(0,4,(hdim,vocab))          # intended [hidden_dim, vocab]
    Wrows=[Wfull[r] for r in range(hdim//16)]     # rows actually read by kernel (hw index)
    kw,ka=kernel_logit(h,[np.concatenate([w[:4096]]) if vocab>4096 else w for w in Wrows],token,hdim)
    intended=float(((h-1.5)*(Wfull[:,token]-1.5)).sum())
    return kw,ka,intended
res={}
# 1 shapes: d=4096 vocab 4096
kw,ka,it=run(4096,4096,1234)
res['d4096_v4096']=dict(kernel_tid0=kw,all_threads_sum=ka,intended_dot=it)
# fraction of hidden words that tid0 covers
for hd in (512,1024,2048,4096):
    hw=hd//16;cov=[i for i in range(hw) if (i%128)<32]
    res[f'warp0_word_coverage_d{hd}']=len(cov)/hw
# 2 aliasing at vocab 32768 (paper 495)
res['alias_tokens_per_column_at_vocab_32768']=32768/4096
res['token0_and_token4096_same_weight_index']=((0//16)%VW,0%16)==((4096//16)%VW,4096%16)
# 3 effective weight sharing: kernel logit == sum_hw (sum_bit h)*w[hw]  (all threads)
hd=1024;h=rng.integers(0,4,hd);Wr=rng.integers(0,4,(hd//16,4096));tok=777
_,all_=kernel_logit(h,Wr,tok,hd)
form=sum((h[hw*16:(hw+1)*16]-1.5).sum()*(Wr[hw][tok]-1.5) for hw in range(hd//16))
res['all_threads_equals_word_sum_formula']=abs(all_-form)<1e-9
# 4 acceptance rule + bonus
def accept(tok,target_p,draft_p):
    out=[None]*(DL+1);c=0
    for k in range(DL):
        if target_p[k]>=draft_p[k] or draft_p[k]<=0:
            out[c]=tok[k];c+=1
        else: break
    out[c]=tok[min(c,DL-1)];return c+1,out
n,o=accept([10,11,12,13],[5,-1,5,5],[1,2,1,1]); res['reject_at_k1']=dict(count=n,out=o)
n,o=accept([10,11,12,13],[5,5,5,5],[1,2,1,1]); res['all_accept']=dict(count=n,out=o)
n,o=accept([10,11,12,13],[-9,-9,-9,-9],[-1,-2,-3,-4]); res['negative_draft_values_always_accept']=dict(count=n,out=o)
# 5 scale of logit vs probability
res['max_abs_logit_d4096']=4096*1.5*1.5
res['paper_vocab_words_needed_32768']=32768//16
json.dump(res,open('exp54_contract_verify_port.result.json','w'),indent=1,default=float);print(json.dumps(res,indent=1,default=float))
