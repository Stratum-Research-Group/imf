import Mathlib.Algebra.MonoidAlgebra.NoZeroDivisors
import Mathlib.Algebra.Ring.Action.Basic
import Mathlib.AlgebraicTopology.ModelCategory.RightHomotopy
import Mathlib.Analysis.InnerProductSpace.Dual
import Mathlib.Analysis.SpecialFunctions.Exponential
import Mathlib.CategoryTheory.Abelian.RightDerived
import Mathlib.CategoryTheory.FiberedCategory.Cocartesian
import Mathlib.CategoryTheory.Limits.Constructions.FiniteProductsOfBinaryProducts
import Mathlib.CategoryTheory.Limits.FunctorCategory.Shapes.Pullbacks
import Mathlib.CategoryTheory.Limits.Shapes.Terminal
import Mathlib.CategoryTheory.Monoidal.Bimon_
import Mathlib.CategoryTheory.ObjectProperty.ColimitsCardinalClosure
import Mathlib.CategoryTheory.Sites.CoverLifting
import Mathlib.CategoryTheory.Sites.LocallyFullyFaithful
import Mathlib.Combinatorics.Matroid.Rank.Finite
import Mathlib.Combinatorics.SimpleGraph.Coloring.EdgeLabeling
import Mathlib.Data.Finset.MulAntidiagonal
import Mathlib.Data.Finsupp.SMul
import Mathlib.Data.Finsupp.Sigma
import Mathlib.Data.List.Find
import Mathlib.Data.Set.Finite.Range
import Mathlib.Dynamics.Ergodic.Action.OfMinimal
import Mathlib.LinearAlgebra.Dimension.ErdosKaplansky
import Mathlib.LinearAlgebra.RootSystem.RootPositive
import Mathlib.MeasureTheory.Order.UpperLower
import Mathlib.ModelTheory.Definability
import Mathlib.NumberTheory.ModularForms.Basic
import Mathlib.NumberTheory.Rayleigh
import Mathlib.Order.UpperLower.Principal
import Mathlib.Probability.BrownianMotion.GaussianProjectiveFamily
import Mathlib.RingTheory.Artinian.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Algebra.Module.Spaces.WeakDual
import Mathlib.Topology.List

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5 u_6

theorem gym_calib_025_g2_decide : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 := by decide
theorem gym_calib_025_g2_norm_num : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 := by norm_num
theorem gym_calib_025_g2_rfl : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 := by rfl
theorem gym_calib_025_aesop : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
by aesop
#print axioms gym_calib_025_aesop
theorem gym_calib_025_simp_all : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
by simp_all
#print axioms gym_calib_025_simp_all
theorem gym_calib_025_battery : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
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
#print axioms gym_calib_025_battery

theorem gym_calib_026_g2_decide : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsLowerSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 := by decide
theorem gym_calib_026_g2_norm_num : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsLowerSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 := by norm_num
theorem gym_calib_026_g2_rfl : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsLowerSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 := by rfl
theorem gym_calib_026_aesop : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsLowerSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
by aesop
#print axioms gym_calib_026_aesop
theorem gym_calib_026_simp_all : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsLowerSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
by simp_all
#print axioms gym_calib_026_simp_all
theorem gym_calib_026_battery : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsLowerSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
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
#print axioms gym_calib_026_battery

theorem gym_calib_027_g2_decide : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO := by decide
theorem gym_calib_027_g2_norm_num : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO := by norm_num
theorem gym_calib_027_g2_rfl : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO := by rfl
theorem gym_calib_027_aesop : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO :=
by aesop
#print axioms gym_calib_027_aesop
theorem gym_calib_027_simp_all : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO :=
by simp_all
#print axioms gym_calib_027_simp_all
theorem gym_calib_027_battery : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO :=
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
#print axioms gym_calib_027_battery

