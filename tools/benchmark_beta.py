"""Deterministic synthetic, local-only replay benchmark with exact reference."""

import time
import tracemalloc
from fractions import Fraction

from surveyreplay import audit
from surveyreplay.demo import form, xlsx


def main():
    records = [(15 + i % 10, int(i % 3 == 0), 1 + i % 4) for i in range(20_000)]
    data = (
        "age,working,weight\n"
        + "\n".join(
            f"{age},{'yes' if working else 'no'},{weight}"
            for age, working, weight in records
        )
    ).encode()
    old, new = xlsx(form(15)), xlsx(form(18))
    tracemalloc.start()
    start = time.perf_counter()
    result = audit(old, new, data, target="working", positive="yes", weight="weight")[
        "result"
    ]
    elapsed = time.perf_counter() - start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    for key, threshold in (("before", 15), ("after", 18)):
        valid = [
            (working, weight) for age, working, weight in records if age >= threshold
        ]
        estimate = Fraction(
            100 * sum(x * w for x, w in valid), sum(w for _, w in valid)
        )
        assert result[key]["eligible"] == len(valid)
        assert abs(result[key]["estimate"] - float(estimate)) < 1e-12
        print(
            key, "eligible", len(valid), "estimate", float(estimate), "exact", estimate
        )
    print(
        f"{len(records)} rows, {len(data)} bytes, {elapsed:.3f} s, peak Python allocations {peak / 2**20:.3f} MiB"
    )


if __name__ == "__main__":
    main()
