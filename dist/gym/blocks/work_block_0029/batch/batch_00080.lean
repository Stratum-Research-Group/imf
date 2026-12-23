import Mathlib.Algebra.Category.Grp.Biproducts
import Mathlib.Algebra.Group.Semiconj.Defs
import Mathlib.Algebra.Lie.Cochain
import Mathlib.Algebra.Order.Group.Pointwise.Bounds
import Mathlib.AlgebraicGeometry.ProjectiveSpectrum.Scheme
import Mathlib.AlgebraicTopology.DoldKan.PInfty
import Mathlib.Analysis.Calculus.FDeriv.Norm
import Mathlib.Analysis.Convex.PathConnected
import Mathlib.Analysis.InnerProductSpace.Projection.Submodule
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Meromorphic
import Mathlib.CategoryTheory.Abelian.SerreClass.Basic
import Mathlib.CategoryTheory.Limits.IndYoneda
import Mathlib.CategoryTheory.Limits.Preorder
import Mathlib.CategoryTheory.Shift.Quotient
import Mathlib.CategoryTheory.Sites.EffectiveEpimorphic
import Mathlib.CategoryTheory.Sites.PreservesLocallyBijective
import Mathlib.Data.Part
import Mathlib.Data.Rel.Separated
import Mathlib.LinearAlgebra.Matrix.AbsoluteValue
import Mathlib.LinearAlgebra.Matrix.GeneralLinearGroup.Defs
import Mathlib.MeasureTheory.Function.ConditionalExpectation.AEMeasurable
import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic
import Mathlib.NumberTheory.Height.Projectivization
import Mathlib.NumberTheory.ModularForms.EisensteinSeries.QExpansion
import Mathlib.RingTheory.Flat.CategoryTheory
import Mathlib.RingTheory.HopfAlgebra.Convolution
import Mathlib.RingTheory.Ideal.IsPrincipal
import Mathlib.RingTheory.Localization.Pi
import Mathlib.RingTheory.TensorProduct.DirectLimitFG
import Mathlib.RingTheory.Valuation.DiscreteValuativeRel
import Mathlib.RingTheory.WittVector.MulCoeff
import Mathlib.SetTheory.Cardinal.Subfield
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Constructions

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_085_g2_decide : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' := by decide
theorem gym_calib_085_g2_norm_num : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' := by norm_num
theorem gym_calib_085_g2_rfl : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' := by rfl
theorem gym_calib_085_aesop : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' :=
by aesop
#print axioms gym_calib_085_aesop
theorem gym_calib_085_simp_all : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' :=
by simp_all
#print axioms gym_calib_085_simp_all
theorem gym_calib_085_battery : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' :=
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
#print axioms gym_calib_085_battery

