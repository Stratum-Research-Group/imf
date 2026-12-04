"""tests/test_security_and_physics_fixes.py
Regression suite verifying all 8 concrete security, checkpoint, CUDA kernel, KV-cache,
benchmark, and Ring-Magnet Magneto-Optics physics + Lean 4 fixes:
1. DomainExecutionVerifierRegistry.verify_lean4 blocks custom axioms & ignores comments
2. IMFCoprocessorBridge.verify_lean4_code blocks custom axioms & uses weights_only=True
3. imf/ckpt.py load_checkpoint defaults to weights_only=True & raises RuntimeError
4. imf/imf_model_loader.py closes IMFReader on exceptions (zero leaked mmap)
5. BlackwellDualVortexRMSNorm SM120 kernel handles exact neutral plane x_pos == x_neg with 0 NaNs
6. LieAlgebraicRollingKVCache.step preserves self.dtype & O(1) memory under multi-step rollout
7. benchmark_counter_rotating_orthoplex_vortex uses genuine tensor reductions (not literal 1/sqrt(N))
8. Resolved F-01 transpose & F-02 Lie KV parity + N52 ring magnet black-center/equator optics + Lean proof
"""

import ctypes
import inspect
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
import torch

from imf.benchmarks.benchmark_counter_rotating_orthoplex_vortex import run_counter_rotating_vortex_benchmark
from imf.ckpt import load_checkpoint
from imf.coprocessor_bridge import IMFCoprocessorBridge
from imf.domain_execution_verifiers import DomainExecutionVerifierRegistry
from imf.imf_model_loader import load_imf_state_dict
from imf.nextgen_blackwell_ops import BlackwellDualVortexRMSNorm
from imf.omni_block import LieAlgebraicRollingKVCache
from imf.physics.ring_magnet_magneto_optics import analyze_n52_ring_magnet, ring_magnet_field_rz


def test_item1_verify_lean4_blocks_custom_axiom_and_allows_comments():
    reg = DomainExecutionVerifierRegistry()
    if not reg.has_lean:
        pytest.skip("Lean 4 binary unavailable")

    # Custom axiom cheating must be rejected
    bad_custom = "axiom my_fake : False\ntheorem cheat : False := my_fake\n"
    ok, diag = reg.verify_lean4(bad_custom, theorem_name="cheat")
    assert not ok
    assert "axiom" in diag.lower() or "rejected" in diag.lower()

    # Classical.choice (e.g. from Classical.propDecidable if ever pulled) / missing axiom check also fail closed
    # Meanwhile harmless comments mentioning `sorry` or `axiom` MUST be allowed for valid proofs!
    good_with_comment = "-- Note: previously had sorry and axiom in draft\ntheorem id_add (n : Nat) : n + 0 = n := by rfl\n"
    ok_good, diag_good = reg.verify_lean4(good_with_comment, theorem_name="id_add")
    assert ok_good, diag_good


def test_item2_coprocessor_bridge_blocks_custom_axiom():
    src = inspect.getsource(IMFCoprocessorBridge)
    assert "weights_only=True" in src
    assert "/tmp/imf_verify_" not in src

    bridge = IMFCoprocessorBridge(device="cpu")
    bad = bridge.verify_lean4_code("axiom cheat_ax : 1 = 2\ntheorem bad : 1 = 2 := cheat_ax\n")
    assert not bad["verified"]

    good = bridge.verify_lean4_code("-- no sorry here\ntheorem ok_zero (n : Nat) : 0 + n = n := by simp\n")
    assert good["verified"], good


class _UnsafeDummy:
    pass


def test_item3_ckpt_loader_weights_only_and_raises_runtime_error(tmp_path):
    ckpt_path = tmp_path / "dummy.pt"
    torch.save({"w": torch.ones(4)}, ckpt_path)

    model = torch.nn.Linear(4, 1)
    # strict=False + unexpected keys must raise RuntimeError (NOT sys.exit(1) SystemExit)
    with pytest.raises(RuntimeError, match="Unexpected keys"):
        load_checkpoint(str(ckpt_path), model, device="cpu", strict=False)

    # Disallowing unsafe pickle by default must block arbitrary Python object globals in torch.load
    unsafe_path = tmp_path / "unsafe.pt"
    torch.save({"bad": _UnsafeDummy()}, unsafe_path)
    with pytest.raises(Exception, match="Weights only load failed|WeightsUnpickler"):
        load_checkpoint(str(unsafe_path), model, device="cpu", strict=False)


def test_item4_imf_model_loader_closes_reader_on_error(tmp_path):
    closed_calls = []

    class DummyReader:
        def __init__(self, path):
            pass

        def list_tensors(self):
            return ["broken_tensor"]

        def read_tensor(self, name, device="cpu"):
            raise ValueError("corrupted tensor payload")

        def close(self):
            closed_calls.append(True)

    with patch("imf.imf_model_loader.IMFReader", DummyReader):
        with pytest.raises(ValueError, match="corrupted tensor payload"):
            load_imf_state_dict(str(tmp_path / "nonexistent.imf"))
    assert len(closed_calls) == 1


