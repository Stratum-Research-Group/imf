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
    res = run_counter_rotating_vortex_benchmark()
    assert res["max_dimension"] == 100000
    assert len(res["results"]) == 4
    for row in res["results"]:
        assert row["distance_error"] < 1e-12
        assert row["v_net_center_norm"] == 0.0


def test_item8_f01_f02_kernels_and_ring_magnet_magneto_optics():
    # 1. Lean 4 symmetry model compiles cleanly with zero sorry
    lean_path = Path("lean/RingMagnetNeutralPlaneProof.lean")
    assert lean_path.exists()
    l_res = subprocess.run(["lean", "-j", "1", str(lean_path)], capture_output=True, text=True, check=False)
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
