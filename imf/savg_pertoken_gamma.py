"""
imf/savg_pertoken_gamma.py
SAVG scan with INPUT-DEPENDENT (per-token) decays -- a separate, additive copy of
triton_savg_kernel.py's scan. The original kernel and FusedSAVGLayer are NOT modified.

Recurrence (per batch row; sym/anti = symmetric/antisymmetric parts of u_t v_t^T):
    S_t = gs_t * S_{t-1} + g_t * sym_t
    A_t = ga_t * A_{t-1} + g_t * anti_t
    out_t = (S_t + A_t) q_t
with gs, ga of shape [B, T]. With gs = gamma_s and ga = gamma_a constant it reduces exactly to
triton_savg_kernel.pytorch_reference_savg_scan.

Adjoint (what the backward implements): adj_S_t = dL/dS_t including future contributions, then
    dL/dg_t   = <adj_S_t, sym_t> + <adj_A_t, anti_t>
    dL/dgs_t  = <adj_S_t, S_{t-1}>      dL/dga_t = <adj_A_t, A_{t-1}>      (S_{-1} = A_{-1} = 0)
    dL/du, dL/dv from g_t * (adj_S_t + adj_A_t);  dL/dq_t = (S_t + A_t)^T dout_t
    adj_S_{t-1} contribution = gs_t * adj_S_t   (decay of step t, not t-1)

Public API:
    savg_scan_pertoken(U, V, Q, g, gs, ga, use_triton=True)   # autograd-enabled
    savg_step_pertoken(u, v, q, g, gs, ga, S, A)               # O(1) streaming step (inference)
    pytorch_reference_savg_scan_pt(...)                        # differentiable reference
    analytic_savg_backward_pt(...)                             # pure-PyTorch analytic backward
"""

import torch

try:
    import triton
    import triton.language as tl
    HAS_TRITON = True
except ImportError:  # pragma: no cover
    HAS_TRITON = False


def _incs(u_t, v_t):
    uv = torch.bmm(u_t.unsqueeze(2), v_t.unsqueeze(1))
    return 0.5 * (uv + uv.transpose(1, 2)), 0.5 * (uv - uv.transpose(1, 2))


def pytorch_reference_savg_scan_pt(U, V, Q, g, gs, ga):
    """Differentiable reference. U,V,Q: [B,T,D]; g,gs,ga: [B,T]."""
    B, T, D = U.shape
    S = U.new_zeros(B, D, D)
    A = U.new_zeros(B, D, D)
    outs = []
    for t in range(T):
        sym, anti = _incs(U[:, t], V[:, t])
        gt = g[:, t].view(B, 1, 1)
        S = gs[:, t].view(B, 1, 1) * S + gt * sym
        A = ga[:, t].view(B, 1, 1) * A + gt * anti
        outs.append(torch.bmm(S + A, Q[:, t].unsqueeze(2)).squeeze(2))
    return torch.stack(outs, dim=1)


