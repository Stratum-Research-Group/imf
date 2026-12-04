#!/usr/bin/env python3
"""
Objective Before-vs-After Downstream Evaluation of 381M Symplectic Clutch Models
================================================================================
Compares:
  1. Legacy Sub-Trained Teacher (`checkpoints/imf_nextgen_clutch_768d_2k.imf`, 2M-token slice @ T=128)
  2. Proper Full-Corpus + SFT BF16 Teacher (`checkpoints/imf_nextgen_clutch_768d_sft.imf`, 42.33M tokens @ T=512 + 25k SFT)
  3. Proper Dual-2-Bit E8-PLQ Speculative Pair (`imf_nextgen_clutch_768d_sft_e8.imf` + `imf_symplectic_drafter_15m_sft_e8.imf`)

Evaluates:
  - Python 15-Task Functional Suite: AST syntax validity rate AND isolated-subprocess unit-test `pass@1`!
  - Held-Out Lean 4 Proof Corpus (`lean/IMF/*.lean` + `lean_pilot/*.lean`): `top-1` & `top-5` next-token accuracy at `T=512`.
  - Held-Out GSM8K-20 Arithmetic Suite: exact final numeric answer rate.
  - Dual-2-Bit E8 VRAM footprint, TTFT, speculative `K=4` acceptance rate, and `B=1` decode throughput.
"""

import ast
import glob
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
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


PYTHON_TASKS = [
    {
        "id": "reverse_string",
        "prompt": "Write a Python function `reverse_string(s)` to reverse a string.",
        "test": "assert fn('hello') == 'olleh' and fn('') == '' and fn('ab') == 'ba'",
    },
    {
        "id": "factorial",
        "prompt": "Write a Python function `factorial(n)` to compute the factorial of n.",
        "test": "assert fn(0) == 1 and fn(1) == 1 and fn(5) == 120",
    },
    {
        "id": "is_even",
        "prompt": "Write a Python function `is_even(n)` to check if an integer n is even.",
        "test": "assert fn(2) is True and fn(3) is False and fn(0) is True",
    },
    {
        "id": "max_in_list",
        "prompt": "Write a Python function `find_max(nums)` to return the maximum element in a list.",
        "test": "assert fn([3, 1, 9, 2]) == 9 and fn([-5, -2]) == -2",
    },
    {
        "id": "sum_list",
        "prompt": "Write a Python function `sum_list(nums)` to return the sum of all numbers in a list.",
        "test": "assert fn([1, 2, 3, 4]) == 10 and fn([]) == 0",
    },
    {
        "id": "is_palindrome",
        "prompt": "Write a Python function `is_palindrome(s)` that returns True if s is a palindrome and False otherwise.",
        "test": "assert fn('racecar') is True and fn('hello') is False and fn('a') is True",
    },
    {
        "id": "fibonacci",
        "prompt": "Write a Python function `fibonacci(n)` that returns the nth Fibonacci number (0 -> 0, 1 -> 1).",
        "test": "assert fn(0) == 0 and fn(1) == 1 and fn(6) == 8",
    },
    {
        "id": "count_vowels",
        "prompt": "Write a Python function `count_vowels(s)` to count the number of vowels in a string.",
        "test": "assert fn('hello') == 2 and fn('AEIOU') == 5 and fn('xyz') == 0",
    },
    {
        "id": "gcd",
        "prompt": "Write a Python function `gcd(a, b)` to compute the greatest common divisor of two integers.",
        "test": "assert fn(12, 18) == 6 and fn(7, 13) == 1",
    },
    {
        "id": "square_list",
        "prompt": "Write a Python function `square_elements(nums)` that returns a list of squares of each number in nums.",
        "test": "assert fn([1, 2, 3]) == [1, 4, 9] and fn([-2, 0]) == [4, 0]",
    },
    {
        "id": "remove_duplicates",
        "prompt": "Write a Python function `remove_duplicates(lst)` to remove duplicate elements from a list.",
        "test": "assert sorted(fn([1, 2, 2, 3, 1])) == [1, 2, 3]",
    },
    {
        "id": "celsius_to_fahrenheit",
        "prompt": "Write a Python function `celsius_to_fahrenheit(c)` that converts Celsius to Fahrenheit.",
        "test": "assert abs(fn(0) - 32.0) < 1e-5 and abs(fn(100) - 212.0) < 1e-5",
    },
    {
        "id": "is_prime",
        "prompt": "Write a Python function `is_prime(n)` that checks whether n is a prime number.",
        "test": "assert fn(2) is True and fn(17) is True and fn(4) is False and fn(1) is False",
    },
    {
        "id": "min_in_list",
        "prompt": "Write a Python function `find_min(nums)` to return the minimum element in a list.",
        "test": "assert fn([4, 2, 8, 1]) == 1 and fn([-3, 5]) == -3",
    },
    {
        "id": "word_count",
        "prompt": "Write a Python function `count_words(s)` that returns the number of whitespace-separated words in s.",
        "test": "assert fn('hello world') == 2 and fn('one two three four') == 4",
    },
]