theorem gym_calib_024_g2_decide : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X := by decide
theorem gym_calib_024_g2_norm_num : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X := by norm_num
theorem gym_calib_024_g2_rfl : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X := by rfl
theorem gym_calib_024_aesop : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X :=
by aesop
#print axioms gym_calib_024_aesop
theorem gym_calib_024_simp_all : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X :=
by simp_all
#print axioms gym_calib_024_simp_all
theorem gym_calib_024_battery : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X :=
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
#print axioms gym_calib_024_battery

theorem gym_calib_025_g2_decide : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) := by decide
theorem gym_calib_025_g2_norm_num : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) := by norm_num
theorem gym_calib_025_g2_rfl : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) := by rfl
theorem gym_calib_025_aesop : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) :=
by aesop
#print axioms gym_calib_025_aesop
theorem gym_calib_025_simp_all : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) :=
by simp_all
#print axioms gym_calib_025_simp_all
theorem gym_calib_025_battery : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) :=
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
#print axioms gym_calib_025_battery

theorem gym_calib_027_g2_decide : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ := by decide
theorem gym_calib_027_g2_norm_num : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ := by norm_num
theorem gym_calib_027_g2_rfl : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ := by rfl
theorem gym_calib_027_aesop : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ :=
by aesop
#print axioms gym_calib_027_aesop
theorem gym_calib_027_simp_all : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ :=
by simp_all
#print axioms gym_calib_027_simp_all
theorem gym_calib_027_battery : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ :=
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
#print axioms gym_calib_027_battery

theorem gym_calib_028_g2_decide : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l := by decide
theorem gym_calib_028_g2_norm_num : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l := by norm_num
theorem gym_calib_028_g2_rfl : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l := by rfl
theorem gym_calib_028_aesop : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l :=
by aesop
#print axioms gym_calib_028_aesop
theorem gym_calib_028_simp_all : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l :=
by simp_all
#print axioms gym_calib_028_simp_all
theorem gym_calib_028_battery : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l :=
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
#print axioms gym_calib_028_battery

theorem gym_calib_031_g2_decide : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) := by decide
theorem gym_calib_031_g2_norm_num : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) := by norm_num
theorem gym_calib_031_g2_rfl : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) := by rfl
theorem gym_calib_031_aesop : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) :=
by aesop
#print axioms gym_calib_031_aesop
theorem gym_calib_031_simp_all : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) :=
by simp_all
#print axioms gym_calib_031_simp_all
theorem gym_calib_031_battery : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) :=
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
#print axioms gym_calib_031_battery

theorem gym_calib_030_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [CategoryTheory.Limits.HasBinaryProducts C] [CategoryTheory.Limits.HasTerminal C], CategoryTheory.Limits.HasFiniteProducts C := by decide
theorem gym_calib_030_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [CategoryTheory.Limits.HasBinaryProducts C] [CategoryTheory.Limits.HasTerminal C], CategoryTheory.Limits.HasFiniteProducts C := by norm_num
theorem gym_calib_030_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [CategoryTheory.Limits.HasBinaryProducts C] [CategoryTheory.Limits.HasTerminal C], CategoryTheory.Limits.HasFiniteProducts C := by rfl
theorem gym_calib_030_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [CategoryTheory.Limits.HasBinaryProducts C] [CategoryTheory.Limits.HasTerminal C], CategoryTheory.Limits.HasFiniteProducts C :=
by aesop
#print axioms gym_calib_030_aesop
theorem gym_calib_030_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [CategoryTheory.Limits.HasBinaryProducts C] [CategoryTheory.Limits.HasTerminal C], CategoryTheory.Limits.HasFiniteProducts C :=
by simp_all
#print axioms gym_calib_030_simp_all
theorem gym_calib_030_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [CategoryTheory.Limits.HasBinaryProducts C] [CategoryTheory.Limits.HasTerminal C], CategoryTheory.Limits.HasFiniteProducts C :=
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
#print axioms gym_calib_030_battery

