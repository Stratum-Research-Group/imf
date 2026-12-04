"""
Interactive Chat & Serving CLI for Holographic LLMs (HolographicLMFast & HolographicMoELM).

Supports single-prompt generation (--prompt) or interactive chat loop, and
transparently loads both standard bf16/fp32 and int8-compressed checkpoints.
"""

import argparse
import os
import torch

from imf.holographic_complex_e8_plq import decompress_state_dict_int8
from imf.holographic_tokenizer import HolographicByteBPETokenizer
from imf.models.holographic_lm import HolographicLMFast, HolographicMoELM


def load_holographic_model(model_name: str, ckpt_path: str | None, device: str):
    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_2048.json")
    if model_name == "fast-57m":
        path = ckpt_path or "checkpoints/holographic_fast_multidomain.pt"
        model = HolographicLMFast(vocab_size=tok.vocab_size, dim=640, num_layers=8, top_k=32).to(device)
    elif model_name == "moe-1b":
        path = ckpt_path or "checkpoints/holographic_moe_1b_leech.pt"
        model = HolographicMoELM(
            vocab_size=tok.vocab_size,
            dim=1024,
            num_layers=16,
            hidden_dim=1248,
            num_experts=16,
            top_k_experts=2,
            top_k_lit=32,
        ).to(dtype=torch.bfloat16, device=device)
    else:
        raise ValueError(f"Unknown model {model_name}")

    if os.path.exists(path):
        ckpt = torch.load(path, map_location=device, weights_only=True)
        sd = ckpt["model_state_dict"]
        if ckpt.get("quantized_int8"):
            sd = decompress_state_dict_int8(sd)
        model.load_state_dict(sd, strict=False)
        print(f"[Loaded] {model_name} from {path} (val_ppl={ckpt.get('val_ppl')})")
    else:
        print(f"[Warn] Checkpoint {path} not found; running randomly initialized {model_name}")

    model.eval()
    return model, tok


def generate_reply(model, tok: HolographicByteBPETokenizer, prompt: str, max_tokens: int, temperature: float, device: str) -> str:
    formatted = f"### Instruction:\n{prompt.strip()}\n### Response:\n"
    ids = torch.tensor([tok.encode(formatted)], dtype=torch.long, device=device)
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
        out = model.generate(ids, max_new_tokens=max_tokens, temperature=temperature, top_k=20)
    return tok.decode(out[0, ids.shape[1] :].tolist(), skip_special_tokens=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["fast-57m", "moe-1b"], default="fast-57m")
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--prompt", default=None, help="Single prompt mode; omit for interactive chat")
    ap.add_argument("--max-tokens", type=int, default=96)
    ap.add_argument("--temperature", type=float, default=0.6)
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, tok = load_holographic_model(args.model, args.ckpt, device)

    if args.prompt:
        print(generate_reply(model, tok, args.prompt, args.max_tokens, args.temperature, device))
        return

    print("Holographic Chat ready (type 'exit' to quit).")
    while True:
        try:
            user_in = input("\nYou> ").strip()
        except EOFError:
            break
        if user_in.lower() in {"exit", "quit"}:
            break
        if not user_in:
            continue
        reply = generate_reply(model, tok, user_in, args.max_tokens, args.temperature, device)
        print(f"Holo> {reply}")


if __name__ == "__main__":
    main()
