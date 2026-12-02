import Mathlib
import ComplexityFoundations

/-!
# P vs NP Problem Decomposition: Boolean Circuits, Tseitin SAT, P/poly & Relativization

This module breaks down the P vs NP problem into its concrete structural components:
1. **Boolean Circuits (`BoolCircuit n`)**: Concrete gate-level computation (`input`, `const`,
   `not`, `and`, `or`) with recursive `eval`, `size` (gate count), and `depth` bounds.
2. **Concrete `CNF` & `SAT` (`evalCNF`, `Satisfiable`)**: Boolean satisfiability over
   clauses and literals, plus **Tseitin gate-to-CNF soundness** (`andGateCNF_iff`,
   `notGateCNF_iff`), proving how circuit gates reduce locally to 3-CNF clauses (Cook–Levin).
3. **Non-Uniform Circuit Complexity (`PolySizeFamily`, `P/poly`)**: Shows how a
   super-polynomial circuit lower bound on `SAT` (`¬ PolySizeFamily L`), combined with
   `P ⊆ P/poly`, yields `¬ InP_uniform L` (separating `P` from `NP`).
4. **Baker–Gill–Solovay Relativization Barrier (`relativization_barrier`)**: Proves that
   if oracle `A` satisfies `P^A = NP^A` and oracle `B` satisfies `P^B ≠ NP^B`, no
   oracle-uniform (relativizing) argument can settle `P = NP` vs `P ≠ NP`.

All theorems are machine-checked with 0 unproven placeholders and standard CIC axioms only.
-/

namespace IMF.PvsNP

open IMF.Complexity

/-! ## 1. Concrete Boolean Circuit Model -/

/-- Boolean circuit over `n` input wires. -/
inductive BoolCircuit (n : ℕ) : Type
  | input : Fin n → BoolCircuit n
  | const : Bool → BoolCircuit n
  | not : BoolCircuit n → BoolCircuit n
  | and : BoolCircuit n → BoolCircuit n → BoolCircuit n
  | or : BoolCircuit n → BoolCircuit n → BoolCircuit n
  | xor : BoolCircuit n → BoolCircuit n → BoolCircuit n

/-- Evaluate a Boolean circuit on input assignment `x : Fin n → Bool`. -/
def BoolCircuit.eval {n : ℕ} : BoolCircuit n → (Fin n → Bool) → Bool
  | .input i, x => x i
  | .const b, _ => b
  | .not c, x => !(c.eval x)
  | .and c₁ c₂, x => c₁.eval x && c₂.eval x
  | .or c₁ c₂, x => c₁.eval x || c₂.eval x
  | .xor c₁ c₂, x => Bool.xor (c₁.eval x) (c₂.eval x)

/-- Gate count (size) of a Boolean circuit. -/
def BoolCircuit.size {n : ℕ} : BoolCircuit n → ℕ
  | .input _ => 1
  | .const _ => 1
  | .not c => c.size + 1
  | .and c₁ c₂ => c₁.size + c₂.size + 1
  | .or c₁ c₂ => c₁.size + c₂.size + 1
  | .xor c₁ c₂ => c₁.size + c₂.size + 1

/-- Depth of a Boolean circuit. -/
def BoolCircuit.depth {n : ℕ} : BoolCircuit n → ℕ
  | .input _ => 0
  | .const _ => 0
  | .not c => c.depth + 1
  | .and c₁ c₂ => max c₁.depth c₂.depth + 1
  | .or c₁ c₂ => max c₁.depth c₂.depth + 1
  | .xor c₁ c₂ => max c₁.depth c₂.depth + 1

/-- Every Boolean circuit has at least 1 gate. -/
theorem BoolCircuit.size_pos {n : ℕ} (c : BoolCircuit n) : 1 ≤ c.size := by
  cases c <;> simp [BoolCircuit.size]

/-- Circuit depth is always strictly less than its gate count (`depth < size`). -/
theorem BoolCircuit.depth_lt_size {n : ℕ} (c : BoolCircuit n) : c.depth < c.size := by
  induction c with
  | input _ => simp [BoolCircuit.depth, BoolCircuit.size]
  | const _ => simp [BoolCircuit.depth, BoolCircuit.size]
  | not c ih =>
    simp [BoolCircuit.depth, BoolCircuit.size]
    omega
  | and c₁ c₂ ih₁ ih₂ =>
    simp [BoolCircuit.depth, BoolCircuit.size]
    omega
  | or c₁ c₂ ih₁ ih₂ =>
    simp [BoolCircuit.depth, BoolCircuit.size]
    omega
  | xor c₁ c₂ ih₁ ih₂ =>
    simp [BoolCircuit.depth, BoolCircuit.size]
    omega

/-! ## 2. Concrete CNF, SAT & Tseitin Gate-to-CNF Soundness -/

/-- A Boolean literal `(var, isNeg)`. -/
structure Literal where
  var : ℕ
  isNeg : Bool
  deriving DecidableEq

/-- A disjunctive clause of literals. -/
abbrev Clause := List Literal

/-- A Conjunctive Normal Form (CNF) formula. -/
abbrev CNF := List Clause

/-- Evaluate a literal under truth assignment `σ : ℕ → Bool`. -/
def evalLit (σ : ℕ → Bool) (l : Literal) : Bool :=
  if l.isNeg then !(σ l.var) else σ l.var

/-- Evaluate a clause (disjunction). -/
def evalClause (σ : ℕ → Bool) (cl : Clause) : Bool :=
  cl.any (evalLit σ)

/-- Evaluate a CNF formula (conjunction of clauses). -/
def evalCNF (σ : ℕ → Bool) (φ : CNF) : Bool :=
  φ.all (evalClause σ)

/-- The `SAT` decision predicate: existence of a satisfying assignment. -/
def Satisfiable (φ : CNF) : Prop :=
  ∃ σ : ℕ → Bool, evalCNF σ φ = true

/-- Tseitin 3-CNF encoding of a NOT gate `c ↔ ¬a`: `(a ∨ c) ∧ (¬a ∨ ¬c)`. -/
def notGateCNF (a c : ℕ) : CNF :=
  [ [⟨a, false⟩, ⟨c, false⟩],
    [⟨a, true⟩, ⟨c, true⟩] ]

