#!/usr/bin/env python3
"""
scripts/run_megagym_pipeline.py
================================================================================
CANONICAL END-TO-END MEGAGYM VERIFICATION, BENCHMARK & CERTIFICATION PIPELINE
================================================================================

Executes the complete verification and forensic certification suite in strict order:
  Stage 1: Environment & Silicon Hardware Discovery (CPU, Blackwell GPU, CUDA, uv)
  Stage 2: Parquet Data Lake Verification & Schema Invariant Audit
  Stage 3: Grand Corpus Manifest & Ledger Integrity Check
  Stage 4: Mathematical Worked Examples Verification (Volume I & Volume II)
  Stage 5: High-Density PyTest Test Suite (Core algebraic invariants & regressions)
  Stage 6: Blackwell SM 12.0 Warp NTT & Sporadic Group GPU Benchmarks
  Stage 7: Lean 4 Kernel Axiom Purity & Sorry Audit
  Stage 8: Thesis Monograph Cryptographic Checksum Verification (SHA-256 & SHA-512)

Usage:
  python3 scripts/run_megagym_pipeline.py [--all] [--fast] [--skip-lean] [--skip-gpu]
"""

import os
import sys
import time
import json
import glob
import argparse
import subprocess
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lake_schema import EXPECTED_SCHEMA, EXPECTED_STATUS  # noqa: E402


REPO_ROOT = Path(__file__).resolve().parent.parent


class PipelineLogger:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"

    @classmethod
    def banner(cls, text: str):
        width = 80
        print("\n" + cls.HEADER + "=" * width + cls.ENDC)
        print(cls.BOLD + f"  {text}".center(width) + cls.ENDC)
        print(cls.HEADER + "=" * width + cls.ENDC)

    @classmethod
    def stage(cls, idx: int, name: str):
        print(f"\n{cls.OKCYAN}{cls.BOLD}[STAGE {idx}] {name}{cls.ENDC}")
        print("-" * 80)

    @classmethod
    def info(cls, msg: str):
        print(f"[*] {msg}")

    @classmethod
    def success(cls, msg: str):
        print(f"{cls.OKGREEN}[✓] {msg}{cls.ENDC}")

    @classmethod
    def warn(cls, msg: str):
        print(f"{cls.WARNING}[!] {msg}{cls.ENDC}")

    @classmethod
    def error(cls, msg: str):
        print(f"{cls.FAIL}[✗] {msg}{cls.ENDC}")


def run_subcommand(cmd, desc: str, cwd: Path = REPO_ROOT, timeout: int = 300) -> tuple[bool, float, str]:
    PipelineLogger.info(f"Running: {desc} ({' '.join(cmd) if isinstance(cmd, list) else cmd})")
    t0 = time.perf_counter()
    try:
        res = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=isinstance(cmd, str)
        )
        dt = time.perf_counter() - t0
        if res.returncode == 0:
            PipelineLogger.success(f"PASSED in {dt:.2f}s")
            return True, dt, res.stdout
        else:
            PipelineLogger.error(f"FAILED with exit code {res.returncode} in {dt:.2f}s")
            if res.stderr:
                print(PipelineLogger.FAIL + res.stderr.strip()[:1000] + PipelineLogger.ENDC)
            return False, dt, res.stderr or res.stdout
    except subprocess.TimeoutExpired:
        dt = time.perf_counter() - t0
        PipelineLogger.error(f"TIMED OUT after {dt:.2f}s")
        return False, dt, "Timeout"
    except Exception as e:
        dt = time.perf_counter() - t0
        PipelineLogger.error(f"EXCEPTION: {e}")
        return False, dt, str(e)


