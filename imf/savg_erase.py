"""
imf/savg_erase.py
SAVG scan with per-token decays AND a delta-rule erase (opt-in extension of imf/savg_pertoken_gamma.py).

Per step (u, v, q: [D]; scalars g, gs, ga, beta; S, A: [D, D]):
    Sd = gs * S_{t-1};  Ad = ga * A_{t-1};  M = Sd + Ad
    kh = v / nu,  nu = sqrt(v.v + 1e-24)                    (key side is v: the read is (S+A) q = u (v . q))
    r  = M kh                                                (value currently stored for this key)
    e  = -beta * r kh^T                                      (delta-rule erase)
    S_t = Sd + g sym(u v^T) + sym(e);   A_t = Ad + g anti(u v^T) + anti(e)
    out_t = (S_t + A_t) q_t
Since sym(e) + anti(e) = e, the net memory is M_t = M (I - beta kh kh^T) + g u v^T.
With beta = 0 this is exactly savg_pertoken_gamma's scan.

Adjoint (a_S, a_A = dL/dS_t, dL/dA_t including contributions from the future; G = sym(a_S) + anti(a_A)):
    dQ_t  = (S_t + A_t)^T dout_t ;  a_S += sym(dout q^T), a_A += anti(dout q^T)
    dg_t  = <G, u v^T>            dbeta_t = - r^T G kh
    dr    = -beta G kh            dkh = -beta G^T r + M^T dr          dM = dr kh^T
    dSd   = a_S + dM              dAd = a_A + dM
    dgs_t = <dSd, S_{t-1}>        dga_t = <dAd, A_{t-1}>
    dU_t  = g G v                 dV_t = g G^T u + (dkh - kh (kh . dkh)) / nu
    a_S <- gs * dSd               a_A <- ga * dAd
"""

import torch

try:
    import triton
    import triton.language as tl
    HAS_TRITON = True
except ImportError:  # pragma: no cover
    HAS_TRITON = False

_EPS2 = 1e-24


def _sym(x):
    return 0.5 * (x + x.transpose(-1, -2))


def _anti(x):
    return 0.5 * (x - x.transpose(-1, -2))


def pytorch_reference_savg_scan_erase(U, V, Q, g, gs, ga, beta):
    """Differentiable reference. U,V,Q: [B,T,D]; g,gs,ga,beta: [B,T]."""
    B, T, D = U.shape
    S = U.new_zeros(B, D, D)
    A = U.new_zeros(B, D, D)
    outs = []
    for t in range(T):
        u, v = U[:, t], V[:, t]
        P = torch.bmm(u.unsqueeze(2), v.unsqueeze(1))
        Sd = gs[:, t].view(B, 1, 1) * S
        Ad = ga[:, t].view(B, 1, 1) * A
        nu = torch.sqrt((v * v).sum(-1, keepdim=True) + _EPS2)
        kh = v / nu
        r = torch.bmm(Sd + Ad, kh.unsqueeze(2))
        e = -beta[:, t].view(B, 1, 1) * torch.bmm(r, kh.unsqueeze(1))
        gt = g[:, t].view(B, 1, 1)
        S = Sd + gt * _sym(P) + _sym(e)
        A = Ad + gt * _anti(P) + _anti(e)
        outs.append(torch.bmm(S + A, Q[:, t].unsqueeze(2)).squeeze(2))
    return torch.stack(outs, dim=1)