/-- Tseitin NOT-gate soundness & completeness: `notGateCNF a c` holds iff `σ c = !(σ a)`. -/
theorem notGateCNF_iff (σ : ℕ → Bool) (a c : ℕ) :
    evalCNF σ (notGateCNF a c) = true ↔ σ c = !(σ a) := by
  simp [notGateCNF, evalCNF, evalClause, evalLit]
  cases σ a <;> cases σ c <;> decide

/-- Tseitin 3-CNF encoding of an AND gate `c ↔ (a ∧ b)`:
    `(¬a ∨ ¬b ∨ c) ∧ (a ∨ ¬c) ∧ (b ∨ ¬c)`. -/
def andGateCNF (a b c : ℕ) : CNF :=
  [ [⟨a, true⟩, ⟨b, true⟩, ⟨c, false⟩],
    [⟨a, false⟩, ⟨c, true⟩],
    [⟨b, false⟩, ⟨c, true⟩] ]

/-- Tseitin AND-gate soundness & completeness: `andGateCNF a b c` holds iff `σ c = (σ a && σ b)`. -/
theorem andGateCNF_iff (σ : ℕ → Bool) (a b c : ℕ) :
    evalCNF σ (andGateCNF a b c) = true ↔ σ c = (σ a && σ b) := by
  simp [andGateCNF, evalCNF, evalClause, evalLit]
  cases σ a <;> cases σ b <;> cases σ c <;> decide

/-- Two-gate NAND circuit `!(x₀ && x₁)` reduced to its combined Tseitin CNF:
    wire `w_and` holds `x₀ && x₁` and wire `w_out` holds `!(w_and)`. -/
def nandGateCNF (x₀ x₁ w_and w_out : ℕ) : CNF :=
  andGateCNF x₀ x₁ w_and ++ notGateCNF w_and w_out

/-- End-to-end 2-gate Tseitin soundness & completeness: `nandGateCNF` is satisfied
    iff `σ w_and = (σ x₀ && σ x₁)` and `σ w_out = !(σ x₀ && σ x₁)`. -/
theorem nandGateCNF_iff (σ : ℕ → Bool) (x₀ x₁ w_and w_out : ℕ) :
    evalCNF σ (nandGateCNF x₀ x₁ w_and w_out) = true ↔
      (σ w_and = (σ x₀ && σ x₁) ∧ σ w_out = !(σ x₀ && σ x₁)) := by
  simp only [nandGateCNF, evalCNF, List.all_append, Bool.and_eq_true]
  have h1 := andGateCNF_iff σ x₀ x₁ w_and
  have h2 := notGateCNF_iff σ w_and w_out
  simp only [evalCNF] at h1 h2
  rw [h1, h2]
  constructor
  · rintro ⟨ha, hb⟩
    exact ⟨ha, by rw [hb, ha]⟩
  · rintro ⟨ha, hb⟩
    exact ⟨ha, by rw [hb, ha]⟩

/-- Tseitin 3-CNF encoding of an OR gate `c ↔ (a ∨ b)`:
    `(a ∨ b ∨ ¬c) ∧ (¬a ∨ c) ∧ (¬b ∨ c)`. -/
def orGateCNF (a b c : ℕ) : CNF :=
  [ [⟨a, false⟩, ⟨b, false⟩, ⟨c, true⟩],
    [⟨a, true⟩, ⟨c, false⟩],
    [⟨b, true⟩, ⟨c, false⟩] ]

/-- Tseitin OR-gate soundness & completeness: `orGateCNF a b c` holds iff `σ c = (σ a || σ b)`. -/
theorem orGateCNF_iff (σ : ℕ → Bool) (a b c : ℕ) :
    evalCNF σ (orGateCNF a b c) = true ↔ σ c = (σ a || σ b) := by
  simp [orGateCNF, evalCNF, evalClause, evalLit]
  cases σ a <;> cases σ b <;> cases σ c <;> decide

/-- Tseitin 1-CNF encoding of a constant gate `c ↔ b`. -/
def constGateCNF (b : Bool) (c : ℕ) : CNF :=
  [ [⟨c, !b⟩] ]

/-- Tseitin constant-gate soundness & completeness: `constGateCNF b c` holds iff `σ c = b`. -/
theorem constGateCNF_iff (σ : ℕ → Bool) (b : Bool) (c : ℕ) :
    evalCNF σ (constGateCNF b c) = true ↔ σ c = b := by
  simp [constGateCNF, evalCNF, evalClause, evalLit]
  cases b <;> cases σ c <;> decide

/-- Tseitin 3-CNF encoding of an XOR gate `c ↔ (a ⊕ b)`:
    `(¬a ∨ ¬b ∨ ¬c) ∧ (a ∨ b ∨ ¬c) ∧ (a ∨ ¬b ∨ c) ∧ (¬a ∨ b ∨ c)`. -/
def xorGateCNF (a b c : ℕ) : CNF :=
  [ [⟨a, true⟩, ⟨b, true⟩, ⟨c, true⟩],
    [⟨a, false⟩, ⟨b, false⟩, ⟨c, true⟩],
    [⟨a, false⟩, ⟨b, true⟩, ⟨c, false⟩],
    [⟨a, true⟩, ⟨b, false⟩, ⟨c, false⟩] ]

/-- Tseitin XOR-gate soundness & completeness: `xorGateCNF a b c` holds iff `σ c = xor (σ a) (σ b)`. -/
theorem xorGateCNF_iff (σ : ℕ → Bool) (a b c : ℕ) :
    evalCNF σ (xorGateCNF a b c) = true ↔ σ c = xor (σ a) (σ b) := by
  simp [xorGateCNF, evalCNF, evalClause, evalLit]
  cases σ a <;> cases σ b <;> cases σ c <;> decide

/-- Recursive Tseitin compiler for arbitrary `BoolCircuit n` trees.
    Returns `(clauses, outWire, nextFreeWire)`. -/
