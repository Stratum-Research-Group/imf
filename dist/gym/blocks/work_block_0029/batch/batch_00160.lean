import Mathlib.Algebra.Category.AlgCat.Basic
import Mathlib.Algebra.CharP.Reduced
import Mathlib.Algebra.Field.GeomSum
import Mathlib.Algebra.Lie.TensorProduct
import Mathlib.Algebra.Module.Submodule.LinearMap
import Mathlib.Algebra.Order.Group.Unbundled.Abs
import Mathlib.AlgebraicGeometry.Morphisms.Preimmersion
import Mathlib.Analysis.Calculus.FormalMultilinearSeries
import Mathlib.Analysis.Convex.Deriv
import Mathlib.Analysis.SpecialFunctions.CompareExp
import Mathlib.CategoryTheory.Limits.FullSubcategory
import Mathlib.CategoryTheory.Limits.WeakLimits.WeakEqualizers
import Mathlib.Combinatorics.SimpleGraph.Walk.Traversal
import Mathlib.Data.Fin.Tuple.BubbleSortInduction
import Mathlib.Data.Set.Pairwise.Lattice
import Mathlib.FieldTheory.IsRealClosed.Basic
import Mathlib.GroupTheory.Perm.ViaEmbedding
import Mathlib.LinearAlgebra.Matrix.Gershgorin
import Mathlib.LinearAlgebra.PiTensorProduct.Finsupp
import Mathlib.LinearAlgebra.SymplecticGroup
import Mathlib.MeasureTheory.Function.ConditionalExpectation.Indicator
import Mathlib.MeasureTheory.Measure.Haar.OfBasis
import Mathlib.Order.Filter.AtTopBot.Disjoint
import Mathlib.RingTheory.LocalProperties.ProjectiveDimension
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.UniformSpace.Real

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_161_g2_decide : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (n : ℕ) (S : Submonoid R) (M : ModuleCat R) [CategoryTheory.HasProjectiveDimensionLE M n], CategoryTheory.HasProjectiveDimensionLE (M.localizedModule S) n := by decide
theorem gym_calib_161_g2_norm_num : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (n : ℕ) (S : Submonoid R) (M : ModuleCat R) [CategoryTheory.HasProjectiveDimensionLE M n], CategoryTheory.HasProjectiveDimensionLE (M.localizedModule S) n := by norm_num
theorem gym_calib_161_g2_rfl : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (n : ℕ) (S : Submonoid R) (M : ModuleCat R) [CategoryTheory.HasProjectiveDimensionLE M n], CategoryTheory.HasProjectiveDimensionLE (M.localizedModule S) n := by rfl
theorem gym_calib_161_aesop : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (n : ℕ) (S : Submonoid R) (M : ModuleCat R) [CategoryTheory.HasProjectiveDimensionLE M n], CategoryTheory.HasProjectiveDimensionLE (M.localizedModule S) n :=
by aesop
#print axioms gym_calib_161_aesop
theorem gym_calib_161_simp_all : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (n : ℕ) (S : Submonoid R) (M : ModuleCat R) [CategoryTheory.HasProjectiveDimensionLE M n], CategoryTheory.HasProjectiveDimensionLE (M.localizedModule S) n :=
by simp_all
#print axioms gym_calib_161_simp_all
theorem gym_calib_161_battery : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (n : ℕ) (S : Submonoid R) (M : ModuleCat R) [CategoryTheory.HasProjectiveDimensionLE M n], CategoryTheory.HasProjectiveDimensionLE (M.localizedModule S) n :=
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
#print axioms gym_calib_161_battery

theorem gym_calib_162_g2_decide : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (S : Submonoid R) (M : ModuleCat R), CategoryTheory.projectiveDimension (M.localizedModule S) ≤ CategoryTheory.projectiveDimension M := by decide
theorem gym_calib_162_g2_norm_num : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (S : Submonoid R) (M : ModuleCat R), CategoryTheory.projectiveDimension (M.localizedModule S) ≤ CategoryTheory.projectiveDimension M := by norm_num
theorem gym_calib_162_g2_rfl : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (S : Submonoid R) (M : ModuleCat R), CategoryTheory.projectiveDimension (M.localizedModule S) ≤ CategoryTheory.projectiveDimension M := by rfl
theorem gym_calib_162_aesop : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (S : Submonoid R) (M : ModuleCat R), CategoryTheory.projectiveDimension (M.localizedModule S) ≤ CategoryTheory.projectiveDimension M :=
by aesop
#print axioms gym_calib_162_aesop
theorem gym_calib_162_simp_all : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (S : Submonoid R) (M : ModuleCat R), CategoryTheory.projectiveDimension (M.localizedModule S) ≤ CategoryTheory.projectiveDimension M :=
by simp_all
#print axioms gym_calib_162_simp_all
theorem gym_calib_162_battery : ∀ {R : Type u_2} [inst : CommRing R] [inst_1 : Small.{u_1, u_2} R] (S : Submonoid R) (M : ModuleCat R), CategoryTheory.projectiveDimension (M.localizedModule S) ≤ CategoryTheory.projectiveDimension M :=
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

