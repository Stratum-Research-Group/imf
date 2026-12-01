# IVX-19: numpy ports of fused_blackwell_bit_berry_phase.cu and fused_blackwell_bit_lorentz_add.cu (IMF d35ba310). CPU only.
import numpy as np, json
rng=np.random.default_rng(19);res={}
def berry(re,im,f=np.float64):
    n=re.shape[0];prod=complex(1,0);pr=f(1);pi=f(0)
    for k in range(n):
        j=(k+1)%n;ov=np.sum(np.conj(re[k]+1j*im[k])*(re[j]+1j*im[j]))
        ov=complex(ov);prod*=ov
    return -np.arctan2(prod.imag,prod.real)
def state(theta,phi):
    v=np.zeros(16,complex);v[0]=np.cos(theta/2);v[1]=np.exp(1j*phi)*np.sin(theta/2);return v
# Bloch-sphere loop at polar angle theta; expected |gamma| = pi(1-cos theta) mod 2pi (solid angle/2)
for theta in (0.6,1.2,2.0):
    for n in (8,64,512):
        S=np.array([state(theta,2*np.pi*k/n) for k in range(n)])
        g=berry(S.real,S.imag)
        res[f"theta={theta},nodes={n}"]={"kernel_formula_phase":float(g),"expected_magnitude_pi(1-cos)":float(np.pi*(1-np.cos(theta)))}
# gauge invariance: random per-node phases
S=np.array([state(1.2,2*np.pi*k/64) for k in range(64)]);g0=berry(S.real,S.imag)
G=S*np.exp(1j*rng.uniform(0,2*np.pi,64))[:,None];g1=berry(G.real,G.imag)
res["gauge_invariance_abs_diff"]=float(abs(g0-g1))
# unnormalized states: arg unaffected by scale
U=S*rng.uniform(0.2,5,64)[:,None];res["scale_invariance_abs_diff"]=float(abs(g0-berry(U.real,U.imag)))
# Mobius
def mob(u,v,f=np.float64):
    u=u.astype(f);v=v.astype(f);d=np.sum(u*v);nu=np.sum(u*u);nv=np.sum(v*v)
    den=f(1)+f(2)*d+nu*nv
    if abs(den)<f(1e-7): den=f(1e-7) if den>=0 else f(-1e-7)
    return ((f(1)+f(2)*d+nv)*u+(f(1)-nu)*v)/den
def rb(r):
    x=rng.standard_normal(16);return x/np.linalg.norm(x)*r
inside=[];ref=[];comm=[];inv=[]
for t in range(2000):
    u=rb(rng.uniform(0,.95));v=rb(rng.uniform(0,.95));o=mob(u,v)
    inside.append(np.linalg.norm(o))
    # reference: Mobius addition of the standard form, c=1 (same formula, independent arrangement)
    nu=u@u;nv=v@v;d=u@v;ref.append(np.abs(o-((1+2*d+nv)*u+(1-nu)*v)/(1+2*d+nu*nv)).max())
    comm.append(np.abs(mob(u,v)-mob(v,u)).max());inv.append(np.abs(mob(-u,u)).max())
res["mobius_max_output_norm_inputs_<0.95"]=float(max(inside));res["mobius_max_noncommutativity"]=float(max(comm));res["mobius_max_|(-u)+u|"]=float(max(inv))
# float32 near boundary
bad=0;tot=2000
for t in range(tot):
    u=rb(0.99999);v=rb(0.99999);o=mob(u,v,np.float32)
    bad+= float(np.linalg.norm(o.astype(float)))>=1.0
res["float32_inputs_norm_0.99999_outputs_with_norm>=1"]=f"{bad}/{tot}"
# outside ball input
u=rb(1.5);v=rb(1.5);res["inputs_norm_1.5_output_norm"]=float(np.linalg.norm(mob(u,v)))
print(json.dumps(res,indent=1));json.dump(res,open("exp19_berry_mobius_port.result.json","w"),indent=1)