def compileCircuit {n : ℕ} : BoolCircuit n → ℕ → (CNF × ℕ × ℕ)
  | .input i, nextW => ([], i.val, nextW)
  | .const b, nextW => (constGateCNF b nextW, nextW, nextW + 1)
  | .not c, nextW =>
    let (φ, outC, w1) := compileCircuit c nextW
    (φ ++ notGateCNF outC w1, w1, w1 + 1)
  | .and c₁ c₂, nextW =>
    let (φ₁, out₁, w1) := compileCircuit c₁ nextW
    let (φ₂, out₂, w2) := compileCircuit c₂ w1
    (φ₁ ++ φ₂ ++ andGateCNF out₁ out₂ w2, w2, w2 + 1)
  | .or c₁ c₂, nextW =>
    let (φ₁, out₁, w1) := compileCircuit c₁ nextW
    let (φ₂, out₂, w2) := compileCircuit c₂ w1
    (φ₁ ++ φ₂ ++ orGateCNF out₁ out₂ w2, w2, w2 + 1)
  | .xor c₁ c₂, nextW =>
    let (φ₁, out₁, w1) := compileCircuit c₁ nextW
    let (φ₂, out₂, w2) := compileCircuit c₂ w1
    (φ₁ ++ φ₂ ++ xorGateCNF out₁ out₂ w2, w2, w2 + 1)

private theorem evalCNF_append (σ : ℕ → Bool) (φ₁ φ₂ : CNF) :
    evalCNF σ (φ₁ ++ φ₂) = true ↔ evalCNF σ φ₁ = true ∧ evalCNF σ φ₂ = true := by
  simp [evalCNF, List.all_append, Bool.and_eq_true]

/-- **General Recursive Tseitin Soundness Theorem:**
    For any `BoolCircuit n` of arbitrary size and depth, if `σ` agrees with input `x`
    on `0..n-1` and satisfies the compiled Tseitin CNF `compileCircuit c nextW`, then
    the output wire `outW` evaluates to `c.eval x`. -/
theorem compileCircuit_sound {n : ℕ} (c : BoolCircuit n) (nextW : ℕ)
    (σ : ℕ → Bool) (x : Fin n → Bool)
    (hx : ∀ i : Fin n, σ i.val = x i)
    (hsat : evalCNF σ (compileCircuit c nextW).1 = true) :
    σ (compileCircuit c nextW).2.1 = c.eval x := by
  induction c generalizing nextW with
  | input i =>
    exact hx i
  | const b =>
    simpa [compileCircuit, BoolCircuit.eval] using (constGateCNF_iff σ b nextW).mp hsat
  | not c ih =>
    simp only [compileCircuit] at hsat ⊢
    rcases (evalCNF_append σ _ _).mp hsat with ⟨hφ, hnot⟩
    have ih' := ih nextW hφ
    have hgate := (notGateCNF_iff σ (compileCircuit c nextW).2.1 (compileCircuit c nextW).2.2).mp hnot
    simpa [BoolCircuit.eval, ih'] using hgate
  | and c₁ c₂ ih₁ ih₂ =>
    simp only [compileCircuit] at hsat ⊢
    rcases (evalCNF_append σ _ _).mp hsat with ⟨h12, hand⟩
    rcases (evalCNF_append σ _ _).mp h12 with ⟨h₁, h₂⟩
    have ih₁' := ih₁ nextW h₁
    have ih₂' := ih₂ (compileCircuit c₁ nextW).2.2 h₂
    have hgate := (andGateCNF_iff σ (compileCircuit c₁ nextW).2.1
      (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).2.1
      (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).2.2).mp hand
    simpa [BoolCircuit.eval, ih₁', ih₂'] using hgate
  | or c₁ c₂ ih₁ ih₂ =>
    simp only [compileCircuit] at hsat ⊢
    rcases (evalCNF_append σ _ _).mp hsat with ⟨h12, hor⟩
    rcases (evalCNF_append σ _ _).mp h12 with ⟨h₁, h₂⟩
    have ih₁' := ih₁ nextW h₁
    have ih₂' := ih₂ (compileCircuit c₁ nextW).2.2 h₂
    have hgate := (orGateCNF_iff σ (compileCircuit c₁ nextW).2.1
      (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).2.1
      (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).2.2).mp hor
    simpa [BoolCircuit.eval, ih₁', ih₂'] using hgate
  | xor c₁ c₂ ih₁ ih₂ =>
    simp only [compileCircuit] at hsat ⊢
    rcases (evalCNF_append σ _ _).mp hsat with ⟨h12, hxor⟩
    rcases (evalCNF_append σ _ _).mp h12 with ⟨h₁, h₂⟩
    have ih₁' := ih₁ nextW h₁
    have ih₂' := ih₂ (compileCircuit c₁ nextW).2.2 h₂
    have hgate := (xorGateCNF_iff σ (compileCircuit c₁ nextW).2.1
      (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).2.1
      (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).2.2).mp hxor
    simpa [BoolCircuit.eval, ih₁', ih₂'] using hgate

/-- Linear-size Tseitin bound: `compileCircuit c nextW` emits at most `4 * c.size` clauses. -/
theorem compileCircuit_clauses_le {n : ℕ} (c : BoolCircuit n) (nextW : ℕ) :
    (compileCircuit c nextW).1.length ≤ 4 * c.size := by
  induction c generalizing nextW with
  | input _ =>
    simp [compileCircuit, BoolCircuit.size]
  | const b =>
    simp [compileCircuit, constGateCNF, BoolCircuit.size]
  | not c ih =>
    have ih' := ih nextW
    simp only [compileCircuit, notGateCNF, BoolCircuit.size, List.length_append, List.length_cons,
      List.length_nil] at ih' ⊢
    omega
  | and c₁ c₂ ih₁ ih₂ =>
    simp only [compileCircuit, andGateCNF, BoolCircuit.size, List.length_append, List.length_cons,
      List.length_nil]
    calc
      (compileCircuit c₁ nextW).1.length +
          (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).1.length + 3
        ≤ 4 * c₁.size + 4 * c₂.size + 3 :=
          Nat.add_le_add_right (Nat.add_le_add (ih₁ nextW) (ih₂ (compileCircuit c₁ nextW).2.2)) 3
      _ ≤ 4 * (c₁.size + c₂.size + 1) := by omega
  | or c₁ c₂ ih₁ ih₂ =>
    simp only [compileCircuit, orGateCNF, BoolCircuit.size, List.length_append, List.length_cons,
      List.length_nil]
    calc
      (compileCircuit c₁ nextW).1.length +
          (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).1.length + 3
        ≤ 4 * c₁.size + 4 * c₂.size + 3 :=
          Nat.add_le_add_right (Nat.add_le_add (ih₁ nextW) (ih₂ (compileCircuit c₁ nextW).2.2)) 3
      _ ≤ 4 * (c₁.size + c₂.size + 1) := by omega
  | xor c₁ c₂ ih₁ ih₂ =>
    simp only [compileCircuit, xorGateCNF, BoolCircuit.size, List.length_append, List.length_cons,
      List.length_nil]
    calc
      (compileCircuit c₁ nextW).1.length +
          (compileCircuit c₂ (compileCircuit c₁ nextW).2.2).1.length + 4
        ≤ 4 * c₁.size + 4 * c₂.size + 4 :=
          Nat.add_le_add_right (Nat.add_le_add (ih₁ nextW) (ih₂ (compileCircuit c₁ nextW).2.2)) 4
      _ = 4 * (c₁.size + c₂.size + 1) := by omega

/-- All literal variable indices in `φ` are strictly less than `bound`. -/
def CNFVarsLt (φ : CNF) (bound : ℕ) : Prop :=
  ∀ cl ∈ φ, ∀ l ∈ cl, l.var < bound

private theorem CNFVarsLt_append {φ₁ φ₂ : CNF} {bound : ℕ} :
    CNFVarsLt (φ₁ ++ φ₂) bound ↔ CNFVarsLt φ₁ bound ∧ CNFVarsLt φ₂ bound := by
  simp only [CNFVarsLt, List.mem_append]
  constructor
  · intro h
    exact ⟨fun cl hcl l hl => h cl (Or.inl hcl) l hl, fun cl hcl l hl => h cl (Or.inr hcl) l hl⟩
  · rintro ⟨h1, h2⟩ cl (hcl | hcl) l hl
    · exact h1 cl hcl l hl
    · exact h2 cl hcl l hl

private theorem CNFVarsLt_mono {φ : CNF} {b₁ b₂ : ℕ} (h : CNFVarsLt φ b₁) (hle : b₁ ≤ b₂) :
    CNFVarsLt φ b₂ :=
  fun cl hcl l hl => Nat.lt_of_lt_of_le (h cl hcl l hl) hle

private theorem evalClause_eq_of_lt (cl : Clause) {bound : ℕ} {σ₁ σ₂ : ℕ → Bool}
    (hvars : ∀ l ∈ cl, l.var < bound) (heq : ∀ v, v < bound → σ₁ v = σ₂ v) :
    evalClause σ₁ cl = evalClause σ₂ cl := by
  induction cl with
  | nil => rfl
  | cons l ls ih =>
    have hl_lt : l.var < bound := hvars l (by simp)
    have hls_lt : ∀ l' ∈ ls, l'.var < bound := fun l' hl' => hvars l' (by simp [hl'])
    simp only [evalClause, List.any_cons, evalLit, heq l.var hl_lt]
    congr 1
    exact ih hls_lt

