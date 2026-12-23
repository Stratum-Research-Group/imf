import Mathlib.Algebra.Category.ModuleCat.Presheaf.EpiMono
import Mathlib.Algebra.Homology.DerivedCategory.DerivabilityStructureInjectives
import Mathlib.Algebra.Lie.TensorProduct
import Mathlib.Algebra.Module.Submodule.LinearMap
import Mathlib.Algebra.Order.Floor.Semifield
import Mathlib.Algebra.Order.Group.Unbundled.Abs
import Mathlib.AlgebraicGeometry.Morphisms.Preimmersion
import Mathlib.AlgebraicTopology.SingularHomology.HomotopyInvariance
import Mathlib.Analysis.Convex.Cone.Dual
import Mathlib.Analysis.Normed.Algebra.MatrixExponential
import Mathlib.Analysis.SpecialFunctions.Log.Deriv
import Mathlib.CategoryTheory.Monoidal.DayConvolution
import Mathlib.CategoryTheory.Sites.Hypercover.SheafOfTypes
import Mathlib.Combinatorics.SimpleGraph.Walk.Traversal
import Mathlib.Data.Fin.SuccPred
import Mathlib.Data.Multiset.Functor
import Mathlib.Data.Nat.Cast.Commute
import Mathlib.GroupTheory.Perm.ViaEmbedding
import Mathlib.LinearAlgebra.PiTensorProduct.Finsupp
import Mathlib.NumberTheory.ArithmeticFunction.Zeta
import Mathlib.Order.Filter.AtTopBot.Disjoint
import Mathlib.RingTheory.LocalProperties.ProjectiveDimension
import Mathlib.RingTheory.PowerSeries.Inverse
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Algebra.Valued.NormedValued
import Mathlib.Topology.ContinuousMap.ZeroAtInfty

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_141_g2_decide : ∀ {x : ℝ}, 0 < x → HasStrictDerivAt Real.log x⁻¹ x := by decide
theorem gym_calib_141_g2_norm_num : ∀ {x : ℝ}, 0 < x → HasStrictDerivAt Real.log x⁻¹ x := by norm_num
theorem gym_calib_141_g2_rfl : ∀ {x : ℝ}, 0 < x → HasStrictDerivAt Real.log x⁻¹ x := by rfl
theorem gym_calib_141_aesop : ∀ {x : ℝ}, 0 < x → HasStrictDerivAt Real.log x⁻¹ x :=
by aesop
#print axioms gym_calib_141_aesop
theorem gym_calib_141_simp_all : ∀ {x : ℝ}, 0 < x → HasStrictDerivAt Real.log x⁻¹ x :=
by simp_all
#print axioms gym_calib_141_simp_all
theorem gym_calib_141_battery : ∀ {x : ℝ}, 0 < x → HasStrictDerivAt Real.log x⁻¹ x :=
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
#print axioms gym_calib_141_battery

theorem gym_calib_142_g2_decide : ∀ {x : ℝ}, x ≠ 0 → HasStrictDerivAt Real.log x⁻¹ x := by decide
theorem gym_calib_142_g2_norm_num : ∀ {x : ℝ}, x ≠ 0 → HasStrictDerivAt Real.log x⁻¹ x := by norm_num
theorem gym_calib_142_g2_rfl : ∀ {x : ℝ}, x ≠ 0 → HasStrictDerivAt Real.log x⁻¹ x := by rfl
theorem gym_calib_142_aesop : ∀ {x : ℝ}, x ≠ 0 → HasStrictDerivAt Real.log x⁻¹ x :=
by aesop
#print axioms gym_calib_142_aesop
theorem gym_calib_142_simp_all : ∀ {x : ℝ}, x ≠ 0 → HasStrictDerivAt Real.log x⁻¹ x :=
by simp_all
#print axioms gym_calib_142_simp_all
theorem gym_calib_142_battery : ∀ {x : ℝ}, x ≠ 0 → HasStrictDerivAt Real.log x⁻¹ x :=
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
#print axioms gym_calib_142_battery

theorem gym_calib_143_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Surjective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Epi f := by decide
theorem gym_calib_143_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Surjective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Epi f := by norm_num
theorem gym_calib_143_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Surjective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Epi f := by rfl
theorem gym_calib_143_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Surjective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Epi f :=
by aesop
#print axioms gym_calib_143_aesop
theorem gym_calib_143_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Surjective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Epi f :=
by simp_all
#print axioms gym_calib_143_simp_all
theorem gym_calib_143_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Surjective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Epi f :=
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
#print axioms gym_calib_143_battery

