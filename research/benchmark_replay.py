"""Measured offline synthetic replay; not a cross-environment performance guarantee."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import time
import tracemalloc

from surveyreplay import __version__, audit
from surveyreplay.demo import form


def dataset(n):
    # Every block of 20: 4 excluded (one yes), 16 retained (eight yes).
    rows = ["age,working,weight"]
    for i in range(n):
        j = i % 20
        rows.append(
            f"{15 if j < 4 else 18},{'yes' if j == 0 or 4 <= j < 12 else 'no'},1"
        )
    return ("\n".join(rows) + "\n").encode()


def run(n, repeats):
    before = json.dumps(form(15)).encode()
    after = json.dumps(form(18)).encode()
    data = dataset(n)
    samples = []

    def replay():
        report = audit(
            before, after, data, target="working", positive="yes", weight="weight"
        )
        value = report["result"]
        if (
            value["before"]["estimate"],
            value["after"]["estimate"],
            value["delta"],
            value["flow"]["left"],
        ) != (45, 50, 5, n // 5):
            raise ValueError("Independent benchmark reference mismatch")

    replay()  # warmup outside timing
    for _ in range(repeats):
        start = time.perf_counter()
        replay()
        samples.append(time.perf_counter() - start)
    tracemalloc.start()
    try:
        replay()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {
        "n": n,
        "input_bytes": len(data),
        "repeats": repeats,
        "seconds": samples,
        "median_seconds": statistics.median(samples),
        "peak_python_traced_bytes": peak,
        "verified": {"before": 45, "after": 50, "delta": 5, "left": n // 5},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000, 50000])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if (
        not 1 <= args.repeats <= 5
        or len(args.sizes) > 4
        or any(n < 20 or n > 100000 or n % 20 for n in args.sizes)
    ):
        parser.error("Use 1–4 sizes divisible by 20, 20–100000 rows; 1–5 repetitions")
    print(
        json.dumps(
            {
                "schema": 1,
                "synthetic": True,
                "version": __version__,
                "environment": {
                    "python": platform.python_version(),
                    "machine": platform.machine(),
                    "system": platform.system(),
                    "processor": platform.processor(),
                },
                "method": "single process, 1 warmup, perf_counter timing without tracemalloc and independent memory run; excludes network/render; Python allocations, not RSS",
                "results": [run(n, args.repeats) for n in args.sizes],
            },
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