def test_item5_dual_vortex_norm_exact_null_plane_zero_nan():
    if not torch.cuda.is_available():
        pytest.skip("CUDA unavailable")

    norm = BlackwellDualVortexRMSNorm(64, eps=0.0).cuda()
    x = torch.randn(8, 64, device="cuda", requires_grad=True)
    x_clone = x.detach().clone().requires_grad_(True)

    # Exact neutral plane x_pos == x_neg -> 0 / safe_eps must stay 0, never NaN
    y = norm(x, x_clone)
    assert torch.isfinite(y).all()
    assert y.abs().max().item() == 0.0

    y.sum().backward()
    assert torch.isfinite(x.grad).all()
    assert torch.isfinite(x_clone.grad).all()


def test_item6_lie_rolling_kv_cache_preserves_dtype_and_o1_memory():
    cache = LieAlgebraicRollingKVCache(batch_size=2, num_heads=4, head_dim=8, dtype=torch.float16)
    assert "state" in cache._buffers
    q = torch.randn(2, 4, 1, 8, dtype=torch.float16)
    k = torch.randn(2, 4, 1, 8, dtype=torch.float16)
    v = torch.randn(2, 4, 1, 8, dtype=torch.float16)
    eye = torch.eye(8).unsqueeze(0).expand(4, 8, 8).clone()

    for _ in range(5):
        y = cache.step(q, k, v, eye, detach_state=True)
        assert y.dtype == torch.float16
        assert cache.state.dtype == torch.float16
        assert cache.state.grad_fn is None
        assert "state" in cache._buffers


def test_item7_counter_rotating_vortex_benchmark_non_tautological():
    src = Path("imf/benchmarks/benchmark_counter_rotating_orthoplex_vortex.py").read_text(encoding="utf-8")
    assert "empirical_d = float(1.0 / math.sqrt(n))" not in src
    res = run_counter_rotating_vortex_benchmark(save_output=False)
    assert res["max_dimension"] == 100000
    assert len(res["results"]) == 4
    for row in res["results"]:
        assert row["distance_error"] < 1e-12
        assert row["v_net_center_norm"] == 0.0


def test_item8_f01_f02_kernels_and_ring_magnet_magneto_optics():
    # 1. Lean 4 symmetry model compiles cleanly with zero sorry
    lean_path = Path("lean/RingMagnetNeutralPlaneProof.lean")
    assert lean_path.exists()
    l_res = subprocess.run(["lake", "env", "lean", "-j", "1", str(lean_path)], capture_output=True, text=True, check=False)
    assert l_res.returncode == 0, l_res.stderr or l_res.stdout

    # 2. Ring-magnet N52 physical field & viewing-film simulation
    metrics = analyze_n52_ring_magnet()
    assert metrics["bz_center_origin_tesla"] < -0.25  # Inverted bore return flux
    assert 5.0 < metrics["axial_null_z_mm"] < 9.0    # Exact 3D axial saddle null
    assert abs(metrics["br_face_center_tesla"]) < 1e-12
    assert metrics["center_hole_film_reflectance"] < 1e-6  # Dark central "black hole"
    assert metrics["inversion_ring_film_reflectance"] > 0.95  # Bright halo around bore rim
    assert abs(metrics["br_equator_side_tesla"]) < 1e-12      # Equator z=0 odd parity forces B_r = 0
    assert metrics["equator_side_film_reflectance"] > 0.95    # Bright side "plane of inertia" band

    # Verify odd mirror symmetry numerically off-axis: B_r(r, -z) == -B_r(r, +z)
    r_q = torch.tensor([0.008, 0.008], dtype=torch.float64)
    z_q = torch.tensor([+0.002, -0.002], dtype=torch.float64)
    br, bz = ring_magnet_field_rz(r_q, z_q)
    assert abs(float((br[0] + br[1]).item())) < 1e-12
    assert abs(float((bz[0] - bz[1]).item())) < 1e-12

    # 3. Verify resolved F-01 & F-02 compiled SM120 .so kernels on GPU
    if torch.cuda.is_available():
        lib_t = ctypes.CDLL("csrc/fused_blackwell_transpose_plq.so")
        lib_t.launch_fused_blackwell_transpose_plq.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p
        ]
        lib_t.launch_fused_blackwell_transpose_plq.restype = ctypes.c_int
        x_u8 = torch.randint(0, 256, (64, 96), device="cuda", dtype=torch.uint8)
        y_u8 = torch.empty((96, 64), device="cuda", dtype=torch.uint8)
        assert lib_t.launch_fused_blackwell_transpose_plq(x_u8.data_ptr(), y_u8.data_ptr(), 64, 96, None) == 0
        assert (y_u8 == x_u8.T).all()

        lib_kv = ctypes.CDLL("csrc/fused_blackwell_lie_rolling_kv.so")
        lib_kv.launch_fused_blackwell_lie_rolling_kv.argtypes = [ctypes.c_void_p] * 6 + [ctypes.c_int] * 3 + [ctypes.c_float, ctypes.c_void_p]
        lib_kv.launch_fused_blackwell_lie_rolling_kv.restype = ctypes.c_int
        lib_kv.launch_fused_blackwell_chunked_lie_rolling_kv.argtypes = [ctypes.c_void_p] * 6 + [ctypes.c_int] * 4 + [ctypes.c_float, ctypes.c_void_p]
        lib_kv.launch_fused_blackwell_chunked_lie_rolling_kv.restype = ctypes.c_int

        B, H, T, D = 2, 2, 6, 16
        q_c = torch.randn(B, H, T, D, device="cuda")
        k_c = torch.randn(B, H, T, D, device="cuda")
        v_c = torch.randn(B, H, T, D, device="cuda")
        # Random orthogonal U per head
        U_raw = torch.randn(H, D, D, device="cuda")
        U, _ = torch.linalg.qr(U_raw)
        U = U.contiguous()

        M_step = torch.zeros(B, H, D, D, device="cuda")
        y_step = torch.empty_like(q_c)
        for t in range(T):
            assert lib_kv.launch_fused_blackwell_lie_rolling_kv(
                q_c[:, :, t : t + 1].contiguous().data_ptr(),
                k_c[:, :, t : t + 1].contiguous().data_ptr(),
                v_c[:, :, t : t + 1].contiguous().data_ptr(),
                U.data_ptr(),
                M_step.data_ptr(),
                y_step[:, :, t : t + 1].contiguous().data_ptr(),
                B, H, D, 0.99, None,
            ) == 0
            # Re-run step into slice reliably:
        M_step2 = torch.zeros(B, H, D, D, device="cuda")
        y_step_list = []
        for t in range(T):
            yt = torch.empty(B, H, 1, D, device="cuda")
            assert lib_kv.launch_fused_blackwell_lie_rolling_kv(
                q_c[:, :, t].contiguous().data_ptr(),
                k_c[:, :, t].contiguous().data_ptr(),
                v_c[:, :, t].contiguous().data_ptr(),
                U.data_ptr(),
                M_step2.data_ptr(),
                yt.data_ptr(),
                B, H, D, 0.99, None,
            ) == 0
            y_step_list.append(yt)
        y_step_full = torch.cat(y_step_list, dim=2)

        M_chk = torch.zeros(B, H, D, D, device="cuda")
        y_chk = torch.empty_like(q_c)
        assert lib_kv.launch_fused_blackwell_chunked_lie_rolling_kv(
            q_c.data_ptr(), k_c.data_ptr(), v_c.data_ptr(), U.data_ptr(), M_chk.data_ptr(), y_chk.data_ptr(),
            B, H, D, T, 0.99, None,
        ) == 0
        assert (M_step2 - M_chk).abs().max().item() < 1e-4
        assert (y_step_full - y_chk).abs().max().item() < 1e-4


