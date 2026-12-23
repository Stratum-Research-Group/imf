import Mathlib.Algebra.Category.AlgCat.Basic
import Mathlib.Algebra.Category.Grp.ForgetCorepresentable
import Mathlib.Algebra.CharP.Reduced
import Mathlib.Algebra.Field.GeomSum
import Mathlib.Algebra.Homology.Embedding.HomEquiv
import Mathlib.AlgebraicTopology.ModelCategory.FundamentalLemma
import Mathlib.AlgebraicTopology.ModelCategory.IsCofibrant
import Mathlib.Analysis.CStarAlgebra.Unitary.Span
import Mathlib.Analysis.Calculus.FormalMultilinearSeries
import Mathlib.Analysis.SpecialFunctions.CompareExp
import Mathlib.CategoryTheory.Adjunction.Lifting.Left
import Mathlib.CategoryTheory.Limits.FullSubcategory
import Mathlib.CategoryTheory.Sites.SheafCohomology.MayerVietoris
import Mathlib.Data.Finsupp.Multiset
import Mathlib.Data.Int.Star
import Mathlib.Data.Multiset.Basic
import Mathlib.Data.Nat.Choose.Basic
import Mathlib.Data.Nat.Factors
import Mathlib.FieldTheory.IsRealClosed.Basic
import Mathlib.Geometry.Convex.Set
import Mathlib.Geometry.Euclidean.Volume.Measure
import Mathlib.LinearAlgebra.Matrix.Gershgorin
import Mathlib.LinearAlgebra.SymplecticGroup
import Mathlib.MeasureTheory.Function.LpSeminorm.Basic
import Mathlib.NumberTheory.ArithmeticFunction.Defs
import Mathlib.NumberTheory.ModularForms.EisensteinSeries.E2.Transform
import Mathlib.NumberTheory.NumberField.Discriminant.Different
import Mathlib.RingTheory.QuasiFinite.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Algebra.NonUnitalStarAlgebra
import Mathlib.Topology.Basic
import Mathlib.Topology.ContinuousMap.Interval
import Mathlib.Topology.Homotopy.HomotopyGroup
import Mathlib.Topology.Ultrafilter

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5 u_6

theorem gym_calib_182_g2_decide : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (n : ℕ), (Complex.im =O[l] fun z => z.re ^ n) → Complex.IsExpCmpFilter l := by decide
theorem gym_calib_182_g2_norm_num : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (n : ℕ), (Complex.im =O[l] fun z => z.re ^ n) → Complex.IsExpCmpFilter l := by norm_num
theorem gym_calib_182_g2_rfl : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (n : ℕ), (Complex.im =O[l] fun z => z.re ^ n) → Complex.IsExpCmpFilter l := by rfl
theorem gym_calib_182_aesop : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (n : ℕ), (Complex.im =O[l] fun z => z.re ^ n) → Complex.IsExpCmpFilter l :=
by aesop
#print axioms gym_calib_182_aesop
theorem gym_calib_182_simp_all : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (n : ℕ), (Complex.im =O[l] fun z => z.re ^ n) → Complex.IsExpCmpFilter l :=
by simp_all
#print axioms gym_calib_182_simp_all
theorem gym_calib_182_battery : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (n : ℕ), (Complex.im =O[l] fun z => z.re ^ n) → Complex.IsExpCmpFilter l :=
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
#print axioms gym_calib_182_battery

theorem gym_calib_183_g2_decide : ∀ {K : Type u_1} [inst : DivisionRing K] {x y : K}, Commute x y → x ≠ y → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i * y ^ (n - 1 - i) = (x ^ n - y ^ n) / (x - y) := by decide
theorem gym_calib_183_g2_norm_num : ∀ {K : Type u_1} [inst : DivisionRing K] {x y : K}, Commute x y → x ≠ y → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i * y ^ (n - 1 - i) = (x ^ n - y ^ n) / (x - y) := by norm_num
theorem gym_calib_183_g2_rfl : ∀ {K : Type u_1} [inst : DivisionRing K] {x y : K}, Commute x y → x ≠ y → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i * y ^ (n - 1 - i) = (x ^ n - y ^ n) / (x - y) := by rfl
theorem gym_calib_183_aesop : ∀ {K : Type u_1} [inst : DivisionRing K] {x y : K}, Commute x y → x ≠ y → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i * y ^ (n - 1 - i) = (x ^ n - y ^ n) / (x - y) :=
by aesop
#print axioms gym_calib_183_aesop
theorem gym_calib_183_simp_all : ∀ {K : Type u_1} [inst : DivisionRing K] {x y : K}, Commute x y → x ≠ y → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i * y ^ (n - 1 - i) = (x ^ n - y ^ n) / (x - y) :=
by simp_all
#print axioms gym_calib_183_simp_all
theorem gym_calib_183_battery : ∀ {K : Type u_1} [inst : DivisionRing K] {x y : K}, Commute x y → x ≠ y → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i * y ^ (n - 1 - i) = (x ^ n - y ^ n) / (x - y) :=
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
#print axioms gym_calib_183_battery

theorem gym_calib_184_g2_decide : ∀ {K : Type u_1} [inst : DivisionRing K] {x : K}, x ≠ 1 → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i = (x ^ n - 1) / (x - 1) := by decide
theorem gym_calib_184_g2_norm_num : ∀ {K : Type u_1} [inst : DivisionRing K] {x : K}, x ≠ 1 → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i = (x ^ n - 1) / (x - 1) := by norm_num
theorem gym_calib_184_g2_rfl : ∀ {K : Type u_1} [inst : DivisionRing K] {x : K}, x ≠ 1 → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i = (x ^ n - 1) / (x - 1) := by rfl
theorem gym_calib_184_aesop : ∀ {K : Type u_1} [inst : DivisionRing K] {x : K}, x ≠ 1 → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i = (x ^ n - 1) / (x - 1) :=
by aesop
#print axioms gym_calib_184_aesop
theorem gym_calib_184_simp_all : ∀ {K : Type u_1} [inst : DivisionRing K] {x : K}, x ≠ 1 → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i = (x ^ n - 1) / (x - 1) :=
by simp_all
#print axioms gym_calib_184_simp_all
theorem gym_calib_184_battery : ∀ {K : Type u_1} [inst : DivisionRing K] {x : K}, x ≠ 1 → ∀ (n : ℕ), ∑ i ∈ Finset.range n, x ^ i = (x ^ n - 1) / (x - 1) :=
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
#print axioms gym_calib_184_battery