def analytic_savg_backward_pt(U, V, Q, g, gs, ga, grad_out):
    """Exact reverse-mode gradients (see module docstring). Returns dU, dV, dQ, dg, dgs, dga."""
    B, T, D = U.shape
    dU, dV, dQ = torch.zeros_like(U), torch.zeros_like(V), torch.zeros_like(Q)
    dg, dgs, dga = torch.zeros_like(g), torch.zeros_like(gs), torch.zeros_like(ga)

    S_fwd, A_fwd = [], []
    S = U.new_zeros(B, D, D)
    A = U.new_zeros(B, D, D)
    for t in range(T):
        sym, anti = _incs(U[:, t], V[:, t])
        gt = g[:, t].view(B, 1, 1)
        S = gs[:, t].view(B, 1, 1) * S + gt * sym
        A = ga[:, t].view(B, 1, 1) * A + gt * anti
        S_fwd.append(S)
        A_fwd.append(A)

    adj_S = U.new_zeros(B, D, D)
    adj_A = U.new_zeros(B, D, D)
    zero = U.new_zeros(B, D, D)
    for t in reversed(range(T)):
        u_t, v_t, q_t, do_t = U[:, t], V[:, t], Q[:, t], grad_out[:, t]
        gt = g[:, t].view(B, 1, 1)
        S_prev = S_fwd[t - 1] if t > 0 else zero
        A_prev = A_fwd[t - 1] if t > 0 else zero

        dQ[:, t] = torch.bmm((S_fwd[t] + A_fwd[t]).transpose(1, 2), do_t.unsqueeze(-1)).squeeze(-1)
        d_net = torch.bmm(do_t.unsqueeze(-1), q_t.unsqueeze(-2))
        adj_S = adj_S + 0.5 * (d_net + d_net.transpose(1, 2))
        adj_A = adj_A + 0.5 * (d_net - d_net.transpose(1, 2))

        sym, anti = _incs(u_t, v_t)
        dg[:, t] = (adj_S * sym + adj_A * anti).sum(dim=(1, 2))
        dgs[:, t] = (adj_S * S_prev).sum(dim=(1, 2))
        dga[:, t] = (adj_A * A_prev).sum(dim=(1, 2))

        eff = gt * (adj_S + adj_A)
        dU[:, t] = torch.bmm(eff, v_t.unsqueeze(-1)).squeeze(-1)
        dV[:, t] = torch.bmm(eff.transpose(1, 2), u_t.unsqueeze(-1)).squeeze(-1)

        adj_S = gs[:, t].view(B, 1, 1) * adj_S
        adj_A = ga[:, t].view(B, 1, 1) * adj_A
    return dU, dV, dQ, dg, dgs, dga


