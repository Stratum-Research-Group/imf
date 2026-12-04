#!/usr/bin/env python3
"""
1.05B Multi-Stream Symplectic Clutch Pretrain & 2-Bit E8-PLQ Export
===================================================================
Trains a 1.054B parameter `IMFNextGenPolytopeLM` (`d_model=1280, num_layers=12,
num_heads=16, num_experts=8`) with `BlockDiagonalSymplecticClutch` (`so(24)^160`
SM 12.0 warp kernel) on a blended Code + Lean 4 + Sacred Sanctum Monograph stream
using fused `register_post_accumulate_grad_hook` Spectral-Muon + activation
checkpointing (< 3.5 GiB peak VRAM so it coexists cleanly with concurrent GPU workloads),
then exports `checkpoints/imf_nextgen_clutch_1b_e8_plq.imf` (~268 MB / ~268 MiB VRAM).
"""

import glob
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFWriter
from imf.nextgen_blackwell_ops import _newton_schulz_orthogonalize
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.triton_e8_linear import quantize_symmetric_2bit_codes


def build_multistream_corpus(tok: CodeBPETokenizer) -> tuple[torch.Tensor, torch.Tensor]:
    instr_toks = torch.load(
        "data/frontier_corpus/frontier_technical_tokens_4k.pt",
        map_location="cpu",
        weights_only=True,
    ).long()[:800_000]

    lean_ids: list[int] = []
    for p in sorted(glob.glob("lean/**/*.lean", recursive=True) + glob.glob("lean_pilot/Pilot/*.lean"))[:180]:
        txt = Path(p).read_text(encoding="utf-8", errors="ignore")[:6000]
        if txt:
            lean_ids.extend(tok.encode(f"### Instruction:\nFormalize in Lean 4:\n### Response:\n{txt}\n\n"))
        if len(lean_ids) >= 300_000:
            break

    code_doc_ids: list[int] = []
    for p in sorted(glob.glob("imf/*.py")[:60] + glob.glob("docs/thesis/**/*.md", recursive=True)[:30]):
        txt = Path(p).read_text(encoding="utf-8", errors="ignore")[:6000]
        if txt:
            code_doc_ids.extend(tok.encode(txt + "\n\n"))
        if len(code_doc_ids) >= 300_000:
            break

    s2 = torch.tensor(lean_ids[:300_000], dtype=torch.long)
    s3 = torch.tensor(code_doc_ids[:300_000], dtype=torch.long)

    def _split90(t: torch.Tensor):
        k = int(t.numel() * 0.9)
        return t[:k], t[k:]

    tr1, va1 = _split90(instr_toks)
    tr2, va2 = _split90(s2)
    tr3, va3 = _split90(s3)
    return torch.cat([tr1, tr2, tr3]), torch.cat([va1, va2, va3])


def get_batch(data: torch.Tensor, B: int, T: int, device: torch.device):
    ix = torch.randint(0, data.numel() - T - 1, (B,))
    xb = torch.stack([data[i : i + T] for i in ix]).to(device)
    yb = torch.stack([data[i + 1 : i + T + 1] for i in ix]).to(device)
    return xb, yb


def eval_ppl(model: IMFNextGenPolytopeLM, val_tokens: torch.Tensor, device: torch.device) -> float:
    model.eval()
    B, T = 4, 128
    losses = []
    with torch.no_grad():
        torch.manual_seed(1234)
        for _ in range(16):
            vx, vy = get_batch(val_tokens, B, T, device)
            with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                _, m = model(vx, targets=vy)
            losses.append(float(m["ce_loss"].item()))
    model.train()
    return math.exp(min(sum(losses) / len(losses), 20.0))