def analytic_savg_backward_erase(U, V, Q, g, gs, ga, beta, grad_out):
    """Exact reverse-mode gradients (module docstring). Returns dU, dV, dQ, dg, dgs, dga, dbeta."""
    B, T, D = U.shape
    dU, dV, dQ = torch.zeros_like(U), torch.zeros_like(V), torch.zeros_like(Q)
    dg, dgs, dga, dbeta = (torch.zeros_like(g) for _ in range(4))

    S_f, A_f = [], []
    S = U.new_zeros(B, D, D)
    A = U.new_zeros(B, D, D)
    for t in range(T):
        u, v = U[:, t], V[:, t]
        P = torch.bmm(u.unsqueeze(2), v.unsqueeze(1))
        Sd = gs[:, t].view(B, 1, 1) * S
        Ad = ga[:, t].view(B, 1, 1) * A
        nu = torch.sqrt((v * v).sum(-1, keepdim=True) + _EPS2)
        kh = v / nu
        r = torch.bmm(Sd + Ad, kh.unsqueeze(2))
        e = -beta[:, t].view(B, 1, 1) * torch.bmm(r, kh.unsqueeze(1))
        gt = g[:, t].view(B, 1, 1)
        S = Sd + gt * _sym(P) + _sym(e)
        A = Ad + gt * _anti(P) + _anti(e)
        S_f.append(S)
        A_f.append(A)

    aS = U.new_zeros(B, D, D)
    aA = U.new_zeros(B, D, D)
    zero = U.new_zeros(B, D, D)
    for t in reversed(range(T)):
        u, v, q, do = U[:, t], V[:, t], Q[:, t], grad_out[:, t]
        gt = g[:, t].view(B, 1, 1)
        bt = beta[:, t].view(B, 1, 1)
        S_prev = S_f[t - 1] if t > 0 else zero
        A_prev = A_f[t - 1] if t > 0 else zero

        dQ[:, t] = torch.bmm((S_f[t] + A_f[t]).transpose(1, 2), do.unsqueeze(-1)).squeeze(-1)
        d_net = torch.bmm(do.unsqueeze(-1), q.unsqueeze(-2))
        aS = aS + _sym(d_net)
        aA = aA + _anti(d_net)
        G = _sym(aS) + _anti(aA)

        P = torch.bmm(u.unsqueeze(2), v.unsqueeze(1))
        Sd = gs[:, t].view(B, 1, 1) * S_prev
        Ad = ga[:, t].view(B, 1, 1) * A_prev
        M = Sd + Ad
        nu = torch.sqrt((v * v).sum(-1, keepdim=True) + _EPS2)          # [B,1]
        kh = (v / nu).unsqueeze(2)                                      # [B,D,1]
        r = torch.bmm(M, kh)                                            # [B,D,1]

        Gkh = torch.bmm(G, kh)
        dg[:, t] = (G * P).sum(dim=(1, 2))
        dbeta[:, t] = -(r * Gkh).sum(dim=(1, 2))
        dr = -bt * Gkh                                                  # [B,D,1]
        dkh = -bt * torch.bmm(G.transpose(1, 2), r) + torch.bmm(M.transpose(1, 2), dr)
        dM = torch.bmm(dr, kh.transpose(1, 2))
        dSd = aS + dM
        dAd = aA + dM
        dgs[:, t] = (dSd * S_prev).sum(dim=(1, 2))
        dga[:, t] = (dAd * A_prev).sum(dim=(1, 2))

        dU[:, t] = gt.view(B, 1) * torch.bmm(G, v.unsqueeze(-1)).squeeze(-1)
        dv_P = gt.view(B, 1) * torch.bmm(G.transpose(1, 2), u.unsqueeze(-1)).squeeze(-1)
        dkh_s = dkh.squeeze(2)
        khs = kh.squeeze(2)
        dv_kh = (dkh_s - khs * (khs * dkh_s).sum(-1, keepdim=True)) / nu
        dV[:, t] = dv_P + dv_kh

        aS = gs[:, t].view(B, 1, 1) * dSd
        aA = ga[:, t].view(B, 1, 1) * dAd
    return dU, dV, dQ, dg, dgs, dga, dbeta