if HAS_TRITON:

    @triton.jit
    def _pt_fwd_kernel(
        U_ptr, V_ptr, Q_ptr, g_ptr, gs_ptr, ga_ptr, Out_ptr,
        T, D,
        s_ub, s_ut, s_ud, s_vb, s_vt, s_vd, s_qb, s_qt, s_qd,
        s_gb, s_gt, s_ob, s_ot, s_od,
        BLOCK_D: tl.constexpr,
    ):
        pid_b = tl.program_id(axis=0)
        o1 = tl.arange(0, BLOCK_D)
        o2 = tl.arange(0, BLOCK_D)
        m1 = o1 < D
        m2 = o2 < D
        S = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        A = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        for t in range(0, T):
            u = tl.load(U_ptr + pid_b * s_ub + t * s_ut + o1 * s_ud, mask=m1, other=0.0)
            v = tl.load(V_ptr + pid_b * s_vb + t * s_vt + o2 * s_vd, mask=m2, other=0.0)
            q = tl.load(Q_ptr + pid_b * s_qb + t * s_qt + o2 * s_qd, mask=m2, other=0.0)
            g = tl.load(g_ptr + pid_b * s_gb + t * s_gt)
            gs = tl.load(gs_ptr + pid_b * s_gb + t * s_gt)
            ga = tl.load(ga_ptr + pid_b * s_gb + t * s_gt)
            sym = 0.5 * (u[:, None] * v[None, :] + v[:, None] * u[None, :])
            anti = 0.5 * (u[:, None] * v[None, :] - v[:, None] * u[None, :])
            S = gs * S + g * sym
            A = ga * A + g * anti
            out = tl.sum((S + A) * q[None, :], axis=1)
            tl.store(Out_ptr + pid_b * s_ob + t * s_ot + o1 * s_od, out, mask=m1)

    @triton.jit
    def _pt_bwd_kernel(
        U_ptr, V_ptr, Q_ptr, g_ptr, gs_ptr, ga_ptr, dOut_ptr,
        dU_ptr, dV_ptr, dQ_ptr, dg_ptr, dgs_ptr, dga_ptr,
        Sf_ptr, Af_ptr,
        T, D,
        s_ub, s_ut, s_ud, s_vb, s_vt, s_vd, s_qb, s_qt, s_qd,
        s_gb, s_gt, s_dob, s_dot, s_dod,
        s_dub, s_dut, s_dud, s_dvb, s_dvt, s_dvd, s_dqb, s_dqt, s_dqd,
        s_sb, s_st, s_sd1, s_sd2,
        BLOCK_D: tl.constexpr,
    ):
        pid_b = tl.program_id(axis=0)
        o1 = tl.arange(0, BLOCK_D)
        o2 = tl.arange(0, BLOCK_D)
        m1 = o1 < D
        m2 = o2 < D
        m2d = m1[:, None] & m2[None, :]

        # forward sweep, saving S_t and A_t
        s = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        a = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        for t in range(0, T):
            u = tl.load(U_ptr + pid_b * s_ub + t * s_ut + o1 * s_ud, mask=m1, other=0.0)
            v = tl.load(V_ptr + pid_b * s_vb + t * s_vt + o2 * s_vd, mask=m2, other=0.0)
            g = tl.load(g_ptr + pid_b * s_gb + t * s_gt)
            gs = tl.load(gs_ptr + pid_b * s_gb + t * s_gt)
            ga = tl.load(ga_ptr + pid_b * s_gb + t * s_gt)
            sym = 0.5 * (u[:, None] * v[None, :] + v[:, None] * u[None, :])
            anti = 0.5 * (u[:, None] * v[None, :] - v[:, None] * u[None, :])
            s = gs * s + g * sym
            a = ga * a + g * anti
            off = pid_b * s_sb + t * s_st + o1[:, None] * s_sd1 + o2[None, :] * s_sd2
            tl.store(Sf_ptr + off, s, mask=m2d)
            tl.store(Af_ptr + off, a, mask=m2d)

        # reverse adjoint sweep
        adj_S = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        adj_A = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        for t_step in range(0, T):
            t = T - 1 - t_step
            u = tl.load(U_ptr + pid_b * s_ub + t * s_ut + o1 * s_ud, mask=m1, other=0.0)
            v = tl.load(V_ptr + pid_b * s_vb + t * s_vt + o2 * s_vd, mask=m2, other=0.0)
            q = tl.load(Q_ptr + pid_b * s_qb + t * s_qt + o2 * s_qd, mask=m2, other=0.0)
            do = tl.load(dOut_ptr + pid_b * s_dob + t * s_dot + o1 * s_dod, mask=m1, other=0.0)
            g = tl.load(g_ptr + pid_b * s_gb + t * s_gt)
            gs = tl.load(gs_ptr + pid_b * s_gb + t * s_gt)
            ga = tl.load(ga_ptr + pid_b * s_gb + t * s_gt)

            off_t = pid_b * s_sb + t * s_st + o1[:, None] * s_sd1 + o2[None, :] * s_sd2
            off_p = pid_b * s_sb + (t - 1) * s_st + o1[:, None] * s_sd1 + o2[None, :] * s_sd2
            has_prev = t > 0
            s_t = tl.load(Sf_ptr + off_t, mask=m2d, other=0.0)
            a_t = tl.load(Af_ptr + off_t, mask=m2d, other=0.0)
            s_p = tl.load(Sf_ptr + off_p, mask=m2d & has_prev, other=0.0)
            a_p = tl.load(Af_ptr + off_p, mask=m2d & has_prev, other=0.0)

            dq = tl.sum(tl.trans(s_t + a_t) * do[None, :], axis=1)
            tl.store(dQ_ptr + pid_b * s_dqb + t * s_dqt + o2 * s_dqd, dq, mask=m2)

            d_net = do[:, None] * q[None, :]
            adj_S = adj_S + 0.5 * (d_net + tl.trans(d_net))
            adj_A = adj_A + 0.5 * (d_net - tl.trans(d_net))

            sym = 0.5 * (u[:, None] * v[None, :] + v[:, None] * u[None, :])
            anti = 0.5 * (u[:, None] * v[None, :] - v[:, None] * u[None, :])
            tl.store(dg_ptr + pid_b * s_gb + t * s_gt, tl.sum(adj_S * sym + adj_A * anti))
            tl.store(dgs_ptr + pid_b * s_gb + t * s_gt, tl.sum(adj_S * s_p))
            tl.store(dga_ptr + pid_b * s_gb + t * s_gt, tl.sum(adj_A * a_p))

            eff = g * (adj_S + adj_A)
            du = tl.sum(eff * v[None, :], axis=1)
            dv = tl.sum(tl.trans(eff) * u[None, :], axis=1)
            tl.store(dU_ptr + pid_b * s_dub + t * s_dut + o1 * s_dud, du, mask=m1)
            tl.store(dV_ptr + pid_b * s_dvb + t * s_dvt + o2 * s_dvd, dv, mask=m2)

            adj_S = gs * adj_S
            adj_A = ga * adj_A


