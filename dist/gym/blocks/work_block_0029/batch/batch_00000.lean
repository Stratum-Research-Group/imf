import Mathlib.Algebra.CharP.Defs
import Mathlib.Algebra.GCDMonoid.IntegrallyClosed
import Mathlib.Algebra.Module.DedekindDomain
import Mathlib.Algebra.Ring.Subring.Order
import Mathlib.Algebra.Ring.Subsemiring.MulOpposite
import Mathlib.Analysis.Analytic.Within
import Mathlib.Analysis.AperiodicOrder.Delone.Basic
import Mathlib.Analysis.InnerProductSpace.Dual
import Mathlib.Analysis.SpecialFunctions.Exponential
import Mathlib.Analysis.SpecialFunctions.Trigonometric.EulerSineProd
import Mathlib.CategoryTheory.Abelian.RightDerived
import Mathlib.CategoryTheory.Monoidal.Bimon_
import Mathlib.CategoryTheory.Sites.LocallyFullyFaithful
import Mathlib.CategoryTheory.Triangulated.Subcategory
import Mathlib.Combinatorics.Pigeonhole
import Mathlib.Condensed.Module
import Mathlib.Data.Finset.MulAntidiagonal
import Mathlib.Geometry.Euclidean.Angle.Incenter
import Mathlib.Geometry.Manifold.VectorBundle.Tensoriality
import Mathlib.GroupTheory.Coset.Defs
import Mathlib.GroupTheory.Perm.Sign
import Mathlib.MeasureTheory.MeasurableSpace.Defs
import Mathlib.MeasureTheory.Order.UpperLower
import Mathlib.ModelTheory.Algebra.Ring.Basic
import Mathlib.NumberTheory.ModularForms.JacobiTheta.Manifold
import Mathlib.Order.Heyting.Basic
import Mathlib.RingTheory.DedekindDomain.GaussLemma
import Mathlib.RingTheory.MvPolynomial.Expand
import Mathlib.RingTheory.Perfectoid.Untilt
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Instances.CantorSet
import Mathlib.Topology.JacobsonSpace
import Mathlib.Topology.List
import Mathlib.Topology.Order.LowerUpperTopology
import Mathlib.Topology.UniformSpace.DiscreteUniformity

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5 u_6 u_7 u_8

theorem gym_calib_005_g2_decide : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x := by decide
theorem gym_calib_005_g2_norm_num : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x := by norm_num
theorem gym_calib_005_g2_rfl : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x := by rfl
theorem gym_calib_005_aesop : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x :=
by aesop
#print axioms gym_calib_005_aesop
theorem gym_calib_005_simp_all : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x :=
by simp_all
#print axioms gym_calib_005_simp_all
theorem gym_calib_005_battery : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x :=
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
#print axioms gym_calib_005_battery

theorem gym_calib_008_g2_decide : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s := by decide
theorem gym_calib_008_g2_norm_num : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s := by norm_num
theorem gym_calib_008_g2_rfl : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s := by rfl
theorem gym_calib_008_aesop : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s :=
by aesop
#print axioms gym_calib_008_aesop
theorem gym_calib_008_simp_all : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s :=
by simp_all
#print axioms gym_calib_008_simp_all
theorem gym_calib_008_battery : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s :=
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
#print axioms gym_calib_008_battery

theorem gym_calib_009_g2_decide : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f := by decide
theorem gym_calib_009_g2_norm_num : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f := by norm_num
theorem gym_calib_009_g2_rfl : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f := by rfl
theorem gym_calib_009_aesop : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f :=
by aesop
#print axioms gym_calib_009_aesop
theorem gym_calib_009_simp_all : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f :=
by simp_all
#print axioms gym_calib_009_simp_all
theorem gym_calib_009_battery : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f :=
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
#print axioms gym_calib_009_battery

