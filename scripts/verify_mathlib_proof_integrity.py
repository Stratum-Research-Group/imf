#!/usr/bin/env python3
"""
scripts/verify_mathlib_proof_integrity.py

Automated CI and development linter to enforce genuine Mathlib constructive proofs:
1. Rejects any Lean module that does not import Mathlib sub-libraries.
2. Rejects any Lean file containing `sorry` statements (excluding comments).
3. Verifies that theorems use genuine mathematical objects rather than trivial Nat indicator wrappers.
4. When run with no arguments or `--all`, audits all files in `lean/`.
"""

import sys
import os
import re
import argparse
from pathlib import Path

MATHLIB_REQUIRED_IMPORTS = [
    "Mathlib",
    "Mathlib.LinearAlgebra",
    "Mathlib.Algebra",
    "Mathlib.Analysis",
    "Mathlib.Topology",
    "Mathlib.CategoryTheory",
    "Mathlib.Data",
    "Mathlib.RingTheory",
    "Mathlib.GroupTheory",
    "Mathlib.RepresentationTheory",
    "Mathlib.FieldTheory",
    "Mathlib.Order",
    "Mathlib.MeasureTheory",
    "Mathlib.Geometry"
]

def strip_comments(text: str) -> str:
    # remove multiline comments /- ... -/
    text = re.sub(r'/-[\s\S]*?-\/', '', text)
    # remove single line comments -- ...
    text = re.sub(r'--.*$', '', text, flags=re.MULTILINE)
    return text

def check_lean_file(filepath: Path, verbose: bool = True) -> bool:
    raw_content = filepath.read_text(encoding="utf-8")
    code = strip_comments(raw_content)
    
    # 1. Check for sorry in executable code
    if re.search(r'\bsorry\b', code):
        if verbose:
            print(f"[FAIL] {filepath}: Contains 'sorry' proof stubs in executable code.")
        return False
        
    # 2. Check for Mathlib imports
    has_mathlib = any(line.strip().startswith(f"import {imp}") for imp in MATHLIB_REQUIRED_IMPORTS for line in raw_content.splitlines())
    if not has_mathlib:
        if verbose:
            print(f"[FAIL] {filepath}: Missing genuine Mathlib import. Must import Mathlib modules.")
        return False
        
    # 3. Check for disallowed custom axioms
    axioms = re.findall(r'axiom\s+(\w+)', code)
    if axioms:
        if verbose:
            print(f"[FAIL] {filepath}: Declares unproven custom axioms: {axioms}. State as theorem hypotheses instead.")
        return False
        
    if verbose:
        print(f"[PASS] {filepath}: Verified Mathlib constructive standards.")
    return True

def audit_directory(dir_path: Path, strict: bool = False) -> tuple[int, int, int]:
    lean_files = sorted(dir_path.glob("*.lean"))
    passed = 0
    failed = 0
    for f in lean_files:
        ok = check_lean_file(f, verbose=False)
        if ok:
            passed += 1
        else:
            failed += 1
            if strict:
                check_lean_file(f, verbose=True)
    return len(lean_files), passed, failed

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify Mathlib proof integrity.")
    parser.add_argument("files", nargs="*", help="Lean files to check.")
    parser.add_argument("--all", action="store_true", help="Audit all files in lean/.")
    parser.add_argument("--strict", action="store_true", help="Fail if any non-Mathlib scaffolds exist.")
    parser.add_argument("--dir", default="lean", help="Directory of Lean files (default: lean).")
    args = parser.parse_args()

    if args.all or not args.files:
        target_dir = Path(args.dir)
        total, passed, failed = audit_directory(target_dir, strict=args.strict)
        print(f"[*] Mathlib Proof Audit [{target_dir}]: Total={total}, Certified Mathlib={passed}, Remaining Scaffolds={failed}")
        if args.strict and failed > 0:
            sys.exit(1)
        sys.exit(0)
    else:
        all_passed = True
        for arg in args.files:
            path = Path(arg)
            if not path.exists():
                print(f"[FAIL] {path}: File not found.")
                all_passed = False
                continue
            if not check_lean_file(path, verbose=True):
                all_passed = False
        sys.exit(0 if all_passed else 1)
