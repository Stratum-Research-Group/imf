# Sovereign IMF & WEFT Specialized Fleet Architecture & Domain Teams Matrix

**Stratum Research Group • Nicholas Charles Mynhardt • Apache-2.0**  
**Document Status:** Working Architecture Draft for Review & Modification  
**Hardware Silicon Target:** AMD Ryzen 5 7600X (AVX-512 VPOPCNTDQ) & NVIDIA GeForce RTX 5060 Ti 16GB (Blackwell SM 12.0)  
**Model Mount Path:** `/run/media/akarta/AI/models`  
**Local IMF Checkpoints:** `/home/akarta/Projects/0.WiP/IMF/checkpoints`  

---

## 1. Executive Summary & Architectural Paradigm

The objective is to replace flat, generic conversational prompts with **domain-specialized multi-agent cognitive squads ("IMF-Teams")**. 

In this architecture:
1. **Interactive Communicator / Router (The Front-Face)**: Receives the user's plain natural-language requests via Hermes or the OpenAI-compatible API, interprets the intent, formalizes the domain parameters, and structures the workload.
2. **Domain-Specific Specialists**: Sub-bit representations (e.g., molecular property encoders, protein fold predictors, formal Lean theorem provers, symbolic math solvers, or vision/audio processors) execute specialized forward passes directly in their native representation spaces.
3. **Auditor & Synthesizer**: Re-assembles the domain artifacts (SMILES validity, 3D coordinate checks, formal proofs, code verification) into a coherent, verified user response.

```mermaid
flowchart TD
    User([User Prompt]) --> Gateway[IMF Sovereign Router / Front-Face]
    
    subgraph IMF_Chemistry [IMF-Chemistry Squad]
        Gateway -->|Formulate Chemical Hypothesis| ChemFront[IMF-Chem Lead / Formalizer]
        ChemFront -->|SMILES Strings / Descriptors| ChemBERTa[ChemBERTa-3 Sub-Bit: Property & ADMET Encoder]
        ChemFront -->|Biomolecular Complex Target| Boltz[Boltz-1 Sub-Bit: 3D Co-Folding Engine]
        ChemFront -->|Verification Constraints| LeanChem[Lean 4 Molecular Energy & Invariant Auditor]
        ChemBERTa --> SynthChem[Synthesis & Emulsion Engine]
        Boltz --> SynthChem
        LeanChem --> SynthChem
    end

    subgraph IMF_MathProof [IMF-Math & Formal Deduction Squad]
        Gateway --> Morph[Morph-Prover-7b / Goedel-32b]
        Morph --> LeanCore[IMF Foundation 1.14B / Lean 4 Kernel]
    end

    subgraph IMF_CodeSystems [IMF-Systems & Code Synthesis Squad]
        Gateway --> QwenCoder[Qwen2.5-Coder-32b-Instruct]
        QwenCoder --> DeepSeekCoder[DeepSeek-Coder-v2-Lite]
    end

    SynthChem --> Output([Verified Response to User])
    LeanCore --> Output
    DeepSeekCoder --> Output
```

---

## 2. Master Catalog of Audited Models Across IMF & WEFT

All 69 Class A sub-bit models, root checkpoints, and IMF core kernels organized by architectural capability:

### Tier 1: Biology, Chemistry & Molecular STEM
| Model Identifier | Native Size | Target Architecture | Specialized Domain & Expertise |
| :--- | :---: | :---: | :--- |
| **`chemberta-3-subbit`** | 15.2 MB | 77M Transformer (SMILES MLM) | **Molecular Chemistry**: Tokenizes and embeds SMILES strings. Calculates binding affinity, solubility, logP, toxicity, and physicochemical ADMET properties. |
| **`boltz-1-subbit`** | 355.5 MB | 1.8B Structural Co-Folding | **Biomolecular 3D Structure**: AlphaFold 3 alternative. Predicts 3D coordinates for complexes combining proteins, RNA/DNA, small molecules, and covalent ligands. |
| **`esm3-sm-open-subbit`** | 276.5 MB | Multimodal Biology | **Synthetic Biology**: Generative sequence, 3D backbone structure, and functional site prediction for proteins and enzymes. |
| **`evo-1-131k-subbit`** | 367.0 MB | StripedHyena (131k Context) | **Genomics & DNA**: Whole-genome long-context sequence modeling, genomic variation impact, and CRISPR target dynamics. |

