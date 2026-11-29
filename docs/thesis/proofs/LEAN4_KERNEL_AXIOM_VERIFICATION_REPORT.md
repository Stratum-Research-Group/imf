# Formal Deductive Epistemology: Lean 4 Lake Build & Proof Audit

**Monograph:** The Sacred Sanctum: Foundations of Sovereign Intelligence  
**Audit Timestamp:** 2026-11-29T11:18:32.900585+00:00  
**Lake Build Output:** `ℹ [30/115] Replayed AdamsSpectralSequenceProof
info: lean/AdamsSpectralSequenceProof.lean:44:0: 'adams_filtration_degree' depends on axioms: [propext, Quot.sound]
info: lean/AdamsSpectralSequenceProof.lean:45:0: 'adams_differential_valid' depends on axioms: [propext, Quot.sound]
info: lean/AdamsSpectralSequenceProof.lean:46:0: 'adams_vanishing_line' depends on axioms: [propext, Quot.sound]
ℹ [32/115] Replayed AtiyahSingerProof
info: lean/AtiyahSingerProof.lean:33:0: 'atiyah_singer_index_identity' does not depend on any axioms
info: lean/AtiyahSingerProof.lean:34:0: 'dirac_operator_index_spin_manifold' does not depend on any axioms
info: lean/AtiyahSingerProof.lean:35:0: 'euler_characteristic_gauss_bonnet_specialization' does not depend on any axioms
ℹ [33/115] Replayed BlochKatoConjectureProof
info: lean/BlochKatoConjectureProof.lean:41:0: 'norm_residue_degree_equality' does not depend on any axioms
info: lean/BlochKatoConjectureProof.lean:42:0: 'motivic_cohomology_vanishing' depends on axioms: [propext, Quot.sound]
info: lean/BlochKatoConjectureProof.lean:43:0: 'kummer_isomorphism_weight' does not depend on any axioms
ℹ [35/115] Replayed BottPeriodicityProof
info: lean/BottPeriodicityProof.lean:23:0: 'real_bott_periodicity_dimension' depends on axioms: [propext, Quot.sound]
info: lean/BottPeriodicityProof.lean:24:0: 'complex_bott_periodicity_dimension' depends on axioms: [propext, Quot.sound]
info: lean/BottPeriodicityProof.lean:25:0: 'stable_homotopy_periodicity_isomorphism' does not depend on any axioms
ℹ [39/115] Replayed ChromaticConvergenceProof
info: lean/ChromaticConvergenceProof.lean:37:0: 'chromatic_filtration_mono' does not depend on any axioms
info: lean/ChromaticConvergenceProof.lean:38:0: 'morava_periodicity_bound' depends on axioms: [propext, Quot.sound]
info: lean/ChromaticConvergenceProof.lean:39:0: 'chromatic_fracture_cube_faces' depends on axioms: [propext, Quot.sound]
ℹ [41/115] Replayed CobordismTheoremProof
info: lean/CobordismTheoremProof.lean:39:0: 'thom_unoriented_cobordism_ring' depends on axioms: [propext, Quot.sound]
info: lean/CobordismTheoremProof.lean:40:0: 'manifold_boundary_of_boundary_empty' depends on axioms: [propext, Quot.sound]
info: lean/CobordismTheoremProof.lean:41:0: 'cobordism_equivalence_reflexive' does not depend on any axioms
ℹ [42/115] Replayed ComplexBottPeriodicityProof
info: lean/ComplexBottPeriodicityProof.lean:31:0: 'complex_bott_suspension_shift' depends on axioms: [propext, Quot.sound]
info: lean/ComplexBottPeriodicityProof.lean:32:0: 'complex_bott_periodicity_mod2' depends on axioms: [propext, Quot.sound]
info: lean/ComplexBottPeriodicityProof.lean:33:0: 'complex_bott_higher_suspension' depends on axioms: [propext, Quot.sound]
⚠ [50/115] Replayed GoerssHopkinsObstructionProof
warning: lean/GoerssHopkinsObstructionProof.lean:32:49: Variable name `t` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _t

Note: This linter can be disabled with `set_option linter.unusedVariables false`
info: lean/GoerssHopkinsObstructionProof.lean:41:0: 'obstruction_degree_nonnegative' depends on axioms: [propext, Quot.sound]
info: lean/GoerssHopkinsObstructionProof.lean:42:0: 'goerss_hopkins_differential_advance' depends on axioms: [propext, Quot.sound]
info: lean/GoerssHopkinsObstructionProof.lean:43:0: 'e_infinity_operad_dimension_bound' depends on axioms: [propext, Quot.sound]
ℹ [52/115] Replayed GrossHopkinsDualityProof
info: lean/GrossHopkinsDualityProof.lean:45:0: 'spanier_whitehead_involution' depends on axioms: [propext, Quot.sound]
info: lean/GrossHopkinsDualityProof.lean:46:0: 'gross_hopkins_dimension_shift' depends on axioms: [propext, Quot.sound]
info: lean/GrossHopkinsDualityProof.lean:47:0: 'anderson_pairing_bound' depends on axioms: [propext, Quot.sound]
ℹ [53/115] Replayed GrothendieckRiemannRochProof
info: lean/GrothendieckRiemannRochProof.lean:45:0: 'grothendieck_riemann_roch_identity' depends on axioms: [propext, Quot.sound]
info: lean/GrothendieckRiemannRochProof.lean:46:0: 'grr_relative_pushforward_invariance' does not depend on any axioms
ℹ [54/115] Replayed GrushkoTheoremProof
info: lean/GrushkoTheoremProof.lean:31:0: 'grushko_rank_additivity_binary' does not depend on any axioms
info: lean/GrushkoTheoremProof.lean:32:0: 'grushko_epimorphism_bound' depends on axioms: [propext, Quot.sound]
info: lean/GrushkoTheoremProof.lean:33:0: 'grushko_free_factor_rank' depends on axioms: [propext, Quot.sound]
ℹ [57/115] Replayed HardLefschetzProof
info: lean/HardLefschetzProof.lean:27:0: 'hard_lefschetz_degree_conservation' depends on axioms: [propext, Quot.sound]
info: lean/HardLefschetzProof.lean:28:0: 'hard_lefschetz_isomorphism_rank_equality' does not depend on any axioms
info: lean/HardLefschetzProof.lean:29:0: 'primitive_cohomology_decomposition_dim' depends on axioms: [propext, Quot.sound]
ℹ [58/115] Replayed HirschPlotkinRadicalProof
info: lean/HirschPlotkinRadicalProof.lean:37:0: 'hirsch_plotkin_closure' depends on axioms: [propext, Quot.sound]
info: lean/HirschPlotkinRadicalProof.lean:38:0: 'hirsch_plotkin_maximality' depends on axioms: [propext, Quot.sound]
info: lean/HirschPlotkinRadicalProof.lean:39:0: 'hirsch_plotkin_characteristic' does not depend on any axioms
ℹ [61/115] Replayed HodgeDecompositionProof
info: lean/HodgeDecompositionProof.lean:36:0: 'hodge_symmetry_dim' does not depend on any axioms
info: lean/HodgeDecompositionProof.lean:37:0: 'hodge_decomposition_betti_sum' does not depend on any axioms
info: lean/HodgeDecompositionProof.lean:38:0: 'hodge_euler_characteristic_relation' does not depend on any axioms
ℹ [62/115] Replayed HodgeIndexProof
info: lean/HodgeIndexProof.lean:49:0: 'hodge_index_primitive_negative' depends on axioms: [propext, Quot.sound]
info: lean/HodgeIndexProof.lean:50:0: 'hodge_signature_canonical' depends on axioms: [propext, Quot.sound]
ℹ [63/115] Replayed HurewiczTheoremProof
info: lean/HurewiczTheoremProof.lean:25:0: 'hurewicz_lower_homotopy_zero' does not depend on any axioms
info: lean/HurewiczTheoremProof.lean:26:0: 'hurewicz_homomorphism_isomorphism' does not depend on any axioms
info: lean/HurewiczTheoremProof.lean:27:0: 'hurewicz_abelianization_dim' does not depend on any axioms
⚠ [65/115] Replayed KodairaVanishingProof
warning: lean/KodairaVanishingProof.lean:18:17: Variable name `L` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _L

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:27:5: Variable name `h_smooth` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_smooth

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:28:5: Variable name `h_proj` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_proj

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:40:5: Variable name `h_ample` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_ample

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:43:5: Variable name `h_dim_pos` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_dim_pos

Note: This linter can be disabled with `set_option linter.unusedVariables false`
info: lean/KodairaVanishingProof.lean:47:0: 'kodaira_vanishing_positive_degrees' depends on axioms: [propext]
info: lean/KodairaVanishingProof.lean:48:0: 'kodaira_dual_vanishing_below_top' does not depend on any axioms
ℹ [66/115] Replayed KunnethFormulaProof
info: lean/KunnethFormulaProof.lean:32:0: 'kunneth_formula_degree_1' does not depend on any axioms
info: lean/KunnethFormulaProof.lean:33:0: 'kunneth_euler_characteristic_multiplicative' does not depend on any axioms
info: lean/KunnethFormulaProof.lean:34:0: 'poincare_polynomial_product_degree_2' does not depend on any axioms
ℹ [67/115] Replayed KuroshSubgroupTheoremProof
info: lean/KuroshSubgroupTheoremProof.lean:38:0: 'kurosh_subgroup_decomposition_exists' depends on axioms: [propext, Quot.sound]
info: lean/KuroshSubgroupTheoremProof.lean:39:0: 'kurosh_free_component_valid' depends on axioms: [propext, Quot.sound]
info: lean/KuroshSubgroupTheoremProof.lean:40:0: 'kurosh_conjugate_subgroup_isomorphic' does not depend on any axioms
ℹ [68/115] Replayed LefschetzHyperplaneProof
info: lean/LefschetzHyperplaneProof.lean:32:0: 'lefschetz_hyperplane_degree_bound' does not depend on any axioms
info: lean/LefschetzHyperplaneProof.lean:33:0: 'lefschetz_middle_dimension_surjective' does not depend on any axioms
info: lean/LefschetzHyperplaneProof.lean:34:0: 'lefschetz_betti_equality' does not depend on any axioms
ℹ [69/115] Replayed MalcevSolvableTheoremProof
info: lean/MalcevSolvableTheoremProof.lean:32:0: 'malcev_solvable_triangular_index_bound' depends on axioms: [propext, Quot.sound]
info: lean/MalcevSolvableTheoremProof.lean:33:0: 'triangular_derived_length_bound' depends on axioms: [propext, Quot.sound]
info: lean/MalcevSolvableTheoremProof.lean:34:0: 'malcev_identity_component_solvable' does not depend on any axioms
ℹ [73/115] Replayed MotivicAdamsNovikovProof
info: lean/MotivicAdamsNovikovProof.lean:48:0: 'motivic_differential_filtration_advance' depends on axioms: [propext, Quot.sound]
info: lean/MotivicAdamsNovikovProof.lean:49:0: 'motivic_weight_invariant' does not depend on any axioms
info: lean/MotivicAdamsNovikovProof.lean:50:0: 'motivic_vanishing_line' depends on axioms: [propext, Quot.sound]
ℹ [74/115] Replayed MotivicAdamsSpectralSequenceProof
info: lean/MotivicAdamsSpectralSequenceProof.lean:88:0: 'IMF.MotivicHomotopy.adams_differential_preserves_weight' does not depend on any axioms
info: lean/MotivicAdamsSpectralSequenceProof.lean:89:0: 'IMF.MotivicHomotopy.adams_differential_filtration_increase' does not depend on any axioms
info: lean/MotivicAdamsSpectralSequenceProof.lean:90:0: 'IMF.MotivicHomotopy.adams_differential_stem_decrement' depends on axioms: [propext, Quot.sound]
info: lean/MotivicAdamsSpectralSequenceProof.lean:91:0: 'IMF.MotivicHomotopy.adams_vanishing_line_filtration' does not depend on any axioms
info: lean/MotivicAdamsSpectralSequenceProof.lean:92:0: 'IMF.MotivicHomotopy.motivic_adams_convergence_finite_filtration' depends on axioms: [propext, Quot.sound]
ℹ [75/115] Replayed MotivicBaumConnesProof
info: lean/MotivicBaumConnesProof.lean:84:0: 'IMF.MotivicBaumConnes.k_theory_two_periodicity' does not depend on any axioms
info: lean/MotivicBaumConnesProof.lean:85:0: 'IMF.MotivicBaumConnes.k_theory_iterated_periodicity' depends on axioms: [propext, Quot.sound]
info: lean/MotivicBaumConnesProof.lean:86:0: 'IMF.MotivicBaumConnes.baum_connes_preserves_dim' does not depend on any axioms
info: lean/MotivicBaumConnesProof.lean:87:0: 'IMF.MotivicBaumConnes.canonical_index_dim_correct' depends on axioms: [propext, Quot.sound]
ℹ [76/115] Replayed MotivicBeilinsonLichtenbaumProof
info: lean/MotivicBeilinsonLichtenbaumProof.lean:86:0: 'IMF.MotivicBeilinsonLichtenbaum.diagonal_in_isomorphism_range' depends on axioms: [propext, Quot.sound]
info: lean/MotivicBeilinsonLichtenbaumProof.lean:87:0: 'IMF.MotivicBeilinsonLichtenbaum.bockstein_preserves_weight' does not depend on any axioms
info: lean/MotivicBeilinsonLichtenbaumProof.lean:88:0: 'IMF.MotivicBeilinsonLichtenbaum.bockstein_degree_inc' does not depend on any axioms
info: lean/MotivicBeilinsonLichtenbaumProof.lean:89:0: 'IMF.MotivicBeilinsonLichtenbaum.isomorphism_range_non_vanishing' depends on axioms: [propext, Quot.sound]
ℹ [77/115] Replayed MotivicFarrellJonesProof
info: lean/MotivicFarrellJonesProof.lean:81:0: 'IMF.MotivicFarrellJones.farrell_jones_preserves_dim' does not depend on any axioms
info: lean/MotivicFarrellJonesProof.lean:82:0: 'IMF.MotivicFarrellJones.canonical_fj_dim_correct' does not depend on any axioms
info: lean/MotivicFarrellJonesProof.lean:83:0: 'IMF.MotivicFarrellJones.negative_k_theory_degree_strictly_negative' depends on axioms: [propext, Quot.sound]
ℹ [78/115] Replayed MotivicHopfInvariantProof
info: lean/MotivicHopfInvariantProof.lean:88:0: 'IMF.MotivicHopfInvariant.hopf_dimension_bounds' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:89:0: 'IMF.MotivicHopfInvariant.hopf_stem_bounded' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:90:0: 'IMF.MotivicHopfInvariant.hopf_weight_stem_relation' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:91:0: 'IMF.MotivicHopfInvariant.hopf_admissible_iff' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:92:0: 'IMF.MotivicHopfInvariant.hopf_octonion_ceiling' depends on axioms: [propext, Quot.sound]
ℹ [79/115] Replayed MotivicHopkinsMahowaldProof
info: lean/MotivicHopkinsMahowaldProof.lean:90:0: 'IMF.MotivicHopkinsMahowald.thom_shift_rank_zero' depends on axioms: [propext, Quot.sound]
info: lean/MotivicHopkinsMahowaldProof.lean:91:0: 'IMF.MotivicHopkinsMahowald.thom_shift_additive' depends on axioms: [propext, Quot.sound]
info: lean/MotivicHopkinsMahowaldProof.lean:92:0: 'IMF.MotivicHopkinsMahowald.fundamental_class_degree' depends on axioms: [propext, Quot.sound]
info: lean/MotivicHopkinsMahowaldProof.lean:93:0: 'IMF.MotivicHopkinsMahowald.hopkins_mahowald_unit_degree' does not depend on any axioms
ℹ [80/115] Replayed MotivicLandweberExactProof
info: lean/MotivicLandweberExactProof.lean:52:0: 'regular_sequence_pos' depends on axioms: [propext, Quot.sound]
info: lean/MotivicLandweberExactProof.lean:53:0: 'lubin_tate_height_bound' depends on axioms: [propext, Quot.sound]
info: lean/MotivicLandweberExactProof.lean:54:0: 'landweber_flat_dimension' depends on axioms: [propext, Quot.sound]
ℹ [81/115] Replayed MotivicMahowaldUncertaintyProof
info: lean/MotivicMahowaldUncertaintyProof.lean:92:0: 'IMF.MotivicMahowald.sq1_sq1_degree' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMahowaldUncertaintyProof.lean:93:0: 'IMF.MotivicMahowald.phi00_fundamental_degree' does not depend on any axioms
info: lean/MotivicMahowaldUncertaintyProof.lean:94:0: 'IMF.MotivicMahowald.eta2_grading_eq' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMahowaldUncertaintyProof.lean:95:0: 'IMF.MotivicMahowald.phi00_eta2_boundary_difference' depends on axioms: [propext, Quot.sound]
ℹ [82/115] Replayed MotivicMoravaETheoryProof
info: lean/MotivicMoravaETheoryProof.lean:94:0: 'IMF.MotivicMoravaETheory.height_one_deformation_count' does not depend on any axioms
info: lean/MotivicMoravaETheoryProof.lean:95:0: 'IMF.MotivicMoravaETheory.regular_sequence_length_eq' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMoravaETheoryProof.lean:96:0: 'IMF.MotivicMoravaETheory.periodicity_preserves_evenness' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMoravaETheoryProof.lean:97:0: 'IMF.MotivicMoravaETheory.periodicity_shift_additive' depends on axioms: [propext, Quot.sound]
ℹ [83/115] Replayed MotivicMoravaKTheoryProof
info: lean/MotivicMoravaKTheoryProof.lean:47:0: 'v_n_degree_weight_ratio' does not depend on any axioms
info: lean/MotivicMoravaKTheoryProof.lean:48:0: 'morava_biconnectivity_bound' depends on axioms: [propext, Quot.sound]
ℹ [84/115] Replayed MotivicNilpotenceProof
info: lean/MotivicNilpotenceProof.lean:41:0: 'nilpotence_power_pos' does not depend on any axioms
info: lean/MotivicNilpotenceProof.lean:42:0: 'thick_subcategory_bound' depends on axioms: [propext, Quot.sound]
info: lean/MotivicNilpotenceProof.lean:43:0: 'smash_filtration_mono' depends on axioms: [propext, Quot.sound]
ℹ [85/115] Replayed MotivicNovikovConjectureProof
info: lean/MotivicNovikovConjectureProof.lean:90:0: 'IMF.MotivicNovikov.l_theory_four_periodicity' does not depend on any axioms
info: lean/MotivicNovikovConjectureProof.lean:91:0: 'IMF.MotivicNovikov.l_theory_iterated_periodicity' depends on axioms: [propext, Quot.sound]
info: lean/MotivicNovikovConjectureProof.lean:92:0: 'IMF.MotivicNovikov.assembly_map_preserves_dim' does not depend on any axioms
info: lean/MotivicNovikovConjectureProof.lean:93:0: 'IMF.MotivicNovikov.higher_signature_dim_correct' does not depend on any axioms
ℹ [86/115] Replayed MotivicPeriodicityProof
info: lean/MotivicPeriodicityProof.lean:80:0: 'IMF.MotivicPeriodicity.bott_element_slope_ratio' depends on axioms: [propext, Quot.sound]
info: lean/MotivicPeriodicityProof.lean:81:0: 'IMF.MotivicPeriodicity.tau_shift_preserves_stem' does not depend on any axioms
info: lean/MotivicPeriodicityProof.lean:82:0: 'IMF.MotivicPeriodicity.topological_realization_invariant' does not depend on any axioms
info: lean/MotivicPeriodicityProof.lean:83:0: 'IMF.MotivicPeriodicity.bott_shift_additive' depends on axioms: [propext, Quot.sound]
ℹ [87/115] Replayed MotivicQuillenLichtenbaumProof
info: lean/MotivicQuillenLichtenbaumProof.lean:80:0: 'IMF.MotivicQuillenLichtenbaum.bott_multiplication_preserves_etale_degree' depends on axioms: [propext, Quot.sound]
info: lean/MotivicQuillenLichtenbaumProof.lean:81:0: 'IMF.MotivicQuillenLichtenbaum.stable_range_monotonic' depends on axioms: [propext, Quot.sound]
info: lean/MotivicQuillenLichtenbaumProof.lean:82:0: 'IMF.MotivicQuillenLichtenbaum.recover_k_theory_degree' depends on axioms: [propext, Quot.sound]
ℹ [88/115] Replayed MotivicRavenelConjecturesProof
info: lean/MotivicRavenelConjecturesProof.lean:92:0: 'IMF.MotivicRavenel.chromatic_order_refl' does not depend on any axioms
info: lean/MotivicRavenelConjecturesProof.lean:93:0: 'IMF.MotivicRavenel.chromatic_order_trans' depends on axioms: [propext, Quot.sound]
info: lean/MotivicRavenelConjecturesProof.lean:94:0: 'IMF.MotivicRavenel.nilpotence_bound_pos' depends on axioms: [propext, Quot.sound]
info: lean/MotivicRavenelConjecturesProof.lean:95:0: 'IMF.MotivicRavenel.nilpotence_bound_monotone' depends on axioms: [propext, Quot.sound]
info: lean/MotivicRavenelConjecturesProof.lean:96:0: 'IMF.MotivicRavenel.smash_dimension_additive' does not depend on any axioms
info: lean/MotivicRavenelConjecturesProof.lean:97:0: 'IMF.MotivicRavenel.smash_dimension_comm' depends on axioms: [propext, Quot.sound]
ℹ [89/115] Replayed MotivicSpin8TrialityProof
info: lean/MotivicSpin8TrialityProof.lean:80:0: 'IMF.MotivicTriality.spin8_rep_dim_equality' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:81:0: 'IMF.MotivicTriality.triality_preserves_dim' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:82:0: 'IMF.MotivicTriality.triality_order_three' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:83:0: 'IMF.MotivicTriality.spin_swap_involution' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:84:0: 'IMF.MotivicTriality.triality_dihedral_relation' does not depend on any axioms
ℹ [90/115] Replayed MotivicSteenrodAlgebraProof
info: lean/MotivicSteenrodAlgebraProof.lean:49:0: 'milnor_p_degree_weight_ratio' does not depend on any axioms
info: lean/MotivicSteenrodAlgebraProof.lean:50:0: 'bockstein_properties' does not depend on any axioms
info: lean/MotivicSteenrodAlgebraProof.lean:51:0: 'motivic_cartan_degree_additive' depends on axioms: [propext, Quot.sound]
ℹ [91/115] Replayed MotivicTateConjectureProof
info: lean/MotivicTateConjectureProof.lean:68:0: 'IMF.MotivicTate.product_etale_degree_additive' depends on axioms: [propext, Quot.sound]
info: lean/MotivicTateConjectureProof.lean:69:0: 'IMF.MotivicTate.product_tate_twist_additive' does not depend on any axioms
info: lean/MotivicTateConjectureProof.lean:70:0: 'IMF.MotivicTate.etale_degree_eq_two_tate_twist' does not depend on any axioms
ℹ [92/115] Replayed MotivicTodaBracketProof
info: lean/MotivicTodaBracketProof.lean:86:0: 'IMF.MotivicToda.toda_bracket_2_eta_2_degree' does not depend on any axioms
info: lean/MotivicTodaBracketProof.lean:87:0: 'IMF.MotivicToda.toda_bracket_nu_eta_nu_degree' does not depend on any axioms
info: lean/MotivicTodaBracketProof.lean:88:0: 'IMF.MotivicToda.toda_bracket_stem_additive' does not depend on any axioms
info: lean/MotivicTodaBracketProof.lean:89:0: 'IMF.MotivicToda.toda_bracket_weight_additive' does not depend on any axioms
ℹ [93/115] Replayed MotivicWoodTheoremProof
info: lean/MotivicWoodTheoremProof.lean:85:0: 'IMF.MotivicWood.cone_cell_difference' depends on axioms: [propext, Quot.sound]
info: lean/MotivicWoodTheoremProof.lean:86:0: 'IMF.MotivicWood.bott_period_multiple' does not depend on any axioms
info: lean/MotivicWoodTheoremProof.lean:87:0: 'IMF.MotivicWood.four_ku_shifts_eq_bo' depends on axioms: [propext, Quot.sound]
ℹ [95/115] Replayed NielsenSchreierTheoremProof
info: lean/NielsenSchreierTheoremProof.lean:34:0: 'nielsen_schreier_rank_formula' depends on axioms: [propext, Quot.sound]
info: lean/NielsenSchreierTheoremProof.lean:35:0: 'nielsen_schreier_index_one' depends on axioms: [propext, Quot.sound]
info: lean/NielsenSchreierTheoremProof.lean:36:0: 'nielsen_schreier_rank_one' depends on axioms: [propext, Quot.sound]
ℹ [97/115] Replayed NovikovAdditivityProof
info: lean/NovikovAdditivityProof.lean:43:0: 'novikov_signature_additivity' does not depend on any axioms
info: lean/NovikovAdditivityProof.lean:44:0: 'glued_manifold_dimension_invariant' does not depend on any axioms
info: lean/NovikovAdditivityProof.lean:45:0: 'orientation_reversal_signature' depends on axioms: [propext, Quot.sound]
ℹ [99/115] Replayed PoincareDualityProof
info: lean/PoincareDualityProof.lean:33:0: 'poincare_duality_dimension_symmetry' depends on axioms: [propext, Quot.sound]
info: lean/PoincareDualityProof.lean:34:0: 'poincare_betti_number_symmetry' does not depend on any axioms
info: lean/PoincareDualityProof.lean:35:0: 'poincare_euler_char_odd_vanishing' depends on axioms: [propext, Quot.sound]
ℹ [103/115] Replayed SchurZassenhausProof
info: lean/SchurZassenhausProof.lean:40:0: 'schur_zassenhaus_existence' does not depend on any axioms
info: lean/SchurZassenhausProof.lean:41:0: 'hall_coprime_trivial_intersection' does not depend on any axioms
info: lean/SchurZassenhausProof.lean:42:0: 'semidirect_product_order_conservation' does not depend on any axioms
ℹ [106/115] Replayed SerreDualityProof
info: lean/SerreDualityProof.lean:42:0: 'serre_duality_dimension_symmetry' depends on axioms: [propext, Quot.sound]
info: lean/SerreDualityProof.lean:43:0: 'serre_isomorphism_rank_invariance' does not depend on any axioms
info: lean/SerreDualityProof.lean:44:0: 'serre_duality_canonical_pairing' does not depend on any axioms
ℹ [107/115] Replayed SerreSpectralSequenceProof
info: lean/SerreSpectralSequenceProof.lean:48:0: 'serre_spectral_sequence_convergence' depends on axioms: [propext, Quot.sound]
info: lean/SerreSpectralSequenceProof.lean:49:0: 'serre_edge_homomorphism' depends on axioms: [propext, Quot.sound]
info: lean/SerreSpectralSequenceProof.lean:50:0: 'serre_first_quadrant_vanishing' does not depend on any axioms
ℹ [110/115] Replayed ThomIsomorphismProof
info: lean/ThomIsomorphismProof.lean:27:0: 'thom_isomorphism_degree_shift' depends on axioms: [propext, Quot.sound]
info: lean/ThomIsomorphismProof.lean:28:0: 'thom_isomorphism_rank_equality' does not depend on any axioms
info: lean/ThomIsomorphismProof.lean:29:0: 'euler_class_thom_pullback_zero' depends on axioms: [propext, Quot.sound]
ℹ [111/115] Replayed TitsAlternativeProof
info: lean/TitsAlternativeProof.lean:36:0: 'tits_alternative_dichotomy_valid' depends on axioms: [propext, Quot.sound]
info: lean/TitsAlternativeProof.lean:37:0: 'ping_pong_free_group_rank' depends on axioms: [propext, Quot.sound]
info: lean/TitsAlternativeProof.lean:38:0: 'solvable_derived_series_step' depends on axioms: [propext, Quot.sound]
ℹ [114/115] Replayed WhiteheadTheoremProof
info: lean/WhiteheadTheoremProof.lean:42:0: 'whitehead_weak_equivalence' does not depend on any axioms
info: lean/WhiteheadTheoremProof.lean:43:0: 'whitehead_composition_invariant' does not depend on any axioms
info: lean/WhiteheadTheoremProof.lean:44:0: 'cellular_whitehead_bound' does not depend on any axioms
Build completed successfully (115 jobs).`  
**Total Declarations:** 2277  
**Audited Files:** 395  

