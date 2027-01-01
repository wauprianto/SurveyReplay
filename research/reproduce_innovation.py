"""Fictional, independent reference examples for 1.1 design/review APIs only."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from reproduce import dumps, write

from surveyreplay import __version__, audit
from surveyreplay.demo import form
from surveyreplay.design import estimate, poststratify
from surveyreplay.review import (
    create_review,
    export_bundle,
    import_bundle,
    make_snapshot,
    render_bundle_html,
    render_bundle_json,
)


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir()
    # Synthetic complete sample, 4 PSUs nested in 2 strata.
    data = {
        "values": [1, 3, 5, 7, 2, 4, 6, 8],
        "weights": [1, 2, 1, 2, 2, 1, 2, 1],
        "strata": ["a"] * 4 + ["b"] * 4,
        "psu": ["p", "p", "q", "q"] * 2,
        "unit_ids": [f"synthetic-{i}" for i in range(8)],
        "metric": "mean",
        "design": "with_replacement_ultimate_psu",
        "weight_type": "sampling",
    }
    result = estimate(**data)
    check(result["estimate"] == 4.5, "Weighted total 54 / weight 12")
    check(result["variance"] == 2, "Sum squared stratum score differences")
    check(math.isclose(result["standard_error"], math.sqrt(2)), "SE mismatch")
    check(result["design_df"] == 2, "4 PSUs - 2 strata")
    check(result["confidence_interval"] is None, "No CI supported")
    calibration = poststratify(
        weights=[1, 2, 4, 6],
        cells=["a", "a", "b", "b"],
        unit_ids=["a1", "a2", "b1", "b2"],
        population_totals={"a": 30, "b": 50},
        min_cell_size=2,
    )
    check(calibration["weights"] == [10, 20, 20, 30], "Known cell totals")
    # Two comparisons across three versions use one fixed fictional response set. Five yes and
    # five no at each age yield 50% under every cutoff; each gate excludes 10.
    raw = "age,working\n" + "".join(
        f"{age},{answer}\n" for age in (15, 18, 21) for answer in ("yes", "no") * 5
    )
    snapshots = []
    for index, (old, new) in enumerate(((15, 18), (18, 21)), 1):
        report = audit(
            json.dumps(form(old)).encode(),
            json.dumps(form(new)).encode(),
            raw.encode(),
            target="working",
            positive="yes",
        )
        snapshot = make_snapshot(report, f"v{index}", f"v{index + 1}")
        summary = snapshot["summary"]
        check(summary["status"] == "available", "Synthetic cell sizes")
        check(summary["before"]["estimate"] == 50, "Before 50%")
        check(summary["after"]["estimate"] == 50, "After 50%")
        check(summary["flow"]["left"] == 10, "Ten lost eligibility")
        snapshots.append(snapshot)
    record = create_review(
        snapshots[0],
        reviewer="synthetic-reviewer",
        role="researcher",
        decision="comment",
        comment="Fictional example, not a human review.",
        timestamp="2027-01-01T00:00:00Z",
    )
    bundle = export_bundle(snapshots, [record])
    check(import_bundle(bundle)["timeline"] == snapshots, "Timeline integrity")
    for name, payload in {
        "design.json": dumps(result),
        "design-input.synthetic.json": dumps(data),
        "calibration.synthetic.json": dumps(calibration),
        "timeline.synthetic.csv": raw.encode(),
        "review.bundle.json": bundle,
        "review.view.json": render_bundle_json(bundle),
        "review.html": render_bundle_html(bundle),
    }.items():
        write(args.output / name, payload)
    manifest = {
        "synthetic": True,
        "engine_version": __version__,
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "scope": "Experimental explicit-design and offline review introduced in 1.1.0; not field data",
        "expected": {
            "mean": "9/2",
            "variance": "2",
            "design_df": 2,
            "poststratified_weights": [10, 20, 20, 30],
            "timeline_percent": 50,
            "excluded_per_comparison": 10,
        },
        "files": {
            file.name: hashlib.sha256(file.read_bytes()).hexdigest()
            for file in sorted(args.output.iterdir())
        },
    }
    write(args.output / "manifest.json", dumps(manifest))
    print("PASS fictional numeric reference, ordered timeline and review exports")


if __name__ == "__main__":
    main()
