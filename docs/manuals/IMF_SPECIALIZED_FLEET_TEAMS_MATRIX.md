# Sovereign IMF Specialized Fleet Teams Matrix: Tri-Generational Architecture (A, B, C)

**Stratum Research Group • Nicholas Charles Mynhardt • Apache-2.0**  
**Specification Version:** 4.0.0 (Tri-Generational Roster: Olds vs Middle-Age vs Frontier SOTA)  
**Mount Source:** `/run/media/akarta/AI/models` (Class A, Class B, Specialized, Gen Beta/Gamma, 493 Shards)  
**Hardware Accelerators:** AMD Ryzen 5 7600X (AVX-512 VPOPCNTDQ/BITALG/VNNI/BF16) & NVIDIA GeForce RTX 5060 Ti 16GB (Blackwell SM 12.0)  

---

## 1. Architectural Overview & The Tri-Generational Roster (A, B, C)

To provide unmatched flexibility across resource budgets, architectural trade-offs, and historical reproducibility, every specialized domain team is formalized into **Three Distinct Generational Tiers**:

1. **Version C: The Olds (Battle-Tested Rock-Solid Foundations)**  
   - *Provenance:* Proven open weights from 2024–early 2025 (DeepSeek-Coder 6.7B, Mixtral-8x7B, Mistral-Nemo 12B, Whisper Large v3, ChemBERTa-3, Qwen 2.5 7B/14B).  
   - *Strengths:* Maximum compatibility, deterministic token behavior, low VRAM footprint, thoroughly mapped edge cases, minimal hallucination in basic tasks.  
   - *Ideal For:* Embedded low-power setups, regression testing, continuous integration runs, and deterministic compilation scripts.

2. **Version B: The Middle-Age (Large-Scale Dense & Reasoning Workhorses)**  
   - *Provenance:* Mid-2025 to mid-2026 foundation heavyweights (Llama 3.3 70B, Qwen 2.5 72B / 32B Coder, DeepSeek-Coder-V2-Lite, DeepSeek-R1-Distill-32B, Goedel-Prover-32B, Mistral Small 24B, Gemma 2 27B, Boltz-1, ESM3, Evo-1 131k).  
   - *Strengths:* High context capacity, massive parametric knowledge, strong chain-of-thought proofs, proven structural modeling.  
   - *Ideal For:* Deep technical analysis, complex architectural refactoring, heavy formal Lean 4 proving, and comprehensive molecular simulations.

3. **Version A: The Frontier (November 2026 SOTA Breakthroughs)**  
   - *Provenance:* Late November 2026 state-of-the-art checkpoints (Qwen3-Coder-Next 80B, MIMO-v2.6-Pro-RL 14B, DeepSeek-V4.1-Flash 16B MoE, GPT-OSS 120B / 20B, Gemma-4-31B-it / 26B-A4B, GLM-5.3 28B, Olmo-3.1-32B-Think, Morph-Prover-7B, OpenVLA-7B, Mamba-2 8B SSD, Zamba2-7B Hybrid, Qwen3.8-Flash-Next).  
   - *Strengths:* Native sub-bit 1.58 BPW LittleBit-2 AVX-512 vectorization, state-space duality (SSD / Zero KV cache), reinforcement-learning self-critique, frontier decompiler reconstruction, multimodal vision-language-action policies.  
   - *Ideal For:* Hardest unsolved frontier challenges, complex de novo design, autonomous long-horizon multi-agent planning, and zero-day threat discovery.

---

## 2. Multi-Agent Team Structural Pattern

In every team and generational version, the **Conversational Manager Pattern** is strictly enforced:
- **Team Manager**: Chats fluently with the user via Hermes or API. Disambiguates user intent, frames technical requirements, and manages the execution plan.
- **Specialist Sub-Bit Units**: Autonomous domain engines executing heavy tensor passes, AST rewrites, formal tactics, or molecular property predictions.
- **Auditor & Synthesizer**: Formally checks invariants (via Lean 4, conservation laws, or sanitizers) before the Manager delivers the verified response.

