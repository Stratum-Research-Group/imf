import Mathlib.Algebra.ContinuedFractions.Translations
import Mathlib.Algebra.Lie.Weights.Cartan
import Mathlib.Algebra.MonoidAlgebra.Division
import Mathlib.Algebra.MonoidAlgebra.NoZeroDivisors
import Mathlib.Analysis.Asymptotics.ExpGrowth
import Mathlib.CategoryTheory.Monad.Equalizer
import Mathlib.CategoryTheory.ObjectProperty.ColimitsCardinalClosure
import Mathlib.CategoryTheory.Presentable.StrongGenerator
import Mathlib.Combinatorics.KatonaCircle
import Mathlib.Combinatorics.SimpleGraph.Coloring.EdgeLabeling
import Mathlib.Computability.StateTransition
import Mathlib.Computability.TuringMachine.StackTuringMachine
import Mathlib.Data.Finsupp.SMul
import Mathlib.Data.Finsupp.Sigma
import Mathlib.Data.Set.Finite.Range
import Mathlib.Dynamics.Ergodic.Action.OfMinimal
import Mathlib.FieldTheory.RatFunc.Luroth
import Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions
import Mathlib.LinearAlgebra.Matrix.Echelon.Decomposition
import Mathlib.LinearAlgebra.Matrix.GeneralLinearGroup.FinTwo
import Mathlib.LinearAlgebra.Multilinear.TensorProduct
import Mathlib.LinearAlgebra.RootSystem.RootPositive
import Mathlib.Logic.Equiv.Nat
import Mathlib.Logic.Hydra
import Mathlib.MeasureTheory.Integral.CircleAverage
import Mathlib.MeasureTheory.Measure.Typeclasses.ZeroOne
import Mathlib.MeasureTheory.OuterMeasure.AE
import Mathlib.NumberTheory.HeckeRing.Defs
import Mathlib.Order.CompleteLattice.Defs
import Mathlib.RingTheory.Artinian.Defs
import Mathlib.RingTheory.Extension.Presentation.Submersive
import Mathlib.RingTheory.TwoSidedIdeal.Lattice
import Mathlib.SetTheory.Cardinal.EventuallyConst
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.EMetricSpace.PairReduction

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5

theorem gym_calib_045_g2_decide : ∀ {R : Type u_1} {A : Type u_2} [inst : Semiring R] [inst_1 : Mul A] {f g : MonoidAlgebra R A} {a0 b0 : A}, UniqueMul f.coeff.support g.coeff.support a0 b0 → (f * g).coeff (a0 * b0) = f.coeff a0 * g.coeff b0 := by decide
theorem gym_calib_045_g2_norm_num : ∀ {R : Type u_1} {A : Type u_2} [inst : Semiring R] [inst_1 : Mul A] {f g : MonoidAlgebra R A} {a0 b0 : A}, UniqueMul f.coeff.support g.coeff.support a0 b0 → (f * g).coeff (a0 * b0) = f.coeff a0 * g.coeff b0 := by norm_num
theorem gym_calib_045_g2_rfl : ∀ {R : Type u_1} {A : Type u_2} [inst : Semiring R] [inst_1 : Mul A] {f g : MonoidAlgebra R A} {a0 b0 : A}, UniqueMul f.coeff.support g.coeff.support a0 b0 → (f * g).coeff (a0 * b0) = f.coeff a0 * g.coeff b0 := by rfl
theorem gym_calib_045_aesop : ∀ {R : Type u_1} {A : Type u_2} [inst : Semiring R] [inst_1 : Mul A] {f g : MonoidAlgebra R A} {a0 b0 : A}, UniqueMul f.coeff.support g.coeff.support a0 b0 → (f * g).coeff (a0 * b0) = f.coeff a0 * g.coeff b0 :=
by aesop
#print axioms gym_calib_045_aesop
theorem gym_calib_045_simp_all : ∀ {R : Type u_1} {A : Type u_2} [inst : Semiring R] [inst_1 : Mul A] {f g : MonoidAlgebra R A} {a0 b0 : A}, UniqueMul f.coeff.support g.coeff.support a0 b0 → (f * g).coeff (a0 * b0) = f.coeff a0 * g.coeff b0 :=
by simp_all
#print axioms gym_calib_045_simp_all
theorem gym_calib_045_battery : ∀ {R : Type u_1} {A : Type u_2} [inst : Semiring R] [inst_1 : Mul A] {f g : MonoidAlgebra R A} {a0 b0 : A}, UniqueMul f.coeff.support g.coeff.support a0 b0 → (f * g).coeff (a0 * b0) = f.coeff a0 * g.coeff b0 :=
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
#print axioms gym_calib_045_battery

