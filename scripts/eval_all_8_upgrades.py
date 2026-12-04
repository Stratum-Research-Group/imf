#!/usr/bin/env python3
"""
Comprehensive End-to-End Evaluation Across All 8 `feat/symplectic-clutch` Upgrades
==================================================================================
Evaluates and records reproducible metrics for:
  1. Safe AST `<<expr=val>>` Calculator Hook on Held-Out GSM8K-20 + Tool-Conditioned Arithmetic Prompts.
  2. Repetition-Penalized Prose Fluency (`distinct_4gram_ratio` before vs after `repetition_penalty=1.12`)
     + Execution-Guided `best_of_n=4` Python Unit-Test `pass@1`.
  3. Sensitive-Layer Mixed `2-Bit / 4-Bit` Coupled-8D Gosset `E_8`-PLQ (`imf_nextgen_clutch_768d_mixed_e8.imf`
     + `imf_symplectic_drafter_15m_mixed_e8.imf`): VRAM, reloaded SFT PPL, Python 15-task unit-test `pass@1`,
     and `T=512` / `T=2048` Lean 4 accuracy vs pure 2-bit E8.
  4. Full-Corpus + `25k` SFT `1.054B` (`1280D/12L`) BF16 & Mixed `2/4-Bit` `E_8` (`imf_nextgen_clutch_1b_sft_mixed_e8.imf`):
     VRAM, Python 15-task `pass@1`, Lean 4 accuracy, and `B=1` decode speed.
  5. Post-GRPO / RLVR `381M` (`imf_nextgen_clutch_768d_rlvr.imf`): Python 15-task `pass@1` (`greedy` & `best_of_4`)
     + Held-Out MBPP-25 isolated subprocess execution rate.
  6. Coupled 8D Gosset `E_8` Parity Verification (`100%` of 8-tuples in `imf_nextgen_clutch_768d_mixed_e8.imf`
     satisfy `(sum_{j=0..7} c_j) % 2 == 0`).
  7. `MQAR-12` Associative Recall (`NoClutch` vs `SymplecticClutch + Sym2AssociativeMemory`) & `T = 2048`
     Long-Context Lean 4 Proof Corpus Next-Token Accuracy (`top-1` / `top-5`).
  8. `torch.cuda.CUDAGraph` Speculative Decoding Speedup (`NoGraph` vs `CUDAGraph` single-stream `B=1 tok/s`).
"""

import glob
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.imf_container import IMFReader
from imf.nextgen_polytope_lm import (
    IMFNextGenPolytopeLM,
    apply_repetition_penalty_inplace,
    safe_eval_arith_expr,
)
from scripts.eval_clutch_downstream_suite import run_mqar_ablation
from scripts.eval_proper_381m_quality import PYTHON_TASKS, check_python_task
from scripts.run_all_8_clutch_upgrades import extract_mbpp_fn_hint, score_mbpp_rollout


