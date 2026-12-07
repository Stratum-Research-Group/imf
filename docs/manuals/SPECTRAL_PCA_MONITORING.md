# Spectral (PCA) Monitoring, Testing and Benchmarking

Detects **representation collapse** in the latent states of `IMFJointReconPredictorLM`
by looking at the PCA spectrum of the latents.

Code: `imf/spectral_diagnostics.py` · Tests: `tests/test_spectral_diagnostics.py` ·
Calibration: `scripts/calibrate_spectral_baseline.py` → `benchmark_results/spectral_baseline.json` ·
Benchmark: `benchmarks/legacy_benchmarks/benchmark_joint_recon_ablation.py`

---

## 1. How it works

Latents are an `(n, d)` matrix (n tokens, d = `d_model`). After mean-centering, the
covariance eigenvalues are `λ_i = s_i² / (n-1)` (float64). With `p_i = λ_i / Σλ`:

| Metric | Definition | Meaning |
|---|---|---|
| `n_components_95` | smallest k with Σ_{i≤k} p_i ≥ 0.95 | dims needed for 95% of variance |
| `participation_ratio` | (Σλ)² / Σλ² | linear-dimension estimate; dominated by big components |
| `effective_rank` | exp(−Σ p ln p) (Roy & Vetterli 2007) | entropy-based dimension; also counts the small components |
| `top1_ratio` | p₁ | variance share of the strongest direction |
| `max_rank` | min(n−1, d) | hard ceiling for any dimension estimate |
| `total_variance` | Σλ | overall spread (scale) |

All are invariant to scale and translation of the data.

> **Naming caveat:** the model's metrics dict key `effective_rank` is the legacy name and now holds
> `n_components_95`. The entropy version is `pca_effective_rank`. Do not confuse them.

---

## 2. How to use

### 2.1 One-off analysis of a matrix
```python
from imf.spectral_diagnostics import pca_spectrum, bootstrap_ci
r = pca_spectrum(latents)            # (n, d) tensor
r["effective_rank"], r["n_components_95"], r["explained_variance_ratio"]
```

### 2.2 During training (per-batch, always on)
`model(x, targets=y)` already returns, in `metrics`: `effective_rank` (legacy = n95),
`pca_n_components_95`, `pca_participation_ratio`, `pca_effective_rank`, `pca_top1_ratio`,
`pca_max_rank`, `pca_n_samples`. Computed on up to 128 rows of the batch (needs ≥ 16 rows).
If latents are non-finite, `pca_nonfinite = 1.0` is reported instead.
These per-batch values are noisy; use them for trends, not for thresholds.

### 2.3 Pooled over many batches (recommended for evaluation)
```python
from imf.spectral_diagnostics import SpectralMonitor
mon = SpectralMonitor(model.d_model)
model.spectral_monitor = mon          # off by default (None)
with torch.no_grad():
    for batch in val_loader:          # one forward = one group
        model(x, targets=y)
model.spectral_monitor = None
print(mon.report())                                   # pooled, no 128-row cap
print(mon.cluster_bootstrap_ci("effective_rank"))     # CI, resampling whole groups
```
Memory is O(d²) float64 per group; fine at current sizes, watch it at very large `d_model`.

### 2.4 Threshold check (collapse alarm)
```python
import json
from imf.spectral_diagnostics import check_collapse
th = json.load(open("benchmark_results/spectral_baseline.json"))["thresholds"]
m = {k: float(v) for k, v in mon.report().items() if k in th}
bad = check_collapse(m, th)           # {metric: True if violated}; missing/NaN => violated
assert not any(bad.values()), bad
```
Keys in `m` must be the unprefixed names (`effective_rank`, `participation_ratio`, `top1_ratio`).
`check_collapse` is **not** called automatically anywhere yet; wire it into your training loop or CI.

### 2.5 Re-calibrating thresholds
```bash
.venv/bin/python scripts/calibrate_spectral_baseline.py --seeds 5 --steps 80 --k 3
```
Trains the configured model for several seeds, pools validation latents, writes mean/sd per
metric and thresholds `mean ∓ k·sd`. **Edit `CONFIG` in the script to your real model/data first**;
the shipped baseline is a tiny synthetic-token regression guard (status `provisional`).
Re-run after any change to architecture, data, tokenizer or training recipe.

