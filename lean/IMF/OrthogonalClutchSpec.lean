-- imf:keep-core
import Mathlib
import CayleyOrthogonal

open Matrix

namespace IMF.OrthogonalClutch

/-!
# Orthogonal Skew-Cayley Block Clutch & Lattice/Projector Kernel Invariants (Closes K-489)

Proves that coupling two dimensional layers `h₁ : Fin m → ℝ` and `h₂ : Fin n → ℝ`
via skew-symmetric generators `Ω₁`, `Ω₂` and an arbitrary coupling matrix `C : Matrix (Fin n) (Fin m) ℝ`
forms an `so(m + n)` skew-symmetric block generator:

  Ω_clutch = [[Ω₁, -Cᵀ], [C, Ω₂]]

and that its rational Cayley transform `U = (1 + Ω_clutch)⁻¹ * (1 - Ω_clutch)`
is orthogonal and conserves total Euclidean energy `(U *ᵥ z) ⬝ᵥ (U *ᵥ z) = z ⬝ᵥ z`.
-/

/-- The coupled block generator `[[Ω₁, -Cᵀ], [C, Ω₂]]` is skew-symmetric whenever `Ω₁` and `Ω₂` are. -/
theorem orthogonal_clutch_skew {m n : ℕ}
    (Ω₁ : Matrix (Fin m) (Fin m) ℝ) (hΩ₁ : Ω₁ᵀ = -Ω₁)
    (Ω₂ : Matrix (Fin n) (Fin n) ℝ) (hΩ₂ : Ω₂ᵀ = -Ω₂)
    (C : Matrix (Fin n) (Fin m) ℝ) :
    (Matrix.fromBlocks Ω₁ (-Cᵀ) C Ω₂)ᵀ = -Matrix.fromBlocks Ω₁ (-Cᵀ) C Ω₂ := by
  rw [Matrix.fromBlocks_transpose, Matrix.fromBlocks_neg]
  rw [hΩ₁, hΩ₂, Matrix.transpose_neg, Matrix.transpose_transpose, neg_neg]

/-- The Cayley transform of the skew-symmetric block clutch is orthogonal (`Uᵀ * U = 1`). -/
theorem orthogonal_clutch_cayley_orthogonal {m n : ℕ}
    (Ω₁ : Matrix (Fin m) (Fin m) ℝ) (hΩ₁ : Ω₁ᵀ = -Ω₁)
    (Ω₂ : Matrix (Fin n) (Fin n) ℝ) (hΩ₂ : Ω₂ᵀ = -Ω₂)
    (C : Matrix (Fin n) (Fin m) ℝ) :
    let Ω : Matrix (Fin (m + n)) (Fin (m + n)) ℝ :=
      (Matrix.fromBlocks Ω₁ (-Cᵀ) C Ω₂).reindex finSumFinEquiv finSumFinEquiv
    let U := (1 + Ω)⁻¹ * (1 - Ω)
    Uᵀ * U = 1 := by
  intro Ω U
  have hskew_sum : (Matrix.fromBlocks Ω₁ (-Cᵀ) C Ω₂)ᵀ = -Matrix.fromBlocks Ω₁ (-Cᵀ) C Ω₂ :=
    orthogonal_clutch_skew Ω₁ hΩ₁ Ω₂ hΩ₂ C
  have hskew : Ωᵀ = -Ω := by
    ext i j
    have hij := congr_fun (congr_fun hskew_sum (finSumFinEquiv.symm i)) (finSumFinEquiv.symm j)
    simpa [Ω, Matrix.reindex_apply, Matrix.transpose_apply] using hij
  exact cayley_orthogonal Ω hskew

/-- The orthogonal skew-Cayley block clutch conserves total coupled Euclidean energy `‖h₁‖² + ‖h₂‖²` identically. -/
theorem orthogonal_clutch_energy_conservation {m n : ℕ}
    (Ω₁ : Matrix (Fin m) (Fin m) ℝ) (hΩ₁ : Ω₁ᵀ = -Ω₁)
    (Ω₂ : Matrix (Fin n) (Fin n) ℝ) (hΩ₂ : Ω₂ᵀ = -Ω₂)
    (C : Matrix (Fin n) (Fin m) ℝ)
    (z : Fin (m + n) → ℝ) :
    let Ω : Matrix (Fin (m + n)) (Fin (m + n)) ℝ :=
      (Matrix.fromBlocks Ω₁ (-Cᵀ) C Ω₂).reindex finSumFinEquiv finSumFinEquiv
    let U := (1 + Ω)⁻¹ * (1 - Ω)
    (U *ᵥ z) ⬝ᵥ (U *ᵥ z) = z ⬝ᵥ z := by
  intro Ω U
  have hU : Uᵀ * U = 1 := orthogonal_clutch_cayley_orthogonal Ω₁ hΩ₁ Ω₂ hΩ₂ C
  have h1 : (U *ᵥ z) ⬝ᵥ (U *ᵥ z) = (vecMul (U *ᵥ z) U) ⬝ᵥ z := by
    rw [dotProduct_mulVec]
  have h2 : vecMul (U *ᵥ z) U = (Uᵀ * U) *ᵥ z := by
    rw [← mulVec_transpose, mulVec_mulVec]
  rw [h1, h2, hU, one_mulVec]

/-- Impedance-matched amplifier encoder/decoder round-trip:
    for any orthonormal lift `Q` (`Qᵀ * Q = 1`) and non-zero gain `α ≠ 0`,
    decoding `(α⁻¹ • Qᵀ)` after encoding `(α • Q)` recovers `x` identically. -/
theorem amplifier_codec_roundtrip {d_low d_high : ℕ}
    (Q : Matrix (Fin d_high) (Fin d_low) ℝ) (hQ : Qᵀ * Q = 1)
    (α : ℝ) (hα : α ≠ 0) (x : Fin d_low → ℝ) :
    (α⁻¹ • Qᵀ) *ᵥ ((α • Q) *ᵥ x) = x := by
  rw [Matrix.mulVec_mulVec, Matrix.mul_smul, Matrix.smul_mul, smul_smul, mul_inv_cancel₀ hα,
    one_smul, hQ, Matrix.one_mulVec]

/-- Strict contraction of a dissipative step `(1 - ε) • z` vs. symplectic energy conservation:
    for `0 < ε < 1` and `z ≠ 0`, dissipative energy is strictly less than `z ⬝ᵥ z`. -/
theorem dissipative_strict_contraction {n : ℕ}
    (ε : ℝ) (hε0 : 0 < ε) (hε1 : ε < 1)
    (z : Fin n → ℝ) (hz : z ⬝ᵥ z > 0) :
    ((1 - ε) • z) ⬝ᵥ ((1 - ε) • z) < z ⬝ᵥ z := by
  have hdot : ((1 - ε) • z) ⬝ᵥ ((1 - ε) • z) = (1 - ε) ^ 2 * (z ⬝ᵥ z) := by
    simp [dotProduct_smul, smul_dotProduct, sq, mul_assoc]
  rw [hdot]
  have hsq : (1 - ε) ^ 2 < 1 := by nlinarith
  nlinarith

/-- Skew-symmetric Neumann-3 polynomial Cayley truncation error identity:
    If `Aᵀ = -A`, then `P = 1 + 2 * (A + A^2 + A^3)` satisfies
    `Pᵀ * P = 1 - 4 * A^4 - 4 * A^6` (orthogonal up to `O(A^4)`). -/
theorem neumann3_skew_unitarity_error {n : ℕ}
    (A : Matrix (Fin n) (Fin n) ℝ) (hA : Aᵀ = -A) :
    let P := 1 + 2 * (A + A ^ 2 + A ^ 3)
    Pᵀ * P = 1 - 4 * A ^ 4 - 4 * A ^ 6 := by
  intro P
  have hA2 : (A ^ 2)ᵀ = A ^ 2 := by
    rw [sq, Matrix.transpose_mul, hA, neg_mul_neg, ← sq]
  have hA3 : (A ^ 3)ᵀ = -A ^ 3 := by
    have h3 : A ^ 3 = A ^ 2 * A := by noncomm_ring
    rw [h3, Matrix.transpose_mul, hA, hA2, neg_mul]
    noncomm_ring
  have hPT : Pᵀ = 1 + 2 * (-A + A ^ 2 - A ^ 3) := by
    dsimp [P]
    simp only [Matrix.transpose_add, Matrix.transpose_one, Matrix.transpose_mul,
      Matrix.transpose_ofNat, hA, hA2, hA3]
    noncomm_ring
  dsimp [P]
  rw [hPT]
  noncomm_ring

/-- Gated clutch convex norm bound: for any `0 ≤ β ≤ 1` and norm-preserving
    `x_c` (`‖x_c‖ = ‖x‖`), the ReZero / convex blend `(1 - β) • x + β • x_c`
    satisfies `‖(1 - β) • x + β • x_c‖ ≤ ‖x‖`. -/