theorem gym_calib_086_g2_decide : ∀ {ι : Type u_1} (R : ι → Type u_2) (S : ι → Type u_3) [inst : (i : ι) → CommSemiring (R i)] [inst_1 : (i : ι) → CommSemiring (S i)] [inst_2 : (i : ι) → Algebra (R i) (S i)] (M : Submonoid ((i : ι) → R i)) [∀ (i : ι), IsLocalization (Submonoid.map (Pi.evalRingHom R i) M) (S i)] (y : ↥M), IsUnit ((RingHom.pi fun i => (Algebra.algebraMap (R i) (S i)).comp (Pi.evalRingHom R i)) ↑y) := by decide
theorem gym_calib_086_g2_norm_num : ∀ {ι : Type u_1} (R : ι → Type u_2) (S : ι → Type u_3) [inst : (i : ι) → CommSemiring (R i)] [inst_1 : (i : ι) → CommSemiring (S i)] [inst_2 : (i : ι) → Algebra (R i) (S i)] (M : Submonoid ((i : ι) → R i)) [∀ (i : ι), IsLocalization (Submonoid.map (Pi.evalRingHom R i) M) (S i)] (y : ↥M), IsUnit ((RingHom.pi fun i => (Algebra.algebraMap (R i) (S i)).comp (Pi.evalRingHom R i)) ↑y) := by norm_num
theorem gym_calib_086_g2_rfl : ∀ {ι : Type u_1} (R : ι → Type u_2) (S : ι → Type u_3) [inst : (i : ι) → CommSemiring (R i)] [inst_1 : (i : ι) → CommSemiring (S i)] [inst_2 : (i : ι) → Algebra (R i) (S i)] (M : Submonoid ((i : ι) → R i)) [∀ (i : ι), IsLocalization (Submonoid.map (Pi.evalRingHom R i) M) (S i)] (y : ↥M), IsUnit ((RingHom.pi fun i => (Algebra.algebraMap (R i) (S i)).comp (Pi.evalRingHom R i)) ↑y) := by rfl
theorem gym_calib_086_aesop : ∀ {ι : Type u_1} (R : ι → Type u_2) (S : ι → Type u_3) [inst : (i : ι) → CommSemiring (R i)] [inst_1 : (i : ι) → CommSemiring (S i)] [inst_2 : (i : ι) → Algebra (R i) (S i)] (M : Submonoid ((i : ι) → R i)) [∀ (i : ι), IsLocalization (Submonoid.map (Pi.evalRingHom R i) M) (S i)] (y : ↥M), IsUnit ((RingHom.pi fun i => (Algebra.algebraMap (R i) (S i)).comp (Pi.evalRingHom R i)) ↑y) :=
by aesop
#print axioms gym_calib_086_aesop
theorem gym_calib_086_simp_all : ∀ {ι : Type u_1} (R : ι → Type u_2) (S : ι → Type u_3) [inst : (i : ι) → CommSemiring (R i)] [inst_1 : (i : ι) → CommSemiring (S i)] [inst_2 : (i : ι) → Algebra (R i) (S i)] (M : Submonoid ((i : ι) → R i)) [∀ (i : ι), IsLocalization (Submonoid.map (Pi.evalRingHom R i) M) (S i)] (y : ↥M), IsUnit ((RingHom.pi fun i => (Algebra.algebraMap (R i) (S i)).comp (Pi.evalRingHom R i)) ↑y) :=
by simp_all
#print axioms gym_calib_086_simp_all
theorem gym_calib_086_battery : ∀ {ι : Type u_1} (R : ι → Type u_2) (S : ι → Type u_3) [inst : (i : ι) → CommSemiring (R i)] [inst_1 : (i : ι) → CommSemiring (S i)] [inst_2 : (i : ι) → Algebra (R i) (S i)] (M : Submonoid ((i : ι) → R i)) [∀ (i : ι), IsLocalization (Submonoid.map (Pi.evalRingHom R i) M) (S i)] (y : ↥M), IsUnit ((RingHom.pi fun i => (Algebra.algebraMap (R i) (S i)).comp (Pi.evalRingHom R i)) ↑y) :=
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
#print axioms gym_calib_086_battery

theorem gym_calib_083_g2_decide : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K₁ K₂ : Submodule 𝕜 E}, K₁ ≤ K₂ → ∀ [K₁.HasOrthogonalProjection], K₁ ⊔ K₁ᗮ ⊓ K₂ = K₂ := by decide
theorem gym_calib_083_g2_norm_num : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K₁ K₂ : Submodule 𝕜 E}, K₁ ≤ K₂ → ∀ [K₁.HasOrthogonalProjection], K₁ ⊔ K₁ᗮ ⊓ K₂ = K₂ := by norm_num
theorem gym_calib_083_g2_rfl : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K₁ K₂ : Submodule 𝕜 E}, K₁ ≤ K₂ → ∀ [K₁.HasOrthogonalProjection], K₁ ⊔ K₁ᗮ ⊓ K₂ = K₂ := by rfl
theorem gym_calib_083_aesop : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K₁ K₂ : Submodule 𝕜 E}, K₁ ≤ K₂ → ∀ [K₁.HasOrthogonalProjection], K₁ ⊔ K₁ᗮ ⊓ K₂ = K₂ :=
by aesop
#print axioms gym_calib_083_aesop
theorem gym_calib_083_simp_all : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K₁ K₂ : Submodule 𝕜 E}, K₁ ≤ K₂ → ∀ [K₁.HasOrthogonalProjection], K₁ ⊔ K₁ᗮ ⊓ K₂ = K₂ :=
by simp_all
#print axioms gym_calib_083_simp_all
theorem gym_calib_083_battery : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K₁ K₂ : Submodule 𝕜 E}, K₁ ≤ K₂ → ∀ [K₁.HasOrthogonalProjection], K₁ ⊔ K₁ᗮ ⊓ K₂ = K₂ :=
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

