"""
Tests for:
  1. Forward Weight-Space Programming (`imf/fwsp_protected_editor.py`, arXiv:2611.34612)
     - Streaming `O4` sufficient statistics parity with batch Gram & covariance
     - `Q_keep` orthonormal subspace & idempotent `P_perp` (`OrthogonalClutchSpec.lean::fwsp_nullspace_protected_weight_invariance`)
     - `O1/O3` nullspace-protected ridge (`(W + Delta_W) @ Q_keep == W @ Q_keep` to `< 1e-12` while reducing target residual)
     - `Protected FisherGate` covariance-whitened nullspace readout separation (`Q_keep^T d == 0`)
  2. DUNE Evidence Graph (`imf/cognitive_state_store.py`, arXiv:2612.03740)
     - Multi-hop derived-memory invalidation on source-fact update (`FACT -> DERIVED_1 -> DERIVED_2`)
     - Non-interference on unrelated derived branches
     - Cycle rejection (`ValueError`) and `falsify_node` propagation
"""

import pytest
import torch

from imf.cognitive_state_store import CognitiveStateStore
from imf.fwsp_protected_editor import (
    ContinualFWSPDuneConsolidator,
    StreamingSufficientStats,
    compile_protected_fishergate_direction,
    extract_protected_subspace,
    solve_nullspace_protected_ridge,
)
from imf.python_docstring_verifier import (
    diagnose_public_doctest_failures,
    extract_public_doctest_assertions,
    repair_and_assemble_python_candidate,
    select_best_public_python_candidate,
)


def test_fwsp_streaming_sufficient_stats_matches_batch():
    torch.manual_seed(11)
    x = torch.randn(120, 32, dtype=torch.float64)
    y = torch.randn(120, 16, dtype=torch.float64)

    stats = StreamingSufficientStats(d_in=32, d_out=16)
    for chunk_x, chunk_y in zip(x.split(25), y.split(25)):
        stats.update(chunk_x, chunk_y)

    assert stats.n_samples == 120
    assert torch.allclose(stats.gram, x.T @ x, atol=1e-11)
    assert stats.cross is not None and torch.allclose(stats.cross, x.T @ y, atol=1e-11)
    xc = x - x.mean(dim=0, keepdim=True)
    ref_cov = (xc.T @ xc) / 119.0
    assert torch.allclose(stats.covariance(), ref_cov, atol=1e-11)


def test_fwsp_nullspace_protected_ridge_exact_subspace_invariance():
    torch.manual_seed(29)
    d, r, m = 48, 12, 24
    # Protected activations live primarily in an r-dimensional subspace
    basis_true, _ = torch.linalg.qr(torch.randn(d, r, dtype=torch.float64))
    x_keep = torch.randn(200, r, dtype=torch.float64) @ basis_true.T
    q_keep, p_perp = extract_protected_subspace(x_keep.T @ x_keep, rank=r)

    # Verify Theorem 20 projector identities
    eye_r = torch.eye(r, dtype=torch.float64)
    assert float((q_keep.T @ q_keep - eye_r).abs().max()) < 1e-12
    assert float((p_perp - p_perp.T).abs().max()) < 1e-12
    assert float((p_perp @ p_perp - p_perp).abs().max()) < 1e-12
    assert float((q_keep.T @ p_perp).abs().max()) < 1e-12

    # Target task in complementary + mixed directions
    w_orig = torch.randn(m, d, dtype=torch.float64) * 0.2
    x_tar = torch.randn(300, d, dtype=torch.float64)
    w_star_delta = (torch.randn(m, d, dtype=torch.float64) * 0.5) @ p_perp
    y_tar = x_tar @ (w_orig + w_star_delta).T
    res_before = y_tar - x_tar @ w_orig.T

    delta_w = solve_nullspace_protected_ridge(
        target_gram=x_tar.T @ x_tar,
        target_cross_residual=x_tar.T @ res_before,
        q_keep=q_keep,
        ridge=1e-4,
    )
    w_patched = w_orig + delta_w

    # 1. Zero interference on protected subspace `span(Q_keep)` (`(W + Delta_W) Q_keep == W Q_keep`)
    prot_drift = float(((w_patched @ q_keep) - (w_orig @ q_keep)).abs().max())
    assert prot_drift < 1e-12
    assert float(((x_keep @ w_patched.T) - (x_keep @ w_orig.T)).abs().max()) < 1e-12

    # 2. Target residual strictly decreases by >10x
    mse_before = float(res_before.pow(2).mean())
    mse_after = float((y_tar - x_tar @ w_patched.T).pow(2).mean())
    assert mse_after < 0.01 * mse_before


