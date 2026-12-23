import Mathlib.Algebra.Module.DedekindDomain
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_026 : ∀ {R : Type u_1} [inst : CommRing R] [inst_1 : IsDedekindDomain R] {M : Type u_2} [inst_2 : AddCommGroup M] [inst_3 : Module R M] [Module.Finite R M], Module.IsTorsion R M → DirectSum.IsInternal fun p => Submodule.torsionBySet R M ↑(↑p ^ Multiset.count (↑p) (UniqueFactorizationMonoid.factors ⊤.annihilator)) :=
by sorry
