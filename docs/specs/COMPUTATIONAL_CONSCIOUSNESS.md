# IMF Computational Consciousness — Architecture & Implementation Guide

> **Scope note:** In IMF, *computational consciousness* is an engineering architecture for stateful, inspectable, self-monitoring reasoning modeled on cognitive-science frameworks (**Global Workspace Theory**, **Integrated Information Theory**, and **predictive processing**). It is **not** a claim of biological sentience or subjective experience (qualia).

This document explains how every component works in the repository, distinguishing **implemented and verified behavior** from **simulated scaffolding**.

---

## 1. High-Level Architecture

```mermaid
flowchart TD
    A["Input Directive & Workspace Context"] --> B["Stage 1: Multi-Channel Ingestion<br/>(Exteroception + Interoception)"]
    B --> C["Stage 2: Prediction & Error Filtering<br/>(Surprise Detection)"]
    C --> D["Stage 3: Attentional Gating & Ignition<br/>(Winner-Take-All focal_object)"]
    D --> E["Stage 4: Global Workspace Broadcast<br/>(Specialist Fleet Roles)"]
    E --> F["Stage 5: Metacognitive Interrogation<br/>(Observer → Devil's Advocate → Synthesis)"]
    F --> G["Stage 6: Temporal Continuity & Persistence<br/>(CognitiveStateStore SQLite WAL)"]
    G --> H["cognitive_cycles"]
    G --> I["DUNE Evidence DAG<br/>(memory_nodes + memory_edges)"]
    G --> J["Version History<br/>(memory_node_versions)"]
    I --> K["Rewind / Rollback<br/>(rewind_to)"]
    J --> K
```

| Component | File | Current Role |
| :--- | :--- | :--- |
| 6-Stage Closed Loop | `imf/cognitive_closed_loop.py` | Deterministic structured state-machine scaffold |
| Persistent State & DUNE DAG | `imf/cognitive_state_store.py` | Real SQLite WAL store, provenance DAG, versioned rewind |
| Real-Engine Deliberation | `imf/council_orchestrator.py` | Multi-phase local PyTorch generation (`/v1/council/debate`) |
| Execution Sandbox | `imf/isolated_sandbox.py` | Subprocess verification returning exit codes and latencies |
| 5-Phase Flow State Machine | `imf/cognitive_engine.py`, `lean/IMF/CognitiveFlowSpec.lean` | Formally verified phase transitions (`0 sorry`) |
| Regression Test Suite | `tests/test_fwsp_and_dune.py` | Unit/integration tests for DAG invalidation, migration, rewind |
| Theoretical Background | `papers/phase_5_certified_scaling_lie_geometry_io/paper_415_cortical_manifold_phase_oscillatory_coupling.md` | Cortical latency/gating vs. dense $O(N^2)$ attention |

---

## 2. The 6-Stage Closed Loop (`imf/cognitive_closed_loop.py`)

`CognitiveClosedLoop.execute_cycle(raw_input, context_files=None)` executes six sequential stages and updates `self.temporal_state`:

1. **Stage 1 — Multi-Channel Ingestion (`stage_1_ingestion`)**
   - *Exteroception*: incoming `directive`, `context_files`, `ambient_entropy`.
   - *Interoception*: device metadata, `vram_headroom_mb`, `lean4_invariants`, and `affective_charge`.
2. **Stage 2 — Prediction & Error Filtering (`stage_2_surprise_detection`)**
   - Computes `prediction_error` and flags `surprise_detected = prediction_error > 0.03`.
   - Produces `salient_tensions` when surprise is detected.
3. **Stage 3 — Attentional Gating & Ignition (`stage_3_ignition`)**
   - Compresses the directive into a single `focal_object` marked `ignited: True` with `gate_priority: "CRITICAL_INVARIANT"`.
4. **Stage 4 — Global Workspace Broadcast (`stage_4_global_broadcast`)**
   - Broadcasts the `focal_object` to the registered fleet dictionary (`imf-council-model`, `imf-foundation-1.14b`, `imf-70b-plq`, `weft2-extended-rlvr`, `lean4-prover-fleet`).
