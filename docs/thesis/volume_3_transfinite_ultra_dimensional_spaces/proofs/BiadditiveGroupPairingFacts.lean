import Mathlib

/-!
# Asymmetric Bi-Additive Abelian Group Pairing Identities

For a bi-additive map `pair : V → W → R` across three `AddCommGroup`s, proves left
and right zero annihilation, negation compatibility, and `ℕ`-scalar homogeneity.
-/

variable {V W R : Type*} [AddCommGroup V] [AddCommGroup W] [AddCommGroup R]

theorem biadditive_pairing_zero_left (pair : V → W → R)
    (hleft : ∀ v₁ v₂ w, pair (v₁ + v₂) w = pair v₁ w + pair v₂ w) (w : W) :
    pair 0 w = 0 := by
  have h := hleft 0 0 w
  rw [add_zero] at h
  have h2 : pair 0 w + pair 0 w = pair 0 w + 0 := by rw [add_zero, ← h]
  exact add_left_cancel h2

theorem biadditive_pairing_zero_right (pair : V → W → R)
    (hright : ∀ v w₁ w₂, pair v (w₁ + w₂) = pair v w₁ + pair v w₂) (v : V) :
    pair v 0 = 0 := by
  have h := hright v 0 0
  rw [add_zero] at h
  have h2 : pair v 0 + pair v 0 = pair v 0 + 0 := by rw [add_zero, ← h]
  exact add_left_cancel h2

theorem biadditive_pairing_neg_left (pair : V → W → R)
    (hleft : ∀ v₁ v₂ w, pair (v₁ + v₂) w = pair v₁ w + pair v₂ w) (v : V) (w : W) :
    pair (-v) w = - pair v w := by
  have h := hleft (-v) v w
  rw [neg_add_cancel, biadditive_pairing_zero_left pair hleft w] at h
  exact eq_neg_of_add_eq_zero_left h.symm

theorem biadditive_pairing_neg_right (pair : V → W → R)
    (hright : ∀ v w₁ w₂, pair v (w₁ + w₂) = pair v w₁ + pair v w₂) (v : V) (w : W) :
    pair v (-w) = - pair v w := by
  have h := hright v (-w) w
  rw [neg_add_cancel, biadditive_pairing_zero_right pair hright v] at h
  exact eq_neg_of_add_eq_zero_left h.symm

theorem biadditive_pairing_nsmul_left (pair : V → W → R)
    (hleft : ∀ v₁ v₂ w, pair (v₁ + v₂) w = pair v₁ w + pair v₂ w)
    (n : ℕ) (v : V) (w : W) :
    pair (n • v) w = n • pair v w := by
  induction' n with k ih
  · simp only [zero_nsmul]
    exact biadditive_pairing_zero_left pair hleft w
  · rw [succ_nsmul, hleft, ih, succ_nsmul]

theorem biadditive_pairing_nsmul_right (pair : V → W → R)
    (hright : ∀ v w₁ w₂, pair v (w₁ + w₂) = pair v w₁ + pair v w₂)
    (n : ℕ) (v : V) (w : W) :
    pair v (n • w) = n • pair v w := by
  induction' n with k ih
  · simp only [zero_nsmul]
    exact biadditive_pairing_zero_right pair hright v
  · rw [succ_nsmul, hright, ih, succ_nsmul]

#print axioms biadditive_pairing_zero_left
#print axioms biadditive_pairing_zero_right
#print axioms biadditive_pairing_neg_left
#print axioms biadditive_pairing_neg_right
#print axioms biadditive_pairing_nsmul_left
#print axioms biadditive_pairing_nsmul_right
