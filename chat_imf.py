"""
chat_imf.py
Interactive Streaming Chat CLI powered by IMF (Interaction Model Foundations)
Multi-Head SAVG recurrent state with O(1) step inference.

Usage:
    uv run python chat_imf.py [--checkpoint checkpoints/imf_bpe.pt] [--temp 0.8]
"""

import argparse
import sys
import time
from pathlib import Path
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.bpe_tokenizer import BPETokenizer
from imf.code_bpe_tokenizer import CodeBPETokenizer

_TRAIN_DIR = str(Path(__file__).resolve().parent / "scripts" / "training")
if _TRAIN_DIR not in sys.path:
    sys.path.insert(0, _TRAIN_DIR)
from train_imf_corpus import IMFMultiHeadLM, CharTokenizer


def _sample_next_token(
    raw_logits: torch.Tensor,
    temperature: float,
    top_k: int,
    top_p: float,
    rep_penalty: float,
    seen_toks: set[int],
) -> int:
    logits = raw_logits.clone().float()
    if rep_penalty != 1.0 and seen_toks:
        for tid in seen_toks:
            if 0 <= tid < logits.numel():
                logits[tid] = logits[tid] / rep_penalty if logits[tid] > 0 else logits[tid] * rep_penalty
    if temperature <= 0.0:
        return int(torch.argmax(logits).item())
    logits = logits / max(temperature, 1e-5)
    if top_k > 0:
        v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
        logits[logits < v[-1]] = -float("Inf")
    if 0.0 < top_p < 1.0:
        sorted_logits, sorted_idx = torch.sort(logits, descending=True)
        cum_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
        remove = cum_probs > top_p
        remove[..., 1:] = remove[..., :-1].clone()
        remove[..., 0] = False
        logits[sorted_idx[remove]] = -float("Inf")
    probs = F.softmax(logits, dim=-1)
    return int(torch.multinomial(probs, num_samples=1).item())


def _decode_single_token(tokenizer, tok_id: int) -> str:
    if isinstance(tokenizer, BPETokenizer):
        return tokenizer.decode([tok_id], strip=False)
    if hasattr(tokenizer, "decode"):
        return tokenizer.decode([tok_id])
    return tokenizer.idx2char.get(tok_id, "")


