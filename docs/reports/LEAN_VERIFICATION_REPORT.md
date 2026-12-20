# Lean Verification Report

Toolchain: **Lean v4.33.1 / Mathlib v4.33.1**.

Per-theorem faithfulness record for `lean/`: every hypothesis each main theorem's signature declares, classified against the result the theorem is named for, with the status of every declaration: [`lean-faithfulness-ledger/`](lean-faithfulness-ledger/) (Markdown and a static page).

## Current Verified State

- **Full `lake build` coverage ([lakefile.lean](file:///home/akarta/Projects/0.WiP/IMF/lakefile.lean)):** **457** targets (`213` in `lean/` including `ComplexityFoundations.lean` and `PvsNPDecomposition.lean`, `156` in `lean_pilot/Pilot/`, `87` in `docs/thesis/`, `1` in `proofs/lean/IMF/`), passing `9174` jobs with `0` errors.
- **Mathlib Integrity Audit (`scripts/verify_mathlib_proof_integrity.py --all --strict`):** **457 / 457** Certified Mathlib (`0` `keep-core`, `0` Remaining Scaffolds, `0` `sorry`/`admit`, `0` custom `axiom`s).
- **Kernel Axiom Audit (`scripts/verify_lean4_axioms.py`):** `#print axioms` verified across `1386` theorems with `0` failures using only standard CIC axioms `[propext, Classical.choice, Quot.sound]`; detailed per-file SHA-256 inventory is generated in [LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md](file:///home/akarta/Projects/0.WiP/IMF/docs/thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md).
- **Automated Theorem Proving (ATP) Pipeline:** `imf/mcts_lean_prover.py` (`PersistentLeanServer` LSP with `didChange` URI reuse & crash recovery, `done`-guarded `first | ...` batching, `exact?`/`apply?`/`simp?`/`aesop?` lookup, UCB1 MCTS + 2-step hole repair) is wired into `scripts/verify_mathlib_proof_integrity.py --auto-prove`, `scripts/run_megagym_pipeline.py` Stage 7 (`--strict --auto-prove`, full 8-stage non-`--fast` pass in `480.79s`), and `imf/lean_tactic_search.py`.
- **P vs NP & Uncrossing Formalizations:** [PvsNPDecomposition.lean](file:///home/akarta/Projects/0.WiP/IMF/lean/PvsNPDecomposition.lean) formalizes `BoolCircuit` (with `xor`), `CNF`/`SAT`, recursive Tseitin soundness & completeness (`compileCircuit_sound`, `compileCircuit_complete`, `compileCircuit_clauses_le`, `circuit_sat_iff_cnf_sat`, `cook_levin_circuit_to_cnf`), `P/poly` lower-bound separation, and all three classical barriers (`relativization_barrier`, `natural_proofs_barrier`, `algebrization_barrier`); [ETHUncrossingSpec.lean](file:///home/akarta/Projects/0.WiP/IMF/lean/IMF/ETHUncrossingSpec.lean) formalizes `singlet_swap_uncrossing_exact` matching `TensorSAT` across all 16 Boolean inputs.

## Target Group Breakdown

| Target Group | Library Name(s) | Files | Mathlib Certified | `sorry` / `admit` |
|:--|:--|--:|--:|--:|
| `lean/` + `lean/IMF/` | `IMF` + 4 standalone | 213 | 213 | 0 |
| `lean_pilot/Pilot/` | `Pilot` | 156 | 156 | 0 |
| `docs/thesis/volume_*/proofs/` | `ThesisVol1`–`ThesisVol4` | 87 | 87 | 0 |
| `proofs/lean/IMF/` | `ProofsIMF` | 1 | 1 | 0 |
| **Total** | **10 `lean_lib` targets** | **457** | **457** | **0** |