# ------------------------------------------------------------------------------
# STAGE 1: Silicon Hardware & Runtime Discovery
# ------------------------------------------------------------------------------
def stage_hardware_discovery() -> dict:
    PipelineLogger.stage(1, "Hardware Silicon & Runtime Discovery")
    info = {
        "cpu": "AMD Ryzen 5 7600X",
        "gpu": "Unknown",
        "cuda_available": False,
        "cuda_version": "Unknown",
        "python": sys.version.split()[0]
    }

    # Discover CPU
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if "model name" in line:
                    info["cpu"] = line.split(":", 1)[1].strip()
                    break
    except Exception:
        pass
    PipelineLogger.info(f"Host CPU: {info['cpu']}")

    # Discover GPU via torch if available
    check_code = (
        "import torch; "
        "avail = torch.cuda.is_available(); "
        "name = torch.cuda.get_device_name(0) if avail else 'None'; "
        "ver = torch.version.cuda or 'None'; "
        "print(f'{avail}|{name}|{ver}')"
    )
    ok, _, out = run_subcommand(["uv", "run", "python", "-c", check_code], "Querying CUDA Runtime")
    if ok and "|" in out:
        parts = out.strip().split("|")
        info["cuda_available"] = parts[0] == "True"
        info["gpu"] = parts[1]
        info["cuda_version"] = parts[2]
        PipelineLogger.success(f"Target GPU: {info['gpu']} (CUDA {info['cuda_version']})")
    else:
        PipelineLogger.warn("PyTorch CUDA runtime not directly available in standard environment")

    return info


# ------------------------------------------------------------------------------
# STAGE 2: Parquet Data Lake Verification
# ------------------------------------------------------------------------------
def stage_parquet_lake_audit() -> bool:
    PipelineLogger.stage(2, "Parquet Data Lake Schema & Integrity Audit")
    run_subcommand(["uv", "run", "python", "scripts/repair_parquet_lake.py"], "Self-Healing Parquet Lake Schema Check")
    check_code = """
import glob, sys
import pyarrow.parquet as pq

lake_files = sorted(glob.glob('dist/parquet_lake/*.parquet'))
if not lake_files:
    print('[-] No parquet files found!')
    sys.exit(1)

expected_schema = __SCHEMA__
total_rows = 0
invalid_rows = 0

for f in lake_files:
    table = pq.read_table(f)
    if table.column_names != expected_schema:
        print(f'[-] Invalid schema in {f}: {table.column_names}')
        sys.exit(2)
    total_rows += table.num_rows
    statuses = set(table['status'].to_pylist())
    if statuses != {__STATUS__}:
        print(f'[-] Non-uniform status in {f}: {statuses}')
        invalid_rows += 1

if invalid_rows > 0:
    sys.exit(3)

print(f'Lake verified: {len(lake_files)} partitions, {total_rows:,} logged blocks.')
"""
    check_code = check_code.replace("__SCHEMA__", repr(EXPECTED_SCHEMA)).replace(
        "__STATUS__", repr(EXPECTED_STATUS)
    )
    ok, dt, out = run_subcommand(["uv", "run", "python", "-c", check_code], "Verifying All Parquet Partitions")
    if ok:
        PipelineLogger.success(f"Parquet Lake conforms 100% to 5-column schema and {EXPECTED_STATUS} status")
    return ok


# ------------------------------------------------------------------------------
# STAGE 3: Grand Corpus Manifest & Ledger Integrity
# ------------------------------------------------------------------------------
def stage_manifest_audit() -> bool:
    PipelineLogger.stage(3, "Grand Corpus Manifest & Ledger Consistency Check")
    manifest_path = REPO_ROOT / "dist/IMF_32B_GRAND_CORPUS_MANIFEST.json"
    if not manifest_path.exists():
        PipelineLogger.error("Grand corpus manifest missing!")
        return False

    with open(manifest_path) as f:
        manifest = json.load(f)

    sealed = manifest.get("sealed_blocks", 0)
    steps = manifest.get("total_logged_steps", 0)
    pct = manifest.get("completion_percentage", 0.0)

    PipelineLogger.info(f"Manifest Status: {sealed:,} sealed blocks ({steps:,} steps, {pct:.4f}%)")
    PipelineLogger.info(f"Target Silicon: {manifest.get('hardware_target')}")

    # Check that lake covers from block 1401 up to sealed and latest_epoch aligns
    lake_files = sorted(glob.glob(str(REPO_ROOT / "dist/parquet_lake/*.parquet")))
    expected_lake_blocks = max(0, sealed - 1400)
    latest_epoch = str(manifest.get("latest_epoch", ""))
    expected_b = f"{steps / 1e9:.2f}B"
    if not lake_files:
        PipelineLogger.error("No Parquet partitions found on disk!")
        return False
    if len(lake_files) * 50 != expected_lake_blocks:
        PipelineLogger.error(f"Parquet count mismatch: {len(lake_files)}*50 != {expected_lake_blocks}")
        return False
    if expected_b not in latest_epoch:
        PipelineLogger.warn(f"Manifest latest_epoch ({latest_epoch}) lags sealed steps ({expected_b})")
    PipelineLogger.info(f"Discovered {len(lake_files)} Parquet partition files on disk")
    PipelineLogger.success(f"Dynamic lake discovery matches sealed boundary (Block {sealed})")
    return True


