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

example (p : Prop) (h : p) : p :=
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

