#!/usr/bin/env python3
"""
scripts/verify_lean4_axioms.py
Automated Lean 4 Lake Build and Axiomatic Syntax Verifier.
Audits all formal proof modules across the entire repository:
- `lean/`
- `lean_pilot/Pilot/`
- `docs/thesis/volume_*/proofs/`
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

print("[*] Phase 1: Running Lean 4 Lake Build (root: lean, Pilot, ThesisVol1-4)...")
build_res = subprocess.run(["lake", "build"], capture_output=True, text=True)
if build_res.returncode != 0:
    print(f"[-] Root lake build failed with exit code {build_res.returncode}:\n{build_res.stderr}")
    sys.exit(1)

lake_output = f"root lake exit={build_res.returncode} (covers lean, Pilot, ThesisVol1-4)"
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
    "lean_pilot",
    "proofs/lean/IMF",
    "docs/thesis/volume_1_dimensional_spaces/proofs",
    "docs/thesis/volume_2_higher_dimensional_spaces/proofs",
    "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs",
    "docs/thesis/volume_4_memory_in_silicon/proofs",
]

audit_targets = []
for root in roots:
    rel = root.replace(".", "/") + ".lean"
    src = next((os.path.join(d, rel) for d in SRC_DIRS if os.path.exists(os.path.join(d, rel))), None)
    if src is None:
        continue
    names = []
    ns_stack = []
    for ln in remove_comments_nested(open(src, encoding="utf-8").read()).splitlines():
        mm = re.match(r"\s*namespace\s+([A-Za-z0-9_.]+)", ln)
        if mm:
            ns_stack.append(mm.group(1)); continue
        mm = re.match(r"\s*end\s+([A-Za-z0-9_.]+)\s*$", ln)
        if mm and ns_stack and ns_stack[-1] == mm.group(1):
            ns_stack.pop(); continue
        mm = re.match(r"^\s*(?:theorem|lemma)\s+([A-Za-z0-9_.']+)", ln)
        if mm:
            names.append(".".join(ns_stack + [mm.group(1)]))
    if names:
        audit_targets.append((root, names))


# Audit `#print axioms` output emitted by `lake build` + 1 batched `lean` check of `lean/IMF/` & `PvsNPComplexitySpec`
for line in (build_res.stdout + "\n" + build_res.stderr).splitlines():
    m = re.search(r"depends on axioms: \[(.*)\]", line)
    if m:
        axiom_checked += 1
        used = {a.strip() for a in m.group(1).split(",") if a.strip()}
        if not used <= ALLOWED_AXIOMS:
            axiom_failures.append(("lake_build", f"disallowed axioms {sorted(used - ALLOWED_AXIOMS)}"))
    elif "sorryAx" in line:
        axiom_failures.append(("lake_build", "sorryAx"))

# Also run batched `lake env lean` checks on non-colliding `lean/IMF/*`, `PvsNPComplexitySpec`, `KTheoryDBrane`, and `ThesisVol1-4`
imf_batch = [
    (r, names) for r, names in audit_targets
    if (r.startswith("IMF.") or r in {"ComplexityFoundations", "PvsNPDecomposition", "KTheoryDBrane"})
]
thesis_batch = [
    (r, names) for r, names in audit_targets
    if (
        not r.startswith("IMF.")
        and not r.startswith("Pilot.")
        and r not in {"ComplexityFoundations", "PvsNPDecomposition", "KTheoryDBrane"}
        and any(os.path.exists(os.path.join(d, r + ".lean")) for d in SRC_DIRS[3:])
    )
]
pilot_batch = [
    (r, names) for r, names in audit_targets
    if r.startswith("Pilot.")
]
for tag, batch_targets in [("IMF_batch", imf_batch), ("Thesis_batch", thesis_batch), ("Pilot_batch", pilot_batch)]:
    if not batch_targets:
        continue
    imports = "\n".join(f"import {r}" for r, _ in batch_targets)
    prints = "\n".join(f"#print axioms {n}" for _, names in batch_targets for n in names)
    tmp = os.path.join(tempfile.gettempdir(), f"_AxiomBatch_{tag}.lean")
    with open(tmp, "w", encoding="utf-8") as tf:
        tf.write(imports + "\n" + prints + "\n")
    try:
        r = subprocess.run(["lake", "env", "lean", tmp], capture_output=True, text=True, timeout=180)
        for line in (r.stdout + "\n" + r.stderr).splitlines():
            m = re.search(r"depends on axioms: \[(.*)\]", line)
            if m:
                axiom_checked += 1
                used = {a.strip() for a in m.group(1).split(",") if a.strip()}
                if not used <= ALLOWED_AXIOMS:
                    axiom_failures.append((tag, f"disallowed axioms {sorted(used - ALLOWED_AXIOMS)}"))
            elif "sorryAx" in line:
                axiom_failures.append((tag, "sorryAx"))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
print(f"[+] #print axioms checked: {axiom_checked} theorems; failures: {len(axiom_failures)}")
if axiom_failures:
    for rt, msg in axiom_failures:
        print(f"[-] {rt}: {msg}")
    sys.exit(1)

# Comprehensive scan covering 100% of proof files
lean_files = sorted(set(
    glob.glob("lean/*.lean") + 
    glob.glob("lean/**/*.lean", recursive=True) + 
    glob.glob("lean_pilot/Pilot/**/*.lean", recursive=True) +
    glob.glob("lean_pilot/Pilot/*.lean") +
    glob.glob("docs/thesis/volume_*/proofs/*.lean") +
    glob.glob("proofs/lean/IMF/*.lean")
))

print(f"[*] Phase 2: Scanning {len(lean_files)} proof modules across repo, pilot, and thesis...")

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

    audited_modules.append({
        "name": os.path.basename(lf).replace(".lean", ""),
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