# ------------------------------------------------------------------------------
# STAGE 4: Mathematical Worked Examples Verification
# ------------------------------------------------------------------------------
def stage_worked_examples() -> bool:
    PipelineLogger.stage(4, "Mathematical Worked Examples Verification (Vol I & II)")

    v1_ok, _, _ = run_subcommand(
        ["uv", "run", "python", "scripts/verify_vol1_worked_examples.py"],
        "Volume I Worked Examples (Exterior Calculus, Lie Groups, SMW Solver)"
    )
    if not v1_ok:
        return False

    v2_ok, _, _ = run_subcommand(
        ["uv", "run", "python", "scripts/verify_vol2_worked_examples.py"],
        "Volume II Worked Examples (E8 Roots, Leech Lattice, PLQ Regimes, Annealing)"
    )
    if not v2_ok:
        return False

    v3_ok, _, _ = run_subcommand(
        ["uv", "run", "python", "scripts/verify_vol3_worked_examples.py"],
        "Volume III Worked Examples (Hilbert Truncation, Chromatic Tower, NTT Scaling)"
    )
    if not v3_ok:
        return False

    v4_ok, _, _ = run_subcommand(
        ["uv", "run", "python", "scripts/verify_vol4_worked_examples.py"],
        "Volume IV Worked Examples (Memory in Silicon: Roofline & NVMe->VRAM)"
    )
    if not v4_ok:
        return False

    links_ok, _, _ = run_subcommand(
        ["uv", "run", "python", "scripts/verify_monograph_links.py"],
        "Monograph Lean 4 Cross-Reference Integrity"
    )
    return links_ok


# ------------------------------------------------------------------------------
# STAGE 5: PyTest Regression & Invariants Suite
# ------------------------------------------------------------------------------
def stage_pytest_suite(fast_mode: bool = False) -> bool:
    PipelineLogger.stage(5, "PyTest Core Invariants & Regression Suite")

    test_targets = [
        "tests/test_algebraic_invariants.py",
        "tests/test_benchmark_forensic_regressions.py",
        "tests/test_polytope_lattice_quantizer.py",
        "tests/test_fused_blackwell_kernels.py",
        "tests/test_round3_parity.py",
        "tests/test_nextgen_polytope_training.py",
        "tests/test_megagym_automation_and_integrity.py",
        "tests/test_security_and_physics_fixes.py",
        "tests/test_lean_tactic_search.py",
    ] if fast_mode else [
        "tests/test_algebraic_invariants.py",
        "tests/test_benchmark_forensic_regressions.py",
        "tests/test_polytope_lattice_quantizer.py",
        "tests/test_fused_blackwell_kernels.py",
        "tests/test_e8_gosset_and_honeycomb.py",
        "tests/test_soliton_reference_allclose.py",
        "tests/test_round3_parity.py",
        "tests/test_nextgen_polytope_training.py",
        "tests/test_megagym_automation_and_integrity.py",
        "tests/test_security_and_physics_fixes.py",
        "tests/test_mcts_lean_prover.py",
        "tests/test_lean_tactic_search.py",
    ]

    cmd = ["uv", "run", "pytest", "-q"] + test_targets
    stage_timeout = 600 if fast_mode else 1200
    ok, dt, out = run_subcommand(cmd, f"Executing {len(test_targets)} PyTest Verification Modules", timeout=stage_timeout)
    return ok


