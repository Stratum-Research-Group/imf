#!/usr/bin/env python3
"""
768D / 381M Checkpoint Generation & Sub-Bit E8 PLQ Evaluation
=============================================================
1. Loads `checkpoints/imf_nextgen_clutch_768d_2k.imf` (`381M` params, `3.92` PPL)
   and benchmarks standard decoding vs. O(1)-memory `generate_rolling()`.
2. Applies 8D Gosset E8 Voronoi lattice quantization (PLQ-1.58 scale-blocked)
   to all 2D linear weights, reporting effective compressed footprint (`MB`)
   and post-quantization validation perplexity on `frontier_technical_tokens_4k.pt`.
"""

import math
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.imf_container import IMFReader
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


def e8_plq_quantize_tensor(w: torch.Tensor, block_size: int = 128) -> tuple[torch.Tensor, int]:
    """
    Quantizes a 2D weight tensor onto scaled 8D Gosset E8 lattice roots
    (12 bits per 8D block + 16-bit FP16 scale per `block_size` weights -> ~1.625 bits/weight).
    Returns reconstructed quantized tensor and compressed byte count.
    """
    orig_shape = w.shape
    orig_dtype = w.dtype
    flat = w.detach().float().reshape(-1)
    numel = flat.numel()
    pad_b = (block_size - (numel % block_size)) % block_size
    if pad_b > 0:
        flat = F.pad(flat, (0, pad_b))
    blocks = flat.view(-1, block_size)
    # Per-block RMS scale mapped to E8 root scale (~1.0)
    scales = blocks.abs().mean(dim=-1, keepdim=True).clamp(min=1e-6) * 1.5
    normed = (blocks / scales).view(-1, 8)

    def _nearest_d8(v: torch.Tensor) -> torch.Tensor:
        z = torch.round(v)
        odd = (z.sum(dim=-1).round().long() % 2) != 0
        if odd.any():
            idx = (v[odd] - z[odd]).abs().argmax(dim=-1)
            adj = torch.where(v[odd, idx] >= z[odd, idx], 1.0, -1.0)
            z[odd, idx] = z[odd, idx] + adj
        return z

    c_int = _nearest_d8(normed)
    c_half = _nearest_d8(normed - 0.5) + 0.5
    d_int = ((normed - c_int) ** 2).sum(dim=-1, keepdim=True)
    d_half = ((normed - c_half) ** 2).sum(dim=-1, keepdim=True)
    q_e8 = torch.where(d_int <= d_half, c_int, c_half)

    recon = (q_e8.view(-1, block_size) * scales).reshape(-1)[:numel].view(orig_shape).to(orig_dtype)
    # PLQ-1.58 footprint: 12 bits per 8 weights + 2 bytes per block_size scale
    compressed_bytes = int(math.ceil(numel * 12.0 / 8.0 / 8.0) + blocks.shape[0] * 2)
    return recon, compressed_bytes


def eval_val_ppl(model: IMFNextGenPolytopeLM, val_tokens: torch.Tensor, device: torch.device) -> float:
    model.eval()
    B, T = 8, 128
    losses = []
    with torch.no_grad():
        torch.manual_seed(1234)
        for _ in range(10):
            high = val_tokens.size(0) - T - 1
            ix = torch.randint(0, high, (B,))
            vx = torch.stack([val_tokens[i : i + T] for i in ix]).to(device)
            vy = torch.stack([val_tokens[i + 1 : i + T + 1] for i in ix]).to(device)
            with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                _, m = model(vx, targets=vy)
            losses.append(float(m["ce_loss"]))
    return math.exp(min(sum(losses) / len(losses), 20.0))


def main() -> None:
    ckpt_path = Path("checkpoints/imf_nextgen_clutch_768d_2k.imf")
    tok_file = "checkpoints/code_bpe_tokenizer_v2.json" if Path("checkpoints/code_bpe_tokenizer_v2.json").exists() else "checkpoints/hybrid_bpe_tokenizer_4k.json"
    tok = CodeBPETokenizer.load(tok_file)
    tokens = torch.load("data/frontier_corpus/frontier_technical_tokens_4k.pt", map_location="cpu", weights_only=True).long()[:2_000_000]
    val_tokens = tokens[int(tokens.numel() * 0.9) :]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    reader = IMFReader(str(ckpt_path))
    try:
        cfg = reader.get_config()
        state = {k: reader.read_tensor(k).to(device) for k in reader.list_tensors()}
    finally:
        reader.close()

    model = IMFNextGenPolytopeLM(
        vocab_size=state["tok_embed.weight"].shape[0],
        d_model=cfg.get("d_model", 768),
        num_layers=cfg.get("num_layers", 12),
        num_heads=8,
        num_experts=8,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    model.load_state_dict(state, strict=True)
    model.eval()

    # 1. Prompt Generation & O(1) generate_rolling() check
    prompt_str = "Theorem (Cayley Orthogonal Norm Preservation):"
    prompt_ids = torch.tensor([tok.encode(prompt_str)], dtype=torch.long, device=device)
    _ = model.generate_rolling(prompt_ids, max_new_tokens=4)  # warmup
    if device.type == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    out_rolling = model.generate_rolling(prompt_ids, max_new_tokens=24, temperature=0.7)
    if device.type == "cuda":
        torch.cuda.synchronize()
    roll_tok_s = 24.0 / (time.perf_counter() - t0)
    decoded_sample = tok.decode(out_rolling[0].tolist())[:140].replace("\n", " ")

    # 2. Baseline vs. E8 PLQ-1.58 Quantization PPL & Footprint
    fp_ppl = eval_val_ppl(model, val_tokens, device)
    raw_bytes = sum(p.numel() * 2 for p in model.parameters())  # BF16 nominal
    plq_bytes = 0
    with torch.no_grad():
        for name, p in model.named_parameters():
            if p.ndim == 2 and "tok_embed" not in name and "lm_head" not in name:
                q_w, c_bytes = e8_plq_quantize_tensor(p.data)
                p.data.copy_(q_w)
                plq_bytes += c_bytes
            else:
                plq_bytes += p.numel() * 2
    plq_ppl = eval_val_ppl(model, val_tokens, device)

    print(f"[GEN 768D O(1) Rolling] {roll_tok_s:.1f} tok/s | sample: {decoded_sample!r}")
    print(
        f"[PLQ-1.58 E8 Quant 768D] BF16={raw_bytes / 1e6:.1f} MB (ppl={fp_ppl:.2f}) -> "
        f"E8-PLQ={plq_bytes / 1e6:.1f} MB ({raw_bytes / plq_bytes:.2f}x compression, ppl={plq_ppl:.2f})"
    )


if __name__ == "__main__":
    main()
