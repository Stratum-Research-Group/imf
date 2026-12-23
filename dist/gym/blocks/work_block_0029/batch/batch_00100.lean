import Mathlib.Algebra.Group.Semiconj.Defs
import Mathlib.Algebra.Group.Submonoid.Membership
import Mathlib.Algebra.Homology.DerivedCategory.KProjective
import Mathlib.Algebra.Module.Presentation.Cokernel
import Mathlib.Algebra.Polynomial.HasseDeriv
import Mathlib.Algebra.Star.Basic
import Mathlib.AlgebraicGeometry.ProjectiveSpectrum.Scheme
import Mathlib.Analysis.Calculus.FDeriv.Norm
import Mathlib.Analysis.Convex.PathConnected
import Mathlib.Analysis.InnerProductSpace.MulOpposite
import Mathlib.Analysis.SpecialFunctions.ContinuousFunctionalCalculus.ExpLog.Basic
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Meromorphic
import Mathlib.CategoryTheory.Comma.Over.OverClass
import Mathlib.CategoryTheory.Sites.PreservesLocallyBijective
import Mathlib.Data.Fintype.Card
import Mathlib.Data.ZMod.Basic
import Mathlib.LinearAlgebra.PerfectPairing.Basic
import Mathlib.NumberTheory.Height.Projectivization
import Mathlib.Order.Monotone.Extension
import Mathlib.RingTheory.Henselian
import Mathlib.RingTheory.RamificationInertia.Basic
import Mathlib.RingTheory.Valuation.DiscreteValuativeRel
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Connected.PathConnected
import Mathlib.Topology.Constructions
import Mathlib.Topology.Maps.Strict.Module

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5 u_6 u_7 u_8

theorem gym_calib_107_g2_decide : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) := by decide
theorem gym_calib_107_g2_norm_num : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) := by norm_num
theorem gym_calib_107_g2_rfl : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) := by rfl
theorem gym_calib_107_aesop : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) :=
by aesop
#print axioms gym_calib_107_aesop
theorem gym_calib_107_simp_all : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) :=
by simp_all
#print axioms gym_calib_107_simp_all
theorem gym_calib_107_battery : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) :=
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
#print axioms gym_calib_107_battery

theorem gym_calib_108_g2_decide : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA] [H.IsCocontinuous J K] [CategoryTheory.Presheaf.IsLocallyInjective K f], CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f) := by decide
theorem gym_calib_108_g2_norm_num : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA] [H.IsCocontinuous J K] [CategoryTheory.Presheaf.IsLocallyInjective K f], CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f) := by norm_num
theorem gym_calib_108_g2_rfl : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA] [H.IsCocontinuous J K] [CategoryTheory.Presheaf.IsLocallyInjective K f], CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f) := by rfl
theorem gym_calib_108_aesop : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA] [H.IsCocontinuous J K] [CategoryTheory.Presheaf.IsLocallyInjective K f], CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f) :=
by aesop
#print axioms gym_calib_108_aesop
theorem gym_calib_108_simp_all : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA] [H.IsCocontinuous J K] [CategoryTheory.Presheaf.IsLocallyInjective K f], CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f) :=
by simp_all
#print axioms gym_calib_108_simp_all
theorem gym_calib_108_battery : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA] [H.IsCocontinuous J K] [CategoryTheory.Presheaf.IsLocallyInjective K f], CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f) :=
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
#print axioms gym_calib_108_battery

