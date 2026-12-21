import Mathlib
import MatrixCommutatorJacobi

open Matrix

/-!
# Commuting Matrices Have Zero Commutator Bracket

Proves that `C * X = X * C` implies `bracket C X = 0` and `bracket X C = 0`.
-/

theorem commuting_matrix_bracket_zero {n : ℕ} (C X : Matrix (Fin n) (Fin n) ℝ)
    (hC : C * X = X * C) :
    bracket C X = 0 := by
  unfold bracket
  rw [hC, sub_self]

theorem commuting_matrix_bracket_zero_symm {n : ℕ} (C X : Matrix (Fin n) (Fin n) ℝ)
    (hC : C * X = X * C) :
    bracket X C = 0 := by
  unfold bracket
  rw [hC, sub_self]

#print axioms commuting_matrix_bracket_zero
#print axioms commuting_matrix_bracket_zero_symm
