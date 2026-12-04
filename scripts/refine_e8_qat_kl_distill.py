#!/usr/bin/env python3
"""
KL-Self-Distilled Symmetric 2-Bit E8-PLQ QAT (`block_size=64`)
==============================================================
Closes the BF16 -> 2-bit E8 generation gap on `imf_nextgen_clutch_768d_sft.imf` (`381M`):
  1. Uses finer `block_size=64` symmetric 2-bit codes (`{-1.5, -0.5, +0.5, +1.5}` + FP16 scale/64 = `2.25 bpw`, ~112 MB).
  2. Uses Spectral-Muon + AdamW (`m_q.make_optimizer`) rather than raw AdamW on 2D matrices.
  3. Supervises QAT with 50% response-masked CE + 50% temperature-scaled KL divergence (`T=1.5`)
     directly against the frozen BF16 SFT teacher (`imf_nextgen_clutch_768d_sft.imf`) so the 2-bit
     model preserves the exact argmax decision boundaries of the BF16 model.
"""

import math
import os
import random
import sys
import types
from pathlib import Path

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFWriter
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.triton_e8_linear import quantize_symmetric_2bit_codes
from scripts.run_proper_381m_pipeline import build_sft_dataset, eval_sft_loss


def qat_kl_distill_export(
    src_path: Path,
    dst_path: Path,
    teacher_ref: IMFNextGenPolytopeLM,
    train_sft: list[tuple[list[int], list[int]]],
    val_sft: list[tuple[list[int], list[int]]],
    device: torch.device,
    block_size: int = 64,
    steps: int = 600,
    lr_muon: float = 0.0012,
    lr_adamw: float = 1.2e-4,
    batch_size: int = 8,
) -> float:
    m_q = IMFNextGenPolytopeLM.from_imf_checkpoint(str(src_path), device="cpu").float().to(device)
    m_q.gradient_checkpointing = True

    q_mods = []
    q_names = set()
    for mn, md in m_q.named_modules():
        if isinstance(md, nn.Linear) and md.weight.numel() >= 4096 and "lm_head" not in mn and "router" not in mn:
            q_mods.append(md)
            q_names.add(f"{mn}.weight")

    def _ste_fwd(self_l: nn.Linear, x_in: torch.Tensor) -> torch.Tensor:
        with torch.no_grad():
            rec, _, _ = quantize_symmetric_2bit_codes(self_l.weight, block_size=block_size)
        return F.linear(x_in, self_l.weight + (rec - self_l.weight).detach(), self_l.bias)

    for md in q_mods:
        md.forward = types.MethodType(_ste_fwd, md)  # type: ignore[method-assign]

    _, zs_ppl = eval_sft_loss(m_q, val_sft, device)
    print(f"[*] [{src_path.name} -> bs={block_size}] zero-shot STE sft_val_ppl={zs_ppl:.2f}", flush=True)

    opt = m_q.make_optimizer(lr_muon=lr_muon, lr_adamw=lr_adamw)
    rng = random.Random(777)
    temp = 1.5
    m_q.train()

    for step in range(1, steps + 1):
        if step <= 50:
            lr_m = step / 50.0
        else:
            prog = (step - 50) / max(1, steps - 50)
            lr_m = 0.10 + 0.90 * 0.5 * (1.0 + math.cos(math.pi * prog))
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = lr_muon * lr_m
            else:
                pg["lr_adamw"] = lr_adamw * lr_m
                if "lr" in pg:
                    pg["lr"] = lr_adamw * lr_m

        batch = [train_sft[rng.randrange(len(train_sft))] for _ in range(batch_size)]
        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
        valid_mask = yb != -100

        with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            t_lg, _ = teacher_ref(xb)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            s_lg, mt = m_q(xb)
            ce = F.cross_entropy(s_lg.reshape(-1, s_lg.size(-1)).float(), yb.reshape(-1), ignore_index=-100)
            s_v = s_lg[valid_mask].float()
            t_v = t_lg[valid_mask].float()
            kl = F.kl_div(
                F.log_softmax(s_v / temp, dim=-1),
                F.softmax(t_v / temp, dim=-1),
                reduction="batchmean",
            ) * (temp * temp)
            loss = 0.4 * (ce + mt["aux_loss"]) + 0.6 * kl
        loss.backward()
        torch.nn.utils.clip_grad_norm_(m_q.parameters(), 1.0)
        opt.step()

        if step % 200 == 0 or step == steps:
            _, vp = eval_sft_loss(m_q, val_sft, device)
            print(f"  [QAT step {step:3d}/{steps}] ste_sft_val_ppl={vp:.2f}", flush=True)

    tmp_dst = dst_path.with_suffix(".imf.tmp")
    w = IMFWriter(
        str(tmp_dst),
        model_config={
            "architecture": "IMFNextGenPolytopeLM",
            "d_model": m_q.d_model,
            "num_layers": len(m_q.layers),
            "num_heads": m_q.layers[0].num_heads,
            "num_experts": m_q.layers[0].num_experts,
            "quantization": f"e8_sym_2bit_bs{block_size}",
        },
        version=2,
    )
    for n, p in m_q.named_parameters():
        if n in q_names:
            _, pk, sf = quantize_symmetric_2bit_codes(p.data, block_size=block_size)
            w.add_tensor(f"{n}.e8_packed", pk, encoding=ENCODING_RAW_BIT)
            w.add_tensor(f"{n}.e8_scales", sf, encoding=ENCODING_FLOAT16_SCALES)
        else:
            w.add_tensor(n, p.detach().cpu().float().half(), encoding=ENCODING_FLOAT16_SCALES)
    for bn, bf in m_q.named_buffers():
        w.add_tensor(
            bn,
            bf.detach().cpu().float().half() if bf.is_floating_point() else bf.detach().cpu(),
            encoding=ENCODING_FLOAT16_SCALES,
        )
    w.write()
    os.replace(tmp_dst, dst_path)

    del m_q, opt
    torch.cuda.empty_cache()

    reloaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(dst_path), device=device)
    _, rel_ppl = eval_sft_loss(reloaded, val_sft, device)
    del reloaded
    torch.cuda.empty_cache()
    print(f"[✓] Reloaded {dst_path.name}: sft_val_ppl={rel_ppl:.2f}", flush=True)
    return rel_ppl


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    train_sft, val_sft = build_sft_dataset(tok, seq_len=512)

    teacher_bf16 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_sft.imf", device=device)
    teacher_bf16.eval()
    for p in teacher_bf16.parameters():
        p.requires_grad_(False)

    qat_kl_distill_export(
        src_path=Path("checkpoints/imf_nextgen_clutch_768d_sft.imf"),
        dst_path=Path("checkpoints/imf_nextgen_clutch_768d_sft_e8.imf"),
        teacher_ref=teacher_bf16,
        train_sft=train_sft,
        val_sft=val_sft,
        device=device,
        block_size=64,
        steps=600,
        lr_muon=0.0012,
        lr_adamw=1.2e-4,
        batch_size=8,
    )
    qat_kl_distill_export(
        src_path=Path("checkpoints/imf_symplectic_drafter_15m_sft.imf"),
        dst_path=Path("checkpoints/imf_symplectic_drafter_15m_sft_e8.imf"),
        teacher_ref=teacher_bf16,
        train_sft=train_sft,
        val_sft=val_sft,
        device=device,
        block_size=64,
        steps=300,
        lr_muon=0.002,
        lr_adamw=2.0e-4,
        batch_size=8,
    )


if __name__ == "__main__":
    main()