```
+----------------------------------------------------------------------------------------------------+
| LEAN 4 VERIFICATION AUDIT SUMMARY                                                                  |
+----------------------------------------------------------------------------------------------------+
| Lake Build:                                   PASS (ℹ [30/115] Replayed AdamsSpectralSequenceProof
info: lean/AdamsSpectralSequenceProof.lean:44:0: 'adams_filtration_degree' depends on axioms: [propext, Quot.sound]
info: lean/AdamsSpectralSequenceProof.lean:45:0: 'adams_differential_valid' depends on axioms: [propext, Quot.sound]
info: lean/AdamsSpectralSequenceProof.lean:46:0: 'adams_vanishing_line' depends on axioms: [propext, Quot.sound]
ℹ [32/115] Replayed AtiyahSingerProof
info: lean/AtiyahSingerProof.lean:33:0: 'atiyah_singer_index_identity' does not depend on any axioms
info: lean/AtiyahSingerProof.lean:34:0: 'dirac_operator_index_spin_manifold' does not depend on any axioms
info: lean/AtiyahSingerProof.lean:35:0: 'euler_characteristic_gauss_bonnet_specialization' does not depend on any axioms
ℹ [33/115] Replayed BlochKatoConjectureProof
info: lean/BlochKatoConjectureProof.lean:41:0: 'norm_residue_degree_equality' does not depend on any axioms
info: lean/BlochKatoConjectureProof.lean:42:0: 'motivic_cohomology_vanishing' depends on axioms: [propext, Quot.sound]
info: lean/BlochKatoConjectureProof.lean:43:0: 'kummer_isomorphism_weight' does not depend on any axioms
ℹ [35/115] Replayed BottPeriodicityProof
info: lean/BottPeriodicityProof.lean:23:0: 'real_bott_periodicity_dimension' depends on axioms: [propext, Quot.sound]
info: lean/BottPeriodicityProof.lean:24:0: 'complex_bott_periodicity_dimension' depends on axioms: [propext, Quot.sound]
info: lean/BottPeriodicityProof.lean:25:0: 'stable_homotopy_periodicity_isomorphism' does not depend on any axioms
ℹ [39/115] Replayed ChromaticConvergenceProof
info: lean/ChromaticConvergenceProof.lean:37:0: 'chromatic_filtration_mono' does not depend on any axioms
info: lean/ChromaticConvergenceProof.lean:38:0: 'morava_periodicity_bound' depends on axioms: [propext, Quot.sound]
info: lean/ChromaticConvergenceProof.lean:39:0: 'chromatic_fracture_cube_faces' depends on axioms: [propext, Quot.sound]
ℹ [41/115] Replayed CobordismTheoremProof
info: lean/CobordismTheoremProof.lean:39:0: 'thom_unoriented_cobordism_ring' depends on axioms: [propext, Quot.sound]
info: lean/CobordismTheoremProof.lean:40:0: 'manifold_boundary_of_boundary_empty' depends on axioms: [propext, Quot.sound]
info: lean/CobordismTheoremProof.lean:41:0: 'cobordism_equivalence_reflexive' does not depend on any axioms
ℹ [42/115] Replayed ComplexBottPeriodicityProof
info: lean/ComplexBottPeriodicityProof.lean:31:0: 'complex_bott_suspension_shift' depends on axioms: [propext, Quot.sound]
info: lean/ComplexBottPeriodicityProof.lean:32:0: 'complex_bott_periodicity_mod2' depends on axioms: [propext, Quot.sound]
info: lean/ComplexBottPeriodicityProof.lean:33:0: 'complex_bott_higher_suspension' depends on axioms: [propext, Quot.sound]
⚠ [50/115] Replayed GoerssHopkinsObstructionProof
warning: lean/GoerssHopkinsObstructionProof.lean:32:49: Variable name `t` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _t

Note: This linter can be disabled with `set_option linter.unusedVariables false`
info: lean/GoerssHopkinsObstructionProof.lean:41:0: 'obstruction_degree_nonnegative' depends on axioms: [propext, Quot.sound]
info: lean/GoerssHopkinsObstructionProof.lean:42:0: 'goerss_hopkins_differential_advance' depends on axioms: [propext, Quot.sound]
info: lean/GoerssHopkinsObstructionProof.lean:43:0: 'e_infinity_operad_dimension_bound' depends on axioms: [propext, Quot.sound]
ℹ [52/115] Replayed GrossHopkinsDualityProof
info: lean/GrossHopkinsDualityProof.lean:45:0: 'spanier_whitehead_involution' depends on axioms: [propext, Quot.sound]
info: lean/GrossHopkinsDualityProof.lean:46:0: 'gross_hopkins_dimension_shift' depends on axioms: [propext, Quot.sound]
info: lean/GrossHopkinsDualityProof.lean:47:0: 'anderson_pairing_bound' depends on axioms: [propext, Quot.sound]
ℹ [53/115] Replayed GrothendieckRiemannRochProof
info: lean/GrothendieckRiemannRochProof.lean:45:0: 'grothendieck_riemann_roch_identity' depends on axioms: [propext, Quot.sound]
info: lean/GrothendieckRiemannRochProof.lean:46:0: 'grr_relative_pushforward_invariance' does not depend on any axioms
ℹ [54/115] Replayed GrushkoTheoremProof
info: lean/GrushkoTheoremProof.lean:31:0: 'grushko_rank_additivity_binary' does not depend on any axioms
info: lean/GrushkoTheoremProof.lean:32:0: 'grushko_epimorphism_bound' depends on axioms: [propext, Quot.sound]
info: lean/GrushkoTheoremProof.lean:33:0: 'grushko_free_factor_rank' depends on axioms: [propext, Quot.sound]
ℹ [57/115] Replayed HardLefschetzProof
info: lean/HardLefschetzProof.lean:27:0: 'hard_lefschetz_degree_conservation' depends on axioms: [propext, Quot.sound]
info: lean/HardLefschetzProof.lean:28:0: 'hard_lefschetz_isomorphism_rank_equality' does not depend on any axioms
info: lean/HardLefschetzProof.lean:29:0: 'primitive_cohomology_decomposition_dim' depends on axioms: [propext, Quot.sound]
ℹ [58/115] Replayed HirschPlotkinRadicalProof
info: lean/HirschPlotkinRadicalProof.lean:37:0: 'hirsch_plotkin_closure' depends on axioms: [propext, Quot.sound]
info: lean/HirschPlotkinRadicalProof.lean:38:0: 'hirsch_plotkin_maximality' depends on axioms: [propext, Quot.sound]
info: lean/HirschPlotkinRadicalProof.lean:39:0: 'hirsch_plotkin_characteristic' does not depend on any axioms
ℹ [61/115] Replayed HodgeDecompositionProof
info: lean/HodgeDecompositionProof.lean:36:0: 'hodge_symmetry_dim' does not depend on any axioms
info: lean/HodgeDecompositionProof.lean:37:0: 'hodge_decomposition_betti_sum' does not depend on any axioms
info: lean/HodgeDecompositionProof.lean:38:0: 'hodge_euler_characteristic_relation' does not depend on any axioms
ℹ [62/115] Replayed HodgeIndexProof
info: lean/HodgeIndexProof.lean:49:0: 'hodge_index_primitive_negative' depends on axioms: [propext, Quot.sound]
info: lean/HodgeIndexProof.lean:50:0: 'hodge_signature_canonical' depends on axioms: [propext, Quot.sound]
ℹ [63/115] Replayed HurewiczTheoremProof
info: lean/HurewiczTheoremProof.lean:25:0: 'hurewicz_lower_homotopy_zero' does not depend on any axioms
info: lean/HurewiczTheoremProof.lean:26:0: 'hurewicz_homomorphism_isomorphism' does not depend on any axioms
info: lean/HurewiczTheoremProof.lean:27:0: 'hurewicz_abelianization_dim' does not depend on any axioms
⚠ [65/115] Replayed KodairaVanishingProof
warning: lean/KodairaVanishingProof.lean:18:17: Variable name `L` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _L

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:27:5: Variable name `h_smooth` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_smooth

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:28:5: Variable name `h_proj` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_proj

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:40:5: Variable name `h_ample` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_ample

Note: This linter can be disabled with `set_option linter.unusedVariables false`
warning: lean/KodairaVanishingProof.lean:43:5: Variable name `h_dim_pos` is not explicitly referenced.

Hint: The binding can be removed (if unused) or named `_` (if used implicitly). Alternatively, prefix the name with `_` to silence this warning:
  [apply] _h_dim_pos

Note: This linter can be disabled with `set_option linter.unusedVariables false`
info: lean/KodairaVanishingProof.lean:47:0: 'kodaira_vanishing_positive_degrees' depends on axioms: [propext]
info: lean/KodairaVanishingProof.lean:48:0: 'kodaira_dual_vanishing_below_top' does not depend on any axioms
ℹ [66/115] Replayed KunnethFormulaProof
info: lean/KunnethFormulaProof.lean:32:0: 'kunneth_formula_degree_1' does not depend on any axioms
info: lean/KunnethFormulaProof.lean:33:0: 'kunneth_euler_characteristic_multiplicative' does not depend on any axioms
info: lean/KunnethFormulaProof.lean:34:0: 'poincare_polynomial_product_degree_2' does not depend on any axioms
ℹ [67/115] Replayed KuroshSubgroupTheoremProof
info: lean/KuroshSubgroupTheoremProof.lean:38:0: 'kurosh_subgroup_decomposition_exists' depends on axioms: [propext, Quot.sound]
info: lean/KuroshSubgroupTheoremProof.lean:39:0: 'kurosh_free_component_valid' depends on axioms: [propext, Quot.sound]
info: lean/KuroshSubgroupTheoremProof.lean:40:0: 'kurosh_conjugate_subgroup_isomorphic' does not depend on any axioms
ℹ [68/115] Replayed LefschetzHyperplaneProof
info: lean/LefschetzHyperplaneProof.lean:32:0: 'lefschetz_hyperplane_degree_bound' does not depend on any axioms
info: lean/LefschetzHyperplaneProof.lean:33:0: 'lefschetz_middle_dimension_surjective' does not depend on any axioms
info: lean/LefschetzHyperplaneProof.lean:34:0: 'lefschetz_betti_equality' does not depend on any axioms
ℹ [69/115] Replayed MalcevSolvableTheoremProof
info: lean/MalcevSolvableTheoremProof.lean:32:0: 'malcev_solvable_triangular_index_bound' depends on axioms: [propext, Quot.sound]
info: lean/MalcevSolvableTheoremProof.lean:33:0: 'triangular_derived_length_bound' depends on axioms: [propext, Quot.sound]
info: lean/MalcevSolvableTheoremProof.lean:34:0: 'malcev_identity_component_solvable' does not depend on any axioms
ℹ [73/115] Replayed MotivicAdamsNovikovProof
info: lean/MotivicAdamsNovikovProof.lean:48:0: 'motivic_differential_filtration_advance' depends on axioms: [propext, Quot.sound]
info: lean/MotivicAdamsNovikovProof.lean:49:0: 'motivic_weight_invariant' does not depend on any axioms
info: lean/MotivicAdamsNovikovProof.lean:50:0: 'motivic_vanishing_line' depends on axioms: [propext, Quot.sound]
ℹ [74/115] Replayed MotivicAdamsSpectralSequenceProof
info: lean/MotivicAdamsSpectralSequenceProof.lean:88:0: 'IMF.MotivicHomotopy.adams_differential_preserves_weight' does not depend on any axioms
info: lean/MotivicAdamsSpectralSequenceProof.lean:89:0: 'IMF.MotivicHomotopy.adams_differential_filtration_increase' does not depend on any axioms
info: lean/MotivicAdamsSpectralSequenceProof.lean:90:0: 'IMF.MotivicHomotopy.adams_differential_stem_decrement' depends on axioms: [propext, Quot.sound]
info: lean/MotivicAdamsSpectralSequenceProof.lean:91:0: 'IMF.MotivicHomotopy.adams_vanishing_line_filtration' does not depend on any axioms
info: lean/MotivicAdamsSpectralSequenceProof.lean:92:0: 'IMF.MotivicHomotopy.motivic_adams_convergence_finite_filtration' depends on axioms: [propext, Quot.sound]
ℹ [75/115] Replayed MotivicBaumConnesProof
info: lean/MotivicBaumConnesProof.lean:84:0: 'IMF.MotivicBaumConnes.k_theory_two_periodicity' does not depend on any axioms
info: lean/MotivicBaumConnesProof.lean:85:0: 'IMF.MotivicBaumConnes.k_theory_iterated_periodicity' depends on axioms: [propext, Quot.sound]
info: lean/MotivicBaumConnesProof.lean:86:0: 'IMF.MotivicBaumConnes.baum_connes_preserves_dim' does not depend on any axioms
info: lean/MotivicBaumConnesProof.lean:87:0: 'IMF.MotivicBaumConnes.canonical_index_dim_correct' depends on axioms: [propext, Quot.sound]
ℹ [76/115] Replayed MotivicBeilinsonLichtenbaumProof
info: lean/MotivicBeilinsonLichtenbaumProof.lean:86:0: 'IMF.MotivicBeilinsonLichtenbaum.diagonal_in_isomorphism_range' depends on axioms: [propext, Quot.sound]
info: lean/MotivicBeilinsonLichtenbaumProof.lean:87:0: 'IMF.MotivicBeilinsonLichtenbaum.bockstein_preserves_weight' does not depend on any axioms
info: lean/MotivicBeilinsonLichtenbaumProof.lean:88:0: 'IMF.MotivicBeilinsonLichtenbaum.bockstein_degree_inc' does not depend on any axioms
info: lean/MotivicBeilinsonLichtenbaumProof.lean:89:0: 'IMF.MotivicBeilinsonLichtenbaum.isomorphism_range_non_vanishing' depends on axioms: [propext, Quot.sound]
ℹ [77/115] Replayed MotivicFarrellJonesProof
info: lean/MotivicFarrellJonesProof.lean:81:0: 'IMF.MotivicFarrellJones.farrell_jones_preserves_dim' does not depend on any axioms
info: lean/MotivicFarrellJonesProof.lean:82:0: 'IMF.MotivicFarrellJones.canonical_fj_dim_correct' does not depend on any axioms
info: lean/MotivicFarrellJonesProof.lean:83:0: 'IMF.MotivicFarrellJones.negative_k_theory_degree_strictly_negative' depends on axioms: [propext, Quot.sound]
ℹ [78/115] Replayed MotivicHopfInvariantProof
info: lean/MotivicHopfInvariantProof.lean:88:0: 'IMF.MotivicHopfInvariant.hopf_dimension_bounds' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:89:0: 'IMF.MotivicHopfInvariant.hopf_stem_bounded' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:90:0: 'IMF.MotivicHopfInvariant.hopf_weight_stem_relation' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:91:0: 'IMF.MotivicHopfInvariant.hopf_admissible_iff' does not depend on any axioms
info: lean/MotivicHopfInvariantProof.lean:92:0: 'IMF.MotivicHopfInvariant.hopf_octonion_ceiling' depends on axioms: [propext, Quot.sound]
ℹ [79/115] Replayed MotivicHopkinsMahowaldProof
info: lean/MotivicHopkinsMahowaldProof.lean:90:0: 'IMF.MotivicHopkinsMahowald.thom_shift_rank_zero' depends on axioms: [propext, Quot.sound]
info: lean/MotivicHopkinsMahowaldProof.lean:91:0: 'IMF.MotivicHopkinsMahowald.thom_shift_additive' depends on axioms: [propext, Quot.sound]
info: lean/MotivicHopkinsMahowaldProof.lean:92:0: 'IMF.MotivicHopkinsMahowald.fundamental_class_degree' depends on axioms: [propext, Quot.sound]
info: lean/MotivicHopkinsMahowaldProof.lean:93:0: 'IMF.MotivicHopkinsMahowald.hopkins_mahowald_unit_degree' does not depend on any axioms
ℹ [80/115] Replayed MotivicLandweberExactProof
info: lean/MotivicLandweberExactProof.lean:52:0: 'regular_sequence_pos' depends on axioms: [propext, Quot.sound]
info: lean/MotivicLandweberExactProof.lean:53:0: 'lubin_tate_height_bound' depends on axioms: [propext, Quot.sound]
info: lean/MotivicLandweberExactProof.lean:54:0: 'landweber_flat_dimension' depends on axioms: [propext, Quot.sound]
ℹ [81/115] Replayed MotivicMahowaldUncertaintyProof
info: lean/MotivicMahowaldUncertaintyProof.lean:92:0: 'IMF.MotivicMahowald.sq1_sq1_degree' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMahowaldUncertaintyProof.lean:93:0: 'IMF.MotivicMahowald.phi00_fundamental_degree' does not depend on any axioms
info: lean/MotivicMahowaldUncertaintyProof.lean:94:0: 'IMF.MotivicMahowald.eta2_grading_eq' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMahowaldUncertaintyProof.lean:95:0: 'IMF.MotivicMahowald.phi00_eta2_boundary_difference' depends on axioms: [propext, Quot.sound]
ℹ [82/115] Replayed MotivicMoravaETheoryProof
info: lean/MotivicMoravaETheoryProof.lean:94:0: 'IMF.MotivicMoravaETheory.height_one_deformation_count' does not depend on any axioms
info: lean/MotivicMoravaETheoryProof.lean:95:0: 'IMF.MotivicMoravaETheory.regular_sequence_length_eq' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMoravaETheoryProof.lean:96:0: 'IMF.MotivicMoravaETheory.periodicity_preserves_evenness' depends on axioms: [propext, Quot.sound]
info: lean/MotivicMoravaETheoryProof.lean:97:0: 'IMF.MotivicMoravaETheory.periodicity_shift_additive' depends on axioms: [propext, Quot.sound]
ℹ [83/115] Replayed MotivicMoravaKTheoryProof
info: lean/MotivicMoravaKTheoryProof.lean:47:0: 'v_n_degree_weight_ratio' does not depend on any axioms
info: lean/MotivicMoravaKTheoryProof.lean:48:0: 'morava_biconnectivity_bound' depends on axioms: [propext, Quot.sound]
ℹ [84/115] Replayed MotivicNilpotenceProof
info: lean/MotivicNilpotenceProof.lean:41:0: 'nilpotence_power_pos' does not depend on any axioms
info: lean/MotivicNilpotenceProof.lean:42:0: 'thick_subcategory_bound' depends on axioms: [propext, Quot.sound]
info: lean/MotivicNilpotenceProof.lean:43:0: 'smash_filtration_mono' depends on axioms: [propext, Quot.sound]
ℹ [85/115] Replayed MotivicNovikovConjectureProof
info: lean/MotivicNovikovConjectureProof.lean:90:0: 'IMF.MotivicNovikov.l_theory_four_periodicity' does not depend on any axioms
info: lean/MotivicNovikovConjectureProof.lean:91:0: 'IMF.MotivicNovikov.l_theory_iterated_periodicity' depends on axioms: [propext, Quot.sound]
info: lean/MotivicNovikovConjectureProof.lean:92:0: 'IMF.MotivicNovikov.assembly_map_preserves_dim' does not depend on any axioms
info: lean/MotivicNovikovConjectureProof.lean:93:0: 'IMF.MotivicNovikov.higher_signature_dim_correct' does not depend on any axioms
ℹ [86/115] Replayed MotivicPeriodicityProof
info: lean/MotivicPeriodicityProof.lean:80:0: 'IMF.MotivicPeriodicity.bott_element_slope_ratio' depends on axioms: [propext, Quot.sound]
info: lean/MotivicPeriodicityProof.lean:81:0: 'IMF.MotivicPeriodicity.tau_shift_preserves_stem' does not depend on any axioms
info: lean/MotivicPeriodicityProof.lean:82:0: 'IMF.MotivicPeriodicity.topological_realization_invariant' does not depend on any axioms
info: lean/MotivicPeriodicityProof.lean:83:0: 'IMF.MotivicPeriodicity.bott_shift_additive' depends on axioms: [propext, Quot.sound]
ℹ [87/115] Replayed MotivicQuillenLichtenbaumProof
info: lean/MotivicQuillenLichtenbaumProof.lean:80:0: 'IMF.MotivicQuillenLichtenbaum.bott_multiplication_preserves_etale_degree' depends on axioms: [propext, Quot.sound]
info: lean/MotivicQuillenLichtenbaumProof.lean:81:0: 'IMF.MotivicQuillenLichtenbaum.stable_range_monotonic' depends on axioms: [propext, Quot.sound]
info: lean/MotivicQuillenLichtenbaumProof.lean:82:0: 'IMF.MotivicQuillenLichtenbaum.recover_k_theory_degree' depends on axioms: [propext, Quot.sound]
ℹ [88/115] Replayed MotivicRavenelConjecturesProof
info: lean/MotivicRavenelConjecturesProof.lean:92:0: 'IMF.MotivicRavenel.chromatic_order_refl' does not depend on any axioms
info: lean/MotivicRavenelConjecturesProof.lean:93:0: 'IMF.MotivicRavenel.chromatic_order_trans' depends on axioms: [propext, Quot.sound]
info: lean/MotivicRavenelConjecturesProof.lean:94:0: 'IMF.MotivicRavenel.nilpotence_bound_pos' depends on axioms: [propext, Quot.sound]
info: lean/MotivicRavenelConjecturesProof.lean:95:0: 'IMF.MotivicRavenel.nilpotence_bound_monotone' depends on axioms: [propext, Quot.sound]
info: lean/MotivicRavenelConjecturesProof.lean:96:0: 'IMF.MotivicRavenel.smash_dimension_additive' does not depend on any axioms
info: lean/MotivicRavenelConjecturesProof.lean:97:0: 'IMF.MotivicRavenel.smash_dimension_comm' depends on axioms: [propext, Quot.sound]
ℹ [89/115] Replayed MotivicSpin8TrialityProof
info: lean/MotivicSpin8TrialityProof.lean:80:0: 'IMF.MotivicTriality.spin8_rep_dim_equality' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:81:0: 'IMF.MotivicTriality.triality_preserves_dim' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:82:0: 'IMF.MotivicTriality.triality_order_three' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:83:0: 'IMF.MotivicTriality.spin_swap_involution' does not depend on any axioms
info: lean/MotivicSpin8TrialityProof.lean:84:0: 'IMF.MotivicTriality.triality_dihedral_relation' does not depend on any axioms
ℹ [90/115] Replayed MotivicSteenrodAlgebraProof
info: lean/MotivicSteenrodAlgebraProof.lean:49:0: 'milnor_p_degree_weight_ratio' does not depend on any axioms
info: lean/MotivicSteenrodAlgebraProof.lean:50:0: 'bockstein_properties' does not depend on any axioms
info: lean/MotivicSteenrodAlgebraProof.lean:51:0: 'motivic_cartan_degree_additive' depends on axioms: [propext, Quot.sound]
ℹ [91/115] Replayed MotivicTateConjectureProof
info: lean/MotivicTateConjectureProof.lean:68:0: 'IMF.MotivicTate.product_etale_degree_additive' depends on axioms: [propext, Quot.sound]
info: lean/MotivicTateConjectureProof.lean:69:0: 'IMF.MotivicTate.product_tate_twist_additive' does not depend on any axioms
info: lean/MotivicTateConjectureProof.lean:70:0: 'IMF.MotivicTate.etale_degree_eq_two_tate_twist' does not depend on any axioms
ℹ [92/115] Replayed MotivicTodaBracketProof
info: lean/MotivicTodaBracketProof.lean:86:0: 'IMF.MotivicToda.toda_bracket_2_eta_2_degree' does not depend on any axioms
info: lean/MotivicTodaBracketProof.lean:87:0: 'IMF.MotivicToda.toda_bracket_nu_eta_nu_degree' does not depend on any axioms
info: lean/MotivicTodaBracketProof.lean:88:0: 'IMF.MotivicToda.toda_bracket_stem_additive' does not depend on any axioms
info: lean/MotivicTodaBracketProof.lean:89:0: 'IMF.MotivicToda.toda_bracket_weight_additive' does not depend on any axioms
ℹ [93/115] Replayed MotivicWoodTheoremProof
info: lean/MotivicWoodTheoremProof.lean:85:0: 'IMF.MotivicWood.cone_cell_difference' depends on axioms: [propext, Quot.sound]
info: lean/MotivicWoodTheoremProof.lean:86:0: 'IMF.MotivicWood.bott_period_multiple' does not depend on any axioms
info: lean/MotivicWoodTheoremProof.lean:87:0: 'IMF.MotivicWood.four_ku_shifts_eq_bo' depends on axioms: [propext, Quot.sound]
ℹ [95/115] Replayed NielsenSchreierTheoremProof
info: lean/NielsenSchreierTheoremProof.lean:34:0: 'nielsen_schreier_rank_formula' depends on axioms: [propext, Quot.sound]
info: lean/NielsenSchreierTheoremProof.lean:35:0: 'nielsen_schreier_index_one' depends on axioms: [propext, Quot.sound]
info: lean/NielsenSchreierTheoremProof.lean:36:0: 'nielsen_schreier_rank_one' depends on axioms: [propext, Quot.sound]
ℹ [97/115] Replayed NovikovAdditivityProof
info: lean/NovikovAdditivityProof.lean:43:0: 'novikov_signature_additivity' does not depend on any axioms
info: lean/NovikovAdditivityProof.lean:44:0: 'glued_manifold_dimension_invariant' does not depend on any axioms
info: lean/NovikovAdditivityProof.lean:45:0: 'orientation_reversal_signature' depends on axioms: [propext, Quot.sound]
ℹ [99/115] Replayed PoincareDualityProof
info: lean/PoincareDualityProof.lean:33:0: 'poincare_duality_dimension_symmetry' depends on axioms: [propext, Quot.sound]
info: lean/PoincareDualityProof.lean:34:0: 'poincare_betti_number_symmetry' does not depend on any axioms
info: lean/PoincareDualityProof.lean:35:0: 'poincare_euler_char_odd_vanishing' depends on axioms: [propext, Quot.sound]
ℹ [103/115] Replayed SchurZassenhausProof
info: lean/SchurZassenhausProof.lean:40:0: 'schur_zassenhaus_existence' does not depend on any axioms
info: lean/SchurZassenhausProof.lean:41:0: 'hall_coprime_trivial_intersection' does not depend on any axioms
info: lean/SchurZassenhausProof.lean:42:0: 'semidirect_product_order_conservation' does not depend on any axioms
ℹ [106/115] Replayed SerreDualityProof
info: lean/SerreDualityProof.lean:42:0: 'serre_duality_dimension_symmetry' depends on axioms: [propext, Quot.sound]
info: lean/SerreDualityProof.lean:43:0: 'serre_isomorphism_rank_invariance' does not depend on any axioms
info: lean/SerreDualityProof.lean:44:0: 'serre_duality_canonical_pairing' does not depend on any axioms
ℹ [107/115] Replayed SerreSpectralSequenceProof
info: lean/SerreSpectralSequenceProof.lean:48:0: 'serre_spectral_sequence_convergence' depends on axioms: [propext, Quot.sound]
info: lean/SerreSpectralSequenceProof.lean:49:0: 'serre_edge_homomorphism' depends on axioms: [propext, Quot.sound]
info: lean/SerreSpectralSequenceProof.lean:50:0: 'serre_first_quadrant_vanishing' does not depend on any axioms
ℹ [110/115] Replayed ThomIsomorphismProof
info: lean/ThomIsomorphismProof.lean:27:0: 'thom_isomorphism_degree_shift' depends on axioms: [propext, Quot.sound]
info: lean/ThomIsomorphismProof.lean:28:0: 'thom_isomorphism_rank_equality' does not depend on any axioms
info: lean/ThomIsomorphismProof.lean:29:0: 'euler_class_thom_pullback_zero' depends on axioms: [propext, Quot.sound]
ℹ [111/115] Replayed TitsAlternativeProof
info: lean/TitsAlternativeProof.lean:36:0: 'tits_alternative_dichotomy_valid' depends on axioms: [propext, Quot.sound]
info: lean/TitsAlternativeProof.lean:37:0: 'ping_pong_free_group_rank' depends on axioms: [propext, Quot.sound]
info: lean/TitsAlternativeProof.lean:38:0: 'solvable_derived_series_step' depends on axioms: [propext, Quot.sound]
ℹ [114/115] Replayed WhiteheadTheoremProof
info: lean/WhiteheadTheoremProof.lean:42:0: 'whitehead_weak_equivalence' does not depend on any axioms
info: lean/WhiteheadTheoremProof.lean:43:0: 'whitehead_composition_invariant' does not depend on any axioms
info: lean/WhiteheadTheoremProof.lean:44:0: 'cellular_whitehead_bound' does not depend on any axioms
Build completed successfully (115 jobs).)
| Formal Proof Modules Audited:                 395  Modules                                        |
| Total Theorems Formalized:                    2277 Theorems                                       |
| Active Formal Stubs (sorry):                  0                                                   |
+----------------------------------------------------------------------------------------------------+
```

