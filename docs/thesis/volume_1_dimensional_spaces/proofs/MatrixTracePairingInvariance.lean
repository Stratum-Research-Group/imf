import Mathlib
import MatrixCommutatorJacobi

open Matrix

/-!
# Matrix Trace Pairing Symmetry and Commutator Invariance

Defines the bilinear trace pairing `trace_pairing X Y = trace (X * Y)` on
`Matrix (Fin n) (Fin n) ℝ` and proves symmetry and adjoint commutator invariance
`trace_pairing (bracket X Y) Z = trace_pairing X (bracket Y Z)`.
-/

def trace_pairing {n : ℕ} (X Y : Matrix (Fin n) (Fin n) ℝ) : ℝ :=
  trace (X * Y)

theorem trace_pairing_symm {n : ℕ} (X Y : Matrix (Fin n) (Fin n) ℝ) :
    trace_pairing X Y = trace_pairing Y X := by
  unfold trace_pairing
  exact trace_mul_comm X Y

theorem trace_pairing_bracket_invariant {n : ℕ} (X Y Z : Matrix (Fin n) (Fin n) ℝ) :
    trace_pairing (bracket X Y) Z = trace_pairing X (bracket Y Z) := by
  unfold trace_pairing bracket
  simp only [sub_mul, mul_sub, trace_sub, mul_assoc]
  congr 1
  rw [trace_mul_comm Y (X * Z)]
  rw [mul_assoc]

#print axioms trace_pairing_symm
#print axioms trace_pairing_bracket_invariant
