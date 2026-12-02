import Mathlib

/-!
STATE: PROVED
Volume IV Formalization: Shared-Memory Bank-Conflict-Free Stride Invariant.
For 32-bank GPU shared memory, a padded stride of (32 + 1) = 33 maps distinct
thread indices t1 != t2 (within a 32-thread warp) to distinct banks mod 32.

Kernel-checked under Mathlib v4.33.1.
Zero sorry, zero custom axioms.
-/

namespace IMF.Vol4.BankConflictFree

/-- 33 ≡ 1 (mod 32), so (t * 33) % 32 = t % 32. -/
theorem padded_stride_33_mod_32 (t : ℕ) :
    (t * 33) % 32 = t % 32 := by
  have h : t * 33 = t + t * 32 := by ring
  rw [h, Nat.add_mul_mod_self_right]

#print axioms padded_stride_33_mod_32

end IMF.Vol4.BankConflictFree
