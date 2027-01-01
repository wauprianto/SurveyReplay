"""Local-only review and sectioned report views of minimized aggregate snapshots.

Hashes bind canonical bytes, not identity, authorship, chronology or signatures.
This is deliberately separate from raw forms, response data and network access.
"""

from __future__ import annotations

import hashlib
import hmac
import html
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import datetime

from .logic import ReplayError

MAX_BUNDLE_BYTES = 512 * 1024
MAX_SNAPSHOTS = 64
MAX_REVIEWS = 256
MIN_CELL_COUNT = 5
MAX_COUNT = 100_000
MAX_CHANGES = 20_000
SECTIONS = ("timeline", "summary", "changes", "warnings", "reviews")
ROLES = ("researcher", "reviewer", "owner", "analyst", "methodologist", "observer")
DECISIONS = ("approve", "request_changes", "comment", "reject")
RISKS = ("critical", "impact", "review")
WARNING_CODES = frozenset(
    (
        "form_id",
        "small_groups",
        "semantics",
        "unavailable",
        "unknown",
        "missing",
        "invalid",
        "unchecked",
        "entered",
        "empty",
    )
)
FLOW = ("kept", "entered", "left", "outside", "unknown")
COUNTS = (
    "eligible",
    "outside",
    "unknown",
    "valid",
    "missing",
    "required_missing",
    "invalid",
    "unchecked",
)
NOTICE = (
    "Local aggregate review only. SHA-256 detects changes relative to a previously "
    "trusted digest; it is not a signature, identity check, timestamp authority, "
    "or verified approval. Aliases and notes are author-provided; do not enter "
    "identifiers, credentials or personal data. Aggregates are not anonymized. "
    "No raw responses, form identifiers, group labels or input hashes are exported."
)
_ALIAS = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,47}\Z", re.ASCII)
_SHA = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
_STAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z", re.ASCII)
_SENSITIVE = re.compile(
    r"@|https?://|\b\d{7,}\b|(?:password|api[_ -]?key|token|secret)\s*[:=]",
    re.IGNORECASE,
)


def _require(condition, message):
    if not condition:
        raise ReplayError(message)


def _dict(value, keys=None):
    _require(type(value) is dict, "Expected a JSON object")
    if keys is not None:
        _require(set(value) == set(keys), "Unexpected or missing object fields")
    return value


def _list(value, limit):
    _require(
        type(value) in (list, tuple) and len(value) <= limit, "Invalid bounded list"
    )
    return list(value)


def _label(value):
    _require(
        type(value) is str
        and _ALIAS.fullmatch(value)
        and not re.search(r"\d{7,}", value),
        "Use a short ASCII pseudonym or version alias",
    )
    return value


def _count(value, limit=MAX_COUNT):
    _require(type(value) is int and 0 <= value <= limit, "Invalid aggregate count")
    return value


def _number(value, *, proportion=False):
    if value is None:
        return None
    _require(type(value) in (int, float), "Invalid aggregate number")
    _require(
        abs(value) <= 2**53 - 1 and math.isfinite(value), "Unsafe aggregate number"
    )
    if proportion:
        _require(0 <= value <= 100, "Proportion outside 0..100")
    return value


def _canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _seal(value):
    return {**value, "sha256": _digest(value)}


def _verify_seal(record):
    claimed = record["sha256"]
    _require(type(claimed) is str and _SHA.fullmatch(claimed), "Invalid SHA-256")
    body = {key: value for key, value in record.items() if key != "sha256"}
    _require(hmac.compare_digest(claimed, _digest(body)), "SHA-256 integrity mismatch")


def _warnings(values):
    values = _list(values, len(WARNING_CODES))
    _require(
        all(type(x) is str and x in WARNING_CODES for x in values),
        "Unknown warning code",
    )
    _require(len(set(values)) == len(values), "Duplicate warning code")
    return sorted(values)


