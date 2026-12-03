#!/usr/bin/env python3
"""
A/B Ablation: Uncoupled vs. Dissipative Clutch vs. Symplectic Cayley Clutch + Amplifier Codec
==============================================================================================
Tests whether coupling a low-D shell (d_low=16) and a higher-D shell (d_high=48) via
SymplecticCayleyClutch + ImpedanceMatchedAmplifierCodec improves 2-hop associative recall
and preserves coupled state norm compared to Uncoupled and DissipativeClutch baselines.
"""

import json
import random
import time
from pathlib import Path
from typing import Dict

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.symplectic_clutch import (
    DissipativeClutch,
    ImpedanceMatchedAmplifierCodec,
    SymplecticCayleyClutch,
)


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def make_two_hop_batch(
    batch_size: int,
    num_pairs: int = 8,
    vocab_size: int = 48,
    device: torch.device = torch.device("cpu"),
):
    """
    Generates 2-hop associative recall sequences:
      [k_1, v_1, ..., k_P, v_P, SEP, query_k1] -> target = chain_v2
    where v_i points to another k_j in the same sequence, so solving requires
    2-hop composition across the context.
    Token 0 is SEP. Keys/values are in [1, vocab_size - 1].
    """
    keys = torch.stack([torch.randperm(vocab_size - 1)[:num_pairs] + 1 for _ in range(batch_size)])
    # Permutation of keys so each key maps to another key in the set, and final values
    vals = torch.stack([keys[b][torch.randperm(num_pairs)] for b in range(batch_size)])
    # Build sequence [k0, v0, k1, v1, ..., SEP, query]
    seq_len = 2 * num_pairs + 2
    x = torch.zeros(batch_size, seq_len, dtype=torch.long)
    for i in range(num_pairs):
        x[:, 2 * i] = keys[:, i]
        x[:, 2 * i + 1] = vals[:, i]
    x[:, 2 * num_pairs] = 0  # SEP

    q_idx = torch.randint(0, num_pairs, (batch_size,))
    query_tok = keys[torch.arange(batch_size), q_idx]
    x[:, 2 * num_pairs + 1] = query_tok

    # 2-hop target: k_q -> v_q (= k_next) -> v_next
    hop1 = vals[torch.arange(batch_size), q_idx]
    target = torch.zeros(batch_size, dtype=torch.long)
    for b in range(batch_size):
        match = (keys[b] == hop1[b]).nonzero(as_tuple=True)[0][0]
        target[b] = vals[b, match]

    return x.to(device), target.to(device)


