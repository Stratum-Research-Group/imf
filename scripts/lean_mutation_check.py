#!/usr/bin/env python3
"""
scripts/lean_mutation_check.py

Kernel-verified negative-control mutation checker across Lean 4 proof modules
(`lean/`, `docs/thesis/`, `proofs/lean/IMF/`).

Every mutation emits `#print axioms <mut_name>` so survival vs. failure is read directly from the
Lean 4 kernel's constant table (`sorryAx` present => mutation killed; `sorryAx` absent => mutation
survived; missing `#print axioms` response => batch bisected / retried standalone so parser aborts
can never masquerade as surviving mutations).

HARD GATES vs. REPORT-ONLY DETECTOR:
  1. [HARD GATE] Hypothesis-drop negative control (`drop_hyp`):
     For each explicit hypothesis binder `(h : P)` where `P` is a proposition/condition
     (not a typed value/carrier variable and `h` does not appear in later binders or the conclusion),
     delete `(h : P)` and require the untouched proof body to FAIL (`sorryAx`).
     If the mutated theorem compiles without `sorryAx`, `(h : P)` is decorative and the gate FAILS.
  2. [HARD GATE] Premise non-vacuity negative control (`vacuity`):
     For each theorem carrying at least one hypothesis binder, replace its conclusion with `False`
     and test whether contradiction automation (`contradiction`, `exfalso; assumption`, `omega`,
     `linarith`, `simp_all`) closes `False` from the hypotheses alone without `sorryAx`.
     If `False` compiles without `sorryAx`, the theorem's premises are contradictory and the gate FAILS.
  3. [REPORT-ONLY DETECTOR — NEVER A GATE] Bound/inequality tightening (`tighten_bound`):
     Tightens top-level `≤` to `<` or `≥` to `>` in conclusions and tests whether the untouched proof
     still compiles without `sorryAx`. Survivals are recorded as advisory slack-bound candidates in the
     JSON report; compilation failures are expected and ignored.

Note: Replacing the conclusion with `True` is deliberately NOT implemented — weakening the goal to `True`
causes genuine `exact`/`rw` proofs to fail with a type mismatch while letting `simp`/`decide` pass blindly.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "docs" / "reports" / "lean-faithfulness-ledger"))
from lean_parse import binder_parts, find_decls, split_binders, strip_comments  # noqa: E402

LIB_BLOCK_RE = re.compile(
    r'lean_lib\s+«([^»]+)»\s+where\s+srcDir\s*:=\s*"([^"]+)"\s+roots\s*:=\s*#\[(.*?)\]',
    flags=re.DOTALL,
)

VALUE_TYPES = {
    "ℕ", "ℤ", "ℚ", "ℝ", "ℂ", "Nat", "Int", "Rat", "Real", "Complex",
    "Bool", "Prop", "String", "Unit", "UInt8", "UInt16", "UInt32", "UInt64", "USize",
}

PROP_CUES = ("=", "≠", "<", "≤", ">", "≥", "∈", "∉", "⊆", "⊂", "∣", "↔", "∧", "∨", "¬", "∀", "∃")
PROP_PREFIXES = (
    "Is", "Has", "Nonempty", "Finite", "Infinite", "Subsingleton", "Nontrivial",
    "Injective", "Surjective", "Bijective", "Function.Injective", "Function.Surjective", "Function.Bijective",
    "Continuous", "Differentiable", "Measurable", "Convex", "Prime", "Nat.Prime", "Irreducible",
    "Commute", "SemiconjBy", "Disjoint", "Pairwise", "Satisfiable",
)

AXIOM_DEP_RE = re.compile(r"'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]", flags=re.DOTALL)
AXIOM_NONE_RE = re.compile(r"'([^']+)'\s+does not depend on any axioms")
UNKNOWN_CONST_RE = re.compile(r"[Uu]nknown (?:constant|identifier) [`']([^`']+)[`']")


def discover_lakefile_files() -> list[Path]:
    lake_txt = (REPO_ROOT / "lakefile.lean").read_text(encoding="utf-8")
    out: list[Path] = []
    for m in LIB_BLOCK_RE.finditer(lake_txt):
        src_dir, roots_raw = m.group(2), m.group(3)
        base = REPO_ROOT / src_dir
        for r in re.findall(r"`([A-Za-z0-9_.]+)", roots_raw):
            p = base / Path(*r.split(".")).with_suffix(".lean")
            if p.is_file():
                out.append(p)
    return sorted(set(out))


def is_proposition_binder(part: dict[str, Any], concl: str) -> bool:
    """Return True when `part` is an explicit `(h : P)` hypothesis binder whose identifier `h` is not in `concl`."""
    if part["bracket"] != "(":
        return False
    typ = part["type"].strip()
    if not typ or typ in VALUE_TYPES or typ.startswith((
        "Type", "Sort", "Fin ", "Matrix ", "List ", "Vector ", "Set ", "Finset ",
        "Submodule ", "Ideal ", "Subgroup ", "Polynomial ", "MvPolynomial ", "Equiv",
    )):
        return False
    for nm in part["names"]:
        if nm == "_":
            continue
        if re.search(rf"(?<![\w'.]){re.escape(nm)}(?![\w'])", concl):
            return False
    if any(c in typ for c in PROP_CUES):
        return True
    if any(typ.startswith(px) for px in PROP_PREFIXES):
        return True
    if len(part["names"]) == 1 and part["names"][0].startswith("h"):
        return True
    return False


def split_decl_chunk(chunk: str) -> tuple[str, str, str] | None:
    """Split declaration chunk (after `theorem <name>`) into `(sig, sep, body_plus_tail)` at top-level `:=` (skipping `let ... :=` bindings inside the return type)."""
    depth = 0
    pending_lets = 0
    i = 0
    n = len(chunk)
    while i < n:
        ch = chunk[i]
        if ch in "({[⦃":
            depth += 1
        elif ch in ")}]⦄":
            depth -= 1
        elif depth == 0:
            if (
                chunk.startswith("let", i)
                and (i == 0 or not (chunk[i - 1].isalnum() or chunk[i - 1] == "_"))
                and (i + 3 < n and chunk[i + 3] in " \n\t")
            ):
                pending_lets += 1
                i += 3
                continue
            if chunk.startswith(":=", i):
                if pending_lets > 0:
                    pending_lets -= 1
                    i += 2
                    continue
                return chunk[:i], ":=", chunk[i + 2 :]
        i += 1
    return None


def split_body_and_trailing(after_assign: str) -> tuple[str, str]:
    """Separate proof body from trailing `#print` / `end` / `namespace` / `variable` / `open` commands."""
    lines = after_assign.split("\n")
    cut_idx = len(lines)
    for idx, ln in enumerate(lines):
        if re.match(r"^\s*(#print|#check|#eval|end\b|namespace\b|section\b|noncomputable\s+section\b|set_option\b|variable\b|open\b|universe\b)", ln):
            cut_idx = idx
            break
    body = "\n".join(lines[:cut_idx]).rstrip()
    tail = "\n".join(lines[cut_idx:])
    return body, tail


def prepare_file_unit(filepath: Path, file_tag: str) -> dict[str, Any]:
    """Extract imports, baseline sentinel, and inline `#print axioms`-verified mutations for one file."""
    try:
        rel = str(filepath.relative_to(REPO_ROOT))
    except ValueError:
        rel = str(filepath)
    src = filepath.read_text(encoding="utf-8")
    clean, docs = strip_comments(src)
    src_lines = src.splitlines()
    clean_lines = clean.splitlines()
    work_lines = list(src_lines) if len(clean_lines) == len(src_lines) else list(clean_lines)

    imports: list[str] = []
    universes: list[str] = []
    for cln in clean_lines:
        m_imp = re.match(r"^\s*import\s+(.+)$", cln)
        if m_imp:
            for tok in m_imp.group(1).split():
                imports.append(tok.strip())
        m_univ = re.match(r"^\s*universe\s+(.+)$", cln)
        if m_univ:
            for u in m_univ.group(1).split():
                universes.append(u.strip())

    decls = find_decls(clean, docs)
    mutations: list[dict[str, Any]] = []
    insertions_by_after_line: dict[int, list[str]] = {}
    mut_counter = 0

    for d in decls:
        if d["kind"] not in ("theorem", "lemma"):
            continue
        sp = split_decl_chunk(d["chunk"])
        if sp is None:
            continue
        sig, _, after_assign = sp
        body, _ = split_body_and_trailing(after_assign)
        if not body.strip():
            continue

        binders_raw, concl = split_binders(sig)
        concl_raw = concl.strip()
        concl_clean = " ".join(concl.split())
        if not concl_clean:
            continue

        # Check if the line immediately preceding `d["line"]` in `clean_lines` is a scoped `open ... in` modifier
        decl_prefix_mod = ""
        if d["line"] >= 2:
            prev_cln = clean_lines[d["line"] - 2].strip()
            if re.match(r"^open\s+.+\s+in$", prev_cln):
                decl_prefix_mod = prev_cln + "\n"

        m_end_pos = d["end"] - len(d["chunk"])
        body_end_pos = m_end_pos + len(sig) + 2 + len(body)
        insert_after_line = clean[:body_end_pos].count("\n") + 1

        expanded_parts: list[dict[str, Any]] = []
        for b_grp in binders_raw:
            for pt in binder_parts(b_grp):
                if len(pt["names"]) > 1 and pt["type"]:
                    close_br = {"(": ")", "{": "}", "[": "]", "⦃": "⦄"}[pt["bracket"]]
                    for single_nm in pt["names"]:
                        expanded_parts.append({
                            "bracket": pt["bracket"],
                            "names": [single_nm],
                            "type": pt["type"],
                            "raw": f"{pt['bracket']}{single_nm} : {pt['type']}{close_br}",
                        })
                else:
                    expanded_parts.append(pt)

        prop_indices = []
        for idx, pt in enumerate(expanded_parts):
            if not is_proposition_binder(pt, concl_clean):
                continue
            nm0 = pt["names"][0]
            referenced_later = any(
                re.search(rf"(?<![\w'.]){re.escape(nm0)}(?![\w'])", later["type"])
                for later in expanded_parts[idx + 1 :]
            )
            if not referenced_later:
                prop_indices.append(idx)

        # 1. Hypothesis-drop gate mutations
        for drop_i in prop_indices:
            dropped = expanded_parts[drop_i]
            kept_sig = " ".join(pt["raw"] for idx, pt in enumerate(expanded_parts) if idx != drop_i)
            mut_counter += 1
            m_name = f"_imfmut_{file_tag}_drop_{mut_counter}"
            concl_fmt = ("\n    " + concl_raw) if ("\n" in concl_raw or concl_raw.startswith("let ")) else (" " + concl_raw)
            decl_code = f"{decl_prefix_mod}theorem {m_name} {kept_sig} :{concl_fmt} :={body}\n#print axioms {m_name}"
            insertions_by_after_line.setdefault(insert_after_line, []).append(decl_code)
            mutations.append({
                "mut_name": m_name,
                "kind": "drop_hyp",
                "is_gate": True,
                "theorem": d["name"],
                "line": d["line"],
                "detail": f"dropped hypothesis {dropped['raw']}",
            })

        # 2. Premise non-vacuity gate mutation
        if prop_indices:
            all_sig = " ".join(pt["raw"] for pt in expanded_parts)
            mut_counter += 1
            m_name = f"_imfmut_{file_tag}_vac_{mut_counter}"
            has_mathlib_imp = any(imp == "Mathlib" or imp.startswith("Mathlib.") for imp in imports)
            linarith_branches = "  | linarith\n  | nlinarith\n" if has_mathlib_imp else ""
            vac_tactic = (
                " by\n"
                "  first\n"
                "  | contradiction\n"
                "  | (exfalso; assumption)\n"
                "  | omega\n"
                f"{linarith_branches}"
                "  | simp_all"
            )
            decl_code = f"{decl_prefix_mod}theorem {m_name} {all_sig} : False :={vac_tactic}\n#print axioms {m_name}"
            insertions_by_after_line.setdefault(insert_after_line, []).append(decl_code)
            mutations.append({
                "mut_name": m_name,
                "kind": "vacuity",
                "is_gate": True,
                "theorem": d["name"],
                "line": d["line"],
                "detail": "tested whether hypotheses alone prove False",
            })

        # 3. Bound-tightening report-only detector (`≤` -> `<`, `≥` -> `>`)
        tight_concl = None
        tight_desc = None
        if "≤" in concl_raw and "↔" not in concl_clean and "→" not in concl_clean and "\n" not in concl_raw:
            tight_concl = concl_raw.replace("≤", "<", 1)
            tight_desc = "tightened `≤` to `<`"
        elif "≥" in concl_raw and "↔" not in concl_clean and "→" not in concl_clean and "\n" not in concl_raw:
            tight_concl = concl_raw.replace("≥", ">", 1)
            tight_desc = "tightened `≥` to `>`"
        if tight_concl and tight_concl != concl_raw:
            all_sig = " ".join(pt["raw"] for pt in expanded_parts)
            mut_counter += 1
            m_name = f"_imfmut_{file_tag}_tight_{mut_counter}"
            decl_code = f"{decl_prefix_mod}theorem {m_name} {all_sig} : {tight_concl} :={body}\n#print axioms {m_name}"
            insertions_by_after_line.setdefault(insert_after_line, []).append(decl_code)
            mutations.append({
                "mut_name": m_name,
                "kind": "tighten_bound",
                "is_gate": False,
                "theorem": d["name"],
                "line": d["line"],
                "detail": f"{tight_desc} ({tight_concl})",
            })

    sentinel_name = f"_imfmut_{file_tag}_eof_sentinel"
    body_lines: list[str] = []
    local_ranges: dict[str, tuple[int, int]] = {}
    for orig_lineno, (wln, cln) in enumerate(zip(work_lines, clean_lines), 1):
        if re.match(r"^\s*import\b", cln) or re.match(r"^\s*#print\s+axioms\b", cln) or re.match(r"^\s*universe\b", cln):
            body_lines.append("")
        else:
            body_lines.append(wln)
        if orig_lineno in insertions_by_after_line:
            for block in insertions_by_after_line[orig_lineno]:
                m_th = re.search(r"theorem\s+(_imfmut_\S+)", block)
                s_off = len(body_lines)
                b_lns = block.splitlines()
                body_lines.extend(b_lns)
                e_off = len(body_lines) - 1
                if m_th:
                    local_ranges[m_th.group(1)] = (s_off, e_off)

    body_lines.append(f"theorem {sentinel_name} : True := trivial")
    body_lines.append(f"#print axioms {sentinel_name}")

    return {
        "filepath": filepath,
        "file": rel,
        "file_tag": file_tag,
        "sentinel": sentinel_name,
        "imports": imports,
        "universes": universes,
        "body_lines": body_lines,
        "mutations": mutations,
        "local_ranges": local_ranges,
    }


def parse_axiom_outcomes(output_text: str) -> dict[str, str]:
    """Map bare `_imfmut_...` identifier -> `'survived'` | `'killed'` from `#print axioms` responses."""
    outcomes: dict[str, str] = {}
    for m in AXIOM_DEP_RE.finditer(output_text):
        short = m.group(1).split(".")[-1]
        if short.startswith("_imfmut_"):
            axioms = {a.strip() for a in m.group(2).split(",") if a.strip()}
            outcomes[short] = "killed" if "sorryAx" in axioms else "survived"
    for m in AXIOM_NONE_RE.finditer(output_text):
        short = m.group(1).split(".")[-1]
        if short.startswith("_imfmut_"):
            outcomes[short] = "survived"
    for m in UNKNOWN_CONST_RE.finditer(output_text):
        short = m.group(1).split(".")[-1]
        if short.startswith("_imfmut_"):
            outcomes.setdefault(short, "killed")
    return outcomes


ERROR_LINE_RE = re.compile(r":(\d+):\d+:\s*error(?:\([^)]*\))?:")


def parse_error_line_numbers(output_text: str) -> set[int]:
    return {int(m.group(1)) for m in ERROR_LINE_RE.finditer(output_text)}


def score_unit_from_outcomes(
    u: dict[str, Any],
    outcomes: dict[str, str],
    err_lines: set[int],
    u_start_line: int,
    elapsed: float,
) -> dict[str, Any] | None:
    """Return scored dict for `u` if its EOF sentinel and every mutation received a kernel outcome; else `None`."""
    if outcomes.get(u["sentinel"]) != "survived":
        return None
    if any(m["mut_name"] not in outcomes for m in u["mutations"]):
        return None

    drop_survivors, vac_survivors, tighten_hits = [], [], []
    drop_n = vac_n = tight_n = 0
    for m in u["mutations"]:
        s_off, e_off = u["local_ranges"][m["mut_name"]]
        abs_s, abs_e = u_start_line + s_off, u_start_line + e_off
        has_err_in_span = any(abs_s <= el <= abs_e for el in err_lines)
        survived = (outcomes[m["mut_name"]] == "survived") and (not has_err_in_span)
        rec = {"theorem": m["theorem"], "line": m["line"], "detail": m["detail"]}
        if m["kind"] == "drop_hyp":
            drop_n += 1
            if survived:
                drop_survivors.append(rec)
        elif m["kind"] == "vacuity":
            vac_n += 1
            if survived:
                vac_survivors.append(rec)
        elif m["kind"] == "tighten_bound":
            tight_n += 1
            if survived:
                tighten_hits.append(rec)

    return {
        "file": u["file"],
        "elapsed_sec": elapsed,
        "mutations_total": len(u["mutations"]),
        "drop_hyp_tested": drop_n,
        "drop_hyp_survivors": drop_survivors,
        "vacuity_tested": vac_n,
        "vacuity_survivors": vac_survivors,
        "tighten_tested": tight_n,
        "tighten_slack_hits": tighten_hits,
        "harness_error": None,
    }


def run_standalone_unit(u: dict[str, Any], timeout_sec: float = 120.0) -> dict[str, Any]:
    """Evaluate a single file unit standalone without an outer batch namespace."""
    t0 = time.perf_counter()
    lines = [f"import {imp}" for imp in u["imports"]]
    if u["universes"]:
        lines.append("universe " + " ".join(dict.fromkeys(u["universes"])))
    lines.append("set_option linter.unusedVariables false")
    lines.append("set_option maxHeartbeats 400000")
    u_start_line = len(lines) + 1
    lines.extend(u["body_lines"])

    with tempfile.NamedTemporaryFile(
        dir=REPO_ROOT, prefix="_imf_mutsingle_", suffix=".lean", mode="w", encoding="utf-8", delete=False
    ) as tf:
        tf.write("\n".join(lines) + "\n")
        tmp_path = Path(tf.name)

    try:
        res = subprocess.run(
            ["lake", "env", "lean", "-DmaxErrors=10000", str(tmp_path)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired:
        return {
            "file": u["file"],
            "elapsed_sec": round(time.perf_counter() - t0, 3),
            "mutations_total": len(u["mutations"]),
            "drop_hyp_tested": 0,
            "drop_hyp_survivors": [],
            "vacuity_tested": 0,
            "vacuity_survivors": [],
            "tighten_tested": 0,
            "tighten_slack_hits": [],
            "harness_error": f"TIMEOUT after {timeout_sec}s",
        }
    finally:
        tmp_path.unlink(missing_ok=True)

    elapsed = round(time.perf_counter() - t0, 3)
    combined = res.stdout + "\n" + res.stderr
    outcomes = parse_axiom_outcomes(combined)
    err_lines = parse_error_line_numbers(combined)
    scored = score_unit_from_outcomes(u, outcomes, err_lines, u_start_line, elapsed)
    if scored is not None:
        return scored

    missing = [m["mut_name"] for m in u["mutations"] if m["mut_name"] not in outcomes]
    tail_err = "\n".join(ln for ln in combined.splitlines() if "error:" in ln)[:300]
    return {
        "file": u["file"],
        "elapsed_sec": elapsed,
        "mutations_total": len(u["mutations"]),
        "drop_hyp_tested": 0,
        "drop_hyp_survivors": [],
        "vacuity_tested": 0,
        "vacuity_survivors": [],
        "tighten_tested": 0,
        "tighten_slack_hits": [],
        "harness_error": f"Incomplete kernel responses (sentinel={outcomes.get(u['sentinel'])}, missing={len(missing)}): {tail_err}",
    }


def run_batch(units: list[dict[str, Any]], timeout_sec: float = 240.0) -> list[dict[str, Any]]:
    """Compile a batch of file units in one `lake env lean` process, falling back standalone only on units lacking kernel confirmation."""
    active_units = [u for u in units if u["mutations"]]
    results_by_file: dict[str, dict[str, Any]] = {}
    for u in units:
        if not u["mutations"]:
            results_by_file[u["file"]] = {
                "file": u["file"],
                "elapsed_sec": 0.0,
                "mutations_total": 0,
                "drop_hyp_tested": 0,
                "drop_hyp_survivors": [],
                "vacuity_tested": 0,
                "vacuity_survivors": [],
                "tighten_tested": 0,
                "tighten_slack_hits": [],
                "harness_error": None,
            }
    if not active_units:
        return [results_by_file[u["file"]] for u in units]
    if len(active_units) == 1:
        results_by_file[active_units[0]["file"]] = run_standalone_unit(active_units[0], timeout_sec=timeout_sec)
        return [results_by_file[u["file"]] for u in units]

    t0 = time.perf_counter()
    all_imps: list[str] = []
    all_univs: list[str] = []
    has_full_mathlib = any("Mathlib" in u["imports"] for u in active_units)
    for u in active_units:
        for imp in u["imports"]:
            if has_full_mathlib and imp.startswith("Mathlib."):
                if "Mathlib" not in all_imps:
                    all_imps.append("Mathlib")
                continue
            if imp not in all_imps:
                all_imps.append(imp)
        for uv in u["universes"]:
            if uv not in all_univs:
                all_univs.append(uv)

    combined_lines: list[str] = [f"import {imp}" for imp in all_imps]
    if all_univs:
        combined_lines.append("universe " + " ".join(all_univs))
    combined_lines.append("set_option linter.unusedVariables false")
    combined_lines.append("set_option maxHeartbeats 400000")

    unit_starts: dict[str, int] = {}
    for u in active_units:
        ns = f"_IMFBatch_{u['file_tag']}"
        combined_lines.append(f"namespace {ns}")
        unit_starts[u["file"]] = len(combined_lines) + 1
        combined_lines.extend(u["body_lines"])
        combined_lines.append(f"end {ns}")

    with tempfile.NamedTemporaryFile(
        dir=REPO_ROOT, prefix="_imf_mutbatch_", suffix=".lean", mode="w", encoding="utf-8", delete=False
    ) as tf:
        tf.write("\n".join(combined_lines) + "\n")
        tmp_path = Path(tf.name)

    timed_out = False
    combined_out = ""
    try:
        res = subprocess.run(
            ["lake", "env", "lean", "-DmaxErrors=10000", str(tmp_path)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        combined_out = res.stdout + "\n" + res.stderr
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        tmp_path.unlink(missing_ok=True)

    if timed_out:
        mid = len(active_units) // 2
        for r in run_batch(active_units[:mid], timeout_sec=timeout_sec) + run_batch(active_units[mid:], timeout_sec=timeout_sec):
            results_by_file[r["file"]] = r
        return [results_by_file[u["file"]] for u in units]

    per_elapsed = round((time.perf_counter() - t0) / max(1, len(active_units)), 3)
    outcomes = parse_axiom_outcomes(combined_out)
    err_lines = parse_error_line_numbers(combined_out)

    incomplete: list[dict[str, Any]] = []
    for u in active_units:
        scored = score_unit_from_outcomes(u, outcomes, err_lines, unit_starts[u["file"]], per_elapsed)
        if scored is not None:
            results_by_file[u["file"]] = scored
        else:
            incomplete.append(u)

    if incomplete:
        if len(incomplete) > 1:
            mid = len(incomplete) // 2
            for r in run_batch(incomplete[:mid], timeout_sec=timeout_sec) + run_batch(incomplete[mid:], timeout_sec=timeout_sec):
                results_by_file[r["file"]] = r
        else:
            results_by_file[incomplete[0]["file"]] = run_standalone_unit(incomplete[0], timeout_sec=timeout_sec)

    return [results_by_file[u["file"]] for u in units]


def main() -> int:
    ap = argparse.ArgumentParser(description="Lean 4 negative-control mutation checker (drop_hyp & vacuity gates + tighten report).")
    ap.add_argument("files", nargs="*", help="Specific .lean files to test (default: all 131 lakefile.lean roots).")
    ap.add_argument("--workers", type=int, default=4, help="Parallel `lake env lean` batch workers (default: 4).")
    ap.add_argument("--timeout", type=float, default=240.0, help="Per-batch timeout in seconds.")
    ap.add_argument(
        "--json-out",
        default=str(REPO_ROOT / "benchmark_results" / "lean_mutation_audit.json"),
        help="Output JSON report path.",
    )
    args = ap.parse_args()

    targets = [Path(f).resolve() for f in args.files] if args.files else discover_lakefile_files()
    t_start = time.perf_counter()

    units = [prepare_file_unit(p, f"f{i}") for i, p in enumerate(targets)]
    n_workers = max(1, min(args.workers, len(units)))
    shards: list[list[dict[str, Any]]] = [units[i::n_workers] for i in range(n_workers)]

    results_map: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=n_workers) as ex:
        for shard_res in ex.map(lambda sh: run_batch(sh, timeout_sec=args.timeout), shards):
            for r in shard_res:
                results_map[r["file"]] = r

    results = [results_map[u["file"]] for u in units]
    total_elapsed = round(time.perf_counter() - t_start, 3)

    drop_tested = sum(r["drop_hyp_tested"] for r in results)
    vac_tested = sum(r["vacuity_tested"] for r in results)
    tight_tested = sum(r["tighten_tested"] for r in results)

    drop_failures = [(r["file"], s) for r in results for s in r["drop_hyp_survivors"]]
    vac_failures = [(r["file"], s) for r in results for s in r["vacuity_survivors"]]
    harness_failures = [(r["file"], r["harness_error"]) for r in results if r["harness_error"]]
    tight_reports = [(r["file"], s) for r in results for s in r["tighten_slack_hits"]]

    summary = {
        "files_audited": len(results),
        "elapsed_sec": total_elapsed,
        "gates": {
            "drop_hyp_tested": drop_tested,
            "drop_hyp_decorative_survivors": len(drop_failures),
            "vacuity_tested": vac_tested,
            "vacuity_contradictory_survivors": len(vac_failures),
            "harness_errors": len(harness_failures),
            "gate_passed": len(drop_failures) == 0 and len(vac_failures) == 0 and len(harness_failures) == 0,
        },
        "advisory_detectors": {
            "tighten_bound_tested": tight_tested,
            "tighten_bound_slack_hits": len(tight_reports),
            "note": "Advisory detector only (never a gate): a compilation failure on tightened `<`/`>` tells nothing; a survival indicates the proof already establishes the strict inequality.",
        },
        "drop_hyp_failures": [{"file": f, **s} for f, s in drop_failures],
        "vacuity_failures": [{"file": f, **s} for f, s in vac_failures],
        "harness_errors": [{"file": f, "error": e} for f, e in harness_failures],
        "tighten_bound_advisory_hits": [{"file": f, **s} for f, s in tight_reports],
        "per_file": results,
    }

    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(
        f"[*] Lean 4 Mutation Check ({len(results)} files in {total_elapsed:.2f}s): "
        f"drop_hyp={drop_tested} (survivors={len(drop_failures)}), "
        f"vacuity={vac_tested} (survivors={len(vac_failures)}), "
        f"tighten_advisory={tight_tested} (slack_hits={len(tight_reports)}), "
        f"harness_errors={len(harness_failures)}"
    )

    if tight_reports:
        print(f"[INFO] Advisory bound-tightening detector found {len(tight_reports)} strict-capable inequality proof(s) (report-only, non-blocking):")
        for f, s in tight_reports[:15]:
            print(f"       - {f}:{s['line']} `{s['theorem']}` ({s['detail']})")
        if len(tight_reports) > 15:
            print(f"       ... and {len(tight_reports) - 15} more in {args.json_out}")

    if harness_failures or drop_failures or vac_failures:
        for f, e in harness_failures:
            print(f"[FAIL][HARNESS] {f}: {e}")
        for f, s in drop_failures:
            print(f"[FAIL][DECORATIVE_HYPOTHESIS] {f}:{s['line']} `{s['theorem']}` compiled after {s['detail']}")
        for f, s in vac_failures:
            print(f"[FAIL][VACUOUS_HYPOTHESES] {f}:{s['line']} `{s['theorem']}` proved False ({s['detail']})")
        return 1

    print("[PASS] All hypothesis-drop and premise non-vacuity negative-control gates closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