def _side(side, metric, n, *, strict):
    keys = (
        (*COUNTS, "estimate", "bounds")
        if metric == "proportion"
        else (*COUNTS, "estimate")
    )
    if metric == "proportion":
        keys = (*keys, "positive")
    side = _dict(side, keys if strict else None)
    result = {key: _count(side.get(key)) for key in COUNTS}
    _require(
        result["eligible"] + result["outside"] + result["unknown"] == n,
        "Aggregate eligibility does not reconcile",
    )
    _require(
        sum(result[x] for x in ("valid", "missing", "invalid", "unchecked"))
        == result["eligible"],
        "Aggregate outcome counts do not reconcile",
    )
    _require(
        result["required_missing"] <= result["missing"],
        "Required missing count does not reconcile",
    )
    value = _number(side.get("estimate"), proportion=metric == "proportion")
    _require(
        (value is None) == (result["valid"] == 0), "Estimate and valid count disagree"
    )
    result["estimate"] = value
    if metric == "proportion":
        result["positive"] = _count(side.get("positive"))
        _require(result["positive"] <= result["valid"], "Positive count exceeds valid")
        bounds = side.get("bounds")
        if bounds is not None:
            bounds = _list(bounds, 2)
            _require(len(bounds) == 2, "Invalid bounds")
            bounds = [_number(v, proportion=True) for v in bounds]
            _require(None not in bounds and bounds[0] <= bounds[1], "Invalid bounds")
            if value is not None:
                _require(
                    bounds[0] - 1e-10 <= value <= bounds[1] + 1e-10,
                    "Estimate outside bounds",
                )
        _require(
            (bounds is None) == (result["eligible"] == 0),
            "Bounds and eligible count disagree",
        )
        result["bounds"] = bounds
    return result


def _aggregate(value, metric, *, strict=False, warnings=()):
    value = _dict(value, ("n", "before", "after", "delta", "flow") if strict else None)
    n = _count(value.get("n"))
    before = _side(value.get("before"), metric, n, strict=strict)
    after = _side(value.get("after"), metric, n, strict=strict)
    flow_raw = _dict(value.get("flow"), FLOW)
    flow = {key: _count(flow_raw[key]) for key in FLOW}
    _require(sum(flow.values()) == n, "Flow counts do not reconcile")
    # Unknown transitions are a separate bucket, so definite flows are a subset.
    _require(
        flow["kept"] + flow["left"] <= before["eligible"]
        and flow["kept"] + flow["entered"] <= after["eligible"],
        "Flow and eligibility disagree",
    )
    _require(
        flow["kept"] + flow["left"] + flow["unknown"] >= before["eligible"]
        and flow["kept"] + flow["entered"] + flow["unknown"] >= after["eligible"],
        "Flow and eligibility disagree",
    )
    delta = _number(value.get("delta"))
    if delta is not None:
        _require(
            "semantics" not in warnings and "form_id" not in warnings,
            "A blocked comparison cannot expose delta",
        )
        _require(
            before["estimate"] is not None and after["estimate"] is not None,
            "Delta requires estimates",
        )
        _require(
            math.isclose(
                delta,
                after["estimate"] - before["estimate"],
                rel_tol=1e-9,
                abs_tol=1e-9
                + 1e-15 * max(abs(before["estimate"]), abs(after["estimate"])),
            ),
            "Delta disagrees with estimates",
        )
    cells = [n, *flow.values()]
    for side in (before, after):
        cells.extend(side[k] for k in COUNTS)
        if metric == "proportion":
            cells.extend((side["positive"], side["valid"] - side["positive"]))
    suppressed = n < MIN_CELL_COUNT or any(0 < v < MIN_CELL_COUNT for v in cells)
    if suppressed:
        _require(
            not strict, "Small-cell aggregates cannot appear in an imported snapshot"
        )
        return {"status": "suppressed"}
    return {
        "status": "available",
        "n": n,
        "before": before,
        "after": after,
        "delta": delta,
        "flow": flow,
    }


def _snapshot(snapshot):
    snapshot = _dict(
        snapshot,
        (
            "schema",
            "before_label",
            "after_label",
            "metric",
            "summary",
            "warnings",
            "changes",
            "sha256",
        ),
    )
    _require(
        type(snapshot["schema"]) is int and snapshot["schema"] == 1,
        "Unsupported snapshot schema",
    )
    before = _label(snapshot["before_label"])
    after = _label(snapshot["after_label"])
    _require(before != after, "Version aliases must differ")
    metric = snapshot["metric"]
    _require(metric in (None, "mean", "proportion"), "Unsupported metric")
    warnings = _warnings(snapshot["warnings"])
    _require(warnings == snapshot["warnings"], "Warnings must be canonical")
    changes = _dict(snapshot["changes"], RISKS)
    for count in changes.values():
        _count(count, MAX_CHANGES)
    _require(sum(changes.values()) <= MAX_CHANGES, "Too many form changes")
    summary = _dict(snapshot["summary"])
    status = summary.get("status")
    if status == "available":
        _require(metric in ("mean", "proportion"), "An aggregate metric is required")
        _require(
            set(summary) == {"status", "n", "before", "after", "delta", "flow"},
            "Unexpected aggregate fields",
        )
        checked = _aggregate(
            {k: v for k, v in summary.items() if k != "status"},
            metric,
            strict=True,
            warnings=warnings,
        )
        _require(checked == summary, "Aggregate projection differs")
    else:
        _require(
            set(summary) == {"status"} and status in ("suppressed", "not_computed"),
            "Invalid suppressed summary",
        )
        _require(
            (status == "not_computed") == (metric is None),
            "Metric and summary disagree",
        )
    _verify_seal(snapshot)
    return snapshot


