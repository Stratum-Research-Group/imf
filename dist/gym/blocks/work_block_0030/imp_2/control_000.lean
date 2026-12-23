import Mathlib.Algebra.ContinuedFractions.Translations
import Mathlib.Algebra.Homology.DerivedCategory.Basic
import Mathlib.Algebra.Lie.Cochain
import Mathlib.Algebra.Lie.Weights.Cartan
import Mathlib.Algebra.Module.ZMod
import Mathlib.AlgebraicTopology.DoldKan.PInfty
import Mathlib.CategoryTheory.FiberedCategory.Fiber
import Mathlib.CategoryTheory.Limits.IndYoneda
import Mathlib.CategoryTheory.Shift.Quotient
import Mathlib.CategoryTheory.Sites.EffectiveEpimorphic
import Mathlib.Combinatorics.KatonaCircle
import Mathlib.Data.Fin.Pigeonhole
import Mathlib.Data.Part
import Mathlib.FieldTheory.RatFunc.Luroth
import Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions
import Mathlib.LinearAlgebra.Matrix.AbsoluteValue
import Mathlib.Logic.Hydra
import Mathlib.MeasureTheory.Covering.OneDim
import Mathlib.MeasureTheory.Function.ConditionalExpectation.AEMeasurable
import Mathlib.MeasureTheory.Integral.CircleAverage
import Mathlib.MeasureTheory.Measure.Typeclasses.ZeroOne
import Mathlib.NumberTheory.EllipticDivisibilitySequence
import Mathlib.RingTheory.Localization.Pi
import Mathlib.RingTheory.MvPowerSeries.Equiv
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.EMetricSpace.PairReduction

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_control_002 : ¬ (∀ {R : Type u_1} [inst : CommRing R] {W : ℤ → R}, Function.Odd W → ∀ (a b : ℤ), -IsEllipticNet.atom W a b = IsEllipticNet.atom W b a) :=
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
