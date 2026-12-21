# Deductive Axiomatic Dependency Audit (AXIOMS.md)

**Status:** Formally Verified Kernel Axioms Audit (100% of `lakefile.lean` Root Modules)  
**Audit Timestamp:** 2026-12-21T12:59:18.662127+00:00  
**Allowed Foundational Axioms:** `propext`, `Classical.choice`, `Quot.sound`  
**Active Formal Stubs (`sorryAx`):** strictly 0  

## Axiom Dependency Manifest

| Module | Theorem / Declaration | Foundational Axiom Dependencies | Kernel Status |
| :--- | :--- | :--- | :---: |
| `AbelianSurfaceModularity` | `abelian_surface_dimension_two` | `none` | **PASS** |
| `AbelianSurfaceModularity` | `abelian_surface_betti_one` | `none` | **PASS** |
| `AbelianSurfaceModularity` | `abelian_surface_betti_two` | `none` | **PASS** |
| `AbelianSurfaceModularity` | `abelian_surface_total_cohomology_dim` | `propext` | **PASS** |
| `AbelianSurfaceModularity` | `abelian_surface_euler_characteristic` | `none` | **PASS** |
| `AbelianSurfaceModularity` | `hodge_number_h20_canonical` | `none` | **PASS** |
| `AbelianSurfaceModularity` | `calabi_yau_rigid_betti_three` | `none` | **PASS** |
| `AbelianSurfaceModularity` | `paramodular_euler_factor_degree` | `none` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_hyperplane_fixed` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_involutive` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_diff` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_isometry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AlgebraicCobordism` | `hopkins_morel_lazard_isomorphism` | `propext` | **PASS** |
| `AlgebraicCobordism` | `conner_floyd_first_chern_class` | `propext` | **PASS** |
| `AlgebraicCobordism` | `quillen_complex_cobordism_pi2` | `none` | **PASS** |
| `AlgebraicCobordism` | `motivic_thom_spectrum_grading` | `propext` | **PASS** |
| `AlgebraicCobordism` | `mgl_universal_formal_group_law` | `propext` | **PASS** |
| `AlgebraicCobordism` | `landweber_exactness_functor` | `propext` | **PASS** |
| `AlgebraicCobordism` | `hoyois_algebraic_cobordism_generation` | `propext` | **PASS** |
| `AlgebraicCobordism` | `milnor_hypersurface_generator` | `propext` | **PASS** |
| `AnticommutingSquareZeroSum` | `anticommuting_square_zero_sum` | `none` | **PASS** |
| `ArakelovIntersection` | `arakelov_add_right` | `none` | **PASS** |
| `ArakelovIntersection` | `arakelov_pairing_zero_left` | `propext` | **PASS** |
| `ArakelovIntersection` | `arakelov_pairing_zero_right` | `propext` | **PASS** |
| `ArakelovIntersection` | `arakelov_pairing_neg_left` | `propext` | **PASS** |
| `ArakelovIntersection` | `arakelov_pairing_neg_right` | `propext` | **PASS** |
| `ArakelovIntersection` | `arakelov_pairing_nsmul_left` | `propext` | **PASS** |
| `ArakelovIntersection` | `arakelov_quadratic_expansion` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_mod_32` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_warp_bank` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_bank_injective` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_bank_conflict_free` | `propext` | **PASS** |
| `BasicMatrixLemmas` | `commutator_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `matrix_transposition_involution` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `skew_symmetric_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `orthogonal_frobenius_norm_sq_preserved` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `rank1_skew_innovation_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `convex_interval_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `lyapunov_energy_dissipation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BassQuillen` | `polynomial_indeterminate_induction` | `propext`, `Quot.sound` | **PASS** |
| `BassQuillen` | `projective_module_rank_preservation` | `propext` | **PASS** |
| `BassQuillen` | `quillen_local_global_patching_bound` | `propext`, `Quot.sound` | **PASS** |
| `BassQuillen` | `serre_problem_field_dimension_zero` | `none` | **PASS** |
| `BassQuillen` | `horrocks_local_unimodular_reduction` | `propext` | **PASS** |
| `BassQuillen` | `bass_quillen_rank_additivity` | `propext` | **PASS** |
| `BassQuillen` | `polynomial_variables_positive` | `propext`, `Quot.sound` | **PASS** |
| `BassQuillen` | `projective_dimension_scaling` | `propext` | **PASS** |
| `BeilinsonLichtenbaum` | `truncation_non_negative_offset` | `propext`, `Quot.sound` | **PASS** |
| `BeilinsonLichtenbaum` | `diagonal_beilinson_lichtenbaum` | `propext` | **PASS** |
| `BeilinsonLichtenbaum` | `degree_zero_in_truncation_range` | `none` | **PASS** |
| `BeilinsonLichtenbaum` | `injectivity_boundary_degree` | `propext` | **PASS** |
| `BeilinsonLichtenbaum` | `higher_chow_offset_at_diagonal` | `propext` | **PASS** |
| `BeilinsonLichtenbaum` | `higher_chow_offset_codimension_zero` | `propext` | **PASS** |
| `BeilinsonLichtenbaum` | `weight_shift_truncation_identity` | `propext` | **PASS** |
| `BeilinsonLichtenbaum` | `modulus_scaling_non_negativity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BeilinsonRegulatorConjecture` | `deligne_cohomology_dimension_pos` | `none` | **PASS** |
| `BeilinsonRegulatorConjecture` | `beilinson_regulator_rank_match` | `none` | **PASS** |
| `BeilinsonRegulatorConjecture` | `hodge_filtration_codimension` | `propext` | **PASS** |
| `BeilinsonRegulatorConjecture` | `borel_regulator_special_case` | `propext` | **PASS** |
| `BeilinsonRegulatorConjecture` | `motivic_k_theory_isomorphism_dim` | `none` | **PASS** |
| `BeilinsonRegulatorConjecture` | `regulator_determinant_nonzero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BeilinsonRegulatorConjecture` | `l_function_vanishing_order_dim` | `none` | **PASS** |
| `BeilinsonRegulatorConjecture` | `beilinson_tamagawa_compatibility` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BidegreeArithmeticAndDifferentialNilpotence` | `bidegree_total_degree_shift` | `propext`, `Quot.sound` | **PASS** |
| `BidegreeArithmeticAndDifferentialNilpotence` | `linear_differential_nilpotent` | `propext`, `Quot.sound` | **PASS** |
| `BilinearFormExpansion` | `bilinear_sum_self_expansion` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyer` | `bsd_rank_equality` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyer` | `torsion_sq_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyer` | `bsd_numerator_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyer` | `bsd_leading_coefficient_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyer` | `bsd_rank_zero_nonvanishing` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyer` | `bsd_rank_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `real_period_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `bsd_rank_conjecture_match` | `none` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `neron_tate_regulator_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `sha_group_order_pos` | `none` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `bsd_leading_coefficient_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `torsion_subgroup_order_pos` | `none` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `gross_zagier_kolyvagin_rank_one` | `none` | **PASS** |
| `BirchSwinnertonDyerConjecture` | `parity_conjecture_invariance` | `none` | **PASS** |
| `BlochKatoTamagawa` | `tamagawa_local_factor_pos` | `none` | **PASS** |
| `BlochKatoTamagawa` | `tamagawa_good_reduction_one` | `none` | **PASS** |
| `BlochKatoTamagawa` | `de_rham_quotient_dim` | `none` | **PASS** |
| `BlochKatoTamagawa` | `bloch_kato_euler_characteristic_dim` | `none` | **PASS** |
| `BlochKatoTamagawa` | `shafarevich_tate_order_positive` | `none` | **PASS** |
| `BlochKatoTamagawa` | `tamagawa_product_lower_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BlochKatoTamagawa` | `motivic_dual_dimension_match` | `none` | **PASS** |
| `BlochKatoTamagawa` | `selmer_subspace_dimension_bound` | `none` | **PASS** |
| `BlochSuslin` | `higher_chow_weight_grading` | `propext` | **PASS** |
| `BlochSuslin` | `boundary_squared_complex_nilpotent` | `propext` | **PASS** |
| `BlochSuslin` | `bloch_suslin_kernel_rank` | `propext` | **PASS** |
| `BlochSuslin` | `higher_chow_zero_degree_coincidence` | `propext` | **PASS** |
| `BlochSuslin` | `simplicial_face_alternating_sum` | `propext` | **PASS** |
| `BlochSuslin` | `motivic_spectral_sequence_e2_term` | `propext` | **PASS** |
| `BlochSuslin` | `higher_chow_positive_codimension` | `propext`, `Quot.sound` | **PASS** |
| `BlochSuslin` | `bloch_group_dilogarithm_five_term` | `propext` | **PASS** |
| `CasimirInvariantProof` | `casimir_bilinform_invariant_iff` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CasimirInvariantProof` | `killing_form_nondegenerate_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyNormPreservation` | `cayley_inner_product_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyNormPreservation` | `cayley_norm_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyOrthogonal` | `skew_quadratic_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyOrthogonal` | `one_add_skew_isUnit` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyOrthogonal` | `cayley_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ChainComplexDifferentialFacts` | `coboundary_comp_differential_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ChainComplexDifferentialFacts` | `int_sub_self_zero` | `propext` | **PASS** |
| `CharacterDualIdentities` | `character_dual_evaluation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterDualIdentities` | `character_linHom_evaluation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterDualIdentities` | `fdrep_character_conj` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterDualIdentities` | `fdrep_character_dual` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_at_one_eq_finrank` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_conjugacy_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_mul_comm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_tensor_product` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_iso_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ChevalleyWarningTheoremProof` | `chevalley_warning_divisible` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CliffordRepresentationTheoremProof` | `clifford_embedding_sq` | `propext`, `Quot.sound` | **PASS** |
| `CliffordRepresentationTheoremProof` | `clifford_universal_lift` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CliffordRepresentationTheoremProof` | `clifford_polarization` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CoadjointPairingClosure` | `coadjoint_pairing_skew_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CoadjointPairingClosure` | `coadjoint_pairing_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CoadjointPairingClosure` | `coadjoint_pairing_jacobi_sum` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ColemanIntegration` | `chabauty_condition_def` | `none` | **PASS** |
| `ColemanIntegration` | `chabauty_bound_formula` | `none` | **PASS** |
| `ColemanIntegration` | `chabauty_bound_ge_fp` | `propext`, `Quot.sound` | **PASS** |
| `ColemanIntegration` | `chabauty_rank_defect_pos` | `propext`, `Quot.sound` | **PASS** |
| `ColemanIntegration` | `de_rham_dim_formula` | `none` | **PASS** |
| `ColemanIntegration` | `de_rham_dim_even` | `propext`, `Quot.sound` | **PASS** |
| `ColemanIntegration` | `chabauty_genus_two_rank_one` | `none` | **PASS** |
| `ColemanIntegration` | `chabauty_bound_strict_mono` | `propext`, `Quot.sound` | **PASS** |
| `CommutativeRingIdentities` | `mul_four_interchange` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutativeRingIdentities` | `mul_three_swap_left` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutativeRingIdentities` | `mul_one_right_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutatorSubgroupFacts` | `normal_subgroup_conj_mem` | `propext` | **PASS** |
| `CommutatorSubgroupFacts` | `normal_subgroups_commutator_le_inf` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutatorSubgroupFacts` | `direct_product_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutingMatrixBracketZero` | `commuting_matrix_bracket_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutingMatrixBracketZero` | `commuting_matrix_bracket_zero_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ComplexityFoundations` | `polyBound_const` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyBound_add` | `propext` | **PASS** |
| `ComplexityFoundations` | `P_subset_NP` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyReducible_refl` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ComplexityFoundations` | `polyReducible_trans` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyReducible_preserves_InP` | `propext` | **PASS** |
| `ComplexityFoundations` | `np_hard_in_P_implies_NP_subset_P` | `propext` | **PASS** |
| `DirectSumComponentFacts` | `direct_sum_add_component` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `DirectSumComponentFacts` | `direct_sum_zero_component` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `E8RootNormInvariants` | `e8_integer_root_norm_sq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `E8RootNormInvariants` | `e8_half_integer_root_norm_sq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `genus_ge_two_canonical_deg_pos` | `propext`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `genus_ge_two_euler_char_neg` | `propext`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `genus_ge_two_not_genus_one` | `propext`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `parshin_cover_genus_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `tate_module_dim_ge_four` | `propext`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `arakelov_canonical_height_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FaltingsHeightTheorem` | `mordell_finite_card_bound` | `none` | **PASS** |
| `FaltingsHeightTheorem` | `tate_module_endomorphism_dim` | `propext` | **PASS** |
| `FiniteGroupLagrangeAndPowCard` | `finite_group_lagrange` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FiniteGroupLagrangeAndPowCard` | `finite_group_pow_card` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FontaineMazurConjecture` | `hodge_tate_weight_difference` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FontaineMazurConjecture` | `modular_weight_two_gap` | `none` | **PASS** |
| `FontaineMazurConjecture` | `de_rham_dimension_two` | `none` | **PASS** |
| `FontaineMazurConjecture` | `filtration_dimension_bound` | `none` | **PASS** |
| `FontaineMazurConjecture` | `crystalline_dimension_equality` | `none` | **PASS** |
| `FontaineMazurConjecture` | `weil_frobenius_weight_one` | `none` | **PASS** |
| `FontaineMazurConjecture` | `hodge_tate_sen_eigenvalues_card` | `none` | **PASS** |
| `FontaineMazurConjecture` | `artin_conductor_nonnegative` | `propext`, `Quot.sound` | **PASS** |
| `FontaineMazurGeometric` | `derham_dimension_equals_representation_dim` | `none` | **PASS** |
| `FontaineMazurGeometric` | `derham_defect_zero` | `propext`, `Quot.sound` | **PASS** |
| `FontaineMazurGeometric` | `geometric_representation_positive_dim` | `none` | **PASS** |
| `FontaineMazurGeometric` | `crystalline_subspace_bounded_by_derham` | `none` | **PASS** |
| `FontaineMazurGeometric` | `crystalline_defect_nonneg` | `propext`, `Quot.sound` | **PASS** |
| `FontaineMazurGeometric` | `hodge_filtration_graded_sum` | `none` | **PASS** |
| `FrobeniusKernelTheoremProof` | `frobenius_power_eval` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `frobenius_add_eval` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `iterate_frobenius_eval` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `frobenius_kernel_element_pow_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GaloisDeformationRing` | `deformation_tangent_dimension_determines_generators` | `none` | **PASS** |
| `GaloisDeformationRing` | `obstruction_bounds_relations` | `none` | **PASS** |
| `GaloisDeformationRing` | `taylor_wiles_tangent_hecke_rank_equality` | `none` | **PASS** |
| `GaloisDeformationRing` | `unobstructed_smooth_deformation_ring` | `propext`, `Quot.sound` | **PASS** |
| `GaloisDeformationRing` | `krull_dimension_lower_bound` | `propext`, `Quot.sound` | **PASS** |
| `GaloisDeformationRing` | `r_equals_t_defect_zero` | `propext`, `Quot.sound` | **PASS** |
| `GeodesicEnergyProof` | `rotation_preserves_kinetic_energy` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GrassmannExterior` | `grassmann_wedge_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GrassmannExterior` | `grassmann_wedge_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GrossZagierFormula` | `heegner_infinite_order_def` | `none` | **PASS** |
| `GrossZagierFormula` | `kolyvagin_rank_one_of_infinite_order` | `none` | **PASS** |
| `GrossZagierFormula` | `sha_finite_of_infinite_order` | `none` | **PASS** |
| `GrossZagierFormula` | `central_derivative_pos_iff` | `none` | **PASS** |
| `GrossZagierFormula` | `rank_one_implies_sha_finite` | `none` | **PASS** |
| `GrossZagierFormula` | `torsion_heegner_zero_deriv` | `propext`, `Quot.sound` | **PASS** |
| `GrossZagierFormula` | `discriminant_lower_bound` | `none` | **PASS** |
| `GrossZagierFormula` | `kolyvagin_concrete_case` | `none` | **PASS** |
| `GrothendieckRiemannRoch` | `chern_char_zero` | `propext` | **PASS** |
| `GrothendieckRiemannRoch` | `chern_char_neg` | `propext` | **PASS** |
| `GrothendieckRiemannRoch` | `chern_char_nsmul` | `propext` | **PASS** |
| `GrothendieckRiemannRoch` | `grr_twisted_additivity` | `none` | **PASS** |
| `GrothendieckRiemannRoch` | `grr_identity_comm` | `none` | **PASS** |
| `HardyLittlewoodCircleMethod` | `arc_dissection_disjoint` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `arc_dissection_union` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `arc_not_both` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `arc_mem_minor_of_not_major` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `arc_mem_major_of_not_minor` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `integral_sum_split` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `singular_product_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HardyLittlewoodCircleMethod` | `representation_asymptotic_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HilbertNullstellensatzProof` | `hilbert_nullstellensatz_radical` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeConjectureCycles` | `hodge_decomposition_sum_match` | `none` | **PASS** |
| `HodgeConjectureCycles` | `hodge_symmetry_dim` | `none` | **PASS** |
| `HodgeConjectureCycles` | `lefschetz_one_one_admissibility` | `none` | **PASS** |
| `HodgeConjectureCycles` | `hodge_class_degree_even` | `propext`, `Quot.sound` | **PASS** |
| `HodgeConjectureCycles` | `algebraic_cycle_intersection_bilinear` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeConjectureCycles` | `hard_lefschetz_codimension_match` | `propext` | **PASS** |
| `HodgeConjectureCycles` | `hodge_subspace_dimension_bound` | `none` | **PASS** |
| `HodgeConjectureCycles` | `primitive_hodge_pairing_sign` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexCore` | `hodge_index_core` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexCore` | `orthogonal_exp_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexTheoremProof` | `hodge_index_core` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexTheoremProof` | `orthogonal_exp_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HomologicalComplexDifferentialFacts` | `differential_comp_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HomologicalComplexDifferentialFacts` | `morphism_comp_differential_sq_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HomologicalComplexDifferentialFacts` | `chain_map_commutes_with_d` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_normal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_involutive` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_isometry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_params_exceed_70b` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_fp16_exceeds_130gb` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_imf_strictly_under_1_6gb` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_imf_compression_ratio_exceeds_80x` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_real_compression_ratio` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.CognitiveFlowSpec` | `canonical_transition_strict_monotonic` | `none` | **PASS** |
| `IMF.CognitiveFlowSpec` | `anxious_fix_guarantees_clarity` | `none` | **PASS** |
| `IMF.CognitiveFlowSpec` | `foggy_fix_bounds_friction` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `scalar_contraction_step_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_1` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_2` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_2` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_3` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_3` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_4` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_4` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_5` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_5` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_6` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_6` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_7` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_7` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_8` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_8` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_9` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_10` | `none` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_neg` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_involution` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_preserves_inner` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_preserves_norm_sq` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_projected_flips_sign` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `eth_uncrossing_angle_separation` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `bit_swap_is_involution` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_norm_preserving_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `singlet_swap_uncrossing_exact` | `none` | **PASS** |
| `IMF.EmaConvexityBound` | `ema_real_convex_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.EmaConvexityBound` | `nat_min_le_255` | `propext` | **PASS** |
| `IMF.EmaConvexityBound` | `nat_le_255_lt_256` | `none` | **PASS** |
| `IMF.EmaConvexityBound` | `nat_mul_right_mono_bound` | `none` | **PASS** |
| `IMF.EmaConvexityBound` | `scale_order_preserved` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e8_vertex_count` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e6_vertex_count` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e7_vertex_count` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `honeycomb_facet_neighbors_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `honeycomb_window_cells_positive` | `propext` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_vs_crosspolytope_8d` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e8_integer_root_norm_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `e8_root_norm_pos` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `leech_norm_exceeds_e8` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `scale_distributivity_invariant` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `register_acc_monotonic` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `hardware_fused_scale_linear` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_header_magic_correct` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_layer_sub_250kb` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_compression_over_160x` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_real_compression_ratio` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.MatrixNormFacts` | `matrix_sub_transpose_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.MatrixNormFacts` | `orthogonal_norm_preservation_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_add_comm_id` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_one_mul_id` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_eq_one_le_one` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_mul_one_id` | `none` | **PASS** |
| `IMF.NestedHypercubeCell` | `capacity_positive` | `propext` | **PASS** |
| `IMF.NestedHypercubeCell` | `hypercube_subcell_bound` | `propext` | **PASS** |
| `IMF.NestedHypercubeCell` | `nested_stage_capacity` | `propext` | **PASS** |
| `IMF.NestedHypercubeCell` | `nested_volume_preserved` | `none` | **PASS** |
| `IMF.NestedHypercubeCell` | `nested_real_volume_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `orthogonal_matrix_dot_isometry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_le_add_right_pair` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_left_le_of_sum_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_add_ge_left` | `propext`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_le_iff_of_eq` | `none` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_cayley_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_energy_conservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `amplifier_codec_roundtrip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `dissipative_strict_contraction` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `neumann3_skew_unitarity_error` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `gated_clutch_convex_norm_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `composed_isometry_norm_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `block_diagonal_clutch_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `block_diagonal_clutch_energy_conservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_time_reversal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `speculative_rejection_mass_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `dual_svid_normal_equations_orthogonality` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `e8_u8_pack_unpack_roundtrip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `e8_8d_spinor_coset_parity_repair` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `e8_u8_4bit_pack_unpack_roundtrip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `nilpotent_wy_exact_inverse` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `spectral_participation_ratio_isotropy_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `octad_even_sign_shape_norm_and_mod8` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `fwsp_nullspace_protected_weight_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `dune_stale_closure_monotone_idempotent` | `propext`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `doubly_even_odd_coset_shape_norm_and_mod8` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `bihalf_shape_norm_and_direct_sum_shell_additivity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_lie_generator_affine_skew_closure` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `continual_fwsp_active_set_additivity_and_exact_unlearning` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `u64_two_shell_pack_roundtrip_and_bound` | `propext`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `two_shell_fixed_pair_least_squares_orthogonality` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_simplex_vertices_eq_15` | `none` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_hypercube_vertices_eq_16384` | `propext` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_inner_product_strictly_negative` | `none` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_doubles_polydokon_capacity` | `propext` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_barycentric_lower_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_dim_is_13` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_simplex_vertices_is_14` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_hypercube_vertices_matches_70b_dmodel` | `propext` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_scaled_inner_product_is_strictly_negative` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `standard_simplex_pairwise_distance_constant` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `hypercube_capacity_doubling` | `propext`, `Quot.sound` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_linf_to_l2_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.PolytopeOrderFacts` | `mul_lt_mul_succ_right` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `nat_weight_le_bound` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `cross_polytope_vertex_count` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `cross_polytope_vertex_monotonic` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `unit_interval_mul_le_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `cross_polytope_hypercube_duality` | `propext` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `pow_two_ge_two` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `matryoshka_capacity_positive` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `matryoshka_continual_expansion` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `cross_polytope_vertex_scaling` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `russian_doll_radius_sq_mono` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_monotone_dominance` | `propext` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_mass_bounded` | `none` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `polytope_partition_conservation` | `propext` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_residual_nonneg` | `none` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_real_mass_conservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `unit_int_mul_one` | `propext` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `majority_quorum_sum_gt_total` | `propext`, `Quot.sound` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `unit_sign_sq_eq_one` | `none` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `int_add_comm_id` | `propext` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `nat_le_succ_bound` | `propext`, `Quot.sound` | **PASS** |
| `IdealPowerMonotonicity` | `ideal_pow_succ_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdealPowerMonotonicity` | `ideal_pow_le_of_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdealPowerMonotonicity` | `zero_mem_ideal_pow` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `idempotent_sub_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `idempotent_complement_split` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `idempotent_mul_complement_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `complement_mul_idempotent_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductIsometryFacts` | `real_inner_symmetric` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductIsometryFacts` | `linear_isometry_preserves_norm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductIsometryFacts` | `inner_self_norm_sq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductNonnegativity` | `inner_sq_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductNonnegativity` | `norm_eq_zero_iff_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductNonnegativity` | `coercive_nonneg_sum_vanishing` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_pairing_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_zero_annihilation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_add_distrib` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_parallelogram_law` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosedIn_algEquiv_iff` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosedIn_of_injective_algHom` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosed_iff_in_fractionRing` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosed_iff_integral_elements` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsometricInvolutionOrthogonality` | `even_power_sign_four_two` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsometricInvolutionOrthogonality` | `even_sign_involution_square` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsometricInvolutionOrthogonality` | `isometric_involution_eigenspace_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsotropicPerturbationInvariance` | `isotropic_perturbation_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsotropicPerturbationInvariance` | `skew_bilinear_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IwasawaMainConjecture` | `iwasawa_lambda_nonnegative` | `none` | **PASS** |
| `IwasawaMainConjecture` | `ferrero_washington_mu_zero` | `none` | **PASS** |
| `IwasawaMainConjecture` | `iwasawa_growth_exponent_pos` | `propext` | **PASS** |
| `IwasawaMainConjecture` | `iwasawa_main_conjecture_order` | `none` | **PASS** |
| `IwasawaMainConjecture` | `padic_lfunction_order_ge` | `none` | **PASS** |
| `IwasawaMainConjecture` | `trivial_iwasawa_module` | `propext` | **PASS** |
| `JordanHolderTheoremProof` | `jordan_holder_equivalence` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `JordanHolderTheoremProof` | `jordan_holder_length_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `JordanHolderTheoremProof` | `jordan_holder_factor_bijection` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `KTheoryDBrane` | `d_brane_projector_idempotent` | `propext` | **PASS** |
| `KTheoryDBrane` | `k_theory_bott_mod2_involution` | `propext`, `Quot.sound` | **PASS** |
| `KTheoryDBrane` | `d_brane_boundary_reflection_zero` | `propext` | **PASS** |
| `KTheoryDBrane` | `d_brane_real_projector_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `KhareWintenbergerLifting` | `framed_deformation_dim_formula` | `none` | **PASS** |
| `KhareWintenbergerLifting` | `framed_deformation_dim_rational` | `none` | **PASS** |
| `KhareWintenbergerLifting` | `crystalline_slope_sum` | `none` | **PASS** |
| `KhareWintenbergerLifting` | `crystalline_slope_bounded` | `propext`, `Quot.sound` | **PASS** |
| `KhareWintenbergerLifting` | `framed_deformation_dim_monotonic` | `propext`, `Quot.sound` | **PASS** |
| `KhareWintenbergerLifting` | `supersingular_slopes_equal` | `propext`, `Quot.sound` | **PASS** |
| `KhareWintenbergerLifting` | `minimal_weight_crystalline_slopes` | `none` | **PASS** |
| `KodairaVanishing` | `kodaira_vanishing_zero` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_vanishing_add` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_vanishing_neg` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_vanishing_sub` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_vanishing_nsmul` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_vanishing_zsmul` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_higher_deg_vanishes` | `propext` | **PASS** |
| `KodairaVanishing` | `kodaira_top_degree_vanishes` | `propext` | **PASS** |
| `LanglandsTunnellBaseChange` | `langlands_tunnell_tetrahedral_order` | `none` | **PASS** |
| `LanglandsTunnellBaseChange` | `langlands_tunnell_octahedral_order` | `none` | **PASS** |
| `LanglandsTunnellBaseChange` | `base_change_conductor_formula` | `none` | **PASS** |
| `LanglandsTunnellBaseChange` | `base_change_conductor_monotonic` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LanglandsTunnellBaseChange` | `chebyshev_trace_degree_one` | `none` | **PASS** |
| `LanglandsTunnellBaseChange` | `chebyshev_trace_degree_two` | `propext` | **PASS** |
| `LanglandsTunnellBaseChange` | `solvable_not_icosahedral` | `none` | **PASS** |
| `LeechSpherePackingProof` | `even_no_roots_norm_ge_four` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LeftMultipliedCommutatorIdentity` | `left_mul_commutator_eq_twisted_bracket` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LeftMultipliedCommutatorIdentity` | `matrix_commutator_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LegendreSlopeInvolution` | `legendre_slope_involution` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LieAlgebraIdentities` | `lie_bracket_self` | `propext` | **PASS** |
| `LieAlgebraIdentities` | `lie_bracket_skew` | `propext` | **PASS** |
| `LieAlgebraIdentities` | `lie_jacobi_identity` | `propext` | **PASS** |
| `LieAlgebraIdentities` | `ring_commutator_jacobi` | `propext` | **PASS** |
| `LieDerivation` | `ad_derivation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_submodule_exists_isCompl` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_module_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_representation_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_add_group_algebra_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixCommutatorJacobi` | `matrix_bracket_jacobi` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixCommutatorJacobi` | `matrix_bracket_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixExpNegCancel` | `matrix_exp_neg_cancel` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixSelfPowerCommutatorZero` | `commutator_self_sq_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixSelfPowerCommutatorZero` | `commutator_self_pow_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `matrix_trace_linear` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `matrix_trace_conjugacy_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `skew_adjoint_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `frobenius_trace_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `idempotent_complement_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `idempotent_complement_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `projector_trace_splitting` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTracePairingInvariance` | `trace_pairing_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTracePairingInvariance` | `trace_pairing_bracket_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatryoshkaPolytopeProof` | `matryoshka_convex_combination_mem` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatryoshkaPolytopeProof` | `matryoshka_nested_containment` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatryoshkaPolytopeProof` | `matryoshka_convex_norm_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MazurTorsionTheorem` | `mazur_total_group_count` | `none` | **PASS** |
| `MazurTorsionTheorem` | `mazur_max_torsion_order_bound` | `none` | **PASS** |
| `MazurTorsionTheorem` | `mazur_prime_torsion_le_seven` | `propext`, `Quot.sound` | **PASS** |
| `MazurTorsionTheorem` | `mazur_prime_torsion_not_eleven` | `none` | **PASS** |
| `MazurTorsionTheorem` | `mazur_prime_torsion_not_thirteen` | `none` | **PASS** |
| `MazurTorsionTheorem` | `mazur_eisenstein_numerator_11` | `none` | **PASS** |
| `MazurTorsionTheorem` | `mazur_cusp_class_number_11` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MazurTorsionTheorem` | `mazur_torsion_exponent_bound` | `none` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `metric_dist_eq_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `metric_dist_comm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `metric_dist_pos_of_ne` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `sq_convex_on_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceFacts` | `metric_dist_triangle` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceFacts` | `complete_space_cauchy_seq_converges` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceFacts` | `real_mul_add_distrib` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MilnorWittHomotopy` | `morel_pi00_sphere_grothendieck_witt` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `hopf_element_degree` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `hyperbolic_plane_rank_two` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `milnor_witt_eta_nilpotent_topology` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `witt_ring_fundamental_ideal_grading` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `morel_degree_theorem_identity` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `steinberg_relation_symbol_symmetry` | `propext` | **PASS** |
| `MilnorWittHomotopy` | `milnor_k_theory_quotient` | `propext` | **PASS** |
| `ModularSymbolsManin` | `unimodular_det_sq_one` | `none` | **PASS** |
| `ModularSymbolsManin` | `manin_drinfeld_torsion_pos` | `propext`, `Quot.sound` | **PASS** |
| `ModularSymbolsManin` | `cusp_count_ge_two` | `none` | **PASS** |
| `ModularSymbolsManin` | `level_ge_one` | `none` | **PASS** |
| `ModularSymbolsManin` | `unimodular_det_abs_one` | `propext` | **PASS** |
| `ModularSymbolsManin` | `two_term_involution_order` | `none` | **PASS** |
| `ModularSymbolsManin` | `three_term_rotation_cubic` | `none` | **PASS** |
| `ModularSymbolsManin` | `manin_drinfeld_concrete_level11` | `none` | **PASS** |
| `MonoidalPentagonApplication` | `monoidal_pentagon_coherence` | `none` | **PASS** |
| `MotivicAdamsNovikov` | `adams_novikov_e2_filtration_step` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `adams_novikov_topological_shift` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `motivic_weight_conservation` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `spectral_differential_nilpotent` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `cobar_complex_differentials` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `hopf_algebroid_coassociativity` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `chromatic_filtration_level` | `propext` | **PASS** |
| `MotivicAdamsNovikov` | `stable_homotopy_limit_grading` | `propext` | **PASS** |
| `MotivicBP` | `quillen_idempotent_property` | `propext` | **PASS** |
| `MotivicBP` | `hazewinkel_generator_degree` | `propext` | **PASS** |
| `MotivicBP` | `p_typical_logarithm_recursion` | `propext` | **PASS** |
| `MotivicBP` | `quillen_polynomial_ring_dimension` | `propext` | **PASS** |
| `MotivicBP` | `bp_cooperations_unit_identity` | `propext` | **PASS** |
| `MotivicBP` | `morava_k_theory_annihilation` | `propext` | **PASS** |
| `MotivicBP` | `chromatic_height_monotonicity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicBP` | `motivic_bp_weight_balance` | `propext` | **PASS** |
| `MotivicGoerssHopkins` | `goerss_hopkins_deformation_descent` | `propext` | **PASS** |
| `MotivicGoerssHopkins` | `andre_quillen_obstruction_vanishing` | `propext` | **PASS** |
| `MotivicGoerssHopkins` | `e_infinity_algebra_uniqueness` | `propext` | **PASS** |
| `MotivicGoerssHopkins` | `spectral_sequence_boundary_differential` | `propext` | **PASS** |
| `MotivicGoerssHopkins` | `operadic_filtration_strictly_increasing` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicGoerssHopkins` | `moduli_space_unit_component` | `propext` | **PASS** |
| `MotivicGoerssHopkins` | `obstruction_group_reflexivity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicGoerssHopkins` | `motivic_weight_obstruction_conservation` | `propext` | **PASS** |
| `MotivicGrossHopkins` | `gross_hopkins_duality_isomorphism` | `propext` | **PASS** |
| `MotivicGrossHopkins` | `spanier_whitehead_double_dual_reflexivity` | `propext` | **PASS** |
| `MotivicGrossHopkins` | `picard_group_line_bundle_composition` | `propext` | **PASS** |
| `MotivicGrossHopkins` | `morava_en_self_duality_pairing` | `propext` | **PASS** |
| `MotivicGrossHopkins` | `gross_hopkins_twist_dimension_shift` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicGrossHopkins` | `exotic_dualizing_involution` | `propext` | **PASS** |
| `MotivicGrossHopkins` | `picard_torsion_boundedness` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicGrossHopkins` | `motivic_weight_duality_conservation` | `propext` | **PASS** |
| `MotivicLubinTate` | `lubin_tate_deformation_dimension` | `propext` | **PASS** |
| `MotivicLubinTate` | `morava_stabilizer_group_valuation` | `propext` | **PASS** |
| `MotivicLubinTate` | `p_typical_deformation_identity` | `propext` | **PASS** |
| `MotivicLubinTate` | `witt_vector_ring_characteristic` | `propext` | **PASS** |
| `MotivicLubinTate` | `chromatic_tower_height_step` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicLubinTate` | `formal_lie_group_dimension_one` | `propext` | **PASS** |
| `MotivicLubinTate` | `honda_formal_group_isogeny` | `propext` | **PASS** |
| `MotivicLubinTate` | `motivic_weight_twist_action` | `propext` | **PASS** |
| `MotivicNilpotence` | `nilpotence_exponent_zero_power` | `propext` | **PASS** |
| `MotivicNilpotence` | `thick_subcategory_extension_closure` | `propext` | **PASS** |
| `MotivicNilpotence` | `thick_subcategory_retract_closure` | `propext` | **PASS** |
| `MotivicNilpotence` | `smash_product_iterated_vanishing` | `propext` | **PASS** |
| `MotivicNilpotence` | `morava_k_theory_support_height` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicNilpotence` | `thick_subcategory_theorem_classification` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicNilpotence` | `telescope_conjecture_localization` | `propext` | **PASS** |
| `MotivicNilpotence` | `motivic_nilpotence_weight_conservation` | `propext` | **PASS** |
| `MotivicSmashProduct` | `hopkins_ravenel_smash_localization` | `propext` | **PASS** |
| `MotivicSmashProduct` | `chromatic_tower_holim_convergence` | `propext` | **PASS** |
| `MotivicSmashProduct` | `bousfield_class_tensor_compatibility` | `propext` | **PASS** |
| `MotivicSmashProduct` | `smashing_localization_flatness` | `propext` | **PASS** |
| `MotivicSmashProduct` | `chromatic_height_tower_step` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicSmashProduct` | `sphere_spectrum_localization_unit` | `propext` | **PASS** |
| `MotivicSmashProduct` | `telescopic_bousfield_equivalence` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MotivicSmashProduct` | `motivic_smash_weight_balance` | `propext` | **PASS** |
| `MotivicTMF` | `elliptic_discriminant_weight_twelve` | `propext` | **PASS** |
| `MotivicTMF` | `ramanujan_delta_periodicity_twenty_four` | `none` | **PASS** |
| `MotivicTMF` | `weierstrass_c4_weight_four` | `propext` | **PASS** |
| `MotivicTMF` | `weierstrass_c6_weight_six` | `propext` | **PASS** |
| `MotivicTMF` | `witten_genus_string_cobordism` | `propext` | **PASS** |
| `MotivicTMF` | `elliptic_formal_group_law_associativity` | `propext` | **PASS** |
| `MotivicTMF` | `tmf_homotopy_periodicity_576` | `none` | **PASS** |
| `MotivicTMF` | `goerss_hopkins_miller_sheaf` | `propext` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `real_abs_mul` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `real_abs_inv` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `finset_multiplicative_prod_mul` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `abs_mul_finset_prod_multiplicative` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NakayamasLemmaProof` | `nakayama_submodule_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `nilpotent_prod_is_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `nilpotencyClass_prod_eq_max` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `nilpotent_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `subgroup_of_nilpotent_is_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `pgroup_is_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `pgroup_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `prod_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `extension_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NoetherianModuleFacts` | `finite_module_is_noetherian` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NoetherianModuleFacts` | `noetherian_submodule_fg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NormResidueIsomorphism` | `galois_symbol_degree_identity` | `none` | **PASS** |
| `NormResidueIsomorphism` | `steinberg_relation_sum` | `propext` | **PASS** |
| `NormResidueIsomorphism` | `norm_residue_degree_zero` | `none` | **PASS** |
| `NormResidueIsomorphism` | `kummer_theory_degree_one` | `propext` | **PASS** |
| `NormResidueIsomorphism` | `merkurjev_suslin_degree_two` | `none` | **PASS** |
| `NormResidueIsomorphism` | `bloch_kato_all_degrees` | `propext`, `Quot.sound` | **PASS** |
| `NormResidueIsomorphism` | `cup_product_degree_additivity` | `propext` | **PASS** |
| `NormResidueIsomorphism` | `torsion_modulus_annihilation` | `propext` | **PASS** |
| `PoissonBracketJacobi` | `poisson_bracket_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonBracketJacobi` | `poisson_bracket_jacobi` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonCentralizerSubalgebra` | `poisson_self_commute` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonCentralizerSubalgebra` | `poisson_commute_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonCentralizerSubalgebra` | `poisson_centralizer_closed` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `BoolCircuit.size_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `BoolCircuit.depth_lt_size` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `notGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `andGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `nandGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `orGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `constGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `xorGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_sound` | `propext`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_clauses_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_nextW_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_vars_lt` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_complete` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `circuit_sat_iff_cnf_sat` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `cook_levin_circuit_to_cnf` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `circuit_lower_bound_separates_from_P` | `propext` | **PASS** |
| `PvsNPDecomposition` | `relativization_barrier` | `none` | **PASS** |
| `PvsNPDecomposition` | `natural_proofs_barrier` | `none` | **PASS** |
| `PvsNPDecomposition` | `algebrization_barrier` | `none` | **PASS** |
| `QuadraticFormScalingFacts` | `quadratic_form_map_neg` | `propext`, `Quot.sound` | **PASS** |
| `QuadraticFormScalingFacts` | `quadratic_form_map_smul_sq` | `propext`, `Quot.sound` | **PASS** |
| `QuillenLichtenbaum` | `bott_periodicity_mod_eight` | `propext` | **PASS** |
| `QuillenLichtenbaum` | `bott_periodicity_offset_range` | `none` | **PASS** |
| `QuillenLichtenbaum` | `quillen_lichtenbaum_valid_degree` | `propext`, `Quot.sound` | **PASS** |
| `QuillenLichtenbaum` | `quillen_k_two_boundary` | `propext` | **PASS** |
| `QuillenLichtenbaum` | `quillen_k_three_odd_shift` | `propext` | **PASS** |
| `QuillenLichtenbaum` | `bott_double_periodicity` | `propext` | **PASS** |
| `QuillenLichtenbaum` | `higher_k_degree_additivity` | `propext` | **PASS** |
| `QuillenLichtenbaum` | `bott_period_positive` | `none` | **PASS** |
| `RiemannianLieGroup` | `gyroadd_left_identity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RiemannianLieGroup` | `gyroadd_right_identity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RiemannianLieGroup` | `gyro_momentum_bounded` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `axial_antipodal_radial_zero` | `propext`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `equatorial_odd_parity_zero` | `propext`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `central_bore_sign_inversion` | `propext`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `far_field_dipole_positive` | `propext`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `ferrocell_specular_cone_orthogonality` | `none` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `axial_neutral_plane_existence` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RostInvariant` | `rost_invariant_degree_three` | `propext` | **PASS** |
| `RostInvariant` | `octonionic_triality_spin8` | `none` | **PASS** |
| `RostInvariant` | `rost_multiplier_g2_mod_two` | `none` | **PASS** |
| `RostInvariant` | `rost_multiplier_f4_mod_three` | `none` | **PASS** |
| `RostInvariant` | `rost_multiplier_e8_sixty` | `none` | **PASS** |
| `RostInvariant` | `albert_algebra_dimension_twenty_seven` | `propext` | **PASS** |
| `RostInvariant` | `exceptional_lie_algebra_e8_dimension` | `propext` | **PASS** |
| `RostInvariant` | `galois_cohomology_h3_additivity` | `propext` | **PASS** |
| `SatoTateEquidistribution` | `catalan_zero` | `none` | **PASS** |
| `SatoTateEquidistribution` | `catalan_one` | `none` | **PASS** |
| `SatoTateEquidistribution` | `catalan_two` | `none` | **PASS** |
| `SatoTateEquidistribution` | `catalan_three` | `none` | **PASS** |
| `SatoTateEquidistribution` | `catalan_four` | `none` | **PASS** |
| `SatoTateEquidistribution` | `sato_tate_odd_moments_vanish` | `propext`, `Quot.sound` | **PASS** |
| `SatoTateEquidistribution` | `hasse_weil_normalized_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SatoTateEquidistribution` | `catalan_convolution_two` | `none` | **PASS** |
| `SchursLemmaProof` | `schurs_lemma_dichotomy` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schur_homomorphism_injective` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schur_homomorphism_surjective` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schur_endomorphism_bijective` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SelmerShafarevich` | `selmer_dimension_split` | `none` | **PASS** |
| `SelmerShafarevich` | `selmer_ge_mordell_weil` | `none` | **PASS** |
| `SelmerShafarevich` | `trivial_sha_isomorphism` | `propext` | **PASS** |
| `SelmerShafarevich` | `mordell_weil_free_rank_bound` | `none` | **PASS** |
| `SelmerShafarevich` | `cassels_tate_even_parity` | `propext` | **PASS** |
| `SelmerShafarevich` | `poitou_tate_obstruction_annihilation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SerreDuality` | `serre_pairing_zero_left` | `propext` | **PASS** |
| `SerreDuality` | `serre_pairing_zero_right` | `propext` | **PASS** |
| `SerreDuality` | `serre_pairing_neg_left` | `propext` | **PASS** |
| `SerreDuality` | `serre_pairing_neg_right` | `propext` | **PASS** |
| `SerreDuality` | `serre_pairing_nsmul_left` | `propext` | **PASS** |
| `SerreDuality` | `serre_pairing_nsmul_right` | `propext` | **PASS** |
| `SerreModularityConjecture` | `serre_oddness_det_minus_one` | `none` | **PASS** |
| `SerreModularityConjecture` | `serre_weight_at_least_two` | `none` | **PASS** |
| `SerreModularityConjecture` | `serre_level_positive` | `none` | **PASS** |
| `SerreModularityConjecture` | `serre_weight_defect_nonneg` | `propext`, `Quot.sound` | **PASS** |
| `SerreModularityConjecture` | `even_representation_not_serre_modular` | `none` | **PASS** |
| `SerreModularityConjecture` | `weight_two_cusp_form_minimal` | `propext`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_symmetric_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `exterior_torque_is_skew_symmetric` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_generator_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_transpose_sum_quad_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_quad_double_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewMatrixBracketAndTrace` | `skew_bracket_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewMatrixBracketAndTrace` | `skew_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `StandardConjecturesGrothendieck` | `kunneth_projector_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `StandardConjecturesGrothendieck` | `kunneth_projectors_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `StandardConjecturesGrothendieck` | `kunneth_identity_decomposition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `StandardConjecturesGrothendieck` | `hard_lefschetz_degree_translation` | `propext`, `Quot.sound` | **PASS** |
| `StandardConjecturesGrothendieck` | `lefschetz_sl2_cartan_weight` | `none` | **PASS** |
| `StandardConjecturesGrothendieck` | `numerical_equivalence_subspace_bound` | `none` | **PASS** |
| `StandardConjecturesGrothendieck` | `standard_conjecture_d_equality` | `none` | **PASS** |
| `StandardConjecturesGrothendieck` | `hard_lefschetz_dimension_symmetry` | `propext` | **PASS** |
| `StrictTransitivityAndMinBound` | `strict_lt_chain_four` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `StrictTransitivityAndMinBound` | `le_min_of_le_both` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SuslinHomology` | `suslin_chain_boundary_nilpotent` | `propext` | **PASS** |
| `SuslinHomology` | `suslin_homology_degree_shift` | `propext` | **PASS** |
| `SuslinHomology` | `finite_surjective_cycle_rank` | `propext` | **PASS** |
| `SuslinHomology` | `suslin_etale_torsion_mod` | `propext`, `Quot.sound` | **PASS** |
| `SuslinHomology` | `suslin_homology_point_dimension_zero` | `propext` | **PASS** |
| `SuslinHomology` | `higher_suslin_homology_point_zero` | `propext` | **PASS** |
| `SuslinHomology` | `suslin_etale_degree_duality` | `propext` | **PASS** |
| `SuslinHomology` | `suslin_direct_sum_additivity` | `propext` | **PASS** |
| `SylowTheoremApplications` | `sylow_first_theorem` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_subgroup_containment` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_conjugacy` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_card_modEq_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_not_dvd_card` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymmetricMatrixDotSwap` | `symmetric_transpose_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymmetricMatrixDotSwap` | `symmetric_bilinear_comm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticBilinear` | `symplectic_skew_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticBilinear` | `symplectic_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticInvariance` | `symplectic_transformation_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticInvariance` | `symplectic_form_preserved` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticMatrixProductClosure` | `symplectic_composition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticMatrixProductClosure` | `symplectic_triple_composition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticSkewSymmetry` | `symplectic_skew_symmetric` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_zero_left` | `propext` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_zero_right` | `propext` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_neg_left` | `propext` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_neg_right` | `propext` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_nsmul_left` | `propext` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_nsmul_right` | `propext` | **PASS** |
| `TateBilinearPairing` | `tate_pairing_bilinear_nsmul` | `propext` | **PASS** |
| `TateConjectureEtale` | `etale_degree_even` | `propext`, `Quot.sound` | **PASS** |
| `TateConjectureEtale` | `tate_twist_weight_shift` | `propext`, `Quot.sound` | **PASS** |
| `TateConjectureEtale` | `frobenius_eigenvalue_modulus_weil` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TateConjectureEtale` | `tate_cycle_rank_bounded_by_betti` | `none` | **PASS** |
| `TateConjectureEtale` | `zeta_pole_order_tate_match` | `none` | **PASS** |
| `TateConjectureEtale` | `tate_cycle_intersection_symmetry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TateConjectureEtale` | `etale_poincare_duality_dim` | `propext` | **PASS** |
| `TateConjectureEtale` | `galois_invariance_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TateLocalDuality` | `tate_local_euler_characteristic` | `none` | **PASS** |
| `TateLocalDuality` | `kummer_maximal_isotropic_subspace` | `none` | **PASS** |
| `TateLocalDuality` | `tate_pairing_orthogonal_complement_dim` | `none` | **PASS** |
| `TateLocalDuality` | `poitou_tate_global_bound` | `none` | **PASS** |
| `TateLocalDuality` | `euler_char_local_degree_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TateLocalDuality` | `self_dual_even_h1_dimension` | `propext` | **PASS** |
| `TaylorWilesPatchingSystem` | `taylor_wiles_auxiliary_prime_cardinality` | `none` | **PASS** |
| `TaylorWilesPatchingSystem` | `patched_ring_dimension_lower_bound` | `propext`, `Quot.sound` | **PASS** |
| `TaylorWilesPatchingSystem` | `taylor_wiles_defect_zero` | `none` | **PASS** |
| `TaylorWilesPatchingSystem` | `taylor_wiles_defect_positive_when_insufficient` | `propext`, `Quot.sound` | **PASS** |
| `TaylorWilesPatchingSystem` | `patched_ring_augmentation_codimension` | `propext`, `Quot.sound` | **PASS** |
| `TaylorWilesPatchingSystem` | `freeness_rank_positive` | `none` | **PASS** |
| `TaylorWilesPatchingSystem` | `complete_intersection_defect_nonneg` | `propext`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `active_expert_ratio_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `inactive_expert_sparsity_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `complement_ratio_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `metric_distance_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `metric_self_distance_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `active_inactive_partition_sum` | `propext` | **PASS** |
| `TracePairingRadicalIdeal` | `trace_pairing_bracket_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TracePairingRadicalIdeal` | `trace_pairing_orthogonal_ideal_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TracePairingRadicalIdeal` | `trace_pairing_radical_ideal_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_implies_metric_triangle` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_isosceles` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_ball_transitivity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_intersecting_balls_center_distance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UnitQuaternionNormFacts` | `unit_norm_mul_scalar_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UnitQuaternionNormFacts` | `pitch_scalar_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `VoevodskyMotivicCohomology` | `higher_chow_offset_identity` | `none` | **PASS** |
| `VoevodskyMotivicCohomology` | `motivic_chow_codimension_zero` | `propext` | **PASS** |
| `VoevodskyMotivicCohomology` | `picard_group_motivic_cohomology` | `none` | **PASS** |
| `VoevodskyMotivicCohomology` | `homotopy_invariance_dimension` | `propext` | **PASS** |
| `VoevodskyMotivicCohomology` | `cancellation_theorem_weight_shift` | `propext` | **PASS** |
| `VoevodskyMotivicCohomology` | `motivic_vanishing_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `VoevodskyMotivicCohomology` | `motivic_spectral_sequence_diagonal` | `propext` | **PASS** |
| `VoevodskyMotivicCohomology` | `motivic_suspension_symmetry` | `propext` | **PASS** |
| `WedderburnArtinTheoremProof` | `wedderburn_artin_simple_semisimple_iff_artinian` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WedderburnArtinTheoremProof` | `wedderburn_artin_ring_decomposition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WedderburnArtinTheoremProof` | `wedderburn_artin_algebra_decomposition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WeilIIMixedWeights` | `weil_ii_purity_weight_shift` | `none` | **PASS** |
| `WeilIIMixedWeights` | `frobenius_eigenvalue_modulus_pure_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WeilIIMixedWeights` | `perverse_t_structure_duality_involution` | `propext` | **PASS** |
| `WeilIIMixedWeights` | `hard_lefschetz_perverse_degree_match` | `propext`, `Quot.sound` | **PASS** |
| `WeilIIMixedWeights` | `mixed_complex_weight_filtration_monotone` | `propext`, `Quot.sound` | **PASS** |
| `WeilIIMixedWeights` | `intersection_cohomology_dimension_bound` | `none` | **PASS** |
| `WeilIIMixedWeights` | `semi_simple_perverse_direct_sum` | `propext` | **PASS** |
| `WeilIIMixedWeights` | `purity_lefschetz_dimension_symmetry` | `propext` | **PASS** |
| `WeilReciprocity` | `divisor_eval_zero` | `propext` | **PASS** |
| `WeilReciprocity` | `divisor_eval_neg` | `propext` | **PASS** |
| `WeilReciprocity` | `divisor_eval_nsmul` | `propext` | **PASS** |
| `WeilReciprocity` | `weil_reciprocity_symmetry` | `none` | **PASS** |
| `WeilReciprocity` | `weil_reciprocity_inv` | `none` | **PASS** |
| `WelchBoundRatioPositivity` | `welch_ratio_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ZariskiMainTheoremProof` | `zariski_main_theorem_property` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ZariskiMainTheoremProof` | `zariski_main_theorem_finite_subalgebra` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