theorem gym_calib_163_g2_decide : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] {a b : α}, |a|ₘ ≤ b ↔ a ≤ b ∧ a⁻¹ ≤ b := by decide
theorem gym_calib_163_g2_norm_num : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] {a b : α}, |a|ₘ ≤ b ↔ a ≤ b ∧ a⁻¹ ≤ b := by norm_num
theorem gym_calib_163_g2_rfl : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] {a b : α}, |a|ₘ ≤ b ↔ a ≤ b ∧ a⁻¹ ≤ b := by rfl
theorem gym_calib_163_aesop : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] {a b : α}, |a|ₘ ≤ b ↔ a ≤ b ∧ a⁻¹ ≤ b :=
by aesop
#print axioms gym_calib_163_aesop
theorem gym_calib_163_simp_all : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] {a b : α}, |a|ₘ ≤ b ↔ a ≤ b ∧ a⁻¹ ≤ b :=
by simp_all
#print axioms gym_calib_163_simp_all
theorem gym_calib_163_battery : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] {a b : α}, |a|ₘ ≤ b ↔ a ≤ b ∧ a⁻¹ ≤ b :=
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

theorem gym_calib_164_g2_decide : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] (a : α), a ≤ |a|ₘ := by decide
theorem gym_calib_164_g2_norm_num : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] (a : α), a ≤ |a|ₘ := by norm_num
theorem gym_calib_164_g2_rfl : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] (a : α), a ≤ |a|ₘ := by rfl
theorem gym_calib_164_aesop : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] (a : α), a ≤ |a|ₘ :=
by aesop
#print axioms gym_calib_164_aesop
theorem gym_calib_164_simp_all : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] (a : α), a ≤ |a|ₘ :=
by simp_all
#print axioms gym_calib_164_simp_all
theorem gym_calib_164_battery : ∀ {α : Type u_1} [inst : Lattice α] [inst_1 : Group α] (a : α), a ≤ |a|ₘ :=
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

theorem gym_calib_166_g2_decide : ∀ {V : Type u_1} {G : SimpleGraph V} (u : V) {i : ℕ}, SimpleGraph.Walk.nil.getVert i = u := by decide
theorem gym_calib_166_g2_norm_num : ∀ {V : Type u_1} {G : SimpleGraph V} (u : V) {i : ℕ}, SimpleGraph.Walk.nil.getVert i = u := by norm_num
theorem gym_calib_166_g2_rfl : ∀ {V : Type u_1} {G : SimpleGraph V} (u : V) {i : ℕ}, SimpleGraph.Walk.nil.getVert i = u := by rfl
theorem gym_calib_166_aesop : ∀ {V : Type u_1} {G : SimpleGraph V} (u : V) {i : ℕ}, SimpleGraph.Walk.nil.getVert i = u :=
by aesop
#print axioms gym_calib_166_aesop
theorem gym_calib_166_simp_all : ∀ {V : Type u_1} {G : SimpleGraph V} (u : V) {i : ℕ}, SimpleGraph.Walk.nil.getVert i = u :=
by simp_all
#print axioms gym_calib_166_simp_all
theorem gym_calib_166_battery : ∀ {V : Type u_1} {G : SimpleGraph V} (u : V) {i : ℕ}, SimpleGraph.Walk.nil.getVert i = u :=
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
#print axioms gym_calib_166_battery

theorem gym_calib_168_g2_decide : ∀ {α : Type u_1} [inst : Preorder α] (x : α), Disjoint Filter.atBot (Filter.principal (Set.Ioi x)) := by decide
theorem gym_calib_168_g2_norm_num : ∀ {α : Type u_1} [inst : Preorder α] (x : α), Disjoint Filter.atBot (Filter.principal (Set.Ioi x)) := by norm_num
theorem gym_calib_168_g2_rfl : ∀ {α : Type u_1} [inst : Preorder α] (x : α), Disjoint Filter.atBot (Filter.principal (Set.Ioi x)) := by rfl
theorem gym_calib_168_aesop : ∀ {α : Type u_1} [inst : Preorder α] (x : α), Disjoint Filter.atBot (Filter.principal (Set.Ioi x)) :=
by aesop
#print axioms gym_calib_168_aesop
theorem gym_calib_168_simp_all : ∀ {α : Type u_1} [inst : Preorder α] (x : α), Disjoint Filter.atBot (Filter.principal (Set.Ioi x)) :=
by simp_all
#print axioms gym_calib_168_simp_all
theorem gym_calib_168_battery : ∀ {α : Type u_1} [inst : Preorder α] (x : α), Disjoint Filter.atBot (Filter.principal (Set.Ioi x)) :=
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
#print axioms gym_calib_168_battery

