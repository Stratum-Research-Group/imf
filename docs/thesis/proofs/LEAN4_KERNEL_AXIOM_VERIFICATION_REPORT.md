# Formal Deductive Epistemology: Lean 4 Lake Build & Proof Audit

**Monograph:** The Sacred Sanctum: Foundations of Sovereign Intelligence  
**Audit Timestamp:** 2026-11-29T13:44:35.037256+00:00  
**Lake Build Output:** `ℹ [8706/8791] Replayed Pilot.HodgeIndexCore
info: Pilot/HodgeIndexCore.lean:52:0: 'hodge_index_core' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/HodgeIndexCore.lean:53:0: 'orthogonal_exp_skew' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8707/8791] Replayed Pilot.CayleyOrthogonal
info: Pilot/CayleyOrthogonal.lean:60:0: 'cayley_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8708/8791] Replayed Pilot.LieAlgebraInvariants
info: Pilot/LieAlgebraInvariants.lean:26:0: 'skew_bracket_skew' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/LieAlgebraInvariants.lean:27:0: 'skew_trace_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8709/8791] Replayed Pilot.LieJacobiBCH
info: Pilot/LieJacobiBCH.lean:24:0: 'matrix_bracket_jacobi' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/LieJacobiBCH.lean:25:0: 'skew_bracket_trace_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8710/8791] Replayed Pilot.GroupInvariants
info: Pilot/GroupInvariants.lean:19:0: 'finite_group_lagrange' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/GroupInvariants.lean:20:0: 'finite_group_pow_card' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8711/8791] Replayed Pilot.SpectralSymmetric
info: Pilot/SpectralSymmetric.lean:16:0: 'symmetric_transpose_eq' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpectralSymmetric.lean:17:0: 'symmetric_bilinear_comm' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8712/8791] Replayed Pilot.PadeExponential
info: Pilot/PadeExponential.lean:21:0: 'matrix_exp_neg_cancel' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8713/8791] Replayed Pilot.LieDerivation
info: Pilot/LieDerivation.lean:21:0: 'ad_derivation' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8714/8791] Replayed Pilot.SolvableLieGroup
info: Pilot/SolvableLieGroup.lean:16:0: 'commuting_bracket_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8715/8791] Replayed Pilot.OrthogonalProjector
info: Pilot/OrthogonalProjector.lean:20:0: 'idempotent_sub_idempotent' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/OrthogonalProjector.lean:21:0: 'projector_orthogonal_split' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8716/8791] Replayed Pilot.TraceIdempotent
info: Pilot/TraceIdempotent.lean:17:0: 'projector_orthogonal_product' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/TraceIdempotent.lean:18:0: 'complementary_projector_orthogonal_product' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8717/8791] Replayed Pilot.KillingForm
info: Pilot/KillingForm.lean:30:0: 'killing_form_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/KillingForm.lean:31:0: 'killing_form_bracket_invariant' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8718/8791] Replayed Pilot.SymplecticBilinear
info: Pilot/SymplecticBilinear.lean:27:0: 'symplectic_skew_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SymplecticBilinear.lean:28:0: 'symplectic_alternating' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8719/8791] Replayed Pilot.CasimirInvariant
info: Pilot/CasimirInvariant.lean:24:0: 'casimir_bracket_comm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CasimirInvariant.lean:25:0: 'casimir_bracket_comm_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8720/8791] Replayed Pilot.GrassmannExterior
info: Pilot/GrassmannExterior.lean:27:0: 'grassmann_wedge_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/GrassmannExterior.lean:28:0: 'grassmann_wedge_alternating' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8721/8791] Replayed Pilot.HodgeStarDuality
info: Pilot/HodgeStarDuality.lean:40:0: 'hodge_sign_four_two' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/HodgeStarDuality.lean:41:0: 'hodge_star_square' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/HodgeStarDuality.lean:42:0: 'self_dual_anti_self_dual_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8722/8791] Replayed Pilot.YangMillsCurvature
info: Pilot/YangMillsCurvature.lean:38:0: 'yang_mills_bianchi_matrix' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/YangMillsCurvature.lean:39:0: 'yang_mills_bianchi_general' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8723/8791] Replayed Pilot.SymplecticInvariance
info: Pilot/SymplecticInvariance.lean:31:0: 'symplectic_transformation_invariant' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SymplecticInvariance.lean:32:0: 'symplectic_form_preserved' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8724/8791] Replayed Pilot.ExteriorDerivativeNilpotent
info: Pilot/ExteriorDerivativeNilpotent.lean:29:0: 'bicomplex_total_nilpotent' does not depend on any axioms
ℹ [8725/8791] Replayed Pilot.PoissonBracketJacobi
info: Pilot/PoissonBracketJacobi.lean:34:0: 'poisson_bracket_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/PoissonBracketJacobi.lean:35:0: 'poisson_bracket_jacobi' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8726/8791] Replayed Pilot.SymplecticGradientCommutation
info: Pilot/SymplecticGradientCommutation.lean:38:0: 'symplectic_vector_field_commutation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SymplecticGradientCommutation.lean:39:0: 'vf_bracket_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8727/8791] Replayed Pilot.KKSFormInvariance
info: Pilot/KKSFormInvariance.lean:61:0: 'kks_form_skew_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/KKSFormInvariance.lean:62:0: 'kks_form_alternating' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/KKSFormInvariance.lean:63:0: 'kks_form_jacobi_sum' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8728/8791] Replayed Pilot.YoshidaSymplecticConservation
info: Pilot/YoshidaSymplecticConservation.lean:50:0: 'symplectic_composition' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/YoshidaSymplecticConservation.lean:51:0: 'symplectic_triple_composition' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8730/8791] Replayed Pilot.NoetherSymplecticConservation
info: Pilot/NoetherSymplecticConservation.lean:73:0: 'hamiltonian_energy_conservation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/NoetherSymplecticConservation.lean:74:0: 'noether_symmetry_conservation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/NoetherSymplecticConservation.lean:75:0: 'poisson_closed_symmetry_algebra' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8731/8791] Replayed Pilot.CartanKillingSemisimplicity
info: Pilot/CartanKillingSemisimplicity.lean:60:0: 'killing_bracket_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CartanKillingSemisimplicity.lean:61:0: 'killing_orthogonal_ideal_invariance' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CartanKillingSemisimplicity.lean:62:0: 'killing_radical_ideal_invariance' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8732/8791] Replayed Pilot.SpinningManifoldConservation
info: Pilot/SpinningManifoldConservation.lean:74:0: 'skew_symmetric_trace_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:75:0: 'exterior_torque_is_skew_symmetric' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:76:0: 'spinning_state_velocity_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:77:0: 'spinning_norm_conservation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:78:0: 'spinning_norm_squared_rate_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8733/8791] Replayed Pilot.UltrametricStrongTriangle
info: Pilot/UltrametricStrongTriangle.lean:94:0: 'ultrametric_implies_metric_triangle' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/UltrametricStrongTriangle.lean:95:0: 'ultrametric_isosceles' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/UltrametricStrongTriangle.lean:96:0: 'ultrametric_ball_transitivity' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/UltrametricStrongTriangle.lean:97:0: 'ultrametric_intersecting_balls_center_distance' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8734/8791] Replayed Pilot.CoxeterReflectionInvariance
info: Pilot/CoxeterReflectionInvariance.lean:82:0: 'coxeter_reflection_root' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CoxeterReflectionInvariance.lean:83:0: 'coxeter_reflection_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CoxeterReflectionInvariance.lean:84:0: 'coxeter_reflection_involutive' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CoxeterReflectionInvariance.lean:85:0: 'coxeter_reflection_isometry' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8735/8791] Replayed Pilot.BruhatTitsInvariance
info: Pilot/BruhatTitsInvariance.lean:90:0: 'affine_reflection_hyperplane_fixed' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/BruhatTitsInvariance.lean:91:0: 'affine_reflection_involutive' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/BruhatTitsInvariance.lean:92:0: 'affine_reflection_diff' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/BruhatTitsInvariance.lean:93:0: 'affine_reflection_isometry' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8736/8791] Replayed Pilot.AdelicProductFormula
info: Pilot/AdelicProductFormula.lean:61:0: 'archimedean_abs_mul' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/AdelicProductFormula.lean:62:0: 'archimedean_abs_inv' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/AdelicProductFormula.lean:63:0: 'finite_places_product_mul' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/AdelicProductFormula.lean:64:0: 'adelic_norm_product_multiplicative' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8788/8791] Replayed Pilot.LieRollingCacheStability
info: Pilot/LieRollingCacheStability.lean:102:0: 'Pilot.LieRollingCacheStability.lie_bracket_trace_cancellation_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:103:0: 'Pilot.LieRollingCacheStability.lie_algebra_so_antisymmetry_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:104:0: 'Pilot.LieRollingCacheStability.orthogonal_frobenius_norm_sq_preserved' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:105:0: 'Pilot.LieRollingCacheStability.rank1_skew_innovation_trace_zero' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:106:0: 'Pilot.LieRollingCacheStability.matrix_transposition_involution_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:107:0: 'Pilot.LieRollingCacheStability.cayley_damping_dissipation_monotone_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:108:0: 'Pilot.LieRollingCacheStability.discrete_lyapunov_stability_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:109:0: 'Pilot.LieRollingCacheStability.rolling_cache_constant_memory' depends on axioms: [propext]
Build completed successfully (8791 jobs).`  
**Total Declarations:** 2197  
**Audited Files:** 439  