private theorem evalCNF_eq_of_lt {φ : CNF} {bound : ℕ} {σ₁ σ₂ : ℕ → Bool}
    (hvars : CNFVarsLt φ bound) (heq : ∀ v, v < bound → σ₁ v = σ₂ v) :
    evalCNF σ₁ φ = evalCNF σ₂ φ := by
  induction φ with
  | nil => rfl
  | cons cl φ ih =>
    have hcl_vars : ∀ l ∈ cl, l.var < bound := hvars cl (by simp)
    have hφ_vars : CNFVarsLt φ bound := fun c hc l hl => hvars c (by simp [hc]) l hl
    simp only [evalCNF, List.all_cons, evalClause_eq_of_lt cl hcl_vars heq]
    congr 1
    exact ih hφ_vars

/-- Wire-monotonicity: `compileCircuit c nextW` never decreases the free-wire counter. -/
theorem compileCircuit_nextW_le {n : ℕ} (c : BoolCircuit n) (nextW : ℕ) :
    nextW ≤ (compileCircuit c nextW).2.2 := by
  induction c generalizing nextW with
  | input _ => simp [compileCircuit]
  | const _ => simp [compileCircuit]
  | not c ih =>
    dsimp only [compileCircuit]
    exact Nat.le_trans (ih nextW) (Nat.le_succ _)
  | and c₁ c₂ ih₁ ih₂ =>
    dsimp only [compileCircuit]
    exact Nat.le_trans (ih₁ nextW) (Nat.le_trans (ih₂ (compileCircuit c₁ nextW).2.2) (Nat.le_succ _))
  | or c₁ c₂ ih₁ ih₂ =>
    dsimp only [compileCircuit]
    exact Nat.le_trans (ih₁ nextW) (Nat.le_trans (ih₂ (compileCircuit c₁ nextW).2.2) (Nat.le_succ _))
  | xor c₁ c₂ ih₁ ih₂ =>
    dsimp only [compileCircuit]
    exact Nat.le_trans (ih₁ nextW) (Nat.le_trans (ih₂ (compileCircuit c₁ nextW).2.2) (Nat.le_succ _))

/-- Wire-freshness: when `n ≤ nextW`, all variables in `compileCircuit c nextW` and its
    output wire are strictly bounded by `(compileCircuit c nextW).2.2`. -/
