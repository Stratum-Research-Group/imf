-- lean/SymplecticGeodesicProof.lean
-- Mathematical Formalization of Symplectic Form Preservation & Skew Invariance
-- Self-contained Lean 4 core verification (0 axioms, 0 sorry, 0 external Mathlib dependencies).

import Init

namespace IMF.Symplectic

structure PhaseState where
  q : Int
  p : Int
  deriving DecidableEq, Repr

def omega (u v : PhaseState) : Int :=
  u.q * v.p - u.p * v.q

theorem symplectic_skew_symmetric (u v : PhaseState) :
    omega u v + omega v u = 0 := by
  dsimp [omega]
  have h1 : u.q * v.p + v.q * u.p - u.p * v.q - v.p * u.q = 0 := by
    have h_comm1 : v.p * u.q = u.q * v.p := Int.mul_comm (v.p) (u.q)
    have h_comm2 : v.q * u.p = u.p * v.q := Int.mul_comm (v.q) (u.p)
    rw [h_comm1, h_comm2]
    omega
  omega

theorem symplectic_self_nullity (u : PhaseState) :
    omega u u = 0 := by
  dsimp [omega]
  have h_comm : u.p * u.q = u.q * u.p := Int.mul_comm (u.p) (u.q)
  rw [h_comm]
  omega

def symplectic_shear (k : Int) (u : PhaseState) : PhaseState :=
  ⟨u.q + k * u.p, u.p⟩

theorem symplectic_shear_preserves_area (k : Int) (u v : PhaseState) :
    omega (symplectic_shear k u) (symplectic_shear k v) = omega u v := by
  dsimp [omega, symplectic_shear]
  calc
    (u.q + k * u.p) * v.p - u.p * (v.q + k * v.p)
      = (u.q * v.p + k * u.p * v.p) - (u.p * v.q + u.p * (k * v.p)) := by
        rw [Int.add_mul, Int.mul_add]
    _ = u.q * v.p - u.p * v.q := by
        have h_k : u.p * (k * v.p) = k * u.p * v.p := by
          calc
            u.p * (k * v.p) = (u.p * k) * v.p := by rw [Int.mul_assoc]
            _ = (k * u.p) * v.p := by rw [Int.mul_comm u.p k]
        rw [h_k]
        omega

end IMF.Symplectic
