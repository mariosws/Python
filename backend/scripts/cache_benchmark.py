"""
Benchmark: GET /students?limit=100 — cold vs warm cache.
Usage: python scripts/cache_benchmark.py [base_url] [token]
Requires the server running and Redis available.
"""
import statistics
import sys
import time

import httpx

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
TOKEN = sys.argv[2] if len(sys.argv) > 2 else ""
ROUNDS = 50
URL = f"{BASE_URL}/students?limit=100"
HEADERS = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}


def measure(label: str, n: int) -> list[float]:
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        r = httpx.get(URL, headers=HEADERS, timeout=10)
        elapsed = (time.perf_counter() - t0) * 1000
        r.raise_for_status()
        times.append(elapsed)
    mean = statistics.mean(times)
    p95 = sorted(times)[int(len(times) * 0.95)]
    print(f"{label:12s}  n={n:3d}  mean={mean:7.2f}ms  p95={p95:7.2f}ms  min={min(times):7.2f}ms")
    return times


if __name__ == "__main__":
    print(f"Benchmarking {URL}\n{'='*60}")
    cold = measure("cold (1st)", 1)
    warm = measure("warm cache", ROUNDS)
    speedup = cold[0] / statistics.mean(warm) if statistics.mean(warm) > 0 else 0
    print(f"\nSpeedup: {speedup:.1f}x  (cold={cold[0]:.1f}ms, warm mean={statistics.mean(warm):.1f}ms)")