theorem gym_calib_103_g2_decide : ∀ {α : Type u_1} {p : α → Prop} (s : Finset α) (H : ∀ (x : α), x ∈ s ↔ p x), Fintype.card { x // p x } = s.card := by decide
theorem gym_calib_103_g2_norm_num : ∀ {α : Type u_1} {p : α → Prop} (s : Finset α) (H : ∀ (x : α), x ∈ s ↔ p x), Fintype.card { x // p x } = s.card := by norm_num
theorem gym_calib_103_g2_rfl : ∀ {α : Type u_1} {p : α → Prop} (s : Finset α) (H : ∀ (x : α), x ∈ s ↔ p x), Fintype.card { x // p x } = s.card := by rfl
theorem gym_calib_103_aesop : ∀ {α : Type u_1} {p : α → Prop} (s : Finset α) (H : ∀ (x : α), x ∈ s ↔ p x), Fintype.card { x // p x } = s.card :=
by aesop
#print axioms gym_calib_103_aesop
theorem gym_calib_103_simp_all : ∀ {α : Type u_1} {p : α → Prop} (s : Finset α) (H : ∀ (x : α), x ∈ s ↔ p x), Fintype.card { x // p x } = s.card :=
by simp_all
#print axioms gym_calib_103_simp_all
theorem gym_calib_103_battery : ∀ {α : Type u_1} {p : α → Prop} (s : Finset α) (H : ∀ (x : α), x ∈ s ↔ p x), Fintype.card { x // p x } = s.card :=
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
#print axioms gym_calib_103_battery

theorem gym_calib_107_g2_decide : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup N] [inst_2 : CommRing R] [inst_3 : Module R M] [inst_4 : Module R N] {p : M →ₗ[R] N →ₗ[R] R}, p.IsPerfPair → p.flip.IsPerfPair := by decide
theorem gym_calib_107_g2_norm_num : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup N] [inst_2 : CommRing R] [inst_3 : Module R M] [inst_4 : Module R N] {p : M →ₗ[R] N →ₗ[R] R}, p.IsPerfPair → p.flip.IsPerfPair := by norm_num
theorem gym_calib_107_g2_rfl : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup N] [inst_2 : CommRing R] [inst_3 : Module R M] [inst_4 : Module R N] {p : M →ₗ[R] N →ₗ[R] R}, p.IsPerfPair → p.flip.IsPerfPair := by rfl
theorem gym_calib_107_aesop : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup N] [inst_2 : CommRing R] [inst_3 : Module R M] [inst_4 : Module R N] {p : M →ₗ[R] N →ₗ[R] R}, p.IsPerfPair → p.flip.IsPerfPair :=
by aesop
#print axioms gym_calib_107_aesop
theorem gym_calib_107_simp_all : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup N] [inst_2 : CommRing R] [inst_3 : Module R M] [inst_4 : Module R N] {p : M →ₗ[R] N →ₗ[R] R}, p.IsPerfPair → p.flip.IsPerfPair :=
by simp_all
#print axioms gym_calib_107_simp_all
theorem gym_calib_107_battery : ∀ {R : Type u_1} {M : Type u_2} {N : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup N] [inst_2 : CommRing R] [inst_3 : Module R M] [inst_4 : Module R N] {p : M →ₗ[R] N →ₗ[R] R}, p.IsPerfPair → p.flip.IsPerfPair :=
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
#print axioms gym_calib_107_battery

theorem gym_calib_109_g2_decide : ∀ {𝕜 : Type u_1} {α : Type u_2} [inst : RCLike 𝕜] [inst_1 : TopologicalSpace α] [inst_2 : CompactSpace α] (f : C(α, 𝕜)), NormedSpace.exp f = { toFun := NormedSpace.exp ∘ ⇑f, continuous_toFun := ⋯ } := by decide
theorem gym_calib_109_g2_norm_num : ∀ {𝕜 : Type u_1} {α : Type u_2} [inst : RCLike 𝕜] [inst_1 : TopologicalSpace α] [inst_2 : CompactSpace α] (f : C(α, 𝕜)), NormedSpace.exp f = { toFun := NormedSpace.exp ∘ ⇑f, continuous_toFun := ⋯ } := by norm_num
theorem gym_calib_109_g2_rfl : ∀ {𝕜 : Type u_1} {α : Type u_2} [inst : RCLike 𝕜] [inst_1 : TopologicalSpace α] [inst_2 : CompactSpace α] (f : C(α, 𝕜)), NormedSpace.exp f = { toFun := NormedSpace.exp ∘ ⇑f, continuous_toFun := ⋯ } := by rfl
theorem gym_calib_109_aesop : ∀ {𝕜 : Type u_1} {α : Type u_2} [inst : RCLike 𝕜] [inst_1 : TopologicalSpace α] [inst_2 : CompactSpace α] (f : C(α, 𝕜)), NormedSpace.exp f = { toFun := NormedSpace.exp ∘ ⇑f, continuous_toFun := ⋯ } :=
by aesop
#print axioms gym_calib_109_aesop
theorem gym_calib_109_simp_all : ∀ {𝕜 : Type u_1} {α : Type u_2} [inst : RCLike 𝕜] [inst_1 : TopologicalSpace α] [inst_2 : CompactSpace α] (f : C(α, 𝕜)), NormedSpace.exp f = { toFun := NormedSpace.exp ∘ ⇑f, continuous_toFun := ⋯ } :=
by simp_all
#print axioms gym_calib_109_simp_all
theorem gym_calib_109_battery : ∀ {𝕜 : Type u_1} {α : Type u_2} [inst : RCLike 𝕜] [inst_1 : TopologicalSpace α] [inst_2 : CompactSpace α] (f : C(α, 𝕜)), NormedSpace.exp f = { toFun := NormedSpace.exp ∘ ⇑f, continuous_toFun := ⋯ } :=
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
#print axioms gym_calib_109_battery

theorem gym_calib_113_g2_decide : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val < n := by decide
theorem gym_calib_113_g2_norm_num : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val < n := by norm_num
theorem gym_calib_113_g2_rfl : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val < n := by rfl
theorem gym_calib_113_aesop : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val < n :=
by aesop
#print axioms gym_calib_113_aesop
theorem gym_calib_113_simp_all : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val < n :=
by simp_all
#print axioms gym_calib_113_simp_all
theorem gym_calib_113_battery : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val < n :=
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
#print axioms gym_calib_113_battery

theorem gym_calib_114_g2_decide : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val ≤ n := by decide
theorem gym_calib_114_g2_norm_num : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val ≤ n := by norm_num
theorem gym_calib_114_g2_rfl : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val ≤ n := by rfl
theorem gym_calib_114_aesop : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val ≤ n :=
by aesop
#print axioms gym_calib_114_aesop
theorem gym_calib_114_simp_all : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val ≤ n :=
by simp_all
#print axioms gym_calib_114_simp_all
theorem gym_calib_114_battery : ∀ {n : ℕ} [NeZero n] (a : ZMod n), a.val ≤ n :=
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
#print axioms gym_calib_114_battery

theorem gym_calib_115_g2_decide : ∀ {A : Type u_6} [inst : Ring A] {M₁ : Type u_4} {M₂ : Type u_5} [inst_1 : AddCommGroup M₁] [inst_2 : Module A M₁] [inst_3 : AddCommGroup M₂] [inst_4 : Module A M₂] (pres₂ : Module.Presentation A M₂) {f : M₁ →ₗ[A] M₂} {ι : Type u_1} {g₁ : ι → M₁} (data : pres₂.CokernelData f g₁), Submodule.span A (Set.range g₁) = ⊤ → (pres₂.cokernelSolution data).IsPresentation := by decide
theorem gym_calib_115_g2_norm_num : ∀ {A : Type u_6} [inst : Ring A] {M₁ : Type u_4} {M₂ : Type u_5} [inst_1 : AddCommGroup M₁] [inst_2 : Module A M₁] [inst_3 : AddCommGroup M₂] [inst_4 : Module A M₂] (pres₂ : Module.Presentation A M₂) {f : M₁ →ₗ[A] M₂} {ι : Type u_1} {g₁ : ι → M₁} (data : pres₂.CokernelData f g₁), Submodule.span A (Set.range g₁) = ⊤ → (pres₂.cokernelSolution data).IsPresentation := by norm_num
theorem gym_calib_115_g2_rfl : ∀ {A : Type u_6} [inst : Ring A] {M₁ : Type u_4} {M₂ : Type u_5} [inst_1 : AddCommGroup M₁] [inst_2 : Module A M₁] [inst_3 : AddCommGroup M₂] [inst_4 : Module A M₂] (pres₂ : Module.Presentation A M₂) {f : M₁ →ₗ[A] M₂} {ι : Type u_1} {g₁ : ι → M₁} (data : pres₂.CokernelData f g₁), Submodule.span A (Set.range g₁) = ⊤ → (pres₂.cokernelSolution data).IsPresentation := by rfl
theorem gym_calib_115_aesop : ∀ {A : Type u_6} [inst : Ring A] {M₁ : Type u_4} {M₂ : Type u_5} [inst_1 : AddCommGroup M₁] [inst_2 : Module A M₁] [inst_3 : AddCommGroup M₂] [inst_4 : Module A M₂] (pres₂ : Module.Presentation A M₂) {f : M₁ →ₗ[A] M₂} {ι : Type u_1} {g₁ : ι → M₁} (data : pres₂.CokernelData f g₁), Submodule.span A (Set.range g₁) = ⊤ → (pres₂.cokernelSolution data).IsPresentation :=
by aesop
#print axioms gym_calib_115_aesop
theorem gym_calib_115_simp_all : ∀ {A : Type u_6} [inst : Ring A] {M₁ : Type u_4} {M₂ : Type u_5} [inst_1 : AddCommGroup M₁] [inst_2 : Module A M₁] [inst_3 : AddCommGroup M₂] [inst_4 : Module A M₂] (pres₂ : Module.Presentation A M₂) {f : M₁ →ₗ[A] M₂} {ι : Type u_1} {g₁ : ι → M₁} (data : pres₂.CokernelData f g₁), Submodule.span A (Set.range g₁) = ⊤ → (pres₂.cokernelSolution data).IsPresentation :=
by simp_all
#print axioms gym_calib_115_simp_all
theorem gym_calib_115_battery : ∀ {A : Type u_6} [inst : Ring A] {M₁ : Type u_4} {M₂ : Type u_5} [inst_1 : AddCommGroup M₁] [inst_2 : Module A M₁] [inst_3 : AddCommGroup M₂] [inst_4 : Module A M₂] (pres₂ : Module.Presentation A M₂) {f : M₁ →ₗ[A] M₂} {ι : Type u_1} {g₁ : ι → M₁} (data : pres₂.CokernelData f g₁), Submodule.span A (Set.range g₁) = ⊤ → (pres₂.cokernelSolution data).IsPresentation :=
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
#print axioms gym_calib_115_battery

theorem gym_calib_116_g2_decide : ∀ {X : Type u_1} [inst : TopologicalSpace X] (x : X), Joined x x := by decide
theorem gym_calib_116_g2_norm_num : ∀ {X : Type u_1} [inst : TopologicalSpace X] (x : X), Joined x x := by norm_num
theorem gym_calib_116_g2_rfl : ∀ {X : Type u_1} [inst : TopologicalSpace X] (x : X), Joined x x := by rfl
theorem gym_calib_116_aesop : ∀ {X : Type u_1} [inst : TopologicalSpace X] (x : X), Joined x x :=
by aesop
#print axioms gym_calib_116_aesop
theorem gym_calib_116_simp_all : ∀ {X : Type u_1} [inst : TopologicalSpace X] (x : X), Joined x x :=
by simp_all
#print axioms gym_calib_116_simp_all
theorem gym_calib_116_battery : ∀ {X : Type u_1} [inst : TopologicalSpace X] (x : X), Joined x x :=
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
#print axioms gym_calib_116_battery

theorem gym_calib_117_g2_decide : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x y : X}, Joined x y → Joined y x := by decide
theorem gym_calib_117_g2_norm_num : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x y : X}, Joined x y → Joined y x := by norm_num
theorem gym_calib_117_g2_rfl : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x y : X}, Joined x y → Joined y x := by rfl
theorem gym_calib_117_aesop : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x y : X}, Joined x y → Joined y x :=
by aesop
#print axioms gym_calib_117_aesop
theorem gym_calib_117_simp_all : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x y : X}, Joined x y → Joined y x :=
by simp_all
#print axioms gym_calib_117_simp_all
theorem gym_calib_117_battery : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x y : X}, Joined x y → Joined y x :=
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
#print axioms gym_calib_117_battery