theorem gym_calib_004_g2_decide : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) := by decide
theorem gym_calib_004_g2_norm_num : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) := by norm_num
theorem gym_calib_004_g2_rfl : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) := by rfl
theorem gym_calib_004_aesop : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) :=
by aesop
#print axioms gym_calib_004_aesop
theorem gym_calib_004_simp_all : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) :=
by simp_all
#print axioms gym_calib_004_simp_all
theorem gym_calib_004_battery : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) :=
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
#print axioms gym_calib_004_battery

theorem gym_calib_005_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ := by decide
theorem gym_calib_005_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ := by norm_num
theorem gym_calib_005_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ := by rfl
theorem gym_calib_005_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ :=
by aesop
#print axioms gym_calib_005_aesop
theorem gym_calib_005_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ :=
by simp_all
#print axioms gym_calib_005_simp_all
theorem gym_calib_005_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ :=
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
#print axioms gym_calib_005_battery

theorem gym_calib_010_g2_decide : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x := by decide
theorem gym_calib_010_g2_norm_num : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x := by norm_num
theorem gym_calib_010_g2_rfl : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x := by rfl
theorem gym_calib_010_aesop : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x :=
by aesop
#print axioms gym_calib_010_aesop
theorem gym_calib_010_simp_all : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x :=
by simp_all
#print axioms gym_calib_010_simp_all
theorem gym_calib_010_battery : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x :=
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
#print axioms gym_calib_010_battery

theorem gym_calib_011_g2_decide : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower := by decide
theorem gym_calib_011_g2_norm_num : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower := by norm_num
theorem gym_calib_011_g2_rfl : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower := by rfl
theorem gym_calib_011_aesop : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower :=
by aesop
#print axioms gym_calib_011_aesop
theorem gym_calib_011_simp_all : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower :=
by simp_all
#print axioms gym_calib_011_simp_all
theorem gym_calib_011_battery : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower :=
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
#print axioms gym_calib_011_battery

theorem gym_calib_014_g2_decide : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s := by decide
theorem gym_calib_014_g2_norm_num : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s := by norm_num
theorem gym_calib_014_g2_rfl : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s := by rfl
theorem gym_calib_014_aesop : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s :=
by aesop
#print axioms gym_calib_014_aesop
theorem gym_calib_014_simp_all : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s :=
by simp_all
#print axioms gym_calib_014_simp_all
theorem gym_calib_014_battery : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s :=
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
#print axioms gym_calib_014_battery

theorem gym_calib_015_g2_decide : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p := by decide
theorem gym_calib_015_g2_norm_num : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p := by norm_num
theorem gym_calib_015_g2_rfl : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p := by rfl
theorem gym_calib_015_aesop : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p :=
by aesop
#print axioms gym_calib_015_aesop
theorem gym_calib_015_simp_all : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p :=
by simp_all
#print axioms gym_calib_015_simp_all
theorem gym_calib_015_battery : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p :=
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
#print axioms gym_calib_015_battery

theorem gym_calib_016_g2_decide : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n := by decide
theorem gym_calib_016_g2_norm_num : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n := by norm_num
theorem gym_calib_016_g2_rfl : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n := by rfl
theorem gym_calib_016_aesop : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n :=
by aesop
#print axioms gym_calib_016_aesop
theorem gym_calib_016_simp_all : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n :=
by simp_all
#print axioms gym_calib_016_simp_all
theorem gym_calib_016_battery : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n :=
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
#print axioms gym_calib_016_battery

theorem gym_calib_014_g2_decide : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a := by decide
theorem gym_calib_014_g2_norm_num : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a := by norm_num
theorem gym_calib_014_g2_rfl : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a := by rfl
theorem gym_calib_014_aesop : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a :=
by aesop
#print axioms gym_calib_014_aesop
theorem gym_calib_014_simp_all : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a :=
by simp_all
#print axioms gym_calib_014_simp_all
theorem gym_calib_014_battery : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a :=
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
#print axioms gym_calib_014_battery

theorem gym_calib_016_g2_decide : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b := by decide
theorem gym_calib_016_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b := by norm_num
theorem gym_calib_016_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b := by rfl
theorem gym_calib_016_aesop : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b :=
by aesop
#print axioms gym_calib_016_aesop
theorem gym_calib_016_simp_all : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b :=
by simp_all
#print axioms gym_calib_016_simp_all
theorem gym_calib_016_battery : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b :=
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
#print axioms gym_calib_016_battery

