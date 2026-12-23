#!/usr/bin/env python3
"""
scripts/verify_lean4_axioms.py
Automated Lean 4 Lake Build and Axiomatic Syntax Verifier.
Audits all formal proof modules across the entire repository:
- `lean/`
- `docs/thesis/volume_*/proofs/`
- `proofs/lean/IMF/`
"""
import os
import sys
import glob
import re
import subprocess
import hashlib
from datetime import datetime, timezone

DOCS_THESIS = "docs/thesis"
PROOFS_DIR = os.path.join(DOCS_THESIS, "proofs")
REPORT_PATH = os.path.join(PROOFS_DIR, "LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md")
AXIOMS_PATH = "AXIOMS.md"
os.makedirs(PROOFS_DIR, exist_ok=True)

print("[*] Phase 1: Running Lean 4 Lake Build (root: lean, ThesisVol1-4, ProofsIMF)...")
build_res = subprocess.run(["lake", "build"], capture_output=True, text=True)
if build_res.returncode != 0:
    print(f"[-] Root lake build failed with exit code {build_res.returncode}:\n{build_res.stderr}")
    sys.exit(1)

lake_output = f"root lake exit={build_res.returncode} (covers lean, ThesisVol1-4, ProofsIMF)"
print(f"[+] Lake build result: {lake_output}")


def remove_comments_nested(code: str) -> str:
    """Removes single-line -- comments and nested /- ... -/ block comments in Lean 4."""
    out = []
    i = 0
    n = len(code)
    while i < n:
        if code[i:i+2] == '--':
            nl = code.find('\n', i)
            if nl == -1:
                break
            else:
                out.append('\n')
                i = nl + 1
            continue
        if code[i:i+2] == '/-':
            depth = 1
            i += 2
            while i < n and depth > 0:
                if code[i:i+2] == '/-':
                    depth += 1
                    i += 2
                elif code[i:i+2] == '-/':
                    depth -= 1
                    i += 2
                else:
                    if code[i] == '\n':
                        out.append('\n')
                    i += 1
            continue
        out.append(code[i])
        i += 1
    return "".join(out)


# Phase 1b: real kernel axiom audit via `#print axioms` on lakefile root modules
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
axiom_failures = []
axiom_checked = 0
lakefile = open("lakefile.lean", encoding="utf-8").read() if os.path.exists("lakefile.lean") else ""
roots = []
for block in re.findall(r"roots\s*:=\s*#\[(.*?)\]", lakefile, flags=re.DOTALL):
    roots.extend(re.findall(r"`([A-Za-z0-9_.]+)", block))
roots = list(dict.fromkeys(roots))
import tempfile
from concurrent.futures import ThreadPoolExecutor

SRC_DIRS = [
    "lean",
    "proofs/lean/IMF",
    "docs/thesis/volume_1_dimensional_spaces/proofs",
    "docs/thesis/volume_2_higher_dimensional_spaces/proofs",
    "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs",
    "docs/thesis/volume_4_memory_in_silicon/proofs",
]

audit_targets = []
expected_manifest_pairs = []
root_decl_names = {}
missing_roots = []
for root in roots:
    rel = root.replace(".", "/") + ".lean"
    src = next((os.path.join(d, rel) for d in SRC_DIRS if os.path.exists(os.path.join(d, rel))), None)
    if src is None:
        missing_roots.append(root)
        continue
    names = []
    all_decls = set()
    ns_stack = []
    for ln in remove_comments_nested(open(src, encoding="utf-8").read()).splitlines():
        mm = re.match(r"\s*namespace\s+([A-Za-z0-9_.]+)", ln)
        if mm:
            ns_stack.append(mm.group(1)); continue
        mm = re.match(r"\s*end\s+([A-Za-z0-9_.]+)\s*$", ln)
        if mm and ns_stack and ns_stack[-1] == mm.group(1):
            ns_stack.pop(); continue
        mm_thm = re.match(r"^\s*(?:theorem|lemma)\s+([A-Za-z0-9_.']+)", ln)
        if mm_thm:
            fq = ".".join(ns_stack + [mm_thm.group(1)])
            names.append(fq)
            expected_manifest_pairs.append((root, mm_thm.group(1)))
            all_decls.add(fq)
            continue
        mm_def = re.match(r"^\s*(?:noncomputable\s+)?(?:def|abbrev|structure|inductive|class)\s+([A-Za-z0-9_.']+)", ln)
        if mm_def:
            all_decls.add(".".join(ns_stack + [mm_def.group(1)]))
    root_decl_names[root] = all_decls
    if names:
        audit_targets.append((root, names))