theorem gym_calib_112_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass Y S] [CategoryTheory.HomIsOver f S], CategoryTheory.CategoryStruct.comp f (Y ↘ S) = X ↘ S := by decide
theorem gym_calib_112_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass Y S] [CategoryTheory.HomIsOver f S], CategoryTheory.CategoryStruct.comp f (Y ↘ S) = X ↘ S := by norm_num
theorem gym_calib_112_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass Y S] [CategoryTheory.HomIsOver f S], CategoryTheory.CategoryStruct.comp f (Y ↘ S) = X ↘ S := by rfl
theorem gym_calib_112_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass Y S] [CategoryTheory.HomIsOver f S], CategoryTheory.CategoryStruct.comp f (Y ↘ S) = X ↘ S :=
by aesop
#print axioms gym_calib_112_aesop
theorem gym_calib_112_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass Y S] [CategoryTheory.HomIsOver f S], CategoryTheory.CategoryStruct.comp f (Y ↘ S) = X ↘ S :=
by simp_all
#print axioms gym_calib_112_simp_all
theorem gym_calib_112_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass Y S] [CategoryTheory.HomIsOver f S], CategoryTheory.CategoryStruct.comp f (Y ↘ S) = X ↘ S :=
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
#print axioms gym_calib_112_battery

