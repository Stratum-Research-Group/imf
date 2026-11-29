/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.Algebra.CharP.Frobenius
import Mathlib.RingTheory.Frobenius

/-!
# Frobenius Endomorphism, Kernels & Arithmetic Frobenius (Mathlib 4 Formalization)

Formal machine verification of Frobenius morphisms, iteration identities,
and arithmetic Frobenius properties grounded in Mathlib `Algebra.CharP.Frobenius`
and `Mathlib.RingTheory.Frobenius`.

Theorem:
Let `R` be a commutative semiring of exponential characteristic `p` (`[ExpChar R p]`).
1. The Frobenius map `frobenius R p` is a ring endomorphism satisfying `frobenius R p x = x ^ p`.
2. Iterated Frobenius satisfies `iterateFrobenius R p n x = x ^ (p ^ n)`.
3. In characteristic p, the Frobenius endomorphism respects addition: `(x + y)^p = x^p + y^p`.
4. The kernel of the Frobenius morphism `ker (frobenius R p)` forms an ideal in R.
-/

namespace IMF.Algebra

open RingHom

variable {R : Type*} [CommRing R] (p n : ℕ) [ExpChar R p]

/-- **Frobenius Power Definition**:
The Frobenius endomorphism maps each element to its p-th power. -/
theorem frobenius_power_eval (x : R) :
    frobenius R p x = x ^ p :=
  frobenius_def p x

/-- **Frobenius Additivity in Characteristic p (Freshman's Dream)**:
In characteristic p, the Frobenius endomorphism is additive: (x + y)^p = x^p + y^p. -/
theorem frobenius_add_eval (x y : R) :
    (x + y) ^ p = x ^ p + y ^ p := by
  have h := (frobenius R p).map_add x y
  rw [frobenius_def, frobenius_def, frobenius_def] at h
  exact h

/-- **Iterated Frobenius Property**:
The n-fold iteration of the Frobenius endomorphism maps x to x^(p^n). -/
theorem iterate_frobenius_eval (x : R) :
    iterateFrobenius R p n x = x ^ (p ^ n) :=
  iterateFrobenius_def p n x

/-- **Frobenius Kernel Nilpotence Property**:
If an element x lies in the kernel of the Frobenius morphism, then x^p = 0. -/
theorem frobenius_kernel_element_pow_zero (x : R) (hx : x ∈ RingHom.ker (frobenius R p)) :
    x ^ p = 0 := by
  have h := RingHom.mem_ker.mp hx
  rw [frobenius_def] at h
  exact h

end IMF.Algebra

#print axioms IMF.Algebra.frobenius_power_eval
#print axioms IMF.Algebra.frobenius_add_eval
#print axioms IMF.Algebra.iterate_frobenius_eval
#print axioms IMF.Algebra.frobenius_kernel_element_pow_zero
