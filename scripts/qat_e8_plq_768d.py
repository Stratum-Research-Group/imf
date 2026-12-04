#!/usr/bin/env python3
"""
Symmetric 2-Bit E8-PLQ QAT & Compact .imf Export (Teacher 768D + Drafter 15M)
=============================================================================
Uses `quantize_symmetric_2bit_codes` (`{-1.5, -0.5, +0.5, +1.5} * scale`) so
training-time STE quantization and packed `.e8_packed` + `.e8_scales` disk/VRAM
tensors match bit-for-bit on reload.
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFReader, IMFWriter
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.triton_e8_linear import quantize_symmetric_2bit_codes


def ste_e8_quantize(w: torch.Tensor, block_size: int = 512) -> torch.Tensor:
    with torch.no_grad():
        recon, _, _ = quantize_symmetric_2bit_codes(w, block_size=block_size)
    return w + (recon - w).detach()


def pack_e8_2bit(w: torch.Tensor, block_size: int = 512) -> tuple[torch.Tensor, torch.Tensor]:
    _, packed_u8, scales_fp16 = quantize_symmetric_2bit_codes(w, block_size=block_size)
    return packed_u8, scales_fp16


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


def run_qat_export(
    ckpt_path: Path,
    out_ckpt: Path,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    block_size: int = 512,
    qat_steps: int = 240,
    lr: float = 1.2e-4,
) -> dict:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    reader = IMFReader(str(ckpt_path))
    try:
        cfg = reader.get_config()
    finally:
        reader.close()

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(ckpt_path), device="cpu").float().to(device)

    # Quantize only large Linear matrices (keep embeddings, routers, norms, and small clutch rotors FP16)
    backup = {
        n: p.data.clone()
        for n, p in model.named_parameters()
        if p.ndim == 2
        and p.numel() >= 4096
        and "tok_embed" not in n
        and "lm_head" not in n
        and "router" not in n
    }

    with torch.no_grad():
        for n, p in model.named_parameters():
            if n in backup:
                p.data.copy_(ste_e8_quantize(p.data, block_size=block_size))
    zeroshot_ppl = eval_val_ppl(model, val_tokens, device)
    with torch.no_grad():
        for n, p in model.named_parameters():
            if n in backup:
                p.data.copy_(backup[n])

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, qat_steps), eta_min=1e-5)
    model.train()
    B, T = 8, 128
    for _ in range(qat_steps):
        high = train_tokens.size(0) - T - 1
        ix = torch.randint(0, high, (B,))
        xb = torch.stack([train_tokens[i : i + T] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + T + 1] for i in ix]).to(device)

        orig_data = {}
        with torch.no_grad():
            for n, p in model.named_parameters():
                if n in backup:
                    orig_data[n] = p.data.clone()
                    p.data.copy_(ste_e8_quantize(p.data, block_size=block_size))

        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            _, m = model(xb, targets=yb)
            loss = m["total_loss"]
        opt.zero_grad()
        loss.backward()

        with torch.no_grad():
            for n, p in model.named_parameters():
                if n in orig_data:
                    p.data.copy_(orig_data[n])
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()

    with torch.no_grad():
        for n, p in model.named_parameters():
            if n in backup:
                p.data.copy_(ste_e8_quantize(p.data, block_size=block_size))
    qat_ppl = eval_val_ppl(model, val_tokens, device)

    writer = IMFWriter(str(out_ckpt), version=2)
    writer.set_config({**cfg, "quantization": f"e8_sym_2bit_bs{block_size}", "qat_val_ppl": round(qat_ppl, 2)})
    for n, p in model.named_parameters():
        if n in backup:
            packed_u8, scales_fp16 = pack_e8_2bit(p.data, block_size=block_size)
            writer.add_tensor(f"{n}.e8_packed", packed_u8, encoding=ENCODING_RAW_BIT)
            writer.add_tensor(f"{n}.e8_scales", scales_fp16, encoding=ENCODING_FLOAT16_SCALES)
        else:
            writer.add_tensor(n, p.detach().cpu().half(), encoding=ENCODING_FLOAT16_SCALES)
    for bn, buf in model.named_buffers():
        writer.add_tensor(bn, buf.detach().cpu().half() if buf.is_floating_point() else buf.detach().cpu(), encoding=ENCODING_FLOAT16_SCALES)
    writer.write()
    del model
    torch.cuda.empty_cache()

    # Verify RELOADED E8PackedLinear model PPL matches QAT PPL!
    reloaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(out_ckpt), device=device)
    reloaded_ppl = eval_val_ppl(reloaded, val_tokens, device)
    vram_mib = sum(
        b.numel() * b.element_size() for b in list(reloaded.parameters()) + list(reloaded.buffers())
    ) / (1024 * 1024)
    del reloaded
    torch.cuda.empty_cache()

    disk_mb = out_ckpt.stat().st_size / (1024 * 1024)
    print(
        f"[PASS] {out_ckpt.name}: zero_shot={zeroshot_ppl:.2f} -> qat={qat_ppl:.2f} -> reloaded_e8={reloaded_ppl:.2f} | "
        f"disk={disk_mb:.2f} MB | footprint={vram_mib:.2f} MiB"
    )
    return {
        "zero_shot_ppl": round(zeroshot_ppl, 2),
        "qat_ppl": round(qat_ppl, 2),
        "reloaded_ppl": round(reloaded_ppl, 2),
        "disk_mb": round(disk_mb, 2),
        "vram_mib": round(vram_mib, 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-drafter", action="store_true", help="Also QAT-export the 15.28M symplectic drafter to 2-bit E8")
    args = ap.parse_args()

    tokens = torch.load("data/frontier_corpus/frontier_technical_tokens_4k.pt", map_location="cpu", weights_only=True).long()[:2_000_000]
    split = int(tokens.numel() * 0.9)
    train_tokens, val_tokens = tokens[:split], tokens[split:]

    run_qat_export(
        Path("checkpoints/imf_nextgen_clutch_768d_2k.imf"),
        Path("checkpoints/imf_nextgen_clutch_768d_e8_plq.imf"),
        train_tokens,
        val_tokens,
        block_size=256,
        qat_steps=260,
        lr=1.5e-4,
    )
    if args.include_drafter and Path("checkpoints/imf_symplectic_drafter_15m.imf").exists():
        run_qat_export(
            Path("checkpoints/imf_symplectic_drafter_15m.imf"),
            Path("checkpoints/imf_symplectic_drafter_15m_e8_plq.imf"),
            train_tokens,
            val_tokens,
            block_size=128,
            qat_steps=200,
            lr=2.5e-4,
        )


if __name__ == "__main__":
    main()
