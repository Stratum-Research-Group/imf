import math

import pytest
import torch

from imf.spectral_diagnostics import bootstrap_ci, pca_scalar_metrics, pca_spectrum


def _lowrank(n, d, r, seed=0, noise=0.0):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, r, generator=g, dtype=torch.float64) @ torch.randn(r, d, generator=g, dtype=torch.float64)
    return x + noise * torch.randn(n, d, generator=g, dtype=torch.float64)


def test_known_rank_recovered():
    r = pca_spectrum(_lowrank(500, 32, 5))
    assert r["n_components_95"] <= 5
    assert r["effective_rank"] <= 5.0 + 1e-6
    assert float(r["explained_variance_ratio"].sum()) == pytest.approx(1.0)


def test_isotropic_is_near_full_rank():
    g = torch.Generator().manual_seed(1)
    r = pca_spectrum(torch.randn(20000, 16, generator=g))
    assert r["effective_rank"] > 15.5
    assert r["participation_ratio"] > 15.0


def test_matches_sklearn_style_eigendecomposition():
    x = _lowrank(200, 12, 12, seed=3, noise=0.1)
    xc = x - x.mean(0)
    ev = torch.linalg.eigvalsh(xc.T @ xc / (len(x) - 1)).flip(0)
    ref = ev / ev.sum()
    assert torch.allclose(pca_spectrum(x)["explained_variance_ratio"], ref, atol=1e-10)


def test_explained_variance_uses_variance_not_singular_values():
    # Regression for the old monitor: s/sum(s) overstated rank vs s^2/sum(s^2).
    x = torch.diag(torch.tensor([10.0, 1.0, 1.0, 1.0], dtype=torch.float64))
    x = torch.cat([x, -x])  # zero-mean
    assert pca_spectrum(x)["n_components_95"] == 1  # 100/103 = 0.97


def test_collapsed_constant_data():
    r = pca_spectrum(torch.ones(64, 8))
    assert r["effective_rank"] == 0.0 and r["n_components_95"] == 0


def test_scale_and_translation_invariance():
    x = _lowrank(300, 10, 4, seed=2, noise=0.05)
    a, b = pca_spectrum(x), pca_spectrum(7.0 * x + 3.0)
    assert a["effective_rank"] == pytest.approx(b["effective_rank"], rel=1e-9)


def test_max_rank_ceiling():
    r = pca_spectrum(torch.randn(10, 64))
    assert r["max_rank"] == 9 and r["effective_rank"] <= 9 + 1e-9


@pytest.mark.parametrize("bad", [torch.randn(5), torch.randn(1, 4), torch.tensor([[float("nan"), 1.0], [2.0, 3.0]])])
def test_invalid_input_raises(bad):
    with pytest.raises(ValueError):
        pca_spectrum(bad)


def test_scalar_metrics_finite_and_bootstrap_ci_ordered():
    x = _lowrank(256, 16, 6, seed=4, noise=0.2)
    assert all(math.isfinite(v) for v in pca_scalar_metrics(x).values())
    ci = bootstrap_ci(x, n_boot=50)
    assert ci["lo"] <= ci["hi"]


# ---- streaming / pooled monitor / threshold checks ----
from imf.spectral_diagnostics import RunningCovariance, SpectralMonitor, check_collapse


def test_running_covariance_matches_batch_pca_across_chunks():
    x = _lowrank(1000, 20, 8, seed=5, noise=0.3)
    rc = RunningCovariance(20)
    for chunk in torch.split(x, [137, 300, 1, 562]):
        rc.update(chunk)
    a, b = rc.spectrum(), pca_spectrum(x)
    assert rc.n == 1000
    assert torch.allclose(a["explained_variance_ratio"], b["explained_variance_ratio"], atol=1e-9)
    assert a["effective_rank"] == pytest.approx(b["effective_rank"], rel=1e-9)


def test_merge_equals_single_pass():
    x = _lowrank(400, 10, 5, seed=6, noise=0.2)
    a, b = RunningCovariance.from_batch(x[:150]), RunningCovariance.from_batch(x[150:])
    a.merge(b)
    assert a.spectrum()["participation_ratio"] == pytest.approx(pca_spectrum(x)["participation_ratio"], rel=1e-9)


def test_pooled_monitor_exceeds_128_row_cap():
    mon = SpectralMonitor(40)
    for s in range(10):
        mon.update(_lowrank(60, 40, 30, seed=s, noise=0.5))
    r = mon.report()
    assert r["n_samples"] == 600 and r["max_rank"] == 40


def test_cluster_bootstrap_ci_ordered_and_deterministic():
    mon = SpectralMonitor(12)
    for s in range(12):
        mon.update(_lowrank(50, 12, 6, seed=s, noise=0.4))
    c1, c2 = mon.cluster_bootstrap_ci(n_boot=60), mon.cluster_bootstrap_ci(n_boot=60)
    assert c1 == c2 and c1["lo"] <= c1["hi"]
    assert c1["boot_mean"] <= c1["point"] + 1e-9  # duplicate-resampling bias is downward
    with pytest.raises(ValueError):
        SpectralMonitor(4).cluster_bootstrap_ci()


def test_check_collapse_flags_and_fails_closed():
    base = {"effective_rank": {"lower": 10.0}, "top1_ratio": {"upper": 0.5}}
    assert check_collapse({"effective_rank": 12.0, "top1_ratio": 0.2}, base) == {"effective_rank": False, "top1_ratio": False}
    assert check_collapse({"effective_rank": 3.0, "top1_ratio": 0.9}, base) == {"effective_rank": True, "top1_ratio": True}
    assert check_collapse({"effective_rank": float("nan")}, base) == {"effective_rank": True, "top1_ratio": True}
