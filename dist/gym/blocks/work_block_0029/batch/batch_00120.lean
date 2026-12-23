import Mathlib.Algebra.BigOperators.Group.Finset.Interval
import Mathlib.Algebra.Category.ModuleCat.Presheaf
import Mathlib.Algebra.Category.ModuleCat.Presheaf.EpiMono
import Mathlib.Algebra.Homology.Single
import Mathlib.Algebra.Order.Floor.Semifield
import Mathlib.Algebra.Order.Group.Abs
import Mathlib.Algebra.Order.Ring.Unbundled.Basic
import Mathlib.Analysis.CStarAlgebra.ContinuousFunctionalCalculus.Projection
import Mathlib.Analysis.Convex.Cone.Dual
import Mathlib.Analysis.Normed.Algebra.MatrixExponential
import Mathlib.Analysis.Seminorm
import Mathlib.Analysis.SpecialFunctions.Log.Deriv
import Mathlib.CategoryTheory.Action.Concrete
import Mathlib.CategoryTheory.Limits.Types.Limits
import Mathlib.CategoryTheory.Sites.Canonical
import Mathlib.CategoryTheory.Sites.Hypercover.SheafOfTypes
import Mathlib.LinearAlgebra.Dimension.Torsion.Basic
import Mathlib.NumberTheory.SelbergSieve
import Mathlib.RepresentationTheory.Maschke
import Mathlib.RingTheory.Finiteness.Descent
import Mathlib.RingTheory.Ideal.IsAugmentation
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Topology.Algebra.Valued.NormedValued
import Mathlib.Topology.Category.TopCat.Limits.Products
import Mathlib.Topology.ContinuousMap.ZeroAtInfty

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_121_g2_decide : ∀ {s : BoundingSieve}, s.prodPrimes ≠ 0 := by decide
theorem gym_calib_121_g2_norm_num : ∀ {s : BoundingSieve}, s.prodPrimes ≠ 0 := by norm_num
theorem gym_calib_121_g2_rfl : ∀ {s : BoundingSieve}, s.prodPrimes ≠ 0 := by rfl
theorem gym_calib_121_aesop : ∀ {s : BoundingSieve}, s.prodPrimes ≠ 0 :=
by aesop
#print axioms gym_calib_121_aesop
theorem gym_calib_121_simp_all : ∀ {s : BoundingSieve}, s.prodPrimes ≠ 0 :=
by simp_all
#print axioms gym_calib_121_simp_all
theorem gym_calib_121_battery : ∀ {s : BoundingSieve}, s.prodPrimes ≠ 0 :=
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
#print axioms gym_calib_121_battery

theorem gym_calib_123_g2_decide : ∀ {ι : Type u_1} (α : ι → TopCat) (i : ι) (x : (i : ι) → ↑(α i)), (CategoryTheory.ConcreteCategory.hom (CategoryTheory.Limits.Pi.π α i)) ((CategoryTheory.ConcreteCategory.hom (TopCat.piIsoPi α).inv) x) = x i := by decide
theorem gym_calib_123_g2_norm_num : ∀ {ι : Type u_1} (α : ι → TopCat) (i : ι) (x : (i : ι) → ↑(α i)), (CategoryTheory.ConcreteCategory.hom (CategoryTheory.Limits.Pi.π α i)) ((CategoryTheory.ConcreteCategory.hom (TopCat.piIsoPi α).inv) x) = x i := by norm_num
theorem gym_calib_123_g2_rfl : ∀ {ι : Type u_1} (α : ι → TopCat) (i : ι) (x : (i : ι) → ↑(α i)), (CategoryTheory.ConcreteCategory.hom (CategoryTheory.Limits.Pi.π α i)) ((CategoryTheory.ConcreteCategory.hom (TopCat.piIsoPi α).inv) x) = x i := by rfl
theorem gym_calib_123_aesop : ∀ {ι : Type u_1} (α : ι → TopCat) (i : ι) (x : (i : ι) → ↑(α i)), (CategoryTheory.ConcreteCategory.hom (CategoryTheory.Limits.Pi.π α i)) ((CategoryTheory.ConcreteCategory.hom (TopCat.piIsoPi α).inv) x) = x i :=
by aesop
#print axioms gym_calib_123_aesop
theorem gym_calib_123_simp_all : ∀ {ι : Type u_1} (α : ι → TopCat) (i : ι) (x : (i : ι) → ↑(α i)), (CategoryTheory.ConcreteCategory.hom (CategoryTheory.Limits.Pi.π α i)) ((CategoryTheory.ConcreteCategory.hom (TopCat.piIsoPi α).inv) x) = x i :=
by simp_all
#print axioms gym_calib_123_simp_all
theorem gym_calib_123_battery : ∀ {ι : Type u_1} (α : ι → TopCat) (i : ι) (x : (i : ι) → ↑(α i)), (CategoryTheory.ConcreteCategory.hom (CategoryTheory.Limits.Pi.π α i)) ((CategoryTheory.ConcreteCategory.hom (TopCat.piIsoPi α).inv) x) = x i :=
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
#print axioms gym_calib_123_battery

