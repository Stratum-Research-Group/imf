import numpy as np, json, math
c1,c2,c3,c4=0.5,0.3989422804,-0.06649038,0.005540865
def poly(x):
    x2=x*x;x3=x2*x;x5=x3*x2
    p=c1*x+c2*x2+c3*x3+c4*x5
    return np.where(x>3,x,np.where(x<-3,0.0,np.maximum(0.0,p)))
erf=np.vectorize(math.erf)
def gelu(x): return 0.5*x*(1+erf(x/math.sqrt(2)))
def gelu_tanh(x): return 0.5*x*(1+np.tanh(math.sqrt(2/math.pi)*(x+0.044715*x**3)))
x=np.linspace(-6,6,24001)
P=poly(x);G=gelu(x);T=gelu_tanh(x)
err=np.abs(P-G)
def seg(lo,hi):
    m=(x>=lo)&(x<=hi);i=np.argmax(err*m);return dict(max=float(err[i]),at=float(x[i]))
# sign agreement (bitplane bit = act>0)
bit_p=P>0;bit_g=G>0
mism=int((bit_p!=bit_g).sum())
res=dict(max_err_all=seg(-6,6),max_err_in_pm3=seg(-3,3),max_err_abs_x_gt3=seg(3.0001,6),max_err_neg=seg(-6,-3.0001),
 jump_at_plus3=float(poly(np.array([3.0]))[0]-poly(np.array([3.0001]))[0]),
 poly_at_3=float(poly(np.array([3.0]))[0]),gelu_at_3=float(gelu(np.array([3.0]))[0]),
 poly_at_minus3_inside=float((c1*-3+c2*9+c3*-27+c4*-243)),gelu_at_minus3=float(gelu(np.array([-3.0]))[0]),
 poly_at_minus_1=float(poly(np.array([-1.0]))[0]),gelu_at_minus_1=float(gelu(np.array([-1.0]))[0]),
 poly_at_minus_0p5=float(poly(np.array([-0.5]))[0]),gelu_at_minus_0p5=float(gelu(np.array([-0.5]))[0]),
 gelu_min=float(G.min()),gelu_argmin=float(x[np.argmin(G)]),
 frac_negative_gelu_region=float((G<0).mean()),poly_negative_values=int((P<0).sum()),
 bit_sign_mismatch=mism,n=len(x),mismatch_frac=mism/len(x),
 max_err_tanh_vs_erf=float(np.abs(T-G).max()))
json.dump(res,open('exp51_polynomial_gelu_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
m=(x>=-3)&(x<=3)
ok=err<=0.0031
r2=dict(frac_in_pm3_within_0p0031=float(ok[m].mean()),
 within_range=[float(x[ok&m].min()),float(x[ok&m].max())] if (ok&m).any() else None,
 err_at={str(v):float(abs(poly(np.array([v]))[0]-gelu(np.array([v]))[0])) for v in (-3,-2.5,-2,-1,0,0.5,1,2,2.9,3)},
 mismatch_x_ranges=[float(x[bit_p!=bit_g].min()),float(x[bit_p!=bit_g].max())],
 mismatch_pos_x=int(((bit_p!=bit_g)&(x>0)).sum()),mismatch_neg_x=int(((bit_p!=bit_g)&(x<0)).sum()))
res.update(r2);json.dump(res,open('exp51_polynomial_gelu_port.result.json','w'),indent=1);print(json.dumps(r2,indent=1))
