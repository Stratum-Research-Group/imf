#!/usr/bin/env python3
"""
imf/cognitive_state_store.py
Sovereign Cognitive State Store & Checkpoint Engine
Persists the 6-stage cognitive loop cycles (GWT, IIT, Metacognitive Interrogation, Specious Present)
into an append-only WAL SQLite database under data/cognitive_state/cognitive_loop.db.
"""

import os
import time
import json
import sqlite3
from typing import Dict, Any, List, Optional

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cognitive_state")
DB_PATH = os.path.join(DB_DIR, "cognitive_loop.db")
# Sentinel cycle_id for writes made before any cognitive cycle exists (outside rewind_to's scope).
PRE_CYCLE_ID = 0


class CognitiveStateStore:
    def __init__(self, db_path: str = DB_PATH, max_rows: int = 10000):
        self.db_path = db_path
        self.max_rows = max_rows
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self):
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cognitive_cycles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    agent_id TEXT NOT NULL,
                    cycle INTEGER NOT NULL,
                    directive TEXT NOT NULL,
                    device TEXT NOT NULL,
                    vram_headroom_mb REAL,
                    lean4_invariants TEXT,
                    surprise_score REAL,
                    surprise_detected INTEGER,
                    ignited INTEGER,
                    focal_object TEXT,
                    global_workspace_json TEXT,
                    metacognitive_json TEXT,
                    final_verdict TEXT,
                    duration_ms REAL
                );
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_cog_cycles_ts ON cognitive_cycles(timestamp);
            """)
            # DUNE Evidence Graph (`arXiv:2612.03740`): explicit source-fact -> derived-memory provenance DAG
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_nodes (
                    node_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL CHECK(kind IN ('FACT', 'DERIVED')),
                    content TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'VALID' CHECK(status IN ('VALID', 'STALE', 'FALSIFIED')),
                    version INTEGER NOT NULL DEFAULT 1,
                    cycle_id INTEGER,
                    updated_at REAL NOT NULL
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_edges (
                    parent_id TEXT NOT NULL,
                    derived_id TEXT NOT NULL,
                    relation TEXT NOT NULL DEFAULT 'DEPENDS_ON',
                    PRIMARY KEY (parent_id, derived_id),
                    FOREIGN KEY (parent_id) REFERENCES memory_nodes(node_id) ON DELETE CASCADE,
                    FOREIGN KEY (derived_id) REFERENCES memory_nodes(node_id) ON DELETE CASCADE
                );
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_mem_edges_parent ON memory_edges(parent_id);
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_node_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    node_id TEXT NOT NULL,
                    kind TEXT NOT NULL CHECK(kind IN ('FACT', 'DERIVED')),
                    content TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('VALID', 'STALE', 'FALSIFIED')),
                    version INTEGER NOT NULL,
                    cycle_id INTEGER,
                    parents_json TEXT NOT NULL DEFAULT '[]',
                    relation TEXT NOT NULL DEFAULT 'DEPENDS_ON',
                    updated_at REAL NOT NULL
                );
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_mem_versions_node ON memory_node_versions(node_id, id DESC);
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_mem_versions_cycle ON memory_node_versions(cycle_id);
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_node_versions_archive (
                    id INTEGER,
                    node_id TEXT,
                    kind TEXT,
                    content TEXT,
                    status TEXT,
                    version INTEGER,
                    cycle_id INTEGER,
                    parents_json TEXT,
                    relation TEXT,
                    updated_at REAL,
                    archived_at REAL,
                    rewind_target INTEGER
                );
            """)
            # Backfill initial version snapshots for pre-existing nodes (b77f114 -> 9916865+ migration)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT MIN(id) FROM cognitive_cycles;")
            _min_cycle = cur.fetchone()[0]
            cur.execute("""
                SELECT node_id, kind, content, status, version, cycle_id, updated_at
                FROM memory_nodes
                WHERE node_id NOT IN (SELECT DISTINCT node_id FROM memory_node_versions);
            """)
            for row in cur.fetchall():
                cur.execute(
                    "SELECT parent_id, relation FROM memory_edges WHERE derived_id = ?;",
                    (row["node_id"],),
                )
                edge_rows = cur.fetchall()
                parents = sorted(str(e["parent_id"]) for e in edge_rows)
                rel = str(edge_rows[0]["relation"]) if edge_rows else "DEPENDS_ON"
                self._append_version(
                    cur,
                    str(row["node_id"]),
                    str(row["kind"]),
                    str(row["content"]),
                    str(row["status"]),
                    int(row["version"]),
                    _min_cycle if _min_cycle is not None else row["cycle_id"],
                    parents,
                    rel,
                    float(row["updated_at"]),
                )
            conn.commit()

    def record_cycle(self, cycle_data: Dict[str, Any]) -> int:
        stage1 = cycle_data.get("stage_1_ingestion", {})
        extero = stage1.get("exteroception", {})
        intero = stage1.get("interoception", {})
        stage2 = cycle_data.get("stage_2_surprise_detection", {})
        stage3 = cycle_data.get("stage_3_ignition", {})
        stage4 = cycle_data.get("stage_4_global_broadcast", {})
        stage5 = cycle_data.get("stage_5_metacognitive_interrogation", {})

        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO cognitive_cycles (
                    timestamp, agent_id, cycle, directive, device, vram_headroom_mb,
                    lean4_invariants, surprise_score, surprise_detected, ignited,
                    focal_object, global_workspace_json, metacognitive_json,
                    final_verdict, duration_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                time.time(),
                cycle_data.get("agent_id", "IMF-Core-Mind"),
                cycle_data.get("cycle", 1),
                extero.get("directive", ""),
                intero.get("device", "NVIDIA GeForce RTX 5060 Ti"),
                intero.get("vram_headroom_mb", 0.0),
                intero.get("lean4_invariants", "0 sorry | 0 axioms"),
                stage2.get("prediction_error", 0.0),
                1 if stage2.get("surprise_detected", False) else 0,
                1 if stage3.get("ignited", False) else 0,
                stage3.get("focal_object", ""),
                json.dumps(stage4.get("global_workspace", {})),
                json.dumps(stage5),
                cycle_data.get("final_verdict", ""),
                cycle_data.get("execution_duration_ms", 0.0)
            ))
            rowid = cur.lastrowid
            if self.max_rows > 0:
                conn.execute(
                    "DELETE FROM cognitive_cycles WHERE id NOT IN (SELECT id FROM cognitive_cycles ORDER BY id DESC LIMIT ?)",
                    (self.max_rows,),
                )
            conn.commit()
            return rowid

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("""
                SELECT * FROM cognitive_cycles ORDER BY id DESC LIMIT ?;
            """, (limit,))
            rows = cur.fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def _append_version(
        cur: sqlite3.Cursor,
        node_id: str,
        kind: str,
        content: str,
        status: str,
        version: int,
        cycle_id: Optional[int],
        parents: List[str],
        relation: str,
        now: float,
    ) -> None:
        cur.execute(
            """
            INSERT INTO memory_node_versions
                (node_id, kind, content, status, version, cycle_id, parents_json, relation, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (node_id, kind, content, status, version, cycle_id, json.dumps(parents), relation, now),
        )

    def rewind_to(self, cycle_id: int) -> Dict[str, Any]:
        now = time.time()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT * FROM cognitive_cycles WHERE id = ?;", (cycle_id,))
            row = cur.fetchone()
            if not row:
                return {"status": "NOT_FOUND", "cycle_id": cycle_id}

            # Identify nodes that currently sit past the rewind point
            cur.execute("SELECT node_id FROM memory_nodes WHERE cycle_id > ?;", (cycle_id,))
            touched_nodes = {str(r["node_id"]) for r in cur.fetchall()}

            # Also identify any nodes that have version history entries past the rewind point
            cur.execute("SELECT DISTINCT node_id FROM memory_node_versions WHERE cycle_id > ?;", (cycle_id,))
            touched_nodes.update(str(r["node_id"]) for r in cur.fetchall())

            # Archive future version snapshots before removing them from active history
            cur.execute(
                """
                INSERT INTO memory_node_versions_archive
                    (id, node_id, kind, content, status, version, cycle_id, parents_json, relation, updated_at, archived_at, rewind_target)
                SELECT id, node_id, kind, content, status, version, cycle_id, parents_json, relation, updated_at, ?, ?
                FROM memory_node_versions
                WHERE cycle_id > ?;
                """,
                (now, cycle_id, cycle_id),
            )
            cur.execute("DELETE FROM memory_node_versions WHERE cycle_id > ?;", (cycle_id,))

            restored_nodes: List[str] = []
            purged_nodes: List[str] = []
            for nid in sorted(touched_nodes):
                cur.execute(
                    """
                    SELECT kind, content, status, version, cycle_id, parents_json, relation, updated_at
                    FROM memory_node_versions
                    WHERE node_id = ?
                    ORDER BY id DESC
                    LIMIT 1;
                    """,
                    (nid,),
                )
                snap = cur.fetchone()
                if snap is not None:
                    cur.execute(
                        """
                        INSERT INTO memory_nodes (node_id, kind, content, status, version, cycle_id, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(node_id) DO UPDATE SET
                            kind = excluded.kind,
                            content = excluded.content,
                            status = excluded.status,
                            version = excluded.version,
                            cycle_id = excluded.cycle_id,
                            updated_at = excluded.updated_at;
                        """,
                        (
                            nid,
                            snap["kind"],
                            snap["content"],
                            snap["status"],
                            snap["version"],
                            snap["cycle_id"],
                            snap["updated_at"],
                        ),
                    )
                    cur.execute("DELETE FROM memory_edges WHERE derived_id = ?;", (nid,))
                    parents = json.loads(snap["parents_json"] or "[]")
                    for p_id in parents:
                        cur.execute(
                            "INSERT OR IGNORE INTO memory_edges (parent_id, derived_id, relation) VALUES (?, ?, ?);",
                            (p_id, nid, snap["relation"] or "DEPENDS_ON"),
                        )
                    restored_nodes.append(nid)
                else:
                    purged_nodes.append(nid)

            invalidated: List[str] = []
            if purged_nodes:
                purged_set = set(purged_nodes)
                for nid in purged_nodes:
                    invalidated.extend(
                        self._propagate_stale_closure(
                            cur,
                            nid,
                            target_status="STALE",
                            now=now,
                            cycle_id=cycle_id,
                            skip_version_ids=purged_set,
                        )
                    )
                invalidated = sorted({nid for nid in invalidated if nid not in purged_set})
                ph = ",".join("?" for _ in purged_nodes)
                cur.execute(
                    f"DELETE FROM memory_edges WHERE parent_id IN ({ph}) OR derived_id IN ({ph});",
                    [*purged_nodes, *purged_nodes],
                )
                cur.execute(f"DELETE FROM memory_nodes WHERE node_id IN ({ph});", purged_nodes)

            # Purge subsequent cycles to rewind specious present
            cur.execute("DELETE FROM cognitive_cycles WHERE id > ?;", (cycle_id,))
            conn.commit()
            return {
                "status": "REWOUND",
                "current_cycle": dict(row),
                "restored_memory_nodes": restored_nodes,
                "purged_memory_nodes": purged_nodes,
                "invalidated_derived": invalidated,
            }

    # ------------------------------------------------------------------
    # DUNE Evidence Graph (`arXiv:2612.03740`): Incremental Derived-Memory Maintenance
    # ------------------------------------------------------------------
    @staticmethod
    def _resolve_cycle_id(cur: sqlite3.Cursor, cycle_id: Optional[int]) -> int:
        if cycle_id is not None:
            return cycle_id
        cur.execute("SELECT MAX(id) FROM cognitive_cycles;")
        max_row = cur.fetchone()
        return int(max_row[0]) if (max_row and max_row[0] is not None) else PRE_CYCLE_ID

    def upsert_fact(self, node_id: str, content: str, cycle_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Inserts or updates a foundational `FACT` node. If `content` changed vs the stored `VALID`
        value, increments `version` and automatically propagates `STALE` status across all
        transitive downstream `DERIVED` memories via a single SQLite recursive CTE!
        """
        now = time.time()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            effective_cycle_id = self._resolve_cycle_id(cur, cycle_id)
            cur.execute("SELECT content, version, status FROM memory_nodes WHERE node_id = ?;", (node_id,))
            prev = cur.fetchone()
            if prev is None:
                cur.execute(
                    """
                    INSERT INTO memory_nodes (node_id, kind, content, status, version, cycle_id, updated_at)
                    VALUES (?, 'FACT', ?, 'VALID', 1, ?, ?);
                    """,
                    (node_id, content, effective_cycle_id, now),
                )
                self._append_version(
                    cur, node_id, "FACT", content, "VALID", 1, effective_cycle_id, [], "DEPENDS_ON", now
                )
                conn.commit()
                return {"node_id": node_id, "version": 1, "changed": True, "invalidated_derived": []}

            changed = (prev["content"] != content) or (prev["status"] != "VALID")
            new_ver = int(prev["version"]) + (1 if changed else 0)
            cur.execute(
                """
                UPDATE memory_nodes
                SET kind = 'FACT', content = ?, status = 'VALID', version = ?, cycle_id = ?, updated_at = ?
                WHERE node_id = ?;
                """,
                (content, new_ver, effective_cycle_id, now, node_id),
            )
            if changed:
                self._append_version(
                    cur, node_id, "FACT", content, "VALID", new_ver, effective_cycle_id, [], "DEPENDS_ON", now
                )
            invalidated: List[str] = []
            if changed:
                invalidated = self._propagate_stale_closure(
                    cur, node_id, target_status="STALE", now=now, cycle_id=effective_cycle_id
                )
            conn.commit()
            return {"node_id": node_id, "version": new_ver, "changed": changed, "invalidated_derived": invalidated}

    def record_derived_memory(
        self,
        node_id: str,
        content: str,
        depends_on: List[str],
        relation: str = "DEPENDS_ON",
        cycle_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Records a `DERIVED` conclusion/plan/lemma tied to `depends_on` parent nodes in the Evidence Graph.
        Rejects cycles (`node_id` reachable from `depends_on`) and marks the derived memory `STALE`
        immediately if any upstream dependency is currently `STALE` or `FALSIFIED`.
        """
        if node_id in depends_on:
            raise ValueError(f"Self-dependency cycle on node '{node_id}'")
        now = time.time()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            effective_cycle_id = self._resolve_cycle_id(cur, cycle_id)
            # Cycle check: ensure `node_id` is not already an ancestor of any `p_id` in `depends_on`
            if depends_on:
                placeholders = ",".join("?" for _ in depends_on)
                cur.execute(
                    f"""
                    WITH RECURSIVE reach(id) AS (
                        SELECT derived_id FROM memory_edges WHERE parent_id = ?
                        UNION
                        SELECT e.derived_id FROM memory_edges e JOIN reach r ON e.parent_id = r.id
                    )
                    SELECT id FROM reach WHERE id IN ({placeholders});
                    """,
                    [node_id, *depends_on],
                )
                cyc = [r["id"] for r in cur.fetchall()]
                if cyc:
                    raise ValueError(f"Adding edges {depends_on} -> {node_id} creates a cycle via {cyc}")

                cur.execute(
                    f"SELECT status FROM memory_nodes WHERE node_id IN ({placeholders});",
                    depends_on,
                )
                parent_rows = cur.fetchall()
                if len(parent_rows) != len(set(depends_on)):
                    raise KeyError(f"Missing parent node(s) among {depends_on}")
                init_status = "VALID" if all(r["status"] == "VALID" for r in parent_rows) else "STALE"
            else:
                init_status = "VALID"

            new_parents = sorted(set(depends_on))
            cur.execute("SELECT content, status, version FROM memory_nodes WHERE node_id = ?;", (node_id,))
            prev = cur.fetchone()
            prev_parents: List[str] = []
            prev_relation: Optional[str] = None
            if prev is not None:
                cur.execute("SELECT parent_id, relation FROM memory_edges WHERE derived_id = ?;", (node_id,))
                edge_rows = cur.fetchall()
                prev_parents = sorted(str(r["parent_id"]) for r in edge_rows)
                prev_relation = str(edge_rows[0]["relation"]) if edge_rows else "DEPENDS_ON"
            changed = (
                prev is not None
                and (
                    prev["content"] != content
                    or prev["status"] != init_status
                    or prev_parents != new_parents
                    or prev_relation != relation
                )
            )
            ver = (int(prev["version"]) + 1) if (prev is not None and changed) else (int(prev["version"]) if prev is not None else 1)
            cur.execute(
                """
                INSERT INTO memory_nodes (node_id, kind, content, status, version, cycle_id, updated_at)
                VALUES (?, 'DERIVED', ?, ?, ?, ?, ?)
                ON CONFLICT(node_id) DO UPDATE SET
                    kind = 'DERIVED',
                    content = excluded.content,
                    status = excluded.status,
                    version = excluded.version,
                    cycle_id = excluded.cycle_id,
                    updated_at = excluded.updated_at;
                """,
                (node_id, content, init_status, ver, effective_cycle_id, now),
            )
            cur.execute("DELETE FROM memory_edges WHERE derived_id = ?;", (node_id,))
            for p_id in new_parents:
                cur.execute(
                    "INSERT INTO memory_edges (parent_id, derived_id, relation) VALUES (?, ?, ?);",
                    (p_id, node_id, relation),
                )
            if prev is None or changed:
                self._append_version(
                    cur, node_id, "DERIVED", content, init_status, ver, effective_cycle_id, new_parents, relation, now
                )
            invalidated: List[str] = []
            if changed:
                invalidated = self._propagate_stale_closure(
                    cur, node_id, target_status="STALE", now=now, cycle_id=effective_cycle_id
                )
            conn.commit()
            return {
                "node_id": node_id,
                "status": init_status,
                "version": ver,
                "parents": new_parents,
                "invalidated_derived": invalidated,
            }

    def falsify_node(self, node_id: str, cycle_id: Optional[int] = None) -> List[str]:
        """Marks `node_id` `FALSIFIED` and marks all transitive downstream derived memories `STALE`."""
        now = time.time()
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            effective_cycle_id = self._resolve_cycle_id(cur, cycle_id)
            cur.execute(
                "UPDATE memory_nodes SET status = 'FALSIFIED', version = version + 1, cycle_id = COALESCE(?, cycle_id), updated_at = ? WHERE node_id = ?;",
                (effective_cycle_id, now, node_id),
            )
            cur.execute(
                "SELECT kind, content, status, version, cycle_id FROM memory_nodes WHERE node_id = ?;",
                (node_id,),
            )
            row = cur.fetchone()
            if row is not None:
                cur.execute("SELECT parent_id, relation FROM memory_edges WHERE derived_id = ?;", (node_id,))
                edge_rows = cur.fetchall()
                parents = sorted(str(e["parent_id"]) for e in edge_rows)
                rel = str(edge_rows[0]["relation"]) if edge_rows else "DEPENDS_ON"
                self._append_version(
                    cur,
                    node_id,
                    str(row["kind"]),
                    str(row["content"]),
                    "FALSIFIED",
                    int(row["version"]),
                    effective_cycle_id if effective_cycle_id is not None else row["cycle_id"],
                    parents,
                    rel,
                    now,
                )
            inv = self._propagate_stale_closure(
                cur, node_id, target_status="STALE", now=now, cycle_id=effective_cycle_id
            )
            conn.commit()
            return inv

    @staticmethod
    def _propagate_stale_closure(
        cur: sqlite3.Cursor,
        root_id: str,
        target_status: str,
        now: float,
        cycle_id: Optional[int] = None,
        skip_version_ids: Optional[set] = None,
    ) -> List[str]:
        cur.execute(
            """
            WITH RECURSIVE downstream(id) AS (
                SELECT derived_id FROM memory_edges WHERE parent_id = ?
                UNION
                SELECT e.derived_id FROM memory_edges e JOIN downstream d ON e.parent_id = d.id
            )
            SELECT id FROM downstream;
            """,
            (root_id,),
        )
        affected = [str(r[0]) for r in cur.fetchall()]
        if affected:
            ph = ",".join("?" for _ in affected)
            cur.execute(
                f"UPDATE memory_nodes SET status = ?, updated_at = ? WHERE node_id IN ({ph});",
                [target_status, now, *affected],
            )
            for nid in affected:
                if skip_version_ids and nid in skip_version_ids:
                    continue
                cur.execute(
                    "SELECT kind, content, version, cycle_id FROM memory_nodes WHERE node_id = ?;",
                    (nid,),
                )
                n_row = cur.fetchone()
                if n_row is None:
                    continue
                cur.execute("SELECT parent_id, relation FROM memory_edges WHERE derived_id = ?;", (nid,))
                e_rows = cur.fetchall()
                parents = sorted(str(e[0]) for e in e_rows)
                rel = str(e_rows[0][1]) if e_rows else "DEPENDS_ON"
                CognitiveStateStore._append_version(
                    cur,
                    nid,
                    str(n_row[0]),
                    str(n_row[1]),
                    target_status,
                    int(n_row[2]),
                    cycle_id if cycle_id is not None else n_row[3],
                    parents,
                    rel,
                    now,
                )
        return affected

    def get_valid_memories(self, kind: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            if kind:
                cur.execute(
                    "SELECT * FROM memory_nodes WHERE status = 'VALID' AND kind = ? ORDER BY updated_at DESC;",
                    (kind,),
                )
            else:
                cur.execute("SELECT * FROM memory_nodes WHERE status = 'VALID' ORDER BY updated_at DESC;")
            return [dict(r) for r in cur.fetchall()]

    def get_stale_derived_memories(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT * FROM memory_nodes WHERE kind = 'DERIVED' AND status != 'VALID' ORDER BY updated_at DESC;")
            return [dict(r) for r in cur.fetchall()]


if __name__ == "__main__":
    store = CognitiveStateStore()
    sample = {
        "agent_id": "IMF-Core-Mind",
        "cycle": 1,
        "stage_1_ingestion": {
            "exteroception": {"directive": "Test persistence"},
            "interoception": {"device": "RTX 5060 Ti", "vram_headroom_mb": 12000, "lean4_invariants": "0 sorry"}
        },
        "stage_2_surprise_detection": {"prediction_error": 0.042, "surprise_detected": True},
        "stage_3_ignition": {"ignited": True, "focal_object": "Lattice invariant check"},
        "stage_4_global_broadcast": {"global_workspace": {"imf-70b-plq": "Active"}},
        "stage_5_metacognitive_interrogation": {"stance": "GROUNDED_CONVICTION"},
        "execution_duration_ms": 12.5,
        "final_verdict": "Verified persistence store"
    }
    rowid = store.record_cycle(sample)
    print(f"[✓] Recorded cycle row {rowid}")
    history = store.get_history(5)
    print(f"[✓] Retrieved {len(history)} cycles from WAL SQLite store.")