theorem gym_calib_124_g2_decide : ∀ {α : Type u_1} [inst : CommGroup α] {f : ℤ → α}, Function.Even f → ∀ (N : ℕ), ∏ m ∈ Finset.Icc (-↑N) ↑N, f m = (∏ m ∈ Finset.range (N + 1), f ↑m) ^ 2 / f 0 := by decide
theorem gym_calib_124_g2_norm_num : ∀ {α : Type u_1} [inst : CommGroup α] {f : ℤ → α}, Function.Even f → ∀ (N : ℕ), ∏ m ∈ Finset.Icc (-↑N) ↑N, f m = (∏ m ∈ Finset.range (N + 1), f ↑m) ^ 2 / f 0 := by norm_num
theorem gym_calib_124_g2_rfl : ∀ {α : Type u_1} [inst : CommGroup α] {f : ℤ → α}, Function.Even f → ∀ (N : ℕ), ∏ m ∈ Finset.Icc (-↑N) ↑N, f m = (∏ m ∈ Finset.range (N + 1), f ↑m) ^ 2 / f 0 := by rfl
theorem gym_calib_124_aesop : ∀ {α : Type u_1} [inst : CommGroup α] {f : ℤ → α}, Function.Even f → ∀ (N : ℕ), ∏ m ∈ Finset.Icc (-↑N) ↑N, f m = (∏ m ∈ Finset.range (N + 1), f ↑m) ^ 2 / f 0 :=
by aesop
#print axioms gym_calib_124_aesop
theorem gym_calib_124_simp_all : ∀ {α : Type u_1} [inst : CommGroup α] {f : ℤ → α}, Function.Even f → ∀ (N : ℕ), ∏ m ∈ Finset.Icc (-↑N) ↑N, f m = (∏ m ∈ Finset.range (N + 1), f ↑m) ^ 2 / f 0 :=
by simp_all
#print axioms gym_calib_124_simp_all
theorem gym_calib_124_battery : ∀ {α : Type u_1} [inst : CommGroup α] {f : ℤ → α}, Function.Even f → ∀ (N : ℕ), ∏ m ∈ Finset.Icc (-↑N) ↑N, f m = (∏ m ∈ Finset.range (N + 1), f ↑m) ^ 2 / f 0 :=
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
#print axioms gym_calib_124_battery

theorem gym_calib_125_g2_decide : ∀ {α : Type u_1} [inst : CommMonoid α] (f : ℤ → α) {l u : ℤ}, l ≤ u → ∏ m ∈ Finset.Icc l u, f m = (∏ m ∈ Finset.Ico l u, f m) * f u := by decide
theorem gym_calib_125_g2_norm_num : ∀ {α : Type u_1} [inst : CommMonoid α] (f : ℤ → α) {l u : ℤ}, l ≤ u → ∏ m ∈ Finset.Icc l u, f m = (∏ m ∈ Finset.Ico l u, f m) * f u := by norm_num
theorem gym_calib_125_g2_rfl : ∀ {α : Type u_1} [inst : CommMonoid α] (f : ℤ → α) {l u : ℤ}, l ≤ u → ∏ m ∈ Finset.Icc l u, f m = (∏ m ∈ Finset.Ico l u, f m) * f u := by rfl
theorem gym_calib_125_aesop : ∀ {α : Type u_1} [inst : CommMonoid α] (f : ℤ → α) {l u : ℤ}, l ≤ u → ∏ m ∈ Finset.Icc l u, f m = (∏ m ∈ Finset.Ico l u, f m) * f u :=
by aesop
#print axioms gym_calib_125_aesop
theorem gym_calib_125_simp_all : ∀ {α : Type u_1} [inst : CommMonoid α] (f : ℤ → α) {l u : ℤ}, l ≤ u → ∏ m ∈ Finset.Icc l u, f m = (∏ m ∈ Finset.Ico l u, f m) * f u :=
by simp_all
#print axioms gym_calib_125_simp_all
theorem gym_calib_125_battery : ∀ {α : Type u_1} [inst : CommMonoid α] (f : ℤ → α) {l u : ℤ}, l ≤ u → ∏ m ∈ Finset.Icc l u, f m = (∏ m ∈ Finset.Ico l u, f m) * f u :=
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
#print axioms gym_calib_125_battery

theorem gym_calib_126_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} (M : PresheafOfModules R) {X Y : Cᵒᵖ} (f : X ⟶ Y) (r : ↑(R.obj X)) (m : ↑(M.obj X)), (CategoryTheory.ConcreteCategory.hom (M.map f)) (r • m) = (CategoryTheory.ConcreteCategory.hom (R.map f)) r • (CategoryTheory.ConcreteCategory.hom (M.map f)) m := by decide
theorem gym_calib_126_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} (M : PresheafOfModules R) {X Y : Cᵒᵖ} (f : X ⟶ Y) (r : ↑(R.obj X)) (m : ↑(M.obj X)), (CategoryTheory.ConcreteCategory.hom (M.map f)) (r • m) = (CategoryTheory.ConcreteCategory.hom (R.map f)) r • (CategoryTheory.ConcreteCategory.hom (M.map f)) m := by norm_num
theorem gym_calib_126_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} (M : PresheafOfModules R) {X Y : Cᵒᵖ} (f : X ⟶ Y) (r : ↑(R.obj X)) (m : ↑(M.obj X)), (CategoryTheory.ConcreteCategory.hom (M.map f)) (r • m) = (CategoryTheory.ConcreteCategory.hom (R.map f)) r • (CategoryTheory.ConcreteCategory.hom (M.map f)) m := by rfl
theorem gym_calib_126_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} (M : PresheafOfModules R) {X Y : Cᵒᵖ} (f : X ⟶ Y) (r : ↑(R.obj X)) (m : ↑(M.obj X)), (CategoryTheory.ConcreteCategory.hom (M.map f)) (r • m) = (CategoryTheory.ConcreteCategory.hom (R.map f)) r • (CategoryTheory.ConcreteCategory.hom (M.map f)) m :=
by aesop
#print axioms gym_calib_126_aesop
theorem gym_calib_126_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} (M : PresheafOfModules R) {X Y : Cᵒᵖ} (f : X ⟶ Y) (r : ↑(R.obj X)) (m : ↑(M.obj X)), (CategoryTheory.ConcreteCategory.hom (M.map f)) (r • m) = (CategoryTheory.ConcreteCategory.hom (R.map f)) r • (CategoryTheory.ConcreteCategory.hom (M.map f)) m :=
by simp_all
#print axioms gym_calib_126_simp_all
theorem gym_calib_126_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {R : CategoryTheory.Functor Cᵒᵖ RingCat} (M : PresheafOfModules R) {X Y : Cᵒᵖ} (f : X ⟶ Y) (r : ↑(R.obj X)) (m : ↑(M.obj X)), (CategoryTheory.ConcreteCategory.hom (M.map f)) (r • m) = (CategoryTheory.ConcreteCategory.hom (R.map f)) r • (CategoryTheory.ConcreteCategory.hom (M.map f)) m :=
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
#print axioms gym_calib_126_battery