```mermaid
flowchart TD
    User([User In Hermes / Client]) <-->|Natural Dialogue| Mgr[Squad Conversational Manager]
    
    subgraph Squad_Workspace [Autonomous Specialist Workstation]
        Mgr -->|Subtask 1: Formulation / AST| Spec1[Specialist 1: Domain Synthesizer]
        Mgr -->|Subtask 2: Heavy Inference / Simulation| Spec2[Specialist 2: Domain Engine]
        Mgr -->|Formal Verification| Auditor[Specialist 3: Lean 4 / Invariant Checker]
        
        Spec1 --> Buffer[Squad Assembly Buffer]
        Spec2 --> Buffer
        Auditor --> Buffer
    end
    
    Buffer -->|Synthesized & Verified Briefing| Mgr
```

---

## 3. Comprehensive Domain Teams Catalog across Generations (A, B, C)

---

### Team 1: `IMF-Coders` (Systems Software, Compilers & Refactoring)

| Generation | Conversational Manager | Heavy Synthesizer | Algorithmic Specialist | AST / Build Specialist |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `qwen3-coder-next` (80B) | `north-mini-code-subbit` (30B) | `qwen3.8-flash-next-subbit` (27B) | `deepseek-v4.1-flash-subbit` (16B) |
| **Version B (Middle-Age)** | `qwen2.5-coder-32b-subbit` | `deepseek-coder-v2-lite-subbit` | `qwen2.5-coder-14b-subbit` | `mistral-small-24b-subbit` |
| **Version C (The Olds)** | `deepseek-coder-6.7b-subbit` | `qwen2.5-coder-7b-subbit` | `mistral-nemo-12b-subbit` | `mixtral-8x7b-subbit` |

* **Version A Advantage:** 80B parameter scale with next-generation coding heuristics, native sub-bit AVX-512 execution, and instant AST transforms.
* **Version B Advantage:** Proven polyglot syntax handling across 40+ programming languages with balanced memory footprint.
* **Version C Advantage:** Blazing fast deterministic responses, sub-second latency on RTX 5060 Ti / CPU AVX-512.

---

### Team 2: `IMF-Planners` (Autonomous Roadmapping, HTN & Strategic Decomposition)

| Generation | Conversational Manager | Deep Reasoning Specialist | Macro Horizon Planner | Constraint Auditor |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `mimo-v2.6-pro-rl-subbit` (14B) | `olmo-3.1-32b-think-subbit` | `gpt-oss-120b-subbit` (120B) | `deepseek-r1-distill-qwen-32b` |
| **Version B (Middle-Age)** | `deepseek-r1-distill-qwen-32b` | `llama-3.3-70b-subbit` | `qwen-2.5-72b-subbit` | `deepseek-r1-distill-8b-subbit` |
| **Version C (The Olds)** | `mistral-small-24b-subbit` | `deepseek-r1-distill-8b-subbit` | `mixtral-8x7b-subbit` | `gemma-2-27b-subbit` |

* **Version A Advantage:** MIMO-v2.6 reinforcement-learning trained strategic policies paired with Olmo-3.1-Think's deep reasoning traces.
* **Version B Advantage:** 70B+ scale parametric reasoning with deep verification via DeepSeek-R1 Distill.
* **Version C Advantage:** Lean resource usage, predictable milestone dependency DAG generation.

---

### Team 3: `IMF-ITSec` (Offensive/Defensive Security, Vulnerability Analysis & Hardening)

