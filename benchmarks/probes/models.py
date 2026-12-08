"""Probe models: identical embedding/readout around a swappable memory layer.

Layers (state sizes are floats per sequence, reported by `state_floats`; they are NOT equal across kinds):
  none : no memory (control)
  gdn  : REFERENCE gated delta rule written here for the probe (not the official GDN kernels)
  savg : IMF SAVG, via the repo's pytorch_reference_savg_scan (constant gamma_s/gamma_a)
  lie  : IMF ContinuousLieGroupSSM (fixed orthogonal rotator + skew write)
  hrr  : holographic HRR layer, loaded read-only from branch feat/holographic-llm via `git show`
"""
import importlib.util
import pathlib
import subprocess
import sys

import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class GDNRef(nn.Module):
    """S_t = a_t (S_{t-1} - b_t S_{t-1} k k^T) + b_t v k^T ; o_t = S_t q_t. a_t, b_t in (0,1), input dependent."""

    def __init__(self, d_model, d_state, erase=True):
        super().__init__()
        self.d = d_state
        self.erase = erase    # erase=False is the ablation: S_t = a_t S_{t-1} + b_t v k^T (no delta-rule subtraction)
        self.q, self.k, self.v = (nn.Linear(d_model, d_state, bias=False) for _ in range(3))
        self.a, self.b = nn.Linear(d_model, 1), nn.Linear(d_model, 1)
        self.o = nn.Linear(d_state, d_model, bias=False)
        self.state_floats = d_state * d_state

    def forward(self, x):
        B, T, _ = x.shape
        q = F.normalize(self.q(x), dim=-1)
        k = F.normalize(self.k(x), dim=-1)
        v = self.v(x)
        a = torch.sigmoid(self.a(x) + 3.0)            # start near "keep"
        b = torch.sigmoid(self.b(x))
        S = x.new_zeros(B, self.d, self.d)
        outs = []
        for t in range(T):
            kt = k[:, t]
            if self.erase:
                Sk = torch.bmm(S, kt.unsqueeze(-1))                              # [B,d,1]
                S = a[:, t, :, None] * (S - b[:, t, :, None] * torch.bmm(Sk, kt.unsqueeze(1))) \
                    + b[:, t, :, None] * torch.bmm(v[:, t].unsqueeze(-1), kt.unsqueeze(1))
            else:
                S = a[:, t, :, None] * S + b[:, t, :, None] * torch.bmm(v[:, t].unsqueeze(-1), kt.unsqueeze(1))
            outs.append(torch.bmm(S, q[:, t].unsqueeze(-1)).squeeze(-1))
        return self.o(torch.stack(outs, dim=1))


class SAVGLearnedGamma(nn.Module):
    """PROBE-ONLY variant of SAVG with INPUT-DEPENDENT decays (not the repo kernel):
        S_t = gs_t * S_{t-1} + g_t * sym_inc ;  A_t = ga_t * A_{t-1} + g_t * anti_inc ;  out_t = (S_t + A_t) q_t
    gs_t, ga_t in (0,1) come from sigmoid(Linear(x_t) + bias); biases start near the given init decays.
    With gs_t = gamma_s and ga_t = gamma_a constant this equals triton_savg_kernel.pytorch_reference_savg_scan.
    """

    def __init__(self, d_model, d_state, init_gs=0.95, init_ga=0.90, use_kernel=False):
        super().__init__()
        self.use_kernel = use_kernel   # True: imf.savg_pertoken_gamma Triton kernel on CUDA (same math)
        self.d = d_state
        self.u, self.v, self.q = (nn.Linear(d_model, d_state, bias=False) for _ in range(3))
        self.g = nn.Linear(d_model, 1)
        self.gam = nn.Linear(d_model, 2)
        with torch.no_grad():
            self.gam.weight.mul_(0.1)
            self.gam.bias.copy_(torch.logit(torch.tensor([init_gs, init_ga])))
        self.o = nn.Linear(d_state, d_model, bias=False)
        self.state_floats = 2 * d_state * d_state

    @staticmethod
    def scan(U, V, Q, g, gs, ga):
        B, T, D = U.shape
        S = U.new_zeros(B, D, D)
        A = U.new_zeros(B, D, D)
        outs = []
        for t in range(T):
            u, v = U[:, t], V[:, t]
            uv = torch.bmm(u.unsqueeze(2), v.unsqueeze(1))
            sym = 0.5 * (uv + uv.transpose(1, 2))
            anti = 0.5 * (uv - uv.transpose(1, 2))
            gt = g[:, t].view(B, 1, 1)
            S = gs[:, t].view(B, 1, 1) * S + gt * sym
            A = ga[:, t].view(B, 1, 1) * A + gt * anti
            outs.append(torch.bmm(S + A, Q[:, t].unsqueeze(2)).squeeze(2))
        return torch.stack(outs, dim=1)

    def forward(self, x):
        g = torch.sigmoid(self.g(x)).squeeze(-1)
        gam = torch.sigmoid(self.gam(x))
        if self.use_kernel and x.is_cuda:
            from imf.savg_pertoken_gamma import savg_scan_pertoken
            return self.o(savg_scan_pertoken(self.u(x), self.v(x), self.q(x), g, gam[..., 0], gam[..., 1]))
        return self.o(self.scan(self.u(x), self.v(x), self.q(x), g, gam[..., 0], gam[..., 1]))