theorem gym_calib_046_g2_decide : ∀ {α : Type u_1} {ι : Sort u_2} (f : ι → α) [Finite ι], (Set.range f).Finite := by decide
theorem gym_calib_046_g2_norm_num : ∀ {α : Type u_1} {ι : Sort u_2} (f : ι → α) [Finite ι], (Set.range f).Finite := by norm_num
theorem gym_calib_046_g2_rfl : ∀ {α : Type u_1} {ι : Sort u_2} (f : ι → α) [Finite ι], (Set.range f).Finite := by rfl
theorem gym_calib_046_aesop : ∀ {α : Type u_1} {ι : Sort u_2} (f : ι → α) [Finite ι], (Set.range f).Finite :=
by aesop
#print axioms gym_calib_046_aesop
theorem gym_calib_046_simp_all : ∀ {α : Type u_1} {ι : Sort u_2} (f : ι → α) [Finite ι], (Set.range f).Finite :=
by simp_all
#print axioms gym_calib_046_simp_all
theorem gym_calib_046_battery : ∀ {α : Type u_1} {ι : Sort u_2} (f : ι → α) [Finite ι], (Set.range f).Finite :=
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
#print axioms gym_calib_046_battery

theorem gym_calib_047_g2_decide : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite := by decide
theorem gym_calib_047_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite := by norm_num
theorem gym_calib_047_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite := by rfl
theorem gym_calib_047_aesop : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite :=
by aesop
#print axioms gym_calib_047_aesop
theorem gym_calib_047_simp_all : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite :=
by simp_all
#print axioms gym_calib_047_simp_all
theorem gym_calib_047_battery : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite :=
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
#print axioms gym_calib_047_battery

theorem gym_calib_048_g2_decide : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 := by decide
theorem gym_calib_048_g2_norm_num : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 := by norm_num
theorem gym_calib_048_g2_rfl : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 := by rfl
theorem gym_calib_048_aesop : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 :=
by aesop
#print axioms gym_calib_048_aesop
theorem gym_calib_048_simp_all : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 :=
by simp_all
#print axioms gym_calib_048_simp_all
theorem gym_calib_048_battery : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 :=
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
#print axioms gym_calib_048_battery

theorem gym_calib_045_g2_decide : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 := by decide
theorem gym_calib_045_g2_norm_num : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 := by norm_num
theorem gym_calib_045_g2_rfl : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 := by rfl
theorem gym_calib_045_aesop : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 :=
by aesop
#print axioms gym_calib_045_aesop
theorem gym_calib_045_simp_all : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 :=
by simp_all
#print axioms gym_calib_045_simp_all
theorem gym_calib_045_battery : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 :=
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
#print axioms gym_calib_045_battery

theorem gym_calib_052_g2_decide : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] (s : Set α), IsLUB s (SupSet.sSup s) := by decide
theorem gym_calib_052_g2_norm_num : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] (s : Set α), IsLUB s (SupSet.sSup s) := by norm_num
theorem gym_calib_052_g2_rfl : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] (s : Set α), IsLUB s (SupSet.sSup s) := by rfl
theorem gym_calib_052_aesop : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] (s : Set α), IsLUB s (SupSet.sSup s) :=
by aesop
#print axioms gym_calib_052_aesop
theorem gym_calib_052_simp_all : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] (s : Set α), IsLUB s (SupSet.sSup s) :=
by simp_all
#print axioms gym_calib_052_simp_all
theorem gym_calib_052_battery : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] (s : Set α), IsLUB s (SupSet.sSup s) :=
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
#print axioms gym_calib_052_battery

