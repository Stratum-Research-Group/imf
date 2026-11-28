# IMF File Format v2 Standard & Kernel Upgrade Roadmap
**System Document:** IMF-SPEC-CONTAINER-V2  
**Target Revision:** IMF Binary Format v2 (Aligning with WEFT-8 / WEFT-9 Sub-Bit Containers)  
**Status:** Engineering Proposal & Transition Specification  

---

## 1. Motivation: Aligning IMF with Next-Gen WEFT Containers

The legacy IMF container specification (v1) was defined around raw linear tensors with basic uint32 bitboard packings. However, the latest generation of WEFT models (`GenerationBeta_WEFT7` and `GenerationGamma_WEFT8`) introduce:
1. **Multi-Scale Factorizations:** LittleBit-2 low-rank orthogonal factors $(U_b, V_b)$ accompanied by tri-scale vectors $(h, l, g)$.
2. **Dual-SVID Bitplane Multiplexing:** Separate bitplanes for positive and negative magnitude polarities.
3. **Sparse Expert Codebooks:** Polytope lattice codebooks indexing $E_8$ Gosset and Leech $\Lambda_{24}$ sphere packings directly.
4. **Zero-Copy Memory-Mapped Chunking:** Alignment to 4KB/64KB OS page boundaries for instant kernel paging.

This standard upgrades the native `.imf` file format to **IMF Standard v2 (`IMF2\x01`)**, establishing bit-for-bit compatibility with advanced WEFT sub-bit representations while adding native formal verification metadata and Lean 4 proof certificates directly in the container header.

---

## 2. IMF Binary Container v2 (`.imf` v2) Specification

### 2.1 File Header Layout (128-Byte Aligned)
The container begins with a strictly aligned 128-byte primary header:

```
+--------------------------------------------------------------------------------------------------+
|                                  IMF v2 CONTAINER HEADER (128 BYTES)                             |
+-------------------+--------------------+--------------------+------------------------------------+
| Offset (Bytes)    | Type               | Field Name         | Description                        |
+-------------------+--------------------+--------------------+------------------------------------+
| 0x00 - 0x07       | char[8]            | magic              | b"IMFMOD\x02\x00"                  |
| 0x08 - 0x0B       | uint32_t           | version            | 0x00000002                         |
| 0x0C - 0x0F       | uint32_t           | header_size        | 0x00000080 (128 bytes)             |
| 0x10 - 0x17       | uint64_t           | json_meta_offset   | Byte offset to JSON Metadata Index |
| 0x18 - 0x1F       | uint64_t           | json_meta_length   | Length of JSON Metadata block      |
| 0x20 - 0x27       | uint64_t           | tensor_data_offset | Byte offset to Tensor Payloads     |
| 0x28 - 0x2F       | uint64_t           | tensor_data_length | Total byte length of data payloads |
| 0x30 - 0x37       | uint64_t           | total_file_size    | Complete file size in bytes        |
| 0x38 - 0x3B       | uint32_t           | tensor_count       | Total number of tensors in file    |
| 0x3C - 0x3F       | uint32_t           | flags              | Compression & lattice flags        |
| 0x40 - 0x47       | uint64_t           | proof_cert_offset  | Offset to Lean 4 Proof Certificate |
| 0x48 - 0x4F       | uint64_t           | proof_cert_length  | Length of Proof Certificate block  |
| 0x50 - 0x53       | uint32_t           | payload_crc32      | CRC32 checksum over tensor data    |
| 0x54 - 0x7F       | uint8_t[44]        | reserved           | Zero-padded for future extensions  |
+-------------------+--------------------+--------------------+------------------------------------+
```

### 2.2 Supported Encodings & Codecs (v2 Expansion)

