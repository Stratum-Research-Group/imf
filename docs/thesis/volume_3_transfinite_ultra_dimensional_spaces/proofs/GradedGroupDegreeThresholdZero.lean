import Mathlib

/-!
# Bigraded Abelian Group Vanishing Above a Total-Degree Threshold

Given a bigraded family of `AddCommGroup`s `H : ℕ → ℕ → Type*` that vanishes whenever
`p + q > n`, derives vanishing of sums, negations, differences, `ℕ`/`ℤ` scalar
multiples, all degrees `q > n`, and degree `q = n + 1`.
-/

theorem threshold_zero_add {n p q : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (h : p + q > n) (x y : H p q) : x + y = 0 := by
  rw [hvan p q h x, hvan p q h y, add_zero]

theorem threshold_zero_neg {n p q : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (h : p + q > n) (x : H p q) : -x = 0 := by
  rw [hvan p q h x, neg_zero]

theorem threshold_zero_sub {n p q : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (h : p + q > n) (x y : H p q) : x - y = 0 := by
  rw [hvan p q h x, hvan p q h y, sub_zero]

theorem threshold_zero_nsmul {n p q : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (h : p + q > n) (k : ℕ) (x : H p q) : k • x = 0 := by
  rw [hvan p q h x, smul_zero]

theorem threshold_zero_zsmul {n p q : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (h : p + q > n) (z : ℤ) (x : H p q) : z • x = 0 := by
  rw [hvan p q h x, smul_zero]

theorem threshold_zero_of_snd_gt {n p q : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (hq : q > n) (x : H p q) : x = 0 :=
  hvan p q (lt_of_lt_of_le hq (Nat.le_add_left q p)) x

theorem threshold_zero_at_succ {n : ℕ} {H : ℕ → ℕ → Type*} [∀ i j, AddCommGroup (H i j)]
    (hvan : ∀ i j, i + j > n → ∀ x : H i j, x = 0)
    (p : ℕ) (x : H p (n + 1)) : x = 0 :=
  threshold_zero_of_snd_gt hvan (Nat.lt_succ_self n) x

#print axioms threshold_zero_add
#print axioms threshold_zero_neg
#print axioms threshold_zero_sub
#print axioms threshold_zero_nsmul
#print axioms threshold_zero_zsmul
#print axioms threshold_zero_of_snd_gt
#print axioms threshold_zero_at_succ