theorem gym_calib_113_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S S' : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass X S'] [inst_3 : CategoryTheory.OverClass Y S] [inst_4 : CategoryTheory.OverClass Y S'] [inst_5 : CategoryTheory.OverClass S S'] [CategoryTheory.IsOverTower X S S'] [CategoryTheory.IsOverTower Y S S'] [CategoryTheory.HomIsOver f S], CategoryTheory.HomIsOver f S' := by decide
theorem gym_calib_113_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S S' : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass X S'] [inst_3 : CategoryTheory.OverClass Y S] [inst_4 : CategoryTheory.OverClass Y S'] [inst_5 : CategoryTheory.OverClass S S'] [CategoryTheory.IsOverTower X S S'] [CategoryTheory.IsOverTower Y S S'] [CategoryTheory.HomIsOver f S], CategoryTheory.HomIsOver f S' := by norm_num
theorem gym_calib_113_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S S' : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass X S'] [inst_3 : CategoryTheory.OverClass Y S] [inst_4 : CategoryTheory.OverClass Y S'] [inst_5 : CategoryTheory.OverClass S S'] [CategoryTheory.IsOverTower X S S'] [CategoryTheory.IsOverTower Y S S'] [CategoryTheory.HomIsOver f S], CategoryTheory.HomIsOver f S' := by rfl
theorem gym_calib_113_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S S' : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass X S'] [inst_3 : CategoryTheory.OverClass Y S] [inst_4 : CategoryTheory.OverClass Y S'] [inst_5 : CategoryTheory.OverClass S S'] [CategoryTheory.IsOverTower X S S'] [CategoryTheory.IsOverTower Y S S'] [CategoryTheory.HomIsOver f S], CategoryTheory.HomIsOver f S' :=
by aesop
#print axioms gym_calib_113_aesop
theorem gym_calib_113_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S S' : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass X S'] [inst_3 : CategoryTheory.OverClass Y S] [inst_4 : CategoryTheory.OverClass Y S'] [inst_5 : CategoryTheory.OverClass S S'] [CategoryTheory.IsOverTower X S S'] [CategoryTheory.IsOverTower Y S S'] [CategoryTheory.HomIsOver f S], CategoryTheory.HomIsOver f S' :=
by simp_all
#print axioms gym_calib_113_simp_all
theorem gym_calib_113_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f : X ⟶ Y) (S S' : C) [inst_1 : CategoryTheory.OverClass X S] [inst_2 : CategoryTheory.OverClass X S'] [inst_3 : CategoryTheory.OverClass Y S] [inst_4 : CategoryTheory.OverClass Y S'] [inst_5 : CategoryTheory.OverClass S S'] [CategoryTheory.IsOverTower X S S'] [CategoryTheory.IsOverTower Y S S'] [CategoryTheory.HomIsOver f S], CategoryTheory.HomIsOver f S' :=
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
#print axioms gym_calib_113_battery