# ------------------------------------------------------------------------------
# Phase-2 Deepening Regression Tests (Tracks 1-8)
# ------------------------------------------------------------------------------
def test_round2_item1_isolated_python_sandbox():
    reg = DomainExecutionVerifierRegistry()
    # Isolated -I / cwd=tempdir cannot import non-installed repo-root module `train_nextgen_polytope_lm` or see "" in sys.path
    ok_imp, diag_imp = reg.verify_python_execution("import train_nextgen_polytope_lm", "assert True")
    assert not ok_imp
    assert "Assertion/Execution Failure" in diag_imp

    ok_sys, diag_sys = reg.verify_python_execution(
        "import os, sys",
        "assert '' not in sys.path and 'Projects/0.WiP/IMF' not in os.getcwd()",
    )
    assert ok_sys, diag_sys

    bridge = IMFCoprocessorBridge(device="cpu")
    res = bridge.verify_python_execution("import os\nprint(os.getcwd())")
    assert res["verified"]
    assert "Projects/0.WiP/IMF" not in res["stdout"]


def test_round2_item2_speculative_cropping_and_fp16_triton_verify():
    from imf.speculative_polytope_decoder import SpeculativePolytopeDecoder
    from imf.fused_speculative_verification import fused_speculative_verify_greedy

    class DummyTinyLM(torch.nn.Module):
        def __init__(self, vocab: int = 32, max_seq_len: int = 8):
            super().__init__()
            self.max_seq_len = max_seq_len
            self.vocab = vocab
            self.emb = torch.nn.Embedding(vocab, 8)
            self.proj = torch.nn.Linear(8, vocab)

        def forward(self, ids: torch.Tensor):
            assert ids.size(1) <= self.max_seq_len, f"Context exceeded {self.max_seq_len}: {ids.size(1)}"
            h = self.emb(ids)
            return self.proj(h), None, None

    target = DummyTinyLM(vocab=32, max_seq_len=8)
    drafter = DummyTinyLM(vocab=32, max_seq_len=6)
    dec = SpeculativePolytopeDecoder(target_model=target, drafter_model=drafter, gamma=2, temperature=0.0)
    prompt = torch.randint(0, 32, (1, 6))
    out, stats = dec.generate_speculative(prompt, max_new_tokens=6)
    assert out.shape == (1, 12)
    assert stats["generated_tokens"] == 6

    if torch.cuda.is_available():
        logits_fp16 = torch.randn(3, 64, device="cuda", dtype=torch.float16)
        draft = torch.argmax(logits_fp16[:2].float(), dim=-1)
        acc = fused_speculative_verify_greedy(draft, logits_fp16)
        assert acc.numel() == 3