theorem gym_calib_169_g2_decide : ∀ {α : Type u_1} [inst : Preorder α] [NoTopOrder α] (x : α), Disjoint Filter.atTop (Filter.principal (Set.Iic x)) := by decide
theorem gym_calib_169_g2_norm_num : ∀ {α : Type u_1} [inst : Preorder α] [NoTopOrder α] (x : α), Disjoint Filter.atTop (Filter.principal (Set.Iic x)) := by norm_num
theorem gym_calib_169_g2_rfl : ∀ {α : Type u_1} [inst : Preorder α] [NoTopOrder α] (x : α), Disjoint Filter.atTop (Filter.principal (Set.Iic x)) := by rfl
theorem gym_calib_169_aesop : ∀ {α : Type u_1} [inst : Preorder α] [NoTopOrder α] (x : α), Disjoint Filter.atTop (Filter.principal (Set.Iic x)) :=
by aesop
#print axioms gym_calib_169_aesop
theorem gym_calib_169_simp_all : ∀ {α : Type u_1} [inst : Preorder α] [NoTopOrder α] (x : α), Disjoint Filter.atTop (Filter.principal (Set.Iic x)) :=
by simp_all
#print axioms gym_calib_169_simp_all
theorem gym_calib_169_battery : ∀ {α : Type u_1} [inst : Preorder α] [NoTopOrder α] (x : α), Disjoint Filter.atTop (Filter.principal (Set.Iic x)) :=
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
#print axioms gym_calib_169_battery

theorem gym_calib_168_g2_decide : ∀ {n : ℕ} {α : Type u_1} [inst : LinearOrder α] {f : Fin n → α} {P : (Fin n → α) → Prop}, P f → (∀ (g : Fin n → α) (i j : Fin n), i < j → g j < g i → P g → P (g ∘ ⇑(Equiv.swap i j))) → P (f ∘ ⇑(Tuple.sort f)) := by decide
theorem gym_calib_168_g2_norm_num : ∀ {n : ℕ} {α : Type u_1} [inst : LinearOrder α] {f : Fin n → α} {P : (Fin n → α) → Prop}, P f → (∀ (g : Fin n → α) (i j : Fin n), i < j → g j < g i → P g → P (g ∘ ⇑(Equiv.swap i j))) → P (f ∘ ⇑(Tuple.sort f)) := by norm_num
theorem gym_calib_168_g2_rfl : ∀ {n : ℕ} {α : Type u_1} [inst : LinearOrder α] {f : Fin n → α} {P : (Fin n → α) → Prop}, P f → (∀ (g : Fin n → α) (i j : Fin n), i < j → g j < g i → P g → P (g ∘ ⇑(Equiv.swap i j))) → P (f ∘ ⇑(Tuple.sort f)) := by rfl
theorem gym_calib_168_aesop : ∀ {n : ℕ} {α : Type u_1} [inst : LinearOrder α] {f : Fin n → α} {P : (Fin n → α) → Prop}, P f → (∀ (g : Fin n → α) (i j : Fin n), i < j → g j < g i → P g → P (g ∘ ⇑(Equiv.swap i j))) → P (f ∘ ⇑(Tuple.sort f)) :=
by aesop
#print axioms gym_calib_168_aesop
theorem gym_calib_168_simp_all : ∀ {n : ℕ} {α : Type u_1} [inst : LinearOrder α] {f : Fin n → α} {P : (Fin n → α) → Prop}, P f → (∀ (g : Fin n → α) (i j : Fin n), i < j → g j < g i → P g → P (g ∘ ⇑(Equiv.swap i j))) → P (f ∘ ⇑(Tuple.sort f)) :=
by simp_all
#print axioms gym_calib_168_simp_all
theorem gym_calib_168_battery : ∀ {n : ℕ} {α : Type u_1} [inst : LinearOrder α] {f : Fin n → α} {P : (Fin n → α) → Prop}, P f → (∀ (g : Fin n → α) (i j : Fin n), i < j → g j < g i → P g → P (g ∘ ⇑(Equiv.swap i j))) → P (f ∘ ⇑(Tuple.sort f)) :=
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
#print axioms gym_calib_168_battery