theorem gym_calib_114_g2_decide : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Sort u_2} [Nonempty ι] {S : ι → Submonoid M}, Directed (fun x1 x2 => x1 ≤ x2) S → ∀ {x : M}, x ∈ ⨆ i, S i ↔ ∃ i, x ∈ S i := by decide
theorem gym_calib_114_g2_norm_num : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Sort u_2} [Nonempty ι] {S : ι → Submonoid M}, Directed (fun x1 x2 => x1 ≤ x2) S → ∀ {x : M}, x ∈ ⨆ i, S i ↔ ∃ i, x ∈ S i := by norm_num
theorem gym_calib_114_g2_rfl : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Sort u_2} [Nonempty ι] {S : ι → Submonoid M}, Directed (fun x1 x2 => x1 ≤ x2) S → ∀ {x : M}, x ∈ ⨆ i, S i ↔ ∃ i, x ∈ S i := by rfl
theorem gym_calib_114_aesop : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Sort u_2} [Nonempty ι] {S : ι → Submonoid M}, Directed (fun x1 x2 => x1 ≤ x2) S → ∀ {x : M}, x ∈ ⨆ i, S i ↔ ∃ i, x ∈ S i :=
by aesop
#print axioms gym_calib_114_aesop
theorem gym_calib_114_simp_all : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Sort u_2} [Nonempty ι] {S : ι → Submonoid M}, Directed (fun x1 x2 => x1 ≤ x2) S → ∀ {x : M}, x ∈ ⨆ i, S i ↔ ∃ i, x ∈ S i :=
by simp_all
#print axioms gym_calib_114_simp_all
theorem gym_calib_114_battery : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Sort u_2} [Nonempty ι] {S : ι → Submonoid M}, Directed (fun x1 x2 => x1 ≤ x2) S → ∀ {x : M}, x ∈ ⨆ i, S i ↔ ∃ i, x ∈ S i :=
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
#print axioms gym_calib_114_battery

