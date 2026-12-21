import Mathlib
import PoissonBracketJacobi

open Matrix

/-!
# Left-Multiplied Matrix Commutator Identity `[J * A, J * B] = J * (A * J * B - B * J * A)`
-/

def matrix_commutator {n : ℕ} (X Y : Matrix (Fin n) (Fin n) ℝ) : Matrix (Fin n) (Fin n) ℝ :=
  X * Y - Y * X

theorem left_mul_commutator_eq_twisted_bracket {n : ℕ} (J A B : Matrix (Fin n) (Fin n) ℝ) :
    matrix_commutator (J * A) (J * B) = J * (poisson_bracket J A B) := by
  unfold matrix_commutator poisson_bracket
  simp only [mul_sub, mul_assoc]

theorem matrix_commutator_anticomm {n : ℕ} (X Y : Matrix (Fin n) (Fin n) ℝ) :
    matrix_commutator X Y = - matrix_commutator Y X := by
  unfold matrix_commutator
  simp only [neg_sub]

#print axioms left_mul_commutator_eq_twisted_bracket
#print axioms matrix_commutator_anticomm
