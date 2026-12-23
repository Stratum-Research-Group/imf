import Mathlib.Algebra.CharP.Defs
import Mathlib.Analysis.Analytic.Within
import Mathlib.GroupTheory.Perm.Sign
import Mathlib.Order.Heyting.Basic
import Mathlib.RingTheory.Perfectoid.Untilt
import Mathlib.Topology.Instances.CantorSet
import Mathlib.Topology.JacobsonSpace
import Mathlib.Topology.UniformSpace.DiscreteUniformity
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000

universe u_1
theorem gym_calib_005 : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x :=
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

universe u_1
universe u_2
universe u_3
theorem gym_calib_008 : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} {F : Type u_3} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] [inst_3 : NormedAddCommGroup F] [inst_4 : NormedSpace 𝕜 F] {f : E → F} {s : Set E}, (∀ x ∈ s, ∃ u, IsOpen u ∧ x ∈ u ∧ AnalyticOn 𝕜 f (s ∩ u)) → AnalyticOn 𝕜 f s :=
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

universe u_1
theorem gym_calib_009 : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α] {motive : Equiv.Perm α → Prop} (f : Equiv.Perm α), motive 1 → (∀ (f : Equiv.Perm α) (x y : α), x ≠ y → motive f → motive (Equiv.swap x y * f)) → motive f :=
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

universe u_1
universe u_2
theorem gym_calib_004 : ∀ {V : Type u_1} {P : Type u_2} [inst : NormedAddCommGroup V] [inst_1 : InnerProductSpace ℝ V] [inst_2 : MetricSpace P] [inst_3 : NormedAddTorsor V P] {n : ℕ} [inst_4 : NeZero n] {s : Affine.Simplex ℝ P n} {p : P} {i₁ i₂ : Fin (n + 1)}, p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₁).points) → p ∈ affineSpan ℝ (Set.range (s.faceOpposite i₂).points) → EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₁) = EuclideanGeometry.angle s.incenter p (s.touchpoint ∅ i₂) :=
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

universe u_1
universe u_2
theorem gym_calib_005 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasZeroObject C] [inst_2 : CategoryTheory.HasShift C ℤ] [inst_3 : CategoryTheory.Preadditive C] [inst_4 : ∀ (n : ℤ), (CategoryTheory.shiftFunctor C n).Additive] [inst_5 : CategoryTheory.Pretriangulated C] (P : CategoryTheory.ObjectProperty C) [P.IsTriangulatedClosed₁], ∀ T ∈ CategoryTheory.Pretriangulated.distinguishedTriangles, P T.obj₂ → P T.obj₃ → P.isoClosure T.obj₁ :=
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

theorem gym_calib_010 : ∀ {z : ℂ}, z ≠ 0 → ∀ (x : ℝ), HasDerivAt (fun y => -Complex.cos (2 * z * ↑y) / (2 * z)) (Complex.sin (2 * z * ↑x)) x :=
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

universe u_1
theorem gym_calib_011 : ∀ {α : Type u_1}, Topology.WithLower.toLower.symm = Topology.WithLower.ofLower :=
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

universe u_1
theorem gym_calib_014 : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s :=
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

universe u_1
universe u_2
theorem gym_calib_015 : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] {f : MvPolynomial σ R}, (MvPolynomial.map (frobenius R p)) ((MvPolynomial.expand p) f) = f ^ p :=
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

universe u_1
universe u_2
theorem gym_calib_016 : ∀ {σ : Type u_1} {R : Type u_2} [inst : CommSemiring R] (p : ℕ) [inst_1 : ExpChar R p] (f : MvPolynomial σ R) (n : ℕ), (MvPolynomial.map (iterateFrobenius R p n)) ((MvPolynomial.expand (p ^ n)) f) = f ^ p ^ n :=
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

universe u_1
universe u_2
theorem gym_calib_014 : ∀ {R : Type u_1} {A : Type u_2} [inst : CommRing R] [inst_1 : CommRing A] [inst_2 : Algebra R A] [inst_3 : GCDMonoid R] (M : Submonoid R) [IsLocalization M A] (z : A), ∃ a b, IsUnit (GCDMonoid.gcd a b) ∧ z * (Algebra.algebraMap R A) b = (Algebra.algebraMap R A) a :=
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