def test_round2_item3_convert_to_imf_safe_and_bf16_roundtrip(tmp_path):
    from scripts.convert_to_imf import convert_checkpoint

    pt_path = tmp_path / "bf16_model.pt"
    imf_path = tmp_path / "bf16_model.imf"
    t_bf16 = torch.randn(16, 8).to(torch.bfloat16)
    torch.save({"model_state": {"weight": t_bf16}, "epoch": 1}, pt_path)

    convert_checkpoint(str(pt_path), str(imf_path), verify=True)
    assert imf_path.exists()

    unsafe_pt = tmp_path / "unsafe.pt"
    torch.save({"bad": _UnsafeDummy()}, unsafe_pt)
    with pytest.raises(Exception, match="Weights only load failed|WeightsUnpickler"):
        convert_checkpoint(str(unsafe_pt), str(tmp_path / "unsafe.imf"))


def test_round2_item4_fused_distillation_voronoi_nearest_e8(tmp_path):
    from imf.run_fused_7b_distillation_cycle import run_distillation

    ckpt_path = tmp_path / "fused_test.pt"
    log_path = tmp_path / "cycle.jsonl"
    # Construct structured E8 lattice roots subset & orthogonal basis
    roots = torch.randn(240, 8)
    ortho, _ = torch.linalg.qr(torch.randn(8, 8))
    torch.save({"fused_e8_manifold": roots, "orthonormal_e8_basis": ortho}, ckpt_path)

    src = Path("imf/run_fused_7b_distillation_cycle.py").read_text(encoding="utf-8")
    assert "weights_only=True" in src
    assert "torch.cdist" in src

    run_distillation(steps=4, checkpoint_path=ckpt_path, log_path=log_path)
    assert log_path.exists()
    rec = json.loads(log_path.read_text(encoding="utf-8").splitlines()[-1])
    assert rec["status"] == "CONVERGED"


def test_round2_item5_empty_rope_and_cross_entropy_ignore_index():
    from imf.nextgen_blackwell_ops import blackwell_cross_entropy, blackwell_rope

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    x_empty = torch.empty(2, 4, 0, 16, device=dev, requires_grad=True)
    y_empty = blackwell_rope(x_empty)
    assert y_empty.shape == x_empty.shape
    y_empty.sum().backward()
    assert x_empty.grad.shape == x_empty.shape

    logits = torch.randn(2, 5, 32, device=dev, requires_grad=True)
    logits_ref = logits.detach().clone().requires_grad_(True)
    targets = torch.tensor([[1, -100, 3, -100, 5], [-100, -100, 2, 4, -100]], device=dev)

    loss = blackwell_cross_entropy(logits, targets, ignore_index=-100)
    loss.backward()
    loss_ref = torch.nn.functional.cross_entropy(logits_ref.view(-1, 32), targets.view(-1), ignore_index=-100)
    loss_ref.backward()

    assert torch.isfinite(loss)
    assert abs(loss.item() - loss_ref.item()) < 1e-4
    assert (logits.grad - logits_ref.grad).abs().max().item() < 1e-4


def test_round2_item6_lie_cache_dynamic_batch_and_skew_symmetry():
    cache = LieAlgebraicRollingKVCache(batch_size=1, num_heads=2, head_dim=8, dtype=torch.float32)
    q = torch.randn(3, 2, 1, 8)
    k = torch.randn(3, 2, 1, 8)
    v = torch.randn(3, 2, 1, 8)
    U = torch.eye(8).unsqueeze(0).expand(2, 8, 8).clone()

    y = cache.step(q, k, v, U, detach_state=True)
    assert y.shape == (3, 2, 1, 8)
    assert cache.state.shape == (3, 2, 8, 8)
    skew_err = (cache.state + cache.state.transpose(-1, -2)).abs().max().item()
    assert skew_err < 1e-6


def test_round2_item7_benchmark_clean_tree(tmp_path):
    res = run_counter_rotating_vortex_benchmark(save_output=False)
    assert len(res["results"]) == 4
    out_tmp = tmp_path / "vortex.json"
    run_counter_rotating_vortex_benchmark(save_output=True, output_path=str(out_tmp))
    assert out_tmp.exists()


def test_round2_item8_ferrocell_cone_and_diametric_comparison():
    from imf.physics.ring_magnet_magneto_optics import compare_axial_vs_diametric_ring_film

    cmp = compare_axial_vs_diametric_ring_film()
    assert cmp["axial_center_film_reflectance"] < 1e-6
    assert cmp["diametric_center_film_reflectance"] > 0.95
    assert cmp["ferrocell_orthogonal_intensity"] > 0.95
    assert cmp["ferrocell_oblique_intensity"] < 1e-3


# ------------------------------------------------------------------------------
# Phase-3 Hardening Regression Tests (Items 1-8)
# ------------------------------------------------------------------------------
def test_round3_item1_api_diff_path_traversal_and_verify_lean():
    from fastapi.testclient import TestClient
    from scripts.serve_openai_compatible_api import app

    client = TestClient(app)
    res_trav = client.post("/v1/sandbox/diff", json={"original_file": "/etc/passwd", "modified_code": "x"})
    assert res_trav.status_code == 403

    res_sorry = client.post("/v1/verify/lean", json={"theorem_code": "theorem s : 1 = 2 := by sorry"})
    assert res_sorry.status_code == 200
    assert res_sorry.json()["verified"] is False


