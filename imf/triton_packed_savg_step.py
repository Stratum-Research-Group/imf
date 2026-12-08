"""
imf/triton_packed_savg_step.py
==============================
Fused SRAM Triton Recurrent `step()` Kernels for Physical `INT4x2`, `FP8` (E4M3), and `INT8` States.

Eliminates intermediate FP32 `[B, H, D, D]` HBM state materialization during multi-batch
autoregressive serving (`B = 32..256`, `D = 16..128`):
  1. Unpacks low-bit physical state (`uint8` `int4x2` nibbles, `float8_e4m3fn`, or `int8`) directly in SRAM registers.
  2. Applies input-dependent decay (`gs, ga`), optional delta-rule erase (`-beta * r @ kh^T`), and rank-2 SAVG write
     (`g * sym(u v^T)` / `g * anti(u v^T)`).
  3. Computes readout `out = (S_t + A_t) @ q` in the same SRAM pass.
  4. Computes new quantization scales (`bfloat16` per-row `[B, H, D, 1]` for `int4x2`; `float32` per-head `[B, H, 1, 1]`
     for `fp8`/`int8`) and repacks updated physical state tensors directly to HBM.
"""

from __future__ import annotations

from typing import Tuple

import torch

from imf.packed_recurrent_state import PackedRecurrentState

try:
    import triton
    import triton.language as tl
    from triton.language.extra.cuda import libdevice

    HAS_TRITON = True
except ImportError:  # pragma: no cover
    HAS_TRITON = False