def stream_generate(
    model: nn.Module,
    tokenizer,
    prompt: str,
    max_new_tokens: int = 150,
    temperature: float = 0.7,
    top_k: int = 40,
    top_p: float = 0.9,
    device: torch.device = torch.device("cpu"),
    int8_state: bool = False,
    mor_exit_thresh: float = 0.0,
    rep_penalty: float = 1.0,
    state_quant: str = "none",
):
    """
    Stream tokens to stdout in real time.
    Supports both recurrent O(1) step generation and autoregressive sequence forward passes.
    """
    model.eval()
    if hasattr(tokenizer, "encode"):
        input_ids = tokenizer.encode(prompt)
    else:
        input_ids = [tokenizer.char2idx.get(c, 0) for c in prompt]

    if not input_ids:
        input_ids = [0]

    sys.stdout.write(prompt)
    sys.stdout.flush()

    # Check if model supports streaming recurrent state
    if hasattr(model, "init_streaming_states") and hasattr(model, "generate_step"):
        import inspect
        from imf.packed_recurrent_state import count_state_tree_nbytes

        eff_q = state_quant if state_quant not in ("none", "", None) else ("int8" if int8_state else "none")
        init_sig = inspect.signature(model.init_streaming_states)
        if "state_quant" in init_sig.parameters and eff_q != "none":
            states = model.init_streaming_states(batch_size=1, device=device, state_quant=eff_q)
        else:
            states = model.init_streaming_states(batch_size=1, device=device)
        with torch.inference_mode():
            for tok_id in input_ids[:-1]:
                tok_tensor = torch.tensor([tok_id], device=device)
                if eff_q != "none" and "state_quant" in inspect.signature(model.generate_step).parameters:
                    _, states = model.generate_step(tok_tensor, states, state_quant=eff_q)
                else:
                    _, states = model.generate_step(tok_tensor, states)

            curr_tok = torch.tensor([input_ids[-1]], device=device)
            generated_count = 0
            t_start = time.perf_counter()

            seen_toks = set(input_ids)
            gen_ids: list[int] = []
            printed_len = 0
            for _ in range(max_new_tokens):
                if state_quant not in ("none", "", None):
                    logits, states = model.generate_step(curr_tok, states, int8_state=int8_state, mor_exit_thresh=mor_exit_thresh, state_quant=state_quant)
                else:
                    logits, states = model.generate_step(curr_tok, states, int8_state=int8_state, mor_exit_thresh=mor_exit_thresh)
                next_tok_id = _sample_next_token(logits[0], temperature, top_k, top_p, rep_penalty, seen_toks)
                seen_toks.add(next_tok_id)
                gen_ids.append(next_tok_id)
                if isinstance(tokenizer, CodeBPETokenizer):
                    full_dec = tokenizer.decode(gen_ids).rstrip("\ufffd")
                    token_str = full_dec[printed_len:]
                    printed_len = len(full_dec)
                else:
                    token_str = _decode_single_token(tokenizer, next_tok_id)

                sys.stdout.write(token_str)
                sys.stdout.flush()

                curr_tok = torch.tensor([next_tok_id], device=device)
                generated_count += 1

                if hasattr(tokenizer, "eos_id") and next_tok_id == tokenizer.eos_id:
                    break

            elapsed = time.perf_counter() - t_start
            tok_per_sec = generated_count / max(elapsed, 1e-5)
            st_kib = count_state_tree_nbytes(states) / 1024.0
            exit_info = f", early_exits={model.last_early_exits}" if (mor_exit_thresh > 0 and hasattr(model, "last_early_exits")) else ""
            print(f"\n\n[INFO] Generated {generated_count} tokens in {elapsed:.3f}s ({tok_per_sec:.1f} tok/s, O(1) state={st_kib:.1f} KiB [{eff_q}]{exit_info})")
    else:
        # Autoregressive forward path (e.g. IMFOmniLM)
        tokens_tensor = torch.tensor([input_ids], device=device)
        generated_count = 0
        t_start = time.perf_counter()

        seen_toks = set(input_ids)
        with torch.inference_mode():
            for _ in range(max_new_tokens):
                logits = model(tokens_tensor)  # [1, T, vocab_size]
                next_tok_id = _sample_next_token(logits[0, -1, :], temperature, top_k, top_p, rep_penalty, seen_toks)
                seen_toks.add(next_tok_id)
                token_str = _decode_single_token(tokenizer, next_tok_id)

                sys.stdout.write(token_str)
                sys.stdout.flush()

                tokens_tensor = torch.cat([tokens_tensor, torch.tensor([[next_tok_id]], device=device)], dim=1)
                generated_count += 1

                if hasattr(tokenizer, "eos_id") and next_tok_id == tokenizer.eos_id:
                    break

            elapsed = time.perf_counter() - t_start
            tok_per_sec = generated_count / max(elapsed, 1e-5)
            print(f"\n\n[INFO] Generated {generated_count} tokens in {elapsed:.3f}s ({tok_per_sec:.1f} tok/s, IMF-OmniBlock forward)")