def make_snapshot(report, before_label, after_label):
    """Create a minimized aggregate review snapshot; caller provides aliases."""
    report = _dict(report)
    _require(
        type(report.get("schema")) is int and report["schema"] == 1,
        "Unsupported audit schema",
    )
    warnings = _warnings(report.get("warnings"))
    risks = Counter()
    for change in _list(report.get("changes"), MAX_CHANGES):
        change = _dict(change)
        risk = change.get("risk")
        _require(risk in RISKS, "Unsupported change risk")
        risks[risk] += 1
    _require("result" in report, "Audit result field is required")
    result = report["result"]
    if result is None:
        metric, summary = None, {"status": "not_computed"}
    else:
        metric = _dict(report.get("options")).get("metric")
        _require(metric in ("mean", "proportion"), "Unsupported audit metric")
        summary = _aggregate(result, metric, warnings=warnings)
    snapshot = _seal(
        {
            "schema": 1,
            "before_label": _label(before_label),
            "after_label": _label(after_label),
            "metric": metric,
            "summary": summary,
            "warnings": warnings,
            "changes": {risk: risks[risk] for risk in RISKS},
        }
    )
    return _snapshot(snapshot)


def build_timeline(snapshots):
    """Check an explicitly ordered, acyclic, contiguous chain of version aliases."""
    chain = [_snapshot(item) for item in _list(snapshots, MAX_SNAPSHOTS)]
    _require(bool(chain), "A timeline requires at least one snapshot")
    seen = {chain[0]["before_label"]}
    for index, snap in enumerate(chain):
        if index:
            _require(
                chain[index - 1]["after_label"] == snap["before_label"],
                "Timeline aliases are not contiguous",
            )
        _require(snap["after_label"] not in seen, "Repeated version alias in timeline")
        seen.add(snap["after_label"])
    return chain


def _comment(value):
    _require(
        type(value) is str and len(value) <= 500, "Review note exceeds 500 characters"
    )
    _require(
        not any(unicodedata.category(c).startswith("C") and c != "\n" for c in value),
        "Unsafe characters in review note",
    )
    _require(
        not _SENSITIVE.search(value),
        "Do not enter identifiers, links or credentials in review notes",
    )
    return value


def _timestamp(value):
    _require(
        type(value) is str and _STAMP.fullmatch(value),
        "Explicit UTC timestamp required",
    )
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise ReplayError("Invalid UTC timestamp") from exc
    return value


def _review(record, known):
    record = _dict(
        record,
        (
            "schema",
            "snapshot_sha256",
            "reviewer",
            "role",
            "decision",
            "comment",
            "timestamp",
            "sha256",
        ),
    )
    _require(
        type(record["schema"]) is int and record["schema"] == 1,
        "Unsupported review schema",
    )
    _require(
        type(record["snapshot_sha256"]) is str and record["snapshot_sha256"] in known,
        "Review refers to an unknown snapshot",
    )
    _label(record["reviewer"])
    _require(
        record["role"] in ROLES and record["decision"] in DECISIONS,
        "Unsupported review role or decision",
    )
    _timestamp(record["timestamp"])
    _comment(record["comment"])
    _verify_seal(record)
    return record


def create_review(snapshot, *, reviewer, role, decision, comment="", timestamp):
    """Bind an explicitly attributed, unverified human note to a snapshot digest."""
    snapshot = _snapshot(snapshot)
    _require(
        type(role) is str
        and role in ROLES
        and type(decision) is str
        and decision in DECISIONS,
        "Unsupported review role or decision",
    )
    record = _seal(
        {
            "schema": 1,
            "snapshot_sha256": snapshot["sha256"],
            "reviewer": _label(reviewer),
            "role": role,
            "decision": decision,
            "comment": _comment(comment),
            "timestamp": _timestamp(timestamp),
        }
    )
    return _review(record, {snapshot["sha256"]})


def _sections(values):
    values = _list(values, len(SECTIONS))
    _require(
        all(type(item) is str and item in SECTIONS for item in values),
        "Unknown report section",
    )
    _require(
        bool(values) and len(set(values)) == len(values),
        "Report sections must be nonempty and distinct",
    )
    return values