theorem gym_calib_144_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Injective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Mono f := by decide
theorem gym_calib_144_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Injective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Mono f := by norm_num
theorem gym_calib_144_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Injective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Mono f := by rfl
theorem gym_calib_144_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Injective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Mono f :=
by aesop
#print axioms gym_calib_144_aesop
theorem gym_calib_144_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Injective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Mono f :=
by simp_all
#print axioms gym_calib_144_simp_all
theorem gym_calib_144_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} {M₁ M₂ : PresheafOfModules R} {f : M₁ ⟶ M₂}, (∀ ⦃X : Cᵒᵖ⦄, Function.Injective ⇑(CategoryTheory.ConcreteCategory.hom (f.app X))) → CategoryTheory.Mono f :=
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
#print axioms gym_calib_144_battery

theorem gym_calib_146_g2_decide : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace α] [inst_1 : TopologicalSpace β] [inst_2 : Zero β] {f g : ZeroAtInftyContinuousMap α β}, (∀ (x : α), f x = g x) → f = g := by decide
theorem gym_calib_146_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace α] [inst_1 : TopologicalSpace β] [inst_2 : Zero β] {f g : ZeroAtInftyContinuousMap α β}, (∀ (x : α), f x = g x) → f = g := by norm_num
theorem gym_calib_146_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace α] [inst_1 : TopologicalSpace β] [inst_2 : Zero β] {f g : ZeroAtInftyContinuousMap α β}, (∀ (x : α), f x = g x) → f = g := by rfl
theorem gym_calib_146_aesop : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace α] [inst_1 : TopologicalSpace β] [inst_2 : Zero β] {f g : ZeroAtInftyContinuousMap α β}, (∀ (x : α), f x = g x) → f = g :=
by aesop
#print axioms gym_calib_146_aesop
theorem gym_calib_146_simp_all : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace α] [inst_1 : TopologicalSpace β] [inst_2 : Zero β] {f g : ZeroAtInftyContinuousMap α β}, (∀ (x : α), f x = g x) → f = g :=
by simp_all
#print axioms gym_calib_146_simp_all
theorem gym_calib_146_battery : ∀ {α : Type u_1} {β : Type u_2} [inst : TopologicalSpace α] [inst_1 : TopologicalSpace β] [inst_2 : Zero β] {f g : ZeroAtInftyContinuousMap α β}, (∀ (x : α), f x = g x) → f = g :=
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
#print axioms gym_calib_146_battery

theorem gym_calib_148_g2_decide : ∀ {L : Type u_1} [inst : Field L] {Γ₀ : Type u_2} [inst_1 : LinearOrderedCommGroupWithZero Γ₀] (v : Valuation L Γ₀) [hv : v.RankOne] {x : L}, v.norm x = ↑((Valuation.RankOne.hom v) (v.restrict x)) := by decide
theorem gym_calib_148_g2_norm_num : ∀ {L : Type u_1} [inst : Field L] {Γ₀ : Type u_2} [inst_1 : LinearOrderedCommGroupWithZero Γ₀] (v : Valuation L Γ₀) [hv : v.RankOne] {x : L}, v.norm x = ↑((Valuation.RankOne.hom v) (v.restrict x)) := by norm_num
theorem gym_calib_148_g2_rfl : ∀ {L : Type u_1} [inst : Field L] {Γ₀ : Type u_2} [inst_1 : LinearOrderedCommGroupWithZero Γ₀] (v : Valuation L Γ₀) [hv : v.RankOne] {x : L}, v.norm x = ↑((Valuation.RankOne.hom v) (v.restrict x)) := by rfl
theorem gym_calib_148_aesop : ∀ {L : Type u_1} [inst : Field L] {Γ₀ : Type u_2} [inst_1 : LinearOrderedCommGroupWithZero Γ₀] (v : Valuation L Γ₀) [hv : v.RankOne] {x : L}, v.norm x = ↑((Valuation.RankOne.hom v) (v.restrict x)) :=
by aesop
#print axioms gym_calib_148_aesop
theorem gym_calib_148_simp_all : ∀ {L : Type u_1} [inst : Field L] {Γ₀ : Type u_2} [inst_1 : LinearOrderedCommGroupWithZero Γ₀] (v : Valuation L Γ₀) [hv : v.RankOne] {x : L}, v.norm x = ↑((Valuation.RankOne.hom v) (v.restrict x)) :=
by simp_all
#print axioms gym_calib_148_simp_all
theorem gym_calib_148_battery : ∀ {L : Type u_1} [inst : Field L] {Γ₀ : Type u_2} [inst_1 : LinearOrderedCommGroupWithZero Γ₀] (v : Valuation L Γ₀) [hv : v.RankOne] {x : L}, v.norm x = ↑((Valuation.RankOne.hom v) (v.restrict x)) :=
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
#print axioms gym_calib_148_battery

