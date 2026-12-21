"""
imf/mcts_lean_prover.py
Automated Theorem Prover combining:
- Persistent Lean 4 LSP server (`lean --server` / `lake env lean --server`) to amortize Mathlib imports
- Batched Lean 4 tactic-combinator synthesis (`first | (tac; done) | ...`)
- Mathlib `exact?` / `apply?` premise-search suggestion parsing ("Try this: ...")
- UCB1 Monte Carlo Tree Search (MCTS) with ETH cut factorization
"""

import atexit
import json
import math
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


CORE_TACTIC_POOL: List[str] = [
    "omega",
    "decide",
    "rfl",
    "simp",
    "subst h",
    "rw [Nat.pow_two]",
    "rw [Nat.add_mul]",
    "rw [Nat.mul_add]",
    "rw [Nat.mul_comm]",
    "rw [Nat.pow_add]",
    "dsimp",
    "intro h",
    "rcases h with rfl | rfl",
]

MATHLIB_TACTIC_POOL: List[str] = [
    "rfl",
    "omega",
    "decide",
    "ring",
    "linarith",
    "nlinarith",
    "norm_num",
    "positivity",
    "abel",
    "aesop",
    "simp_all",
    "field_simp; ring",
    "ext; simp_all; ring",
]


class PersistentLeanServer:
    """
    Lightweight JSON-RPC client for `lean --server` / `lake env lean --server`.
    Keeps Mathlib loaded in memory across repeated tactic checks.
    """

    def __init__(self, use_mathlib: bool = False, project_root: Optional[Path] = None):
        self.use_mathlib = use_mathlib
        self.project_root = Path(project_root) if project_root else Path(__file__).resolve().parent.parent
        self._proc: Optional[subprocess.Popen] = None
        self._req_id = 0
        self._doc_version = 0
        self._doc_opened = False
        self._doc_uri = (self.project_root / "_atp_scratch.lean").as_uri()
        self._lock = threading.Lock()
        self._diagnostics: Dict[str, List[Dict[str, Any]]] = {}
        self._diag_events: Dict[str, threading.Event] = {}
        self._reader_thread: Optional[threading.Thread] = None

    def start(self) -> bool:
        if self._proc is not None and self._proc.poll() is None:
            return True
        cmd = ["lake", "env", "lean", "--server"] if self.use_mathlib else ["lean", "--server"]
        cwd = str(self.project_root) if self.use_mathlib else None
        self._doc_opened = False
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                cwd=cwd,
            )
        except OSError:
            self._proc = None
            return False

        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

        init_id = self._send_request(
            "initialize",
            {
                "processId": None,
                "rootUri": self.project_root.as_uri(),
                "capabilities": {},
            },
        )
        if init_id is None:
            self.close()
            return False
        self._send_notification("initialized", {})
        return True

    def _write_msg(self, payload: Dict[str, Any]) -> bool:
        if self._proc is None or self._proc.stdin is None:
            return False
        body = json.dumps(payload).encode("utf-8")
        header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
        try:
            self._proc.stdin.write(header + body)
            self._proc.stdin.flush()
            return True
        except OSError:
            return False

    def _send_request(self, method: str, params: Dict[str, Any]) -> Optional[int]:
        with self._lock:
            self._req_id += 1
            rid = self._req_id
        ok = self._write_msg({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        return rid if ok else None

    def _send_notification(self, method: str, params: Dict[str, Any]) -> None:
        self._write_msg({"jsonrpc": "2.0", "method": method, "params": params})

    def _read_loop(self) -> None:
        assert self._proc is not None and self._proc.stdout is not None
        stdout = self._proc.stdout
        while self._proc.poll() is None:
            content_length = 0
            while True:
                line = stdout.readline()
                if not line:
                    return
                if line in (b"\r\n", b"\n"):
                    break
                low = line.decode("ascii", errors="ignore").lower()
                if low.startswith("content-length:"):
                    content_length = int(low.split(":", 1)[1].strip())
            if content_length <= 0:
                continue
            data = stdout.read(content_length)
            if not data:
                return
            try:
                msg = json.loads(data.decode("utf-8"))
            except json.JSONDecodeError:
                continue
            if msg.get("method") == "textDocument/publishDiagnostics":
                params = msg.get("params", {})
                uri = params.get("uri", "")
                self._diagnostics[uri] = params.get("diagnostics", [])
            elif msg.get("method") == "$/lean/fileProgress":
                params = msg.get("params", {})
                uri = params.get("textDocument", {}).get("uri", "")
                if params.get("processing", []) == []:
                    ev = self._diag_events.get(uri)
                    if ev is not None:
                        ev.set()

    def check_code(self, code: str, timeout: float = 30.0) -> Tuple[bool, str]:
        if not self.start():
            return False, "SERVER_START_FAILED"
        self._doc_version += 1
        uri = self._doc_uri
        ev = threading.Event()
        self._diag_events[uri] = ev
        self._diagnostics[uri] = []
        if not self._doc_opened:
            self._send_notification(
                "textDocument/didOpen",
                {
                    "textDocument": {
                        "uri": uri,
                        "languageId": "lean4",
                        "version": self._doc_version,
                        "text": code,
                    }
                },
            )
            self._doc_opened = True
        else:
            self._send_notification(
                "textDocument/didChange",
                {
                    "textDocument": {"uri": uri, "version": self._doc_version},
                    "contentChanges": [{"text": code}],
                },
            )
        # Wait for $/lean/fileProgress processing == []
        ev.wait(timeout=timeout)
        time.sleep(0.05)
        diags = list(self._diagnostics.get(uri, []))
        self._diag_events.pop(uri, None)
        errors = [d.get("message", "") for d in diags if d.get("severity", 1) == 1]
        all_msgs = [d.get("message", "") for d in diags]
        return len(errors) == 0, "\n".join(all_msgs).strip()

    def close(self) -> None:
        if self._proc is not None:
            try:
                if self._doc_opened:
                    self._send_notification("textDocument/didClose", {"textDocument": {"uri": self._doc_uri}})
                self._proc.terminate()
                self._proc.wait(timeout=2)
            except Exception:
                self._proc.kill()
            self._proc = None
            self._doc_opened = False


class LeanProofNode:
    """A node in the UCB1 MCTS proof exploration tree."""

    def __init__(self, state_code: str, tactic_applied: str = "", parent: Optional["LeanProofNode"] = None):
        self.state_code = state_code
        self.tactic_applied = tactic_applied
        self.parent = parent
        self.children: List["LeanProofNode"] = []
        self.visits = 0
        self.value = 0.0
        self.is_closed = False

    def is_fully_expanded(self, candidate_tactics: List[str]) -> bool:
        return len(self.children) == len(candidate_tactics)

    def ucb1_score(self, exploration_c: float = 1.414) -> float:
        if self.visits == 0:
            return float("inf")
        parent_visits = self.parent.visits if self.parent and self.parent.visits > 0 else 1
        return (self.value / self.visits) + exploration_c * math.sqrt(math.log(parent_visits) / self.visits)

    def tactic_path(self) -> List[str]:
        path: List[str] = []
        cur: Optional[LeanProofNode] = self
        while cur is not None and cur.tactic_applied:
            path.append(cur.tactic_applied)
            cur = cur.parent
        path.reverse()
        return path


class MCTSLeanProver:
    """
    Automated Proof Searcher using:
    1. Batched Lean 4 tactic-combinator synthesis (`first | (tac; done) | ...`)
    2. Mathlib `exact?` / `apply?` premise-search parsing
    3. UCB1 MCTS tree search with optional persistent Lean 4 LSP server
    """

    def __init__(
        self,
        max_depth: int = 4,
        timeout_sec: float = 2.0,
        mathlib_timeout_sec: float = 60.0,
        max_kernel_verify_sec: float = 15.0,
        project_root: Optional[Path] = None,
        use_persistent_server: bool = True,
    ):
        self.max_depth = max_depth
        self.timeout_sec = timeout_sec
        self.mathlib_timeout_sec = mathlib_timeout_sec
        self.max_kernel_verify_sec = max_kernel_verify_sec
        self.project_root = Path(project_root) if project_root else Path(__file__).resolve().parent.parent
        self.use_persistent_server = use_persistent_server
        self._servers: Dict[bool, PersistentLeanServer] = {}
        self.tactic_pool = list(CORE_TACTIC_POOL)
        self.mathlib_tactic_pool = list(MATHLIB_TACTIC_POOL)
        atexit.register(self.close)

    def __enter__(self) -> "MCTSLeanProver":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        for srv in self._servers.values():
            srv.close()
        self._servers.clear()

    @staticmethod
    def uses_mathlib(code: str) -> bool:
        """Return True if the Lean source imports Mathlib."""
        return bool(re.search(r"^\s*import\s+Mathlib\b", code, re.MULTILINE))

    def verify_lean(self, full_code: str) -> Tuple[bool, str]:
        """Run `lean` (or `lake env lean` for Mathlib code) on a Lean snippet."""
        is_mathlib = self.uses_mathlib(full_code)
        timeout = self.mathlib_timeout_sec if is_mathlib else self.timeout_sec

        if self.use_persistent_server:
            srv = self._servers.get(is_mathlib)
            if srv is None:
                srv = PersistentLeanServer(use_mathlib=is_mathlib, project_root=self.project_root)
                self._servers[is_mathlib] = srv
            ok, msg = srv.check_code(full_code, timeout=timeout)
            if msg != "SERVER_START_FAILED":
                return ok, msg

        cmd_prefix = ["lake", "env", "lean"] if is_mathlib else ["lean"]
        cwd = str(self.project_root) if is_mathlib else None

        with tempfile.NamedTemporaryFile(suffix=".lean", mode="w", encoding="utf-8", delete=False) as f:
            f.write(full_code)
            f_path = f.name

        try:
            res = subprocess.run(
                cmd_prefix + [f_path],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=cwd,
            )
            success = res.returncode == 0
            err = res.stdout if res.stdout else res.stderr
            return success, err.strip()
        except FileNotFoundError as exc:
            return False, f"BINARY_NOT_FOUND: {exc}"
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT"
        finally:
            Path(f_path).unlink(missing_ok=True)

    def verify_certificate(self, proof_code: str) -> Tuple[bool, float, str]:
        """Measure standalone kernel replay time of a closed proof certificate independently of MCTS search time."""
        t_verify_start = time.perf_counter()
        ok, msg = self.verify_lean(proof_code)
        kernel_dt = time.perf_counter() - t_verify_start
        return ok, kernel_dt, msg

    def _finalize_search_result(
        self,
        proof_code: str,
        tactics: List[str],
        iterations: int,
        search_dt: float,
    ) -> Dict[str, Any]:
        ok_cert, kernel_dt, cert_msg = self.verify_certificate(proof_code)
        slow_cert = kernel_dt > self.max_kernel_verify_sec
        return {
            "success": bool(ok_cert),
            "proof_code": proof_code if ok_cert else "",
            "tactics": tactics if ok_cert else [],
            "iterations": iterations,
            "search_time_sec": search_dt,
            "kernel_verify_time_sec": kernel_dt,
            "certificate_fast": bool(ok_cert and not slow_cert),
            "time_sec": search_dt + kernel_dt,
            **({"verify_error": cert_msg} if not ok_cert else {}),
        }

    @staticmethod
    def _parse_try_this(output: str) -> Optional[str]:
        """Extract tactic suggestion from Lean's `Try this: ...` diagnostic."""
        m = re.search(r"Try this:\s*(?:\[apply\]\s*)?([^\n]+)", output)
        if not m:
            return None
        suggestion = m.group(1).strip()
        return suggestion if suggestion else None

    def suggest_mathlib_tactic(self, code_with_hole: str) -> Optional[str]:
        """Probe a hole with `exact?`, `apply?`, `simp?`, and `aesop?` and return the suggested tactic if it closes the goal."""
        for probe in ("exact?", "apply?", "simp?", "aesop?"):
            probed = code_with_hole.replace("__HOLE__", f"({probe}; done)", 1)
            _, out = self.verify_lean(probed)
            suggestion = self._parse_try_this(out)
            if suggestion:
                candidate = code_with_hole.replace("__HOLE__", suggestion, 1)
                ok, _ = self.verify_lean(candidate)
                if ok:
                    return suggestion
        return None

    def _batched_first_tactic(self, prefix_code: str, tactics: List[str]) -> Optional[str]:
        """
        Try all candidate tactics in a single Lean compiler invocation using
        `first | (tac1; done) | (tac2; done) | ...`.
        """
        branches = " | ".join(f"({t}; done)" for t in tactics)
        combined = f"{prefix_code}\n  first | {branches}\n"
        ok, _ = self.verify_lean(combined)
        if not ok:
            return None

        lo, hi = 0, len(tactics)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            left_branches = " | ".join(f"({t}; done)" for t in tactics[lo:mid])
            left_code = f"{prefix_code}\n  first | {left_branches}\n"
            ok_left, _ = self.verify_lean(left_code)
            if ok_left:
                hi = mid
            else:
                lo = mid
        return tactics[lo]

    def _ucb1_mcts_search(
        self,
        decl_prefix: str,
        tactics_to_try: List[str],
        max_iterations: int,
        t0: float,
    ) -> Dict[str, Any]:
        """Run UCB1 MCTS expansion over multi-step tactic sequences."""
        root = LeanProofNode(state_code=decl_prefix)
        iterations = 0

        for _ in range(max_iterations):
            # Selection
            node = root
            depth = 0
            while node.is_fully_expanded(tactics_to_try) and node.children and depth < self.max_depth:
                node = max(node.children, key=lambda c: c.ucb1_score())
                depth += 1

            # Expansion
            if depth < self.max_depth and not node.is_fully_expanded(tactics_to_try):
                tried = {c.tactic_applied for c in node.children}
                next_tac = next(t for t in tactics_to_try if t not in tried)
                child_code = f"{node.state_code}\n  {next_tac}"
                child = LeanProofNode(state_code=child_code, tactic_applied=next_tac, parent=node)
                node.children.append(child)
                node = child

            # Simulation / Evaluation
            iterations += 1
            ok, err = self.verify_lean(node.state_code + "\n")
            if ok:
                node.is_closed = True
                search_dt = time.perf_counter() - t0
                return self._finalize_search_result(
                    proof_code=node.state_code + "\n",
                    tactics=node.tactic_path(),
                    iterations=iterations,
                    search_dt=search_dt,
                )

            # Partial reward if Lean reports progress (e.g., unsolved goals rather than syntax error)
            reward = 0.25 if "unsolved goals" in err else 0.0
            cur: Optional[LeanProofNode] = node
            while cur is not None:
                cur.visits += 1
                cur.value += reward
                cur = cur.parent

        search_dt = time.perf_counter() - t0
        return {
            "success": False,
            "proof_code": "",
            "tactics": [],
            "iterations": iterations,
            "search_time_sec": search_dt,
            "kernel_verify_time_sec": 0.0,
            "certificate_fast": False,
            "time_sec": search_dt,
        }

    def search_proof(
        self,
        theorem_decl: str,
        initial_tactics: Optional[List[str]] = None,
        max_iterations: int = 40,
    ) -> Dict[str, Any]:
        """
        Executes batched tactic synthesis, optional Mathlib `exact?`/`apply?`
        premise lookup, and UCB1 MCTS search to discover a closed proof.
        """
        is_mathlib = self.uses_mathlib(theorem_decl)
        tactics_to_try = initial_tactics or (
            self.mathlib_tactic_pool if is_mathlib else self.tactic_pool
        )
        t0 = time.perf_counter()

        decl_prefix = theorem_decl.rstrip()
        if not decl_prefix.endswith(":= by"):
            decl_prefix = f"{decl_prefix} := by"

        # 1. Single-invocation batched `first | (tac; done) | ...`
        winning_tac = self._batched_first_tactic(decl_prefix, tactics_to_try)
        if winning_tac is not None:
            search_dt = time.perf_counter() - t0
            return self._finalize_search_result(
                proof_code=f"{decl_prefix}\n  {winning_tac}\n",
                tactics=[winning_tac],
                iterations=1,
                search_dt=search_dt,
            )

        # 2. Mathlib premise search (`exact?` / `apply?`)
        if is_mathlib:
            suggested = self.suggest_mathlib_tactic(f"{decl_prefix}\n  __HOLE__\n")
            if suggested is not None:
                search_dt = time.perf_counter() - t0
                return self._finalize_search_result(
                    proof_code=f"{decl_prefix}\n  {suggested}\n",
                    tactics=[suggested],
                    iterations=2,
                    search_dt=search_dt,
                )

        # 3. UCB1 MCTS multi-step search
        return self._ucb1_mcts_search(decl_prefix, tactics_to_try, max_iterations=max_iterations, t0=t0)

    def repair_sorry_in_source(
        self,
        source: str,
        tactics: Optional[List[str]] = None,
    ) -> Tuple[bool, str, List[str]]:
        """
        Attempt to replace executable `sorry` / `admit` placeholders in `source`
        using batched tactic synthesis + Mathlib `exact?`/`apply?` premise search.
        """
        is_mathlib = self.uses_mathlib(source)
        pool = tactics or (self.mathlib_tactic_pool if is_mathlib else self.tactic_pool)
        branches = " | ".join(f"({t}; done)" for t in pool)
        pattern = re.compile(r"\b(sorry|admit)\b")

        current = source
        used: List[str] = []

        while True:
            match = None
            for m in pattern.finditer(current):
                line_start = current.rfind("\n", 0, m.start()) + 1
                line_prefix = current[line_start:m.start()]
                if "--" not in line_prefix:
                    match = m
                    break
            if match is None:
                break

            candidate_all = f"{current[:match.start()]}(first | {branches}){current[match.end():]}"
            ok, _ = self.verify_lean(candidate_all)
            if ok:
                lo, hi = 0, len(pool)
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    sub_branches = " | ".join(f"({t}; done)" for t in pool[lo:mid])
                    cand_sub = f"{current[:match.start()]}(first | {sub_branches}){current[match.end():]}"
                    ok_sub, _ = self.verify_lean(cand_sub)
                    if ok_sub:
                        hi = mid
                    else:
                        lo = mid
                chosen = pool[lo]
            elif is_mathlib:
                hole_src = f"{current[:match.start()]}__HOLE__{current[match.end():]}"
                chosen = self.suggest_mathlib_tactic(hole_src)
                if chosen is None:
                    # 2-step batched fallback for implication / conjunction goals
                    for step1 in ("intro", "constructor", "ext"):
                        cand2 = f"{current[:match.start()]}({step1} <;> (first | {branches})){current[match.end():]}"
                        ok2, _ = self.verify_lean(cand2)
                        if ok2:
                            chosen = f"{step1} <;> (first | {branches})"
                            break
                if chosen is None:
                    return False, current, used
            else:
                # 2-step core fallback
                chosen = None
                for step1 in ("intro h", "constructor", "dsimp"):
                    cand2 = f"{current[:match.start()]}({step1} <;> (first | {branches})){current[match.end():]}"
                    ok2, _ = self.verify_lean(cand2)
                    if ok2:
                        chosen = f"{step1} <;> (first | {branches})"
                        break
                if chosen is None:
                    return False, current, used

            current = f"{current[:match.start()]}{chosen}{current[match.end():]}"
            used.append(chosen)

        ok_final, _ = self.verify_lean(current)
        return ok_final, current, used

    def auto_prove_file(self, filepath: Path, write_back: bool = False) -> Dict[str, Any]:
        """Run `repair_sorry_in_source` on a `.lean` file on disk, keeping search and certificate clocks separate."""
        src = filepath.read_text(encoding="utf-8")
        t_search_start = time.perf_counter()
        ok_search, repaired, used = self.repair_sorry_in_source(src)
        search_dt = time.perf_counter() - t_search_start

        if ok_search:
            ok_cert, kernel_dt, _ = self.verify_certificate(repaired)
        else:
            ok_cert, kernel_dt = False, 0.0

        if ok_cert and write_back and repaired != src:
            filepath.write_text(repaired, encoding="utf-8")
        return {
            "file": str(filepath),
            "success": bool(ok_cert),
            "tactics_used": used,
            "modified": repaired != src,
            "search_time_sec": search_dt,
            "kernel_verify_time_sec": kernel_dt,
            "certificate_fast": bool(ok_cert and kernel_dt <= self.max_kernel_verify_sec),
        }

if __name__ == "__main__":
    prover = MCTSLeanProver()
    target = "theorem mcts_test_lemma (a b : Nat) : a + b = b + a"
    print(f"Searching proof for: {target}")
    result = prover.search_proof(target)
    if result["success"]:
        print(
            f"[✓] PROOF FOUND (search={result['search_time_sec']:.3f}s, "
            f"kernel_verify={result['kernel_verify_time_sec']:.3f}s, "
            f"iterations={result['iterations']}):"
        )
        print(result["proof_code"])
    else:
        print("[✗] Proof search exhausted.")
