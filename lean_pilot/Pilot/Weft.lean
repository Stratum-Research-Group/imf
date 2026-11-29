import Mathlib
import Pilot.Weft.WeftEntropyGate
import Pilot.Weft.WeftLittleBitSpectral
import Pilot.Weft.WeftDualPathAlignment
import Pilot.Weft.WeftBitboardTheorems
import Pilot.Weft.WeftTreeAttentionTheorems
import Pilot.Weft.WeftMoERoutingInvariants
import Pilot.Weft.WeftPolytopeMoEInvariants
import Pilot.Weft.WeftAsymptoticBPW

/-!
# Pilot Formalization: WEFT Sub-Bit Foundations & Architecture Suite

Root module aggregating the machine-certified Mathlib proofs of the WEFT
(Weight-Embedding Factorization Technology) sub-bit architecture:
- `Pilot.Weft.EntropyGate`: Speculative decoding speedup and adaptive gating invariants.
- `Pilot.Weft.LittleBit`: Singular value decomposition and power-law spectral truncation bounds.
- `Pilot.Weft.DualPath`: Dual-path low-rank matrix projection and residual triangle bounds.
- `Pilot.Weft.Bitboard`: Discrete bitboard encoding, popcount symmetries, and ternary bounds.
- `Pilot.Weft.TreeAttention`: Hierarchical tree attention and causal prefix preservation.
- `Pilot.Weft.MoE`: Mixture-of-experts routing, capacity factors, and load balancing invariants.
- `Pilot.Weft.PolytopeMoE`: Cross-polytope L1 ball convexity and nested chamber scaling.
- `Pilot.Weft.AsymptoticBPW`: Asymptotic bits-per-weight information bounds and rate-distortion theory.

All proofs in this suite are kernel-checked with 0 sorry and standard Mathlib foundational axioms.
-/
