"""
Spectral (PCA) diagnostics for representation monitoring and benchmarking.

All metrics are computed from the eigenvalues of the sample covariance,
lambda_i = s_i^2 / (n - 1), where s_i are the singular values of the
mean-centred data matrix (float64). Using s^2 (variance), not s, is what makes
"explained variance" correct.

Metrics (p_i = lambda_i / sum(lambda)):
  - explained_variance_ratio : p_i
  - n_components_95          : smallest k with cumulative variance >= 0.95
  - participation_ratio      : (sum lambda)^2 / sum lambda^2   (linear-dim estimate)
  - effective_rank           : exp(-sum p_i ln p_i)  (Roy & Vetterli, 2007)
  - top1_ratio               : p_1 (dominant-direction collapse indicator)
  - max_rank                 : min(n - 1, d)  (sample-size ceiling on any estimate)

Caveat: with n samples in d dims the covariance has rank <= n - 1, so every
dimension estimate is capped by `max_rank`. Compare runs only at equal n.
"""

from typing import Dict, Optional

import torch

_EPS = 1e-12


def pca_spectrum(x: torch.Tensor) -> Dict[str, object]:
    """PCA spectrum metrics for a (n, d) matrix. Raises ValueError on bad input."""
    if x.ndim != 2:
        raise ValueError(f"expected 2-D (n, d) tensor, got shape {tuple(x.shape)}")
    n, d = x.shape
    if n < 2:
        raise ValueError("need at least 2 samples")
    x = x.detach().to("cpu", torch.float64)
    if not torch.isfinite(x).all():
        raise ValueError("non-finite values in input")

    s = torch.linalg.svdvals(x - x.mean(dim=0, keepdim=True))
    return _metrics_from_eigs(s.pow(2) / (n - 1), n, d)


def _metrics_from_eigs(lam: torch.Tensor, n: int, d: int) -> Dict[str, object]:
    """Metrics from descending covariance eigenvalues `lam` (float64, >= 0)."""
    lam = lam.clamp_min(0.0)
    total = lam.sum()
    max_rank = min(n - 1, d)
    if total <= _EPS:  # fully collapsed / constant data
        zeros = torch.zeros_like(lam)
        return {
            "n_samples": n, "dim": d, "max_rank": max_rank,
            "total_variance": 0.0, "explained_variance_ratio": zeros,
            "n_components_95": 0, "participation_ratio": 0.0,
            "effective_rank": 0.0, "top1_ratio": 0.0,
        }

    p = lam / total
    cum = torch.cumsum(p, dim=0)
    k95 = int((cum < 0.95 - 1e-12).sum().item()) + 1  # first k with cum >= 0.95
    nz = p[p > _EPS]
    return {
        "n_samples": n,
        "dim": d,
        "max_rank": max_rank,
        "total_variance": float(total),
        "explained_variance_ratio": p,
        "n_components_95": min(k95, len(p)),
        "participation_ratio": float(total.pow(2) / lam.pow(2).sum()),
        "effective_rank": float(torch.exp(-(nz * nz.log()).sum())),
        "top1_ratio": float(p[0]),
    }


def pca_scalar_metrics(x: torch.Tensor, prefix: str = "pca_") -> Dict[str, float]:
    """Scalar-only subset of `pca_spectrum`, safe to log (e.g. to a metrics dict)."""
    r = pca_spectrum(x)
    return {
        f"{prefix}n_components_95": float(r["n_components_95"]),
        f"{prefix}participation_ratio": r["participation_ratio"],
        f"{prefix}effective_rank": r["effective_rank"],
        f"{prefix}top1_ratio": r["top1_ratio"],
        f"{prefix}max_rank": float(r["max_rank"]),
        f"{prefix}n_samples": float(r["n_samples"]),
    }


def _basic_ci(point: float, boot: torch.Tensor, alpha: float, n_boot: int) -> Dict[str, float]:
    """Percentile bootstrap interval of the *resampled* statistic.

    Resampling duplicates rows/groups, which biases spectral-rank estimates
    downward (boot_mean < point is expected, and can exceed the sampling spread),
    so [lo, hi] need NOT bracket `point`. It measures sampling variability and is
    valid for comparing two conditions measured at the same n/group count (the
    bias cancels); do not read it as an absolute confidence bound on `point`.
    """
    lo, hi = torch.quantile(boot, torch.tensor([alpha / 2, 1 - alpha / 2], dtype=torch.float64))
    return {"point": point, "lo": float(lo), "hi": float(hi),
            "boot_mean": float(boot.mean()), "n_boot": n_boot}


