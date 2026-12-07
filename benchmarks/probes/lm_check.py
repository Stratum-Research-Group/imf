"""
Small char-level LM check of the REAL IMF layers (scripts/training/train_imf_corpus.py models) in three modes:
  const        : MultiHeadSAVGLayer constant gamma 0.999/0.990 (original)
  per_token    : per_token_gamma=True
  per_token+erase
plus the script's causal-transformer baseline for reference. Data: data/real_text_sample.txt (50 KB; the training
script's own tinyshakespeare.txt path does not exist in this checkout). Reports validation loss at the training
length (128) and at 4x length (512, no retraining), mean +- sd over seeds.

Usage: python -m benchmarks.probes.lm_check [--steps 1500] [--seeds 3]
"""
import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "training"))
import train_imf_corpus as tic  # noqa: E402

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
D_MODEL, HEADS, LAYERS = 128, 4, 3


def make_model(kind, vocab):
    if kind == "transformer":
        return tic.BaselineTransformerLM(vocab_size=vocab, d_model=D_MODEL, num_heads=HEADS, n_layers=LAYERS)
    flags = {"const": {}, "per_token": {"per_token_gamma": True},
             "per_token+erase": {"per_token_gamma": True, "erase": True}}[kind]
    return tic.IMFMultiHeadLM(vocab_size=vocab, d_model=D_MODEL, num_heads=HEADS, n_layers=LAYERS,
                              preset="decayotton_orthoplex", **flags)


def val_loss(model, data, seq_len, batches=40, bs=8):
    model.eval()
    g = torch.Generator().manual_seed(1234)
    losses = []
    with torch.no_grad():
        for _ in range(batches):
            idx = torch.randint(0, len(data) - seq_len - 1, (bs,), generator=g)
            x = torch.stack([data[i:i + seq_len] for i in idx]).to(DEV)
            y = torch.stack([data[i + 1:i + seq_len + 1] for i in idx]).to(DEV)
            logits = model(x)
            losses.append(F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1)).item())
    return sum(losses) / len(losses)


def run(kind, seed, steps, text_ids, vocab):
    torch.manual_seed(seed)
    n = int(0.9 * len(text_ids))
    train, val = text_ids[:n], text_ids[n:]
    model = make_model(kind, vocab).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)
    model.train()
    t0 = time.perf_counter()
    for _ in range(steps):
        x, y = tic.get_batch(train, 16, 128, DEV)
        loss = F.cross_entropy(model(x).reshape(-1, vocab), y.reshape(-1))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    sec = time.perf_counter() - t0
    out = {"train_loss_last": loss.item(), "val128": val_loss(model, val, 128), "sec": sec,
           "params": sum(p.numel() for p in model.parameters())}
    if kind != "transformer":
        out["val512"] = val_loss(model, val, 512, batches=20, bs=4)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=1500)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--kinds", default="transformer,const,per_token,per_token+erase")
    ap.add_argument("--data", default="data/real_text_sample.txt")
    ap.add_argument("--out", default="benchmark_results/lm_check.json")
    a = ap.parse_args()
    data_path = Path(a.data)
    if not data_path.is_absolute():
        data_path = ROOT / data_path
    text = data_path.read_text(encoding="utf-8")
    tok = tic.CharTokenizer(text)
    ids = torch.tensor(tok.encode(text), dtype=torch.long)
    res = {"config": vars(a), "chars": len(ids), "vocab": tok.vocab_size, "results": {}}
    for kind in a.kinds.split(","):
        runs = [run(kind, s, a.steps, ids, tok.vocab_size) for s in range(a.seeds)]
        agg = {k: {"mean": statistics.fmean(r[k] for r in runs),
                   "sd": statistics.stdev(r[k] for r in runs) if len(runs) > 1 else 0.0} for k in runs[0]}
        res["results"][kind] = {"agg": agg, "per_seed": runs}
        print(f"{kind:16s} params={runs[0]['params']:8d} " + " ".join(
            f"{k}={v['mean']:.4f}±{v['sd']:.4f}" for k, v in agg.items() if k in ("val128", "val512", "train_loss_last"))
              + f" ppl128={math.exp(agg['val128']['mean']):.2f} ({agg['sec']['mean']:.0f}s)", flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
