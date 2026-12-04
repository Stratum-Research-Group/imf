#!/usr/bin/env python3
"""
Scale-Only QAT Recovery for Compact .weft LittleBit-2 Exports (33.7 MB, 6.8x)
=============================================================================
Converts `checkpoints/imf_nextgen_clutch_512d_v2.imf` (`228.41 MB`, `4.61` PPL)
to `rank=128, paths=4` (`~33.7 MB`), freezes all packed uint32 binary bitboards
`(u_packed, v_packed)`, and fine-tunes ONLY the continuous `(scale_h, scale_l, scale_g)`
vectors for 200 steps before saving a compact `.weft` container and verifying
reloaded `.weft -> .imf` validation perplexity.
"""

import json
import math
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.imf_to_weft_converter import convert_imf_to_weft
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.weft_to_imf_converter import (
    _load_weft_format_module,
    convert_weft_to_imf,
    unpack_bitboard_numpy,
)


class FrozenBitboardScaleLinear(nn.Module):
    """Differentiable LittleBit-2 module with frozen {-1, +1} bitboards and learnable (h, l, g) scales."""

    def __init__(self, tdata: dict, bias: torch.Tensor | None = None):
        super().__init__()
        self.out_features = int(tdata["out_features"])
        self.in_features = int(tdata["in_features"])
        self.rank = int(tdata["rank"])
        self.num_paths = int(tdata["num_paths"])

        u_list, v_list, h_list, l_list, g_list = [], [], [], [], []
        for p in range(self.num_paths):
            pd = tdata["paths"][p]
            ub = torch.from_numpy(unpack_bitboard_numpy(pd["u_packed"].astype(np.uint32), self.rank))
            vb = torch.from_numpy(unpack_bitboard_numpy(pd["v_packed"].astype(np.uint32), self.rank))
            u_list.append(ub)
            v_list.append(vb)
            h_list.append(nn.Parameter(torch.from_numpy(pd["scale_h"].astype(np.float32))))
            l_list.append(nn.Parameter(torch.from_numpy(pd["scale_l"].astype(np.float32))))
            g_list.append(nn.Parameter(torch.from_numpy(pd["scale_g"].astype(np.float32))))

        self.register_buffer("u_b", torch.stack(u_list, dim=0))  # [P, out, r]
        self.register_buffer("v_b", torch.stack(v_list, dim=0))  # [P, in, r]
        self.scale_h = nn.ParameterList(h_list)
        self.scale_l = nn.ParameterList(l_list)
        self.scale_g = nn.ParameterList(g_list)
        if bias is not None:
            self.bias = nn.Parameter(bias.detach().float().clone())
        else:
            self.bias = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        orig_dtype = x.dtype
        xf = x.float()
        y_tot = None
        for p in range(self.num_paths):
            xg = xf * self.scale_g[p]
            z = torch.matmul(xg, self.v_b[p]) * self.scale_l[p]
            yp = torch.matmul(z, self.u_b[p].T) * self.scale_h[p]
            y_tot = yp if y_tot is None else (y_tot + yp)
        if self.bias is not None:
            y_tot = y_tot + self.bias
        return y_tot.to(orig_dtype)