theorem gym_calib_053_g2_decide : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] {s : Set α} {a : α}, a ∈ s → a ≤ SupSet.sSup s := by decide
theorem gym_calib_053_g2_norm_num : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] {s : Set α} {a : α}, a ∈ s → a ≤ SupSet.sSup s := by norm_num
theorem gym_calib_053_g2_rfl : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] {s : Set α} {a : α}, a ∈ s → a ≤ SupSet.sSup s := by rfl
theorem gym_calib_053_aesop : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] {s : Set α} {a : α}, a ∈ s → a ≤ SupSet.sSup s :=
by aesop
#print axioms gym_calib_053_aesop
theorem gym_calib_053_simp_all : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] {s : Set α} {a : α}, a ∈ s → a ≤ SupSet.sSup s :=
by simp_all
#print axioms gym_calib_053_simp_all
theorem gym_calib_053_battery : ∀ {α : Type u_1} [inst : CompleteSemilatticeSup α] {s : Set α} {a : α}, a ∈ s → a ≤ SupSet.sSup s :=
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
#print axioms gym_calib_053_battery

theorem gym_calib_054_g2_decide : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ := by decide
theorem gym_calib_054_g2_norm_num : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ := by norm_num
theorem gym_calib_054_g2_rfl : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ := by rfl
theorem gym_calib_054_aesop : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ :=
by aesop
#print axioms gym_calib_054_aesop
theorem gym_calib_054_simp_all : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ :=
by simp_all
#print axioms gym_calib_054_simp_all
theorem gym_calib_054_battery : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ :=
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
#print axioms gym_calib_054_battery

theorem gym_calib_056_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.topMap X) = CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.bottomMap X) := by decide
theorem gym_calib_056_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.topMap X) = CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.bottomMap X) := by norm_num
theorem gym_calib_056_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.topMap X) = CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.bottomMap X) := by rfl
theorem gym_calib_056_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.topMap X) = CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.bottomMap X) :=
by aesop
#print axioms gym_calib_056_aesop
theorem gym_calib_056_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.topMap X) = CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.bottomMap X) :=
by simp_all
#print axioms gym_calib_056_simp_all
theorem gym_calib_056_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.topMap X) = CategoryTheory.CategoryStruct.comp (CategoryTheory.Comonad.CofreeEqualizer.ι X) (CategoryTheory.Comonad.CofreeEqualizer.bottomMap X) :=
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
#print axioms gym_calib_056_battery

theorem gym_calib_057_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), (CategoryTheory.Comonad.beckFork X).ι = X.a := by decide
theorem gym_calib_057_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), (CategoryTheory.Comonad.beckFork X).ι = X.a := by norm_num
theorem gym_calib_057_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), (CategoryTheory.Comonad.beckFork X).ι = X.a := by rfl
theorem gym_calib_057_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), (CategoryTheory.Comonad.beckFork X).ι = X.a :=
by aesop
#print axioms gym_calib_057_aesop
theorem gym_calib_057_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), (CategoryTheory.Comonad.beckFork X).ι = X.a :=
by simp_all
#print axioms gym_calib_057_simp_all
theorem gym_calib_057_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {T : CategoryTheory.Comonad C} (X : T.Coalgebra), (CategoryTheory.Comonad.beckFork X).ι = X.a :=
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
#print axioms gym_calib_057_battery