theorem gym_calib_032_g2_decide : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J := by decide
theorem gym_calib_032_g2_norm_num : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J := by norm_num
theorem gym_calib_032_g2_rfl : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J := by rfl
theorem gym_calib_032_aesop : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J :=
by aesop
#print axioms gym_calib_032_aesop
theorem gym_calib_032_simp_all : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J :=
by simp_all
#print axioms gym_calib_032_simp_all
theorem gym_calib_032_battery : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J :=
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
#print axioms gym_calib_032_battery

theorem gym_calib_034_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] {E : Type u_6} [inst_2 : CategoryTheory.Category.{u_5, u_6} E] (G : CategoryTheory.Functor C D) (G' : CategoryTheory.Functor D E) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) {L : CategoryTheory.GrothendieckTopology E} [G.IsCocontinuous J K] [G'.IsCocontinuous K L], (G.comp G').IsCocontinuous J L := by decide
theorem gym_calib_034_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] {E : Type u_6} [inst_2 : CategoryTheory.Category.{u_5, u_6} E] (G : CategoryTheory.Functor C D) (G' : CategoryTheory.Functor D E) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) {L : CategoryTheory.GrothendieckTopology E} [G.IsCocontinuous J K] [G'.IsCocontinuous K L], (G.comp G').IsCocontinuous J L := by norm_num
theorem gym_calib_034_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] {E : Type u_6} [inst_2 : CategoryTheory.Category.{u_5, u_6} E] (G : CategoryTheory.Functor C D) (G' : CategoryTheory.Functor D E) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) {L : CategoryTheory.GrothendieckTopology E} [G.IsCocontinuous J K] [G'.IsCocontinuous K L], (G.comp G').IsCocontinuous J L := by rfl
theorem gym_calib_034_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] {E : Type u_6} [inst_2 : CategoryTheory.Category.{u_5, u_6} E] (G : CategoryTheory.Functor C D) (G' : CategoryTheory.Functor D E) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) {L : CategoryTheory.GrothendieckTopology E} [G.IsCocontinuous J K] [G'.IsCocontinuous K L], (G.comp G').IsCocontinuous J L :=
by aesop
#print axioms gym_calib_034_aesop
theorem gym_calib_034_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] {E : Type u_6} [inst_2 : CategoryTheory.Category.{u_5, u_6} E] (G : CategoryTheory.Functor C D) (G' : CategoryTheory.Functor D E) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) {L : CategoryTheory.GrothendieckTopology E} [G.IsCocontinuous J K] [G'.IsCocontinuous K L], (G.comp G').IsCocontinuous J L :=
by simp_all
#print axioms gym_calib_034_simp_all
theorem gym_calib_034_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] {E : Type u_6} [inst_2 : CategoryTheory.Category.{u_5, u_6} E] (G : CategoryTheory.Functor C D) (G' : CategoryTheory.Functor D E) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) {L : CategoryTheory.GrothendieckTopology E} [G.IsCocontinuous J K] [G'.IsCocontinuous K L], (G.comp G').IsCocontinuous J L :=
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
#print axioms gym_calib_034_battery

theorem gym_calib_035_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} [inst_1 : HomotopicalAlgebra.CategoryWithWeakEquivalences C] (P : HomotopicalAlgebra.PathObject Y) [(HomotopicalAlgebra.weakEquivalences C).HasTwoOutOfThreeProperty] [(HomotopicalAlgebra.weakEquivalences C).ContainsIdentities] {f₀ f₁ : X ⟶ Y} (h : P.RightHomotopy f₀ f₁), HomotopicalAlgebra.WeakEquivalence f₀ ↔ HomotopicalAlgebra.WeakEquivalence f₁ := by decide
theorem gym_calib_035_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} [inst_1 : HomotopicalAlgebra.CategoryWithWeakEquivalences C] (P : HomotopicalAlgebra.PathObject Y) [(HomotopicalAlgebra.weakEquivalences C).HasTwoOutOfThreeProperty] [(HomotopicalAlgebra.weakEquivalences C).ContainsIdentities] {f₀ f₁ : X ⟶ Y} (h : P.RightHomotopy f₀ f₁), HomotopicalAlgebra.WeakEquivalence f₀ ↔ HomotopicalAlgebra.WeakEquivalence f₁ := by norm_num
theorem gym_calib_035_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} [inst_1 : HomotopicalAlgebra.CategoryWithWeakEquivalences C] (P : HomotopicalAlgebra.PathObject Y) [(HomotopicalAlgebra.weakEquivalences C).HasTwoOutOfThreeProperty] [(HomotopicalAlgebra.weakEquivalences C).ContainsIdentities] {f₀ f₁ : X ⟶ Y} (h : P.RightHomotopy f₀ f₁), HomotopicalAlgebra.WeakEquivalence f₀ ↔ HomotopicalAlgebra.WeakEquivalence f₁ := by rfl
theorem gym_calib_035_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} [inst_1 : HomotopicalAlgebra.CategoryWithWeakEquivalences C] (P : HomotopicalAlgebra.PathObject Y) [(HomotopicalAlgebra.weakEquivalences C).HasTwoOutOfThreeProperty] [(HomotopicalAlgebra.weakEquivalences C).ContainsIdentities] {f₀ f₁ : X ⟶ Y} (h : P.RightHomotopy f₀ f₁), HomotopicalAlgebra.WeakEquivalence f₀ ↔ HomotopicalAlgebra.WeakEquivalence f₁ :=
by aesop
#print axioms gym_calib_035_aesop
theorem gym_calib_035_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} [inst_1 : HomotopicalAlgebra.CategoryWithWeakEquivalences C] (P : HomotopicalAlgebra.PathObject Y) [(HomotopicalAlgebra.weakEquivalences C).HasTwoOutOfThreeProperty] [(HomotopicalAlgebra.weakEquivalences C).ContainsIdentities] {f₀ f₁ : X ⟶ Y} (h : P.RightHomotopy f₀ f₁), HomotopicalAlgebra.WeakEquivalence f₀ ↔ HomotopicalAlgebra.WeakEquivalence f₁ :=
by simp_all
#print axioms gym_calib_035_simp_all
theorem gym_calib_035_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X Y : C} [inst_1 : HomotopicalAlgebra.CategoryWithWeakEquivalences C] (P : HomotopicalAlgebra.PathObject Y) [(HomotopicalAlgebra.weakEquivalences C).HasTwoOutOfThreeProperty] [(HomotopicalAlgebra.weakEquivalences C).ContainsIdentities] {f₀ f₁ : X ⟶ Y} (h : P.RightHomotopy f₀ f₁), HomotopicalAlgebra.WeakEquivalence f₀ ↔ HomotopicalAlgebra.WeakEquivalence f₁ :=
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
#print axioms gym_calib_035_battery