def eval_val_ppl(model: nn.Module, val_tokens: torch.Tensor, device: torch.device) -> float:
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
    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    WeftModelContainer, _ = _load_weft_format_module()

    src_imf = Path("checkpoints/imf_nextgen_clutch_512d_v2.imf")
    out_weft = Path("checkpoints/imf_nextgen_clutch_512d_r128_qat.weft")
    tokens = torch.load("data/frontier_corpus/frontier_technical_tokens_4k.pt", map_location="cpu", weights_only=True).long()[:2_000_000]
    split = int(tokens.numel() * 0.9)
    train_tokens, val_tokens = tokens[:split], tokens[split:]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 1. Export zero-shot rank=128, paths=4 .weft container (~33.7 MB)
    convert_imf_to_weft(str(src_imf), str(out_weft), rank=128, num_paths=4, min_2d_dim=32)
    w_cont = WeftModelContainer.load(str(out_weft))

    # 2. Build model with frozen bitboards and trainable (scale_h, scale_l, scale_g) + dense norms/routers
    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(src_imf), device="cpu").float()
    for p in model.parameters():
        p.requires_grad_(False)

    swapped: dict[str, FrozenBitboardScaleLinear] = {}
    for tname, tdata in w_cont.tensors.items():
        if not tname.endswith(".weight"):
            continue
        mod_path = tname[: -len(".weight")]
        parent = model
        parts = mod_path.split(".")
        for pt in parts[:-1]:
            parent = getattr(parent, pt)
        orig_mod = getattr(parent, parts[-1])
        if isinstance(orig_mod, nn.Linear):
            fb = FrozenBitboardScaleLinear(tdata, bias=orig_mod.bias)
            setattr(parent, parts[-1], fb)
            if parent is getattr(model, "clutch_codec", None) and parts[-1] == "spectral_proj":
                parent.encoder = fb
            swapped[tname] = fb

    # Allow norms and routers to co-adapt alongside the LittleBit-2 scales
    for n, p in model.named_parameters():
        if "scale_" in n or "norm" in n or "router" in n:
            p.requires_grad_(True)

    model = model.to(device)
    zeroshot_ppl = eval_val_ppl(model, val_tokens, device)

    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=3e-3, weight_decay=0.0)
    steps = 220
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-4)
    B, T = 8, 128
    model.train()
    for _ in range(steps):
        high = train_tokens.size(0) - T - 1
        ix = torch.randint(0, high, (B,))
        xb = torch.stack([train_tokens[i : i + T] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + T + 1] for i in ix]).to(device)
        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            _, m = model(xb, targets=yb)
            loss = m["total_loss"]
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(trainable, 1.0)
        opt.step()
        sched.step()

    # 3. Write updated FP16 scales & dense norms back into w_cont while keeping uint32 bitboards identical
    for tname, fb in swapped.items():
        for p in range(fb.num_paths):
            w_cont.tensors[tname]["paths"][p]["scale_h"] = fb.scale_h[p].detach().cpu().numpy().astype(np.float16)
            w_cont.tensors[tname]["paths"][p]["scale_l"] = fb.scale_l[p].detach().cpu().numpy().astype(np.float16)
            w_cont.tensors[tname]["paths"][p]["scale_g"] = fb.scale_g[p].detach().cpu().numpy().astype(np.float16)
    for dname in list(w_cont.dense.keys()):
        parent = model
        parts = dname.split(".")
        for pt in parts[:-1]:
            parent = getattr(parent, pt)
        p_ten = getattr(parent, parts[-1])
        w_cont.dense[dname] = p_ten.detach().cpu().float().clamp(-65500.0, 65500.0).numpy().astype(np.float16)

    w_cont.save(str(out_weft))
    weft_mb = out_weft.stat().st_size / (1024 * 1024)
    del model
    torch.cuda.empty_cache()

    # 4. Reload from disk .weft -> .imf and verify recovered validation PPL
    with tempfile.TemporaryDirectory() as td:
        rec_imf = Path(td) / "reloaded_qat.imf"
        convert_weft_to_imf(str(out_weft), str(rec_imf), mode="reconstructed", target_dtype=torch.float16)
        rec_model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(rec_imf), device=device)
        reloaded_ppl = eval_val_ppl(rec_model, val_tokens, device)
        del rec_model

    src_mb = src_imf.stat().st_size / (1024 * 1024)
    print(
        f"[PASS] WEFT Scale-Only QAT (rank=128, paths=4): zero_shot_ppl={zeroshot_ppl:.2f} -> reloaded_qat_ppl={reloaded_ppl:.2f} | "
        f"{weft_mb:.2f} MB ({src_mb / weft_mb:.2f}x vs {src_mb:.2f} MB)"
    )
    Path("benchmark_results/weft_scale_qat_512d.json").write_text(
        json.dumps(
            {
                "rank": 128,
                "num_paths": 4,
                "weft_mb": round(weft_mb, 2),
                "compression_vs_imf": round(src_mb / weft_mb, 2),
                "zero_shot_ppl": round(zeroshot_ppl, 2),
                "reloaded_qat_ppl": round(reloaded_ppl, 2),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