class SAVGErase(nn.Module):
    """PROBE-ONLY: SAVG with learned per-token decays AND a delta-rule erase (not part of the repo layers).

    Net memory M = S + A reads out (S+A) q = u (v . q), so the KEY side is v. Per step, after decay:
        r_t = (S' + A') khat_t,  khat_t = v_t / |v_t|          (value currently stored for this key)
        e_t = -beta_t * r_t khat_t^T                            (delta-rule erase, beta_t in (0,1), input dependent)
        S_t = S' + g_t sym(u_t v_t^T) + sym(e_t) ;  A_t = A' + g_t anti(u_t v_t^T) + anti(e_t)
    Because sym(e) + anti(e) = e, the net memory changes by exactly e_t, i.e. M_t = M'(I - beta khat khat^T) + g u v^T.
    With beta = 0 it equals SAVGLearnedGamma.
    """

    def __init__(self, d_model, d_state, init_gs=0.95, init_ga=0.90):
        super().__init__()
        self.d = d_state
        self.u, self.v, self.q = (nn.Linear(d_model, d_state, bias=False) for _ in range(3))
        self.g = nn.Linear(d_model, 1)
        self.gam = nn.Linear(d_model, 2)
        self.beta = nn.Linear(d_model, 1)
        with torch.no_grad():
            self.gam.weight.mul_(0.1)
            self.gam.bias.copy_(torch.logit(torch.tensor([init_gs, init_ga])))
        self.o = nn.Linear(d_state, d_model, bias=False)
        self.state_floats = 2 * d_state * d_state

    @staticmethod
    def scan(U, V, Q, g, gs, ga, beta):
        B, T, D = U.shape
        S = U.new_zeros(B, D, D)
        A = U.new_zeros(B, D, D)
        outs = []
        for t in range(T):
            u, v = U[:, t], V[:, t]
            uv = torch.bmm(u.unsqueeze(2), v.unsqueeze(1))
            Sd = gs[:, t].view(B, 1, 1) * S
            Ad = ga[:, t].view(B, 1, 1) * A
            kh = F.normalize(v, dim=-1)
            r = torch.bmm(Sd + Ad, kh.unsqueeze(2))                          # [B, D, 1]
            e = -beta[:, t].view(B, 1, 1) * torch.bmm(r, kh.unsqueeze(1))     # [B, D, D]
            gt = g[:, t].view(B, 1, 1)
            S = Sd + gt * 0.5 * (uv + uv.transpose(1, 2)) + 0.5 * (e + e.transpose(1, 2))
            A = Ad + gt * 0.5 * (uv - uv.transpose(1, 2)) + 0.5 * (e - e.transpose(1, 2))
            outs.append(torch.bmm(S + A, Q[:, t].unsqueeze(2)).squeeze(2))
        return torch.stack(outs, dim=1)

    def forward(self, x):
        g = torch.sigmoid(self.g(x)).squeeze(-1)
        gam = torch.sigmoid(self.gam(x))
        beta = torch.sigmoid(self.beta(x)).squeeze(-1)
        return self.o(self.scan(self.u(x), self.v(x), self.q(x), g, gam[..., 0], gam[..., 1], beta))


