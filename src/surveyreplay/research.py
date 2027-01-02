"""Reproduce and verify a known synthetic research capsule, entirely offline.

The capsule is intentionally limited to bundled fictional data and fixed,
independently calculated reference results. Verification recomputes the entire
archive; no foreign ZIP is opened or extracted.
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import math
import platform
import zipfile
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path

from . import __version__, audit
from .demo import form, sample
from .design import estimate
from .logic import ReplayError
from .reports import render

MAX_CAPSULE_BYTES = 2 * 1024**2
DEPENDENCIES = ("openpyxl", "defusedxml", "jinja2", "et-xmlfile", "MarkupSafe")


def _json(value):
    return (
        json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _check(actual, expected):
    """Never use Python assertions for runtime validation under python -O."""
    if isinstance(expected, Fraction):
        ok = type(actual) in (int, float) and math.isclose(
            actual, float(expected), rel_tol=1e-12, abs_tol=1e-12
        )
    else:
        ok = actual == expected
    if not ok:
        raise ReplayError("Synthetic independent reference mismatch")


def _files():
    before, after, data = _json(form(15)), _json(form(18)), sample()
    files = {
        "inputs/before.json": before,
        "inputs/after.json": after,
        "inputs/responses.csv": data,
    }
    expected = {
        "unweighted": {
            "before": Fraction(45),
            "after": Fraction(50),
            "delta": Fraction(5),
        },
        "weighted": {
            "before": Fraction(325, 7),
            "after": Fraction(50),
            "delta": Fraction(25, 7),
        },
    }
    for label, refs in expected.items():
        options = {"weight": "weight"} if label == "weighted" else {}
        report = audit(before, after, data, target="working", positive="yes", **options)
        report["synthetic"] = True
        result = report["result"]
        _check(result["n"], 1000)
        _check(result["before"]["eligible"], 1000)
        _check(result["after"]["eligible"], 800)
        _check(result["before"]["valid"], 1000)
        _check(result["after"]["valid"], 800)
        _check(result["before"]["positive"], 450)
        _check(result["after"]["positive"], 400)
        _check(
            result["flow"],
            {"kept": 800, "entered": 0, "left": 200, "outside": 0, "unknown": 0},
        )
        _check(result["before"]["estimate"], refs["before"])
        _check(result["after"]["estimate"], refs["after"])
        _check(result["delta"], refs["delta"])
        _check(
            report["sha256"],
            {"before": _sha(before), "after": _sha(after), "data": _sha(data)},
        )
        if label == "weighted":
            _check(result["before"]["weight_eligible"], 1400)
            _check(result["after"]["weight_eligible"], 1200)
            _check(result["before"]["weighted_sum"], 650)
            _check(result["after"]["weighted_sum"], 600)
        files[f"reports/{label}.json"] = _json(report)
        for lang in ("en", "id"):
            files[f"reports/{label}.{lang}.html"] = render(report, "html", lang)
    # Independent explicit-design fixture: numerator 54, denominator 12;
    # two strata each contribute squared normalized PSU score difference 1.
    design = {
        "values": [1, 3, 5, 7, 2, 4, 6, 8],
        "weights": [1, 2, 1, 2, 2, 1, 2, 1],
        "strata": ["a"] * 4 + ["b"] * 4,
        "psu": ["p", "p", "q", "q"] * 2,
        "unit_ids": [f"fictional-{i}" for i in range(8)],
        "metric": "mean",
        "design": "with_replacement_ultimate_psu",
        "weight_type": "sampling",
    }
    result = estimate(**design)
    _check(result["estimate"], Fraction(9, 2))
    _check(result["variance"], Fraction(2))
    _check(result["standard_error"], Fraction.from_float(math.sqrt(2)))
    _check(result["design_df"], 2)
    _check(result["confidence_interval"], None)
    files["inputs/design.json"] = _json(design)
    files["reports/design.json"] = _json(result)
    files["exact-reference.json"] = _json(
        {
            "descriptive": {
                label: {name: str(value) for name, value in refs.items()}
                for label, refs in expected.items()
            },
            "design": {
                "mean": "9/2",
                "variance": "2",
                "standard_error": "sqrt(2)",
                "df": 2,
            },
            "eligible": [1000, 800],
            "positive": [450, 400],
            "excluded": 200,
            "formula": "Descriptive weighted ratio; explicit-design variance is Taylor ultimate PSU with replacement.",
        }
    )
    files["README.txt"] = (
        b"Synthetic research capsule. No real respondents. Descriptive replay is not causal inference. "
        b"The explicit-design example is experimental; no confidence interval, FPC or postcalibration variance.\n"
        b"Run surveyreplay research-verify against the exact capsule in the same Python/dependency environment. "
        b"SHA256 alone is not a signature or proof of authorship.\n"
    )
    return files


def research_capsule() -> bytes:
    """Return a deterministic, bounded ZIP for the fixed synthetic study."""
    files = _files()
    manifest = {
        "schema": 1,
        "kind": "surveyreplay-synthetic-research-capsule",
        "synthetic": True,
        "engine_version": __version__,
        "python_version": platform.python_version(),
        "dependency_versions": {name: version(name) for name in DEPENDENCIES},
        "files": {
            name: {"sha256": _sha(data), "bytes": len(data)}
            for name, data in sorted(files.items())
        },
        "verification": "Regenerate and compare exact canonical ZIP bytes; not a digital signature.",
    }
    files["manifest.json"] = _json(manifest)
    buffer = io.BytesIO()
    # ZIP_STORED avoids encoder-dependent compression differences. Fixed date
    # and permissions prevent timestamps, umask and working path from leaking.
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in sorted(files.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    payload = buffer.getvalue()
    if len(payload) > MAX_CAPSULE_BYTES:
        raise ReplayError("Generated research capsule exceeds the 2 MiB bound")
    return payload


def verify_research_capsule(source: bytes | str | Path) -> dict:
    """Verify exact regeneration, without parsing or extracting untrusted ZIPs.

    Verification is deliberately same-version and same-resolved-environment.
    A mismatch is inconclusive about scientific validity across versions.
    """
    try:
        if isinstance(source, bytes):
            payload = source
        else:
            path = Path(source)
            if not path.is_file() or path.stat().st_size > MAX_CAPSULE_BYTES:
                raise ReplayError("Research capsule must be a bounded regular file")
            with path.open("rb") as stream:
                payload = stream.read(MAX_CAPSULE_BYTES + 1)
    except (OSError, ValueError) as exc:
        raise ReplayError("Cannot read research capsule") from exc
    if not 0 < len(payload) <= MAX_CAPSULE_BYTES:
        raise ReplayError("Research capsule exceeds 2 MiB or is empty")
    expected = research_capsule()
    if not hmac.compare_digest(payload, expected):
        raise ReplayError("Research capsule does not match exact regeneration")
    return {
        "schema": 1,
        "verified": True,
        "synthetic": True,
        "version": __version__,
        "sha256": _sha(payload),
        "bytes": len(payload),
        "scope": "exact synthetic regeneration; no identity or signature claim",
    }