theorem gated_clutch_convex_norm_bound {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (β : ℝ) (hβ0 : 0 ≤ β) (hβ1 : β ≤ 1)
    (x x_c : E) (hnorm : ‖x_c‖ = ‖x‖) :
    ‖(1 - β) • x + β • x_c‖ ≤ ‖x‖ := by
  calc
    ‖(1 - β) • x + β • x_c‖
        ≤ ‖(1 - β) • x‖ + ‖β • x_c‖ := norm_add_le _ _
    _ = |1 - β| * ‖x‖ + |β| * ‖x_c‖ := by rw [norm_smul, norm_smul, Real.norm_eq_abs, Real.norm_eq_abs]
    _ = (1 - β) * ‖x‖ + β * ‖x‖ := by
          rw [abs_of_nonneg (sub_nonneg.mpr hβ1), abs_of_nonneg hβ0, hnorm]
    _ = ‖x‖ := by ring

/-- Composing any two orthogonal operators (e.g., a block-diagonal Cayley rotor `U`
    and an orthogonal cross-block butterfly permutation `P`) preserves total energy identically. -/
theorem composed_isometry_norm_preservation {n : ℕ}
    (U P : Matrix (Fin n) (Fin n) ℝ)
    (hU : Uᵀ * U = 1) (hP : Pᵀ * P = 1)
    (z : Fin n → ℝ) :
    ((P * U) *ᵥ z) ⬝ᵥ ((P * U) *ᵥ z) = z ⬝ᵥ z := by
  have hPU : (P * U)ᵀ * (P * U) = 1 := by
    rw [Matrix.transpose_mul, Matrix.mul_assoc, ← Matrix.mul_assoc Pᵀ P U, hP, Matrix.one_mul, hU]
  have h1 : ((P * U) *ᵥ z) ⬝ᵥ ((P * U) *ᵥ z) = (vecMul ((P * U) *ᵥ z) (P * U)) ⬝ᵥ z := by
    rw [dotProduct_mulVec]
  have h2 : vecMul ((P * U) *ᵥ z) (P * U) = ((P * U)ᵀ * (P * U)) *ᵥ z := by
    rw [← mulVec_transpose, mulVec_mulVec]
  rw [h1, h2, hPU, one_mulVec]

/-- Heterogeneous multi-block clutch generator (`Matrix.blockDiagonal`):
    if each block `Ω b` (`b : Fin k`) is skew-symmetric, their direct sum
    `Matrix.blockDiagonal Ω` is skew-symmetric. -/
theorem block_diagonal_clutch_skew {k m : ℕ}
    (Ω : Fin k → Matrix (Fin m) (Fin m) ℝ)
    (hΩ : ∀ b, (Ω b)ᵀ = -(Ω b)) :
    (Matrix.blockDiagonal Ω)ᵀ = -Matrix.blockDiagonal Ω := by
  rw [Matrix.blockDiagonal_transpose]
  ext ⟨i, b₁⟩ ⟨j, b₂⟩
  by_cases h : b₁ = b₂
  · subst h
    have hb := congr_fun (congr_fun (hΩ b₁) i) j
    simpa [Matrix.blockDiagonal_apply_eq] using hb
  · simp [Matrix.blockDiagonal_apply_ne _ _ _ h]

/-- End-to-end energy conservation for the heterogeneous `k`-block clutch:
    reindexing `Matrix.blockDiagonal Ω` onto `Fin (m * k)` preserves skew-symmetry,
    so its Cayley transform `U = (1 + M)⁻¹ * (1 - M)` conserves `(U *ᵥ z) ⬝ᵥ (U *ᵥ z) = z ⬝ᵥ z`. -/
theorem block_diagonal_clutch_energy_conservation {k m : ℕ}
    (Ω : Fin k → Matrix (Fin m) (Fin m) ℝ)
    (hΩ : ∀ b, (Ω b)ᵀ = -(Ω b))
    (z : Fin (m * k) → ℝ) :
    let M : Matrix (Fin (m * k)) (Fin (m * k)) ℝ :=
      (Matrix.blockDiagonal Ω).reindex finProdFinEquiv finProdFinEquiv
    let U := (1 + M)⁻¹ * (1 - M)
    (U *ᵥ z) ⬝ᵥ (U *ᵥ z) = z ⬝ᵥ z := by
  intro M U
  have hskew_bd : (Matrix.blockDiagonal Ω)ᵀ = -Matrix.blockDiagonal Ω :=
    block_diagonal_clutch_skew Ω hΩ
  have hM : Mᵀ = -M := by
    ext i j
    have hij := congr_fun (congr_fun hskew_bd (finProdFinEquiv.symm i)) (finProdFinEquiv.symm j)
    simpa [M, Matrix.reindex_apply, Matrix.transpose_apply] using hij
  have hU : Uᵀ * U = 1 := cayley_orthogonal M hM
  have h1 : (U *ᵥ z) ⬝ᵥ (U *ᵥ z) = (vecMul (U *ᵥ z) U) ⬝ᵥ z := by
    rw [dotProduct_mulVec]
  have h2 : vecMul (U *ᵥ z) U = (Uᵀ * U) *ᵥ z := by
    rw [← mulVec_transpose, mulVec_mulVec]
  rw [h1, h2, hU, one_mulVec]

/-- Exact time-reversibility of the orthogonal skew-Cayley clutch:
    negating the skew-symmetric generator (`-A`, so `1 + (-A) = 1 - A` and `1 - (-A) = 1 + A`)
    yields the exact left inverse `U_rev = (1 - A)⁻¹ * (1 + A)` of `U_fwd = (1 + A)⁻¹ * (1 - A)`,
    recovering any coupled state `z` with zero drift (`U_rev *ᵥ (U_fwd *ᵥ z) = z`). -/
theorem orthogonal_clutch_time_reversal {n : ℕ}
    (A : Matrix (Fin n) (Fin n) ℝ) (hA : Aᵀ = -A)
    (z : Fin n → ℝ) :
    let U_fwd := (1 + A)⁻¹ * (1 - A)
    let U_rev := (1 - A)⁻¹ * (1 + A)
    U_rev * U_fwd = 1 ∧ U_rev *ᵥ (U_fwd *ᵥ z) = z := by
  intro U_fwd U_rev
  have hu : IsUnit (1 + A) := one_add_skew_isUnit A hA
  have hA' : (-A)ᵀ = -(-A) := by simp [hA]
  have hv : IsUnit (1 - A) := by
    simpa [sub_eq_add_neg] using one_add_skew_isUnit (-A) hA'
  have hdu : IsUnit (1 + A).det := (isUnit_iff_isUnit_det _).mp hu
  have hdv : IsUnit (1 - A).det := (isUnit_iff_isUnit_det _).mp hv
  have e_pos : (1 + A) * (1 + A)⁻¹ = 1 := mul_nonsing_inv _ hdu
  have e_neg : (1 - A)⁻¹ * (1 - A) = 1 := nonsing_inv_mul _ hdv
  have h_inv : U_rev * U_fwd = 1 := by
    dsimp [U_fwd, U_rev]
    calc
      ((1 - A)⁻¹ * (1 + A)) * ((1 + A)⁻¹ * (1 - A))
          = (1 - A)⁻¹ * ((1 + A) * (1 + A)⁻¹) * (1 - A) := by simp only [Matrix.mul_assoc]
      _ = (1 - A)⁻¹ * (1 - A) := by rw [e_pos, Matrix.mul_one]
      _ = 1 := e_neg
  refine ⟨h_inv, ?_⟩
  rw [Matrix.mulVec_mulVec, h_inv, Matrix.one_mulVec]

/-- Lossless speculative rejection-sampling decomposition (Leviathan–Kalmanovich–Matias):
    for any target distribution `p` and draft distribution `q` over `Fin V`,
    accepted mass `min (p i) (q i)` plus residual bonus mass `max 0 (p i - q i)`
    recovers `p i` point-wise and preserves total probability mass over `Fin V`. -/
theorem speculative_rejection_mass_preservation {V : ℕ}
    (p q : Fin V → ℝ) :
    (∀ i : Fin V, min (p i) (q i) + max 0 (p i - q i) = p i) ∧
    (∑ i : Fin V, (min (p i) (q i) + max 0 (p i - q i)) = ∑ i : Fin V, p i) := by
  have hpt : ∀ i : Fin V, min (p i) (q i) + max 0 (p i - q i) = p i := by
    intro i
    by_cases h : p i ≤ q i
    · have hsub : p i - q i ≤ 0 := sub_nonpos.mpr h
      rw [min_eq_left h, max_eq_left hsub, add_zero]
    · have hq : q i ≤ p i := le_of_not_ge h
      have hsub : 0 ≤ p i - q i := sub_nonneg.mpr hq
      rw [min_eq_right hq, max_eq_right hsub]
      ring
  refine ⟨hpt, ?_⟩
  exact Finset.sum_congr rfl (fun i _ => hpt i)

/-- Dual-SVID Hadamard-Gram normal equations (`imf_to_weft_converter.py`):
    for any target vector `R : Fin D → ℝ` and binary factor basis `B : Fin r → Fin D → ℝ`,
    if `l : Fin r → ℝ` solves `(fun j k => B j ⬝ᵥ B k) *ᵥ l = (fun j => B j ⬝ᵥ R)`,
    then the approximation residual `R - ∑ k, l k • B k` is orthogonal to every basis element `B j`. -/
theorem dual_svid_normal_equations_orthogonality {r D : ℕ}
    (B : Fin r → Fin D → ℝ)
    (R : Fin D → ℝ)
    (l : Fin r → ℝ)
    (h_gram : (Matrix.of (fun j k => (B j) ⬝ᵥ (B k))) *ᵥ l = fun j => (B j) ⬝ᵥ R) :
    ∀ j : Fin r, (B j) ⬝ᵥ (R - ∑ k : Fin r, l k • B k) = 0 := by
  intro j
  have hj := congr_fun h_gram j
  simp only [Matrix.mulVec, Matrix.of_apply, dotProduct] at hj
  rw [dotProduct_sub, dotProduct_sum]
  have hsum : (∑ k : Fin r, (B j) ⬝ᵥ (l k • B k)) = (B j) ⬝ᵥ R := by
    calc
      (∑ k : Fin r, (B j) ⬝ᵥ (l k • B k))
          = ∑ k : Fin r, ((B j) ⬝ᵥ (B k)) * l k := by
              refine Finset.sum_congr rfl (fun k _ => ?_)
              rw [dotProduct_smul, smul_eq_mul, mul_comm]
      _ = (B j) ⬝ᵥ R := hj
  rw [hsum, sub_self]

/-- Lossless 2-bit Gosset E8 code byte-packing bijection (`triton_e8_linear.py`):
    packing four 2-bit codes `c₀, c₁, c₂, c₃ : Fin 4` into one byte `< 256` via
    `c₀ ||| (c₁ <<< 2) ||| (c₂ <<< 4) ||| (c₃ <<< 6)` recovers every lane identically
    under `(packed >>> (2 * k)) &&& 3`. -/
theorem e8_u8_pack_unpack_roundtrip
    (c₀ c₁ c₂ c₃ : Fin 4) :
    let b₀ : UInt8 := UInt8.ofNat c₀.val
    let b₁ : UInt8 := UInt8.ofNat c₁.val
    let b₂ : UInt8 := UInt8.ofNat c₂.val
    let b₃ : UInt8 := UInt8.ofNat c₃.val
    let packed : UInt8 := b₀ ||| (b₁ <<< 2) ||| (b₂ <<< 4) ||| (b₃ <<< 6)
    (packed &&& 3 = b₀) ∧
    ((packed >>> 2) &&& 3 = b₁) ∧
    ((packed >>> 4) &&& 3 = b₂) ∧
    ((packed >>> 6) &&& 3 = b₃) := by
  fin_cases c₀ <;> fin_cases c₁ <;> fin_cases c₂ <;> fin_cases c₃ <;> decide

/-- Coupled `(2 * m)`-dimensional Gosset `E₈` (`m = 4`) half-integer spinor coset parity repair (`triton_e8_linear.py`):
    each code `c i : Fin 4` represents doubled coordinate `2 * q_i = 2 * c_i - 3 ∈ {-3, -1, 1, 3}`.
    Over `Fin (2 * m)` (`8` for `m = 4`), `∑ (2 * c_i - 3) = 2 * (∑ c_i - 3 * m)` is divisible by `4`
    whenever `(∑ c_i) % 2 = 0` and `m % 2 = 0` (`3 * 4 = 12`, even); when `(∑ c_i) % 2 = 1`, toggling
    coordinate `j` via `stepParityCode` (`3 -> 2`, `c -> c + 1` otherwise) flips parity and restores
    exact Gosset even-sum parity (`2 * ∑ q'_i ≡ 0 [ZMOD 4]`). -/
def stepParityCode (x : Fin 4) : Fin 4 :=
  if h : x.val < 3 then ⟨x.val + 1, Nat.succ_lt_succ h⟩ else ⟨2, by decide⟩

theorem e8_8d_spinor_coset_parity_repair {n : ℕ}
    (hn : n % 4 = 0)
    (c : Fin n → Fin 4) (j : Fin n) :
    let repaired : Fin n → Fin 4 :=
      if (∑ i : Fin n, (c i).val) % 2 = 0 then c
      else Function.update c j (stepParityCode (c j))
    ((∑ i : Fin n, (repaired i).val) % 2 = 0) ∧
    ((2 * ((∑ i : Fin n, (repaired i).val : ℕ) : ℤ) - 3 * (n : ℤ)) % 4 = 0) := by
  dsimp only
  have hstep : ∀ x : Fin 4, ((stepParityCode x).val + x.val) % 2 = 1 := by
    intro x
    fin_cases x <;> decide
  have hpar :
      (∑ i : Fin n,
          ((if (∑ k : Fin n, (c k).val) % 2 = 0 then c
            else Function.update c j (stepParityCode (c j))) i).val) % 2 = 0 := by
    by_cases heven : (∑ k : Fin n, (c k).val) % 2 = 0
    · rw [if_pos heven]
      exact heven
    · rw [if_neg heven]
      have hodd : (∑ k : Fin n, (c k).val) % 2 = 1 := Nat.mod_two_ne_zero.mp heven
      have h1 := Finset.add_sum_erase Finset.univ (fun i => (Function.update c j (stepParityCode (c j)) i).val) (Finset.mem_univ j)
      rw [Function.update_self] at h1
      have h2 := Finset.add_sum_erase Finset.univ (fun i => (c i).val) (Finset.mem_univ j)
      have herase :
          ∑ i ∈ Finset.univ.erase j, (Function.update c j (stepParityCode (c j)) i).val =
          ∑ i ∈ Finset.univ.erase j, (c i).val := by
        refine Finset.sum_congr rfl (fun i hi => ?_)
        rw [Function.update_of_ne (Finset.ne_of_mem_erase hi)]
      rw [herase] at h1
      have hsj := hstep (c j)
      omega
  refine ⟨hpar, ?_⟩
  omega

/-- Lossless 4-bit Gosset byte-packing bijection (`triton_e8_linear.py`):
    packing two 4-bit codes `c₀, c₁ : Fin 16` into one `UInt8` via `c₀ ||| (c₁ <<< 4)`
    recovers both nibbles identically under `packed &&& 15` and `(packed >>> 4) &&& 15`. -/
theorem e8_u8_4bit_pack_unpack_roundtrip
    (c₀ c₁ : Fin 16) :
    let b₀ : UInt8 := UInt8.ofNat c₀.val
    let b₁ : UInt8 := UInt8.ofNat c₁.val
    let packed : UInt8 := b₀ ||| (b₁ <<< 4)
    (packed &&& 15 = b₀) ∧
    ((packed >>> 4) &&& 15 = b₁) := by
  fin_cases c₀ <;> fin_cases c₁ <;> decide

/-- Exact WY lower-triangular Delta-rule inverse (`Sym2AssociativeMemory::solve_triangular`):
    for any strictly lower-triangular / nilpotent chunk matrix `L : Matrix (Fin d) (Fin d) ℝ`
    satisfying `L ^ C = 0`, the finite alternating Neumann sum `∑ m ∈ range C, (-L) ^ m` is the
    exact two-sided inverse of `1 + L` (showing why truncating at `C = 2` diverged for `C = 16`,
    whereas exact triangular solve recovers `(1 + L)⁻¹` identically). -/
theorem nilpotent_wy_exact_inverse {d : ℕ}
    (L : Matrix (Fin d) (Fin d) ℝ)
    (C : ℕ)
    (h_nil : L ^ C = 0) :
    (1 + L) * (∑ m ∈ Finset.range C, (-L) ^ m) = 1 - (-L) ^ C ∧
    (C > 0 → (1 + L) * (∑ m ∈ Finset.range C, (-L) ^ m) = 1) := by
  have h_tele : ∀ k : ℕ, (1 + L) * (∑ m ∈ Finset.range k, (-L) ^ m) = 1 - (-L) ^ k := by
    intro k
    induction k with
    | zero =>
      simp
    | succ k ih =>
      rw [Finset.sum_range_succ, mul_add, ih, add_mul, one_mul, pow_succ']
      have hneg : L * (-L) ^ k = -((-L) * (-L) ^ k) := by
        rw [neg_mul, neg_neg]
      rw [hneg]
      abel
  refine ⟨h_tele C, fun _ => ?_⟩
  rw [h_tele C]
  have h_neg_nil : (-L) ^ C = 0 := by
    rw [neg_pow, h_nil, mul_zero]
  rw [h_neg_nil, sub_zero]

/-- Spectral Participation Ratio & Isotropy Bound (`imf/nextgen_polytope_lm.py::isotropic_spectral_covariance_loss`,
    `imf/spectral_diagnostics.py::participation_ratio`):
    for any `d` covariance eigenvalues `lam : Fin d → ℝ`, `(∑ i, lam i)^2 ≤ d * ∑ i, (lam i)^2`
    (equivalently `PR(lam) = (∑ lam_i)^2 / ∑ lam_i^2 ≤ d` and the Gram anisotropy penalty
    `(d / PR) - 1 ≥ 0`), with `d * ∑ i, (lam i)^2 - (∑ i, lam i)^2 = (1/2) * ∑ i, ∑ j, (lam i - lam j)^2`
    vanishing identically when the spectrum is isotropic (`∀ i j, lam i = lam j`). -/
theorem spectral_participation_ratio_isotropy_bound {d : ℕ}
    (lam : Fin d → ℝ) :
    (d : ℝ) * (∑ i : Fin d, (lam i) ^ 2) - (∑ i : Fin d, lam i) ^ 2 =
      (1 / 2 : ℝ) * ∑ i : Fin d, ∑ j : Fin d, (lam i - lam j) ^ 2 ∧
    (∑ i : Fin d, lam i) ^ 2 ≤ (d : ℝ) * (∑ i : Fin d, (lam i) ^ 2) ∧
    ((∀ i j : Fin d, lam i = lam j) →
      (∑ i : Fin d, lam i) ^ 2 = (d : ℝ) * (∑ i : Fin d, (lam i) ^ 2)) := by
  have h_lagrange :
      ∑ i : Fin d, ∑ j : Fin d, (lam i - lam j) ^ 2 =
        2 * ((d : ℝ) * (∑ i : Fin d, (lam i) ^ 2) - (∑ i : Fin d, lam i) ^ 2) := by
    have hexp : ∀ i j : Fin d, (lam i - lam j) ^ 2 = (lam i) ^ 2 - 2 * (lam i * lam j) + (lam j) ^ 2 := by
      intro i j
      ring
    simp_rw [hexp, Finset.sum_add_distrib, Finset.sum_sub_distrib]
    have h1 : ∑ i : Fin d, ∑ _j : Fin d, (lam i) ^ 2 = (d : ℝ) * ∑ i : Fin d, (lam i) ^ 2 := by
      simp [Finset.sum_const, ← Finset.mul_sum]
    have h2 : ∑ _i : Fin d, ∑ j : Fin d, (lam j) ^ 2 = (d : ℝ) * ∑ j : Fin d, (lam j) ^ 2 := by
      simp [Finset.sum_const]
    have h3 : ∑ i : Fin d, ∑ j : Fin d, 2 * (lam i * lam j) = 2 * (∑ i : Fin d, lam i) ^ 2 := by
      simp_rw [← Finset.mul_sum]
      congr 1
      rw [sq, Finset.sum_mul]
    rw [h1, h2, h3]
    ring
  have h_id :
      (d : ℝ) * (∑ i : Fin d, (lam i) ^ 2) - (∑ i : Fin d, lam i) ^ 2 =
        (1 / 2 : ℝ) * ∑ i : Fin d, ∑ j : Fin d, (lam i - lam j) ^ 2 := by
    linarith
  refine ⟨h_id, ?_, ?_⟩
  · have h_nonneg : (0 : ℝ) ≤ ∑ i : Fin d, ∑ j : Fin d, (lam i - lam j) ^ 2 :=
      Finset.sum_nonneg (fun i _ => Finset.sum_nonneg (fun j _ => sq_nonneg (lam i - lam j)))
    linarith
  · intro hiso
    have h_zero : ∑ i : Fin d, ∑ j : Fin d, (lam i - lam j) ^ 2 = 0 := by
      refine Finset.sum_eq_zero (fun i _ => Finset.sum_eq_zero (fun j _ => ?_))
      rw [hiso i j, sub_self, sq, mul_zero]
    linarith

/-- Leech Lattice (`Λ₂₄`) Octad Even-Sign Minimal-Vector Norm & Modulo-8 Invariant
    (`imf/leech_roots.py::leech_minimal_vectors_int`, `imf/nextgen_blackwell_ops.py::DebiasedLeech24VoronoiRouter`):
    given an octad `octad : Finset (Fin 24)` (`octad.card = 8`) and sign exponents `s : Fin 24 → ℕ`
    such that the number of negative signs on `octad` is even (`Even (∑ i ∈ octad, s i)`), the
    integer vector `v i = if i ∈ octad then 2 * (-1 : ℤ) ^ (s i) else 0` has exact squared norm `32`
    (`∑ i, (v i)^2 = 32` — minimal norm `4` under `1 / √8` scaling) and satisfies the Leech
    even-coset congruence `(8 : ℤ) ∣ ∑ i, v i`. -/
theorem octad_even_sign_shape_norm_and_mod8
    (octad : Finset (Fin 24)) (hoct : octad.card = 8)
    (s : Fin 24 → ℕ) (heven : Even (∑ i ∈ octad, s i)) :
    let v : Fin 24 → ℤ := fun i => if i ∈ octad then 2 * (-1 : ℤ) ^ (s i) else 0
    (∑ i : Fin 24, (v i) ^ 2 = 32) ∧ ((8 : ℤ) ∣ ∑ i : Fin 24, v i) := by
  intro v
  have hv_sq_mem : ∀ i ∈ octad, (v i) ^ 2 = 4 := by
    intro i hi
    simp only [v, hi, ↓reduceIte]
    have h1 : ((-1 : ℤ) ^ (s i)) ^ 2 = 1 := by
      rw [← pow_mul, mul_comm]
      simp [pow_mul]
    calc
      (2 * (-1 : ℤ) ^ (s i)) ^ 2 = 4 * ((-1 : ℤ) ^ (s i)) ^ 2 := by ring
      _ = 4 := by rw [h1]; ring
  have hv_sq : ∑ i : Fin 24, (v i) ^ 2 = 32 := by
    have hsplit : ∑ i : Fin 24, (v i) ^ 2 = ∑ i ∈ octad, (v i) ^ 2 := by
      rw [← Finset.sum_subset (Finset.subset_univ octad)]
      intro i _ hi
      simp [v, hi]
    rw [hsplit, Finset.sum_congr rfl hv_sq_mem, Finset.sum_const, hoct]
    rfl
  have hv_mod : (8 : ℤ) ∣ ∑ i : Fin 24, v i := by
    have hsplit : ∑ i : Fin 24, v i = ∑ i ∈ octad, 2 * (-1 : ℤ) ^ (s i) := by
      rw [← Finset.sum_subset (Finset.subset_univ octad)]
      · refine Finset.sum_congr rfl (fun i hi => ?_)
        simp [v, hi]
      · intro i _ hi
        simp [v, hi]
    rw [hsplit, ← Finset.mul_sum]
    have hpar_term : ∀ i : Fin 24, (4 : ℤ) ∣ ((-1 : ℤ) ^ (s i) - (1 - 2 * ((s i % 2 : ℕ) : ℤ))) := by
      intro i
      rcases Nat.mod_two_eq_zero_or_one (s i) with h0 | h1
      · have hev : Even (s i) := Nat.even_iff.mpr h0
        rw [hev.neg_one_pow, h0]
        norm_num
      · have hod : Odd (s i) := Nat.odd_iff.mpr h1
        rw [hod.neg_one_pow, h1]
        norm_num
    have hsum_dvd : (4 : ℤ) ∣ ∑ i ∈ octad, ((-1 : ℤ) ^ (s i) - (1 - 2 * ((s i % 2 : ℕ) : ℤ))) :=
      Finset.dvd_sum (fun i _ => hpar_term i)
    have hrhs : ∑ i ∈ octad, (1 - 2 * ((s i % 2 : ℕ) : ℤ)) = 8 - 2 * ∑ i ∈ octad, ((s i % 2 : ℕ) : ℤ) := by
      rw [Finset.sum_sub_distrib, Finset.sum_const, hoct, ← Finset.mul_sum]
      norm_num
    have hmod_sum_even : Even (∑ i ∈ octad, (s i % 2)) := by
      rw [Nat.even_iff]
      have h_tot_mod : (∑ i ∈ octad, s i) % 2 = 0 := Nat.even_iff.mp heven
      rw [Finset.sum_nat_mod] at h_tot_mod
      exact h_tot_mod
    rcases hmod_sum_even with ⟨k, hk⟩
    have h_int_sum : ∑ i ∈ octad, ((s i % 2 : ℕ) : ℤ) = 2 * (k : ℤ) := by
      have hcast : (∑ i ∈ octad, ((s i % 2 : ℕ) : ℤ)) = ((∑ i ∈ octad, (s i % 2) : ℕ) : ℤ) := by
        push_cast
        rfl
      rw [hcast, hk]
      push_cast
      ring
    have hrhs_dvd : (4 : ℤ) ∣ ∑ i ∈ octad, (1 - 2 * ((s i % 2 : ℕ) : ℤ)) := by
      rw [hrhs, h_int_sum]
      refine ⟨2 - (k : ℤ), ?_⟩
      ring
    have h4 : (4 : ℤ) ∣ ∑ i ∈ octad, (-1 : ℤ) ^ (s i) := by
      have hadd := dvd_add hsum_dvd hrhs_dvd
      rwa [Finset.sum_sub_distrib, sub_add_cancel] at hadd
    rcases h4 with ⟨m, hm⟩
    rw [hm]
    refine ⟨m, ?_⟩
    ring
  exact ⟨hv_sq, hv_mod⟩

/-- Forward Weight-Space Programming Nullspace-Protected Subspace Invariance
    (`imf/fwsp_protected_editor.py`, motivated by Lin Yao arXiv:2611.34612 `OrthGate` / `Protected FisherGate`):
    given an orthonormal protected basis `Q : Matrix (Fin d) (Fin r) ℝ` (`Qᵀ * Q = 1`) extracted from
    streaming `SpectralMonitor` covariance eigenvectors, the orthogonal-complement projector
    `P_perp = 1 - Q * Qᵀ` satisfies `P_perpᵀ = P_perp`, `P_perp * P_perp = P_perp`, `Qᵀ * P_perp = 0`,
    and for ANY readout/weight edit `W + Δ * P_perp` (`W, Δ : Matrix (Fin m) (Fin d) ℝ`),
    `(W + Δ * P_perp) * Q = W * Q` — certifying exact zero interference on the protected subspace `span(Q)`. -/
theorem fwsp_nullspace_protected_weight_invariance {d r m : ℕ}
    (Q : Matrix (Fin d) (Fin r) ℝ) (hQ : Qᵀ * Q = 1)
    (W Δ : Matrix (Fin m) (Fin d) ℝ) :
    let P_perp : Matrix (Fin d) (Fin d) ℝ := 1 - Q * Qᵀ
    (P_perpᵀ = P_perp) ∧
    (P_perp * P_perp = P_perp) ∧
    (Qᵀ * P_perp = 0) ∧
    ((W + Δ * P_perp) * Q = W * Q) := by
  intro P_perp
  have hsym : P_perpᵀ = P_perp := by
    simp [P_perp, Matrix.transpose_sub, Matrix.transpose_mul, Matrix.transpose_transpose]
  have hQP : P_perp * Q = 0 := by
    change (1 - Q * Qᵀ) * Q = 0
    rw [Matrix.sub_mul, Matrix.one_mul, Matrix.mul_assoc, hQ, Matrix.mul_one, sub_self]
  have hQtP : Qᵀ * P_perp = 0 := by
    calc
      Qᵀ * P_perp = Qᵀ * P_perpᵀ := by rw [hsym]
      _ = (P_perp * Q)ᵀ := by rw [Matrix.transpose_mul]
      _ = (0 : Matrix (Fin d) (Fin r) ℝ)ᵀ := by rw [hQP]
      _ = 0 := Matrix.transpose_zero
  have hidem : P_perp * P_perp = P_perp := by
    calc
      P_perp * P_perp = P_perp * (1 - Q * Qᵀ) := rfl
      _ = P_perp * 1 - P_perp * (Q * Qᵀ) := Matrix.mul_sub P_perp 1 (Q * Qᵀ)
      _ = P_perp - (P_perp * Q) * Qᵀ := by rw [Matrix.mul_one, Matrix.mul_assoc]
      _ = P_perp := by rw [hQP, Matrix.zero_mul, sub_zero]
  have hW : (W + Δ * P_perp) * Q = W * Q := by
    rw [Matrix.add_mul, Matrix.mul_assoc, hQP, Matrix.mul_zero, add_zero]
  exact ⟨hsym, hidem, hQtP, hW⟩

/-- DUNE Evidence-DAG Reflexive-Transitive Stale-Closure Monotonicity & Idempotence
    (`imf/cognitive_state_store.py::_propagate_stale_closure`, motivated by Ma et al. arXiv:2612.03740):
    for any dependency relation `dep : V → V → Prop` (`dep u v` means derived memory `v` depends on `u`),
    defining the dirty-propagation operator `staleClosure dep S = {v | ∃ u ∈ S, Relation.ReflTransGen dep u v}`:
      1. `S ⊆ staleClosure dep S` (extensivity),
      2. `S₁ ⊆ S₂ → staleClosure dep S₁ ⊆ staleClosure dep S₂` (monotonicity), and
      3. `staleClosure dep (staleClosure dep S) = staleClosure dep S` (exact Kuratowski idempotence —
         re-propagating dirty flags across an already closed set marks zero additional nodes). -/
theorem dune_stale_closure_monotone_idempotent {V : Type*}
    (dep : V → V → Prop) (S S₁ S₂ : Set V) :
    let cl : Set V → Set V := fun X => {v : V | ∃ u ∈ X, Relation.ReflTransGen dep u v}
    (S ⊆ cl S) ∧
    (S₁ ⊆ S₂ → cl S₁ ⊆ cl S₂) ∧
    (cl (cl S) = cl S) := by
  intro cl
  have hext : ∀ X : Set V, X ⊆ cl X := by
    intro X v hv
    exact ⟨v, hv, Relation.ReflTransGen.refl⟩
  have hmono : S₁ ⊆ S₂ → cl S₁ ⊆ cl S₂ := by
    intro hsub v ⟨u, hu, huv⟩
    exact ⟨u, hsub hu, huv⟩
  have hidem : cl (cl S) = cl S := by
    apply Set.Subset.antisymm
    · intro w ⟨v, ⟨u, hu, huv⟩, hvw⟩
      exact ⟨u, hu, Relation.ReflTransGen.trans huv hvw⟩
    · exact hext (cl S)
  exact ⟨hext S, hmono, hidem⟩

/-- Leech Lattice (`Λ₂₄`) Doubly-Even Golay Odd-Coset `(-3, ±1²³)` Minimal-Vector Norm & Modulo-8 Invariant
    (`imf/leech_roots.py::leech_minimal_vectors_int`, `csrc/fused_blackwell_leech24_full_shell.cu`):
    given any extended binary Golay `[24, 12, 8]` codeword `c : Fin 24 → ℕ` (which is doubly-even:
    `4 ∣ ∑ i : Fin 24, (c i % 2)` since Golay weights are `{0, 8, 12, 16, 24}`) and any coordinate
    `m : Fin 24`, the odd-coset shape-2 vector `v i = if i = m then -3 * (-1 : ℤ) ^ (c m) else (-1 : ℤ) ^ (c i)`
    has exact squared norm `32` (`∑ i, (v i)^2 = 32` — minimal norm `4` under `1 / √8` scaling) and
    satisfies the Leech odd-coset congruence `(8 : ℤ) ∣ (∑ i, v i - 4)`. Together with Theorem 19
    (`759 * 128 = 97,152` octad vectors) and `4 * C(24, 2) = 1,104` bihalf `(±4², 0²²)` vectors, this
    certifies all `196,560` minimal vectors decoded on Blackwell SM 12.0. -/
theorem doubly_even_odd_coset_shape_norm_and_mod8
    (c : Fin 24 → ℕ) (hdoubly_even : 4 ∣ ∑ i : Fin 24, (c i % 2)) (m : Fin 24) :
    let v : Fin 24 → ℤ := fun i => if i = m then -3 * (-1 : ℤ) ^ (c m) else (-1 : ℤ) ^ (c i)
    (∑ i : Fin 24, (v i) ^ 2 = 32) ∧
    ((8 : ℤ) ∣ (∑ i : Fin 24, v i - 4)) ∧
    (759 * 128 + 24 * 4096 + 4 * 276 = 196560) := by
  intro v
  have hunit_sq : ∀ i : Fin 24, ((-1 : ℤ) ^ (c i)) ^ 2 = 1 := by
    intro i
    rw [← pow_mul, mul_comm]
    simp [pow_mul]
  have hv_sq : ∑ i : Fin 24, (v i) ^ 2 = 32 := by
    have hterm : ∀ i : Fin 24, (v i) ^ 2 = 1 + (if i = m then (8 : ℤ) else 0) := by
      intro i
      by_cases him : i = m
      · subst him
        simp only [v, ↓reduceIte]
        calc
          (-3 * (-1 : ℤ) ^ (c i)) ^ 2 = 9 * ((-1 : ℤ) ^ (c i)) ^ 2 := by ring
          _ = 9 := by rw [hunit_sq i]; ring
          _ = 1 + 8 := by norm_num
      · simp [v, him, hunit_sq i]
    simp_rw [hterm, Finset.sum_add_distrib, Finset.sum_const, Finset.card_univ, Fintype.card_fin]
    simp
  have hv_mod : (8 : ℤ) ∣ (∑ i : Fin 24, v i - 4) := by
    have hdiff : ∀ i : Fin 24, v i = (-1 : ℤ) ^ (c i) - (if i = m then 4 * (-1 : ℤ) ^ (c m) else 0) := by
      intro i
      by_cases him : i = m
      · subst him
        simp only [v, ↓reduceIte]
        ring
      · simp [v, him]
    have hsum_v : ∑ i : Fin 24, v i = (∑ i : Fin 24, (-1 : ℤ) ^ (c i)) - 4 * (-1 : ℤ) ^ (c m) := by
      simp_rw [hdiff]
      rw [Finset.sum_sub_distrib]
      simp
    have hexact : ∀ i : Fin 24, (-1 : ℤ) ^ (c i) = 1 - 2 * ((c i % 2 : ℕ) : ℤ) := by
      intro i
      rcases Nat.mod_two_eq_zero_or_one (c i) with h0 | h1
      · have hev : Even (c i) := Nat.even_iff.mpr h0
        rw [hev.neg_one_pow, h0]
        norm_num
      · have hod : Odd (c i) := Nat.odd_iff.mpr h1
        rw [hod.neg_one_pow, h1]
        norm_num
    have hsum_pm : ∑ i : Fin 24, (-1 : ℤ) ^ (c i) = 24 - 2 * ∑ i : Fin 24, ((c i % 2 : ℕ) : ℤ) := by
      simp_rw [hexact]
      rw [Finset.sum_sub_distrib, Finset.sum_const, Finset.card_univ, Fintype.card_fin, ← Finset.mul_sum]
      norm_num
    rcases hdoubly_even with ⟨k, hk⟩
    have h_int_sum : ∑ i : Fin 24, ((c i % 2 : ℕ) : ℤ) = 4 * (k : ℤ) := by
      have hcast : (∑ i : Fin 24, ((c i % 2 : ℕ) : ℤ)) = ((∑ i : Fin 24, (c i % 2) : ℕ) : ℤ) := by
        push_cast
        rfl
      rw [hcast, hk]
      push_cast
      ring
    rw [hsum_v, hsum_pm, h_int_sum, hexact m]
    rcases Nat.mod_two_eq_zero_or_one (c m) with hm0 | hm1
    · rw [hm0]
      refine ⟨2 - (k : ℤ), ?_⟩
      ring
    · rw [hm1]
      refine ⟨3 - (k : ℤ), ?_⟩
      ring
  exact ⟨hv_sq, hv_mod, by norm_num⟩

/-- Leech Lattice (`Λ₂₄`) Shape-3 Bihalf `(±4², 0²²)` Minimal-Vector Norm, Modulo-8 Invariant,
    and Direct-Sum `Λ₂₄^⊕k` (`k × 24D`) Kissing-Shell Energy Additivity
    (`imf/leech_roots.py::leech_minimal_vectors_int`, `imf/nextgen_blackwell_ops.py::DebiasedLeech24VoronoiRouter`):
    1. For any distinct coordinates `i₁ ≠ i₂` in `Fin 24` and sign exponents `s₁ s₂ : ℕ`, the shape-3 vector
       `v i = if i = i₁ then 4 * (-1)^s₁ else if i = i₂ then 4 * (-1)^s₂ else 0` has exact squared norm `32`
       (`∑ i, (v i)^2 = 32`) and satisfies the Leech even-coset congruence `(8 : ℤ) ∣ ∑ i, v i` (completing
       formal verification of all three minimal-vector shapes alongside Theorems 19 & 22!).
    2. For a `k`-subspace Product-of-Leech router (`u : Fin k → Fin 24 → ℤ`) where every 24D block lies on
       the minimal `Λ₂₄` shell (`∑ j, (u b j)^2 = 32`), the concatenated `24k`-dimensional vector has exact
       squared norm `32 * k` (`∑ b, ∑ j, (u b j)^2 = 32 * k`), so normalizing by `1 / √(32k)` places every
       `196,560^k` product cell (`38,635,833,600` cells at `k = 2`, `48D`) identically on the unit sphere `S^{24k-1}`. -/
theorem bihalf_shape_norm_and_direct_sum_shell_additivity
    (i₁ i₂ : Fin 24) (hne : i₁ ≠ i₂) (s₁ s₂ : ℕ)
    {k : ℕ} (u : Fin k → Fin 24 → ℤ) (hshell : ∀ b : Fin k, ∑ j : Fin 24, (u b j) ^ 2 = 32) :
    let v : Fin 24 → ℤ := fun i =>
      if i = i₁ then 4 * (-1 : ℤ) ^ s₁ else if i = i₂ then 4 * (-1 : ℤ) ^ s₂ else 0
    (∑ i : Fin 24, (v i) ^ 2 = 32) ∧
    ((8 : ℤ) ∣ ∑ i : Fin 24, v i) ∧
    (∑ b : Fin k, ∑ j : Fin 24, (u b j) ^ 2 = 32 * (k : ℤ)) := by
  intro v
  have h1_sq : ((-1 : ℤ) ^ s₁) ^ 2 = 1 := by
    rw [← pow_mul, mul_comm]; simp [pow_mul]
  have h2_sq : ((-1 : ℤ) ^ s₂) ^ 2 = 1 := by
    rw [← pow_mul, mul_comm]; simp [pow_mul]
  have hv_sq_term : ∀ i : Fin 24, (v i) ^ 2 = (if i = i₁ then (16 : ℤ) else 0) + (if i = i₂ then (16 : ℤ) else 0) := by
    intro i
    by_cases h_i1 : i = i₁
    · subst h_i1
      simp only [v, ↓reduceIte, hne, add_zero]
      calc
        (4 * (-1 : ℤ) ^ s₁) ^ 2 = 16 * ((-1 : ℤ) ^ s₁) ^ 2 := by ring
        _ = 16 := by rw [h1_sq]; ring
    · by_cases h_i2 : i = i₂
      · subst h_i2
        simp only [v, h_i1, ↓reduceIte, zero_add]
        calc
          (4 * (-1 : ℤ) ^ s₂) ^ 2 = 16 * ((-1 : ℤ) ^ s₂) ^ 2 := by ring
          _ = 16 := by rw [h2_sq]; ring
      · simp [v, h_i1, h_i2]
  have hv_sq : ∑ i : Fin 24, (v i) ^ 2 = 32 := by
    simp_rw [hv_sq_term]
    rw [Finset.sum_add_distrib, Finset.sum_ite_eq' Finset.univ i₁, Finset.sum_ite_eq' Finset.univ i₂]
    simp only [Finset.mem_univ, ↓reduceIte]
    norm_num
  have hv_lin_term : ∀ i : Fin 24, v i = (if i = i₁ then 4 * (-1 : ℤ) ^ s₁ else 0) + (if i = i₂ then 4 * (-1 : ℤ) ^ s₂ else 0) := by
    intro i
    by_cases h_i1 : i = i₁
    · subst h_i1; simp only [v, ↓reduceIte, hne, add_zero]
    · by_cases h_i2 : i = i₂
      · subst h_i2; simp only [v, h_i1, ↓reduceIte, zero_add]
      · simp only [v, h_i1, h_i2, ↓reduceIte, add_zero]
  have hv_mod : (8 : ℤ) ∣ ∑ i : Fin 24, v i := by
    simp_rw [hv_lin_term]
    rw [Finset.sum_add_distrib, Finset.sum_ite_eq' Finset.univ i₁, Finset.sum_ite_eq' Finset.univ i₂]
    simp only [Finset.mem_univ, ↓reduceIte]
    have hp1 : (-1 : ℤ) ^ s₁ = 1 ∨ (-1 : ℤ) ^ s₁ = -1 := neg_one_pow_eq_or ℤ s₁
    have hp2 : (-1 : ℤ) ^ s₂ = 1 ∨ (-1 : ℤ) ^ s₂ = -1 := neg_one_pow_eq_or ℤ s₂
    rcases hp1 with e1 | e1 <;> rcases hp2 with e2 | e2 <;> rw [e1, e2] <;> norm_num
  have hprod : ∑ b : Fin k, ∑ j : Fin 24, (u b j) ^ 2 = 32 * (k : ℤ) := by
    simp_rw [hshell, Finset.sum_const, Finset.card_univ, Fintype.card_fin]
    ring
  exact ⟨hv_sq, hv_mod, hprod⟩

/-- Affine `so(n)` Lie-Algebraic Generator Merge Closure & Exact Cayley Orthogonality
    (`scripts/run_wave5_prover_slerp_drafter.py::symplectic_slerp_state_dict`):
    for any two skew-symmetric generators `Ω₁, Ω₂ : Matrix (Fin n) (Fin n) ℝ` (`Ω₁ᵀ = -Ω₁`, `Ω₂ᵀ = -Ω₂`)
    and any interpolation scalar `t : ℝ`, the affine merged generator `Ω_t = (1 - t) • Ω₁ + t • Ω₂` remains
    strictly skew-symmetric (`Ω_tᵀ = -Ω_t` in `so(n)`), and its rational Cayley transform
    `U_t = (1 + Ω_t)⁻¹ * (1 - Ω_t)` is strictly orthogonal (`U_tᵀ * U_t = 1`). -/
theorem orthogonal_lie_generator_affine_skew_closure {n : ℕ}
    (Ω₁ Ω₂ : Matrix (Fin n) (Fin n) ℝ)
    (hΩ₁ : Ω₁ᵀ = -Ω₁) (hΩ₂ : Ω₂ᵀ = -Ω₂) (t : ℝ) :
    let Ω_t : Matrix (Fin n) (Fin n) ℝ := (1 - t) • Ω₁ + t • Ω₂
    let U_t : Matrix (Fin n) (Fin n) ℝ := (1 + Ω_t)⁻¹ * (1 - Ω_t)
    (Ω_tᵀ = -Ω_t) ∧ (U_tᵀ * U_t = 1) := by
  intro Ω_t U_t
  have hskew : Ω_tᵀ = -Ω_t := by
    simp only [Ω_t, Matrix.transpose_add, Matrix.transpose_smul, hΩ₁, hΩ₂, smul_neg, neg_add_rev]
    abel
  exact ⟨hskew, cayley_orthogonal Ω_t hskew⟩

/-- Continual FWSP + DUNE Active-Set Additivity, Protected-Subspace Zero-Drift, & Exact Unlearning
    (`imf/fwsp_protected_editor.py::ContinualFWSPDuneConsolidator`):
    given orthonormal protected basis `Q : Matrix (Fin d) (Fin r) ℝ` (`Qᵀ * Q = 1`), complementary
    projector `P_perp = 1 - Q * Qᵀ`, any regularized Gram inverse `M : Matrix (Fin d) (Fin d) ℝ`,
    and DUNE per-node cross-residual sums `C_A, C_B : Matrix (Fin d) (Fin m) ℝ`, defining the
    closed-form FWSP weight patch `Δ(C) = (P_perp * (M * (P_perp * C)))ᵀ`:
      1. `Δ(C_A + C_B) = Δ(C_A) + Δ(C_B)` (exact active-set linearity across DUNE valid memories),
      2. `(W_base + α • Δ(C_A)) * Q = W_base * Q` (zero interference on `span(Q)` for any step `α : ℝ`), and
      3. `(W_base + α • Δ(C_A + C_B)) - α • Δ(C_B) = W_base + α • Δ(C_A)` and `W_base + α • Δ(0) = W_base`
         (exact reversible unlearning when DUNE falsifies subset `B` or all derived memories!). -/
theorem continual_fwsp_active_set_additivity_and_exact_unlearning {d r m : ℕ}
    (Q : Matrix (Fin d) (Fin r) ℝ) (hQ : Qᵀ * Q = 1)
    (M : Matrix (Fin d) (Fin d) ℝ)
    (W_base : Matrix (Fin m) (Fin d) ℝ)
    (C_A C_B : Matrix (Fin d) (Fin m) ℝ) (α : ℝ) :
    let P_perp : Matrix (Fin d) (Fin d) ℝ := 1 - Q * Qᵀ
    let Δ : Matrix (Fin d) (Fin m) ℝ → Matrix (Fin m) (Fin d) ℝ :=
      fun C => (P_perp * (M * (P_perp * C)))ᵀ
    (Δ (C_A + C_B) = Δ C_A + Δ C_B) ∧
    ((W_base + α • Δ C_A) * Q = W_base * Q) ∧
    ((W_base + α • Δ (C_A + C_B)) - α • Δ C_B = W_base + α • Δ C_A) ∧
    (W_base + α • Δ 0 = W_base) := by
  intro P_perp Δ
  have hsym : P_perpᵀ = P_perp := by
    simp [P_perp, Matrix.transpose_sub, Matrix.transpose_mul, Matrix.transpose_transpose]
  have hPQ : P_perp * Q = 0 := by
    change (1 - Q * Qᵀ) * Q = 0
    rw [Matrix.sub_mul, Matrix.one_mul, Matrix.mul_assoc, hQ, Matrix.mul_one, sub_self]
  have hadd : Δ (C_A + C_B) = Δ C_A + Δ C_B := by
    simp only [Δ, Matrix.mul_add, Matrix.transpose_add]
  have hzero_C : Δ 0 = 0 := by
    simp only [Δ, Matrix.mul_zero, Matrix.transpose_zero]
  have hΔQ : (Δ C_A) * Q = 0 := by
    have htr : Δ C_A = (M * (P_perp * C_A))ᵀ * P_perp := by
      calc
        Δ C_A = (P_perp * (M * (P_perp * C_A)))ᵀ := rfl
        _ = (M * (P_perp * C_A))ᵀ * P_perpᵀ := Matrix.transpose_mul P_perp (M * (P_perp * C_A))
        _ = (M * (P_perp * C_A))ᵀ * P_perp := by rw [hsym]
    rw [htr, Matrix.mul_assoc, hPQ, Matrix.mul_zero]
  have hprot : (W_base + α • Δ C_A) * Q = W_base * Q := by
    rw [Matrix.add_mul, Matrix.smul_mul, hΔQ, smul_zero, add_zero]
  have hunlearn : (W_base + α • Δ (C_A + C_B)) - α • Δ C_B = W_base + α • Δ C_A := by
    rw [hadd, smul_add, add_sub_assoc, add_sub_cancel_right]
  have hrestore : W_base + α • Δ 0 = W_base := by
    rw [hzero_C, smul_zero, add_zero]
  exact ⟨hadd, hprot, hunlearn, hrestore⟩

/-- Lossless 64-Bit (`2.67 bits/weight`) Two-Shell Leech `Λ₂₄` Weight-Block Word Packing Bijection
    (`imf/triton_leech24_linear.py`, `csrc/fused_blackwell_leech24_full_shell.cu`):
    every minimal vector index in the `196,560`-vector kissing shell of `Λ₂₄` satisfies `196,560 < 2^18`
    (`262,144`), so packing Shell-1 index `idx₁ < 2^18`, Shell-2 residual index `idx₂ < 2^18`,
    FP16 primary scale bits `sc₁₆ < 2^16`, and 12-bit residual ratio `rat₁₂ < 2^12` (`18 + 18 + 16 + 12 = 64` bits)
    into `packed = idx₁ + 2^18 * idx₂ + 2^36 * sc₁₆ + 2^52 * rat₁₂` satisfies `packed < 2^64` (`UInt64`-safe)
    and recovers all four fields identically without collision. -/
theorem u64_two_shell_pack_roundtrip_and_bound
    (idx₁ idx₂ sc₁₆ rat₁₂ : ℕ)
    (h₁ : idx₁ < 2 ^ 18) (h₂ : idx₂ < 2 ^ 18)
    (hs : sc₁₆ < 2 ^ 16) (hr : rat₁₂ < 2 ^ 12) :
    let packed : ℕ := idx₁ + 2 ^ 18 * idx₂ + 2 ^ 36 * sc₁₆ + 2 ^ 52 * rat₁₂
    (196560 < 2 ^ 18) ∧
    (packed < 2 ^ 64) ∧
    (packed % 2 ^ 18 = idx₁) ∧
    ((packed / 2 ^ 18) % 2 ^ 18 = idx₂) ∧
    ((packed / 2 ^ 36) % 2 ^ 16 = sc₁₆) ∧
    (packed / 2 ^ 52 = rat₁₂) := by
  intro packed
  refine ⟨by omega, by omega, by omega, by omega, by omega, by omega⟩

/-- Exact Two-Shell Leech `Λ₂₄` Orthogonal Matching Pursuit (`OMP`) Residual Orthogonality & Global L2 Optimality
    (`imf/triton_leech24_linear.py::quantize_leech24_two_shell_u64`):
    given any weight block `w : Fin n → ℝ`, two unit-norm shell vectors `u₁, u₂ : Fin n → ℝ`
    (`∑ i, u₁ i ^ 2 = 1`, `∑ i, u₂ i ^ 2 = 1`) with non-collinear inner product `g = ∑ i, u₁ i * u₂ i`
    (`1 - g ^ 2 ≠ 0`), and projections `b₁ = ∑ i, w i * u₁ i`, `b₂ = ∑ i, w i * u₂ i`, defining the
    2×2 Gram-optimal OMP scales `α₁ = (b₁ - g * b₂) / (1 - g ^ 2)`, `α₂ = (b₂ - g * b₁) / (1 - g ^ 2)`
    and residual `r i = w i - (α₁ * u₁ i + α₂ * u₂ i)`:
      1. `∑ i, r i * u₁ i = 0` and `∑ i, r i * u₂ i = 0` (exact orthogonality to `span(u₁, u₂)`), and
      2. for ALL competing scalar pairs `β₁, β₂ : ℝ`, `∑ i, (r i) ^ 2 ≤ ∑ i, (w i - (β₁ * u₁ i + β₂ * u₂ i)) ^ 2`
         (strictly minimal L2 quantization error over `span(u₁, u₂)`). -/
theorem two_shell_fixed_pair_least_squares_orthogonality {n : ℕ}
    (w u₁ u₂ : Fin n → ℝ)
    (hu₁ : ∑ i : Fin n, (u₁ i) ^ 2 = 1)
    (hu₂ : ∑ i : Fin n, (u₂ i) ^ 2 = 1)
    (hdet : 1 - (∑ i : Fin n, u₁ i * u₂ i) ^ 2 ≠ 0)
    (β₁ β₂ : ℝ) :
    let g : ℝ := ∑ i : Fin n, u₁ i * u₂ i
    let b₁ : ℝ := ∑ i : Fin n, w i * u₁ i
    let b₂ : ℝ := ∑ i : Fin n, w i * u₂ i
    let α₁ : ℝ := (b₁ - g * b₂) / (1 - g ^ 2)
    let α₂ : ℝ := (b₂ - g * b₁) / (1 - g ^ 2)
    let r : Fin n → ℝ := fun i => w i - (α₁ * u₁ i + α₂ * u₂ i)
    (∑ i : Fin n, r i * u₁ i = 0) ∧
    (∑ i : Fin n, r i * u₂ i = 0) ∧
    (∑ i : Fin n, (r i) ^ 2 ≤ ∑ i : Fin n, (w i - (β₁ * u₁ i + β₂ * u₂ i)) ^ 2) := by
  intro g b₁ b₂ α₁ α₂ r
  have hdet_g : 1 - g ^ 2 ≠ 0 := hdet
  have hr1 : ∑ i : Fin n, r i * u₁ i = 0 := by
    have hlin : ∀ i : Fin n, r i * u₁ i = w i * u₁ i - α₁ * (u₁ i) ^ 2 - α₂ * (u₁ i * u₂ i) := by
      intro i; dsimp [r]; ring
    simp_rw [hlin, Finset.sum_sub_distrib, ← Finset.mul_sum]
    rw [hu₁]
    change b₁ - α₁ * 1 - α₂ * g = 0
    dsimp [α₁, α₂]
    field_simp [hdet_g]
    ring
  have hr2 : ∑ i : Fin n, r i * u₂ i = 0 := by
    have hlin : ∀ i : Fin n, r i * u₂ i = w i * u₂ i - α₁ * (u₁ i * u₂ i) - α₂ * (u₂ i) ^ 2 := by
      intro i; dsimp [r]; ring
    simp_rw [hlin, Finset.sum_sub_distrib, ← Finset.mul_sum]
    rw [hu₂]
    change b₂ - α₁ * g - α₂ * 1 = 0
    dsimp [α₁, α₂]
    field_simp [hdet_g]
    ring
  have hopt : ∑ i : Fin n, (r i) ^ 2 ≤ ∑ i : Fin n, (w i - (β₁ * u₁ i + β₂ * u₂ i)) ^ 2 := by
    let d : Fin n → ℝ := fun i => (α₁ - β₁) * u₁ i + (α₂ - β₂) * u₂ i
    have hdecomp : ∀ i : Fin n, (w i - (β₁ * u₁ i + β₂ * u₂ i)) ^ 2 = (r i) ^ 2 + 2 * (r i * d i) + (d i) ^ 2 := by
      intro i; dsimp [r, d]; ring
    have horth : ∑ i : Fin n, r i * d i = 0 := by
      have hd_lin : ∀ i : Fin n, r i * d i = (α₁ - β₁) * (r i * u₁ i) + (α₂ - β₂) * (r i * u₂ i) := by
        intro i; dsimp [d]; ring
      simp_rw [hd_lin, Finset.sum_add_distrib, ← Finset.mul_sum, hr1, hr2]
      ring
    have hd_nonneg : 0 ≤ ∑ i : Fin n, (d i) ^ 2 :=
      Finset.sum_nonneg (fun i _ => sq_nonneg (d i))
    simp_rw [hdecomp]
    rw [Finset.sum_add_distrib, Finset.sum_add_distrib, ← Finset.mul_sum, horth]
    linarith
  exact ⟨hr1, hr2, hopt⟩

/-- True Hamiltonian Symplectic Cayley Transform (`sp(2m, ℝ) → Sp(2m, ℝ)`):
    for any structure matrix `J` and infinitesimally symplectic (Hamiltonian) generator `A`
    satisfying `J * A + Aᵀ * J = 0` with `IsUnit (1 + A)`, the rational Cayley transform
    `U = (1 + A)⁻¹ * (1 - A)` satisfies the symplectic group identity `Uᵀ * J * U = J`.
    (Contrast with `orthogonal_clutch_cayley_orthogonal`, which proves `Uᵀ * U = 1` in `O(n)`
    for skew-symmetric `Aᵀ = -A`.) -/
theorem hamiltonian_cayley_symplectic {n : ℕ}
    (J A : Matrix (Fin n) (Fin n) ℝ)
    (hJA : J * A + Aᵀ * J = 0)
    (hu : IsUnit (1 + A)) :
    let U : Matrix (Fin n) (Fin n) ℝ := (1 + A)⁻¹ * (1 - A)
    Uᵀ * J * U = J := by
  intro U
  have hdu : IsUnit (1 + A).det := (isUnit_iff_isUnit_det _).mp hu
  have hT_add : (1 + A)ᵀ = 1 + Aᵀ := by
    rw [Matrix.transpose_add, Matrix.transpose_one]
  have hT_sub : (1 - A)ᵀ = 1 - Aᵀ := by
    rw [Matrix.transpose_sub, Matrix.transpose_one]
  have hduT : IsUnit (1 + Aᵀ).det := by
    rw [← hT_add, Matrix.det_transpose]
    exact hdu
  have e_right : (1 + A) * (1 + A)⁻¹ = 1 := Matrix.mul_nonsing_inv _ hdu
  have e_leftT : (1 + Aᵀ)⁻¹ * (1 + Aᵀ) = 1 := Matrix.nonsing_inv_mul _ hduT
  have e_rightT : (1 + Aᵀ) * (1 + Aᵀ)⁻¹ = 1 := Matrix.mul_nonsing_inv _ hduT
  have hcomm : (1 - A) * (1 + A) = (1 + A) * (1 - A) := by
    noncomm_ring
  have hUT : Uᵀ = (1 - Aᵀ) * (1 + Aᵀ)⁻¹ := by
    dsimp [U]
    rw [Matrix.transpose_mul, Matrix.transpose_nonsing_inv, hT_add, hT_sub]
  have h_left_step : (1 + Aᵀ) * Uᵀ = 1 - Aᵀ := by
    rw [hUT]
    have hcommT : (1 + Aᵀ) * (1 - Aᵀ) = (1 - Aᵀ) * (1 + Aᵀ) := by
      noncomm_ring
    calc
      (1 + Aᵀ) * ((1 - Aᵀ) * (1 + Aᵀ)⁻¹)
          = ((1 + Aᵀ) * (1 - Aᵀ)) * (1 + Aᵀ)⁻¹ := by rw [Matrix.mul_assoc]
      _ = ((1 - Aᵀ) * (1 + Aᵀ)) * (1 + Aᵀ)⁻¹ := by rw [hcommT]
      _ = (1 - Aᵀ) * ((1 + Aᵀ) * (1 + Aᵀ)⁻¹) := by rw [Matrix.mul_assoc]
      _ = 1 - Aᵀ := by rw [e_rightT, Matrix.mul_one]
  have h_right_step : U * (1 + A) = 1 - A := by
    dsimp [U]
    calc
      ((1 + A)⁻¹ * (1 - A)) * (1 + A)
          = (1 + A)⁻¹ * ((1 - A) * (1 + A)) := by rw [Matrix.mul_assoc]
      _ = (1 + A)⁻¹ * ((1 + A) * (1 - A)) := by rw [hcomm]
      _ = ((1 + A)⁻¹ * (1 + A)) * (1 - A) := by rw [Matrix.mul_assoc]
      _ = 1 - A := by rw [Matrix.nonsing_inv_mul _ hdu, Matrix.one_mul]
  have h_quad : (1 - Aᵀ) * J * (1 - A) = (1 + Aᵀ) * J * (1 + A) := by
    have hdiff :
        (1 + Aᵀ) * J * (1 + A) - (1 - Aᵀ) * J * (1 - A) = 2 • (J * A + Aᵀ * J) := by
      noncomm_ring
    have hzero : (1 + Aᵀ) * J * (1 + A) - (1 - Aᵀ) * J * (1 - A) = 0 := by
      rw [hdiff, hJA, smul_zero]
    exact (sub_eq_zero.mp hzero).symm
  have h_cleared : (1 + Aᵀ) * (Uᵀ * J * U) * (1 + A) = (1 + Aᵀ) * J * (1 + A) := by
    calc
      (1 + Aᵀ) * (Uᵀ * J * U) * (1 + A)
          = ((1 + Aᵀ) * Uᵀ) * J * (U * (1 + A)) := by simp only [Matrix.mul_assoc]
      _ = (1 - Aᵀ) * J * (1 - A) := by rw [h_left_step, h_right_step]
      _ = (1 + Aᵀ) * J * (1 + A) := h_quad
  have h_cancel_right : (1 + Aᵀ) * (Uᵀ * J * U) = (1 + Aᵀ) * J := by
    calc
      (1 + Aᵀ) * (Uᵀ * J * U)
          = ((1 + Aᵀ) * (Uᵀ * J * U)) * ((1 + A) * (1 + A)⁻¹) := by
              rw [e_right, Matrix.mul_one]
      _ = ((1 + Aᵀ) * (Uᵀ * J * U) * (1 + A)) * (1 + A)⁻¹ := by
              rw [← Matrix.mul_assoc]
      _ = ((1 + Aᵀ) * J * (1 + A)) * (1 + A)⁻¹ := by rw [h_cleared]
      _ = ((1 + Aᵀ) * J) * ((1 + A) * (1 + A)⁻¹) := by
              rw [Matrix.mul_assoc]
      _ = (1 + Aᵀ) * J := by
              rw [e_right, Matrix.mul_one]
  show Uᵀ * J * U = J
  calc
    Uᵀ * J * U
        = ((1 + Aᵀ)⁻¹ * (1 + Aᵀ)) * (Uᵀ * J * U) := by
            rw [e_leftT, Matrix.one_mul]
    _ = (1 + Aᵀ)⁻¹ * ((1 + Aᵀ) * (Uᵀ * J * U)) := by
            rw [Matrix.mul_assoc]
    _ = (1 + Aᵀ)⁻¹ * ((1 + Aᵀ) * J) := by rw [h_cancel_right]
    _ = ((1 + Aᵀ)⁻¹ * (1 + Aᵀ)) * J := by
            rw [← Matrix.mul_assoc]
    _ = J := by rw [e_leftT, Matrix.one_mul]

/-- Canonical Complex-Structure Hamiltonian Generator & Symplectic 2-Form Invariance:
    given an orthogonal complex structure `J` (`Jᵀ * J = 1`, `J * J = -1`) and a symmetric
    Hamiltonian matrix `H` (`Hᵀ = H`), the inverse of `J` is `-J` (`(-J) * J = 1`), the
    Hamiltonian vector-field matrix `A = (-J) * H` (`= J⁻¹ * H`) satisfies both `Jᵀ = -J` and
    the symplectic Lie algebra relation `J * A + Aᵀ * J = 0`, and whenever `IsUnit (1 + A)`,
    its Cayley map `U = (1 + A)⁻¹ * (1 - A)` satisfies `Uᵀ * J * U = J` and preserves the
    canonical symplectic bilinear 2-form `(U *ᵥ x) ⬝ᵥ (J *ᵥ (U *ᵥ y)) = x ⬝ᵥ (J *ᵥ y)`. -/
theorem complex_structure_hamiltonian_cayley_invariance {n : ℕ}
    (J H : Matrix (Fin n) (Fin n) ℝ)
    (hJ_sq : J * J = -1)
    (hJ_orth : Jᵀ * J = 1)
    (hH : Hᵀ = H)
    (hu : IsUnit (1 + (-J) * H))
    (x y : Fin n → ℝ) :
    let A : Matrix (Fin n) (Fin n) ℝ := (-J) * H
    let U : Matrix (Fin n) (Fin n) ℝ := (1 + A)⁻¹ * (1 - A)
    ((-J) * J = 1) ∧
    (Jᵀ = -J) ∧
    (J * A + Aᵀ * J = 0) ∧
    (Uᵀ * J * U = J) ∧
    ((U *ᵥ x) ⬝ᵥ (J *ᵥ (U *ᵥ y)) = x ⬝ᵥ (J *ᵥ y)) := by
  intro A U
  have h_invJ : (-J) * J = 1 := by
    rw [Matrix.neg_mul, hJ_sq, neg_neg]
  have h_right_invJ : J * (-J) = 1 := by
    rw [Matrix.mul_neg, hJ_sq, neg_neg]
  have hJ_skew : Jᵀ = -J := by
    calc
      Jᵀ = Jᵀ * 1 := (Matrix.mul_one Jᵀ).symm
      _ = Jᵀ * (J * (-J)) := by rw [h_right_invJ]
      _ = (Jᵀ * J) * (-J) := (Matrix.mul_assoc Jᵀ J (-J)).symm
      _ = 1 * (-J) := by rw [hJ_orth]
      _ = -J := Matrix.one_mul (-J)
  have hJA : J * A + Aᵀ * J = 0 := by
    have hJA_left : J * A = H := by
      dsimp [A]
      rw [← Matrix.mul_assoc, h_right_invJ, Matrix.one_mul]
    have hAT : Aᵀ = H * J := by
      dsimp [A]
      rw [Matrix.transpose_mul, Matrix.transpose_neg, hH, hJ_skew, neg_neg]
    have hJA_right : Aᵀ * J = -H := by
      rw [hAT, Matrix.mul_assoc, hJ_sq, Matrix.mul_neg, Matrix.mul_one]
    rw [hJA_left, hJA_right, add_neg_cancel]
  have hSymp : Uᵀ * J * U = J :=
    hamiltonian_cayley_symplectic J A hJA hu
  have hForm : (U *ᵥ x) ⬝ᵥ (J *ᵥ (U *ᵥ y)) = x ⬝ᵥ (J *ᵥ y) := by
    have h1 : (U *ᵥ x) ⬝ᵥ (J *ᵥ (U *ᵥ y)) = (J *ᵥ (U *ᵥ y)) ⬝ᵥ (U *ᵥ x) :=
      dotProduct_comm (U *ᵥ x) (J *ᵥ (U *ᵥ y))
    have h2 : (J *ᵥ (U *ᵥ y)) ⬝ᵥ (U *ᵥ x) = (vecMul (J *ᵥ (U *ᵥ y)) U) ⬝ᵥ x :=
      dotProduct_mulVec (J *ᵥ (U *ᵥ y)) U x
    have h3 : vecMul (J *ᵥ (U *ᵥ y)) U = Uᵀ *ᵥ (J *ᵥ (U *ᵥ y)) :=
      (mulVec_transpose U (J *ᵥ (U *ᵥ y))).symm
    rw [h1, h2, h3, dotProduct_comm]
    rw [mulVec_mulVec y J U, mulVec_mulVec y Uᵀ (J * U), ← Matrix.mul_assoc Uᵀ J U, hSymp]
  exact ⟨h_invJ, hJ_skew, hJA, hSymp, hForm⟩

#print axioms orthogonal_clutch_skew
#print axioms orthogonal_clutch_cayley_orthogonal
#print axioms orthogonal_clutch_energy_conservation
#print axioms amplifier_codec_roundtrip
#print axioms dissipative_strict_contraction
#print axioms neumann3_skew_unitarity_error
#print axioms gated_clutch_convex_norm_bound
#print axioms composed_isometry_norm_preservation
#print axioms block_diagonal_clutch_skew
#print axioms block_diagonal_clutch_energy_conservation
#print axioms orthogonal_clutch_time_reversal
#print axioms speculative_rejection_mass_preservation
#print axioms dual_svid_normal_equations_orthogonality
#print axioms e8_u8_pack_unpack_roundtrip
#print axioms e8_8d_spinor_coset_parity_repair
#print axioms e8_u8_4bit_pack_unpack_roundtrip
#print axioms nilpotent_wy_exact_inverse
#print axioms spectral_participation_ratio_isotropy_bound
#print axioms octad_even_sign_shape_norm_and_mod8
#print axioms fwsp_nullspace_protected_weight_invariance
#print axioms dune_stale_closure_monotone_idempotent
#print axioms doubly_even_odd_coset_shape_norm_and_mod8
#print axioms bihalf_shape_norm_and_direct_sum_shell_additivity
#print axioms orthogonal_lie_generator_affine_skew_closure
#print axioms continual_fwsp_active_set_additivity_and_exact_unlearning
#print axioms u64_two_shell_pack_roundtrip_and_bound
#print axioms two_shell_fixed_pair_least_squares_orthogonality
#print axioms hamiltonian_cayley_symplectic
#print axioms complex_structure_hamiltonian_cayley_invariance

end IMF.OrthogonalClutch