theorem gym_calib_128_g2_decide : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.rank R (M ⧸ M') = Module.rank R M := by decide
theorem gym_calib_128_g2_norm_num : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.rank R (M ⧸ M') = Module.rank R M := by norm_num
theorem gym_calib_128_g2_rfl : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.rank R (M ⧸ M') = Module.rank R M := by rfl
theorem gym_calib_128_aesop : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.rank R (M ⧸ M') = Module.rank R M :=
by aesop
#print axioms gym_calib_128_aesop
theorem gym_calib_128_simp_all : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.rank R (M ⧸ M') = Module.rank R M :=
by simp_all
#print axioms gym_calib_128_simp_all
theorem gym_calib_128_battery : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.rank R (M ⧸ M') = Module.rank R M :=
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
#print axioms gym_calib_128_battery

theorem gym_calib_129_g2_decide : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.finrank R (M ⧸ M') = Module.finrank R M := by decide
theorem gym_calib_129_g2_norm_num : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.finrank R (M ⧸ M') = Module.finrank R M := by norm_num
theorem gym_calib_129_g2_rfl : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.finrank R (M ⧸ M') = Module.finrank R M := by rfl
theorem gym_calib_129_aesop : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.finrank R (M ⧸ M') = Module.finrank R M :=
by aesop
#print axioms gym_calib_129_aesop
theorem gym_calib_129_simp_all : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.finrank R (M ⧸ M') = Module.finrank R M :=
by simp_all
#print axioms gym_calib_129_simp_all
theorem gym_calib_129_battery : ∀ {R : Type u_1} {M : Type u_2} [inst : CommRing R] [inst_1 : AddCommGroup M] [inst_2 : Module R M] {M' : Submodule R M}, M' ≤ Submodule.torsion R M → Module.finrank R (M ⧸ M') = Module.finrank R M :=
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
#print axioms gym_calib_129_battery

theorem gym_calib_130_g2_decide : ∀ {R : Type u_1} [inst : LE R] [inst_1 : NonAssocSemiring R] [AddLeftMono R] {a : R}, 1 ≤ a → a + 1 ≤ 2 * a := by decide
theorem gym_calib_130_g2_norm_num : ∀ {R : Type u_1} [inst : LE R] [inst_1 : NonAssocSemiring R] [AddLeftMono R] {a : R}, 1 ≤ a → a + 1 ≤ 2 * a := by norm_num
theorem gym_calib_130_g2_rfl : ∀ {R : Type u_1} [inst : LE R] [inst_1 : NonAssocSemiring R] [AddLeftMono R] {a : R}, 1 ≤ a → a + 1 ≤ 2 * a := by rfl
theorem gym_calib_130_aesop : ∀ {R : Type u_1} [inst : LE R] [inst_1 : NonAssocSemiring R] [AddLeftMono R] {a : R}, 1 ≤ a → a + 1 ≤ 2 * a :=
by aesop
#print axioms gym_calib_130_aesop
theorem gym_calib_130_simp_all : ∀ {R : Type u_1} [inst : LE R] [inst_1 : NonAssocSemiring R] [AddLeftMono R] {a : R}, 1 ≤ a → a + 1 ≤ 2 * a :=
by simp_all
#print axioms gym_calib_130_simp_all
theorem gym_calib_130_battery : ∀ {R : Type u_1} [inst : LE R] [inst_1 : NonAssocSemiring R] [AddLeftMono R] {a : R}, 1 ≤ a → a + 1 ≤ 2 * a :=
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
#print axioms gym_calib_130_battery

theorem gym_calib_131_g2_decide : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : Preorder R] {a b : R} [ZeroLEOneClass R] [MulPosMono R] [AddLeftMono R], 2 ≤ a → 0 ≤ b → a + (2 + b) ≤ a * (2 + b) := by decide
theorem gym_calib_131_g2_norm_num : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : Preorder R] {a b : R} [ZeroLEOneClass R] [MulPosMono R] [AddLeftMono R], 2 ≤ a → 0 ≤ b → a + (2 + b) ≤ a * (2 + b) := by norm_num
theorem gym_calib_131_g2_rfl : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : Preorder R] {a b : R} [ZeroLEOneClass R] [MulPosMono R] [AddLeftMono R], 2 ≤ a → 0 ≤ b → a + (2 + b) ≤ a * (2 + b) := by rfl
theorem gym_calib_131_aesop : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : Preorder R] {a b : R} [ZeroLEOneClass R] [MulPosMono R] [AddLeftMono R], 2 ≤ a → 0 ≤ b → a + (2 + b) ≤ a * (2 + b) :=
by aesop
#print axioms gym_calib_131_aesop
theorem gym_calib_131_simp_all : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : Preorder R] {a b : R} [ZeroLEOneClass R] [MulPosMono R] [AddLeftMono R], 2 ≤ a → 0 ≤ b → a + (2 + b) ≤ a * (2 + b) :=
by simp_all
#print axioms gym_calib_131_simp_all
theorem gym_calib_131_battery : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : Preorder R] {a b : R} [ZeroLEOneClass R] [MulPosMono R] [AddLeftMono R], 2 ≤ a → 0 ≤ b → a + (2 + b) ≤ a * (2 + b) :=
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
#print axioms gym_calib_131_battery

theorem gym_calib_132_g2_decide : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ ∀ s ∈ F.sections, ∃! x, ∀ (j : J), (CategoryTheory.ConcreteCategory.hom (c.π.app j)) x = s j := by decide
theorem gym_calib_132_g2_norm_num : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ ∀ s ∈ F.sections, ∃! x, ∀ (j : J), (CategoryTheory.ConcreteCategory.hom (c.π.app j)) x = s j := by norm_num
theorem gym_calib_132_g2_rfl : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ ∀ s ∈ F.sections, ∃! x, ∀ (j : J), (CategoryTheory.ConcreteCategory.hom (c.π.app j)) x = s j := by rfl
theorem gym_calib_132_aesop : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ ∀ s ∈ F.sections, ∃! x, ∀ (j : J), (CategoryTheory.ConcreteCategory.hom (c.π.app j)) x = s j :=
by aesop
#print axioms gym_calib_132_aesop
theorem gym_calib_132_simp_all : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ ∀ s ∈ F.sections, ∃! x, ∀ (j : J), (CategoryTheory.ConcreteCategory.hom (c.π.app j)) x = s j :=
by simp_all
#print axioms gym_calib_132_simp_all
theorem gym_calib_132_battery : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ ∀ s ∈ F.sections, ∃! x, ∀ (j : J), (CategoryTheory.ConcreteCategory.hom (c.π.app j)) x = s j :=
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
#print axioms gym_calib_132_battery

theorem gym_calib_133_g2_decide : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ Function.Bijective (CategoryTheory.Limits.Types.sectionOfCone c) := by decide
theorem gym_calib_133_g2_norm_num : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ Function.Bijective (CategoryTheory.Limits.Types.sectionOfCone c) := by norm_num
theorem gym_calib_133_g2_rfl : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ Function.Bijective (CategoryTheory.Limits.Types.sectionOfCone c) := by rfl
theorem gym_calib_133_aesop : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ Function.Bijective (CategoryTheory.Limits.Types.sectionOfCone c) :=
by aesop
#print axioms gym_calib_133_aesop
theorem gym_calib_133_simp_all : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ Function.Bijective (CategoryTheory.Limits.Types.sectionOfCone c) :=
by simp_all
#print axioms gym_calib_133_simp_all
theorem gym_calib_133_battery : ∀ {J : Type u_1} [inst : CategoryTheory.Category.{u_3, u_1} J] {F : CategoryTheory.Functor J (Type u_2)} (c : CategoryTheory.Limits.Cone F), Nonempty (CategoryTheory.Limits.IsLimit c) ↔ Function.Bijective (CategoryTheory.Limits.Types.sectionOfCone c) :=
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
#print axioms gym_calib_133_battery

theorem gym_calib_132_g2_decide : ∀ {G : Type u_1} [inst : CommGroup G] [inst_1 : LinearOrder G] [IsOrderedMonoid G] (a b : G), |a * b|ₘ = |a|ₘ * |b|ₘ ↔ 1 ≤ a ∧ 1 ≤ b ∨ a ≤ 1 ∧ b ≤ 1 := by decide
theorem gym_calib_132_g2_norm_num : ∀ {G : Type u_1} [inst : CommGroup G] [inst_1 : LinearOrder G] [IsOrderedMonoid G] (a b : G), |a * b|ₘ = |a|ₘ * |b|ₘ ↔ 1 ≤ a ∧ 1 ≤ b ∨ a ≤ 1 ∧ b ≤ 1 := by norm_num
theorem gym_calib_132_g2_rfl : ∀ {G : Type u_1} [inst : CommGroup G] [inst_1 : LinearOrder G] [IsOrderedMonoid G] (a b : G), |a * b|ₘ = |a|ₘ * |b|ₘ ↔ 1 ≤ a ∧ 1 ≤ b ∨ a ≤ 1 ∧ b ≤ 1 := by rfl
theorem gym_calib_132_aesop : ∀ {G : Type u_1} [inst : CommGroup G] [inst_1 : LinearOrder G] [IsOrderedMonoid G] (a b : G), |a * b|ₘ = |a|ₘ * |b|ₘ ↔ 1 ≤ a ∧ 1 ≤ b ∨ a ≤ 1 ∧ b ≤ 1 :=
by aesop
#print axioms gym_calib_132_aesop
theorem gym_calib_132_simp_all : ∀ {G : Type u_1} [inst : CommGroup G] [inst_1 : LinearOrder G] [IsOrderedMonoid G] (a b : G), |a * b|ₘ = |a|ₘ * |b|ₘ ↔ 1 ≤ a ∧ 1 ≤ b ∨ a ≤ 1 ∧ b ≤ 1 :=
by simp_all
#print axioms gym_calib_132_simp_all
theorem gym_calib_132_battery : ∀ {G : Type u_1} [inst : CommGroup G] [inst_1 : LinearOrder G] [IsOrderedMonoid G] (a b : G), |a * b|ₘ = |a|ₘ * |b|ₘ ↔ 1 ≤ a ∧ 1 ≤ b ∨ a ≤ 1 ∧ b ≤ 1 :=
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
#print axioms gym_calib_132_battery

theorem gym_calib_134_g2_decide : ∀ {V : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} V] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms V] [inst_2 : CategoryTheory.Limits.HasZeroObject V] {ι : Type u_3} [inst_3 : DecidableEq ι] (c : ComplexShape ι) (j : ι) (A : V) (i : ι), i ≠ j → CategoryTheory.Limits.IsZero (((HomologicalComplex.single V c j).obj A).X i) := by decide
theorem gym_calib_134_g2_norm_num : ∀ {V : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} V] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms V] [inst_2 : CategoryTheory.Limits.HasZeroObject V] {ι : Type u_3} [inst_3 : DecidableEq ι] (c : ComplexShape ι) (j : ι) (A : V) (i : ι), i ≠ j → CategoryTheory.Limits.IsZero (((HomologicalComplex.single V c j).obj A).X i) := by norm_num
theorem gym_calib_134_g2_rfl : ∀ {V : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} V] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms V] [inst_2 : CategoryTheory.Limits.HasZeroObject V] {ι : Type u_3} [inst_3 : DecidableEq ι] (c : ComplexShape ι) (j : ι) (A : V) (i : ι), i ≠ j → CategoryTheory.Limits.IsZero (((HomologicalComplex.single V c j).obj A).X i) := by rfl
theorem gym_calib_134_aesop : ∀ {V : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} V] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms V] [inst_2 : CategoryTheory.Limits.HasZeroObject V] {ι : Type u_3} [inst_3 : DecidableEq ι] (c : ComplexShape ι) (j : ι) (A : V) (i : ι), i ≠ j → CategoryTheory.Limits.IsZero (((HomologicalComplex.single V c j).obj A).X i) :=
by aesop
#print axioms gym_calib_134_aesop
theorem gym_calib_134_simp_all : ∀ {V : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} V] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms V] [inst_2 : CategoryTheory.Limits.HasZeroObject V] {ι : Type u_3} [inst_3 : DecidableEq ι] (c : ComplexShape ι) (j : ι) (A : V) (i : ι), i ≠ j → CategoryTheory.Limits.IsZero (((HomologicalComplex.single V c j).obj A).X i) :=
by simp_all
#print axioms gym_calib_134_simp_all
theorem gym_calib_134_battery : ∀ {V : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} V] [inst_1 : CategoryTheory.Limits.HasZeroMorphisms V] [inst_2 : CategoryTheory.Limits.HasZeroObject V] {ι : Type u_3} [inst_3 : DecidableEq ι] (c : ComplexShape ι) (j : ι) (A : V) (i : ι), i ≠ j → CategoryTheory.Limits.IsZero (((HomologicalComplex.single V c j).obj A).X i) :=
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
#print axioms gym_calib_134_battery