def bootstrap_ci(
    x: torch.Tensor,
    metric: str = "effective_rank",
    n_boot: int = 200,
    alpha: float = 0.05,
    seed: int = 0,
) -> Dict[str, float]:
    """Row-bootstrap percentile CI for a scalar PCA metric (for benchmark reporting).

    See `_basic_ci` for interpretation limits; compare conditions at equal n.
    """
    g = torch.Generator().manual_seed(seed)
    n = x.shape[0]
    vals = []
    for _ in range(n_boot):
        idx = torch.randint(0, n, (n,), generator=g)
        vals.append(float(pca_spectrum(x[idx])[metric]))
    t = torch.tensor(vals, dtype=torch.float64)
    return _basic_ci(float(pca_spectrum(x)[metric]), t, alpha, n_boot)


class RunningCovariance:
    """Streaming mean/covariance (Chan et al. parallel merge), float64, O(d^2) memory.

    Lets a monitor pool *all* latents seen (no 128-row cap) and makes group
    statistics mergeable, which `cluster_bootstrap_ci` exploits.
    """

    def __init__(self, dim: int):
        self.dim = dim
        self.n = 0
        self.mean = torch.zeros(dim, dtype=torch.float64)
        self.m2 = torch.zeros(dim, dim, dtype=torch.float64)

    @classmethod
    def from_batch(cls, x: torch.Tensor) -> "RunningCovariance":
        rc = cls(x.shape[-1])
        rc.update(x)
        return rc

    def update(self, x: torch.Tensor) -> None:
        x = x.detach().reshape(-1, self.dim).to("cpu", torch.float64)
        if x.shape[0] == 0:
            return
        if not torch.isfinite(x).all():
            raise ValueError("non-finite values in input")
        nb = x.shape[0]
        mb = x.mean(dim=0)
        xc = x - mb
        self._merge_stats(nb, mb, xc.T @ xc)

    def merge(self, other: "RunningCovariance") -> None:
        if other.n:
            self._merge_stats(other.n, other.mean, other.m2)

    def _merge_stats(self, nb: int, mb: torch.Tensor, m2b: torch.Tensor) -> None:
        na = self.n
        n = na + nb
        delta = mb - self.mean
        self.m2 = self.m2 + m2b + torch.outer(delta, delta) * (na * nb / n)
        self.mean = self.mean + delta * (nb / n)
        self.n = n

    def spectrum(self) -> Dict[str, object]:
        if self.n < 2:
            raise ValueError("need at least 2 samples")
        cov = (self.m2 + self.m2.T) / 2 / (self.n - 1)
        lam = torch.linalg.eigvalsh(cov).flip(0)
        return _metrics_from_eigs(lam, self.n, self.dim)


class SpectralMonitor:
    """Accumulates per-group (e.g. per-sequence) statistics for pooled PCA metrics.

    Attach to `IMFJointReconPredictorLM.spectral_monitor`; each forward adds one
    group. `report()` gives pooled metrics; `cluster_bootstrap_ci()` resamples
    groups (not rows), respecting within-sequence token correlation.
    """

    def __init__(self, dim: int):
        self.dim = dim
        self.groups = []

    def update(self, x: torch.Tensor) -> None:
        self.groups.append(RunningCovariance.from_batch(x))

    def pooled(self) -> RunningCovariance:
        total = RunningCovariance(self.dim)
        for g in self.groups:
            total.merge(g)
        return total

    def report(self) -> Dict[str, object]:
        return self.pooled().spectrum()

    def cluster_bootstrap_ci(
        self, metric: str = "effective_rank", n_boot: int = 500,
        alpha: float = 0.05, seed: int = 0,
    ) -> Dict[str, float]:
        if len(self.groups) < 2:
            raise ValueError("need at least 2 groups for a cluster bootstrap")
        g = torch.Generator().manual_seed(seed)
        k = len(self.groups)
        vals = []
        for _ in range(n_boot):
            tot = RunningCovariance(self.dim)
            for i in torch.randint(0, k, (k,), generator=g).tolist():
                tot.merge(self.groups[i])
            vals.append(float(tot.spectrum()[metric]))
        t = torch.tensor(vals, dtype=torch.float64)
        out = _basic_ci(float(self.report()[metric]), t, alpha, n_boot)
        out["n_groups"] = k
        return out


def check_collapse(metrics: Dict[str, float], baseline: Dict[str, Dict[str, float]]) -> Dict[str, bool]:
    """Compare metrics to a calibrated baseline.

    `baseline[name] = {"lower": float}` for metrics where *low* means collapse
    (effective_rank, participation_ratio) and `{"upper": float}` where *high*
    means collapse (top1_ratio). Returns {name: True if violated}. Unknown or
    missing metrics are reported as violated (fail closed).
    """
    out = {}
    for name, bounds in baseline.items():
        v = metrics.get(name)
        if v is None or v != v:
            out[name] = True
            continue
        bad = ("lower" in bounds and v < bounds["lower"]) or ("upper" in bounds and v > bounds["upper"])
        out[name] = bool(bad)
    return out
