"""Independently verify the synthetic comparisons using standard-library sums.

Run with an installed copy of SurveyReplay: python examples/verify.py
Jalankan dengan SurveyReplay terpasang: python examples/verify.py
"""

import csv
import io
import math
from pathlib import Path

from surveyreplay import audit
from surveyreplay.demo import sample


def main():
    here = Path(__file__).resolve().parent
    data = sample()
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    for weight in (None, "weight"):
        report = audit(
            here / "before.json",
            here / "after.json",
            data,
            target="working",
            positive="yes",
            weight=weight,
        )
        for key, age in (("before", 15), ("after", 18)):
            selected = [r for r in rows if age <= int(r["age"]) <= 24]
            weights = [float(r[weight]) if weight else 1 for r in selected]
            numerator = math.fsum(
                w for r, w in zip(selected, weights) if r["working"] == "yes"
            )
            expected = 100 * numerator / math.fsum(weights)
            observed = report["result"][key]["estimate"]
            if not math.isclose(observed, expected, abs_tol=1e-10, rel_tol=0):
                raise ValueError(f"{key} {observed} != {expected}")
            print(
                f"{weight or 'unit':>6}  {key:>6}  n={len(selected):4}  {observed:.4f}%"
            )


if __name__ == "__main__":
    main()