if HAS_TRITON:

    @triton.jit
    def _pt_step_kernel(
        u_ptr, v_ptr, q_ptr, g_ptr, gs_ptr, ga_ptr,
        s_in, a_in, s_out, a_out, out_ptr,
        D,
        s_ub, s_ud, s_vb, s_vd, s_qb, s_qd, s_gb,
        s_sb, s_sd1, s_sd2, s_ob, s_od,
        BLOCK_D: tl.constexpr,
    ):
        pid_b = tl.program_id(axis=0)
        o1 = tl.arange(0, BLOCK_D)
        o2 = tl.arange(0, BLOCK_D)
        m1 = o1 < D
        m2 = o2 < D
        m2d = m1[:, None] & m2[None, :]
        u = tl.load(u_ptr + pid_b * s_ub + o1 * s_ud, mask=m1, other=0.0)
        v = tl.load(v_ptr + pid_b * s_vb + o2 * s_vd, mask=m2, other=0.0)
        q = tl.load(q_ptr + pid_b * s_qb + o2 * s_qd, mask=m2, other=0.0)
        g = tl.load(g_ptr + pid_b * s_gb)
        gs = tl.load(gs_ptr + pid_b * s_gb)
        ga = tl.load(ga_ptr + pid_b * s_gb)
        off = pid_b * s_sb + o1[:, None] * s_sd1 + o2[None, :] * s_sd2
        S = tl.load(s_in + off, mask=m2d, other=0.0)
        A = tl.load(a_in + off, mask=m2d, other=0.0)
        sym = 0.5 * (u[:, None] * v[None, :] + v[:, None] * u[None, :])
        anti = 0.5 * (u[:, None] * v[None, :] - v[:, None] * u[None, :])
        S = gs * S + g * sym
        A = ga * A + g * anti
        tl.store(s_out + off, S, mask=m2d)
        tl.store(a_out + off, A, mask=m2d)
        tl.store(out_ptr + pid_b * s_ob + o1 * s_od, tl.sum((S + A) * q[None, :], axis=1), mask=m1)


@torch.no_grad()
def savg_step_pertoken(u, v, q, g, gs, ga, S, A, use_triton=True):
    """One streaming step with per-token decays (inference only, no autograd).

    u, v, q: [B, D]; g, gs, ga: [B]; S, A: [B, D, D]. Returns (out [B, D], S_next, A_next).
    Equivalent to one iteration of the scan; any D is supported (masked to the next power of two).
    """
    B, D = u.shape
    if use_triton and HAS_TRITON and u.is_cuda:
        u, v, q, g, gs, ga = (x.contiguous() for x in (u, v, q, g, gs, ga))
        S, A = S.contiguous(), A.contiguous()
        S2, A2, out = torch.empty_like(S), torch.empty_like(A), torch.empty_like(u)
        _pt_step_kernel[(B,)](
            u, v, q, g, gs, ga, S, A, S2, A2, out, D,
            u.stride(0), u.stride(1), v.stride(0), v.stride(1), q.stride(0), q.stride(1), g.stride(0),
            S.stride(0), S.stride(1), S.stride(2), out.stride(0), out.stride(1),
            BLOCK_D=triton.next_power_of_2(D),
        )
        return out, S2, A2
    sym, anti = _incs(u, v)
    gb = g.view(B, 1, 1)
    S2 = gs.view(B, 1, 1) * S + gb * sym
    A2 = ga.view(B, 1, 1) * A + gb * anti
    return torch.bmm(S2 + A2, q.unsqueeze(2)).squeeze(2), S2, A2