| Generation | Conversational Manager | Exploit & Fuzzing Lead | Control Flow & ROP Lead | Trust Boundary Auditor |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `gemma-4-31b-it-subbit` (31B) | `granite-4.2-30b-subbit` (30B) | `deepseek-v4.1-flash-subbit` | `gemma-4-e4b-it-subbit` |
| **Version B (Middle-Age)** | `deepseek-r1-distill-qwen-32b` | `qwen2.5-coder-32b-subbit` | `deepseek-coder-6.7b-subbit` | `deepseek-r1-distill-8b-subbit` |
| **Version C (The Olds)** | `deepseek-coder-6.7b-subbit` | `mistral-nemo-12b-subbit` | `qwen2.5-coder-7b-subbit` | `mixtral-8x7b-subbit` |

* **Version A Advantage:** Gemma-4-31B instruction-tuned security audit capabilities with Granite-4.2 specialized vulnerability patterns.
* **Version B Advantage:** Exhaustive formal attack graph derivation with DeepSeek-R1 reasoning verification.
* **Version C Advantage:** Rapid static syntax grep, known CVE signature mapping, and quick sanitizer harness generation.

---

### Team 4: `IMF-ReverseEngineering` (Binary Decompilation, Firmware & Protocol Recovery)

| Generation | Conversational Manager | Decompiler Specialist | Signature & ASM Matcher | Trace & State Reconstructor |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `qwen3-coder-next` (80B) | `north-mini-code-subbit` (30B) | `qwen2.5-coder-14b-subbit` | `mamba-2-8b-subbit` (SSM) |
| **Version B (Middle-Age)** | `deepseek-coder-v2-lite-subbit` | `qwen2.5-coder-32b-subbit` | `deepseek-coder-6.7b-subbit` | `deepseek-r1-distill-8b-subbit` |
| **Version C (The Olds)** | `deepseek-coder-6.7b-subbit` | `qwen2.5-coder-7b-subbit` | `mistral-nemo-12b-subbit` | `mixtral-8x7b-subbit` |

* **Version A Advantage:** Mamba-2 SSM infinite-context instruction trace processing combined with Qwen3-Coder-Next's deep understanding of calling conventions and structure offsets.
* **Version B Advantage:** High-precision decompilation from assembly to clean, typed C and Rust source structures.
* **Version C Advantage:** Lightweight opcode analysis and basic control-flow graph (CFG) extraction.

---

### Team 5: `IMF-Chemistry` (Physical Chemistry, Formulation, Molecular Dynamics & Synthesis)

| Generation | Conversational Manager | Molecular ADMET Unit | 3D Co-Folding / Docking | Invariant / Reaction Engine |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `glm-5.3-subbit` (28B) | `chemberta-3-subbit` (v3) | `boltz-1-subbit` (v3) | Lean 4 Thermodynamic Verifier |
| **Version B (Middle-Age)** | `deepseek-r1-distill-qwen-32b` | `chemberta-3-subbit` | `boltz-1-subbit` | RDKit & OpenMM Solvers |
| **Version C (The Olds)** | `gemma-2-27b-subbit` | `chemberta-3-subbit` | `boltz-1-subbit` | Pure Stoichiometry Engine |

* **Version A Advantage:** GLM-5.3 conversational chemistry reasoning with latest sub-bit 64-byte AVX-512 aligned representations for ChemBERTa-3 and Boltz-1.
* **Version B Advantage:** High-fidelity multi-step retrosynthesis planning verified by DeepSeek-R1 reasoning tokens.
* **Version C Advantage:** Fast SMILES validation, logP/HLB property calculation, and basic solution stoichiometry.

---

### Team 6: `IMF-MathProof` (Lean 4 Formal Verification, Tactic Synthesis & Symbolic Algebra)

| Generation | Conversational Manager | Formal Prover Specialist | Lean 4 Syntactic Lead | Symbolic / Modular Engine |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `deepseek-r1-distill-qwen-32b` | `morph-prover-7b-subbit` (Nov 26) | `goedel-prover-32b-subbit` | `qwen2.5-math-72b-subbit` |
| **Version B (Middle-Age)** | `goedel-prover-32b-subbit` | `qwen2.5-math-72b-subbit` | `imf_foundation_1b.imf` | `deepseek-r1-distill-8b-subbit` |
| **Version C (The Olds)** | `deepseek-r1-distill-8b-subbit` | `imf_foundation_1b.imf` | Lean 4 Kernel Engine | `mistral-small-24b-subbit` |