universe u_1
universe u_2
universe u_3
theorem gym_calib_016 : ∀ {α : Type u_1} {β : Type u_2} {M : Type u_3} [inst : DecidableEq β] {s : Finset α} {t : Finset β} {f : α → β} {w : α → M} {b : M} [inst_1 : AddCommMonoid M] [inst_2 : LinearOrder M] [IsOrderedCancelAddMonoid M], (∀ a ∈ s, f a ∈ t) → ∑ x ∈ s, w x < t.card • b → ∃ y ∈ t, ∑ x ∈ s with f x = y, w x < b :=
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

universe u_1
theorem gym_calib_017 : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p ≤ 1 :=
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

universe u_1
theorem gym_calib_018 : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] (v : IsDedekindDomain.HeightOneSpectrum R) {b : NNReal} (hb : 1 < b) (p : Polynomial R), Polynomial.gaussNorm (v.intAdicAbv hb) 1 p < 1 ↔ p.contentIdeal ≤ v.asIdeal :=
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

universe u_1
theorem gym_calib_019 : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : PartialOrder R] (s : Subring R), ↑s.orderedSubtype = s.subtype :=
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

universe u_1
universe u_2
universe u_3
universe u_4
universe u_5
universe u_6
universe u_7
theorem gym_calib_020 : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → Φ 0 = 0 :=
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

universe u_1
universe u_2
universe u_3
universe u_4
universe u_5
universe u_6
universe u_7
universe u_8
theorem gym_calib_021 : ∀ {𝕜 : Type u_1} [inst : NontriviallyNormedField 𝕜] {E : Type u_2} [inst_1 : NormedAddCommGroup E] [inst_2 : NormedSpace 𝕜 E] {H : Type u_3} [inst_3 : TopologicalSpace H] {I : ModelWithCorners 𝕜 E H} {M : Type u_4} [inst_4 : TopologicalSpace M] [inst_5 : ChartedSpace H M] {F : Type u_5} [inst_6 : NormedAddCommGroup F] [inst_7 : NormedSpace 𝕜 F] {V : M → Type u_6} [inst_8 : TopologicalSpace (Bundle.TotalSpace F V)] [inst_9 : (x : M) → AddCommGroup (V x)] [inst_10 : (x : M) → Module 𝕜 (V x)] [inst_11 : (x : M) → TopologicalSpace (V x)] [inst_12 : FiberBundle F V] {A : Type u_7} [inst_13 : AddCommGroup A] [inst_14 : Module 𝕜 A] {Φ : ((x : M) → V x) → A} {x : M} [VectorBundle 𝕜 F V], TensorialAt I F Φ x → ∀ {ι : Type u_8} {s : Finset ι} (σ : ι → (x : M) → V x), (∀ i ∈ s, MDiffAt (T% σ) x) → (Φ fun x' => ∑ i ∈ s, σ i x') = ∑ i ∈ s, Φ (σ i) :=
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

universe u_1
universe u_2
universe u_3
universe u_4
theorem gym_calib_020 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Abelian C] [inst_3 : CategoryTheory.HasInjectiveResolutions C] [inst_4 : CategoryTheory.Abelian D] {X Y : C} (f : X ⟶ Y) (I : CategoryTheory.InjectiveResolution X) (J : CategoryTheory.InjectiveResolution Y) (φ : I.cocomplex ⟶ J.cocomplex), CategoryTheory.CategoryStruct.comp (I.ι.f 0) (φ.f 0) = CategoryTheory.CategoryStruct.comp f (J.ι.f 0) → ∀ (F : CategoryTheory.Functor C D) [inst_5 : F.Additive], CategoryTheory.CategoryStruct.comp (I.isoRightDerivedToHomotopyCategoryObj F).inv (F.rightDerivedToHomotopyCategory.map f) = CategoryTheory.CategoryStruct.comp (((F.mapHomologicalComplex (ComplexShape.up ℕ)).comp (HomotopyCategory.quotient D (ComplexShape.up ℕ))).map φ) (J.isoRightDerivedToHomotopyCategoryObj F).inv :=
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

universe u_1
theorem gym_calib_021 : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as :=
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

universe u_1
theorem gym_calib_022 : ∀ {α : Type u_1} [inst : TopologicalSpace α], nhds [] = Pure.pure [] :=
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