```
+----------------------------------------------------------------------------------------------------+
| LEAN 4 VERIFICATION AUDIT SUMMARY                                                                  |
+----------------------------------------------------------------------------------------------------+
| Lake Build:                                   PASS (ℹ [8706/8791] Replayed Pilot.HodgeIndexCore
info: Pilot/HodgeIndexCore.lean:52:0: 'hodge_index_core' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/HodgeIndexCore.lean:53:0: 'orthogonal_exp_skew' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8707/8791] Replayed Pilot.CayleyOrthogonal
info: Pilot/CayleyOrthogonal.lean:60:0: 'cayley_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8708/8791] Replayed Pilot.LieAlgebraInvariants
info: Pilot/LieAlgebraInvariants.lean:26:0: 'skew_bracket_skew' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/LieAlgebraInvariants.lean:27:0: 'skew_trace_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8709/8791] Replayed Pilot.LieJacobiBCH
info: Pilot/LieJacobiBCH.lean:24:0: 'matrix_bracket_jacobi' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/LieJacobiBCH.lean:25:0: 'skew_bracket_trace_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8710/8791] Replayed Pilot.GroupInvariants
info: Pilot/GroupInvariants.lean:19:0: 'finite_group_lagrange' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/GroupInvariants.lean:20:0: 'finite_group_pow_card' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8711/8791] Replayed Pilot.SpectralSymmetric
info: Pilot/SpectralSymmetric.lean:16:0: 'symmetric_transpose_eq' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpectralSymmetric.lean:17:0: 'symmetric_bilinear_comm' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8712/8791] Replayed Pilot.PadeExponential
info: Pilot/PadeExponential.lean:21:0: 'matrix_exp_neg_cancel' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8713/8791] Replayed Pilot.LieDerivation
info: Pilot/LieDerivation.lean:21:0: 'ad_derivation' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8714/8791] Replayed Pilot.SolvableLieGroup
info: Pilot/SolvableLieGroup.lean:16:0: 'commuting_bracket_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8715/8791] Replayed Pilot.OrthogonalProjector
info: Pilot/OrthogonalProjector.lean:20:0: 'idempotent_sub_idempotent' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/OrthogonalProjector.lean:21:0: 'projector_orthogonal_split' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8716/8791] Replayed Pilot.TraceIdempotent
info: Pilot/TraceIdempotent.lean:17:0: 'projector_orthogonal_product' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/TraceIdempotent.lean:18:0: 'complementary_projector_orthogonal_product' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8717/8791] Replayed Pilot.KillingForm
info: Pilot/KillingForm.lean:30:0: 'killing_form_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/KillingForm.lean:31:0: 'killing_form_bracket_invariant' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8718/8791] Replayed Pilot.SymplecticBilinear
info: Pilot/SymplecticBilinear.lean:27:0: 'symplectic_skew_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SymplecticBilinear.lean:28:0: 'symplectic_alternating' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8719/8791] Replayed Pilot.CasimirInvariant
info: Pilot/CasimirInvariant.lean:24:0: 'casimir_bracket_comm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CasimirInvariant.lean:25:0: 'casimir_bracket_comm_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8720/8791] Replayed Pilot.GrassmannExterior
info: Pilot/GrassmannExterior.lean:27:0: 'grassmann_wedge_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/GrassmannExterior.lean:28:0: 'grassmann_wedge_alternating' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8721/8791] Replayed Pilot.HodgeStarDuality
info: Pilot/HodgeStarDuality.lean:40:0: 'hodge_sign_four_two' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/HodgeStarDuality.lean:41:0: 'hodge_star_square' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/HodgeStarDuality.lean:42:0: 'self_dual_anti_self_dual_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8722/8791] Replayed Pilot.YangMillsCurvature
info: Pilot/YangMillsCurvature.lean:38:0: 'yang_mills_bianchi_matrix' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/YangMillsCurvature.lean:39:0: 'yang_mills_bianchi_general' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8723/8791] Replayed Pilot.SymplecticInvariance
info: Pilot/SymplecticInvariance.lean:31:0: 'symplectic_transformation_invariant' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SymplecticInvariance.lean:32:0: 'symplectic_form_preserved' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8724/8791] Replayed Pilot.ExteriorDerivativeNilpotent
info: Pilot/ExteriorDerivativeNilpotent.lean:29:0: 'bicomplex_total_nilpotent' does not depend on any axioms
ℹ [8725/8791] Replayed Pilot.PoissonBracketJacobi
info: Pilot/PoissonBracketJacobi.lean:34:0: 'poisson_bracket_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/PoissonBracketJacobi.lean:35:0: 'poisson_bracket_jacobi' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8726/8791] Replayed Pilot.SymplecticGradientCommutation
info: Pilot/SymplecticGradientCommutation.lean:38:0: 'symplectic_vector_field_commutation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SymplecticGradientCommutation.lean:39:0: 'vf_bracket_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8727/8791] Replayed Pilot.KKSFormInvariance
info: Pilot/KKSFormInvariance.lean:61:0: 'kks_form_skew_symm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/KKSFormInvariance.lean:62:0: 'kks_form_alternating' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/KKSFormInvariance.lean:63:0: 'kks_form_jacobi_sum' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8728/8791] Replayed Pilot.YoshidaSymplecticConservation
info: Pilot/YoshidaSymplecticConservation.lean:50:0: 'symplectic_composition' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/YoshidaSymplecticConservation.lean:51:0: 'symplectic_triple_composition' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8730/8791] Replayed Pilot.NoetherSymplecticConservation
info: Pilot/NoetherSymplecticConservation.lean:73:0: 'hamiltonian_energy_conservation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/NoetherSymplecticConservation.lean:74:0: 'noether_symmetry_conservation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/NoetherSymplecticConservation.lean:75:0: 'poisson_closed_symmetry_algebra' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8731/8791] Replayed Pilot.CartanKillingSemisimplicity
info: Pilot/CartanKillingSemisimplicity.lean:60:0: 'killing_bracket_anticomm' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CartanKillingSemisimplicity.lean:61:0: 'killing_orthogonal_ideal_invariance' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CartanKillingSemisimplicity.lean:62:0: 'killing_radical_ideal_invariance' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8732/8791] Replayed Pilot.SpinningManifoldConservation
info: Pilot/SpinningManifoldConservation.lean:74:0: 'skew_symmetric_trace_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:75:0: 'exterior_torque_is_skew_symmetric' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:76:0: 'spinning_state_velocity_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:77:0: 'spinning_norm_conservation' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/SpinningManifoldConservation.lean:78:0: 'spinning_norm_squared_rate_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8733/8791] Replayed Pilot.UltrametricStrongTriangle
info: Pilot/UltrametricStrongTriangle.lean:94:0: 'ultrametric_implies_metric_triangle' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/UltrametricStrongTriangle.lean:95:0: 'ultrametric_isosceles' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/UltrametricStrongTriangle.lean:96:0: 'ultrametric_ball_transitivity' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/UltrametricStrongTriangle.lean:97:0: 'ultrametric_intersecting_balls_center_distance' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8734/8791] Replayed Pilot.CoxeterReflectionInvariance
info: Pilot/CoxeterReflectionInvariance.lean:82:0: 'coxeter_reflection_root' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CoxeterReflectionInvariance.lean:83:0: 'coxeter_reflection_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CoxeterReflectionInvariance.lean:84:0: 'coxeter_reflection_involutive' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/CoxeterReflectionInvariance.lean:85:0: 'coxeter_reflection_isometry' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8735/8791] Replayed Pilot.BruhatTitsInvariance
info: Pilot/BruhatTitsInvariance.lean:90:0: 'affine_reflection_hyperplane_fixed' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/BruhatTitsInvariance.lean:91:0: 'affine_reflection_involutive' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/BruhatTitsInvariance.lean:92:0: 'affine_reflection_diff' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/BruhatTitsInvariance.lean:93:0: 'affine_reflection_isometry' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8736/8791] Replayed Pilot.AdelicProductFormula
info: Pilot/AdelicProductFormula.lean:61:0: 'archimedean_abs_mul' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/AdelicProductFormula.lean:62:0: 'archimedean_abs_inv' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/AdelicProductFormula.lean:63:0: 'finite_places_product_mul' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Pilot/AdelicProductFormula.lean:64:0: 'adelic_norm_product_multiplicative' depends on axioms: [propext, Classical.choice, Quot.sound]
ℹ [8788/8791] Replayed Pilot.LieRollingCacheStability
info: Pilot/LieRollingCacheStability.lean:102:0: 'Pilot.LieRollingCacheStability.lie_bracket_trace_cancellation_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:103:0: 'Pilot.LieRollingCacheStability.lie_algebra_so_antisymmetry_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:104:0: 'Pilot.LieRollingCacheStability.orthogonal_frobenius_norm_sq_preserved' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:105:0: 'Pilot.LieRollingCacheStability.rank1_skew_innovation_trace_zero' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:106:0: 'Pilot.LieRollingCacheStability.matrix_transposition_involution_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:107:0: 'Pilot.LieRollingCacheStability.cayley_damping_dissipation_monotone_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:108:0: 'Pilot.LieRollingCacheStability.discrete_lyapunov_stability_real' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
info: Pilot/LieRollingCacheStability.lean:109:0: 'Pilot.LieRollingCacheStability.rolling_cache_constant_memory' depends on axioms: [propext]
Build completed successfully (8791 jobs).)
| Formal Proof Modules Audited:                 439  Modules                                        |
| Total Theorems Formalized:                    2197 Theorems                                       |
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
| `AdamsSpectralSequenceProof` | 2 | `5590653a27af...c176` | FORMAL_SPEC_OK |
| `ArtinInductionTheoremProof` | 5 | `ee8195e808ba...70ef` | FORMAL_SPEC_OK |
| `ArtinReesLemmaProof` | 2 | `287ecb46d14f...1cf0` | FORMAL_SPEC_OK |
| `AtiyahSingerProof` | 3 | `0fc15aee1105...7ba2` | FORMAL_SPEC_OK |
| `BlochKatoConjectureProof` | 4 | `0b664504e227...1253` | FORMAL_SPEC_OK |
| `BochnerWeitzenbockProof` | 3 | `a3c7abc6afd5...1505` | FORMAL_SPEC_OK |
| `BottPeriodicityProof` | 3 | `72deaac540f7...18a2` | FORMAL_SPEC_OK |
| `BrauerInductionTheoremProof` | 4 | `1e77fb929c9c...6861` | FORMAL_SPEC_OK |
| `BurnsidePaQbProof` | 4 | `387faf7ba281...789f` | FORMAL_SPEC_OK |
| `CasimirInvariantProof` | 2 | `7f9111db3fde...1049` | FORMAL_SPEC_OK |
| `CayleyNormPreservation` | 2 | `058cad508a1c...1131` | FORMAL_SPEC_OK |
| `CayleyUnitarityProof` | 3 | `94423228c102...4f3b` | FORMAL_SPEC_OK |
| `ChernWeilInvarianceProof` | 2 | `e50e91875cf7...3d51` | FORMAL_SPEC_OK |
| `ChevalleyWarningTheoremProof` | 1 | `efc4f6d8d6a6...ee07` | FORMAL_SPEC_OK |
| `ChromaticConvergenceProof` | 5 | `06219f57de81...59ff` | FORMAL_SPEC_OK |
| `CliffordRepresentationTheoremProof` | 3 | `bfdeb92c522b...5cf6` | FORMAL_SPEC_OK |
| `CobordismTheoremProof` | 3 | `af97e9b60278...2183` | FORMAL_SPEC_OK |
| `ComplexBottPeriodicityProof` | 3 | `cf462b7ef899...4e7f` | FORMAL_SPEC_OK |
| `ContinuousCrossingBounds` | 5 | `7214c20ad5a6...8298` | FORMAL_SPEC_OK |
| `DeRhamCohomologyProof` | 3 | `b4ac24a6607d...7520` | FORMAL_SPEC_OK |
| `DiracIndexTheoremProof` | 3 | `42537377de29...22bb` | FORMAL_SPEC_OK |
| `DiscreteToContinuousBridge` | 5 | `1a5442f15cbe...60f3` | FORMAL_SPEC_OK |
| `DonaldsonThomasProof` | 3 | `e57bf7351e9b...1a96` | FORMAL_SPEC_OK |
| `DualQuaternionLieBracketProof` | 4 | `ee5b5965394b...1769` | FORMAL_SPEC_OK |
| `DualQuaternionMomentumProof` | 3 | `8ef208ce9f71...5419` | FORMAL_SPEC_OK |
| `FittingNilpotentTheoremProof` | 4 | `d0d2b2e9c396...9253` | FORMAL_SPEC_OK |
| `FrobeniusKernelTheoremProof` | 4 | `fa5d1f44b9b0...379c` | FORMAL_SPEC_OK |
| `GaussBonnetChernProof` | 2 | `bc37126fb871...74b2` | FORMAL_SPEC_OK |
| `GeodesicCompletenessProof` | 3 | `c0becfcf5bda...894c` | FORMAL_SPEC_OK |
| `GeodesicEnergyProof` | 2 | `4c85ff769e0a...59d6` | FORMAL_SPEC_OK |
| `GoerssHopkinsObstructionProof` | 5 | `39fd51eafc11...4d17` | FORMAL_SPEC_OK |
| `GromovWittenAxiomsProof` | 3 | `00316bef5734...4568` | FORMAL_SPEC_OK |
| `GrossHopkinsDualityProof` | 5 | `7564b84af547...f4d1` | FORMAL_SPEC_OK |
| `GrothendieckEtaleDualityProof` | 2 | `af1455268ab8...bc1b` | FORMAL_SPEC_OK |
| `GrothendieckRiemannRochProof` | 3 | `a3f49f794956...1ab0` | FORMAL_SPEC_OK |
| `GrushkoTheoremProof` | 5 | `919dc741691a...c6bb` | FORMAL_SPEC_OK |
| `GyroassociativeBracketProof` | 5 | `c26ed5345523...0291` | FORMAL_SPEC_OK |
| `GyrovectorCurvatureProof` | 3 | `4cbb2a35fac0...6826` | FORMAL_SPEC_OK |
| `GyrovectorHolonomyProof` | 3 | `4c150cd8d2d6...1150` | FORMAL_SPEC_OK |
| `HadamardCurvatureBoundProof` | 4 | `592ae08170d2...1e1e` | FORMAL_SPEC_OK |
| `HallSolvableSubgroupsProof` | 5 | `bd7c5022459f...e4b5` | FORMAL_SPEC_OK |
| `HardLefschetzProof` | 3 | `97db01384a6f...7105` | FORMAL_SPEC_OK |
| `HilbertNullstellensatzProof` | 1 | `890362d1bb45...9bf5` | FORMAL_SPEC_OK |
| `HirschPlotkinRadicalProof` | 3 | `2dc0b8f0e522...4efd` | FORMAL_SPEC_OK |
| `HirzebruchRiemannRochProof` | 4 | `e78ecec42e05...f477` | FORMAL_SPEC_OK |
| `HitchinIntegrableProof` | 3 | `9d1dc36fa0e7...0be1` | FORMAL_SPEC_OK |
| `HodgeDecompositionProof` | 3 | `0fccbaeffde3...f3be` | FORMAL_SPEC_OK |
| `HodgeIndexProof` | 3 | `382c1a360bfa...baa4` | FORMAL_SPEC_OK |
| `HodgeIndexTheoremProof` | 2 | `0205e3f0de0e...47cf` | FORMAL_SPEC_OK |
| `HurewiczTheoremProof` | 3 | `8b6f5d9642de...a002` | FORMAL_SPEC_OK |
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
| `KodairaSpencerProof` | 3 | `519a87ba0a74...f1da` | FORMAL_SPEC_OK |
| `KodairaVanishingProof` | 4 | `4bdd6ba8b7f4...dce6` | FORMAL_SPEC_OK |
| `KrullSchmidtTheoremProof` | 2 | `7a0fa1ad423c...6a1e` | FORMAL_SPEC_OK |
| `KrullsIntersectionTheoremProof` | 3 | `6c33a0007b8c...641b` | FORMAL_SPEC_OK |
| `KunnethFormulaProof` | 4 | `b3d11a1358d0...0f24` | FORMAL_SPEC_OK |
| `KuroshSubgroupTheoremProof` | 3 | `d4ddd5a35e49...e5b9` | FORMAL_SPEC_OK |
| `LeechSpherePackingProof` | 2 | `577734d2d10d...92ad` | FORMAL_SPEC_OK |
| `LefschetzHyperplaneProof` | 3 | `5aa0cf8d9599...da7f` | FORMAL_SPEC_OK |
| `MalcevSolvableTheoremProof` | 3 | `eba39e087c2d...1324` | FORMAL_SPEC_OK |
| `MaschkeSemisimplicityProof` | 4 | `653bb91f345f...6b44` | FORMAL_SPEC_OK |
| `MatryoshkaPolytopeProof` | 3 | `2ed514069ac0...6d13` | FORMAL_SPEC_OK |
| `MaurerCartanEquationProof` | 3 | `8daf80579b57...b881` | FORMAL_SPEC_OK |
| `MetricCompatibilityProof` | 4 | `42e1eb95029a...375f` | FORMAL_SPEC_OK |
| `MorseIndexTheoremProof` | 3 | `5f39b1a47772...5096` | FORMAL_SPEC_OK |
| `MotivicAdamsNovikovProof` | 5 | `6c573c3f4381...344e` | FORMAL_SPEC_OK |
| `MotivicAdamsSpectralSequenceProof` | 5 | `b2556d242036...a0d7` | FORMAL_SPEC_OK |
| `MotivicAffineGrassmannianSatakeProof` | 3 | `ccca4be985a3...951f` | FORMAL_SPEC_OK |
| `MotivicAnabelianGeometryProof` | 2 | `a249d290b14b...b411` | FORMAL_SPEC_OK |
| `MotivicAnalyticRingsProof` | 5 | `fc1ee2fb6660...8eeb` | FORMAL_SPEC_OK |
| `MotivicArthurSelbergProof` | 2 | `9559014fce2b...0224` | FORMAL_SPEC_OK |
| `MotivicBaumConnesProof` | 5 | `b111939b8c77...f978` | FORMAL_SPEC_OK |
| `MotivicBeilinsonLichtenbaumProof` | 5 | `5f0f2a867ce6...8fda` | FORMAL_SPEC_OK |
| `MotivicBerkovichSpectrumProof` | 5 | `f531f6550833...2282` | FORMAL_SPEC_OK |
| `MotivicBeyondEndoscopyProof` | 3 | `31edb74646ea...2e0e` | FORMAL_SPEC_OK |
| `MotivicBirchSwinnertonDyerProof` | 3 | `41163eaa25af...916b` | FORMAL_SPEC_OK |
| `MotivicBorcherdsSuperalgebraProof` | 1 | `32dbef06e790...d9df` | FORMAL_SPEC_OK |
| `MotivicCategoricalLanglandsGaitsgoryProof` | 2 | `6c642576ff5c...116d` | FORMAL_SPEC_OK |
| `MotivicChiralHomologyBeilinsonDrinfeldProof` | 1 | `1655c2b59a4c...a923` | FORMAL_SPEC_OK |
| `MotivicColmezTateConjectureProof` | 3 | `aabb2ebd05c1...ce64` | FORMAL_SPEC_OK |
| `MotivicCondensedMathematicsProof` | 2 | `137f1808bef0...b875` | FORMAL_SPEC_OK |
| `MotivicDeligneWeightFiltrationProof` | 5 | `cfd8e7e1ed97...bbcf` | FORMAL_SPEC_OK |
| `MotivicDerivedAlgebraicGeometryProof` | 5 | `1de745c6f120...0b7a` | FORMAL_SPEC_OK |
| `MotivicDiamondsEtaleCohomologyProof` | 5 | `5f658e9b2a6e...3dd5` | FORMAL_SPEC_OK |
| `MotivicDiamondsScholzeProof` | 5 | `b6cdec08d6d4...4b3a` | FORMAL_SPEC_OK |
| `MotivicEisensteinSeriesLanglandsProof` | 5 | `e551b9c6243f...f0f3` | FORMAL_SPEC_OK |
| `MotivicFarguesFontaineCurveProof` | 5 | `70f63cd85734...4b50` | FORMAL_SPEC_OK |
| `MotivicFarguesScholzeGeometrizationProof` | 5 | `b21313ba2c0c...d2dc` | FORMAL_SPEC_OK |
| `MotivicFarrellJonesProof` | 5 | `a05b142bc2f2...aa73` | FORMAL_SPEC_OK |
| `MotivicFontaineRingBdrProof` | 5 | `0e4b5f458034...0956` | FORMAL_SPEC_OK |
| `MotivicGeometricLanglandsProof` | 5 | `ad0dba578b21...bb34` | FORMAL_SPEC_OK |
| `MotivicGeometrizationLanglandsProof` | 5 | `1b1a38ffe5ff...b01c` | FORMAL_SPEC_OK |
| `MotivicGrossZagierProof` | 5 | `9ef44e0a2eba...da9a` | FORMAL_SPEC_OK |
| `MotivicHarderNarasimhanFFProof` | 5 | `a68fd2e4cce1...3f5b` | FORMAL_SPEC_OK |
| `MotivicHodgeStandardConjecturesProof` | 5 | `ddd079fa0078...0e08` | FORMAL_SPEC_OK |
| `MotivicHopfInvariantProof` | 5 | `ae875ff747c6...68e7` | FORMAL_SPEC_OK |
| `MotivicHopkinsMahowaldProof` | 5 | `358152a608a9...7091` | FORMAL_SPEC_OK |
| `MotivicHuberAdicSpacesProof` | 5 | `75c50bcb86f3...d8a0` | FORMAL_SPEC_OK |
| `MotivicIharaPoitouTateProof` | 5 | `d7855b3689e4...2eb0` | FORMAL_SPEC_OK |
| `MotivicInterUniversalTeichmullerProof` | 5 | `ae653dec7c3d...8bfe` | FORMAL_SPEC_OK |
| `MotivicIwasawaMainConjectureProof` | 5 | `752941709165...cedd` | FORMAL_SPEC_OK |
| `MotivicLandweberExactProof` | 5 | `96d8c47bd811...82b4` | FORMAL_SPEC_OK |
| `MotivicLanglandsArthurPacketsProof` | 5 | `f00e7f6beaf7...0e41` | FORMAL_SPEC_OK |
| `MotivicLanglandsCategoricalEquivalenceProof` | 5 | `d3fd251a6788...2700` | FORMAL_SPEC_OK |
| `MotivicLanglandsEisensteinCuspidalOrthogonalityProof` | 5 | `949e864e118f...c151` | FORMAL_SPEC_OK |
| `MotivicLanglandsEisensteinInductionProof` | 5 | `bbd1c6e068f0...1968` | FORMAL_SPEC_OK |
| `MotivicLanglandsFundamentalLemmaProof` | 5 | `ee311e94cc65...1da2` | FORMAL_SPEC_OK |
| `MotivicLanglandsGeometricEisensteinProof` | 5 | `20f87be9666f...bef4` | FORMAL_SPEC_OK |
| `MotivicLanglandsHeckeEigensheavesProof` | 5 | `3a2cdd009964...909c` | FORMAL_SPEC_OK |
| `MotivicLanglandsHitchinFibrationProof` | 5 | `bb87995e2d7e...0342` | FORMAL_SPEC_OK |
| `MotivicLanglandsIntertwiningOperatorsProof` | 4 | `d11ffcb860ba...db83` | FORMAL_SPEC_OK |
| `MotivicLanglandsKottwitzConjectureProof` | 5 | `eba3f77dd04e...406a` | FORMAL_SPEC_OK |
| `MotivicLanglandsKottwitzRapoportProof` | 5 | `61b2ff92cf1c...ad9e` | FORMAL_SPEC_OK |
| `MotivicLanglandsLanglandsDualityHitchinProof` | 5 | `ae6c062de94e...84c2` | FORMAL_SPEC_OK |
| `MotivicLanglandsRapoportZinkSpacesProof` | 5 | `b1bd614c1f22...b0ef` | FORMAL_SPEC_OK |
| `MotivicLanglandsReciprocityProof` | 5 | `3ea9ec144b53...e167` | FORMAL_SPEC_OK |
| `MotivicLanglandsResidueEisensteinProof` | 4 | `5eb49f786734...5270` | FORMAL_SPEC_OK |
| `MotivicLanglandsShimuraCohomologyProof` | 5 | `0ea48eed9ccf...e3d5` | FORMAL_SPEC_OK |
| `MotivicLanglandsSholzeWeinsteinGrassmannianProof` | 5 | `8364ebb394f1...beae` | FORMAL_SPEC_OK |
| `MotivicLanglandsVStacksPerversityProof` | 5 | `3f9614f6e147...11a1` | FORMAL_SPEC_OK |
| `MotivicLanglandsWhittakerSheavesProof` | 5 | `70afa389194c...fc89` | FORMAL_SPEC_OK |
| `MotivicLiquidVectorSpacesProof` | 5 | `f6957407e8e6...dcfd` | FORMAL_SPEC_OK |
| `MotivicMahowaldUncertaintyProof` | 5 | `54f218690971...1ebd` | FORMAL_SPEC_OK |
| `MotivicMonsterMoonshineProof` | 5 | `4658a08e994a...c85c` | FORMAL_SPEC_OK |
| `MotivicMoravaETheoryProof` | 5 | `6214a7a9d4b6...6eac` | FORMAL_SPEC_OK |
| `MotivicMoravaKTheoryProof` | 5 | `e0ccee61152b...b8cc` | FORMAL_SPEC_OK |
| `MotivicNilpotenceProof` | 5 | `88583384abe2...6206` | FORMAL_SPEC_OK |
| `MotivicNovikovConjectureProof` | 5 | `d2b496e2dc48...34f4` | FORMAL_SPEC_OK |
| `MotivicPerfectoidShimuraVarietiesProof` | 5 | `e7c7a70307c8...7390` | FORMAL_SPEC_OK |
| `MotivicPerfectoidTiltingProof` | 5 | `45c0b0b1451c...dff0` | FORMAL_SPEC_OK |
| `MotivicPeriodicityProof` | 5 | `2bf00b1557a9...ea07` | FORMAL_SPEC_OK |
| `MotivicPrismaticCohomologyProof` | 5 | `7a7c4b71f27f...744a` | FORMAL_SPEC_OK |
| `MotivicPrismatizationProof` | 5 | `6b39d20b8211...62d2` | FORMAL_SPEC_OK |
| `MotivicQuantumLanglandsProof` | 5 | `e5f7a22697c1...0a0a` | FORMAL_SPEC_OK |
| `MotivicQuillenLichtenbaumProof` | 5 | `65413f6e333b...b645` | FORMAL_SPEC_OK |
| `MotivicRavenelConjecturesProof` | 5 | `681d1ffc4c0a...8e84` | FORMAL_SPEC_OK |
| `MotivicRelativeLanglandsProof` | 5 | `0519f017952b...e420` | FORMAL_SPEC_OK |
| `MotivicSenTheoryProof` | 5 | `ccb1842a7c6b...bc21` | FORMAL_SPEC_OK |
| `MotivicShimuraTaniyamaProof` | 5 | `5fc85366a5f9...7ebd` | FORMAL_SPEC_OK |
| `MotivicSmallVStackProof` | 5 | `b35a28c47235...84dd` | FORMAL_SPEC_OK |
| `MotivicSpin8TrialityProof` | 5 | `0fd2502db7dc...5459` | FORMAL_SPEC_OK |
| `MotivicSteenrodAlgebraProof` | 5 | `dfad9734dfc6...5cce` | FORMAL_SPEC_OK |
| `MotivicTateConjectureProof` | 5 | `8845b9706077...c52b` | FORMAL_SPEC_OK |
| `MotivicTaylorWilesProof` | 5 | `f4d99db5d24c...6c0f` | FORMAL_SPEC_OK |
| `MotivicTodaBracketProof` | 5 | `ed4f3cd9704f...5cbd` | FORMAL_SPEC_OK |
| `MotivicVCohomologyProof` | 5 | `e30bdcf3a0b3...b812` | FORMAL_SPEC_OK |
| `MotivicWoodTheoremProof` | 5 | `6f990c5d4263...0a81` | FORMAL_SPEC_OK |
| `NakayamasLemmaProof` | 1 | `240bd38d08f9...38c4` | FORMAL_SPEC_OK |
| `NarasimhanSeshadriProof` | 5 | `8a07de534ab0...ef40` | FORMAL_SPEC_OK |
| `NielsenSchreierTheoremProof` | 5 | `d72567208cf4...0220` | FORMAL_SPEC_OK |
| `NoetherCoadjointOrbitProof` | 5 | `2933db3e01c7...c768` | FORMAL_SPEC_OK |
| `NovikovAdditivityProof` | 5 | `e446f8e3aeaa...2650` | FORMAL_SPEC_OK |
| `OrthoplexVolumeConservationProof` | 5 | `06de467acdc8...0d38` | FORMAL_SPEC_OK |
| `PoincareDualityProof` | 3 | `85aa3a2eb545...0744` | FORMAL_SPEC_OK |
| `PolytopeBarycentric` | 5 | `a64725688820...4272` | FORMAL_SPEC_OK |
| `PontryaginGeodesicControlProof` | 5 | `922af1c16be5...835a` | FORMAL_SPEC_OK |
| `QuillenMetricProof` | 5 | `0a1fe70ae8b6...0633` | FORMAL_SPEC_OK |
| `RecursiveSelfImprovementETH` | 5 | `78d748f25ade...c97f` | FORMAL_SPEC_OK |
| `RiemannianLieGroup` | 3 | `107b3405ab78...0f47` | FORMAL_SPEC_OK |
| `SchreierSimsAlgorithmProof` | 5 | `b8c0f38d58b3...b906` | FORMAL_SPEC_OK |
| `SchurZassenhausProof` | 5 | `29427066467c...a045` | FORMAL_SPEC_OK |
| `SchurZassenhausTheoremProof` | 5 | `29427066467c...a045` | FORMAL_SPEC_OK |
| `SchursLemmaProof` | 4 | `ddf4903c93ad...409a` | FORMAL_SPEC_OK |
| `SeibergWittenProof` | 5 | `0e2f7eba4d27...22bf` | FORMAL_SPEC_OK |
| `SerreDualityProof` | 5 | `e733d16ee344...99c7` | FORMAL_SPEC_OK |
| `SerreSpectralSequenceProof` | 5 | `edd451b1abe0...2b22` | FORMAL_SPEC_OK |
| `SerresCriterionNormalityProof` | 4 | `91d696556638...15d3` | FORMAL_SPEC_OK |
| `SymplecticFixedPointProof` | 5 | `317f15c168c9...8bcb` | FORMAL_SPEC_OK |
| `SymplecticGeodesicProof` | 2 | `1ee3d921a496...260a` | FORMAL_SPEC_OK |
| `SymplecticPhaseVolumeProof` | 5 | `1c611320d90b...5efb` | FORMAL_SPEC_OK |
| `ThomIsomorphismProof` | 5 | `a096e281a61a...5864` | FORMAL_SPEC_OK |
| `TitsAlternativeProof` | 5 | `ece02b9419dd...a05c` | FORMAL_SPEC_OK |
| `TrialityInvarianceProof` | 3 | `ff2066136b67...01ae` | FORMAL_SPEC_OK |
| `UhlenbeckCompactnessProof` | 5 | `5cb9a64d736d...f427` | FORMAL_SPEC_OK |
| `UnbiasedQuantizationProof` | 4 | `a10374d4aa8c...1eeb` | FORMAL_SPEC_OK |
| `VerlindeFormulaProof` | 5 | `c74b51780ee9...01f7` | FORMAL_SPEC_OK |
| `WedderburnArtinTheoremProof` | 3 | `d4360d1e1971...02e6` | FORMAL_SPEC_OK |
| `WhiteheadTheoremProof` | 5 | `56e49633babc...f17a` | FORMAL_SPEC_OK |
| `ZariskiMainTheoremProof` | 2 | `74d68e424b09...c8ea` | FORMAL_SPEC_OK |
| `AbelianSurfaceModularity` | 12 | `bc76bcd57d33...5128` | FORMAL_SPEC_OK |
| `AdamsSpectralSequenceProof` | 2 | `5590653a27af...c176` | FORMAL_SPEC_OK |
| `AdelicProductFormula` | 4 | `775decf339b2...7b95` | FORMAL_SPEC_OK |
| `AlgebraicCobordism` | 8 | `dde198569796...950d` | FORMAL_SPEC_OK |
| `ArakelovIntersection` | 7 | `467b0a6177dd...9517` | FORMAL_SPEC_OK |
| `ArtinInductionTheoremProof` | 5 | `ee8195e808ba...70ef` | FORMAL_SPEC_OK |
| `ArtinReesLemmaProof` | 2 | `287ecb46d14f...1cf0` | FORMAL_SPEC_OK |
| `AtiyahSingerProof` | 3 | `0fc15aee1105...7ba2` | FORMAL_SPEC_OK |
| `BassQuillen` | 8 | `17ddcb6694dd...1fb9` | FORMAL_SPEC_OK |
| `BeilinsonLichtenbaum` | 10 | `24ad39ff341d...b4e7` | FORMAL_SPEC_OK |
| `BeilinsonRegulatorConjecture` | 12 | `efd1e1193162...9da5` | FORMAL_SPEC_OK |
| `BirchSwinnertonDyer` | 6 | `f1b78ff8ae10...4eb3` | FORMAL_SPEC_OK |
| `BirchSwinnertonDyerConjecture` | 12 | `e3437a59d5a0...a7f7` | FORMAL_SPEC_OK |
| `BlochKatoConjectureProof` | 4 | `0b664504e227...1253` | FORMAL_SPEC_OK |
| `BlochKatoTamagawa` | 11 | `c8d88d356da1...5d10` | FORMAL_SPEC_OK |
| `BlochSuslin` | 8 | `f43de72229f6...2ad0` | FORMAL_SPEC_OK |
| `BochnerWeitzenbockProof` | 3 | `a3c7abc6afd5...1505` | FORMAL_SPEC_OK |
| `BottPeriodicityProof` | 3 | `72deaac540f7...18a2` | FORMAL_SPEC_OK |
| `BrauerInductionTheoremProof` | 4 | `1e77fb929c9c...6861` | FORMAL_SPEC_OK |
| `BruhatTitsInvariance` | 4 | `782c85d57e37...343f` | FORMAL_SPEC_OK |
| `BurnsidePaQbProof` | 4 | `387faf7ba281...789f` | FORMAL_SPEC_OK |
| `CartanKillingSemisimplicity` | 3 | `dd4858e554b8...4544` | FORMAL_SPEC_OK |
| `CasimirInvariant` | 2 | `4c429e6e8705...a875` | FORMAL_SPEC_OK |
| `CasimirInvariantProof` | 2 | `7f9111db3fde...1049` | FORMAL_SPEC_OK |
| `CayleyNormPreservation` | 2 | `058cad508a1c...1131` | FORMAL_SPEC_OK |
| `CayleyOrthogonal` | 3 | `6e639b46f5e2...9277` | FORMAL_SPEC_OK |
| `ChernWeilInvarianceProof` | 2 | `e50e91875cf7...3d51` | FORMAL_SPEC_OK |
| `ChevalleyWarningTheoremProof` | 1 | `efc4f6d8d6a6...ee07` | FORMAL_SPEC_OK |
| `ChromaticTower` | 8 | `4fd2ae7fef4e...cd79` | FORMAL_SPEC_OK |
| `CliffordRepresentationTheoremProof` | 3 | `bfdeb92c522b...5cf6` | FORMAL_SPEC_OK |
| `CobordismTheoremProof` | 3 | `af97e9b60278...2183` | FORMAL_SPEC_OK |
| `ColemanIntegration` | 11 | `3c4120ae6694...ff19` | FORMAL_SPEC_OK |
| `ComplexBottPeriodicityProof` | 3 | `cf462b7ef899...4e7f` | FORMAL_SPEC_OK |
| `CoxeterReflectionInvariance` | 4 | `ea9ef1966d2a...273a` | FORMAL_SPEC_OK |
| `DeRhamCohomologyProof` | 3 | `b4ac24a6607d...7520` | FORMAL_SPEC_OK |
| `DiracIndexTheoremProof` | 3 | `42537377de29...22bb` | FORMAL_SPEC_OK |
| `DonaldsonThomasProof` | 3 | `e57bf7351e9b...1a96` | FORMAL_SPEC_OK |
| `DualQuaternionLieBracketProof` | 4 | `ee5b5965394b...1769` | FORMAL_SPEC_OK |
| `ExteriorDerivativeNilpotent` | 1 | `85bbbdbd4282...3375` | FORMAL_SPEC_OK |
| `FaltingsHeightTheorem` | 11 | `34d7dce7f83d...52ad` | FORMAL_SPEC_OK |
| `FittingNilpotentTheoremProof` | 4 | `d0d2b2e9c396...9253` | FORMAL_SPEC_OK |
| `FontaineMazurConjecture` | 10 | `ca0aac6351a8...cfaa` | FORMAL_SPEC_OK |
| `FontaineMazurGeometric` | 6 | `84dc15186616...110f` | FORMAL_SPEC_OK |
| `FrobeniusKernelTheoremProof` | 4 | `fa5d1f44b9b0...379c` | FORMAL_SPEC_OK |
| `GaloisDeformationRing` | 6 | `bf1b155c4cb6...e520` | FORMAL_SPEC_OK |
| `GaussBonnetChernProof` | 2 | `bc37126fb871...74b2` | FORMAL_SPEC_OK |
| `GeodesicCompletenessProof` | 3 | `c0becfcf5bda...894c` | FORMAL_SPEC_OK |
| `GrassmannExterior` | 3 | `f2094daf662b...e7d6` | FORMAL_SPEC_OK |
| `GromovWittenAxiomsProof` | 3 | `00316bef5734...4568` | FORMAL_SPEC_OK |
| `GrossZagierFormula` | 12 | `f7747996088f...109e` | FORMAL_SPEC_OK |
| `GrothendieckEtaleDualityProof` | 2 | `af1455268ab8...bc1b` | FORMAL_SPEC_OK |
| `GrothendieckRiemannRoch` | 5 | `ed132ae0256d...13d4` | FORMAL_SPEC_OK |
| `GrothendieckRiemannRochProof` | 3 | `a3f49f794956...1ab0` | FORMAL_SPEC_OK |
| `GroupInvariants` | 2 | `2bfb8879a25e...fae9` | FORMAL_SPEC_OK |
| `GrushkoTheoremProof` | 5 | `919dc741691a...c6bb` | FORMAL_SPEC_OK |
| `HadamardCurvatureBoundProof` | 4 | `592ae08170d2...1e1e` | FORMAL_SPEC_OK |
| `HallSolvableSubgroupsProof` | 5 | `bd7c5022459f...e4b5` | FORMAL_SPEC_OK |
| `HardLefschetzProof` | 3 | `97db01384a6f...7105` | FORMAL_SPEC_OK |
| `HardyLittlewoodCircleMethod` | 8 | `3f3712d54887...391f` | FORMAL_SPEC_OK |
| `HilbertNullstellensatzProof` | 1 | `890362d1bb45...9bf5` | FORMAL_SPEC_OK |
| `HirschPlotkinRadicalProof` | 3 | `2dc0b8f0e522...4efd` | FORMAL_SPEC_OK |
| `HirzebruchRiemannRochProof` | 4 | `e78ecec42e05...f477` | FORMAL_SPEC_OK |
| `HitchinIntegrableProof` | 3 | `9d1dc36fa0e7...0be1` | FORMAL_SPEC_OK |
| `HodgeConjectureCycles` | 11 | `d4241e66f09e...5a38` | FORMAL_SPEC_OK |
| `HodgeDecompositionProof` | 3 | `0fccbaeffde3...f3be` | FORMAL_SPEC_OK |
| `HodgeIndexCore` | 2 | `0205e3f0de0e...47cf` | FORMAL_SPEC_OK |
| `HodgeIndexProof` | 3 | `382c1a360bfa...baa4` | FORMAL_SPEC_OK |
| `HodgeStarDuality` | 3 | `9a9cd7e9cb70...8925` | FORMAL_SPEC_OK |
| `HurewiczTheoremProof` | 3 | `8b6f5d9642de...a002` | FORMAL_SPEC_OK |
| `IwasawaMainConjecture` | 6 | `e58312dc9282...15ab` | FORMAL_SPEC_OK |
| `JordanHolderTheoremProof` | 3 | `8566a29a850f...00c3` | FORMAL_SPEC_OK |
| `KKSFormInvariance` | 4 | `bfb188cac93f...6ded` | FORMAL_SPEC_OK |
| `KhareWintenbergerLifting` | 8 | `93f20b6887c6...622f` | FORMAL_SPEC_OK |
| `KillingForm` | 3 | `8f8e26a61730...6df1` | FORMAL_SPEC_OK |
| `KodairaSpencerProof` | 3 | `519a87ba0a74...f1da` | FORMAL_SPEC_OK |
| `KodairaVanishing` | 8 | `4e80a2ef3cfc...3bb6` | FORMAL_SPEC_OK |
| `KodairaVanishingProof` | 4 | `4bdd6ba8b7f4...dce6` | FORMAL_SPEC_OK |
| `KrullSchmidtTheoremProof` | 2 | `7a0fa1ad423c...6a1e` | FORMAL_SPEC_OK |
| `KrullsIntersectionTheoremProof` | 3 | `6c33a0007b8c...641b` | FORMAL_SPEC_OK |
| `KunnethFormulaProof` | 4 | `b3d11a1358d0...0f24` | FORMAL_SPEC_OK |
| `KuroshSubgroupTheoremProof` | 3 | `d4ddd5a35e49...e5b9` | FORMAL_SPEC_OK |
| `LanglandsTunnellBaseChange` | 8 | `acfe3ee48254...9f17` | FORMAL_SPEC_OK |
| `LeechSpherePackingProof` | 2 | `577734d2d10d...92ad` | FORMAL_SPEC_OK |
| `LefschetzHyperplaneProof` | 3 | `5aa0cf8d9599...da7f` | FORMAL_SPEC_OK |
| `LieAlgebraInvariants` | 2 | `915bb5eeb4f2...5fa0` | FORMAL_SPEC_OK |
| `LieDerivation` | 2 | `ce0310ef6c27...a987` | FORMAL_SPEC_OK |
| `LieJacobiBCH` | 3 | `23c6d1ba6a27...b16e` | FORMAL_SPEC_OK |
| `LieRollingCacheStability` | 8 | `39de7187189d...2fac` | FORMAL_SPEC_OK |
| `MalcevSolvableTheoremProof` | 3 | `eba39e087c2d...1324` | FORMAL_SPEC_OK |
| `MarsdenWeinsteinReduction` | 7 | `b7a66b56f1e5...c972` | FORMAL_SPEC_OK |
| `MaschkeSemisimplicityProof` | 4 | `653bb91f345f...6b44` | FORMAL_SPEC_OK |
| `MatryoshkaPolytopeProof` | 3 | `2ed514069ac0...6d13` | FORMAL_SPEC_OK |
| `MaurerCartanEquationProof` | 3 | `8daf80579b57...b881` | FORMAL_SPEC_OK |
| `MazurTorsionTheorem` | 12 | `c51b49cb7da4...2a45` | FORMAL_SPEC_OK |
| `MetricCompatibilityProof` | 4 | `42e1eb95029a...375f` | FORMAL_SPEC_OK |
| `MilnorWittHomotopy` | 8 | `c79773bb3248...bc1a` | FORMAL_SPEC_OK |
| `ModularSymbolsManin` | 9 | `eb8aa3cbad97...23bd` | FORMAL_SPEC_OK |
| `MorseIndexTheoremProof` | 3 | `5f39b1a47772...5096` | FORMAL_SPEC_OK |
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
| `PoincareDualityProof` | 3 | `85aa3a2eb545...0744` | FORMAL_SPEC_OK |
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
| `YangMillsCurvature` | 2 | `b12b01192f89...2d3d` | FORMAL_SPEC_OK |
| `YoshidaSymplecticConservation` | 3 | `64e2e39500d5...389d` | FORMAL_SPEC_OK |
| `ZariskiMainTheoremProof` | 2 | `74d68e424b09...c8ea` | FORMAL_SPEC_OK |