theorem gym_calib_184_g2_decide : ∀ {A : Type u_4} {B : Type u_5} {C : Type u_6} [inst : CategoryTheory.Category.{u_1, u_4} A] [inst_1 : CategoryTheory.Category.{u_2, u_5} B] [inst_2 : CategoryTheory.Category.{u_3, u_6} C] (U : CategoryTheory.Functor B C) [CategoryTheory.MonadicRightAdjoint U] {R : CategoryTheory.Functor A B} [CategoryTheory.Limits.HasReflexiveCoequalizers A] [(R.comp U).IsRightAdjoint], R.IsRightAdjoint := by decide
theorem gym_calib_184_g2_norm_num : ∀ {A : Type u_4} {B : Type u_5} {C : Type u_6} [inst : CategoryTheory.Category.{u_1, u_4} A] [inst_1 : CategoryTheory.Category.{u_2, u_5} B] [inst_2 : CategoryTheory.Category.{u_3, u_6} C] (U : CategoryTheory.Functor B C) [CategoryTheory.MonadicRightAdjoint U] {R : CategoryTheory.Functor A B} [CategoryTheory.Limits.HasReflexiveCoequalizers A] [(R.comp U).IsRightAdjoint], R.IsRightAdjoint := by norm_num
theorem gym_calib_184_g2_rfl : ∀ {A : Type u_4} {B : Type u_5} {C : Type u_6} [inst : CategoryTheory.Category.{u_1, u_4} A] [inst_1 : CategoryTheory.Category.{u_2, u_5} B] [inst_2 : CategoryTheory.Category.{u_3, u_6} C] (U : CategoryTheory.Functor B C) [CategoryTheory.MonadicRightAdjoint U] {R : CategoryTheory.Functor A B} [CategoryTheory.Limits.HasReflexiveCoequalizers A] [(R.comp U).IsRightAdjoint], R.IsRightAdjoint := by rfl
theorem gym_calib_184_aesop : ∀ {A : Type u_4} {B : Type u_5} {C : Type u_6} [inst : CategoryTheory.Category.{u_1, u_4} A] [inst_1 : CategoryTheory.Category.{u_2, u_5} B] [inst_2 : CategoryTheory.Category.{u_3, u_6} C] (U : CategoryTheory.Functor B C) [CategoryTheory.MonadicRightAdjoint U] {R : CategoryTheory.Functor A B} [CategoryTheory.Limits.HasReflexiveCoequalizers A] [(R.comp U).IsRightAdjoint], R.IsRightAdjoint :=
by aesop
#print axioms gym_calib_184_aesop
theorem gym_calib_184_simp_all : ∀ {A : Type u_4} {B : Type u_5} {C : Type u_6} [inst : CategoryTheory.Category.{u_1, u_4} A] [inst_1 : CategoryTheory.Category.{u_2, u_5} B] [inst_2 : CategoryTheory.Category.{u_3, u_6} C] (U : CategoryTheory.Functor B C) [CategoryTheory.MonadicRightAdjoint U] {R : CategoryTheory.Functor A B} [CategoryTheory.Limits.HasReflexiveCoequalizers A] [(R.comp U).IsRightAdjoint], R.IsRightAdjoint :=
by simp_all
#print axioms gym_calib_184_simp_all
theorem gym_calib_184_battery : ∀ {A : Type u_4} {B : Type u_5} {C : Type u_6} [inst : CategoryTheory.Category.{u_1, u_4} A] [inst_1 : CategoryTheory.Category.{u_2, u_5} B] [inst_2 : CategoryTheory.Category.{u_3, u_6} C] (U : CategoryTheory.Functor B C) [CategoryTheory.MonadicRightAdjoint U] {R : CategoryTheory.Functor A B} [CategoryTheory.Limits.HasReflexiveCoequalizers A] [(R.comp U).IsRightAdjoint], R.IsRightAdjoint :=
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
#print axioms gym_calib_184_battery

theorem gym_calib_185_g2_decide : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : A), IsSelfAdjoint a → ‖a‖ ≤ 1 → a + Complex.I • CFC.sqrt (1 - a ^ 2) ∈ unitary A := by decide
theorem gym_calib_185_g2_norm_num : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : A), IsSelfAdjoint a → ‖a‖ ≤ 1 → a + Complex.I • CFC.sqrt (1 - a ^ 2) ∈ unitary A := by norm_num
theorem gym_calib_185_g2_rfl : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : A), IsSelfAdjoint a → ‖a‖ ≤ 1 → a + Complex.I • CFC.sqrt (1 - a ^ 2) ∈ unitary A := by rfl
theorem gym_calib_185_aesop : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : A), IsSelfAdjoint a → ‖a‖ ≤ 1 → a + Complex.I • CFC.sqrt (1 - a ^ 2) ∈ unitary A :=
by aesop
#print axioms gym_calib_185_aesop
theorem gym_calib_185_simp_all : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : A), IsSelfAdjoint a → ‖a‖ ≤ 1 → a + Complex.I • CFC.sqrt (1 - a ^ 2) ∈ unitary A :=
by simp_all
#print axioms gym_calib_185_simp_all
theorem gym_calib_185_battery : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : A), IsSelfAdjoint a → ‖a‖ ≤ 1 → a + Complex.I • CFC.sqrt (1 - a ^ 2) ∈ unitary A :=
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
#print axioms gym_calib_185_battery