### Tier 2: Conversational Leaders, Reasoners & Instruct Front-Faces
| Model Identifier | Native Size | Target Architecture | Specialized Domain & Expertise |
| :--- | :---: | :---: | :--- |
| **`qwen2.5-coder-32b-instruct`** | 1.18 GB | 32B Dense Instruct | **Full Dialogue & Technical Synthesis**: Natural language communication, multi-step instruction following, technical chemistry/physics formulations, and code synthesis. |
| **`deepseek-r1-distill-qwen-32b`** | 310.4 MB | 32B Distilled MoE/Dense | **Deep Reasoning & Chain-of-Thought**: Mathematical step-by-step dialectic, logical deduction, and complex scientific hypothesis testing. |
| **`deepseek-coder-v2-lite`** | 668.4 MB | MoE (16B total, 2.4B active) | **Fast Systems Logic & Tool Orchestration**: Multi-turn tool invocation, JSON structuring, and algorithmic dispatch. |
| **`gemma-4-e4b-it` / `e2b-it`** | 399.2 MB | Gemma 4 Edge Instruct | **Lightweight Conversational Interface**: Responsive local conversational routing with minimal silicon footprint. |

### Tier 3: Mathematical Formalization & Theorem Proving
| Model Identifier | Native Size | Target Architecture | Specialized Domain & Expertise |
| :--- | :---: | :---: | :--- |
| **`imf_foundation_1b.imf`** | 4.5 GB | Continuous Manifold Sub-Bit | **Formal Lean 4 Verification**: Lie-algebraic continuous manifolds, exterior calculus, E8 roots, and Leech lattice invariants. |
| **`goedel-prover-32b-subbit`** | 311.7 MB | 32B Proof Tactic Generator | **Automated Theorem Proving**: Synthesis of formal proof tactics in Lean 4 and Isabelle/HOL. |
| **`morph-prover-7b-subbit`** | 367.0 MB | 7B Proof Assistant | **Constructive Step Verification**: Fast tactic search and goal decomposition without axiological leaks. |
| **`qwen2.5-math-72b-subbit`** | 481.4 MB | 72B Symbolic Mathematics | **Analytic Mathematics**: Advanced differential equations, thermodynamics, group theory, and numerical algorithms. |

### Tier 4: Multimodal, Vision & Sensory Models
| Model Identifier | Native Size | Target Architecture | Specialized Domain & Expertise |
| :--- | :---: | :---: | :--- |
| **`qwen2.5-vl-7b-instruct`** | 367.0 MB | Dynamic Aspect VLM | **Chemical Diagrams & Lab Instruments**: OCR of molecular skeletal formulas, NMR/IR spectra interpretation, and lab apparatus inspection. |
| **`triposr-3d-subbit`** | 237.0 MB | Instant 3D Reconstruction | **Molecular & Spatial Surface Rendering**: Generates 3D meshes and volumetric representations. |
| **`flux-1-schnell` / `sd-3.5`** | 367.0 MB | Flow Matching Diffusion | **Scientific Diagram & Visual Generation**: High-resolution generation of reaction diagrams and mechanisms. |

---

## 3. Proposed Tailor-Made "IMF-Teams"

### Team 1: `IMF-Chemistry` (The Molecular & Formulation Engine)
*Mission: Translate plain scientific and formulation requests (e.g. "how does one create a peppermint emulsion?", "evaluate this surfactant matrix", "predict binding affinity of ligand X") into validated physical and chemical protocols.*

| Role | Assigned Model | Operational Responsibility |
| :--- | :--- | :--- |
| **Team Lead / Communicator** | `qwen2.5-coder-32b-instruct` | Chats directly with the user. Deconstructs the inquiry into: (a) base active ingredients, (b) continuous/dispersed phases, (c) surfactant/HLB balance requirements, (d) thermodynamic stability conditions. |
| **Molecular Encoder & ADMET** | `chemberta-3-subbit` | Receives candidate SMILES (e.g. L-menthol `CC1CCC(C(C1)O)C(C)C`, Tween 80, Polysorbates). Calculates LogP, hydrogen bonding donors/acceptors, and polar surface area. |
| **Co-Folding & Conformation** | `boltz-1-subbit` | Simulates 3D stereochemical interactions, micelle formation conformations, or target receptor binding (if biological). |
| **Thermodynamic Verifier** | `IMF Council / Lean 4 Invariant` | Verifies HLB equation arithmetic, Gibbs free energy stability criteria ($\Delta G_{emulsion} = \Delta A \cdot \gamma_{12} - T \Delta S$), and ensures zero invalid assumptions. |