theorem gym_calib_115_g2_decide : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Type u_2} {p : ι → Prop}, (∃ i, p i) → ∀ {S : ι → Submonoid M}, DirectedOn (Function.onFun (fun x1 x2 => x1 ≤ x2) S) {i | p i} → ∀ {x : M}, x ∈ ⨆ i, ⨆ (_ : p i), S i ↔ ∃ i, p i ∧ x ∈ S i := by decide
theorem gym_calib_115_g2_norm_num : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Type u_2} {p : ι → Prop}, (∃ i, p i) → ∀ {S : ι → Submonoid M}, DirectedOn (Function.onFun (fun x1 x2 => x1 ≤ x2) S) {i | p i} → ∀ {x : M}, x ∈ ⨆ i, ⨆ (_ : p i), S i ↔ ∃ i, p i ∧ x ∈ S i := by norm_num
theorem gym_calib_115_g2_rfl : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Type u_2} {p : ι → Prop}, (∃ i, p i) → ∀ {S : ι → Submonoid M}, DirectedOn (Function.onFun (fun x1 x2 => x1 ≤ x2) S) {i | p i} → ∀ {x : M}, x ∈ ⨆ i, ⨆ (_ : p i), S i ↔ ∃ i, p i ∧ x ∈ S i := by rfl
theorem gym_calib_115_aesop : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Type u_2} {p : ι → Prop}, (∃ i, p i) → ∀ {S : ι → Submonoid M}, DirectedOn (Function.onFun (fun x1 x2 => x1 ≤ x2) S) {i | p i} → ∀ {x : M}, x ∈ ⨆ i, ⨆ (_ : p i), S i ↔ ∃ i, p i ∧ x ∈ S i :=
by aesop
#print axioms gym_calib_115_aesop
theorem gym_calib_115_simp_all : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Type u_2} {p : ι → Prop}, (∃ i, p i) → ∀ {S : ι → Submonoid M}, DirectedOn (Function.onFun (fun x1 x2 => x1 ≤ x2) S) {i | p i} → ∀ {x : M}, x ∈ ⨆ i, ⨆ (_ : p i), S i ↔ ∃ i, p i ∧ x ∈ S i :=
by simp_all
#print axioms gym_calib_115_simp_all
theorem gym_calib_115_battery : ∀ {M : Type u_1} [inst : MulOneClass M] {ι : Type u_2} {p : ι → Prop}, (∃ i, p i) → ∀ {S : ι → Submonoid M}, DirectedOn (Function.onFun (fun x1 x2 => x1 ≤ x2) S) {i | p i} → ∀ {x : M}, x ∈ ⨆ i, ⨆ (_ : p i), S i ↔ ∃ i, p i ∧ x ∈ S i :=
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
#print axioms gym_calib_115_battery

theorem gym_calib_116_g2_decide : ∀ {R : Type u_1} {S : Type u_2} {M : Type u_3} {N : Type u_4} [inst : Ring R] [inst_1 : Ring S] {σ : R →+* S} [inst_2 : AddCommGroup M] [inst_3 : AddCommGroup N] [inst_4 : Module R M] [inst_5 : Module S N] {f : M →ₛₗ[σ] N} [inst_6 : TopologicalSpace M] [inst_7 : TopologicalSpace N], Topology.IsStrictMap ⇑f ↔ Topology.IsEmbedding ⇑(f.ker.liftQ f ⋯) := by decide
theorem gym_calib_116_g2_norm_num : ∀ {R : Type u_1} {S : Type u_2} {M : Type u_3} {N : Type u_4} [inst : Ring R] [inst_1 : Ring S] {σ : R →+* S} [inst_2 : AddCommGroup M] [inst_3 : AddCommGroup N] [inst_4 : Module R M] [inst_5 : Module S N] {f : M →ₛₗ[σ] N} [inst_6 : TopologicalSpace M] [inst_7 : TopologicalSpace N], Topology.IsStrictMap ⇑f ↔ Topology.IsEmbedding ⇑(f.ker.liftQ f ⋯) := by norm_num
theorem gym_calib_116_g2_rfl : ∀ {R : Type u_1} {S : Type u_2} {M : Type u_3} {N : Type u_4} [inst : Ring R] [inst_1 : Ring S] {σ : R →+* S} [inst_2 : AddCommGroup M] [inst_3 : AddCommGroup N] [inst_4 : Module R M] [inst_5 : Module S N] {f : M →ₛₗ[σ] N} [inst_6 : TopologicalSpace M] [inst_7 : TopologicalSpace N], Topology.IsStrictMap ⇑f ↔ Topology.IsEmbedding ⇑(f.ker.liftQ f ⋯) := by rfl
theorem gym_calib_116_aesop : ∀ {R : Type u_1} {S : Type u_2} {M : Type u_3} {N : Type u_4} [inst : Ring R] [inst_1 : Ring S] {σ : R →+* S} [inst_2 : AddCommGroup M] [inst_3 : AddCommGroup N] [inst_4 : Module R M] [inst_5 : Module S N] {f : M →ₛₗ[σ] N} [inst_6 : TopologicalSpace M] [inst_7 : TopologicalSpace N], Topology.IsStrictMap ⇑f ↔ Topology.IsEmbedding ⇑(f.ker.liftQ f ⋯) :=
by aesop
#print axioms gym_calib_116_aesop
theorem gym_calib_116_simp_all : ∀ {R : Type u_1} {S : Type u_2} {M : Type u_3} {N : Type u_4} [inst : Ring R] [inst_1 : Ring S] {σ : R →+* S} [inst_2 : AddCommGroup M] [inst_3 : AddCommGroup N] [inst_4 : Module R M] [inst_5 : Module S N] {f : M →ₛₗ[σ] N} [inst_6 : TopologicalSpace M] [inst_7 : TopologicalSpace N], Topology.IsStrictMap ⇑f ↔ Topology.IsEmbedding ⇑(f.ker.liftQ f ⋯) :=
by simp_all
#print axioms gym_calib_116_simp_all
theorem gym_calib_116_battery : ∀ {R : Type u_1} {S : Type u_2} {M : Type u_3} {N : Type u_4} [inst : Ring R] [inst_1 : Ring S] {σ : R →+* S} [inst_2 : AddCommGroup M] [inst_3 : AddCommGroup N] [inst_4 : Module R M] [inst_5 : Module S N] {f : M →ₛₗ[σ] N} [inst_6 : TopologicalSpace M] [inst_7 : TopologicalSpace N], Topology.IsStrictMap ⇑f ↔ Topology.IsEmbedding ⇑(f.ker.liftQ f ⋯) :=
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
#print axioms gym_calib_116_battery