theorem gym_calib_036_g2_decide : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} := by decide
theorem gym_calib_036_g2_norm_num : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} := by norm_num
theorem gym_calib_036_g2_rfl : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} := by rfl
theorem gym_calib_036_aesop : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} :=
by aesop
#print axioms gym_calib_036_aesop
theorem gym_calib_036_simp_all : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} :=
by simp_all
#print axioms gym_calib_036_simp_all
theorem gym_calib_036_battery : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} :=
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
#print axioms gym_calib_036_battery

theorem gym_calib_037_g2_decide : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} := by decide
theorem gym_calib_037_g2_norm_num : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} := by norm_num
theorem gym_calib_037_g2_rfl : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} := by rfl
theorem gym_calib_037_aesop : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} :=
by aesop
#print axioms gym_calib_037_aesop
theorem gym_calib_037_simp_all : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} :=
by simp_all
#print axioms gym_calib_037_simp_all
theorem gym_calib_037_battery : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} :=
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
#print axioms gym_calib_037_battery

theorem gym_calib_038_g2_decide : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s := by decide
theorem gym_calib_038_g2_norm_num : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s := by norm_num
theorem gym_calib_038_g2_rfl : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s := by rfl
theorem gym_calib_038_aesop : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s :=
by aesop
#print axioms gym_calib_038_aesop
theorem gym_calib_038_simp_all : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s :=
by simp_all
#print axioms gym_calib_038_simp_all
theorem gym_calib_038_battery : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s :=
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
#print axioms gym_calib_038_battery