theorem gym_calib_135_g2_decide : ∀ {k : Type u_1} [inst : CommRing k] {G : Type u_2} [inst_1 : Group G] {V : Type u_3} [inst_2 : AddCommGroup V] [inst_3 : Module k V] [inst_4 : Module (MonoidAlgebra k G) V] [inst_5 : IsScalarTower k (MonoidAlgebra k G) V] {W : Type u_4} [inst_6 : AddCommGroup W] [inst_7 : Module k W] [inst_8 : Module (MonoidAlgebra k G) W] [inst_9 : IsScalarTower k (MonoidAlgebra k G) W] (π : W →ₗ[k] V) (g : G) (v : W), (π.conjugate g) v = MonoidAlgebra.single g⁻¹ 1 • π (MonoidAlgebra.single g 1 • v) := by decide
theorem gym_calib_135_g2_norm_num : ∀ {k : Type u_1} [inst : CommRing k] {G : Type u_2} [inst_1 : Group G] {V : Type u_3} [inst_2 : AddCommGroup V] [inst_3 : Module k V] [inst_4 : Module (MonoidAlgebra k G) V] [inst_5 : IsScalarTower k (MonoidAlgebra k G) V] {W : Type u_4} [inst_6 : AddCommGroup W] [inst_7 : Module k W] [inst_8 : Module (MonoidAlgebra k G) W] [inst_9 : IsScalarTower k (MonoidAlgebra k G) W] (π : W →ₗ[k] V) (g : G) (v : W), (π.conjugate g) v = MonoidAlgebra.single g⁻¹ 1 • π (MonoidAlgebra.single g 1 • v) := by norm_num
theorem gym_calib_135_g2_rfl : ∀ {k : Type u_1} [inst : CommRing k] {G : Type u_2} [inst_1 : Group G] {V : Type u_3} [inst_2 : AddCommGroup V] [inst_3 : Module k V] [inst_4 : Module (MonoidAlgebra k G) V] [inst_5 : IsScalarTower k (MonoidAlgebra k G) V] {W : Type u_4} [inst_6 : AddCommGroup W] [inst_7 : Module k W] [inst_8 : Module (MonoidAlgebra k G) W] [inst_9 : IsScalarTower k (MonoidAlgebra k G) W] (π : W →ₗ[k] V) (g : G) (v : W), (π.conjugate g) v = MonoidAlgebra.single g⁻¹ 1 • π (MonoidAlgebra.single g 1 • v) := by rfl
theorem gym_calib_135_aesop : ∀ {k : Type u_1} [inst : CommRing k] {G : Type u_2} [inst_1 : Group G] {V : Type u_3} [inst_2 : AddCommGroup V] [inst_3 : Module k V] [inst_4 : Module (MonoidAlgebra k G) V] [inst_5 : IsScalarTower k (MonoidAlgebra k G) V] {W : Type u_4} [inst_6 : AddCommGroup W] [inst_7 : Module k W] [inst_8 : Module (MonoidAlgebra k G) W] [inst_9 : IsScalarTower k (MonoidAlgebra k G) W] (π : W →ₗ[k] V) (g : G) (v : W), (π.conjugate g) v = MonoidAlgebra.single g⁻¹ 1 • π (MonoidAlgebra.single g 1 • v) :=
by aesop
#print axioms gym_calib_135_aesop
theorem gym_calib_135_simp_all : ∀ {k : Type u_1} [inst : CommRing k] {G : Type u_2} [inst_1 : Group G] {V : Type u_3} [inst_2 : AddCommGroup V] [inst_3 : Module k V] [inst_4 : Module (MonoidAlgebra k G) V] [inst_5 : IsScalarTower k (MonoidAlgebra k G) V] {W : Type u_4} [inst_6 : AddCommGroup W] [inst_7 : Module k W] [inst_8 : Module (MonoidAlgebra k G) W] [inst_9 : IsScalarTower k (MonoidAlgebra k G) W] (π : W →ₗ[k] V) (g : G) (v : W), (π.conjugate g) v = MonoidAlgebra.single g⁻¹ 1 • π (MonoidAlgebra.single g 1 • v) :=
by simp_all
#print axioms gym_calib_135_simp_all
theorem gym_calib_135_battery : ∀ {k : Type u_1} [inst : CommRing k] {G : Type u_2} [inst_1 : Group G] {V : Type u_3} [inst_2 : AddCommGroup V] [inst_3 : Module k V] [inst_4 : Module (MonoidAlgebra k G) V] [inst_5 : IsScalarTower k (MonoidAlgebra k G) V] {W : Type u_4} [inst_6 : AddCommGroup W] [inst_7 : Module k W] [inst_8 : Module (MonoidAlgebra k G) W] [inst_9 : IsScalarTower k (MonoidAlgebra k G) W] (π : W →ₗ[k] V) (g : G) (v : W), (π.conjugate g) v = MonoidAlgebra.single g⁻¹ 1 • π (MonoidAlgebra.single g 1 • v) :=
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
#print axioms gym_calib_135_battery