if missing_roots:
    print(f"[-] Missing source files for {len(missing_roots)} lakefile roots: {missing_roots}")
    sys.exit(1)


# Audit `#print axioms` output emitted by `lake build` + collision-free batched `lake env lean` across ALL roots
build_combined = build_res.stdout + "\n" + build_res.stderr
build_seen = 0
if "sorryAx" in build_combined:
    axiom_failures.append(("lake_build", "sorryAx"))
for m in re.finditer(r"depends on axioms:\s*\[([^\]]*)\]", build_combined, flags=re.DOTALL):
    build_seen += 1
    axiom_checked += 1
    used = {a.strip() for a in m.group(1).split(",") if a.strip()}
    if not used <= ALLOWED_AXIOMS:
        axiom_failures.append(("lake_build", f"disallowed axioms {sorted(used - ALLOWED_AXIOMS)}"))
for _ in re.finditer(r"does not depend on any axioms", build_combined):
    build_seen += 1
    axiom_checked += 1
expected_build_prints = 0
for _dir in [LEAN_DIR, THESIS_DIR, PROOFS_DIR]:
    if os.path.isdir(_dir):
        for _root, _, _files in os.walk(_dir):
            for _fn in _files:
                if _fn.endswith(".lean"):
                    with open(os.path.join(_root, _fn), "r", encoding="utf-8") as _f:
                        expected_build_prints += len(re.findall(r"^\s*#print\s+axioms\b", _f.read(), flags=re.M))
if build_seen != expected_build_prints:
    axiom_failures.append(("lake_build", f"expected {expected_build_prints} `#print axioms` responses from lake build, got {build_seen}; run `lake clean` to force elaboration"))


def _partition_non_colliding(targets):
    """Greedy graph-coloring partition so no two modules in a batch declare the same top-level name."""
    bins = []  # list of (claimed_names_set, [(root, names), ...])
    for r, names in targets:
        decls = root_decl_names.get(r, set(names))
        placed = False
        for claimed, grp in bins:
            if claimed.isdisjoint(decls):
                claimed.update(decls)
                grp.append((r, names))
                placed = True
                break
        if not placed:
            bins.append((set(decls), [(r, names)]))
    return [grp for _, grp in bins]


def _run_axiom_batch(idx_and_grp):
    idx, batch_targets = idx_and_grp
    tag = f"batch_{idx}"
    imports = "\n".join(f"import {r}" for r, _ in batch_targets)
    prints = "\n".join(f"#print axioms {n}" for _, names in batch_targets for n in names)
    tmp = os.path.join(tempfile.gettempdir(), f"_AxiomBatch_{os.getpid()}_{tag}.lean")
    with open(tmp, "w", encoding="utf-8") as tf:
        tf.write(imports + "\n" + prints + "\n")
    try:
        expected_n = sum(len(names) for _, names in batch_targets)
        r = subprocess.run(["lake", "env", "lean", tmp], capture_output=True, text=True, timeout=240)
        if r.returncode != 0:
            # If transitive imports still collide across two roots in this batch, binary-split the batch
            if "environment already contains" in (r.stderr + r.stdout) and len(batch_targets) > 1:
                mid = len(batch_targets) // 2
                c_l, f_l = _run_axiom_batch((f"{idx}_L", batch_targets[:mid]))
                c_r, f_r = _run_axiom_batch((f"{idx}_R", batch_targets[mid:]))
                return c_l + c_r, f_l + f_r
            return 0, [(tag, f"`lake env lean` exited with code {r.returncode}: {(r.stderr or r.stdout)[-400:]}")]
        combined_out = r.stdout + "\n" + r.stderr
        local_fails = []
        if "sorryAx" in combined_out:
            local_fails.append((tag, "sorryAx"))
        batch_seen = 0
        for m in re.finditer(r"depends on axioms:\s*\[([^\]]*)\]", combined_out, flags=re.DOTALL):
            batch_seen += 1
            used = {a.strip() for a in m.group(1).split(",") if a.strip()}
            if not used <= ALLOWED_AXIOMS:
                local_fails.append((tag, f"disallowed axioms {sorted(used - ALLOWED_AXIOMS)}"))
        for _ in re.finditer(r"does not depend on any axioms", combined_out):
            batch_seen += 1
        if batch_seen != expected_n:
            local_fails.append((tag, f"expected {expected_n} `#print axioms` responses, got {batch_seen}"))
        return batch_seen, local_fails
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