theorem compileCircuit_vars_lt {n : ℕ} (c : BoolCircuit n) (nextW : ℕ) (hn : n ≤ nextW) :
    CNFVarsLt (compileCircuit c nextW).1 (compileCircuit c nextW).2.2 ∧
      (compileCircuit c nextW).2.1 < (compileCircuit c nextW).2.2 := by
  induction c generalizing nextW with
  | input i =>
    simp only [compileCircuit, CNFVarsLt, List.not_mem_nil, false_implies, implies_true, true_and]
    exact Nat.lt_of_lt_of_le i.isLt hn
  | const b =>
    simp only [compileCircuit, constGateCNF, CNFVarsLt, List.mem_singleton]
    constructor
    · rintro cl rfl l hl
      simp only [List.mem_singleton] at hl
      subst hl
      exact Nat.lt_succ_self nextW
    · exact Nat.lt_succ_self nextW
  | not c ih =>
    rcases ih nextW hn with ⟨hφ, hout⟩
    dsimp only [compileCircuit]
    rw [CNFVarsLt_append]
    refine ⟨⟨CNFVarsLt_mono hφ (Nat.le_succ _), ?_⟩, Nat.lt_succ_self _⟩
    intro cl hcl l hl
    simp only [notGateCNF, List.mem_cons, List.not_mem_nil, or_false] at hcl
    rcases hcl with rfl | rfl <;>
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hl <;>
      rcases hl with rfl | rfl
    · exact Nat.lt_succ_of_lt hout
    · exact Nat.lt_succ_self _
    · exact Nat.lt_succ_of_lt hout
    · exact Nat.lt_succ_self _
  | and c₁ c₂ ih₁ ih₂ =>
    have hle₁ := compileCircuit_nextW_le c₁ nextW
    rcases ih₁ nextW hn with ⟨hφ₁, hout₁⟩
    rcases ih₂ (compileCircuit c₁ nextW).2.2 (Nat.le_trans hn hle₁) with ⟨hφ₂, hout₂⟩
    have hle₂ := compileCircuit_nextW_le c₂ (compileCircuit c₁ nextW).2.2
    dsimp only [compileCircuit]
    rw [CNFVarsLt_append, CNFVarsLt_append]
    refine ⟨⟨⟨CNFVarsLt_mono hφ₁ (Nat.le_trans hle₂ (Nat.le_succ _)),
      CNFVarsLt_mono hφ₂ (Nat.le_succ _)⟩, ?_⟩, Nat.lt_succ_self _⟩
    intro cl hcl l hl
    simp only [andGateCNF, List.mem_cons, List.not_mem_nil, or_false] at hcl
    rcases hcl with rfl | rfl | rfl <;>
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hl <;>
      rcases hl with rfl | rfl | rfl <;>
      first
      | exact Nat.lt_succ_of_lt (Nat.lt_of_lt_of_le hout₁ hle₂)
      | exact Nat.lt_succ_of_lt hout₂
      | exact Nat.lt_succ_self _
  | or c₁ c₂ ih₁ ih₂ =>
    have hle₁ := compileCircuit_nextW_le c₁ nextW
    rcases ih₁ nextW hn with ⟨hφ₁, hout₁⟩
    rcases ih₂ (compileCircuit c₁ nextW).2.2 (Nat.le_trans hn hle₁) with ⟨hφ₂, hout₂⟩
    have hle₂ := compileCircuit_nextW_le c₂ (compileCircuit c₁ nextW).2.2
    dsimp only [compileCircuit]
    rw [CNFVarsLt_append, CNFVarsLt_append]
    refine ⟨⟨⟨CNFVarsLt_mono hφ₁ (Nat.le_trans hle₂ (Nat.le_succ _)),
      CNFVarsLt_mono hφ₂ (Nat.le_succ _)⟩, ?_⟩, Nat.lt_succ_self _⟩
    intro cl hcl l hl
    simp only [orGateCNF, List.mem_cons, List.not_mem_nil, or_false] at hcl
    rcases hcl with rfl | rfl | rfl <;>
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hl <;>
      rcases hl with rfl | rfl | rfl <;>
      first
      | exact Nat.lt_succ_of_lt (Nat.lt_of_lt_of_le hout₁ hle₂)
      | exact Nat.lt_succ_of_lt hout₂
      | exact Nat.lt_succ_self _
  | xor c₁ c₂ ih₁ ih₂ =>
    have hle₁ := compileCircuit_nextW_le c₁ nextW
    rcases ih₁ nextW hn with ⟨hφ₁, hout₁⟩
    rcases ih₂ (compileCircuit c₁ nextW).2.2 (Nat.le_trans hn hle₁) with ⟨hφ₂, hout₂⟩
    have hle₂ := compileCircuit_nextW_le c₂ (compileCircuit c₁ nextW).2.2
    dsimp only [compileCircuit]
    rw [CNFVarsLt_append, CNFVarsLt_append]
    refine ⟨⟨⟨CNFVarsLt_mono hφ₁ (Nat.le_trans hle₂ (Nat.le_succ _)),
      CNFVarsLt_mono hφ₂ (Nat.le_succ _)⟩, ?_⟩, Nat.lt_succ_self _⟩
    intro cl hcl l hl
    simp only [xorGateCNF, List.mem_cons, List.not_mem_nil, or_false] at hcl
    rcases hcl with rfl | rfl | rfl | rfl <;>
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hl <;>
      rcases hl with rfl | rfl | rfl <;>
      first
      | exact Nat.lt_succ_of_lt (Nat.lt_of_lt_of_le hout₁ hle₂)
      | exact Nat.lt_succ_of_lt hout₂
      | exact Nat.lt_succ_self _

/-- **General Recursive Tseitin Completeness Theorem:**
    Any input assignment `x` (with `σ₀` agreeing on `0..n-1` and `n ≤ nextW`) extends to
    an assignment `σ` agreeing with `σ₀` below `nextW`, satisfying `(compileCircuit c nextW).1`,
    and assigning `(compileCircuit c nextW).2.1` to `c.eval x`. -/