class DualShellClutchModel(nn.Module):
    def __init__(
        self,
        vocab_size: int = 48,
        d_low: int = 16,
        d_high: int = 48,
        mode: str = "symplectic",
    ):
        super().__init__()
        self.mode = mode
        self.d_low = d_low
        self.d_high = d_high
        self.emb = nn.Embedding(vocab_size, d_low)
        self.pos = nn.Embedding(64, d_low)

        # Low-D causal attention
        self.attn_low = nn.MultiheadAttention(d_low, num_heads=4, batch_first=True)
        self.norm_low = nn.LayerNorm(d_low)

        # Amplifier encoder/decoder lifting d_low -> d_high
        self.codec = ImpedanceMatchedAmplifierCodec(d_low=d_low, d_high=d_high, window_size=4)
        self.attn_high = nn.MultiheadAttention(d_high, num_heads=4, batch_first=True)
        self.norm_high = nn.LayerNorm(d_high)

        if mode == "symplectic":
            self.clutch = SymplecticCayleyClutch(d_high=d_high, d_low=d_low, dt=0.15)
        elif mode == "dissipative":
            self.clutch = DissipativeClutch(d_high=d_high, d_low=d_low, dt=0.15)
        elif mode == "uncoupled":
            self.clutch = None
        else:
            raise ValueError(f"Unknown mode: {mode}")

        self.head = nn.Linear(d_low + d_high, vocab_size)

    def forward(self, x: torch.Tensor):
        B, T = x.shape
        pos_ids = torch.arange(T, device=x.device).unsqueeze(0).expand(B, T)
        h_low = self.emb(x) + self.pos(pos_ids)

        causal_mask = torch.triu(torch.ones(T, T, device=x.device, dtype=torch.bool), diagonal=1)
        a_low, _ = self.attn_low(h_low, h_low, h_low, attn_mask=causal_mask, is_causal=True)
        h_low = self.norm_low(h_low + a_low)

        # Lift rolling window of low-D states to high-D via impedance-matched amplifier
        h_high = self.codec.encode(h_low)
        a_high, _ = self.attn_high(h_high, h_high, h_high, attn_mask=causal_mask, is_causal=True)
        h_high = self.norm_high(h_high + a_high)

        clutch_drift = torch.tensor(0.0, device=x.device)
        k_gate = torch.tensor(0.0, device=x.device)

        if self.clutch is not None:
            pre_norm = torch.sqrt((h_high ** 2).sum(dim=-1) + (h_low ** 2).sum(dim=-1) + 1e-12)
            h_high_c, h_low_c, k_gate = self.clutch(h_high, h_low)
            post_norm = torch.sqrt((h_high_c ** 2).sum(dim=-1) + (h_low_c ** 2).sum(dim=-1) + 1e-12)
            clutch_drift = (post_norm - pre_norm).abs().mean()
            # Residual blend with decoded feedback into low-D
            h_low = h_low + 0.5 * (h_low_c - h_low) + 0.25 * self.codec.decode(h_high_c)
            h_high = h_high_c

        last_rep = torch.cat([h_low[:, -1, :], h_high[:, -1, :]], dim=-1)
        logits = self.head(last_rep)
        return logits, clutch_drift, k_gate


def train_and_eval(mode: str, steps: int = 250, batch_size: int = 64, seed: int = 42) -> Dict[str, float]:
    set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = DualShellClutchModel(vocab_size=48, d_low=16, d_high=48, mode=mode).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-2)

    t0 = time.time()
    for step in range(steps):
        xb, yb = make_two_hop_batch(batch_size=batch_size, device=device)
        logits, _, _ = model(xb)
        loss = F.cross_entropy(logits, yb)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

    elapsed = time.time() - t0

    # Deterministic eval over 16 batches
    model.eval()
    set_seed(seed + 999)
    total_correct = 0
    total_n = 0
    losses = []
    drifts = []
    gates = []
    with torch.no_grad():
        for _ in range(16):
            xb, yb = make_two_hop_batch(batch_size=batch_size, device=device)
            logits, drift, gate = model(xb)
            losses.append(float(F.cross_entropy(logits, yb)))
            drifts.append(float(drift))
            gates.append(float(gate))
            preds = logits.argmax(dim=-1)
            total_correct += int((preds == yb).sum())
            total_n += int(yb.numel())

    return {
        "mode": mode,
        "device": str(device),
        "eval_loss": float(np.mean(losses)),
        "eval_acc": total_correct / total_n,
        "clutch_norm_drift": float(np.mean(drifts)),
        "mean_gate_k": float(np.mean(gates)),
        "train_sec": round(elapsed, 2),
    }


def main() -> None:
    results = []
    for mode in ("uncoupled", "dissipative", "symplectic"):
        res = train_and_eval(mode=mode, steps=250, batch_size=64, seed=42)
        results.append(res)
        print(
            f"[{res['mode']:11s}] acc={res['eval_acc']:.4f} | loss={res['eval_loss']:.4f} | "
            f"clutch_norm_drift={res['clutch_norm_drift']:.2e} | k_gate={res['mean_gate_k']:.3f} | "
            f"time={res['train_sec']:.2f}s ({res['device']})"
        )

    out_path = Path("benchmark_results/symplectic_clutch_ablation.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2))
    print(f"Saved ablation results to {out_path}")


if __name__ == "__main__":
    main()
