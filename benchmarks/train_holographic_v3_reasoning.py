"""
Scaled Reasoning & Intelligence Training for HolographicLMv3 (26.8M params).

Combines:
  - data/expanded_corpus/alpaca_instructions_2k.json (general instructions)
  - data/expanded_corpus/gsm8k.json (step-by-step math reasoning)
  - data/expanded_corpus/code_alpaca_20k.json (code & algorithmic reasoning)
  - data/expanded_corpus/mbpp.json (Python synthesis)

Trains a 2,048-vocab lossless byte-BPE tokenizer, then trains HolographicLMv3
(dim=384, 6 layers, SwiGLU, RMSNorm, Hybrid O(log L) + top-32 literal cache,
Causal MERA, gated Golay G_24 ECC) in bfloat16 autocast for 3,000 steps.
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


def load_combined_corpus() -> list[str]:
    docs: list[str] = []

    with open("data/expanded_corpus/alpaca_instructions_2k.json", "r") as f:
        for r in json.load(f):
            instr = r.get("instruction", "").strip()
            inp = r.get("input", "").strip()
            out = r.get("output", "").strip()
            if inp:
                docs.append(f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n")
            else:
                docs.append(f"### Instruction:\n{instr}\n### Response:\n{out}\n\n")

    with open("data/expanded_corpus/gsm8k.json", "r") as f:
        for r in json.load(f):
            q = r.get("question", "").strip()
            a = r.get("answer", "").strip()
            if q and a:
                docs.append(f"### Question:\n{q}\n### Reasoning:\n{a}\n\n")

    with open("data/expanded_corpus/code_alpaca_20k.json", "r") as f:
        for r in json.load(f):
            instr = r.get("instruction", "").strip()
            inp = r.get("input", "").strip()
            out = r.get("output", "").strip()
            if inp:
                docs.append(f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n")
            else:
                docs.append(f"### Instruction:\n{instr}\n### Response:\n{out}\n\n")

    with open("data/expanded_corpus/mbpp.json", "r") as f:
        for r in json.load(f):
            text = r.get("text", "").strip()
            code = r.get("code", "").strip()
            if text and code:
                docs.append(f"### Instruction:\n{text}\n### Response:\n{code}\n\n")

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
    docs = load_combined_corpus()
    full_text = "".join(docs)

    os.makedirs("checkpoints", exist_ok=True)
    tok_path = "checkpoints/holographic_bpe_2048.json"
    if os.path.exists(tok_path):
        tok = HolographicByteBPETokenizer.load(tok_path)
        tok_time = 0.0
    else:
        tok = HolographicByteBPETokenizer()
        t_tok0 = time.perf_counter()
        # Train BPE on a 1.2MB stratified slice for fast merge learning
        tok.train(full_text[:1_200_000], target_vocab_size=2048, min_freq=4)
        tok_time = time.perf_counter() - t_tok0
        tok.save(tok_path)

    corpus_cache = "checkpoints/combined_corpus_2048.pt"
    if os.path.exists(corpus_cache):
        data = torch.load(corpus_cache, weights_only=True)
        bytes_per_tok = len(full_text.encode("utf-8")) / len(data)
    else:
        print(f"[Tokenizer] vocab={tok.vocab_size}, train_time={tok_time:.1f}s, encoding {len(full_text)/1e6:.2f} MB...", flush=True)
        all_ids = tok.encode(full_text)
        bytes_per_tok = len(full_text.encode("utf-8")) / len(all_ids)
        data = torch.tensor(all_ids, dtype=torch.long)
        torch.save(data, corpus_cache)
    print(f"[Corpus] total_tokens={len(data):,}, bytes_per_token={bytes_per_tok:.3f}", flush=True)

    split = int(len(data) * 0.96)
    train_data, val_data = data[:split], data[split:]

    torch.manual_seed(42)
    model = HolographicLMv3(
        vocab_size=tok.vocab_size,
        dim=384,
        num_layers=6,
        num_scales=2,
        top_k=32,
    ).to(device)
    params = sum(p.numel() for p in model.parameters())
    print(f"[Model] HolographicLMv3 params={params:,}", flush=True)

    steps, batch_size, seq_len, grad_accum = 3000, 4, 128, 2
    warmup_steps = 120
    opt = torch.optim.AdamW(model.parameters(), lr=1.5e-3, weight_decay=0.01)

    def lr_lambda(step: int) -> float:
        if step < warmup_steps:
            return max(0.1, step / max(1, warmup_steps))
        progress = (step - warmup_steps) / max(1, steps - warmup_steps)
        return 0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * progress))

    sched = torch.optim.lr_scheduler.LambdaLR(opt, lr_lambda=lr_lambda)

    ckpt_path = "checkpoints/holographic_lm_v3_reasoning.pt"
    best_ppl = float("inf")
    history = []

    model.train()
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    running_loss = 0.0
    for step in range(1, steps + 1):
        opt.zero_grad()
        step_loss = 0.0
        for _ in range(grad_accum):
            x, y = _get_batch(train_data, batch_size, seq_len, device)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
                logits = model(x)
                loss = F.cross_entropy(logits.float().reshape(-1, tok.vocab_size), y.reshape(-1)) / grad_accum
            loss.backward()
            step_loss += loss.item()

        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        running_loss += step_loss

        if step % 300 == 0:
            avg_loss = running_loss / 300.0
            running_loss = 0.0
            torch.manual_seed(999)
            val_ppl = _eval_ppl(model, val_data, tok.vocab_size, batch_size, seq_len, device)
            if val_ppl < best_ppl:
                best_ppl = val_ppl
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "vocab_size": tok.vocab_size,
                        "dim": 384,
                        "num_layers": 6,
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
            gen_ids = model.generate(p_ids, max_new_tokens=80, temperature=0.6, top_k=20)
        gen_text = tok.decode(gen_ids[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        completions.append({"prompt": p, "completion": gen_text})

    report = {
        "tokenizer": {
            "path": tok_path,
            "vocab_size": tok.vocab_size,
            "total_tokens": len(data),
            "bytes_per_token": round(bytes_per_tok, 3),
        },
        "model": {
            "name": "HolographicLMv3",
            "params": params,
            "steps": steps,
            "tokens_seen": steps * batch_size * seq_len * grad_accum,
            "elapsed_s": round(elapsed, 2),
            "tokens_per_sec": round((steps * batch_size * seq_len * grad_accum) / elapsed, 1),
            "best_val_ppl": best_ppl,
            "checkpoint": ckpt_path,
        },
        "history": history,
        "sample_completions": completions,
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_v3_reasoning_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