* **Version A Advantage:** Morph-Prover-7B specifically fine-tuned for Lean 4 syntactic tactic proofs alongside Goedel-Prover-32B and Qwen2.5-Math-72B.
* **Version B Advantage:** Goedel-Prover-32B massive search breadth coupled with 72B mathematical parameter depth.
* **Version C Advantage:** Native Lean 4 theorem checking and fast local lemma synthesis.

---

### Team 7: `IMF-BioStructure` (Structural Biology, AlphaFold/Boltz Co-Folding & Protein Design)

| Generation | Conversational Manager | De Novo Protein Designer | All-Atom Complex Co-Folder | Long-Range Genomic Modeler |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `gemma-4-26b-a4b-it-subbit` | `esm3-sm-open-subbit` (v3) | `boltz-1-subbit` (v3) | `evo-1-131k-subbit` (v3) |
| **Version B (Middle-Age)** | `qwen2.5-coder-32b-subbit` | `esm3-sm-open-subbit` | `boltz-1-subbit` | `evo-1-131k-subbit` |
| **Version C (The Olds)** | `mistral-small-24b-subbit` | `esm3-sm-open-subbit` | `boltz-1-subbit` | `chemberta-3-subbit` |

* **Version A Advantage:** Gemma-4-26B-A4B multimodal biology reasoning with Boltz-1 all-atom co-folding and Evo-1 131k context genomic regulation.
* **Version B Advantage:** Thorough structural analysis, secondary structure verification, and protein-protein interface stability scoring.
* **Version C Advantage:** Standard residue sequence parsing, FASTA alignment, and basic PDB coordinate extraction.

---

### Team 8: `IMF-Genomics` (Genomic Sequence Modeling, Epigenetics & Variant Analysis)

| Generation | Conversational Manager | Long-Sequence DNA Modeler | Variant Impact Scorer | Chromatin & TF Binding Lead |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `glm-5.3-subbit` (28B) | `evo-1-131k-subbit` (131k DNA) | `alphagenome` (Specialized) | `olmo-3.1-32b-think-subbit` |
| **Version B (Middle-Age)** | `llama-3.3-70b-subbit` | `evo-1-131k-subbit` | `alphagenome` | `deepseek-r1-distill-qwen-32b` |
| **Version C (The Olds)** | `gemma-2-27b-subbit` | `evo-1-131k-subbit` | `alphagenome` | `mistral-nemo-12b-subbit` |

* **Version A Advantage:** 131,072 base-pair context window modeling for regulatory elements, enhancers, promoters, and whole-genome variants.
* **Version B Advantage:** Deep variant pathogenicity assessment utilizing AlphaGenome specialized checkpoint embeddings.
* **Version C Advantage:** Fast lookup of genomic annotations and transcription factor binding site predictions.

---

### Team 9: `IMF-Medical` (Clinical Diagnostics, Pharmacology & Medical Reasoning)

| Generation | Conversational Manager | Clinical Reasoning Lead | Pharmacology Specialist | Literature & Evidence Auditor |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `gemma-4-31b-it-subbit` (31B) | `medgemma` (Specialized) | `chemberta-3-subbit` | `olmo-3.1-32b-think-subbit` |
| **Version B (Middle-Age)** | `llama-3.3-70b-subbit` | `medgemma` | `chemberta-3-subbit` | `deepseek-r1-distill-qwen-32b` |
| **Version C (The Olds)** | `mistral-small-24b-subbit` | `medgemma` | `chemberta-3-subbit` | `gemma-2-27b-subbit` |