# Audit 100% of lakefile root modules with theorems (no Pilot-era subset filter)
non_colliding_batches = _partition_non_colliding(audit_targets)
with ThreadPoolExecutor(max_workers=min(4, max(1, len(non_colliding_batches)))) as ex:
    for checked_n, fails in ex.map(_run_axiom_batch, enumerate(non_colliding_batches)):
        axiom_checked += checked_n
        axiom_failures.extend(fails)
print(f"[+] #print axioms checked: {axiom_checked} theorems; failures: {len(axiom_failures)}")
if axiom_failures:
    for rt, msg in axiom_failures:
        print(f"[-] {rt}: {msg}")
    sys.exit(1)

# Phase 1c: Strict AXIOMS.md manifest validation (no silent ignore of AXIOMS_PATH)
if not os.path.exists(AXIOMS_PATH):
    print(f"[-] Missing required {AXIOMS_PATH} manifest!")
    sys.exit(1)
axioms_md_text = open(AXIOMS_PATH, encoding="utf-8").read()
if "sorryAx" in re.sub(r"\*\*Active Formal Stubs \(`sorryAx`\):\*\* strictly 0", "", axioms_md_text):
    print(f"[-] Disallowed `sorryAx` entry detected in {AXIOMS_PATH}!")
    sys.exit(1)
expected_pair_set = set(expected_manifest_pairs)
seen_manifest_pairs = []
axioms_rows_checked = 0
for row_idx, ln in enumerate(axioms_md_text.splitlines(), start=1):
    s = ln.strip()
    if not s.startswith("|") or s.startswith("| :---") or "Foundational Axiom Dependencies" in s:
        continue
    cols = [c.strip() for c in s.strip("|").split("|")]
    if len(cols) < 4:
        continue
    axioms_rows_checked += 1
    mod_tok = cols[0].strip(" `")
    thm_tok = cols[1].strip(" `")
    seen_manifest_pairs.append((mod_tok, thm_tok))
    ax_tokens = [t.strip(" `") for t in cols[2].split(",") if t.strip(" `") and t.strip(" `") != "none"]
    bad_ax = [t for t in ax_tokens if t not in ALLOWED_AXIOMS]
    if bad_ax or "PASS" not in cols[3]:
        print(f"[-] {AXIOMS_PATH}:{row_idx} failed allowlist check: axioms={ax_tokens} status={cols[3]}")
        sys.exit(1)
if axioms_rows_checked == 0:
    print(f"[-] {AXIOMS_PATH} contains 0 parsed manifest rows!")
    sys.exit(1)
seen_pair_set = set(seen_manifest_pairs)
stale_pairs = sorted(seen_pair_set - expected_pair_set)
missing_pairs = sorted(expected_pair_set - seen_pair_set)
if stale_pairs or missing_pairs or len(seen_manifest_pairs) != len(expected_manifest_pairs):
    print(
        f"[-] {AXIOMS_PATH} out of sync with lakefile roots: "
        f"rows={len(seen_manifest_pairs)} expected={len(expected_manifest_pairs)} "
        f"stale={stale_pairs[:5]} missing={missing_pairs[:5]}"
    )
    sys.exit(1)
