"""
Long Multi-Epoch Training Run for HolographicLMv2 + HolographicByteBPETokenizer.

Trains HolographicLMv2 (dim=288, 3 layers, 7.03M params) for 2,500 steps (~5.3 epochs
of alpaca_instructions_2k.json) with cosine LR decay, gradient clipping, periodic
validation PPL logging, and final prompt-completion evaluation.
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
    model.train()
    return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_1024.json")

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

    all_ids = tok.encode("".join(formatted))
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

    steps, batch_size, seq_len = 2500, 8, 96
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-4)

    os.makedirs("checkpoints", exist_ok=True)
    ckpt_path = "checkpoints/holographic_lm_v2_bpe_long.pt"
    best_ppl = float("inf")
    history = []

    model.train()
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    running_loss = 0.0
    for step in range(1, steps + 1):
        x, y = _get_batch(train_data, batch_size, seq_len, device)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, tok.vocab_size), y.reshape(-1))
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
                    {"model_state_dict": model.state_dict(), "vocab_size": tok.vocab_size, "dim": 288, "num_layers": 3, "step": step, "val_ppl": val_ppl},
                    ckpt_path,
                )
            entry = {"step": step, "train_loss": round(avg_loss, 4), "val_ppl": val_ppl, "lr": round(sched.get_last_lr()[0], 6)}
            history.append(entry)
            print(f"[step {step:4d}/{steps}] train_loss={avg_loss:.4f} | val_ppl={val_ppl:.2f} | best_ppl={best_ppl:.2f}", flush=True)

    if device == "cuda":
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0

    # Load best checkpoint for prompt completions
    best_ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(best_ckpt["model_state_dict"])
    model.eval()

    prompts = [
        "### Instruction:\nWhat are the three primary colors?\n### Response:\n",
        "### Instruction:\nGive three tips for staying healthy.\n### Response:\n",
        "### Instructn:\nGive 3 tips for stayng hlthy.\n### Respnse:\n",
        "### Instruction:\nDescribe the structure of an atom.\n### Response:\n",
    ]
    completions = []
    for p in prompts:
        p_ids = torch.tensor([tok.encode(p)], dtype=torch.long, device=device)
        gen_ids = model.generate(p_ids, max_new_tokens=64, temperature=0.7, top_k=20)
        gen_text = tok.decode(gen_ids[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        completions.append({"prompt": p, "completion": gen_text})

    report = {
        "params": params,
        "steps": steps,
        "tokens_seen": steps * batch_size * seq_len,
        "elapsed_s": round(elapsed, 2),
        "tokens_per_sec": round((steps * batch_size * seq_len) / elapsed, 1),
        "best_val_ppl": best_ppl,
        "history": history,
        "checkpoint": ckpt_path,
        "sample_completions": completions,
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_v2_bpe_long_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