theorem gym_calib_149_g2_decide : ∀ {m : Type u_1} {𝔸 : Type u_2} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Ring 𝔸] [inst_3 : TopologicalSpace 𝔸] [inst_4 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → 𝔸), NormedSpace.exp (Matrix.diagonal v) = Matrix.diagonal (NormedSpace.exp v) := by decide
theorem gym_calib_149_g2_norm_num : ∀ {m : Type u_1} {𝔸 : Type u_2} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Ring 𝔸] [inst_3 : TopologicalSpace 𝔸] [inst_4 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → 𝔸), NormedSpace.exp (Matrix.diagonal v) = Matrix.diagonal (NormedSpace.exp v) := by norm_num
theorem gym_calib_149_g2_rfl : ∀ {m : Type u_1} {𝔸 : Type u_2} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Ring 𝔸] [inst_3 : TopologicalSpace 𝔸] [inst_4 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → 𝔸), NormedSpace.exp (Matrix.diagonal v) = Matrix.diagonal (NormedSpace.exp v) := by rfl
theorem gym_calib_149_aesop : ∀ {m : Type u_1} {𝔸 : Type u_2} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Ring 𝔸] [inst_3 : TopologicalSpace 𝔸] [inst_4 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → 𝔸), NormedSpace.exp (Matrix.diagonal v) = Matrix.diagonal (NormedSpace.exp v) :=
by aesop
#print axioms gym_calib_149_aesop
theorem gym_calib_149_simp_all : ∀ {m : Type u_1} {𝔸 : Type u_2} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Ring 𝔸] [inst_3 : TopologicalSpace 𝔸] [inst_4 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → 𝔸), NormedSpace.exp (Matrix.diagonal v) = Matrix.diagonal (NormedSpace.exp v) :=
by simp_all
#print axioms gym_calib_149_simp_all
theorem gym_calib_149_battery : ∀ {m : Type u_1} {𝔸 : Type u_2} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Ring 𝔸] [inst_3 : TopologicalSpace 𝔸] [inst_4 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → 𝔸), NormedSpace.exp (Matrix.diagonal v) = Matrix.diagonal (NormedSpace.exp v) :=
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
#print axioms gym_calib_149_battery

theorem gym_calib_150_g2_decide : ∀ {m : Type u_1} {n : Type u_2} {𝔸 : Type u_3} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Fintype n] [inst_3 : DecidableEq n] [inst_4 : Ring 𝔸] [inst_5 : TopologicalSpace 𝔸] [inst_6 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → Matrix n n 𝔸), NormedSpace.exp (Matrix.blockDiagonal v) = Matrix.blockDiagonal (NormedSpace.exp v) := by decide
theorem gym_calib_150_g2_norm_num : ∀ {m : Type u_1} {n : Type u_2} {𝔸 : Type u_3} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Fintype n] [inst_3 : DecidableEq n] [inst_4 : Ring 𝔸] [inst_5 : TopologicalSpace 𝔸] [inst_6 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → Matrix n n 𝔸), NormedSpace.exp (Matrix.blockDiagonal v) = Matrix.blockDiagonal (NormedSpace.exp v) := by norm_num
theorem gym_calib_150_g2_rfl : ∀ {m : Type u_1} {n : Type u_2} {𝔸 : Type u_3} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Fintype n] [inst_3 : DecidableEq n] [inst_4 : Ring 𝔸] [inst_5 : TopologicalSpace 𝔸] [inst_6 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → Matrix n n 𝔸), NormedSpace.exp (Matrix.blockDiagonal v) = Matrix.blockDiagonal (NormedSpace.exp v) := by rfl
theorem gym_calib_150_aesop : ∀ {m : Type u_1} {n : Type u_2} {𝔸 : Type u_3} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Fintype n] [inst_3 : DecidableEq n] [inst_4 : Ring 𝔸] [inst_5 : TopologicalSpace 𝔸] [inst_6 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → Matrix n n 𝔸), NormedSpace.exp (Matrix.blockDiagonal v) = Matrix.blockDiagonal (NormedSpace.exp v) :=
by aesop
#print axioms gym_calib_150_aesop
theorem gym_calib_150_simp_all : ∀ {m : Type u_1} {n : Type u_2} {𝔸 : Type u_3} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Fintype n] [inst_3 : DecidableEq n] [inst_4 : Ring 𝔸] [inst_5 : TopologicalSpace 𝔸] [inst_6 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → Matrix n n 𝔸), NormedSpace.exp (Matrix.blockDiagonal v) = Matrix.blockDiagonal (NormedSpace.exp v) :=
by simp_all
#print axioms gym_calib_150_simp_all
theorem gym_calib_150_battery : ∀ {m : Type u_1} {n : Type u_2} {𝔸 : Type u_3} [inst : Fintype m] [inst_1 : DecidableEq m] [inst_2 : Fintype n] [inst_3 : DecidableEq n] [inst_4 : Ring 𝔸] [inst_5 : TopologicalSpace 𝔸] [inst_6 : IsTopologicalRing 𝔸] [T2Space 𝔸] [Algebra ℚ 𝔸] (v : m → Matrix n n 𝔸), NormedSpace.exp (Matrix.blockDiagonal v) = Matrix.blockDiagonal (NormedSpace.exp v) :=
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
#print axioms gym_calib_150_battery

