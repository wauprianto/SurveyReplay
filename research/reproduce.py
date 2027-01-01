"""Offline synthetic SurveyReplay research cases with independent exact references."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import platform
import sys
from collections import Counter
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path
from subprocess import run

import surveyreplay
from surveyreplay.reports import render

# Fixed, fictional rows and hand-classified expected states; no external inputs.
# Status pairs: (before, after). 'valid' values are read from raw CSV by the oracle.
CASES = (
    {
        "name": "narrowing-weighted-proportion",
        "target": "working",
        "positive": "yes",
        "kind": "select_one yn",
        "old_min": 15,
        "new_min": 18,
        "rows": [
            (15, "yes", 1, "A"),
            (17, "no", 2, "A"),
            (18, "yes", 3, "A"),
            (19, "no", 4, "B"),
            (20, "", 1, "B"),
            (21, "bad", 2, "B"),
            (25, "yes", 1, "B"),
        ],
        "states": [
            ("valid", "outside"),
            ("valid", "outside"),
            ("valid", "valid"),
            ("valid", "valid"),
            ("missing", "missing"),
            ("invalid", "invalid"),
            ("outside", "outside"),
        ],
        "suppress_groups": True,
    },
    {
        "name": "widening-weighted-mean",
        "target": "amount",
        "positive": None,
        "kind": "decimal",
        "old_min": 18,
        "new_min": 15,
        "rows": [
            (16, "100", 2, "A"),  # stale hidden answer must NOT revive
            (18, "10", 1, "A"),
            (20, "30", 3, "B"),
            (21, "", 2, "B"),
            (22, "-5", 1, "B"),
            (25, "20", 1, "B"),
        ],
        "states": [
            ("outside", "missing"),
            ("valid", "valid"),
            ("valid", "valid"),
            ("missing", "missing"),
            ("invalid", "invalid"),
            ("outside", "outside"),
        ],
    },
    {
        "name": "semantic-change-blocks-delta",
        "target": "working",
        "positive": "yes",
        "kind": "select_one yn",
        "old_min": 15,
        "new_min": 15,
        "new_label": "Did you work this month?",
        "rows": [(18, "yes", 1, "A"), (19, "no", 1, "A"), (20, "yes", 1, "B")],
        "states": [("valid", "valid")] * 3,
        "blocked": True,
    },
)


def form(case, side):
    target = {
        "name": case["target"],
        "type": case["kind"],
        "label": "Did you work last week?" if case["positive"] else "Amount",
        "required": "yes",
        "relevant": f"${{age}} >= {case[f'{side}_min']} and ${{age}} <= 24",
    }
    if side == "new" and "new_label" in case:
        target["label"] = case["new_label"]
    if case["kind"] == "decimal":
        target["constraint"] = ". >= 0"
    obj = {
        "settings": {"form_id": case["name"], "version": "1" if side == "old" else "2"},
        "survey": [{"name": "age", "type": "integer"}, target],
    }
    if case["positive"]:
        obj["choices"] = [
            {"list_name": "yn", "name": "yes", "label": "Yes"},
            {"list_name": "yn", "name": "no", "label": "No"},
        ]
    return obj


def dumps(value):
    return (
        json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    ).encode()


def write(path, payload):
    with path.open("xb") as stream:
        stream.write(payload)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(case):
    """Independent rational estimator from hand-classified states, not replay rules."""
    binary = case["positive"] is not None
    summary = []
    for side in range(2):
        states = [pair[side] for pair in case["states"]]
        counts = Counter(states)
        eligible = [
            row for row, state in zip(case["rows"], states) if state != "outside"
        ]
        valid = [row for row, state in zip(case["rows"], states) if state == "valid"]
        eligible_weight = sum((Fraction(row[2]) for row in eligible), Fraction())
        valid_weight = sum((Fraction(row[2]) for row in valid), Fraction())
        total = sum(
            (
                Fraction(row[2])
                * (Fraction(row[1] == case["positive"]) if binary else Fraction(row[1]))
                for row in valid
            ),
            Fraction(),
        )
        result = {
            "eligible": len(eligible),
            "valid": len(valid),
            "outside": counts["outside"],
            "unknown": 0,
            "missing": counts["missing"],
            "required_missing": counts["missing"],
            "invalid": counts["invalid"],
            "unchecked": 0,
            "weight_eligible": eligible_weight,
            "weight_valid": valid_weight,
            "weighted_sum": total,
            "estimate": total / valid_weight * (100 if binary else 1),
        }
        if binary:
            result["positive"] = sum(row[1] == case["positive"] for row in valid)
            result["bounds"] = [
                100 * total / eligible_weight,
                100 * (total + eligible_weight - valid_weight) / eligible_weight,
            ]
        summary.append(result)
    flow = Counter(
        "outside"
        if a == b == "outside"
        else "entered"
        if a == "outside"
        else "left"
        if b == "outside"
        else "kept"
        for a, b in case["states"]
    )
    return {
        "n": len(case["rows"]),
        "before": summary[0],
        "after": summary[1],
        "delta": None
        if case.get("blocked")
        else summary[1]["estimate"] - summary[0]["estimate"],
        "flow": {
            key: flow[key] for key in ("kept", "entered", "left", "outside", "unknown")
        },
    }


def assert_reference(actual, expected, location="result"):
    if isinstance(expected, dict):
        if set(actual) != set(expected):
            raise AssertionError(f"{location}: key mismatch")
        for key, value in expected.items():
            assert_reference(actual[key], value, f"{location}.{key}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise AssertionError(f"{location}: list length mismatch")
        for i, value in enumerate(expected):
            assert_reference(actual[i], value, f"{location}[{i}]")
    elif isinstance(expected, Fraction):
        if type(actual) not in (int, float) or not math.isclose(
            actual, float(expected), rel_tol=1e-12, abs_tol=1e-12
        ):
            raise AssertionError(f"{location}: {actual!r} != {expected}")
    elif actual != expected:
        raise AssertionError(f"{location}: {actual!r} != {expected!r}")


def stringify_exact(value):
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, dict):
        return {key: stringify_exact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [stringify_exact(item) for item in value]
    return value


def execute(case, root):
    folder = root / case["name"]
    folder.mkdir()
    for side in ("old", "new"):
        write(folder / f"{side}.json", dumps(form(case, side)))
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("age", case["target"], "weight", "group"))
    writer.writerows(case["rows"])
    write(folder / "responses.csv", buffer.getvalue().encode())

    # Run the public CLI with only generated file inputs, not the internal estimator.
    args = [
        "run",
        "old.json",
        "new.json",
        "responses.csv",
        "--target",
        case["target"],
        "--weight",
        "weight",
        "--format",
        "json",
    ]
    if case["positive"] is not None:
        args += ["--positive", case["positive"]]
    if case.get("suppress_groups"):
        args += ["--group", "group", "--min-group-size", "2"]
    result = run(
        [
            sys.executable,
            "-m",
            "surveyreplay",
            *[
                str(folder / x) if x in ("old.json", "new.json", "responses.csv") else x
                for x in args
            ],
        ],
        check=True,
        stdout=-1,
        stderr=-1,
        timeout=60,
    )
    report = json.loads(result.stdout)
    expected = reference(case)
    assert_reference(report["result"], expected)
    input_hashes = {
        "before": digest(folder / "old.json"),
        "after": digest(folder / "new.json"),
        "data": digest(folder / "responses.csv"),
    }
    if report["sha256"] != input_hashes:
        raise AssertionError("Engine input hash mismatch")
    if case.get("suppress_groups") and (
        report["groups"] or "small_groups" not in report["warnings"]
    ):
        raise AssertionError("Expected group suppression")
    if case.get("blocked") and (
        "semantics" not in report["warnings"] or report["result"]["delta"] is not None
    ):
        raise AssertionError("Expected semantic comparison block")

    # Retain public CLI bytes, then explicitly mark the generated copy as synthetic.
    write(folder / "cli-result.json", result.stdout)
    report["synthetic"] = True
    write(folder / "report.json", dumps(report))
    write(folder / "report.en.html", render(report, "html", "en"))
    write(folder / "report.id.html", render(report, "html", "id"))
    write(folder / "exact-reference.json", dumps(stringify_exact(expected)))
    return {
        "case": case["name"],
        "command": ["python", "-m", "surveyreplay", *args],
        "synthetic": True,
        "hand_classified_states": case["states"],
        "input_sha256": input_hashes,
        "file_sha256": {p.name: digest(p) for p in sorted(folder.iterdir())},
        "exact_reference": stringify_exact(expected),
        "observed_warnings": report["warnings"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new output directory")
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=False, exist_ok=False)
    package_dir = Path(surveyreplay.__file__).parent
    source_sha256 = {
        p.relative_to(package_dir).as_posix(): digest(p)
        for p in sorted(package_dir.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }
    manifest = {
        "schema": 1,
        "dataset": "fully synthetic, fixed literal fixtures",
        "engine_version": surveyreplay.__version__,
        "python": platform.python_version(),
        "dependency_versions": {
            name: version(name)
            for name in ("openpyxl", "defusedxml", "jinja2", "et-xmlfile", "MarkupSafe")
        },
        "engine_file_sha256": source_sha256,
        "generator_sha256": digest(Path(__file__)),
        "cases": [execute(case, root) for case in CASES],
        "limitations": [
            "Synthetic descriptive replay, not real survey evidence or causal inference.",
            "Rational reference uses independently hand-classified states and exact arithmetic.",
            "PDF/Studio excluded to avoid optional dependency advisory.",
        ],
    }
    write(root / "manifest.json", dumps(manifest))
    print(f"PASS: {len(CASES)} independent reference cases; {root / 'manifest.json'}")


if __name__ == "__main__":
    main()
