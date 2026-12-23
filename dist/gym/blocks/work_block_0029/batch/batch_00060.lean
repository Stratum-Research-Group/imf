import Mathlib.Algebra.ContinuedFractions.Translations
import Mathlib.Algebra.Homology.DerivedCategory.Basic
import Mathlib.Algebra.Lie.Cochain
import Mathlib.Algebra.Lie.Weights.Cartan
import Mathlib.Algebra.Module.ZMod
import Mathlib.AlgebraicTopology.DoldKan.PInfty
import Mathlib.CategoryTheory.FiberedCategory.Fiber
import Mathlib.CategoryTheory.Limits.IndYoneda
import Mathlib.CategoryTheory.Shift.Quotient
import Mathlib.CategoryTheory.Sites.EffectiveEpimorphic
import Mathlib.Combinatorics.KatonaCircle
import Mathlib.Data.Fin.Pigeonhole
import Mathlib.Data.Part
import Mathlib.FieldTheory.RatFunc.Luroth
import Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions
import Mathlib.LinearAlgebra.Matrix.AbsoluteValue
import Mathlib.Logic.Hydra
import Mathlib.MeasureTheory.Covering.OneDim
import Mathlib.MeasureTheory.Function.ConditionalExpectation.AEMeasurable
import Mathlib.MeasureTheory.Integral.CircleAverage
import Mathlib.MeasureTheory.Measure.Typeclasses.ZeroOne
import Mathlib.NumberTheory.EllipticDivisibilitySequence
import Mathlib.RingTheory.Localization.Pi
import Mathlib.RingTheory.MvPowerSeries.Equiv
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.EMetricSpace.PairReduction

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_062_g2_decide : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t := by decide
theorem gym_calib_062_g2_norm_num : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t := by norm_num
theorem gym_calib_062_g2_rfl : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t := by rfl
theorem gym_calib_062_aesop : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t :=
by aesop
#print axioms gym_calib_062_aesop
theorem gym_calib_062_simp_all : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t :=
by simp_all
#print axioms gym_calib_062_simp_all
theorem gym_calib_062_battery : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_062_battery

theorem gym_calib_063_g2_decide : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r := by decide
theorem gym_calib_063_g2_norm_num : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r := by norm_num
theorem gym_calib_063_g2_rfl : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r := by rfl
theorem gym_calib_063_aesop : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r :=
by aesop
#print axioms gym_calib_063_aesop
theorem gym_calib_063_simp_all : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r :=
by simp_all
#print axioms gym_calib_063_simp_all
theorem gym_calib_063_battery : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_063_battery

theorem gym_calib_065_g2_decide : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp := by decide
theorem gym_calib_065_g2_norm_num : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp := by norm_num
theorem gym_calib_065_g2_rfl : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp := by rfl
theorem gym_calib_065_aesop : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp :=
by aesop
#print axioms gym_calib_065_aesop
theorem gym_calib_065_simp_all : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp :=
by simp_all
#print axioms gym_calib_065_simp_all
theorem gym_calib_065_battery : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_065_battery

theorem gym_calib_066_g2_decide : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} := by decide
theorem gym_calib_066_g2_norm_num : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} := by norm_num
theorem gym_calib_066_g2_rfl : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} := by rfl
theorem gym_calib_066_aesop : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} :=
by aesop
#print axioms gym_calib_066_aesop
theorem gym_calib_066_simp_all : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} :=
by simp_all
#print axioms gym_calib_066_simp_all
theorem gym_calib_066_battery : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_066_battery