theorem gym_calib_151_g2_decide : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : CommRing R] [inst_1 : PartialOrder R] [inst_2 : TopologicalSpace R] [ClosedIciTopology R] [inst_4 : IsOrderedRing R] [inst_5 : AddCommGroup M] [inst_6 : AddCommGroup N] [inst_7 : Module R M] [inst_8 : Module R N] [inst_9 : TopologicalSpace N] {p : M →ₗ[R] N →ₗ[R] R} {s : Set M}, (∀ (x : M), Continuous ⇑(p x)) → IsClosed ↑(PointedCone.dual p s) := by decide
theorem gym_calib_151_g2_norm_num : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : CommRing R] [inst_1 : PartialOrder R] [inst_2 : TopologicalSpace R] [ClosedIciTopology R] [inst_4 : IsOrderedRing R] [inst_5 : AddCommGroup M] [inst_6 : AddCommGroup N] [inst_7 : Module R M] [inst_8 : Module R N] [inst_9 : TopologicalSpace N] {p : M →ₗ[R] N →ₗ[R] R} {s : Set M}, (∀ (x : M), Continuous ⇑(p x)) → IsClosed ↑(PointedCone.dual p s) := by norm_num
theorem gym_calib_151_g2_rfl : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : CommRing R] [inst_1 : PartialOrder R] [inst_2 : TopologicalSpace R] [ClosedIciTopology R] [inst_4 : IsOrderedRing R] [inst_5 : AddCommGroup M] [inst_6 : AddCommGroup N] [inst_7 : Module R M] [inst_8 : Module R N] [inst_9 : TopologicalSpace N] {p : M →ₗ[R] N →ₗ[R] R} {s : Set M}, (∀ (x : M), Continuous ⇑(p x)) → IsClosed ↑(PointedCone.dual p s) := by rfl
theorem gym_calib_151_aesop : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : CommRing R] [inst_1 : PartialOrder R] [inst_2 : TopologicalSpace R] [ClosedIciTopology R] [inst_4 : IsOrderedRing R] [inst_5 : AddCommGroup M] [inst_6 : AddCommGroup N] [inst_7 : Module R M] [inst_8 : Module R N] [inst_9 : TopologicalSpace N] {p : M →ₗ[R] N →ₗ[R] R} {s : Set M}, (∀ (x : M), Continuous ⇑(p x)) → IsClosed ↑(PointedCone.dual p s) :=
by aesop
#print axioms gym_calib_151_aesop
theorem gym_calib_151_simp_all : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : CommRing R] [inst_1 : PartialOrder R] [inst_2 : TopologicalSpace R] [ClosedIciTopology R] [inst_4 : IsOrderedRing R] [inst_5 : AddCommGroup M] [inst_6 : AddCommGroup N] [inst_7 : Module R M] [inst_8 : Module R N] [inst_9 : TopologicalSpace N] {p : M →ₗ[R] N →ₗ[R] R} {s : Set M}, (∀ (x : M), Continuous ⇑(p x)) → IsClosed ↑(PointedCone.dual p s) :=
by simp_all
#print axioms gym_calib_151_simp_all
theorem gym_calib_151_battery : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : CommRing R] [inst_1 : PartialOrder R] [inst_2 : TopologicalSpace R] [ClosedIciTopology R] [inst_4 : IsOrderedRing R] [inst_5 : AddCommGroup M] [inst_6 : AddCommGroup N] [inst_7 : Module R M] [inst_8 : Module R N] [inst_9 : TopologicalSpace N] {p : M →ₗ[R] N →ₗ[R] R} {s : Set M}, (∀ (x : M), Continuous ⇑(p x)) → IsClosed ↑(PointedCone.dual p s) :=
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
#print axioms gym_calib_151_battery