def _bundle(bundle):
    bundle = _dict(
        bundle, ("schema", "kind", "timeline", "reviews", "sections", "sha256")
    )
    _require(
        type(bundle["schema"]) is int
        and bundle["schema"] == 1
        and bundle["kind"] == "surveyreplay-review",
        "Unsupported review bundle",
    )
    timeline = build_timeline(bundle["timeline"])
    known = {snap["sha256"] for snap in timeline}
    records = [
        _review(record, known) for record in _list(bundle["reviews"], MAX_REVIEWS)
    ]
    _require(
        len({record["sha256"] for record in records}) == len(records),
        "Duplicate review record",
    )
    _sections(bundle["sections"])
    _verify_seal(bundle)
    return bundle


def export_bundle(snapshots, reviews=(), sections=SECTIONS):
    """Return closed-schema, deterministic JSON bytes; sections control views, not storage."""
    timeline = build_timeline(snapshots)
    known = {snap["sha256"] for snap in timeline}
    records = [_review(record, known) for record in _list(reviews, MAX_REVIEWS)]
    bundle = _seal(
        {
            "schema": 1,
            "kind": "surveyreplay-review",
            "timeline": timeline,
            "reviews": records,
            "sections": _sections(sections),
        }
    )
    _bundle(bundle)
    payload = _canonical(bundle)
    _require(len(payload) <= MAX_BUNDLE_BYTES, "Review bundle exceeds byte limit")
    return payload


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def _constant(value):
    raise ReplayError("Nonfinite JSON constant")


def import_bundle(payload):
    """Import bounded UTF-8 JSON, exact schema, known snapshot links, and SHA-256."""
    _require(
        type(payload) is bytes and 0 < len(payload) <= MAX_BUNDLE_BYTES,
        "Review bundle exceeds byte limit or is empty",
    )
    try:
        bundle = json.loads(
            payload.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_constant
        )
        return _bundle(bundle)
    except (UnicodeError, RecursionError, ValueError, TypeError, OverflowError) as exc:
        if isinstance(exc, ReplayError):
            raise
        raise ReplayError("Invalid review bundle") from exc


def _view(bundle):
    timeline = bundle["timeline"]
    selected = {}
    for section in bundle["sections"]:
        if section == "timeline":
            selected[section] = [
                {
                    "before_label": s["before_label"],
                    "after_label": s["after_label"],
                    "sha256": s["sha256"],
                }
                for s in timeline
            ]
        elif section == "summary":
            selected[section] = [
                {"snapshot_sha256": s["sha256"], "metric": s["metric"], **s["summary"]}
                for s in timeline
            ]
        elif section == "reviews":
            selected[section] = bundle["reviews"]
        else:
            selected[section] = [
                {"snapshot_sha256": s["sha256"], section: s[section]} for s in timeline
            ]
    return {
        "schema": 1,
        "kind": "surveyreplay-review-view",
        "source_bundle_sha256": bundle["sha256"],
        "notice": NOTICE,
        "sections": selected,
        "section_order": bundle["sections"],
    }


def render_bundle_json(payload):
    """Export only selected sections as a readable JSON view, not an importable bundle."""
    return _canonical(_view(import_bundle(payload)))


def render_bundle_html(payload):
    """Render only selected sections as inert, escaped, self-contained HTML."""
    view = _view(import_bundle(payload))
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">",
        "<title>SurveyReplay · Local review</title><style>html{color:#10233d;background:#eff5fb;font:16px system-ui}main{max-width:850px;margin:auto;padding:1rem}section{background:white;border:1px solid #c6d9ea;border-radius:12px;margin:1rem 0;padding:1rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:0;font:13px monospace}code{overflow-wrap:anywhere}h2{margin-top:0}</style></head><body><main>",
        "<h1>SurveyReplay · Local review report</h1><p>",
        html.escape(view["notice"]),
        "</p>",
        "<p>Bundle SHA-256: <code>",
        html.escape(view["source_bundle_sha256"]),
        "</code></p>",
    ]
    for section in view["section_order"]:
        text = json.dumps(
            view["sections"][section], ensure_ascii=False, indent=2, sort_keys=True
        )
        parts.extend(
            (
                "<section><h2>",
                html.escape(section.title()),
                "</h2><pre>",
                html.escape(text),
                "</pre></section>",
            )
        )
    parts.append("</main></body></html>")
    return "".join(parts).encode("utf-8")
