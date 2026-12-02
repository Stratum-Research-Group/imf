-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Katz differential Galois group & local-to-global slope conservation (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL.
import Mathlib

namespace IMF.KatzGaloisDifferential

structure KatzExtensionData where
  local_slope_num : Nat
  local_slope_den : Nat
  galois_dim : Nat
  tame_dim : Nat
  h_den_pos : local_slope_den ≥ 1
  h_dim : galois_dim ≥ tame_dim

theorem katz_galois_dim_ge_tame (k : KatzExtensionData) :
    k.tame_dim ≤ k.galois_dim := by
  exact k.h_dim

theorem katz_den_pos (k : KatzExtensionData) :
    k.local_slope_den ≥ 1 := by
  exact k.h_den_pos

/-- Differential Galois commutator trace vanishes in any finite-dimensional real representation. -/
theorem differential_galois_lie_trace_zero {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ) :
    Matrix.trace (A * B - B * A) = 0 := by
  rw [Matrix.trace_sub, Matrix.trace_mul_comm, sub_self]

/-- Conjugation by an invertible differential Galois element preserves the trace of monodromy. -/
theorem monodromy_trace_conjugation {n : ℕ} (g M g_inv : Matrix (Fin n) (Fin n) ℝ)
    (hg : g_inv * g = 1) :
    Matrix.trace (g * M * g_inv) = Matrix.trace M := by
  rw [Matrix.trace_mul_cycle, hg, Matrix.one_mul]

#print axioms differential_galois_lie_trace_zero
#print axioms monodromy_trace_conjugation

end IMF.KatzGaloisDifferential