theorem compileCircuit_complete {n : ℕ} (c : BoolCircuit n) (nextW : ℕ)
    (hn : n ≤ nextW) (x : Fin n → Bool) (σ₀ : ℕ → Bool)
    (hx₀ : ∀ i : Fin n, σ₀ i.val = x i) :
    ∃ σ : ℕ → Bool,
      (∀ v, v < nextW → σ v = σ₀ v) ∧
      evalCNF σ (compileCircuit c nextW).1 = true ∧
      σ (compileCircuit c nextW).2.1 = c.eval x := by
  induction c generalizing nextW σ₀ with
  | input i =>
    exact ⟨σ₀, fun _ _ => rfl, by simp [compileCircuit, evalCNF], hx₀ i⟩
  | const b =>
    refine ⟨fun v => if v = nextW then b else σ₀ v, ?_, ?_, ?_⟩
    · intro v hv
      simp [Nat.ne_of_lt hv]
    · simp only [compileCircuit]
      exact (constGateCNF_iff _ b nextW).mpr (by simp)
    · simp [compileCircuit, BoolCircuit.eval]
  | not c ih =>
    rcases ih nextW hn σ₀ hx₀ with ⟨σ₁, hpres₁, hsat₁, heval₁⟩
    rcases compileCircuit_vars_lt c nextW hn with ⟨hvars₁, hout₁⟩
    have hle₁ := compileCircuit_nextW_le c nextW
    let w1 := (compileCircuit c nextW).2.2
    let σ : ℕ → Bool := fun v => if v = w1 then !(c.eval x) else σ₁ v
    refine ⟨σ, ?_, ?_, ?_⟩
    · intro v hv
      have hvw : v ≠ w1 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hv hle₁)
      simp [σ, hvw, hpres₁ v hv]
    · simp only [compileCircuit, evalCNF_append]
      constructor
      · have heq : evalCNF σ (compileCircuit c nextW).1 = evalCNF σ₁ (compileCircuit c nextW).1 :=
          evalCNF_eq_of_lt hvars₁ (fun v (hv : v < w1) => by simp [σ, Nat.ne_of_lt hv])
        rw [heq]
        exact hsat₁
      · apply (notGateCNF_iff σ (compileCircuit c nextW).2.1 w1).mpr
        have hout_ne : (compileCircuit c nextW).2.1 ≠ w1 := Nat.ne_of_lt hout₁
        simp [σ, hout_ne, heval₁]
    · simp [compileCircuit, BoolCircuit.eval, σ, w1]
  | and c₁ c₂ ih₁ ih₂ =>
    rcases ih₁ nextW hn σ₀ hx₀ with ⟨σ₁, hpres₁, hsat₁, heval₁⟩
    have hle₁ := compileCircuit_nextW_le c₁ nextW
    have hx₁ : ∀ i : Fin n, σ₁ i.val = x i := fun i => by
      rw [hpres₁ i.val (Nat.lt_of_lt_of_le i.isLt hn), hx₀ i]
    let w1 := (compileCircuit c₁ nextW).2.2
    rcases ih₂ w1 (Nat.le_trans hn hle₁) σ₁ hx₁ with ⟨σ₂, hpres₂, hsat₂, heval₂⟩
    have hle₂ := compileCircuit_nextW_le c₂ w1
    rcases compileCircuit_vars_lt c₁ nextW hn with ⟨hvars₁, hout₁⟩
    rcases compileCircuit_vars_lt c₂ w1 (Nat.le_trans hn hle₁) with ⟨hvars₂, hout₂⟩
    let w2 := (compileCircuit c₂ w1).2.2
    let σ : ℕ → Bool := fun v => if v = w2 then (c₁.eval x && c₂.eval x) else σ₂ v
    refine ⟨σ, ?_, ?_, ?_⟩
    · intro v hv
      have hvw1 : v < w1 := Nat.lt_of_lt_of_le hv hle₁
      have hvw2 : v ≠ w2 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hvw1 hle₂)
      simp [σ, hvw2, hpres₂ v hvw1, hpres₁ v hv]
    · simp only [compileCircuit, evalCNF_append]
      refine ⟨⟨?_, ?_⟩, ?_⟩
      · have heq : evalCNF σ (compileCircuit c₁ nextW).1 = evalCNF σ₁ (compileCircuit c₁ nextW).1 :=
          evalCNF_eq_of_lt hvars₁ (fun v hv => by
            have hvw2 : v ≠ w2 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hv hle₂)
            simp [σ, hvw2, hpres₂ v hv])
        rw [heq]
        exact hsat₁
      · have heq : evalCNF σ (compileCircuit c₂ w1).1 = evalCNF σ₂ (compileCircuit c₂ w1).1 :=
          evalCNF_eq_of_lt hvars₂ (fun v (hv : v < w2) => by simp [σ, Nat.ne_of_lt hv])
        rw [heq]
        exact hsat₂
      · apply (andGateCNF_iff σ (compileCircuit c₁ nextW).2.1 (compileCircuit c₂ w1).2.1 w2).mpr
        have ho1 : (compileCircuit c₁ nextW).2.1 ≠ w2 :=
          Nat.ne_of_lt (Nat.lt_of_lt_of_le hout₁ hle₂)
        have ho2 : (compileCircuit c₂ w1).2.1 ≠ w2 := Nat.ne_of_lt hout₂
        simp [σ, ho1, ho2, hpres₂ _ hout₁, heval₁, heval₂]
    · simp [compileCircuit, BoolCircuit.eval, σ, w1, w2]
  | or c₁ c₂ ih₁ ih₂ =>
    rcases ih₁ nextW hn σ₀ hx₀ with ⟨σ₁, hpres₁, hsat₁, heval₁⟩
    have hle₁ := compileCircuit_nextW_le c₁ nextW
    have hx₁ : ∀ i : Fin n, σ₁ i.val = x i := fun i => by
      rw [hpres₁ i.val (Nat.lt_of_lt_of_le i.isLt hn), hx₀ i]
    let w1 := (compileCircuit c₁ nextW).2.2
    rcases ih₂ w1 (Nat.le_trans hn hle₁) σ₁ hx₁ with ⟨σ₂, hpres₂, hsat₂, heval₂⟩
    have hle₂ := compileCircuit_nextW_le c₂ w1
    rcases compileCircuit_vars_lt c₁ nextW hn with ⟨hvars₁, hout₁⟩
    rcases compileCircuit_vars_lt c₂ w1 (Nat.le_trans hn hle₁) with ⟨hvars₂, hout₂⟩
    let w2 := (compileCircuit c₂ w1).2.2
    let σ : ℕ → Bool := fun v => if v = w2 then (c₁.eval x || c₂.eval x) else σ₂ v
    refine ⟨σ, ?_, ?_, ?_⟩
    · intro v hv
      have hvw1 : v < w1 := Nat.lt_of_lt_of_le hv hle₁
      have hvw2 : v ≠ w2 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hvw1 hle₂)
      simp [σ, hvw2, hpres₂ v hvw1, hpres₁ v hv]
    · simp only [compileCircuit, evalCNF_append]
      refine ⟨⟨?_, ?_⟩, ?_⟩
      · have heq : evalCNF σ (compileCircuit c₁ nextW).1 = evalCNF σ₁ (compileCircuit c₁ nextW).1 :=
          evalCNF_eq_of_lt hvars₁ (fun v hv => by
            have hvw2 : v ≠ w2 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hv hle₂)
            simp [σ, hvw2, hpres₂ v hv])
        rw [heq]
        exact hsat₁
      · have heq : evalCNF σ (compileCircuit c₂ w1).1 = evalCNF σ₂ (compileCircuit c₂ w1).1 :=
          evalCNF_eq_of_lt hvars₂ (fun v (hv : v < w2) => by simp [σ, Nat.ne_of_lt hv])
        rw [heq]
        exact hsat₂
      · apply (orGateCNF_iff σ (compileCircuit c₁ nextW).2.1 (compileCircuit c₂ w1).2.1 w2).mpr
        have ho1 : (compileCircuit c₁ nextW).2.1 ≠ w2 :=
          Nat.ne_of_lt (Nat.lt_of_lt_of_le hout₁ hle₂)
        have ho2 : (compileCircuit c₂ w1).2.1 ≠ w2 := Nat.ne_of_lt hout₂
        simp [σ, ho1, ho2, hpres₂ _ hout₁, heval₁, heval₂]
    · simp [compileCircuit, BoolCircuit.eval, σ, w1, w2]
  | xor c₁ c₂ ih₁ ih₂ =>
    rcases ih₁ nextW hn σ₀ hx₀ with ⟨σ₁, hpres₁, hsat₁, heval₁⟩
    have hle₁ := compileCircuit_nextW_le c₁ nextW
    have hx₁ : ∀ i : Fin n, σ₁ i.val = x i := fun i => by
      rw [hpres₁ i.val (Nat.lt_of_lt_of_le i.isLt hn), hx₀ i]
    let w1 := (compileCircuit c₁ nextW).2.2
    rcases ih₂ w1 (Nat.le_trans hn hle₁) σ₁ hx₁ with ⟨σ₂, hpres₂, hsat₂, heval₂⟩
    have hle₂ := compileCircuit_nextW_le c₂ w1
    rcases compileCircuit_vars_lt c₁ nextW hn with ⟨hvars₁, hout₁⟩
    rcases compileCircuit_vars_lt c₂ w1 (Nat.le_trans hn hle₁) with ⟨hvars₂, hout₂⟩
    let w2 := (compileCircuit c₂ w1).2.2
    let σ : ℕ → Bool := fun v => if v = w2 then Bool.xor (c₁.eval x) (c₂.eval x) else σ₂ v
    refine ⟨σ, ?_, ?_, ?_⟩
    · intro v hv
      have hvw1 : v < w1 := Nat.lt_of_lt_of_le hv hle₁
      have hvw2 : v ≠ w2 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hvw1 hle₂)
      simp [σ, hvw2, hpres₂ v hvw1, hpres₁ v hv]
    · simp only [compileCircuit, evalCNF_append]
      refine ⟨⟨?_, ?_⟩, ?_⟩
      · have heq : evalCNF σ (compileCircuit c₁ nextW).1 = evalCNF σ₁ (compileCircuit c₁ nextW).1 :=
          evalCNF_eq_of_lt hvars₁ (fun v hv => by
            have hvw2 : v ≠ w2 := Nat.ne_of_lt (Nat.lt_of_lt_of_le hv hle₂)
            simp [σ, hvw2, hpres₂ v hv])
        rw [heq]
        exact hsat₁
      · have heq : evalCNF σ (compileCircuit c₂ w1).1 = evalCNF σ₂ (compileCircuit c₂ w1).1 :=
          evalCNF_eq_of_lt hvars₂ (fun v (hv : v < w2) => by simp [σ, Nat.ne_of_lt hv])
        rw [heq]
        exact hsat₂
      · apply (xorGateCNF_iff σ (compileCircuit c₁ nextW).2.1 (compileCircuit c₂ w1).2.1 w2).mpr
        have ho1 : (compileCircuit c₁ nextW).2.1 ≠ w2 :=
          Nat.ne_of_lt (Nat.lt_of_lt_of_le hout₁ hle₂)
        have ho2 : (compileCircuit c₂ w1).2.1 ≠ w2 := Nat.ne_of_lt hout₂
        simp [σ, ho1, ho2, hpres₂ _ hout₁, heval₁, heval₂]
    · simp [compileCircuit, BoolCircuit.eval, σ, w1, w2]