theorem gym_calib_084_g2_decide : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K : Submodule 𝕜 E} [K.HasOrthogonalProjection], K ⊔ Kᗮ = ⊤ := by decide
theorem gym_calib_084_g2_norm_num : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K : Submodule 𝕜 E} [K.HasOrthogonalProjection], K ⊔ Kᗮ = ⊤ := by norm_num
theorem gym_calib_084_g2_rfl : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K : Submodule 𝕜 E} [K.HasOrthogonalProjection], K ⊔ Kᗮ = ⊤ := by rfl
theorem gym_calib_084_aesop : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K : Submodule 𝕜 E} [K.HasOrthogonalProjection], K ⊔ Kᗮ = ⊤ :=
by aesop
#print axioms gym_calib_084_aesop
theorem gym_calib_084_simp_all : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K : Submodule 𝕜 E} [K.HasOrthogonalProjection], K ⊔ Kᗮ = ⊤ :=
by simp_all
#print axioms gym_calib_084_simp_all
theorem gym_calib_084_battery : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : RCLike 𝕜] [inst_1 : NormedAddCommGroup E] [inst_2 : InnerProductSpace 𝕜 E] {K : Submodule 𝕜 E} [K.HasOrthogonalProjection], K ⊔ Kᗮ = ⊤ :=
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

theorem gym_calib_085_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I := by decide
theorem gym_calib_085_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I := by norm_num
theorem gym_calib_085_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I := by rfl
theorem gym_calib_085_aesop : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I :=
by aesop
#print axioms gym_calib_085_aesop
theorem gym_calib_085_simp_all : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I :=
by simp_all
#print axioms gym_calib_085_simp_all
theorem gym_calib_085_battery : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I :=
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
#print axioms gym_calib_085_battery

theorem gym_calib_087_g2_decide : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s := by decide
theorem gym_calib_087_g2_norm_num : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s := by norm_num
theorem gym_calib_087_g2_rfl : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s := by rfl
theorem gym_calib_087_aesop : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s :=
by aesop
#print axioms gym_calib_087_aesop
theorem gym_calib_087_simp_all : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s :=
by simp_all
#print axioms gym_calib_087_simp_all
theorem gym_calib_087_battery : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s :=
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
#print axioms gym_calib_087_battery

theorem gym_calib_090_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] (P : CategoryTheory.ObjectProperty C) [P.IsSerreClass] {S : CategoryTheory.ShortComplex C}, S.Exact → P S.X₁ → P S.X₃ → P S.X₂ := by decide
theorem gym_calib_090_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] (P : CategoryTheory.ObjectProperty C) [P.IsSerreClass] {S : CategoryTheory.ShortComplex C}, S.Exact → P S.X₁ → P S.X₃ → P S.X₂ := by norm_num
theorem gym_calib_090_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] (P : CategoryTheory.ObjectProperty C) [P.IsSerreClass] {S : CategoryTheory.ShortComplex C}, S.Exact → P S.X₁ → P S.X₃ → P S.X₂ := by rfl
theorem gym_calib_090_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] (P : CategoryTheory.ObjectProperty C) [P.IsSerreClass] {S : CategoryTheory.ShortComplex C}, S.Exact → P S.X₁ → P S.X₃ → P S.X₂ :=
by aesop
#print axioms gym_calib_090_aesop
theorem gym_calib_090_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] (P : CategoryTheory.ObjectProperty C) [P.IsSerreClass] {S : CategoryTheory.ShortComplex C}, S.Exact → P S.X₁ → P S.X₃ → P S.X₂ :=
by simp_all
#print axioms gym_calib_090_simp_all
theorem gym_calib_090_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] (P : CategoryTheory.ObjectProperty C) [P.IsSerreClass] {S : CategoryTheory.ShortComplex C}, S.Exact → P S.X₁ → P S.X₃ → P S.X₂ :=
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
#print axioms gym_calib_090_battery

