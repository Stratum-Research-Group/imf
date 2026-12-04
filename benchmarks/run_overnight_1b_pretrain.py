"""
Crash-Safe Multi-Hour / Overnight Pretraining Runner for HolographicMoELM-1.14B.

Features:
  - Supports pre-tokenized .pt splits OR --streaming on-the-fly mixing
    (FineWeb-Edu + OpenWebMath + Python-Instruct) with zero extra disk usage
  - Supports --optimizer adafactor (memory-efficient) or sgd
  - Adds Switch-style MoE load-balancing auxiliary loss (--aux-loss-weight)
  - Supports --quantize-ckpt (symmetric int8 ~2x smaller) + atomic .tmp -> os.replace
  - Stops early if target validation perplexity (--target-ppl) is reached
"""

import argparse
import json
import math
import os
import shutil
import time

import torch
import torch.nn.functional as F

from imf.holographic_complex_e8_plq import compress_state_dict_int8, decompress_state_dict_int8
from imf.holographic_tokenizer import HolographicByteBPETokenizer
from imf.models.holographic_lm import HolographicMoELM


def _get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str) -> tuple[torch.Tensor, torch.Tensor]:
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
    return x, y


def _make_stream_batch_fn(tok: HolographicByteBPETokenizer, batch_size: int, seq_len: int, device: str):
    from datasets import load_dataset

    streams = [
        iter(load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT", split="train", streaming=True)),
        iter(load_dataset("open-web-math/open-web-math", split="train", streaming=True)),
        iter(load_dataset("iamtarun/python_code_instructions_18k_alpaca", split="train", streaming=True)),
    ]
    buf: list[int] = []
    idx = 0

    def next_batch() -> tuple[torch.Tensor, torch.Tensor]:
        nonlocal idx
        needed = batch_size * (seq_len + 1)
        while len(buf) < needed:
            s_idx = idx % len(streams)
            idx += 1
            try:
                row = next(streams[s_idx])
            except StopIteration:
                continue
            if "instruction" in row:
                txt = f"### Instruction:\n{row.get('instruction', '')}\n### Response:\n{row.get('output', '')}\n\n"
            else:
                txt = row.get("text", "")[:4096] + "\n\n"
            buf.extend(tok.encode(txt, add_eos=True))

        chunk = torch.tensor(buf[:needed], dtype=torch.long).reshape(batch_size, seq_len + 1)
        del buf[:needed]
        return chunk[:, :-1].to(device), chunk[:, 1:].to(device)

    return next_batch


@torch.no_grad()
def _eval_ppl(model: HolographicMoELM, val_data: torch.Tensor, vocab_size: int, batch_size: int, seq_len: int, device: str) -> float:
    model.eval()
    losses = []
    for _ in range(16):
        x, y = _get_batch(val_data, batch_size, seq_len, device)
        logits = model(x)
        losses.append(F.cross_entropy(logits[:, -32:, :].float().reshape(-1, vocab_size), y[:, -32:].reshape(-1)).item())
    model.train()
    return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="checkpoints/holographic_moe_1b_leech.pt")
    ap.add_argument("--corpus-prefix", default="checkpoints/multidomain")
    ap.add_argument("--streaming", action="store_true", help="Stream FineWeb-Edu+OpenWebMath+Python on the fly")
    ap.add_argument("--optimizer", choices=["adafactor", "sgd"], default="adafactor")
    ap.add_argument("--aux-loss-weight", type=float, default=0.01)
    ap.add_argument("--quantize-ckpt", action="store_true", help="Save checkpoints in symmetric int8 (~2x smaller)")
    ap.add_argument("--steps", type=int, default=15000)
    ap.add_argument("--eval-every", type=int, default=250)
    ap.add_argument("--target-ppl", type=float, default=12.0)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--weight-decay", type=float, default=1e-4)
    ap.add_argument("--reset-best", action="store_true")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--seq-len", type=int, default=128)
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    assert device == "cuda", "CUDA required for 1.14B HolographicMoELM"

    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_2048.json")
    train_path = f"{args.corpus_prefix}_train_2048.pt"
    val_path = f"{args.corpus_prefix}_val_2048.pt"

    if os.path.exists(val_path):
        val_data = torch.load(val_path, weights_only=True)
    else:
        val_data = torch.load("checkpoints/balanced_corpus_2048.pt", weights_only=True)[-50000:]

    if args.streaming:
        print("[Corpus] Streaming FineWeb-Edu + OpenWebMath + Python-Instruct on the fly", flush=True)
        get_train_batch = _make_stream_batch_fn(tok, args.batch_size, args.seq_len, device)
    else:
        if os.path.exists(train_path):
            train_data = torch.load(train_path, weights_only=True)
            print(f"[Corpus] Loaded {train_path} ({len(train_data):,} train) + {val_path} ({len(val_data):,} val)", flush=True)
        else:
            data = torch.load("checkpoints/balanced_corpus_2048.pt", weights_only=True)
            train_data = data[: int(len(data) * 0.96)]
        get_train_batch = lambda: _get_batch(train_data, args.batch_size, args.seq_len, device)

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

    best_ppl = float("inf")
    start_step = 0
    if os.path.exists(args.ckpt):
        ckpt = torch.load(args.ckpt, map_location=device, weights_only=True)
        sd = ckpt["model_state_dict"]
        if ckpt.get("quantized_int8"):
            sd = decompress_state_dict_int8(sd)
        model.load_state_dict(sd)
        best_ppl = float("inf") if args.reset_best else float(ckpt.get("val_ppl", float("inf")))
        start_step = int(ckpt.get("total_steps", 0))
        print(f"[Resume] Loaded {args.ckpt} (best_ppl={best_ppl:.2f}, total_steps={start_step})", flush=True)

    if args.optimizer == "adafactor":
        opt = torch.optim.Adafactor(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    else:
        opt = torch.optim.SGD(model.parameters(), lr=args.lr, momentum=0.9, weight_decay=args.weight_decay)

    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps, eta_min=args.lr * 0.1)

    history = []
    model.train()
    t0 = time.perf_counter()
    running_loss = 0.0

    for step in range(1, args.steps + 1):
        x, y = get_train_batch()
        logits = model(x)
        ce_loss = F.cross_entropy(logits.float().reshape(-1, tok.vocab_size), y.reshape(-1))
        loss = ce_loss + args.aux_loss_weight * model.aux_loss()

        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        running_loss += ce_loss.item()

        if step % args.eval_every == 0:
            avg_loss = running_loss / args.eval_every
            running_loss = 0.0
            torch.manual_seed(999)
            val_ppl = _eval_ppl(model, val_data, tok.vocab_size, args.batch_size, args.seq_len, device)
            elapsed = time.perf_counter() - t0
            tps = (step * args.batch_size * args.seq_len) / max(elapsed, 1e-6)
            total_steps = start_step + step

            if val_ppl < best_ppl:
                best_ppl = val_ppl
                min_gb = 1.3 if args.quantize_ckpt else 2.5
                free_gb = shutil.disk_usage(os.path.dirname(args.ckpt) or ".").free / (1024.0 ** 3)
                if free_gb < min_gb:
                    print(f"[Warn] Skipping checkpoint save: {free_gb:.2f} GB free (< {min_gb:.1f} GB)", flush=True)
                else:
                    tmp_ckpt = args.ckpt + ".tmp"
                    sd_to_save = compress_state_dict_int8(model.state_dict()) if args.quantize_ckpt else model.state_dict()
                    torch.save(
                        {
                            "model_state_dict": sd_to_save,
                            "quantized_int8": args.quantize_ckpt,
                            "vocab_size": tok.vocab_size,
                            "dim": 1024,
                            "num_layers": 16,
                            "val_ppl": val_ppl,
                            "total_steps": total_steps,
                        },
                        tmp_ckpt,
                    )
                    os.replace(tmp_ckpt, args.ckpt)

            entry = {
                "step": step,
                "total_steps": total_steps,
                "train_loss": round(avg_loss, 4),
                "val_ppl": val_ppl,
                "best_ppl": best_ppl,
                "tokens_per_sec": round(tps, 1),
            }
            history.append(entry)
            print(
                f"[step {step:5d}/{args.steps}] loss={avg_loss:.4f} | val_ppl={val_ppl:.2f} | best={best_ppl:.2f} | {tps:.1f} tok/s",
                flush=True,
            )

            os.makedirs("benchmark_results", exist_ok=True)
            with open("benchmark_results/holographic_1b_overnight.json", "w") as f:
                json.dump({"best_ppl": best_ppl, "history": history}, f, indent=2)

            if val_ppl <= args.target_ppl:
                print(f"[✓] Target PPL {args.target_ppl} reached (val_ppl={val_ppl:.2f}). Stopping cleanly.", flush=True)
                break


if __name__ == "__main__":
    main()