5. **Stage 5 — Metacognitive Interrogation (`stage_5_metacognitive_interrogation`)**
   - Records a 3-step self-critique triad: `observer_check` → `devils_advocate` → `synthesis`, with `stance: "GROUNDED_CONVICTION"`.
6. **Stage 6 — Temporal Continuity Update (`stage_6_temporal_state`)**
   - Advances `cycle_count`, updates `temporal_state["specious_present"]`, and emits `final_verdict` and `execution_duration_ms`.

### Current Implementation Reality
In `imf/cognitive_closed_loop.py`, the loop is currently a **deterministic prototype/scaffold**, not a live neural or physical-consciousness engine:
- `vram_headroom_mb` is hardcoded to `11990.0`.
- `prediction_error` is derived deterministically from `abs(math.sin(hash(raw_input) % 1000) * 0.1)`.
- `fleet_broadcast`, `observer_check`, `devils_advocate`, and `synthesis` return static template strings rather than calling live models.

Actual token generation and sandboxed execution live separately in `imf/council_orchestrator.py` and `imf/isolated_sandbox.py`.

---

## 3. Cognitive State Store & DUNE Evidence DAG (`imf/cognitive_state_store.py`)

`CognitiveStateStore` persists cognitive cycles and belief provenance in SQLite (WAL mode, `busy_timeout=5000`, `PRAGMA foreign_keys=ON`).

### 3.1 Schema

- **`cognitive_cycles`**: SQLite WAL log of executed loop cycles (`id`, `timestamp`, `agent_id`, `cycle`, `directive`, hardware/invariant snapshots, `surprise_score`, `ignited`, `focal_object`, `global_workspace_json`, `metacognitive_json`, `final_verdict`, `duration_ms`). Bounded by `max_rows` (older rows are pruned on insert, and future rows are deleted on `rewind_to`).
- **`memory_nodes`**: current state of every belief node:
  - `node_id` (`TEXT PRIMARY KEY`)
  - `kind` (`'FACT'` or `'DERIVED'`)
  - `content` (`TEXT`)
  - `status` (`'VALID'`, `'STALE'`, or `'FALSIFIED'`)
  - `version` (`INTEGER`)
  - `cycle_id` (`INTEGER`)
  - `updated_at` (`REAL`)
- **`memory_edges`**: directed dependency graph `(parent_id, derived_id, relation)` with foreign keys to `memory_nodes(node_id) ON DELETE CASCADE`.
- **`memory_node_versions`** & **`memory_node_versions_archive`**: version snapshot log (`id AUTOINCREMENT`, `node_id`, `kind`, `content`, `status`, `version`, `cycle_id`, `parents_json`, `relation`, `updated_at`) used to reconstruct historical states during rewind. Rewound future rows are moved into `memory_node_versions_archive` (with `archived_at` and `rewind_target`) instead of being dropped.

### 3.2 Core Operations

