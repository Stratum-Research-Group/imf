# IVX-32: numpy port of fused_blackwell_bit_associative_scan.cu (IMF d35ba310) plus the paper_523 listing variant. CPU only.
import numpy as np, json
def comb(sa,sb,fa,fb): return sa*fa, sa*fb+sb
def wscan(a,b,paper=False):
    a=a.copy();b=b.copy()
    off=1
    while off<32:
        oa=np.concatenate([np.zeros(off,a.dtype),a[:-off]]);ob=np.concatenate([np.zeros(off,b.dtype),b[:-off]])
        m=np.arange(32)>=off
        if paper:   # paper_523 lines 37-38: val.a updated first, then used in val.b
            na=np.where(m,a*oa,a);nb=np.where(m,na*ob+b,b)
        else:
            na=np.where(m,a*oa,a);nb=np.where(m,a*ob+b,b)
        a,b=na,nb;off*=2
    return a,b
def kernel(sym,lam,table,f,paper=False):
    T=len(sym);out=np.zeros(T,f);pa=f(1);pb=f(0)
    for ch in range((T+31)//32):
        t=ch*32+np.arange(32);a=np.where(t<T,f(lam),f(1)).astype(f);b=np.zeros(32,f)
        ok=t<T;b[ok]=table[sym[t[ok]]].astype(f)
        a,b=wscan(a,b,paper);b=a*pb+b;a=a*pa
        out[t[ok]]=b[ok];pa=a[31];pb=b[31]
    return out
def ref(sym,lam,table):
    h=0.0;o=[]
    for s in sym: h=lam*h+table[s];o.append(h)
    return np.array(o)
rng=np.random.default_rng(32);res={}
table=np.array([-1.5,-0.5,0.5,1.5])
for lam in (0.5,0.9,0.99,0.999):
    for f in (np.float64,np.float32):
        errs=[];perr=[]
        for _ in range(20):
            T=1024;sym=rng.integers(0,4,T);r=ref(sym,lam,table);k=kernel(sym,lam,table,f).astype(float)
            errs.append(np.abs(k-r).max()/np.abs(r).max())
        res[f"source_port_lam{lam}_{f.__name__}_T1024_max_rel_err"]=max(errs)
# paper listing variant
sym=rng.integers(0,4,256);r=ref(sym,0.9,table)
res["paper_listing_variant_lam0.9_T256_f64_max_rel_err"]=float(np.abs(kernel(sym,0.9,table,np.float64,True)-r).max()/np.abs(r).max())
res["source_port_lam0.9_T256_f64_max_rel_err"]=float(np.abs(kernel(sym,0.9,table,np.float64)-r).max()/np.abs(r).max())
# chunk boundaries and T not multiple of 32
for T in (1,31,32,33,100):
    sym=rng.integers(0,4,T);res[f"source_port_T{T}_f64_max_abs_err"]=float(np.abs(kernel(sym,0.9,table,np.float64)-ref(sym,0.9,table)).max())
# packed byte indexing when seq_len % 4 != 0 (line 85): [batch, seq_len//4, hidden]
def oob(batch,T,H):
    cap=batch*(T//4)*H;mx=0
    for b in range(batch):
        for t in range(T):
            for h in (0,H-1):
                idx=(b*(T//4)+t//4)*H+h;mx=max(mx,idx)
    return {"buffer_bytes_if_allocated_batch*(T//4)*H":cap,"max_index_read":mx,"reads_past_end":mx>=cap}
res["indexing_batch2_T30_H4"]=oob(2,30,4);res["indexing_batch2_T32_H4"]=oob(2,32,4)
# cross-batch aliasing: T=30 means t=28,29 map to row 7 = first row of next batch (T//4=7)
res["T30_note"]="t=28..29 -> t//4=7 == seq_len//4, i.e. the row that belongs to batch b+1 (or past the end for the last batch)"
# bandwidth arithmetic on paper figures
res["paper_arith"]={"output_bytes_per_transition":4,"implied_bytes_per_s_at_1.14e12_trans_s":4*1.14e12,"paper_bandwidth_bytes_per_s":418.4e9,"ratio":4*1.14e12/418.4e9,"paper_implied_peak_bytes_per_s_(418.4/0.934)":418.4e9/0.934,"max_trans_per_s_if_output_only_at_paper_bw":418.4e9/4}
res["paper_arith"]["chunk_latency_check_32steps_x64ch_in_0.09us_trans_per_s"]=32*64/0.09e-6
print(json.dumps(res,indent=1));json.dump(res,open("exp32_associative_scan_port.result.json","w"),indent=1)