class SAVGPerTokenGammaFunction(torch.autograd.Function):
    @staticmethod
    def forward(ctx, U, V, Q, g, gs, ga, use_triton=True):
        orig_dtype = U.dtype
        cast_fp32 = orig_dtype in (torch.float16, torch.bfloat16)
        U, V, Q, g, gs, ga = (x.contiguous().float() if cast_fp32 else x.contiguous() for x in (U, V, Q, g, gs, ga))
        ctx.save_for_backward(U, V, Q, g, gs, ga)
        ctx.use_triton = use_triton
        ctx.orig_dtype = orig_dtype
        if use_triton and HAS_TRITON and U.is_cuda:
            B, T, D = U.shape
            Out = torch.empty_like(U)
            _pt_fwd_kernel[(B,)](
                U, V, Q, g, gs, ga, Out, T, D,
                U.stride(0), U.stride(1), U.stride(2), V.stride(0), V.stride(1), V.stride(2),
                Q.stride(0), Q.stride(1), Q.stride(2), g.stride(0), g.stride(1),
                Out.stride(0), Out.stride(1), Out.stride(2),
                BLOCK_D=triton.next_power_of_2(D),
            )
            return Out.to(orig_dtype)
        with torch.enable_grad():
            return pytorch_reference_savg_scan_pt(U, V, Q, g, gs, ga).detach().to(orig_dtype)

    @staticmethod
    def backward(ctx, grad_out):
        U, V, Q, g, gs, ga = ctx.saved_tensors
        grad_out = grad_out.contiguous().float() if ctx.orig_dtype in (torch.float16, torch.bfloat16) else grad_out.contiguous()
        if ctx.use_triton and HAS_TRITON and U.is_cuda:
            B, T, D = U.shape
            BD = triton.next_power_of_2(D)
            dU, dV, dQ = torch.empty_like(U), torch.empty_like(V), torch.empty_like(Q)
            dg, dgs, dga = torch.empty_like(g), torch.empty_like(gs), torch.empty_like(ga)
            Sf = torch.empty(B, T, BD, BD, device=U.device, dtype=torch.float32)
            Af = torch.empty_like(Sf)
            _pt_bwd_kernel[(B,)](
                U, V, Q, g, gs, ga, grad_out, dU, dV, dQ, dg, dgs, dga, Sf, Af, T, D,
                U.stride(0), U.stride(1), U.stride(2), V.stride(0), V.stride(1), V.stride(2),
                Q.stride(0), Q.stride(1), Q.stride(2), g.stride(0), g.stride(1),
                grad_out.stride(0), grad_out.stride(1), grad_out.stride(2),
                dU.stride(0), dU.stride(1), dU.stride(2), dV.stride(0), dV.stride(1), dV.stride(2),
                dQ.stride(0), dQ.stride(1), dQ.stride(2),
                Sf.stride(0), Sf.stride(1), Sf.stride(2), Sf.stride(3),
                BLOCK_D=BD,
            )
            return dU, dV, dQ, dg, dgs, dga, None
        dU, dV, dQ, dg, dgs, dga = analytic_savg_backward_pt(U, V, Q, g, gs, ga, grad_out)
        return dU, dV, dQ, dg, dgs, dga, None


_dynamo_disable = torch._dynamo.disable if hasattr(torch, "_dynamo") else (lambda fn: fn)


@_dynamo_disable
def savg_scan_pertoken(U, V, Q, g, gs, ga, use_triton=True):
    """Autograd-enabled SAVG scan with per-token decays gs, ga of shape [B, T]."""
    return SAVGPerTokenGammaFunction.apply(U, V, Q, g, gs, ga, use_triton)


def make_gamma_head(d_in, n_groups, init_gs=0.95, init_ga=0.90):
    """Linear head producing 2 * n_groups pre-activations (gs, ga per group; apply sigmoid).

    Weights are scaled down 10x and biases set to logit(init), so decays start near the given constants and
    depart from them as the head learns. (0.95 / 0.90 is the initialisation used in the probe experiments.)
    """
    head = torch.nn.Linear(d_in, 2 * n_groups)
    with torch.no_grad():
        head.weight.mul_(0.1)
        head.bias.copy_(torch.logit(torch.tensor([init_gs, init_ga])).repeat(n_groups))
    return head
