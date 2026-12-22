"""
imf/imf_constants.py
Torch-free constants for the Interaction Model Foundations (.imf) binary container.
"""

# Container Magic Constants
IMF_MAGIC = 0x494D4601          # Legacy alias
IMF_V1_MAGIC = 0x494D4601       # b"IMF\x01"
IMF_V1_VERSION = 1

IMF_V2_MAGIC = b"IMFMOD\x02\x00"  # char[8]
IMF_V2_VERSION = 2
IMF_V2_HEADER_SIZE = 128

# Supported Encodings (v1 & v2 Unified)
ENCODING_RAW_BIT = 1          # 1-bit binary factor (±1 packed 8 or 32 per word)
ENCODING_PLQ_E8 = 2           # 8D Gosset Polytope Lattice Indices (240 roots)
ENCODING_PLQ_LEECH24 = 3      # 24D Leech Lattice Indices (Lambda_24 sphere packing)
ENCODING_LITTLEBIT_2 = 4      # Factorized Dual-SVID: (U_pack, V_pack, h, l, g)
ENCODING_FP4_E2M1 = 5         # 4-bit floating point (Blackwell native NV_FP4)
ENCODING_INT4_LATTICE = 6     # 4-bit packed signed integer [-8, 7]
ENCODING_FLOAT16_SCALES = 7   # 16-bit float scales (h, l, g)
ENCODING_BFLOAT16 = 8         # 16-bit brain float
ENCODING_FLOAT32 = 9          # 32-bit continuous float
ENCODING_INT8_BLOCK = 10      # 8-bit signed integer with block scales

# Legacy alias compatibility
ENCODING_INT4 = ENCODING_INT4_LATTICE
ENCODING_INT8 = ENCODING_INT8_BLOCK
