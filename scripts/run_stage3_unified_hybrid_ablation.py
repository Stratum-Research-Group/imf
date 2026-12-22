#!/usr/bin/env python3
"""
scripts/run_stage3_unified_hybrid_ablation.py
=============================================
Stage 3 Matched GPU Benchmark: Unified `3:1` Hybrid `IMFNextGenPolytopeLM`
(`O(1)` `WY-SAVG + Erase + InputDependentCayleyLieChannel` + `W=64` `SlidingWindowLocalAttention`
+ `BlockDiagonalSymplecticClutch` + `DebiasedE8ProductVoronoiRouter` MoPE + `2.67 bpw` `Λ_24`)
vs. Pure-RoPE `IMFNextGenPolytopeLM`.

Evaluates three complementary axes:
  1. Real-Corpus Language Modeling & Zero-Shot Length Extrapolation (`T = 512 -> 2048 -> 8192`):
     - `384D / 8L / 8 Experts / Top-2 + BlockDiagonalSymplecticClutch`, 2 seeds (`[202631, 202632]`),
       `1,000` steps @ `B=8, T=512` (`4.10M` tokens/seed), hard step-2 `[0.9 ln V, 1.5 ln V]` CE gate,
       and `audit_router_and_init_gate(raise_on_fail=True)` (`8/8` active experts on all 8 layers).
     - Measures `T = 512` in-distribution val PPL, `T = 2048` (`4x`) and `T = 8192` (`16x`) zero-shot
       extrapolation val PPL, `T = 8192` forward peak VRAM MiB, streaming `forward_cached` state/KV
       cache byte scaling (`T = 512, 2048, 8192`), and `2.67 bpw` Two-Shell `Λ_24` export + router gate.
  2. Beyond-Window Overwrite Associative Recall (`overwrite_mqar_batch`, `n_writes = 48` -> `T = 98 >> W = 16`):
     - Compares `Unified 3:1 Hybrid (WY-SAVG+Erase + W=16)` vs. `Local-Window-Only (W=16)` vs. `Pure-RoPE`
       (`128D / 4L / 4E`, `600` steps), isolating long-range `O(1)` `WY-SAVG + Erase` associative memory
       across distances `6x` larger than the local sliding window.
  3. Non-Abelian `S_5` (`120`-State) Permutation Tracking & `4x` Length Generalization (`T = 64 -> 256`):
     - Compares `Unified 3:1 Hybrid` (`SO(8)` `InputDependentCayleyLieChannel` + `WY-SAVG`) vs. `Pure-RoPE`
       on `benchmarks.probes.tasks.track_batch("s5", ...)` (`128D / 4L / 4E`, `700` steps @ `T = 64`),
       evaluating accuracy at `T = 64` and zero-shot `T = 256` (`chance = 1/120 = 0.0083`).
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.nn.functional as F

torch.set_num_threads(max(1, int(os.environ.get("OMP_NUM_THREADS", "2"))))

from benchmarks.probes.tasks import MQAR_VOCAB, VALS, overwrite_mqar_batch, track_batch
from imf.clutch_inspector import audit_router_and_init_gate
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.triton_leech24_linear import export_model_to_leech24_imf, load_leech24_imf_checkpoint
from scripts.run_proper_381m_pipeline import build_full_untruncated_corpus, save_imf_atomic
from train_nextgen_polytope_lm import _stratified_chunk_split


STAGE3_OUT_JSON = Path("benchmark_results/stage3_unified_hybrid_ablation.json")
HYBRID_BF16_IMF = Path("checkpoints/imf_nextgen_unified_hybrid_384d_clean.imf")
HYBRID_LEECH24_IMF = Path("checkpoints/imf_nextgen_unified_hybrid_384d_leech24.imf")


def _state_tensor_bytes(obj: Any) -> int:
    if isinstance(obj, torch.Tensor):
        return int(obj.numel() * obj.element_size())
    if isinstance(obj, dict):
        return sum(_state_tensor_bytes(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(_state_tensor_bytes(v) for v in obj)
    return 0


@torch.no_grad()
def eval_ppl_at_seq_len(
    model: IMFNextGenPolytopeLM,
    val_tokens: torch.Tensor,
    device: torch.device,
    seq_len: int,
    n_batches: int = 12,
    batch_size: int = 2,
) -> Tuple[float, float, float]:
    """Evaluates `(ce, ppl, peak_forward_vram_mib)` on deterministic contiguous slices of `val_tokens`."""
    model.eval()
    max_start = val_tokens.numel() - seq_len - 1
    stride = max(1, max_start // max(1, n_batches * batch_size))
    losses: List[float] = []
    if device.type == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        base_mem = torch.cuda.memory_allocated()
    else:
        base_mem = 0

    for b_i in range(n_batches):
        rows_x = []
        rows_y = []
        for r_i in range(batch_size):
            idx = min(max_start - 1, (b_i * batch_size + r_i) * stride)
            rows_x.append(val_tokens[idx : idx + seq_len])
            rows_y.append(val_tokens[idx + 1 : idx + seq_len + 1])
        xb = torch.stack(rows_x).to(device)
        yb = torch.stack(rows_y).to(device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            _, mt = model(xb, targets=yb)
        losses.append(float(mt["ce_loss"].item()))

    peak_delta_mib = (
        round(max(0, torch.cuda.max_memory_allocated() - base_mem) / (1024.0 * 1024.0), 2)
        if device.type == "cuda"
        else 0.0
    )
    mean_ce = sum(losses) / max(1, len(losses))
    ppl = math.exp(min(20.0, mean_ce))
    return round(mean_ce, 4), round(ppl, 4), peak_delta_mib


@torch.no_grad()
def measure_streaming_cache_scaling(
    model: IMFNextGenPolytopeLM,
    device: torch.device,
    lengths: Tuple[int, ...] = (512, 2048, 8192),
) -> Dict[str, Any]:
    """
    Measures live `forward_cached` state/KV cache bytes at `T = 512, 2048, 8192` (`B = 1`)
    and single-token decode throughput (`tok/s`) at `T = 2048`.
    """
    model.eval()
    max_T = max(lengths)
    chunk = 256
    st = None
    cache_kib_by_T: Dict[str, float] = {}
    tok_s_at_2048 = 0.0

    for pos in range(0, max_T, chunk):
        step_ids = torch.randint(4, min(512, model.vocab_size), (1, chunk), device=device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            _, st = model.forward_cached(step_ids, state=st)
        cur_T = pos + chunk
        if cur_T in lengths:
            cache_kib_by_T[f"T={cur_T}"] = round(_state_tensor_bytes(st) / 1024.0, 2)
        if cur_T == 2048:
            one_tok = step_ids[:, :1]
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                for _ in range(4):
                    _, _ = model.forward_cached(one_tok, state=st)
                if device.type == "cuda":
                    torch.cuda.synchronize()
                t0 = time.perf_counter()
                st_tmp = st
                for _ in range(32):
                    _, st_tmp = model.forward_cached(one_tok, state=st_tmp)
                if device.type == "cuda":
                    torch.cuda.synchronize()
                tok_s_at_2048 = round(32.0 / max(1e-6, time.perf_counter() - t0), 2)

    ratio_8192_vs_512 = round(
        cache_kib_by_T["T=8192"] / max(1e-6, cache_kib_by_T["T=512"]), 4
    )
    return {
        "cache_state_kib_b1": cache_kib_by_T,
        "growth_ratio_8192_over_512": ratio_8192_vs_512,
        "decode_tok_s_at_T2048": tok_s_at_2048,
    }


def run_lm_and_extrapolation_ablation(
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    vocab_size: int,
    device: torch.device,
    steps: int = 1000,
    seeds: Tuple[int, ...] = (202631, 202632),
) -> Dict[str, Any]:
    """
    Matched `384D / 8L / 8E / Top-2 + BlockDiagonalSymplecticClutch` pretraining at `T = 512`
    comparing `pure_rope` vs `unified_hybrid_3to1` across `seeds`, then evaluating `T = 512, 2048, 8192`
    zero-shot extrapolation, `O(1)+O(W)` cache byte growth, and `2.67 bpw` `Λ_24` export.
    """
    print(
        f"\n=== [Stage 3.1] Matched Corpus LM & T=512->8192 Extrapolation ({steps} steps x {len(seeds)} seeds) ===",
        flush=True,
    )
    B, T = 8, 512
    log_v = math.log(float(vocab_size))
    lo_ce, hi_ce = 0.9 * log_v, 1.5 * log_v
    high = train_tokens.numel() - T - 1

    arms_cfg = [
        ("pure_rope_nextgen", False),
        ("unified_hybrid_3to1_nextgen", True),
    ]
    out: Dict[str, Any] = {}

    for arm_name, is_hybrid in arms_cfg:
        seed_runs: List[Dict[str, Any]] = []
        for s_idx, seed in enumerate(seeds):
            torch.manual_seed(seed)
            if device.type == "cuda":
                torch.cuda.manual_seed_all(seed)
                torch.cuda.empty_cache()

            model = IMFNextGenPolytopeLM(
                vocab_size=vocab_size,
                d_model=384,
                num_layers=8,
                num_heads=6,
                num_experts=8,
                top_k=2,
                max_seq_len=T,
                use_nextgen_geometry=True,
                jepa_weight=0.05,
                use_symplectic_clutch=True,
                use_block_diagonal_clutch=True,
                hybrid_recurrent_schedule=is_hybrid,
                local_attn_every_n=4,
                local_window_size=64,
            ).to(device)
            model.isotropy_weight = 0.08
            n_params = sum(p.numel() for p in model.parameters())

            lr_muon = 0.0042
            lr_adamw = 3.8e-4
            warmup = 80
            opt = model.make_optimizer(lr_muon=lr_muon, lr_adamw=lr_adamw)
            g_rng = torch.Generator(device="cpu").manual_seed(seed + 901)

            step2_ce = 0.0
            t0 = time.perf_counter()
            model.train()
            for stp in range(1, steps + 1):
                lr_m = (
                    (stp / float(warmup))
                    if stp <= warmup
                    else (0.12 + 0.88 * 0.5 * (1.0 + math.cos(math.pi * ((stp - warmup) / max(1, steps - warmup)))))
                )
                for pg in opt.param_groups:
                    if pg.get("kind") == "muon":
                        pg["lr_muon"] = lr_muon * lr_m
                    else:
                        pg["lr_adamw"] = lr_adamw * lr_m
                        if "lr" in pg:
                            pg["lr"] = lr_adamw * lr_m

                ix = torch.randint(0, high, (B,), generator=g_rng)
                xb = torch.stack([train_tokens[i : i + T] for i in ix]).to(device)
                yb = torch.stack([train_tokens[i + 1 : i + T + 1] for i in ix]).to(device)

                opt.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                    _, mt = model(xb, targets=yb)
                    mt["total_loss"].backward()
                cur_ce = float(mt["ce_loss"].detach().item())
                if stp == 2:
                    step2_ce = round(cur_ce, 4)
                    if not (lo_ce <= cur_ce <= hi_ce):
                        raise AssertionError(f"[{arm_name} seed={seed}] step2_ce={cur_ce:.4f} outside [{lo_ce:.4f}, {hi_ce:.4f}]")
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                model.update_router_biases(gamma=0.10)
                model.update_jepa_ema(tau=0.995)

            train_sec = time.perf_counter() - t0
            train_tok_s = round((steps * B * T) / max(1e-6, train_sec), 1)
            del opt
            gc.collect()
            if device.type == "cuda":
                torch.cuda.empty_cache()

            rg = audit_router_and_init_gate(model, probe_n=2048, seq_len=128, raise_on_fail=True, device=device)
            _, ppl_512, vram_512 = eval_ppl_at_seq_len(model, val_tokens, device, seq_len=512, n_batches=16, batch_size=4)
            _, ppl_2048, vram_2048 = eval_ppl_at_seq_len(model, val_tokens, device, seq_len=2048, n_batches=10, batch_size=2)
            _, ppl_8192, vram_8192 = eval_ppl_at_seq_len(model, val_tokens, device, seq_len=8192, n_batches=6, batch_size=1)
            cache_stats = measure_streaming_cache_scaling(model, device, lengths=(512, 2048, 8192))

            leech24_audit: Dict[str, Any] = {}
            if is_hybrid and s_idx == 0:
                cfg_h = {
                    "architecture": "IMFNextGenPolytopeLM",
                    "d_model": 384,
                    "num_layers": 8,
                    "num_heads": 6,
                    "num_experts": 8,
                    "top_k": 2,
                    "vocab_size": vocab_size,
                    "max_seq_len": 512,
                    "use_symplectic_clutch": True,
                    "use_block_diagonal_clutch": True,
                    "hybrid_recurrent_schedule": True,
                    "local_attn_every_n": 4,
                    "local_window_size": 64,
                    "stage": "stage3_unified_hybrid_384d",
                }
                save_imf_atomic(model, HYBRID_BF16_IMF, cfg_h)
                cal_ix = torch.randint(0, high, (32,), generator=g_rng)
                cal_ids = torch.stack([train_tokens[i : i + 256] for i in cal_ix]).to(device)
                l24_meta = export_model_to_leech24_imf(
                    model, HYBRID_LEECH24_IMF, cfg_h, calibration_input_ids=cal_ids, batch_size=8, omp_iters=2
                )
                m_l24 = load_leech24_imf_checkpoint(HYBRID_LEECH24_IMF, device=device)
                rg_l24 = audit_router_and_init_gate(m_l24, probe_n=2048, seq_len=128, raise_on_fail=True, device=device)
                _, l24_ppl_512, _ = eval_ppl_at_seq_len(m_l24, val_tokens, device, seq_len=512, n_batches=12, batch_size=4)
                _, l24_ppl_8192, _ = eval_ppl_at_seq_len(m_l24, val_tokens, device, seq_len=8192, n_batches=4, batch_size=1)
                p_bytes = sum(p.numel() * p.element_size() for p in m_l24.parameters()) + sum(
                    b.numel() * b.element_size() for b in m_l24.buffers()
                )
                leech24_audit = {
                    **l24_meta,
                    "model_vram_mib": round(p_bytes / (1024.0 * 1024.0), 2),
                    "reloaded_router_gate_passed": rg_l24["passed"],
                    "reloaded_min_active_experts": rg_l24["summary"]["min_active_experts"],
                    "val_ppl_T512": l24_ppl_512,
                    "val_ppl_T8192": l24_ppl_8192,
                }
                del m_l24

            rec = {
                "seed": seed,
                "param_count": n_params,
                "step2_train_ce": step2_ce,
                "train_tok_s": train_tok_s,
                "router_gate_passed": rg["passed"],
                "router_gate_summary": rg["summary"],
                "val_ppl_T512": ppl_512,
                "val_ppl_T2048_extrap_4x": ppl_2048,
                "val_ppl_T8192_extrap_16x": ppl_8192,
                "extrap_ratio_T8192_over_T512": round(ppl_8192 / max(1e-6, ppl_512), 4),
                "fwd_activation_vram_mib": {
                    "T=512_B4": vram_512,
                    "T=2048_B2": vram_2048,
                    "T=8192_B1": vram_8192,
                },
                "streaming_cache": cache_stats,
            }
            if leech24_audit:
                rec["leech24_2_67bpw_export"] = leech24_audit
            seed_runs.append(rec)
            print(
                f"  [{arm_name} seed={seed}] params={n_params:,} | PPL T=512:{ppl_512:.4f} -> T=2048:{ppl_2048:.4f} "
                f"-> T=8192:{ppl_8192:.4f} (ratio={rec['extrap_ratio_T8192_over_T512']:.3f}x) | "
                f"T=8192 act_vram={vram_8192} MiB | cache_growth_8192/512={cache_stats['growth_ratio_8192_over_512']}x",
                flush=True,
            )
            del model
            gc.collect()
            if device.type == "cuda":
                torch.cuda.empty_cache()

        mean_512 = round(sum(r["val_ppl_T512"] for r in seed_runs) / len(seed_runs), 4)
        mean_2048 = round(sum(r["val_ppl_T2048_extrap_4x"] for r in seed_runs) / len(seed_runs), 4)
        mean_8192 = round(sum(r["val_ppl_T8192_extrap_16x"] for r in seed_runs) / len(seed_runs), 4)
        out[arm_name] = {
            "mean_val_ppl_T512": mean_512,
            "mean_val_ppl_T2048_extrap_4x": mean_2048,
            "mean_val_ppl_T8192_extrap_16x": mean_8192,
            "mean_extrap_ratio_T8192_over_T512": round(mean_8192 / max(1e-6, mean_512), 4),
            "runs": seed_runs,
        }
    return out


class _ProbeClassifierWrapper(nn.Module):
    """Thin classification readout over `IMFNextGenPolytopeLM` latents (`norm_f(x)`)."""

    def __init__(self, backbone: IMFNextGenPolytopeLM, num_classes: int):
        super().__init__()
        self.backbone = backbone
        self.head = nn.Linear(backbone.d_model, num_classes)
        nn.init.normal_(self.head.weight, mean=0.0, std=0.02)
        nn.init.zeros_(self.head.bias)

    def forward_latents(self, input_ids: torch.Tensor) -> torch.Tensor:
        x = self.backbone.tok_embed(input_ids)
        prev_x = torch.zeros_like(x)
        for blk in self.backbone.layers:
            anti = -0.1 * prev_x if self.backbone.use_nextgen_geometry else None
            x_next, _ = blk(x, anti)
            prev_x = x
            x = x_next
        if self.backbone.symplectic_clutch is not None and self.backbone.clutch_codec is not None:
            h_high = self.backbone.clutch_codec.encode(x)
            h_high_c, x_c, _ = self.backbone.symplectic_clutch(h_high, x)
            ag = torch.tanh(self.backbone.clutch_alpha)
            bg = torch.tanh(self.backbone.clutch_beta)
            x = x + ag * (x_c - x) + bg * self.backbone.clutch_codec.decode(h_high_c)
        return self.backbone.norm_f(x)


def run_beyond_window_mqar_ablation(device: torch.device, steps: int = 650) -> Dict[str, Any]:
    """
    Tests associative key-value recall & overwrite (`overwrite_mqar_batch`) at `n_writes = 48`
    (`T = 98` tokens) with `local_window_size = 16` (`T = 6.1x` local window!):
      - `local_window_only_W16` (`local_attn_every_n = 1`, `W = 16`): blind to writes older than 16 tokens.
      - `unified_hybrid_3to1_W16` (`3` `WY-SAVG+Erase+Cayley` : `1` `W=16` local): carries writes across all 98 tokens in `O(1)` state!
      - `pure_rope_full_kv` (`O(T)` KV cache oracle reference).
    """
    print("\n=== [Stage 3.2] Beyond-Window Overwrite MQAR (`T=98` vs `W=16` Local Window) ===", flush=True)
    arms = [
        ("local_window_only_W16", True, 1, 16),
        ("unified_hybrid_3to1_W16", True, 4, 16),
        ("pure_rope_full_kv", False, 4, 16),
    ]
    res_mqar: Dict[str, Any] = {}
    eval_gen = torch.Generator().manual_seed(77001)
    val_x, val_y, val_ov = overwrite_mqar_batch(512, n_writes=48, n_distinct_keys=8, gen=eval_gen)
    val_x_d, val_y_d, val_ov_d = val_x.to(device), val_y.to(device), val_ov.to(device)

    for name, is_hyb, every_n, win_w in arms:
        torch.manual_seed(202633)
        backbone = IMFNextGenPolytopeLM(
            vocab_size=max(64, MQAR_VOCAB + 4),
            d_model=128,
            num_layers=4,
            num_heads=4,
            num_experts=4,
            top_k=2,
            use_symplectic_clutch=True,
            use_block_diagonal_clutch=True,
            hybrid_recurrent_schedule=is_hyb,
            local_attn_every_n=every_n,
            local_window_size=win_w,
        ).to(device)
        clf = _ProbeClassifierWrapper(backbone, num_classes=VALS).to(device)
        opt = torch.optim.AdamW(clf.parameters(), lr=1.2e-3, weight_decay=0.01)
        tr_gen = torch.Generator().manual_seed(88001)

        clf.train()
        for stp in range(1, steps + 1):
            bx, by, _ = overwrite_mqar_batch(48, n_writes=48, n_distinct_keys=8, gen=tr_gen)
            bx, by = bx.to(device), by.to(device)
            opt.zero_grad(set_to_none=True)
            lat = clf.forward_latents(bx)[:, -1, :]
            loss = F.cross_entropy(clf.head(lat), by)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(clf.parameters(), 1.0)
            opt.step()
            backbone.update_router_biases(gamma=0.06)

        clf.eval()
        with torch.no_grad():
            preds = clf.head(clf.forward_latents(val_x_d)[:, -1, :]).argmax(dim=-1)
            acc_all = float((preds == val_y_d).float().mean().item())
            acc_ov = float((preds[val_ov_d] == val_y_d[val_ov_d]).float().mean().item()) if bool(val_ov_d.any()) else acc_all
        res_mqar[name] = {
            "overall_acc": round(acc_all, 4),
            "overwritten_key_acc": round(acc_ov, 4),
            "chance_acc": round(1.0 / VALS, 4),
        }
        print(f"  [MQAR T=98 `{name}`] overall_acc={acc_all:.4f}, overwritten_acc={acc_ov:.4f} (chance={1/VALS:.4f})", flush=True)
        del clf, backbone, opt
        if device.type == "cuda":
            torch.cuda.empty_cache()
    return res_mqar


def run_s5_nonabelian_state_tracking_ablation(device: torch.device, steps: int = 800) -> Dict[str, Any]:
    """
    Tests non-abelian `S_5` (`120`-permutation) running state tracking (`track_batch("s5", ...)`):
    trains at `T = 64` and evaluates BOTH in-distribution `T = 64` and zero-shot `4x` length
    generalization `T = 256` comparing `pure_rope_nextgen` vs `unified_hybrid_3to1_nextgen`!
    """
    print("\n=== [Stage 3.3] Non-Abelian S_5 (120-State) Permutation Tracking (`T=64 -> T=256`) ===", flush=True)
    arms = [
        ("pure_rope_nextgen", False),
        ("unified_hybrid_3to1_nextgen", True),
    ]
    eval_g64 = torch.Generator().manual_seed(91064)
    eval_g256 = torch.Generator().manual_seed(91256)
    vx64, vy64 = track_batch("s5", 256, 64, gen=eval_g64)
    vx256, vy256 = track_batch("s5", 128, 256, gen=eval_g256)
    vx64_d, vy64_d = vx64.to(device), vy64.to(device)
    vx256_d, vy256_d = vx256.to(device), vy256.to(device)

    res_s5: Dict[str, Any] = {}
    for name, is_hyb in arms:
        torch.manual_seed(202635)
        backbone = IMFNextGenPolytopeLM(
            vocab_size=32,
            d_model=128,
            num_layers=4,
            num_heads=4,
            num_experts=4,
            top_k=2,
            use_symplectic_clutch=True,
            use_block_diagonal_clutch=True,
            hybrid_recurrent_schedule=is_hyb,
            local_attn_every_n=4,
            local_window_size=32,
        ).to(device)
        clf = _ProbeClassifierWrapper(backbone, num_classes=120).to(device)
        opt = torch.optim.AdamW(clf.parameters(), lr=1.5e-3, weight_decay=0.01)
        tr_gen = torch.Generator().manual_seed(92001)

        clf.train()
        for stp in range(1, steps + 1):
            bx, by = track_batch("s5", 48, 64, gen=tr_gen)
            bx, by = bx.to(device), by.to(device)
            opt.zero_grad(set_to_none=True)
            logits = clf.head(clf.forward_latents(bx))  # [B, 64, 120]
            loss = F.cross_entropy(logits.reshape(-1, 120), by.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(clf.parameters(), 1.0)
            opt.step()
            backbone.update_router_biases(gamma=0.06)

        clf.eval()
        with torch.no_grad():
            p64 = clf.head(clf.forward_latents(vx64_d)).argmax(dim=-1)
            p256 = clf.head(clf.forward_latents(vx256_d)).argmax(dim=-1)
            acc64_all = float((p64 == vy64_d).float().mean().item())
            acc64_final = float((p64[:, -1] == vy64_d[:, -1]).float().mean().item())
            acc256_all = float((p256 == vy256_d).float().mean().item())
            acc256_tail = float((p256[:, 64:] == vy256_d[:, 64:]).float().mean().item())
        res_s5[name] = {
            "T64_per_token_acc": round(acc64_all, 4),
            "T64_final_tok_acc": round(acc64_final, 4),
            "T256_4x_generalization_all_acc": round(acc256_all, 4),
            "T256_4x_generalization_beyond_train_64_256_acc": round(acc256_tail, 4),
            "chance_acc": round(1.0 / 120.0, 4),
        }
        print(
            f"  [S_5 `{name}`] T=64 all={acc64_all:.4f} (final={acc64_final:.4f}) | "
            f"T=256 (4x) all={acc256_all:.4f}, tail[64:256]={acc256_tail:.4f} (chance=0.0083)",
            flush=True,
        )
        del clf, backbone, opt
        if device.type == "cuda":
            torch.cuda.empty_cache()
    return res_s5


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 3: Unified 3:1 Hybrid NextGen Polytope LM GPU Ablation.")
    ap.add_argument("--lm-steps", type=int, default=1000)
    ap.add_argument("--mqar-steps", type=int, default=650)
    ap.add_argument("--s5-steps", type=int, default=800)
    ap.add_argument("--out", type=str, default=str(STAGE3_OUT_JSON))
    args = ap.parse_args()

    t0 = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)

    lm_extrap = run_lm_and_extrapolation_ablation(
        train_tokens=train_tokens,
        val_tokens=val_tokens,
        vocab_size=len(tok.vocab),
        device=device,
        steps=int(args.lm_steps),
    )
    mqar_res = run_beyond_window_mqar_ablation(device=device, steps=int(args.mqar_steps))
    s5_res = run_s5_nonabelian_state_tracking_ablation(device=device, steps=int(args.s5_steps))

    report = {
        "architecture_summary": {
            "unified_schedule": "3x (4-tap ShortConv + MultiHeadSAVGLayer[wy_chunked,erase,per_token_gamma] + InputDependentCayleyLieChannel[SO(8)]) : 1x SlidingWindowLocalAttention[W=64]",
            "shared_components": [
                "BlackwellDualVortexRMSNorm",
                "DebiasedE8ProductVoronoiRouter (zero-mean expert_bias)",
                "NextGenPolytopeExpert (top_k=2 sparse MoPE)",
                "BlockDiagonalSymplecticClutch",
                "Two-Shell Leech24 2.67 bpw uint64 (.imf v2)",
            ],
        },
        "lm_and_length_extrapolation_384d_8l": lm_extrap,
        "beyond_window_overwrite_mqar_T98_vs_W16": mqar_res,
        "nonabelian_s5_state_tracking_T64_to_T256": s5_res,
        "total_elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\n[STAGE 3 COMPLETE] Saved report to {out_p} in {report['total_elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