if HAS_TRITON:

    @triton.jit
    def _er_fwd_kernel(
        U_ptr, V_ptr, Q_ptr, g_ptr, gs_ptr, ga_ptr, be_ptr, Out_ptr,
        T, D,
        s_ub, s_ut, s_ud, s_vb, s_vt, s_vd, s_qb, s_qt, s_qd,
        s_gb, s_gt, s_ob, s_ot, s_od,
        BLOCK_D: tl.constexpr,
    ):
        pid_b = tl.program_id(axis=0)
        o = tl.arange(0, BLOCK_D)
        m = o < D
        S = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        A = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        for t in range(0, T):
            u = tl.load(U_ptr + pid_b * s_ub + t * s_ut + o * s_ud, mask=m, other=0.0)
            v = tl.load(V_ptr + pid_b * s_vb + t * s_vt + o * s_vd, mask=m, other=0.0)
            q = tl.load(Q_ptr + pid_b * s_qb + t * s_qt + o * s_qd, mask=m, other=0.0)
            g = tl.load(g_ptr + pid_b * s_gb + t * s_gt)
            gs = tl.load(gs_ptr + pid_b * s_gb + t * s_gt)
            ga = tl.load(ga_ptr + pid_b * s_gb + t * s_gt)
            be = tl.load(be_ptr + pid_b * s_gb + t * s_gt)
            Sd = gs * S
            Ad = ga * A
            nu = tl.sqrt(tl.sum(v.to(tl.float32) * v.to(tl.float32)) + 1e-24)
            kh = v / nu
            r = tl.sum((Sd + Ad) * kh[None, :], axis=1)
            e = -be * (r[:, None] * kh[None, :])
            P = u[:, None] * v[None, :]
            S = Sd + g * 0.5 * (P + tl.trans(P)) + 0.5 * (e + tl.trans(e))
            A = Ad + g * 0.5 * (P - tl.trans(P)) + 0.5 * (e - tl.trans(e))
            out = tl.sum((S + A) * q[None, :], axis=1)
            tl.store(Out_ptr + pid_b * s_ob + t * s_ot + o * s_od, out, mask=m)

    @triton.jit
    def _er_bwd_kernel(
        U_ptr, V_ptr, Q_ptr, g_ptr, gs_ptr, ga_ptr, be_ptr, dOut_ptr,
        dU_ptr, dV_ptr, dQ_ptr, dg_ptr, dgs_ptr, dga_ptr, dbe_ptr,
        Sf_ptr, Af_ptr,
        T, D,
        s_ub, s_ut, s_ud, s_vb, s_vt, s_vd, s_qb, s_qt, s_qd,
        s_gb, s_gt, s_dob, s_dot, s_dod,
        s_dub, s_dut, s_dud, s_dvb, s_dvt, s_dvd, s_dqb, s_dqt, s_dqd,
        s_sb, s_st, s_sd1, s_sd2,
        BLOCK_D: tl.constexpr,
    ):
        pid_b = tl.program_id(axis=0)
        o = tl.arange(0, BLOCK_D)
        m = o < D
        m2d = m[:, None] & m[None, :]

        # forward sweep: save S_t, A_t
        S = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        A = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        for t in range(0, T):
            u = tl.load(U_ptr + pid_b * s_ub + t * s_ut + o * s_ud, mask=m, other=0.0)
            v = tl.load(V_ptr + pid_b * s_vb + t * s_vt + o * s_vd, mask=m, other=0.0)
            g = tl.load(g_ptr + pid_b * s_gb + t * s_gt)
            gs = tl.load(gs_ptr + pid_b * s_gb + t * s_gt)
            ga = tl.load(ga_ptr + pid_b * s_gb + t * s_gt)
            be = tl.load(be_ptr + pid_b * s_gb + t * s_gt)
            Sd = gs * S
            Ad = ga * A
            nu = tl.sqrt(tl.sum(v.to(tl.float32) * v.to(tl.float32)) + 1e-24)
            kh = v / nu
            r = tl.sum((Sd + Ad) * kh[None, :], axis=1)
            e = -be * (r[:, None] * kh[None, :])
            P = u[:, None] * v[None, :]
            S = Sd + g * 0.5 * (P + tl.trans(P)) + 0.5 * (e + tl.trans(e))
            A = Ad + g * 0.5 * (P - tl.trans(P)) + 0.5 * (e - tl.trans(e))
            off = pid_b * s_sb + t * s_st + o[:, None] * s_sd1 + o[None, :] * s_sd2
            tl.store(Sf_ptr + off, S, mask=m2d)
            tl.store(Af_ptr + off, A, mask=m2d)

        # reverse adjoint sweep
        aS = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        aA = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        for t_step in range(0, T):
            t = T - 1 - t_step
            u = tl.load(U_ptr + pid_b * s_ub + t * s_ut + o * s_ud, mask=m, other=0.0)
            v = tl.load(V_ptr + pid_b * s_vb + t * s_vt + o * s_vd, mask=m, other=0.0)
            q = tl.load(Q_ptr + pid_b * s_qb + t * s_qt + o * s_qd, mask=m, other=0.0)
            do = tl.load(dOut_ptr + pid_b * s_dob + t * s_dot + o * s_dod, mask=m, other=0.0)
            g = tl.load(g_ptr + pid_b * s_gb + t * s_gt)
            gs = tl.load(gs_ptr + pid_b * s_gb + t * s_gt)
            ga = tl.load(ga_ptr + pid_b * s_gb + t * s_gt)
            be = tl.load(be_ptr + pid_b * s_gb + t * s_gt)

            off_t = pid_b * s_sb + t * s_st + o[:, None] * s_sd1 + o[None, :] * s_sd2
            off_p = pid_b * s_sb + (t - 1) * s_st + o[:, None] * s_sd1 + o[None, :] * s_sd2
            has_prev = t > 0
            s_t = tl.load(Sf_ptr + off_t, mask=m2d, other=0.0)
            a_t = tl.load(Af_ptr + off_t, mask=m2d, other=0.0)
            s_p = tl.load(Sf_ptr + off_p, mask=m2d & has_prev, other=0.0)
            a_p = tl.load(Af_ptr + off_p, mask=m2d & has_prev, other=0.0)

            dq = tl.sum(tl.trans(s_t + a_t) * do[None, :], axis=1)
            tl.store(dQ_ptr + pid_b * s_dqb + t * s_dqt + o * s_dqd, dq, mask=m)

            d_net = do[:, None] * q[None, :]
            aS = aS + 0.5 * (d_net + tl.trans(d_net))
            aA = aA + 0.5 * (d_net - tl.trans(d_net))
            G = 0.5 * (aS + tl.trans(aS)) + 0.5 * (aA - tl.trans(aA))

            P = u[:, None] * v[None, :]
            Sd = gs * s_p
            Ad = ga * a_p
            M = Sd + Ad
            nu = tl.sqrt(tl.sum(v.to(tl.float32) * v.to(tl.float32)) + 1e-24)
            kh = v / nu
            r = tl.sum(M * kh[None, :], axis=1)
            Gkh = tl.sum(G * kh[None, :], axis=1)

            tl.store(dg_ptr + pid_b * s_gb + t * s_gt, tl.sum(G * P))
            tl.store(dbe_ptr + pid_b * s_gb + t * s_gt, -tl.sum(r * Gkh))
            dr = -be * Gkh
            dkh = -be * tl.sum(tl.trans(G) * r[None, :], axis=1) + tl.sum(tl.trans(M) * dr[None, :], axis=1)
            dM = dr[:, None] * kh[None, :]
            dSd = aS + dM
            dAd = aA + dM
            tl.store(dgs_ptr + pid_b * s_gb + t * s_gt, tl.sum(dSd * s_p))
            tl.store(dga_ptr + pid_b * s_gb + t * s_gt, tl.sum(dAd * a_p))

            du = g * tl.sum(G * v[None, :], axis=1)
            dv_p = g * tl.sum(tl.trans(G) * u[None, :], axis=1)
            dv_kh = (dkh - kh * tl.sum(kh * dkh)) / nu
            tl.store(dU_ptr + pid_b * s_dub + t * s_dut + o * s_dud, du, mask=m)
            tl.store(dV_ptr + pid_b * s_dvb + t * s_dvt + o * s_dvd, dv_p + dv_kh, mask=m)

            aS = gs * dSd
            aA = ga * dAd


