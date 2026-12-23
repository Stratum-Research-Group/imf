import Mathlib.Algebra.ContinuedFractions.Translations
import Mathlib.Algebra.Lie.Weights.Cartan
import Mathlib.Algebra.MonoidAlgebra.Division
import Mathlib.Analysis.Asymptotics.ExpGrowth
import Mathlib.Combinatorics.KatonaCircle
import Mathlib.Computability.StateTransition
import Mathlib.Computability.TuringMachine.StackTuringMachine
import Mathlib.FieldTheory.RatFunc.Luroth
import Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions
import Mathlib.LinearAlgebra.Matrix.Echelon.Decomposition
import Mathlib.Logic.Hydra
import Mathlib.MeasureTheory.Integral.CircleAverage
import Mathlib.MeasureTheory.Measure.Typeclasses.ZeroOne
import Mathlib.NumberTheory.HeckeRing.Defs
import Mathlib.RingTheory.TwoSidedIdeal.Lattice
import Mathlib.SetTheory.Cardinal.EventuallyConst
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.EMetricSpace.PairReduction

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_control_002 : ¬ (∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u)) :=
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