theorem gym_calib_169_g2_decide : ∀ {α : Type u_1} {E : Type u_2} {m m0 : MeasurableSpace α} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] [CompleteSpace E] {μ : MeasureTheory.Measure α} {f : α → E} {s : Set α}, MeasurableSet s → f =ᵐ[μ.restrict s] 0 → μ[f | m] =ᵐ[μ.restrict s] 0 := by decide
theorem gym_calib_169_g2_norm_num : ∀ {α : Type u_1} {E : Type u_2} {m m0 : MeasurableSpace α} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] [CompleteSpace E] {μ : MeasureTheory.Measure α} {f : α → E} {s : Set α}, MeasurableSet s → f =ᵐ[μ.restrict s] 0 → μ[f | m] =ᵐ[μ.restrict s] 0 := by norm_num
theorem gym_calib_169_g2_rfl : ∀ {α : Type u_1} {E : Type u_2} {m m0 : MeasurableSpace α} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] [CompleteSpace E] {μ : MeasureTheory.Measure α} {f : α → E} {s : Set α}, MeasurableSet s → f =ᵐ[μ.restrict s] 0 → μ[f | m] =ᵐ[μ.restrict s] 0 := by rfl
theorem gym_calib_169_aesop : ∀ {α : Type u_1} {E : Type u_2} {m m0 : MeasurableSpace α} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] [CompleteSpace E] {μ : MeasureTheory.Measure α} {f : α → E} {s : Set α}, MeasurableSet s → f =ᵐ[μ.restrict s] 0 → μ[f | m] =ᵐ[μ.restrict s] 0 :=
by aesop
#print axioms gym_calib_169_aesop
theorem gym_calib_169_simp_all : ∀ {α : Type u_1} {E : Type u_2} {m m0 : MeasurableSpace α} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] [CompleteSpace E] {μ : MeasureTheory.Measure α} {f : α → E} {s : Set α}, MeasurableSet s → f =ᵐ[μ.restrict s] 0 → μ[f | m] =ᵐ[μ.restrict s] 0 :=
by simp_all
#print axioms gym_calib_169_simp_all
theorem gym_calib_169_battery : ∀ {α : Type u_1} {E : Type u_2} {m m0 : MeasurableSpace α} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] [CompleteSpace E] {μ : MeasureTheory.Measure α} {f : α → E} {s : Set α}, MeasurableSet s → f =ᵐ[μ.restrict s] 0 → μ[f | m] =ᵐ[μ.restrict s] 0 :=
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
#print axioms gym_calib_169_battery

theorem gym_calib_172_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f g : X ⟶ Y) [inst_1 : CategoryTheory.Limits.HasWeakEqualizer f g], (CategoryTheory.Limits.weakEqualizer.fork f g).π.app CategoryTheory.Limits.WalkingParallelPair.zero = CategoryTheory.Limits.weakEqualizer.ι f g := by decide
theorem gym_calib_172_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f g : X ⟶ Y) [inst_1 : CategoryTheory.Limits.HasWeakEqualizer f g], (CategoryTheory.Limits.weakEqualizer.fork f g).π.app CategoryTheory.Limits.WalkingParallelPair.zero = CategoryTheory.Limits.weakEqualizer.ι f g := by norm_num
theorem gym_calib_172_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f g : X ⟶ Y) [inst_1 : CategoryTheory.Limits.HasWeakEqualizer f g], (CategoryTheory.Limits.weakEqualizer.fork f g).π.app CategoryTheory.Limits.WalkingParallelPair.zero = CategoryTheory.Limits.weakEqualizer.ι f g := by rfl
theorem gym_calib_172_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f g : X ⟶ Y) [inst_1 : CategoryTheory.Limits.HasWeakEqualizer f g], (CategoryTheory.Limits.weakEqualizer.fork f g).π.app CategoryTheory.Limits.WalkingParallelPair.zero = CategoryTheory.Limits.weakEqualizer.ι f g :=
by aesop
#print axioms gym_calib_172_aesop
theorem gym_calib_172_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f g : X ⟶ Y) [inst_1 : CategoryTheory.Limits.HasWeakEqualizer f g], (CategoryTheory.Limits.weakEqualizer.fork f g).π.app CategoryTheory.Limits.WalkingParallelPair.zero = CategoryTheory.Limits.weakEqualizer.ι f g :=
by simp_all
#print axioms gym_calib_172_simp_all
theorem gym_calib_172_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} (f g : X ⟶ Y) [inst_1 : CategoryTheory.Limits.HasWeakEqualizer f g], (CategoryTheory.Limits.weakEqualizer.fork f g).π.app CategoryTheory.Limits.WalkingParallelPair.zero = CategoryTheory.Limits.weakEqualizer.ι f g :=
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
#print axioms gym_calib_172_battery

theorem gym_calib_173_g2_decide : ∀ {α : Type u_1} {κ : Sort u_2} {r : α → α → Prop} {f : κ → Set α}, Directed (fun x1 x2 => x1 ⊆ x2) f → ((⋃ n, f n).Pairwise r ↔ ∀ (n : κ), (f n).Pairwise r) := by decide
theorem gym_calib_173_g2_norm_num : ∀ {α : Type u_1} {κ : Sort u_2} {r : α → α → Prop} {f : κ → Set α}, Directed (fun x1 x2 => x1 ⊆ x2) f → ((⋃ n, f n).Pairwise r ↔ ∀ (n : κ), (f n).Pairwise r) := by norm_num
theorem gym_calib_173_g2_rfl : ∀ {α : Type u_1} {κ : Sort u_2} {r : α → α → Prop} {f : κ → Set α}, Directed (fun x1 x2 => x1 ⊆ x2) f → ((⋃ n, f n).Pairwise r ↔ ∀ (n : κ), (f n).Pairwise r) := by rfl
theorem gym_calib_173_aesop : ∀ {α : Type u_1} {κ : Sort u_2} {r : α → α → Prop} {f : κ → Set α}, Directed (fun x1 x2 => x1 ⊆ x2) f → ((⋃ n, f n).Pairwise r ↔ ∀ (n : κ), (f n).Pairwise r) :=
by aesop
#print axioms gym_calib_173_aesop
theorem gym_calib_173_simp_all : ∀ {α : Type u_1} {κ : Sort u_2} {r : α → α → Prop} {f : κ → Set α}, Directed (fun x1 x2 => x1 ⊆ x2) f → ((⋃ n, f n).Pairwise r ↔ ∀ (n : κ), (f n).Pairwise r) :=
by simp_all
#print axioms gym_calib_173_simp_all
theorem gym_calib_173_battery : ∀ {α : Type u_1} {κ : Sort u_2} {r : α → α → Prop} {f : κ → Set α}, Directed (fun x1 x2 => x1 ⊆ x2) f → ((⋃ n, f n).Pairwise r ↔ ∀ (n : κ), (f n).Pairwise r) :=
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
#print axioms gym_calib_173_battery