theorem gym_calib_017_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 := by decide
theorem gym_calib_017_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 := by norm_num
theorem gym_calib_017_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 := by rfl
theorem gym_calib_017_aesop : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 :=
by aesop
#print axioms gym_calib_017_aesop
theorem gym_calib_017_simp_all : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 :=
by simp_all
#print axioms gym_calib_017_simp_all
theorem gym_calib_017_battery : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 :=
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
#print axioms gym_calib_017_battery

theorem gym_calib_018_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal := by decide
theorem gym_calib_018_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal := by norm_num
theorem gym_calib_018_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal := by rfl
theorem gym_calib_018_aesop : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal :=
by aesop
#print axioms gym_calib_018_aesop
theorem gym_calib_018_simp_all : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal :=
by simp_all
#print axioms gym_calib_018_simp_all
theorem gym_calib_018_battery : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal :=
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
#print axioms gym_calib_018_battery

theorem gym_calib_019_g2_decide : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype := by decide
theorem gym_calib_019_g2_norm_num : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype := by norm_num
theorem gym_calib_019_g2_rfl : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype := by rfl
theorem gym_calib_019_aesop : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype :=
by aesop
#print axioms gym_calib_019_aesop
theorem gym_calib_019_simp_all : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype :=
by simp_all
#print axioms gym_calib_019_simp_all
theorem gym_calib_019_battery : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype :=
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
#print axioms gym_calib_019_battery

theorem gym_calib_020_g2_decide : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 := by decide
theorem gym_calib_020_g2_norm_num : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 := by norm_num
theorem gym_calib_020_g2_rfl : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 := by rfl
theorem gym_calib_020_aesop : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 :=
by aesop
#print axioms gym_calib_020_aesop
theorem gym_calib_020_simp_all : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 :=
by simp_all
#print axioms gym_calib_020_simp_all
theorem gym_calib_020_battery : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 :=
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
#print axioms gym_calib_020_battery

theorem gym_calib_021_g2_decide : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) := by decide
theorem gym_calib_021_g2_norm_num : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) := by norm_num
theorem gym_calib_021_g2_rfl : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) := by rfl
theorem gym_calib_021_aesop : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) :=
by aesop
#print axioms gym_calib_021_aesop
theorem gym_calib_021_simp_all : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) :=
by simp_all
#print axioms gym_calib_021_simp_all
theorem gym_calib_021_battery : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) :=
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
#print axioms gym_calib_021_battery

theorem gym_calib_020_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv := by decide
theorem gym_calib_020_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv := by norm_num
theorem gym_calib_020_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv := by rfl
theorem gym_calib_020_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv :=
by aesop
#print axioms gym_calib_020_aesop
theorem gym_calib_020_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv :=
by simp_all
#print axioms gym_calib_020_simp_all
theorem gym_calib_020_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv :=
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
#print axioms gym_calib_020_battery

theorem gym_calib_021_g2_decide : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as := by decide
theorem gym_calib_021_g2_norm_num : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as := by norm_num
theorem gym_calib_021_g2_rfl : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as := by rfl
theorem gym_calib_021_aesop : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as :=
by aesop
#print axioms gym_calib_021_aesop
theorem gym_calib_021_simp_all : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as :=
by simp_all
#print axioms gym_calib_021_simp_all
theorem gym_calib_021_battery : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as :=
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
#print axioms gym_calib_021_battery

theorem gym_calib_022_g2_decide : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] := by decide
theorem gym_calib_022_g2_norm_num : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] := by norm_num
theorem gym_calib_022_g2_rfl : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] := by rfl
theorem gym_calib_022_aesop : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] :=
by aesop
#print axioms gym_calib_022_aesop
theorem gym_calib_022_simp_all : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] :=
by simp_all
#print axioms gym_calib_022_simp_all
theorem gym_calib_022_battery : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] :=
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
#print axioms gym_calib_022_battery
