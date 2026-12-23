# IMF System Architecture & Complete Sub-Bit Operations Manual

**Author**: Nicholas Charles Mynhardt (Stratum Research Group)  
**System Target**: AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (16GB GDDR7, Blackwell SM 12.0) | CUDA / Triton 3.9 | Lean 4 `v4.33.1`  
**Specification Level**: Verified Research & Local Inference Runtime  

---

## 1. Architectural Overview

**Interaction Primitive Families (IMF)** unifies continuous Lie-algebraic neural memory (`Sym² ⊕ Λ²`), sub-bit Polytope Lattice Quantization (`PLQ` in $E_8$ and Leech $\Lambda_{24}$), a closed-loop GWT/IIT cognitive architecture, and Lean 4 + Mathlib (`v4.33.1`) formal verification on local consumer silicon.

```text
+---------------------------------------------------------------------------------------+
|                                    USER INTERFACES                                    |
|   +------------------------------------+    +-------------------------------------+   |
|   |   IMF MSS Void (tools/metis-vscode)|    |   CLI / OpenAI-Compatible Clients   |   |
|   |  - 3D WebGL E8/Leech Visualizer    |    |  - Hermes Agent /repl / TUI Monitor |   |
|   |  - Lean 4 AST Gutter Badges        |    |  - Cognitive Mind Rewind (WAL DB)   |   |
|   +-----------------+------------------+    +------------------+------------------+   |
|                     |                                          |                      |
|                     +--------------------+---------------------+                      |
|                                          | HTTP / SSE (Port 8092)                     |
+------------------------------------------v--------------------------------------------+
|                               IMF UNIFIED INFERENCE SERVER                            |
|                          (scripts/serve_openai_compatible_api.py)                     |
|  - /v1/chat/completions (SSE & Sync)         - /v1/sandbox/execute (IsolatedSandbox)  |
|  - /v1/council/debate (CouncilModel)         - /v1/sandbox/diff (Monaco FastApply)    |
|  - /v1/megagym/routine (6.25B Ledger)        - /v1/troubleshoot/pipeline              |
|  - /v1/verify/lean (Lean 4 v4.33.1)          - /v1/embeddings (576D Manifold)         |
+------------------------------------------+--------------------------------------------+
                                           |
+------------------------------------------v--------------------------------------------+
|                 REGISTERED MODEL INVENTORY (17 NATIVE + 13 DOMAIN SQUADS)             |
|  • Core IMF (.imf v1/v2): imf-council-model, imf-foundation-1.14b, imf-70b-plq,       |
|    imf-foundation-7b-gosset (v1/v2), imf-100b-leech-mope (v1/v2), imf-drafter-15m-v2  |
|  • Reasoning Cores (.imf): llama-3.3-70b-core, qwen-2.5-72b-core                      |
|  • WEFT Sub-Bit (.weft / AVX-512): weft2-extended-rlvr, weft2-tool-grpo, weft2-sft-15k|
|    weft3-tool-grpo (VNNI), weft4-foundation-5k (BF16), weft5-extended-rlvr (BITALG)   |
|  • 13 Tri-Generational Squads (-a/-b/-c): coders, planners, itsec, reverse, chemistry,|
|    math, bio, genomics, medical, physics, systems, robotics, multimodal               |
+---------------------------------------------------------------------------------------+
```

---

## 2. Cognitive Architecture (GWT / IIT & 5-Phase Flow)

1. **6-Stage GWT/IIT Closed Loop (`imf/cognitive_closed_loop.py` + `imf/cognitive_state_store.py`)**:
   - *Stage 1*: Exteroception + Interoception (RTX 5060 Ti VRAM + Lean 4 `0 sorry` status).
   - *Stage 2*: Predictive Surprise Detection ($\Delta H > 0.03$).
   - *Stage 3*: Winner-Take-All Attentional Ignition (`focal_object`).
   - *Stage 4*: Global Workspace Broadcast across specialist roles.
   - *Stage 5*: Metacognitive Interrogation (`Observer Check → Devil's Advocate → Grounded Synthesis`).
   - *Stage 6*: Specious-Present Continuity & append-only SQLite WAL commit (`data/cognitive_state/cognitive_loop.db`).