if HAS_TRITON:

    @triton.jit
    def _rint(x):
        return libdevice.rint(x)

    @triton.jit
    def _int4x2_erase_r_kernel(
        SQ_ptr,
        SS_ptr,
        AQ_ptr,
        AS_ptr,
        V_ptr,
        GS_ptr,
        GA_ptr,
        KH_out_ptr,
        R_out_ptr,
        D: tl.constexpr,
        HALF_D: tl.constexpr,
        BLOCK_R: tl.constexpr,
        SYM_ONLY: tl.constexpr,
    ):
        pid_bh = tl.program_id(0)
        pid_rb = tl.program_id(1)

        rows = pid_rb * BLOCK_R + tl.arange(0, BLOCK_R)
        rmask = rows < D
        hcols = tl.arange(0, HALF_D)
        cmask = hcols < (D // 2)
        mask2d = rmask[:, None] & cmask[None, :]

        # Compute normalized key kh = v / sqrt(v.v + 1e-24)
        d_idx = tl.arange(0, HALF_D * 2)
        dmask = d_idx < D
        v_full = tl.load(V_ptr + pid_bh * D + d_idx, mask=dmask, other=0.0).to(tl.float32)
        nu = tl.sqrt(tl.sum(v_full * v_full, axis=0) + 1e-24)

        v_ev = tl.load(V_ptr + pid_bh * D + 2 * hcols, mask=cmask, other=0.0).to(tl.float32)
        v_od = tl.load(V_ptr + pid_bh * D + 2 * hcols + 1, mask=cmask, other=0.0).to(tl.float32)
        kh_ev = v_ev / nu
        kh_od = v_od / nu

        if pid_rb == 0:
            tl.store(KH_out_ptr + pid_bh * D + d_idx, v_full / nu, mask=dmask)

        gs_val = tl.load(GS_ptr + pid_bh).to(tl.float32)
        ga_val = tl.load(GA_ptr + pid_bh).to(tl.float32)

        row_byte_off = pid_bh * D * (D // 2) + rows[:, None] * (D // 2) + hcols[None, :]
        sq_b = tl.load(SQ_ptr + row_byte_off, mask=mask2d, other=0x88).to(tl.int32)
        ss_r = tl.load(SS_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)

        s_ev = gs_val * ((((sq_b >> 4) & 0xF) - 8).to(tl.float32) * ss_r[:, None])
        s_od = gs_val * (((sq_b & 0xF) - 8).to(tl.float32) * ss_r[:, None])

        if SYM_ONLY:
            m_ev = s_ev
            m_od = s_od
        else:
            aq_b = tl.load(AQ_ptr + row_byte_off, mask=mask2d, other=0x88).to(tl.int32)
            as_r = tl.load(AS_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
            a_ev = ga_val * ((((aq_b >> 4) & 0xF) - 8).to(tl.float32) * as_r[:, None])
            a_od = ga_val * (((aq_b & 0xF) - 8).to(tl.float32) * as_r[:, None])
            m_ev = s_ev + a_ev
            m_od = s_od + a_od

        r_strip = tl.sum(m_ev * kh_ev[None, :] + m_od * kh_od[None, :], axis=1)
        tl.store(R_out_ptr + pid_bh * D + rows, r_strip, mask=rmask)

    @triton.jit
    def _int4x2_step_repack_kernel(
        SQ_ptr,
        SS_ptr,
        AQ_ptr,
        AS_ptr,
        U_ptr,
        V_ptr,
        Q_ptr,
        G_ptr,
        GS_ptr,
        GA_ptr,
        BETA_ptr,
        KH_ptr,
        R_ptr,
        SQ_out_ptr,
        SS_out_ptr,
        AQ_out_ptr,
        AS_out_ptr,
        OUT_ptr,
        D: tl.constexpr,
        HALF_D: tl.constexpr,
        BLOCK_R: tl.constexpr,
        HAS_ERASE: tl.constexpr,
        SYM_ONLY: tl.constexpr,
    ):
        pid_bh = tl.program_id(0)
        pid_rb = tl.program_id(1)

        rows = pid_rb * BLOCK_R + tl.arange(0, BLOCK_R)
        rmask = rows < D
        hcols = tl.arange(0, HALF_D)
        cmask = hcols < (D // 2)
        mask2d = rmask[:, None] & cmask[None, :]

        g_val = tl.load(G_ptr + pid_bh).to(tl.float32)
        gs_val = tl.load(GS_ptr + pid_bh).to(tl.float32)
        ga_val = tl.load(GA_ptr + pid_bh).to(tl.float32)

        row_byte_off = pid_bh * D * (D // 2) + rows[:, None] * (D // 2) + hcols[None, :]
        sq_b = tl.load(SQ_ptr + row_byte_off, mask=mask2d, other=0x88).to(tl.int32)
        ss_r = tl.load(SS_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
        sd_ev = gs_val * ((((sq_b >> 4) & 0xF) - 8).to(tl.float32) * ss_r[:, None])
        sd_od = gs_val * (((sq_b & 0xF) - 8).to(tl.float32) * ss_r[:, None])

        if SYM_ONLY:
            ad_ev = tl.zeros([BLOCK_R, HALF_D], dtype=tl.float32)
            ad_od = tl.zeros([BLOCK_R, HALF_D], dtype=tl.float32)
        else:
            aq_b = tl.load(AQ_ptr + row_byte_off, mask=mask2d, other=0x88).to(tl.int32)
            as_r = tl.load(AS_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
            ad_ev = ga_val * ((((aq_b >> 4) & 0xF) - 8).to(tl.float32) * as_r[:, None])
            ad_od = ga_val * (((aq_b & 0xF) - 8).to(tl.float32) * as_r[:, None])

        u_r = tl.load(U_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
        v_r = tl.load(V_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
        u_ev = tl.load(U_ptr + pid_bh * D + 2 * hcols, mask=cmask, other=0.0).to(tl.float32)
        u_od = tl.load(U_ptr + pid_bh * D + 2 * hcols + 1, mask=cmask, other=0.0).to(tl.float32)
        v_ev = tl.load(V_ptr + pid_bh * D + 2 * hcols, mask=cmask, other=0.0).to(tl.float32)
        v_od = tl.load(V_ptr + pid_bh * D + 2 * hcols + 1, mask=cmask, other=0.0).to(tl.float32)
        q_ev = tl.load(Q_ptr + pid_bh * D + 2 * hcols, mask=cmask, other=0.0).to(tl.float32)
        q_od = tl.load(Q_ptr + pid_bh * D + 2 * hcols + 1, mask=cmask, other=0.0).to(tl.float32)

        w_ij_ev = g_val * (u_r[:, None] * v_ev[None, :])
        w_ij_od = g_val * (u_r[:, None] * v_od[None, :])
        w_ji_ev = g_val * (v_r[:, None] * u_ev[None, :])
        w_ji_od = g_val * (v_r[:, None] * u_od[None, :])

        if HAS_ERASE:
            beta_val = tl.load(BETA_ptr + pid_bh).to(tl.float32)
            r_r = tl.load(R_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
            kh_r = tl.load(KH_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
            r_ev = tl.load(R_ptr + pid_bh * D + 2 * hcols, mask=cmask, other=0.0).to(tl.float32)
            r_od = tl.load(R_ptr + pid_bh * D + 2 * hcols + 1, mask=cmask, other=0.0).to(tl.float32)
            kh_ev = tl.load(KH_ptr + pid_bh * D + 2 * hcols, mask=cmask, other=0.0).to(tl.float32)
            kh_od = tl.load(KH_ptr + pid_bh * D + 2 * hcols + 1, mask=cmask, other=0.0).to(tl.float32)

            w_ij_ev = w_ij_ev - beta_val * (r_r[:, None] * kh_ev[None, :])
            w_ij_od = w_ij_od - beta_val * (r_r[:, None] * kh_od[None, :])
            w_ji_ev = w_ji_ev - beta_val * (kh_r[:, None] * r_ev[None, :])
            w_ji_od = w_ji_od - beta_val * (kh_r[:, None] * r_od[None, :])

        sn_ev = tl.where(mask2d, sd_ev + 0.5 * (w_ij_ev + w_ji_ev), 0.0)
        sn_od = tl.where(mask2d, sd_od + 0.5 * (w_ij_od + w_ji_od), 0.0)

        if SYM_ONLY:
            an_ev = tl.zeros([BLOCK_R, HALF_D], dtype=tl.float32)
            an_od = tl.zeros([BLOCK_R, HALF_D], dtype=tl.float32)
            out_r = tl.sum(sn_ev * q_ev[None, :] + sn_od * q_od[None, :], axis=1)
        else:
            an_ev = tl.where(mask2d, ad_ev + 0.5 * (w_ij_ev - w_ji_ev), 0.0)
            an_od = tl.where(mask2d, ad_od + 0.5 * (w_ij_od - w_ji_od), 0.0)
            out_r = tl.sum((sn_ev + an_ev) * q_ev[None, :] + (sn_od + an_od) * q_od[None, :], axis=1)

        tl.store(OUT_ptr + pid_bh * D + rows, out_r, mask=rmask)

        # Per-row bfloat16 scale + round-to-nearest-even int4x2 packing
        s_amax = tl.maximum(tl.max(tl.abs(sn_ev), axis=1), tl.max(tl.abs(sn_od), axis=1))
        s_sc_bf16 = (tl.maximum(s_amax, 1e-12) / 7.0).to(tl.bfloat16)
        s_sc_f = tl.maximum(s_sc_bf16.to(tl.float32), 1e-12)
        tl.store(SS_out_ptr + pid_bh * D + rows, s_sc_bf16, mask=rmask)

        q_s_ev = tl.minimum(tl.maximum(_rint(sn_ev / s_sc_f[:, None]), -7.0), 7.0).to(tl.int32) + 8
        q_s_od = tl.minimum(tl.maximum(_rint(sn_od / s_sc_f[:, None]), -7.0), 7.0).to(tl.int32) + 8
        s_packed = ((q_s_ev << 4) | (q_s_od & 0xF)).to(tl.uint8)
        tl.store(SQ_out_ptr + row_byte_off, s_packed, mask=mask2d)

        if SYM_ONLY:
            z_sc = tl.full([BLOCK_R], 1e-12, dtype=tl.bfloat16)
            tl.store(AS_out_ptr + pid_bh * D + rows, z_sc, mask=rmask)
            tl.store(AQ_out_ptr + row_byte_off, tl.full([BLOCK_R, HALF_D], 0x88, dtype=tl.uint8), mask=mask2d)
        else:
            a_amax = tl.maximum(tl.max(tl.abs(an_ev), axis=1), tl.max(tl.abs(an_od), axis=1))
            a_sc_bf16 = (tl.maximum(a_amax, 1e-12) / 7.0).to(tl.bfloat16)
            a_sc_f = tl.maximum(a_sc_bf16.to(tl.float32), 1e-12)
            tl.store(AS_out_ptr + pid_bh * D + rows, a_sc_bf16, mask=rmask)

            q_a_ev = tl.minimum(tl.maximum(_rint(an_ev / a_sc_f[:, None]), -7.0), 7.0).to(tl.int32) + 8
            q_a_od = tl.minimum(tl.maximum(_rint(an_od / a_sc_f[:, None]), -7.0), 7.0).to(tl.int32) + 8
            a_packed = ((q_a_ev << 4) | (q_a_od & 0xF)).to(tl.uint8)
            tl.store(AQ_out_ptr + row_byte_off, a_packed, mask=mask2d)

    @triton.jit
    def _fp8_int8_fullhead_step_kernel(
        SQ_ptr,
        SS_ptr,
        AQ_ptr,
        AS_ptr,
        U_ptr,
        V_ptr,
        Q_ptr,
        G_ptr,
        GS_ptr,
        GA_ptr,
        BETA_ptr,
        SQ_out_ptr,
        SS_out_ptr,
        AQ_out_ptr,
        AS_out_ptr,
        OUT_ptr,
        D: tl.constexpr,
        BLOCK_D: tl.constexpr,
        IS_FP8: tl.constexpr,
        HAS_ERASE: tl.constexpr,
        SYM_ONLY: tl.constexpr,
    ):
        """Single-CTA fused SRAM kernel for `D <= 64` FP8 (`float8_e4m3fn`) and INT8 recurrent step."""
        pid_bh = tl.program_id(0)
        offs = tl.arange(0, BLOCK_D)
        mask1 = offs < D
        mask2 = mask1[:, None] & mask1[None, :]
        mat_off = pid_bh * D * D + offs[:, None] * D + offs[None, :]

        g_val = tl.load(G_ptr + pid_bh).to(tl.float32)
        gs_val = tl.load(GS_ptr + pid_bh).to(tl.float32)
        ga_val = tl.load(GA_ptr + pid_bh).to(tl.float32)

        ss_val = tl.load(SS_ptr + pid_bh).to(tl.float32)
        sq_val = tl.load(SQ_ptr + mat_off, mask=mask2, other=0.0).to(tl.float32)
        sd = sq_val * (gs_val * ss_val)

        if SYM_ONLY:
            ad = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
        else:
            as_val = tl.load(AS_ptr + pid_bh).to(tl.float32)
            aq_val = tl.load(AQ_ptr + mat_off, mask=mask2, other=0.0).to(tl.float32)
            ad = aq_val * (ga_val * as_val)

        u_v = tl.load(U_ptr + pid_bh * D + offs, mask=mask1, other=0.0).to(tl.float32)
        v_v = tl.load(V_ptr + pid_bh * D + offs, mask=mask1, other=0.0).to(tl.float32)
        q_v = tl.load(Q_ptr + pid_bh * D + offs, mask=mask1, other=0.0).to(tl.float32)

        w_ij = g_val * (u_v[:, None] * v_v[None, :])
        w_ji = g_val * (v_v[:, None] * u_v[None, :])

        if HAS_ERASE:
            beta_val = tl.load(BETA_ptr + pid_bh).to(tl.float32)
            nu = tl.sqrt(tl.sum(v_v * v_v, axis=0) + 1e-24)
            kh = v_v / nu
            r_v = tl.sum((sd + ad) * kh[None, :], axis=1)
            w_ij = w_ij - beta_val * (r_v[:, None] * kh[None, :])
            w_ji = w_ji - beta_val * (kh[:, None] * r_v[None, :])

        sn = tl.where(mask2, sd + 0.5 * (w_ij + w_ji), 0.0)
        if SYM_ONLY:
            an = tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32)
            out_v = tl.sum(sn * q_v[None, :], axis=1)
        else:
            an = tl.where(mask2, ad + 0.5 * (w_ij - w_ji), 0.0)
            out_v = tl.sum((sn + an) * q_v[None, :], axis=1)

        tl.store(OUT_ptr + pid_bh * D + offs, out_v, mask=mask1)

        qmax: tl.constexpr = 448.0 if IS_FP8 else 127.0
        s_amax = tl.max(tl.abs(sn))
        s_sc = tl.maximum(s_amax, 1e-12) / qmax
        tl.store(SS_out_ptr + pid_bh, s_sc)
        s_scaled = tl.minimum(tl.maximum(sn / s_sc, -qmax), qmax)
        if IS_FP8:
            tl.store(SQ_out_ptr + mat_off, s_scaled.to(tl.float8e4nv), mask=mask2)
        else:
            tl.store(SQ_out_ptr + mat_off, _rint(s_scaled).to(tl.int8), mask=mask2)

        if SYM_ONLY:
            tl.store(AS_out_ptr + pid_bh, 1e-12)
            if IS_FP8:
                tl.store(AQ_out_ptr + mat_off, tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.float32).to(tl.float8e4nv), mask=mask2)
            else:
                tl.store(AQ_out_ptr + mat_off, tl.zeros([BLOCK_D, BLOCK_D], dtype=tl.int8), mask=mask2)
        else:
            a_amax = tl.max(tl.abs(an))
            a_sc = tl.maximum(a_amax, 1e-12) / qmax
            tl.store(AS_out_ptr + pid_bh, a_sc)
            a_scaled = tl.minimum(tl.maximum(an / a_sc, -qmax), qmax)
            if IS_FP8:
                tl.store(AQ_out_ptr + mat_off, a_scaled.to(tl.float8e4nv), mask=mask2)
            else:
                tl.store(AQ_out_ptr + mat_off, _rint(a_scaled).to(tl.int8), mask=mask2)

    @triton.jit
    def _fp8_int8_large_d_erase_r_kernel(
        SQ_ptr,
        SS_ptr,
        AQ_ptr,
        AS_ptr,
        V_ptr,
        GS_ptr,
        GA_ptr,
        KH_out_ptr,
        R_out_ptr,
        D: tl.constexpr,
        BLOCK_D: tl.constexpr,
        BLOCK_R: tl.constexpr,
        SYM_ONLY: tl.constexpr,
    ):
        pid_bh = tl.program_id(0)
        pid_rb = tl.program_id(1)
        rows = pid_rb * BLOCK_R + tl.arange(0, BLOCK_R)
        cols = tl.arange(0, BLOCK_D)
        rmask = rows < D
        cmask = cols < D
        mask2d = rmask[:, None] & cmask[None, :]

        v_c = tl.load(V_ptr + pid_bh * D + cols, mask=cmask, other=0.0).to(tl.float32)
        nu = tl.sqrt(tl.sum(v_c * v_c, axis=0) + 1e-24)
        kh = v_c / nu
        if pid_rb == 0:
            tl.store(KH_out_ptr + pid_bh * D + cols, kh, mask=cmask)

        gs_val = tl.load(GS_ptr + pid_bh).to(tl.float32)
        ga_val = tl.load(GA_ptr + pid_bh).to(tl.float32)
        ss_val = tl.load(SS_ptr + pid_bh).to(tl.float32)
        mat_off = pid_bh * D * D + rows[:, None] * D + cols[None, :]
        sd = tl.load(SQ_ptr + mat_off, mask=mask2d, other=0.0).to(tl.float32) * (gs_val * ss_val)
        if SYM_ONLY:
            m = sd
        else:
            as_val = tl.load(AS_ptr + pid_bh).to(tl.float32)
            ad = tl.load(AQ_ptr + mat_off, mask=mask2d, other=0.0).to(tl.float32) * (ga_val * as_val)
            m = sd + ad
        r_strip = tl.sum(m * kh[None, :], axis=1)
        tl.store(R_out_ptr + pid_bh * D + rows, r_strip, mask=rmask)

    @triton.jit
    def _fp8_int8_large_d_striped_step_kernel(
        SQ_ptr,
        SS_ptr,
        AQ_ptr,
        AS_ptr,
        U_ptr,
        V_ptr,
        Q_ptr,
        G_ptr,
        GS_ptr,
        GA_ptr,
        BETA_ptr,
        KH_ptr,
        R_ptr,
        SQ_out_ptr,
        SS_out_ptr,
        AQ_out_ptr,
        AS_out_ptr,
        OUT_ptr,
        D: tl.constexpr,
        BLOCK_D: tl.constexpr,
        BLOCK_R: tl.constexpr,
        IS_FP8: tl.constexpr,
        HAS_ERASE: tl.constexpr,
        SYM_ONLY: tl.constexpr,
    ):
        """L1-cached 2-pass row-strip kernel for `D > 64` (e.g. `D = 128`) with zero FP32 [BH, D, D] HBM allocation."""
        pid_bh = tl.program_id(0)
        cols = tl.arange(0, BLOCK_D)
        cmask = cols < D

        g_val = tl.load(G_ptr + pid_bh).to(tl.float32)
        gs_val = tl.load(GS_ptr + pid_bh).to(tl.float32)
        ga_val = tl.load(GA_ptr + pid_bh).to(tl.float32)
        ss_val = tl.load(SS_ptr + pid_bh).to(tl.float32)
        as_val = 0.0 if SYM_ONLY else tl.load(AS_ptr + pid_bh).to(tl.float32)

        u_c = tl.load(U_ptr + pid_bh * D + cols, mask=cmask, other=0.0).to(tl.float32)
        v_c = tl.load(V_ptr + pid_bh * D + cols, mask=cmask, other=0.0).to(tl.float32)
        q_c = tl.load(Q_ptr + pid_bh * D + cols, mask=cmask, other=0.0).to(tl.float32)

        if HAS_ERASE:
            beta_val = tl.load(BETA_ptr + pid_bh).to(tl.float32)
            kh_c = tl.load(KH_ptr + pid_bh * D + cols, mask=cmask, other=0.0).to(tl.float32)
            r_c = tl.load(R_ptr + pid_bh * D + cols, mask=cmask, other=0.0).to(tl.float32)
        else:
            beta_val = 0.0
            kh_c = tl.zeros([BLOCK_D], dtype=tl.float32)
            r_c = tl.zeros([BLOCK_D], dtype=tl.float32)

        s_amax = 1e-12
        a_amax = 1e-12

        # Pass A: readout `out` + find per-head amax across L1-cached `[BLOCK_R, D]` strips
        for r0 in range(0, D, BLOCK_R):
            rows = r0 + tl.arange(0, BLOCK_R)
            rmask = rows < D
            mask2d = rmask[:, None] & cmask[None, :]
            mat_off = pid_bh * D * D + rows[:, None] * D + cols[None, :]

            sd = tl.load(SQ_ptr + mat_off, mask=mask2d, other=0.0).to(tl.float32) * (gs_val * ss_val)
            u_r = tl.load(U_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
            v_r = tl.load(V_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)

            w_ij = g_val * (u_r[:, None] * v_c[None, :])
            w_ji = g_val * (v_r[:, None] * u_c[None, :])
            if HAS_ERASE:
                r_r = tl.load(R_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
                kh_r = tl.load(KH_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
                w_ij = w_ij - beta_val * (r_r[:, None] * kh_c[None, :])
                w_ji = w_ji - beta_val * (kh_r[:, None] * r_c[None, :])

            sn = tl.where(mask2d, sd + 0.5 * (w_ij + w_ji), 0.0)
            s_amax = tl.maximum(s_amax, tl.max(tl.abs(sn)))

            if SYM_ONLY:
                out_r = tl.sum(sn * q_c[None, :], axis=1)
            else:
                ad = tl.load(AQ_ptr + mat_off, mask=mask2d, other=0.0).to(tl.float32) * (ga_val * as_val)
                an = tl.where(mask2d, ad + 0.5 * (w_ij - w_ji), 0.0)
                a_amax = tl.maximum(a_amax, tl.max(tl.abs(an)))
                out_r = tl.sum((sn + an) * q_c[None, :], axis=1)
            tl.store(OUT_ptr + pid_bh * D + rows, out_r, mask=rmask)

        qmax: tl.constexpr = 448.0 if IS_FP8 else 127.0
        s_sc = s_amax / qmax
        a_sc = (1e-12 if SYM_ONLY else (a_amax / qmax))
        tl.store(SS_out_ptr + pid_bh, s_sc)
        tl.store(AS_out_ptr + pid_bh, a_sc)

        # Pass B: quantize directly to FP8/INT8 output from L1-resident strips
        for r0 in range(0, D, BLOCK_R):
            rows = r0 + tl.arange(0, BLOCK_R)
            rmask = rows < D
            mask2d = rmask[:, None] & cmask[None, :]
            mat_off = pid_bh * D * D + rows[:, None] * D + cols[None, :]

            sd = tl.load(SQ_ptr + mat_off, mask=mask2d, other=0.0).to(tl.float32) * (gs_val * ss_val)
            u_r = tl.load(U_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
            v_r = tl.load(V_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)

            w_ij = g_val * (u_r[:, None] * v_c[None, :])
            w_ji = g_val * (v_r[:, None] * u_c[None, :])
            if HAS_ERASE:
                r_r = tl.load(R_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
                kh_r = tl.load(KH_ptr + pid_bh * D + rows, mask=rmask, other=0.0).to(tl.float32)
                w_ij = w_ij - beta_val * (r_r[:, None] * kh_c[None, :])
                w_ji = w_ji - beta_val * (kh_r[:, None] * r_c[None, :])

            sn = tl.where(mask2d, sd + 0.5 * (w_ij + w_ji), 0.0)
            s_scaled = tl.minimum(tl.maximum(sn / s_sc, -qmax), qmax)
            if IS_FP8:
                tl.store(SQ_out_ptr + mat_off, s_scaled.to(tl.float8e4nv), mask=mask2d)
            else:
                tl.store(SQ_out_ptr + mat_off, _rint(s_scaled).to(tl.int8), mask=mask2d)

            if SYM_ONLY:
                if IS_FP8:
                    tl.store(AQ_out_ptr + mat_off, tl.zeros([BLOCK_R, BLOCK_D], dtype=tl.float32).to(tl.float8e4nv), mask=mask2d)
                else:
                    tl.store(AQ_out_ptr + mat_off, tl.zeros([BLOCK_R, BLOCK_D], dtype=tl.int8), mask=mask2d)
            else:
                ad = tl.load(AQ_ptr + mat_off, mask=mask2d, other=0.0).to(tl.float32) * (ga_val * as_val)
                an = tl.where(mask2d, ad + 0.5 * (w_ij - w_ji), 0.0)
                a_scaled = tl.minimum(tl.maximum(an / a_sc, -qmax), qmax)
                if IS_FP8:
                    tl.store(AQ_out_ptr + mat_off, a_scaled.to(tl.float8e4nv), mask=mask2d)
                else:
                    tl.store(AQ_out_ptr + mat_off, _rint(a_scaled).to(tl.int8), mask=mask2d)


def can_use_triton_packed_step(state: PackedRecurrentState, d_head: int) -> bool:
    if not (HAS_TRITON and state.s_data.is_cuda):
        return False
    if state.mode not in ("int4", "fp8", "int8"):
        return False
    if state.mode == "fp8" and not (hasattr(torch, "float8_e4m3fn") and hasattr(tl, "float8e4nv")):
        return False
    if d_head % 2 != 0 or d_head > 256:
        return False
    return True


def triton_packed_savg_step(
    u: torch.Tensor,
    v: torch.Tensor,
    q: torch.Tensor,
    g: torch.Tensor,
    gs: torch.Tensor,
    ga: torch.Tensor,
    beta: torch.Tensor | None,
    state: PackedRecurrentState,
    has_erase: bool = True,
    sym_only: bool = False,
) -> Tuple[torch.Tensor, PackedRecurrentState]:
    """
    Executes one fused SRAM Triton recurrent SAVG (+ optional delta-rule erase) step directly
    on physical `PackedRecurrentState` (`int4x2`, `fp8`, or `int8`).

    Args:
        u, v, q: `[B, H, D]`
        g, gs, ga: `[B, H]`
        beta: `[B, H]` or `None`
        state: `PackedRecurrentState` with mode in `{"int4", "fp8", "int8"}`
    Returns:
        `(out: [B, H, D] in u.dtype, next_state: PackedRecurrentState)`
    """
    B, H, D = u.shape
    BH = B * H
    dev = u.device
    orig_dtype = u.dtype

    u_f = u.reshape(BH, D).float().contiguous()
    v_f = v.reshape(BH, D).float().contiguous()
    q_f = q.reshape(BH, D).float().contiguous()
    g_f = g.reshape(BH).float().contiguous()
    gs_f = gs.reshape(BH).float().contiguous()
    ga_f = ga.reshape(BH).float().contiguous()
    use_erase = bool(has_erase and beta is not None)
    beta_f = beta.reshape(BH).float().contiguous() if use_erase else g_f

    out_f = torch.empty((BH, D), device=dev, dtype=torch.float32)

    if state.mode == "int4":
        half_d_pow2 = max(8, triton.next_power_of_2(D // 2))
        block_r = 16 if D >= 16 else triton.next_power_of_2(D)
        n_rb = triton.cdiv(D, block_r)

        sq_in = state.s_data.contiguous()
        ss_in = state.s_scale.contiguous()
        aq_in = state.a_data.contiguous()
        as_in = state.a_scale.contiguous()

        sq_out = torch.empty_like(sq_in)
        ss_out = torch.empty_like(ss_in)
        aq_out = torch.empty_like(aq_in)
        as_out = torch.empty_like(as_in)

        if use_erase:
            kh_buf = torch.empty((BH, D), device=dev, dtype=torch.float32)
            r_buf = torch.empty((BH, D), device=dev, dtype=torch.float32)
            _int4x2_erase_r_kernel[(BH, n_rb)](
                sq_in,
                ss_in,
                aq_in,
                as_in,
                v_f,
                gs_f,
                ga_f,
                kh_buf,
                r_buf,
                D=D,
                HALF_D=half_d_pow2,
                BLOCK_R=block_r,
                SYM_ONLY=sym_only,
            )
        else:
            kh_buf = u_f
            r_buf = u_f

        _int4x2_step_repack_kernel[(BH, n_rb)](
            sq_in,
            ss_in,
            aq_in,
            as_in,
            u_f,
            v_f,
            q_f,
            g_f,
            gs_f,
            ga_f,
            beta_f,
            kh_buf,
            r_buf,
            sq_out,
            ss_out,
            aq_out,
            as_out,
            out_f,
            D=D,
            HALF_D=half_d_pow2,
            BLOCK_R=block_r,
            HAS_ERASE=use_erase,
            SYM_ONLY=sym_only,
        )
        next_st = PackedRecurrentState(
            s_data=sq_out,
            s_scale=ss_out,
            a_data=aq_out,
            a_scale=as_out,
            mode="int4",
            logical_dtype=state.logical_dtype,
        )
        return out_f.view(B, H, D).to(orig_dtype), next_st

    # FP8 (`float8_e4m3fn`) or INT8 (`int8`)
    is_fp8 = state.mode == "fp8"
    sq_in = state.s_data.contiguous()
    ss_in = state.s_scale.contiguous()
    aq_in = state.a_data.contiguous()
    as_in = state.a_scale.contiguous()

    sq_out = torch.empty_like(sq_in)
    ss_out = torch.empty_like(ss_in)
    aq_out = torch.empty_like(aq_in)
    as_out = torch.empty_like(as_in)

    block_d = max(16, triton.next_power_of_2(D))
    if block_d <= 64:
        n_warps = 8 if block_d == 64 else 4
        _fp8_int8_fullhead_step_kernel[(BH,)](
            sq_in,
            ss_in,
            aq_in,
            as_in,
            u_f,
            v_f,
            q_f,
            g_f,
            gs_f,
            ga_f,
            beta_f,
            sq_out,
            ss_out,
            aq_out,
            as_out,
            out_f,
            D=D,
            BLOCK_D=block_d,
            IS_FP8=is_fp8,
            HAS_ERASE=use_erase,
            SYM_ONLY=sym_only,
            num_warps=n_warps,
        )
    else:
        block_r = 16
        n_rb = triton.cdiv(D, block_r)
        if use_erase:
            kh_buf = torch.empty((BH, D), device=dev, dtype=torch.float32)
            r_buf = torch.empty((BH, D), device=dev, dtype=torch.float32)
            _fp8_int8_large_d_erase_r_kernel[(BH, n_rb)](
                sq_in,
                ss_in,
                aq_in,
                as_in,
                v_f,
                gs_f,
                ga_f,
                kh_buf,
                r_buf,
                D=D,
                BLOCK_D=block_d,
                BLOCK_R=block_r,
                SYM_ONLY=sym_only,
            )
        else:
            kh_buf = u_f
            r_buf = u_f

        _fp8_int8_large_d_striped_step_kernel[(BH,)](
            sq_in,
            ss_in,
            aq_in,
            as_in,
            u_f,
            v_f,
            q_f,
            g_f,
            gs_f,
            ga_f,
            beta_f,
            kh_buf,
            r_buf,
            sq_out,
            ss_out,
            aq_out,
            as_out,
            out_f,
            D=D,
            BLOCK_D=block_d,
            BLOCK_R=block_r,
            IS_FP8=is_fp8,
            HAS_ERASE=use_erase,
            SYM_ONLY=sym_only,
            num_warps=4,
        )

    next_st = PackedRecurrentState(
        s_data=sq_out,
        s_scale=ss_out,
        a_data=aq_out,
        a_scale=as_out,
        mode=state.mode,
        logical_dtype=state.logical_dtype,
    )
    return out_f.view(B, H, D).to(orig_dtype), next_st
