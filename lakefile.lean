import Lake
open Lake DSL

package "IMF" where
  version := v!"0.1.0"
  keywords := #["mathematics", "neural-memory", "formal-verification", "circuit-complexity"]

require mathlib from git "https://github.com/leanprover-community/mathlib4" @ "v4.33.1"

@[default_target]
lean_lib «ThesisVol1» where
  srcDir := "docs/thesis/volume_1_dimensional_spaces/proofs"
  roots := #[
    `AnticommutingSquareZeroSum,
    `CayleyOrthogonal,
    `CoadjointPairingClosure,
    `CommutingMatrixBracketZero,
    `GrassmannExterior,
    `HodgeIndexCore,
    `IdempotentMatrixComplement,
    `IsometricInvolutionOrthogonality,
    `IsotropicPerturbationInvariance,
    `LeftMultipliedCommutatorIdentity,
    `LieDerivation,
    `MatrixCommutatorJacobi,
    `MatrixExpNegCancel,
    `MatrixSelfPowerCommutatorZero,
    `MatrixTracePairingInvariance,
    `PoissonBracketJacobi,
    `PoissonCentralizerSubalgebra,
    `SkewMatrixBracketAndTrace,
    `SymmetricMatrixDotSwap,
    `SymplecticBilinear,
    `SymplecticInvariance,
    `SymplecticMatrixProductClosure,
    `TracePairingRadicalIdeal
  ]

@[default_target]
lean_lib «ThesisVol2» where
  srcDir := "docs/thesis/volume_2_higher_dimensional_spaces/proofs"
  roots := #[
    `AffineHyperplaneReflectionIsometry,
    `E8RootNormInvariants,
    `FiniteGroupLagrangeAndPowCard,
    `HyperplaneReflectionIsometry,
    `MultiplicativeValuationFinsetProduct,
    `SkewGeneratorOrthogonalityAndTorque,
    `TopKRoutingRatioAndMetricFacts,
    `UltrametricStrongTriangle,
    `WelchBoundRatioPositivity
  ]

@[default_target]
lean_lib «ThesisVol3» where
  srcDir := "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs"
  roots := #[
    `AdditiveMapToRingFacts,
    `AdditiveSplitRankInequalities,
    `AffineProductLowerBoundAndPairNe60,
    `AffineThreePlusFourAndSumBound,
    `BiadditiveGroupPairingFacts,
    `BinarySetPartitionAndErrorMargin,
    `CatalanSmallValuesAndEvenIndexMap,
    `CurveGenusEulerAndCoverBounds,
    `DoubleDimensionParityAndProductPos,
    `FilteredDimensionSubspaceBounds,
    `FourFactorRealProductOverSquare,
    `GeneratorObstructionRankEquality,
    `GradedGroupDegreeThresholdZero,
    `HigherChowBidegreeOffsetArithmetic,
    `LinearGenusPointBoundMonotonicity,
    `MixedRealNatProductOverSquarePos,
    `ModEightPeriodicityArithmetic,
    `MultiplicativeBilinearPairingFacts,
    `NatIntIdentityFacts,
    `PairWeightGapArithmetic,
    `PositiveSlopeLinearGrowth,
    `RightAdditiveToMultiplicativeEval,
    `SignDistinctionAndGeTwoSubOne,
    `SimplicialTruncationGapArithmetic,
    `SmallPrimeSetAndMod24Checks,
    `SymmetricBiadditivePairingFacts,
    `TorusGenusTwoBettiArithmetic,
    `TruncatedSubtractionDefectBounds,
    `TwoBranchFactorAndDiffOne,
    `UnitSignSquareAndMod11Check
  ]

@[default_target]
lean_lib «ThesisVol4» where
  srcDir := "docs/thesis/volume_4_memory_in_silicon/proofs"
  roots := #[
    `BankConflictFreeIndexing,
    `StrictTransitivityAndMinBound
  ]

@[default_target]
lean_lib «ProofsIMF» where
  srcDir := "proofs/lean/IMF"
  roots := #[`KTheoryDBrane]

@[default_target]
lean_lib «IMF» where
  srcDir := "lean"
  roots := #[
    `BasicMatrixLemmas,
    `BidegreeArithmeticAndDifferentialNilpotence,
    `BilinearFormExpansion,
    `CasimirInvariantProof,
    `CayleyNormPreservation,
    `ChainComplexDifferentialFacts,
    `CharacterDualIdentities,
    `CharacterIdentities,
    `ChevalleyWarningTheoremProof,
    `CliffordRepresentationTheoremProof,
    `CommutativeRingIdentities,
    `CommutatorSubgroupFacts,
    `ComplexityFoundations,
    `DirectSumComponentFacts,
    `FrobeniusKernelTheoremProof,
    `GeodesicEnergyProof,
    `HilbertNullstellensatzProof,
    `HodgeIndexTheoremProof,
    `HolographicNormInvariant,
    `HomologicalComplexDifferentialFacts,
    `IMF.Architecture70BSpec,
    `IMF.CognitiveFlowSpec,
    `IMF.ContractionMappingBound,
    `IMF.ETHUncrossingSpec,
    `IMF.EmaConvexityBound,
    `IMF.GossetAndHoneycombSpec,
    `IMF.HardwareFusedDequantSpec,
    `IMF.IMFFileFormatSpec,
    `IMF.MatrixNormFacts,
    `IMF.NestedHypercubeCell,
    `IMF.NormIsometryAndNatBounds,
    `IMF.OrthogonalClutchSpec,
    `IMF.Polydecakon14DSpec,
    `IMF.PolydokonSpec,
    `IMF.PolytopeOrderFacts,
    `IMF.RussianDollCrossPolytopeSpec,
    `IMF.SpeculativeAcceptanceSpec,
    `IMF.SystemInvariantArithmetic,
    `IdealPowerMonotonicity,
    `InnerProductIsometryFacts,
    `InnerProductNonnegativity,
    `InnerProductSpaceFacts,
    `IntegralClosednessFacts,
    `JordanHolderTheoremProof,
    `LeechSpherePackingProof,
    `LegendreSlopeInvolution,
    `LieAlgebraIdentities,
    `MaschkeSemisimplicityProof,
    `MatrixTraceFacts,
    `MatryoshkaPolytopeProof,
    `MetricSpaceAndConvexityFacts,
    `MetricSpaceFacts,
    `MonoidalPentagonApplication,
    `NakayamasLemmaProof,
    `NilpotencyClosureFacts,
    `NilpotentGroupFacts,
    `NoetherianModuleFacts,
    `PvsNPDecomposition,
    `QuadraticFormScalingFacts,
    `RiemannianLieGroup,
    `RingMagnetNeutralPlaneProof,
    `SchursLemmaProof,
    `SylowTheoremApplications,
    `SymplecticSkewSymmetry,
    `UnitQuaternionNormFacts,
    `WedderburnArtinTheoremProof,
    `ZariskiMainTheoremProof
  ]