theorem gym_calib_186_g2_decide : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : ↥(selfAdjoint A)) (ha_norm : ‖a‖ ≤ 1), Star.star ↑(selfAdjoint.unitarySelfAddISMul a ha_norm) = ↑a - Complex.I • CFC.sqrt (1 - ↑a ^ 2) := by decide
theorem gym_calib_186_g2_norm_num : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : ↥(selfAdjoint A)) (ha_norm : ‖a‖ ≤ 1), Star.star ↑(selfAdjoint.unitarySelfAddISMul a ha_norm) = ↑a - Complex.I • CFC.sqrt (1 - ↑a ^ 2) := by norm_num
theorem gym_calib_186_g2_rfl : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : ↥(selfAdjoint A)) (ha_norm : ‖a‖ ≤ 1), Star.star ↑(selfAdjoint.unitarySelfAddISMul a ha_norm) = ↑a - Complex.I • CFC.sqrt (1 - ↑a ^ 2) := by rfl
theorem gym_calib_186_aesop : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : ↥(selfAdjoint A)) (ha_norm : ‖a‖ ≤ 1), Star.star ↑(selfAdjoint.unitarySelfAddISMul a ha_norm) = ↑a - Complex.I • CFC.sqrt (1 - ↑a ^ 2) :=
by aesop
#print axioms gym_calib_186_aesop
theorem gym_calib_186_simp_all : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : ↥(selfAdjoint A)) (ha_norm : ‖a‖ ≤ 1), Star.star ↑(selfAdjoint.unitarySelfAddISMul a ha_norm) = ↑a - Complex.I • CFC.sqrt (1 - ↑a ^ 2) :=
by simp_all
#print axioms gym_calib_186_simp_all
theorem gym_calib_186_battery : ∀ {A : Type u_1} [inst : CStarAlgebra A] [inst_1 : PartialOrder A] [inst_2 : StarOrderedRing A] (a : ↥(selfAdjoint A)) (ha_norm : ‖a‖ ≤ 1), Star.star ↑(selfAdjoint.unitarySelfAddISMul a ha_norm) = ↑a - Complex.I • CFC.sqrt (1 - ↑a ^ 2) :=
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
#print axioms gym_calib_186_battery

theorem gym_calib_190_g2_decide : ∀ {R : Type u_1} [inst : Zero R] (f : ℕ → R) (hf : f 0 = 0), ⇑{ toFun := f, map_zero' := hf } = f := by decide
theorem gym_calib_190_g2_norm_num : ∀ {R : Type u_1} [inst : Zero R] (f : ℕ → R) (hf : f 0 = 0), ⇑{ toFun := f, map_zero' := hf } = f := by norm_num
theorem gym_calib_190_g2_rfl : ∀ {R : Type u_1} [inst : Zero R] (f : ℕ → R) (hf : f 0 = 0), ⇑{ toFun := f, map_zero' := hf } = f := by rfl
theorem gym_calib_190_aesop : ∀ {R : Type u_1} [inst : Zero R] (f : ℕ → R) (hf : f 0 = 0), ⇑{ toFun := f, map_zero' := hf } = f :=
by aesop
#print axioms gym_calib_190_aesop
theorem gym_calib_190_simp_all : ∀ {R : Type u_1} [inst : Zero R] (f : ℕ → R) (hf : f 0 = 0), ⇑{ toFun := f, map_zero' := hf } = f :=
by simp_all
#print axioms gym_calib_190_simp_all
theorem gym_calib_190_battery : ∀ {R : Type u_1} [inst : Zero R] (f : ℕ → R) (hf : f 0 = 0), ⇑{ toFun := f, map_zero' := hf } = f :=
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
#print axioms gym_calib_190_battery

theorem gym_calib_192_g2_decide : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : TopologicalSpace A] [inst_2 : Star A] [inst_3 : NonUnitalSemiring A] [inst_4 : Module R A] [inst_5 : ContinuousStar A] [inst_6 : ContinuousConstSMul R A] [inst_7 : IsSemitopologicalSemiring A] (s : NonUnitalStarSubalgebra R A), IsClosed ↑s.topologicalClosure := by decide
theorem gym_calib_192_g2_norm_num : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : TopologicalSpace A] [inst_2 : Star A] [inst_3 : NonUnitalSemiring A] [inst_4 : Module R A] [inst_5 : ContinuousStar A] [inst_6 : ContinuousConstSMul R A] [inst_7 : IsSemitopologicalSemiring A] (s : NonUnitalStarSubalgebra R A), IsClosed ↑s.topologicalClosure := by norm_num
theorem gym_calib_192_g2_rfl : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : TopologicalSpace A] [inst_2 : Star A] [inst_3 : NonUnitalSemiring A] [inst_4 : Module R A] [inst_5 : ContinuousStar A] [inst_6 : ContinuousConstSMul R A] [inst_7 : IsSemitopologicalSemiring A] (s : NonUnitalStarSubalgebra R A), IsClosed ↑s.topologicalClosure := by rfl
theorem gym_calib_192_aesop : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : TopologicalSpace A] [inst_2 : Star A] [inst_3 : NonUnitalSemiring A] [inst_4 : Module R A] [inst_5 : ContinuousStar A] [inst_6 : ContinuousConstSMul R A] [inst_7 : IsSemitopologicalSemiring A] (s : NonUnitalStarSubalgebra R A), IsClosed ↑s.topologicalClosure :=
by aesop
#print axioms gym_calib_192_aesop
theorem gym_calib_192_simp_all : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : TopologicalSpace A] [inst_2 : Star A] [inst_3 : NonUnitalSemiring A] [inst_4 : Module R A] [inst_5 : ContinuousStar A] [inst_6 : ContinuousConstSMul R A] [inst_7 : IsSemitopologicalSemiring A] (s : NonUnitalStarSubalgebra R A), IsClosed ↑s.topologicalClosure :=
by simp_all
#print axioms gym_calib_192_simp_all
theorem gym_calib_192_battery : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : TopologicalSpace A] [inst_2 : Star A] [inst_3 : NonUnitalSemiring A] [inst_4 : Module R A] [inst_5 : ContinuousStar A] [inst_6 : ContinuousConstSMul R A] [inst_7 : IsSemitopologicalSemiring A] (s : NonUnitalStarSubalgebra R A), IsClosed ↑s.topologicalClosure :=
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
#print axioms gym_calib_192_battery

