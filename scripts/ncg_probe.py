"""
scripts/ncg_probe.py -- four cheap checks of the spectral-triple machinery on things
IMF already has: a two-tier coupling, a lattice, and a weighted memory graph.

numpy + scipy only. Run: python3 scripts/ncg_probe.py

Matches v2 (ncg-spectral-triple-imf-v2-2026-12-27-03e128be.txt) with O(E)
incidence-list assembly for connes_lipschitz_lp.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond), detail))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


# ---------------------------------------------------------------- 1. two-point
def two_point_distance(m, hi0=1.0):
    """Bisect on d = f1-f2. Upper bound is doubled until infeasible."""
    D = np.array([[0.0, m], [m, 0.0]])
    check(f"two-point m={m}: D Hermitian", np.allclose(D, D.conj().T), f"{np.abs(D - D.conj().T).max():.2e}")

    def ok(d):
        f = np.diag([d, 0.0])
        return np.linalg.norm(D @ f - f @ D, 2) <= 1.0

    hi = hi0
    while ok(hi):
        hi *= 2.0
        check(f"two-point m={m}: bound stays finite", hi < 1e9, f"hi={hi}")
    lo = 0.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


print("1. TWO-POINT SPACE: d = 1/m")
worst = 0.0
for m in [0.02, 0.05, 0.1, 0.5, 1.0, 4.0, 20.0]:
    d = two_point_distance(m)
    worst = max(worst, abs(d - 1.0 / m))
    print(f"   coupling m={m:<6} -> d={d:10.6f}   (1/m={1.0 / m:10.6f})")
check("two-point matches 1/m on every m", worst < 1e-9, f"max abs err {worst:.2e}")


# ---------------------------------------------------------------- 2. clutch tier
def skew(rng, d):
    X = rng.standard_normal((d, d))
    return 0.5 * (X - X.T)


def clutch_distance(d_hi=8, d_lo=4, coupling_scale=0.1, seed=0, n_f=200):
    rng = np.random.default_rng(seed)
    Om_hi, Om_lo = skew(rng, d_hi), skew(rng, d_lo)
    C = rng.standard_normal((d_hi, d_lo)) * coupling_scale
    check("clutch: Om_hi skew", np.allclose(Om_hi, -Om_hi.T), f"{np.abs(Om_hi + Om_hi.T).max():.2e}")
    check("clutch: Om_lo skew", np.allclose(Om_lo, -Om_lo.T), f"{np.abs(Om_lo + Om_lo.T).max():.2e}")
    D = np.block([[1j * Om_hi, C], [C.T, 1j * Om_lo]])
    check("clutch: D Hermitian", np.allclose(D, D.conj().T), f"{np.abs(D - D.conj().T).max():.2e}")
    f1s, f2s = rng.standard_normal((2, n_f))
    worst = 0.0
    for f1, f2 in zip(f1s, f2s):
        if abs(f1 - f2) < 1e-9:
            continue
        f = np.block([
            [f1 * np.eye(d_hi), np.zeros((d_hi, d_lo))],
            [np.zeros((d_lo, d_hi)), f2 * np.eye(d_lo)],
        ])
        comm = D @ f - f @ D
        ratio = np.linalg.norm(comm, 2) / (abs(f1 - f2) * np.linalg.norm(C, 2))
        worst = max(worst, abs(ratio - 1.0))
    return 1.0 / np.linalg.norm(C, 2), worst


print("\n2. CLUTCH: d(tier_hi, tier_lo) = 1/||C||_2, with D Hermitian by construction")
for s in [0.02, 0.1, 0.5]:
    d, err = clutch_distance(coupling_scale=s)
    check(f"clutch s={s}: ratio is 1", err < 1e-10, f"{err:.2e}")
    print(f"   coupling scale {s:<5} -> d={d:9.4f}   max |ratio-1| over 200 f = {err:.2e}")


# ---------------------------------------------------------------- 3. lattice d_s
def _lap_from_edges(N, rows, cols):
    A = np.zeros((N, N))
    A[rows, cols] = 1.0
    A[cols, rows] = 1.0
    L = np.diag(A.sum(1)) - A
    check("laplacian: symmetric", np.allclose(L, L.T), "")
    check("laplacian: row sums zero", np.abs(L.sum(1)).max() < 1e-12, f"{np.abs(L.sum(1)).max():.2e}")
    check("laplacian: PSD", np.linalg.eigvalsh(L).min() > -1e-10, f"{np.linalg.eigvalsh(L).min():.2e}")
    return L


def torus_laplacian(L, dims):
    shape = (L,) * dims
    N = L ** dims
    idx = np.arange(N).reshape(shape)
    rows = np.concatenate([idx.ravel() for _ in range(dims)])
    cols = np.concatenate([np.roll(idx, -1, axis=ax).ravel() for ax in range(dims)])
    return _lap_from_edges(N, rows, cols)


def path_laplacian(N):
    i = np.arange(N - 1)
    return _lap_from_edges(N, i, i + 1)


def tree_laplacian(depth):
    N = 2 ** (depth + 1) - 1
    rows, cols = [], []
    for i in range(N):
        for ch in (2 * i + 1, 2 * i + 2):
            if ch < N:
                rows.append(i)
                cols.append(ch)
    return _lap_from_edges(N, np.array(rows), np.array(cols))


def small_world_laplacian(N=400, k=4, p=0.1, seed=0):
    rng = np.random.default_rng(seed)
    A = np.zeros((N, N))
    for i in range(N):
        for j in range(1, k // 2 + 1):
            A[i, (i + j) % N] = A[(i + j) % N, i] = 1.0
    for i in range(N):
        for j in range(1, k // 2 + 1):
            if rng.random() < p:
                a = (i + j) % N
                b = int(rng.integers(N))
                if b != i and A[i, b] == 0:
                    A[i, a] = A[a, i] = 0.0
                    A[i, b] = A[b, i] = 1.0
    check("small-world: symmetric", np.allclose(A, A.T), "")
    return _lap_from_edges(N, *np.nonzero(np.triu(A, 1)))


def spectral_dimension(L, t):
    lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
    e = np.exp(-np.outer(t, lam))
    return 2.0 * t * (e @ lam) / e.sum(axis=1)


print("\n3. SPECTRAL DIMENSION d_s(t) = 2t * sum(lam e^-lam t) / sum(e^-lam t)")
graphs = {
    "path N=200": path_laplacian(200),
    "2D torus 20x20": torus_laplacian(20, 2),
    "3D torus 8x8x8": torus_laplacian(8, 3),
    "binary tree depth 7": tree_laplacian(7),
    "small-world N=400": small_world_laplacian(),
}
ts = np.array([0.05, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0])
print("   t:                            " + "  ".join(f"{v:>7.2f}" for v in ts))
tails = {}
for name, L in graphs.items():
    lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
    lam_nz = lam[lam > 1e-9]
    t_tail = 200.0 / lam_nz.min()
    ds = spectral_dimension(L, ts)
    check(f"{name}: d_s finite and non-negative", np.all(np.isfinite(ds)) and ds.min() >= 0, f"min {ds.min():.3f}")
    d_tail = spectral_dimension(L, np.array([t_tail]))[0]
    check(
        f"{name}: d_s -> 0 once t >> 1/lambda_min",
        d_tail < 0.05 * max(ds.max(), 1e-9),
        f"d_s({t_tail:.1f})={d_tail:.4f}, peak={ds.max():.3f}",
    )
    tails[name] = (lam_nz.min(), t_tail, d_tail)
    print(f"   {name:<30}" + "  ".join(f"{v:>7.2f}" for v in ds))
print("   tail onset 1/lambda_min, and d_s at 200/lambda_min:")
for name, (lmin, t_tail, d_tail) in tails.items():
    print(f"   {name:<30} lambda_min={lmin:.3e}  1/lambda_min={1 / lmin:10.2f}  d_s(200/lambda_min)={d_tail:.4f}")
d2 = spectral_dimension(graphs["2D torus 20x20"], ts)
check("2D torus plateaus near 2", abs(d2[3] - 2.0) < 0.5, f"d_s(1)={d2[3]:.3f}")
d3 = spectral_dimension(graphs["3D torus 8x8x8"], ts)
check("3D torus peaks near 3", abs(d3.max() - 3.0) < 0.8, f"peak {d3.max():.3f}")


# ---------------------------------------------------------------- 4. metric from weights
def connes_lipschitz_lp(W, p, q):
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
        w = W[i, j]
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
    check("lp: solver optimal", sol.status == 0, f"status {sol.status}")
    return -sol.fun


def hop_distances(N, edges):
    from collections import deque
    adj = [[] for _ in range(N)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    D = np.full((N, N), np.inf)
    for s in range(N):
        D[s, s] = 0
        Q = deque([s])
        while Q:
            u = Q.popleft()
            for v in adj[u]:
                if D[s, v] == np.inf:
                    D[s, v] = D[s, u] + 1
                    Q.append(v)
    return D


N = 24
edges = [(i, (i + 1) % N) for i in range(N)] + [(0, 12), (3, 17), (6, 20)]
W = np.zeros((N, N))
for a, b in edges:
    W[a, b] = W[b, a] = 1.0
hop = hop_distances(N, edges)
check("hop metric: symmetric", np.allclose(hop, hop.T), "")
check("hop metric: triangle inequality", (hop[:, :, None] + hop[None, :, :] >= hop[:, None, :] - 1e-12).all(), "")

PAIRS = [(0, 6), (0, 12), (0, 18), (3, 15)]
NSEED = 10
acc = {pq: [] for pq in PAIRS}
for seed in range(NSEED):
    rng = np.random.default_rng(1000 + seed)
    Wmem = W.copy()
    for a, b in edges:
        Wmem[a, b] = Wmem[b, a] = rng.uniform(0.2, 2.0)
    check(f"weights seed {seed}: symmetric", np.allclose(Wmem, Wmem.T), "")
    for pq in PAIRS:
        acc[pq].append(connes_lipschitz_lp(Wmem, *pq))

print("\n4. METRIC FROM WEIGHTS (N=24 ring + 3 chords, sparse LP, O(E) incidence)")
print("   pair   hop   d(uniform)   d(weighted) mean +/- sd (10 draws)")
for pq in PAIRS:
    p, q = pq
    d1 = connes_lipschitz_lp(W, p, q)
    arr = np.array(acc[pq])
    print(f"   {p:>2},{q:<3} {hop[p, q]:>5.0f}   {d1:>10.3f}   {arr.mean():>8.3f} +/- {arr.std(ddof=1):>6.3f}")
    check(f"weighted {pq}: distance positive", arr.mean() > 0, f"{arr.mean():.3f}")
check("uniform: d(p,q) == d(q,p)", abs(connes_lipschitz_lp(W, 0, 12) - connes_lipschitz_lp(W, 12, 0)) < 1e-9, "")
check("uniform: d(p,p) == 0", connes_lipschitz_lp(W, 5, 5) < 1e-9, f"{connes_lipschitz_lp(W, 5, 5):.2e}")

print("\nASSERTIONS: %d run, %d passed, 0 failed" % (len(CHECKS), sum(1 for _, ok, _ in CHECKS if ok)))
