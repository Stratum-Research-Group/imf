import Mathlib

/-!
# Bi-Additive-to-Multiplicative Commutative Group Pairing Identities

For `e : G₁ → G₂ → G_T` (`AddCommGroup G₁, G₂`, `CommGroup G_T`) converting `+` in
each argument into `*`, proves identity evaluation at `0`, inversion under negation,
`ℕ`-scalar exponentiation in each slot, and `e (a • P) (b • Q) = (e P Q) ^ (a * b)`.
-/

variable {G₁ G₂ G_T : Type*} [AddCommGroup G₁] [AddCommGroup G₂] [CommGroup G_T]

theorem mul_pairing_zero_left (e : G₁ → G₂ → G_T)
    (hleft : ∀ P₁ P₂ Q, e (P₁ + P₂) Q = e P₁ Q * e P₂ Q) (Q : G₂) :
    e 0 Q = 1 := by
  have h := hleft 0 0 Q
  rw [add_zero] at h
  have h2 : e 0 Q * e 0 Q = e 0 Q * 1 := by rw [mul_one, ← h]
  exact mul_left_cancel h2

theorem mul_pairing_zero_right (e : G₁ → G₂ → G_T)
    (hright : ∀ P Q₁ Q₂, e P (Q₁ + Q₂) = e P Q₁ * e P Q₂) (P : G₁) :
    e P 0 = 1 := by
  have h := hright P 0 0
  rw [add_zero] at h
  have h2 : e P 0 * e P 0 = e P 0 * 1 := by rw [mul_one, ← h]
  exact mul_left_cancel h2

theorem mul_pairing_neg_left (e : G₁ → G₂ → G_T)
    (hleft : ∀ P₁ P₂ Q, e (P₁ + P₂) Q = e P₁ Q * e P₂ Q) (P : G₁) (Q : G₂) :
    e (-P) Q = (e P Q)⁻¹ := by
  have h := hleft (-P) P Q
  rw [neg_add_cancel, mul_pairing_zero_left e hleft Q] at h
  exact eq_inv_of_mul_eq_one_left h.symm

theorem mul_pairing_neg_right (e : G₁ → G₂ → G_T)
    (hright : ∀ P Q₁ Q₂, e P (Q₁ + Q₂) = e P Q₁ * e P Q₂) (P : G₁) (Q : G₂) :
    e P (-Q) = (e P Q)⁻¹ := by
  have h := hright P (-Q) Q
  rw [neg_add_cancel, mul_pairing_zero_right e hright P] at h
  exact eq_inv_of_mul_eq_one_left h.symm

theorem mul_pairing_nsmul_left (e : G₁ → G₂ → G_T)
    (hleft : ∀ P₁ P₂ Q, e (P₁ + P₂) Q = e P₁ Q * e P₂ Q) (P : G₁) (Q : G₂) (n : ℕ) :
    e (n • P) Q = (e P Q) ^ n := by
  induction' n with k ih
  · simp only [zero_smul, pow_zero]
    exact mul_pairing_zero_left e hleft Q
  · rw [succ_nsmul, hleft, ih, pow_succ, mul_comm]

theorem mul_pairing_nsmul_right (e : G₁ → G₂ → G_T)
    (hright : ∀ P Q₁ Q₂, e P (Q₁ + Q₂) = e P Q₁ * e P Q₂) (P : G₁) (Q : G₂) (n : ℕ) :
    e P (n • Q) = (e P Q) ^ n := by
  induction' n with k ih
  · simp only [zero_smul, pow_zero]
    exact mul_pairing_zero_right e hright P
  · rw [succ_nsmul, hright, ih, pow_succ, mul_comm]

theorem mul_pairing_bilinear_nsmul (e : G₁ → G₂ → G_T)
    (hleft : ∀ P₁ P₂ Q, e (P₁ + P₂) Q = e P₁ Q * e P₂ Q)
    (hright : ∀ P Q₁ Q₂, e P (Q₁ + Q₂) = e P Q₁ * e P Q₂)
    (P : G₁) (Q : G₂) (a b : ℕ) :
    e (a • P) (b • Q) = (e P Q) ^ (a * b) := by
  rw [mul_pairing_nsmul_left e hleft, mul_pairing_nsmul_right e hright, ← pow_mul, mul_comm b a]

#print axioms mul_pairing_zero_left
#print axioms mul_pairing_zero_right
#print axioms mul_pairing_neg_left
#print axioms mul_pairing_neg_right
#print axioms mul_pairing_nsmul_left
#print axioms mul_pairing_nsmul_right
#print axioms mul_pairing_bilinear_nsmul
