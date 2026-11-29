import Mathlib
import Mathlib.RingTheory.Ideal.Basic
import Mathlib.RingTheory.Nakayama

namespace IMF.Algebra

/-!
# Nakayama's Lemma
Grounded in Mathlib commutative ring and module theory.
-/

/-- Standard formulation of Nakayama's Lemma for finitely generated submodules over commutative rings:
    If N is a finitely generated R-submodule and J is an ideal contained in the Jacobson radical of (0)
    such that N ≤ J • N, then N = ⊥. -/
theorem nakayama_submodule_zero {R : Type*} [CommRing R] {M : Type*} [AddCommGroup M] [Module R M]
    (J : Ideal R) (N : Submodule R M) (hN : N.FG)
    (h_jac : J ≤ Ideal.jacobson ⊥)
    (h_le : N ≤ J • N) :
    N = ⊥ :=
  Submodule.eq_bot_of_le_smul_of_le_jacobson_bot J N hN h_le h_jac

#print axioms nakayama_submodule_zero

end IMF.Algebra