theorem gym_calib_137_g2_decide : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : SeminormedRing 𝕜] [inst_1 : AddGroup E] [inst_2 : SMul 𝕜 E] {p q : Seminorm 𝕜 E}, (∀ (x : E), p x = q x) → p = q := by decide
theorem gym_calib_137_g2_norm_num : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : SeminormedRing 𝕜] [inst_1 : AddGroup E] [inst_2 : SMul 𝕜 E] {p q : Seminorm 𝕜 E}, (∀ (x : E), p x = q x) → p = q := by norm_num
theorem gym_calib_137_g2_rfl : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : SeminormedRing 𝕜] [inst_1 : AddGroup E] [inst_2 : SMul 𝕜 E] {p q : Seminorm 𝕜 E}, (∀ (x : E), p x = q x) → p = q := by rfl
theorem gym_calib_137_aesop : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : SeminormedRing 𝕜] [inst_1 : AddGroup E] [inst_2 : SMul 𝕜 E] {p q : Seminorm 𝕜 E}, (∀ (x : E), p x = q x) → p = q :=
by aesop
#print axioms gym_calib_137_aesop
theorem gym_calib_137_simp_all : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : SeminormedRing 𝕜] [inst_1 : AddGroup E] [inst_2 : SMul 𝕜 E] {p q : Seminorm 𝕜 E}, (∀ (x : E), p x = q x) → p = q :=
by simp_all
#print axioms gym_calib_137_simp_all
theorem gym_calib_137_battery : ∀ {𝕜 : Type u_1} {E : Type u_2} [inst : SeminormedRing 𝕜] [inst_1 : AddGroup E] [inst_2 : SMul 𝕜 E] {p q : Seminorm 𝕜 E}, (∀ (x : E), p x = q x) → p = q :=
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
#print axioms gym_calib_137_battery