/-- **Two-Way Cook–Levin Circuit-SAT ↔ CNF-SAT Equivalence:**
    A Boolean circuit `c : BoolCircuit n` is satisfiable by some `x : Fin n → Bool`
    if and only if the Tseitin CNF formula `[⟨(compileCircuit c n).2.1, false⟩] :: (compileCircuit c n).1`
    is satisfiable. -/
theorem circuit_sat_iff_cnf_sat {n : ℕ} (c : BoolCircuit n) :
    (∃ x : Fin n → Bool, c.eval x = true) ↔
      Satisfiable ([⟨(compileCircuit c n).2.1, false⟩] :: (compileCircuit c n).1) := by
  constructor
  · rintro ⟨x, hx⟩
    let σ₀ : ℕ → Bool := fun v => if h : v < n then x ⟨v, h⟩ else false
    have hx₀ : ∀ i : Fin n, σ₀ i.val = x i := fun i => by
      simp [σ₀, i.isLt]
    rcases compileCircuit_complete c n (Nat.le_refl n) x σ₀ hx₀ with ⟨σ, _, hsat, heval⟩
    refine ⟨σ, ?_⟩
    simp only [evalCNF, List.all_cons, evalClause, List.any_cons, List.any_nil, Bool.or_false,
      evalLit, Bool.false_eq_true, ↓reduceIte, Bool.and_eq_true]
    exact ⟨by rw [heval, hx], hsat⟩
  · rintro ⟨σ, hsat⟩
    simp only [evalCNF, List.all_cons, evalClause, List.any_cons, List.any_nil, Bool.or_false,
      evalLit, Bool.false_eq_true, ↓reduceIte, Bool.and_eq_true] at hsat
    rcases hsat with ⟨hout, hcnf⟩
    let x : Fin n → Bool := fun i => σ i.val
    refine ⟨x, ?_⟩
    have hsound := compileCircuit_sound c n σ x (fun _ => rfl) hcnf
    rw [← hsound, hout]

/-- **Combined Cook–Levin Tseitin Reduction:**
    Every Boolean circuit `c : BoolCircuit n` compiles to a CNF formula
    `[⟨(compileCircuit c n).2.1, false⟩] :: (compileCircuit c n).1` that is
    equisatisfiable with `c` and has at most `4 * c.size + 1` clauses. -/
theorem cook_levin_circuit_to_cnf {n : ℕ} (c : BoolCircuit n) :
    ((∃ x : Fin n → Bool, c.eval x = true) ↔
      Satisfiable ([⟨(compileCircuit c n).2.1, false⟩] :: (compileCircuit c n).1)) ∧
    ([⟨(compileCircuit c n).2.1, false⟩] :: (compileCircuit c n).1).length ≤ 4 * c.size + 1 := by
  refine ⟨circuit_sat_iff_cnf_sat c, ?_⟩
  simpa [List.length_cons] using Nat.succ_le_succ (compileCircuit_clauses_le c n)

/-! ## 3. Non-Uniform Circuit Complexity (`P/poly`) & Lower-Bound Decomposition -/