theorem gym_calib_118_g2_decide : ∀ {R : Type u_1} [inst : CommRing R], ∀ I ≤ ⊥.jacobson, IsLocalHom (Ideal.Quotient.mk I) := by decide
theorem gym_calib_118_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R], ∀ I ≤ ⊥.jacobson, IsLocalHom (Ideal.Quotient.mk I) := by norm_num
theorem gym_calib_118_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R], ∀ I ≤ ⊥.jacobson, IsLocalHom (Ideal.Quotient.mk I) := by rfl
theorem gym_calib_118_aesop : ∀ {R : Type u_1} [inst : CommRing R], ∀ I ≤ ⊥.jacobson, IsLocalHom (Ideal.Quotient.mk I) :=
by aesop
#print axioms gym_calib_118_aesop
theorem gym_calib_118_simp_all : ∀ {R : Type u_1} [inst : CommRing R], ∀ I ≤ ⊥.jacobson, IsLocalHom (Ideal.Quotient.mk I) :=
by simp_all
#print axioms gym_calib_118_simp_all
theorem gym_calib_118_battery : ∀ {R : Type u_1} [inst : CommRing R], ∀ I ≤ ⊥.jacobson, IsLocalHom (Ideal.Quotient.mk I) :=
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
#print axioms gym_calib_118_battery

theorem gym_calib_120_g2_decide : ∀ {R : Type u_1} [inst : Semiring R] (k : ℕ) (f : Polynomial R) (n : ℕ), ((Polynomial.hasseDeriv k) f).coeff n = ↑((n + k).choose k) * f.coeff (n + k) := by decide
theorem gym_calib_120_g2_norm_num : ∀ {R : Type u_1} [inst : Semiring R] (k : ℕ) (f : Polynomial R) (n : ℕ), ((Polynomial.hasseDeriv k) f).coeff n = ↑((n + k).choose k) * f.coeff (n + k) := by norm_num
theorem gym_calib_120_g2_rfl : ∀ {R : Type u_1} [inst : Semiring R] (k : ℕ) (f : Polynomial R) (n : ℕ), ((Polynomial.hasseDeriv k) f).coeff n = ↑((n + k).choose k) * f.coeff (n + k) := by rfl
theorem gym_calib_120_aesop : ∀ {R : Type u_1} [inst : Semiring R] (k : ℕ) (f : Polynomial R) (n : ℕ), ((Polynomial.hasseDeriv k) f).coeff n = ↑((n + k).choose k) * f.coeff (n + k) :=
by aesop
#print axioms gym_calib_120_aesop
theorem gym_calib_120_simp_all : ∀ {R : Type u_1} [inst : Semiring R] (k : ℕ) (f : Polynomial R) (n : ℕ), ((Polynomial.hasseDeriv k) f).coeff n = ↑((n + k).choose k) * f.coeff (n + k) :=
by simp_all
#print axioms gym_calib_120_simp_all
theorem gym_calib_120_battery : ∀ {R : Type u_1} [inst : Semiring R] (k : ℕ) (f : Polynomial R) (n : ℕ), ((Polynomial.hasseDeriv k) f).coeff n = ↑((n + k).choose k) * f.coeff (n + k) :=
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
#print axioms gym_calib_120_battery