theorem gym_calib_153_g2_decide : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ), ⌊a / ↑n⌋₊ = ⌊a⌋₊ / n := by decide
theorem gym_calib_153_g2_norm_num : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ), ⌊a / ↑n⌋₊ = ⌊a⌋₊ / n := by norm_num
theorem gym_calib_153_g2_rfl : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ), ⌊a / ↑n⌋₊ = ⌊a⌋₊ / n := by rfl
theorem gym_calib_153_aesop : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ), ⌊a / ↑n⌋₊ = ⌊a⌋₊ / n :=
by aesop
#print axioms gym_calib_153_aesop
theorem gym_calib_153_simp_all : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ), ⌊a / ↑n⌋₊ = ⌊a⌋₊ / n :=
by simp_all
#print axioms gym_calib_153_simp_all
theorem gym_calib_153_battery : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ), ⌊a / ↑n⌋₊ = ⌊a⌋₊ / n :=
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
#print axioms gym_calib_153_battery

theorem gym_calib_154_g2_decide : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ) [inst_4 : n.AtLeastTwo], ⌊a / OfNat.ofNat n⌋₊ = ⌊a⌋₊ / OfNat.ofNat n := by decide
theorem gym_calib_154_g2_norm_num : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ) [inst_4 : n.AtLeastTwo], ⌊a / OfNat.ofNat n⌋₊ = ⌊a⌋₊ / OfNat.ofNat n := by norm_num
theorem gym_calib_154_g2_rfl : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ) [inst_4 : n.AtLeastTwo], ⌊a / OfNat.ofNat n⌋₊ = ⌊a⌋₊ / OfNat.ofNat n := by rfl
theorem gym_calib_154_aesop : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ) [inst_4 : n.AtLeastTwo], ⌊a / OfNat.ofNat n⌋₊ = ⌊a⌋₊ / OfNat.ofNat n :=
by aesop
#print axioms gym_calib_154_aesop
theorem gym_calib_154_simp_all : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ) [inst_4 : n.AtLeastTwo], ⌊a / OfNat.ofNat n⌋₊ = ⌊a⌋₊ / OfNat.ofNat n :=
by simp_all
#print axioms gym_calib_154_simp_all
theorem gym_calib_154_battery : ∀ {K : Type u_1} [inst : Semifield K] [inst_1 : LinearOrder K] [IsStrictOrderedRing K] [inst_3 : FloorSemiring K] (a : K) (n : ℕ) [inst_4 : n.AtLeastTwo], ⌊a / OfNat.ofNat n⌋₊ = ⌊a⌋₊ / OfNat.ofNat n :=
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
#print axioms gym_calib_154_battery

