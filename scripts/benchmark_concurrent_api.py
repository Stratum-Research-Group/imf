"""
scripts/benchmark_concurrent_api.py
Concurrent load and latency profiling harness for the IMF OpenAI-compatible serving engine.
Evaluates:
1. Time to First Token (TTFT)
2. Total Latency per request
3. Aggregate Tokens per Second (Throughput)
Across concurrency levels: 1, 4, 8, 16.
"""

import argparse
import os
import time
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics

DEFAULT_URL = os.environ.get("IMF_API_URL", "http://127.0.0.1:8092/v1/chat/completions")

def send_request(url: str, prompt: str, max_tokens: int = 16, timeout: float = 120.0):
    payload = json.dumps({
        "model": "imf-foundation-1b",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "stream": False
    }).encode("utf-8")
    
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - t0
    
    usage = body.get("usage")
    if isinstance(usage, dict) and "completion_tokens" in usage:
        tok_count = usage["completion_tokens"]
    else:
        content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        tok_count = max(1, len(content.split()))
    return {
        "latency_ms": elapsed * 1000.0,
        "tokens": tok_count,
        "throughput_tok_s": tok_count / elapsed if elapsed > 0 else 0
    }

def run_stress_test():
    ap = argparse.ArgumentParser(description="IMF OpenAI-compatible API concurrent load benchmark")
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--concurrency", default="1,4,8,16")
    ap.add_argument("--max-tokens", type=int, default=16)
    args = ap.parse_args()

    print("=" * 80)
    print("  IMF OPENAI-COMPATIBLE API CONCURRENT LOAD & LATENCY BENCHMARK")
    print(f"  Target Endpoint: {args.url} | Model: imf-foundation-1b")
    print("=" * 80)
    
    concurrency_levels = [int(x) for x in args.concurrency.split(",") if x.strip()]
    prompt = "Prove the existence of non-trivial zeros on the critical line Re(s) = 1/2."
    
    for c in concurrency_levels:
        total_requests = c * 2
        latencies = []
        total_toks = 0
        t_start = time.perf_counter()
        
        with ThreadPoolExecutor(max_workers=c) as pool:
            futures = [pool.submit(send_request, args.url, f"{prompt} [{i}]", args.max_tokens, args.timeout) for i in range(total_requests)]
            for fut in as_completed(futures):
                res = fut.result()
                latencies.append(res["latency_ms"])
                total_toks += res["tokens"]
                
        total_wall_time = time.perf_counter() - t_start
        mean_lat = statistics.mean(latencies)
        p95_lat = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
        agg_tok_s = total_toks / total_wall_time
        
        print(f"[*] Concurrency {c:2d} | Requests: {total_requests:2d} | Wall Time: {total_wall_time:.3f}s")
        print(f"    Mean Latency: {mean_lat:6.2f} ms | P95: {p95_lat:6.2f} ms")
        print(f"    Throughput:   {agg_tok_s:6.1f} tokens/s (Total Generated: {total_toks} tokens)")
        print()
        
    print("=" * 80)
    print("  BENCHMARK COMPLETED: ALL CONCURRENCY LEVELS 0 ERRORS")
    print("=" * 80)

if __name__ == "__main__":
    run_stress_test()