theorem gym_calib_091_g2_decide : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A], HopfAlgebraStruct.antipode R ∘ₗ LinearMap.mul' R A ∘ₗ ↑(TensorProduct.comm R A A) = LinearMap.mul' R A ∘ₗ TensorProduct.map (HopfAlgebraStruct.antipode R) (HopfAlgebraStruct.antipode R) := by decide
theorem gym_calib_091_g2_norm_num : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A], HopfAlgebraStruct.antipode R ∘ₗ LinearMap.mul' R A ∘ₗ ↑(TensorProduct.comm R A A) = LinearMap.mul' R A ∘ₗ TensorProduct.map (HopfAlgebraStruct.antipode R) (HopfAlgebraStruct.antipode R) := by norm_num
theorem gym_calib_091_g2_rfl : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A], HopfAlgebraStruct.antipode R ∘ₗ LinearMap.mul' R A ∘ₗ ↑(TensorProduct.comm R A A) = LinearMap.mul' R A ∘ₗ TensorProduct.map (HopfAlgebraStruct.antipode R) (HopfAlgebraStruct.antipode R) := by rfl
theorem gym_calib_091_aesop : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A], HopfAlgebraStruct.antipode R ∘ₗ LinearMap.mul' R A ∘ₗ ↑(TensorProduct.comm R A A) = LinearMap.mul' R A ∘ₗ TensorProduct.map (HopfAlgebraStruct.antipode R) (HopfAlgebraStruct.antipode R) :=
by aesop
#print axioms gym_calib_091_aesop
theorem gym_calib_091_simp_all : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A], HopfAlgebraStruct.antipode R ∘ₗ LinearMap.mul' R A ∘ₗ ↑(TensorProduct.comm R A A) = LinearMap.mul' R A ∘ₗ TensorProduct.map (HopfAlgebraStruct.antipode R) (HopfAlgebraStruct.antipode R) :=
by simp_all
#print axioms gym_calib_091_simp_all
theorem gym_calib_091_battery : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A], HopfAlgebraStruct.antipode R ∘ₗ LinearMap.mul' R A ∘ₗ ↑(TensorProduct.comm R A A) = LinearMap.mul' R A ∘ₗ TensorProduct.map (HopfAlgebraStruct.antipode R) (HopfAlgebraStruct.antipode R) :=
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
#print axioms gym_calib_091_battery

theorem gym_calib_092_g2_decide : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a := by decide
theorem gym_calib_092_g2_norm_num : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a := by norm_num
theorem gym_calib_092_g2_rfl : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a := by rfl
theorem gym_calib_092_aesop : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a :=
by aesop
#print axioms gym_calib_092_aesop
theorem gym_calib_092_simp_all : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a :=
by simp_all
#print axioms gym_calib_092_simp_all
theorem gym_calib_092_battery : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a :=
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
#print axioms gym_calib_092_battery

