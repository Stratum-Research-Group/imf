"""
Scaled 107.2M-Parameter HolographicLMv3 Training & Reasoning Evaluation.

Config:
  - Model: HolographicLMv3 (dim=672, 8 layers, 28 Golay blocks, SwiGLU, RMSNorm,
           Hybrid O(log L) + top-32 literal cache, Causal MERA, gradient_checkpointing=True)
  - Params: 107,231,721
  - Corpus: Balanced mix of Alpaca (4x), GSM8K (4x), MBPP (2x), CodeAlpaca (1x)
            encoded with checkpoints/holographic_bpe_2048.json
  - Training: 2,500 steps, batch_size=8, seq_len=160, bfloat16 autocast, cosine LR
"""

import json
import math
import os
import random
import time

import torch
import torch.nn.functional as F

from imf.holographic_tokenizer import HolographicByteBPETokenizer
from imf.models.holographic_lm import HolographicLMv3


def load_balanced_corpus() -> list[str]:
    alpaca_docs, gsm_docs, mbpp_docs, code_docs = [], [], [], []

    with open("data/expanded_corpus/alpaca_instructions_2k.json", "r") as f:
        for r in json.load(f):
            instr = r.get("instruction", "").strip()
            inp = r.get("input", "").strip()
            out = r.get("output", "").strip()
            if inp:
                alpaca_docs.append(f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n")
            else:
                alpaca_docs.append(f"### Instruction:\n{instr}\n### Response:\n{out}\n\n")

    with open("data/expanded_corpus/gsm8k.json", "r") as f:
        for r in json.load(f):
            q = r.get("question", "").strip()
            a = r.get("answer", "").strip()
            if q and a:
                gsm_docs.append(f"### Question:\n{q}\n### Reasoning:\n{a}\n\n")

    with open("data/expanded_corpus/mbpp.json", "r") as f:
        for r in json.load(f):
            text = r.get("text", "").strip()
            code = r.get("code", "").strip()
            if text and code:
                mbpp_docs.append(f"### Instruction:\n{text}\n### Response:\n{code}\n\n")

    with open("data/expanded_corpus/code_alpaca_20k.json", "r") as f:
        for r in json.load(f):
            instr = r.get("instruction", "").strip()
            inp = r.get("input", "").strip()
            out = r.get("output", "").strip()
            if inp:
                code_docs.append(f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n")
            else:
                code_docs.append(f"### Instruction:\n{instr}\n### Response:\n{out}\n\n")

    docs = (alpaca_docs * 4) + (gsm_docs * 4) + (mbpp_docs * 2) + code_docs
    random.Random(42).shuffle(docs)
    return docs


def _get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str) -> tuple[torch.Tensor, torch.Tensor]:
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
    return x, y


@torch.no_grad()
def _eval_ppl(model: HolographicLMv3, val_data: torch.Tensor, vocab_size: int, batch_size: int, seq_len: int, device: str) -> float:
    model.eval()
    losses = []
    for _ in range(20):
        x, y = _get_batch(val_data, batch_size, seq_len, device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
            logits = model(x)
        losses.append(F.cross_entropy(logits[:, -32:, :].float().reshape(-1, vocab_size), y[:, -32:].reshape(-1)).item())
    model.train()
    return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_2048.json")

    corpus_cache = "checkpoints/balanced_corpus_2048.pt"
    if os.path.exists(corpus_cache):
        data = torch.load(corpus_cache, weights_only=True)
    else:
        docs = load_balanced_corpus()
        full_text = "".join(docs)
        print(f"[Corpus] encoding {len(full_text)/1e6:.2f} MB balanced corpus...", flush=True)
        data = torch.tensor(tok.encode(full_text), dtype=torch.long)
        os.makedirs("checkpoints", exist_ok=True)
        torch.save(data, corpus_cache)

    print(f"[Corpus] total_tokens={len(data):,}, vocab={tok.vocab_size}", flush=True)
    split = int(len(data) * 0.96)
    train_data, val_data = data[:split], data[split:]

    torch.manual_seed(42)
    model = HolographicLMv3(
        vocab_size=tok.vocab_size,
        dim=672,
        num_layers=8,
        num_scales=2,
        top_k=32,
        gradient_checkpointing=True,
    ).to(device)
    params = sum(p.numel() for p in model.parameters())
    print(f"[Model] HolographicLMv3-107M params={params:,}", flush=True)

    steps, batch_size, seq_len = 2500, 8, 160
    warmup_steps = 120
    opt = torch.optim.AdamW(model.parameters(), lr=8e-4, weight_decay=0.01)

    def lr_lambda(step: int) -> float:
        if step < warmup_steps:
            return max(0.1, step / max(1, warmup_steps))
        progress = (step - warmup_steps) / max(1, steps - warmup_steps)
        return 0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * progress))

    sched = torch.optim.lr_scheduler.LambdaLR(opt, lr_lambda=lr_lambda)

    ckpt_path = "checkpoints/holographic_lm_v3_107m.pt"
    best_ppl = float("inf")
    history = []

    model.train()
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    running_loss = 0.0
    for step in range(1, steps + 1):
        x, y = _get_batch(train_data, batch_size, seq_len, device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
            logits = model(x)
            loss = F.cross_entropy(logits.float().reshape(-1, tok.vocab_size), y.reshape(-1))

        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        running_loss += loss.item()

        if step % 250 == 0:
            avg_loss = running_loss / 250.0
            running_loss = 0.0
            torch.manual_seed(999)
            val_ppl = _eval_ppl(model, val_data, tok.vocab_size, batch_size, seq_len, device)
            if val_ppl < best_ppl:
                best_ppl = val_ppl
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "vocab_size": tok.vocab_size,
                        "dim": 672,
                        "num_layers": 8,
                        "step": step,
                        "val_ppl": val_ppl,
                    },
                    ckpt_path,
                )
            entry = {"step": step, "train_loss": round(avg_loss, 4), "val_ppl": val_ppl, "lr": round(sched.get_last_lr()[0], 6)}
            history.append(entry)
            print(f"[step {step:4d}/{steps}] train_loss={avg_loss:.4f} | val_ppl={val_ppl:.2f} | best_ppl={best_ppl:.2f}", flush=True)

    if device == "cuda":
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    peak_vram_gb = (torch.cuda.max_memory_allocated() / (1024.0 ** 3)) if device == "cuda" else 0.0

    best_ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(best_ckpt["model_state_dict"])
    model.eval()

    prompts = [
        "### Instruction:\nWhat are the three primary colors?\n### Response:\n",
        "### Instruction:\nWrite a Python function to check if a number is even.\n### Response:\n",
        "### Question:\nTom has 5 apples and buys 7 more. How many apples does he have?\n### Reasoning:\n",
        "### Instruction:\nGive three tips for staying healthy.\n### Response:\n",
        "### Instructn:\nGive 3 tips for stayng hlthy.\n### Respnse:\n",
    ]

    completions = []
    for p in prompts:
        p_ids = torch.tensor([tok.encode(p)], dtype=torch.long, device=device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
            gen_ids = model.generate(p_ids, max_new_tokens=96, temperature=0.6, top_k=20)
        gen_text = tok.decode(gen_ids[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        completions.append({"prompt": p, "completion": gen_text})

    report = {
        "model": {
            "name": "HolographicLMv3-107M",
            "params": params,
            "dim": 672,
            "num_layers": 8,
            "steps": steps,
            "tokens_seen": steps * batch_size * seq_len,
            "elapsed_s": round(elapsed, 2),
            "tokens_per_sec": round((steps * batch_size * seq_len) / elapsed, 1),
            "peak_vram_gb": round(peak_vram_gb, 2),
            "best_val_ppl": best_ppl,
            "checkpoint": ckpt_path,
        },
        "history": history,
        "sample_completions": completions,
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_v3_107m_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