theorem gym_calib_174_g2_decide : ∀ {α : Type u_1} {s : Set (Set α)}, DirectedOn (fun x1 x2 => x1 ⊆ x2) s → ∀ (r : α → α → Prop), (∀ a ∈ s, a.Pairwise r) → (⋃ a ∈ s, a).Pairwise r := by decide
theorem gym_calib_174_g2_norm_num : ∀ {α : Type u_1} {s : Set (Set α)}, DirectedOn (fun x1 x2 => x1 ⊆ x2) s → ∀ (r : α → α → Prop), (∀ a ∈ s, a.Pairwise r) → (⋃ a ∈ s, a).Pairwise r := by norm_num
theorem gym_calib_174_g2_rfl : ∀ {α : Type u_1} {s : Set (Set α)}, DirectedOn (fun x1 x2 => x1 ⊆ x2) s → ∀ (r : α → α → Prop), (∀ a ∈ s, a.Pairwise r) → (⋃ a ∈ s, a).Pairwise r := by rfl
theorem gym_calib_174_aesop : ∀ {α : Type u_1} {s : Set (Set α)}, DirectedOn (fun x1 x2 => x1 ⊆ x2) s → ∀ (r : α → α → Prop), (∀ a ∈ s, a.Pairwise r) → (⋃ a ∈ s, a).Pairwise r :=
by aesop
#print axioms gym_calib_174_aesop
theorem gym_calib_174_simp_all : ∀ {α : Type u_1} {s : Set (Set α)}, DirectedOn (fun x1 x2 => x1 ⊆ x2) s → ∀ (r : α → α → Prop), (∀ a ∈ s, a.Pairwise r) → (⋃ a ∈ s, a).Pairwise r :=
by simp_all
#print axioms gym_calib_174_simp_all
theorem gym_calib_174_battery : ∀ {α : Type u_1} {s : Set (Set α)}, DirectedOn (fun x1 x2 => x1 ⊆ x2) s → ∀ (r : α → α → Prop), (∀ a ∈ s, a.Pairwise r) → (⋃ a ∈ s, a).Pairwise r :=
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
#print axioms gym_calib_174_battery

theorem gym_calib_175_g2_decide : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → MonotoneOn (deriv f) (interior D) → ConvexOn ℝ D f := by decide
theorem gym_calib_175_g2_norm_num : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → MonotoneOn (deriv f) (interior D) → ConvexOn ℝ D f := by norm_num
theorem gym_calib_175_g2_rfl : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → MonotoneOn (deriv f) (interior D) → ConvexOn ℝ D f := by rfl
theorem gym_calib_175_aesop : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → MonotoneOn (deriv f) (interior D) → ConvexOn ℝ D f :=
by aesop
#print axioms gym_calib_175_aesop
theorem gym_calib_175_simp_all : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → MonotoneOn (deriv f) (interior D) → ConvexOn ℝ D f :=
by simp_all
#print axioms gym_calib_175_simp_all
theorem gym_calib_175_battery : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → MonotoneOn (deriv f) (interior D) → ConvexOn ℝ D f :=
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
#print axioms gym_calib_175_battery

theorem gym_calib_176_g2_decide : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → AntitoneOn (deriv f) (interior D) → ConcaveOn ℝ D f := by decide
theorem gym_calib_176_g2_norm_num : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → AntitoneOn (deriv f) (interior D) → ConcaveOn ℝ D f := by norm_num
theorem gym_calib_176_g2_rfl : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → AntitoneOn (deriv f) (interior D) → ConcaveOn ℝ D f := by rfl
theorem gym_calib_176_aesop : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → AntitoneOn (deriv f) (interior D) → ConcaveOn ℝ D f :=
by aesop
#print axioms gym_calib_176_aesop
theorem gym_calib_176_simp_all : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → AntitoneOn (deriv f) (interior D) → ConcaveOn ℝ D f :=
by simp_all
#print axioms gym_calib_176_simp_all
theorem gym_calib_176_battery : ∀ {D : Set ℝ}, Convex ℝ D → ∀ {f : ℝ → ℝ}, ContinuousOn f D → DifferentiableOn ℝ f (interior D) → AntitoneOn (deriv f) (interior D) → ConcaveOn ℝ D f :=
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
#print axioms gym_calib_176_battery