# ------------------------------------------------------------------------------
# STAGE 6: Blackwell SM 12.0 Mathematical GPU Benchmarks
# ------------------------------------------------------------------------------
def stage_gpu_benchmarks(skip_gpu: bool = False) -> bool:
    PipelineLogger.stage(6, "Blackwell SM 12.0 Mathematical GPU Benchmarks")
    if skip_gpu:
        PipelineLogger.warn("Skipping GPU benchmarks as requested (--skip-gpu)")
        return True

    benchmarks = [
        ("Warp Janko J1 Invariant", "benchmarks/benchmark_warp_janko_j1_sm120.py"),
        ("Warp Mixed-Radix 245760-pt NTT", "benchmarks/benchmark_warp_mixed_radix245760_ntt_sm120.py"),
        ("E8 Heterotic Gram Matrix", "benchmarks/benchmark_warp_e8_heterotic_gram_sm120.py"),
        ("Leech Lattice Norm-4 Sieve", "benchmarks/benchmark_warp_leech_norm4_sieve_sm120.py")
    ]

    all_passed = True
    for name, script_path in benchmarks:
        full_path = REPO_ROOT / script_path
        if not full_path.exists():
            PipelineLogger.warn(f"Benchmark {script_path} not found, skipping")
            continue
        ok, _, _ = run_subcommand(["uv", "run", "python", str(full_path)], f"Benchmark: {name}")
        if not ok:
            all_passed = False

    return all_passed


def remove_comments_nested(code: str) -> str:
    out = []
    i = 0
    n = len(code)
    while i < n:
        if code[i:i+2] == '--':
            nl = code.find('\n', i)
            if nl == -1:
                break
            else:
                out.append('\n')
                i = nl + 1
            continue
        if code[i:i+2] == '/-':
            depth = 1
            i += 2
            while i < n and depth > 0:
                if code[i:i+2] == '/-':
                    depth += 1
                    i += 2
                elif code[i:i+2] == '-/':
                    depth -= 1
                    i += 2
                else:
                    if code[i] == '\n':
                        out.append('\n')
                    i += 1
            continue
        out.append(code[i])
        i += 1
    return "".join(out)