theorem gym_calib_067_g2_decide : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, Real.circleAverage f c R = (2 * Real.pi)⁻¹ • ∫ (θ : ℝ) in 0..2 * Real.pi, f (circleMap c R θ) := by decide
theorem gym_calib_067_g2_norm_num : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, Real.circleAverage f c R = (2 * Real.pi)⁻¹ • ∫ (θ : ℝ) in 0..2 * Real.pi, f (circleMap c R θ) := by norm_num
theorem gym_calib_067_g2_rfl : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, Real.circleAverage f c R = (2 * Real.pi)⁻¹ • ∫ (θ : ℝ) in 0..2 * Real.pi, f (circleMap c R θ) := by rfl
theorem gym_calib_067_aesop : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, Real.circleAverage f c R = (2 * Real.pi)⁻¹ • ∫ (θ : ℝ) in 0..2 * Real.pi, f (circleMap c R θ) :=
by aesop
#print axioms gym_calib_067_aesop
theorem gym_calib_067_simp_all : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, Real.circleAverage f c R = (2 * Real.pi)⁻¹ • ∫ (θ : ℝ) in 0..2 * Real.pi, f (circleMap c R θ) :=
by simp_all
#print axioms gym_calib_067_simp_all
theorem gym_calib_067_battery : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, Real.circleAverage f c R = (2 * Real.pi)⁻¹ • ∫ (θ : ℝ) in 0..2 * Real.pi, f (circleMap c R θ) :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_067_battery

theorem gym_calib_068_g2_decide : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, ¬CircleIntegrable f c R → Real.circleAverage f c R = 0 := by decide
theorem gym_calib_068_g2_norm_num : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, ¬CircleIntegrable f c R → Real.circleAverage f c R = 0 := by norm_num
theorem gym_calib_068_g2_rfl : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, ¬CircleIntegrable f c R → Real.circleAverage f c R = 0 := by rfl
theorem gym_calib_068_aesop : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, ¬CircleIntegrable f c R → Real.circleAverage f c R = 0 :=
by aesop
#print axioms gym_calib_068_aesop
theorem gym_calib_068_simp_all : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, ¬CircleIntegrable f c R → Real.circleAverage f c R = 0 :=
by simp_all
#print axioms gym_calib_068_simp_all
theorem gym_calib_068_battery : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {f : ℂ → E} {c : ℂ} {R : ℝ}, ¬CircleIntegrable f c R → Real.circleAverage f c R = 0 :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_068_battery

theorem gym_calib_069_g2_decide : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {E' : Type u_3} [inst_3 : NormedAddCommGroup E'] [inst_4 : NormedSpace 𝕜 E'] (f : E →L[𝕜] E') {s : Set E} {x : E}, HasMFDerivAt[s] (⇑f) x f := by decide
theorem gym_calib_069_g2_norm_num : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {E' : Type u_3} [inst_3 : NormedAddCommGroup E'] [inst_4 : NormedSpace 𝕜 E'] (f : E →L[𝕜] E') {s : Set E} {x : E}, HasMFDerivAt[s] (⇑f) x f := by norm_num
theorem gym_calib_069_g2_rfl : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {E' : Type u_3} [inst_3 : NormedAddCommGroup E'] [inst_4 : NormedSpace 𝕜 E'] (f : E →L[𝕜] E') {s : Set E} {x : E}, HasMFDerivAt[s] (⇑f) x f := by rfl
theorem gym_calib_069_aesop : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {E' : Type u_3} [inst_3 : NormedAddCommGroup E'] [inst_4 : NormedSpace 𝕜 E'] (f : E →L[𝕜] E') {s : Set E} {x : E}, HasMFDerivAt[s] (⇑f) x f :=
by aesop
#print axioms gym_calib_069_aesop
theorem gym_calib_069_simp_all : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {E' : Type u_3} [inst_3 : NormedAddCommGroup E'] [inst_4 : NormedSpace 𝕜 E'] (f : E →L[𝕜] E') {s : Set E} {x : E}, HasMFDerivAt[s] (⇑f) x f :=
by simp_all
#print axioms gym_calib_069_simp_all
theorem gym_calib_069_battery : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {E' : Type u_3} [inst_3 : NormedAddCommGroup E'] [inst_4 : NormedSpace 𝕜 E'] (f : E →L[𝕜] E') {s : Set E} {x : E}, HasMFDerivAt[s] (⇑f) x f :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_069_battery

theorem gym_calib_069_g2_decide : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n := by decide
theorem gym_calib_069_g2_norm_num : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n := by norm_num
theorem gym_calib_069_g2_rfl : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n := by rfl
theorem gym_calib_069_aesop : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n :=
by aesop
#print axioms gym_calib_069_aesop
theorem gym_calib_069_simp_all : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n :=
by simp_all
#print axioms gym_calib_069_simp_all
theorem gym_calib_069_battery : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_069_battery