| Codec ID | Constant Name | Storage Representation | Target Architecture |
| :--- | :--- | :--- | :--- |
| `0x01` | `ENCODING_RAW_BIT` | 1-bit binary factors packed 32-bit (uint32 bitboards) | AVX-512 / Blackwell bitboard |
| `0x02` | `ENCODING_PLQ_E8` | 8D Gosset Polytope Lattice Indices (240 roots) | Blackwell SM 12.0 Lattice Sieve |
| `0x03` | `ENCODING_PLQ_LEECH24`| 24D Leech Lattice Indices ($\Lambda_{24}$ sphere packing) | 100B MoPE Expert Routing |
| `0x04` | `ENCODING_LITTLEBIT_2`| Factorized Dual-SVID: $(U_{\text{pack}}, V_{\text{pack}}, h, l, g)$ | SOTA WEFT-7 / WEFT-8 Models |
| `0x05` | `ENCODING_FP4_E2M1` | 4-bit floating point (Blackwell native NV_FP4) | SM 12.0 Tensor Cores |
| `0x06` | `ENCODING_INT4_LATTICE`| 4-bit signed integer packed 2 per byte | General low-precision inference |
| `0x07` | `ENCODING_FLOAT16_SCALES`| 16-bit IEEE Float scale factors | Scale vectors & biases |
| `0x08` | `ENCODING_BFLOAT16` | 16-bit Brain Float | Continuous activations |
| `0x09` | `ENCODING_FLOAT32` | 32-bit IEEE Single Precision | Continuous activations / norms |

### 2.3 JSON Metadata Index Schema (64KB Page-Aligned)
The JSON metadata block located at `json_meta_offset` is formatted as UTF-8 JSON padded to a 4,096-byte boundary:

```json
{
  "format": "IMF_v2",
  "model_type": "polytope_lattice_transformer",
  "architecture": {
    "num_layers": 32,
    "hidden_size": 4096,
    "num_attention_heads": 32,
    "num_key_value_heads": 8,
    "quantization_regime": "PLQ-1.58",
    "effective_bits_per_weight": 1.625
  },
  "tensors": [
    {
      "name": "layers.0.attention.wq_factorized",
      "encoding": "ENCODING_LITTLEBIT_2",
      "shape": [4096, 4096],
      "rank": 64,
      "num_paths": 2,
      "payload_offset": 0,
      "payload_bytes": 131072,
      "scales": {
        "h_shape": [4096],
        "l_shape": [64],
        "g_shape": [4096]
      }
    }
  ],
  "formal_proof_certificate": {
    "module": "IMF.PolytopeSparsity",
    "theorems": ["plq_voronoi_bounded", "sphere_packing_optimal"],
    "kernel_verified": true,
    "axioms_used": 0
  }
}
```

---

## 3. Kernel & Engine Upgrade Roadmap

### Milestone 1: Zero-Copy WEFT-to-IMF2 Streaming Ingestion
- **Objective:** Upgrade `imf/weft_to_imf_converter.py` to directly stream sharded WEFT models (`GenerationBeta_WEFT7`, `GenerationGamma_WEFT8`) into IMF2 containers without materializing uncompressed FP16 matrices.
- **Engine Optimization:** Incorporate `io_uring` direct splice rings to stream bitboard chunks from NVMe directly into `.imf` binary payloads.

### Milestone 2: Native NV_FP4 Tensor Core Kernel Integration
- **Objective:** Author SM 12.0 PTX microkernels for Blackwell's native FP4 (`E2M1`) execution mode.
- **Expected Speedup:** 2.1x throughput improvement over INT8 bitboards on dense projection layers, reducing VRAM usage to $\sim 4.2 \text{ GB}$ for 27B-parameter models.

### Milestone 3: Dynamic Adaptive SQPOLL Ring Polling
- **Objective:** Upgrade Linux 6.18+ io_uring microkernels with `IORING_SETUP_COOP_TASKRUN` and adaptive sleep timers to reduce idle CPU utilization from $1.8\%$ to $< 0.1\%$ during server standby.

---

## 4. Migration Plan for Existing `.imf` Checkpoints

| Existing Checkpoint | Current Format | Target Migration | Target Compression Scheme |
| :--- | :--- | :--- | :--- |
| `imf_foundation_1b.imf` | IMF v1 (raw bitboards) | IMF v2 | `ENCODING_LITTLEBIT_2` (Dual-Path) |
| `imf_foundation_7b_gosset.imf` | IMF v1 (Gosset) | IMF v2 | `ENCODING_PLQ_E8` ($E_8$ Voronoi) |
| `imf_70b_plq_architecture.imf` | IMF v1 (PLQ) | IMF v2 | `ENCODING_PLQ_LEECH24` ($\Lambda_{24}$ MoPE) |
| `llama_3.3_70b_reasoning_core.imf` | IMF v1 (sparse) | IMF v2 | `ENCODING_LITTLEBIT_2` (Rank-128) |
| `qwen_2.5_72b_reasoning_core_full.imf`| IMF v1 (sparse) | IMF v2 | `ENCODING_LITTLEBIT_2` (Rank-128) |