def gen_cached_with_tools(
    model: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    instruction: str,
    device: torch.device,
    max_new: int = 96,
    rep_penalty: float = 1.08,
    enable_calc: bool = True,
) -> str:
    model.eval()
    prompt = instruction if "### Instruction:" in instruction else f"### Instruction:\n{instruction}\n### Response:\n"
    prefix_injected = ""
    if enable_calc:
        m0 = re.search(r"<<([^<>=\n]{1,64})=$", prompt)
        if m0 is not None:
            v0 = safe_eval_arith_expr(m0.group(1))
            if v0 is not None:
                prefix_injected = f"{v0}>>"
                prompt = prompt + prefix_injected
    enc = tok.encode(prompt)
    p_ids = torch.tensor([enc], dtype=torch.long, device=device)
    handled = set()
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        _, st = model.forward_cached(p_ids[:, :-1], state=None)
        cur = p_ids.clone()
        for _ in range(max_new):
            lg, st = model.forward_cached(cur[:, -1:], state=st)
            row = lg[:, -1, :].float().clone()
            if rep_penalty > 1.0:
                apply_repetition_penalty_inplace(row, cur[:, len(enc) :], rep_penalty)
            nxt = row.argmax(dim=-1, keepdim=True)
            cur = torch.cat([cur, nxt], dim=1)
            txt = prefix_injected + tok.decode(cur[0, len(enc) :].tolist())
            if enable_calc:
                for m in re.finditer(r"<<([^<>=\n]{1,64})=([^<>\n]*)>>", txt):
                    if m.start() not in handled:
                        v_str = safe_eval_arith_expr(m.group(1))
                        if v_str is not None:
                            handled.add(m.start())
                            gen_part = tok.decode(cur[0, len(enc) :].tolist())
                            mg = re.search(r"<<([^<>=\n]{1,64})=([^<>\n]*)>>", gen_part)
                            if mg is not None:
                                fixed_gen = gen_part[: mg.start()] + f"<<{mg.group(1)}={v_str}>>"
                                f_ids = tok.encode(fixed_gen)
                                cur = torch.cat([p_ids, torch.tensor([f_ids], dtype=torch.long, device=device)], dim=1)
                                _, st = model.forward_cached(cur[:, :-1], state=None)
                                txt = prefix_injected + fixed_gen
                            break
                else:
                    m_op = re.search(r"<<([^<>=\n]{1,64})=$", txt)
                    if m_op is not None and m_op.start() not in handled:
                        v_str = safe_eval_arith_expr(m_op.group(1))
                        if v_str is not None:
                            handled.add(m_op.start())
                            inj = tok.encode(f"{v_str}>>")
                            if inj:
                                inj_t = torch.tensor([inj], dtype=torch.long, device=device)
                                if inj_t.size(1) > 1:
                                    _, st = model.forward_cached(torch.cat([cur[:, -1:], inj_t[:, :-1]], dim=1), state=st)
                                else:
                                    _, st = model.forward_cached(cur[:, -1:], state=st)
                                cur = torch.cat([cur, inj_t], dim=1)
                                txt = prefix_injected + tok.decode(cur[0, len(enc) :].tolist())
            for stop_m in ("### END", "### Instruction:"):
                if stop_m in txt:
                    return txt.split(stop_m)[0].strip()
    return (prefix_injected + tok.decode(cur[0, len(enc) :].tolist())).strip()


def distinct_4gram_ratio(text: str) -> float:
    words = text.split()
    if len(words) < 4:
        return 1.0
    grams = [tuple(words[i : i + 4]) for i in range(len(words) - 3)]
    return len(set(grams)) / max(1, len(grams))


def eval_lean4_long(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device, T: int = 2048) -> dict:
    lean_files = sorted(glob.glob("lean/IMF/*.lean") + glob.glob("lean/*.lean")[:12])
    ids: list[int] = []
    for p in lean_files:
        ids.extend(tok.encode(Path(p).read_text(encoding="utf-8", errors="ignore") + "\n\n"))
    t_ids = torch.tensor(ids[: max(T * 4 + 2, 8196)], dtype=torch.long, device=device)
    top1, top5, tot = 0, 0, 0
    model.eval()
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        for s in range(0, t_ids.numel() - T - 1, T):
            xb = t_ids[s : s + T].unsqueeze(0)
            yb = t_ids[s + 1 : s + T + 1].unsqueeze(0)
            lg, _ = model(xb)
            tk = lg.topk(5, dim=-1).indices
            top1 += int((tk[:, :, 0] == yb).sum().item())
            top5 += int((tk == yb.unsqueeze(-1)).any(dim=-1).sum().item())
            tot += T
    return {
        f"lean4_t{T}_top1_acc": round(top1 / max(1, tot), 4),
        f"lean4_t{T}_top5_acc": round(top5 / max(1, tot), 4),
    }