theorem gym_calib_194_g2_decide : ∀ {R : Type u_1} {X : Type u_2} [inst : Semiring R] [inst_1 : PartialOrder R] [inst_2 : IsStrictOrderedRing R] [inst_3 : Convexity.ConvexSpace R X] {w : Convexity.StdSimplex R X} {s : Set X}, Convexity.IsConvexSet R s → ↑w.weights.support ⊆ s → Convexity.ConvexSpace.sConvexComb w ∈ s := by decide
theorem gym_calib_194_g2_norm_num : ∀ {R : Type u_1} {X : Type u_2} [inst : Semiring R] [inst_1 : PartialOrder R] [inst_2 : IsStrictOrderedRing R] [inst_3 : Convexity.ConvexSpace R X] {w : Convexity.StdSimplex R X} {s : Set X}, Convexity.IsConvexSet R s → ↑w.weights.support ⊆ s → Convexity.ConvexSpace.sConvexComb w ∈ s := by norm_num
theorem gym_calib_194_g2_rfl : ∀ {R : Type u_1} {X : Type u_2} [inst : Semiring R] [inst_1 : PartialOrder R] [inst_2 : IsStrictOrderedRing R] [inst_3 : Convexity.ConvexSpace R X] {w : Convexity.StdSimplex R X} {s : Set X}, Convexity.IsConvexSet R s → ↑w.weights.support ⊆ s → Convexity.ConvexSpace.sConvexComb w ∈ s := by rfl
theorem gym_calib_194_aesop : ∀ {R : Type u_1} {X : Type u_2} [inst : Semiring R] [inst_1 : PartialOrder R] [inst_2 : IsStrictOrderedRing R] [inst_3 : Convexity.ConvexSpace R X] {w : Convexity.StdSimplex R X} {s : Set X}, Convexity.IsConvexSet R s → ↑w.weights.support ⊆ s → Convexity.ConvexSpace.sConvexComb w ∈ s :=
by aesop
#print axioms gym_calib_194_aesop
theorem gym_calib_194_simp_all : ∀ {R : Type u_1} {X : Type u_2} [inst : Semiring R] [inst_1 : PartialOrder R] [inst_2 : IsStrictOrderedRing R] [inst_3 : Convexity.ConvexSpace R X] {w : Convexity.StdSimplex R X} {s : Set X}, Convexity.IsConvexSet R s → ↑w.weights.support ⊆ s → Convexity.ConvexSpace.sConvexComb w ∈ s :=
by simp_all
#print axioms gym_calib_194_simp_all
theorem gym_calib_194_battery : ∀ {R : Type u_1} {X : Type u_2} [inst : Semiring R] [inst_1 : PartialOrder R] [inst_2 : IsStrictOrderedRing R] [inst_3 : Convexity.ConvexSpace R X] {w : Convexity.StdSimplex R X} {s : Set X}, Convexity.IsConvexSet R s → ↑w.weights.support ⊆ s → Convexity.ConvexSpace.sConvexComb w ∈ s :=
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
#print axioms gym_calib_194_battery

theorem gym_calib_191_g2_decide : ∀ {ι : Type u_1} {ι' : Type u_2} {c : ComplexShape ι} {c' : ComplexShape ι'} {e : c.Embedding c'} {C : Type u_4} [inst : CategoryTheory.Category.{u_3, u_4} C] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms C] [inst_2 : CategoryTheory.Limits.HasZeroObject C] {K : HomologicalComplex C c'} {L : HomologicalComplex C c} [inst_3 : e.IsRelIff] (φ : K.restriction e ⟶ L), e.HasLift φ → ∀ (i' j' : ι'), CategoryTheory.CategoryStruct.comp (ComplexShape.Embedding.liftExtend.f φ i') ((L.extend e).d i' j') = CategoryTheory.CategoryStruct.comp (K.d i' j') (ComplexShape.Embedding.liftExtend.f φ j') := by decide
theorem gym_calib_191_g2_norm_num : ∀ {ι : Type u_1} {ι' : Type u_2} {c : ComplexShape ι} {c' : ComplexShape ι'} {e : c.Embedding c'} {C : Type u_4} [inst : CategoryTheory.Category.{u_3, u_4} C] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms C] [inst_2 : CategoryTheory.Limits.HasZeroObject C] {K : HomologicalComplex C c'} {L : HomologicalComplex C c} [inst_3 : e.IsRelIff] (φ : K.restriction e ⟶ L), e.HasLift φ → ∀ (i' j' : ι'), CategoryTheory.CategoryStruct.comp (ComplexShape.Embedding.liftExtend.f φ i') ((L.extend e).d i' j') = CategoryTheory.CategoryStruct.comp (K.d i' j') (ComplexShape.Embedding.liftExtend.f φ j') := by norm_num
theorem gym_calib_191_g2_rfl : ∀ {ι : Type u_1} {ι' : Type u_2} {c : ComplexShape ι} {c' : ComplexShape ι'} {e : c.Embedding c'} {C : Type u_4} [inst : CategoryTheory.Category.{u_3, u_4} C] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms C] [inst_2 : CategoryTheory.Limits.HasZeroObject C] {K : HomologicalComplex C c'} {L : HomologicalComplex C c} [inst_3 : e.IsRelIff] (φ : K.restriction e ⟶ L), e.HasLift φ → ∀ (i' j' : ι'), CategoryTheory.CategoryStruct.comp (ComplexShape.Embedding.liftExtend.f φ i') ((L.extend e).d i' j') = CategoryTheory.CategoryStruct.comp (K.d i' j') (ComplexShape.Embedding.liftExtend.f φ j') := by rfl
theorem gym_calib_191_aesop : ∀ {ι : Type u_1} {ι' : Type u_2} {c : ComplexShape ι} {c' : ComplexShape ι'} {e : c.Embedding c'} {C : Type u_4} [inst : CategoryTheory.Category.{u_3, u_4} C] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms C] [inst_2 : CategoryTheory.Limits.HasZeroObject C] {K : HomologicalComplex C c'} {L : HomologicalComplex C c} [inst_3 : e.IsRelIff] (φ : K.restriction e ⟶ L), e.HasLift φ → ∀ (i' j' : ι'), CategoryTheory.CategoryStruct.comp (ComplexShape.Embedding.liftExtend.f φ i') ((L.extend e).d i' j') = CategoryTheory.CategoryStruct.comp (K.d i' j') (ComplexShape.Embedding.liftExtend.f φ j') :=
by aesop
#print axioms gym_calib_191_aesop
theorem gym_calib_191_simp_all : ∀ {ι : Type u_1} {ι' : Type u_2} {c : ComplexShape ι} {c' : ComplexShape ι'} {e : c.Embedding c'} {C : Type u_4} [inst : CategoryTheory.Category.{u_3, u_4} C] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms C] [inst_2 : CategoryTheory.Limits.HasZeroObject C] {K : HomologicalComplex C c'} {L : HomologicalComplex C c} [inst_3 : e.IsRelIff] (φ : K.restriction e ⟶ L), e.HasLift φ → ∀ (i' j' : ι'), CategoryTheory.CategoryStruct.comp (ComplexShape.Embedding.liftExtend.f φ i') ((L.extend e).d i' j') = CategoryTheory.CategoryStruct.comp (K.d i' j') (ComplexShape.Embedding.liftExtend.f φ j') :=
by simp_all
#print axioms gym_calib_191_simp_all
theorem gym_calib_191_battery : ∀ {ι : Type u_1} {ι' : Type u_2} {c : ComplexShape ι} {c' : ComplexShape ι'} {e : c.Embedding c'} {C : Type u_4} [inst : CategoryTheory.Category.{u_3, u_4} C] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms C] [inst_2 : CategoryTheory.Limits.HasZeroObject C] {K : HomologicalComplex C c'} {L : HomologicalComplex C c} [inst_3 : e.IsRelIff] (φ : K.restriction e ⟶ L), e.HasLift φ → ∀ (i' j' : ι'), CategoryTheory.CategoryStruct.comp (ComplexShape.Embedding.liftExtend.f φ i') ((L.extend e).d i' j') = CategoryTheory.CategoryStruct.comp (K.d i' j') (ComplexShape.Embedding.liftExtend.f φ j') :=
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
#print axioms gym_calib_191_battery

