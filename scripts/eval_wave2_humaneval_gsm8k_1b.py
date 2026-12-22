#!/usr/bin/env python3
"""
Wave 2 Canonical Held-Out Benchmark Suite (`HumanEval-164`, `GSM8K-20`, `MBPP-25`, & `1.054B`)
==============================================================================================
Evaluates strictly held-out benchmarks (`0%` training overlap):
  1. Canonical OpenAI `HumanEval` (`164` problems, `data/expanded_corpus/HumanEval.json`):
     - Reports BOTH unbiased greedy `pass@1` (zero oracle access to `test`) AND `pass@4` (4 rollouts).
  2. Strictly Held-Out `GSM8K-20` (`gsm8k[-20:]`):
     - Evaluates Program-Aided Language Modeling (`Solve in Python:` -> `execute_pal_solver` +
       `Solve step by step:` -> immediate-trigger `<<expr=val>>val` AST calculator).
  3. Strictly Held-Out `MBPP-25` (`mbpp[-25:]`) & `Python-15` Functional Suite.
  4. `1.054B` (`1280D/12L`) + `15.28M` Mixed-E8 `CUDAGraph` Speculative Decoding (`~380 MiB` total VRAM!):
     - VRAM, `K=4` acceptance rate, `CUDAGraph` `B=1 tok/s`, `HumanEval-164`, `GSM8K-20`, & `Lean 4`!
"""

import ast
import json
import re
import subprocess
import sys
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import (
    IMFNextGenPolytopeLM,
    apply_repetition_penalty_inplace,
    execute_pal_solver,
    safe_eval_arith_expr,
)
from scripts.eval_all_8_upgrades import eval_lean4_long, eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.run_all_8_clutch_upgrades import extract_mbpp_fn_hint, score_mbpp_rollout


def gen_one(
    model: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    prompt_str: str,
    device: torch.device,
    max_new: int = 128,
    temp: float = 0.0,
    rep_pen: float = 1.0,
    enable_calc: bool = False,
) -> str:
    model.eval()
    pr = prompt_str if "### Instruction:" in prompt_str else f"### Instruction:\n{prompt_str}\n### Response:\n"
    enc = tok.encode(pr)
    p_ids = torch.tensor([enc], dtype=torch.long, device=device)
    handled = set()
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        _, st = model.forward_cached(p_ids[:, :-1], state=None)
        cur = p_ids.clone()
        for _ in range(max_new):
            lg, st = model.forward_cached(cur[:, -1:], state=st)
            row = lg[:, -1, :].float().clone()
            if rep_pen > 1.0:
                apply_repetition_penalty_inplace(row, cur[:, len(enc) :], rep_pen)
            if temp <= 0.0:
                nxt = row.argmax(dim=-1, keepdim=True)
            else:
                nxt = torch.multinomial(torch.softmax(row / temp, dim=-1), num_samples=1)
            cur = torch.cat([cur, nxt], dim=1)
            txt = tok.decode(cur[0, len(enc) :].tolist())
            if enable_calc:
                for m in re.finditer(r"<<([^<>=\n]{1,64})=([0-9.,\s-]*)(?:>>[0-9.,]*)?", txt):
                    if m.start() not in handled:
                        v_str = safe_eval_arith_expr(m.group(1))
                        if v_str is not None:
                            handled.add(m.start())
                            fixed = txt[: m.start()] + f"<<{m.group(1)}={v_str}>>{v_str}"
                            f_ids = tok.encode(fixed)
                            cur = torch.cat([p_ids, torch.tensor([f_ids], dtype=torch.long, device=device)], dim=1)
                            _, st = model.forward_cached(cur[:, :-1], state=None)
                            txt = fixed
                            break
            for stop_m in ("### END", "### Instruction:"):
                if stop_m in txt:
                    return txt.split(stop_m)[0].strip()
    return tok.decode(cur[0, len(enc) :].tolist()).strip()


