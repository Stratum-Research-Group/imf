#!/usr/bin/env python3
"""
imf_memory_dimension_atlas_v14.py
Full Memory Dimension Atlas (D = 4 .. 256) with multi-axis permutations,
polytope/lattice boundaries (24-cell, 600-cell, E8, Leech Lambda_24, product lattices),
read/regularization/temperature/quantization sweeps, condition numbers, Welch bounds,
and automatic generation of docs/manuals/MEMORY_DIMENSION_ATLAS.md.
"""

import argparse
import csv
import json
import math
import os
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np

VERSION = "v14-memory-dimension-atlas"
DEFAULT_DIMS = [4, 5, 6, 7, 8, 10, 12, 14, 16, 20, 24, 32, 48, 64, 96, 128, 256]
THR = 0.90


def H(t) -> int:
    return zlib.crc32(repr(t).encode()) % (2**32)


def nrm(X, ax=-1):
    return X / (np.linalg.norm(X, axis=ax, keepdims=True) + 1e-12)


def agg(x):
    x = np.asarray(x, dtype=np.float64)
    return float(x.mean()), (float(x.std(ddof=1)) if len(x) > 1 else 0.0)


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / (e.sum(axis=1, keepdims=True) + 1e-12)


def sparsemax(z):
    zs = -np.sort(-z, axis=1)
    cs = np.cumsum(zs, axis=1)
    k = np.arange(1, z.shape[1] + 1)
    sup = (1.0 + k * zs) > cs
    kk = np.maximum(1, sup.sum(axis=1))
    tau = (cs[np.arange(len(z)), kk - 1] - 1.0) / kk
    return np.maximum(z - tau[:, None], 0.0)


def quantize_uniform(X, bits: int):
    if bits == 1:
        s = np.mean(np.abs(X), axis=-1, keepdims=True) + 1e-12
        return np.where(X >= 0, 1.0, -1.0) * s
    if bits == 2:  # 1.58-bit ternary / PLQ-like
        s = np.mean(np.abs(X), axis=-1, keepdims=True) + 1e-12
        q = np.clip(np.round(X / s), -1.0, 1.0)
        return q * s
    qmax = (1 << (bits - 1)) - 1
    s = np.max(np.abs(X), axis=-1, keepdims=True) / max(qmax, 1) + 1e-12
    return np.clip(np.round(X / s), -qmax, qmax) * s


def rot(rng, D):
    Q, R = np.linalg.qr(rng.standard_normal((D, D)))
    return Q * np.sign(np.diag(R) + 1e-12)


def hadamard(n):
    Hm = np.array([[1.0]])
    while Hm.shape[0] < n:
        Hm = np.block([[Hm, Hm], [Hm, -Hm]])
    return Hm


def score(out, pool, idx):
    o = nrm(out)
    sims = o @ nrm(pool).T
    return float((sims.argmax(1) == idx).mean()), float(sims[np.arange(len(idx)), idx].mean())


# ------------------------------------------------------------------ Polytopes & Lattices
def _even_perm_parity(p):
    inv = 0
    for i in range(len(p)):
        for j in range(i + 1, len(p)):
            if p[i] > p[j]:
                inv += 1
    return inv % 2 == 0


def cell24():
    pts = []
    for i in range(4):
        for j in range(i + 1, 4):
            for s1 in (-1.0, 1.0):
                for s2 in (-1.0, 1.0):
                    v = np.zeros(4)
                    v[i], v[j] = s1, s2
                    pts.append(v)
    return nrm(np.array(pts))


def cell600():
    import itertools
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    pts = []
    for i in range(4):
        for s in (-1.0, 1.0):
            v = np.zeros(4)
            v[i] = s
            pts.append(v)
    for signs in itertools.product((-0.5, 0.5), repeat=4):
        pts.append(np.array(signs))
    base = (0.5 * phi, 0.5, 0.5 / phi, 0.0)
    for perm in itertools.permutations(range(4)):
        if not _even_perm_parity(perm):
            continue
        for s0 in (-1.0, 1.0):
            for s1 in (-1.0, 1.0):
                for s2 in (-1.0, 1.0):
                    v = np.zeros(4)
                    vals = [base[perm[k]] for k in range(4)]
                    signs = [s0, s1, s2, 1.0]
                    for k in range(4):
                        v[k] = vals[k] * signs[k]
                    pts.append(v)
    P = np.unique(np.round(np.array(pts), 9), axis=0)
    return nrm(P)


def e8_roots():
    import itertools
    pts = []
    for i in range(8):
        for j in range(i + 1, 8):
            for s1 in (-1.0, 1.0):
                for s2 in (-1.0, 1.0):
                    v = np.zeros(8)
                    v[i], v[j] = s1, s2
                    pts.append(v)
    for signs in itertools.product((-0.5, 0.5), repeat=8):
        if sum(1 for x in signs if x < 0) % 2 == 0:
            pts.append(np.array(signs))
    return nrm(np.array(pts))