class SAVGEraseFunction(torch.autograd.Function):
    @staticmethod
    def forward(ctx, U, V, Q, g, gs, ga, beta, use_triton=True):
        orig_dtype = U.dtype
        cast_fp32 = orig_dtype in (torch.float16, torch.bfloat16)
        U, V, Q, g, gs, ga, beta = (x.contiguous().float() if cast_fp32 else x.contiguous() for x in (U, V, Q, g, gs, ga, beta))
        ctx.save_for_backward(U, V, Q, g, gs, ga, beta)
        ctx.use_triton = use_triton
        ctx.orig_dtype = orig_dtype
        if use_triton and HAS_TRITON and U.is_cuda:
            B, T, D = U.shape
            Out = torch.empty_like(U)
            _er_fwd_kernel[(B,)](
                U, V, Q, g, gs, ga, beta, Out, T, D,
                U.stride(0), U.stride(1), U.stride(2), V.stride(0), V.stride(1), V.stride(2),
                Q.stride(0), Q.stride(1), Q.stride(2), g.stride(0), g.stride(1),
                Out.stride(0), Out.stride(1), Out.stride(2),
                BLOCK_D=triton.next_power_of_2(D),
            )
            return Out.to(orig_dtype)
        with torch.enable_grad():
            return pytorch_reference_savg_scan_erase(U, V, Q, g, gs, ga, beta).detach().to(orig_dtype)

    @staticmethod
    def backward(ctx, grad_out):
        U, V, Q, g, gs, ga, beta = ctx.saved_tensors
        grad_out = grad_out.contiguous().float() if ctx.orig_dtype in (torch.float16, torch.bfloat16) else grad_out.contiguous()
        if ctx.use_triton and HAS_TRITON and U.is_cuda:
            B, T, D = U.shape
            BD = triton.next_power_of_2(D)
            dU, dV, dQ = torch.empty_like(U), torch.empty_like(V), torch.empty_like(Q)
            dg, dgs, dga, dbe = (torch.empty_like(g) for _ in range(4))
            Sf = torch.empty(B, T, BD, BD, device=U.device, dtype=torch.float32)
            Af = torch.empty_like(Sf)
            _er_bwd_kernel[(B,)](
                U, V, Q, g, gs, ga, beta, grad_out, dU, dV, dQ, dg, dgs, dga, dbe, Sf, Af, T, D,
                U.stride(0), U.stride(1), U.stride(2), V.stride(0), V.stride(1), V.stride(2),
                Q.stride(0), Q.stride(1), Q.stride(2), g.stride(0), g.stride(1),
                grad_out.stride(0), grad_out.stride(1), grad_out.stride(2),
                dU.stride(0), dU.stride(1), dU.stride(2), dV.stride(0), dV.stride(1), dV.stride(2),
                dQ.stride(0), dQ.stride(1), dQ.stride(2),
                Sf.stride(0), Sf.stride(1), Sf.stride(2), Sf.stride(3),
                BLOCK_D=BD,
            )
            return dU, dV, dQ, dg, dgs, dga, dbe, None
        out = analytic_savg_backward_erase(U, V, Q, g, gs, ga, beta, grad_out)
        return (*out, None)