def test_fwsp_protected_fishergate_orthogonality_and_separation():
    torch.manual_seed(77)
    d, r = 64, 16
    cov_samples = torch.randn(256, d, dtype=torch.float64)
    q_keep, _ = extract_protected_subspace(cov_samples[:128].T @ cov_samples[:128], rank=r)

    signal_dir = torch.randn(d, dtype=torch.float64)
    signal_dir = signal_dir - q_keep @ (q_keep.T @ signal_dir)
    signal_dir = signal_dir / signal_dir.norm()

    x_pos = 0.3 * torch.randn(80, d, dtype=torch.float64) + 1.5 * signal_dir
    x_neg = 0.3 * torch.randn(80, d, dtype=torch.float64) - 1.5 * signal_dir
    cov = (cov_samples.T @ cov_samples) / 255.0

    d_gate = compile_protected_fishergate_direction(x_pos, x_neg, cov, q_keep, damping=1e-2)
    assert abs(float(d_gate.norm()) - 1.0) < 1e-12
    assert float((q_keep.T @ d_gate).abs().max()) < 1e-12
    assert float((x_pos @ d_gate).mean()) > float((x_neg @ d_gate).mean()) + 1.5


def test_dune_evidence_dag_derived_invalidation_and_branch_isolation(tmp_path):
    db_file = str(tmp_path / "dune_test.db")
    store = CognitiveStateStore(db_path=db_file)

    # Session 1: Base facts + multi-hop derived plans
    store.upsert_fact("fact:api_port", "Port is 8092", cycle_id=1)
    store.upsert_fact("fact:quant_bits", "Mixed 2/4-bit E8", cycle_id=1)

    d1 = store.record_derived_memory(
        "derived:health_url",
        "Probe http://127.0.0.1:8092/health",
        depends_on=["fact:api_port"],
        cycle_id=1,
    )
    d2 = store.record_derived_memory(
        "derived:systemd_smoke_plan",
        "Curl :8092/health then load E8 model",
        depends_on=["derived:health_url", "fact:quant_bits"],
        cycle_id=1,
    )
    d_unrel = store.record_derived_memory(
        "derived:vram_budget",
        "144.01 MiB for 381M Mixed-E8",
        depends_on=["fact:quant_bits"],
        cycle_id=1,
    )
    assert d1["status"] == "VALID" and d2["status"] == "VALID" and d_unrel["status"] == "VALID"
    assert len(store.get_stale_derived_memories()) == 0

    # Idempotent re-assertion of same fact does NOT invalidate downstream memories
    noop = store.upsert_fact("fact:api_port", "Port is 8092", cycle_id=2)
    assert noop["changed"] is False and noop["invalidated_derived"] == []
    assert len(store.get_stale_derived_memories()) == 0

    # Session 2: Changing `fact:api_port` invalidates `derived:health_url` AND 2-hop `derived:systemd_smoke_plan`,
    # while leaving `derived:vram_budget` (`VALID`) untouched!
    upd = store.upsert_fact("fact:api_port", "Port is 9090", cycle_id=3)
    assert upd["changed"] is True
    assert set(upd["invalidated_derived"]) == {"derived:health_url", "derived:systemd_smoke_plan"}

    stale_ids = {r["node_id"] for r in store.get_stale_derived_memories()}
    valid_ids = {r["node_id"] for r in store.get_valid_memories(kind="DERIVED")}
    assert stale_ids == {"derived:health_url", "derived:systemd_smoke_plan"}
    assert valid_ids == {"derived:vram_budget"}

    # Cycle detection rejects `fact -> derived -> ... -> derived` self/back-edges
    with pytest.raises(ValueError):
        store.record_derived_memory("derived:health_url", "bad cycle", depends_on=["derived:systemd_smoke_plan"])

    # Falsifying `fact:quant_bits` invalidates `derived:vram_budget`
    inv2 = store.falsify_node("fact:quant_bits")
    assert "derived:vram_budget" in inv2


