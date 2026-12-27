"""
scripts/ncg_memory_weight_metric.py
===================================
Item (c) from ncg-spectral-triple-imf-v2-2026-12-27-03e128be.txt:
Compute the sparse Connes Lipschitz LP distance on a real model weight matrix
decomposed into its Z/2-graded symmetric |S| and antisymmetric |A| parts:
  S = 0.5 * (M + M^T),   A = 0.5 * (M - M^T)
  W_sym = |S| (zero diag),  W_anti = |A| (zero diag)
"""

import argparse
from pathlib import Path
from typing import Tuple

import numpy as np
import torch
from scipy.optimize import linprog
from scipy.sparse import csr_matrix


def connes_lipschitz_lp(W: np.ndarray, p: int, q: int) -> float:
    """Weighted-graph Connes distance, Lipschitz form (sparse A_ub, O(E) assembly)."""
    N = W.shape[0]
    ii, jj = np.nonzero(np.triu(W, 1))
    E = len(ii)
    nv = N + E
    c = np.zeros(nv)
    c[p] = -1.0
    c[q] = 1.0
    rows, cols, vals, b_ub = [], [], [], []
    r = 0
    inc = [[] for _ in range(N)]
    for e, (i, j) in enumerate(zip(ii, jj)):
        w = float(W[i, j])
        if w <= 0.0:
            continue
        te = N + e
        inc[i].append((te, w))
        inc[j].append((te, w))
        rows += [r, r, r]
        cols += [i, j, te]
        vals += [-w, w, -1.0]
        b_ub.append(0.0)
        r += 1
        rows += [r, r, r]
        cols += [i, j, te]
        vals += [w, -w, -1.0]
        b_ub.append(0.0)
        r += 1
    for i in range(N):
        for te, w in inc[i]:
            rows.append(r)
            cols.append(te)
            vals.append(w)
        b_ub.append(1.0)
        r += 1
    A_ub = csr_matrix((vals, (rows, cols)), shape=(r, nv))
    bounds = [(None, None)] * N + [(0, None)] * E
    bounds[p] = (0, 0)
    sol = linprog(c, A_ub=A_ub, b_ub=np.array(b_ub), bounds=bounds, method="highs")
    if sol.status != 0:
        raise RuntimeError(f"LP failed for ({p}, {q}): status={sol.status} ({sol.message})")
    return -float(sol.fun)


def load_square_tensor(ckpt_path: Path, n: int) -> Tuple[str, np.ndarray]:
    obj = torch.load(str(ckpt_path), map_location="cpu", weights_only=True)
    state = obj.get("model_state_dict", obj.get("state_dict", obj)) if isinstance(obj, dict) else obj
    if not isinstance(state, dict):
        raise ValueError(f"Unsupported checkpoint structure in {ckpt_path}")
    for key, val in state.items():
        if isinstance(val, torch.Tensor) and val.ndim == 2 and val.shape[0] == val.shape[1] and val.shape[0] >= n:
            return key, val[:n, :n].detach().float().numpy()
    raise ValueError(f"No square 2D tensor >= {n}x{n} found in {ckpt_path}")


def hypercube_adjacency(k: int) -> np.ndarray:
    n = 1 << k
    A = np.zeros((n, n))
    for i in range(n):
        for bit in range(k):
            A[i, i ^ (1 << bit)] = 1.0
    return A


def main() -> None:
    ap = argparse.ArgumentParser(description="Connes Lipschitz LP from real checkpoint |S| and |A| weights.")
    ap.add_argument("--checkpoint", default="checkpoints/imf_drafter_distilled_15m.pt")
    ap.add_argument("--n", type=int, default=16, help="Submatrix size (default 16)")
    ap.add_argument("--graph", choices=["q4", "dense"], default="q4", help="Graph adjacency mask (default q4)")
    args = ap.parse_args()

    ckpt = Path(args.checkpoint)
    if args.graph == "q4" and args.n != 16:
        raise ValueError("--graph q4 requires --n 16")
    key, M = load_square_tensor(ckpt, args.n)
    S = 0.5 * (M + M.T)
    A = 0.5 * (M - M.T)
    W_sym = np.abs(S)
    W_anti = np.abs(A)
    np.fill_diagonal(W_sym, 0.0)
    np.fill_diagonal(W_anti, 0.0)

    if args.graph == "q4":
        mask = hypercube_adjacency(4) > 0
        W_sym = W_sym * mask
        W_anti = W_anti * mask
        W_unif = mask.astype(float)
        pairs = [(0, 1), (0, 3), (0, 7), (0, 15), (3, 12)]
    else:
        mask = ~np.eye(args.n, dtype=bool)
        W_unif = mask.astype(float)
        pairs = [(0, args.n // 4), (0, args.n // 2), (0, (3 * args.n) // 4), (1, args.n - 1)]

    # Normalise active edges to mean = 1.0 (Connes distance is homogeneous of degree -1 in W)
    W_sym_norm = W_sym / W_sym[mask].mean()
    W_anti_norm = W_anti / W_anti[mask].mean()

    print(f"Checkpoint: {ckpt}  tensor: {key}  graph: {args.graph} ({args.n}x{args.n})")
    print(f"Edge mean |S|={W_sym[mask].mean():.4e}  Edge mean |A|={W_anti[mask].mean():.4e}")
    print("   [MEAN=1.0]   pair   ham   d(unif)   d(|S|_norm)  d(|A|_norm)")
    for p, q in pairs:
        ham = bin(p ^ q).count("1") if args.graph == "q4" else -1
        du = connes_lipschitz_lp(W_unif, p, q)
        ds = connes_lipschitz_lp(W_sym_norm, p, q)
        da = connes_lipschitz_lp(W_anti_norm, p, q)
        print(f"                {p:>2},{q:<3} {ham:>3d}   {du:>7.4f}   {ds:>11.4f}  {da:>11.4f}")


if __name__ == "__main__":
    main()