def savg_scan_erase(U, V, Q, g, gs, ga, beta, use_triton=True):
    """Autograd-enabled SAVG scan with per-token decays gs, ga and delta-rule erase strength beta (all [B, T])."""
    return SAVGEraseFunction.apply(U, V, Q, g, gs, ga, beta, use_triton)


@torch.no_grad()
def savg_step_erase(u, v, q, g, gs, ga, beta, S, A):
    """One streaming step (inference, PyTorch). u, v, q: [B, D]; g, gs, ga, beta: [B]; S, A: [B, D, D].
    Returns (out [B, D], S_next, A_next); equals one iteration of the scan."""
    B, D = u.shape
    P = torch.bmm(u.unsqueeze(2), v.unsqueeze(1))
    Sd = gs.view(B, 1, 1) * S
    Ad = ga.view(B, 1, 1) * A
    kh = v / torch.sqrt((v * v).sum(-1, keepdim=True) + _EPS2)
    r = torch.bmm(Sd + Ad, kh.unsqueeze(2))
    e = -beta.view(B, 1, 1) * torch.bmm(r, kh.unsqueeze(1))
    gt = g.view(B, 1, 1)
    S2 = Sd + gt * _sym(P) + _sym(e)
    A2 = Ad + gt * _anti(P) + _anti(e)
    return torch.bmm(S2 + A2, q.unsqueeze(2)).squeeze(2), S2, A2