theorem gym_calib_121_g2_decide : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, MonotoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Monotone g ∧ Set.EqOn f g s := by decide
theorem gym_calib_121_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, MonotoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Monotone g ∧ Set.EqOn f g s := by norm_num
theorem gym_calib_121_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, MonotoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Monotone g ∧ Set.EqOn f g s := by rfl
theorem gym_calib_121_aesop : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, MonotoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Monotone g ∧ Set.EqOn f g s :=
by aesop
#print axioms gym_calib_121_aesop
theorem gym_calib_121_simp_all : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, MonotoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Monotone g ∧ Set.EqOn f g s :=
by simp_all
#print axioms gym_calib_121_simp_all
theorem gym_calib_121_battery : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, MonotoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Monotone g ∧ Set.EqOn f g s :=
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
#print axioms gym_calib_121_battery

theorem gym_calib_122_g2_decide : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, AntitoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Antitone g ∧ Set.EqOn f g s := by decide
theorem gym_calib_122_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, AntitoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Antitone g ∧ Set.EqOn f g s := by norm_num
theorem gym_calib_122_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, AntitoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Antitone g ∧ Set.EqOn f g s := by rfl
theorem gym_calib_122_aesop : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, AntitoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Antitone g ∧ Set.EqOn f g s :=
by aesop
#print axioms gym_calib_122_aesop
theorem gym_calib_122_simp_all : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, AntitoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Antitone g ∧ Set.EqOn f g s :=
by simp_all
#print axioms gym_calib_122_simp_all
theorem gym_calib_122_battery : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : ConditionallyCompleteLinearOrder β] {f : α → β} {s : Set α}, AntitoneOn f s → BddBelow (f '' s) → BddAbove (f '' s) → ∃ g, Antitone g ∧ Set.EqOn f g s :=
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
#print axioms gym_calib_122_battery

theorem gym_calib_123_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] (p : Ideal R) [inst_1 : p.IsPrime] (S : Type u_2) [inst_2 : CommRing S] [inst_3 : Algebra R S] [Algebra.QuasiFinite R S] [inst_5 : Fintype ↑(p.primesOver S)], ∑ q, (↑q).ramificationIdx R * (↑q).inertiaDeg R = Module.finrank p.ResidueField (p.Fiber S) := by decide
theorem gym_calib_123_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] (p : Ideal R) [inst_1 : p.IsPrime] (S : Type u_2) [inst_2 : CommRing S] [inst_3 : Algebra R S] [Algebra.QuasiFinite R S] [inst_5 : Fintype ↑(p.primesOver S)], ∑ q, (↑q).ramificationIdx R * (↑q).inertiaDeg R = Module.finrank p.ResidueField (p.Fiber S) := by norm_num
theorem gym_calib_123_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] (p : Ideal R) [inst_1 : p.IsPrime] (S : Type u_2) [inst_2 : CommRing S] [inst_3 : Algebra R S] [Algebra.QuasiFinite R S] [inst_5 : Fintype ↑(p.primesOver S)], ∑ q, (↑q).ramificationIdx R * (↑q).inertiaDeg R = Module.finrank p.ResidueField (p.Fiber S) := by rfl
theorem gym_calib_123_aesop : ∀ {R : Type u_1} [inst : CommRing R] (p : Ideal R) [inst_1 : p.IsPrime] (S : Type u_2) [inst_2 : CommRing S] [inst_3 : Algebra R S] [Algebra.QuasiFinite R S] [inst_5 : Fintype ↑(p.primesOver S)], ∑ q, (↑q).ramificationIdx R * (↑q).inertiaDeg R = Module.finrank p.ResidueField (p.Fiber S) :=
by aesop
#print axioms gym_calib_123_aesop
theorem gym_calib_123_simp_all : ∀ {R : Type u_1} [inst : CommRing R] (p : Ideal R) [inst_1 : p.IsPrime] (S : Type u_2) [inst_2 : CommRing S] [inst_3 : Algebra R S] [Algebra.QuasiFinite R S] [inst_5 : Fintype ↑(p.primesOver S)], ∑ q, (↑q).ramificationIdx R * (↑q).inertiaDeg R = Module.finrank p.ResidueField (p.Fiber S) :=
by simp_all
#print axioms gym_calib_123_simp_all
theorem gym_calib_123_battery : ∀ {R : Type u_1} [inst : CommRing R] (p : Ideal R) [inst_1 : p.IsPrime] (S : Type u_2) [inst_2 : CommRing S] [inst_3 : Algebra R S] [Algebra.QuasiFinite R S] [inst_5 : Fintype ↑(p.primesOver S)], ∑ q, (↑q).ramificationIdx R * (↑q).inertiaDeg R = Module.finrank p.ResidueField (p.Fiber S) :=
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
#print axioms gym_calib_123_battery
