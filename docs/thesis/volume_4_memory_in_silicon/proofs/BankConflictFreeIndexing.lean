import Mathlib

/-!
# Shared-Memory Bank-Conflict-Free Padded Stride Indexing (`stride = 33`, `32` banks)

For 32-bank GPU shared memory and thread indices `t < 32` within a 32-lane warp,
a padded stride of `32 + 1 = 33` maps lane `t` to bank `(t * 33) % 32 = t`, so
distinct warp lanes map injectively to distinct shared-memory banks.
-/

namespace IMF.Vol4.BankConflictFree

/-- `33 ≡ 1 (mod 32)`, so `(t * 33) % 32 = t % 32` for every natural index `t`. -/
theorem padded_stride_33_mod_32 (t : ℕ) :
    (t * 33) % 32 = t % 32 := by
  have h : t * 33 = t + t * 32 := by ring
  rw [h, Nat.add_mul_mod_self_right]

/-- Within a 32-thread warp (`t < 32`), padded stride 33 maps lane `t` to bank `t`. -/
theorem padded_stride_33_warp_bank (t : ℕ) (ht : t < 32) :
    (t * 33) % 32 = t := by
  rw [padded_stride_33_mod_32, Nat.mod_eq_of_lt ht]

/-- Bank assignment under stride 33 is injective across warp lanes `0 ≤ t < 32`. -/
theorem padded_stride_33_bank_injective {t1 t2 : ℕ} (ht1 : t1 < 32) (ht2 : t2 < 32)
    (h_bank : (t1 * 33) % 32 = (t2 * 33) % 32) :
    t1 = t2 := by
  rwa [padded_stride_33_warp_bank t1 ht1, padded_stride_33_warp_bank t2 ht2] at h_bank

/-- Distinct threads `t1 ≠ t2` in a 32-thread warp never collide in the same bank mod 32. -/
theorem padded_stride_33_bank_conflict_free {t1 t2 : ℕ} (ht1 : t1 < 32) (ht2 : t2 < 32)
    (hne : t1 ≠ t2) :
    (t1 * 33) % 32 ≠ (t2 * 33) % 32 :=
  fun h_eq => hne (padded_stride_33_bank_injective ht1 ht2 h_eq)

#print axioms padded_stride_33_mod_32
#print axioms padded_stride_33_warp_bank
#print axioms padded_stride_33_bank_injective
#print axioms padded_stride_33_bank_conflict_free

end IMF.Vol4.BankConflictFree