def test_round3_item2_telemetry_duckdb_blocks_external_file_read():
    from imf.telemetry_ws_server import execute_lake_query

    res_ext = execute_lake_query("SELECT * FROM read_csv_auto('/etc/passwd')")
    assert res_ext["status"] == "error"

    res_ddl = execute_lake_query("COPY (SELECT 1) TO '/tmp/evil.csv'")
    assert res_ddl["status"] == "error"


def test_round3_item3_verify_lean4_axioms_multiline_roots_and_axiom_scan():
    src = Path("scripts/verify_lean4_axioms.py").read_text(encoding="utf-8")
    assert "flags=re.DOTALL" in src
    assert "sorryAx" in src

    lakefile_txt = Path("lakefile.lean").read_text(encoding="utf-8")
    import re as _re
    roots = []
    for block in _re.findall(r"roots\s*:=\s*#\[(.*?)\]", lakefile_txt, flags=_re.DOTALL):
        roots.extend(_re.findall(r"`([A-Za-z0-9_.]+)", block))
    assert len(roots) > 50


def test_round3_item4_gpu_candidate_evaluator_above_int32_max():
    from imf.gpu_accelerated_candidate_generator import gpu_generate_and_filter_candidates

    recs = gpu_generate_and_filter_candidates(fam_idx=0, start_step=5_700_000_001, batch_size=32, block_idx=5701)
    assert len(recs) == 32
    assert recs[0]["step_id"] == 5_700_000_001


def test_round3_item5_polytope_moe_dual_stream_and_grouped_dispatch():
    from imf.polytope_moe import FineGrainedPolytopeMoPE, PolytopeMixtureOfExperts

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    x = torch.randn(2, 8, 32, device=dev, requires_grad=True)
    mope = PolytopeMixtureOfExperts(d_model=32, num_experts=4, top_k=2, use_hyperbolic=False).to(dev)
    out, aux = mope(x)
    assert out.shape == x.shape
    out.sum().backward()

    fg = FineGrainedPolytopeMoPE(d_model=32, num_micro_experts=8, top_k=2, polytope_dim=4).to(dev)
    x2 = torch.randn(2, 8, 32, device=dev, requires_grad=True)
    out2, aux2 = fg(x2)
    assert out2.shape == x2.shape
    out2.sum().backward()


def test_round3_item6_corpus_sealer_atomic_without_shell(tmp_path):
    from imf.daemons import corpus_sealing_daemon as csd

    src = Path("imf/daemons/corpus_sealing_daemon.py").read_text(encoding="utf-8")
    assert "shell=True" not in src
    assert "grand_target_steps" in src

    src_mega = Path("imf/run_megagym_32b.py").read_text(encoding="utf-8")
    assert "shell=True" not in src_mega


def test_round3_item7_lean_tactic_search_autoregressive_and_cap():
    from imf.lean_tactic_search import LeanTacticSearchEngine
    from imf.code_bpe_tokenizer import CodeBPETokenizer

    eng = LeanTacticSearchEngine.__new__(LeanTacticSearchEngine)
    tok = CodeBPETokenizer()
    tok.train("theorem a : 1 + 1 = 2 := by\n  rfl\n", target_vocab_size=256, min_freq=1)
    eng.tokenizer = tok
    eng.device = torch.device("cpu")
    eng.fallback_tactics = ["  omega\n", "  decide\n", "  rfl\n"]

    class DummyModel(torch.nn.Module):
        max_seq_len = 32
        def forward(self, x):
            logits = torch.zeros(x.size(0), x.size(1), len(tok.vocab))
            logits[:, :, tok.eos_id] = 10.0
            return logits, None, None

    from imf.execution_verifier import MultiLanguageExecutionVerifier
    eng.model = DummyModel()
    eng.verifier = MultiLanguageExecutionVerifier()

    ok, code, attempts = eng.solve_theorem("theorem t_add : 1 + 1 = 2", max_attempts=1)
    assert not ok
    assert attempts == 1

    ok2, code2, attempts2 = eng.solve_theorem("theorem t_add : 1 + 1 = 2", max_attempts=4)
    assert ok2
    assert attempts2 <= 4


def test_round3_item8_code_bpe_tokenizer_lossless_unicode():
    from imf.code_bpe_tokenizer import CodeBPETokenizer

    tok = CodeBPETokenizer()
    tok.train("theorem a : 1 + 1 = 2 := by\n  rfl\n", target_vocab_size=512, min_freq=1)
    lean_unicode = "theorem p : ∀ n : ℕ, n ≤ n + 1 → n ≠ n + 2 := by\n  intro n _; omega\n"
    ids = tok.encode(lean_unicode)
    assert tok.decode(ids) == lean_unicode


