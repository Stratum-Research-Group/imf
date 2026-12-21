import Mathlib
import MatrixCommutatorJacobi

open Matrix

/-!
# Linear Coadjoint Trace-Commutator Pairing Skew-Symmetry and Cyclic Jacobi Sum

Defines `coadjoint_pairing xi X Y = trace (xi * bracket X Y)` on `Matrix (Fin n) (Fin n) ℝ`
and proves skew-symmetry, alternation, and vanishing of the cyclic Jacobi sum.
-/

def coadjoint_pairing {n : ℕ} (xi X Y : Matrix (Fin n) (Fin n) ℝ) : ℝ :=
  Matrix.trace (xi * bracket X Y)

theorem coadjoint_pairing_skew_symm {n : ℕ} (xi X Y : Matrix (Fin n) (Fin n) ℝ) :
    coadjoint_pairing xi X Y = - coadjoint_pairing xi Y X := by
  unfold coadjoint_pairing bracket
  have h_bracket : X * Y - Y * X = - (Y * X - X * Y) := by
    simp only [neg_sub]
  rw [h_bracket, mul_neg, Matrix.trace_neg]

theorem coadjoint_pairing_alternating {n : ℕ} (xi X : Matrix (Fin n) (Fin n) ℝ) :
    coadjoint_pairing xi X X = 0 := by
  unfold coadjoint_pairing bracket
  simp only [sub_self, mul_zero, Matrix.trace_zero]

theorem coadjoint_pairing_jacobi_sum {n : ℕ} (xi X Y Z : Matrix (Fin n) (Fin n) ℝ) :
    coadjoint_pairing xi (bracket X Y) Z +
    coadjoint_pairing xi (bracket Y Z) X +
    coadjoint_pairing xi (bracket Z X) Y = 0 := by
  unfold coadjoint_pairing
  rw [← Matrix.trace_add, ← Matrix.trace_add]
  rw [← mul_add, ← mul_add]
  have h_jacobi : bracket (bracket X Y) Z + bracket (bracket Y Z) X + bracket (bracket Z X) Y = 0 := by
    unfold bracket
    simp only [mul_sub, sub_mul, mul_assoc]
    abel
  rw [h_jacobi, mul_zero, Matrix.trace_zero]

#print axioms coadjoint_pairing_skew_symm
#print axioms coadjoint_pairing_alternating
#print axioms coadjoint_pairing_jacobi_sum