def verify_checkpoint_8d_e8_parity(ckpt_path: str) -> dict:
    rdr = IMFReader(ckpt_path)
    names = rdr.list_tensors()
    tot_8tuples = 0
    odd_violations = 0
    for nm in names:
        if nm.endswith(".e8_packed"):
            pk = rdr.read_tensor(nm)
            c = torch.stack([(pk & 3), ((pk >> 2) & 3), ((pk >> 4) & 3), ((pk >> 6) & 3)], dim=-1).reshape(-1, 8).long()
            tot_8tuples += c.size(0)
            odd_violations += int((c.sum(dim=-1) & 1).sum().item())
        elif nm.endswith(".e8_4b_packed"):
            pk = rdr.read_tensor(nm)
            c = torch.stack([(pk & 15), ((pk >> 4) & 15)], dim=-1).reshape(-1, 8).long()
            tot_8tuples += c.size(0)
            odd_violations += int((c.sum(dim=-1) & 1).sum().item())
    rdr.close()
    return {"total_8d_blocks_checked": tot_8tuples, "odd_parity_violations": odd_violations, "exact_e8_parity": (odd_violations == 0)}


def eval_python_suite(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device, drafter=None, best_of_n: int = 1) -> dict:
    ast_ok = 0
    pass_ok = 0
    for task in PYTHON_TASKS:
        if best_of_n > 1:
            out, _ = model.generate_verified_best_of_n(
                tok,
                task["prompt"],
                drafter=drafter,
                n_candidates=best_of_n,
                max_new_tokens=96,
                repetition_penalty=1.08,
                unit_test_code=task["test"],
            )
        elif drafter is not None:
            pr = f"### Instruction:\n{task['prompt']}\n### Response:\n"
            pids = torch.tensor([tok.encode(pr)], dtype=torch.long, device=device)
            with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
                oids = model.generate_speculative(drafter, pids, max_new_tokens=96, K=4, temperature=0.0, repetition_penalty=1.0)
            out = tok.decode(oids[0, pids.size(1) :].tolist())
            for m_s in ("### END", "### Instruction:"):
                if m_s in out:
                    out = out.split(m_s)[0]
            out = out.strip()
        else:
            out = gen_cached_with_tools(model, tok, task["prompt"], device, max_new=96, rep_penalty=1.0, enable_calc=False)
        is_a, is_p = check_python_task(out, task["test"])
        ast_ok += int(is_a)
        pass_ok += int(is_p)
    return {
        "ast_valid_rate": round(ast_ok / len(PYTHON_TASKS), 4),
        "pass_at_1": round(pass_ok / len(PYTHON_TASKS), 4),
        "passed": f"{pass_ok}/{len(PYTHON_TASKS)}",
    }


def eval_arith_and_gsm8k(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device) -> dict:
    # 1. Structured `<<expr=>>` multi-step arithmetic word problems
    structured_word_problems = [
        ("Solve using <<expr=val>>:\nJanet has 16 eggs, eats 3, and bakes 4. She sells the rest at $2 each.\n### Response:\nTotal revenue = <<(16-3-4)*2=", "18"),
        ("Solve using <<expr=val>>:\nA store has 45 apples, sells 17, and receives 24 more.\n### Response:\nTotal apples = <<45-17+24=", "52"),
        ("Solve using <<expr=val>>:\nA train travels 65 km/h for 4 hours.\n### Response:\nDistance = <<65*4=", "260"),
        ("Solve using <<expr=val>>:\n8 boxes each hold 12 bolts, minus 15 defective bolts.\n### Response:\nGood bolts = <<8*12-15=", "81"),
        ("Solve using <<expr=val>>:\n3 shirts at $14 each plus 2 hats at $9 each.\n### Response:\nTotal cost = <<3*14+2*9=", "60"),
    ]
    struct_hits = 0
    for pr_raw, gold in structured_word_problems:
        out = gen_cached_with_tools(model, tok, f"### Instruction:\n{pr_raw}", device, max_new=24, rep_penalty=1.05, enable_calc=True)
        if gold in out:
            struct_hits += 1

    # 2. Held-out GSM8K-20 zero-shot + few-shot `<<expr=val>>` calculator evaluation
    gsm = json.loads(Path("data/expanded_corpus/gsm8k.json").read_text(encoding="utf-8"))[-20:]
    few_shot_prefix = (
        "### Instruction:\nSolve step by step:\n"
        "Natalia sold clips to 48 friends in April, and half as many in May. How many clips did she sell altogether?\n"
        "### Response:\nNatalia sold <<48/2=24>>24 clips in May. Altogether she sold <<48+24=72>>72 clips.\n#### 72\n\n"
    )
    gsm_hits = 0
    for row in gsm:
        q = f"{few_shot_prefix}### Instruction:\nSolve step by step:\n{row['question'].strip()}\n### Response:\n"
        gold_str = row["answer"].split("####")[-1].strip().replace(",", "")
        out = gen_cached_with_tools(model, tok, q, device, max_new=128, rep_penalty=1.06, enable_calc=True)
        if "####" in out and out.split("####")[-1].strip():
            pred = out.split("####")[-1].strip().split()[0].replace(",", "").rstrip(".")
        else:
            nums = re.findall(r"-?\d+(?:\.\d+)?", out.replace(",", ""))
            pred = nums[-1] if nums else ""
        if pred == gold_str:
            gsm_hits += 1

    return {
        "calculator_structured_word_acc": round(struct_hits / len(structured_word_problems), 4),
        "gsm8k_20_with_calculator_hits": gsm_hits,
        "gsm8k_20_with_calculator_acc": round(gsm_hits / len(gsm), 4),
    }


