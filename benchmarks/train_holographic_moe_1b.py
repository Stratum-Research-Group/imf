"""
1.14B-Parameter HolographicMoELM Training & Evaluation Run.

Matches IMF-1.14B's 16-layer, 16-expert top-2 sparse MoE topology while
using the Triton tl.associative_scan O(log L) parallel complex HRR +
top-32 literal cache, trained in bfloat16 with gradient checkpointing on
the 16 GB RTX 5060 Ti.
"""

import argparse
import json
import math
import os
import time

import torch
import torch.nn.functional as F

from imf.holographic_tokenizer import HolographicByteBPETokenizer
from imf.models.holographic_lm import HolographicMoELM


def _get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str) -> tuple[torch.Tensor, torch.Tensor]:
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
    return x, y


@torch.no_grad()
def _eval_ppl(model: HolographicMoELM, val_data: torch.Tensor, vocab_size: int, batch_size: int, seq_len: int, device: str) -> float:
    model.eval()
    losses = []
    for _ in range(10):
        x, y = _get_batch(val_data, batch_size, seq_len, device)
        logits = model(x)
        losses.append(F.cross_entropy(logits[:, -32:, :].float().reshape(-1, vocab_size), y[:, -32:].reshape(-1)).item())
    model.train()
    return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", default="", help="Optional checkpoint path to resume weights from")
    parser.add_argument("--steps", type=int, default=1200)
    parser.add_argument("--lr", type=float, default=0.25)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    assert device == "cuda", "CUDA required for 1.14B HolographicMoELM"

    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_2048.json")
    data = torch.load("checkpoints/balanced_corpus_2048.pt", weights_only=True)
    split = int(len(data) * 0.96)
    train_data, val_data = data[:split], data[split:]

    torch.manual_seed(42)
    model = HolographicMoELM(
        vocab_size=tok.vocab_size,
        dim=1024,
        num_layers=16,
        hidden_dim=1248,
        num_experts=16,
        top_k_experts=2,
        top_k_lit=32,
        gradient_checkpointing=True,
    ).to(dtype=torch.bfloat16, device=device)
    if args.resume and os.path.exists(args.resume):
        ckpt = torch.load(args.resume, map_location=device, weights_only=True)
        model.load_state_dict(ckpt["model_state_dict"])
        print(f"[Resume] Loaded weights from {args.resume} (prev val_ppl={ckpt.get('val_ppl')})", flush=True)
    params = sum(p.numel() for p in model.parameters())
    print(f"[Model] HolographicMoELM-1.14B params={params:,}", flush=True)

    steps, batch_size, seq_len = args.steps, 8, 128
    opt = torch.optim.SGD(model.parameters(), lr=args.lr, momentum=0.9, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=args.lr * 0.08)

    os.makedirs("checkpoints", exist_ok=True)
    ckpt_path = "checkpoints/holographic_moe_1b_leech.pt"
    history = []

    model.train()
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    t0 = time.perf_counter()

    running_loss = 0.0
    for step in range(1, steps + 1):
        x, y = _get_batch(train_data, batch_size, seq_len, device)
        logits = model(x)
        loss = F.cross_entropy(logits.float().reshape(-1, tok.vocab_size), y.reshape(-1))

        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        running_loss += loss.item()

        if step % 200 == 0:
            avg_loss = running_loss / 200.0
            running_loss = 0.0
            torch.manual_seed(999)
            val_ppl = _eval_ppl(model, val_data, tok.vocab_size, batch_size, seq_len, device)
            entry = {"step": step, "train_loss": round(avg_loss, 4), "val_ppl": val_ppl}
            history.append(entry)
            print(f"[step {step:3d}/{steps}] train_loss={avg_loss:.4f} | val_ppl={val_ppl:.2f}", flush=True)

    torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    peak_vram_gb = torch.cuda.max_memory_allocated() / (1024.0 ** 3)

    torch.save(
        {"model_state_dict": model.state_dict(), "vocab_size": tok.vocab_size, "dim": 1024, "num_layers": 16, "val_ppl": history[-1]["val_ppl"]},
        ckpt_path,
    )

    prompts = [
        "### Instruction:\nWhat are the three primary colors?\n### Response:\n",
        "### Instruction:\nWrite a Python function to check if a number is even.\n### Response:\n",
        "### Question:\nTom has 5 apples and buys 7 more. How many apples does he have?\n### Reasoning:\n",
    ]
    completions = []
    model.eval()
    for p in prompts:
        p_ids = torch.tensor([tok.encode(p)], dtype=torch.long, device=device)
        gen_ids = model.generate(p_ids, max_new_tokens=64, temperature=0.6, top_k=20)
        gen_text = tok.decode(gen_ids[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        completions.append({"prompt": p, "completion": gen_text})

    report = {
        "model": {
            "name": "HolographicMoELM-1.14B",
            "params": params,
            "dim": 1024,
            "num_layers": 16,
            "num_experts": 16,
            "top_k_experts": 2,
            "steps": steps,
            "tokens_seen": steps * batch_size * seq_len,
            "elapsed_s": round(elapsed, 2),
            "tokens_per_sec": round((steps * batch_size * seq_len) / elapsed, 1),
            "peak_vram_gb": round(peak_vram_gb, 2),
            "final_val_ppl": history[-1]["val_ppl"],
            "checkpoint": ckpt_path,
        },
        "history": history,
        "sample_completions": completions,
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_1b_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