theorem gym_calib_037_g2_decide : ∀ {M : Type u_1} [inst : TopologicalSpace M] {X : Type u_2} [inst_1 : TopologicalSpace X] [R1Space X] [inst_3 : MeasurableSpace X] [BorelSpace X] [inst_5 : SMul M X] [ContinuousSMul M X] {μ : MeasureTheory.Measure X} [MeasureTheory.IsFiniteMeasure μ] [μ.InnerRegular] [ErgodicSMul M X μ] {s : Set X}, MeasureTheory.NullMeasurableSet s μ → Dense {g | (fun x => g • x) ⁻¹' s =ᵐ[μ] s} → Filter.EventuallyConst s (MeasureTheory.ae μ) := by decide
theorem gym_calib_037_g2_norm_num : ∀ {M : Type u_1} [inst : TopologicalSpace M] {X : Type u_2} [inst_1 : TopologicalSpace X] [R1Space X] [inst_3 : MeasurableSpace X] [BorelSpace X] [inst_5 : SMul M X] [ContinuousSMul M X] {μ : MeasureTheory.Measure X} [MeasureTheory.IsFiniteMeasure μ] [μ.InnerRegular] [ErgodicSMul M X μ] {s : Set X}, MeasureTheory.NullMeasurableSet s μ → Dense {g | (fun x => g • x) ⁻¹' s =ᵐ[μ] s} → Filter.EventuallyConst s (MeasureTheory.ae μ) := by norm_num
theorem gym_calib_037_g2_rfl : ∀ {M : Type u_1} [inst : TopologicalSpace M] {X : Type u_2} [inst_1 : TopologicalSpace X] [R1Space X] [inst_3 : MeasurableSpace X] [BorelSpace X] [inst_5 : SMul M X] [ContinuousSMul M X] {μ : MeasureTheory.Measure X} [MeasureTheory.IsFiniteMeasure μ] [μ.InnerRegular] [ErgodicSMul M X μ] {s : Set X}, MeasureTheory.NullMeasurableSet s μ → Dense {g | (fun x => g • x) ⁻¹' s =ᵐ[μ] s} → Filter.EventuallyConst s (MeasureTheory.ae μ) := by rfl
theorem gym_calib_037_aesop : ∀ {M : Type u_1} [inst : TopologicalSpace M] {X : Type u_2} [inst_1 : TopologicalSpace X] [R1Space X] [inst_3 : MeasurableSpace X] [BorelSpace X] [inst_5 : SMul M X] [ContinuousSMul M X] {μ : MeasureTheory.Measure X} [MeasureTheory.IsFiniteMeasure μ] [μ.InnerRegular] [ErgodicSMul M X μ] {s : Set X}, MeasureTheory.NullMeasurableSet s μ → Dense {g | (fun x => g • x) ⁻¹' s =ᵐ[μ] s} → Filter.EventuallyConst s (MeasureTheory.ae μ) :=
by aesop
#print axioms gym_calib_037_aesop
theorem gym_calib_037_simp_all : ∀ {M : Type u_1} [inst : TopologicalSpace M] {X : Type u_2} [inst_1 : TopologicalSpace X] [R1Space X] [inst_3 : MeasurableSpace X] [BorelSpace X] [inst_5 : SMul M X] [ContinuousSMul M X] {μ : MeasureTheory.Measure X} [MeasureTheory.IsFiniteMeasure μ] [μ.InnerRegular] [ErgodicSMul M X μ] {s : Set X}, MeasureTheory.NullMeasurableSet s μ → Dense {g | (fun x => g • x) ⁻¹' s =ᵐ[μ] s} → Filter.EventuallyConst s (MeasureTheory.ae μ) :=
by simp_all
#print axioms gym_calib_037_simp_all
theorem gym_calib_037_battery : ∀ {M : Type u_1} [inst : TopologicalSpace M] {X : Type u_2} [inst_1 : TopologicalSpace X] [R1Space X] [inst_3 : MeasurableSpace X] [BorelSpace X] [inst_5 : SMul M X] [ContinuousSMul M X] {μ : MeasureTheory.Measure X} [MeasureTheory.IsFiniteMeasure μ] [μ.InnerRegular] [ErgodicSMul M X μ] {s : Set X}, MeasureTheory.NullMeasurableSet s μ → Dense {g | (fun x => g • x) ⁻¹' s =ᵐ[μ] s} → Filter.EventuallyConst s (MeasureTheory.ae μ) :=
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
#print axioms gym_calib_037_battery

theorem gym_calib_041_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ := by decide
theorem gym_calib_041_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ := by norm_num
theorem gym_calib_041_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ := by rfl
theorem gym_calib_041_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ :=
by aesop
#print axioms gym_calib_041_aesop
theorem gym_calib_041_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ :=
by simp_all
#print axioms gym_calib_041_simp_all
theorem gym_calib_041_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ :=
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
#print axioms gym_calib_041_battery

theorem gym_calib_042_g2_decide : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J := by decide
theorem gym_calib_042_g2_norm_num : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J := by norm_num
theorem gym_calib_042_g2_rfl : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J := by rfl
theorem gym_calib_042_aesop : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J :=
by aesop
#print axioms gym_calib_042_aesop
theorem gym_calib_042_simp_all : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J :=
by simp_all
#print axioms gym_calib_042_simp_all
theorem gym_calib_042_battery : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J :=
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
#print axioms gym_calib_042_battery

theorem gym_calib_043_g2_decide : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i : ι), B.form (P.root i) ≠ 0 := by decide
theorem gym_calib_043_g2_norm_num : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i : ι), B.form (P.root i) ≠ 0 := by norm_num
theorem gym_calib_043_g2_rfl : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i : ι), B.form (P.root i) ≠ 0 := by rfl
theorem gym_calib_043_aesop : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i : ι), B.form (P.root i) ≠ 0 :=
by aesop
#print axioms gym_calib_043_aesop
theorem gym_calib_043_simp_all : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i : ι), B.form (P.root i) ≠ 0 :=
by simp_all
#print axioms gym_calib_043_simp_all
theorem gym_calib_043_battery : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i : ι), B.form (P.root i) ≠ 0 :=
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
#print axioms gym_calib_043_battery