class GDN2Ref(nn.Module):
    """GDN-2-STYLE reference (my simplified reading of the abstract of arXiv 2605.22791, NOT the paper's code):
    erase and write are separate, channel-wise gates.
      S_t = a_t * S_{t-1} (I - e_t^T-weighted k k^T) + (w_t * v_t) k_t^T
    with e_t in (0,1)^d on the key side (erase) and w_t in (0,1)^d on the value side (write).
    """

    def __init__(self, d_model, d_state):
        super().__init__()
        self.d = d_state
        self.q, self.k, self.v = (nn.Linear(d_model, d_state, bias=False) for _ in range(3))
        self.a = nn.Linear(d_model, 1)
        self.e, self.w = nn.Linear(d_model, d_state), nn.Linear(d_model, d_state)
        self.o = nn.Linear(d_state, d_model, bias=False)
        self.state_floats = d_state * d_state

    def forward(self, x):
        B, T, _ = x.shape
        q = F.normalize(self.q(x), dim=-1)
        k = F.normalize(self.k(x), dim=-1)
        v = self.v(x)
        a = torch.sigmoid(self.a(x) + 3.0)
        e = torch.sigmoid(self.e(x))          # erase strength per key channel
        w = torch.sigmoid(self.w(x))          # write strength per value channel
        S = x.new_zeros(B, self.d, self.d)
        outs = []
        for t in range(T):
            kt = k[:, t]
            ke = (e[:, t] * kt).unsqueeze(1)                                        # [B,1,d] erase direction
            S = a[:, t, :, None] * (S - torch.bmm(torch.bmm(S, kt.unsqueeze(-1)), ke)) \
                + torch.bmm((w[:, t] * v[:, t]).unsqueeze(-1), kt.unsqueeze(1))
            outs.append(torch.bmm(S, q[:, t].unsqueeze(-1)).squeeze(-1))
        return self.o(torch.stack(outs, dim=1))


class SAVGLayer(nn.Module):
    def __init__(self, d_model, d_state, gamma_s=0.999, gamma_a=0.990):
        super().__init__()
        self.gamma_s, self.gamma_a = gamma_s, gamma_a
        from triton_savg_kernel import pytorch_reference_savg_scan, SAVGScanFunction
        self.scan = pytorch_reference_savg_scan
        self._kernel = SAVGScanFunction   # repo Triton kernel (gamma as constexpr), used on CUDA
        self.u, self.v, self.q = (nn.Linear(d_model, d_state, bias=False) for _ in range(3))
        self.g = nn.Linear(d_model, 1)
        self.o = nn.Linear(d_state, d_model, bias=False)
        self.state_floats = 2 * d_state * d_state

    def forward(self, x):
        g = torch.sigmoid(self.g(x)).squeeze(-1)
        if x.is_cuda:
            out = self._kernel.apply(self.u(x).contiguous(), self.v(x).contiguous(), self.q(x).contiguous(),
                                     g.contiguous(), self.gamma_s, self.gamma_a, True)
        else:
            out = self.scan(self.u(x), self.v(x), self.q(x), g, self.gamma_s, self.gamma_a)
        return self.o(out)


class LieLayer(nn.Module):
    def __init__(self, d_model, heads):
        super().__init__()
        from imf.continuous_lie_ssm import ContinuousLieGroupSSM
        self.m = ContinuousLieGroupSSM(d_model=d_model, num_heads=heads)
        self.state_floats = heads * self.m.head_dim ** 2

    def forward(self, x):
        return self.m(x)


