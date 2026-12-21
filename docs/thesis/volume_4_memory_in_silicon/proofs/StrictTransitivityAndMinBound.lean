import Mathlib

/-!
# Real Four-Term Strict Inequality Transitivity and `min` Upper Bound

Proves `a < b → b < c → c < d → a < d` and `x ≤ p → x ≤ a * b → x ≤ min p (a * b)` on `ℝ`.
-/

namespace IMF.Vol4.OrderBounds

theorem strict_lt_chain_four (a b c d : ℝ)
    (h1 : a < b) (h2 : b < c) (h3 : c < d) :
    a < d :=
  lt_trans h1 (lt_trans h2 h3)

theorem le_min_of_le_both (p a b x : ℝ)
    (h1 : x ≤ p) (h2 : x ≤ a * b) :
    x ≤ min p (a * b) :=
  le_min h1 h2

#print axioms strict_lt_chain_four
#print axioms le_min_of_le_both

end IMF.Vol4.OrderBounds