theorem gym_calib_071_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a := by decide
theorem gym_calib_071_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a := by norm_num
theorem gym_calib_071_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a := by rfl
theorem gym_calib_071_aesop : ∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a :=
by aesop
#print axioms gym_calib_071_aesop
theorem gym_calib_071_simp_all : ∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a :=
by simp_all
#print axioms gym_calib_071_simp_all
theorem gym_calib_071_battery : ∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_071_battery

theorem gym_calib_072_g2_decide : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ := by decide
theorem gym_calib_072_g2_norm_num : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ := by norm_num
theorem gym_calib_072_g2_rfl : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ := by rfl
theorem gym_calib_072_aesop : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ :=
by aesop
#print axioms gym_calib_072_aesop
theorem gym_calib_072_simp_all : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ :=
by simp_all
#print axioms gym_calib_072_simp_all
theorem gym_calib_072_battery : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_072_battery

theorem gym_calib_073_g2_decide : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮}, Function.Injective CategoryTheory.Functor.Fiber.fiberInclusion.obj := by decide
theorem gym_calib_073_g2_norm_num : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮}, Function.Injective CategoryTheory.Functor.Fiber.fiberInclusion.obj := by norm_num
theorem gym_calib_073_g2_rfl : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮}, Function.Injective CategoryTheory.Functor.Fiber.fiberInclusion.obj := by rfl
theorem gym_calib_073_aesop : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮}, Function.Injective CategoryTheory.Functor.Fiber.fiberInclusion.obj :=
by aesop
#print axioms gym_calib_073_aesop
theorem gym_calib_073_simp_all : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮}, Function.Injective CategoryTheory.Functor.Fiber.fiberInclusion.obj :=
by simp_all
#print axioms gym_calib_073_simp_all
theorem gym_calib_073_battery : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮}, Function.Injective CategoryTheory.Functor.Fiber.fiberInclusion.obj :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_073_battery

theorem gym_calib_075_g2_decide : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K := by decide
theorem gym_calib_075_g2_norm_num : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K := by norm_num
theorem gym_calib_075_g2_rfl : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K := by rfl
theorem gym_calib_075_aesop : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K :=
by aesop
#print axioms gym_calib_075_aesop
theorem gym_calib_075_simp_all : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K :=
by simp_all
#print axioms gym_calib_075_simp_all
theorem gym_calib_075_battery : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_075_battery

theorem gym_calib_076_g2_decide : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x := by decide
theorem gym_calib_076_g2_norm_num : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x := by norm_num
theorem gym_calib_076_g2_rfl : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x := by rfl
theorem gym_calib_076_aesop : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x :=
by aesop
#print axioms gym_calib_076_aesop
theorem gym_calib_076_simp_all : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x :=
by simp_all
#print axioms gym_calib_076_simp_all
theorem gym_calib_076_battery : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_076_battery

theorem gym_calib_079_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : Y ⟶ X), CategoryTheory.Sieve.generate (CategoryTheory.Presieve.singleton f) = CategoryTheory.Sieve.generateSingleton f := by decide
theorem gym_calib_079_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : Y ⟶ X), CategoryTheory.Sieve.generate (CategoryTheory.Presieve.singleton f) = CategoryTheory.Sieve.generateSingleton f := by norm_num
theorem gym_calib_079_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : Y ⟶ X), CategoryTheory.Sieve.generate (CategoryTheory.Presieve.singleton f) = CategoryTheory.Sieve.generateSingleton f := by rfl
theorem gym_calib_079_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : Y ⟶ X), CategoryTheory.Sieve.generate (CategoryTheory.Presieve.singleton f) = CategoryTheory.Sieve.generateSingleton f :=
by aesop
#print axioms gym_calib_079_aesop
theorem gym_calib_079_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : Y ⟶ X), CategoryTheory.Sieve.generate (CategoryTheory.Presieve.singleton f) = CategoryTheory.Sieve.generateSingleton f :=
by simp_all
#print axioms gym_calib_079_simp_all
theorem gym_calib_079_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : Y ⟶ X), CategoryTheory.Sieve.generate (CategoryTheory.Presieve.singleton f) = CategoryTheory.Sieve.generateSingleton f :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_079_battery