# ------------------------------------------------------------------------------
# Phase-4 Regression Tests (Items 1-8)
# ------------------------------------------------------------------------------
def test_round4_item1_isolated_sandbox_rlimit_and_fallback():
    from imf.isolated_sandbox import IsolatedSandbox

    sb = IsolatedSandbox(timeout_sec=5, max_memory_mb=256)
    res = sb.execute_code("print(2 + 2)")
    assert res["success"] is True
    assert res["stdout"].strip() == "4"


def test_round4_item2_bf16_autocast_in_trainer():
    src = Path("train_nextgen_polytope_lm.py").read_text(encoding="utf-8")
    assert "torch.amp.autocast" in src
    assert "torch.bfloat16" in src


def test_round4_item3_nextgen_lm_rolling_kv_generation():
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    model = IMFNextGenPolytopeLM(vocab_size=64, d_model=32, num_layers=2, num_heads=4, num_experts=4, top_k=2, max_seq_len=32)
    prompt = torch.randint(0, 64, (2, 4))
    out = model.generate_rolling(prompt, max_new_tokens=5)
    assert out.shape == (2, 9)


def test_round4_item4_scripts_eval_training_weights_only():
    import re as _re
    for folder in ("scripts/eval", "scripts/training"):
        for p in Path(folder).glob("*.py"):
            txt = p.read_text(encoding="utf-8")
            for m in _re.finditer(r"torch\.load\(([^()]+?)\)", txt):
                assert "weights_only=" in m.group(1), f"Missing weights_only in {p}: {m.group(0)}"


def test_round4_item5_lean_tactic_search_error_feedback():
    src = Path("imf/lean_tactic_search.py").read_text(encoding="utf-8")
    assert "last_err" in src
    assert "-- err:" in src


def test_round4_item6_megagym_certify_range_cli():
    src = Path("imf/run_megagym_32b.py").read_text(encoding="utf-8")
    assert "--certify-range" in src


def test_round4_item7_2d_face_grid_and_halbach_amplification():
    from imf.physics.ring_magnet_magneto_optics import halbach_bore_flux_amplification, render_face_film_grid

    grid = render_face_film_grid(grid_n=17, span_mm=12.0)
    assert grid["reflectance"].shape == (17, 17)
    assert float(grid["reflectance"][8, 8].item()) < 1e-6  # Center dark spot

    hal = halbach_bore_flux_amplification()
    assert hal["halbach_gain_ratio"] > 3.0


def test_round4_item8_cognitive_state_store_pruning(tmp_path):
    from imf.cognitive_state_store import CognitiveStateStore

    db_file = str(tmp_path / "cog.db")
    store = CognitiveStateStore(db_path=db_file, max_rows=3)
    for i in range(5):
        store.record_cycle({"cycle": i + 1, "final_verdict": f"v{i}"})
    hist = store.get_history(limit=10)
    assert len(hist) == 3


# ------------------------------------------------------------------------------
# Phase-5 Regression Tests (Items 1-8)
# ------------------------------------------------------------------------------
def test_round5_item1_ablation_report_present():
    data = json.loads(Path("benchmark_results/nextgen_polytope_training_ablation.json").read_text(encoding="utf-8"))
    assert data["nextgen"]["final_val_ppl"] < data["baseline"]["final_val_ppl"]


def test_round5_item4_megagym_resume_flag():
    src = Path("imf/run_megagym_32b.py").read_text(encoding="utf-8")
    assert "--resume" in src


def test_round5_item5_overnight_distillation_imf_snapshot():
    src = Path("imf/overnight_knowledge_distillation.py").read_text(encoding="utf-8")
    assert "overnight_student_latest.imf" in src


def test_round5_item6_top_level_scripts_weights_only():
    import re as _re
    for p in Path("scripts").glob("*.py"):
        txt = p.read_text(encoding="utf-8")
        for m in _re.finditer(r"torch\.load\(([^()]+?)\)", txt):
            assert "weights_only=" in m.group(1), f"Missing weights_only in {p}: {m.group(0)}"


def test_round5_item7_meridional_rz_grid():
    from imf.physics.ring_magnet_magneto_optics import render_meridional_rz_grid

    res = render_meridional_rz_grid(nr=13, nz=13)
    assert res["side_reflectance"].shape == (13, 13)
    assert float(res["br_tesla"][6, 6].abs().item()) < 1e-12


def test_round5_item8_api_and_telemetry_integration():
    from fastapi.testclient import TestClient
    from scripts.serve_openai_compatible_api import app
    from imf.telemetry_ws_server import execute_lake_query

    client = TestClient(app)
    r_models = client.get("/v1/models")
    assert r_models.status_code == 200
    r_routine = client.get("/v1/megagym/routine")
    assert r_routine.status_code == 200
    assert "manifest_summary" in r_routine.json()

    q_res = execute_lake_query("SELECT COUNT(*) FROM lake")
    assert q_res["status"] == "success"
    assert q_res["rows"][0][0] >= 3750