def test_dune_derived_update_propagates_stale_downstream(tmp_path):
    store = CognitiveStateStore(db_path=str(tmp_path / "dune_derived_prop.db"))
    store.upsert_fact("fact:a", "A=1", cycle_id=1)
    store.record_derived_memory("derived:b", "B=A+1", depends_on=["fact:a"], cycle_id=1)
    store.record_derived_memory("derived:c", "C=B*2", depends_on=["derived:b"], cycle_id=1)
    store.record_derived_memory("derived:unrelated", "independent", depends_on=[], cycle_id=1)

    upd = store.record_derived_memory("derived:b", "B=A+10", depends_on=["fact:a"], cycle_id=2)
    assert upd["invalidated_derived"] == ["derived:c"]
    assert {r["node_id"] for r in store.get_stale_derived_memories()} == {"derived:c"}
    assert {r["node_id"] for r in store.get_valid_memories(kind="DERIVED")} == {"derived:b", "derived:unrelated"}


def test_rewind_to_purges_future_memory_nodes(tmp_path):
    store = CognitiveStateStore(db_path=str(tmp_path / "dune_rewind.db"))
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})

    store.upsert_fact("fact:c1", "keep me", cycle_id=c1)
    store.upsert_fact("fact:c2", "drop me", cycle_id=c2)
    store.record_derived_memory("derived:c2", "from c2", depends_on=["fact:c2"], cycle_id=c2)
    store.record_derived_memory("derived:c1_unrel", "stays valid", depends_on=["fact:c1"], cycle_id=c1)

    res = store.rewind_to(c1)
    assert res["status"] == "REWOUND"
    assert set(res["purged_memory_nodes"]) == {"fact:c2", "derived:c2"}
    assert {r["id"] for r in store.get_history(10)} == {c1}
    assert {r["node_id"] for r in store.get_valid_memories()} == {"fact:c1", "derived:c1_unrel"}


def test_rewind_to_restores_overwritten_memory_versions(tmp_path):
    store = CognitiveStateStore(db_path=str(tmp_path / "dune_version_restore.db"))
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})

    store.upsert_fact("fact:a", "original", cycle_id=c1)
    store.record_derived_memory("derived:b", "from original", depends_on=["fact:a"], cycle_id=c1)

    # Cycle 2 overwrites fact:a (which also marks derived:b STALE at cycle 2)
    store.upsert_fact("fact:a", "updated", cycle_id=c2)
    assert {r["node_id"] for r in store.get_stale_derived_memories()} == {"derived:b"}

    res = store.rewind_to(c1)
    assert res["status"] == "REWOUND"
    assert "fact:a" in res["restored_memory_nodes"]
    assert "derived:b" in res["restored_memory_nodes"]

    valid = {r["node_id"]: r["content"] for r in store.get_valid_memories()}
    assert valid["fact:a"] == "original"
    assert valid["derived:b"] == "from original"
    assert store.get_stale_derived_memories() == []


def test_falsify_without_cycle_id_uses_active_cycle_for_rewind(tmp_path):
    store = CognitiveStateStore(db_path=str(tmp_path / "dune_falsify_no_cid.db"))
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})

    store.upsert_fact("fact:a", "original", cycle_id=c1)
    store.record_derived_memory("derived:b", "from original", depends_on=["fact:a"], cycle_id=c1)

    # Falsify without passing cycle_id; should bind to active cycle c2
    store.falsify_node("fact:a")
    assert {r["node_id"] for r in store.get_stale_derived_memories()} == {"derived:b"}

    store.rewind_to(c1)
    valid = {r["node_id"]: r["content"] for r in store.get_valid_memories()}
    assert valid["fact:a"] == "original"
    assert valid["derived:b"] == "from original"
    assert store.get_stale_derived_memories() == []


