#!/usr/bin/env python3
"""
Downstream Capability & Latency Suite for `feat/symplectic-clutch`
==================================================================
Benchmarks:
1. Multi-Query Associative Recall (MQAR) (`seq_len=128, kv_pairs=12`): NoClutch vs SymplecticClutch.
2. Directional Order / Reversal Asymmetry (`k -> v` vs `v -> k`): Sym^2 + Wedge^2 Clutch vs Commutative.
3. Real Lean 4 Proof Corpus Next-Token Accuracy (`lean/IMF/*.lean`): 768D-BF16 vs 768D-E8-2bit.
4. All-2-Bit `< 105 MiB` Speculative Pair (`768D-E8` + `15M-E8`) VRAM, TTFT, `B=1` tok/s, & Python AST validity.
"""

import ast
import glob
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn.functional as F

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


def make_mqar_batch(batch_size: int, num_pairs: int, vocab_size: int, device: torch.device):
    """Generates `[k1, v1, ..., kn, vn, SEP, q1, a1, ..., qm, am]` associative recall sequences."""
    half_v = (vocab_size - 2) // 2
    SEP = vocab_size - 1
    xs, ys, mask = [], [], []
    for _ in range(batch_size):
        keys = torch.randperm(half_v)[:num_pairs] + 1
        vals = torch.randperm(half_v)[:num_pairs] + 1 + half_v
        ctx = torch.stack([keys, vals], dim=1).reshape(-1)
        q_perm = torch.randperm(num_pairs)
        qk = keys[q_perm]
        qv = vals[q_perm]
        queries = torch.stack([qk, qv], dim=1).reshape(-1)
        seq = torch.cat([ctx, torch.tensor([SEP]), queries])
        xs.append(seq[:-1])
        ys.append(seq[1:])
        m = torch.zeros_like(seq[:-1], dtype=torch.bool)
        # Answer positions in `ys` correspond to indices where `xs` holds a query key `qk`
        start_q = 2 * num_pairs + 1
        m[start_q::2] = True
        mask.append(m)
    return torch.stack(xs).to(device), torch.stack(ys).to(device), torch.stack(mask).to(device)


def run_mqar_ablation(device: torch.device) -> dict:
    vocab_size = 128
    num_pairs = 12
    results = {}
    for use_clutch, name in [(False, "no_clutch"), (True, "symplectic_clutch")]:
        torch.manual_seed(42)
        m = IMFNextGenPolytopeLM(
            vocab_size=vocab_size,
            d_model=128,
            num_layers=3,
            num_heads=4,
            num_experts=4,
            top_k=2,
            use_symplectic_clutch=use_clutch,
            use_block_diagonal_clutch=use_clutch,
            use_sym2_memory=use_clutch,
        ).to(device)
        if use_clutch and m.clutch_beta is not None:
            m.clutch_beta.data.fill_(0.25)
        opt = torch.optim.AdamW(m.parameters(), lr=3e-3, betas=(0.9, 0.95), weight_decay=0.01)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=500, eta_min=2e-4)
        m.train()
        for _ in range(500):
            xb, yb, mb = make_mqar_batch(64, num_pairs, vocab_size, device)
            logits, _ = m(xb)
            loss = F.cross_entropy(logits[mb], yb[mb])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step()
            sched.step()
            m.update_router_biases(gamma=0.10)
        m.eval()
        torch.manual_seed(999)
        with torch.no_grad():
            xb, yb, mb = make_mqar_batch(128, num_pairs, vocab_size, device)
            logits_ev, _ = m(xb)
            preds = logits_ev[mb].argmax(dim=-1)
            acc = float((preds == yb[mb]).float().mean().item())
        results[name] = round(acc, 4)
        del m
    return results


def run_reversal_asymmetry_check(device: torch.device) -> dict:
    """Verifies causal antisymmetric Liewedge + SymplecticClutch distinguishes `(a, b) -> c` from `(b, a) -> d`."""
    vocab_size = 64
    torch.manual_seed(7)
    m = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=96,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    opt = m.make_optimizer(lr_muon=0.015, lr_adamw=1.5e-3)
    pairs_fwd = [(i, i + 16, i + 32) for i in range(1, 15)]
    pairs_rev = [(i + 16, i, i + 46) for i in range(1, 15)]
    all_rules = pairs_fwd + pairs_rev
    seqs = torch.tensor([[a, b, 63, out] for (a, b, out) in all_rules], dtype=torch.long, device=device)
    for _ in range(180):
        lg, _ = m(seqs[:, :-1])
        loss = F.cross_entropy(lg[:, -1, :], seqs[:, -1])
        opt.zero_grad()
        loss.backward()
        opt.step()
    m.eval()
    with torch.no_grad():
        preds = m(seqs[:, :-1])[0][:, -1, :].argmax(dim=-1)
        acc = float((preds == seqs[:, -1]).float().mean().item())
    return {"ordered_pair_disambiguation_acc": round(acc, 4)}