def main():
    parser = argparse.ArgumentParser(description="Interactive IMF Multi-Head SAVG Chat CLI")
    parser.add_argument("--checkpoint", type=str, default="checkpoints/imf_model.pt", help="Path to trained checkpoint")
    parser.add_argument("--temperature", type=float, default=0.75, help="Sampling temperature")
    parser.add_argument("--top_k", type=int, default=30, help="Top-k filtering")
    parser.add_argument("--top_p", type=float, default=0.9, help="Nucleus (top-p) probability threshold (1.0 disables)")
    parser.add_argument("--cot", action="store_true", help="Enable Bidirectional Chain-of-Thought (CoT) cut reasoning mode")
    parser.add_argument("--max_tokens", type=int, default=120, help="Max tokens to generate per turn")
    parser.add_argument("--prompt", type=str, default="", help="Single prompt generation mode")
    parser.add_argument("--int8_state", action="store_true", help="Use INT8-quantized recurrent state during streaming step()")
    parser.add_argument("--state_quant", type=str, default="none", choices=["none", "int8", "int4", "fp8"], help="Recurrent state quantization mode")
    parser.add_argument("--int4_weights", action="store_true", help="Convert nn.Linear weights to group-wise Int4Linear")
    parser.add_argument("--safetensors", type=str, default="", help="Optional .safetensors weights file (supports direct int4 loading)")
    parser.add_argument("--rep_penalty", type=float, default=1.15, help="Repetition penalty (>1.0 discourages repeats)")
    parser.add_argument("--compile", action="store_true", help="Compile model.generate_step with torch.compile(mode='default')")
    parser.add_argument("--mor_exit_thresh", type=float, default=0.0, help="Early-exit gate threshold for MoR streaming inference")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ckpt_path = Path(args.checkpoint)
    if ckpt_path.exists():
        print(f"[*] Loading trained IMF checkpoint from {ckpt_path}...")
        if ckpt_path.suffix in (".imf", ".weft"):
            from imf.mor_weft_bridge import load_mor_from_imf, load_mor_from_weft
            model, cfg = (load_mor_from_weft(ckpt_path, device=device) if ckpt_path.suffix == ".weft" else load_mor_from_imf(ckpt_path, device=device))
            ckpt = {"model_state": model.state_dict(), **cfg}
        else:
            ckpt = torch.load(ckpt_path, map_location=device)
        if "val_ppl" in ckpt or "train_loss" in ckpt:
            print(f"[*] Checkpoint metrics: train_loss={ckpt.get('train_loss', 'n/a')}, val_ppl={ckpt.get('val_ppl', 'n/a')}"
                  + (f", pca_eff_rank={ckpt['pca_effective_rank']:.2f}" if "pca_effective_rank" in ckpt else "")
                  + (f", mor_gates={[round(g, 3) for g in ckpt['mor_gate_means']]}" if ckpt.get("mor_gate_means") else ""))
        vocab_size = ckpt.get("vocab_size", 65)
        d_model = ckpt.get("d_model", 128)
        num_heads = ckpt.get("num_heads", 4)
        n_layers = ckpt.get("n_layers", 3)
        print(f"[*] Model config: {n_layers}L x {ckpt.get('mor_recursions', 1)} MoR, d_model={d_model}, heads={num_heads}, cross_layer_kv={'cross_kv_mix' in ckpt.get('model_state', {})}")
        preset = ckpt.get("preset", "decayotton_orthoplex")
        # Check if checkpoint is an IMFOmniLM checkpoint
        if "model_state_dict" in ckpt:
            from train_omni_lm import IMFOmniLM
            model = IMFOmniLM(
                vocab_size=vocab_size,
                d_model=d_model,
                num_heads=num_heads,
                n_layers=n_layers,
                polytope_dim=10,
                conv_rank=32,
                conv_window=6,
                use_triton_ssm=False,
            ).to(device)
            model.load_state_dict(ckpt["model_state_dict"])
            tokenizer_path = Path("data/tinystories_bpe.json")
            tokenizer = BPETokenizer.load(tokenizer_path) if tokenizer_path.exists() else None
        else:
            use_higher_arity = any("arity_binding" in k for k in ckpt["model_state"].keys())
            use_continuous_simplex = any("continuous_binding" in k for k in ckpt["model_state"].keys())
            # Automatically count projection branches in arity_binding
            arity_projs = [k for k in ckpt["model_state"].keys() if "blocks.0.arity_binding.projections." in k]
            arity = len(arity_projs) if arity_projs else (3 if use_higher_arity else 3)

            is_imf_multihead = (
                "per_token_gamma" in ckpt
                or "erase" in ckpt
                or any(k.startswith("blocks.0.savg.") for k in ckpt["model_state"].keys())
            )
            if not is_imf_multihead and ("ScaledIMFDecoderLM" in str(ckpt.get("arch", "")) or n_layers >= 6 or use_higher_arity or use_continuous_simplex):
                from train_scaled_imf import ScaledIMFDecoderLM
                model = ScaledIMFDecoderLM(
                    vocab_size=vocab_size,
                    d_model=d_model,
                    num_heads=num_heads,
                    n_layers=n_layers,
                    preset=preset,
                    use_higher_arity=use_higher_arity,
                    use_continuous_simplex=use_continuous_simplex,
                    arity=arity,
                ).to(device)
            else:
                model = IMFMultiHeadLM(vocab_size=vocab_size, d_model=d_model, num_heads=num_heads, n_layers=n_layers, preset=preset,
                                       per_token_gamma=ckpt.get("per_token_gamma", False), erase=ckpt.get("erase", False),
                                       mor_recursions=ckpt.get("mor_recursions", 1),
                                       cross_layer_kv=ckpt.get("cross_layer_kv", "cross_kv_mix" in ckpt["model_state"]),
                                       causal_conv=ckpt.get("causal_conv", False),
                                       conv_kernel_size=ckpt.get("conv_kernel_size", 4),
                                       swiglu=ckpt.get("swiglu", False),
                                       rmsnorm=ckpt.get("rmsnorm", False),
                                       qk_norm=ckpt.get("qk_norm", False),
                                       recursion_embed=ckpt.get("recursion_embed", False),
                                       layerscale_init=ckpt.get("layerscale_init", 0.0),
                                       tie_embeddings=ckpt.get("tie_embeddings", True),
                                       rope=ckpt.get("rope", False),
                                       mtp_steps=ckpt.get("mtp_steps", 1),
                                       out_gate=ckpt.get("out_gate", False),
                                       v_residual=ckpt.get("v_residual", "v_res_alpha" in ckpt["model_state"]),
                                       wy_chunked=ckpt.get("wy_chunked", False),
                                       decoupled_write=ckpt.get("decoupled_write", any("write_head" in k for k in ckpt["model_state"])),
                                       cayley_heads=ckpt.get("cayley_heads", 0),
                                       cayley_d_head=ckpt.get("cayley_d_head", 8),
                                       cayley_every=ckpt.get("cayley_every", 1),
                                       local_attn_window=ckpt.get("local_attn_window", 0),
                                       local_attn_heads=ckpt.get("local_attn_heads", 0),
                                       local_attn_every=ckpt.get("local_attn_every", 1)).to(device)
            state_dict = ckpt["model_state"]
            st_file = args.safetensors if getattr(args, "safetensors", "") else (args.checkpoint if args.checkpoint.endswith(".safetensors") else "")
            raw_st = None
            if st_file:
                from safetensors.torch import load_file
                raw_st = load_file(st_file)
                state_dict = {}
                for k, v in raw_st.items():
                    if k.endswith((".__scale__", ".__shape__", ".__group_size__")):
                        continue
                    sk = f"{k}.__scale__"
                    shk = f"{k}.__shape__"
                    gsk = f"{k}.__group_size__"
                    if shk in raw_st:
                        shape = tuple(int(x) for x in raw_st[shk].tolist())
                        gs = int(raw_st[gsk][0].item()) if gsk in raw_st else 32
                        hi = ((v >> 4) & 0x0F).to(torch.int8) - 8
                        lo = (v & 0x0F).to(torch.int8) - 8
                        q = torch.stack([hi, lo], dim=-1).reshape(-1)
                        groups = q.view(-1, gs).float()
                        deq = (groups * raw_st[sk].unsqueeze(1)).reshape(-1)
                        numel = 1
                        for d in shape:
                            numel *= d
                        state_dict[k] = deq[:numel].reshape(shape)
                    elif sk in raw_st:
                        state_dict[k] = v.float() * raw_st[sk]
                    else:
                        state_dict[k] = v
            model.load_state_dict(state_dict)
            if getattr(args, "int4_weights", False):
                from imf.int4_linear import Int4Linear
                for mpath, mod in list(model.named_modules()):
                    for cname, child in list(mod.named_children()):
                        if isinstance(child, torch.nn.Linear) and child.weight.numel() >= 1024 and cname != "head":
                            fq_w = f"{mpath}.{cname}.weight" if mpath else f"{cname}.weight"
                            if raw_st is not None and f"{fq_w}.__shape__" in raw_st:
                                gs = int(raw_st[f"{fq_w}.__group_size__"][0].item()) if f"{fq_w}.__group_size__" in raw_st else 32
                                qlin = Int4Linear(child.in_features, child.out_features, group_size=gs, bias=child.bias is not None).to(device)
                                qlin.qweight.copy_(raw_st[fq_w].to(device))
                                qlin.scales.copy_(raw_st[f"{fq_w}.__scale__"].to(device))
                                if child.bias is not None and qlin.bias is not None:
                                    qlin.bias.data.copy_(child.bias.detach())
                                setattr(mod, cname, qlin)
                            else:
                                setattr(mod, cname, Int4Linear.from_linear(child, group_size=32))

            tokenizer_meta = ckpt.get("tokenizer_meta")
            if tokenizer_meta and tokenizer_meta.get("merges") is not None:
                vmap = tokenizer_meta["vocab"]
                is_code = tokenizer_meta.get("tokenizer_type") == "code" or ("<0x20>" in vmap)
                tok_cls = CodeBPETokenizer if is_code else BPETokenizer
                tokenizer = tok_cls(vocab=vmap, merges=tokenizer_meta["merges"])
            elif tokenizer_meta and tokenizer_meta.get("chars") is not None:
                tokenizer = CharTokenizer("".join(tokenizer_meta["chars"]))
            elif tokenizer_meta and tokenizer_meta.get("vocab") is not None:
                tokenizer = CharTokenizer("")
                tokenizer.char2idx = dict(tokenizer_meta["vocab"])
                tokenizer.idx2char = {v: k for k, v in tokenizer.char2idx.items()}
                tokenizer.vocab_size = len(tokenizer.char2idx)
            elif "chars" in ckpt:
                tokenizer = CharTokenizer("".join(ckpt["chars"]))
            else:
                data_file = Path("data/frontier_corpus/frontier_technical_corpus.txt")
                if data_file.exists():
                    raw_txt = data_file.read_text(encoding="utf-8")
                    tok_500k = CharTokenizer(raw_txt[:500000])
                    tokenizer = tok_500k if tok_500k.vocab_size == vocab_size else CharTokenizer(raw_txt)
                else:
                    tokenizer = None
    else:
        print("[*] No saved checkpoint found. Scaffolding pretrained weights on TinyShakespeare...")
        from train_imf_corpus import load_dataset
        tokenizer, train_data, _ = load_dataset()
        vocab_size = tokenizer.vocab_size
        d_model, num_heads, n_layers = 128, 4, 3
        model = IMFMultiHeadLM(vocab_size=vocab_size, d_model=d_model, num_heads=num_heads, n_layers=n_layers, preset="decayotton_orthoplex").to(device)
        # Quick warm-up training so outputs are sensible
        print("  [>] Quick calibration training (80 steps)...")
        opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
        model.train()
        from train_imf_corpus import get_batch
        for _ in range(80):
            x, y = get_batch(train_data, batch_size=16, seq_len=128, device=device)
            opt.zero_grad()
            loss = F.cross_entropy(model(x).view(-1, vocab_size), y.view(-1))
            loss.backward()
            opt.step()
        print("  [+] Model ready.")

    print("\n" + "=" * 65)
    print("   IMF (Interaction Model Foundations) Streaming Terminal")
    print("   Polytope Virtual Grid: 10D Hendecaxennon / Decayotton")
    print("   Decoding Complexity   : O(1) constant state per step")
    print("=" * 65)

    if args.compile and hasattr(model, "generate_step"):
        model.generate_step = torch.compile(model.generate_step, mode="default")
    if args.prompt:
        print(f"\n[Prompt]: {args.prompt}")
        print("[Response]: ", end="", flush=True)
        stream_generate(model, tokenizer, args.prompt, max_new_tokens=args.max_tokens, temperature=args.temperature, top_k=args.top_k, top_p=args.top_p, device=device, int8_state=args.int8_state, mor_exit_thresh=args.mor_exit_thresh, rep_penalty=args.rep_penalty, state_quant=args.state_quant)
        return

    print("Type your prompt and press Enter. Type 'exit' or 'quit' to terminate.\n")
    while True:
        try:
            prompt = input("IMF > ").strip()
            if not prompt:
                continue
            if prompt.lower() in ["exit", "quit", "q"]:
                print("Exiting IMF CLI. Goodbye!")
                break

            print("IMF Response: ", end="", flush=True)
            stream_generate(
                model,
                tokenizer,
                prompt,
                max_new_tokens=args.max_tokens,
                temperature=args.temperature,
                top_k=args.top_k,
                top_p=args.top_p,
                device=device,
                int8_state=args.int8_state,
                mor_exit_thresh=args.mor_exit_thresh,
                rep_penalty=args.rep_penalty,
            )
            print()
        except KeyboardInterrupt:
            print("\nSession interrupted. Exiting.")
            break


if __name__ == "__main__":
    main()
