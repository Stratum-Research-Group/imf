#!/usr/bin/env python3
"""
train_nextgen_polytope_lm.py

Next-Generation High-Dimensional Polytope Language Model Trainer & Ablation Harness.
Supports:
- Controlled head-to-head `--ablate` benchmark on real tokenized corpora comparing
  Baseline Euclidean AdamW+Aux-Loss vs. Next-Gen Blackwell+Muon-Cayley+Debiased-E8+Geodesic-JEPA.
- Standalone training with `.pt` + `.imf` v2 checkpoint export.
"""

import argparse
from collections import deque
import json
import math
import os
os.environ.setdefault("TRITON_DEFAULT_FP_FUSION", "1")
import time
from typing import Dict, Any

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.imf_container import IMFWriter, ENCODING_FLOAT16_SCALES
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


def _load_corpus_tokens(path: str, max_tokens: int | None = None) -> torch.Tensor:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Training token corpus not found: {path}")
    t = torch.load(path, map_location="cpu", weights_only=True).long()
    if max_tokens is not None and max_tokens > 0 and t.numel() > max_tokens:
        t = t[:max_tokens]
    return t


def _stratified_chunk_split(
    tokens: torch.Tensor, chunk_size: int = 4096, val_every: int = 20
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Splits `tokens` into contiguous `chunk_size` blocks across the entire corpus
    so sequentially concatenated multi-domain corpora (Code, Lean 4, Monograph, Science)
    are represented proportionally in both train and validation without boundary leakage.
    """
    if tokens.numel() < chunk_size * 4:
        sp = int(tokens.numel() * 0.9)
        return tokens[:sp], tokens[sp:]
    n_chunks = tokens.numel() // chunk_size
    trimmed = tokens[: n_chunks * chunk_size].view(n_chunks, chunk_size)
    tail = tokens[n_chunks * chunk_size :]
    idx = torch.arange(n_chunks)
    val_mask = (idx % val_every) == (val_every - 1)
    train_part = trimmed[~val_mask].reshape(-1)
    if tail.numel() > 0:
        train_part = torch.cat([train_part, tail], dim=0)
    val_part = trimmed[val_mask].reshape(-1)
    return train_part, val_part


def _get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: str):
    high = data.size(0) - seq_len - 1
    ix = torch.randint(0, high, (batch_size,))
    x = torch.stack([data[i : i + seq_len] for i in ix]).to(device)
    y = torch.stack([data[i + 1 : i + seq_len + 1] for i in ix]).to(device)
    return x, y


def _expert_cv(counts: torch.Tensor) -> float:
    c = counts.float()
    if c.sum() <= 0:
        return 0.0
    return float((c.std() / (c.mean() + 1e-8)).item())


def run_single_training_run(
    label: str,
    use_nextgen_geometry: bool,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    vocab_size: int,
    steps: int = 200,
    batch_size: int = 8,
    seq_len: int = 128,
    d_model: int = 768,
    num_layers: int = 12,
    num_heads: int = 8,
    num_experts: int = 8,
    save_prefix: str = "",
    resume_ckpt: str = "",
    use_molt_kv: bool = False,
    molt_loops: int = 2,
    use_symplectic_clutch: bool = False,
    use_block_diagonal_clutch: bool = False,
    per_block_weights: bool = False,
    router_gamma: float = 0.15,
    router_clamp: float = 1.0,
    log_json: str = "",
) -> Dict[str, Any]:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    model = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=d_model,
        num_layers=num_layers,
        num_heads=num_heads,
        num_experts=num_experts,
        top_k=2,
        max_seq_len=seq_len,
        use_nextgen_geometry=use_nextgen_geometry,
        jepa_weight=0.1 if use_nextgen_geometry else 0.0,
        use_symplectic_clutch=use_symplectic_clutch,
        use_block_diagonal_clutch=use_block_diagonal_clutch,
        per_block_weights=per_block_weights,
    ).to(device)
    if resume_ckpt and os.path.exists(resume_ckpt):
        from imf.imf_container import IMFReader
        reader = IMFReader(resume_ckpt)
        try:
            state = {n: reader.read_tensor(n).to(device) for n in reader.tensor_index.keys()}
        finally:
            reader.close()
        model.load_state_dict(state, strict=False)
        print(f"[*] Resumed weights from {resume_ckpt}")

    opt = model.make_optimizer(lr_muon=0.008, lr_adamw=4e-4)
    param_count = sum(p.numel() for p in model.parameters())

    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    def _eval_val():
        model.eval()
        ce_list = []
        with torch.no_grad():
            torch.manual_seed(1234)
            for _ in range(10):
                vx, vy = _get_batch(val_tokens, batch_size, seq_len, device)
                _, m = model(vx, targets=vy, use_molt_kv=use_molt_kv, molt_loops=molt_loops)
                ce_list.append(m["ce_loss"].item())
        model.train()
        mean_ce = sum(ce_list) / len(ce_list)
        return mean_ce, math.exp(min(mean_ce, 20.0))

    init_ce, init_ppl = _eval_val()
    expert_hist = torch.zeros(num_experts, device=device)
    win_buf: deque = deque(maxlen=200)
    router_trajectory = []
    t0 = time.perf_counter()

    model.train()
    for step in range(1, steps + 1):
        # Warmup-Stable-Decay LR multiplier
        if step < max(1, steps // 10):
            lr_mult = step / max(1, steps // 10)
        elif step > int(steps * 0.8):
            rem = (steps - step) / max(1, steps - int(steps * 0.8))
            lr_mult = 0.1 + 0.9 * max(0.0, rem)
        else:
            lr_mult = 1.0

        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = 0.008 * lr_mult
            else:
                pg["lr_adamw"] = 4e-4 * lr_mult
                if "lr" in pg:
                    pg["lr"] = 4e-4 * lr_mult

        x, y = _get_batch(train_tokens, batch_size, seq_len, device)
        opt.zero_grad(set_to_none=True)
        use_amp = device == "cuda" and torch.cuda.is_bf16_supported()
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
            _, metrics = model(x, targets=y, use_molt_kv=use_molt_kv, molt_loops=molt_loops)
        metrics["total_loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        if use_nextgen_geometry:
            model.update_router_biases(gamma=router_gamma, clamp=router_clamp)
            model.update_jepa_ema(tau=0.99)

        if "last_topk" in metrics:
            step_counts = torch.bincount(metrics["last_topk"].reshape(-1), minlength=num_experts).float()
            expert_hist += step_counts
            win_buf.append(step_counts.detach().cpu())
            if step % 50 == 0 or step == steps:
                win_counts = torch.stack(list(win_buf), dim=0).sum(dim=0)
                win_cv = _expert_cv(win_counts)
                counts_list = [int(c) for c in win_counts.tolist()]
                router_trajectory.append({
                    "step": step,
                    "window_steps": len(win_buf),
                    "window_cv": round(win_cv, 4),
                    "expert_counts": counts_list,
                })
                print(f"[{label}] step={step}/{steps} | win({len(win_buf)})_cv={win_cv:.4f} | counts={counts_list}")

    if torch.cuda.is_available():
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    final_ce, final_ppl = _eval_val()
    tok_s = (steps * batch_size * seq_len) / max(elapsed, 1e-6)
    peak_mb = (torch.cuda.max_memory_allocated() / (1024 * 1024)) if torch.cuda.is_available() else 0.0
    cv = _expert_cv(expert_hist)

    if save_prefix:
        pt_path = f"{save_prefix}.pt"
        imf_path = f"{save_prefix}.imf"
        torch.save(model.state_dict(), pt_path)
        w = IMFWriter(
            imf_path,
            model_config={"architecture": "IMFNextGenPolytopeLM", "d_model": d_model, "num_layers": num_layers, "val_ppl": round(final_ppl, 2)},
            version=2,
        )
        for k, v in model.state_dict().items():
            w.add_tensor(k, v.detach().cpu().half() if v.is_floating_point() else v.detach().cpu(), encoding=ENCODING_FLOAT16_SCALES)
        w.write()

    res = {
        "label": label,
        "use_nextgen_geometry": use_nextgen_geometry,
        "param_count": param_count,
        "steps": steps,
        "init_val_ce": round(init_ce, 4),
        "init_val_ppl": round(init_ppl, 2),
        "final_val_ce": round(final_ce, 4),
        "final_val_ppl": round(final_ppl, 2),
        "tokens_per_sec": round(tok_s, 1),
        "elapsed_s": round(elapsed, 2),
        "peak_vram_mb": round(peak_mb, 2),
        "expert_load_cv": round(cv, 4),
        "final_cumulative_expert_counts": [int(c) for c in expert_hist.detach().cpu().tolist()],
        "router_trajectory": router_trajectory,
    }
    print(f"[{label}] init_ppl={init_ppl:.2f} -> final_ppl={final_ppl:.2f} (ce={final_ce:.4f}) | {tok_s:,.0f} tok/s | expert_cv={cv:.3f} | vram={peak_mb:.1f} MiB")
    if log_json:
        os.makedirs(os.path.dirname(log_json) or ".", exist_ok=True)
        with open(log_json, "w") as f:
            json.dump(res, f, indent=2)

    del model, opt
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return res


def main():
    ap = argparse.ArgumentParser(description="IMF Next-Gen Polytope LM Trainer & Ablation")
    ap.add_argument("--tokens", default="data/expanded_corpus/sft_1b_tokens.pt")
    ap.add_argument("--tokenizer", default="checkpoints/code_bpe_tokenizer_v2.json" if os.path.exists("checkpoints/code_bpe_tokenizer_v2.json") else "checkpoints/hybrid_bpe_tokenizer_4k.json")
    ap.add_argument("--steps", type=int, default=200)
    ap.add_argument("--batch-size", type=int, default=12)
    ap.add_argument("--seq-len", type=int, default=512)
    ap.add_argument("--max-tokens", type=int, default=None, help="Optional token cap; None loads 100% of corpus")
    ap.add_argument("--d-model", type=int, default=768)
    ap.add_argument("--num-layers", type=int, default=12)
    ap.add_argument("--resume-ckpt", default="", help="Optional .imf v2 checkpoint to resume weights from")
    ap.add_argument("--grad-accum", type=int, default=4, help="Gradient accumulation steps")
    ap.add_argument("--ablate", action="store_true")
    ap.add_argument("--ablate-clutch", action="store_true", help="A/B compare NextGen Polytope LM with vs. without SymplecticCayleyClutch")
    ap.add_argument("--use-symplectic-clutch", action="store_true", help="Enable SymplecticCayleyClutch + ImpedanceMatchedAmplifierCodec")
    ap.add_argument("--use-block-diagonal-clutch", action="store_true", help="Use BlockDiagonalSymplecticClutch (so(32)^k SM 12.0 warp kernel)")
    ap.add_argument("--per-block-weights", action="store_true", help="Use distinct skew-symmetric generators per block in BlockDiagonalSymplecticClutch")
    ap.add_argument("--stream-mix", action="store_true", help="Blend multi-domain prose, instructions, Lean 4, and Python into a packed token stream")
    ap.add_argument("--hf-stream", action="store_true", help="Optional HuggingFace streaming (FineWeb-Edu/OpenHermes) with local fallback")
    ap.add_argument("--use-molt-kv", action="store_true", help="Enable MoLTKVMemory cross-loop KV reuse during training")
    ap.add_argument("--molt-loops", type=int, default=2, help="Number of recurrent loops when --use-molt-kv is enabled")
    ap.add_argument("--router-gamma", type=float, default=0.15, help="DebiasedE8ProductVoronoiRouter bias update rate")
    ap.add_argument("--router-clamp", type=float, default=1.0, help="Symmetric clamp bound for relative expert load error")
    ap.add_argument("--log-json", default="", help="Optional JSON path to write run metrics and router trajectory")
    ap.add_argument("--save-prefix", default="")
    args = ap.parse_args()

    tok = CodeBPETokenizer.load(args.tokenizer)
    vocab_size = len(tok.vocab)
    if args.hf_stream:
        chunks = []
        try:
            from datasets import load_dataset
            ds = load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT", split="train", streaming=True)
            for row in ds:
                chunks.extend(tok.encode(row["text"][:2000]))
                if len(chunks) >= 4_000_000:
                    break
        except Exception as exc:
            print(f"[!] HF stream unavailable ({exc}); falling back to local --stream-mix")
            args.stream_mix = True
        if chunks:
            tokens = torch.tensor(chunks[:4_000_000], dtype=torch.long)
    if args.stream_mix and not (args.hf_stream and "tokens" in locals()):
        import glob
        from pathlib import Path
        chunks = []
        for pattern in ("README.md", "docs/**/*.md", "papers/**/*.md", "imf/*.py", "lean/**/*.lean", "lean_pilot/**/*.lean"):
            for p in sorted(glob.glob(pattern, recursive=True)):
                txt = Path(p).read_text(encoding="utf-8", errors="ignore")
                if txt:
                    chunks.extend(tok.encode(txt + "\n\n"))
                if args.max_tokens is not None and len(chunks) >= args.max_tokens:
                    break
            if args.max_tokens is not None and len(chunks) >= args.max_tokens:
                break
        if args.max_tokens is not None:
            chunks = chunks[: args.max_tokens]
        tokens = torch.tensor(chunks, dtype=torch.long)
    else:
        tokens = _load_corpus_tokens(args.tokens, max_tokens=args.max_tokens)
    train_tokens, val_tokens = _stratified_chunk_split(tokens)

    if args.ablate:
        base_res = run_single_training_run(
            "Baseline_Euclidean_AdamW_AuxLoss", False, train_tokens, val_tokens, vocab_size,
            steps=args.steps, batch_size=args.batch_size, seq_len=args.seq_len,
        )
        ng_res = run_single_training_run(
            "NextGen_Blackwell_MuonCayley_DebiasedE8_JEPA", True, train_tokens, val_tokens, vocab_size,
            steps=args.steps, batch_size=args.batch_size, seq_len=args.seq_len,
            save_prefix=args.save_prefix or "checkpoints/imf_nextgen_polytope_demo"
        )
        report = {
            "measurement_class": "MEASURED_HARDWARE",
            "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
            "corpus": args.tokens,
            "baseline": base_res,
            "nextgen": ng_res,
            "val_ppl_reduction": round(base_res["final_val_ppl"] - ng_res["final_val_ppl"], 2),
        }
        os.makedirs("benchmark_results", exist_ok=True)
        with open("benchmark_results/nextgen_polytope_training_ablation.json", "w") as f:
            json.dump(report, f, indent=2)
        print("[+] Saved ablation report to benchmark_results/nextgen_polytope_training_ablation.json")
    elif args.ablate_clutch:
        no_clutch = run_single_training_run(
            "NextGen_Polytope_NoClutch", True, train_tokens, val_tokens, vocab_size,
            steps=args.steps, batch_size=args.batch_size, seq_len=args.seq_len,
            d_model=args.d_model, num_layers=args.num_layers,
            use_symplectic_clutch=False,
        )
        with_clutch = run_single_training_run(
            "NextGen_Polytope_SymplecticClutch", True, train_tokens, val_tokens, vocab_size,
            steps=args.steps, batch_size=args.batch_size, seq_len=args.seq_len,
            d_model=args.d_model, num_layers=args.num_layers,
            use_symplectic_clutch=True,
            use_block_diagonal_clutch=args.use_block_diagonal_clutch,
            per_block_weights=args.per_block_weights,
            save_prefix=args.save_prefix,
        )
        report = {
            "measurement_class": "MEASURED_HARDWARE",
            "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
            "corpus": args.tokens,
            "no_clutch": no_clutch,
            "symplectic_clutch": with_clutch,
            "val_ppl_delta": round(no_clutch["final_val_ppl"] - with_clutch["final_val_ppl"], 2),
        }
        os.makedirs("benchmark_results", exist_ok=True)
        with open("benchmark_results/nextgen_symplectic_clutch_ablation.json", "w") as f:
            json.dump(report, f, indent=2)
        print("[+] Saved clutch ablation report to benchmark_results/nextgen_symplectic_clutch_ablation.json")
    else:
        run_single_training_run(
            "NextGen_Polytope_LM", True, train_tokens, val_tokens, vocab_size,
            steps=args.steps, batch_size=args.batch_size, seq_len=args.seq_len,
            d_model=args.d_model, num_layers=args.num_layers,
            save_prefix=args.save_prefix or "checkpoints/imf_nextgen_polytope_lm",
            resume_ckpt=args.resume_ckpt,
            use_molt_kv=args.use_molt_kv,
            molt_loops=args.molt_loops,
            use_symplectic_clutch=args.use_symplectic_clutch,
            use_block_diagonal_clutch=args.use_block_diagonal_clutch,
            per_block_weights=args.per_block_weights,
            router_gamma=args.router_gamma,
            router_clamp=args.router_clamp,
            log_json=args.log_json,
        )


if __name__ == "__main__":
    main()