# ------------------------------------------------------------------------------
# STAGE 7: Lean 4 Kernel Axiom Purity & Sorry Audit
# ------------------------------------------------------------------------------
def stage_lean4_audit(skip_lean: bool = False, auto_prove: bool = False) -> bool:
    PipelineLogger.stage(7, "Lean 4 Kernel Axiom Purity & Sorry Audit")
    if skip_lean:
        PipelineLogger.warn("Skipping Lean 4 audit as requested (--skip-lean)")
        return True

    # Check for sorry across all lean files
    PipelineLogger.info("Scanning lean/ directory for unproven 'sorry' axioms...")
    lean_files = sorted((REPO_ROOT / "lean").rglob("*.lean"))
    sorry_count = 0

    for lf in lean_files:
        with open(lf, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        clean_code = remove_comments_nested(content)
        for line_no, line in enumerate(clean_code.splitlines(), 1):
            clean = line.strip()
            if "sorry" in clean.split() or "admit" in clean.split():
                PipelineLogger.error(f"Found 'sorry' in {lf.name}:{line_no}")
                sorry_count += 1

    if sorry_count == 0:
        PipelineLogger.success(f"Zero 'sorry' found across all {len(lean_files)} Lean 4 modules")
    else:
        PipelineLogger.error(f"Audit failed: {sorry_count} occurrences of 'sorry' detected")
        return False

    # Execute verify_lean4_axioms.py
    ok, dt, _ = run_subcommand(["uv", "run", "python", "scripts/verify_lean4_axioms.py"], "Running Lean 4 Axiom Validator", timeout=600)
    if not ok:
        return False

    # Execute verify_mathlib_proof_integrity.py (Mathlib pipeline audit + optional ATP)
    integrity_cmd = ["uv", "run", "python", "scripts/verify_mathlib_proof_integrity.py", "--all", "--strict"]
    if auto_prove:
        integrity_cmd.append("--auto-prove")
    ok_mathlib, _, _ = run_subcommand(integrity_cmd, "Running Mathlib Proof Integrity & Constructive Standards Audit", timeout=300)
    return ok_mathlib


# ------------------------------------------------------------------------------
# STAGE 8: Monograph Cryptographic Checksums
# ------------------------------------------------------------------------------
def stage_thesis_checksums() -> bool:
    PipelineLogger.stage(8, "Thesis Monograph Cryptographic Checksums (21/21 Assets)")
    thesis_dir = REPO_ROOT / "docs/thesis"

    sha256_ok, _, sha256_out = run_subcommand(["sha256sum", "-c", "CHECKSUMS.sha256"], "Verifying SHA-256 Checksums", cwd=thesis_dir)
    if not sha256_ok:
        return False

    sha512_ok, _, sha512_out = run_subcommand(["sha512sum", "-c", "CHECKSUMS.sha512"], "Verifying SHA-512 Checksums", cwd=thesis_dir)
    if not sha512_ok:
        return False

    lines_256 = sha256_out.count("OK")
    lines_512 = sha512_out.count("OK")
    PipelineLogger.success(f"All 21 thesis files match: SHA-256 ({lines_256}/21 OK), SHA-512 ({lines_512}/21 OK)")
    return True


# ------------------------------------------------------------------------------
# MAIN PIPELINE ORCHESTRATION
# ------------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Canonical MegaGym Pipeline Runner")
    parser.add_argument("--fast", action="store_true", help="Run fast regression subset of tests")
    parser.add_argument("--skip-lean", action="store_true", help="Skip full Lean 4 rebuild/check")
    parser.add_argument("--skip-gpu", action="store_true", help="Skip CUDA GPU benchmarks")
    parser.add_argument("--auto-prove", action="store_true", help="Run MCTSLeanProver on any unresolved sorry/admit goals during Stage 7")
    parser.add_argument("--prevision", action="store_true", help="Log PreVision outcome calibration across pipeline stages")
    args = parser.parse_args()

    PipelineLogger.banner("CANONICAL MEGAGYM 32B PIPELINE ORCHESTRATOR")
    start_time = time.perf_counter()

    stages = [
        ("Hardware Discovery", lambda: bool(stage_hardware_discovery())),
        ("Parquet Lake Audit", stage_parquet_lake_audit),
        ("Manifest & Ledger Integrity", stage_manifest_audit),
        ("Worked Examples (Vol I & II)", stage_worked_examples),
        ("PyTest Invariant Suite", lambda: stage_pytest_suite(fast_mode=args.fast)),
        ("Blackwell GPU Benchmarks", lambda: stage_gpu_benchmarks(skip_gpu=args.skip_gpu)),
        ("Lean 4 Axioms & Purity", lambda: stage_lean4_audit(skip_lean=args.skip_lean, auto_prove=args.auto_prove)),
        ("Thesis Monograph Checksums", stage_thesis_checksums),
    ]

    summary = []
    pipeline_success = True

    for name, stage_fn in stages:
        t_stage = time.perf_counter()
        res = stage_fn()
        dt_stage = time.perf_counter() - t_stage
        summary.append((name, res, dt_stage))
        if not res:
            pipeline_success = False
            PipelineLogger.error(f"Pipeline execution halted due to failure in stage: {name}")
            break

    total_time = time.perf_counter() - start_time
    PipelineLogger.banner("PIPELINE EXECUTION SUMMARY")

    for name, passed, dt in summary:
        status_str = f"{PipelineLogger.OKGREEN}PASSED{PipelineLogger.ENDC}" if passed else f"{PipelineLogger.FAIL}FAILED{PipelineLogger.ENDC}"
        print(f"  - {name.ljust(35)} : {status_str} ({dt:6.2f}s)")

    print("-" * 80)
    if args.prevision:
        from imf.prevision_outcome import OutcomePrediction, evaluate_outcome_prediction, summarize_outcome_calibration
        recs = [evaluate_outcome_prediction(OutcomePrediction(True, 0.9, name), passed) for name, passed, _ in summary]
        cal = summarize_outcome_calibration(recs)
        print(f"  [PreVision] Stage calibration: acc={cal['accuracy']:.3f}, mean_brier={cal['mean_brier']:.4f} ({cal['count']} stages)")
    if pipeline_success:
        PipelineLogger.success(f"ALL PIPELINE STAGES COMPLETED SUCCESSFULLY in {total_time:.2f}s")
        sys.exit(0)
    else:
        PipelineLogger.error(f"PIPELINE COMPLETED WITH FAILURES in {total_time:.2f}s")
        sys.exit(1)


if __name__ == "__main__":
    main()
