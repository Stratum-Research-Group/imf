"""
imf/savg_wy_chunked.py
======================
Chunkwise Parallel WY Tensor-Core Scan for Dual-Timescale SAVG + Delta-Rule Erase (H3 / ReWY).

Recurrence per channel c in {s (+1), a (-1)}:
    kh_t   = v_t / sqrt(||v_t||^2 + 1e-24)
    r^c_t  = gs_or_ga_t * M^c_{t-1} kh_t
    P^c_t  = 0.5 * g_t * (u_t v_t^T + sign_c * v_t u_t^T)
    M^c_t  = gs_or_ga_t * M^c_{t-1} (I - beta_t kh_t kh_t^T) + P^c_t
    out_t  = (M^s_t + M^a_t) q_t

True Parallel WY Factorization:
1. All intra-chunk C x C Gram matrices and unit-lower-triangular WY solves (I + T_wy)^{-1} [G_init * KH, W_rhs]
   execute in parallel across all B * N_chunks chunks BEFORE the inter-chunk state loop.
2. Precomputes effective query Q_eff [B, N, C, D], intra-chunk output Out_intra [B, N, C, D],
   chunk transition matrix Trans_n = G_decay * I_D - P_wy [B, N, D, D], and chunk state write M_intra [B, N, D, D]
   entirely in parallel on Tensor Cores.
3. The inter-chunk scan reduces T tokens to N_chunks = ceil(T / C) tiny D x D matrix multiplications:
       out_n  = Out_intra_n + Q_eff_n @ M_{n-1}^T
       M_n    = M_{n-1} @ Trans_n + M_intra_n
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

_EPS2 = 1e-24


def pytorch_reference_savg_scan_wy(
    U: torch.Tensor,
    V: torch.Tensor,
    Q: torch.Tensor,
    g: torch.Tensor,
    gs: torch.Tensor,
    ga: torch.Tensor,
    beta: torch.Tensor,
    sym_only: bool = False,
) -> torch.Tensor:
    """Sequential token-by-token reference for exact parity and autograd gradient verification."""
    orig_dtype = U.dtype
    U, V, Q, g, gs, ga, beta = (x.float() for x in (U, V, Q, g, gs, ga, beta))
    B, T, D = U.shape
    Ms = U.new_zeros(B, D, D)
    Ma = U.new_zeros(B, D, D)
    outs = []
    for t in range(T):
        ut, vt, qt = U[:, t], V[:, t], Q[:, t]
        kh = vt / torch.sqrt((vt * vt).sum(-1, keepdim=True) + _EPS2)
        gt = (0.5 * g[:, t]).view(B, 1, 1)
        gst = gs[:, t].view(B, 1, 1)
        gat = ga[:, t].view(B, 1, 1)
        bet = beta[:, t].view(B, 1, 1)

        Ms_d = gst * Ms
        rs = torch.bmm(Ms_d, kh.unsqueeze(2))

        uv = torch.bmm(ut.unsqueeze(2), vt.unsqueeze(1))
        vu = uv.transpose(1, 2)
        kh_row = kh.unsqueeze(1)

        Ms = Ms_d + gt * (uv + vu) - bet * torch.bmm(rs, kh_row)
        if not sym_only:
            Ma_d = gat * Ma
            ra = torch.bmm(Ma_d, kh.unsqueeze(2))
            Ma = Ma_d + gt * (uv - vu) - bet * torch.bmm(ra, kh_row)
            outs.append(torch.bmm(Ms + Ma, qt.unsqueeze(2)).squeeze(2))
        else:
            outs.append(torch.bmm(Ms, qt.unsqueeze(2)).squeeze(2))
    return torch.stack(outs, dim=1).to(orig_dtype)


def savg_scan_wy_chunked(
    U: torch.Tensor,
    V: torch.Tensor,
    Q: torch.Tensor,
    g: torch.Tensor,
    gs: torch.Tensor,
    ga: torch.Tensor,
    beta: torch.Tensor,
    chunk_size: int = 64,
    sym_only: bool = False,
) -> torch.Tensor:
    """
    True Parallel Chunkwise WY Tensor-Core Scan for Dual-Timescale SAVG + Erase.
    Inputs:
        U, V, Q: [B, T, D]
        g, gs, ga, beta: [B, T]
    Returns:
        Out: [B, T, D] in U.dtype
    """
    orig_dtype = U.dtype
    tc_dtype = orig_dtype if orig_dtype in (torch.bfloat16, torch.float16) else torch.float32
    B, T, D = U.shape
    C = min(chunk_size, max(16, ((T + 15) // 16) * 16)) if T < chunk_size else chunk_size
    N_chunks = (T + C - 1) // C
    pad_t = N_chunks * C - T

    Vf = V.float()
    KH = (Vf / torch.sqrt((Vf * Vf).sum(-1, keepdim=True) + _EPS2)).to(tc_dtype)
    g_half = (0.5 * g.float()).unsqueeze(-1)
    U_tc = U.to(tc_dtype)
    V_tc = V.to(tc_dtype)
    Q_tc = Q.to(tc_dtype)
    U_half = (g_half * U.float()).to(tc_dtype)
    V_half = (g_half * Vf).to(tc_dtype)

    if pad_t > 0:
        U_p = F.pad(U_tc, (0, 0, 0, pad_t))
        V_p = F.pad(V_tc, (0, 0, 0, pad_t))
        Q_p = F.pad(Q_tc, (0, 0, 0, pad_t))
        KH_p = F.pad(KH, (0, 0, 0, pad_t))
        Uh_p = F.pad(U_half, (0, 0, 0, pad_t))
        Vh_p = F.pad(V_half, (0, 0, 0, pad_t))
        gs_p = F.pad(gs.float(), (0, pad_t), value=1.0)
        ga_p = F.pad(ga.float(), (0, pad_t), value=1.0)
        be_p = F.pad(beta.float(), (0, pad_t), value=0.0)
    else:
        U_p, V_p, Q_p, KH_p, Uh_p, Vh_p = U_tc, V_tc, Q_tc, KH, U_half, V_half
        gs_p, ga_p, be_p = gs.float(), ga.float(), beta.float()

    U_c = U_p.view(B, N_chunks, C, D)
    V_c = V_p.view(B, N_chunks, C, D)
    Q_c = Q_p.view(B, N_chunks, C, D)
    KH_c = KH_p.view(B, N_chunks, C, D)
    Uh_c = Uh_p.view(B, N_chunks, C, D)
    Vh_c = Vh_p.view(B, N_chunks, C, D)
    be_c = be_p.view(B, N_chunks, C)

    # Shared chunkwise Tensor-Core Gram matrices across ALL B * N_chunks chunks in parallel
    KK = torch.matmul(KH_c, KH_c.transpose(-1, -2)).float()
    KV = torch.matmul(KH_c, V_c.transpose(-1, -2)).float()
    KU = torch.matmul(KH_c, U_c.transpose(-1, -2)).float()
    QV = torch.matmul(Q_c, V_c.transpose(-1, -2)).float()
    QU = torch.matmul(Q_c, U_c.transpose(-1, -2)).float()
    QK = torch.matmul(Q_c, KH_c.transpose(-1, -2)).float()

    idx = torch.arange(C, device=U.device)
    strict_lower = idx[:, None] > idx[None, :]
    causal_lower = idx[:, None] >= idx[None, :]
    eye_c = torch.eye(C, device=U.device, dtype=torch.float32)
    eye_d = torch.eye(D, device=U.device, dtype=torch.float32)

    KH_f = KH_c.float()
    Q_f = Q_c.float()

    def _run_channel(gam_flat: torch.Tensor, sign_c: float) -> torch.Tensor:
        gam_c = gam_flat.clamp(min=1e-6, max=1.0).view(B, N_chunks, C)
        L = torch.cumsum(torch.log(gam_c), dim=-1)
        diff = (L.unsqueeze(-1) - L.unsqueeze(-2)).masked_fill(~causal_lower, -80.0)
        G_causal = torch.exp(diff) * causal_lower.float()
        G_strict = G_causal * strict_lower.float()
        G_init = torch.exp(L)                   # [B, N, C]
        G_end = G_causal[:, :, C - 1, :]        # [B, N, C]
        G_state_decay = G_init[:, :, C - 1]     # [B, N]

        W_rhs = torch.matmul((G_strict * KV).to(tc_dtype), Uh_c).float() + sign_c * torch.matmul(
            (G_strict * KU).to(tc_dtype), Vh_c
        ).float()
        W_out = torch.matmul((G_causal * QV).to(tc_dtype), Uh_c).float() + sign_c * torch.matmul(
            (G_causal * QU).to(tc_dtype), Vh_c
        ).float()

        # Single batched unit-triangular WY solve across ALL B * N_chunks chunks simultaneously
        A_wy = eye_c + G_strict * be_c.unsqueeze(-2) * KK
        cat_rhs = torch.cat([G_init.unsqueeze(-1) * KH_f, W_rhs], dim=-1)  # [B, N, C, 2*D]
        solved = torch.linalg.solve_triangular(A_wy, cat_rhs, upper=False, unitriangular=True)
        K_wy, U_wy = solved.split(D, dim=-1)

        be_col = be_c.unsqueeze(-1)
        K_wy_be = be_col * K_wy
        U_wy_be = be_col * U_wy
        G_qk = G_causal * QK

        # Effective query, intra-chunk output, chunk transition matrix, and chunk state write (all parallel!)
        Q_eff = (G_init.unsqueeze(-1) * Q_f - torch.matmul(G_qk, K_wy_be))            # [B, N, C, D]
        Out_intra = W_out - torch.matmul(G_qk, U_wy_be)                                # [B, N, C, D]

        ge = G_end.unsqueeze(-1)                                                       # [B, N, C, 1]
        ge_tc = ge.to(tc_dtype)
        P_wy = torch.matmul((ge * K_wy_be).transpose(-1, -2), KH_f)                    # [B, N, D, D]
        Trans = G_state_decay.view(B, N_chunks, 1, 1) * eye_d - P_wy                   # [B, N, D, D]
        M_intra = (
            torch.matmul((ge_tc * Uh_c).transpose(-1, -2), V_c).float()
            + sign_c * torch.matmul((ge_tc * Vh_c).transpose(-1, -2), U_c).float()
            - torch.matmul((ge * U_wy_be).transpose(-1, -2), KH_f)
        )                                                                              # [B, N, D, D]

        # Inter-chunk recurrence: N_chunks tiny [B, D, D] matmuls only!
        M = U.new_zeros(B, D, D, dtype=torch.float32)
        outs = []
        for n in range(N_chunks):
            outs.append(Out_intra[:, n] + torch.bmm(Q_eff[:, n], M.transpose(1, 2)))
            M = torch.bmm(M, Trans[:, n]) + M_intra[:, n]

        return torch.cat(outs, dim=1)

    out_total = _run_channel(gs_p, +1.0)
    if not sym_only:
        out_total = out_total + _run_channel(ga_p, -1.0)
    return out_total[:, :T, :].to(orig_dtype)


@torch.no_grad()
def savg_step_wy(
    u: torch.Tensor,
    v: torch.Tensor,
    q: torch.Tensor,
    g: torch.Tensor,
    gs: torch.Tensor,
    ga: torch.Tensor,
    beta: torch.Tensor,
    Ms: torch.Tensor,
    Ma: torch.Tensor,
    sym_only: bool = False,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """O(1) streaming inference step matching savg_scan_wy_chunked."""
    B, _ = u.shape
    uf, vf, qf = u.float(), v.float(), q.float()
    kh = vf / torch.sqrt((vf * vf).sum(-1, keepdim=True) + _EPS2)
    gt = (0.5 * g.float()).view(B, 1, 1)
    gst = gs.float().view(B, 1, 1)
    gat = ga.float().view(B, 1, 1)
    bet = beta.float().view(B, 1, 1)

    Ms_d = gst * Ms.float()
    rs = torch.bmm(Ms_d, kh.unsqueeze(2))
    uv = torch.bmm(uf.unsqueeze(2), vf.unsqueeze(1))
    vu = uv.transpose(1, 2)
    kh_row = kh.unsqueeze(1)

    Ms2 = Ms_d + gt * (uv + vu) - bet * torch.bmm(rs, kh_row)
    if sym_only:
        Ma2 = torch.zeros_like(Ma)
        out = torch.bmm(Ms2, qf.unsqueeze(2)).squeeze(2).to(u.dtype)
    else:
        Ma_d = gat * Ma.float()
        ra = torch.bmm(Ma_d, kh.unsqueeze(2))
        Ma2 = Ma_d + gt * (uv - vu) - bet * torch.bmm(ra, kh_row)
        out = torch.bmm(Ms2 + Ma2, qf.unsqueeze(2)).squeeze(2).to(u.dtype)
    return out, Ms2.to(Ms.dtype), Ma2.to(Ma.dtype)