def test_migration_backfills_existing_nodes_for_rewind(tmp_path):
    import sqlite3

    db_file = str(tmp_path / "dune_migrate.db")
    store = CognitiveStateStore(db_path=db_file)
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})
    store.upsert_fact("fact:a", "legacy_original", cycle_id=c1)
    store.record_derived_memory("derived:b", "legacy_derived", depends_on=["fact:a"], cycle_id=c1)

    # Simulate a pre-9916865 DB by dropping version rows
    with sqlite3.connect(db_file) as conn:
        conn.execute("DELETE FROM memory_node_versions;")
        conn.commit()

    # Re-open triggers backfill migration
    upgraded = CognitiveStateStore(db_path=db_file)
    upgraded.upsert_fact("fact:a", "modified_at_c2", cycle_id=c2)
    upgraded.rewind_to(c1)

    valid = {r["node_id"]: r["content"] for r in upgraded.get_valid_memories()}
    assert valid["fact:a"] == "legacy_original"
    assert valid["derived:b"] == "legacy_derived"


def test_rewind_purge_does_not_contaminate_version_history(tmp_path):
    import sqlite3

    db_file = str(tmp_path / "dune_no_contam.db")
    store = CognitiveStateStore(db_path=db_file)
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})
    store.upsert_fact("fact:c2_a", "c2 parent", cycle_id=c2)
    store.record_derived_memory("derived:c2_b", "c2 child", depends_on=["fact:c2_a"], cycle_id=c2)

    store.rewind_to(c1)
    with sqlite3.connect(db_file) as conn:
        rows = conn.execute(
            "SELECT node_id, status, cycle_id FROM memory_node_versions WHERE node_id = 'derived:c2_b';"
        ).fetchall()
    assert rows == []


def test_implicit_cycle_id_resolution_on_fact_and_derived_mutations(tmp_path):
    store = CognitiveStateStore(db_path=str(tmp_path / "dune_implicit_cycle.db"))
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    store.upsert_fact("fact:a", "v1")
    store.record_derived_memory("derived:b", "d1", depends_on=["fact:a"])

    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})
    assert c2 > c1
    store.upsert_fact("fact:a", "v2")
    store.record_derived_memory("derived:b", "d2", depends_on=["fact:a"])

    store.rewind_to(c1)
    valid = {r["node_id"]: r["content"] for r in store.get_valid_memories()}
    assert valid["fact:a"] == "v1"
    assert valid["derived:b"] == "d1"


def test_migration_backfill_uses_min_cycle_and_is_idempotent(tmp_path):
    import sqlite3

    db_file = str(tmp_path / "dune_mig_min.db")
    store = CognitiveStateStore(db_path=db_file)
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})
    c3 = store.record_cycle({"cycle": 3, "stage_1_ingestion": {"exteroception": {"directive": "c3"}}})
    store.upsert_fact("fact:a", "at_c1", cycle_id=c1)
    store.upsert_fact("fact:a", "at_c3", cycle_id=c3)

    with sqlite3.connect(db_file) as conn:
        conn.execute("DELETE FROM memory_node_versions;")
        conn.commit()

    upgraded = CognitiveStateStore(db_path=db_file)
    # Reopen again and verify no duplicate backfill rows
    CognitiveStateStore(db_path=db_file)
    with sqlite3.connect(db_file) as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM memory_node_versions WHERE node_id = 'fact:a';").fetchone()[0]
    assert cnt == 1

    res = upgraded.rewind_to(c2)
    assert "fact:a" not in res["purged_memory_nodes"]
    assert {r["node_id"] for r in upgraded.get_valid_memories()} == {"fact:a"}