theorem gym_calib_139_g2_decide : ∀ {R : Type u_1} [inst : CommRing R] (T : Type u_2) [inst_1 : CommRing T] [inst_2 : Algebra R T] {M : Type u_3} [inst_3 : AddCommGroup M] [inst_4 : Module R M] [Module.FaithfullyFlat R T] [Module.Finite T (TensorProduct R T M)], Module.Finite R M := by decide
theorem gym_calib_139_g2_norm_num : ∀ {R : Type u_1} [inst : CommRing R] (T : Type u_2) [inst_1 : CommRing T] [inst_2 : Algebra R T] {M : Type u_3} [inst_3 : AddCommGroup M] [inst_4 : Module R M] [Module.FaithfullyFlat R T] [Module.Finite T (TensorProduct R T M)], Module.Finite R M := by norm_num
theorem gym_calib_139_g2_rfl : ∀ {R : Type u_1} [inst : CommRing R] (T : Type u_2) [inst_1 : CommRing T] [inst_2 : Algebra R T] {M : Type u_3} [inst_3 : AddCommGroup M] [inst_4 : Module R M] [Module.FaithfullyFlat R T] [Module.Finite T (TensorProduct R T M)], Module.Finite R M := by rfl
theorem gym_calib_139_aesop : ∀ {R : Type u_1} [inst : CommRing R] (T : Type u_2) [inst_1 : CommRing T] [inst_2 : Algebra R T] {M : Type u_3} [inst_3 : AddCommGroup M] [inst_4 : Module R M] [Module.FaithfullyFlat R T] [Module.Finite T (TensorProduct R T M)], Module.Finite R M :=
by aesop
#print axioms gym_calib_139_aesop
theorem gym_calib_139_simp_all : ∀ {R : Type u_1} [inst : CommRing R] (T : Type u_2) [inst_1 : CommRing T] [inst_2 : Algebra R T] {M : Type u_3} [inst_3 : AddCommGroup M] [inst_4 : Module R M] [Module.FaithfullyFlat R T] [Module.Finite T (TensorProduct R T M)], Module.Finite R M :=
by simp_all
#print axioms gym_calib_139_simp_all
theorem gym_calib_139_battery : ∀ {R : Type u_1} [inst : CommRing R] (T : Type u_2) [inst_1 : CommRing T] [inst_2 : Algebra R T] {M : Type u_3} [inst_3 : AddCommGroup M] [inst_4 : Module R M] [Module.FaithfullyFlat R T] [Module.Finite T (TensorProduct R T M)], Module.Finite R M :=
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
#print axioms gym_calib_139_battery

