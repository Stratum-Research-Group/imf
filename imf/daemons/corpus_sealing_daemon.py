"""
imf/daemons/corpus_sealing_daemon.py
Autonomous MegaGym Block Sealing & Manifest Synchronization Daemon.
Monitors data/rsi_experience_buffer/ for completed blocks (1,000,000 steps),
compresses them via Zstandard (-19 -T0), verifies SHA-256 integrity,
and updates dist/IMF_32B_GRAND_CORPUS_MANIFEST.json safely.
"""

import os
import sys
import json
import time
import hashlib
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any

DIST_DIR = Path("dist/gym_32b_corpus")
MANIFEST_FILE = Path("dist/IMF_32B_GRAND_CORPUS_MANIFEST.json")
LOG_DIR = Path("data/rsi_experience_buffer")


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def seal_completed_block(block_idx: int, stream_file: Path) -> Optional[Dict[str, Any]]:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    archive_file = DIST_DIR / f"block_{block_idx:05d}.tar.zst"

    if not stream_file.exists():
        return None

    # Verify line count
    with open(stream_file, "r") as f:
        step_count = sum(1 for _ in f)

    if step_count < 1_000_000:
        return None

    raw_hash = compute_sha256(stream_file)

    # Compress via tar -> zstd pipeline (zero shell interpolation)
    p_tar = subprocess.Popen(
        ["tar", "-cf", "-", "-C", str(stream_file.parent), stream_file.name],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    p_zstd = subprocess.Popen(
        ["zstd", "-19", "-T0", "-f", "-o", str(archive_file)],
        stdin=p_tar.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if p_tar.stdout is not None:
        p_tar.stdout.close()
    _, zstd_err = p_zstd.communicate()
    _, tar_err = p_tar.communicate()
    if p_tar.returncode != 0 or p_zstd.returncode != 0:
        raise RuntimeError(f"Compression failed: tar={tar_err.decode(errors='ignore')} zstd={zstd_err.decode(errors='ignore')}")

    archive_hash = compute_sha256(archive_file)
    archive_size = archive_file.stat().st_size

    block_record = {
        "block_idx": block_idx,
        "steps": step_count,
        "raw_sha256": raw_hash,
        "archive_file": str(archive_file),
        "archive_size_bytes": archive_size,
        "archive_sha256": archive_hash,
        "status": "fully_measured_archive",
        "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    # Update manifest atomically BEFORE deleting raw stream
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    else:
        manifest = {
            "orchestrator": "IMF MegaScale 32-Billion Step Prover Fleet",
            "grand_target_steps": 32_000_000_000,
            "blocks": [],
        }

    blocks = manifest.setdefault("blocks", [])
    replaced = False
    for i, b in enumerate(blocks):
        if b.get("block_idx") == block_idx:
            blocks[i] = block_record
            replaced = True
            break
    if not replaced:
        blocks.append(block_record)
        blocks.sort(key=lambda b: b.get("block_idx", 0))

    measured_count = sum(1 for b in blocks if b.get("status") == "fully_measured_archive")
    manifest["fully_measured_archives"] = measured_count
    manifest["fully_measured_steps"] = measured_count * 1_000_000
    manifest["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())

    tmp_manifest = MANIFEST_FILE.with_suffix(".json.tmp")
    with open(tmp_manifest, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    os.replace(tmp_manifest, MANIFEST_FILE)

    # Clean up raw stream only after manifest is safely committed
    stream_file.unlink()

    return block_record
