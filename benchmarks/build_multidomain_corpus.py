"""
STEM + Coding + Reasoning + Logic Multi-Domain Corpus Builder.

Streams and mixes 4 high-signal domains (zero TinyStories):
  - 35% FineWeb-Edu (HuggingFaceFW/fineweb-edu, sample-10BT) -> STEM & science explanations
  - 30% OpenWebMath (open-web-math/open-web-math) -> mathematical proofs, logic, & reasoning
  - 20% Coding & Systems (iamtarun/python_code_instructions_18k_alpaca + frontier_technical_corpus + code_alpaca + mbpp)
  - 15% Step-by-Step Reasoning & Instructions (gsm8k.json + alpaca_instructions_2k.json)

Saves train/val splits to checkpoints/multidomain_train_2048.pt and
checkpoints/multidomain_val_2048.pt.
"""

import argparse
import json
import os
import random
import time

import torch
from datasets import load_dataset

from imf.holographic_tokenizer import HolographicByteBPETokenizer


def _load_local_tech_and_reasoning() -> tuple[list[str], list[str]]:
    tech_docs: list[str] = []
    reason_docs: list[str] = []

    if os.path.exists("data/frontier_corpus/frontier_technical_corpus.txt"):
        with open("data/frontier_corpus/frontier_technical_corpus.txt", "r", errors="ignore") as f:
            raw = f.read()
        # Split into ~2KB chunks
        for i in range(0, len(raw), 2048):
            chunk = raw[i : i + 2048].strip()
            if len(chunk) > 100:
                tech_docs.append(chunk + "\n\n")

    if os.path.exists("data/expanded_corpus/code_alpaca_20k.json"):
        with open("data/expanded_corpus/code_alpaca_20k.json", "r") as f:
            for r in json.load(f):
                instr = r.get("instruction", "").strip()
                inp = r.get("input", "").strip()
                out = r.get("output", "").strip()
                if inp:
                    tech_docs.append(f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n")
                else:
                    tech_docs.append(f"### Instruction:\n{instr}\n### Response:\n{out}\n\n")

    if os.path.exists("data/expanded_corpus/mbpp.json"):
        with open("data/expanded_corpus/mbpp.json", "r") as f:
            for r in json.load(f):
                t, c = r.get("text", "").strip(), r.get("code", "").strip()
                if t and c:
                    tech_docs.append(f"### Instruction:\n{t}\n### Response:\n{c}\n\n")

    if os.path.exists("data/expanded_corpus/alpaca_instructions_2k.json"):
        with open("data/expanded_corpus/alpaca_instructions_2k.json", "r") as f:
            for r in json.load(f):
                instr = r.get("instruction", "").strip()
                inp = r.get("input", "").strip()
                out = r.get("output", "").strip()
                if inp:
                    reason_docs.append(f"### Instruction:\n{instr}\n### Input:\n{inp}\n### Response:\n{out}\n\n")
                else:
                    reason_docs.append(f"### Instruction:\n{instr}\n### Response:\n{out}\n\n")

    if os.path.exists("data/expanded_corpus/gsm8k.json"):
        with open("data/expanded_corpus/gsm8k.json", "r") as f:
            for r in json.load(f):
                q, a = r.get("question", "").strip(), r.get("answer", "").strip()
                if q and a:
                    reason_docs.append(f"### Question:\n{q}\n### Reasoning:\n{a}\n\n")

    random.Random(42).shuffle(tech_docs)
    random.Random(42).shuffle(reason_docs)
    return tech_docs, reason_docs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-tokens", type=int, default=25_000_000)
    ap.add_argument("--out-prefix", default="checkpoints/multidomain")
    args = ap.parse_args()

    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_2048.json")
    tech_docs, reason_docs = _load_local_tech_and_reasoning()

    fw_iter = iter(load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT", split="train", streaming=True))
    owm_iter = iter(load_dataset("open-web-math/open-web-math", split="train", streaming=True))
    py_iter = iter(load_dataset("iamtarun/python_code_instructions_18k_alpaca", split="train", streaming=True))

    budgets = {
        "fineweb": int(args.target_tokens * 0.35),
        "openwebmath": int(args.target_tokens * 0.30),
        "py_instruct": int(args.target_tokens * 0.10),
        "tech": int(args.target_tokens * 0.10),
        "reasoning": int(args.target_tokens * 0.15),
    }

    t0 = time.perf_counter()
    all_chunks: list[list[int]] = []

    def encode_stream(name: str, iterator, target: int, extractor):
        count = 0
        while count < target:
            try:
                item = next(iterator)
            except StopIteration:
                break
            txt = extractor(item)
            if not txt:
                continue
            ids = tok.encode(txt + "\n\n", add_eos=True)
            all_chunks.append(ids)
            count += len(ids)
        print(f"  [{name}] collected {count:,} tokens", flush=True)

    print(f"[Corpus] Building {args.target_tokens:,}-token STEM+Code+Logic corpus...", flush=True)
    encode_stream("fineweb-edu", fw_iter, budgets["fineweb"], lambda r: r.get("text", "")[:4096])
    encode_stream("open-web-math", owm_iter, budgets["openwebmath"], lambda r: r.get("text", "")[:4096])
    encode_stream(
        "python-instruct",
        py_iter,
        budgets["py_instruct"],
        lambda r: f"### Instruction:\n{r.get('instruction', '')}\n### Response:\n{r.get('output', '')}",
    )
    encode_stream("tech+code", iter(tech_docs), budgets["tech"], lambda s: s)
    encode_stream("instruct+gsm8k", iter(reason_docs), budgets["reasoning"], lambda s: s)

    random.Random(42).shuffle(all_chunks)
    flat_ids = [tid for doc in all_chunks for tid in doc]
    tensor = torch.tensor(flat_ids, dtype=torch.long)

    split = int(len(tensor) * 0.98)
    train_t, val_t = tensor[:split], tensor[split:]

    os.makedirs(os.path.dirname(args.out_prefix) or ".", exist_ok=True)
    train_path = f"{args.out_prefix}_train_2048.pt"
    val_path = f"{args.out_prefix}_val_2048.pt"
    torch.save(train_t, train_path)
    torch.save(val_t, val_path)

    elapsed = time.perf_counter() - t0
    print(f"[✓] Saved {len(train_t):,} train + {len(val_t):,} val tokens in {elapsed:.1f}s -> {train_path}", flush=True)


if __name__ == "__main__":
    main()
