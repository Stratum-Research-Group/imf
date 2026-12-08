#!/usr/bin/env python3
"""
Item 2 Benchmark: Hybrid `SAVG + InputDependentCayleyLieChannel` Unified Block
Evaluates 3 seeds across BOTH Hard Overwrite-MQAR (12 writes / 6 keys) AND Non-Abelian S5
running-state tracking (`len16` + zero-shot `len32` extrapolation), comparing:
  1. Pure `MultiHeadSAVGLayer` (`cayley_heads=0`)
  2. Pure `InputDependentCayleyLieChannel` (SAVG zeroed)
  3. Hybrid `IMFMultiHeadDecoderBlock` (`MultiHeadSAVGLayer` + `cayley_heads=4, cayley_d_head=8`)
Saves results to `benchmark_results/hybrid_savg_cayley_multitask.json`.
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "training"))

from benchmarks.probes.tasks import MQAR_PAIR_VOCAB, VALS, overwrite_mqar_pair_batch, track_batch
from imf.cayley_lie_channel import InputDependentCayleyLieChannel
from train_imf_corpus import IMFMultiHeadDecoderBlock


def _ms(vals: list[float]) -> dict:
    return {"mean": round(statistics.mean(vals), 4), "std": round(statistics.pstdev(vals), 4)}


class BlockProbe(nn.Module):
    def __init__(self, mode: str, vocab: int, n_classes: int, d_model: int = 64):
        super().__init__()
        self.emb = nn.Embedding(vocab, d_model)
        self.mode = mode
        if mode == "savg_only":
            self.blk = IMFMultiHeadDecoderBlock(
                d_model=d_model, num_heads=4, per_token_gamma=True, erase=True,
                swiglu=True, rmsnorm=True, qk_norm=True, cayley_heads=0,
            )
        elif mode == "cayley_only":
            self.norm = nn.RMSNorm(d_model)
            self.cayley = InputDependentCayleyLieChannel(d_model=d_model, num_heads=8, d_head=8)
            self.cayley.mix_gate.data.fill_(1.5)
        elif mode == "hybrid_savg_cayley":
            self.blk = IMFMultiHeadDecoderBlock(
                d_model=d_model, num_heads=4, per_token_gamma=True, erase=True,
                swiglu=True, rmsnorm=True, qk_norm=True, cayley_heads=8, cayley_d_head=8,
            )
            self.blk.cayley.mix_gate.data.fill_(1.0)
        else:
            raise ValueError(mode)
        self.head = nn.Sequential(nn.RMSNorm(d_model), nn.Linear(d_model, d_model), nn.GELU(), nn.Linear(d_model, n_classes))
        self.n_params = sum(p.numel() for p in self.parameters())

    def forward(self, x: torch.Tensor, all_positions: bool = False) -> torch.Tensor:
        h = self.emb(x)
        if self.mode == "cayley_only":
            h = h + self.cayley(self.norm(h))
        else:
            h = self.blk(h)
        return self.head(h if all_positions else h[:, -1])


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    seeds = (0, 1, 2)
    results = {}

    for mode in ("savg_only", "cayley_only", "hybrid_savg_cayley"):
        mqar_accs, s5_16_accs, s5_32_accs = [], [], []
        for s in seeds:
            # 1. Hard Overwrite-MQAR (12 writes / 6 keys)
            torch.manual_seed(500 + s)
            g = torch.Generator().manual_seed(600 + s)
            net_m = BlockProbe(mode, vocab=MQAR_PAIR_VOCAB, n_classes=VALS, d_model=64).to(device)
            opt = torch.optim.AdamW(net_m.parameters(), lr=2e-3)
            for _ in range(1200):
                x, y, _ = overwrite_mqar_pair_batch(64, n_writes=12, n_distinct_keys=6, gen=g)
                loss = F.cross_entropy(net_m(x.to(device)), y.to(device))
                opt.zero_grad(); loss.backward(); opt.step()
            net_m.eval()
            eg = torch.Generator().manual_seed(700 + s)
            with torch.no_grad():
                hits, tot = 0, 0
                for _ in range(12):
                    x, y, _ = overwrite_mqar_pair_batch(64, n_writes=12, n_distinct_keys=6, gen=eg)
                    hits += int((net_m(x.to(device)).argmax(-1).cpu() == y).sum().item())
                    tot += y.numel()
                mqar_accs.append(hits / tot)

            # 2. Non-Abelian S5 Running-State Tracking
            torch.manual_seed(800 + s)
            g2 = torch.Generator().manual_seed(900 + s)
            net_s = BlockProbe(mode, vocab=4, n_classes=120, d_model=64).to(device)
            opt2 = torch.optim.AdamW(net_s.parameters(), lr=2e-3)
            for _ in range(1200):
                xt, yt = track_batch("s5", 64, 16, gen=g2)
                lg = net_s(xt.to(device), all_positions=True)
                loss2 = F.cross_entropy(lg.reshape(-1, 120), yt.to(device).reshape(-1))
                opt2.zero_grad(); loss2.backward(); torch.nn.utils.clip_grad_norm_(net_s.parameters(), 1.0); opt2.step()
            net_s.eval()
            eg2 = torch.Generator().manual_seed(990 + s)
            with torch.no_grad():
                x16, y16 = track_batch("s5", 512, 16, gen=eg2)
                p16 = net_s(x16.to(device), all_positions=True)[:, -1].argmax(-1).cpu()
                s5_16_accs.append(float((p16 == y16[:, -1]).float().mean().item()))
                x32, y32 = track_batch("s5", 512, 32, gen=eg2)
                p32 = net_s(x32.to(device), all_positions=True)[:, -1].argmax(-1).cpu()
                s5_32_accs.append(float((p32 == y32[:, -1]).float().mean().item()))

        results[mode] = {
            "hard_overwrite_mqar_acc": _ms(mqar_accs),
            "s5_len16_acc": _ms(s5_16_accs),
            "s5_len32_extrap_acc": _ms(s5_32_accs),
        }
        print(f"[Item 2 Hybrid] {mode:20s}: Hard-MQAR={results[mode]['hard_overwrite_mqar_acc']['mean']:.4f} | "
              f"S5(16)={results[mode]['s5_len16_acc']['mean']:.4f} | S5(32)={results[mode]['s5_len32_extrap_acc']['mean']:.4f}", flush=True)

    out_p = ROOT / "benchmark_results" / "hybrid_savg_cayley_multitask.json"
    out_p.write_text(json.dumps(results, indent=2))
    print(f"[+] Saved {out_p}")


if __name__ == "__main__":
    main()
