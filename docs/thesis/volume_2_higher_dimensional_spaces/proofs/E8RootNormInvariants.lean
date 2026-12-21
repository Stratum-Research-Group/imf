import Mathlib

/-!
# E8 Root Vector Norm-Squared Invariants on `Fin 8 → ℝ`

Proves over explicit vectors `v : Fin 8 → ℝ` that both minimal-root families of the
`E₈` root system have squared Euclidean norm `∑ k : Fin 8, (v k) ^ 2 = 2`:
1. `e8_integer_root_norm_sq`: any vector supported on two distinct coordinates
   `i ≠ j : Fin 8` with entries `s₁, s₂ ∈ {-1, 1}` and `0` on the remaining six
   coordinates satisfies `∑ k : Fin 8, (v k) ^ 2 = 2`.
2. `e8_half_integer_root_norm_sq`: any half-integer spinor vector `v : Fin 8 → ℝ`
   with `v k ∈ {-1/2, 1/2}` at all eight coordinates satisfies
   `∑ k : Fin 8, (v k) ^ 2 = 2`.
-/

namespace IMF.Vol2.E8Lattice

/-- Integer-type `E₈` root vector in `Fin 8 → ℝ`: entries `s₁, s₂ ∈ {±1}` at `i ≠ j` and `0` elsewhere have `∑ (v k)^2 = 2`. -/
theorem e8_integer_root_norm_sq (i j : Fin 8) (hij : i ≠ j)
    (s1 s2 : ℝ) (h1 : s1 = 1 ∨ s1 = -1) (h2 : s2 = 1 ∨ s2 = -1)
    (v : Fin 8 → ℝ)
    (hv : ∀ k : Fin 8, v k = if k = i then s1 else if k = j then s2 else 0) :
    (∑ k : Fin 8, (v k) ^ 2) = 2 := by
  have h_split : (∑ k : Fin 8, (v k) ^ 2) = (v i) ^ 2 + (v j) ^ 2 := by
    rw [← Finset.add_sum_erase Finset.univ (fun k => (v k) ^ 2) (Finset.mem_univ i)]
    rw [← Finset.add_sum_erase (Finset.univ.erase i) (fun k => (v k) ^ 2)
        (Finset.mem_erase.mpr ⟨hij.symm, Finset.mem_univ j⟩)]
    have h_rest : ∑ k ∈ (Finset.univ.erase i).erase j, (v k) ^ 2 = 0 := by
      apply Finset.sum_eq_zero
      intro k hk
      have hkj : k ≠ j := (Finset.mem_erase.mp hk).1
      have hki : k ≠ i := (Finset.mem_erase.mp (Finset.mem_erase.mp hk).2).1
      rw [hv k, if_neg hki, if_neg hkj]
      norm_num
    rw [h_rest, add_zero]
  rw [h_split, hv i, if_pos rfl, hv j, if_neg hij.symm, if_pos rfl]
  rcases h1 with rfl | rfl <;> rcases h2 with rfl | rfl <;> norm_num

/-- Half-integer spinor `E₈` root vector in `Fin 8 → ℝ`: `v k ∈ {±1/2}` for all `k : Fin 8` implies `∑ (v k)^2 = 2`. -/
theorem e8_half_integer_root_norm_sq (v : Fin 8 → ℝ)
    (hv : ∀ k : Fin 8, v k = 1 / 2 ∨ v k = - (1 / 2)) :
    (∑ k : Fin 8, (v k) ^ 2) = 2 := by
  have h_coord : ∀ k : Fin 8, (v k) ^ 2 = (1 / 4 : ℝ) := by
    intro k
    rcases hv k with hk | hk <;> rw [hk] <;> norm_num
  simp_rw [h_coord]
  simp [Finset.sum_const, Fintype.card_fin]
  norm_num

#print axioms e8_integer_root_norm_sq
#print axioms e8_half_integer_root_norm_sq

end IMF.Vol2.E8Lattice