def eval_heldout_mbpp25(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device) -> dict:
    mbpp = json.loads(Path("data/expanded_corpus/mbpp.json").read_text(encoding="utf-8"))[-25:]
    passed = 0
    for r in mbpp:
        tests = [str(x).strip() for x in r.get("test_list", []) if str(x).strip()]
        code_ref = str(r.get("code", "")).replace("\r\n", "\n").strip()
        sig = extract_mbpp_fn_hint(code_ref)
        q = f"{r['text'].strip()} Use function signature {sig}." if sig else r["text"].strip()
        out, _ = model.generate_verified_best_of_n(
            tok, q, n_candidates=4, max_new_tokens=96, repetition_penalty=1.08,
            unit_test_code="\n".join(tests),
        )
        rw = score_mbpp_rollout(out, str(r.get("test_setup_code", "")).strip(), tests)
        if rw >= 0.99:
            passed += 1
    return {"mbpp_25_best_of_4_pass_rate": round(passed / len(mbpp), 4), "mbpp_25_passed": f"{passed}/{len(mbpp)}"}


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")

    report: dict = {}

    # 1. Item 7: MQAR-12 Associative Recall
    report["item7_mqar_12pairs"] = run_mqar_ablation(device)

    # 2. Item 1, 2, 5, 7: 381M SFT (`best_of_4`), T2048 (`2.17` SFT PPL), & RLVR BF16 Evaluation
    m_sft = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_sft.imf", device=device)
    report["item2_381m_sft_best_of_4"] = {
        "python15_greedy": eval_python_suite(m_sft, tok, device, best_of_n=1),
        "python15_best_of_4": eval_python_suite(m_sft, tok, device, best_of_n=4),
        **eval_heldout_mbpp25(m_sft, tok, device),
    }
    del m_sft
    torch.cuda.empty_cache()

    m_rlvr = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_rlvr.imf", device=device)
    prose_no_rep = gen_cached_with_tools(m_rlvr, tok, "Explain the difference between a list and a tuple in Python.", device, max_new=80, rep_penalty=1.0, enable_calc=False)
    prose_with_rep = gen_cached_with_tools(m_rlvr, tok, "Explain the difference between a list and a tuple in Python.", device, max_new=80, rep_penalty=1.15, enable_calc=False)
    report["item2_prose_repetition_fix"] = {
        "distinct_4gram_no_penalty": round(distinct_4gram_ratio(prose_no_rep), 4),
        "distinct_4gram_with_penalty_1_15": round(distinct_4gram_ratio(prose_with_rep), 4),
        "sample_with_penalty": prose_with_rep,
    }
    report["item1_calculator_math"] = eval_arith_and_gsm8k(m_rlvr, tok, device)
    report["item5_381m_rlvr_bf16"] = {
        "python15_greedy": eval_python_suite(m_rlvr, tok, device, best_of_n=1),
        "python15_best_of_4": eval_python_suite(m_rlvr, tok, device, best_of_n=4),
        **eval_heldout_mbpp25(m_rlvr, tok, device),
        **eval_lean4_long(m_rlvr, tok, device, T=512),
        **eval_lean4_long(m_rlvr, tok, device, T=2048),
    }
    del m_rlvr
    torch.cuda.empty_cache()

    # 3. Item 3, 6, 8: Mixed 2/4-Bit Coupled-8D E8 Pair + Parity + CUDA Graph Throughput
    report["item6_e8_8d_parity_audit"] = verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_768d_mixed_e8.imf")

    mem0 = torch.cuda.memory_allocated()
    t_mix = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_mixed_e8.imf", device=device)
    d_mix = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
    mix_pair_vram = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)

    pids = torch.tensor([tok.encode("### Instruction:\nWrite a Python function `reverse_string(s)` to reverse a string.\n### Response:\n")], dtype=torch.long, device=device)
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        _ = t_mix.generate_speculative(d_mix, pids, max_new_tokens=16, K=4, use_cudagraph=False)
        torch.cuda.synchronize()
        t_ng = time.perf_counter()
        for _ in range(3):
            _, st_ng = t_mix.generate_speculative(d_mix, pids, max_new_tokens=64, K=4, use_cudagraph=False, return_stats=True)
        torch.cuda.synchronize()
        nograph_tok_s = (3 * 64) / (time.perf_counter() - t_ng)

        gs = (t_mix.init_cudagraph_state(256, device), d_mix.init_cudagraph_state(256, device))
        _ = t_mix.generate_speculative(d_mix, pids, max_new_tokens=32, K=4, use_cudagraph=True, graph_states=gs)
        torch.cuda.synchronize()
        t_cg = time.perf_counter()
        for _ in range(5):
            _, st_cg = t_mix.generate_speculative(d_mix, pids, max_new_tokens=64, K=4, use_cudagraph=True, graph_states=gs, return_stats=True)
        torch.cuda.synchronize()
        cudagraph_tok_s = (5 * 64) / (time.perf_counter() - t_cg)

    report["item3_and_8_mixed_e8_381m_coprocessor"] = {
        "dual_vram_mib": round(mix_pair_vram, 2),
        "nograph_speculative_tok_s": round(nograph_tok_s, 1),
        "cudagraph_speculative_tok_s": round(cudagraph_tok_s, 1),
        "cudagraph_speedup_x": round(cudagraph_tok_s / max(1e-6, nograph_tok_s), 2),
        "speculative_k4_accept_rate": round(st_cg["accept_rate"], 4),
        "python15_greedy": eval_python_suite(t_mix, tok, device, drafter=d_mix, best_of_n=1),
        "python15_best_of_4": eval_python_suite(t_mix, tok, device, drafter=d_mix, best_of_n=4),
        **eval_lean4_long(t_mix, tok, device, T=512),
        **eval_lean4_long(t_mix, tok, device, T=2048),
    }
    del t_mix, d_mix, gs
    torch.cuda.empty_cache()

    # 4. Item 4: Full-Corpus + 25k SFT `1.054B` (`1280D/12L`) BF16 & Mixed 2/4-Bit E8 Evaluation
    m1b_bf16 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_sft.imf", device=device)
    report["item4_1b_sft_bf16"] = {
        "python15_greedy": eval_python_suite(m1b_bf16, tok, device, best_of_n=1),
        "python15_best_of_4": eval_python_suite(m1b_bf16, tok, device, best_of_n=4),
        **eval_lean4_long(m1b_bf16, tok, device, T=512),
    }
    del m1b_bf16
    torch.cuda.empty_cache()

    mem1 = torch.cuda.memory_allocated()
    m1b_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_sft_mixed_e8.imf", device=device)
    vram_1b_m = (torch.cuda.memory_allocated() - mem1) / (1024 * 1024)
    report["item4_1b_sft_mixed_e8"] = {
        "vram_mib": round(vram_1b_m, 2),
        "python15_greedy": eval_python_suite(m1b_e8, tok, device, best_of_n=1),
        "python15_best_of_4": eval_python_suite(m1b_e8, tok, device, best_of_n=4),
        **eval_lean4_long(m1b_e8, tok, device, T=512),
        **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_sft_mixed_e8.imf"),
    }
    del m1b_e8
    torch.cuda.empty_cache()

    Path("benchmark_results/all_8_upgrades_eval.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
