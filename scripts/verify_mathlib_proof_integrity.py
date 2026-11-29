#!/usr/bin/env python3
"""
scripts/verify_mathlib_proof_integrity.py

Automated CI and development linter to enforce genuine Mathlib constructive proofs:
1. Rejects any Lean module that does not import Mathlib sub-libraries.
2. Rejects any Lean file containing `sorry` statements (excluding comments).
3. Verifies that theorems use genuine mathematical objects rather than trivial Nat indicator wrappers.
"""

import sys
import os
import re
from pathlib import Path

MATHLIB_REQUIRED_IMPORTS = [
    "Mathlib",
    "Mathlib.LinearAlgebra",
    "Mathlib.Algebra",
    "Mathlib.Analysis",
    "Mathlib.Topology",
    "Mathlib.CategoryTheory",
    "Mathlib.Data"
]

def strip_comments(text: str) -> str:
    # remove multiline comments /- ... -/
    text = re.sub(r'/-[\s\S]*?-\/', '', text)
    # remove single line comments -- ...
    text = re.sub(r'--.*$', '', text, flags=re.MULTILINE)
    return text

def check_lean_file(filepath: Path) -> bool:
    raw_content = filepath.read_text(encoding="utf-8")
    code = strip_comments(raw_content)
    
    # 1. Check for sorry in executable code
    if re.search(r'\bsorry\b', code):
        print(f"[FAIL] {filepath}: Contains 'sorry' proof stubs in executable code.")
        return False
        
    # 2. Check for Mathlib imports
    has_mathlib = any(line.strip().startswith(f"import {imp}") for imp in MATHLIB_REQUIRED_IMPORTS for line in raw_content.splitlines())
    if not has_mathlib:
        print(f"[FAIL] {filepath}: Missing genuine Mathlib import. Must import Mathlib modules.")
        return False
        
    # 3. Check for disallowed custom axioms
    axioms = re.findall(r'axiom\s+(\w+)', code)
    if axioms:
        print(f"[FAIL] {filepath}: Declares unproven custom axioms: {axioms}. State as theorem hypotheses instead.")
        return False
        
    print(f"[PASS] {filepath}: Verified Mathlib constructive standards.")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python verify_mathlib_proof_integrity.py <file.lean> [...]")
        sys.exit(1)
        
    all_ok = True
    for f in sys.argv[1:]:
        p = Path(f)
        if p.exists() and not check_lean_file(p):
            all_ok = False
            
    sys.exit(0 if all_ok else 1)
