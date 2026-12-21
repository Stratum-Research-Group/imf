import Mathlib

/-!
# Binary Set Partition Complement Rules and Positive Error-Margin Sum

For disjoint sets `A, B : Set α` covering `Set.univ`, proves `A ∩ B = ∅`, mutual
exclusion, `x ∉ A → x ∈ B`, and `x ∉ B → x ∈ A`, alongside `0 < a → 0 < b → 0 < a * b`
and `|err| < main_term → 0 < main_term + err` on `ℝ`.
-/

theorem partition_inter_empty {α : Type*} (A B : Set α) (hdisj : Disjoint A B) :
    A ∩ B = ∅ :=
  hdisj.eq_bot

theorem partition_not_both {α : Type*} (A B : Set α) (hdisj : Disjoint A B)
    (x : α) (hA : x ∈ A) (hB : x ∈ B) : False :=
  Set.disjoint_iff.mp hdisj ⟨hA, hB⟩

theorem partition_mem_right_of_not_left {α : Type*} (A B : Set α)
    (hcov : A ∪ B = Set.univ) (x : α) (h : x ∉ A) : x ∈ B := by
  have hu : x ∈ A ∪ B := by rw [hcov]; exact Set.mem_univ x
  cases hu with
  | inl hA => exact (h hA).elim
  | inr hB => exact hB

theorem partition_mem_left_of_not_right {α : Type*} (A B : Set α)
    (hcov : A ∪ B = Set.univ) (x : α) (h : x ∉ B) : x ∈ A := by
  have hu : x ∈ A ∪ B := by rw [hcov]; exact Set.mem_univ x
  cases hu with
  | inl hA => exact hA
  | inr hB => exact (h hB).elim

theorem pos_product_of_pos (a b : ℝ) (ha : 0 < a) (hb : 0 < b) :
    0 < a * b :=
  mul_pos ha hb

theorem pos_add_of_abs_err_lt (main_term err : ℝ) (herr : |err| < main_term) :
    0 < main_term + err := by
  have h_low : -main_term < err := (abs_lt.mp herr).1
  linarith

#print axioms partition_inter_empty
#print axioms partition_not_both
#print axioms partition_mem_right_of_not_left
#print axioms partition_mem_left_of_not_right
#print axioms pos_product_of_pos
#print axioms pos_add_of_abs_err_lt
