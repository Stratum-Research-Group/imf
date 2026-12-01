"""Distill / Quantize an open-weight HuggingFace model into .imf v2 (E8 PLQ)."""
import argparse
import os
import torch
from imf.imf_container import IMFWriter


def main() -> None:
    ap = argparse.ArgumentParser(description="Distill open-weight HF model to .imf v2")
    ap.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--out", default="checkpoints/imf_distilled_frontier.imf")
    args = ap.parse_args()

    from transformers import AutoModelForCausalLM

    print(f"[*] Loading {args.model}...")
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16, device_map="cpu")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    writer = IMFWriter(args.out, version=2)
    for name, param in model.state_dict().items():
        writer.add_tensor(name, param.detach().cpu())
    writer.finalize()
    print(f"[+] Saved .imf v2 frontier container: {args.out}")


if __name__ == "__main__":
    main()