def _import_from_branch(branch, path, modname, cache=pathlib.Path("/tmp/imf_probe_branch_files")):
    """Read-only: `git show` the file into a temp dir and import it from there (Triton needs a real source file)."""
    src = subprocess.check_output(["git", "show", f"{branch}:{path}"], cwd=ROOT, text=True)
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / (modname.replace(".", "_") + ".py")
    f.write_text(src)
    spec = importlib.util.spec_from_file_location(modname, f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


def load_hrr_class(branch="feat/holographic-llm"):
    """Loads HolographicHRRState (and its fused Triton scan kernel) from the branch without checking it out."""
    _import_from_branch(branch, "imf/kernels/triton_fused_hrr_cayley.py", "imf.kernels.triton_fused_hrr_cayley")
    return _import_from_branch(branch, "imf/holographic_hrr_layer.py", "holo_hrr_from_branch").HolographicHRRState


class HRRLayer(nn.Module):
    def __init__(self, d_model, dim):
        super().__init__()
        self.inp, self.out = nn.Linear(d_model, dim, bias=False), nn.Linear(dim, d_model, bias=False)
        self.h = load_hrr_class()(dim)
        self.state_floats = dim

    def forward(self, x):
        return self.out(self.h(self.inp(x)))


class RealMH(nn.Module):
    """The REPO's MultiHeadSAVGLayer (real gate, out_proj and polytope modulation), supporting:
    constant gamma, per_token_gamma, erase, wy_chunked, decoupled_write (H2), sym_only (H1a), and CRAM head (Item 5).
    """

    def __init__(
        self,
        d_model,
        heads=4,
        per_token_gamma=False,
        erase=False,
        preset="decayotton_orthoplex",
        wy_chunked=False,
        decoupled_write=False,
        sym_only=False,
        cram_head=False,
    ):
        super().__init__()
        from multihead_savg import MultiHeadSAVGLayer
        self.layer = MultiHeadSAVGLayer(
            d_model=d_model, num_heads=heads, preset=preset,
            per_token_gamma=per_token_gamma, erase=erase,
            wy_chunked=wy_chunked, decoupled_write=decoupled_write, sym_only=sym_only,
        )
        channels = 1 if sym_only else 2
        self.state_floats = heads * channels * (d_model // heads) ** 2
        if cram_head:
            from imf.holographic_entanglement_pipeline import CRAMEquilibriumHead
            self.cram = CRAMEquilibriumHead(d_model=d_model, num_attractors=64, max_steps=8, eps=1e-3)
        else:
            self.cram = None

    def forward(self, x):
        out = self.layer(x)
        return self.cram(out) if self.cram is not None else out


class SharedBasisDirSAVG(nn.Module):
    """
    H1a Shared-Entity-Basis Bigram SAVG probe (matched ~512 state floats):
    Binds previous token's entity projection u_t = W(x_{t-1}) with current token's entity projection v_t = W(x_t)
    using a SHARED entity basis W, and reads out via query conditioned on (x_{t-1}, x_t) (e.g. [QFWD, node] vs [QREV, node]).
    - sym_only=False: dual-decay S (gamma_s) + A (gamma_a), breaking u <-> v exchange symmetry via A = 0.5(u v^T - v u^T).
    - sym_only=True : symmetric-only S = 0.5(u v^T + v u^T) at matched state floats (d_eff = round(sqrt(2) * d_state)).
    """

    def __init__(self, d_model, d_state=16, sym_only=False):
        super().__init__()
        from imf.savg_pertoken_gamma import make_gamma_head
        from imf.savg_wy_chunked import savg_scan_wy_chunked
        self._scan = savg_scan_wy_chunked
        self.sym_only = sym_only
        d_eff = int(round(d_state * 1.41421356)) if sym_only else d_state
        self.d = d_eff
        self.entity_w = nn.Linear(d_model, d_eff, bias=False)
        self.g = nn.Linear(2 * d_model, 1)
        self.gam = make_gamma_head(d_model, 1, 0.98, 0.95)
        self.q_h0 = nn.Linear(2 * d_model, d_eff, bias=False)
        self.q_h1 = nn.Linear(2 * d_model, d_eff, bias=False)
        self.o = nn.Linear(2 * d_eff, d_model, bias=False)
        self.state_floats = (1 if sym_only else 2) * d_eff * d_eff

    def forward(self, x):
        B, T, D = x.shape
        x_prev = F.pad(x[:, :-1, :], (0, 0, 1, 0))
        pair_ctx = torch.cat([x_prev, x], dim=-1)
        u = self.entity_w(x_prev)
        v = self.entity_w(x)
        q0 = self.q_h0(pair_ctx)
        q1 = self.q_h1(pair_ctx)
        g = torch.sigmoid(self.g(pair_ctx)).squeeze(-1)
        gam = torch.sigmoid(self.gam(x))
        be = torch.zeros_like(g)
        # With beta=0: S(v, u) == S(u, v) and A(v, u) == -A(u, v), so y0=(S+A)q0 and y1=(S-A)q1=(S+A)^T q1
        # read from the exact same single (S, A) state! When sym_only=True (A=0), both reduce to S q0 and S q1.
        y0 = self._scan(u, v, q0, g, gam[..., 0], gam[..., 1], be, sym_only=self.sym_only)
        y1 = self._scan(v, u, q1, g, gam[..., 0], gam[..., 1], be, sym_only=self.sym_only)
        return self.o(torch.cat([y0, y1], dim=-1))


class InputDependentCayleyLieSSM(nn.Module):
    """
    H4 Input-Dependent Orthogonal Cayley Lie SSM (arXiv:2611.17162 & 2609.24797):
    Replaces ContinuousLieGroupSSM's fixed commuting rotator U = exp(dt A_0) with an
    input-dependent skew-symmetric generator A(x_t) = 0.5 * (G(x_t) - G(x_t)^T) per head
    and exact orthogonal Cayley transition:
        U_t = (I - A_t)(I + A_t)^{-1} in SO(d_h),   U_t^T U_t == I
        S_t = U_t S_{t-1} + v_t k_t^T
    Non-commuting U(x_1) U(x_2) != U(x_2) U(x_1) enables non-abelian group (S5) state tracking.
    """

    def __init__(self, d_model, heads=8):
        super().__init__()
        assert d_model % heads == 0
        self.heads = heads
        self.dh = d_model // heads
        self.gen_proj = nn.Linear(d_model, heads * self.dh * self.dh, bias=True)
        nn.init.normal_(self.gen_proj.weight, mean=0.0, std=0.05)
        nn.init.zeros_(self.gen_proj.bias)
        self.k_proj = nn.Linear(d_model, d_model, bias=False)
        self.v_proj = nn.Linear(d_model, d_model, bias=False)
        self.q_proj = nn.Linear(d_model, d_model, bias=False)
        self.write_gate = nn.Linear(d_model, heads)
        self.out_proj = nn.Linear(d_model, d_model, bias=False)
        self.state_floats = heads * self.dh * self.dh

    def forward(self, x):
        B, T, D = x.shape
        H, dh = self.heads, self.dh
        raw_g = self.gen_proj(x).view(B, T, H, dh, dh).float()
        A = 0.5 * (raw_g - raw_g.transpose(-1, -2))
        eye = torch.eye(dh, device=x.device, dtype=torch.float32)
        # Batched parallel Cayley solve across ALL (B, T, H) simultaneously!
        U_all = torch.linalg.solve(eye + A, eye - A)  # [B, T, H, dh, dh], exact SO(dh)

        k = F.normalize(self.k_proj(x).view(B, T, H, dh).float(), dim=-1)
        v = self.v_proj(x).view(B, T, H, dh).float()
        q = self.q_proj(x).view(B, T, H, dh).float()
        w = torch.sigmoid(self.write_gate(x)).float().view(B, T, H, 1, 1)

        S = x.new_zeros(B, H, dh, dh, dtype=torch.float32)
        outs = []
        for t in range(T):
            S = torch.matmul(U_all[:, t], S) + w[:, t] * torch.matmul(v[:, t].unsqueeze(-1), k[:, t].unsqueeze(-2))
            outs.append(torch.matmul(S, q[:, t].unsqueeze(-1)).squeeze(-1))
        y = torch.stack(outs, dim=1).reshape(B, T, D).to(x.dtype)
        return self.out_proj(y)


class NoMem(nn.Module):
    state_floats = 0

    def __init__(self, d_model):
        super().__init__()
        self.f = nn.Linear(d_model, d_model)

    def forward(self, x):
        return self.f(x)


# preset "round1": sizes used in probe round 1 (state NOT matched).
# preset "m512":   state ~512 floats per layer for every kind (gdn 22^2=484, savg 2*16^2, lie 8 heads*8^2, hrr 512).
_PRESETS = {
    "round1": dict(gdn=32, savg=22, lie=4, hrr=128),
    "m512": dict(gdn=22, savg=16, lie=8, hrr=512),
}


def make_layer(kind, d_model=64, preset="round1"):
    z = _PRESETS[preset]
    if kind.startswith("savg@"):                       # e.g. "savg@0.95:0.9" = constant gamma_s, gamma_a
        gs, ga = (float(t) for t in kind[5:].split(":"))
        return SAVGLayer(d_model, z["savg"], gamma_s=gs, gamma_a=ga)
    return {"none": lambda: NoMem(d_model), "gdn": lambda: GDNRef(d_model, z["gdn"]),
            "gdn2": lambda: GDN2Ref(d_model, z["gdn"]),
            "gdn_noerase": lambda: GDNRef(d_model, z["gdn"], erase=False),
            "savg": lambda: SAVGLayer(d_model, z["savg"]),
            "savg_learn": lambda: SAVGLearnedGamma(d_model, z["savg"]),
            "savg_learn_erase": lambda: SAVGErase(d_model, z["savg"]),
            "savg_learn_k": lambda: SAVGLearnedGamma(d_model, z["savg"], use_kernel=True),
            "savg_fast": lambda: SAVGLayer(d_model, z["savg"], gamma_s=0.90, gamma_a=0.80), "lie": lambda: LieLayer(d_model, z["lie"]),
            "hrr": lambda: HRRLayer(d_model, z["hrr"]),
            "mh_const": lambda: RealMH(d_model),
            "mh_pt": lambda: RealMH(d_model, per_token_gamma=True),
            "mh_pt_erase": lambda: RealMH(d_model, per_token_gamma=True, erase=True),
            "mh_pt_erase_wy": lambda: RealMH(d_model, per_token_gamma=True, erase=True, wy_chunked=True),
            "mh_pt_erase_gdn2": lambda: RealMH(d_model, per_token_gamma=True, erase=True, decoupled_write=True),
            "mh_pt_erase_cram": lambda: RealMH(d_model, per_token_gamma=True, erase=True, cram_head=True),
            "savg_dir_dual": lambda: SharedBasisDirSAVG(d_model, z["savg"], sym_only=False),
            "savg_dir_sym": lambda: SharedBasisDirSAVG(d_model, z["savg"], sym_only=True),
            "lie_id": lambda: InputDependentCayleyLieSSM(d_model, z["lie"])}[kind]()


class ProbeNet(nn.Module):
    """embed -> [pre-norm residual memory layer] x depth -> last-position classifier. No positional encoding."""

    def __init__(self, kind, vocab, n_classes, d_model=64, depth=1, preset="round1"):
        super().__init__()
        self.emb = nn.Embedding(vocab, d_model)
        self.layers = nn.ModuleList([make_layer(kind, d_model, preset) for _ in range(depth)])
        self.norms = nn.ModuleList([nn.LayerNorm(d_model) for _ in range(depth)])
        self.head = nn.Sequential(nn.LayerNorm(d_model), nn.Linear(d_model, d_model), nn.GELU(), nn.Linear(d_model, n_classes))
        self.state_floats = sum(l.state_floats for l in self.layers)
        self.n_params = sum(p.numel() for p in self.parameters())

    def forward(self, x, all_positions=False):
        h = self.emb(x)
        for layer, norm in zip(self.layers, self.norms):
            h = h + layer(norm(h))
        return self.head(h if all_positions else h[:, -1])