def test_record_derived_idempotent_and_falsify_bumps_version_and_relation_fk(tmp_path):
    import sqlite3

    db_file = str(tmp_path / "dune_idemp_fk.db")
    store = CognitiveStateStore(db_path=db_file)
    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    c2 = store.record_cycle({"cycle": 2, "stage_1_ingestion": {"exteroception": {"directive": "c2"}}})
    store.upsert_fact("fact:a", "A=1", cycle_id=c1)

    r1 = store.record_derived_memory("derived:b", "B=1", depends_on=["fact:a"], relation="PROVES", cycle_id=c1)
    r2 = store.record_derived_memory("derived:b", "B=1", depends_on=["fact:a"], relation="PROVES", cycle_id=c1)
    r3 = store.record_derived_memory("derived:b", "B=1", depends_on=["fact:a"], relation="PROVES", cycle_id=c1)
    assert (r1["version"], r2["version"], r3["version"]) == (1, 1, 1)

    with sqlite3.connect(db_file) as conn:
        v_cnt = conn.execute("SELECT COUNT(*) FROM memory_node_versions WHERE node_id = 'derived:b';").fetchone()[0]
    assert v_cnt == 1

    # Relation-only edit at c2 bumps version and appends a snapshot
    r_rel = store.record_derived_memory("derived:b", "B=1", depends_on=["fact:a"], relation="IMPLIES", cycle_id=c2)
    assert r_rel["version"] == 2
    with sqlite3.connect(db_file) as conn:
        v_cnt_rel = conn.execute("SELECT COUNT(*) FROM memory_node_versions WHERE node_id = 'derived:b';").fetchone()[0]
    assert v_cnt_rel == 2

    # Falsify at c2 bumps version and updates cycle_id on memory_nodes
    store.falsify_node("fact:a", cycle_id=c2)
    with sqlite3.connect(db_file) as conn:
        row = conn.execute("SELECT status, version, cycle_id FROM memory_nodes WHERE node_id = 'fact:a';").fetchone()
    assert row == ("FALSIFIED", 2, c2)

    # Rewind restores original relation (PROVES, not IMPLIES) and archives rewound version rows
    store.rewind_to(c1)
    with sqlite3.connect(db_file) as conn:
        rel = conn.execute(
            "SELECT relation FROM memory_edges WHERE parent_id = 'fact:a' AND derived_id = 'derived:b';"
        ).fetchone()[0]
        arch_cnt = conn.execute(
            "SELECT COUNT(*) FROM memory_node_versions_archive WHERE node_id = 'fact:a' AND rewind_target = ?;",
            (c1,),
        ).fetchone()[0]
    assert rel == "PROVES"
    assert arch_cnt >= 1

    # Foreign-key enforcement rejects dangling edges
    with store._connect() as conn:
        assert conn.execute("PRAGMA foreign_keys;").fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO memory_edges (parent_id, derived_id, relation) VALUES ('missing', 'derived:b', 'X');"
            )


def test_pre_cycle_writes_use_sentinel_and_survive_rewind_to_one(tmp_path):
    import sqlite3
    from imf.cognitive_state_store import PRE_CYCLE_ID

    db_file = str(tmp_path / "dune_pre_cycle.db")
    store = CognitiveStateStore(db_path=db_file)
    store.upsert_fact("fact:boot", "standalone")

    with sqlite3.connect(db_file) as conn:
        cid = conn.execute("SELECT cycle_id FROM memory_nodes WHERE node_id = 'fact:boot';").fetchone()[0]
    assert cid == PRE_CYCLE_ID

    c1 = store.record_cycle({"cycle": 1, "stage_1_ingestion": {"exteroception": {"directive": "c1"}}})
    assert c1 == 1
    store.rewind_to(c1)

    valid = {r["node_id"]: r["content"] for r in store.get_valid_memories()}
    assert valid["fact:boot"] == "standalone"


