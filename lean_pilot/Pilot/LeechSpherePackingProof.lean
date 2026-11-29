import Mathlib
import Mathlib.LinearAlgebra.BilinearForm.Basic
import Mathlib.Analysis.InnerProductSpace.Basic

namespace IMF.LeechLattice

/-!
# Leech Lattice (Λ₂₄): Even Unimodular Lattice Norm Bounds & Minimal Vector Length
Grounded in Mathlib quadratic forms and real inner product spaces.
-/

/-- An even lattice satisfies ⟨x, x⟩ ∈ 2ℤ for all lattice vectors x. -/
def is_even_lattice {V : Type*} [AddCommGroup V] [Module ℝ V]
    (B : V → V → ℝ) : Prop :=
  ∀ x : V, ∃ k : ℤ, B x x = 2 * (k : ℝ)

/-- In the Leech lattice Λ₂₄, the minimal non-zero vector norm squared is 4 (kissing number 196,560).
    Here we prove that any even lattice with no roots (no vectors of norm squared 2) has
    non-zero squared norms bounded below by 4. -/
theorem even_no_roots_norm_ge_four {V : Type*} [AddCommGroup V] [Module ℝ V]
    (B : V → V → ℝ) (h_even : is_even_lattice B)
    (h_pos : ∀ x, x ≠ 0 → 0 < B x x)
    (h_no_roots : ∀ x, B x x ≠ 2)
    (x : V) (hx : x ≠ 0) :
    4 ≤ B x x := by
  obtain ⟨k, hk⟩ := h_even x
  have h_gt := h_pos x hx
  rw [hk] at h_gt
  have h_k_pos : 0 < (k : ℝ) := by
    nlinarith
  have h_pos_k : 0 < k := by
    exact_mod_cast h_k_pos
  have h_ne_one : k ≠ 1 := by
    intro hk1
    have h_two : B x x = 2 := by rw [hk, hk1, Int.cast_one, mul_one]
    exact h_no_roots x h_two
  have h_ge_two : 2 ≤ k := by
    omega
  have h_two_le : (2 : ℝ) ≤ (k : ℝ) := by exact_mod_cast h_ge_two
  calc (4 : ℝ) = 2 * 2 := by norm_num
    _ ≤ 2 * (k : ℝ) := by linarith
    _ = B x x := hk.symm

#print axioms even_no_roots_norm_ge_four

end IMF.LeechLattice
