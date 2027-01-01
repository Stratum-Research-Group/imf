#!/usr/bin/env python3
"""
Generate AXIOMS.md directly from lakefile.lean root modules using `lake env lean`
and `#print axioms`.

Fails non-zero if any declaration depends on a disallowed axiom (anything outside
`propext`, `Classical.choice`, `Quot.sound`).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AXIOMS_PATH = REPO_ROOT / "AXIOMS.md"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_ORDER = ["propext", "Classical.choice", "Quot.sound"]

SRC_DIRS = [
    "lean",
    "proofs/lean/IMF",
    "docs/thesis/volume_1_dimensional_spaces/proofs",
    "docs/thesis/volume_2_higher_dimensional_spaces/proofs",
    "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs",
    "docs/thesis/volume_4_memory_in_silicon/proofs",
]


def remove_comments_nested(code: str) -> str:
    """Removes single-line -- comments and nested /- ... -/ block comments in Lean 4."""
    out = []
    i = 0
    n = len(code)
    while i < n:
        if code[i : i + 2] == "--":
            nl = code.find("\n", i)
            if nl == -1:
                break
            out.append("\n")
            i = nl + 1
            continue
        if code[i : i + 2] == "/-":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if code[i : i + 2] == "/-":
                    depth += 1
                    i += 2
                elif code[i : i + 2] == "-/":
                    depth -= 1
                    i += 2
                else:
                    if code[i] == "\n":
                        out.append("\n")
                    i += 1
            continue
        out.append(code[i])
        i += 1
    return "".join(out)


def load_lakefile_roots() -> list[str]:
    lakefile = (REPO_ROOT / "lakefile.lean").read_text(encoding="utf-8")
    roots: list[str] = []
    for block in re.findall(r"roots\s*:=\s*#\[(.*?)\]", lakefile, flags=re.DOTALL):
        roots.extend(re.findall(r"`([A-Za-z0-9_.]+)", block))
    return list(dict.fromkeys(roots))


def collect_module_theorems(root: str) -> tuple[str, list[tuple[str, str]]] | None:
    rel = root.replace(".", "/") + ".lean"
    src = next((REPO_ROOT / d / rel for d in SRC_DIRS if (REPO_ROOT / d / rel).exists()), None)
    if src is None:
        return None
    pairs: list[tuple[str, str]] = []
    ns_stack: list[str] = []
    for ln in remove_comments_nested(src.read_text(encoding="utf-8")).splitlines():
        mm = re.match(r"\s*namespace\s+([A-Za-z0-9_.]+)", ln)
        if mm:
            ns_stack.append(mm.group(1))
            continue
        mm = re.match(r"\s*end\s+([A-Za-z0-9_.]+)\s*$", ln)
        if mm and ns_stack and ns_stack[-1] == mm.group(1):
            ns_stack.pop()
            continue
        mm_thm = re.match(r"^\s*(?:theorem|lemma)\s+([A-Za-z0-9_.']+)", ln)
        if mm_thm:
            short = mm_thm.group(1)
            fq = ".".join(ns_stack + [short])
            pairs.append((short, fq))
    return (root, pairs) if pairs else None


def check_module_axioms(target: tuple[str, list[tuple[str, str]]]) -> list[tuple[str, str, list[str]]]:
    root, pairs = target
    lines = [f"import {root}"]
    for _, fq in pairs:
        lines.append(f"#print axioms {fq}")
    code = "\n".join(lines) + "\n"

    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        tmp_path = tf.name
    try:
        proc = subprocess.run(
            ["lake", "env", "lean", tmp_path],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    if proc.returncode != 0:
        raise RuntimeError(f"lake env lean failed for {root}:\n{proc.stderr or proc.stdout}")

    found: dict[str, list[str]] = {}
    combined = proc.stdout + "\n" + proc.stderr
    for m_none in re.finditer(r"^'([^']+)' does not depend on any axioms\s*$", combined, flags=re.M):
        found[m_none.group(1)] = []
    for m_dep in re.finditer(r"'([^']+)' depends on axioms:\s*\[([^\]]*)\]", combined, flags=re.DOTALL):
        axs = [a.strip() for a in m_dep.group(2).split(",") if a.strip()]
        found[m_dep.group(1)] = axs

    rows: list[tuple[str, str, list[str]]] = []
    for short, fq in pairs:
        axs = found.get(fq)
        if axs is None:
            raise RuntimeError(f"Missing `#print axioms` output for {root}.{fq}")
        bad = [a for a in axs if a not in ALLOWED_AXIOMS]
        if bad:
            raise RuntimeError(f"Disallowed axioms for {root}.{fq}: {bad}")
        ordered = [a for a in AXIOM_ORDER if a in axs] + sorted(a for a in axs if a not in AXIOM_ORDER)
        rows.append((root, short, ordered))
    return rows


def render_axioms_md(
    rows: list[tuple[str, str, list[str]]],
    timestamp: str,
    audited_roots: int,
    declared_roots: int,
) -> str:
    sorted_rows = sorted(rows, key=lambda r: (r[0], r[1]))
    lines = [
        "# Deductive Axiomatic Dependency Audit (AXIOMS.md)",
        "",
        f"**Status:** Kernel Axioms Audit ({audited_roots} of {declared_roots} declared `lakefile.lean` root modules)  ",
        f"**Audit Timestamp:** {timestamp}  ",
        "**Allowed Foundational Axioms:** `propext`, `Classical.choice`, `Quot.sound`  ",
        "**Active Formal Stubs (`sorryAx`):** strictly 0  ",
        "",
        "## Axiom Dependency Manifest",
        "",
        "| Module | Theorem / Declaration | Foundational Axiom Dependencies | Kernel Status |",
        "| :--- | :--- | :--- | :---: |",
    ]
    for mod, thm, axs in sorted_rows:
        ax_str = ", ".join(f"`{a}`" for a in axs) if axs else "`none`"
        lines.append(f"| `{mod}` | `{thm}` | {ax_str} | **PASS** |")
    return "\n".join(lines) + "\n"


def main() -> int:
    roots = load_lakefile_roots()
    targets = [t for r in roots if (t := collect_module_theorems(r)) is not None]
    print(f"[*] Checking `#print axioms` for {len(targets)} lakefile root modules...")
    all_rows: list[tuple[str, str, list[str]]] = []
    with ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 4))) as ex:
        for mod_rows in ex.map(check_module_axioms, targets):
            all_rows.extend(mod_rows)

    ts = datetime.now(timezone.utc).isoformat()
    content = render_axioms_md(all_rows, ts, audited_roots=len(targets), declared_roots=len(roots))
    AXIOMS_PATH.write_text(content, encoding="utf-8")
    print(f"[+] Wrote {AXIOMS_PATH} ({len(all_rows)} rows across {len(targets)} roots)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