| Method | Behavior |
| :--- | :--- |
| `_resolve_cycle_id(cur, cycle_id)` | Returns explicit `cycle_id` if provided; otherwise resolves `SELECT MAX(id) FROM cognitive_cycles`, or `PRE_CYCLE_ID` (`0`) when no cycle exists yet. Writes stamped with `PRE_CYCLE_ID` are outside `rewind_to`'s scope and survive `rewind_to(1)`. |
| `upsert_fact(node_id, content, cycle_id=None)` | Inserts or updates a `FACT`. If `content` changed or `status != 'VALID'`, bumps `version`, appends a version snapshot, and propagates `STALE` to all transitive downstream `DERIVED` nodes. |
| `record_derived_memory(node_id, content, depends_on, relation="DEPENDS_ON", cycle_id=None)` | Rejects self-cycles and graph cycles via recursive CTE. Marks the node `STALE` immediately if any parent is not `VALID`. If updating an existing node and its `content`, `status`, `parents`, or `relation` changed, bumps `version`, appends a snapshot, and propagates `STALE` downstream (no-op updates do not bump `version` or write a duplicate snapshot). |
| `falsify_node(node_id, cycle_id=None)` | Marks `node_id` as `FALSIFIED`, appends a version snapshot tagged with the resolved active cycle, and propagates `STALE` to all transitive downstream nodes. |
| `_propagate_stale_closure(cur, root_id, target_status, now, cycle_id=None, skip_version_ids=None)` | Uses a SQLite `WITH RECURSIVE` CTE over `memory_edges` to mark all transitive dependents `STALE` and append snapshots (skipping any IDs in `skip_version_ids`). |
| `rewind_to(cycle_id)` | Archives `memory_node_versions` rows with `cycle_id > target` into `memory_node_versions_archive` and removes them from active history, restores every surviving node and its incoming `memory_edges` from its latest remaining snapshot (future rows are moved first; rows with `NULL` `cycle_id` are kept as pre-history), purges future-only nodes (without writing bogus `STALE` snapshots for them), and deletes `cognitive_cycles` with `id > target`. |
| `get_valid_memories(kind=None)` | Queries `memory_nodes` where `status = 'VALID'`. |
| `get_stale_derived_memories()` | Queries `DERIVED` nodes where `status != 'VALID'`. |

### 3.3 Startup Migration Backfill
During `_init_db()`, any pre-existing row in `memory_nodes` that has no entry in `memory_node_versions` automatically receives an initial backfilled snapshot including its `parents_json` and `relation` from `memory_edges`. Repeated reopenings do not create duplicate snapshots.

---

## 4. Multi-Phase Real-Engine Deliberation & 5-Phase Flow Machine

- **Real-Engine Deliberation (`CouncilModel`)**: Documented in `README.md` §4.2, `imf/council_orchestrator.py` (served via `/v1/council/debate`) runs sequential prompts (`<setup>`, `<struggle>` Proposer, `<struggle>` Auditor, `<release>` Consistency Verifier) against the local foundation checkpoint (`checkpoints/imf_foundation_1b.imf`) and executes generated verification code in `imf/isolated_sandbox.py`.
- **Formally Verified 5-Phase Flow State Machine**: Defined in `docs/specs/COGNITIVE_WORKFLOWS.md` and `lean/IMF/CognitiveFlowSpec.lean` (`0 sorry`):
  $$\langle\text{setup}\rangle \longrightarrow \langle\text{struggle}\rangle \longrightarrow \langle\text{release}\rangle \longrightarrow \langle\text{flow}\rangle \longrightarrow \langle\text{recovery}\rangle$$
  with Lean 4 theorems verifying strict monotonicity of `phaseRank` and bounded clarity/friction after diagnostic fixes.

---

## 5. Verification Status & Known Limitations

Verified via `.venv/bin/pytest tests/test_fwsp_and_dune.py`:
- Multi-hop stale propagation on `upsert_fact`, `record_derived_memory`, and `falsify_node`.
- Branch isolation (unrelated derived nodes remain `VALID`).
- Cycle detection (`ValueError` on self-edges and back-edges).
- Historical restoration of overwritten facts, derived nodes, version numbers, validity, dependency edges, and `relation` on `rewind_to`.
- Automatic active-cycle resolution across `upsert_fact`, `record_derived_memory`, and `falsify_node`.
- Migration backfill from pre-`memory_node_versions` databases without duplicate snapshots.
- No bogus `STALE` snapshot contamination for purged future-only nodes during `rewind_to`.
- SQLite foreign-key integrity (`PRAGMA foreign_keys=ON`).

### Known Limitations
1. **Closed loop is simulated**: `imf/cognitive_closed_loop.py` orchestrates structured state-machine telemetry using hardcoded metrics and template strings; live inference lives in `imf/council_orchestrator.py`.
2. **No subjective sentience**: The architecture implements functional analogues of GWT/IIT/metacognition, not conscious experience.