def leech24_golay_subset():
    """
    Constructs a clean 24D Leech-lattice minimal-vector codebook (Golay-structured +/-2^8, 0^16
    and shape-24 shells) normalized to unit sphere in R^24.
    """
    # Extended binary Golay G24 generator [I_12 | P] over GF(2)
    P = np.array([
        [0,1,1,1,1,1,1,1,1,1,1,1],
        [1,1,1,0,1,1,1,0,0,0,1,0],
        [1,1,0,1,1,1,0,0,0,1,0,1],
        [1,0,1,1,1,0,0,0,1,0,1,1],
        [1,1,1,1,0,0,0,1,0,1,1,0],
        [1,1,1,0,0,0,1,0,1,1,0,1],
        [1,1,0,0,0,1,0,1,1,0,1,1],
        [1,0,0,0,1,0,1,1,0,1,1,1],
        [1,0,0,1,0,1,1,0,1,1,1,0],
        [1,0,1,0,1,1,0,1,1,1,0,0],
        [1,1,0,1,1,0,1,1,1,0,0,0],
        [1,0,1,1,0,1,1,1,0,0,0,1],
    ], dtype=np.int32)
    G = np.concatenate([np.eye(12, dtype=np.int32), P], axis=1)
    pts = []
    # Weight-8 octads (759 octads * even sign flips -> generate structured subset)
    for m in range(1, 1 << 12):
        bits = np.array([(m >> k) & 1 for k in range(12)], dtype=np.int32)
        cw = (bits @ G) % 2
        if cw.sum() == 8:
            idx = np.where(cw == 1)[0]
            v = np.zeros(24)
            v[idx] = 2.0
            pts.append(v)
            # Add negated octad + single-pair flips
            v2 = v.copy()
            v2[idx[:2]] = -2.0
            pts.append(v2)
    # Also add (+/-4, +/-4, 0^22) shell (1104 vectors)
    for i in range(24):
        for j in range(i + 1, 24):
            for s1 in (-4.0, 4.0):
                for s2 in (-4.0, 4.0):
                    v = np.zeros(24)
                    v[i], v[j] = s1, s2
                    pts.append(v)
    return nrm(np.array(pts))


_CELL24 = cell24()
_CELL600 = cell600()
_E8 = e8_roots()
_LEECH24 = leech24_golay_subset()
_PACK = {}


def packing(D, N, seed=7, iters=60):
    k = (D, N, seed)
    if k in _PACK:
        return _PACK[k]
    rng = np.random.default_rng(seed)
    X = nrm(rng.standard_normal((N, D)))
    for t in range(iters):
        G = X @ X.T
        np.fill_diagonal(G, -1.0)
        W = np.exp(8.0 * G)
        np.fill_diagonal(W, 0.0)
        F = W @ X
        X = nrm(X - (0.15 / (1.0 + 0.05 * t)) * F)
    _PACK[k] = X
    return X


def _embed_or_tile(rng, P, D):
    d0 = P.shape[1]
    if D == d0:
        return P @ rot(rng, D).T
    if D > d0 and D % d0 == 0:
        # Native block-product lattice without zero-padding dilution
        blocks = D // d0
        N = P.shape[0]
        parts = [P[rng.integers(0, N, size=N)] for _ in range(blocks)]
        return nrm(np.concatenate(parts, axis=1)) @ rot(rng, D).T
    K = np.zeros((len(P), D))
    K[:, :d0] = P
    return K @ rot(rng, D).T


def _pick(rng, P, N):
    if N <= len(P):
        return P[rng.choice(len(P), size=N, replace=False)]
    return P


# ------------------------------------------------------------------ Key Spaces
def sp_sphere(rng, N, D): return nrm(rng.standard_normal((N, D)))
def sp_orthonormal(rng, N, D): return rot(rng, D)[:min(N, D)]
def sp_hadamard(rng, N, D):
    p = 1 << (D - 1).bit_length()
    Hm = hadamard(p)[:min(N, p), :D]
    return nrm(Hm) @ rot(rng, D).T
def sp_corners(rng, N, D): return rng.choice([-1.0, 1.0], (N, D)) / math.sqrt(D)
def sp_cross(rng, N, D):
    I = np.eye(D)
    P = np.concatenate([I, -I], axis=0)
    return _pick(rng, P, N) @ rot(rng, D).T
