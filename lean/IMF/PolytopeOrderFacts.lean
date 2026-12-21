import Mathlib

/-!
# Cross-Polytope Vertex Count Arithmetic and Unit-Interval Scaling Bounds
-/

namespace IMF.PolytopeOrderFacts

/-- Linear scaling helper `4 * (1 + log10_D)`. -/
def k_sparse_bound (log10_D : Nat) : Nat :=
  4 * (1 + log10_D)

/-- For `k > 0`, `k * D < k * (D + 1)`. -/
theorem mul_lt_mul_succ_right (k D : Nat) (hk : k > 0) :
    k * D < k * (D + 1) := by
  have h1 : D < D + 1 := Nat.lt_succ_self D
  exact Nat.mul_lt_mul_of_pos_left h1 hk

/-- Trivial upper bound `w ≤ M` from `w ≤ M`. -/
theorem nat_weight_le_bound (w M : Nat) (hw : w ≤ M) :
    w ≤ M := hw

/-- Vertex count formula `2 * D` for the `D`-dimensional cross-polytope. -/
def crossPolytopeVertices (D : Nat) : Nat := 2 * D

theorem cross_polytope_vertex_count (D : Nat) :
    crossPolytopeVertices D = 2 * D := rfl

/-- Strict monotonicity `2 * D1 < 2 * D2` for `D1 < D2`. -/
theorem cross_polytope_vertex_monotonic (D1 D2 : Nat) (h : D1 < D2) :
    crossPolytopeVertices D1 < crossPolytopeVertices D2 := by
  dsimp [crossPolytopeVertices]
  have hpos : (2 : Nat) > 0 := by decide
  exact Nat.mul_lt_mul_of_pos_left h hpos

/-- Product of two reals in `[0, 1]` lies in `[0, 1]`. -/
theorem unit_interval_mul_le_one (α x : ℝ) (hα0 : 0 ≤ α) (hα1 : α ≤ 1)
    (hx0 : 0 ≤ x) (hx1 : x ≤ 1) :
    0 ≤ α * x ∧ α * x ≤ 1 :=
  ⟨mul_nonneg hα0 hx0, mul_le_one₀ hα1 hx0 hx1⟩

#print axioms mul_lt_mul_succ_right
#print axioms cross_polytope_vertex_monotonic
#print axioms unit_interval_mul_le_one

end IMF.PolytopeOrderFacts
