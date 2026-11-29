import Mathlib
import Mathlib.RingTheory.Nullstellensatz

namespace IMF.Algebra

/-!
# Hilbert's Nullstellensatz: Radical Ideal and Vanishing Locus Equivalence
Grounded in Mathlib algebraic geometry and commutative algebra.
-/

/-- Hilbert's Nullstellensatz: For any ideal I in the multivariate polynomial ring over a field k,
    the vanishing ideal of its zero locus in an algebraically closed field K equals the radical of I:
    I(V(I)) = √I. -/
theorem hilbert_nullstellensatz_radical {k : Type*} {K : Type*} [Field k] [Field K] [Algebra k K]
    {σ : Type*} [IsAlgClosed K] [Finite σ] (I : Ideal (MvPolynomial σ k)) :
    MvPolynomial.vanishingIdeal k (MvPolynomial.zeroLocus K I) = I.radical :=
  MvPolynomial.vanishingIdeal_zeroLocus_eq_radical I

#print axioms hilbert_nullstellensatz_radical

end IMF.Algebra
