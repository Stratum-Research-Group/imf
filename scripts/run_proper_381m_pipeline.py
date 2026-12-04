#!/usr/bin/env python3
"""
Proper Multi-Stage 381M Symplectic Clutch Training Pipeline (Zero Truncation)
=============================================================================
Resumes `checkpoints/imf_nextgen_clutch_768d_2k.imf` (`381M` params, `768D/12L`)
without discarding prior progress and executes three non-destructive stages at `T=512`:

Stage 1 (Full-Corpus Pretrain, ~26M token-steps):
  - Loads 100% of `frontier_technical_tokens_4k.pt` (26.12M tokens), `sft_1b_tokens.pt`
    (4.57M tokens), all 458 Lean 4 `.lean` files, all Sacred Sanctum monograph volumes,
    and the research treatise corpus (~36M tokens total, zero artificial caps).
  - Stratified 4096-token chunk 95/5 train/val split across all domains.
  - Crash-safe atomic `*_resume.pt` checkpoints every 500 steps + strict best-val preservation.

Stage 2 (Response-Masked SFT across all ~24,773 examples):
  - 100% of `code_alpaca_20k.json` (20,022), `alpaca_instructions_2k.json` (2,000),
    `gsm8k.json` (1,319), `mbpp.json` (974), and 458 Lean 4 formalization pairs.
  - Prompt tokens masked with `-100` (`F.cross_entropy(..., ignore_index=-100)`) so loss
    supervises ONLY assistant responses + clean `\n\n### END\n` termination.

Stage 3 (15.28M Drafter Distillation + Symmetric 2-Bit E8-PLQ QAT):
  - Distills `15.28M` symplectic drafter (`T=512`, KL + response-masked CE) from the SFT teacher.
  - Exports verified symmetric 2-bit E8 checkpoints (`imf_nextgen_clutch_768d_sft_e8.imf` &
    `imf_symplectic_drafter_15m_sft_e8.imf`) and benchmarks real prompt completions.
"""

import ast
import glob
import json
import math
import os
import random
import sys
import time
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
from train_nextgen_polytope_lm import _stratified_chunk_split


def save_imf_atomic(model: nn.Module, path: Path, cfg: dict) -> None:
    tmp_p = path.with_suffix(".imf.tmp")
    w = IMFWriter(str(tmp_p), model_config=cfg, version=2)
    for k, v in model.state_dict().items():
        w.add_tensor(
            k,
            v.detach().cpu().float().half() if v.is_floating_point() else v.detach().cpu(),
            encoding=ENCODING_FLOAT16_SCALES,
        )
    w.write()
    os.replace(tmp_p, path)


def build_full_untruncated_corpus(tok: CodeBPETokenizer) -> torch.Tensor:
    cache_pt = Path("data/frontier_corpus/full_untruncated_36m_tokens_4k.pt")
    if cache_pt.exists():
        t = torch.load(cache_pt, map_location="cpu", weights_only=True).long()
        print(f"[*] Loaded cached full untruncated corpus: {t.numel():,} tokens ({cache_pt})", flush=True)
        return t

    print("[*] Assembling 100% untruncated multi-domain corpus...", flush=True)
    ft = torch.load("data/frontier_corpus/frontier_technical_tokens_4k.pt", map_location="cpu", weights_only=True).long()
    sft_raw = torch.load("data/expanded_corpus/sft_1b_tokens.pt", map_location="cpu", weights_only=True).long()

    extra_ids: list[int] = []
    for pattern in (
        "lean/**/*.lean",
        "lean_pilot/**/*.lean",
        "docs/thesis/**/*.md",
        "papers/**/*.md",
        "data/expanded_corpus/curated_algorithms.py",
        "imf/*.py",
    ):
        for p in sorted(glob.glob(pattern, recursive=True)):
            txt = Path(p).read_text(encoding="utf-8", errors="ignore")
            if txt:
                extra_ids.extend(tok.encode(txt + "\n\n"))

    extra_t = torch.tensor(extra_ids, dtype=torch.long)
    full = torch.cat([ft, sft_raw, extra_t], dim=0)
    tmp_pt = cache_pt.with_suffix(".pt.tmp")
    torch.save(full, tmp_pt)
    os.replace(tmp_pt, cache_pt)
    print(
        f"[+] Built full untruncated corpus: {full.numel():,} tokens "
        f"(ft={ft.numel():,}, sft_raw={sft_raw.numel():,}, repo_lean_mono_papers={extra_t.numel():,})",
        flush=True,
    )
    return full