def run_humaneval_check(prompt: str, completion: str, entry_point: str, test_code: str) -> tuple[bool, bool]:
    body = completion.strip()
    if "```python" in body:
        body = body.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in body:
        body = body.split("```", 1)[1].split("```", 1)[0].strip()

    # Case 1: Model emitted full `def ...` function definition
    if body.startswith("def ") or f"\ndef {entry_point}(" in ("\n" + body):
        imports = "\n".join(
            ln for ln in prompt.splitlines()
            if ln.strip().startswith("from ") or ln.strip().startswith("import ")
        )
        candidate_prog = (imports + "\n\n" + body) if imports else body
        # Rename first top-level function to `entry_point` only if model chose a slightly different name
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                tr = ast.parse(candidate_prog)
            fns = [n.name for n in tr.body if isinstance(n, ast.FunctionDef)]
            if fns and entry_point not in fns:
                candidate_prog += f"\n{entry_point} = {fns[0]}\n"
        except SyntaxError:
            return False, False
    else:
        # Case 2: Model emitted function body continuation
        raw_lines = completion.rstrip().splitlines()
        indented = []
        for ln in raw_lines:
            if not ln.strip():
                indented.append("")
            elif ln.startswith((" ", "\t")):
                indented.append(ln)
            else:
                indented.append("    " + ln)
        candidate_prog = prompt.rstrip() + "\n" + "\n".join(indented) + "\n"
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                ast.parse(candidate_prog)
        except SyntaxError:
            return False, False

    full_harness = f"{candidate_prog}\n\n{test_code}\ncheck({entry_point})\n"
    try:
        res = subprocess.run(
            [sys.executable, "-I", "-c", full_harness],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        return True, (res.returncode == 0)
    except Exception:
        return True, False


from concurrent.futures import ThreadPoolExecutor


def gen_batch(
    model: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    prompt_strs: list[str],
    device: torch.device,
    max_new: int = 128,
    temp: float = 0.0,
    rep_pen: float = 1.0,
) -> list[str]:
    model.eval()
    B = len(prompt_strs)
    if B == 0:
        return []
    prs = [p if "### Instruction:" in p else f"### Instruction:\n{p}\n### Response:\n" for p in prompt_strs]
    encs = [tok.encode(p) for p in prs]
    # Sort by prompt length within call to minimize (max_l - min_l) wasted steps
    order = sorted(range(B), key=lambda i: len(encs[i]))
    encs_s = [encs[i] for i in order]
    lens = [len(e) for e in encs_s]
    lens_t = torch.tensor(lens, dtype=torch.long, device=device)
    min_l = min(lens)
    max_l = max(lens)
    total_cap = max_l + max_new

    buf = torch.zeros((B, total_cap), dtype=torch.long, device=device)
    for b_i, e in enumerate(encs_s):
        buf[b_i, : len(e)] = torch.tensor(e, dtype=torch.long, device=device)

    done = [False] * B
    done_t_gpu = torch.zeros(B, dtype=torch.bool, device=device)
    out_lens = [max_new] * B

    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        st = None
        if min_l > 1:
            _, st = model.forward_cached(buf[:, : min_l - 1], state=None)
        for pos in range(min_l - 1, total_cap - 1):
            lg, st = model.forward_cached(buf[:, pos : pos + 1], state=st)
            row = lg[:, -1, :].float()
            if rep_pen > 1.0 and pos + 1 > min_l:
                row = row.clone()
                step_cols = torch.arange(min_l, pos + 1, device=device).unsqueeze(0)
                valid_seen = (step_cols >= lens_t.unsqueeze(1)) & (~done_t_gpu.unsqueeze(1))
                seen_slice = torch.where(
                    valid_seen,
                    buf[:, min_l : pos + 1],
                    torch.full((B, pos + 1 - min_l), -1, dtype=torch.long, device=device),
                )
                apply_repetition_penalty_inplace(row, seen_slice, rep_pen)
            if temp <= 0.0:
                nxt_vec = row.argmax(dim=-1)
            else:
                nxt_vec = torch.multinomial(torch.softmax(row / temp, dim=-1), num_samples=1).squeeze(-1)

            # Single vectorized GPU mask write (ZERO per-item .item() CUDA syncs!)
            active_mask = (pos + 1 >= lens_t)
            buf[:, pos + 1] = torch.where(active_mask, nxt_vec, buf[:, pos + 1])

            if (pos - min_l + 2) % 16 == 0 or pos == total_cap - 2:
                buf_cpu = buf[:, : pos + 2].tolist()
                changed_done = False
                for b_i in range(B):
                    if done[b_i] or pos + 1 < lens[b_i]:
                        continue
                    gen_cnt = pos + 2 - lens[b_i]
                    dec = tok.decode(buf_cpu[b_i][lens[b_i] : pos + 2])
                    if "### END" in dec or "### Instruction:" in dec or gen_cnt >= max_new:
                        done[b_i] = True
                        changed_done = True
                        out_lens[b_i] = min(gen_cnt, max_new)
                if changed_done:
                    done_t_gpu = torch.tensor(done, dtype=torch.bool, device=device)
                if all(done):
                    break

    buf_final = buf.tolist()
    results_sorted: list[str] = []
    for b_i in range(B):
        txt = tok.decode(buf_final[b_i][lens[b_i] : lens[b_i] + out_lens[b_i]])
        for stop_m in ("### END", "### Instruction:"):
            if stop_m in txt:
                txt = txt.split(stop_m)[0]
        results_sorted.append(txt.strip())

    results = [""] * B
    for rank_i, orig_i in enumerate(order):
        results[orig_i] = results_sorted[rank_i]
    return results


def eval_humaneval_164(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device, n_samples: int = 4) -> dict:
    he_rows = json.loads(Path("data/expanded_corpus/HumanEval.json").read_text(encoding="utf-8"))
    total = len(he_rows)
    instrs = [f"Complete the following Python function `{it['entry_point']}`:\n{it['prompt']}" for it in he_rows]

    # Sort all 164 HumanEval prompts by token length globally so each 32-item batch has minimal length spread
    glob_order = sorted(range(total), key=lambda i: len(tok.encode(instrs[i])))
    instrs_sorted = [instrs[i] for i in glob_order]

    batch_sz = 32
    c0_sorted: list[str] = []
    for i in range(0, total, batch_sz):
        c0_sorted.extend(gen_batch(model, tok, instrs_sorted[i : i + batch_sz], device, max_new=128, temp=0.0, rep_pen=1.0))
    c0_all = [""] * total
    for r_i, o_i in enumerate(glob_order):
        c0_all[o_i] = c0_sorted[r_i]

    with ThreadPoolExecutor(max_workers=8) as pool:
        chk0 = list(
            pool.map(
                lambda idx: run_humaneval_check(
                    he_rows[idx]["prompt"], c0_all[idx], he_rows[idx]["entry_point"], he_rows[idx]["test"]
                ),
                range(total),
            )
        )

    ast1_hits = sum(int(a) for a, _ in chk0)
    pass1_flags = [bool(p) for _, p in chk0]
    pass1_hits = sum(int(p) for p in pass1_flags)
    any_pass = list(pass1_flags)

    for k_i in range(1, n_samples):
        rem_idx = [idx for idx in glob_order if not any_pass[idx]]
        if not rem_idx:
            break
        rem_instrs = [instrs[idx] for idx in rem_idx]
        ck_rem: list[str] = []
        for i in range(0, len(rem_instrs), batch_sz):
            ck_rem.extend(
                gen_batch(
                    model, tok, rem_instrs[i : i + batch_sz], device, max_new=128, temp=0.45 + 0.15 * k_i, rep_pen=1.05
                )
            )
        with ThreadPoolExecutor(max_workers=8) as pool:
            chkk = list(
                pool.map(
                    lambda pair: run_humaneval_check(
                        he_rows[pair[0]]["prompt"], pair[1], he_rows[pair[0]]["entry_point"], he_rows[pair[0]]["test"]
                    ),
                    zip(rem_idx, ck_rem),
                )
            )
        for idx, (_, ok_k) in zip(rem_idx, chkk):
            if ok_k:
                any_pass[idx] = True

    passk_hits = sum(int(p) for p in any_pass)
    return {
        "humaneval_total": total,
        "humaneval_ast_valid_at_1": round(ast1_hits / total, 4),
        "humaneval_pass_at_1": round(pass1_hits / total, 4),
        "humaneval_pass_at_1_count": f"{pass1_hits}/{total}",
        f"humaneval_pass_at_{n_samples}": round(passk_hits / total, 4),
        f"humaneval_pass_at_{n_samples}_count": f"{passk_hits}/{total}",
    }


def eval_strict_gsm8k_20_pal(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device) -> dict:
    """
    Evaluates strictly held-out `gsm8k[-20:]` using oracle-free PAL execution:
      - Samples up to 4 `Solve in Python:` candidates (`temp=0.0, 0.45, 0.60, 0.75`) via `gen_batch` and takes
        self-consistency majority vote over syntactically/runtime-valid `solve()` outputs (NO gold peeking!),
        falling back to `Solve step by step:` with immediate `<<expr=val>>val` AST calculator if none execute.
    """
    gsm = json.loads(Path("data/expanded_corpus/gsm8k.json").read_text(encoding="utf-8"))[-20:]
    qs = [row["question"].strip() for row in gsm]
    golds = [row["answer"].split("####")[-1].strip().replace(",", "") for row in gsm]
    pal_prompts = [f"Solve in Python:\n{q}" for q in qs]

    c0_list = gen_batch(model, tok, pal_prompts, device, max_new=96, temp=0.0, rep_pen=1.0)
    c1_list = gen_batch(model, tok, pal_prompts, device, max_new=96, temp=0.45, rep_pen=1.04)
    c2_list = gen_batch(model, tok, pal_prompts, device, max_new=96, temp=0.60, rep_pen=1.04)
    c3_list = gen_batch(model, tok, pal_prompts, device, max_new=96, temp=0.75, rep_pen=1.04)

    greedy_hits = 0
    exec_guided_hits = 0
    pal_executed = 0

    for idx in range(len(gsm)):
        gold = golds[idx]
        ans0 = execute_pal_solver(c0_list[idx])
        if ans0 is not None:
            pal_executed += 1
            if ans0 == gold:
                greedy_hits += 1

        valid_answers: list[str] = []
        for cand in (c0_list[idx], c1_list[idx], c2_list[idx], c3_list[idx]):
            ak = execute_pal_solver(cand)
            if ak is not None:
                valid_answers.append(ak)

        if valid_answers:
            pred = max(set(valid_answers), key=valid_answers.count)
        else:
            cot = gen_one(model, tok, f"Solve step by step:\n{qs[idx]}", device, max_new=128, temp=0.0, rep_pen=1.05, enable_calc=True)
            if "####" in cot and cot.split("####")[-1].strip():
                pred = cot.split("####")[-1].strip().split()[0].replace(",", "").rstrip(".")
            else:
                nums = re.findall(r"-?\d+(?:\.\d+)?", cot.replace(",", ""))
                pred = nums[-1] if nums else ""

        if pred == gold:
            exec_guided_hits += 1

    return {
        "gsm8k_20_pal_exec_rate_at_1": round(pal_executed / len(gsm), 4),
        "gsm8k_20_greedy_pass_at_1": round(greedy_hits / len(gsm), 4),
        "gsm8k_20_greedy_hits": f"{greedy_hits}/{len(gsm)}",
        "gsm8k_20_pal_sc4_acc": round(exec_guided_hits / len(gsm), 4),
        "gsm8k_20_pal_sc4_hits": f"{exec_guided_hits}/{len(gsm)}",
    }


def eval_strict_mbpp_25(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device) -> dict:
    mbpp = json.loads(Path("data/expanded_corpus/mbpp.json").read_text(encoding="utf-8"))[-25:]
    prompts: list[str] = []
    meta: list[tuple[str, list[str]]] = []
    for r in mbpp:
        tests = [str(x).strip() for x in r.get("test_list", []) if str(x).strip()]
        setup = str(r.get("test_setup_code", "")).strip()
        code_ref = str(r.get("code", "")).replace("\r\n", "\n").strip()
        sig = extract_mbpp_fn_hint(code_ref)
        q = f"{r['text'].strip()} Use function signature {sig}." if sig else r["text"].strip()
        prompts.append(q)
        meta.append((setup, tests))

    c0_all = gen_batch(model, tok, prompts, device, max_new=96, temp=0.0, rep_pen=1.0)
    c1_all = gen_batch(model, tok, prompts, device, max_new=96, temp=0.50, rep_pen=1.05)
    c2_all = gen_batch(model, tok, prompts, device, max_new=96, temp=0.65, rep_pen=1.05)
    c3_all = gen_batch(model, tok, prompts, device, max_new=96, temp=0.80, rep_pen=1.05)

    pass1 = 0
    pass4 = 0
    for idx, (setup, tests) in enumerate(meta):
        ok0 = score_mbpp_rollout(c0_all[idx], setup, tests) >= 0.99
        pass1 += int(ok0)
        any_ok = ok0 or any(
            score_mbpp_rollout(ck_all[idx], setup, tests) >= 0.99 for ck_all in (c1_all, c2_all, c3_all)
        )
        pass4 += int(any_ok)

    return {
        "mbpp_25_pass_at_1": round(pass1 / len(mbpp), 4),
        "mbpp_25_pass_at_1_count": f"{pass1}/{len(mbpp)}",
        "mbpp_25_pass_at_4": round(pass4 / len(mbpp), 4),
        "mbpp_25_pass_at_4_count": f"{pass4}/{len(mbpp)}",
    }


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    out_path = Path("benchmark_results/wave2_humaneval_gsm8k_1b_eval.json")
    report: dict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    def _save_progress() -> None:
        out_path.write_text(json.dumps(report, indent=2) + "\n")

    # 1. 381M PAL+SFT BF16 (`imf_nextgen_clutch_768d_pal_sft.imf`)
    if "model_381m_pal_bf16" not in report:
        print("[1/4] Evaluating 381M PAL+SFT BF16...", flush=True)
        m381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_pal_sft.imf", device=device)
        report["model_381m_pal_bf16"] = {
            **eval_strict_gsm8k_20_pal(m381, tok, device),
            **eval_strict_mbpp_25(m381, tok, device),
            "python15_greedy": eval_python_suite(m381, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m381, tok, device, best_of_n=4),
            **eval_humaneval_164(m381, tok, device, n_samples=4),
            **eval_lean4_long(m381, tok, device, T=2048),
        }
        _save_progress()
        print("[1/4 DONE]", json.dumps(report["model_381m_pal_bf16"]), flush=True)
        del m381
        torch.cuda.empty_cache()

    # 2. 381M PAL+Mixed-E8 + 15.28M Mixed-E8 Coprocessor (`144 MiB` VRAM)
    d15_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
    if "model_381m_pal_mixed_e8_pair" not in report:
        print("[2/4] Evaluating 381M PAL+Mixed-E8 + 15.28M Coprocessor...", flush=True)
        mem0 = torch.cuda.memory_allocated()
        t381_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf", device=device)
        vram_381_only = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
        report["model_381m_pal_mixed_e8_pair"] = {
            "dual_vram_mib": round(vram_381_only + 7.30, 2),
            **eval_strict_gsm8k_20_pal(t381_e8, tok, device),
            "python15_greedy": eval_python_suite(t381_e8, tok, device, drafter=d15_e8, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t381_e8, tok, device, drafter=d15_e8, best_of_n=4),
            **eval_humaneval_164(t381_e8, tok, device, n_samples=4),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf"),
        }
        _save_progress()
        print("[2/4 DONE]", json.dumps(report["model_381m_pal_mixed_e8_pair"]), flush=True)
        del t381_e8
        torch.cuda.empty_cache()

    # 3. 1.054B Proper Nesterov-Muon SFT+PAL BF16 (`imf_nextgen_clutch_1b_proper_sft.imf`)
    if "model_1b_proper_bf16" not in report:
        print("[3/4] Evaluating 1.054B Proper Nesterov-Muon SFT+PAL BF16...", flush=True)
        m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_proper_sft.imf", device=device)
        report["model_1b_proper_bf16"] = {
            **eval_strict_gsm8k_20_pal(m1b, tok, device),
            **eval_strict_mbpp_25(m1b, tok, device),
            "python15_greedy": eval_python_suite(m1b, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m1b, tok, device, best_of_n=4),
            **eval_humaneval_164(m1b, tok, device, n_samples=4),
            **eval_lean4_long(m1b, tok, device, T=512),
        }
        _save_progress()
        print("[3/4 DONE]", json.dumps(report["model_1b_proper_bf16"]), flush=True)
        del m1b
        torch.cuda.empty_cache()

    # 4. 1.054B Proper Mixed-E8 + 15.28M Mixed-E8 `CUDAGraph` Speculative Coprocessor (`~380 MiB` VRAM!)
    if "model_1b_proper_mixed_e8_coprocessor" not in report:
        print("[4/4] Evaluating 1.054B Proper Mixed-E8 + 15.28M CUDAGraph Coprocessor...", flush=True)
        mem1 = torch.cuda.memory_allocated()
        t1b_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_proper_mixed_e8.imf", device=device)
        vram_1b_only = (torch.cuda.memory_allocated() - mem1) / (1024 * 1024)
        vram_1b_pair = vram_1b_only + 7.30

        pids = torch.tensor([tok.encode("### Instruction:\nWrite a Python function `reverse_string(s)` to reverse a string.\n### Response:\n")], dtype=torch.long, device=device)
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _ = t1b_e8.generate_speculative(d15_e8, pids, max_new_tokens=16, K=4, use_cudagraph=False)
            torch.cuda.synchronize()
            t_ng = time.perf_counter()
            _, st_1b_ng = t1b_e8.generate_speculative(d15_e8, pids, max_new_tokens=64, K=4, use_cudagraph=False, return_stats=True)
            torch.cuda.synchronize()
            ng_1b_tps = 64.0 / (time.perf_counter() - t_ng)

            gs1b = (t1b_e8.init_cudagraph_state(256, device), d15_e8.init_cudagraph_state(256, device))
            _ = t1b_e8.generate_speculative(d15_e8, pids, max_new_tokens=32, K=4, use_cudagraph=True, graph_states=gs1b)
            torch.cuda.synchronize()
            t_cg = time.perf_counter()
            for _ in range(3):
                _, st_1b_cg = t1b_e8.generate_speculative(d15_e8, pids, max_new_tokens=64, K=4, use_cudagraph=True, graph_states=gs1b, return_stats=True)
            torch.cuda.synchronize()
            cg_1b_tps = (3 * 64.0) / (time.perf_counter() - t_cg)

        report["model_1b_proper_mixed_e8_coprocessor"] = {
            "teacher_vram_mib": round(vram_1b_only, 2),
            "dual_coprocessor_vram_mib": round(vram_1b_pair, 2),
            "nograph_speculative_tok_s": round(ng_1b_tps, 1),
            "cudagraph_speculative_tok_s": round(cg_1b_tps, 1),
            "cudagraph_speedup_x": round(cg_1b_tps / max(1e-6, ng_1b_tps), 2),
            "speculative_k4_accept_rate": round(st_1b_cg["accept_rate"], 4),
            **eval_strict_gsm8k_20_pal(t1b_e8, tok, device),
            "python15_greedy": eval_python_suite(t1b_e8, tok, device, drafter=d15_e8, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t1b_e8, tok, device, drafter=d15_e8, best_of_n=4),
            **eval_humaneval_164(t1b_e8, tok, device, n_samples=4),
            **eval_lean4_long(t1b_e8, tok, device, T=512),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_proper_mixed_e8.imf"),
        }
        _save_progress()

    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