theorem gym_calib_075_g2_decide : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace β] [TopologicalSpace.MetrizableSpace β] {m m0 : MeasurableSpace α} {μ : MeasureTheory.Measure α} {f g : α → β} (hm : m ≤ m0) (hfm : MeasureTheory.AEStronglyMeasurable f μ) (hgm : MeasureTheory.AEStronglyMeasurable g μ), MeasureTheory.AEStronglyMeasurable.mk f hfm =ᵐ[μ.trim hm] MeasureTheory.AEStronglyMeasurable.mk g hgm ↔ f =ᵐ[μ] g := by decide
theorem gym_calib_075_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace β] [TopologicalSpace.MetrizableSpace β] {m m0 : MeasurableSpace α} {μ : MeasureTheory.Measure α} {f g : α → β} (hm : m ≤ m0) (hfm : MeasureTheory.AEStronglyMeasurable f μ) (hgm : MeasureTheory.AEStronglyMeasurable g μ), MeasureTheory.AEStronglyMeasurable.mk f hfm =ᵐ[μ.trim hm] MeasureTheory.AEStronglyMeasurable.mk g hgm ↔ f =ᵐ[μ] g := by norm_num
theorem gym_calib_075_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace β] [TopologicalSpace.MetrizableSpace β] {m m0 : MeasurableSpace α} {μ : MeasureTheory.Measure α} {f g : α → β} (hm : m ≤ m0) (hfm : MeasureTheory.AEStronglyMeasurable f μ) (hgm : MeasureTheory.AEStronglyMeasurable g μ), MeasureTheory.AEStronglyMeasurable.mk f hfm =ᵐ[μ.trim hm] MeasureTheory.AEStronglyMeasurable.mk g hgm ↔ f =ᵐ[μ] g := by rfl
theorem gym_calib_075_aesop : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace β] [TopologicalSpace.MetrizableSpace β] {m m0 : MeasurableSpace α} {μ : MeasureTheory.Measure α} {f g : α → β} (hm : m ≤ m0) (hfm : MeasureTheory.AEStronglyMeasurable f μ) (hgm : MeasureTheory.AEStronglyMeasurable g μ), MeasureTheory.AEStronglyMeasurable.mk f hfm =ᵐ[μ.trim hm] MeasureTheory.AEStronglyMeasurable.mk g hgm ↔ f =ᵐ[μ] g :=
by aesop
#print axioms gym_calib_075_aesop
theorem gym_calib_075_simp_all : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace β] [TopologicalSpace.MetrizableSpace β] {m m0 : MeasurableSpace α} {μ : MeasureTheory.Measure α} {f g : α → β} (hm : m ≤ m0) (hfm : MeasureTheory.AEStronglyMeasurable f μ) (hgm : MeasureTheory.AEStronglyMeasurable g μ), MeasureTheory.AEStronglyMeasurable.mk f hfm =ᵐ[μ.trim hm] MeasureTheory.AEStronglyMeasurable.mk g hgm ↔ f =ᵐ[μ] g :=
by simp_all
#print axioms gym_calib_075_simp_all
theorem gym_calib_075_battery : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace β] [TopologicalSpace.MetrizableSpace β] {m m0 : MeasurableSpace α} {μ : MeasureTheory.Measure α} {f g : α → β} (hm : m ≤ m0) (hfm : MeasureTheory.AEStronglyMeasurable f μ) (hgm : MeasureTheory.AEStronglyMeasurable g μ), MeasureTheory.AEStronglyMeasurable.mk f hfm =ᵐ[μ.trim hm] MeasureTheory.AEStronglyMeasurable.mk g hgm ↔ f =ᵐ[μ] g :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_075_battery

theorem gym_calib_076_g2_decide : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ := by decide
theorem gym_calib_076_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ := by norm_num
theorem gym_calib_076_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ := by rfl
theorem gym_calib_076_aesop : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ :=
by aesop
#print axioms gym_calib_076_aesop
theorem gym_calib_076_simp_all : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ :=
by simp_all
#print axioms gym_calib_076_simp_all
theorem gym_calib_076_battery : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_076_battery