theorem gym_calib_051_g2_decide : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) := by decide
theorem gym_calib_051_g2_norm_num : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) := by norm_num
theorem gym_calib_051_g2_rfl : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) := by rfl
theorem gym_calib_051_aesop : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) :=
by aesop
#print axioms gym_calib_051_aesop
theorem gym_calib_051_simp_all : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) :=
by simp_all
#print axioms gym_calib_051_simp_all
theorem gym_calib_051_battery : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) :=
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
#print axioms gym_calib_051_battery

theorem gym_calib_052_g2_decide : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card := by decide
theorem gym_calib_052_g2_norm_num : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card := by norm_num
theorem gym_calib_052_g2_rfl : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card := by rfl
theorem gym_calib_052_aesop : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card :=
by aesop
#print axioms gym_calib_052_aesop
theorem gym_calib_052_simp_all : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card :=
by simp_all
#print axioms gym_calib_052_simp_all
theorem gym_calib_052_battery : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card :=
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
#print axioms gym_calib_052_battery

theorem gym_calib_054_g2_decide : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ := by decide
theorem gym_calib_054_g2_norm_num : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ := by norm_num
theorem gym_calib_054_g2_rfl : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ := by rfl
theorem gym_calib_054_aesop : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ :=
by aesop
#print axioms gym_calib_054_aesop
theorem gym_calib_054_simp_all : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ :=
by simp_all
#print axioms gym_calib_054_simp_all
theorem gym_calib_054_battery : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ :=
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
#print axioms gym_calib_054_battery

theorem gym_calib_056_g2_decide : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G), (x.divOf g).coeff.support = x.coeff.support.preimage (fun x => g + x) ⋯ := by decide
theorem gym_calib_056_g2_norm_num : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G), (x.divOf g).coeff.support = x.coeff.support.preimage (fun x => g + x) ⋯ := by norm_num
theorem gym_calib_056_g2_rfl : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G), (x.divOf g).coeff.support = x.coeff.support.preimage (fun x => g + x) ⋯ := by rfl
theorem gym_calib_056_aesop : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G), (x.divOf g).coeff.support = x.coeff.support.preimage (fun x => g + x) ⋯ :=
by aesop
#print axioms gym_calib_056_aesop
theorem gym_calib_056_simp_all : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G), (x.divOf g).coeff.support = x.coeff.support.preimage (fun x => g + x) ⋯ :=
by simp_all
#print axioms gym_calib_056_simp_all
theorem gym_calib_056_battery : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G), (x.divOf g).coeff.support = x.coeff.support.preimage (fun x => g + x) ⋯ :=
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
#print axioms gym_calib_056_battery

theorem gym_calib_058_g2_decide : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b := by decide
theorem gym_calib_058_g2_norm_num : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b := by norm_num
theorem gym_calib_058_g2_rfl : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b := by rfl
theorem gym_calib_058_aesop : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b :=
by aesop
#print axioms gym_calib_058_aesop
theorem gym_calib_058_simp_all : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b :=
by simp_all
#print axioms gym_calib_058_simp_all
theorem gym_calib_058_battery : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b :=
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
#print axioms gym_calib_058_battery

theorem gym_calib_059_g2_decide : ∀ {R : Type u_1} [inst : NonUnitalNonAssocRing R] {I J : TwoSidedIdeal R} {x : R}, x ∈ I → x ∈ I ⊔ J := by decide
theorem gym_calib_059_g2_norm_num : ∀ {R : Type u_1} [inst : NonUnitalNonAssocRing R] {I J : TwoSidedIdeal R} {x : R}, x ∈ I → x ∈ I ⊔ J := by norm_num
theorem gym_calib_059_g2_rfl : ∀ {R : Type u_1} [inst : NonUnitalNonAssocRing R] {I J : TwoSidedIdeal R} {x : R}, x ∈ I → x ∈ I ⊔ J := by rfl
theorem gym_calib_059_aesop : ∀ {R : Type u_1} [inst : NonUnitalNonAssocRing R] {I J : TwoSidedIdeal R} {x : R}, x ∈ I → x ∈ I ⊔ J :=
by aesop
#print axioms gym_calib_059_aesop
theorem gym_calib_059_simp_all : ∀ {R : Type u_1} [inst : NonUnitalNonAssocRing R] {I J : TwoSidedIdeal R} {x : R}, x ∈ I → x ∈ I ⊔ J :=
by simp_all
#print axioms gym_calib_059_simp_all
theorem gym_calib_059_battery : ∀ {R : Type u_1} [inst : NonUnitalNonAssocRing R] {I J : TwoSidedIdeal R} {x : R}, x ∈ I → x ∈ I ⊔ J :=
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
#print axioms gym_calib_059_battery