* **Version A Advantage:** High-precision clinical dialogue via Gemma-4-31B paired with MedGemma specialized medical weights and Deep Research reasoning.
* **Version B Advantage:** Comprehensive differential diagnosis trees and multi-drug interaction assessments.
* **Version C Advantage:** Medical term definitions, drug class lookups, and contraindication cross-checking.

---

### Team 10: `IMF-Physics` (Condensed Matter, Quantum Simulation & Fluid Mechanics)

| Generation | Conversational Manager | Numerical Solver Specialist | Quantum / Lattice Engine | Dimensional Analysis Auditor |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `qwen3.8-flash-next-subbit` (27B) | `gpt-oss-120b-subbit` (120B) | `qwen2.5-math-72b-subbit` | Lean 4 Invariant Engine |
| **Version B (Middle-Age)** | `qwen2.5-math-72b-subbit` | `llama-3.3-70b-subbit` | `deepseek-r1-distill-qwen-32b` | Python SymPy / NumPy Solvers |
| **Version C (The Olds)** | `gemma-2-27b-subbit` | `deepseek-r1-distill-8b-subbit` | `mistral-small-24b-subbit` | Scalar Math Verifier |

* **Version A Advantage:** Large-scale tensor grid simulation reasoning, Navier-Stokes discretizations, and conservation invariant proofs.
* **Version B Advantage:** Complex partial differential equation (PDE) solving and quantum state representations.
* **Version C Advantage:** Fast classical mechanics equations, kinematics, and thermodynamics calculations.

---

### Team 11: `IMF-Systems` (AVX-512 SIMD, Blackwell GPU Registers & Low-Level Kernels)

| Generation | Conversational Manager | SIMD AVX-512 Specialist | GPU / CUDA Kernel Lead | Latency & Cache Optimizer |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `deepseek-v4.1-flash-subbit` (16B) | `zamba2-7b-subbit` (Mamba2-Hybrid) | `deepseek-coder-6.7b-subbit` | `olmoe-1b-7b-subbit` (MoE) |
| **Version B (Middle-Age)** | `qwen2.5-coder-32b-subbit` | `deepseek-coder-v2-lite-subbit` | `deepseek-coder-6.7b-subbit` | `qwen2.5-coder-14b-subbit` |
| **Version C (The Olds)** | `deepseek-coder-6.7b-subbit` | `qwen2.5-coder-7b-subbit` | `mistral-nemo-12b-subbit` | `mixtral-8x7b-subbit` |

* **Version A Advantage:** Zamba2-7B hybrid state-space model for AVX-512 vectorization paired with DeepSeek-V4.1-Flash for low-latency kernel design.
* **Version B Advantage:** Production-grade CUDA warp management, PTX instruction generation, and cache-line alignment.
* **Version C Advantage:** Standard POSIX C system calls, socket programming, and memory allocation debugging.

---

### Team 12: `IMF-Robotics` (Vision-Language-Action, Kinematics & Spatial 3D Planning)

| Generation | Conversational Manager | Embodied VLA Policy Engine | 3D Spatial Geometry Lead | Kinematic Trajectory Solver |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `gemma-4-26b-a4b-it-subbit` | `openvla-7b-subbit` (Nov 26) | `triposr-3d-subbit` (Nov 26) | `zamba2-7b-subbit` |
| **Version B (Middle-Age)** | `qwen2.5-vl-7b-instruct-subbit` | `qwen2-vl-7b-subbit` | `triposr-3d-subbit` | `deepseek-coder-6.7b-subbit` |
| **Version C (The Olds)** | `qwen2-vl-7b-subbit` | `lfm3-vl-2b-subbit` | `qwen2.5-coder-7b-subbit` | `mistral-nemo-12b-subbit` |

