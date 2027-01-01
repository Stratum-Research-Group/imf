# Deductive Axiomatic Dependency Audit (AXIOMS.md)

**Status:** Formally Verified Kernel Axioms Audit (100% of `lakefile.lean` Root Modules)  
**Audit Timestamp:** 2027-01-01T00:21:15.235560+00:00  
**Allowed Foundational Axioms:** `propext`, `Classical.choice`, `Quot.sound`  
**Active Formal Stubs (`sorryAx`):** strictly 0  

## Axiom Dependency Manifest

| Module | Theorem / Declaration | Foundational Axiom Dependencies | Kernel Status |
| :--- | :--- | :--- | :---: |
| `AdditiveMapToRingFacts` | `additive_map_neg` | `propext` | **PASS** |
| `AdditiveMapToRingFacts` | `additive_map_nsmul` | `propext` | **PASS** |
| `AdditiveMapToRingFacts` | `additive_map_zero` | `propext` | **PASS** |
| `AdditiveMapToRingFacts` | `ring_right_distrib_mul` | `none` | **PASS** |
| `AdditiveSplitRankInequalities` | `eq_left_of_eq_add_zero` | `propext` | **PASS** |
| `AdditiveSplitRankInequalities` | `even_mod_two_of_eq_two_mul` | `propext` | **PASS** |
| `AdditiveSplitRankInequalities` | `le_sum_of_le_left` | `none` | **PASS** |
| `AdditiveSplitRankInequalities` | `left_le_of_eq_add` | `none` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_diff` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_hyperplane_fixed` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_involutive` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineHyperplaneReflectionIsometry` | `affine_reflection_isometry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `AffineProductLowerBoundAndPairNe60` | `base_le_affine_scaled_sum` | `propext`, `Quot.sound` | **PASS** |
| `AffineProductLowerBoundAndPairNe60` | `int_mul_self_sub_two_eq_sq_sub_two` | `propext` | **PASS** |
| `AffineProductLowerBoundAndPairNe60` | `twelve_or_twenty_four_ne_sixty` | `none` | **PASS** |
| `AffineThreePlusFourAndSumBound` | `four_add_three_mul_at_one` | `none` | **PASS** |
| `AffineThreePlusFourAndSumBound` | `four_add_three_mul_ge_seven` | `propext`, `Quot.sound` | **PASS** |
| `AffineThreePlusFourAndSumBound` | `left_le_of_add_eq` | `propext`, `Quot.sound` | **PASS** |
| `AffineThreePlusFourAndSumBound` | `two_mul_eq_of_self_add_eq` | `propext`, `Quot.sound` | **PASS** |
| `AnticommutingSquareZeroSum` | `anticommuting_square_zero_sum` | `none` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_bank_conflict_free` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_bank_injective` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_mod_32` | `propext` | **PASS** |
| `BankConflictFreeIndexing` | `padded_stride_33_warp_bank` | `propext` | **PASS** |
| `BasicMatrixLemmas` | `commutator_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `convex_interval_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `lyapunov_energy_dissipation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `matrix_transposition_involution` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `orthogonal_frobenius_norm_sq_preserved` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `rank1_skew_innovation_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BasicMatrixLemmas` | `skew_symmetric_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BiadditiveGroupPairingFacts` | `biadditive_pairing_neg_left` | `propext` | **PASS** |
| `BiadditiveGroupPairingFacts` | `biadditive_pairing_neg_right` | `propext` | **PASS** |
| `BiadditiveGroupPairingFacts` | `biadditive_pairing_nsmul_left` | `propext` | **PASS** |
| `BiadditiveGroupPairingFacts` | `biadditive_pairing_nsmul_right` | `propext` | **PASS** |
| `BiadditiveGroupPairingFacts` | `biadditive_pairing_zero_left` | `propext` | **PASS** |
| `BiadditiveGroupPairingFacts` | `biadditive_pairing_zero_right` | `propext` | **PASS** |
| `BidegreeArithmeticAndDifferentialNilpotence` | `bidegree_total_degree_shift` | `propext`, `Quot.sound` | **PASS** |
| `BidegreeArithmeticAndDifferentialNilpotence` | `linear_differential_nilpotent` | `propext`, `Quot.sound` | **PASS** |
| `BilinearFormExpansion` | `bilinear_sum_self_expansion` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BinarySetPartitionAndErrorMargin` | `partition_inter_empty` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BinarySetPartitionAndErrorMargin` | `partition_mem_left_of_not_right` | `none` | **PASS** |
| `BinarySetPartitionAndErrorMargin` | `partition_mem_right_of_not_left` | `none` | **PASS** |
| `BinarySetPartitionAndErrorMargin` | `partition_not_both` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BinarySetPartitionAndErrorMargin` | `pos_add_of_abs_err_lt` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `BinarySetPartitionAndErrorMargin` | `pos_product_of_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CasimirInvariantProof` | `casimir_bilinform_invariant_iff` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CasimirInvariantProof` | `killing_form_nondegenerate_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `catalan_num_four` | `none` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `catalan_num_one` | `none` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `catalan_num_three` | `none` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `catalan_num_two` | `none` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `catalan_num_two_convolution` | `none` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `catalan_num_zero` | `none` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `even_indexed_catalan_odd_zero` | `propext`, `Quot.sound` | **PASS** |
| `CatalanSmallValuesAndEvenIndexMap` | `one_sub_sq_nonneg_of_sq_le_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyNormPreservation` | `cayley_inner_product_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyNormPreservation` | `cayley_norm_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyOrthogonal` | `cayley_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyOrthogonal` | `one_add_skew_isUnit` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CayleyOrthogonal` | `skew_quadratic_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ChainComplexDifferentialFacts` | `coboundary_comp_differential_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ChainComplexDifferentialFacts` | `int_sub_self_zero` | `propext` | **PASS** |
| `CharacterDualIdentities` | `character_dual_evaluation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterDualIdentities` | `character_linHom_evaluation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterDualIdentities` | `fdrep_character_conj` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterDualIdentities` | `fdrep_character_dual` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_at_one_eq_finrank` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_conjugacy_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_iso_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_mul_comm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CharacterIdentities` | `character_tensor_product` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ChevalleyWarningTheoremProof` | `chevalley_warning_divisible` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CliffordRepresentationTheoremProof` | `clifford_embedding_sq` | `propext`, `Quot.sound` | **PASS** |
| `CliffordRepresentationTheoremProof` | `clifford_polarization` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CliffordRepresentationTheoremProof` | `clifford_universal_lift` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CoadjointPairingClosure` | `coadjoint_pairing_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CoadjointPairingClosure` | `coadjoint_pairing_jacobi_sum` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CoadjointPairingClosure` | `coadjoint_pairing_skew_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutativeRingIdentities` | `mul_four_interchange` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutativeRingIdentities` | `mul_one_right_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutativeRingIdentities` | `mul_three_swap_left` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutatorSubgroupFacts` | `direct_product_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutatorSubgroupFacts` | `normal_subgroup_conj_mem` | `propext` | **PASS** |
| `CommutatorSubgroupFacts` | `normal_subgroups_commutator_le_inf` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutingMatrixBracketZero` | `commuting_matrix_bracket_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CommutingMatrixBracketZero` | `commuting_matrix_bracket_zero_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ComplexityFoundations` | `P_subset_NP` | `propext` | **PASS** |
| `ComplexityFoundations` | `np_hard_in_P_implies_NP_subset_P` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyBound_add` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyBound_const` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyReducible_preserves_InP` | `propext` | **PASS** |
| `ComplexityFoundations` | `polyReducible_refl` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ComplexityFoundations` | `polyReducible_trans` | `propext` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `affine_cover_formula_gt` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `double_nat_ge_four` | `propext`, `Quot.sound` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `double_nat_sq_eq_four_mul_sq` | `propext` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `ge_two_ne_one` | `propext`, `Quot.sound` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `twelve_mul_nat_int_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `two_mul_sub_two_pos` | `propext`, `Quot.sound` | **PASS** |
| `CurveGenusEulerAndCoverBounds` | `two_sub_two_mul_neg` | `propext`, `Quot.sound` | **PASS** |
| `DirectSumComponentFacts` | `direct_sum_add_component` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `DirectSumComponentFacts` | `direct_sum_zero_component` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `DoubleDimensionParityAndProductPos` | `le_of_eq_two_mul` | `none` | **PASS** |
| `DoubleDimensionParityAndProductPos` | `mod_two_zero_of_eq_two_mul` | `propext` | **PASS** |
| `DoubleDimensionParityAndProductPos` | `prod_ge_one_of_ge_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `DoubleDimensionParityAndProductPos` | `sum_eq_two_mul_of_eq` | `none` | **PASS** |
| `E8RootNormInvariants` | `e8_half_integer_root_norm_sq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `E8RootNormInvariants` | `e8_integer_root_norm_sq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FilteredDimensionSubspaceBounds` | `le_trans_of_le_eq` | `none` | **PASS** |
| `FilteredDimensionSubspaceBounds` | `self_sub_zero_of_eq` | `none` | **PASS** |
| `FilteredDimensionSubspaceBounds` | `two_part_sum_eq_of_eq` | `none` | **PASS** |
| `FiniteGroupLagrangeAndPowCard` | `finite_group_lagrange` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FiniteGroupLagrangeAndPowCard` | `finite_group_pow_card` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FourFactorRealProductOverSquare` | `four_factor_over_sq_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FourFactorRealProductOverSquare` | `four_factor_product_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FourFactorRealProductOverSquare` | `sq_pos_of_pos_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `frobenius_add_eval` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `frobenius_kernel_element_pow_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `frobenius_power_eval` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `FrobeniusKernelTheoremProof` | `iterate_frobenius_eval` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GeneratorObstructionRankEquality` | `eq_trans_symm_left` | `none` | **PASS** |
| `GeneratorObstructionRankEquality` | `eq_zero_of_le_zero_nat` | `propext`, `Quot.sound` | **PASS** |
| `GeneratorObstructionRankEquality` | `nat_sub_eq_zero_of_eq` | `none` | **PASS** |
| `GeodesicEnergyProof` | `rotation_preserves_kinetic_energy` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_add` | `propext` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_at_succ` | `propext` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_neg` | `propext` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_nsmul` | `propext` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_of_snd_gt` | `propext` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_sub` | `propext` | **PASS** |
| `GradedGroupDegreeThresholdZero` | `threshold_zero_zsmul` | `propext` | **PASS** |
| `GrassmannExterior` | `grassmann_wedge_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `GrassmannExterior` | `grassmann_wedge_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HigherChowBidegreeOffsetArithmetic` | `bidegree_double_sub_eq` | `propext` | **PASS** |
| `HigherChowBidegreeOffsetArithmetic` | `bidegree_offset_at_double_zero` | `propext` | **PASS** |
| `HigherChowBidegreeOffsetArithmetic` | `bidegree_offset_neg_of_gt_double` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HigherChowBidegreeOffsetArithmetic` | `bidegree_offset_two_one_zero` | `none` | **PASS** |
| `HigherChowBidegreeOffsetArithmetic` | `nat_half_of_double` | `propext` | **PASS** |
| `HilbertNullstellensatzProof` | `hilbert_nullstellensatz_radical` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexCore` | `hodge_index_core` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexCore` | `orthogonal_exp_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexTheoremProof` | `hodge_index_core` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HodgeIndexTheoremProof` | `orthogonal_exp_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HolographicNormInvariant` | `dotProduct_add_le_two_mul` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HolographicNormInvariant` | `holographic_damped_cayley_step_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HolographicNormInvariant` | `hrr_unitary_frequency_norm_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HolographicNormInvariant` | `hrr_unitary_frequency_round_trip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HomologicalComplexDifferentialFacts` | `chain_map_commutes_with_d` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HomologicalComplexDifferentialFacts` | `differential_comp_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HomologicalComplexDifferentialFacts` | `morphism_comp_differential_sq_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_involutive` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_isometry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_normal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `HyperplaneReflectionIsometry` | `hyperplane_reflection_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_fp16_exceeds_130gb` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_imf_compression_ratio_exceeds_80x` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_imf_strictly_under_1_6gb` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_params_exceed_70b` | `none` | **PASS** |
| `IMF.Architecture70BSpec` | `arch70b_real_compression_ratio` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.CognitiveFlowSpec` | `anxious_fix_guarantees_clarity` | `none` | **PASS** |
| `IMF.CognitiveFlowSpec` | `canonical_transition_strict_monotonic` | `none` | **PASS** |
| `IMF.CognitiveFlowSpec` | `foggy_fix_bounds_friction` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_1` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_10` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_2` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_3` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_4` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_5` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_6` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_7` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_8` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_add_mul_two_ge_9` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_2` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_3` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_4` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_5` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_6` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_7` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `nat_lt_pow2_le_pred_8` | `none` | **PASS** |
| `IMF.ContractionMappingBound` | `scalar_contraction_step_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `bit_swap_is_involution` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `eth_uncrossing_angle_separation` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_involution` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_neg` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_preserves_inner` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_1d_preserves_norm_sq` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_norm_preserving_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `householder_projected_flips_sign` | `propext`, `Quot.sound` | **PASS** |
| `IMF.ETHUncrossingSpec` | `singlet_swap_uncrossing_exact` | `none` | **PASS** |
| `IMF.EmaConvexityBound` | `ema_real_convex_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.EmaConvexityBound` | `nat_le_255_lt_256` | `none` | **PASS** |
| `IMF.EmaConvexityBound` | `nat_min_le_255` | `propext` | **PASS** |
| `IMF.EmaConvexityBound` | `nat_mul_right_mono_bound` | `none` | **PASS** |
| `IMF.EmaConvexityBound` | `scale_order_preserved` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e6_vertex_count` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e7_vertex_count` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e8_integer_root_norm_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_e8_vertex_count` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `gosset_vs_crosspolytope_8d` | `none` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `honeycomb_facet_neighbors_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.GossetAndHoneycombSpec` | `honeycomb_window_cells_positive` | `propext` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `e8_root_norm_pos` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `hardware_fused_scale_linear` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `leech_norm_exceeds_e8` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `register_acc_monotonic` | `none` | **PASS** |
| `IMF.HardwareFusedDequantSpec` | `scale_distributivity_invariant` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `header_v2_byte_size_eq` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `header_v2_byte_size_eq_layout` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `header_v2_layout_contiguous` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `header_v2_layout_end_eq` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_compression_over_160x` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_encoding_roundtrip` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_header_magic_correct` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_header_v2_valid` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_layer_sub_250kb` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `imf_real_compression_ratio` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_flags` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_header_size` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_json_meta_length` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_json_meta_offset` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_magic` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_payload_crc` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_proof_cert_length` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_proof_cert_offset` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_reserved` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_tensor_count` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_tensor_data_length` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_tensor_data_offset` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_total_file_size` | `none` | **PASS** |
| `IMF.IMFFileFormatSpec` | `offset_version` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `matrix_sub_transpose_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_add_comm_id` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_eq_one_le_one` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_mul_one_id` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `nat_one_mul_id` | `none` | **PASS** |
| `IMF.MatrixNormFacts` | `orthogonal_norm_preservation_real` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NestedHypercubeCell` | `capacity_positive` | `propext` | **PASS** |
| `IMF.NestedHypercubeCell` | `hypercube_subcell_bound` | `propext` | **PASS** |
| `IMF.NestedHypercubeCell` | `nested_real_volume_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NestedHypercubeCell` | `nested_stage_capacity` | `propext` | **PASS** |
| `IMF.NestedHypercubeCell` | `nested_volume_preserved` | `none` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_add_ge_left` | `propext`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_le_add_right_pair` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_le_iff_of_eq` | `none` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `nat_left_le_of_sum_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.NormIsometryAndNatBounds` | `orthogonal_matrix_dot_isometry` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `amplifier_codec_roundtrip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `bihalf_shape_norm_and_direct_sum_shell_additivity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `block_diagonal_clutch_energy_conservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `block_diagonal_clutch_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `complex_structure_hamiltonian_cayley_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `composed_isometry_norm_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `continual_fwsp_active_set_additivity_and_exact_unlearning` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `dissipative_strict_contraction` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `doubly_even_odd_coset_shape_norm_and_mod8` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `dual_svid_normal_equations_orthogonality` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `dune_stale_closure_monotone_idempotent` | `propext`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `e8_8d_spinor_coset_parity_repair` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `e8_u8_4bit_pack_unpack_roundtrip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `e8_u8_pack_unpack_roundtrip` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `fwsp_nullspace_protected_weight_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `gated_clutch_convex_norm_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `hamiltonian_cayley_symplectic` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `neumann3_skew_unitarity_error` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `nilpotent_wy_exact_inverse` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `octad_even_sign_shape_norm_and_mod8` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_cayley_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_energy_conservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_clutch_time_reversal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `orthogonal_lie_generator_affine_skew_closure` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `spectral_participation_ratio_isotropy_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `speculative_rejection_mass_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `two_shell_fixed_pair_least_squares_orthogonality` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.OrthogonalClutchSpec` | `u64_two_shell_pack_roundtrip_and_bound` | `propext`, `Quot.sound` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_barycentric_lower_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_doubles_polydokon_capacity` | `propext` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_hypercube_vertices_eq_16384` | `propext` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_inner_product_strictly_negative` | `none` | **PASS** |
| `IMF.Polydecakon14DSpec` | `polydecakon_simplex_vertices_eq_15` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `hypercube_capacity_doubling` | `propext`, `Quot.sound` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_dim_is_13` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_hypercube_vertices_matches_70b_dmodel` | `propext` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_linf_to_l2_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_scaled_inner_product_is_strictly_negative` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `polydokon_simplex_vertices_is_14` | `none` | **PASS** |
| `IMF.PolydokonSpec` | `standard_simplex_pairwise_distance_constant` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `cross_polytope_vertex_count` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `cross_polytope_vertex_monotonic` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `mul_lt_mul_succ_right` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `nat_weight_le_bound` | `none` | **PASS** |
| `IMF.PolytopeOrderFacts` | `unit_interval_mul_le_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `cross_polytope_hypercube_duality` | `propext` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `cross_polytope_vertex_scaling` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `matryoshka_capacity_positive` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `matryoshka_continual_expansion` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `pow_two_ge_two` | `propext`, `Quot.sound` | **PASS** |
| `IMF.RussianDollCrossPolytopeSpec` | `russian_doll_radius_sq_mono` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `polytope_partition_conservation` | `propext` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_mass_bounded` | `none` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_monotone_dominance` | `propext` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_real_mass_conservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.SpeculativeAcceptanceSpec` | `speculative_residual_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `int_add_comm_id` | `propext` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `majority_quorum_sum_gt_total` | `propext`, `Quot.sound` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `nat_le_succ_bound` | `propext`, `Quot.sound` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `unit_int_mul_one` | `propext` | **PASS** |
| `IMF.SystemInvariantArithmetic` | `unit_sign_sq_eq_one` | `none` | **PASS** |
| `IdealPowerMonotonicity` | `ideal_pow_le_of_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdealPowerMonotonicity` | `ideal_pow_succ_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdealPowerMonotonicity` | `zero_mem_ideal_pow` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `complement_mul_idempotent_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `idempotent_complement_split` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `idempotent_mul_complement_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IdempotentMatrixComplement` | `idempotent_sub_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductIsometryFacts` | `inner_self_norm_sq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductIsometryFacts` | `linear_isometry_preserves_norm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductIsometryFacts` | `real_inner_symmetric` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductNonnegativity` | `coercive_nonneg_sum_vanishing` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductNonnegativity` | `inner_sq_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductNonnegativity` | `norm_eq_zero_iff_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_add_distrib` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_pairing_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_parallelogram_law` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `InnerProductSpaceFacts` | `inner_zero_annihilation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosedIn_algEquiv_iff` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosedIn_of_injective_algHom` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosed_iff_in_fractionRing` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IntegralClosednessFacts` | `isIntegrallyClosed_iff_integral_elements` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsometricInvolutionOrthogonality` | `even_power_sign_four_two` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsometricInvolutionOrthogonality` | `even_sign_involution_square` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsometricInvolutionOrthogonality` | `isometric_involution_eigenspace_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsotropicPerturbationInvariance` | `isotropic_perturbation_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `IsotropicPerturbationInvariance` | `skew_bilinear_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `JordanHolderTheoremProof` | `jordan_holder_equivalence` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `JordanHolderTheoremProof` | `jordan_holder_factor_bijection` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `JordanHolderTheoremProof` | `jordan_holder_length_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `KTheoryDBrane` | `d_brane_boundary_reflection_zero` | `propext` | **PASS** |
| `KTheoryDBrane` | `d_brane_projector_idempotent` | `propext` | **PASS** |
| `KTheoryDBrane` | `d_brane_real_projector_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `KTheoryDBrane` | `k_theory_bott_mod2_involution` | `propext`, `Quot.sound` | **PASS** |
| `LeechSpherePackingProof` | `even_no_roots_norm_ge_four` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LeftMultipliedCommutatorIdentity` | `left_mul_commutator_eq_twisted_bracket` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LeftMultipliedCommutatorIdentity` | `matrix_commutator_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LegendreSlopeInvolution` | `legendre_slope_involution` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LieAlgebraIdentities` | `lie_bracket_self` | `propext` | **PASS** |
| `LieAlgebraIdentities` | `lie_bracket_skew` | `propext` | **PASS** |
| `LieAlgebraIdentities` | `lie_jacobi_identity` | `propext` | **PASS** |
| `LieAlgebraIdentities` | `ring_commutator_jacobi` | `propext` | **PASS** |
| `LieDerivation` | `ad_derivation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `LinearGenusPointBoundMonotonicity` | `double_nat_mod_two_zero` | `propext` | **PASS** |
| `LinearGenusPointBoundMonotonicity` | `linear_genus_bound_ge_base` | `propext`, `Quot.sound` | **PASS** |
| `LinearGenusPointBoundMonotonicity` | `linear_genus_bound_strict_mono` | `propext`, `Quot.sound` | **PASS** |
| `LinearGenusPointBoundMonotonicity` | `sub_pos_of_lt_nat` | `propext`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_add_group_algebra_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_module_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_representation_semisimple` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MaschkeSemisimplicityProof` | `maschke_submodule_exists_isCompl` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixCommutatorJacobi` | `matrix_bracket_jacobi` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixCommutatorJacobi` | `matrix_bracket_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixExpNegCancel` | `matrix_exp_neg_cancel` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixSelfPowerCommutatorZero` | `commutator_self_pow_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixSelfPowerCommutatorZero` | `commutator_self_sq_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `frobenius_trace_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `idempotent_complement_idempotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `idempotent_complement_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `matrix_trace_conjugacy_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `matrix_trace_linear` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `projector_trace_splitting` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTraceFacts` | `skew_adjoint_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTracePairingInvariance` | `trace_pairing_bracket_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatrixTracePairingInvariance` | `trace_pairing_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatryoshkaPolytopeProof` | `matryoshka_convex_combination_mem` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatryoshkaPolytopeProof` | `matryoshka_convex_norm_bound` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MatryoshkaPolytopeProof` | `matryoshka_nested_containment` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `metric_dist_comm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `metric_dist_eq_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `metric_dist_pos_of_ne` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceAndConvexityFacts` | `sq_convex_on_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceFacts` | `complete_space_cauchy_seq_converges` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceFacts` | `metric_dist_triangle` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MetricSpaceFacts` | `real_mul_add_distrib` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MixedRealNatProductOverSquarePos` | `mixed_real_nat_over_sq_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MixedRealNatProductOverSquarePos` | `mod_two_eq_of_eq` | `none` | **PASS** |
| `ModEightPeriodicityArithmetic` | `add_eight_mod_eight` | `propext` | **PASS** |
| `ModEightPeriodicityArithmetic` | `add_sixteen_mod_eight` | `propext` | **PASS** |
| `ModEightPeriodicityArithmetic` | `int_cast_ge_two_of_ge_two` | `propext`, `Quot.sound` | **PASS** |
| `ModEightPeriodicityArithmetic` | `mod_eight_lt_eight` | `none` | **PASS** |
| `MonoidalPentagonApplication` | `monoidal_pentagon_coherence` | `none` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_bilinear_nsmul` | `propext` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_neg_left` | `propext` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_neg_right` | `propext` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_nsmul_left` | `propext` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_nsmul_right` | `propext` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_zero_left` | `propext` | **PASS** |
| `MultiplicativeBilinearPairingFacts` | `mul_pairing_zero_right` | `propext` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `abs_mul_finset_prod_multiplicative` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `finset_multiplicative_prod_mul` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `real_abs_inv` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `MultiplicativeValuationFinsetProduct` | `real_abs_mul` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NakayamasLemmaProof` | `nakayama_submodule_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NatIntIdentityFacts` | `int_add_le_add_right` | `propext`, `Quot.sound` | **PASS** |
| `NatIntIdentityFacts` | `int_add_sub_cancel` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `int_double_sub_self` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `int_neg_involutive` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `nat_add_sub_cancel_left` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `nat_add_sub_of_le` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `nat_double_div_two` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `nat_double_mod_two` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `nat_linear_index_reflection` | `propext`, `Quot.sound` | **PASS** |
| `NatIntIdentityFacts` | `nat_mul_mod_right` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `nat_sub_add_cancel_of_le` | `propext` | **PASS** |
| `NatIntIdentityFacts` | `real_complement_sum_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NatIntIdentityFacts` | `real_mul_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NatIntIdentityFacts` | `real_pow_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `nilpotencyClass_prod_eq_max` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `nilpotent_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `nilpotent_prod_is_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotencyClosureFacts` | `subgroup_of_nilpotent_is_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `extension_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `pgroup_is_nilpotent` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `pgroup_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NilpotentGroupFacts` | `prod_is_solvable` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NoetherianModuleFacts` | `finite_module_is_noetherian` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `NoetherianModuleFacts` | `noetherian_submodule_fg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PairWeightGapArithmetic` | `int_sub_pos_of_lt` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PairWeightGapArithmetic` | `zero_and_pred_pair_at_two_gap` | `none` | **PASS** |
| `PoissonBracketJacobi` | `poisson_bracket_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonBracketJacobi` | `poisson_bracket_jacobi` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonCentralizerSubalgebra` | `poisson_centralizer_closed` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonCentralizerSubalgebra` | `poisson_commute_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PoissonCentralizerSubalgebra` | `poisson_self_commute` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PositiveSlopeLinearGrowth` | `ge_of_eq_nat` | `none` | **PASS** |
| `PositiveSlopeLinearGrowth` | `mul_succ_gt_mul_of_pos` | `propext` | **PASS** |
| `PvsNPDecomposition` | `BoolCircuit.depth_lt_size` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `BoolCircuit.size_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `algebrization_barrier` | `none` | **PASS** |
| `PvsNPDecomposition` | `andGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `circuit_lower_bound_separates_from_P` | `propext` | **PASS** |
| `PvsNPDecomposition` | `circuit_sat_iff_cnf_sat` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_clauses_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_complete` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_nextW_le` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_sound` | `propext`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `compileCircuit_vars_lt` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `constGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `cook_levin_circuit_to_cnf` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `PvsNPDecomposition` | `nandGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `natural_proofs_barrier` | `none` | **PASS** |
| `PvsNPDecomposition` | `notGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `orGateCNF_iff` | `propext` | **PASS** |
| `PvsNPDecomposition` | `relativization_barrier` | `none` | **PASS** |
| `PvsNPDecomposition` | `xorGateCNF_iff` | `propext` | **PASS** |
| `QuadraticFormScalingFacts` | `quadratic_form_map_neg` | `propext`, `Quot.sound` | **PASS** |
| `QuadraticFormScalingFacts` | `quadratic_form_map_smul_sq` | `propext`, `Quot.sound` | **PASS** |
| `RiemannianLieGroup` | `gyro_momentum_bounded` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RiemannianLieGroup` | `gyroadd_left_identity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RiemannianLieGroup` | `gyroadd_right_identity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RightAdditiveToMultiplicativeEval` | `right_eval_neg` | `propext` | **PASS** |
| `RightAdditiveToMultiplicativeEval` | `right_eval_nsmul` | `propext` | **PASS** |
| `RightAdditiveToMultiplicativeEval` | `right_eval_zero` | `propext` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `axial_antipodal_radial_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `axial_neutral_plane_existence` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `central_bore_sign_inversion` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `equatorial_odd_parity_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `far_field_dipole_positive` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `RingMagnetNeutralPlaneProof` | `ferrocell_specular_cone_orthogonality` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schur_endomorphism_bijective` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schur_homomorphism_injective` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schur_homomorphism_surjective` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SchursLemmaProof` | `schurs_lemma_dichotomy` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SignDistinctionAndGeTwoSubOne` | `one_ne_neg_one_of_eq` | `none` | **PASS** |
| `SignDistinctionAndGeTwoSubOne` | `pred_ge_one_of_ge_two` | `propext`, `Quot.sound` | **PASS** |
| `SimplicialTruncationGapArithmetic` | `int_mul_nonneg_of_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SimplicialTruncationGapArithmetic` | `linear_double_offset_at_double` | `propext` | **PASS** |
| `SimplicialTruncationGapArithmetic` | `linear_double_offset_diag` | `propext` | **PASS** |
| `SimplicialTruncationGapArithmetic` | `truncation_gap_diag_zero` | `propext` | **PASS** |
| `SimplicialTruncationGapArithmetic` | `truncation_gap_nonneg` | `propext`, `Quot.sound` | **PASS** |
| `SimplicialTruncationGapArithmetic` | `truncation_gap_shift_invariant` | `propext` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `exterior_torque_is_skew_symmetric` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_generator_orthogonal` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_quad_double_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_symmetric_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewGeneratorOrthogonalityAndTorque` | `skew_transpose_sum_quad_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewMatrixBracketAndTrace` | `skew_bracket_skew` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SkewMatrixBracketAndTrace` | `skew_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `eleven_add_four_eq_fifteen` | `none` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `eleven_not_in_two_three_five_seven` | `none` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `five_is_prime` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `mem_two_three_five_seven_le_seven` | `propext`, `Quot.sound` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `sixteen_lt_seventeen` | `none` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `thirteen_not_in_two_three_five_seven` | `none` | **PASS** |
| `SmallPrimeSetAndMod24Checks` | `twenty_four_divisible_by_twelve_eight_six` | `none` | **PASS** |
| `StrictTransitivityAndMinBound` | `le_min_of_le_both` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `StrictTransitivityAndMinBound` | `strict_lt_chain_four` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_card_modEq_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_conjugacy` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_first_theorem` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_not_dvd_card` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SylowTheoremApplications` | `sylow_subgroup_containment` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_add_right` | `none` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_neg_left` | `propext` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_neg_right` | `propext` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_nsmul_left` | `propext` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_quadratic_expansion` | `propext` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_zero_left` | `propext` | **PASS** |
| `SymmetricBiadditivePairingFacts` | `symm_pairing_zero_right` | `propext` | **PASS** |
| `SymmetricMatrixDotSwap` | `symmetric_bilinear_comm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymmetricMatrixDotSwap` | `symmetric_transpose_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticBilinear` | `symplectic_alternating` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticBilinear` | `symplectic_skew_symm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticInvariance` | `symplectic_form_preserved` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticInvariance` | `symplectic_transformation_invariant` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticMatrixProductClosure` | `symplectic_composition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticMatrixProductClosure` | `symplectic_triple_composition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `SymplecticSkewSymmetry` | `symplectic_skew_symmetric` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `active_expert_ratio_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `active_inactive_partition_sum` | `propext` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `complement_ratio_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `inactive_expert_sparsity_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `metric_distance_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TopKRoutingRatioAndMetricFacts` | `metric_self_distance_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TorusGenusTwoBettiArithmetic` | `alternating_binomial_four_sum_zero` | `none` | **PASS** |
| `TorusGenusTwoBettiArithmetic` | `double_genus_at_two` | `none` | **PASS** |
| `TorusGenusTwoBettiArithmetic` | `two_mul_one_add_at_one` | `none` | **PASS** |
| `TorusGenusTwoBettiArithmetic` | `two_pow_double_genus_at_two` | `propext` | **PASS** |
| `TracePairingRadicalIdeal` | `trace_pairing_bracket_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TracePairingRadicalIdeal` | `trace_pairing_orthogonal_ideal_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TracePairingRadicalIdeal` | `trace_pairing_radical_ideal_invariance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TruncatedSubtractionDefectBounds` | `add_one_sub_one_nat` | `propext` | **PASS** |
| `TruncatedSubtractionDefectBounds` | `clamped_deficit_eq_zero_of_eq` | `none` | **PASS** |
| `TruncatedSubtractionDefectBounds` | `clamped_deficit_pos_of_lt` | `propext`, `Quot.sound` | **PASS** |
| `TruncatedSubtractionDefectBounds` | `succ_ge_two_of_ge_one` | `propext`, `Quot.sound` | **PASS** |
| `TwoBranchFactorAndDiffOne` | `diff_eq_one_of_eq_two_sub_one` | `none` | **PASS** |
| `TwoBranchFactorAndDiffOne` | `nat_mul_ge_one_of_ge_one` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `TwoBranchFactorAndDiffOne` | `two_branch_factor_ge_one` | `none` | **PASS** |
| `TwoBranchFactorAndDiffOne` | `two_branch_factor_true_eq_one` | `none` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_ball_transitivity` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_implies_metric_triangle` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_intersecting_balls_center_distance` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UltrametricStrongTriangle` | `ultrametric_isosceles` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UnitQuaternionNormFacts` | `pitch_scalar_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UnitQuaternionNormFacts` | `unit_norm_mul_scalar_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `UnitSignSquareAndMod11Check` | `neg_one_mul_self` | `none` | **PASS** |
| `UnitSignSquareAndMod11Check` | `pos_of_ge_twenty_four` | `propext`, `Quot.sound` | **PASS** |
| `UnitSignSquareAndMod11Check` | `two_sixty_four_mod_eleven_zero` | `none` | **PASS** |
| `UnitSignSquareAndMod11Check` | `unit_sign_abs_one` | `propext` | **PASS** |
| `UnitSignSquareAndMod11Check` | `unit_sign_sq_one` | `none` | **PASS** |
| `WedderburnArtinTheoremProof` | `wedderburn_artin_algebra_decomposition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WedderburnArtinTheoremProof` | `wedderburn_artin_ring_decomposition` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WedderburnArtinTheoremProof` | `wedderburn_artin_simple_semisimple_iff_artinian` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `WelchBoundRatioPositivity` | `welch_ratio_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ZariskiMainTheoremProof` | `zariski_main_theorem_finite_subalgebra` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `ZariskiMainTheoremProof` | `zariski_main_theorem_property` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
