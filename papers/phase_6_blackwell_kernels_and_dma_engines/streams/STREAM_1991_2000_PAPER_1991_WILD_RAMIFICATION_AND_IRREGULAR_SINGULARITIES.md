# Paper 1991 — Wild Ramification, Swan Conductors and Stokes Phenomena on Bun_G(D)

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)

## Stage 1 — Empirical Paradox
Tame (Iwahori) level structure (Paper 1981) cannot describe local systems with irregular singularities: the Swan conductor is nonzero and Stokes data appear.

## Stage 2 — Heuristic Hypotheses
(A) Truncate to tame part — loses all wild packets. (B) Filter by slopes (Katz/Deligne–Malgrange) and track Stokes sectors — selected.

## Stage 3 — Mathematical Deduction
Artin conductor a(ρ) = sw(ρ) + dim ρ − dim ρ^I, hence sw ≤ a, with equality of a and dim ρ − dim ρ^I exactly in the tame case. For a connection with total irregularity irr, the number of Stokes sectors at a pole is 2·irr (model).

## Stage 4 — Bottleneck Diagnosis
Stokes matrices are triangular with unit diagonal; batched products are dense matmuls and map well to tensor cores. Honest limit: the benchmark below uses random unipotent matrices, not real Stokes data.

## Stage 5 — Verified Invariant
`lean/MotivicLanglandsWildRamificationProof.lean` proves the arithmetic identities above (no `sorry`, no custom axioms). **Scope:** these are bookkeeping lemmas over hypotheses in structures; they do not prove any Langlands statement.