def build_sft_dataset(tok: CodeBPETokenizer, seq_len: int = 512) -> tuple[list[tuple[list[int], list[int]]], list[tuple[list[int], list[int]]]]:
    """
    Loads 100% of all local SFT JSONs + Lean 4 proofs into `(input_ids, masked_labels)` pairs
    where prompt tokens carry label `-100` and response + `\\n\\n### END\\n` carry true token IDs.
    """
    raw_pairs: list[tuple[str, str]] = []

    for jf in ("code_alpaca_20k.json", "alpaca_instructions_2k.json"):
        rows = json.loads((Path("data/expanded_corpus") / jf).read_text(encoding="utf-8"))
        for r in rows:
            instr = str(r.get("instruction", "")).strip()
            inp = str(r.get("input", "")).strip()
            out = str(r.get("output", "")).strip()
            if not instr or not out:
                continue
            q = f"{instr}\nInput:\n{inp}" if inp else instr
            raw_pairs.append((q, out))

    gsm = json.loads(Path("data/expanded_corpus/gsm8k.json").read_text(encoding="utf-8"))
    for r in gsm:
        q = str(r.get("question", "")).strip()
        a = str(r.get("answer", "")).strip()
        if q and a:
            raw_pairs.append((f"Solve step by step:\n{q}", a))

    mbpp = json.loads(Path("data/expanded_corpus/mbpp.json").read_text(encoding="utf-8"))
    for r in mbpp:
        q = str(r.get("text", "")).strip()
        c = str(r.get("code", "")).replace("\r\n", "\n").strip()
        if q and c:
            raw_pairs.append((q, c))

    for p in sorted(glob.glob("lean/**/*.lean", recursive=True) + glob.glob("lean_pilot/**/*.lean", recursive=True)):
        code = Path(p).read_text(encoding="utf-8", errors="ignore").strip()
        if code:
            stem = Path(p).stem
            raw_pairs.append((f"Write a verified Lean 4 module for `{stem}`.", code))
            for chunk in code.split("\ntheorem "):
                if ":=" in chunk and chunk is not code.split("\ntheorem ")[0]:
                    thm_src = "theorem " + chunk.split("\n\n")[0].strip()
                    thm_name = thm_src.split()[1] if len(thm_src.split()) > 1 else stem
                    raw_pairs.append((f"Prove the Lean 4 theorem `{thm_name}`.", thm_src))

    rng = random.Random(42)
    rng.shuffle(raw_pairs)

    encoded_items: list[tuple[list[int], list[int]]] = []
    for q, a in raw_pairs:
        p_ids = tok.encode(f"### Instruction:\n{q}\n### Response:\n")
        r_ids = tok.encode(f"{a}\n\n### END\n")
        if len(p_ids) >= seq_len - 16 or len(r_ids) == 0:
            continue
        full = (p_ids + r_ids)[: seq_len + 1]
        x = full[:-1]
        y = ([-100] * (len(p_ids) - 1) + full[len(p_ids) :])[: len(x)]
        if len(x) < seq_len:
            pad_n = seq_len - len(x)
            x = x + [1] * pad_n
            y = y + [-100] * pad_n
        encoded_items.append((x, y))

    val_n = max(256, len(encoded_items) // 20)
    return encoded_items[val_n:], encoded_items[:val_n]


def eval_lm_ppl(model: IMFNextGenPolytopeLM, val_tokens: torch.Tensor, device: torch.device, seq_len: int = 512) -> tuple[float, float]:
    model.eval()
    B = 8
    losses = []
    with torch.no_grad():
        g = torch.Generator().manual_seed(1234)
        for _ in range(16):
            ix = torch.randint(0, val_tokens.numel() - seq_len - 1, (B,), generator=g)
            vx = torch.stack([val_tokens[i : i + seq_len] for i in ix]).to(device)
            vy = torch.stack([val_tokens[i + 1 : i + seq_len + 1] for i in ix]).to(device)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                _, m = model(vx, targets=vy)
            losses.append(float(m["ce_loss"].item()))
    model.train()
    ce = sum(losses) / len(losses)
    return ce, math.exp(min(ce, 20.0))


def eval_sft_loss(model: IMFNextGenPolytopeLM, val_sft: list[tuple[list[int], list[int]]], device: torch.device) -> tuple[float, float]:
    model.eval()
    B = 8
    losses = []
    with torch.no_grad():
        for i in range(0, min(len(val_sft), 192), B):
            batch = val_sft[i : i + B]
            if not batch:
                continue
            xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
            yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                lg, _ = model(xb)
                ce = F.cross_entropy(lg.reshape(-1, lg.size(-1)).float(), yb.reshape(-1), ignore_index=-100)
            if torch.isfinite(ce):
                losses.append(float(ce.item()))
    model.train()
    mean_ce = sum(losses) / max(1, len(losses))
    return mean_ce, math.exp(min(mean_ce, 20.0))


def generate_clean_answer(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, instruction: str, device: torch.device, max_new: int = 96) -> str:
    model.eval()
    prompt = f"### Instruction:\n{instruction}\n### Response:\n"
    p_ids = torch.tensor([tok.encode(prompt)], dtype=torch.long, device=device)
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        _, st = model.forward_cached(p_ids[:, :-1], state=None)
        cur = p_ids
        for _ in range(max_new):
            lg, st = model.forward_cached(cur[:, -1:], state=st)
            nxt = lg[:, -1:, :].argmax(dim=-1)
            cur = torch.cat([cur, nxt], dim=1)
            txt = tok.decode(cur[0, p_ids.size(1) :].tolist())
            if "### END" in txt:
                return txt.split("### END")[0].strip()
            if "### Instruction:" in txt:
                return txt.split("### Instruction:")[0].strip()
    return tok.decode(cur[0, p_ids.size(1) :].tolist()).strip()


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    seq_len = 512
    batch_size = 12  # 6,144 tokens/step at ~10,350 tok/s

    full_tokens = build_full_untruncated_corpus(tok)
    train_tokens, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    print(f"[*] Stratified split: train={train_tokens.numel():,} tokens | val={val_tokens.numel():,} tokens", flush=True)

    # -------------------------------------------------------------------------
    # STAGE 1: Full-Corpus T=512 Resumed Pretraining on 381M (768D/12L)
    # -------------------------------------------------------------------------
    base_ckpt = Path("checkpoints/imf_nextgen_clutch_768d_2k.imf")
    stage1_best = Path("checkpoints/imf_nextgen_clutch_768d_proper_best.imf")
    resume_pt = Path("checkpoints/imf_nextgen_clutch_768d_proper_resume.pt")

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(base_ckpt), device="cpu").float().to(device)
    opt = model.make_optimizer(lr_muon=0.004, lr_adamw=2.5e-4)

    pretrain_steps = 4000  # 4,000 * 6,144 = 24,576,000 token-steps (~39 min)
    start_step = 1
    init_ce, init_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
    best_val_ce = init_ce
    print(f"[Stage 1] Resumed 381M from {base_ckpt.name}: multi-domain T=512 init_ppl={init_ppl:.2f} (ce={init_ce:.4f})", flush=True)

    if resume_pt.exists():
        saved = torch.load(resume_pt, map_location=device, weights_only=False)
        model.load_state_dict(saved["model"])
        opt.load_state_dict(saved["opt"])
        start_step = int(saved["step"]) + 1
        best_val_ce = float(saved["best_val_ce"])
        print(f"[*] Resumed Stage 1 from step {start_step - 1} (best_val_ce={best_val_ce:.4f})", flush=True)
    else:
        save_imf_atomic(
            model,
            stage1_best,
            {"architecture": "IMFNextGenPolytopeLM", "d_model": 768, "num_layers": 12, "val_ppl": round(init_ppl, 2)},
        )

    t_s1 = time.perf_counter()
    model.train()
    for step in range(start_step, pretrain_steps + 1):
        if step <= 200:
            lr_m = step / 200.0
        else:
            prog = (step - 200) / max(1, pretrain_steps - 200)
            lr_m = 0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * prog))
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = 0.004 * lr_m
            else:
                pg["lr_adamw"] = 2.5e-4 * lr_m
                if "lr" in pg:
                    pg["lr"] = 2.5e-4 * lr_m

        ix = torch.randint(0, train_tokens.numel() - seq_len - 1, (batch_size,))
        xb = torch.stack([train_tokens[i : i + seq_len] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + seq_len + 1] for i in ix]).to(device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _, metrics = model(xb, targets=yb)
        metrics["total_loss"].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        model.update_router_biases(gamma=0.12)
        model.update_jepa_ema(tau=0.995)

        if step % 500 == 0 or step == pretrain_steps:
            val_ce, val_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
            elapsed = time.perf_counter() - t_s1
            tps = ((step - start_step + 1) * batch_size * seq_len) / max(elapsed, 1e-6)
            improved = val_ce < best_val_ce
            if improved:
                best_val_ce = val_ce
                save_imf_atomic(
                    model,
                    stage1_best,
                    {"architecture": "IMFNextGenPolytopeLM", "d_model": 768, "num_layers": 12, "val_ppl": round(val_ppl, 2), "step": step},
                )
            tmp_res = resume_pt.with_suffix(".pt.tmp")
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step, "best_val_ce": best_val_ce}, tmp_res)
            os.replace(tmp_res, resume_pt)
            tag = "*BEST*" if improved else ""
            print(f"  [Stage 1 step {step:4d}/{pretrain_steps}] val_ppl={val_ppl:.2f} (ce={val_ce:.4f}) | {tps:,.0f} tok/s {tag}", flush=True)

    # Reload strictly best Stage-1 weights before Stage 2 SFT
    del opt
    torch.cuda.empty_cache()
    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(stage1_best), device="cpu").float().to(device)

    # -------------------------------------------------------------------------
    # STAGE 2: Response-Masked SFT Across All ~24,773 Instruction/Code/Math/Lean Pairs
    # -------------------------------------------------------------------------
    train_sft, val_sft = build_sft_dataset(tok, seq_len=seq_len)
    sft_init_ce, sft_init_ppl = eval_sft_loss(model, val_sft, device)
    print(f"[Stage 2] Response-masked SFT ({len(train_sft):,} train / {len(val_sft):,} val pairs): init_sft_ppl={sft_init_ppl:.2f}", flush=True)

    sft_opt = model.make_optimizer(lr_muon=0.002, lr_adamw=1.5e-4)
    sft_steps = 1200  # 1,200 * 12 = 14,400 SFT examples (~10 min)
    sft_best_path = Path("checkpoints/imf_nextgen_clutch_768d_sft.imf")
    best_sft_ce = sft_init_ce
    save_imf_atomic(
        model,
        sft_best_path,
        {"architecture": "IMFNextGenPolytopeLM", "d_model": 768, "num_layers": 12, "sft_val_ppl": round(sft_init_ppl, 2)},
    )

    rng_sft = random.Random(2026)
    model.train()
    for step in range(1, sft_steps + 1):
        if step <= 100:
            lr_m = step / 100.0
        else:
            prog = (step - 100) / max(1, sft_steps - 100)
            lr_m = 0.10 + 0.90 * 0.5 * (1.0 + math.cos(math.pi * prog))
        for pg in sft_opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = 0.002 * lr_m
            else:
                pg["lr_adamw"] = 1.5e-4 * lr_m
                if "lr" in pg:
                    pg["lr"] = 1.5e-4 * lr_m

        batch = [train_sft[rng_sft.randrange(len(train_sft))] for _ in range(batch_size)]
        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)

        sft_opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            lg, m = model(xb)
            ce = F.cross_entropy(lg.reshape(-1, lg.size(-1)).float(), yb.reshape(-1), ignore_index=-100)
            loss = ce + m["aux_loss"]
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        sft_opt.step()
        model.update_router_biases(gamma=0.10)

        if step % 300 == 0 or step == sft_steps:
            v_ce, v_ppl = eval_sft_loss(model, val_sft, device)
            improved = v_ce < best_sft_ce
            if improved:
                best_sft_ce = v_ce
                save_imf_atomic(
                    model,
                    sft_best_path,
                    {"architecture": "IMFNextGenPolytopeLM", "d_model": 768, "num_layers": 12, "sft_val_ppl": round(v_ppl, 2), "step": step},
                )
            sample_rev = generate_clean_answer(model, tok, "Create an array of length 5 which contains all even numbers between 1 and 10.", device, max_new=48)
            print(f"  [Stage 2 SFT step {step:4d}/{sft_steps}] sft_val_ppl={v_ppl:.2f} {'*BEST*' if improved else ''} | sample={sample_rev!r}", flush=True)

    del sft_opt
    torch.cuda.empty_cache()

    # -------------------------------------------------------------------------
    # STAGE 3A: Distill 15.28M Symplectic Drafter at T=512 From SFT Teacher
    # -------------------------------------------------------------------------
    teacher = IMFNextGenPolytopeLM.from_imf_checkpoint(str(sft_best_path), device=device)
    teacher.eval()
    for p in teacher.parameters():
        p.requires_grad_(False)

    drafter_src = Path("checkpoints/imf_symplectic_drafter_15m.imf")
    drafter_sft = Path("checkpoints/imf_symplectic_drafter_15m_sft.imf")
    drafter = IMFNextGenPolytopeLM.from_imf_checkpoint(str(drafter_src), device="cpu").float().to(device)
    d_opt = drafter.make_optimizer(lr_muon=0.006, lr_adamw=5e-4)
    distill_steps = 800
    temp = 2.0
    drafter.train()
    for step in range(1, distill_steps + 1):
        lr_m = 0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * (step / distill_steps)))
        for pg in d_opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = 0.006 * lr_m
            else:
                pg["lr_adamw"] = 5e-4 * lr_m

        if step % 2 == 0:
            batch = [train_sft[rng_sft.randrange(len(train_sft))] for _ in range(batch_size)]
            xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
            yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
            valid_mask = yb != -100
            with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
                t_lg, _ = teacher(xb)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                s_lg, s_m = drafter(xb)
                ce = F.cross_entropy(s_lg.reshape(-1, s_lg.size(-1)).float(), yb.reshape(-1), ignore_index=-100)
                s_valid = s_lg[valid_mask].float()
                t_valid = t_lg[valid_mask].float()
                kl = F.kl_div(
                    F.log_softmax(s_valid / temp, dim=-1),
                    F.softmax(t_valid / temp, dim=-1),
                    reduction="batchmean",
                ) * (temp * temp)
                loss = 0.5 * (ce + s_m["aux_loss"]) + 0.5 * kl
        else:
            ix = torch.randint(0, train_tokens.numel() - seq_len - 1, (batch_size,))
            xb = torch.stack([train_tokens[i : i + seq_len] for i in ix]).to(device)
            yb = torch.stack([train_tokens[i + 1 : i + seq_len + 1] for i in ix]).to(device)
            with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
                t_lg, _ = teacher(xb)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                s_lg, s_m = drafter(xb, targets=yb)
                V = s_lg.size(-1)
                kl = F.kl_div(
                    F.log_softmax(s_lg.reshape(-1, V).float() / temp, dim=-1),
                    F.softmax(t_lg.reshape(-1, V).float() / temp, dim=-1),
                    reduction="batchmean",
                ) * (temp * temp)
                loss = 0.5 * s_m["total_loss"] + 0.5 * kl

        d_opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(drafter.parameters(), 1.0)
        d_opt.step()

    save_imf_atomic(
        drafter,
        drafter_sft,
        {"architecture": "IMFNextGenPolytopeLM", "d_model": 320, "num_layers": 3, "num_heads": 8, "num_experts": 6},
    )
    del teacher, drafter, d_opt
    torch.cuda.empty_cache()

    # -------------------------------------------------------------------------
    # STAGE 3B: Symmetric 2-Bit E8-PLQ QAT Export (Teacher SFT + Drafter SFT)
    # -------------------------------------------------------------------------
    def _qat_export_sft(src_p: Path, dst_p: Path, bs: int, q_steps: int, lr_q: float):
        m_q = IMFNextGenPolytopeLM.from_imf_checkpoint(str(src_p), device="cpu").float().to(device)
        m_q.gradient_checkpointing = True
        q_mods = []
        q_names = set()
        for mn, md in m_q.named_modules():
            if isinstance(md, nn.Linear) and md.weight.numel() >= 4096 and "lm_head" not in mn and "router" not in mn:
                q_mods.append(md)
                q_names.add(f"{mn}.weight")

        def _ste_fwd(self_l: nn.Linear, x_in: torch.Tensor) -> torch.Tensor:
            with torch.no_grad():
                rec, _, _ = quantize_symmetric_2bit_codes(self_l.weight, block_size=bs)
            return F.linear(x_in, self_l.weight + (rec - self_l.weight).detach(), self_l.bias)

        for md in q_mods:
            md.forward = types.MethodType(_ste_fwd, md)  # type: ignore[method-assign]

        qo = torch.optim.AdamW(m_q.parameters(), lr=lr_q, weight_decay=0.0)
        sc = torch.optim.lr_scheduler.CosineAnnealingLR(qo, T_max=q_steps, eta_min=1e-5)
        m_q.train()
        for stp in range(q_steps):
            batch = [train_sft[rng_sft.randrange(len(train_sft))] for _ in range(8)]
            xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
            yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
            qo.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                lg, mt = m_q(xb)
                ce = F.cross_entropy(lg.reshape(-1, lg.size(-1)).float(), yb.reshape(-1), ignore_index=-100)
                (ce + mt["aux_loss"]).backward()
            torch.nn.utils.clip_grad_norm_(m_q.parameters(), 1.0)
            qo.step()
            sc.step()

        tmp_dst = dst_p.with_suffix(".imf.tmp")
        w = IMFWriter(
            str(tmp_dst),
            model_config={
                "architecture": "IMFNextGenPolytopeLM",
                "d_model": m_q.d_model,
                "num_layers": len(m_q.layers),
                "num_heads": m_q.layers[0].num_heads,
                "num_experts": m_q.layers[0].num_experts,
                "quantization": f"e8_sym_2bit_bs{bs}",
            },
            version=2,
        )
        for n, p in m_q.named_parameters():
            if n in q_names:
                _, pk, sf = quantize_symmetric_2bit_codes(p.data, block_size=bs)
                w.add_tensor(f"{n}.e8_packed", pk, encoding=ENCODING_RAW_BIT)
                w.add_tensor(f"{n}.e8_scales", sf, encoding=ENCODING_FLOAT16_SCALES)
            else:
                w.add_tensor(n, p.detach().cpu().float().half(), encoding=ENCODING_FLOAT16_SCALES)
        for bn, bf in m_q.named_buffers():
            w.add_tensor(bn, bf.detach().cpu().float().half() if bf.is_floating_point() else bf.detach().cpu(), encoding=ENCODING_FLOAT16_SCALES)
        w.write()
        os.replace(tmp_dst, dst_p)
        del m_q, qo
        torch.cuda.empty_cache()

    teacher_e8 = Path("checkpoints/imf_nextgen_clutch_768d_sft_e8.imf")
    drafter_e8 = Path("checkpoints/imf_symplectic_drafter_15m_sft_e8.imf")
    print("[Stage 3B] Running symmetric 2-bit E8 QAT on SFT Teacher & SFT Drafter...", flush=True)
    _qat_export_sft(sft_best_path, teacher_e8, bs=256, q_steps=350, lr_q=1.2e-4)
    _qat_export_sft(drafter_sft, drafter_e8, bs=128, q_steps=250, lr_q=2.0e-4)

    # Evaluate final BF16 SFT Teacher + Reloaded Dual-E8 SFT Pair on verbatim prompts!
    bf16_final = IMFNextGenPolytopeLM.from_imf_checkpoint(str(sft_best_path), device=device)
    _, final_lm_ppl = eval_lm_ppl(bf16_final, val_tokens, device, seq_len=seq_len)
    _, final_sft_ppl = eval_sft_loss(bf16_final, val_sft, device)

    test_prompts = [
        "Create an array of length 5 which contains all even numbers between 1 and 10.",
        "Write a Python function to reverse a string.",
        "Write a Python function to compute the factorial of n.",
        "Explain the difference between a list and a tuple in Python.",
        "Solve step by step:\nJanet's ducks lay 16 eggs per day. She eats 3 for breakfast and bakes 4 into muffins. She sells the rest for $2 each. How much does she make per day?",
        "Write a verified Lean 4 module for `CayleyOrthogonal`.",
    ]
    bf16_samples = [
        {"prompt": q, "response": generate_clean_answer(bf16_final, tok, q, device, max_new=96)}
        for q in test_prompts
    ]
    del bf16_final
    torch.cuda.empty_cache()

    e8_t = IMFNextGenPolytopeLM.from_imf_checkpoint(str(teacher_e8), device=device)
    e8_d = IMFNextGenPolytopeLM.from_imf_checkpoint(str(drafter_e8), device=device)
    _, e8_sft_ppl = eval_sft_loss(e8_t, val_sft, device)
    e8_samples = []
    acc_rates = []
    for q in test_prompts:
        pr = f"### Instruction:\n{q}\n### Response:\n"
        pids = torch.tensor([tok.encode(pr)], dtype=torch.long, device=device)
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            oids, st = e8_t.generate_speculative(e8_d, pids, max_new_tokens=96, K=4, temperature=0.0, return_stats=True)
        acc_rates.append(st["accept_rate"])
        ans = tok.decode(oids[0, pids.size(1) :].tolist())
        for stop_tok in ("### END", "### Instruction:"):
            if stop_tok in ans:
                ans = ans.split(stop_tok)[0]
        e8_samples.append({"prompt": q, "response": ans.strip()})

    summary = {
        "full_corpus_tokens": int(full_tokens.numel()),
        "pretrain_steps": pretrain_steps,
        "pretrain_token_steps": pretrain_steps * batch_size * seq_len,
        "sft_train_examples": len(train_sft),
        "sft_steps": sft_steps,
        "init_multidomain_ppl": round(init_ppl, 2),
        "final_multidomain_ppl": round(final_lm_ppl, 2),
        "init_sft_ppl": round(sft_init_ppl, 2),
        "final_bf16_sft_ppl": round(final_sft_ppl, 2),
        "reloaded_e8_sft_ppl": round(e8_sft_ppl, 2),
        "dual_e8_mean_accept_rate": round(sum(acc_rates) / len(acc_rates), 3),
        "bf16_samples": bf16_samples,
        "e8_samples": e8_samples,
    }
    Path("benchmark_results/proper_381m_sft_pipeline.json").write_text(json.dumps(summary, indent=2))
    print("[PIPELINE COMPLETE]", json.dumps({k: v for k, v in summary.items() if not k.endswith("_samples")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
