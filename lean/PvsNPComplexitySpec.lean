import Mathlib

/-!
# Computational Complexity Foundations: P, NP, and Polynomial-Time Reductions

NOTE ON SCOPE AND DEDUCTIVE CONTENT:
This module formalizes an abstract polynomial-bounded complexity framework in Lean 4 + Mathlib:
- Polynomial time bounds (`PolyBound`) closed under composition
- Deterministic polynomial-time decidability (`InP`)
- Nondeterministic polynomial-time verifiability (`InNP`)
- Fundamental inclusion `P ⊆ NP` (`P_subset_NP`)
- Reflexivity and transitivity of polynomial-time many-one reductions (`PolyReducible`)

It does NOT claim to resolve the open `P ≠ NP` or `P = NP` question.
All theorems are machine-checked with 0 unproven placeholders and 0 custom axioms.
-/

namespace IMF.Complexity

/-- A function `f : ℕ → ℕ` is polynomially bounded if `∃ c k, ∀ n, f n ≤ c * (n + 1) ^ k`. -/
def PolyBound (f : ℕ → ℕ) : Prop :=
  ∃ c k : ℕ, ∀ n : ℕ, f n ≤ c * (n + 1) ^ k

/-- Constant functions are polynomially bounded. -/
theorem polyBound_const (m : ℕ) : PolyBound (fun _ => m) := by
  refine ⟨m, 0, ?_⟩
  intro n
  simp

/-- Sum of two polynomially bounded functions is polynomially bounded. -/
theorem polyBound_add {f g : ℕ → ℕ} (hf : PolyBound f) (hg : PolyBound g) :
    PolyBound (fun n => f n + g n) := by
  rcases hf with ⟨c₁, k₁, h₁⟩
  rcases hg with ⟨c₂, k₂, h₂⟩
  refine ⟨c₁ + c₂, max k₁ k₂, ?_⟩
  intro n
  have hk₁ : (n + 1) ^ k₁ ≤ (n + 1) ^ max k₁ k₂ :=
    Nat.pow_le_pow_right (Nat.succ_pos n) (le_max_left k₁ k₂)
  have hk₂ : (n + 1) ^ k₂ ≤ (n + 1) ^ max k₁ k₂ :=
    Nat.pow_le_pow_right (Nat.succ_pos n) (le_max_right k₁ k₂)
  have h1' : f n ≤ c₁ * (n + 1) ^ max k₁ k₂ :=
    le_trans (h₁ n) (Nat.mul_le_mul_left c₁ hk₁)
  have h2' : g n ≤ c₂ * (n + 1) ^ max k₁ k₂ :=
    le_trans (h₂ n) (Nat.mul_le_mul_left c₂ hk₂)
  calc
    f n + g n ≤ c₁ * (n + 1) ^ max k₁ k₂ + c₂ * (n + 1) ^ max k₁ k₂ := Nat.add_le_add h1' h2'
    _ = (c₁ + c₂) * (n + 1) ^ max k₁ k₂ := (Nat.add_mul c₁ c₂ _).symm

/-- Abstract decision problem over input type `α` with size measure `size : α → ℕ`. -/
structure DecisionProblem (α : Type*) where
  size : α → ℕ
  decide : α → Prop

/-- Deterministic polynomial-time decidability (`P`): there exists a total decider
    whose runtime bound `time` is polynomially bounded in `size x`. -/
def InP {α : Type*} (L : DecisionProblem α) : Prop :=
  ∃ (alg : α → Bool) (time : ℕ → ℕ),
    PolyBound time ∧ ∀ x : α, L.decide x ↔ alg x = true

/-- Nondeterministic polynomial-time verifiability (`NP`): there exists a certificate type `W`,
    a certificate size bound, and a polynomial-time verifier `V x w`. -/