theorem gym_calib_140_g2_decide : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Module.FaithfullyFlat R S] {I : Ideal R}, (Ideal.map (Algebra.algebraMap R S) I).FG → I.FG := by decide
theorem gym_calib_140_g2_norm_num : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Module.FaithfullyFlat R S] {I : Ideal R}, (Ideal.map (Algebra.algebraMap R S) I).FG → I.FG := by norm_num
theorem gym_calib_140_g2_rfl : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Module.FaithfullyFlat R S] {I : Ideal R}, (Ideal.map (Algebra.algebraMap R S) I).FG → I.FG := by rfl
theorem gym_calib_140_aesop : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Module.FaithfullyFlat R S] {I : Ideal R}, (Ideal.map (Algebra.algebraMap R S) I).FG → I.FG :=
by aesop
#print axioms gym_calib_140_aesop
theorem gym_calib_140_simp_all : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Module.FaithfullyFlat R S] {I : Ideal R}, (Ideal.map (Algebra.algebraMap R S) I).FG → I.FG :=
by simp_all
#print axioms gym_calib_140_simp_all
theorem gym_calib_140_battery : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] [Module.FaithfullyFlat R S] {I : Ideal R}, (Ideal.map (Algebra.algebraMap R S) I).FG → I.FG :=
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
#print axioms gym_calib_140_battery

theorem gym_calib_141_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {P : CategoryTheory.Functor Cᵒᵖ (Type u_1)} (Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))), P ∈ Ps → CategoryTheory.Presieve.IsSheaf (CategoryTheory.Sheaf.finestTopology Ps) P := by decide
theorem gym_calib_141_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {P : CategoryTheory.Functor Cᵒᵖ (Type u_1)} (Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))), P ∈ Ps → CategoryTheory.Presieve.IsSheaf (CategoryTheory.Sheaf.finestTopology Ps) P := by norm_num
theorem gym_calib_141_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {P : CategoryTheory.Functor Cᵒᵖ (Type u_1)} (Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))), P ∈ Ps → CategoryTheory.Presieve.IsSheaf (CategoryTheory.Sheaf.finestTopology Ps) P := by rfl
theorem gym_calib_141_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {P : CategoryTheory.Functor Cᵒᵖ (Type u_1)} (Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))), P ∈ Ps → CategoryTheory.Presieve.IsSheaf (CategoryTheory.Sheaf.finestTopology Ps) P :=
by aesop
#print axioms gym_calib_141_aesop
theorem gym_calib_141_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {P : CategoryTheory.Functor Cᵒᵖ (Type u_1)} (Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))), P ∈ Ps → CategoryTheory.Presieve.IsSheaf (CategoryTheory.Sheaf.finestTopology Ps) P :=
by simp_all
#print axioms gym_calib_141_simp_all
theorem gym_calib_141_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {P : CategoryTheory.Functor Cᵒᵖ (Type u_1)} (Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))), P ∈ Ps → CategoryTheory.Presieve.IsSheaf (CategoryTheory.Sheaf.finestTopology Ps) P :=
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
#print axioms gym_calib_141_battery

theorem gym_calib_142_g2_decide : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))} {X : C} {S : CategoryTheory.Sieve X}, (∀ P ∈ Ps, ∀ ⦃Y : C⦄ (f : Y ⟶ X), CategoryTheory.Presieve.IsSheafFor P (CategoryTheory.Sieve.pullback f S).arrows) → S ∈ (CategoryTheory.Sheaf.finestTopology Ps) X := by decide
theorem gym_calib_142_g2_norm_num : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))} {X : C} {S : CategoryTheory.Sieve X}, (∀ P ∈ Ps, ∀ ⦃Y : C⦄ (f : Y ⟶ X), CategoryTheory.Presieve.IsSheafFor P (CategoryTheory.Sieve.pullback f S).arrows) → S ∈ (CategoryTheory.Sheaf.finestTopology Ps) X := by norm_num
theorem gym_calib_142_g2_rfl : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))} {X : C} {S : CategoryTheory.Sieve X}, (∀ P ∈ Ps, ∀ ⦃Y : C⦄ (f : Y ⟶ X), CategoryTheory.Presieve.IsSheafFor P (CategoryTheory.Sieve.pullback f S).arrows) → S ∈ (CategoryTheory.Sheaf.finestTopology Ps) X := by rfl
theorem gym_calib_142_aesop : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))} {X : C} {S : CategoryTheory.Sieve X}, (∀ P ∈ Ps, ∀ ⦃Y : C⦄ (f : Y ⟶ X), CategoryTheory.Presieve.IsSheafFor P (CategoryTheory.Sieve.pullback f S).arrows) → S ∈ (CategoryTheory.Sheaf.finestTopology Ps) X :=
by aesop
#print axioms gym_calib_142_aesop
theorem gym_calib_142_simp_all : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))} {X : C} {S : CategoryTheory.Sieve X}, (∀ P ∈ Ps, ∀ ⦃Y : C⦄ (f : Y ⟶ X), CategoryTheory.Presieve.IsSheafFor P (CategoryTheory.Sieve.pullback f S).arrows) → S ∈ (CategoryTheory.Sheaf.finestTopology Ps) X :=
by simp_all
#print axioms gym_calib_142_simp_all
theorem gym_calib_142_battery : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] {Ps : Set (CategoryTheory.Functor Cᵒᵖ (Type u_1))} {X : C} {S : CategoryTheory.Sieve X}, (∀ P ∈ Ps, ∀ ⦃Y : C⦄ (f : Y ⟶ X), CategoryTheory.Presieve.IsSheafFor P (CategoryTheory.Sieve.pullback f S).arrows) → S ∈ (CategoryTheory.Sheaf.finestTopology Ps) X :=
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
#print axioms gym_calib_142_battery