theorem gym_calib_093_g2_decide : ∀ {n : Type u_1} [inst : DecidableEq n] [inst_1 : Fintype n] {R : Type u_2} [inst_2 : Semiring R] (u : Rˣ), ↑((Matrix.GeneralLinearGroup.scalar n) u) = (Matrix.scalar n) ↑u := by decide
theorem gym_calib_093_g2_norm_num : ∀ {n : Type u_1} [inst : DecidableEq n] [inst_1 : Fintype n] {R : Type u_2} [inst_2 : Semiring R] (u : Rˣ), ↑((Matrix.GeneralLinearGroup.scalar n) u) = (Matrix.scalar n) ↑u := by norm_num
theorem gym_calib_093_g2_rfl : ∀ {n : Type u_1} [inst : DecidableEq n] [inst_1 : Fintype n] {R : Type u_2} [inst_2 : Semiring R] (u : Rˣ), ↑((Matrix.GeneralLinearGroup.scalar n) u) = (Matrix.scalar n) ↑u := by rfl
theorem gym_calib_093_aesop : ∀ {n : Type u_1} [inst : DecidableEq n] [inst_1 : Fintype n] {R : Type u_2} [inst_2 : Semiring R] (u : Rˣ), ↑((Matrix.GeneralLinearGroup.scalar n) u) = (Matrix.scalar n) ↑u :=
by aesop
#print axioms gym_calib_093_aesop
theorem gym_calib_093_simp_all : ∀ {n : Type u_1} [inst : DecidableEq n] [inst_1 : Fintype n] {R : Type u_2} [inst_2 : Semiring R] (u : Rˣ), ↑((Matrix.GeneralLinearGroup.scalar n) u) = (Matrix.scalar n) ↑u :=
by simp_all
#print axioms gym_calib_093_simp_all
theorem gym_calib_093_battery : ∀ {n : Type u_1} [inst : DecidableEq n] [inst_1 : Fintype n] {R : Type u_2} [inst_2 : Semiring R] (u : Rˣ), ↑((Matrix.GeneralLinearGroup.scalar n) u) = (Matrix.scalar n) ↑u :=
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
#print axioms gym_calib_093_battery

theorem gym_calib_095_g2_decide : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) := by decide
theorem gym_calib_095_g2_norm_num : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) := by norm_num
theorem gym_calib_095_g2_rfl : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) := by rfl
theorem gym_calib_095_aesop : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) :=
by aesop
#print axioms gym_calib_095_aesop
theorem gym_calib_095_simp_all : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) :=
by simp_all
#print axioms gym_calib_095_simp_all
theorem gym_calib_095_battery : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) :=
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
#print axioms gym_calib_095_battery

theorem gym_calib_092_g2_decide : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) (c : CategoryTheory.Limits.Cone F), c.pt ∈ lowerBounds (Set.range F.obj) := by decide
theorem gym_calib_092_g2_norm_num : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) (c : CategoryTheory.Limits.Cone F), c.pt ∈ lowerBounds (Set.range F.obj) := by norm_num
theorem gym_calib_092_g2_rfl : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) (c : CategoryTheory.Limits.Cone F), c.pt ∈ lowerBounds (Set.range F.obj) := by rfl
theorem gym_calib_092_aesop : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) (c : CategoryTheory.Limits.Cone F), c.pt ∈ lowerBounds (Set.range F.obj) :=
by aesop
#print axioms gym_calib_092_aesop
theorem gym_calib_092_simp_all : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) (c : CategoryTheory.Limits.Cone F), c.pt ∈ lowerBounds (Set.range F.obj) :=
by simp_all
#print axioms gym_calib_092_simp_all
theorem gym_calib_092_battery : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) (c : CategoryTheory.Limits.Cone F), c.pt ∈ lowerBounds (Set.range F.obj) :=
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
#print axioms gym_calib_092_battery

theorem gym_calib_093_g2_decide : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt := by decide
theorem gym_calib_093_g2_norm_num : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt := by norm_num
theorem gym_calib_093_g2_rfl : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt := by rfl
theorem gym_calib_093_aesop : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt :=
by aesop
#print axioms gym_calib_093_aesop
theorem gym_calib_093_simp_all : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt :=
by simp_all
#print axioms gym_calib_093_simp_all
theorem gym_calib_093_battery : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt :=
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
#print axioms gym_calib_093_battery

theorem gym_calib_094_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorLeft M)).Exact := by decide
theorem gym_calib_094_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorLeft M)).Exact := by norm_num
theorem gym_calib_094_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorLeft M)).Exact := by rfl
theorem gym_calib_094_aesop : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorLeft M)).Exact :=
by aesop
#print axioms gym_calib_094_aesop
theorem gym_calib_094_simp_all : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorLeft M)).Exact :=
by simp_all
#print axioms gym_calib_094_simp_all
theorem gym_calib_094_battery : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorLeft M)).Exact :=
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
#print axioms gym_calib_094_battery