def eval_lean4_next_token_acc(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device) -> dict:
    lean_files = sorted(glob.glob("lean/IMF/*.lean"))[:8]
    corpus_ids = []
    for p in lean_files:
        corpus_ids.extend(tok.encode(Path(p).read_text(encoding="utf-8", errors="ignore")))
    t_ids = torch.tensor(corpus_ids[:4096], dtype=torch.long, device=device)
    T = 128
    top1_hits, top5_hits, total = 0, 0, 0
    with torch.inference_mode(), torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        for s in range(0, t_ids.numel() - T - 1, T):
            xb = t_ids[s : s + T].unsqueeze(0)
            yb = t_ids[s + 1 : s + T + 1].unsqueeze(0)
            lg, _ = model(xb)
            top5 = lg.topk(5, dim=-1).indices
            top1_hits += int((top5[:, :, 0] == yb).sum().item())
            top5_hits += int((top5 == yb.unsqueeze(-1)).any(dim=-1).sum().item())
            total += T
    return {
        "lean4_top1_acc": round(top1_hits / max(1, total), 4),
        "lean4_top5_acc": round(top5_hits / max(1, total), 4),
    }


def eval_dual_e8_coprocessor_and_prompts(tok: CodeBPETokenizer, device: torch.device) -> dict:
    torch.cuda.empty_cache()
    mem0 = torch.cuda.memory_allocated()
    e8_teacher = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_nextgen_clutch_768d_e8_plq.imf", device=device
    )
    e8_drafter = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_symplectic_drafter_15m_e8_plq.imf", device=device
    )
    dual_vram_mib = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)

    lean_acc = eval_lean4_next_token_acc(e8_teacher, tok, device)

    code_instructions = [
        "Write a Python function to reverse a string.",
        "Write a Python function to compute the factorial of n.",
        "Write a Python function to check if a number is even.",
        "Write a Python function to find the maximum element in a list.",
        "Write a Python function to sum all numbers in a list.",
    ]
    ast_valid = 0
    ttfts_ms = []
    spec_rates = []
    tot_toks = 0
    tot_spec_sec = 0.0
    samples = []

    with torch.inference_mode(), torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        # Warmup
        w_ids = torch.tensor([tok.encode("### Instruction:\nWrite a function.\n### Response:\n")], dtype=torch.long, device=device)
        _ = e8_teacher.generate_speculative(e8_drafter, w_ids, max_new_tokens=8, K=4, temperature=0.0)
        torch.cuda.synchronize()

        for instr in code_instructions:
            prompt = f"### Instruction:\n{instr}\n### Response:\n"
            p_ids = torch.tensor([tok.encode(prompt)], dtype=torch.long, device=device)

            # Measure TTFT (prefill + first token)
            torch.cuda.synchronize()
            t_ttft0 = time.perf_counter()
            lg0, st0 = e8_teacher.forward_cached(p_ids, state=None)
            _ = lg0[:, -1:, :].argmax(dim=-1)
            torch.cuda.synchronize()
            ttfts_ms.append((time.perf_counter() - t_ttft0) * 1000.0)

            # Measure dual-2bit speculative generation
            t_s0 = time.perf_counter()
            out_ids, stats = e8_teacher.generate_speculative(
                e8_drafter, p_ids, max_new_tokens=48, K=4, temperature=0.0, return_stats=True
            )
            torch.cuda.synchronize()
            tot_spec_sec += time.perf_counter() - t_s0
            tot_toks += 48
            spec_rates.append(stats["accept_rate"])

            gen_txt = tok.decode(out_ids[0, p_ids.size(1) :].tolist())
            if "### Instruction:" in gen_txt:
                gen_txt = gen_txt.split("### Instruction:")[0]
            gen_txt = gen_txt.strip()
            is_valid = False
            try:
                ast.parse(gen_txt)
                is_valid = True
                ast_valid += 1
            except SyntaxError:
                pass
            samples.append({"instruction": instr, "completion": gen_txt, "ast_valid": is_valid})

    return {
        "dual_e8_total_vram_mib": round(dual_vram_mib, 2),
        "mean_ttft_ms": round(sum(ttfts_ms) / len(ttfts_ms), 2),
        "dual_e8_speculative_tok_s": round(tot_toks / max(1e-6, tot_spec_sec), 1),
        "dual_e8_mean_accept_rate": round(sum(spec_rates) / len(spec_rates), 3),
        "python_ast_valid_rate": round(ast_valid / len(code_instructions), 2),
        **lean_acc,
        "samples": samples,
    }


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")

    mqar = run_mqar_ablation(device)
    rev = run_reversal_asymmetry_check(device)

    bf16_teacher = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_nextgen_clutch_768d_2k.imf", device=device
    )
    bf16_lean = eval_lean4_next_token_acc(bf16_teacher, tok, device)
    del bf16_teacher
    torch.cuda.empty_cache()

    dual_e8 = eval_dual_e8_coprocessor_and_prompts(tok, device)

    report = {
        "mqar_12pairs": mqar,
        "reversal_asymmetry": rev,
        "teacher_768d_bf16_lean4": bf16_lean,
        "dual_e8_coprocessor": dual_e8,
    }
    Path("benchmark_results/clutch_downstream_eval.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