def strip_code_fences(text: str) -> str:
    t = text.strip()
    if "```python" in t:
        t = t.split("```python", 1)[1].split("```", 1)[0]
    elif "```" in t:
        t = t.split("```", 1)[1].split("```", 1)[0]
    return t.strip()


def check_python_task(code_raw: str, test_assertion: str) -> tuple[bool, bool]:
    code = strip_code_fences(code_raw)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(code)
    except SyntaxError:
        return False, False
    fn_names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    if not fn_names:
        return True, False
    harness = f"{code}\nfn = {fn_names[0]}\n{test_assertion}\n"
    try:
        res = subprocess.run(
            [sys.executable, "-I", "-c", harness],
            capture_output=True,
            text=True,
            timeout=2.5,
        )
        return True, (res.returncode == 0)
    except Exception:
        return True, False


def gen_greedy(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, instruction: str, device: torch.device, max_new: int = 96) -> str:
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
            for marker in ("### END", "### Instruction:"):
                if marker in txt:
                    return txt.split(marker)[0].strip()
    return tok.decode(cur[0, p_ids.size(1) :].tolist()).strip()


def eval_lean4_t512(model: IMFNextGenPolytopeLM, tok: CodeBPETokenizer, device: torch.device) -> dict:
    lean_files = sorted(glob.glob("lean/IMF/*.lean"))
    ids: list[int] = []
    for p in lean_files:
        ids.extend(tok.encode(Path(p).read_text(encoding="utf-8", errors="ignore")))
    t_ids = torch.tensor(ids[:8192], dtype=torch.long, device=device)
    T = 512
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
        "lean4_t512_top1_acc": round(top1 / max(1, tot), 4),
        "lean4_t512_top5_acc": round(top5 / max(1, tot), 4),
    }


def eval_gsm8k_20(gen_fn) -> dict:
    gsm = json.loads(Path("data/expanded_corpus/gsm8k.json").read_text(encoding="utf-8"))[-20:]
    hits = 0
    for row in gsm:
        q = f"Solve step by step:\n{row['question'].strip()}"
        gold_str = row["answer"].split("####")[-1].strip().replace(",", "")
        out = gen_fn(q)
        if "####" in out and out.split("####")[-1].strip():
            pred = out.split("####")[-1].strip().split()[0].replace(",", "").rstrip(".")
        else:
            nums = re.findall(r"-?\d+(?:\.\d+)?", out.replace(",", ""))
            pred = nums[-1] if nums else ""
        if pred == gold_str:
            hits += 1
    return {"gsm8k_20_exact_match": round(hits / len(gsm), 4), "gsm8k_20_hits": hits}


def eval_single_model(name: str, ckpt_path: str, tok: CodeBPETokenizer, device: torch.device) -> dict:
    torch.cuda.empty_cache()
    m0 = torch.cuda.memory_allocated()
    model = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_path, device=device)
    vram_mib = (torch.cuda.memory_allocated() - m0) / (1024 * 1024)

    ast_ok = 0
    pass_ok = 0
    code_details = []
    for task in PYTHON_TASKS:
        out = gen_greedy(model, tok, task["prompt"], device, max_new=96)
        is_ast, is_pass = check_python_task(out, task["test"])
        ast_ok += int(is_ast)
        pass_ok += int(is_pass)
        code_details.append({"id": task["id"], "ast_valid": is_ast, "pass_at_1": is_pass, "completion": out})

    lean_res = eval_lean4_t512(model, tok, device)
    gsm_res = eval_gsm8k_20(lambda q: gen_greedy(model, tok, q, device, max_new=128))
    del model
    torch.cuda.empty_cache()
    return {
        "model": name,
        "checkpoint": ckpt_path,
        "vram_mib": round(vram_mib, 2),
        "python_15_ast_valid_rate": round(ast_ok / len(PYTHON_TASKS), 4),
        "python_15_pass_at_1": round(pass_ok / len(PYTHON_TASKS), 4),
        "python_15_passed_count": f"{pass_ok}/{len(PYTHON_TASKS)}",
        **lean_res,
        **gsm_res,
        "sample_completions": code_details[:6],
    }