* **Version A Advantage:** OpenVLA-7B (DinoV2 + SigLIP + Llama VLA policy) directly synthesizes 7-DoF robot arm action tokens, integrated with TripoSR 3D mesh reconstruction.
* **Version B Advantage:** Vision-language grounding, visual affordance mapping, and obstacle collision boundaries.
* **Version C Advantage:** Basic bounding box detection and 2D kinematic calculations.

---

### Team 13: `IMF-Multimodal` (Omni Vision, Audio, Speech & Generative Synthesis)

| Generation | Conversational Manager | Vision-Language Modeler | Audio / Speech Synthesis | Generative Diffusion Lead |
| :--- | :--- | :--- | :--- | :--- |
| **Version A (Frontier Nov 2026)** | `qwen2.5-vl-7b-instruct-subbit` | `lfm3-vl-2b-subbit` | `kokoro-82m` / `qwen3-tts-1.7b` | `flux-1-schnell` / `wan2.2-ti2v-5b` |
| **Version B (Middle-Age)** | `qwen2-vl-7b-subbit` | `whisper-large-v3-subbit` | `musicgen-large-subbit` | `stable-diffusion-3.5-medium` |
| **Version C (The Olds)** | `whisper-large-v3-subbit` | `bark-subbit` | `musicgen-small-subbit` | `stable-audio-open-subbit` |

* **Version A Advantage:** Full omni-modal spectrum: high-resolution visual reasoning, ultra-fast TTS (Kokoro-82M / Qwen3-TTS), 4-step photorealistic diffusion (Flux-1-Schnell), and video generation (Wan2.2-TI2V).
* **Version B Advantage:** Robust speech transcription (Whisper Large v3) and high-fidelity audio generation (MusicGen Large).
* **Version C Advantage:** Low-overhead speech synthesis and basic audio spectrogram transforms.

---

## 4. Hermes Routing & Generation Selection

You can invoke any team at your preferred generational tier directly through Hermes CLI or via API requests:

### Generational Flag Convention
- Default (or suffix `-a`): **Version A (Frontier Nov 2026)**
- Suffix `-b`: **Version B (Middle-Age Workhorse)**
- Suffix `-c`: **Version C (The Olds Foundation)**

