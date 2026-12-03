"""
Real-Text Language Modeling Ablation: HolographicLM vs. IMFCayleyLM.

Trains both architectures from scratch on data/real_text_sample.txt (90/10 split,
byte-level vocab=256) at dim=192, num_layers=2 on RTX 5060 Ti, and measures:
  - Validation Loss & Perplexity (PPL)
  - Validation PPL under 20% prefix token erasure (holographic resilience)
  - Training throughput (tokens/sec)

Saves results to benchmark_results/holographic_lm_ablation.json.
"""

import json
import math
import os
import time

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.cayley_sequence_layer import IMFCayleySequenceLayer
from imf.models.holographic_lm import HolographicLM


class CayleyBaselineLM(nn.Module):
    def __init__(self, vocab_size: int = 256, dim: int = 192, num_layers: int = 2):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, dim)
        self.layers = nn.ModuleList([IMFCayleySequenceLayer(dim=dim) for _ in range(num_layers)])
        self.norm_f = nn.LayerNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            h = layer(h)
        return self.lm_head(self.norm_f(h))


def load_text_splits(path: str = "data/real_text_sample.txt", val_frac: float = 0.1) -> tuple[torch.Tensor, torch.Tensor]:
    with open(path, "rb") as f:
        raw = list(f.read())
    data = torch.tensor(raw, dtype=torch.long)
    split = int(len(data) * (1.0 - val_frac))
    return data[:split], data[split:]


def get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str) -> tuple[torch.Tensor, torch.Tensor]:
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
    return x, y


@torch.no_grad()
def eval_model(
    model: nn.Module,
    val_data: torch.Tensor,
    batch_size: int,
    seq_len: int,
    device: str,
    erase_prefix_frac: float = 0.0,
    eval_batches: int = 16,
) -> tuple[float, float]:
    model.eval()
    losses = []
    for _ in range(eval_batches):
        x, y = get_batch(val_data, batch_size, seq_len, device)
        mask = None
        if erase_prefix_frac > 0.0:
            mask = torch.ones_like(x, dtype=torch.float32)
            prefix_len = max(1, int((seq_len - 1) * erase_prefix_frac))
            mask[:, :prefix_len] = 0.0
        logits = model(x, prompt_mask=mask)
        loss = F.cross_entropy(logits[:, -16:, :].reshape(-1, 256), y[:, -16:].reshape(-1))
        losses.append(loss.item())
    mean_loss = sum(losses) / len(losses)
    return mean_loss, math.exp(min(mean_loss, 20.0))


def train_and_eval(
    name: str,
    model: nn.Module,
    train_data: torch.Tensor,
    val_data: torch.Tensor,
    device: str,
    steps: int = 150,
    batch_size: int = 16,
    seq_len: int = 64,
) -> dict:
    torch.manual_seed(42)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
    param_count = sum(p.numel() for p in model.parameters())

    model.train()
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    for _ in range(steps):
        x, y = get_batch(train_data, batch_size, seq_len, device)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, 256), y.reshape(-1))
        opt.zero_grad()
        loss.backward()
        opt.step()

    if device == "cuda":
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    tok_per_sec = (steps * batch_size * seq_len) / elapsed

    torch.manual_seed(999)
    val_loss, val_ppl = eval_model(model, val_data, batch_size, seq_len, device, erase_prefix_frac=0.0)
    torch.manual_seed(999)
    erased_loss, erased_ppl = eval_model(model, val_data, batch_size, seq_len, device, erase_prefix_frac=0.20)

    return {
        "model": name,
        "params": param_count,
        "steps": steps,
        "elapsed_s": round(elapsed, 2),
        "tokens_per_sec": round(tok_per_sec, 1),
        "val_loss": round(val_loss, 4),
        "val_ppl": round(val_ppl, 2),
        "erased_20pct_val_loss": round(erased_loss, 4),
        "erased_20pct_val_ppl": round(erased_ppl, 2),
        "ppl_degradation_ratio": round(erased_ppl / max(val_ppl, 1e-6), 4),
    }


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    train_data, val_data = load_text_splits()

    torch.manual_seed(42)
    cayley_lm = CayleyBaselineLM(vocab_size=256, dim=192, num_layers=2).to(device)
    torch.manual_seed(42)
    holo_lm = HolographicLM(vocab_size=256, dim=192, num_layers=2, num_scales=2).to(device)

    results = [
        train_and_eval("IMFCayleyLM", cayley_lm, train_data, val_data, device),
        train_and_eval("HolographicLM", holo_lm, train_data, val_data, device),
    ]

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_lm_ablation.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    print(json.dumps(results, indent=2))
    print(f"\n[✓] Saved ablation results to {out_path}")


if __name__ == "__main__":
    main()
