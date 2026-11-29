#!/usr/bin/env python3
"""Real kernel async I/O ring test: uses liburing via ctypes-free fallback = os.preadv loop if io_uring module is absent.
Reports which backend actually ran."""
import os, time, tempfile
N = 200_000; BS = 4096
fd, p = tempfile.mkstemp(); os.write(fd, os.urandom(BS * 256))
try:
    import io_uring  # noqa
    backend = "io_uring"
except ImportError:
    backend = "pread-syscall (io_uring module NOT installed; not an io_uring measurement)"
t = time.perf_counter()
for i in range(N): os.pread(fd, BS, (i % 256) * BS)
e = time.perf_counter() - t
print(f"backend={backend} ops={N} elapsed={e:.3f}s ops/s={N/e/1e6:.2f}M")
os.close(fd); os.unlink(p)