#### Example Operational Workflow: "Peppermint Emulsion"
1. **User asks**: *"How does one chemical create peppermint emulsion?"*
2. **Lead Communicator**: Explains the physical chemistry: peppermint oil (menthol/menthone terpene phase) is immiscible in water; an emulsion requires an amphiphilic surfactant (like Polysorbate-20, Quillaja saponin, or Lecithin) with an appropriate Hydrophilic-Lipophilic Balance (HLB $\sim 12\text{--}14$) to reduce interfacial tension ($\gamma$).
3. **ChemBERTa Sub-Bit**: Ingests the SMILES of menthol and candidate emulsifiers; scores their lipophilicity and molecular weight.
4. **Formulation Output**: Returns the exact recipe, phase ratios, homogenization shear rate, and shelf-stability factors.

---

### Team 2: `IMF-MathProof` (Deductive Formalization & Axiom Verification)
*Mission: Prove mathematical conjectures, verify Lean 4 theorems without sorry, and audit code invariant safety.*

| Role | Assigned Model | Operational Responsibility |
| :--- | :--- | :--- |
| **Team Lead / Problem Solver** | `deepseek-r1-distill-qwen-32b` | Natural language mathematical dialectic, lemma discovery, and high-level proof sketches. |
| **Formal Tactic Synthesizer** | `goedel-prover-32b-subbit` | Converts informal steps into formal Lean 4 syntax. |
| **Constructive Verifier** | `morph-prover-7b-subbit` | Checks tactic termination, detects circular dependencies, and minimizes axioms. |
| **Kernel Validator** | `imf_foundation_1b.imf` | Evaluates E8 root representations and certifies proof objects against the Lean 4 kernel. |

---

### Team 3: `IMF-Systems` (Kernel, Hardware & Low-Level Code Optimization)
*Mission: Author, compile, benchmark, and debug AVX-512 SIMD, CUDA Blackwell SM 12.0, and io_uring storage code.*

| Role | Assigned Model | Operational Responsibility |
| :--- | :--- | :--- |
| **Team Lead / Architect** | `qwen2.5-coder-32b-instruct` | Full-stack software architecture, API design, and user code explanations. |
| **Kernel & Microkernel Engineer** | `deepseek-coder-v2-lite-subbit` | Writes raw SIMD intrinsics (`_mm512_popcnt_epi64`, `ptx` inline assembly), zero-copy mmap, and kernel loop unrolling. |
| **Concurrency & Audit Guard** | `weft2-extended-rlvr` | Audits memory boundaries, pointer aliasing, race conditions, and register spilling. |

---

### Team 4: `IMF-BioStructure` (Biomolecular Modeling & Protein Design)
*Mission: De novo protein design, binding pocket analysis, and genomic sequence modeling.*

| Role | Assigned Model | Operational Responsibility |
| :--- | :--- | :--- |
| **Team Lead / Structural Biologist**| `qwen2.5-coder-32b-instruct` | Formulates the biological problem, identifies PDB structures, and outlines the target active site. |
| **Sequence & Function Designer** | `esm3-sm-open-subbit` | Generates candidate amino acid sequences conditioned on target structural motifs. |
| **Complex 3D Co-Folder** | `boltz-1-subbit` | Runs full 3D co-folding of the designed protein complex with bound ligands or nucleic acids. |
| **Genomic Integration** | `evo-1-131k-subbit` | Evaluates codon optimization and genomic expression feasibility in host chassis. |

---

## 4. Next Steps & Review Actions

Please review this matrix and specify:
1. **Model assignments**: Would you like to swap or adjust any roles (e.g. promoting a different model as the conversational Lead)?
2. **Additional Teams**: Are there other specific domains you want codified (e.g. `IMF-Physics`, `IMF-Robotics`, `IMF-Finance`)?
3. **Dispatch Mechanism**: Once finalized, we can configure `serve_openai_compatible_api.py` to recognize `imf-chemistry`, `imf-math`, and `imf-systems` as distinct routing targets that automatically dispatch to these specialist squads.
