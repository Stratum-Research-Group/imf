import Mathlib

/-!
# Positivity of the Scalar Ratio `(N - d) / (d * (N - 1))` for `1 ≤ d < N`
-/

namespace IMF.Vol2.WelchBound

theorem welch_ratio_pos (d N : ℝ) (hd : 1 ≤ d) (hN : d < N) :
    0 < (N - d) / (d * (N - 1)) := by
  have h_num : 0 < N - d := sub_pos.mpr hN
  have h_d : 0 < d := by linarith
  have h_Nm1 : 0 < N - 1 := by linarith
  exact div_pos h_num (mul_pos h_d h_Nm1)

#print axioms welch_ratio_pos

end IMF.Vol2.WelchBound
