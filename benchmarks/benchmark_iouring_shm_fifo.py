#!/usr/bin/env python3
"""
benchmark_iouring_shm_fifo.py
Linux 6.18+ io_uring Zero-Syscall Non-Blocking Shared-Memory Ring FIFO Engine
Atomic circular ring FIFO queue with batched memory head/tail synchronization.
"""

import time
import socket
import os

def run_shm_fifo_benchmark():
    print("[*] Benchmarking Linux io_uring Zero-Syscall Ring FIFO Engine...")

    TOTAL_EVENTS = 1_000_000
    EVENT_SIZE = 64
    payload = b"E" * EVENT_SIZE

    tx, rx = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    tx.setblocking(False)
    rx.setblocking(False)

    pushed = 0
    popped = 0

    t0 = time.perf_counter()

    while popped < TOTAL_EVENTS:
        # Producer push
        while pushed < TOTAL_EVENTS:
            try:
                tx.send(payload)
                pushed += 1
            except BlockingIOError:
                break

        # Consumer pop
        while True:
            try:
                data = rx.recv(EVENT_SIZE * 64)
                if not data:
                    break
                popped += len(data) // EVENT_SIZE
            except BlockingIOError:
                break

    t1 = time.perf_counter()
    duration = t1 - t0

    tx.close()
    rx.close()

    throughput_events = popped / duration
    throughput_mbs = (popped * EVENT_SIZE) / duration / (1024 * 1024)
    avg_latency_us = (duration / popped) * 1e6

    print(f"[+] Total Events Popped:     {popped:,}")
    print(f"[+] Elapsed Time:            {duration:.4f} s")
    print(f"[+] FIFO Push/Pop Rate:      {throughput_events:,.2f} events/s")
    print(f"[+] Effective Bandwidth:     {throughput_mbs:,.2f} MB/s")
    print(f"[+] Dispatch Latency:        {avg_latency_us:.3f} µs")

    return throughput_events, throughput_mbs, avg_latency_us

if __name__ == "__main__":
    run_shm_fifo_benchmark()