theorem gym_calib_095_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorRight M)).Exact := by decide
theorem gym_calib_095_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorRight M)).Exact := by norm_num
theorem gym_calib_095_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorRight M)).Exact := by rfl
theorem gym_calib_095_aesop : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorRight M)).Exact :=
by aesop
#print axioms gym_calib_095_aesop
theorem gym_calib_095_simp_all : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorRight M)).Exact :=
by simp_all
#print axioms gym_calib_095_simp_all
theorem gym_calib_095_battery : ∀ {R : Type u_1} [inst : CommRing R] (M : ModuleCat R) [Module.Flat R ↑M] (C : CategoryTheory.ShortComplex (ModuleCat R)), C.Exact → (C.map (CategoryTheory.MonoidalCategory.tensorRight M)).Exact :=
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
#print axioms gym_calib_095_battery

theorem gym_calib_098_g2_decide : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) := by decide
theorem gym_calib_098_g2_norm_num : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) := by norm_num
theorem gym_calib_098_g2_rfl : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) := by rfl
theorem gym_calib_098_aesop : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) :=
by aesop
#print axioms gym_calib_098_aesop
theorem gym_calib_098_simp_all : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) :=
by simp_all
#print axioms gym_calib_098_simp_all
theorem gym_calib_098_battery : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) :=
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
#print axioms gym_calib_098_battery

theorem gym_calib_097_g2_decide : ∀ {A : Type u_1} {σ : Type u_2} [inst : CommRing A] [inst_1 : SetLike σ A] [inst_2 : AddSubgroupClass σ A] {𝒜 : ℕ → σ} [inst_3 : GradedRing 𝒜] {f : A} (x : ↑((AlgebraicGeometry.Proj.toLocallyRingedSpace 𝒜).restrict ⋯).toTopCat) (z : HomogeneousLocalization.NumDenSameDeg 𝒜 (Submonoid.powers f)), HomogeneousLocalization.mk z ∈ AlgebraicGeometry.ProjIsoSpecTopComponent.ToSpec.carrier x ↔ ↑z.num ∈ (↑x).asHomogeneousIdeal := by decide
theorem gym_calib_097_g2_norm_num : ∀ {A : Type u_1} {σ : Type u_2} [inst : CommRing A] [inst_1 : SetLike σ A] [inst_2 : AddSubgroupClass σ A] {𝒜 : ℕ → σ} [inst_3 : GradedRing 𝒜] {f : A} (x : ↑((AlgebraicGeometry.Proj.toLocallyRingedSpace 𝒜).restrict ⋯).toTopCat) (z : HomogeneousLocalization.NumDenSameDeg 𝒜 (Submonoid.powers f)), HomogeneousLocalization.mk z ∈ AlgebraicGeometry.ProjIsoSpecTopComponent.ToSpec.carrier x ↔ ↑z.num ∈ (↑x).asHomogeneousIdeal := by norm_num
theorem gym_calib_097_g2_rfl : ∀ {A : Type u_1} {σ : Type u_2} [inst : CommRing A] [inst_1 : SetLike σ A] [inst_2 : AddSubgroupClass σ A] {𝒜 : ℕ → σ} [inst_3 : GradedRing 𝒜] {f : A} (x : ↑((AlgebraicGeometry.Proj.toLocallyRingedSpace 𝒜).restrict ⋯).toTopCat) (z : HomogeneousLocalization.NumDenSameDeg 𝒜 (Submonoid.powers f)), HomogeneousLocalization.mk z ∈ AlgebraicGeometry.ProjIsoSpecTopComponent.ToSpec.carrier x ↔ ↑z.num ∈ (↑x).asHomogeneousIdeal := by rfl
theorem gym_calib_097_aesop : ∀ {A : Type u_1} {σ : Type u_2} [inst : CommRing A] [inst_1 : SetLike σ A] [inst_2 : AddSubgroupClass σ A] {𝒜 : ℕ → σ} [inst_3 : GradedRing 𝒜] {f : A} (x : ↑((AlgebraicGeometry.Proj.toLocallyRingedSpace 𝒜).restrict ⋯).toTopCat) (z : HomogeneousLocalization.NumDenSameDeg 𝒜 (Submonoid.powers f)), HomogeneousLocalization.mk z ∈ AlgebraicGeometry.ProjIsoSpecTopComponent.ToSpec.carrier x ↔ ↑z.num ∈ (↑x).asHomogeneousIdeal :=
by aesop
#print axioms gym_calib_097_aesop
theorem gym_calib_097_simp_all : ∀ {A : Type u_1} {σ : Type u_2} [inst : CommRing A] [inst_1 : SetLike σ A] [inst_2 : AddSubgroupClass σ A] {𝒜 : ℕ → σ} [inst_3 : GradedRing 𝒜] {f : A} (x : ↑((AlgebraicGeometry.Proj.toLocallyRingedSpace 𝒜).restrict ⋯).toTopCat) (z : HomogeneousLocalization.NumDenSameDeg 𝒜 (Submonoid.powers f)), HomogeneousLocalization.mk z ∈ AlgebraicGeometry.ProjIsoSpecTopComponent.ToSpec.carrier x ↔ ↑z.num ∈ (↑x).asHomogeneousIdeal :=
by simp_all
#print axioms gym_calib_097_simp_all
theorem gym_calib_097_battery : ∀ {A : Type u_1} {σ : Type u_2} [inst : CommRing A] [inst_1 : SetLike σ A] [inst_2 : AddSubgroupClass σ A] {𝒜 : ℕ → σ} [inst_3 : GradedRing 𝒜] {f : A} (x : ↑((AlgebraicGeometry.Proj.toLocallyRingedSpace 𝒜).restrict ⋯).toTopCat) (z : HomogeneousLocalization.NumDenSameDeg 𝒜 (Submonoid.powers f)), HomogeneousLocalization.mk z ∈ AlgebraicGeometry.ProjIsoSpecTopComponent.ToSpec.carrier x ↔ ↑z.num ∈ (↑x).asHomogeneousIdeal :=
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
#print axioms gym_calib_097_battery

