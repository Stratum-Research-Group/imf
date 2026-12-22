"""
IMF: Interaction Primitive Families & Higher-Dimensional Polytope Virtual Grid Memory.
Core exports:
- FusedSAVGLayer: Triton-accelerated Symmetric-Antisymmetric Virtual Grid Attention
- ConfigurablePolytopeConnector: Higher-Dimensional Polytope Landmark Connectors
- HigherAritySimplexBinding: Arity-3 and Arity-4 CP-factorized simplex tensor bindings
- SAVGScanFunction: Autograd functional interface for SAVG scan
"""

import os

os.environ.setdefault("TRITON_DEFAULT_FP_FUSION", "1")

__version__ = "2.0.0"
__all__ = [
    "FusedSAVGLayer",
    "MultiHeadSAVGLayer",
    "SAVGScanFunction",
    "pytorch_reference_savg_scan",
    "ConfigurablePolytopeConnector",
    "HigherAritySimplexBinding",
    "ContinuousSimplexConvolutionalBinding",
    "SU2GaugeSimplicialComplex",
    "AdaptivePolytopeSubdivision",
    "ContinuousLieGroupSSM",
    "IMFOmniBlock",
    "HyperbolicPolytopeTiling",
    "BPETokenizer",
    "CodeBPETokenizer",
    "PolytopeMixtureOfExperts",
    "PolytopeExpert",
    "IMFJointReconPredictorLM",
    "BidirectionalCutReasoning",
]

_LAZY_IMPORTS = {
    "FusedSAVGLayer": ("triton_savg_kernel", "FusedSAVGLayer"),
    "SAVGScanFunction": ("triton_savg_kernel", "SAVGScanFunction"),
    "pytorch_reference_savg_scan": ("triton_savg_kernel", "pytorch_reference_savg_scan"),
    "MultiHeadSAVGLayer": ("multihead_savg", "MultiHeadSAVGLayer"),
    "ConfigurablePolytopeConnector": ("polytope_connector", "ConfigurablePolytopeConnector"),
    "HigherAritySimplexBinding": ("higher_arity_simplex", "HigherAritySimplexBinding"),
    "ContinuousSimplexConvolutionalBinding": ("higher_arity_simplex", "ContinuousSimplexConvolutionalBinding"),
    "SU2GaugeSimplicialComplex": ("imf.gauge_polytope_complex", "SU2GaugeSimplicialComplex"),
    "AdaptivePolytopeSubdivision": ("imf.adaptive_mesh_refinement", "AdaptivePolytopeSubdivision"),
    "ContinuousLieGroupSSM": ("imf.continuous_lie_ssm", "ContinuousLieGroupSSM"),
    "IMFOmniBlock": ("imf.omni_block", "IMFOmniBlock"),
    "HyperbolicPolytopeTiling": ("imf.hyperbolic_polytope_tiling", "HyperbolicPolytopeTiling"),
    "BPETokenizer": ("imf.bpe_tokenizer", "BPETokenizer"),
    "CodeBPETokenizer": ("imf.code_bpe_tokenizer", "CodeBPETokenizer"),
    "PolytopeMixtureOfExperts": ("imf.polytope_moe", "PolytopeMixtureOfExperts"),
    "PolytopeExpert": ("imf.polytope_moe", "PolytopeExpert"),
    "IMFJointReconPredictorLM": ("imf.joint_recon_predictor", "IMFJointReconPredictorLM"),
    "BidirectionalCutReasoning": ("imf.eth_cut_reasoning", "BidirectionalCutReasoning"),
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        import importlib
        module_name, attr_name = _LAZY_IMPORTS[name]
        module = importlib.import_module(module_name)
        value = getattr(module, attr_name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