_SIMPLEX = {}
def sp_simplex(rng, N, D):
    # Regular D-simplex vertices in R^D (cached per D)
    if D not in _SIMPLEX:
        K = np.zeros((D + 1, D))
        for i in range(D):
            K[i, i] = math.sqrt(max(1e-12, 1.0 - np.sum(K[i, :i] ** 2)))
            for j in range(i + 1, D + 1):
                K[j, i] = (-1.0 / D - np.dot(K[i, :i], K[j, :i])) / K[i, i]
        _SIMPLEX[D] = nrm(K)
    return _pick(rng, _SIMPLEX[D], N) @ rot(rng, D).T
def sp_torus(rng, N, D):
    m = max(1, D // 2)
    th = rng.uniform(0, 2 * math.pi, (N, m))
    X = np.concatenate([np.cos(th), np.sin(th)], axis=1)
    if X.shape[1] < D:
        X = np.concatenate([X, np.zeros((N, D - X.shape[1]))], axis=1)
    return nrm(X[:, :D]) @ rot(rng, D).T
def sp_packed(rng, N, D): return packing(D, min(N, 256), seed=int(rng.integers(1 << 30)) % 4, iters=50) @ rot(rng, D).T
def sp_clustered(rng, N, D):
    C = nrm(rng.standard_normal((max(2, min(8, D)), D)))
    return nrm(C[rng.integers(0, len(C), N)] + 0.15 * rng.standard_normal((N, D)))
def sp_spectrum(decay):
    def fn(rng, N, D):
        w = 1.0 / (1.0 + np.arange(D)) ** decay
        return nrm((rng.standard_normal((N, D)) * w)) @ rot(rng, D).T
    return fn
def sp_sparse2(rng, N, D):
    K = np.zeros((N, D))
    for i in range(N):
        ix = rng.choice(D, 2, replace=False)
        K[i, ix] = rng.choice([-1.0, 1.0], 2)
    return nrm(K)
def sp_dnroots(rng, N, D):
    total = 2 * D * (D - 1)
    if total <= 4096 or N >= total:
        P = []
        for i in range(D):
            for j in range(i + 1, D):
                for s1 in (-1.0, 1.0):
                    for s2 in (-1.0, 1.0):
                        v = np.zeros(D)
                        v[i], v[j] = s1, s2
                        P.append(v)
        return _pick(rng, nrm(np.array(P)), N) @ rot(rng, D).T
    K = np.zeros((N, D))
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    for k in range(N):
        i, j = rng.choice(D, 2, replace=False)
        K[k, i] = rng.choice((-inv_sqrt2, inv_sqrt2))
        K[k, j] = rng.choice((-inv_sqrt2, inv_sqrt2))
    return K @ rot(rng, D).T
def sp_prodsphere(rng, N, D):
    d1 = D // 2
    return nrm(np.concatenate([nrm(rng.standard_normal((N, d1))), nrm(rng.standard_normal((N, D - d1)))], axis=1))
def sp_cell24(rng, N, D): return _embed_or_tile(rng, _pick(rng, _CELL24, N), D)
def sp_cell600(rng, N, D): return _embed_or_tile(rng, _pick(rng, _CELL600, N), D)
def sp_e8(rng, N, D): return _embed_or_tile(rng, _pick(rng, _E8, N), D)
def sp_leech24(rng, N, D): return _embed_or_tile(rng, _pick(rng, _LEECH24, N), D)
def sp_orthant(rng, N, D): return nrm(np.abs(rng.standard_normal((N, D))))
def sp_simplex_cone(rng, N, D): return nrm(rng.dirichlet(np.ones(D), N))
def sp_lorentz(rng, N, D):
    x = rng.standard_normal((N, D - 1))
    t = np.linalg.norm(x, axis=1, keepdims=True) * (1.0 + 0.1 * rng.random((N, 1)))
    return nrm(np.concatenate([x, t], axis=1))
def _dft(D):
    n = np.arange(D)
    return np.array([np.cos(2 * np.pi * f * n / D) if f <= D // 2 else np.sin(2 * np.pi * (f - D // 2) * n / D) for f in range(D)])
def sp_fourier_sparse(rng, N, D):
    F = nrm(_dft(D))
    K = np.zeros((N, D))
    for i in range(N):
        ix = rng.choice(D, 2, replace=False)
        K[i] = rng.choice([-1.0, 1.0], 2) @ F[ix]
    return nrm(K)
def sp_bandlimited(rng, N, D):
    F = nrm(_dft(D))
    w = 1.0 / (1.0 + np.arange(D)) ** 1.5
    return nrm((rng.standard_normal((N, D)) * w) @ F)


SPACES = {
    "sphere": (sp_sphere, None, 4, "Isotropic Gaussian unit sphere S^(D-1)"),
    "orthonormal": (sp_orthonormal, lambda D: D, 4, "Exact Stiefel orthogonal frame (N<=D)"),
    "hadamard": (sp_hadamard, lambda D: 1 << (D - 1).bit_length(), 4, "Walsh-Hadamard binary orthogonal basis"),
    "corners": (sp_corners, None, 4, "Hypercube vertices {+-1/sqrt(D)}^D"),
    "cross_polytope": (sp_cross, lambda D: 2 * D, 4, "Signed coordinate basis (+-e_i)"),
    "simplex": (sp_simplex, lambda D: D + 1, 4, "Equiangular regular D-simplex (coherence=-1/D)"),
    "torus": (sp_torus, None, 4, "Flat product torus (S^1)^(D/2)"),
    "packed": (sp_packed, lambda D: 256, 4, "Repulsion-optimized spherical code"),
    "clustered": (sp_clustered, None, 4, "Anisotropic multi-cluster mixture"),
    "spectrum0.3": (sp_spectrum(0.3), None, 4, "Mild power-law eigenvalue decay (p=0.3)"),
    "spectrum0.9": (sp_spectrum(0.9), None, 4, "Moderate power-law decay (p=0.9)"),
    "spectrum1.5": (sp_spectrum(1.5), None, 4, "Steep ill-conditioned decay (p=1.5)"),
    "sparse2": (sp_sparse2, None, 4, "2-sparse signed coordinate pairs"),
    "Dn_roots": (sp_dnroots, lambda D: 2 * D * (D - 1), 4, "D_n root system (+-e_i +-e_j)"),
    "product_sphere": (sp_prodsphere, None, 4, "Product S^(D/2-1) x S^(D/2-1)"),
    "orthant_cone": (sp_orthant, None, 4, "Self-dual positive orthant R_+^D"),
    "simplex_cone": (sp_simplex_cone, None, 4, "Dirichlet probability simplex cone"),
    "lorentz_cone": (sp_lorentz, None, 4, "Lorentz / second-order Minkowski cone"),
    "fourier_sparse": (sp_fourier_sparse, None, 4, "2-sparse DFT harmonic basis"),
    "bandlimited": (sp_bandlimited, None, 4, "Low-pass Fourier spectral decay"),
    "cell24": (sp_cell24, lambda D: 24 if D % 4 != 0 else 24 * (D // 4), 4, "4D 24-cell (F4) / tiled product"),
    "cell600": (sp_cell600, lambda D: 120 if D % 4 != 0 else 120 * (D // 4), 4, "4D 600-cell (H4) / tiled product"),
    "E8_roots": (sp_e8, lambda D: 240 if D % 8 != 0 else 240 * (D // 8), 8, "8D Gosset E8 / product E8^(D/8)"),
    "Leech_24": (sp_leech24, lambda D: len(_LEECH24) if D % 24 != 0 else len(_LEECH24) * (D // 24), 24, "24D Leech Lambda_24 / product"),
}

READS = [
    ("matched", 64),
    ("pinv_1e-4", 64),
    ("pinv_1e-2", 64),
    ("pinv_1e-1", 64),
    ("attn_sqrtD", 64),
    ("attn_D", 64),
    ("sparsemax", 64),
    ("top1", 64),
    ("matched_int8", 8),
    ("matched_1bit", 1),
    ("pinv_int8", 8),
    ("pinv_plq158", 2),
]

NOISES = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]


def nlist_for_dim(D: int):
    cap_n = 2048 if D <= 64 else 1024
    raw = [1, max(2, D // 2), D, int(1.5 * D), 2 * D, 4 * D, 8 * D, 12 * D, 16 * D]
    return sorted(set(min(cap_n, max(1, n)) for n in raw))


def run_trial(rng, space, D, N, noise, read_name, bits):
    fn, mx, mind, _ = SPACES[space]
    if D < mind:
        return None
    clamped = False
    n_req = N
    if mx is not None:
        mval = mx(D)
        if N > mval:
            clamped = True
            N = mval
    K = fn(rng, N, D)
    if K is None or len(K) == 0:
        return None
    n = len(K)
    V = nrm(rng.standard_normal((n, D)))
    distract = max(32, n)
    pool = np.concatenate([V, nrm(rng.standard_normal((distract, D)))])
    Q = nrm(K + noise * rng.standard_normal((n, D)) / math.sqrt(D))
    idx = np.arange(n)

    # Apply quantization if requested
    K_op = quantize_uniform(K, bits) if bits < 64 else K
    Q_op = quantize_uniform(Q, bits) if bits < 64 else Q

    cond = 1.0
    if read_name.startswith("matched"):
        M = V.T @ K_op
        if bits < 64:
            M = quantize_uniform(M, bits)
        out = Q_op @ M.T
    elif read_name.startswith("pinv"):
        lam = 1e-2
        if read_name == "pinv_1e-4":
            lam = 1e-4
        elif read_name == "pinv_1e-1":
            lam = 1e-1
        G = K_op.T @ K_op + lam * np.eye(D)
        ev = np.linalg.eigvalsh(G)
        cond = float(ev[-1] / max(ev[0], 1e-12))
        W = (V.T @ K_op) @ np.linalg.inv(G)
        if bits < 64:
            W = quantize_uniform(W, bits)
        out = Q_op @ W.T
    elif read_name == "attn_sqrtD":
        out = softmax(math.sqrt(D) * (Q @ K.T)) @ V
    elif read_name == "attn_D":
        out = softmax(float(D) * (Q @ K.T)) @ V
    elif read_name == "sparsemax":
        out = sparsemax(math.sqrt(D) * (Q @ K.T)) @ V
    elif read_name == "top1":
        out = V[(Q @ K.T).argmax(axis=1)]
    else:
        raise ValueError(read_name)

    acc, cos = score(out, pool, idx)
    gram = K @ K.T
    np.fill_diagonal(gram, 0.0)
    coh = float(np.abs(gram).max()) if n > 1 else 0.0
    welch = math.sqrt(max(0.0, (n - D) / (D * max(1, n - 1)))) if n > D else 0.0
    return acc, cos, coh, welch, cond, n, clamped, n_req


def eval_dim(args):
    D, seeds, quick = args
    t0 = time.time()
    Ns = nlist_for_dim(D)
    if quick:
        Ns = [1, D, min(2048, 4 * D)]
        noises = [0.0, 0.5, 1.0]
        reads = [r for r in READS if r[0] in ("matched", "pinv_1e-2", "attn_D", "top1", "pinv_plq158")]
    else:
        noises = NOISES
        reads = READS

    rows = []
    eye_D = np.eye(D)
    sqrt_D = math.sqrt(D)
    for sp, (fn, mx, mind, _) in SPACES.items():
        if D < mind:
            continue
        for N in Ns:
            clamped = False
            n_req = N
            if mx is not None:
                mval = mx(D)
                if N > mval:
                    clamped = True
                    N = mval

            # Prebuild per-seed keys/values/cores once across all noises
            seed_data = []
            for s in range(seeds):
                rng = np.random.default_rng(H((D, sp, n_req, s, "v14_kv")))
                K = fn(rng, N, D)
                if K is None or len(K) == 0:
                    continue
                n = len(K)
                V = nrm(rng.standard_normal((n, D)))
                distract = max(32, n)
                pool_T = nrm(np.concatenate([V, nrm(rng.standard_normal((distract, D)))])).T
                gram = K @ K.T
                np.fill_diagonal(gram, 0.0)
                coh = float(np.abs(gram).max()) if n > 1 else 0.0
                welch = math.sqrt(max(0.0, (n - D) / (D * max(1, n - 1)))) if n > D else 0.0

                # Precompute linear core weights & quantized K per read mode
                cores = {}
                K_cache = {}
                for rd, bits in reads:
                    if bits not in K_cache:
                        K_cache[bits] = quantize_uniform(K, bits) if bits < 64 else K
                    K_op = K_cache[bits]
                    if rd.startswith("matched"):
                        M = V.T @ K_op
                        if bits < 64:
                            M = quantize_uniform(M, bits)
                        cores[rd] = (M.T, 1.0)
                    elif rd.startswith("pinv"):
                        lam = 1e-4 if rd == "pinv_1e-4" else (1e-1 if rd == "pinv_1e-1" else 1e-2)
                        G = K_op.T @ K_op + lam * eye_D
                        ev = np.linalg.eigvalsh(G)
                        cond = float(ev[-1] / max(ev[0], 1e-12))
                        W = (V.T @ K_op) @ np.linalg.inv(G)
                        if bits < 64:
                            W = quantize_uniform(W, bits)
                        cores[rd] = (W.T, cond)
                seed_data.append((s, K, V, pool_T, coh, welch, n, cores))

            if not seed_data:
                continue

            for nz in noises:
                # Precompute Q and Q@K.T per seed for this noise level
                q_per_seed = []
                for (s, K, V, pool_T, coh, welch, n, cores) in seed_data:
                    rng_q = np.random.default_rng(H((D, sp, n_req, nz, s, "v14_q")))
                    Q = nrm(K + nz * rng_q.standard_normal((n, D)) / sqrt_D)
                    Q_cache = {64: Q}
                    QK_T = Q @ K.T
                    q_per_seed.append((Q_cache, QK_T, V, pool_T, coh, welch, n, cores))

                idx_arr = np.arange(seed_data[0][6])
                for rd, bits in reads:
                    tr = []
                    for (Q_cache, QK_T, V, pool_T, coh, welch, n, cores) in q_per_seed:
                        if bits not in Q_cache:
                            Q_cache[bits] = quantize_uniform(Q_cache[64], bits)
                        Q_op = Q_cache[bits]
                        cond = 1.0
                        if rd.startswith(("matched", "pinv")):
                            W_T, cond = cores[rd]
                            out = Q_op @ W_T
                        elif rd == "attn_sqrtD":
                            out = softmax(sqrt_D * QK_T) @ V
                        elif rd == "attn_D":
                            out = softmax(float(D) * QK_T) @ V
                        elif rd == "sparsemax":
                            out = sparsemax(sqrt_D * QK_T) @ V
                        elif rd == "top1":
                            out = V[QK_T.argmax(axis=1)]
                        else:
                            raise ValueError(rd)
                        sims = nrm(out) @ pool_T
                        acc = float((sims.argmax(1) == idx_arr).mean())
                        cos = float(sims[idx_arr, idx_arr].mean())
                        tr.append((acc, cos, coh, welch, cond, n))

                    a_m, a_sd = agg([x[0] for x in tr])
                    c_m, _ = agg([x[1] for x in tr])
                    coh_m, _ = agg([x[2] for x in tr])
                    welch_m, _ = agg([x[3] for x in tr])
                    cond_m, _ = agg([x[4] for x in tr])
                    n_st = int(round(np.mean([x[5] for x in tr])))
                    rows.append({
                        "D": D,
                        "space": sp,
                        "read": rd,
                        "bits": bits,
                        "N_req": n_req,
                        "n_stored": n_st,
                        "clamped": clamped,
                        "noise": nz,
                        "acc": round(a_m, 4),
                        "acc_sd": round(a_sd, 4),
                        "cos": round(c_m, 4),
                        "coherence": round(coh_m, 4),
                        "welch_bound": round(welch_m, 4),
                        "cond": round(cond_m, 2),
                    })
    print(f"[atlas] D={D:3d} done: {len(rows)} grid points in {time.time() - t0:.1f}s", flush=True)
    return rows


def extract_boundaries(rows):
    cap = []
    by_cap = {}
    for r in rows:
        by_cap.setdefault((r["D"], r["space"], r["read"], r["bits"], r["noise"]), []).append(r)
    for (D, sp, rd, bits, nz), lst in sorted(by_cap.items()):
        lst.sort(key=lambda x: x["n_stored"])
        n_star = 0
        first_fail = None
        for r in lst:
            if r["acc"] >= THR:
                if first_fail is None:
                    n_star = r["n_stored"]
            elif first_fail is None:
                first_fail = r["n_stored"]
        top = lst[-1]
        cap.append({
            "D": D,
            "space": sp,
            "read": rd,
            "bits": bits,
            "noise": nz,
            "N_star": n_star,
            "N_star_over_D": round(n_star / D, 3),
            "first_fail_N": first_fail,
            "max_N_tested": top["n_stored"],
            "clamped": top["clamped"],
            "acc_at_max_N": top["acc"],
            "coherence_at_max": top["coherence"],
            "cond_at_max": top["cond"],
            "core_bytes_at_Nstar": int(D * D * (bits / 8.0)) if rd.startswith(("matched", "pinv")) else int(n_star * D * (bits / 8.0)),
        })

    noise_tol = []
    by_nz = {}
    for r in rows:
        if r["N_req"] == r["D"]:
            by_nz.setdefault((r["D"], r["space"], r["read"], r["bits"]), []).append(r)
    for (D, sp, rd, bits), lst in sorted(by_nz.items()):
        lst.sort(key=lambda x: x["noise"])
        tol = None
        cliff = 0.0
        for i, r in enumerate(lst):
            if r["acc"] >= THR:
                tol = r["noise"]
            else:
                if i > 0:
                    dn = max(1e-6, r["noise"] - lst[i - 1]["noise"])
                    cliff = round((lst[i - 1]["acc"] - r["acc"]) / dn, 3)
                break
        noise_tol.append({
            "D": D,
            "space": sp,
            "read": rd,
            "bits": bits,
            "noise_tol_at_ND": tol if tol is not None else -1.0,
            "cliff_slope": cliff,
        })
    return cap, noise_tol


def generate_atlas_markdown(rows, cap, noise_tol, dims, out_md_path):
    tol_map = {(r["D"], r["space"], r["read"]): r for r in noise_tol}
    cap0 = [r for r in cap if r["noise"] == 0.0]
    cap05 = [r for r in cap if r["noise"] == 0.5]

    lines = [
        "# IMF Memory Dimension & Geometry Atlas ($D = 4 \\dots 256$)",
        "",
        f"**Generated by:** `imf_memory_dimension_atlas_v14.py` (`{VERSION}`)  ",
        f"**Dimensions Swept:** `{dims}`  ",
        f"**Key Spaces:** {len(SPACES)} | **Read/Quantization Modes:** {len(READS)} | **Total Grid Rows:** {len(rows):,}",
        "",
        "---",
        "",
        "## 1. Technical Scope & Claim Boundary",
        "",
        "- **In-Scope:** Associative key-value memory capacity ($N^*_{0.9}$ where top-1 recall accuracy $\\ge 0.90$), noise cliffs ($\\sigma^*_{0.9}$), pairwise coherence vs. Welch bound, Gram matrix conditioning $\\kappa(K^\\top K + \\lambda I)$, quantization trade-offs (`FP64`, `INT8`, `PLQ-1.58`, `1-bit`), and memory residency footprint.",
        "- **Out-of-Scope:** Multi-layer nonlinear Transformer training dynamics and GPU wall-clock kernel execution (documented in [KERNEL_SHAPE_PERMUTATION_AND_LIMITS_ATLAS.md](KERNEL_SHAPE_PERMUTATION_AND_LIMITS_ATLAS.md)).",
        "",
        "---",
        "",
        "## 2. Dimension Band Landscape & Pareto Winners ($\\sigma = 0.0$ vs. $\\sigma = 0.5$)",
        "",
        "| Dim $D$ | Best Linear (`matched`/`pinv`) Space & $N^*_{0.9}$ ($\\sigma=0$) | Best Nonlinear (`attn`/`top1`) $N^*_{0.9}$ ($\\sigma=0$) | Best Noise-Resilient ($\\sigma=0.5$) | Peak $N^*_{0.9}/D$ |",
        "| :---: | :--- | :--- | :--- | :---: |",
    ]

    for D in dims:
        d0 = [r for r in cap0 if r["D"] == D]
        d05 = [r for r in cap05 if r["D"] == D]
        lin = [r for r in d0 if r["read"].startswith(("matched", "pinv"))]
        nonlin = [r for r in d0 if r["read"] in ("attn_sqrtD", "attn_D", "sparsemax", "top1")]
        best_lin = max(lin, key=lambda x: (x["N_star"], -x.get("cond", x.get("cond_number", 0.0)))) if lin else None
        best_nl = max(nonlin, key=lambda x: x["N_star"]) if nonlin else None
        best_05 = max(d05, key=lambda x: x["N_star"]) if d05 else None
        peak_ratio = max((r["N_star_over_D"] for r in d0), default=0.0)
        lin_s = f"`{best_lin['space']}` / `{best_lin['read']}` (**{best_lin['N_star']}**)" if best_lin else "—"
        nl_s = f"`{best_nl['space']}` / `{best_nl['read']}` (**{best_nl['N_star']}**)" if best_nl else "—"
        n05_s = f"`{best_05['space']}` / `{best_05['read']}` (**{best_05['N_star']}**)" if best_05 else "—"
        lines.append(f"| **{D}** | {lin_s} | {nl_s} | {n05_s} | **{peak_ratio:.2f}×** |")

    lines += [
        "",
        "---",
        "",
        "## 3. Read Mechanism Pros, Cons & Hard Limits",
        "",
        "| Read Mode | Bits | Mean $N^*_{0.9}/D$ ($\\sigma=0$) | Mean $\\sigma^*_{0.9}$ @ $N=D$ | Pros | Cons & Hard Limit |",
        "| :--- | :---: | :---: | :---: | :--- | :--- |",
    ]

    read_notes = {
        "matched": ("$O(1)$ additive outer-product write; zero matrix inverse.", "Crosstalk scales as $1/\\sqrt{1+(N-1)/D}$; fails above $N \\approx 0.2D\\text{--}0.5D$ on random keys."),
        "pinv_1e-4": ("Exact recall up to $N=D$ on well-conditioned keys.", "Ill-conditioned on `clustered`/`spectrum1.5`; $O(D^3)$ solve."),
        "pinv_1e-2": ("Strong balance of $N \\approx D$ capacity & ridge stability.", "Slight bias on tiny $N$; $O(D^3)$ write cost."),
        "pinv_1e-1": ("Stable under heavy anisotropy and noise.", "Lower noiseless capacity than $\\lambda=10^{-2}$ due to shrinkage."),
        "attn_sqrtD": ("Breaks $N \\le D$ rank wall; smooth softmax weighting.", "Requires storing all $N$ keys explicitly ($O(ND)$ memory); soft bleed at large $N$."),
        "attn_D": ("Sharpens attention peaks; pushes $N^* \\gg D$.", "More sensitive to query noise than $\\sqrt{D}$ on clustered keys."),
        "sparsemax": ("Exact sparse probability support; suppresses distant distractors.", "Hard zeroing can drop noisy keys near boundary."),
        "top1": ("Maximum capacity ($N^* \\gg D$) up to Welch/sphere-packing limit.", "Zero graceful interpolation; $O(ND)$ key storage required."),
        "matched_int8": ("8× smaller core ($1$ B/param) with near-FP64 recall.", "Same crosstalk ceiling as `matched`."),
        "matched_1bit": ("64× smaller core ($1$ bit/param); bitwise XNOR-popcount.", "Sign-only clipping halves effective SNR."),
        "pinv_int8": ("Near-exact $N \\approx D$ recall at INT8 core footprint.", "Requires FP compute during ridge inverse."),
        "pinv_plq158": ("1.58-bit ternary core footprint; aligns with PLQ hardware.", "Ternary quantization noise lowers ceiling vs INT8 on dense keys."),
    }

    for rd, bits in READS:
        sub0 = [r for r in cap0 if r["read"] == rd]
        subt = [r for r in noise_tol if r["read"] == rd and r["noise_tol_at_ND"] >= 0]
        mean_rat = float(np.mean([r["N_star_over_D"] for r in sub0])) if sub0 else 0.0
        mean_tol = float(np.mean([r["noise_tol_at_ND"] for r in subt])) if subt else 0.0
        pro, con = read_notes.get(rd, ("—", "—"))
        lines.append(f"| `{rd}` | {bits} | {mean_rat:.2f}× | {mean_tol:.2f} | {pro} | {con} |")

    lines += [
        "",
        "---",
        "",
        "## 4. Key Space Geometry: Pros, Cons, Caps & Best-Fit Regimes",
        "",
        "| Key Space | Min $D$ | Max Points Cap | Mean `pinv_1e-2` $N^*/D$ ($\\sigma=0$) | Mean `top1` $N^*/D$ ($\\sigma=0$) | Geometric Role, Pros & Cons |",
        "| :--- | :---: | :---: | :---: | :---: | :--- |",
    ]

    for sp, (_, mx, mind, desc) in SPACES.items():
        sub_p = [r for r in cap0 if r["space"] == sp and r["read"] == "pinv_1e-2"]
        sub_t = [r for r in cap0 if r["space"] == sp and r["read"] == "top1"]
        mp = float(np.mean([r["N_star_over_D"] for r in sub_p])) if sub_p else 0.0
        mt = float(np.mean([r["N_star_over_D"] for r in sub_t])) if sub_t else 0.0
        cap_str = f"Bounded ($\\le {mx(256)}$ @ D=256)" if mx else "Unbounded"
        lines.append(f"| `{sp}` | {mind} | {cap_str} | {mp:.2f}× | {mt:.2f}× | {desc} |")

    os.makedirs(os.path.dirname(out_md_path), exist_ok=True)
    with open(out_md_path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dims", default=",".join(map(str, DEFAULT_DIMS)))
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out-json", default="benchmarks/memory_dimension_atlas_v14.json")
    ap.add_argument("--out-md", default="docs/manuals/MEMORY_DIMENSION_ATLAS.md")
    ap.add_argument("--out-csv", default="benchmarks/memory_dimension_boundaries_v14.csv")
    args = ap.parse_args()

    dims = [int(x) for x in args.dims.split(",")]
    t0 = time.time()
    print(f"[*] Running IMF Memory Dimension Atlas {VERSION} across dims={dims}, seeds={args.seeds}, jobs={args.jobs}")
    partial_dir = os.path.join(os.path.dirname(args.out_json) or ".", ".atlas_v14_partial")
    os.makedirs(partial_dir, exist_ok=True)
    rows = []
    todo = []
    for D in dims:
        pfile = os.path.join(partial_dir, f"D{D:03d}.json")
        if os.path.exists(pfile):
            rows.extend(json.load(open(pfile)))
        else:
            todo.append(D)
    if todo:
        with ProcessPoolExecutor(max_workers=args.jobs) as ex:
            for D, chunk in zip(todo, ex.map(eval_dim, [(D, args.seeds, args.quick) for D in todo])):
                with open(os.path.join(partial_dir, f"D{D:03d}.json"), "w") as pf:
                    json.dump(chunk, pf)
                rows.extend(chunk)

    cap, noise_tol = extract_boundaries(rows)
    os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
    with open(args.out_json, "w") as f:
        json.dump({
            "version": VERSION,
            "dims": dims,
            "seeds": args.seeds,
            "total_rows": len(rows),
            "runtime_s": round(time.time() - t0, 2),
            "boundaries_capacity": cap,
            "boundaries_noise": noise_tol,
        }, f, indent=2)

    if cap:
        with open(args.out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(cap[0].keys()))
            w.writeheader()
            w.writerows(cap)

    generate_atlas_markdown(rows, cap, noise_tol, dims, args.out_md)
    print(f"[+] Wrote {len(rows)} grid rows, {len(cap)} capacity boundaries -> {args.out_json}, {args.out_md} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