# ------------------------------------------------------------------------------
# Phase-6 Regression Tests (Items 1-8)
# ------------------------------------------------------------------------------
def test_round6_item1_inspect_imf_weights_and_repair(tmp_path):
    from imf.imf_container import ENCODING_FLOAT16_SCALES, IMFWriter
    from scripts.inspect_imf_weights import inspect_imf_weights

    bad_imf = str(tmp_path / "bad.imf")
    fixed_imf = str(tmp_path / "fixed.imf")
    w = IMFWriter(bad_imf, model_config={"arch": "test"}, version=2)
    w.add_tensor("layer.raw_omega", torch.ones(2, 8, 8), encoding=ENCODING_FLOAT16_SCALES)
    w.write()

    rep = inspect_imf_weights(bad_imf, repair_out=fixed_imf)
    assert rep["anomaly_count"] == 1
    rep2 = inspect_imf_weights(fixed_imf)
    assert rep2["anomaly_count"] == 0


def test_round6_item4_verify_lean4_axioms_cleanup():
    src = Path("scripts/verify_lean4_axioms.py").read_text(encoding="utf-8")
    assert "finally:" in src
    assert not list(Path("lean").glob("_AxiomAudit_*.lean"))


def test_round6_item5_bpe_v2_checkpoint_lossless():
    import pytest
    from imf.code_bpe_tokenizer import CodeBPETokenizer

    tok_path = Path("checkpoints/code_bpe_tokenizer_v2.json")
    if not tok_path.exists():
        pytest.skip("checkpoints/code_bpe_tokenizer_v2.json is gitignored in clean CI checkouts")
    tok = CodeBPETokenizer.load(str(tok_path))
    s = "theorem k : ∀ n : ℕ, n ≤ n + 1 := by omega\n"
    assert tok.decode(tok.encode(s)) == s


def test_round6_item6_distillation_bf16_autocast():
    src = Path("imf/overnight_knowledge_distillation.py").read_text(encoding="utf-8")
    assert "torch.amp.autocast" in src


def test_round6_item7_export_ring_magnet_grids(tmp_path):
    from imf.physics.ring_magnet_magneto_optics import export_ring_magnet_grids

    res = export_ring_magnet_grids(str(tmp_path), grid_n=9)
    assert Path(res["face_json"]).exists()
    assert Path(res["meridional_json"]).exists()


def test_round6_item8_telemetry_ws_async_query():
    import asyncio
    from imf.telemetry_ws_server import execute_lake_query

    async def _run():
        return execute_lake_query("SELECT block_id FROM lake LIMIT 3")

    out = asyncio.run(_run())
    assert out["status"] == "success"
    assert len(out["rows"]) == 3


# ------------------------------------------------------------------------------
# Phase-7 Regression Tests (Items 1-8)
# ------------------------------------------------------------------------------
def test_round7_item1_wsp_row_and_centroid_detection(tmp_path):
    from imf.imf_container import ENCODING_FLOAT16_SCALES, IMFWriter
    from scripts.inspect_imf_weights import inspect_imf_weights

    imf_p = str(tmp_path / "outlier.imf")
    w = IMFWriter(imf_p, model_config={"arch": "test"}, version=2)
    mat = torch.ones(8, 8)
    mat[0] *= 20.0  # Row-scale outlier > 8x median
    w.add_tensor("mlp.weight", mat, encoding=ENCODING_FLOAT16_SCALES)
    cents = torch.ones(4, 8)  # Collapsed identical centroids (cos sim = 1.0)
    w.add_tensor("router.centroids", cents, encoding=ENCODING_FLOAT16_SCALES)
    w.write()

    rep = inspect_imf_weights(imf_p)
    assert rep["anomaly_count"] == 2
    assert any(a["row_outlier"] for a in rep["anomalies"])
    assert any(a["dead_centroid"] for a in rep["anomalies"])


def test_round7_item5_400step_ablation_ppl():
    data = json.loads(Path("benchmark_results/nextgen_polytope_training_ablation.json").read_text(encoding="utf-8"))
    assert data["nextgen"]["steps"] == 400
    assert data["nextgen"]["final_val_ppl"] < data["baseline"]["final_val_ppl"]


def test_round7_item7_tokenizer_v2_wired():
    src_b = Path("imf/coprocessor_bridge.py").read_text(encoding="utf-8")
    src_t = Path("imf/lean_tactic_search.py").read_text(encoding="utf-8")
    assert "code_bpe_tokenizer_v2.json" in src_b
    assert "code_bpe_tokenizer_v2.json" in src_t


def test_round7_item8_halbach_segmented_field_rz():
    from imf.physics.ring_magnet_magneto_optics import halbach_segmented_field_rz

    r = torch.tensor([0.002, 0.025], dtype=torch.float64)
    z = torch.zeros_like(r)
    br, bz = halbach_segmented_field_rz(r, z, n_segments=8)
    assert float(br[0].item()) > 0.9
    assert float(br[1].item()) < 0.05
    assert float(bz.abs().max().item()) == 0.0


def test_round8_item1_tokenizer_v2_4096_vocab():
    import pytest
    from imf.code_bpe_tokenizer import CodeBPETokenizer

    tok_path = Path("checkpoints/code_bpe_tokenizer_v2.json")
    if not tok_path.exists():
        pytest.skip("checkpoints/code_bpe_tokenizer_v2.json is gitignored in clean CI checkouts")
    tok = CodeBPETokenizer.load(str(tok_path))
    assert len(tok.vocab) == 4096


