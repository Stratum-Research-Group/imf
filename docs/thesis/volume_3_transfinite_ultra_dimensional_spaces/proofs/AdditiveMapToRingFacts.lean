import Mathlib

/-!
# Additive Group Homomorphism Into a Ring and Right Distributivity

For a map `f : K → A` from an `AddCommGroup K` into a `Ring A` satisfying
`f (x + y) = f x + f y`, proves `f 0 = 0`, `f (-x) = -f x`, `f (n • x) = n • f x`,
and right distributivity `(a + b) * c = a * c + b * c`.
-/

variable {K A : Type*} [AddCommGroup K] [Ring A]

theorem additive_map_zero (f : K → A)
    (hadd : ∀ x y, f (x + y) = f x + f y) :
    f 0 = 0 := by
  have h := hadd 0 0
  rw [add_zero] at h
  have h2 : f 0 + f 0 = f 0 + 0 := by rw [add_zero, ← h]
  exact add_left_cancel h2

theorem additive_map_neg (f : K → A)
    (hadd : ∀ x y, f (x + y) = f x + f y) (x : K) :
    f (-x) = - f x := by
  have h := hadd (-x) x
  rw [neg_add_cancel, additive_map_zero f hadd] at h
  exact eq_neg_of_add_eq_zero_left h.symm

theorem additive_map_nsmul (f : K → A)
    (hadd : ∀ x y, f (x + y) = f x + f y) (n : ℕ) (x : K) :
    f (n • x) = n • f x := by
  induction' n with k ih
  · simp only [zero_nsmul]
    exact additive_map_zero f hadd
  · rw [succ_nsmul, hadd, ih, succ_nsmul]

theorem ring_right_distrib_mul (a b c : A) :
    (a + b) * c = a * c + b * c :=
  add_mul a b c

#print axioms additive_map_zero
#print axioms additive_map_neg
#print axioms additive_map_nsmul
#print axioms ring_right_distrib_mul