theorem gym_calib_152_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {V : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} V] [inst_2 : CategoryTheory.MonoidalCategory C] [inst_3 : CategoryTheory.MonoidalCategory V] {F G : CategoryTheory.Functor C V} (h h' : CategoryTheory.MonoidalCategory.DayConvolution F G), CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.DayConvolution.unit F G) ((CategoryTheory.MonoidalCategory.tensor C).whiskerLeft (h.uniqueUpToIso h').hom) = CategoryTheory.MonoidalCategory.DayConvolution.unit F G := by decide
theorem gym_calib_152_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {V : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} V] [inst_2 : CategoryTheory.MonoidalCategory C] [inst_3 : CategoryTheory.MonoidalCategory V] {F G : CategoryTheory.Functor C V} (h h' : CategoryTheory.MonoidalCategory.DayConvolution F G), CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.DayConvolution.unit F G) ((CategoryTheory.MonoidalCategory.tensor C).whiskerLeft (h.uniqueUpToIso h').hom) = CategoryTheory.MonoidalCategory.DayConvolution.unit F G := by norm_num
theorem gym_calib_152_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {V : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} V] [inst_2 : CategoryTheory.MonoidalCategory C] [inst_3 : CategoryTheory.MonoidalCategory V] {F G : CategoryTheory.Functor C V} (h h' : CategoryTheory.MonoidalCategory.DayConvolution F G), CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.DayConvolution.unit F G) ((CategoryTheory.MonoidalCategory.tensor C).whiskerLeft (h.uniqueUpToIso h').hom) = CategoryTheory.MonoidalCategory.DayConvolution.unit F G := by rfl
theorem gym_calib_152_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {V : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} V] [inst_2 : CategoryTheory.MonoidalCategory C] [inst_3 : CategoryTheory.MonoidalCategory V] {F G : CategoryTheory.Functor C V} (h h' : CategoryTheory.MonoidalCategory.DayConvolution F G), CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.DayConvolution.unit F G) ((CategoryTheory.MonoidalCategory.tensor C).whiskerLeft (h.uniqueUpToIso h').hom) = CategoryTheory.MonoidalCategory.DayConvolution.unit F G :=
by aesop
#print axioms gym_calib_152_aesop
theorem gym_calib_152_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {V : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} V] [inst_2 : CategoryTheory.MonoidalCategory C] [inst_3 : CategoryTheory.MonoidalCategory V] {F G : CategoryTheory.Functor C V} (h h' : CategoryTheory.MonoidalCategory.DayConvolution F G), CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.DayConvolution.unit F G) ((CategoryTheory.MonoidalCategory.tensor C).whiskerLeft (h.uniqueUpToIso h').hom) = CategoryTheory.MonoidalCategory.DayConvolution.unit F G :=
by simp_all
#print axioms gym_calib_152_simp_all
theorem gym_calib_152_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {V : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} V] [inst_2 : CategoryTheory.MonoidalCategory C] [inst_3 : CategoryTheory.MonoidalCategory V] {F G : CategoryTheory.Functor C V} (h h' : CategoryTheory.MonoidalCategory.DayConvolution F G), CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.DayConvolution.unit F G) ((CategoryTheory.MonoidalCategory.tensor C).whiskerLeft (h.uniqueUpToIso h').hom) = CategoryTheory.MonoidalCategory.DayConvolution.unit F G :=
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
#print axioms gym_calib_152_battery

theorem gym_calib_155_g2_decide : ∀ {α : Type u_1}, Pure.pure = Singleton.singleton := by decide
theorem gym_calib_155_g2_norm_num : ∀ {α : Type u_1}, Pure.pure = Singleton.singleton := by norm_num
theorem gym_calib_155_g2_rfl : ∀ {α : Type u_1}, Pure.pure = Singleton.singleton := by rfl
theorem gym_calib_155_aesop : ∀ {α : Type u_1}, Pure.pure = Singleton.singleton :=
by aesop
#print axioms gym_calib_155_aesop
theorem gym_calib_155_simp_all : ∀ {α : Type u_1}, Pure.pure = Singleton.singleton :=
by simp_all
#print axioms gym_calib_155_simp_all
theorem gym_calib_155_battery : ∀ {α : Type u_1}, Pure.pure = Singleton.singleton :=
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
#print axioms gym_calib_155_battery

theorem gym_calib_158_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] [CategoryTheory.EnoughInjectives C] (K : CochainComplex.Plus C) (n : ℤ) [K.obj.IsStrictlyGE n], ∃ L, ∃ (_ : L.obj.IsStrictlyGE n), ∃ i, CochainComplex.Plus.quasiIso C i := by decide
theorem gym_calib_158_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] [CategoryTheory.EnoughInjectives C] (K : CochainComplex.Plus C) (n : ℤ) [K.obj.IsStrictlyGE n], ∃ L, ∃ (_ : L.obj.IsStrictlyGE n), ∃ i, CochainComplex.Plus.quasiIso C i := by norm_num
theorem gym_calib_158_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] [CategoryTheory.EnoughInjectives C] (K : CochainComplex.Plus C) (n : ℤ) [K.obj.IsStrictlyGE n], ∃ L, ∃ (_ : L.obj.IsStrictlyGE n), ∃ i, CochainComplex.Plus.quasiIso C i := by rfl
theorem gym_calib_158_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] [CategoryTheory.EnoughInjectives C] (K : CochainComplex.Plus C) (n : ℤ) [K.obj.IsStrictlyGE n], ∃ L, ∃ (_ : L.obj.IsStrictlyGE n), ∃ i, CochainComplex.Plus.quasiIso C i :=
by aesop
#print axioms gym_calib_158_aesop
theorem gym_calib_158_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] [CategoryTheory.EnoughInjectives C] (K : CochainComplex.Plus C) (n : ℤ) [K.obj.IsStrictlyGE n], ∃ L, ∃ (_ : L.obj.IsStrictlyGE n), ∃ i, CochainComplex.Plus.quasiIso C i :=
by simp_all
#print axioms gym_calib_158_simp_all
theorem gym_calib_158_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Abelian C] [CategoryTheory.EnoughInjectives C] (K : CochainComplex.Plus C) (n : ℤ) [K.obj.IsStrictlyGE n], ∃ L, ∃ (_ : L.obj.IsStrictlyGE n), ∃ i, CochainComplex.Plus.quasiIso C i :=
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
#print axioms gym_calib_158_battery

