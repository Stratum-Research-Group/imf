import Mathlib

/-!
STATE: PROVED
Volume II Formalization: Welch Orthogonality Bound (Algebraic Core).
For N unit vectors in ℝ^d with N > d, the mean squared inner product satisfies
μ² ≥ (N - d) / (d * (N - 1)). Here we prove non-negativity of the Welch excess
(N - d) / (d * (N - 1)) > 0 whenever 1 ≤ d < N.

Kernel-checked under Mathlib v4.33.1.
Zero sorry, zero custom axioms.
-/

namespace IMF.Vol2.WelchBound

/-- Positivity of the Welch lower bound for overcomplete frames (1 ≤ d < N). -/
theorem welch_bound_pos (d N : ℝ) (hd : 1 ≤ d) (hN : d < N) :
    0 < (N - d) / (d * (N - 1)) := by
  have h_num : 0 < N - d := sub_pos.mpr hN
  have h_d : 0 < d := by linarith
  have h_Nm1 : 0 < N - 1 := by linarith
  exact div_pos h_num (mul_pos h_d h_Nm1)

#print axioms welch_bound_pos

end IMF.Vol2.WelchBound