theorem gym_calib_192_g2_decide : ∀ {n : ℕ}, Even n → AddSubmonoid.closure (Set.range fun x => x ^ n) = AddSubmonoid.nonneg ℤ := by decide
theorem gym_calib_192_g2_norm_num : ∀ {n : ℕ}, Even n → AddSubmonoid.closure (Set.range fun x => x ^ n) = AddSubmonoid.nonneg ℤ := by norm_num
theorem gym_calib_192_g2_rfl : ∀ {n : ℕ}, Even n → AddSubmonoid.closure (Set.range fun x => x ^ n) = AddSubmonoid.nonneg ℤ := by rfl
theorem gym_calib_192_aesop : ∀ {n : ℕ}, Even n → AddSubmonoid.closure (Set.range fun x => x ^ n) = AddSubmonoid.nonneg ℤ :=
by aesop
#print axioms gym_calib_192_aesop
theorem gym_calib_192_simp_all : ∀ {n : ℕ}, Even n → AddSubmonoid.closure (Set.range fun x => x ^ n) = AddSubmonoid.nonneg ℤ :=
by simp_all
#print axioms gym_calib_192_simp_all
theorem gym_calib_192_battery : ∀ {n : ℕ}, Even n → AddSubmonoid.closure (Set.range fun x => x ^ n) = AddSubmonoid.nonneg ℤ :=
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
#print axioms gym_calib_192_battery

theorem gym_calib_193_g2_decide : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ < ⊤ := by decide
theorem gym_calib_193_g2_norm_num : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ < ⊤ := by norm_num
theorem gym_calib_193_g2_rfl : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ < ⊤ := by rfl
theorem gym_calib_193_aesop : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ < ⊤ :=
by aesop
#print axioms gym_calib_193_aesop
theorem gym_calib_193_simp_all : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ < ⊤ :=
by simp_all
#print axioms gym_calib_193_simp_all
theorem gym_calib_193_battery : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ < ⊤ :=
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
#print axioms gym_calib_193_battery

theorem gym_calib_194_g2_decide : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ ≠ ⊤ := by decide
theorem gym_calib_194_g2_norm_num : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ ≠ ⊤ := by norm_num
theorem gym_calib_194_g2_rfl : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ ≠ ⊤ := by rfl
theorem gym_calib_194_aesop : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ ≠ ⊤ :=
by aesop
#print axioms gym_calib_194_aesop
theorem gym_calib_194_simp_all : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ ≠ ⊤ :=
by simp_all
#print axioms gym_calib_194_simp_all
theorem gym_calib_194_battery : ∀ {α : Type u_1} {ε : Type u_2} {m0 : MeasurableSpace α} {p : ENNReal} {μ : MeasureTheory.Measure α} [inst : ENorm ε] [inst_1 : TopologicalSpace ε] {f : α → ε}, MeasureTheory.MemLp f p μ → MeasureTheory.eLpNorm f p μ ≠ ⊤ :=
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
#print axioms gym_calib_194_battery

