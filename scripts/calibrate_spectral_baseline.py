"""
Calibrate representation-collapse thresholds from measured runs.

Trains a small IMFJointReconPredictorLM for several seeds on a deterministic
synthetic Markov token stream, pools validation latents with SpectralMonitor, and
writes mean / sd per metric plus thresholds (mean -/+ K*sd) to JSON.

Scope/limits (stated, not hidden):
  - Synthetic tokens + tiny model => a *regression* baseline for CI/monitoring of
    this config, NOT a claim about production-scale representations. Re-run with
    your real config/data (edit CONFIG) before using thresholds on a real run.
  - With few seeds the sd estimate is crude; K=3 is a conservative default.

Usage: python scripts/calibrate_spectral_baseline.py [--seeds 5] [--steps 80] [--k 3]
"""

import argparse
import json
import math
import statistics
import subprocess
import time
from pathlib import Path

import torch

from imf.joint_recon_predictor import IMFJointReconPredictorLM
from imf.spectral_diagnostics import SpectralMonitor

CONFIG = dict(vocab_size=128, d_model=64, num_layers=1, num_heads=2, polytope_dim=3,
              num_experts=2, top_k=1, max_seq_len=64, alpha_recon=0.5)
LOWER_BAD = ("effective_rank", "participation_ratio")  # low => collapse
UPPER_BAD = ("top1_ratio",)                            # high => collapse


def markov_tokens(n_seq: int, seq_len: int, vocab: int, seed: int) -> torch.Tensor:
    g = torch.Generator().manual_seed(seed)
    trans = torch.softmax(torch.randn(vocab, vocab, generator=g) * 3.0, dim=-1)
    out = torch.zeros(n_seq, seq_len, dtype=torch.long)
    out[:, 0] = torch.randint(0, vocab, (n_seq,), generator=g)
    for t in range(1, seq_len):
        out[:, t] = torch.multinomial(trans[out[:, t - 1]], 1, generator=g).squeeze(1)
    return out


def run_seed(seed: int, steps: int) -> dict:
    torch.manual_seed(seed)
    model = IMFJointReconPredictorLM(**CONFIG)
    train = markov_tokens(256, 33, CONFIG["vocab_size"], seed)
    val = markov_tokens(48, 33, CONFIG["vocab_size"], seed + 10_000)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    model.train()
    for _ in range(steps):
        b = train[torch.randint(0, len(train), (16,))]
        _, _, m = model(b[:, :-1], targets=b[:, 1:])
        opt.zero_grad()
        m["total_loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    model.eval()
    mon = SpectralMonitor(CONFIG["d_model"])
    model.spectral_monitor = mon
    with torch.no_grad():
        for i in range(len(val)):
            model(val[i:i + 1, :-1], targets=val[i:i + 1, 1:])
    r = mon.report()
    return {k: float(r[k]) for k in (*LOWER_BAD, *UPPER_BAD, "n_components_95", "n_samples")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--steps", type=int, default=80)
    ap.add_argument("--k", type=float, default=3.0)
    ap.add_argument("--out", default="benchmark_results/spectral_baseline.json")
    a = ap.parse_args()
    if a.seeds < 3:
        raise SystemExit("need >= 3 seeds for a meaningful sd")

    runs = [run_seed(s, a.steps) for s in range(a.seeds)]
    stats, thresholds = {}, {}
    for name in (*LOWER_BAD, *UPPER_BAD, "n_components_95"):
        vals = [r[name] for r in runs]
        mu, sd = statistics.fmean(vals), statistics.stdev(vals)
        stats[name] = {"mean": mu, "sd": sd, "min": min(vals), "max": max(vals)}
        if name in LOWER_BAD:
            thresholds[name] = {"lower": max(mu - a.k * sd, 0.0)}
        elif name in UPPER_BAD:
            thresholds[name] = {"upper": min(mu + a.k * sd, 1.0)}
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        head = "unknown"
    out = {
        "status": "provisional: synthetic-token regression baseline",
        "git_head": head, "torch": torch.__version__, "config": CONFIG,
        "seeds": a.seeds, "steps": a.steps, "k_sigma": a.k,
        "pooled_tokens_per_seed": runs[0]["n_samples"],
        "per_seed": runs, "stats": stats, "thresholds": thresholds,
        "created_unix": int(time.time()),
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=2))
    print(json.dumps({"stats": stats, "thresholds": thresholds}, indent=2))


if __name__ == "__main__":
    main()