```yaml
# In ~/.hermes/config.yaml
model_aliases:
  # Coders
  imf-coders:       { provider: imf, model: imf-coders-a }
  imf-coders-a:     { provider: imf, model: imf-coders-a }
  imf-coders-b:     { provider: imf, model: imf-coders-b }
  imf-coders-c:     { provider: imf, model: imf-coders-c }

  # Planners
  imf-planners:     { provider: imf, model: imf-planners-a }
  imf-planners-a:   { provider: imf, model: imf-planners-a }
  imf-planners-b:   { provider: imf, model: imf-planners-b }
  imf-planners-c:   { provider: imf, model: imf-planners-c }

  # ITSec
  imf-itsec:        { provider: imf, model: imf-itsec-a }
  imf-itsec-a:      { provider: imf, model: imf-itsec-a }
  imf-itsec-b:      { provider: imf, model: imf-itsec-b }
  imf-itsec-c:      { provider: imf, model: imf-itsec-c }

  # Reverse Engineering
  imf-reverse:      { provider: imf, model: imf-reverse-a }
  imf-reverse-a:    { provider: imf, model: imf-reverse-a }
  imf-reverse-b:    { provider: imf, model: imf-reverse-b }
  imf-reverse-c:    { provider: imf, model: imf-reverse-c }

  # Chemistry
  imf-chemistry:    { provider: imf, model: imf-chemistry-a }
  imf-chemistry-a:  { provider: imf, model: imf-chemistry-a }
  imf-chemistry-b:  { provider: imf, model: imf-chemistry-b }
  imf-chemistry-c:  { provider: imf, model: imf-chemistry-c }

  # Math Proof
  imf-math:         { provider: imf, model: imf-math-a }
  imf-math-a:       { provider: imf, model: imf-math-a }
  imf-math-b:       { provider: imf, model: imf-math-b }
  imf-math-c:       { provider: imf, model: imf-math-c }

  # BioStructure
  imf-bio:          { provider: imf, model: imf-bio-a }
  imf-bio-a:        { provider: imf, model: imf-bio-a }
  imf-bio-b:        { provider: imf, model: imf-bio-b }
  imf-bio-c:        { provider: imf, model: imf-bio-c }

  # Genomics
  imf-genomics:     { provider: imf, model: imf-genomics-a }
  imf-genomics-a:   { provider: imf, model: imf-genomics-a }
  imf-genomics-b:   { provider: imf, model: imf-genomics-b }
  imf-genomics-c:   { provider: imf, model: imf-genomics-c }

  # Medical
  imf-medical:      { provider: imf, model: imf-medical-a }
  imf-medical-a:    { provider: imf, model: imf-medical-a }
  imf-medical-b:    { provider: imf, model: imf-medical-b }
  imf-medical-c:    { provider: imf, model: imf-medical-c }

  # Physics
  imf-physics:      { provider: imf, model: imf-physics-a }
  imf-physics-a:    { provider: imf, model: imf-physics-a }
  imf-physics-b:    { provider: imf, model: imf-physics-b }
  imf-physics-c:    { provider: imf, model: imf-physics-c }

  # Systems
  imf-systems:      { provider: imf, model: imf-systems-a }
  imf-systems-a:    { provider: imf, model: imf-systems-a }
  imf-systems-b:    { provider: imf, model: imf-systems-b }
  imf-systems-c:    { provider: imf, model: imf-systems-c }

  # Robotics
  imf-robotics:     { provider: imf, model: imf-robotics-a }
  imf-robotics-a:   { provider: imf, model: imf-robotics-a }
  imf-robotics-b:   { provider: imf, model: imf-robotics-b }
  imf-robotics-c:   { provider: imf, model: imf-robotics-c }

  # Multimodal
  imf-multimodal:   { provider: imf, model: imf-multimodal-a }
  imf-multimodal-a: { provider: imf, model: imf-multimodal-a }
  imf-multimodal-b: { provider: imf, model: imf-multimodal-b }
  imf-multimodal-c: { provider: imf, model: imf-multimodal-c }
```

---

## 5. Summary of Capabilities by Tier

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        IMF TRI-GENERATIONAL OPERATIONAL TIERS                          │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  VERSION A: FRONTIER SOTA (NOV 2026)                                                   │
│  • Qwen3-Coder-Next 80B, MIMO-v2.6-Pro-RL, DeepSeek-V4.1-Flash MoE, GPT-OSS 120B        │
│  • Morph-Prover-7B (Lean 4), OpenVLA-7B (Robotics), Mamba-2 (SSM), Zamba2 (Hybrid)    │
│  • Target: Highest cognitive performance, frontier research, zero-day analysis        │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  VERSION B: THE MIDDLE-AGE WORKHORSES (2025 - MID 2026)                                │
│  • Llama-3.3 70B, Qwen 2.5 72B / 32B Coder, DeepSeek-R1 Distill 32B, Goedel-Prover-32B │
│  • Boltz-1, ESM3-SM, Evo-1 131k, Mistral Small 24B, Gemma 2 27B                        │
│  • Target: Heavy systematic tasks, deep reasoning chains, long-context verification     │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  VERSION C: THE OLDS (ROCK-SOLID FOUNDATIONS 2024)                                     │
│  • DeepSeek-Coder 6.7B, Mixtral-8x7B, Mistral-Nemo 12B, Whisper Large v3, ChemBERTa-3  │
│  • Qwen 2.5 7B / 14B, Bark, IMF Foundation 1B Lean Model                              │
│  • Target: Fast deterministic loops, low VRAM footprint, automated CI regressions     │
└────────────────────────────────────────────────────────────────────────────────────────┘
```