theorem gym_calib_195_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {J : CategoryTheory.GrothendieckTopology C} [inst_1 : CategoryTheory.HasWeakSheafify J (Type u_2)] [inst_2 : CategoryTheory.HasSheafify J AddCommGrpCat] [inst_3 : CategoryTheory.HasExt (CategoryTheory.Sheaf J AddCommGrpCat)] (S : J.MayerVietorisSquare) (F : CategoryTheory.Sheaf J AddCommGrpCat) {n : ℕ} (y : ↑(F.H' n S.X₄)), (CategoryTheory.ConcreteCategory.hom (S.toBiprod F n)) y = (CategoryTheory.ConcreteCategory.hom (((F.cohomologyPresheaf n).obj (Opposite.op S.X₂)).biprodIsoProd ((F.cohomologyPresheaf n).obj (Opposite.op S.X₃))).inv) ((CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₂₄.op)) y, (CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₃₄.op)) y) := by decide
theorem gym_calib_195_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {J : CategoryTheory.GrothendieckTopology C} [inst_1 : CategoryTheory.HasWeakSheafify J (Type u_2)] [inst_2 : CategoryTheory.HasSheafify J AddCommGrpCat] [inst_3 : CategoryTheory.HasExt (CategoryTheory.Sheaf J AddCommGrpCat)] (S : J.MayerVietorisSquare) (F : CategoryTheory.Sheaf J AddCommGrpCat) {n : ℕ} (y : ↑(F.H' n S.X₄)), (CategoryTheory.ConcreteCategory.hom (S.toBiprod F n)) y = (CategoryTheory.ConcreteCategory.hom (((F.cohomologyPresheaf n).obj (Opposite.op S.X₂)).biprodIsoProd ((F.cohomologyPresheaf n).obj (Opposite.op S.X₃))).inv) ((CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₂₄.op)) y, (CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₃₄.op)) y) := by norm_num
theorem gym_calib_195_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {J : CategoryTheory.GrothendieckTopology C} [inst_1 : CategoryTheory.HasWeakSheafify J (Type u_2)] [inst_2 : CategoryTheory.HasSheafify J AddCommGrpCat] [inst_3 : CategoryTheory.HasExt (CategoryTheory.Sheaf J AddCommGrpCat)] (S : J.MayerVietorisSquare) (F : CategoryTheory.Sheaf J AddCommGrpCat) {n : ℕ} (y : ↑(F.H' n S.X₄)), (CategoryTheory.ConcreteCategory.hom (S.toBiprod F n)) y = (CategoryTheory.ConcreteCategory.hom (((F.cohomologyPresheaf n).obj (Opposite.op S.X₂)).biprodIsoProd ((F.cohomologyPresheaf n).obj (Opposite.op S.X₃))).inv) ((CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₂₄.op)) y, (CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₃₄.op)) y) := by rfl
theorem gym_calib_195_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {J : CategoryTheory.GrothendieckTopology C} [inst_1 : CategoryTheory.HasWeakSheafify J (Type u_2)] [inst_2 : CategoryTheory.HasSheafify J AddCommGrpCat] [inst_3 : CategoryTheory.HasExt (CategoryTheory.Sheaf J AddCommGrpCat)] (S : J.MayerVietorisSquare) (F : CategoryTheory.Sheaf J AddCommGrpCat) {n : ℕ} (y : ↑(F.H' n S.X₄)), (CategoryTheory.ConcreteCategory.hom (S.toBiprod F n)) y = (CategoryTheory.ConcreteCategory.hom (((F.cohomologyPresheaf n).obj (Opposite.op S.X₂)).biprodIsoProd ((F.cohomologyPresheaf n).obj (Opposite.op S.X₃))).inv) ((CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₂₄.op)) y, (CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₃₄.op)) y) :=
by aesop
#print axioms gym_calib_195_aesop
theorem gym_calib_195_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {J : CategoryTheory.GrothendieckTopology C} [inst_1 : CategoryTheory.HasWeakSheafify J (Type u_2)] [inst_2 : CategoryTheory.HasSheafify J AddCommGrpCat] [inst_3 : CategoryTheory.HasExt (CategoryTheory.Sheaf J AddCommGrpCat)] (S : J.MayerVietorisSquare) (F : CategoryTheory.Sheaf J AddCommGrpCat) {n : ℕ} (y : ↑(F.H' n S.X₄)), (CategoryTheory.ConcreteCategory.hom (S.toBiprod F n)) y = (CategoryTheory.ConcreteCategory.hom (((F.cohomologyPresheaf n).obj (Opposite.op S.X₂)).biprodIsoProd ((F.cohomologyPresheaf n).obj (Opposite.op S.X₃))).inv) ((CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₂₄.op)) y, (CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₃₄.op)) y) :=
by simp_all
#print axioms gym_calib_195_simp_all
theorem gym_calib_195_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {J : CategoryTheory.GrothendieckTopology C} [inst_1 : CategoryTheory.HasWeakSheafify J (Type u_2)] [inst_2 : CategoryTheory.HasSheafify J AddCommGrpCat] [inst_3 : CategoryTheory.HasExt (CategoryTheory.Sheaf J AddCommGrpCat)] (S : J.MayerVietorisSquare) (F : CategoryTheory.Sheaf J AddCommGrpCat) {n : ℕ} (y : ↑(F.H' n S.X₄)), (CategoryTheory.ConcreteCategory.hom (S.toBiprod F n)) y = (CategoryTheory.ConcreteCategory.hom (((F.cohomologyPresheaf n).obj (Opposite.op S.X₂)).biprodIsoProd ((F.cohomologyPresheaf n).obj (Opposite.op S.X₃))).inv) ((CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₂₄.op)) y, (CategoryTheory.ConcreteCategory.hom ((F.cohomologyPresheaf n).map S.f₃₄.op)) y) :=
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
#print axioms gym_calib_195_battery

theorem gym_calib_197_g2_decide : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Ultrafilter X}, ClusterPt x ↑f ↔ ↑f ≤ nhds x := by decide
theorem gym_calib_197_g2_norm_num : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Ultrafilter X}, ClusterPt x ↑f ↔ ↑f ≤ nhds x := by norm_num
theorem gym_calib_197_g2_rfl : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Ultrafilter X}, ClusterPt x ↑f ↔ ↑f ≤ nhds x := by rfl
theorem gym_calib_197_aesop : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Ultrafilter X}, ClusterPt x ↑f ↔ ↑f ≤ nhds x :=
by aesop
#print axioms gym_calib_197_aesop
theorem gym_calib_197_simp_all : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Ultrafilter X}, ClusterPt x ↑f ↔ ↑f ≤ nhds x :=
by simp_all
#print axioms gym_calib_197_simp_all
theorem gym_calib_197_battery : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Ultrafilter X}, ClusterPt x ↑f ↔ ↑f ≤ nhds x :=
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
#print axioms gym_calib_197_battery

theorem gym_calib_198_g2_decide : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Filter X}, ClusterPt x f ↔ ∃ u, ↑u ≤ f ∧ ↑u ≤ nhds x := by decide
theorem gym_calib_198_g2_norm_num : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Filter X}, ClusterPt x f ↔ ∃ u, ↑u ≤ f ∧ ↑u ≤ nhds x := by norm_num
theorem gym_calib_198_g2_rfl : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Filter X}, ClusterPt x f ↔ ∃ u, ↑u ≤ f ∧ ↑u ≤ nhds x := by rfl
theorem gym_calib_198_aesop : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Filter X}, ClusterPt x f ↔ ∃ u, ↑u ≤ f ∧ ↑u ≤ nhds x :=
by aesop
#print axioms gym_calib_198_aesop
theorem gym_calib_198_simp_all : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Filter X}, ClusterPt x f ↔ ∃ u, ↑u ≤ f ∧ ↑u ≤ nhds x :=
by simp_all
#print axioms gym_calib_198_simp_all
theorem gym_calib_198_battery : ∀ {X : Type u_1} {x : X} [inst : TopologicalSpace X] {f : Filter X}, ClusterPt x f ↔ ∃ u, ↑u ≤ f ∧ ↑u ≤ nhds x :=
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
#print axioms gym_calib_198_battery

theorem gym_calib_199_g2_decide : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Algebra.QuasiFinite R S] (P : PrimeSpectrum R), (PrimeSpectrum.comap (Algebra.algebraMap R S) ⁻¹' {P}).Finite := by decide
theorem gym_calib_199_g2_norm_num : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Algebra.QuasiFinite R S] (P : PrimeSpectrum R), (PrimeSpectrum.comap (Algebra.algebraMap R S) ⁻¹' {P}).Finite := by norm_num
theorem gym_calib_199_g2_rfl : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Algebra.QuasiFinite R S] (P : PrimeSpectrum R), (PrimeSpectrum.comap (Algebra.algebraMap R S) ⁻¹' {P}).Finite := by rfl
theorem gym_calib_199_aesop : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Algebra.QuasiFinite R S] (P : PrimeSpectrum R), (PrimeSpectrum.comap (Algebra.algebraMap R S) ⁻¹' {P}).Finite :=
by aesop
#print axioms gym_calib_199_aesop
theorem gym_calib_199_simp_all : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Algebra.QuasiFinite R S] (P : PrimeSpectrum R), (PrimeSpectrum.comap (Algebra.algebraMap R S) ⁻¹' {P}).Finite :=
by simp_all
#print axioms gym_calib_199_simp_all
theorem gym_calib_199_battery : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Algebra.QuasiFinite R S] (P : PrimeSpectrum R), (PrimeSpectrum.comap (Algebra.algebraMap R S) ⁻¹' {P}).Finite :=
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
#print axioms gym_calib_199_battery

theorem gym_calib_198_g2_decide : ∀ {X : Type u_1} {s : Set X} {p : Set X → Prop} {h₁ : p Set.univ} {h₂ : ∀ (s t : Set X), p s → p t → p (s ∩ t)} {h₃ : ∀ (s : Set (Set X)), (∀ t ∈ s, p t) → p (⋃₀ s)}, IsOpen s ↔ p s := by decide
theorem gym_calib_198_g2_norm_num : ∀ {X : Type u_1} {s : Set X} {p : Set X → Prop} {h₁ : p Set.univ} {h₂ : ∀ (s t : Set X), p s → p t → p (s ∩ t)} {h₃ : ∀ (s : Set (Set X)), (∀ t ∈ s, p t) → p (⋃₀ s)}, IsOpen s ↔ p s := by norm_num
theorem gym_calib_198_g2_rfl : ∀ {X : Type u_1} {s : Set X} {p : Set X → Prop} {h₁ : p Set.univ} {h₂ : ∀ (s t : Set X), p s → p t → p (s ∩ t)} {h₃ : ∀ (s : Set (Set X)), (∀ t ∈ s, p t) → p (⋃₀ s)}, IsOpen s ↔ p s := by rfl
theorem gym_calib_198_aesop : ∀ {X : Type u_1} {s : Set X} {p : Set X → Prop} {h₁ : p Set.univ} {h₂ : ∀ (s t : Set X), p s → p t → p (s ∩ t)} {h₃ : ∀ (s : Set (Set X)), (∀ t ∈ s, p t) → p (⋃₀ s)}, IsOpen s ↔ p s :=
by aesop
#print axioms gym_calib_198_aesop
theorem gym_calib_198_simp_all : ∀ {X : Type u_1} {s : Set X} {p : Set X → Prop} {h₁ : p Set.univ} {h₂ : ∀ (s t : Set X), p s → p t → p (s ∩ t)} {h₃ : ∀ (s : Set (Set X)), (∀ t ∈ s, p t) → p (⋃₀ s)}, IsOpen s ↔ p s :=
by simp_all
#print axioms gym_calib_198_simp_all
theorem gym_calib_198_battery : ∀ {X : Type u_1} {s : Set X} {p : Set X → Prop} {h₁ : p Set.univ} {h₂ : ∀ (s t : Set X), p s → p t → p (s ∩ t)} {h₃ : ∀ (s : Set (Set X)), (∀ t ∈ s, p t) → p (⋃₀ s)}, IsOpen s ↔ p s :=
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
#print axioms gym_calib_198_battery

theorem gym_calib_201_g2_decide : ∀ {α : Type u_1} [inst : LinearOrder α] [inst_1 : TopologicalSpace α] [inst_2 : OrderTopology α] {a b c : α} [inst_3 : Fact (a ≤ b)] [inst_4 : Fact (b ≤ c)] {E : Type u_2} [inst_5 : TopologicalSpace E] {f : C(↑(Set.Icc a b), E)} {g : C(↑(Set.Icc b c), E)}, f ⊤ = g ⊥ → (f.concat g).comp ContinuousMap.IccInclusionLeft = f := by decide
theorem gym_calib_201_g2_norm_num : ∀ {α : Type u_1} [inst : LinearOrder α] [inst_1 : TopologicalSpace α] [inst_2 : OrderTopology α] {a b c : α} [inst_3 : Fact (a ≤ b)] [inst_4 : Fact (b ≤ c)] {E : Type u_2} [inst_5 : TopologicalSpace E] {f : C(↑(Set.Icc a b), E)} {g : C(↑(Set.Icc b c), E)}, f ⊤ = g ⊥ → (f.concat g).comp ContinuousMap.IccInclusionLeft = f := by norm_num
theorem gym_calib_201_g2_rfl : ∀ {α : Type u_1} [inst : LinearOrder α] [inst_1 : TopologicalSpace α] [inst_2 : OrderTopology α] {a b c : α} [inst_3 : Fact (a ≤ b)] [inst_4 : Fact (b ≤ c)] {E : Type u_2} [inst_5 : TopologicalSpace E] {f : C(↑(Set.Icc a b), E)} {g : C(↑(Set.Icc b c), E)}, f ⊤ = g ⊥ → (f.concat g).comp ContinuousMap.IccInclusionLeft = f := by rfl
theorem gym_calib_201_aesop : ∀ {α : Type u_1} [inst : LinearOrder α] [inst_1 : TopologicalSpace α] [inst_2 : OrderTopology α] {a b c : α} [inst_3 : Fact (a ≤ b)] [inst_4 : Fact (b ≤ c)] {E : Type u_2} [inst_5 : TopologicalSpace E] {f : C(↑(Set.Icc a b), E)} {g : C(↑(Set.Icc b c), E)}, f ⊤ = g ⊥ → (f.concat g).comp ContinuousMap.IccInclusionLeft = f :=
by aesop
#print axioms gym_calib_201_aesop
theorem gym_calib_201_simp_all : ∀ {α : Type u_1} [inst : LinearOrder α] [inst_1 : TopologicalSpace α] [inst_2 : OrderTopology α] {a b c : α} [inst_3 : Fact (a ≤ b)] [inst_4 : Fact (b ≤ c)] {E : Type u_2} [inst_5 : TopologicalSpace E] {f : C(↑(Set.Icc a b), E)} {g : C(↑(Set.Icc b c), E)}, f ⊤ = g ⊥ → (f.concat g).comp ContinuousMap.IccInclusionLeft = f :=
by simp_all
#print axioms gym_calib_201_simp_all
theorem gym_calib_201_battery : ∀ {α : Type u_1} [inst : LinearOrder α] [inst_1 : TopologicalSpace α] [inst_2 : OrderTopology α] {a b c : α} [inst_3 : Fact (a ≤ b)] [inst_4 : Fact (b ≤ c)] {E : Type u_2} [inst_5 : TopologicalSpace E] {f : C(↑(Set.Icc a b), E)} {g : C(↑(Set.Icc b c), E)}, f ⊤ = g ⊥ → (f.concat g).comp ContinuousMap.IccInclusionLeft = f :=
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
#print axioms gym_calib_201_battery

theorem gym_calib_203_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : HomotopicalAlgebra.CategoryWithCofibrations C] [inst_2 : CategoryTheory.Limits.HasInitial C] [(HomotopicalAlgebra.cofibrations C).RespectsIso] {A X : C} (i : A ⟶ X) (hA : CategoryTheory.Limits.IsInitial A), HomotopicalAlgebra.IsCofibrant X ↔ HomotopicalAlgebra.Cofibration i := by decide
theorem gym_calib_203_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : HomotopicalAlgebra.CategoryWithCofibrations C] [inst_2 : CategoryTheory.Limits.HasInitial C] [(HomotopicalAlgebra.cofibrations C).RespectsIso] {A X : C} (i : A ⟶ X) (hA : CategoryTheory.Limits.IsInitial A), HomotopicalAlgebra.IsCofibrant X ↔ HomotopicalAlgebra.Cofibration i := by norm_num
theorem gym_calib_203_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : HomotopicalAlgebra.CategoryWithCofibrations C] [inst_2 : CategoryTheory.Limits.HasInitial C] [(HomotopicalAlgebra.cofibrations C).RespectsIso] {A X : C} (i : A ⟶ X) (hA : CategoryTheory.Limits.IsInitial A), HomotopicalAlgebra.IsCofibrant X ↔ HomotopicalAlgebra.Cofibration i := by rfl
theorem gym_calib_203_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : HomotopicalAlgebra.CategoryWithCofibrations C] [inst_2 : CategoryTheory.Limits.HasInitial C] [(HomotopicalAlgebra.cofibrations C).RespectsIso] {A X : C} (i : A ⟶ X) (hA : CategoryTheory.Limits.IsInitial A), HomotopicalAlgebra.IsCofibrant X ↔ HomotopicalAlgebra.Cofibration i :=
by aesop
#print axioms gym_calib_203_aesop
theorem gym_calib_203_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : HomotopicalAlgebra.CategoryWithCofibrations C] [inst_2 : CategoryTheory.Limits.HasInitial C] [(HomotopicalAlgebra.cofibrations C).RespectsIso] {A X : C} (i : A ⟶ X) (hA : CategoryTheory.Limits.IsInitial A), HomotopicalAlgebra.IsCofibrant X ↔ HomotopicalAlgebra.Cofibration i :=
by simp_all
#print axioms gym_calib_203_simp_all
theorem gym_calib_203_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : HomotopicalAlgebra.CategoryWithCofibrations C] [inst_2 : CategoryTheory.Limits.HasInitial C] [(HomotopicalAlgebra.cofibrations C).RespectsIso] {A X : C} (i : A ⟶ X) (hA : CategoryTheory.Limits.IsInitial A), HomotopicalAlgebra.IsCofibrant X ↔ HomotopicalAlgebra.Cofibration i :=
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
#print axioms gym_calib_203_battery
