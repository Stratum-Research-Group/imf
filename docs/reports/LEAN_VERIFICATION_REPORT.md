# Lean Verification Report

Toolchain: **Lean v4.33.1 / Mathlib v4.33.1** (rev `0df444a360`).

Per-theorem faithfulness record across all `132` Lake root modules (`lean/`, `docs/thesis/`, and `proofs/lean/IMF/`): every hypothesis each principal theorem's signature declares is classified against the result the theorem is named for, with a 16-hex SHA-256 signature digest (`sig_sha256`) and per-declaration status in [`lean-faithfulness-ledger/`](lean-faithfulness-ledger/) ([`IMF-LEAN-FAITHFULNESS-LEDGER.md`](lean-faithfulness-ledger/IMF-LEAN-FAITHFULNESS-LEDGER.md) and [`index.html`](lean-faithfulness-ledger/index.html)).

## Current Verified State

- **Full `lake build` coverage ([`lakefile.lean`](../../lakefile.lean)):** **`132`** root modules (`49` top-level `lean/`, `18` `lean/IMF/`, `23` `ThesisVol1`, `9` `ThesisVol2`, `30` `ThesisVol3`, `2` `ThesisVol4`, and `1` `ProofsIMF`; legacy `lean_pilot/` retired), compiling `8,842` jobs with `0` errors.
- **Mathlib & Exact-Arithmetic Integrity Audit ([`scripts/verify_mathlib_proof_integrity.py`](../../scripts/verify_mathlib_proof_integrity.py) `--all --strict`):** **`132 / 132`** Certified Mathlib (`0` `keep-core`, `0` Remaining Scaffolds, `0` `sorry`/`admit`, `0` custom `axiom`s, `0` IEEE `Float` types or decimal float literals).
- **Kernel Axiom Audit ([`scripts/verify_lean4_axioms.py`](../../scripts/verify_lean4_axioms.py)):** `#print axioms` verified across **`1007`** theorem checks (`0` failures) using only standard CIC axioms `[propext, Classical.choice, Quot.sound]`, with 1-for-1 `(module, theorem)` sync against all **`555`** public theorem rows in [`AXIOMS.md`](../../AXIOMS.md) (`0` stale, `0` omitted) and [`LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md`](../thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md).
- **Signature-Hashed Faithfulness Ledger ([`build_ledger.py`](lean-faithfulness-ledger/build_ledger.py)):**
  - **Entries (`132` files, `560` theorems/lemmas including `5` private helpers in `PvsNPDecomposition.lean`):** `FAITHFUL 119, WRAPPER 13, OVERCLAIM 0, TEMPLATE 0, UNRESOLVED 0` (any unreviewed signature edit triggers `STALE_SIGNATURE` and exits non-zero in CI; any subordinate `OVERCLAIM (...)` declaration escalates its file entry to `OVERCLAIM`).
  - **Registered declarations (`560`, `507` audited in entry declaration tables):** `FAITHFUL 118, PROVED 147, WRAPPER 98, COMPUTED 144, OVERCLAIM 0, TEMPLATE 0, UNRESOLVED 0`.
  - **Hypothesis rows (`412` principal-theorem binders):** `CIRCULAR 0, FAITHFUL 113, LEAN-ONLY 151, ASSUMED 5, TEMPLATE 0, UNRESOLVED 143` (explicitly flagging the `143` signature binders whose conditions are not spelled out in the short `claimed` summary).
- **Negative-Control Mutation Gates ([`scripts/lean_mutation_check.py`](../../scripts/lean_mutation_check.py), [`benchmark_results/lean_mutation_audit.json`](../../benchmark_results/lean_mutation_audit.json)):**
  - **Hypothesis-drop hard gate (`drop_hyp`):** **`458` tested, `0` decorative survivors**.
  - **Premise non-vacuity hard gate (`vacuity`):** **`299` tested, `0` contradictory-premise survivors**.
  - **Bound-tightening advisory detector (`tighten_bound`, report-only, never a gate):** `92` tested, `3` strict-capable inequality proofs reported.
- **Automated Theorem Proving (ATP) Pipeline ([`imf/mcts_lean_prover.py`](../../imf/mcts_lean_prover.py)):** `PersistentLeanServer` LSP with `didChange` URI reuse, `done`-guarded `first | ...` batching, `exact?`/`apply?`/`simp?`/`aesop?` lookup, and UCB1 MCTS, recording `search_time_sec` separately from standalone certificate replay `kernel_verify_time_sec`.
- **P vs NP & Uncrossing Formalizations:** [`PvsNPDecomposition.lean`](../../lean/PvsNPDecomposition.lean) formalizes `BoolCircuit` (with `xor`), `CNF`/`SAT`, recursive Tseitin soundness & completeness (`compileCircuit_sound`, `compileCircuit_complete`, `compileCircuit_clauses_le`, `circuit_sat_iff_cnf_sat`, `cook_levin_circuit_to_cnf`), `P/poly` lower-bound separation, and the classical barriers (`relativization_barrier`, `natural_proofs_barrier`, `algebrization_barrier`); [`ETHUncrossingSpec.lean`](../../lean/IMF/ETHUncrossingSpec.lean) formalizes Householder reflection involutivity and norm preservation on `ℤ` and `ℝ`.

## Target Group Breakdown

| Target Group | `lean_lib` Target | Files | Mathlib Certified | `FAITHFUL` / `WRAPPER` | `sorry` / `admit` |
|:--|:--|--:|--:|:--:|--:|
| `lean/*.lean` + `lean/IMF/*.lean` | `IMF` | 66 | 66 | 54 / 12 | 0 |
| `docs/thesis/volume_1_dimensional_spaces/proofs/` | `ThesisVol1` | 23 | 23 | 23 / 0 | 0 |
| `docs/thesis/volume_2_higher_dimensional_spaces/proofs/` | `ThesisVol2` | 9 | 9 | 8 / 1 | 0 |
| `docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/` | `ThesisVol3` | 30 | 30 | 30 / 0 | 0 |
| `docs/thesis/volume_4_memory_in_silicon/proofs/` | `ThesisVol4` | 2 | 2 | 2 / 0 | 0 |
| `proofs/lean/IMF/` | `ProofsIMF` | 1 | 1 | 1 / 0 | 0 |
| **Total** | **6 `lean_lib` targets** | **131** | **131** | **118 / 13** | **0** |