theorem gym_calib_160_g2_decide : ∀ {n : ℕ} {x : Fin (n + 1)}, (∃ y, y.succ = x) ↔ x ≠ 0 := by decide
theorem gym_calib_160_g2_norm_num : ∀ {n : ℕ} {x : Fin (n + 1)}, (∃ y, y.succ = x) ↔ x ≠ 0 := by norm_num
theorem gym_calib_160_g2_rfl : ∀ {n : ℕ} {x : Fin (n + 1)}, (∃ y, y.succ = x) ↔ x ≠ 0 := by rfl
theorem gym_calib_160_aesop : ∀ {n : ℕ} {x : Fin (n + 1)}, (∃ y, y.succ = x) ↔ x ≠ 0 :=
by aesop
#print axioms gym_calib_160_aesop
theorem gym_calib_160_simp_all : ∀ {n : ℕ} {x : Fin (n + 1)}, (∃ y, y.succ = x) ↔ x ≠ 0 :=
by simp_all
#print axioms gym_calib_160_simp_all
theorem gym_calib_160_battery : ∀ {n : ℕ} {x : Fin (n + 1)}, (∃ y, y.succ = x) ↔ x ≠ 0 :=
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
#print axioms gym_calib_160_battery

theorem gym_calib_162_g2_decide : ∀ {α : Type u_1} [inst : AddMonoidWithOne α] (n : ℕ), AddCommute (↑n) 1 := by decide
theorem gym_calib_162_g2_norm_num : ∀ {α : Type u_1} [inst : AddMonoidWithOne α] (n : ℕ), AddCommute (↑n) 1 := by norm_num
theorem gym_calib_162_g2_rfl : ∀ {α : Type u_1} [inst : AddMonoidWithOne α] (n : ℕ), AddCommute (↑n) 1 := by rfl
theorem gym_calib_162_aesop : ∀ {α : Type u_1} [inst : AddMonoidWithOne α] (n : ℕ), AddCommute (↑n) 1 :=
by aesop
#print axioms gym_calib_162_aesop
theorem gym_calib_162_simp_all : ∀ {α : Type u_1} [inst : AddMonoidWithOne α] (n : ℕ), AddCommute (↑n) 1 :=
by simp_all
#print axioms gym_calib_162_simp_all
theorem gym_calib_162_battery : ∀ {α : Type u_1} [inst : AddMonoidWithOne α] (n : ℕ), AddCommute (↑n) 1 :=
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
#print axioms gym_calib_162_battery

theorem gym_calib_163_g2_decide : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (a : R) (φ : PowerSeries R), (PowerSeries.coeff n) (PowerSeries.inv.aux a φ) = if n = 0 then a else -a * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (PowerSeries.inv.aux a φ) else 0 := by decide
theorem gym_calib_163_g2_norm_num : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (a : R) (φ : PowerSeries R), (PowerSeries.coeff n) (PowerSeries.inv.aux a φ) = if n = 0 then a else -a * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (PowerSeries.inv.aux a φ) else 0 := by norm_num
theorem gym_calib_163_g2_rfl : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (a : R) (φ : PowerSeries R), (PowerSeries.coeff n) (PowerSeries.inv.aux a φ) = if n = 0 then a else -a * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (PowerSeries.inv.aux a φ) else 0 := by rfl
theorem gym_calib_163_aesop : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (a : R) (φ : PowerSeries R), (PowerSeries.coeff n) (PowerSeries.inv.aux a φ) = if n = 0 then a else -a * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (PowerSeries.inv.aux a φ) else 0 :=
by aesop
#print axioms gym_calib_163_aesop
theorem gym_calib_163_simp_all : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (a : R) (φ : PowerSeries R), (PowerSeries.coeff n) (PowerSeries.inv.aux a φ) = if n = 0 then a else -a * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (PowerSeries.inv.aux a φ) else 0 :=
by simp_all
#print axioms gym_calib_163_simp_all
theorem gym_calib_163_battery : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (a : R) (φ : PowerSeries R), (PowerSeries.coeff n) (PowerSeries.inv.aux a φ) = if n = 0 then a else -a * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (PowerSeries.inv.aux a φ) else 0 :=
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
#print axioms gym_calib_163_battery

