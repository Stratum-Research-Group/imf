"""
Head-to-Head Benchmark & Expanded-Corpus Training for HolographicLMv2:
  1. Benchmark: HolographicLMv2 vs. HolographicLM (v1) vs. IMFCayleyLM on
     data/real_text_sample.txt (Val PPL, 20%-erased PPL, throughput).
  2. Scale Training: Train HolographicLMv2 (dim=384, 3 layers, 16 Golay blocks)
     on data/expanded_corpus/alpaca_instructions_2k.json, save checkpoint, and
     generate real prompt completions (clean vs. noisy/truncated prompts).

Saves structured results to benchmark_results/holographic_v2_eval.json.
"""

import json
import math
import os
import time

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.cayley_sequence_layer import IMFCayleySequenceLayer
from imf.models.holographic_lm import HolographicLM, HolographicLMv2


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


def _get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str) -> tuple[torch.Tensor, torch.Tensor]:
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
    return x, y


@torch.no_grad()
def _eval_ppl(model: nn.Module, val_data: torch.Tensor, batch_size: int, seq_len: int, device: str, erase_frac: float = 0.0) -> float:
    model.eval()
    losses = []
    for _ in range(16):
        x, y = _get_batch(val_data, batch_size, seq_len, device)
        mask = None
        if erase_frac > 0.0:
            mask = torch.ones_like(x, dtype=torch.float32)
            mask[:, : max(1, int((seq_len - 1) * erase_frac))] = 0.0
        logits = model(x, prompt_mask=mask)
        losses.append(F.cross_entropy(logits[:, -16:, :].reshape(-1, 256), y[:, -16:].reshape(-1)).item())
    return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)


def run_head_to_head(device: str) -> list[dict]:
    with open("data/real_text_sample.txt", "rb") as f:
        data = torch.tensor(list(f.read()), dtype=torch.long)
    split = int(len(data) * 0.9)
    train_data, val_data = data[:split], data[split:]
    steps, batch_size, seq_len = 150, 16, 64

    models = [
        ("IMFCayleyLM", CayleyBaselineLM(256, 192, 2).to(device)),
        ("HolographicLM_v1", HolographicLM(256, 192, 2, num_scales=2).to(device)),
        ("HolographicLM_v2", HolographicLMv2(256, 192, 2, num_scales=2, top_k=8).to(device)),
    ]

    results = []
    for name, model in models:
        torch.manual_seed(42)
        opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
        params = sum(p.numel() for p in model.parameters())

        model.train()
        if device == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(steps):
            x, y = _get_batch(train_data, batch_size, seq_len, device)
            loss = F.cross_entropy(model(x).reshape(-1, 256), y.reshape(-1))
            opt.zero_grad()
            loss.backward()
            opt.step()
        if device == "cuda":
            torch.cuda.synchronize()
        elapsed = time.perf_counter() - t0

        torch.manual_seed(999)
        clean_ppl = _eval_ppl(model, val_data, batch_size, seq_len, device, erase_frac=0.0)
        torch.manual_seed(999)
        erased_ppl = _eval_ppl(model, val_data, batch_size, seq_len, device, erase_frac=0.20)

        results.append(
            {
                "model": name,
                "params": params,
                "tokens_per_sec": round((steps * batch_size * seq_len) / elapsed, 1),
                "clean_val_ppl": clean_ppl,
                "erased_20pct_val_ppl": erased_ppl,
            }
        )
    return results


def run_alpaca_training_and_prompts(device: str) -> dict:
    with open("data/expanded_corpus/alpaca_instructions_2k.json", "r") as f:
        records = json.load(f)

    formatted = []
    for r in records:
        instr = r.get("instruction", "").strip()
        inp = r.get("input", "").strip()
        out = r.get("output", "").strip()
        if inp:
            txt = f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n"
        else:
            txt = f"### Instruction:\n{instr}\n### Response:\n{out}\n\n"
        formatted.append(txt)

    corpus_bytes = "".join(formatted).encode("utf-8", errors="ignore")
    data = torch.tensor(list(corpus_bytes), dtype=torch.long)
    split = int(len(data) * 0.95)
    train_data, val_data = data[:split], data[split:]

    torch.manual_seed(42)
    model = HolographicLMv2(vocab_size=256, dim=288, num_layers=3, num_scales=2, top_k=12).to(device)
    params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)

    steps, batch_size, seq_len = 400, 8, 96
    model.train()
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    last_loss = 0.0
    for step in range(steps):
        x, y = _get_batch(train_data, batch_size, seq_len, device)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, 256), y.reshape(-1))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        last_loss = loss.item()

    if device == "cuda":
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0

    val_ppl = _eval_ppl(model, val_data, batch_size=8, seq_len=96, device=device, erase_frac=0.0)
    os.makedirs("checkpoints", exist_ok=True)
    ckpt_path = "checkpoints/holographic_lm_v2_alpaca.pt"
    torch.save({"model_state_dict": model.state_dict(), "dim": 288, "num_layers": 3}, ckpt_path)

    prompts = [
        "### Instruction:\nWhat are the three primary colors?\n### Response:\n",
        "### Instruction:\nGive three tips for staying healthy.\n### Response:\n",
        "### Instructn:\nGive 3 tips for stayng hlthy.\n### Respnse:\n",  # noisy/typo prompt
    ]

    completions = []
    model.eval()
    for p in prompts:
        p_ids = torch.tensor([list(p.encode("utf-8"))], dtype=torch.long, device=device)
        gen_ids = model.generate(p_ids, max_new_tokens=96, temperature=0.7, top_k=20)
        gen_text = bytes(gen_ids[0, p_ids.shape[1] :].tolist()).decode("utf-8", errors="replace")
        completions.append({"prompt": p, "completion": gen_text})

    return {
        "corpus": "data/expanded_corpus/alpaca_instructions_2k.json",
        "corpus_bytes": len(corpus_bytes),
        "params": params,
        "steps": steps,
        "elapsed_s": round(elapsed, 2),
        "tokens_per_sec": round((steps * batch_size * seq_len) / elapsed, 1),
        "final_train_loss": round(last_loss, 4),
        "val_ppl": val_ppl,
        "checkpoint": ckpt_path,
        "sample_completions": completions,
    }


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    h2h = run_head_to_head(device)
    if device == "cuda":
        torch.cuda.empty_cache()
    alpaca = run_alpaca_training_and_prompts(device)
    report = {
        "head_to_head_real_text": h2h,
        "alpaca_v2_scaled_run": alpaca,
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_v2_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
