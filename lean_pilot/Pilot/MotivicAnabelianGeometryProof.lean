import Mathlib
import Mathlib.Topology.Basic
import Mathlib.Topology.ContinuousMap.Basic
import Mathlib.CategoryTheory.Category.Basic

namespace IMF.Anabelian

open CategoryTheory

/-!
# Grothendieck's Anabelian Geometry: Section Conjecture & Section Functors
Grounded in Mathlib topology and category theory.
-/

variable {X S : Type*} [TopologicalSpace X] [TopologicalSpace S]

/-- A section of a projection π : X → S is a continuous map s : S → X such that π ∘ s = id_S. -/
structure AnabelianSection (π : ContinuousMap X S) where
  sec : ContinuousMap S X
  is_section : π.comp sec = ContinuousMap.id S

/-- Evaluation of an anabelian section identity at any point in the base space. -/
theorem anabelian_section_eval (π : ContinuousMap X S) (s : AnabelianSection π) (x : S) :
    π (s.sec x) = x := by
  have h := s.is_section
  exact ContinuousMap.congr_fun h x

/-- The composition of an anabelian section with the projection is the identity function. -/
theorem anabelian_section_comp_id (π : ContinuousMap X S) (s : AnabelianSection π) :
    π ∘ s.sec = id := by
  ext x
  exact anabelian_section_eval π s x

#print axioms anabelian_section_eval
#print axioms anabelian_section_comp_id

end IMF.Anabelian