theorem gym_calib_102_g2_decide : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') := by decide
theorem gym_calib_102_g2_norm_num : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') := by norm_num
theorem gym_calib_102_g2_rfl : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') := by rfl
theorem gym_calib_102_aesop : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') :=
by aesop
#print axioms gym_calib_102_aesop
theorem gym_calib_102_simp_all : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') :=
by simp_all
#print axioms gym_calib_102_simp_all
theorem gym_calib_102_battery : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') :=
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
#print axioms gym_calib_102_battery

theorem gym_calib_105_g2_decide : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).mulHeight = Height.mulHeight x := by decide
theorem gym_calib_105_g2_norm_num : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).mulHeight = Height.mulHeight x := by norm_num
theorem gym_calib_105_g2_rfl : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).mulHeight = Height.mulHeight x := by rfl
theorem gym_calib_105_aesop : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).mulHeight = Height.mulHeight x :=
by aesop
#print axioms gym_calib_105_aesop
theorem gym_calib_105_simp_all : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).mulHeight = Height.mulHeight x :=
by simp_all
#print axioms gym_calib_105_simp_all
theorem gym_calib_105_battery : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).mulHeight = Height.mulHeight x :=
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
#print axioms gym_calib_105_battery

theorem gym_calib_106_g2_decide : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x := by decide
theorem gym_calib_106_g2_norm_num : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x := by norm_num
theorem gym_calib_106_g2_rfl : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x := by rfl
theorem gym_calib_106_aesop : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x :=
by aesop
#print axioms gym_calib_106_aesop
theorem gym_calib_106_simp_all : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x :=
by simp_all
#print axioms gym_calib_106_simp_all
theorem gym_calib_106_battery : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x :=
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
#print axioms gym_calib_106_battery
