import Mathlib
import SymplecticInvariance

open Matrix

/-!
# Multiplicative Closure of `J`-Preserving (`Mᵀ * J * M = J`) Matrices
-/

def is_symplectic {n : ℕ} (J M : Matrix (Fin n) (Fin n) ℝ) : Prop :=
  Mᵀ * J * M = J

theorem symplectic_composition {n : ℕ} (J M1 M2 : Matrix (Fin n) (Fin n) ℝ)
    (h1 : is_symplectic J M1) (h2 : is_symplectic J M2) :
    is_symplectic J (M1 * M2) := by
  unfold is_symplectic at *
  calc
    (M1 * M2)ᵀ * J * (M1 * M2)
      = (M2ᵀ * M1ᵀ) * J * (M1 * M2) := by rw [Matrix.transpose_mul]
    _ = M2ᵀ * (M1ᵀ * J * M1) * M2   := by simp only [mul_assoc]
    _ = M2ᵀ * J * M2                := by rw [h1]
    _ = J                           := h2

theorem symplectic_triple_composition {n : ℕ} (J M1 M2 M3 : Matrix (Fin n) (Fin n) ℝ)
    (h1 : is_symplectic J M1) (h2 : is_symplectic J M2) (h3 : is_symplectic J M3) :
    is_symplectic J (M1 * M2 * M3) := by
  have h12 : is_symplectic J (M1 * M2) := symplectic_composition J M1 M2 h1 h2
  exact symplectic_composition J (M1 * M2) M3 h12 h3

#print axioms symplectic_composition
#print axioms symplectic_triple_composition