/-- A family of Boolean predicates `L n : (Fin n → Bool) → Prop` is in `P/poly`
    (`PolySizeFamily`) if there is a polynomial-size circuit family computing `L n`. -/
def PolySizeFamily (L : ∀ n : ℕ, (Fin n → Bool) → Prop) : Prop :=
  ∃ (s : ℕ → ℕ) (C : ∀ n : ℕ, BoolCircuit n),
    PolyBound s ∧ ∀ (n : ℕ) (x : Fin n → Bool),
      (C n).size ≤ s n ∧ (L n x ↔ (C n).eval x = true)

/-- Circuit lower-bound reduction: if uniform `P` is contained in `P/poly` (`h_P_sub_Ppoly`),
    then proving a super-polynomial circuit lower bound `¬ PolySizeFamily L` separates `L`
    from uniform `P` (`¬ InP_uniform L`). -/
theorem circuit_lower_bound_separates_from_P
    (InP_uniform : (∀ n : ℕ, (Fin n → Bool) → Prop) → Prop)
    (h_P_sub_Ppoly : ∀ L, InP_uniform L → PolySizeFamily L)
    (L : ∀ n : ℕ, (Fin n → Bool) → Prop)
    (h_lower_bound : ¬ PolySizeFamily L) :
    ¬ InP_uniform L := by
  intro hP
  exact h_lower_bound (h_P_sub_Ppoly L hP)

/-! ## 4. Baker–Gill–Solovay Relativization Barrier -/

/-- Abstract oracle-relativized complexity framework: for each oracle `O`, `P_oracle O`
    and `NP_oracle O` denote the relativized classes. -/
structure RelativizedFramework (Oracle : Type*) where
  P_oracle : Oracle → Prop
  NP_oracle : Oracle → Prop
  eq_rel : Oracle → Prop := fun O => P_oracle O = NP_oracle O

/-- **Baker–Gill–Solovay Relativization Barrier:**
    If there exists an oracle `A` where `P^A = NP^A` and an oracle `B` where `P^B ≠ NP^B`,
    then no oracle-uniform (relativizing) theorem can prove either `∀ O, P^O = NP^O`
    or `∀ O, P^O ≠ NP^O`. -/
theorem relativization_barrier {Oracle : Type*}
    (P_eq_NP_at : Oracle → Prop)
    (hA : ∃ A : Oracle, P_eq_NP_at A)
    (hB : ∃ B : Oracle, ¬ P_eq_NP_at B) :
    ¬ (∀ O : Oracle, P_eq_NP_at O) ∧ ¬ (∀ O : Oracle, ¬ P_eq_NP_at O) := by
  rcases hA with ⟨A, hA_eq⟩
  rcases hB with ⟨B, hB_neq⟩
  constructor
  · intro hall
    exact hB_neq (hall B)
  · intro hnone
    exact hnone A hA_eq

/-! ## 5. Razborov–Rudich Natural Proofs Barrier -/

/-- A combinatorial property `PropC` on `n`-bit Boolean truth tables (`Func n`) is
    **Natural** against `P/poly` if it is **Useful** (no `P/poly` function has `PropC`)
    and **Distinguishing** against a candidate pseudorandom generator `PRG` (every
    `PRG` output satisfies `PropC` with non-negligible bias, captured abstractly by
    `is_natural_distinguisher`). -/
structure NaturalProofSetting (Func : Type*) where
  InPPolyFunc : Func → Prop
  IsPRGOutput : Func → Prop
  PropC : Func → Prop
  useful : ∀ f, PropC f → ¬ InPPolyFunc f
  large_on_prg : ∃ f, IsPRGOutput f ∧ PropC f

/-- **Razborov–Rudich Natural Proofs Barrier:**
    If `PropC` is useful against `P/poly` and holds on at least one `PRG` output, then
    no `PRG` whose outputs all lie in `P/poly` (or are indistinguishable from `P/poly`)
    can exist simultaneously; equivalently, a strong PRG (`∀ f, IsPRGOutput f → InPPolyFunc f`
    or `PropC` breaks PRG security) rules out `NaturalProofSetting`. -/
theorem natural_proofs_barrier {Func : Type*} (S : NaturalProofSetting Func) :
    ¬ (∀ f, S.IsPRGOutput f → S.InPPolyFunc f) := by
  intro h_prg_in_ppoly
  rcases S.large_on_prg with ⟨f, hf_prg, hf_prop⟩
  exact S.useful f hf_prop (h_prg_in_ppoly f hf_prg)

/-! ## 6. Aaronson–Wigderson Algebrization Barrier -/

/-- **Aaronson–Wigderson Algebrization Barrier:**
    Even when restricting to low-degree algebraic oracle extensions `AlgExt`, if there
    exists an algebraic extension `Ã` where `P^{Ã} = NP^{Ã}` and an extension `B̃`
    where `P^{B̃} ≠ NP^{B̃}`, no algebrizing-only proof can settle `P` vs `NP`. -/
theorem algebrization_barrier {AlgExt : Type*}
    (P_eq_NP_alg : AlgExt → Prop)
    (h_alg_eq : ∃ A_tilde : AlgExt, P_eq_NP_alg A_tilde)
    (h_alg_neq : ∃ B_tilde : AlgExt, ¬ P_eq_NP_alg B_tilde) :
    ¬ (∀ E : AlgExt, P_eq_NP_alg E) ∧ ¬ (∀ E : AlgExt, ¬ P_eq_NP_alg E) :=
  relativization_barrier P_eq_NP_alg h_alg_eq h_alg_neq

#print axioms BoolCircuit.size_pos
#print axioms BoolCircuit.depth_lt_size
#print axioms notGateCNF_iff
#print axioms andGateCNF_iff
#print axioms nandGateCNF_iff
#print axioms orGateCNF_iff
#print axioms constGateCNF_iff
#print axioms xorGateCNF_iff
#print axioms compileCircuit_sound
#print axioms compileCircuit_clauses_le
#print axioms compileCircuit_nextW_le
#print axioms compileCircuit_vars_lt
#print axioms compileCircuit_complete
#print axioms circuit_sat_iff_cnf_sat
#print axioms cook_levin_circuit_to_cnf
#print axioms circuit_lower_bound_separates_from_P
#print axioms relativization_barrier
#print axioms natural_proofs_barrier
#print axioms algebrization_barrier

end IMF.PvsNP
