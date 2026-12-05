"""
imf/python_docstring_verifier.py

Zero-Leakage Public Docstring & AST Repair Verifier for Code Synthesis
======================================================================
Strictly oracle-free verification and candidate reranking for `HumanEval` / `MBPP` / Python
synthesis:
  1. `repair_and_assemble_python_candidate(prompt, completion, entry_point)`:
     - Strips markdown fences and trailing truncated/unparseable lines (`while` line-pruning
       until `ast.parse` succeeds, rescuing BPE token-limit cutoffs!).
     - Ensures `entry_point` is defined and contains a reachable value-producing body.
  2. `extract_public_doctest_assertions(prompt, entry_point)`:
     - Parses ONLY `>>> ...` or `fn(...) == ...` / `fn(...) -> ...` examples written inside
       the user-visible `prompt` docstring (NEVER reads or touches held-out canonical `test`!).
  3. `score_candidate_public_doctests(prompt, completion, entry_point)`:
     - Executes the repaired candidate in an isolated `python -I -c` subprocess (`1.2s` timeout)
       against ONLY the public docstring assertions extracted from `prompt`, returning
       `(repaired_completion, ast_valid, fraction_public_doctests_passed)` so multi-sample
       decoding (`pass@1` via `best-of-K` public self-verification) selects a runtime-verified
       candidate with zero benchmark leakage!
"""

from __future__ import annotations

import ast
import doctest
import re
import subprocess
import sys
import warnings
from typing import List, Optional, Tuple


def _try_parse(src: str) -> Optional[ast.Module]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            return ast.parse(src)
    except SyntaxError:
        return None


def repair_and_assemble_python_candidate(prompt: str, completion: str, entry_point: str) -> Tuple[str, str, bool]:
    """
    Repairs trailing BPE-cutoff truncation / indentation mismatches and returns
    `(assembled_program, cleaned_completion, is_ast_valid)`.
    """
    body = completion.strip()
    if "```python" in body:
        body = body.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in body:
        body = body.split("```", 1)[1].split("```", 1)[0].strip()

    for stop_m in ("\n### ", "\ndef test_", "\nif __name__"):
        if stop_m in body:
            body = body.split(stop_m, 1)[0].rstrip()

    imports = "\n".join(
        ln
        for ln in prompt.splitlines()
        if ln.strip().startswith(("from ", "import "))
    )

    is_full_def = body.startswith("def ") or (f"\ndef {entry_point}(" in ("\n" + body))
    raw_lines = [ln.rstrip() for ln in body.splitlines()]

    # Iteratively prune trailing truncated lines (up to 6 lines) if `ast.parse` fails!
    for cut in range(min(len(raw_lines), 7)):
        cur_lines = raw_lines[: len(raw_lines) - cut] if cut > 0 else raw_lines
        if not any(ln.strip() for ln in cur_lines):
            break

        if is_full_def:
            cand_body = "\n".join(cur_lines)
            prog = (imports + "\n\n" + cand_body) if imports else cand_body
            tr = _try_parse(prog)
            if tr is not None:
                fns = [n.name for n in tr.body if isinstance(n, ast.FunctionDef)]
                if fns and entry_point not in fns:
                    prog = prog + f"\n{entry_point} = {fns[0]}\n"
                    cand_body = cand_body + f"\n{entry_point} = {fns[0]}\n"
                return prog, cand_body, True
        else:
            indented: List[str] = []
            for ln in cur_lines:
                if not ln.strip():
                    indented.append("")
                elif ln.startswith((" ", "\t")):
                    indented.append(ln)
                else:
                    indented.append("    " + ln)
            cand_body = "\n".join(indented)
            prog = prompt.rstrip() + "\n" + cand_body + "\n"
            tr = _try_parse(prog)
            if tr is not None:
                return prog, cand_body, True

    # Fallback: return unpruned candidate
    return prompt.rstrip() + "\n    pass\n", completion, False


def extract_public_doctest_assertions(prompt: str, entry_point: str) -> List[Tuple[str, str]]:
    """
    Extracts `(expr_src, expected_repr)` pairs strictly from the public `prompt` text
    using Python's `doctest.DocTestParser` plus `entry_point(...) == ...` / `-> ...` patterns.
    Zero access to any external test suite!
    """
    pairs: List[Tuple[str, str]] = []
    try:
        examples = doctest.DocTestParser().get_examples(prompt)
        for ex in examples:
            src = ex.source.strip()
            # Strip trailing `"""` or `'''` if `DocTestParser` absorbed closing docstring quotes into `want`
            want_lines = [
                ln.strip()
                for ln in ex.want.splitlines()
                if ln.strip() and not ln.strip().startswith(('"""', "'''"))
            ]
            want = want_lines[0] if len(want_lines) == 1 else ""
            if src and want and "Traceback" not in want and "\n" not in src and _try_parse(want) is not None:
                pairs.append((src, want))
    except Exception:
        pass

    if not pairs and entry_point:
        # Also parse `entry_point(...) == expected` or `entry_point(...) -> expected` in docstring prose
        pat = re.compile(rf"({re.escape(entry_point)}\([^\n]+?\))\s*(?:==|->|=>)\s*([^\n]+)")
        for m in pat.finditer(prompt):
            lhs = m.group(1).strip()
            rhs = m.group(2).strip().rstrip(".,;")
            if _try_parse(lhs) is not None and _try_parse(rhs) is not None:
                pairs.append((lhs, rhs))

    return pairs[:6]