### 2.6 Benchmark
`benchmark_joint_recon_ablation.py` pools validation latents per model and prints pooled n95,
participation ratio, top-1 share, and the entropy effective rank with a 95% cluster-bootstrap
interval, followed by whether the baseline/joint intervals overlap.
Requires `checkpoints/bpe_tokenizer_reasoning.pt`.

### 2.7 Tests
```bash
.venv/bin/python -m pytest tests/test_spectral_diagnostics.py tests/test_joint_recon_predictor.py -q
```

---

## 3. How to read the numbers

Example (shipped baseline, d=64, 1536 pooled tokens, 5 seeds): effective rank 34.0 ± 0.8,
participation ratio 24.9 ± 0.8, top-1 0.082 ± 0.003, n95 ≈ 41.

- **Healthy** is not an absolute number; it is "in line with a baseline for the same config".
  Ranks are bounded by `min(d, n−1)`; a value of 34 of 64 is not "bad" by itself.
- **effective_rank vs participation_ratio:** PR < entropy rank means variance is concentrated in
  a few big components with a long tail of small ones. Both falling together = broad collapse.
- **top1_ratio:** rising toward 1 means one direction dominates (the classic dimensional-collapse
  signature). For d=64, perfectly isotropic is 1/64 ≈ 0.016.
- **n_components_95:** easy to explain to others, but coarse (integer, threshold-sensitive).
- **total_variance** falling to ~0 with `effective_rank` 0 = fully constant latents (complete collapse).

## 4. How to interpret (and what NOT to conclude)

| Observation | Likely reading | Next check |
|---|---|---|
| `effective_rank` & `participation_ratio` below threshold, `top1_ratio` above | dimensional collapse | check `alpha_recon`, LR, loss curves, `latent_variance` |
| only `top1_ratio` high | one dominant direction (e.g. position/frequency drift) | inspect which tokens/positions load on PC1 |
| rank *higher* than baseline | not automatically good: noise-like latents also have high rank | confirm with perplexity/accuracy |
| `pca_nonfinite = 1` | NaN/inf in latents | training instability, stop and debug |
| two models' CIs overlap | rank difference **not statistically supported** | more seeds / more validation data |

Limits to keep in mind:
1. **Sample ceiling:** estimates cannot exceed `max_rank = min(n−1, d)`. Compare runs only at equal n and equal group count. Per-batch metrics (≤128 rows) saturate sooner than pooled ones.
2. **PCA is linear.** It can miss nonlinear collapse (e.g. latents on a low-dim curved manifold look high-rank). Rank is evidence, not proof, of representation quality.
3. **Bootstrap intervals** (`cluster_bootstrap_ci`, `bootstrap_ci`) come from resampling, which duplicates data and biases rank estimates *downward*; the interval can sit entirely below `point`. Use it to compare conditions measured identically, **not** as an absolute confidence bound on `point`.
4. **Thresholds** are `mean ∓ k·sd` from a few seeds on synthetic data (provisional). Tight thresholds can false-alarm; k=3 with 5 seeds is a regression guard, not a statistical guarantee. Out-of-sample check on seeds 99/100 passed (2 seeds only).
5. **Legacy numbers changed:** the old monitor normalized singular values `s` instead of variance `s²`, overstating rank. Earlier recorded `effective_rank` values are not comparable with current ones.
6. Spectral health does not replace task metrics; always read it next to validation perplexity/accuracy.

## 5. Quick reference

| I want to… | Use |
|---|---|
| analyze a tensor | `pca_spectrum` |
| watch training | `metrics["pca_*"]` (trend only) |
| evaluate a checkpoint | `SpectralMonitor` + `report()` |
| compare two models | `cluster_bootstrap_ci` on equal data |
| alarm on collapse | `check_collapse` + `spectral_baseline.json` |
| refresh thresholds | `calibrate_spectral_baseline.py` |