2. **Real-Engine Council Deliberation (`imf/council_orchestrator.py`)**:
   - Invokes `get_engine()` (`checkpoints/imf_foundation_1b.imf`) across `<setup>`, `<struggle>` (Proposer/Auditor), `<release>` (Verifier), and executes `<flow>` verification code in `IsolatedSandbox` with real process exit codes.
3. **Lean 4–Verified 5-Phase Flow (`lean/IMF/CognitiveFlowSpec.lean`, `imf/cognitive_engine.py`)**:
   - Formalizes `<setup> → <struggle> → <release> → <flow> → <recovery>` and proves monotonic transition ranks and deterministic bottleneck recovery (`0 sorry`).

---

## 3. Silicon Kernels, Monograph Volumes I–IV & MegaGym Verification

- **Custom Kernels**: `175` CUDA (`csrc/*.cu`), `112` C++ (`csrc/*.cpp`), `292` compiled `.so` libraries, and `213` `@triton.jit` Python modules (`0.050 ms` custom CUDA $\mathfrak{so}(4)^8$ Cayley rotor; `382.20 GB/s` Triton Poincaré SwiGLU; `liburing` `IORING_OP_READ_FIXED` + `cudaHostRegister` zero-copy NVMe→VRAM at `2.134–3.683 GB/s`; `memfd_create` atomic Council SHM ring).
- **Monograph Series (*The Sacred Sanctum*, `docs/thesis/`)**:
  - **Volume I ($d \le 4$)**: `26` Mathlib modules, `19` verified worked examples (`verify_vol1_worked_examples.py`).
  - **Volume II ($4 < d \le 24$)**: `9` Mathlib modules, `17` verified worked examples (`verify_vol2_worked_examples.py`).
  - **Volume III ($d \to \infty$)**: `50` Mathlib modules, `3` verified worked examples (`verify_vol3_worked_examples.py`).
  - **Volume IV (*Memory in Silicon*)**: `16,190` lines across `177+` chapters, `2` Mathlib modules, `3` verified worked examples (`verify_vol4_worked_examples.py`).
- **Lean 4 (`v4.33.1`) & MegaGym Corpus**:
  - **454+ Lean 4 modules** (`211` in `lean/`, `156` in `lean_pilot/Pilot/`, `87` in `docs/thesis/`), `0 sorry`, `0` custom axioms (`propext`, `Classical.choice`, `Quot.sound` per `AXIOMS.md`), classified under `PROVED`, `MODEL`, `STATED` (`proof_wanted`), and `NOTES` / `keep-core`.
  - **28,000,000 generated step records** across **28 blocks** (`0.0875%` of the 32B horizon; status `generated_step_records_unverified`, archives not committed; 1,102 further blocks are `placeholder_telemetry_scaffold`), audited every 15 minutes by `imf-megagym-verifier.timer`.

---

## 4. API Endpoints Specification (Port 8092)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Live GPU VRAM, checkpoint SHA-256, and server health. |
| `GET` | `/v1/models` | OpenAI-compatible catalog (`17` native containers + `52` domain squad aliases). |
| `POST` | `/v1/chat/completions` | SSE streaming (`text/event-stream`) and synchronous completions. |
| `POST` | `/v1/council/debate` | Multi-phase `CouncilModel` deliberation + `IsolatedSandbox` verification. |
| `POST` | `/v1/sandbox/execute` | Isolated subprocess execution returning stdout, stderr, and real exit codes. |
| `POST` | `/v1/sandbox/diff` | Unified diff generation for in-editor Monaco `FastApply`. |
| `GET` | `/v1/megagym/routine` | Live `IMF_32B_GRAND_CORPUS_MANIFEST.json` & Parquet lake telemetry. |
| `GET` | `/v1/troubleshoot/pipeline` | Diagnostic supervisor and self-healing status. |
| `POST` | `/v1/verify/lean` | On-demand Lean 4 `v4.33.1` kernel and axiom check. |
| `POST` | `/v1/embeddings` | 576-dimensional manifold embeddings from `imf-foundation-1.14b`. |
