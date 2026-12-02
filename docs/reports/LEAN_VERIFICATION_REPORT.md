# Lean Verification Report

Toolchain: **Lean v4.33.1 / Mathlib v4.33.1**.

## Current Verified State

- **Full `lake build` coverage ([lakefile.lean](file:///home/akarta/Projects/0.WiP/IMF/lakefile.lean)):** **456** targets (`212` in `lean/` including `PvsNPComplexitySpec.lean`, `156` in `lean_pilot/Pilot/`, `87` in `docs/thesis/`, `1` in `proofs/lean/IMF/`), passing `9172` jobs with `0` errors.
- **Mathlib Integrity Audit (`scripts/verify_mathlib_proof_integrity.py --all --strict`):** **456 / 456** Certified Mathlib (`0` `keep-core`, `0` Remaining Scaffolds, `0` `sorry`/`admit`, `0` custom `axiom`s).
- **Kernel Axiom Audit (`scripts/verify_lean4_axioms.py`):** `#print axioms` verified with `0` failures across standard CIC axioms `[propext, Classical.choice, Quot.sound]`; detailed per-file SHA-256 inventory is generated in [LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md](file:///home/akarta/Projects/0.WiP/IMF/docs/thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md).
- **Automated Theorem Proving (ATP) Pipeline:** `imf/mcts_lean_prover.py` (`PersistentLeanServer` LSP with `didChange` URI reuse & crash recovery, `done`-guarded `first | ...` batching, `exact?`/`apply?`/`simp?`/`aesop?` lookup, UCB1 MCTS + 2-step hole repair) is wired into `scripts/verify_mathlib_proof_integrity.py --auto-prove`, `scripts/run_megagym_pipeline.py` Stage 7 (`--strict --auto-prove`), and `imf/lean_tactic_search.py`.

## Target Group Breakdown

| Target Group | Library Name(s) | Files | Mathlib Certified | `sorry` / `admit` |
|:--|:--|--:|--:|--:|
| `lean/` + `lean/IMF/` | `IMF` + 4 standalone | 212 | 212 | 0 |
| `lean_pilot/Pilot/` | `Pilot` | 156 | 156 | 0 |
| `docs/thesis/volume_*/proofs/` | `ThesisVol1`–`ThesisVol4` | 87 | 87 | 0 |
| `proofs/lean/IMF/` | `ProofsIMF` | 1 | 1 | 0 |
| **Total** | **10 `lean_lib` targets** | **456** | **456** | **0** |