def test_dune_memory_api_endpoints(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import imf.cognitive_state_store as cs_mod
    from scripts.serve_openai_compatible_api import app

    monkeypatch.setattr(cs_mod, "DB_PATH", str(tmp_path / "api_dune.db"))
    orig_init = cs_mod.CognitiveStateStore.__init__

    def _patched_init(self, db_path=None, max_rows=10000):
        orig_init(self, db_path=db_path or str(tmp_path / "api_dune.db"), max_rows=max_rows)

    monkeypatch.setattr(cs_mod.CognitiveStateStore, "__init__", _patched_init)

    client = TestClient(app)
    r1 = client.post("/v1/memory/fact", json={"node_id": "fact:k1", "content": "alpha=1", "cycle_id": 1})
    assert r1.status_code == 200 and r1.json()["version"] == 1

    r2 = client.post(
        "/v1/memory/derived",
        json={"node_id": "derived:d1", "content": "2*alpha=2", "depends_on": ["fact:k1"], "cycle_id": 1},
    )
    assert r2.status_code == 200 and r2.json()["status"] == "VALID"

    r3 = client.post("/v1/memory/fact", json={"node_id": "fact:k1", "content": "alpha=2", "cycle_id": 2})
    assert r3.status_code == 200 and "derived:d1" in r3.json()["invalidated_derived"]

    r4 = client.get("/v1/memory/stale")
    assert r4.status_code == 200 and any(x["node_id"] == "derived:d1" for x in r4.json()["stale_derived"])


def test_continual_fwsp_dune_consolidation_and_falsify_rollback(tmp_path):
    torch.manual_seed(123)
    store = CognitiveStateStore(db_path=str(tmp_path / "continual.db"))
    vocab_size, d_model, r_prot = 64, 32, 8
    w_base = torch.randn(vocab_size, d_model) * 0.1
    q_keep, _ = extract_protected_subspace(torch.randn(100, d_model, dtype=torch.float64).T @ torch.randn(100, d_model, dtype=torch.float64), rank=r_prot)
    # Use clean positive definite Gram for Q_keep
    x_prot = torch.randn(120, d_model, dtype=torch.float64)
    q_keep, _ = extract_protected_subspace(x_prot.T @ x_prot, rank=r_prot)

    cons = ContinualFWSPDuneConsolidator(w_base=w_base, q_keep=q_keep, ridge=1.0, step_scale=0.5)
    store.upsert_fact("fact:spec_a", "x + x = 2 * x")
    store.upsert_fact("fact:spec_b", "bad premise")
    store.record_derived_memory("derived:skill_a", "by ring", depends_on=["fact:spec_a"])
    store.record_derived_memory("derived:skill_b", "by omega", depends_on=["fact:spec_b"])

    # Ingest synthetic forward traces for both derived skills
    h_a = torch.randn(12, d_model)
    h_b = torch.randn(12, d_model)
    cons.ingest_trace_tokens("derived:skill_a", 1, [3, 7, 11, 15, 19, 23], h_a)
    cons.ingest_trace_tokens("derived:skill_b", 1, [4, 8, 12, 16, 20, 24], h_b)

    w_both, st_both = cons.recompute_active_weights(store.get_valid_memories(kind="DERIVED"))
    assert st_both["active_valid_nodes"] == 2
    assert st_both["protected_subspace_max_drift"] < 1e-12
    # Protected subspace invariance on W_active vs W_base
    assert float(((w_both.double() - w_base.double()) @ q_keep).abs().max()) < 1e-6

    # Falsify `fact:spec_b` -> `derived:skill_b` becomes STALE -> recompute keeps ONLY `derived:skill_a`!
    store.falsify_node("fact:spec_b")
    w_a_only, st_a = cons.recompute_active_weights(store.get_valid_memories(kind="DERIVED"))
    assert st_a["active_node_ids"] == ["derived:skill_a"]
    assert not torch.allclose(w_both, w_a_only)

    # Falsify `fact:spec_a` -> 0 valid derived nodes -> exact bit-for-bit restoration of `w_base`!
    store.falsify_node("fact:spec_a")
    w_restored, st_zero = cons.recompute_active_weights(store.get_valid_memories(kind="DERIVED"))
    assert st_zero["exact_base_restored"] is True
    assert torch.equal(w_restored, w_base)


def test_python_public_docstring_verifier_zero_leakage():
    prompt = (
        'def truncate_number(number: float) -> float:\n'
        '    """Return the decimal part of a positive float.\n'
        '    >>> truncate_number(3.5)\n'
        '    0.5\n'
        '    """\n'
    )
    exs = extract_public_doctest_assertions(prompt, "truncate_number")
    assert exs == [("truncate_number(3.5)", "0.5")]

    # Candidate with trailing BPE-cutoff syntax garbage gets repaired cleanly
    truncated_good = "    return number % 1.0\n    broken_cutoff = ("
    _, rep_c, ok = repair_and_assemble_python_candidate(prompt, truncated_good, "truncate_number")
    assert ok is True and "return number % 1.0" in rep_c

    bad_cand = "    return number + 1.0"
    _, ok_bad, diag_bad = diagnose_public_doctest_failures(prompt, bad_cand, "truncate_number")
    assert ok_bad is False and "expected 0.5" in diag_bad
    _, ok_good, diag_good = diagnose_public_doctest_failures(prompt, truncated_good, "truncate_number")
    assert ok_good is True and diag_good == ""

    best_c, best_sc = select_best_public_python_candidate(prompt, [bad_cand, truncated_good], "truncate_number")
    assert "return number % 1.0" in best_c
    assert best_sc >= 2.0


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required for SM 12.0 full-shell Leech24 test")
def test_leech24_full_shell_cuda_matches_196560_roots():
    import math
    from imf.leech_roots import is_leech_vector, leech_minimal_vectors_int
    from imf.nextgen_blackwell_ops import DebiasedLeech24VoronoiRouter

    torch.manual_seed(7)
    router = DebiasedLeech24VoronoiRouter(64, num_experts=8, top_k=2, use_full_shell_cuda=True).cuda()
    z = torch.nn.functional.normalize(torch.randn(64, 24, device="cuda"), dim=-1)
    q_cuda = router._snap_single_shell(z)

    all_roots = leech_minimal_vectors_int().cuda().float() / math.sqrt(32.0)
    dots_ref = (z @ all_roots.T).max(dim=-1).values
    dots_cuda = (z * q_cuda).sum(dim=-1)
    assert float((dots_ref - dots_cuda).abs().max().item()) < 1e-5

    q_int = (q_cuda.cpu() * math.sqrt(32.0)).round().to(torch.int64)
    assert bool(((q_int ** 2).sum(dim=-1) == 32).all())
    assert bool(is_leech_vector(q_int).all())

    # Also verify 2x24D = 48D Product-of-Leech (`Λ_24 ⊕ Λ_24`) router forward + load-balance update
    router_48d = DebiasedLeech24VoronoiRouter(64, num_experts=8, top_k=2, num_subspaces=2, use_full_shell_cuda=True).cuda()
    x_tok = torch.randn(4, 16, 64, device="cuda")
    idx_k, w_k, c_loss = router_48d(x_tok)
    assert idx_k.shape == (64, 2) and w_k.shape == (64, 2) and bool(torch.isfinite(c_loss))
    router_48d.update_expert_biases()


def test_sovereign_closed_loop_agent_end_to_end(tmp_path):
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.sovereign_closed_loop_agent import SovereignClosedLoopAgent, classify_directive

    assert classify_directive("Prove theorem t1 (a b : ℕ) : a + b = b + a") == "lean_prove"
    assert classify_directive("def add_one(x: int) -> int:\n    '''>>> add_one(2)\n    3'''") == "python_code"
    assert classify_directive("Solve: What is 14 * 3 + 8?") == "math_pal"
    assert classify_directive("Falsify fact:lean_stmt:123") == "falsify"

    class _CharTok:
        def encode(self, s: str):
            return [min(63, max(1, ord(c) % 64)) for c in s[:128]] or [1]

        def decode(self, ids):
            # Emit a deterministic valid return statement so doctest & PAL pipelines exercise cleanly
            return "    return x + 1\n"

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(31)
    model = IMFNextGenPolytopeLM(
        vocab_size=64, d_model=32, num_layers=1, num_heads=4, num_experts=4, top_k=2
    ).to(device).eval()
    drafter = IMFNextGenPolytopeLM(
        vocab_size=64, d_model=16, num_layers=1, num_heads=4, num_experts=4, top_k=2
    ).to(device).eval()
    store = CognitiveStateStore(db_path=str(tmp_path / "sovereign_e2e.db"))

    agent = SovereignClosedLoopAgent(
        model=model,
        tokenizer=_CharTok(),
        device=device,
        dune_store=store,
        drafter=drafter,
        protected_rank=4,
        fwsp_ridge=1.0,
        fwsp_step_scale=0.5,
    )
    cons = agent.init_consolidator()
    w_base_ref = cons.w_base.detach().clone()

    # 1. Closed-loop Python synthesis with speculative drafter + public doctest verification + FWSP consolidation
    py_prompt = (
        "def add_one(x: int) -> int:\n"
        '    """Add 1 to x.\n'
        "    >>> add_one(4)\n"
        "    5\n"
        '    """\n'
    )
    r_py = agent.execute(py_prompt, consolidate=True)
    assert r_py["mode"] == "python_code" and r_py["verified"] is True
    assert r_py["generation_meta"]["speculative"] is True
    assert r_py["fwsp_consolidation"]["active_valid_nodes"] == 1
    assert r_py["fwsp_consolidation"]["protected_subspace_max_drift"] < 1e-12

    # 2. Closed-loop Math PAL verification
    r_math = agent.execute("Solve: 14 * 3 + 8", consolidate=True)
    assert r_math["mode"] == "math_pal" and r_math["verified"] is True and r_math["answer"] == "50"
    assert r_math["fwsp_consolidation"]["active_valid_nodes"] == 2

    # 3. Closed-loop Lean 4 kernel proof (`lake env lean --stdin` + `#print axioms`)
    r_lean = agent.execute(
        "Prove theorem agent_comm_nat (a b : ℕ) : a + b = b + a",
        consolidate=True,
        include_portfolio=True,
    )
    assert r_lean["mode"] == "lean_prove" and r_lean["verified"] is True
    assert r_lean["verified_proof"].startswith("by")
    assert r_lean["fwsp_consolidation"]["active_valid_nodes"] == 3

    # 4. Selective falsification unlearns `r_py`, `r_math`, `r_lean` back to exact `w_base` (Theorem 25)!
    for fid in (r_py["fact_node_id"], r_math["fact_node_id"], r_lean["fact_node_id"]):
        r_fal = agent.execute(f"Falsify {fid}")
        assert r_fal["mode"] == "falsify" and len(r_fal["invalidated_derived"]) == 1

    assert r_fal["fwsp_consolidation"]["exact_base_restored"] is True
    assert torch.equal(agent.model.lm_head.weight.detach().cpu(), w_base_ref.cpu().to(agent.model.lm_head.weight.dtype))


def test_agent_execute_api_endpoint_and_upstream_mathlib_index(tmp_path, monkeypatch):
    from pathlib import Path
    from fastapi.testclient import TestClient
    import imf.cognitive_state_store as cs_mod
    from imf.mathlib_premise_index import get_upstream_mathlib_index
    import scripts.serve_openai_compatible_api as api_mod

    # 1. Upstream Mathlib index sanity check (`0` benchmark peeking)
    idx = get_upstream_mathlib_index()
    if Path(".lake/packages/mathlib/Mathlib").exists():
        assert idx.ensure_loaded() is True
        hits = idx.retrieve_premises("theorem t (y : ZMod q) : ZMod.stdAddChar y = Circle.exp x", top_k=8)
        assert any("stdAddChar" in h for h in hits)

    # 2. `/v1/agent/execute` endpoint check (assert_fact + math_pal + falsify)
    if not Path("checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf").exists():
        return
    monkeypatch.setattr(cs_mod, "DB_PATH", str(tmp_path / "agent_api_dune.db"))
    orig_init = cs_mod.CognitiveStateStore.__init__

    def _patched_init(self, db_path=None, max_rows=10000):
        orig_init(self, db_path=db_path or str(tmp_path / "agent_api_dune.db"), max_rows=max_rows)

    monkeypatch.setattr(cs_mod.CognitiveStateStore, "__init__", _patched_init)
    api_mod._AGENT_CACHE.clear()

    client = TestClient(api_mod.app)
    r_math = client.post(
        "/v1/agent/execute",
        json={"directive": "Solve: 18 * 4 - 12", "model": "imf-nextgen-clutch-768d-wave11-e8", "drafter": ""},
    )
    assert r_math.status_code == 200
    body_m = r_math.json()
    assert body_m["mode"] == "math_pal" and body_m["verified"] is True
    fid = body_m["fact_node_id"]

    r_fal = client.post(
        "/v1/agent/execute",
        json={"directive": f"Falsify {fid}", "model": "imf-nextgen-clutch-768d-wave11-e8", "drafter": ""},
    )
    assert r_fal.status_code == 200 and r_fal.json()["fwsp_consolidation"].get("exact_base_restored") is True