theorem gym_calib_140_g2_decide : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasPullbacks C] {K : CategoryTheory.Precoverage C} [inst_2 : K.IsStableUnderBaseChange] {S : C} {F : CategoryTheory.Functor Cᵒᵖ (Type u_3)} {𝒰 : K.ZeroHypercover S} {𝒱 : K.ZeroHypercover S} (f : CategoryTheory.Precoverage.ZeroHypercover.Hom K 𝒰 𝒱), CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒰.X 𝒰.f) → (∀ {X : C} (f : X ⟶ S), CategoryTheory.Presieve.IsSeparatedFor F (CategoryTheory.Presieve.ofArrows (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).X (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).f)) → CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒱.X 𝒱.f) := by decide
theorem gym_calib_140_g2_norm_num : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasPullbacks C] {K : CategoryTheory.Precoverage C} [inst_2 : K.IsStableUnderBaseChange] {S : C} {F : CategoryTheory.Functor Cᵒᵖ (Type u_3)} {𝒰 : K.ZeroHypercover S} {𝒱 : K.ZeroHypercover S} (f : CategoryTheory.Precoverage.ZeroHypercover.Hom K 𝒰 𝒱), CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒰.X 𝒰.f) → (∀ {X : C} (f : X ⟶ S), CategoryTheory.Presieve.IsSeparatedFor F (CategoryTheory.Presieve.ofArrows (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).X (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).f)) → CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒱.X 𝒱.f) := by norm_num
theorem gym_calib_140_g2_rfl : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasPullbacks C] {K : CategoryTheory.Precoverage C} [inst_2 : K.IsStableUnderBaseChange] {S : C} {F : CategoryTheory.Functor Cᵒᵖ (Type u_3)} {𝒰 : K.ZeroHypercover S} {𝒱 : K.ZeroHypercover S} (f : CategoryTheory.Precoverage.ZeroHypercover.Hom K 𝒰 𝒱), CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒰.X 𝒰.f) → (∀ {X : C} (f : X ⟶ S), CategoryTheory.Presieve.IsSeparatedFor F (CategoryTheory.Presieve.ofArrows (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).X (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).f)) → CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒱.X 𝒱.f) := by rfl
theorem gym_calib_140_aesop : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasPullbacks C] {K : CategoryTheory.Precoverage C} [inst_2 : K.IsStableUnderBaseChange] {S : C} {F : CategoryTheory.Functor Cᵒᵖ (Type u_3)} {𝒰 : K.ZeroHypercover S} {𝒱 : K.ZeroHypercover S} (f : CategoryTheory.Precoverage.ZeroHypercover.Hom K 𝒰 𝒱), CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒰.X 𝒰.f) → (∀ {X : C} (f : X ⟶ S), CategoryTheory.Presieve.IsSeparatedFor F (CategoryTheory.Presieve.ofArrows (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).X (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).f)) → CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒱.X 𝒱.f) :=
by aesop
#print axioms gym_calib_140_aesop
theorem gym_calib_140_simp_all : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasPullbacks C] {K : CategoryTheory.Precoverage C} [inst_2 : K.IsStableUnderBaseChange] {S : C} {F : CategoryTheory.Functor Cᵒᵖ (Type u_3)} {𝒰 : K.ZeroHypercover S} {𝒱 : K.ZeroHypercover S} (f : CategoryTheory.Precoverage.ZeroHypercover.Hom K 𝒰 𝒱), CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒰.X 𝒰.f) → (∀ {X : C} (f : X ⟶ S), CategoryTheory.Presieve.IsSeparatedFor F (CategoryTheory.Presieve.ofArrows (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).X (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).f)) → CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒱.X 𝒱.f) :=
by simp_all
#print axioms gym_calib_140_simp_all
theorem gym_calib_140_battery : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Limits.HasPullbacks C] {K : CategoryTheory.Precoverage C} [inst_2 : K.IsStableUnderBaseChange] {S : C} {F : CategoryTheory.Functor Cᵒᵖ (Type u_3)} {𝒰 : K.ZeroHypercover S} {𝒱 : K.ZeroHypercover S} (f : CategoryTheory.Precoverage.ZeroHypercover.Hom K 𝒰 𝒱), CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒰.X 𝒰.f) → (∀ {X : C} (f : X ⟶ S), CategoryTheory.Presieve.IsSeparatedFor F (CategoryTheory.Presieve.ofArrows (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).X (CategoryTheory.Precoverage.ZeroHypercover.pullback₂ f 𝒰).f)) → CategoryTheory.Presieve.IsSheafFor F (CategoryTheory.Presieve.ofArrows 𝒱.X 𝒱.f) :=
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
#print axioms gym_calib_140_battery
