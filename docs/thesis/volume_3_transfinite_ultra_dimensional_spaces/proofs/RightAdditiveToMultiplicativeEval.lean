import Mathlib

/-!
# Right-Additive-to-Multiplicative Evaluation Map Identities

For `eval : F → D → G` (`AddCommGroup D`, `CommGroup G`) satisfying
`eval f (d₁ + d₂) = eval f d₁ * eval f d₂`, proves `eval f 0 = 1`,
`eval f (-d) = (eval f d)⁻¹`, and `eval f (n • d) = (eval f d) ^ n`.
-/

variable {F D G : Type*} [AddCommGroup D] [CommGroup G]

theorem right_eval_zero (eval : F → D → G)
    (hadd : ∀ f d₁ d₂, eval f (d₁ + d₂) = eval f d₁ * eval f d₂) (f : F) :
    eval f 0 = 1 := by
  have h := hadd f 0 0
  rw [add_zero] at h
  have h2 : eval f 0 * eval f 0 = eval f 0 * 1 := by rw [mul_one, ← h]
  exact mul_left_cancel h2

theorem right_eval_neg (eval : F → D → G)
    (hadd : ∀ f d₁ d₂, eval f (d₁ + d₂) = eval f d₁ * eval f d₂) (f : F) (d : D) :
    eval f (-d) = (eval f d)⁻¹ := by
  have h := hadd f (-d) d
  rw [neg_add_cancel, right_eval_zero eval hadd f] at h
  exact eq_inv_of_mul_eq_one_left h.symm

theorem right_eval_nsmul (eval : F → D → G)
    (hadd : ∀ f d₁ d₂, eval f (d₁ + d₂) = eval f d₁ * eval f d₂) (f : F) (d : D) (n : ℕ) :
    eval f (n • d) = (eval f d) ^ n := by
  induction' n with k ih
  · simp only [zero_smul, pow_zero]
    exact right_eval_zero eval hadd f
  · rw [succ_nsmul, hadd, ih, pow_succ, mul_comm]

#print axioms right_eval_zero
#print axioms right_eval_neg
#print axioms right_eval_nsmul
