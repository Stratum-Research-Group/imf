# Volume VII - Proof and Measure - Progress Ledger

Status: COMPLETE (all 12 parts delivered)
Words: 15,766 total (~63 pages at the series' 250 words-per-page assumption)
Real material limit: the volume is a forensic audit; its natural length is set by
the number of distinct artifacts under audit (2 repos, 2 audit scripts, 1 battery,
2 kernels, 1 registry) and the P-series findings. No padding added to approach the
300-page target; that target is unreachable from the real material and the
shortfall is reported, per the standing rule.

## Parts
- 00_frontmatter_prologue.txt (frontmatter + Prologue: The Proof Ledger) - delivered, corrected once
- ch01_the_three_audits.txt - delivered, corrected once
- ch02_the_genuine_core.txt - delivered, corrected once
- ch03_the_vacuous_shell.txt - delivered, corrected twice (evidence entry; counts)
- ch04_the_audit_instrument.txt - delivered, revised through 4 correction rounds
- ch05_the_weft_formalsuite.txt - delivered, adversarial rewrite + consistency pass
- ch06_falsification_protocols.txt - delivered, incl. ACTUAL battery run
- ch07_the_seam.txt - delivered, consistency + sign-correction pass
- ch08_the_claim_census.txt - delivered
- ch09_closing_the_ledger.txt - delivered
- appendixA_proof_index.txt - delivered

## Findings (P-series)
- P-01 (IMF, high): lean/CayleyUnitarityProof.lean vacuous - constant-1 determinant,
  rfl proof, docstring claiming full Cayley unitarity. Passes all committed audits.
- P-02 (WEFT, high): template suite - 463/523 modules share the template's theorem
  names (exhaustive count); 2-file sample read in full is byte-identical apart from
  namespace; 60-file minority unexamined; corpus-wide fidelity needs-measurement.
- P-03 (WEFT, high): verify_fast_gate.sh [2/5] prints "Zero non-standard axioms,
  Zero sorry" after lake build, which checks neither.
- P-04 (WEFT+IMF, moderate): 7 WEFT modules unregistered/unreachable; IMF build
  cones are 49/205 (lean/) and 84/156 (pilot) - both Cayley files outside.
- P-05 (WEFT, high): verify_all_leans.py exits 1 on its own first target at the
  pin (raw-text sorry regex vs header comment); success lines unconditional prints.
- P-06 (IMF, high): cayley_isometry_pipeline.py - real configured kernel-query
  mechanism over integer-arithmetic statements presented as SO(N) isometry.

## Measured run record
- Forensic battery (IMF @ d35ba310, CPU-only test environment, torch 2.14.1+cpu,
  pytest 9.2.0, pyarrow): T1,T2,T3,T4,T6,T7 PASS; T5 blocked at import
  (ModuleNotFoundError: triton via imf/triton_unitary_ssm_kernel.py line 13),
  assertion never reached. Commands in ch06 Sec 6.3.

## Calibration
- Proved-faithful exemplar: Pilot/CayleyOrthogonal.lean + lean/CayleyNormPreservation.lean
  (statement fidelity source-read; kernel-check component from repo documents only).

## Open items for Nick
1. The ten-item backlog of Ch. 9 Sec. 9.2 (each with a named closer).
2. T5 portability: causality falsifier unrunnable without a triton-bearing env.
3. Vol IV page-count expansion decision remains open from 2026-11-30 08:12.