theorem gym_calib_044_g2_decide : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i j : ι), 2 * (B.form (P.root i)) (P.root j) = P.pairing i j * (B.form (P.root j)) (P.root j) := by decide
theorem gym_calib_044_g2_norm_num : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i j : ι), 2 * (B.form (P.root i)) (P.root j) = P.pairing i j * (B.form (P.root j)) (P.root j) := by norm_num
theorem gym_calib_044_g2_rfl : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i j : ι), 2 * (B.form (P.root i)) (P.root j) = P.pairing i j * (B.form (P.root j)) (P.root j) := by rfl
theorem gym_calib_044_aesop : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i j : ι), 2 * (B.form (P.root i)) (P.root j) = P.pairing i j * (B.form (P.root j)) (P.root j) :=
by aesop
#print axioms gym_calib_044_aesop
theorem gym_calib_044_simp_all : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i j : ι), 2 * (B.form (P.root i)) (P.root j) = P.pairing i j * (B.form (P.root j)) (P.root j) :=
by simp_all
#print axioms gym_calib_044_simp_all
theorem gym_calib_044_battery : ∀ {ι : Type u_1} {R : Type u_2} {M : Type u_3} {N : Type u_4} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] [inst_3 : AddCommGroup N] [inst_4 : Module R N] {P : RootPairing ι R M N} (B : P.InvariantForm) (i j : ι), 2 * (B.form (P.root i)) (P.root j) = P.pairing i j * (B.form (P.root j)) (P.root j) :=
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
#print axioms gym_calib_044_battery
