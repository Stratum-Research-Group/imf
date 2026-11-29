import Mathlib
import Mathlib.FieldTheory.ChevalleyWarning

namespace IMF.Algebra

/-!
# Chevalley-Warning Theorem: Zero Locus Cardinality over Finite Fields
Grounded in Mathlib field theory.
-/

/-- Chevalley-Warning Theorem: For a collection of polynomials over a finite field K of characteristic p
    whose total degree sum is strictly less than the number of variables, the number of common zeros
    is divisible by p. -/
theorem chevalley_warning_divisible {K : Type*} {σ : Type*} {ι : Type*}
    [Fintype K] [Field K] [Fintype σ] [DecidableEq σ] [DecidableEq K] (p : ℕ) [CharP K p]
    (s : Finset ι) (f : ι → MvPolynomial σ K)
    (h_deg : ∑ i ∈ s, (f i).totalDegree < Fintype.card σ) :
    p ∣ Fintype.card { x : σ → K // ∀ i ∈ s, MvPolynomial.eval x (f i) = 0 } :=
  char_dvd_card_solutions_of_sum_lt p h_deg

#print axioms chevalley_warning_divisible

end IMF.Algebra