theorem gym_calib_164_g2_decide : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (φ : PowerSeries R) (u : Rˣ), (PowerSeries.coeff n) (φ.invOfUnit u) = if n = 0 then ↑u⁻¹ else -↑u⁻¹ * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (φ.invOfUnit u) else 0 := by decide
theorem gym_calib_164_g2_norm_num : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (φ : PowerSeries R) (u : Rˣ), (PowerSeries.coeff n) (φ.invOfUnit u) = if n = 0 then ↑u⁻¹ else -↑u⁻¹ * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (φ.invOfUnit u) else 0 := by norm_num
theorem gym_calib_164_g2_rfl : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (φ : PowerSeries R) (u : Rˣ), (PowerSeries.coeff n) (φ.invOfUnit u) = if n = 0 then ↑u⁻¹ else -↑u⁻¹ * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (φ.invOfUnit u) else 0 := by rfl
theorem gym_calib_164_aesop : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (φ : PowerSeries R) (u : Rˣ), (PowerSeries.coeff n) (φ.invOfUnit u) = if n = 0 then ↑u⁻¹ else -↑u⁻¹ * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (φ.invOfUnit u) else 0 :=
by aesop
#print axioms gym_calib_164_aesop
theorem gym_calib_164_simp_all : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (φ : PowerSeries R) (u : Rˣ), (PowerSeries.coeff n) (φ.invOfUnit u) = if n = 0 then ↑u⁻¹ else -↑u⁻¹ * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (φ.invOfUnit u) else 0 :=
by simp_all
#print axioms gym_calib_164_simp_all
theorem gym_calib_164_battery : ∀ {R : Type u_1} [inst : Ring R] (n : ℕ) (φ : PowerSeries R) (u : Rˣ), (PowerSeries.coeff n) (φ.invOfUnit u) = if n = 0 then ↑u⁻¹ else -↑u⁻¹ * ∑ x ∈ Finset.HasAntidiagonal.antidiagonal n, if x.2 < n then (PowerSeries.coeff x.1) φ * (PowerSeries.coeff x.2) (φ.invOfUnit u) else 0 :=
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
#print axioms gym_calib_164_battery

theorem gym_calib_159_g2_decide : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β) (x : α), (e.viaEmbedding ι) (ι x) = ι (e x) := by decide
theorem gym_calib_159_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β) (x : α), (e.viaEmbedding ι) (ι x) = ι (e x) := by norm_num
theorem gym_calib_159_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β) (x : α), (e.viaEmbedding ι) (ι x) = ι (e x) := by rfl
theorem gym_calib_159_aesop : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β) (x : α), (e.viaEmbedding ι) (ι x) = ι (e x) :=
by aesop
#print axioms gym_calib_159_aesop
theorem gym_calib_159_simp_all : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β) (x : α), (e.viaEmbedding ι) (ι x) = ι (e x) :=
by simp_all
#print axioms gym_calib_159_simp_all
theorem gym_calib_159_battery : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β) (x : α), (e.viaEmbedding ι) (ι x) = ι (e x) :=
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
#print axioms gym_calib_159_battery

theorem gym_calib_160_g2_decide : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β), ∀ x ∉ Set.range ⇑ι, (e.viaEmbedding ι) x = x := by decide
theorem gym_calib_160_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β), ∀ x ∉ Set.range ⇑ι, (e.viaEmbedding ι) x = x := by norm_num
theorem gym_calib_160_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β), ∀ x ∉ Set.range ⇑ι, (e.viaEmbedding ι) x = x := by rfl
theorem gym_calib_160_aesop : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β), ∀ x ∉ Set.range ⇑ι, (e.viaEmbedding ι) x = x :=
by aesop
#print axioms gym_calib_160_aesop
theorem gym_calib_160_simp_all : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β), ∀ x ∉ Set.range ⇑ι, (e.viaEmbedding ι) x = x :=
by simp_all
#print axioms gym_calib_160_simp_all
theorem gym_calib_160_battery : ∀ {α : Type u_1} {β : Type u_2} (e : Equiv.Perm α) (ι : α ↪ β), ∀ x ∉ Set.range ⇑ι, (e.viaEmbedding ι) x = x :=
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
#print axioms gym_calib_160_battery