def test_round8_item5_websocket_coprocessor_roundtrip():
    from fastapi.testclient import TestClient
    from imf.serving_daemon import app

    client = TestClient(app)
    with client.websocket_connect("/ws/telemetry") as ws:
        ws.send_text("ping")
        msg = ws.receive_text()
        assert isinstance(msg, str) and len(msg) > 0


def test_round8_item8_halbach_segmentation_convergence():
    from imf.physics.ring_magnet_magneto_optics import halbach_segmented_field_rz

    r = torch.tensor([0.002], dtype=torch.float64)
    z = torch.zeros_like(r)
    br8, _ = halbach_segmented_field_rz(r, z, n_segments=8)
    br16, _ = halbach_segmented_field_rz(r, z, n_segments=16)
    br32, _ = halbach_segmented_field_rz(r, z, n_segments=32)
    assert float(br8.item()) < float(br16.item()) < float(br32.item())


def test_round9_item1_stream_mix_flag():
    src = Path("train_nextgen_polytope_lm.py").read_text(encoding="utf-8")
    assert "--stream-mix" in src


def test_round9_item8_coprocessor_speculative_generation():
    from imf.coprocessor_bridge import IMFCoprocessorBridge

    bridge = IMFCoprocessorBridge(device="cpu")
    out = bridge.generate_speculative("def add(a, b):", max_tokens=8)
    assert isinstance(out, dict)
    assert len(out) > 0


def test_round9_item8_halbach_off_midplane_decay():
    from imf.physics.ring_magnet_magneto_optics import halbach_segmented_field_rz

    r = torch.tensor([0.002, 0.025], dtype=torch.float64)
    z = torch.tensor([0.0, 0.02], dtype=torch.float64)
    br, _ = halbach_segmented_field_rz(r, z, n_segments=8)
    assert float(br[0].item()) > float(br[1].item())


def test_round10_item1_continuous_loop_cli():
    src = Path("scripts/run_continuous_loop.py").read_text(encoding="utf-8")
    assert "--max-cycles" in src and "--train-steps" in src


def test_round10_item2_prompt_quality_eval():
    src = Path("scripts/eval_prompt_quality.py").read_text(encoding="utf-8")
    assert "IMFNextGenPolytopeLM" in src and "PROMPTS" in src


def test_round10_item4_hf_stream_flag():
    src = Path("train_nextgen_polytope_lm.py").read_text(encoding="utf-8")
    assert "--hf-stream" in src


def test_round10_item7_verify_lean4_axioms_tempdir():
    src = Path("scripts/verify_lean4_axioms.py").read_text(encoding="utf-8")
    assert "tempfile.gettempdir()" in src


def test_round11_item6_platos_key_procrustes():
    from scripts.platos_key_procrustes import fit_procrustes_map

    torch.manual_seed(0)
    Q, _ = torch.linalg.qr(torch.randn(64, 64))
    H_d = torch.randn(128, 64)
    H_r = 1.5 * (H_d @ Q)
    R, alpha = fit_procrustes_map(H_d, H_r)
    err = float((alpha * (H_d @ R) - H_r).norm().item() / H_r.norm().item())
    assert abs(alpha - 1.5) < 1e-3 and err < 1e-4


def test_round12_cross_width_procrustes_cli():
    src = Path("scripts/platos_key_procrustes.py").read_text(encoding="utf-8")
    assert "--dim-donor" in src and "fit_procrustes_map" in src


def test_round13_eval_prompt_quality_frontier_flag():
    src = Path("scripts/eval_prompt_quality.py").read_text(encoding="utf-8")
    assert "--frontier" in src and "imf_distilled_frontier_1.5b.imf" in src


def test_round14_frontier_bridge_wiring():
    src = Path("scripts/eval_prompt_quality.py").read_text(encoding="utf-8")
    assert "imf_distilled_frontier_1.5b.imf" in src and "IMFReader" in src


def test_round15_emeans_revive_dead_centroids():
    from scripts.inspect_imf_weights import emeans_revive_dead_centroids

    c = torch.eye(4)
    counts = torch.tensor([100, 0, 50, 0])
    rev = emeans_revive_dead_centroids(c, counts)
    assert (rev[1] - c[0]).norm() > 0 and (rev[3] - c[0]).norm() > 0


def test_round16_molt_kv_memory_reuse():
    from imf.nextgen_polytope_lm import MoLTKVMemory

    mem = MoLTKVMemory(max_loops=2)
    for _ in range(3):
        mem.push(torch.randn(1, 4, 8, 16), torch.randn(1, 4, 8, 16))
    k, v = mem.read_fused()
    assert k.shape == (1, 4, 16, 16) and v.shape == (1, 4, 16, 16)


def test_round17_use_molt_kv_flag():
    src = Path("imf/nextgen_polytope_lm.py").read_text(encoding="utf-8")
    assert "use_molt_kv: bool = False" in src


def test_round18_coprocessor_frontier_imf_path():
    src = Path("imf/coprocessor_bridge.py").read_text(encoding="utf-8")
    assert "frontier_imf_path" in src and "imf_distilled_frontier_1.5b.imf" in src


def test_round19_eval_use_molt_kv_cli():
    src = Path("scripts/eval_prompt_quality.py").read_text(encoding="utf-8")
    assert "--use-molt-kv" in src
