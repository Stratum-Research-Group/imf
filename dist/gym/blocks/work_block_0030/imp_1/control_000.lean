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

universe u_1

theorem gym_control_001 : ¬ (∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l) :=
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
