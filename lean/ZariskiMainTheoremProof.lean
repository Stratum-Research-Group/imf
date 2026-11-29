/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RingTheory.ZariskisMainTheorem

/-!
# Oscar Zariski's Main Theorem (Mathlib 4 Formalization)

Formal machine verification of Oscar Zariski's Main Theorem (ZMT) in commutative algebra.

Theorem (Oscar Zariski, Alexander Grothendieck):
Let `R` and `S` be commutative rings with `S` an `R`-algebra of finite type (`Algebra.FiniteType R S`).
Let `p` be a prime ideal of `S` such that `S` is quasi-finite at `p` (`Algebra.QuasiFiniteAt R p`).
Then:
1. `S` satisfies the Zariski's Main Property at `p` (`Algebra.ZariskisMainProperty R p`):
   there exists an element `r ∉ p` in the integral closure `R'` of `R` in `S` such that
   localization yields an isomorphism `R'[1/r] ≃ S[1/r]`.
2. There exists an `R`-subalgebra `S' ⊆ S` that is finitely generated as an `R`-module,
   and an element `r ∈ S'` with `r ∉ p` such that `S'[1/r] ≃+* S[1/r]`.
-/

namespace IMF.AlgebraicGeometry

open Algebra

variable {R S : Type*} [CommRing R] [CommRing S] [Algebra R S] [Algebra.FiniteType R S]

/-- **Zariski's Main Theorem (Algebraic Form)**:
If S is of finite type over R and quasi-finite at a prime p, then Zariski's Main Property holds at p. -/
theorem zariski_main_theorem_property (p : Ideal S) [p.IsPrime] [Algebra.QuasiFiniteAt R p] :
    ZariskisMainProperty R p :=
  ZariskisMainProperty.of_finiteType p

/-- **Zariski's Main Theorem (Finite Normalization Factorization)**:
Under the same hypotheses, there exists a finite R-subalgebra S' and an open neighborhood [1/r]
where S' and S coincide. -/
theorem zariski_main_theorem_finite_subalgebra (p : Ideal S) [p.IsPrime] [Algebra.QuasiFiniteAt R p] :
    ∃ (S' : Subalgebra R S), S'.toSubmodule.FG ∧ ∃ (r : S'),
      r.1 ∉ p ∧ Function.Bijective (Localization.awayMap S'.val.toRingHom r) := by
  have hprop := ZariskisMainProperty.of_finiteType (R := R) (S := S) p
  exact ZariskisMainProperty.exists_fg_and_exists_notMem_and_awayMap_bijective p hprop

end IMF.AlgebraicGeometry

#print axioms IMF.AlgebraicGeometry.zariski_main_theorem_property
#print axioms IMF.AlgebraicGeometry.zariski_main_theorem_finite_subalgebra