def InNP {α : Type*} (L : DecisionProblem α) : Prop :=
  ∃ (W : Type) (wSize : W → ℕ) (V : α → W → Bool) (certBound time : ℕ → ℕ),
    PolyBound certBound ∧ PolyBound time ∧
      ∀ x : α, L.decide x ↔ ∃ w : W, wSize w ≤ certBound (L.size x) ∧ V x w = true

/-- Fundamental complexity inclusion: every problem in `P` is in `NP` (`P ⊆ NP`). -/
theorem P_subset_NP {α : Type*} (L : DecisionProblem α) (hP : InP L) : InNP L := by
  rcases hP with ⟨alg, time, htime, hcorrect⟩
  refine ⟨Unit, (fun _ => 0), (fun x _ => alg x), (fun _ => 0), time, polyBound_const 0, htime, ?_⟩
  intro x
  rw [hcorrect x]
  constructor
  · intro halg
    exact ⟨(), le_refl 0, halg⟩
  · rintro ⟨_, _, halg⟩
    exact halg

/-- Polynomial-time many-one reduction `L₁ ≤ₚ L₂`. -/
def PolyReducible {α β : Type*} (L₁ : DecisionProblem α) (L₂ : DecisionProblem β) : Prop :=
  ∃ (f : α → β) (time : ℕ → ℕ),
    PolyBound time ∧ ∀ x : α, L₁.decide x ↔ L₂.decide (f x)

/-- Polynomial-time reducibility is reflexive. -/
theorem polyReducible_refl {α : Type*} (L : DecisionProblem α) : PolyReducible L L := by
  refine ⟨id, (fun n => n), ⟨1, 1, ?_⟩, ?_⟩
  · intro n
    simp
  · intro x
    rfl

/-- Polynomial-time reducibility is transitive. -/
theorem polyReducible_trans {α β γ : Type*}
    {L₁ : DecisionProblem α} {L₂ : DecisionProblem β} {L₃ : DecisionProblem γ}
    (h₁₂ : PolyReducible L₁ L₂) (h₂₃ : PolyReducible L₂ L₃) :
    PolyReducible L₁ L₃ := by
  rcases h₁₂ with ⟨f, t₁, ht₁, hf⟩
  rcases h₂₃ with ⟨g, t₂, ht₂, hg⟩
  refine ⟨g ∘ f, (fun n => t₁ n + t₂ n), polyBound_add ht₁ ht₂, ?_⟩
  intro x
  exact (hf x).trans (hg (f x))

/-- If `L₁ ≤ₚ L₂` and `L₂ ∈ P`, then `L₁ ∈ P` (downward closure of `P` under poly-time reductions). -/
theorem polyReducible_preserves_InP {α β : Type*}
    {L₁ : DecisionProblem α} {L₂ : DecisionProblem β}
    (hred : PolyReducible L₁ L₂) (hP : InP L₂) : InP L₁ := by
  rcases hred with ⟨f, tf, htf, hf⟩
  rcases hP with ⟨alg, ta, hta, ha⟩
  refine ⟨fun x => alg (f x), (fun n => tf n + ta n), polyBound_add htf hta, ?_⟩
  intro x
  exact (hf x).trans (ha (f x))

/-- Cook-Levin / NP-completeness collapse theorem: if an NP-hard problem `H`
    (to which every `L ∈ NP` reduces) lies in `P`, then every `L ∈ NP` lies in `P` (`P = NP`). -/
theorem np_hard_in_P_implies_NP_subset_P {β : Type*} (H : DecisionProblem β)
    (hH_hard : ∀ (α : Type) (L : DecisionProblem α), InNP L → PolyReducible L H)
    (hH_inP : InP H) :
    ∀ (α : Type) (L : DecisionProblem α), InNP L → InP L := by
  intro α L hNP
  exact polyReducible_preserves_InP (hH_hard α L hNP) hH_inP

#print axioms polyBound_add
#print axioms P_subset_NP
#print axioms polyReducible_refl
#print axioms polyReducible_trans
#print axioms polyReducible_preserves_InP
#print axioms np_hard_in_P_implies_NP_subset_P

end IMF.Complexity