theorem gym_calib_060_g2_decide : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop := by decide
theorem gym_calib_060_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop := by norm_num
theorem gym_calib_060_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop := by rfl
theorem gym_calib_060_aesop : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop :=
by aesop
#print axioms gym_calib_060_aesop
theorem gym_calib_060_simp_all : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop :=
by simp_all
#print axioms gym_calib_060_simp_all
theorem gym_calib_060_battery : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop :=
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
#print axioms gym_calib_060_battery

theorem gym_calib_061_g2_decide : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop := by decide
theorem gym_calib_061_g2_norm_num : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop := by norm_num
theorem gym_calib_061_g2_rfl : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop := by rfl
theorem gym_calib_061_aesop : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop :=
by aesop
#print axioms gym_calib_061_aesop
theorem gym_calib_061_simp_all : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop :=
by simp_all
#print axioms gym_calib_061_simp_all
theorem gym_calib_061_battery : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop :=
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
#print axioms gym_calib_061_battery

theorem gym_calib_059_g2_decide : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 := by decide
theorem gym_calib_059_g2_norm_num : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 := by norm_num
theorem gym_calib_059_g2_rfl : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 := by rfl
theorem gym_calib_059_aesop : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 :=
by aesop
#print axioms gym_calib_059_aesop
theorem gym_calib_059_simp_all : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 :=
by simp_all
#print axioms gym_calib_059_simp_all
theorem gym_calib_059_battery : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 :=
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
#print axioms gym_calib_059_battery

theorem gym_calib_060_g2_decide : ∀ {α : Type u_1} {mα : MeasurableSpace α} {μ : MeasureTheory.Measure α} [MeasureTheory.IsZeroOneMeasure μ], (∃ s, μ s = 1) ↔ μ Set.univ = 1 := by decide
theorem gym_calib_060_g2_norm_num : ∀ {α : Type u_1} {mα : MeasurableSpace α} {μ : MeasureTheory.Measure α} [MeasureTheory.IsZeroOneMeasure μ], (∃ s, μ s = 1) ↔ μ Set.univ = 1 := by norm_num
theorem gym_calib_060_g2_rfl : ∀ {α : Type u_1} {mα : MeasurableSpace α} {μ : MeasureTheory.Measure α} [MeasureTheory.IsZeroOneMeasure μ], (∃ s, μ s = 1) ↔ μ Set.univ = 1 := by rfl
theorem gym_calib_060_aesop : ∀ {α : Type u_1} {mα : MeasurableSpace α} {μ : MeasureTheory.Measure α} [MeasureTheory.IsZeroOneMeasure μ], (∃ s, μ s = 1) ↔ μ Set.univ = 1 :=
by aesop
#print axioms gym_calib_060_aesop
theorem gym_calib_060_simp_all : ∀ {α : Type u_1} {mα : MeasurableSpace α} {μ : MeasureTheory.Measure α} [MeasureTheory.IsZeroOneMeasure μ], (∃ s, μ s = 1) ↔ μ Set.univ = 1 :=
by simp_all
#print axioms gym_calib_060_simp_all
theorem gym_calib_060_battery : ∀ {α : Type u_1} {mα : MeasurableSpace α} {μ : MeasureTheory.Measure α} [MeasureTheory.IsZeroOneMeasure μ], (∃ s, μ s = 1) ↔ μ Set.univ = 1 :=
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
#print axioms gym_calib_060_battery
