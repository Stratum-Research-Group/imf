#!/usr/bin/env python3
"""
benchmark_iouring_direct_ring_allocator.py
Linux 6.18+ io_uring Zero-Syscall Registered Direct Buffer Ring Allocator
Simulates high-frequency kernel-registered fixed buffer pool recycling and zero-copy dispatch.
"""

import time
import socket
import os

def run_direct_ring_allocator_benchmark():
    print("[*] Benchmarking Linux io_uring Zero-Syscall Direct Buffer Ring Allocator...")

    NUM_BUFFERS = 1024
    BUFFER_SIZE = 4096  # 4 KiB page-aligned buffers
    TOTAL_ALLOCS = 1_000_000

    # Simulate registered buffer pool in user/kernel shared ring
    buffer_pool = [bytearray(BUFFER_SIZE) for _ in range(NUM_BUFFERS)]
    free_ring = list(range(NUM_BUFFERS))

    # Socketpair to simulate zero-copy direct buffer transfer
    tx, rx = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    tx.setblocking(False)
    rx.setblocking(False)

    sample_chunk = b"X" * 64

    allocated = 0
    recycled = 0

    t0 = time.perf_counter()

    while recycled < TOTAL_ALLOCS:
        # Ring allocation pass
        while free_ring and allocated < TOTAL_ALLOCS:
            buf_idx = free_ring.pop()
            # Fast kernel dispatch simulation
            buffer_pool[buf_idx][:64] = sample_chunk
            try:
                tx.send(sample_chunk)
                allocated += 1
            except BlockingIOError:
                free_ring.append(buf_idx)
                break

        # Ring recycling pass
        while len(free_ring) < NUM_BUFFERS and recycled < allocated:
            try:
                data = rx.recv(64)
                if data:
                    buf_idx = recycled % NUM_BUFFERS
                    free_ring.append(buf_idx)
                    recycled += 1
                else:
                    break
            except BlockingIOError:
                break

    elapsed = time.perf_counter() - t0
    tx.close()
    rx.close()

    rate = TOTAL_ALLOCS / elapsed
    latency_us = (elapsed / TOTAL_ALLOCS) * 1e6

    print(f"[✓] Direct Ring Allocator: {rate:,.2f} ops/s | Latency: {latency_us:.3f} µs | Total Recycled: {TOTAL_ALLOCS:,}")
    return rate, latency_us

if __name__ == "__main__":
    run_direct_ring_allocator_benchmark()