theorem gym_calib_077_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) := by decide
theorem gym_calib_077_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) := by norm_num
theorem gym_calib_077_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) := by rfl
theorem gym_calib_077_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) :=
by aesop
#print axioms gym_calib_077_aesop
theorem gym_calib_077_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) :=
by simp_all
#print axioms gym_calib_077_simp_all
theorem gym_calib_077_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_077_battery

theorem gym_calib_079_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Preadditive C] {X : CategoryTheory.SimplicialObject C} {q n : ℕ}, n ≤ q → (AlgebraicTopology.DoldKan.P (q + 1)).f n = (AlgebraicTopology.DoldKan.P q).f n := by decide
theorem gym_calib_079_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Preadditive C] {X : CategoryTheory.SimplicialObject C} {q n : ℕ}, n ≤ q → (AlgebraicTopology.DoldKan.P (q + 1)).f n = (AlgebraicTopology.DoldKan.P q).f n := by norm_num
theorem gym_calib_079_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Preadditive C] {X : CategoryTheory.SimplicialObject C} {q n : ℕ}, n ≤ q → (AlgebraicTopology.DoldKan.P (q + 1)).f n = (AlgebraicTopology.DoldKan.P q).f n := by rfl
theorem gym_calib_079_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Preadditive C] {X : CategoryTheory.SimplicialObject C} {q n : ℕ}, n ≤ q → (AlgebraicTopology.DoldKan.P (q + 1)).f n = (AlgebraicTopology.DoldKan.P q).f n :=
by aesop
#print axioms gym_calib_079_aesop
theorem gym_calib_079_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Preadditive C] {X : CategoryTheory.SimplicialObject C} {q n : ℕ}, n ≤ q → (AlgebraicTopology.DoldKan.P (q + 1)).f n = (AlgebraicTopology.DoldKan.P q).f n :=
by simp_all
#print axioms gym_calib_079_simp_all
theorem gym_calib_079_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Preadditive C] {X : CategoryTheory.SimplicialObject C} {q n : ℕ}, n ≤ q → (AlgebraicTopology.DoldKan.P (q + 1)).f n = (AlgebraicTopology.DoldKan.P q).f n :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_079_battery

theorem gym_calib_083_g2_decide : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {A : Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (i j : n), abv (A i j) ≤ x) → abv A.det ≤ (Fintype.card n).factorial • x ^ Fintype.card n := by decide
theorem gym_calib_083_g2_norm_num : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {A : Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (i j : n), abv (A i j) ≤ x) → abv A.det ≤ (Fintype.card n).factorial • x ^ Fintype.card n := by norm_num
theorem gym_calib_083_g2_rfl : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {A : Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (i j : n), abv (A i j) ≤ x) → abv A.det ≤ (Fintype.card n).factorial • x ^ Fintype.card n := by rfl
theorem gym_calib_083_aesop : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {A : Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (i j : n), abv (A i j) ≤ x) → abv A.det ≤ (Fintype.card n).factorial • x ^ Fintype.card n :=
by aesop
#print axioms gym_calib_083_aesop
theorem gym_calib_083_simp_all : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {A : Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (i j : n), abv (A i j) ≤ x) → abv A.det ≤ (Fintype.card n).factorial • x ^ Fintype.card n :=
by simp_all
#print axioms gym_calib_083_simp_all
theorem gym_calib_083_battery : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {A : Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (i j : n), abv (A i j) ≤ x) → abv A.det ≤ (Fintype.card n).factorial • x ^ Fintype.card n :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_083_battery

theorem gym_calib_084_g2_decide : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n := by decide
theorem gym_calib_084_g2_norm_num : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n := by norm_num
theorem gym_calib_084_g2_rfl : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n := by rfl
theorem gym_calib_084_aesop : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n :=
by aesop
#print axioms gym_calib_084_aesop
theorem gym_calib_084_simp_all : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n :=
by simp_all
#print axioms gym_calib_084_simp_all
theorem gym_calib_084_battery : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop
#print axioms gym_calib_084_battery