theorem gym_calib_177_g2_decide : ∀ {ι : Type u_1} {E : Type u_2} [inst : Fintype ι] [inst_1 : AddCommGroup E] [inst_2 : Module ℝ E] (v : ι → E) (x : E), x ∈ parallelepiped v ↔ ∃ t ∈ Set.Icc 0 1, x = ∑ i, t i • v i := by decide
theorem gym_calib_177_g2_norm_num : ∀ {ι : Type u_1} {E : Type u_2} [inst : Fintype ι] [inst_1 : AddCommGroup E] [inst_2 : Module ℝ E] (v : ι → E) (x : E), x ∈ parallelepiped v ↔ ∃ t ∈ Set.Icc 0 1, x = ∑ i, t i • v i := by norm_num
theorem gym_calib_177_g2_rfl : ∀ {ι : Type u_1} {E : Type u_2} [inst : Fintype ι] [inst_1 : AddCommGroup E] [inst_2 : Module ℝ E] (v : ι → E) (x : E), x ∈ parallelepiped v ↔ ∃ t ∈ Set.Icc 0 1, x = ∑ i, t i • v i := by rfl
theorem gym_calib_177_aesop : ∀ {ι : Type u_1} {E : Type u_2} [inst : Fintype ι] [inst_1 : AddCommGroup E] [inst_2 : Module ℝ E] (v : ι → E) (x : E), x ∈ parallelepiped v ↔ ∃ t ∈ Set.Icc 0 1, x = ∑ i, t i • v i :=
by aesop
#print axioms gym_calib_177_aesop
theorem gym_calib_177_simp_all : ∀ {ι : Type u_1} {E : Type u_2} [inst : Fintype ι] [inst_1 : AddCommGroup E] [inst_2 : Module ℝ E] (v : ι → E) (x : E), x ∈ parallelepiped v ↔ ∃ t ∈ Set.Icc 0 1, x = ∑ i, t i • v i :=
by simp_all
#print axioms gym_calib_177_simp_all
theorem gym_calib_177_battery : ∀ {ι : Type u_1} {E : Type u_2} [inst : Fintype ι] [inst_1 : AddCommGroup E] [inst_2 : Module ℝ E] (v : ι → E) (x : E), x ∈ parallelepiped v ↔ ∃ t ∈ Set.Icc 0 1, x = ∑ i, t i • v i :=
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
#print axioms gym_calib_177_battery

