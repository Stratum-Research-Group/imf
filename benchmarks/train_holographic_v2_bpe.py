"""
Train HolographicByteBPETokenizer (vocab=1024) + HolographicLMv2 on
data/expanded_corpus/alpaca_instructions_2k.json and evaluate real
semantic prompt completions (clean vs. noisy/typo prompts).
"""

import json
import math
import os
import time

import torch
import torch.nn.functional as F

from imf.holographic_tokenizer import HolographicByteBPETokenizer
from imf.models.holographic_lm import HolographicLMv2


def _get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str) -> tuple[torch.Tensor, torch.Tensor]:
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
    return x, y


@torch.no_grad()
def _eval_ppl(model: HolographicLMv2, val_data: torch.Tensor, vocab_size: int, batch_size: int, seq_len: int, device: str) -> float:
    model.eval()
    losses = []
    for _ in range(16):
        x, y = _get_batch(val_data, batch_size, seq_len, device)
        logits = model(x)
        losses.append(F.cross_entropy(logits[:, -16:, :].reshape(-1, vocab_size), y[:, -16:].reshape(-1)).item())
    return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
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

    full_text = "".join(formatted)
    tok = HolographicByteBPETokenizer()
    t_tok0 = time.perf_counter()
    tok.train(full_text, target_vocab_size=1024, min_freq=2)
    tok_time = time.perf_counter() - t_tok0

    os.makedirs("checkpoints", exist_ok=True)
    tok_path = "checkpoints/holographic_bpe_1024.json"
    tok.save(tok_path)

    all_ids = tok.encode(full_text)
    compression_ratio = len(full_text.encode("utf-8")) / len(all_ids)
    data = torch.tensor(all_ids, dtype=torch.long)
    split = int(len(data) * 0.95)
    train_data, val_data = data[:split], data[split:]

    torch.manual_seed(42)
    model = HolographicLMv2(
        vocab_size=tok.vocab_size,
        dim=288,
        num_layers=3,
        num_scales=2,
        top_k=12,
    ).to(device)
    params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)

    steps, batch_size, seq_len = 500, 8, 96
    model.train()
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    last_loss = 0.0
    for _ in range(steps):
        x, y = _get_batch(train_data, batch_size, seq_len, device)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, tok.vocab_size), y.reshape(-1))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        last_loss = loss.item()

    if device == "cuda":
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0

    val_ppl = _eval_ppl(model, val_data, tok.vocab_size, batch_size, seq_len, device)
    ckpt_path = "checkpoints/holographic_lm_v2_bpe_alpaca.pt"
    torch.save({"model_state_dict": model.state_dict(), "vocab_size": tok.vocab_size, "dim": 288, "num_layers": 3}, ckpt_path)

    prompts = [
        "### Instruction:\nWhat are the three primary colors?\n### Response:\n",
        "### Instruction:\nGive three tips for staying healthy.\n### Response:\n",
        "### Instructn:\nGive 3 tips for stayng hlthy.\n### Respnse:\n",
    ]
    completions = []
    model.eval()
    for p in prompts:
        p_ids = torch.tensor([tok.encode(p)], dtype=torch.long, device=device)
        gen_ids = model.generate(p_ids, max_new_tokens=48, temperature=0.7, top_k=20)
        gen_text = tok.decode(gen_ids[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        completions.append({"prompt": p, "completion": gen_text})

    report = {
        "tokenizer": {
            "path": tok_path,
            "vocab_size": tok.vocab_size,
            "train_time_s": round(tok_time, 2),
            "total_tokens": len(all_ids),
            "bytes_per_token": round(compression_ratio, 3),
        },
        "model": {
            "params": params,
            "steps": steps,
            "elapsed_s": round(elapsed, 2),
            "tokens_per_sec": round((steps * batch_size * seq_len) / elapsed, 1),
            "final_train_loss": round(last_loss, 4),
            "val_ppl": val_ppl,
            "checkpoint": ckpt_path,
        },
        "sample_completions": completions,
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_v2_bpe_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