def score_candidate_public_doctests(
    prompt: str,
    completion: str,
    entry_point: str,
    timeout_s: float = 1.2,
) -> Tuple[str, bool, float]:
    """
    Returns `(repaired_completion, is_ast_valid, public_score)` using ONLY `prompt`!
    `public_score` in `[0.0, 2.0]`:
      - `0.0`: syntax / AST invalid
      - `0.5`: AST valid + imports/module execute cleanly without runtime crash (when no doctests exist)
      - `1.0 + pass_frac`: AST valid + `pass_frac` (`0.0..1.0`) of public `>>>` doctests passed
        (+ `+0.05` bonus if body contains an explicit `return` or `yield` statement, breaking ties away from `pass`/`None`).
    """
    prog, repaired_comp, ast_ok = repair_and_assemble_python_candidate(prompt, completion, entry_point)
    if not ast_ok:
        return completion, False, 0.0

    has_return = ("return " in prog.split(f"def {entry_point}", 1)[-1]) or ("yield " in prog)
    ret_bonus = 0.05 if has_return else 0.0
    doctests = extract_public_doctest_assertions(prompt, entry_point)

    check_lines = [
        prog,
        "_pub_passed = 0",
        f"_pub_total = {len(doctests)}",
    ]
    for expr_s, want_s in doctests:
        check_lines.append("try:")
        check_lines.append(f"    _got = ({expr_s})")
        check_lines.append(f"    _exp = ({want_s})")
        check_lines.append(
            "    if _got == _exp or (isinstance(_got, float) and isinstance(_exp, (int, float)) and abs(_got - _exp) < 1e-5):"
        )
        check_lines.append("        _pub_passed += 1")
        check_lines.append("except Exception:")
        check_lines.append("    pass")
    check_lines.append("print(f'{_pub_passed}/{_pub_total}')")

    try:
        res = subprocess.run(
            [sys.executable, "-I", "-c", "\n".join(check_lines)],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        if res.returncode != 0:
            return repaired_comp, True, 0.25 + ret_bonus
        last = res.stdout.strip().splitlines()[-1]
        p_s, t_s = last.split("/")
        passed_n, total_n = int(p_s), int(t_s)
        if total_n == 0:
            return repaired_comp, True, 0.50 + ret_bonus
        return repaired_comp, True, 1.0 + (passed_n / float(total_n)) + ret_bonus
    except Exception:
        return repaired_comp, True, 0.10


def select_best_public_python_candidate(
    prompt: str,
    candidates: List[str],
    entry_point: str,
) -> Tuple[str, float]:
    """
    Oracle-free candidate selector: evaluates `candidates` strictly against `prompt`'s own
    public docstring examples and returns `(best_repaired_completion, best_public_score)`.
    """
    best_comp = candidates[0] if candidates else ""
    best_score = -1.0
    for cand in candidates:
        rep_c, _, sc = score_candidate_public_doctests(prompt, cand, entry_point)
        if sc > best_score:
            best_score = sc
            best_comp = rep_c
    return best_comp, best_score


def diagnose_public_doctest_failures(
    prompt: str,
    completion: str,
    entry_point: str,
    timeout_s: float = 1.2,
) -> Tuple[str, bool, str]:
    """
    Executes `completion` strictly against public `>>>` doctests extracted from `prompt` (zero test peeking!)
    and returns `(repaired_completion, all_public_passed, counterexample_diagnostic_str)`.
    """
    prog, repaired_comp, ast_ok = repair_and_assemble_python_candidate(prompt, completion, entry_point)
    if not ast_ok:
        return completion, False, "SyntaxError: incomplete or malformed Python function body."

    doctests = extract_public_doctest_assertions(prompt, entry_point)
    if not doctests:
        has_ret = ("return " in prog.split(f"def {entry_point}", 1)[-1]) or ("yield " in prog)
        if not has_ret:
            return repaired_comp, False, f"Function `{entry_point}` has no `return` statement."
        return repaired_comp, True, ""

    diag_lines = [prog, "_fails = []"]
    for expr_s, want_s in doctests:
        safe_lbl = expr_s.replace("\\", "\\\\").replace('"', '\\"')
        diag_lines.append("try:")
        diag_lines.append(f"    _got = ({expr_s})")
        diag_lines.append(f"    _exp = ({want_s})")
        diag_lines.append(
            "    _ok = (_got == _exp) or (isinstance(_got, float) and isinstance(_exp, (int, float)) and abs(_got - _exp) < 1e-5)"
        )
        diag_lines.append("    if not _ok:")
        diag_lines.append(f'        _fails.append(f"{safe_lbl} returned {{_got!r}}, expected {{_exp!r}}")')
        diag_lines.append("except Exception as _e:")
        diag_lines.append(f'    _fails.append(f"{safe_lbl} raised {{type(_e).__name__}}: {{_e}}")')
    diag_lines.append("print('ALL_OK' if not _fails else ' | '.join(_fails[:2]))")

    try:
        res = subprocess.run(
            [sys.executable, "-I", "-c", "\n".join(diag_lines)],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        if res.returncode != 0:
            err_tail = (res.stderr or "RuntimeError").strip().splitlines()[-1][:160]
            return repaired_comp, False, err_tail
        out_line = (res.stdout.strip().splitlines() or [""])[-1]
        if out_line == "ALL_OK":
            return repaired_comp, True, ""
        return repaired_comp, False, out_line[:240]
    except subprocess.TimeoutExpired:
        return repaired_comp, False, "TimeoutError: infinite loop on public docstring input."
    except Exception as exc:
        return repaired_comp, False, f"ExecutionError: {exc}"
