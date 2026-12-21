import Mathlib
import MatrixCommutatorJacobi
import MatrixTracePairingInvariance

open Matrix

/-!
# Matrix Trace Pairing Orthogonal-Complement and Radical Ideal Closure

For `trace_pairing X Y = trace (X * Y)` on `Matrix (Fin n) (Fin n) ℝ`:
1. `trace_pairing_bracket_anticomm`: `trace_pairing [X, Y] Z = - trace_pairing [Y, X] Z`.
2. `trace_pairing_orthogonal_ideal_invariance`: `trace_pairing Z [X, A] = 0 → trace_pairing [X, Z] A = 0`.
3. `trace_pairing_radical_ideal_invariance`: the radical `{Z | ∀ Y, trace_pairing Z Y = 0}` is closed under `[X, Z]`.
-/

theorem trace_pairing_bracket_anticomm {n : ℕ} (X Y Z : Matrix (Fin n) (Fin n) ℝ) :
    trace_pairing (bracket X Y) Z = - trace_pairing (bracket Y X) Z := by
  unfold bracket trace_pairing
  have h_neg : X * Y - Y * X = - (Y * X - X * Y) := by
    abel
  rw [h_neg, neg_mul, trace_neg]

theorem trace_pairing_orthogonal_ideal_invariance {n : ℕ}
    (X Z A : Matrix (Fin n) (Fin n) ℝ)
    (h_orth : trace_pairing Z (bracket X A) = 0) :
    trace_pairing (bracket X Z) A = 0 := by
  rw [trace_pairing_bracket_anticomm X Z A]
  have h_inv := trace_pairing_bracket_invariant Z X A
  rw [h_inv, h_orth]
  simp only [neg_zero]

theorem trace_pairing_radical_ideal_invariance {n : ℕ}
    (X Z W : Matrix (Fin n) (Fin n) ℝ)
    (h_rad : ∀ Y : Matrix (Fin n) (Fin n) ℝ, trace_pairing Z Y = 0) :
    trace_pairing (bracket X Z) W = 0 := by
  apply trace_pairing_orthogonal_ideal_invariance X Z W
  exact h_rad (bracket X W)

#print axioms trace_pairing_bracket_anticomm
#print axioms trace_pairing_orthogonal_ideal_invariance
#print axioms trace_pairing_radical_ideal_invariance
