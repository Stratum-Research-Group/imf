"""
Automated Task Evaluation Harness (HumanEval, MBPP, GSM8K) for Holographic LLMs.

Measures:
  - HumanEval (20 problems): Python syntax validity (ast.parse) & Pass@1 test execution
  - MBPP (20 problems): Python syntax validity & Pass@1 test execution
  - GSM8K (20 problems): Exact Match on final numeric answer (#### <ans>)

Saves results to benchmark_results/holographic_task_eval.json.
"""

import ast
import json
import os
import re
import subprocess
import sys

import torch

from imf.holographic_tokenizer import HolographicByteBPETokenizer
from imf.models.holographic_lm import HolographicLMFast


def _run_python_safe(code: str, timeout: float = 2.0) -> bool:
    try:
        res = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            timeout=timeout,
        )
        return res.returncode == 0
    except Exception:
        return False


def _is_valid_python(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def eval_humaneval(model: HolographicLMFast, tok: HolographicByteBPETokenizer, device: str, limit: int = 20) -> dict:
    with open("data/expanded_corpus/HumanEval.json", "r") as f:
        items = json.load(f)[:limit]

    valid_syntax = 0
    passed = 0
    for item in items:
        prompt = item["prompt"]
        p_ids = torch.tensor([tok.encode(prompt)], dtype=torch.long, device=device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
            gen = model.generate(p_ids, max_new_tokens=96, temperature=0.2, top_k=20)
        completion = tok.decode(gen[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        # Stop at next ### Instruction if generated
        completion = completion.split("###")[0]
        full_code = prompt + completion
        if _is_valid_python(full_code):
            valid_syntax += 1
        test_harness = f"{full_code}\n\n{item['test']}\ncheck({item['entry_point']})\n"
        if _run_python_safe(test_harness):
            passed += 1

    return {"total": len(items), "syntax_valid": valid_syntax, "pass_at_1": passed}


def eval_mbpp(model: HolographicLMFast, tok: HolographicByteBPETokenizer, device: str, limit: int = 20) -> dict:
    with open("data/expanded_corpus/mbpp.json", "r") as f:
        items = json.load(f)[:limit]

    valid_syntax = 0
    passed = 0
    for item in items:
        prompt = f"### Instruction:\n{item['text']}\n### Response:\n"
        p_ids = torch.tensor([tok.encode(prompt)], dtype=torch.long, device=device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
            gen = model.generate(p_ids, max_new_tokens=96, temperature=0.2, top_k=20)
        code = tok.decode(gen[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True).split("###")[0]
        if _is_valid_python(code):
            valid_syntax += 1
        tests = "\n".join(item.get("test_list", []))
        if tests and _run_python_safe(f"{code}\n\n{tests}\n"):
            passed += 1

    return {"total": len(items), "syntax_valid": valid_syntax, "pass_at_1": passed}


def eval_gsm8k(model: HolographicLMFast, tok: HolographicByteBPETokenizer, device: str, limit: int = 20) -> dict:
    with open("data/expanded_corpus/gsm8k.json", "r") as f:
        items = json.load(f)[:limit]

    exact = 0
    format_match = 0
    for item in items:
        gold_m = re.search(r"####\s*([-+]?\d[\d,\.]*)", item["answer"])
        gold = gold_m.group(1).replace(",", "") if gold_m else ""
        prompt = f"### Question:\n{item['question']}\n### Reasoning:\n"
        p_ids = torch.tensor([tok.encode(prompt)], dtype=torch.long, device=device)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device == "cuda")):
            gen = model.generate(p_ids, max_new_tokens=96, temperature=0.2, top_k=20)
        out = tok.decode(gen[0, p_ids.shape[1] :].tolist(), skip_special_tokens=True)
        pred_m = re.search(r"####\s*([-+]?\d[\d,\.]*)", out)
        if pred_m:
            format_match += 1
            if pred_m.group(1).replace(",", "") == gold:
                exact += 1

    return {"total": len(items), "cot_format_rate": round(format_match / len(items), 3), "exact_match": exact}


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = HolographicByteBPETokenizer.load("checkpoints/holographic_bpe_2048.json")
    ckpt_path = "checkpoints/holographic_fast_multidomain.pt"

    model = HolographicLMFast(vocab_size=tok.vocab_size, dim=640, num_layers=8, top_k=32).to(device)
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state_dict"], strict=False)
    model.eval()

    report = {
        "checkpoint": ckpt_path,
        "val_ppl": ckpt.get("val_ppl"),
        "humaneval_20": eval_humaneval(model, tok, device, limit=20),
        "mbpp_20": eval_mbpp(model, tok, device, limit=20),
        "gsm8k_20": eval_gsm8k(model, tok, device, limit=20),
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_task_eval.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
