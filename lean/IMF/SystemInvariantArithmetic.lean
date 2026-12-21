import Mathlib

/-!
# Elementary Integer and Natural Arithmetic Bounds (Quorum Sum, Sign Square, Successor)
-/

namespace IMF.SystemInvariantArithmetic

/-- If `d = 1`, then `d * 1 = 1`. -/
theorem unit_int_mul_one (d : Int) (h : d = 1) :
    d * 1 = 1 := by
  rw [h, Int.mul_one]

#print axioms unit_int_mul_one

/-- Majority sum bound: if `q1 > total / 2` and `q2 > total / 2`, then `q1 + q2 > total`. -/
theorem majority_quorum_sum_gt_total (q1 q2 total : Nat)
    (h1 : q1 > total / 2) (h2 : q2 > total / 2) :
    q1 + q2 > total := by
  omega

#print axioms majority_quorum_sum_gt_total

/-- Any sign `nu ∈ {-1, 1}` squares to `1`. -/
theorem unit_sign_sq_eq_one (nu : Int) (h : nu = 1 ∨ nu = -1) :
    nu * nu = 1 := by
  rcases h with rfl | rfl <;> rfl

#print axioms unit_sign_sq_eq_one

/-- Integer addition is commutative. -/
theorem int_add_comm_id (s1 s2 : Int) :
    s1 + s2 = s2 + s1 := by
  rw [Int.add_comm]

#print axioms int_add_comm_id

/-- Any natural number `depth` satisfies `depth ≤ depth + 1`. -/
theorem nat_le_succ_bound (depth : Nat) :
    depth ≤ depth + 1 := by
  omega

#print axioms nat_le_succ_bound

end IMF.SystemInvariantArithmetic