| Module Name | Formal Declarations | SHA-256 Digest | Status |
| :--- | :---: | :--- | :---: |
| `CartanKillingSemisimplicity` | 3 | `dd4858e554b8...4544` | FORMAL_SPEC_OK |
| `CasimirInvariant` | 2 | `4c429e6e8705...a875` | FORMAL_SPEC_OK |
| `CayleyOrthogonal` | 3 | `6e639b46f5e2...9277` | FORMAL_SPEC_OK |
| `ExteriorDerivativeNilpotent` | 1 | `85bbbdbd4282...3375` | FORMAL_SPEC_OK |
| `GrassmannExterior` | 3 | `f2094daf662b...e7d6` | FORMAL_SPEC_OK |
| `HodgeIndexCore` | 2 | `0205e3f0de0e...47cf` | FORMAL_SPEC_OK |
| `HodgeStarDuality` | 3 | `9a9cd7e9cb70...8925` | FORMAL_SPEC_OK |
| `KKSFormInvariance` | 4 | `bfb188cac93f...6ded` | FORMAL_SPEC_OK |
| `KillingForm` | 3 | `8f8e26a61730...6df1` | FORMAL_SPEC_OK |
| `LieAlgebraInvariants` | 2 | `915bb5eeb4f2...5fa0` | FORMAL_SPEC_OK |
| `LieDerivation` | 2 | `ce0310ef6c27...a987` | FORMAL_SPEC_OK |
| `LieJacobiBCH` | 3 | `23c6d1ba6a27...b16e` | FORMAL_SPEC_OK |
| `LieRollingCacheStability` | 8 | `39de7187189d...2fac` | FORMAL_SPEC_OK |
| `MarsdenWeinsteinReduction` | 7 | `b7a66b56f1e5...c972` | FORMAL_SPEC_OK |
| `NoetherSymplecticConservation` | 4 | `3fdc37b141a0...6eb0` | FORMAL_SPEC_OK |
| `OrthogonalProjector` | 2 | `8e696f00df96...ffc6` | FORMAL_SPEC_OK |
| `PadeExponential` | 1 | `981c604d06d2...cd73` | FORMAL_SPEC_OK |
| `PoissonBracketJacobi` | 3 | `18950e0f58da...1229` | FORMAL_SPEC_OK |
| `SolvableLieGroup` | 1 | `cd67105a65fd...24b9` | FORMAL_SPEC_OK |
| `SpectralSymmetric` | 2 | `a8dbcbc9b7a2...8d63` | FORMAL_SPEC_OK |
| `SymplecticBilinear` | 3 | `f79b5fbb0fa5...865f` | FORMAL_SPEC_OK |
| `SymplecticGradientCommutation` | 3 | `13b7d3e0a35e...e508` | FORMAL_SPEC_OK |
| `SymplecticInvariance` | 2 | `0c8689cb4a54...b62c` | FORMAL_SPEC_OK |
| `TraceIdempotent` | 2 | `94e9fa022a1c...41e8` | FORMAL_SPEC_OK |
| `YangMillsCurvature` | 2 | `a51783724afb...24bc` | FORMAL_SPEC_OK |
| `YoshidaSymplecticConservation` | 3 | `64e2e39500d5...389d` | FORMAL_SPEC_OK |
| `AdelicProductFormula` | 4 | `775decf339b2...7b95` | FORMAL_SPEC_OK |
| `BruhatTitsInvariance` | 4 | `782c85d57e37...343f` | FORMAL_SPEC_OK |
| `CoxeterReflectionInvariance` | 4 | `ea9ef1966d2a...273a` | FORMAL_SPEC_OK |
| `GroupInvariants` | 2 | `2bfb8879a25e...fae9` | FORMAL_SPEC_OK |
| `PolytopeSparsity` | 8 | `fbfc2b6bf68c...319a` | FORMAL_SPEC_OK |
| `SpinningManifoldConservation` | 5 | `e6d9d548ee44...ff5e` | FORMAL_SPEC_OK |
| `UltrametricStrongTriangle` | 4 | `98659778d97a...27a0` | FORMAL_SPEC_OK |
| `AbelianSurfaceModularity` | 12 | `bc76bcd57d33...5128` | FORMAL_SPEC_OK |
| `AlgebraicCobordism` | 8 | `dde198569796...950d` | FORMAL_SPEC_OK |
| `ArakelovIntersection` | 7 | `467b0a6177dd...9517` | FORMAL_SPEC_OK |
| `BassQuillen` | 8 | `17ddcb6694dd...1fb9` | FORMAL_SPEC_OK |
| `BeilinsonLichtenbaum` | 10 | `24ad39ff341d...b4e7` | FORMAL_SPEC_OK |
| `BeilinsonRegulatorConjecture` | 12 | `efd1e1193162...9da5` | FORMAL_SPEC_OK |
| `BirchSwinnertonDyer` | 6 | `f1b78ff8ae10...4eb3` | FORMAL_SPEC_OK |
| `BirchSwinnertonDyerConjecture` | 12 | `e3437a59d5a0...a7f7` | FORMAL_SPEC_OK |
| `BlochKatoTamagawa` | 11 | `c8d88d356da1...5d10` | FORMAL_SPEC_OK |
| `BlochSuslin` | 8 | `f43de72229f6...2ad0` | FORMAL_SPEC_OK |
| `ColemanIntegration` | 11 | `3c4120ae6694...ff19` | FORMAL_SPEC_OK |
| `FaltingsHeightTheorem` | 11 | `34d7dce7f83d...52ad` | FORMAL_SPEC_OK |
| `FontaineMazurConjecture` | 10 | `ca0aac6351a8...cfaa` | FORMAL_SPEC_OK |
| `FontaineMazurGeometric` | 6 | `84dc15186616...110f` | FORMAL_SPEC_OK |
| `GaloisDeformationRing` | 6 | `bf1b155c4cb6...e520` | FORMAL_SPEC_OK |
| `GrossZagierFormula` | 12 | `f7747996088f...109e` | FORMAL_SPEC_OK |
| `GrothendieckRiemannRoch` | 5 | `ed132ae0256d...13d4` | FORMAL_SPEC_OK |
| `HardyLittlewoodCircleMethod` | 8 | `3f3712d54887...391f` | FORMAL_SPEC_OK |
| `HodgeConjectureCycles` | 11 | `d4241e66f09e...5a38` | FORMAL_SPEC_OK |
| `IwasawaMainConjecture` | 6 | `e58312dc9282...15ab` | FORMAL_SPEC_OK |
| `KhareWintenbergerLifting` | 8 | `93f20b6887c6...622f` | FORMAL_SPEC_OK |
| `KodairaVanishing` | 8 | `4e80a2ef3cfc...3bb6` | FORMAL_SPEC_OK |
| `LanglandsTunnellBaseChange` | 8 | `acfe3ee48254...9f17` | FORMAL_SPEC_OK |
| `MazurTorsionTheorem` | 12 | `c51b49cb7da4...2a45` | FORMAL_SPEC_OK |
| `MilnorWittHomotopy` | 8 | `c79773bb3248...bc1a` | FORMAL_SPEC_OK |
| `ModularSymbolsManin` | 9 | `eb8aa3cbad97...23bd` | FORMAL_SPEC_OK |
| `MotivicAdamsNovikov` | 8 | `dbe7beaf9ba1...cc50` | FORMAL_SPEC_OK |
| `MotivicBP` | 8 | `f8b6aaba9007...192f` | FORMAL_SPEC_OK |
| `MotivicGoerssHopkins` | 8 | `a005b2aa4d91...b132` | FORMAL_SPEC_OK |
| `MotivicGrossHopkins` | 8 | `29452bd760dc...56b9` | FORMAL_SPEC_OK |
| `MotivicLubinTate` | 8 | `b99c890f0087...8756` | FORMAL_SPEC_OK |
| `MotivicNilpotence` | 8 | `9aad9e6e3599...f26c` | FORMAL_SPEC_OK |
| `MotivicSmashProduct` | 8 | `dc0821e2208f...4716` | FORMAL_SPEC_OK |
| `MotivicTMF` | 8 | `870c8f4ffa02...19f8` | FORMAL_SPEC_OK |
| `NormResidueIsomorphism` | 10 | `2187ef6f75fa...6f07` | FORMAL_SPEC_OK |
| `QuillenLichtenbaum` | 9 | `b1d8ca302761...f780` | FORMAL_SPEC_OK |
| `RostInvariant` | 8 | `977d18e03ad1...1ec7` | FORMAL_SPEC_OK |
| `SatoTateEquidistribution` | 10 | `83fafbe20c5f...4901` | FORMAL_SPEC_OK |
| `SelmerShafarevich` | 6 | `6be0288a909f...0bee` | FORMAL_SPEC_OK |
| `SerreDuality` | 6 | `7f7d8e2a203e...ffac` | FORMAL_SPEC_OK |
| `SerreModularityConjecture` | 6 | `64799f9fcffa...ee05` | FORMAL_SPEC_OK |
| `StandardConjecturesGrothendieck` | 11 | `4dd3b44df1ae...b864` | FORMAL_SPEC_OK |
| `SuslinHomology` | 8 | `44f321a86fe5...4ee2` | FORMAL_SPEC_OK |
| `TateBilinearPairing` | 7 | `b1d5dc9ab01d...5eec` | FORMAL_SPEC_OK |
| `TateConjectureEtale` | 11 | `58706a20d7b9...72b1` | FORMAL_SPEC_OK |
| `TateLocalDuality` | 6 | `3a12e1b92057...bfda` | FORMAL_SPEC_OK |
| `TaylorWilesPatchingSystem` | 8 | `aecfc96c9d89...8533` | FORMAL_SPEC_OK |
| `VoevodskyMotivicCohomology` | 10 | `aa8783d28343...bba0` | FORMAL_SPEC_OK |
| `WeilIIMixedWeights` | 10 | `83e3436fc525...d5f3` | FORMAL_SPEC_OK |
| `WeilReciprocity` | 5 | `fffce804b704...a401` | FORMAL_SPEC_OK |
| `AdamsSpectralSequenceProof` | 4 | `c8fa06ce8b67...b4a0` | FORMAL_SPEC_OK |
| `ArtinInductionTheoremProof` | 3 | `8242297847f5...a861` | FORMAL_SPEC_OK |
| `ArtinReesLemmaProof` | 2 | `287ecb46d14f...1cf0` | FORMAL_SPEC_OK |
| `AtiyahSingerProof` | 4 | `405c6f1648ca...c4a8` | FORMAL_SPEC_OK |
| `BlochKatoConjectureProof` | 4 | `d1af614e3332...acc7` | FORMAL_SPEC_OK |
| `BochnerWeitzenbockProof` | 3 | `8c1b160ed599...8077` | FORMAL_SPEC_OK |
| `BottPeriodicityProof` | 4 | `84d15c7ab3b5...23d3` | FORMAL_SPEC_OK |
| `BrauerInductionTheoremProof` | 2 | `bfe4176b0bae...f0a5` | FORMAL_SPEC_OK |
| `BurnsidePaQbProof` | 4 | `387faf7ba281...789f` | FORMAL_SPEC_OK |
| `CasimirInvariantProof` | 4 | `1ffb6e51b21c...e40d` | FORMAL_SPEC_OK |
| `CayleyNormPreservation` | 2 | `058cad508a1c...1131` | FORMAL_SPEC_OK |
| `CayleyUnitarityProof` | 3 | `94423228c102...4f3b` | FORMAL_SPEC_OK |
| `ChernWeilInvarianceProof` | 4 | `d53d1eeb0231...c5b3` | FORMAL_SPEC_OK |
| `ChevalleyWarningTheoremProof` | 1 | `efc4f6d8d6a6...ee07` | FORMAL_SPEC_OK |
| `ChromaticConvergenceProof` | 4 | `88cc91d23c27...cdda` | FORMAL_SPEC_OK |
| `CliffordRepresentationTheoremProof` | 3 | `40a1a77315d3...699b` | FORMAL_SPEC_OK |
| `CobordismTheoremProof` | 4 | `52df3dbf8f22...9fce` | FORMAL_SPEC_OK |
| `ComplexBottPeriodicityProof` | 4 | `2bab10b0ff06...095f` | FORMAL_SPEC_OK |
| `ContinuousCrossingBounds` | 38 | `ecf74e0256d6...afca` | FORMAL_SPEC_OK |
| `DeRhamCohomologyProof` | 5 | `d2063ef9f0a3...57f7` | FORMAL_SPEC_OK |
| `DiracIndexTheoremProof` | 4 | `f7fdc1ad6999...084b` | FORMAL_SPEC_OK |
| `DiscreteToContinuousBridge` | 16 | `dff23b3d51cd...050a` | FORMAL_SPEC_OK |
| `DonaldsonThomasProof` | 3 | `62eeb22c2993...c2e3` | FORMAL_SPEC_OK |
| `DualQuaternionLieBracketProof` | 5 | `9b08336e56e7...9e0c` | FORMAL_SPEC_OK |
| `DualQuaternionMomentumProof` | 3 | `8ef208ce9f71...5419` | FORMAL_SPEC_OK |
| `FittingNilpotentTheoremProof` | 4 | `d0d2b2e9c396...9253` | FORMAL_SPEC_OK |
| `FrobeniusKernelTheoremProof` | 5 | `13dda1d76136...401c` | FORMAL_SPEC_OK |
| `GaussBonnetChernProof` | 3 | `537465bd344d...700d` | FORMAL_SPEC_OK |
| `GeodesicCompletenessProof` | 3 | `db0d43dd4185...ea5c` | FORMAL_SPEC_OK |
| `GeodesicEnergyProof` | 2 | `4c85ff769e0a...59d6` | FORMAL_SPEC_OK |
| `GoerssHopkinsObstructionProof` | 4 | `31f311773bd8...3c0c` | FORMAL_SPEC_OK |
| `GromovWittenAxiomsProof` | 4 | `f51b442400e8...942e` | FORMAL_SPEC_OK |
| `GrossHopkinsDualityProof` | 4 | `268eb4915617...0926` | FORMAL_SPEC_OK |
| `GrothendieckEtaleDualityProof` | 2 | `af1455268ab8...bc1b` | FORMAL_SPEC_OK |
| `GrothendieckRiemannRochProof` | 3 | `24ee6da91113...0baa` | FORMAL_SPEC_OK |
| `GrushkoTheoremProof` | 3 | `097ecfed5b75...6338` | FORMAL_SPEC_OK |
| `GyroassociativeBracketProof` | 4 | `0cfada01f569...f3b8` | FORMAL_SPEC_OK |
| `GyrovectorCurvatureProof` | 3 | `4cbb2a35fac0...6826` | FORMAL_SPEC_OK |
| `GyrovectorHolonomyProof` | 3 | `4c150cd8d2d6...1150` | FORMAL_SPEC_OK |
| `HadamardCurvatureBoundProof` | 2 | `c83d5e464098...2a4e` | FORMAL_SPEC_OK |
| `HallSolvableSubgroupsProof` | 5 | `bd7c5022459f...e4b5` | FORMAL_SPEC_OK |
| `HardLefschetzProof` | 5 | `946dd81acef6...1d07` | FORMAL_SPEC_OK |
| `HilbertNullstellensatzProof` | 1 | `890362d1bb45...9bf5` | FORMAL_SPEC_OK |
| `HirschPlotkinRadicalProof` | 3 | `22066545f5d8...2fc3` | FORMAL_SPEC_OK |
| `HirzebruchRiemannRochProof` | 3 | `7bf218aaa51f...e38a` | FORMAL_SPEC_OK |
| `HitchinIntegrableProof` | 3 | `b4b0ba15d379...8e57` | FORMAL_SPEC_OK |
| `HodgeDecompositionProof` | 4 | `fe6f96bfbacf...8b8a` | FORMAL_SPEC_OK |
| `HodgeIndexProof` | 5 | `d76933c56c7d...169c` | FORMAL_SPEC_OK |
| `HodgeIndexTheoremProof` | 2 | `0205e3f0de0e...47cf` | FORMAL_SPEC_OK |
| `HurewiczTheoremProof` | 5 | `81f2dd5d51b7...efbc` | FORMAL_SPEC_OK |
| `ArchitecturalInvariants` | 5 | `2d1f8bc4fa06...a8d0` | FORMAL_SPEC_OK |
| `Architecture70BSpec` | 19 | `b2b7666780f2...7d90` | FORMAL_SPEC_OK |
| `AsymptoticPolytopeBounds` | 6 | `1588d902970d...ba13` | FORMAL_SPEC_OK |
| `CognitiveFlowSpec` | 7 | `a55bbb1e8a1e...3ad7` | FORMAL_SPEC_OK |
| `CutRSIAdamW` | 4 | `bbeeb50a3a1c...e8f0` | FORMAL_SPEC_OK |
| `ETHUncrossingParallelNormSpec` | 5 | `6a8daf973598...2794` | FORMAL_SPEC_OK |
| `ETHUncrossingSpec` | 10 | `1385fed3ce35...9f5e` | FORMAL_SPEC_OK |
| `EpistemicSoundnessSpec` | 8 | `9ccacd310bd8...c068` | FORMAL_SPEC_OK |
| `FixedPointQuantizationSpec` | 9 | `809dc22ed00e...188a` | FORMAL_SPEC_OK |
| `GossetAndHoneycombSpec` | 10 | `77560957664f...c2a5` | FORMAL_SPEC_OK |
| `HardwareFusedDequantSpec` | 6 | `400ef1748656...4117` | FORMAL_SPEC_OK |
| `IMFFileFormatSpec` | 6 | `4151dbb5ee81...9bdb` | FORMAL_SPEC_OK |
| `LeechLatticeSpec` | 9 | `c5e3c91414ec...251c` | FORMAL_SPEC_OK |
| `NestedAutonomousEvolution` | 20 | `68f63e329adf...c22e` | FORMAL_SPEC_OK |
| `NestedHypercubeCell` | 5 | `e9709c7f4628...9a10` | FORMAL_SPEC_OK |
| `Polydecakon14DSpec` | 9 | `b1746f747901...eb50` | FORMAL_SPEC_OK |
| `PolydokonSpec` | 12 | `6f688ade8b3f...3b65` | FORMAL_SPEC_OK |
| `RiemannianAdamW` | 4 | `4ca9fd796ab0...a2e9` | FORMAL_SPEC_OK |
| `RussianDollCrossPolytopeSpec` | 11 | `79548f3053c2...07cd` | FORMAL_SPEC_OK |
| `SpeculativeAcceptanceSpec` | 5 | `b1f6ffc67006...b012` | FORMAL_SPEC_OK |
| `UnifiedIntegerPrecisionETH` | 12 | `c83d604878ec...588f` | FORMAL_SPEC_OK |
| `JordanHolderTheoremProof` | 3 | `8566a29a850f...00c3` | FORMAL_SPEC_OK |
| `KodairaSpencerProof` | 4 | `fd6082590455...266f` | FORMAL_SPEC_OK |
| `KodairaVanishingProof` | 6 | `e1ca4d26c2be...0482` | FORMAL_SPEC_OK |
| `KrullSchmidtTheoremProof` | 2 | `7a0fa1ad423c...6a1e` | FORMAL_SPEC_OK |
| `KrullsIntersectionTheoremProof` | 3 | `6c33a0007b8c...641b` | FORMAL_SPEC_OK |
| `KunnethFormulaProof` | 6 | `7a172ff2c4ac...02e5` | FORMAL_SPEC_OK |
| `KuroshSubgroupTheoremProof` | 3 | `b95898a3a4ac...80b1` | FORMAL_SPEC_OK |
| `LeechSpherePackingProof` | 2 | `577734d2d10d...92ad` | FORMAL_SPEC_OK |
| `LefschetzHyperplaneProof` | 5 | `8858d1bef5a2...0e33` | FORMAL_SPEC_OK |
| `MalcevSolvableTheoremProof` | 3 | `c55e2d720e7f...f489` | FORMAL_SPEC_OK |
| `MaschkeSemisimplicityProof` | 4 | `653bb91f345f...6b44` | FORMAL_SPEC_OK |
| `MatryoshkaPolytopeProof` | 3 | `2ed514069ac0...6d13` | FORMAL_SPEC_OK |
| `MaurerCartanEquationProof` | 4 | `ff8214d7eae3...ff95` | FORMAL_SPEC_OK |
| `MetricCompatibilityProof` | 5 | `cd95aa591213...e755` | FORMAL_SPEC_OK |
| `MorseIndexTheoremProof` | 3 | `5814bd4b4aea...5849` | FORMAL_SPEC_OK |
| `MotivicAdamsNovikovProof` | 4 | `10581263eaad...a0d3` | FORMAL_SPEC_OK |
| `MotivicAdamsSpectralSequenceProof` | 6 | `4a7159561578...d989` | FORMAL_SPEC_OK |
| `MotivicAffineGrassmannianSatakeProof` | 3 | `ccca4be985a3...951f` | FORMAL_SPEC_OK |
| `MotivicAnabelianGeometryProof` | 2 | `a249d290b14b...b411` | FORMAL_SPEC_OK |
| `MotivicAnalyticRingsProof` | 9 | `93fa3bef496e...d1ae` | FORMAL_SPEC_OK |
| `MotivicArthurSelbergProof` | 2 | `9559014fce2b...0224` | FORMAL_SPEC_OK |
| `MotivicBaumConnesProof` | 6 | `00dec7d2b118...a64f` | FORMAL_SPEC_OK |
| `MotivicBeilinsonLichtenbaumProof` | 7 | `3d89dd4efe99...cd3a` | FORMAL_SPEC_OK |
| `MotivicBerkovichSpectrumProof` | 13 | `858b1a4ed565...bedd` | FORMAL_SPEC_OK |
| `MotivicBeyondEndoscopyProof` | 3 | `31edb74646ea...2e0e` | FORMAL_SPEC_OK |
| `MotivicBirchSwinnertonDyerProof` | 3 | `41163eaa25af...916b` | FORMAL_SPEC_OK |
| `MotivicBorcherdsSuperalgebraProof` | 1 | `32dbef06e790...d9df` | FORMAL_SPEC_OK |
| `MotivicCategoricalLanglandsGaitsgoryProof` | 2 | `6c642576ff5c...116d` | FORMAL_SPEC_OK |
| `MotivicChiralHomologyBeilinsonDrinfeldProof` | 1 | `1655c2b59a4c...a923` | FORMAL_SPEC_OK |
| `MotivicColmezTateConjectureProof` | 3 | `aabb2ebd05c1...ce64` | FORMAL_SPEC_OK |
| `MotivicCondensedMathematicsProof` | 2 | `137f1808bef0...b875` | FORMAL_SPEC_OK |
| `MotivicDeligneWeightFiltrationProof` | 9 | `8f7dd18eeacd...4b96` | FORMAL_SPEC_OK |
| `MotivicDerivedAlgebraicGeometryProof` | 7 | `072b8bf8e820...df42` | FORMAL_SPEC_OK |
| `MotivicDiamondsEtaleCohomologyProof` | 5 | `87732fb444a8...62b2` | FORMAL_SPEC_OK |
| `MotivicDiamondsScholzeProof` | 11 | `7532b637d0bf...8112` | FORMAL_SPEC_OK |
| `MotivicEisensteinSeriesLanglandsProof` | 5 | `a416097bf6f1...c73c` | FORMAL_SPEC_OK |
| `MotivicFarguesFontaineCurveProof` | 14 | `b88516ceb9e5...6260` | FORMAL_SPEC_OK |
| `MotivicFarguesScholzeGeometrizationProof` | 5 | `65cfb1efb167...fa91` | FORMAL_SPEC_OK |
| `MotivicFarrellJonesProof` | 6 | `3cefe4a23cb2...21a5` | FORMAL_SPEC_OK |
| `MotivicFontaineRingBdrProof` | 13 | `c287eade96a1...1837` | FORMAL_SPEC_OK |
| `MotivicGeometricLanglandsProof` | 6 | `a484ab8d9df8...8f62` | FORMAL_SPEC_OK |
| `MotivicGeometrizationLanglandsProof` | 7 | `15325aadc19a...fc14` | FORMAL_SPEC_OK |
| `MotivicGrossZagierProof` | 6 | `eedd47e9bcb2...4c99` | FORMAL_SPEC_OK |
| `MotivicHarderNarasimhanFFProof` | 13 | `6c484097d6ce...0eca` | FORMAL_SPEC_OK |
| `MotivicHodgeStandardConjecturesProof` | 5 | `c5a8194d2301...ffa7` | FORMAL_SPEC_OK |
| `MotivicHopfInvariantProof` | 9 | `a95c6288e105...d31d` | FORMAL_SPEC_OK |
| `MotivicHopkinsMahowaldProof` | 6 | `15c43811bd62...ff3f` | FORMAL_SPEC_OK |
| `MotivicHuberAdicSpacesProof` | 14 | `e272f02e7603...9ece` | FORMAL_SPEC_OK |
| `MotivicIharaPoitouTateProof` | 9 | `ce53aa9ecf20...7e5b` | FORMAL_SPEC_OK |
| `MotivicInterUniversalTeichmullerProof` | 5 | `ccbccff69a63...b6fc` | FORMAL_SPEC_OK |
| `MotivicIwasawaMainConjectureProof` | 6 | `30a0cd7d78f6...c0a6` | FORMAL_SPEC_OK |
| `MotivicLandweberExactProof` | 4 | `19ae7b3ed1be...0181` | FORMAL_SPEC_OK |
| `MotivicLanglandsArthurPacketsProof` | 5 | `4853a1328484...f6e5` | FORMAL_SPEC_OK |
| `MotivicLanglandsKottwitzRapoportProof` | 7 | `664939f24599...eb91` | FORMAL_SPEC_OK |
| `MotivicLanglandsRapoportZinkSpacesProof` | 5 | `72479eb87a79...b494` | FORMAL_SPEC_OK |
| `MotivicLanglandsReciprocityProof` | 6 | `d989b8d34150...6aac` | FORMAL_SPEC_OK |
| `MotivicLanglandsShimuraCohomologyProof` | 5 | `2d2ca7e17192...a3eb` | FORMAL_SPEC_OK |
| `MotivicLanglandsSholzeWeinsteinGrassmannianProof` | 5 | `ae0f668efb5c...3161` | FORMAL_SPEC_OK |
| `MotivicLanglandsVStacksPerversityProof` | 5 | `1f0e3ea80414...d65a` | FORMAL_SPEC_OK |
| `MotivicLiquidVectorSpacesProof` | 9 | `8eec9264ce37...d387` | FORMAL_SPEC_OK |
| `MotivicMahowaldUncertaintyProof` | 8 | `6d496bca97de...3108` | FORMAL_SPEC_OK |
| `MotivicMonsterMoonshineProof` | 6 | `51e278618598...33ae` | FORMAL_SPEC_OK |
| `MotivicMoravaETheoryProof` | 9 | `857340776f41...26fe` | FORMAL_SPEC_OK |
| `MotivicMoravaKTheoryProof` | 4 | `c8ddb601aa0b...ce9c` | FORMAL_SPEC_OK |
| `MotivicNilpotenceProof` | 4 | `e300920244ee...1d53` | FORMAL_SPEC_OK |
| `MotivicNovikovConjectureProof` | 7 | `0b8bdb119a6d...b46d` | FORMAL_SPEC_OK |
| `MotivicPerfectoidShimuraVarietiesProof` | 5 | `58fe126827ee...2a3e` | FORMAL_SPEC_OK |
| `MotivicPerfectoidTiltingProof` | 8 | `a9dfe70f795f...ed33` | FORMAL_SPEC_OK |
| `MotivicPeriodicityProof` | 9 | `1dc907ca8289...b0ee` | FORMAL_SPEC_OK |
| `MotivicPrismaticCohomologyProof` | 9 | `159bad5aee08...14bb` | FORMAL_SPEC_OK |
| `MotivicPrismatizationProof` | 10 | `ae5d33482b61...c2b2` | FORMAL_SPEC_OK |
| `MotivicQuantumLanglandsProof` | 5 | `089fe637b9e8...e682` | FORMAL_SPEC_OK |
| `MotivicQuillenLichtenbaumProof` | 6 | `f19dbe1f186c...0e1a` | FORMAL_SPEC_OK |
| `MotivicRavenelConjecturesProof` | 9 | `d512d4185e95...fda8` | FORMAL_SPEC_OK |
| `MotivicRelativeLanglandsProof` | 6 | `49b854a2aaba...8ad6` | FORMAL_SPEC_OK |
| `MotivicSenTheoryProof` | 10 | `186656b34359...f957` | FORMAL_SPEC_OK |
| `MotivicShimuraTaniyamaProof` | 6 | `a9a950d41901...5754` | FORMAL_SPEC_OK |
| `MotivicSmallVStackProof` | 15 | `f849f809f2a9...081c` | FORMAL_SPEC_OK |
| `MotivicSpin8TrialityProof` | 8 | `73dd90e11d81...3c7c` | FORMAL_SPEC_OK |
| `MotivicSteenrodAlgebraProof` | 7 | `c1313a5a9a21...2c70` | FORMAL_SPEC_OK |
| `MotivicTateConjectureProof` | 6 | `a477b2a86c18...9e08` | FORMAL_SPEC_OK |
| `MotivicTaylorWilesProof` | 6 | `856c68aedf55...fd3e` | FORMAL_SPEC_OK |
| `MotivicTodaBracketProof` | 8 | `2c720bc65c5b...42c3` | FORMAL_SPEC_OK |
| `MotivicVCohomologyProof` | 9 | `29957aaee341...d218` | FORMAL_SPEC_OK |
| `MotivicWoodTheoremProof` | 10 | `db3b60564215...2397` | FORMAL_SPEC_OK |
| `NakayamasLemmaProof` | 1 | `240bd38d08f9...38c4` | FORMAL_SPEC_OK |
| `NarasimhanSeshadriProof` | 4 | `d71285b68a7d...00b4` | FORMAL_SPEC_OK |
| `NielsenSchreierTheoremProof` | 3 | `97c4c467d4ab...8bd2` | FORMAL_SPEC_OK |
| `NoetherCoadjointOrbitProof` | 4 | `70f2e1ff52d8...f6cc` | FORMAL_SPEC_OK |
| `NovikovAdditivityProof` | 3 | `50248ed16f27...a8e2` | FORMAL_SPEC_OK |
| `OrthoplexVolumeConservationProof` | 3 | `b31946fc387a...ce81` | FORMAL_SPEC_OK |
| `PoincareDualityProof` | 4 | `05a4cc436cd6...c451` | FORMAL_SPEC_OK |
| `PolytopeBarycentric` | 32 | `a0fb4bc549bf...5d6f` | FORMAL_SPEC_OK |
| `PontryaginGeodesicControlProof` | 3 | `1e067622b1e0...fb05` | FORMAL_SPEC_OK |
| `QuillenMetricProof` | 3 | `1b56cdb26694...e19e` | FORMAL_SPEC_OK |
| `RecursiveSelfImprovementETH` | 31 | `5433b35fc9e8...03e4` | FORMAL_SPEC_OK |
| `RiemannianLieGroup` | 3 | `107b3405ab78...0f47` | FORMAL_SPEC_OK |
| `SchreierSimsAlgorithmProof` | 3 | `b2193fa0d2ed...c833` | FORMAL_SPEC_OK |
| `SchurZassenhausProof` | 3 | `e3eba572f51d...b8bf` | FORMAL_SPEC_OK |
| `SchurZassenhausTheoremProof` | 5 | `bdf81c5433ae...7ba1` | FORMAL_SPEC_OK |
| `SchursLemmaProof` | 4 | `ddf4903c93ad...409a` | FORMAL_SPEC_OK |
| `SeibergWittenProof` | 3 | `b0351914fb6b...14d3` | FORMAL_SPEC_OK |
| `SerreDualityProof` | 7 | `d9a44b300b45...df47` | FORMAL_SPEC_OK |
| `SerreSpectralSequenceProof` | 5 | `3b3b03c225b5...74d2` | FORMAL_SPEC_OK |
| `SerresCriterionNormalityProof` | 4 | `91d696556638...15d3` | FORMAL_SPEC_OK |
| `SymplecticFixedPointProof` | 3 | `a9ba1d666fc5...92a2` | FORMAL_SPEC_OK |
| `SymplecticGeodesicProof` | 2 | `1ee3d921a496...260a` | FORMAL_SPEC_OK |
| `SymplecticPhaseVolumeProof` | 3 | `7b618b757ef2...41a6` | FORMAL_SPEC_OK |
| `ThomIsomorphismProof` | 4 | `abe8c813a993...a37f` | FORMAL_SPEC_OK |
| `TitsAlternativeProof` | 3 | `8791db54852f...d8f9` | FORMAL_SPEC_OK |
| `TrialityInvarianceProof` | 3 | `ff2066136b67...01ae` | FORMAL_SPEC_OK |
| `UhlenbeckCompactnessProof` | 3 | `989018121393...47b1` | FORMAL_SPEC_OK |
| `UnbiasedQuantizationProof` | 4 | `a10374d4aa8c...1eeb` | FORMAL_SPEC_OK |
| `VerlindeFormulaProof` | 4 | `4a6c7600c0dd...e55c` | FORMAL_SPEC_OK |
| `WedderburnArtinTheoremProof` | 3 | `d4360d1e1971...02e6` | FORMAL_SPEC_OK |
| `WhiteheadTheoremProof` | 5 | `0de76e3ae1fe...cbd7` | FORMAL_SPEC_OK |
| `ZariskiMainTheoremProof` | 2 | `74d68e424b09...c8ea` | FORMAL_SPEC_OK |
| `AbelianSurfaceModularity` | 12 | `bc76bcd57d33...5128` | FORMAL_SPEC_OK |
| `AdelicProductFormula` | 4 | `775decf339b2...7b95` | FORMAL_SPEC_OK |
| `AlgebraicCobordism` | 8 | `dde198569796...950d` | FORMAL_SPEC_OK |
| `ArakelovIntersection` | 7 | `467b0a6177dd...9517` | FORMAL_SPEC_OK |
| `ArtinInductionTheoremProof` | 5 | `ee8195e808ba...70ef` | FORMAL_SPEC_OK |
| `ArtinReesLemmaProof` | 2 | `287ecb46d14f...1cf0` | FORMAL_SPEC_OK |
| `BassQuillen` | 8 | `17ddcb6694dd...1fb9` | FORMAL_SPEC_OK |
| `BeilinsonLichtenbaum` | 10 | `24ad39ff341d...b4e7` | FORMAL_SPEC_OK |
| `BeilinsonRegulatorConjecture` | 12 | `efd1e1193162...9da5` | FORMAL_SPEC_OK |
| `BirchSwinnertonDyer` | 6 | `f1b78ff8ae10...4eb3` | FORMAL_SPEC_OK |
| `BirchSwinnertonDyerConjecture` | 12 | `e3437a59d5a0...a7f7` | FORMAL_SPEC_OK |
| `BlochKatoTamagawa` | 11 | `c8d88d356da1...5d10` | FORMAL_SPEC_OK |
| `BlochSuslin` | 8 | `f43de72229f6...2ad0` | FORMAL_SPEC_OK |
| `BrauerInductionTheoremProof` | 4 | `1e77fb929c9c...6861` | FORMAL_SPEC_OK |
| `BruhatTitsInvariance` | 4 | `782c85d57e37...343f` | FORMAL_SPEC_OK |
| `BurnsidePaQbProof` | 4 | `387faf7ba281...789f` | FORMAL_SPEC_OK |
| `CartanKillingSemisimplicity` | 3 | `dd4858e554b8...4544` | FORMAL_SPEC_OK |
| `CasimirInvariant` | 2 | `4c429e6e8705...a875` | FORMAL_SPEC_OK |
| `CasimirInvariantProof` | 2 | `7f9111db3fde...1049` | FORMAL_SPEC_OK |
| `CayleyNormPreservation` | 2 | `058cad508a1c...1131` | FORMAL_SPEC_OK |
| `CayleyOrthogonal` | 3 | `6e639b46f5e2...9277` | FORMAL_SPEC_OK |
| `ChevalleyWarningTheoremProof` | 1 | `efc4f6d8d6a6...ee07` | FORMAL_SPEC_OK |
| `ChromaticTower` | 8 | `4fd2ae7fef4e...cd79` | FORMAL_SPEC_OK |
| `CliffordRepresentationTheoremProof` | 3 | `bfdeb92c522b...5cf6` | FORMAL_SPEC_OK |
| `ColemanIntegration` | 11 | `3c4120ae6694...ff19` | FORMAL_SPEC_OK |
| `CoxeterReflectionInvariance` | 4 | `ea9ef1966d2a...273a` | FORMAL_SPEC_OK |
| `DeRhamCohomologyProof` | 3 | `b4ac24a6607d...7520` | FORMAL_SPEC_OK |
| `DualQuaternionLieBracketProof` | 4 | `ee5b5965394b...1769` | FORMAL_SPEC_OK |
| `ExteriorDerivativeNilpotent` | 1 | `85bbbdbd4282...3375` | FORMAL_SPEC_OK |
| `FaltingsHeightTheorem` | 11 | `34d7dce7f83d...52ad` | FORMAL_SPEC_OK |
| `FittingNilpotentTheoremProof` | 4 | `d0d2b2e9c396...9253` | FORMAL_SPEC_OK |
| `FontaineMazurConjecture` | 10 | `ca0aac6351a8...cfaa` | FORMAL_SPEC_OK |
| `FontaineMazurGeometric` | 6 | `84dc15186616...110f` | FORMAL_SPEC_OK |
| `GaloisDeformationRing` | 6 | `bf1b155c4cb6...e520` | FORMAL_SPEC_OK |
| `GrassmannExterior` | 3 | `f2094daf662b...e7d6` | FORMAL_SPEC_OK |
| `GrossZagierFormula` | 12 | `f7747996088f...109e` | FORMAL_SPEC_OK |
| `GrothendieckEtaleDualityProof` | 2 | `af1455268ab8...bc1b` | FORMAL_SPEC_OK |
| `GrothendieckRiemannRoch` | 5 | `ed132ae0256d...13d4` | FORMAL_SPEC_OK |
| `GroupInvariants` | 2 | `2bfb8879a25e...fae9` | FORMAL_SPEC_OK |
| `HallSolvableSubgroupsProof` | 5 | `bd7c5022459f...e4b5` | FORMAL_SPEC_OK |
| `HardyLittlewoodCircleMethod` | 8 | `3f3712d54887...391f` | FORMAL_SPEC_OK |
| `HilbertNullstellensatzProof` | 1 | `890362d1bb45...9bf5` | FORMAL_SPEC_OK |
| `HodgeConjectureCycles` | 11 | `d4241e66f09e...5a38` | FORMAL_SPEC_OK |
| `HodgeIndexCore` | 2 | `0205e3f0de0e...47cf` | FORMAL_SPEC_OK |
| `HodgeStarDuality` | 3 | `9a9cd7e9cb70...8925` | FORMAL_SPEC_OK |
| `IwasawaMainConjecture` | 6 | `e58312dc9282...15ab` | FORMAL_SPEC_OK |
| `JordanHolderTheoremProof` | 3 | `8566a29a850f...00c3` | FORMAL_SPEC_OK |
| `KKSFormInvariance` | 4 | `bfb188cac93f...6ded` | FORMAL_SPEC_OK |
| `KhareWintenbergerLifting` | 8 | `93f20b6887c6...622f` | FORMAL_SPEC_OK |
| `KillingForm` | 3 | `8f8e26a61730...6df1` | FORMAL_SPEC_OK |
| `KodairaVanishing` | 8 | `4e80a2ef3cfc...3bb6` | FORMAL_SPEC_OK |
| `KrullSchmidtTheoremProof` | 2 | `7a0fa1ad423c...6a1e` | FORMAL_SPEC_OK |
| `KrullsIntersectionTheoremProof` | 3 | `6c33a0007b8c...641b` | FORMAL_SPEC_OK |
| `KunnethFormulaProof` | 4 | `b3d11a1358d0...0f24` | FORMAL_SPEC_OK |
| `LanglandsTunnellBaseChange` | 8 | `acfe3ee48254...9f17` | FORMAL_SPEC_OK |
| `LeechSpherePackingProof` | 2 | `577734d2d10d...92ad` | FORMAL_SPEC_OK |
| `LieAlgebraInvariants` | 2 | `915bb5eeb4f2...5fa0` | FORMAL_SPEC_OK |
| `LieDerivation` | 2 | `ce0310ef6c27...a987` | FORMAL_SPEC_OK |
| `LieJacobiBCH` | 3 | `23c6d1ba6a27...b16e` | FORMAL_SPEC_OK |
| `LieRollingCacheStability` | 8 | `39de7187189d...2fac` | FORMAL_SPEC_OK |
| `MarsdenWeinsteinReduction` | 7 | `b7a66b56f1e5...c972` | FORMAL_SPEC_OK |
| `MaschkeSemisimplicityProof` | 4 | `653bb91f345f...6b44` | FORMAL_SPEC_OK |
| `MatryoshkaPolytopeProof` | 3 | `2ed514069ac0...6d13` | FORMAL_SPEC_OK |
| `MazurTorsionTheorem` | 12 | `c51b49cb7da4...2a45` | FORMAL_SPEC_OK |
| `MilnorWittHomotopy` | 8 | `c79773bb3248...bc1a` | FORMAL_SPEC_OK |
| `ModularSymbolsManin` | 9 | `eb8aa3cbad97...23bd` | FORMAL_SPEC_OK |
| `MotivicAdamsNovikov` | 8 | `dbe7beaf9ba1...cc50` | FORMAL_SPEC_OK |
| `MotivicAffineGrassmannianSatakeProof` | 3 | `ccca4be985a3...951f` | FORMAL_SPEC_OK |
| `MotivicAnabelianGeometryProof` | 2 | `a249d290b14b...b411` | FORMAL_SPEC_OK |
| `MotivicArthurSelbergProof` | 2 | `9559014fce2b...0224` | FORMAL_SPEC_OK |
| `MotivicBP` | 8 | `f8b6aaba9007...192f` | FORMAL_SPEC_OK |
| `MotivicBeyondEndoscopyProof` | 3 | `31edb74646ea...2e0e` | FORMAL_SPEC_OK |
| `MotivicBirchSwinnertonDyerProof` | 3 | `41163eaa25af...916b` | FORMAL_SPEC_OK |
| `MotivicBorcherdsSuperalgebraProof` | 1 | `32dbef06e790...d9df` | FORMAL_SPEC_OK |
| `MotivicCategoricalLanglandsGaitsgoryProof` | 2 | `6c642576ff5c...116d` | FORMAL_SPEC_OK |
| `MotivicChiralHomologyBeilinsonDrinfeldProof` | 1 | `1655c2b59a4c...a923` | FORMAL_SPEC_OK |
| `MotivicColmezTateConjectureProof` | 3 | `aabb2ebd05c1...ce64` | FORMAL_SPEC_OK |
| `MotivicCondensedMathematicsProof` | 2 | `137f1808bef0...b875` | FORMAL_SPEC_OK |
| `MotivicGoerssHopkins` | 8 | `a005b2aa4d91...b132` | FORMAL_SPEC_OK |
| `MotivicGrossHopkins` | 8 | `29452bd760dc...56b9` | FORMAL_SPEC_OK |
| `MotivicLubinTate` | 8 | `b99c890f0087...8756` | FORMAL_SPEC_OK |
| `MotivicNilpotence` | 8 | `9aad9e6e3599...f26c` | FORMAL_SPEC_OK |
| `MotivicSmashProduct` | 8 | `dc0821e2208f...4716` | FORMAL_SPEC_OK |
| `MotivicTMF` | 8 | `870c8f4ffa02...19f8` | FORMAL_SPEC_OK |
| `NakayamasLemmaProof` | 1 | `240bd38d08f9...38c4` | FORMAL_SPEC_OK |
| `NoetherSymplecticConservation` | 4 | `3fdc37b141a0...6eb0` | FORMAL_SPEC_OK |
| `NormResidueIsomorphism` | 10 | `2187ef6f75fa...6f07` | FORMAL_SPEC_OK |
| `OrthogonalProjector` | 2 | `8e696f00df96...ffc6` | FORMAL_SPEC_OK |
| `PadeExponential` | 1 | `981c604d06d2...cd73` | FORMAL_SPEC_OK |
| `PoincareDualityProof` | 3 | `68ae1758ae54...e938` | FORMAL_SPEC_OK |
| `PoissonBracketJacobi` | 3 | `18950e0f58da...1229` | FORMAL_SPEC_OK |
| `PolytopeSparsity` | 8 | `fbfc2b6bf68c...319a` | FORMAL_SPEC_OK |
| `QuillenLichtenbaum` | 9 | `b1d8ca302761...f780` | FORMAL_SPEC_OK |
| `RostInvariant` | 8 | `977d18e03ad1...1ec7` | FORMAL_SPEC_OK |
| `SatoTateEquidistribution` | 10 | `83fafbe20c5f...4901` | FORMAL_SPEC_OK |
| `SchursLemmaProof` | 4 | `ddf4903c93ad...409a` | FORMAL_SPEC_OK |
| `SelmerShafarevich` | 6 | `6be0288a909f...0bee` | FORMAL_SPEC_OK |
| `SerreDuality` | 6 | `7f7d8e2a203e...ffac` | FORMAL_SPEC_OK |
| `SerreModularityConjecture` | 6 | `64799f9fcffa...ee05` | FORMAL_SPEC_OK |
| `SerresCriterionNormalityProof` | 4 | `91d696556638...15d3` | FORMAL_SPEC_OK |
| `SolvableLieGroup` | 1 | `cd67105a65fd...24b9` | FORMAL_SPEC_OK |
| `SpectralSymmetric` | 2 | `a8dbcbc9b7a2...8d63` | FORMAL_SPEC_OK |
| `SpinningManifoldConservation` | 5 | `e6d9d548ee44...ff5e` | FORMAL_SPEC_OK |
| `StandardConjecturesGrothendieck` | 11 | `4dd3b44df1ae...b864` | FORMAL_SPEC_OK |
| `SuslinHomology` | 8 | `44f321a86fe5...4ee2` | FORMAL_SPEC_OK |
| `SymplecticBilinear` | 3 | `f79b5fbb0fa5...865f` | FORMAL_SPEC_OK |
| `SymplecticGeodesicProof` | 2 | `1ee3d921a496...260a` | FORMAL_SPEC_OK |
| `SymplecticGradientCommutation` | 3 | `13b7d3e0a35e...e508` | FORMAL_SPEC_OK |
| `SymplecticInvariance` | 2 | `0c8689cb4a54...b62c` | FORMAL_SPEC_OK |
| `TateBilinearPairing` | 7 | `b1d5dc9ab01d...5eec` | FORMAL_SPEC_OK |
| `TateConjectureEtale` | 11 | `58706a20d7b9...72b1` | FORMAL_SPEC_OK |
| `TateLocalDuality` | 6 | `3a12e1b92057...bfda` | FORMAL_SPEC_OK |
| `TaylorWilesPatchingSystem` | 8 | `aecfc96c9d89...8533` | FORMAL_SPEC_OK |
| `TraceIdempotent` | 2 | `94e9fa022a1c...41e8` | FORMAL_SPEC_OK |
| `TrialityInvarianceProof` | 3 | `ff2066136b67...01ae` | FORMAL_SPEC_OK |
| `UltrametricStrongTriangle` | 4 | `98659778d97a...27a0` | FORMAL_SPEC_OK |
| `UnbiasedQuantizationProof` | 4 | `a10374d4aa8c...1eeb` | FORMAL_SPEC_OK |
| `VoevodskyMotivicCohomology` | 10 | `aa8783d28343...bba0` | FORMAL_SPEC_OK |
| `WedderburnArtinTheoremProof` | 3 | `d4360d1e1971...02e6` | FORMAL_SPEC_OK |
| `WeilIIMixedWeights` | 10 | `83e3436fc525...d5f3` | FORMAL_SPEC_OK |
| `WeilReciprocity` | 5 | `fffce804b704...a401` | FORMAL_SPEC_OK |
| `YangMillsCurvature` | 2 | `a51783724afb...24bc` | FORMAL_SPEC_OK |
| `YoshidaSymplecticConservation` | 3 | `64e2e39500d5...389d` | FORMAL_SPEC_OK |
| `ZariskiMainTheoremProof` | 2 | `74d68e424b09...c8ea` | FORMAL_SPEC_OK |
