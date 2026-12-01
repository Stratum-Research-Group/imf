import numpy as np, json
rng=np.random.default_rng(53)
def kern(draft,mask_bits,u):
    K=len(draft);acc=0;out=[None]*(K+1)
    for k in range(K):
        t=draft[k];valid=(mask_bits[k][t//32]>>(t%32))&1
        if valid and u[k]<0.95: out[acc]=t;acc+=1
        else: break
    return acc,out
V=4096
# accepted-length distribution when every draft token valid
for K in (4,5):
    pass
def mean_acc(K,n=200000):
    u=rng.random((n,K));ok=(u<0.95);run=np.cumprod(ok,axis=1);return float(run.sum(1).mean())
res={}
for K in (4,5): res[f'mean_accepted_all_valid_K{K}']=mean_acc(K); res[f'closed_form_K{K}']=sum(0.95**k for k in range(1,K+1))
# acceptance vs p/q: draft with p/q=0.3 should be accepted w.p. 0.3; kernel accepts w.p. 0.95 whenever mask bit set
n=100000;acc=0
mask=[np.full(V//32,0xFFFFFFFF,np.uint32)]
for _ in range(n):
    a,_=kern([7],mask,[rng.random()]);acc+=a
res['kernel_accept_rate_any_pq_if_mask_set']=acc/n; res['standard_accept_rate_pq_0.3']=0.3; res['standard_accept_rate_pq_1.0']=1.0
# tail slot
a,out=kern([1,2,3,4,5],[np.full(V//32,0xFFFFFFFF,np.uint32)]*5,[0.1]*5)
res['all_accept_out']=[x for x in out];res['unwritten_recovery_slot_is_None']=out[5] is None
# arithmetic on the paper table
tab={'pytorch':(0.244,184.2,48.2),'unfused':(0.082,22.4,86.5),'fused':(0.018,0.0,136.8)}
step_ms_per_token_unf=1000/86.5; step_ms_per_token_fus=1000/136.8
res['ms_per_token_unfused']=step_ms_per_token_unf;res['ms_per_token_fused']=step_ms_per_token_fus
res['ms_per_token_saved']=step_ms_per_token_unf-step_ms_per_token_fus
res['verif_plus_sync_saved_ms']=(0.082-0.018)+(22.4-0.0)/1000
res['ratio_saved_throughput_to_saved_verify_min']=res['ms_per_token_saved']/res['verif_plus_sync_saved_ms']
res['verify_share_of_fused_token_time']=0.018/step_ms_per_token_fus
res['latency_ratio_pytorch_over_fused']=0.244/0.018
res['velocity_ratio']=136.8/48.2
json.dump(res,open('exp53_spec_verify_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
