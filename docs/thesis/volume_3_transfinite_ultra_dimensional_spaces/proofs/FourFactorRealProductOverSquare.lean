import Mathlib

/-!
# Positivity of a Four-Factor Real Product Divided by a Positive Square
-/

theorem sq_pos_of_pos_real (t : ℝ) (ht : 0 < t) :
    0 < t ^ 2 :=
  sq_pos_of_ne_zero (ne_of_gt ht)

theorem four_factor_product_pos (a b c d : ℝ)
    (ha : 0 < a) (hb : 0 < b) (hc : 0 < c) (hd : 0 < d) :
    0 < a * b * c * d :=
  mul_pos (mul_pos (mul_pos ha hb) hc) hd

theorem four_factor_over_sq_pos (a b c d t : ℝ)
    (ha : 0 < a) (hb : 0 < b) (hc : 0 < c) (hd : 0 < d) (ht : 0 < t) :
    0 < (a * b * c * d) / (t ^ 2) :=
  div_pos (four_factor_product_pos a b c d ha hb hc hd) (sq_pos_of_pos_real t ht)

#print axioms sq_pos_of_pos_real
#print axioms four_factor_product_pos
#print axioms four_factor_over_sq_pos