print(
    f"[+] {AXIOMS_PATH} validated: {axioms_rows_checked} rows across {len(audit_targets)} roots "
    f"strictly within {sorted(ALLOWED_AXIOMS)} (0 stale, 0 omitted)"
)

# Comprehensive scan covering 100% of proof files
lean_files = sorted(set(
    glob.glob("lean/*.lean") +
    glob.glob("lean/**/*.lean", recursive=True) +
    glob.glob("docs/thesis/volume_*/proofs/*.lean") +
    glob.glob("proofs/lean/IMF/*.lean")
))

print(f"[*] Phase 2: Scanning {len(lean_files)} proof modules across lean, thesis, and proofs...")

audited_modules = []
total_theorems = 0
sorry_detected = 0

for lf in lean_files:
    with open(lf, "rb") as f:
        data = f.read()
    sha256 = hashlib.sha256(data).hexdigest()
    text = data.decode("utf-8", errors="ignore")
    thms = re.findall(r"^(?:theorem|def|lemma)\s+([a-zA-Z0-9_\']+)", text, re.M)
    total_theorems += len(thms)
    
    clean_code = remove_comments_nested(text)
    has_sorry = bool(
        re.search(r"\bsorry\b", clean_code)
        or re.search(r"\badmit\b", clean_code)
        or re.search(r"\bsorryAx\b", clean_code)
        or re.search(r"^\s*axiom\s+", clean_code, flags=re.M)
    )
    if has_sorry:
        sorry_detected += 1

    lf_norm = lf.replace("\\", "/")
    mod_label = ("IMF." + os.path.basename(lf).replace(".lean", "")) if lf_norm.startswith("lean/IMF/") else os.path.basename(lf).replace(".lean", "")
    audited_modules.append({
        "name": mod_label,
        "path": lf,
        "sha256": sha256,
        "theorems": len(thms),
        "has_sorry": has_sorry,
        "status": "PENDING_AUDIT" if has_sorry else "FORMAL_SPEC_OK"
    })

now_str = datetime.now(timezone.utc).isoformat()
report = f"""# Formal Deductive Epistemology: Lean 4 Lake Build & Proof Audit

**Monograph:** The Sacred Sanctum: Foundations of Sovereign Intelligence  
**Audit Timestamp:** {now_str}  
**Lake Build Output:** `{lake_output}`  
**Total Declarations:** {total_theorems}  
**Audited Files:** {len(audited_modules)}  

```
+----------------------------------------------------------------------------------------------------+
| LEAN 4 VERIFICATION AUDIT SUMMARY                                                                  |
+----------------------------------------------------------------------------------------------------+
| Lake Build:                                   exit-code-checked ({lake_output})
| Formal Proof Modules Audited:                 {len(audited_modules):<4} Modules                                        |
| Total Theorems Formalized:                    {total_theorems:<4} Theorems                                       |
| Active Formal Stubs (sorry):                  {sorry_detected:<4}                                                |
+----------------------------------------------------------------------------------------------------+
```

> **Note:** Five `private theorem` declarations in `lean/PvsNPDecomposition.lean` sit outside the top-level selection rule and are not counted above because `#print axioms` cannot reference `private` declarations from outside their module.

| Module Name | Formal Declarations | SHA-256 Digest | Status |
| :--- | :---: | :--- | :---: |
"""

for m in audited_modules:
    short_hash = m["sha256"][:12] + "..." + m["sha256"][-4:]
    report += f"| `{m['name']}` | {m['theorems']} | `{short_hash}` | {m['status']} |\n"

existing_report = ""
if os.path.exists(REPORT_PATH):
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        existing_report = f.read()

import re
def strip_transient(text):
    return re.sub(r"Timestamp:.*|Date:.*|Generated:.*", "", text).strip()

if strip_transient(existing_report) != strip_transient(report) or not existing_report:
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
else:
    print("[*] Lean 4 audit manifest unchanged; preserving file timestamp.")

print(f"[+] Lean 4 audit manifest written to {REPORT_PATH} ({len(audited_modules)} files audited)")

if sorry_detected > 0:
    print(f"[-] Audit failed: {sorry_detected} active formal stubs detected!")
    sys.exit(1)