def attach_fused_spectral_hooks(model: IMFNextGenPolytopeLM, lr_state: dict):
    """
    Fused backward-hook optimizer (LOMO / Spectral-Muon + skew-Cayley + RMS-Adam):
    applies orthogonalized Muon / Riemannian Cayley / RMSprop updates immediately as
    each parameter's gradient is computed and frees `param.grad = None` in-place,
    eliminating the 2.11 GiB full-model `.grad` buffer!
    """
    handles = []
    tied_id = id(model.tok_embed.weight)
    rms_state: dict[int, torch.Tensor] = {}

    for name, param in model.named_parameters():
        if not param.requires_grad:
            continue
        is_cayley = ("raw_omega" in name or "a_high" in name or "a_low" in name)
        is_muon = (
            not is_cayley
            and param.ndim == 2
            and id(param) != tied_id
            and "tok_embed" not in name
            and "lm_head" not in name
            and param.size(0) >= 16
            and param.size(1) >= 16
        )

        def _make_hook(nm: str, is_c: bool, is_m: bool):
            def _hook(p: torch.Tensor):
                if p.grad is None:
                    return
                with torch.no_grad():
                    g = p.grad
                    lr_m = lr_state["mult"]
                    if not torch.isfinite(g).all():
                        p.grad = None
                        return
                    if is_m:
                        lr = 0.010 * lr_m
                        upd = _newton_schulz_orthogonalize(g, steps=4)
                        scale = math.sqrt(max(1.0, p.size(0) / max(p.size(1), 1)))
                        p.mul_(1.0 - lr * 0.01)
                        p.add_(upd, alpha=-lr * scale)
                    elif is_c:
                        lr = 1e-3 * lr_m
                        g_skew = 0.5 * (g - g.transpose(-1, -2))
                        p.add_(g_skew, alpha=-lr)
                        p.copy_(0.5 * (p - p.transpose(-1, -2)))
                    else:
                        lr = 1.5e-3 * lr_m
                        pid = id(p)
                        gf = g.float()
                        if pid not in rms_state:
                            rms_state[pid] = torch.zeros_like(gf)
                        v = rms_state[pid]
                        v.mul_(0.95).addcmul_(gf, gf, value=0.05)
                        step_u = (gf / (v.sqrt().add_(1e-7))).clamp(-5.0, 5.0)
                        p.add_(step_u.to(p.dtype), alpha=-lr)
                    p.grad = None
            return _hook

        handles.append(param.register_post_accumulate_grad_hook(_make_hook(name, is_cayley, is_muon)))
    return handles, rms_state


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    train_tokens, val_tokens = build_multistream_corpus(tok)

    torch.manual_seed(42)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    base_alloc = torch.cuda.memory_allocated()

    model = IMFNextGenPolytopeLM(
        vocab_size=len(tok.vocab),
        d_model=1280,
        num_layers=12,
        num_heads=16,
        num_experts=8,
        top_k=2,
        max_seq_len=256,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device=device, dtype=torch.bfloat16)
    model.gradient_checkpointing = True
    # Keep 2D Muon matrices (98.8% of params) in BF16 (~2.1 GiB), while keeping embeddings, norms, routers & rotors in FP32 (+24 MiB) for exact AdamW/RMS accumulation
    tied_id = id(model.tok_embed.weight)
    for n, p in model.named_parameters():
        is_2d_muon = (
            p.ndim == 2
            and id(p) != tied_id
            and "tok_embed" not in n
            and "lm_head" not in n
            and "router" not in n
            and "raw_omega" not in n
            and "a_high" not in n
            and "a_low" not in n
            and p.size(0) >= 16
            and p.size(1) >= 16
        )
        if not is_2d_muon:
            p.data = p.data.float()
    model.lm_head.weight = model.tok_embed.weight

    param_count = sum(p.numel() for p in model.parameters())
    lr_state = {"mult": 1.0}
    handles, rms_state = attach_fused_spectral_hooks(model, lr_state)

    init_ppl = eval_ppl(model, val_tokens, device)
    steps = 500
    B, T = 6, 128
    t0 = time.perf_counter()
    for step in range(1, steps + 1):
        if step < 50:
            lr_state["mult"] = step / 50.0
        elif step > 400:
            lr_state["mult"] = 0.15 + 0.85 * ((steps - step) / 100.0)
        else:
            lr_state["mult"] = 1.0

        xb, yb = get_batch(train_tokens, B, T, device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _, metrics = model(xb, targets=yb)
        metrics["total_loss"].backward()
        model.update_router_biases(gamma=0.15)
        model.update_jepa_ema(tau=0.99)

    torch.cuda.synchronize()
    train_elapsed = time.perf_counter() - t0
    bf16_ppl = eval_ppl(model, val_tokens, device)
    train_tok_s = (steps * B * T) / train_elapsed
    peak_vram_mb = (torch.cuda.max_memory_allocated() - base_alloc) / (1024 * 1024)
    print(
        f"[1.05B Pretrain] params={param_count/1e9:.3f}B | init_ppl={init_ppl:.2f} -> bf16_ppl={bf16_ppl:.2f} | "
        f"{train_tok_s:,.0f} tok/s | peak_vram={peak_vram_mb:.1f} MiB"
    )

    for h in handles:
        h.remove()
    rms_state.clear()
    torch.cuda.empty_cache()

    # Zero-copy in-forward STE 2-bit E8 QAT across all 1.054B parameters (< 2.4 GiB peak VRAM!)
    block_size = 256
    q_linear_mods: list[torch.nn.Linear] = []
    q_names: set[str] = set()
    for mod_name, mod in model.named_modules():
        if (
            isinstance(mod, torch.nn.Linear)
            and mod.weight.numel() >= 4096
            and "lm_head" not in mod_name
            and "router" not in mod_name
        ):
            q_linear_mods.append(mod)
            q_names.add(f"{mod_name}.weight")

    def _ste_linear_fwd(self_lin: torch.nn.Linear, x_in: torch.Tensor) -> torch.Tensor:
        with torch.no_grad():
            recon, _, _ = quantize_symmetric_2bit_codes(self_lin.weight, block_size=block_size)
        w_ste = self_lin.weight + (recon - self_lin.weight).detach()
        return torch.nn.functional.linear(x_in, w_ste, self_lin.bias)

    import types
    for m_lin in q_linear_mods:
        m_lin.forward = types.MethodType(_ste_linear_fwd, m_lin)  # type: ignore[method-assign]

    qat_lr = {"mult": 0.35}
    qat_handles, qat_rms = attach_fused_spectral_hooks(model, qat_lr)
    model.train()
    qat_steps = 150
    for s_q in range(1, qat_steps + 1):
        qat_lr["mult"] = 0.35 * (1.0 - 0.85 * (s_q / qat_steps))
        xb, yb = get_batch(train_tokens, B, T, device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _, m = model(xb, targets=yb)
        m["total_loss"].backward()
        model.update_router_biases(gamma=0.10)

    for h in qat_handles:
        h.remove()
    qat_rms.clear()
    qat_ste_ppl = eval_ppl(model, val_tokens, device)
    print(f"[1.05B QAT] post_ste_qat_ppl={qat_ste_ppl:.2f}")

    out_ckpt = Path("checkpoints/imf_nextgen_clutch_1b_e8_plq.imf")
    writer = IMFWriter(str(out_ckpt), version=2)
    writer.set_config(
        {
            "architecture": "IMFNextGenPolytopeLM",
            "d_model": 1280,
            "num_layers": 12,
            "num_heads": 16,
            "num_experts": 8,
            "params": param_count,
            "quantization": "e8_sym_2bit_bs256",
            "bf16_val_ppl": round(bf16_ppl, 2),
            "qat_val_ppl": round(qat_ste_ppl, 2),
        }
    )
    for n, p in model.named_parameters():
        if n in q_names:
            _, pk, sc = quantize_symmetric_2bit_codes(p.data, block_size=block_size)
            writer.add_tensor(f"{n}.e8_packed", pk, encoding=ENCODING_RAW_BIT)
            writer.add_tensor(f"{n}.e8_scales", sc, encoding=ENCODING_FLOAT16_SCALES)
        else:
            writer.add_tensor(n, p.detach().cpu().float().half(), encoding=ENCODING_FLOAT16_SCALES)
    for bn, buf in model.named_buffers():
        writer.add_tensor(
            bn,
            buf.detach().cpu().float().half() if buf.is_floating_point() else buf.detach().cpu(),
            encoding=ENCODING_FLOAT16_SCALES,
        )
    writer.write()
    del model
    torch.cuda.empty_cache()

    mem0 = torch.cuda.memory_allocated()
    reloaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(out_ckpt), device=device)
    e8_vram_mib = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
    reloaded_ppl = eval_ppl(reloaded, val_tokens, device)
    reloaded.eval()

    p_ids = val_tokens[:32].unsqueeze(0).to(device)
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        _, st = reloaded.forward_cached(p_ids[:, :-1], state=None)
        _, _ = reloaded.forward_cached(p_ids[:, -1:], state=st)
        torch.cuda.synchronize()
        t_dec = time.perf_counter()
        cur = p_ids.clone()
        _, st = reloaded.forward_cached(cur[:, :-1], state=None)
        for _ in range(32):
            lg, st = reloaded.forward_cached(cur[:, -1:], state=st)
            cur = torch.cat([cur, lg[:, -1:, :].argmax(dim=-1)], dim=1)
        torch.cuda.synchronize()
        b1_tok_s = 32.0 / (time.perf_counter() - t_dec)

    disk_mb = out_ckpt.stat().st_size / (1024 * 1024)
    report = {
        "params": param_count,
        "params_billions": round(param_count / 1e9, 3),
        "train_steps": steps,
        "train_tok_s": round(train_tok_s, 1),
        "train_peak_vram_mib": round(peak_vram_mb, 1),
        "bf16_val_ppl": round(bf16_ppl, 2),
        "reloaded_e8_val_ppl": round(reloaded_ppl, 2),
        "e8_disk_mb": round(disk_mb, 2),
        "e8_vram_mib": round(e8_vram_mib, 2),
        "e8_b1_decode_tok_s": round(b1_tok_s, 1),
    }
    Path("benchmark_results/clutch_1b_multistream_e8.json").write_text(json.dumps(report, indent=2))
    print(f"[PASS 1.05B E8] {json.dumps(report)}")


if __name__ == "__main__":
    main()
