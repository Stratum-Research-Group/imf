import Mathlib

/-!
# Symmetric Bi-Additive Abelian Group Pairing Identities

From a symmetric left-additive pairing `pair : D → D → R` between `AddCommGroup`s,
derives right-additivity, left and right zero annihilation, negation compatibility,
natural scalar homogeneity, and the quadratic sum expansion
`pair (x + y) (x + y) = pair x x + 2 • pair x y + pair y y`.
-/

variable {D : Type*} [AddCommGroup D]
variable {R : Type*} [AddCommGroup R]

theorem symm_pairing_add_right (pair : D → D → R)
    (hsymm : ∀ a b, pair a b = pair b a)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c)
    (x y z : D) : pair x (y + z) = pair x y + pair x z := by
  rw [hsymm x (y + z), hadd y z x, hsymm y x, hsymm z x]

theorem symm_pairing_zero_left (pair : D → D → R)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c) (y : D) :
    pair 0 y = 0 := by
  have h := hadd 0 0 y
  rw [add_zero] at h
  have h2 : pair 0 y + pair 0 y = pair 0 y + 0 := by rw [add_zero, ← h]
  exact add_left_cancel h2

theorem symm_pairing_zero_right (pair : D → D → R)
    (hsymm : ∀ a b, pair a b = pair b a)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c) (x : D) :
    pair x 0 = 0 := by
  rw [hsymm x 0]
  exact symm_pairing_zero_left pair hadd x

theorem symm_pairing_neg_left (pair : D → D → R)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c) (x y : D) :
    pair (-x) y = - pair x y := by
  have h := hadd (-x) x y
  rw [neg_add_cancel, symm_pairing_zero_left pair hadd y] at h
  exact eq_neg_of_add_eq_zero_left h.symm

theorem symm_pairing_neg_right (pair : D → D → R)
    (hsymm : ∀ a b, pair a b = pair b a)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c) (x y : D) :
    pair x (-y) = - pair x y := by
  rw [hsymm x (-y), symm_pairing_neg_left pair hadd y x, hsymm y x]

theorem symm_pairing_nsmul_left (pair : D → D → R)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c)
    (n : ℕ) (x y : D) :
    pair (n • x) y = n • pair x y := by
  induction' n with k ih
  · simp only [zero_nsmul]
    exact symm_pairing_zero_left pair hadd y
  · rw [succ_nsmul, hadd, ih, succ_nsmul]

theorem symm_pairing_quadratic_expansion (pair : D → D → R)
    (hsymm : ∀ a b, pair a b = pair b a)
    (hadd : ∀ a b c, pair (a + b) c = pair a c + pair b c)
    (x y : D) :
    pair (x + y) (x + y) = pair x x + 2 • pair x y + pair y y := by
  rw [hadd x y (x + y), symm_pairing_add_right pair hsymm hadd x x y,
      symm_pairing_add_right pair hsymm hadd y x y]
  rw [hsymm y x, two_nsmul]
  abel

#print axioms symm_pairing_add_right
#print axioms symm_pairing_zero_left
#print axioms symm_pairing_zero_right
#print axioms symm_pairing_neg_left
#print axioms symm_pairing_neg_right
#print axioms symm_pairing_nsmul_left
#print axioms symm_pairing_quadratic_expansion