theorem gym_calib_179_g2_decide : ∀ {K : Type u_1} {n : Type u_2} [inst : NormedField K] [inst_1 : Fintype n] [inst_2 : DecidableEq n] {A : Matrix n n K} {μ : K}, Module.End.HasEigenvalue (Matrix.toLin' A) μ → ∃ k, μ ∈ Metric.closedBall (A k k) (∑ j ∈ Finset.univ.erase k, ‖A k j‖) := by decide
theorem gym_calib_179_g2_norm_num : ∀ {K : Type u_1} {n : Type u_2} [inst : NormedField K] [inst_1 : Fintype n] [inst_2 : DecidableEq n] {A : Matrix n n K} {μ : K}, Module.End.HasEigenvalue (Matrix.toLin' A) μ → ∃ k, μ ∈ Metric.closedBall (A k k) (∑ j ∈ Finset.univ.erase k, ‖A k j‖) := by norm_num
theorem gym_calib_179_g2_rfl : ∀ {K : Type u_1} {n : Type u_2} [inst : NormedField K] [inst_1 : Fintype n] [inst_2 : DecidableEq n] {A : Matrix n n K} {μ : K}, Module.End.HasEigenvalue (Matrix.toLin' A) μ → ∃ k, μ ∈ Metric.closedBall (A k k) (∑ j ∈ Finset.univ.erase k, ‖A k j‖) := by rfl
theorem gym_calib_179_aesop : ∀ {K : Type u_1} {n : Type u_2} [inst : NormedField K] [inst_1 : Fintype n] [inst_2 : DecidableEq n] {A : Matrix n n K} {μ : K}, Module.End.HasEigenvalue (Matrix.toLin' A) μ → ∃ k, μ ∈ Metric.closedBall (A k k) (∑ j ∈ Finset.univ.erase k, ‖A k j‖) :=
by aesop
#print axioms gym_calib_179_aesop
theorem gym_calib_179_simp_all : ∀ {K : Type u_1} {n : Type u_2} [inst : NormedField K] [inst_1 : Fintype n] [inst_2 : DecidableEq n] {A : Matrix n n K} {μ : K}, Module.End.HasEigenvalue (Matrix.toLin' A) μ → ∃ k, μ ∈ Metric.closedBall (A k k) (∑ j ∈ Finset.univ.erase k, ‖A k j‖) :=
by simp_all
#print axioms gym_calib_179_simp_all
theorem gym_calib_179_battery : ∀ {K : Type u_1} {n : Type u_2} [inst : NormedField K] [inst_1 : Fintype n] [inst_2 : DecidableEq n] {A : Matrix n n K} {μ : K}, Module.End.HasEigenvalue (Matrix.toLin' A) μ → ∃ k, μ ∈ Metric.closedBall (A k k) (∑ j ∈ Finset.univ.erase k, ‖A k j‖) :=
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
#print axioms gym_calib_179_battery

theorem gym_calib_177_g2_decide : ∀ {𝕜 : Type u_1} {E : Type u_2} {F : Type u_3} [inst : Semiring 𝕜] [inst_1 : AddCommMonoid E] [inst_2 : Module 𝕜 E] [inst_3 : TopologicalSpace E] [inst_4 : ContinuousAdd E] [inst_5 : ContinuousConstSMul 𝕜 E] [inst_6 : AddCommMonoid F] [inst_7 : Module 𝕜 F] [inst_8 : TopologicalSpace F] [inst_9 : ContinuousAdd F] [inst_10 : ContinuousConstSMul 𝕜 F] (n : ℕ), 0 n = 0 := by decide
theorem gym_calib_177_g2_norm_num : ∀ {𝕜 : Type u_1} {E : Type u_2} {F : Type u_3} [inst : Semiring 𝕜] [inst_1 : AddCommMonoid E] [inst_2 : Module 𝕜 E] [inst_3 : TopologicalSpace E] [inst_4 : ContinuousAdd E] [inst_5 : ContinuousConstSMul 𝕜 E] [inst_6 : AddCommMonoid F] [inst_7 : Module 𝕜 F] [inst_8 : TopologicalSpace F] [inst_9 : ContinuousAdd F] [inst_10 : ContinuousConstSMul 𝕜 F] (n : ℕ), 0 n = 0 := by norm_num
theorem gym_calib_177_g2_rfl : ∀ {𝕜 : Type u_1} {E : Type u_2} {F : Type u_3} [inst : Semiring 𝕜] [inst_1 : AddCommMonoid E] [inst_2 : Module 𝕜 E] [inst_3 : TopologicalSpace E] [inst_4 : ContinuousAdd E] [inst_5 : ContinuousConstSMul 𝕜 E] [inst_6 : AddCommMonoid F] [inst_7 : Module 𝕜 F] [inst_8 : TopologicalSpace F] [inst_9 : ContinuousAdd F] [inst_10 : ContinuousConstSMul 𝕜 F] (n : ℕ), 0 n = 0 := by rfl
theorem gym_calib_177_aesop : ∀ {𝕜 : Type u_1} {E : Type u_2} {F : Type u_3} [inst : Semiring 𝕜] [inst_1 : AddCommMonoid E] [inst_2 : Module 𝕜 E] [inst_3 : TopologicalSpace E] [inst_4 : ContinuousAdd E] [inst_5 : ContinuousConstSMul 𝕜 E] [inst_6 : AddCommMonoid F] [inst_7 : Module 𝕜 F] [inst_8 : TopologicalSpace F] [inst_9 : ContinuousAdd F] [inst_10 : ContinuousConstSMul 𝕜 F] (n : ℕ), 0 n = 0 :=
by aesop
#print axioms gym_calib_177_aesop
theorem gym_calib_177_simp_all : ∀ {𝕜 : Type u_1} {E : Type u_2} {F : Type u_3} [inst : Semiring 𝕜] [inst_1 : AddCommMonoid E] [inst_2 : Module 𝕜 E] [inst_3 : TopologicalSpace E] [inst_4 : ContinuousAdd E] [inst_5 : ContinuousConstSMul 𝕜 E] [inst_6 : AddCommMonoid F] [inst_7 : Module 𝕜 F] [inst_8 : TopologicalSpace F] [inst_9 : ContinuousAdd F] [inst_10 : ContinuousConstSMul 𝕜 F] (n : ℕ), 0 n = 0 :=
by simp_all
#print axioms gym_calib_177_simp_all
theorem gym_calib_177_battery : ∀ {𝕜 : Type u_1} {E : Type u_2} {F : Type u_3} [inst : Semiring 𝕜] [inst_1 : AddCommMonoid E] [inst_2 : Module 𝕜 E] [inst_3 : TopologicalSpace E] [inst_4 : ContinuousAdd E] [inst_5 : ContinuousConstSMul 𝕜 E] [inst_6 : AddCommMonoid F] [inst_7 : Module 𝕜 F] [inst_8 : TopologicalSpace F] [inst_9 : ContinuousAdd F] [inst_10 : ContinuousConstSMul 𝕜 F] (n : ℕ), 0 n = 0 :=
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
#print axioms gym_calib_177_battery

theorem gym_calib_179_g2_decide : ∀ {R : Type u_1} [inst : Field R] [inst_1 : LinearOrder R] [IsStrictOrderedRing R], (∀ {x : R}, 0 ≤ x → IsSquare x) → (∀ {f : Polynomial R}, Odd f.natDegree → ∃ x, f.IsRoot x) → IsRealClosed R := by decide
theorem gym_calib_179_g2_norm_num : ∀ {R : Type u_1} [inst : Field R] [inst_1 : LinearOrder R] [IsStrictOrderedRing R], (∀ {x : R}, 0 ≤ x → IsSquare x) → (∀ {f : Polynomial R}, Odd f.natDegree → ∃ x, f.IsRoot x) → IsRealClosed R := by norm_num
theorem gym_calib_179_g2_rfl : ∀ {R : Type u_1} [inst : Field R] [inst_1 : LinearOrder R] [IsStrictOrderedRing R], (∀ {x : R}, 0 ≤ x → IsSquare x) → (∀ {f : Polynomial R}, Odd f.natDegree → ∃ x, f.IsRoot x) → IsRealClosed R := by rfl
theorem gym_calib_179_aesop : ∀ {R : Type u_1} [inst : Field R] [inst_1 : LinearOrder R] [IsStrictOrderedRing R], (∀ {x : R}, 0 ≤ x → IsSquare x) → (∀ {f : Polynomial R}, Odd f.natDegree → ∃ x, f.IsRoot x) → IsRealClosed R :=
by aesop
#print axioms gym_calib_179_aesop
theorem gym_calib_179_simp_all : ∀ {R : Type u_1} [inst : Field R] [inst_1 : LinearOrder R] [IsStrictOrderedRing R], (∀ {x : R}, 0 ≤ x → IsSquare x) → (∀ {f : Polynomial R}, Odd f.natDegree → ∃ x, f.IsRoot x) → IsRealClosed R :=
by simp_all
#print axioms gym_calib_179_simp_all
theorem gym_calib_179_battery : ∀ {R : Type u_1} [inst : Field R] [inst_1 : LinearOrder R] [IsStrictOrderedRing R], (∀ {x : R}, 0 ≤ x → IsSquare x) → (∀ {f : Polynomial R}, Odd f.natDegree → ∃ x, f.IsRoot x) → IsRealClosed R :=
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
#print axioms gym_calib_179_battery

theorem gym_calib_180_g2_decide : ∀ {R : Type u_1} [inst : Field R] [IsRealClosed R] {x : R}, ¬IsSquare x → IsSquare (-x) := by decide
theorem gym_calib_180_g2_norm_num : ∀ {R : Type u_1} [inst : Field R] [IsRealClosed R] {x : R}, ¬IsSquare x → IsSquare (-x) := by norm_num
theorem gym_calib_180_g2_rfl : ∀ {R : Type u_1} [inst : Field R] [IsRealClosed R] {x : R}, ¬IsSquare x → IsSquare (-x) := by rfl
theorem gym_calib_180_aesop : ∀ {R : Type u_1} [inst : Field R] [IsRealClosed R] {x : R}, ¬IsSquare x → IsSquare (-x) :=
by aesop
#print axioms gym_calib_180_aesop
theorem gym_calib_180_simp_all : ∀ {R : Type u_1} [inst : Field R] [IsRealClosed R] {x : R}, ¬IsSquare x → IsSquare (-x) :=
by simp_all
#print axioms gym_calib_180_simp_all
theorem gym_calib_180_battery : ∀ {R : Type u_1} [inst : Field R] [IsRealClosed R] {x : R}, ¬IsSquare x → IsSquare (-x) :=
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
#print axioms gym_calib_180_battery

theorem gym_calib_181_g2_decide : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (r : ℝ), (Complex.im =O[l] fun z => z.re ^ r) → Complex.IsExpCmpFilter l := by decide
theorem gym_calib_181_g2_norm_num : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (r : ℝ), (Complex.im =O[l] fun z => z.re ^ r) → Complex.IsExpCmpFilter l := by norm_num
theorem gym_calib_181_g2_rfl : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (r : ℝ), (Complex.im =O[l] fun z => z.re ^ r) → Complex.IsExpCmpFilter l := by rfl
theorem gym_calib_181_aesop : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (r : ℝ), (Complex.im =O[l] fun z => z.re ^ r) → Complex.IsExpCmpFilter l :=
by aesop
#print axioms gym_calib_181_aesop
theorem gym_calib_181_simp_all : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (r : ℝ), (Complex.im =O[l] fun z => z.re ^ r) → Complex.IsExpCmpFilter l :=
by simp_all
#print axioms gym_calib_181_simp_all
theorem gym_calib_181_battery : ∀ {l : Filter ℂ}, Filter.Tendsto Complex.re l Filter.atTop → ∀ (r : ℝ), (Complex.im =O[l] fun z => z.re ^ r) → Complex.IsExpCmpFilter l :=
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
#print axioms gym_calib_181_battery