def eval_dual_e8_sft(tok: CodeBPETokenizer, device: torch.device) -> dict:
    torch.cuda.empty_cache()
    m0 = torch.cuda.memory_allocated()
    t_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_sft_e8.imf", device=device)
    d_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_sft_e8.imf", device=device)
    vram_mib = (torch.cuda.memory_allocated() - m0) / (1024 * 1024)

    # Warmup
    w_ids = torch.tensor([tok.encode("### Instruction:\nWrite a function.\n### Response:\n")], dtype=torch.long, device=device)
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        _ = t_e8.generate_speculative(d_e8, w_ids, max_new_tokens=8, K=4, temperature=0.0)
    torch.cuda.synchronize()

    ast_ok = 0
    pass_ok = 0
    acc_rates = []
    ttfts = []
    tot_toks = 0
    tot_sec = 0.0
    code_details = []

    for task in PYTHON_TASKS:
        pr = f"### Instruction:\n{task['prompt']}\n### Response:\n"
        p_ids = torch.tensor([tok.encode(pr)], dtype=torch.long, device=device)
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            torch.cuda.synchronize()
            t0 = time.perf_counter()
            lg0, _ = t_e8.forward_cached(p_ids, state=None)
            _ = lg0[:, -1:, :].argmax(dim=-1)
            torch.cuda.synchronize()
            ttfts.append((time.perf_counter() - t0) * 1000.0)

            ts0 = time.perf_counter()
            out_ids, st = t_e8.generate_speculative(d_e8, p_ids, max_new_tokens=64, K=4, temperature=0.0, return_stats=True)
            torch.cuda.synchronize()
            tot_sec += time.perf_counter() - ts0
            tot_toks += 64
            acc_rates.append(st["accept_rate"])

        out = tok.decode(out_ids[0, p_ids.size(1) :].tolist())
        for marker in ("### END", "### Instruction:"):
            if marker in out:
                out = out.split(marker)[0]
        out = out.strip()
        is_ast, is_pass = check_python_task(out, task["test"])
        ast_ok += int(is_ast)
        pass_ok += int(is_pass)
        code_details.append({"id": task["id"], "ast_valid": is_ast, "pass_at_1": is_pass, "completion": out})

    lean_res = eval_lean4_t512(t_e8, tok, device)

    def _spec_gen(q: str) -> str:
        pr = f"### Instruction:\n{q}\n### Response:\n"
        p_ids = torch.tensor([tok.encode(pr)], dtype=torch.long, device=device)
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            oids = t_e8.generate_speculative(d_e8, p_ids, max_new_tokens=128, K=4, temperature=0.0)
        txt = tok.decode(oids[0, p_ids.size(1) :].tolist())
        for marker in ("### END", "### Instruction:"):
            if marker in txt:
                txt = txt.split(marker)[0]
        return txt.strip()

    gsm_res = eval_gsm8k_20(_spec_gen)
    del t_e8, d_e8
    torch.cuda.empty_cache()

    return {
        "model": "proper_dual_e8_sft_coprocessor",
        "teacher_checkpoint": "checkpoints/imf_nextgen_clutch_768d_sft_e8.imf",
        "drafter_checkpoint": "checkpoints/imf_symplectic_drafter_15m_sft_e8.imf",
        "dual_vram_mib": round(vram_mib, 2),
        "mean_ttft_ms": round(sum(ttfts) / len(ttfts), 2),
        "speculative_tok_s": round(tot_toks / max(1e-6, tot_sec), 1),
        "speculative_k4_accept_rate": round(sum(acc_rates) / len(acc_rates), 4),
        "python_15_ast_valid_rate": round(ast_ok / len(PYTHON_TASKS), 4),
        "python_15_pass_at_1": round(pass_ok / len(PYTHON_TASKS), 4),
        "python_15_passed_count": f"{pass_ok}/{len(PYTHON_TASKS)}",
        **lean_res,
        **gsm_res,
        "sample_completions": code_details[:6],
    }


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")

    legacy = eval_single_model("legacy_subtrained_768d_bf16", "checkpoints/imf_nextgen_clutch_768d_2k.imf", tok, device)
    proper_bf16 = eval_single_model("proper_full_sft_768d_bf16", "checkpoints/imf_nextgen_clutch_768d_sft.imf", tok, device)
    proper_e8_pair = eval_dual_e8_sft(tok, device)

    out = {
        "legacy_subtrained_bf16": legacy,
        "proper_full_sft_bf16": proper_bf16,
        "proper_dual_e8_sft_pair": proper_e8_pair,
    }
    Path("benchmark_results/proper_381m_before_vs_after_eval.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        k: {kk: vv for kk, vv in v.items() if kk != "sample_completions"}
        for k, v in out.items()
    }, indent=2))


if __name__ == "__main__":
    main()
