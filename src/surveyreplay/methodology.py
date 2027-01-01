"""Additive, bounded scientific checks for retrospective survey innovation.

No network operations, no raw records in output. The historical record always
belongs to the first form in multi-version replay; later versions are scenarios,
not observations. See docs/methodology.md for scope and limitations.
"""

from __future__ import annotations

import hashlib
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter
from itertools import combinations

from . import __version__
from .engine import NUMERIC, SEMANTIC, SUPPORTED, Paired, Plan, _columns
from .forms import compare, load_form, read, responses, text_value
from .logic import ReplayError, compile_rule, number, refs

RULES = ("relevant", "required", "constraint", "calculation")
SELECT = {"select_one", "select_multiple"}
MAX_VERSIONS = 8
MAX_WORK = 10_000_000
MAX_FORM_BYTES = 32 * 1024**2


def _digest(blob):
    return hashlib.sha256(blob).hexdigest()


def _tree_nodes(tree):
    stack = [tree]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(x for x in node[1:] if isinstance(x, tuple))


def validate_logic(source):
    """Inspect all form fields, including those not needed by one indicator.

    Structural failures return a diagnostic rather than an exception. Findings
    expose schema field names and rule names, never literal rule/label text.
    This is a conservative static review, not a full ODK runtime validator.
    """
    issues = []
    dependencies = {}
    fingerprint = None

    def add(code, severity, field=None, rule=None, related=None):
        issue = {"code": code, "severity": severity}
        if field is not None:
            issue["field"] = field
        if rule is not None:
            issue["rule"] = rule
        if related:
            issue["related_fields"] = sorted(related)
        issues.append(issue)

    try:
        if isinstance(source, dict):
            form = load_form(source)
        else:
            blob = read(source)
            fingerprint = _digest(blob)
            form = load_form(blob)
    except ReplayError as exc:
        code = (
            "repeat_requires_explicit_unit"
            if str(exc).startswith("Repeats require")
            else "invalid_form"
        )
        add(code, "unsupported" if code.startswith("repeat") else "error")
        return {
            "schema": 1,
            "version": __version__,
            "form_sha256": fingerprint,
            "status": "blocked",
            "field_count": None,
            "dependencies": {},
            "issues": issues,
            "full_xpath": False,
        }

    for name, field in form.fields.items():
        kind = field["type"].split()[0]
        parent = field["group"].split("/")[-1]
        deps = {parent} if parent else set()
        if kind not in SUPPORTED or (kind not in SELECT and field["type"] != kind):
            add("unsupported_field_type", "unsupported", name)
        if field["choice_filter"]:
            add("dynamic_choice_filter", "unsupported", name, "choice_filter")
        if kind == "calculate" and not field["calculation"]:
            add("missing_calculation", "error", name, "calculation")
        for rule in RULES:
            try:
                tree = compile_rule(
                    field[rule], default=rule in {"constraint", "relevant"}
                )
            except ReplayError as exc:
                code = (
                    "invalid_rule"
                    if str(exc).startswith(("Expected ", "Invalid numeric literal"))
                    else "unsupported_rule"
                )
                add(
                    code,
                    "error" if code == "invalid_rule" else "unsupported",
                    name,
                    rule,
                )
                continue
            if rule != "calculation" and (
                (tree[0] == "value" and isinstance(tree[1], str))
                or (
                    tree[0] == "ref"
                    and tree[1] in form.fields
                    and form.fields[tree[1]]["type"].split()[0] in {"text", *SELECT}
                )
            ):
                add("implicit_text_truth", "review", name, rule)
            names = refs(tree)
            if "." in names and rule != "constraint":
                add("dot_outside_constraint", "error", name, rule)
            names.discard(".")
            if rule == "constraint":
                names.discard(name)
            missing = names - form.fields.keys()
            if missing:
                add("unknown_reference", "error", name, rule, missing)
            deps.update(names)
            for node in _tree_nodes(tree):
                op = node[0]
                if op not in {"selected", "count-selected"}:
                    continue
                arg = node[1]
                if arg[0] != "ref":
                    # Existing grammar permits string expressions, but only a
                    # direct choice field can establish known choice semantics.
                    add("choice_expression_unverified", "review", name, rule)
                    continue
                reference = name if arg[1] == "." else arg[1]
                if reference not in form.fields:
                    continue
                other = form.fields[reference]
                if other["type"].split()[0] not in SELECT:
                    add("choice_operand_not_select", "review", name, rule, {reference})
                elif op == "selected" and node[2][0] == "value":
                    code = node[2][1]
                    if not isinstance(code, str) or code not in other["choices"]:
                        add("unknown_choice_literal", "error", name, rule, {reference})
        dependencies[name] = sorted(deps)

    # TopologicalSorter detects cycles without recursive expansion. A single
    # reported cycle is a witness, not an exhaustive list of every cycle.
    known_graph = {
        n: [v for v in deps if v in form.fields] for n, deps in dependencies.items()
    }
    try:
        list(TopologicalSorter(known_graph).static_order())
    except CycleError as exc:
        add("cyclic_dependencies", "error", related=set(exc.args[1]))
    status = (
        "blocked"
        if any(x["severity"] in {"error", "unsupported"} for x in issues)
        else "review"
        if issues
        else "supported_subset"
    )
    return {
        "schema": 1,
        "version": __version__,
        "form_sha256": fingerprint,
        "status": status,
        "field_count": len(form.fields),
        "dependencies": dependencies,
        "issues": issues,
        "full_xpath": False,
    }


def _small(pair, threshold, binary):
    # Whole cross-version breakdown is withheld if ANY nonzero component or
    # denominator is small; partial release could expose it by subtraction.
    counts = [pair.flow.total(), *(n for n in pair.flow.values() if n)]
    for side in (pair.before, pair.after):
        counts.extend(side.counts[k] for k in ("eligible", "valid"))
        counts.extend(
            side.counts[k]
            for k in (
                "missing",
                "required_missing",
                "invalid",
                "unchecked",
                "unknown",
                "outside",
            )
            if side.counts[k]
        )
        if binary:
            counts.extend(
                n
                for n in (
                    side.counts["positive"],
                    side.counts["valid"] - side.counts["positive"],
                )
                if n
            )
    return any(n < threshold for n in counts)


def compare_versions(
    forms, data, *, target, positive=None, weight=None, group=None, min_group_size=5
):
    """Replay 3–8 caller-ordered versions over ONE original historical dataset.

    Every version is evaluated independently against earliest-form historical
    visibility, never treated as a newly observed wave. Pairwise differences
    are exact-rational prior to JSON conversion, with per-pair provenance
    and conservative identity/semantic/unavailable-data gates.
    """
    if not isinstance(forms, (list, tuple)) or not 3 <= len(forms) <= MAX_VERSIONS:
        raise ReplayError("Supply 3 to 8 forms in historical-to-scenario order")
    for key, value in (("target", target), ("weight", weight), ("group", group)):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ReplayError(f"{key} must be a nonempty column or field name")
    if not target:
        raise ReplayError("Supply a target indicator")
    if type(min_group_size) is not int or not 5 <= min_group_size <= 100_000:
        raise ReplayError("Multi-version group threshold must be an integer 5..100000")
    blobs = []
    total_bytes = 0
    for source in forms:
        blob = read(source)
        total_bytes += len(blob)
        if total_bytes > MAX_FORM_BYTES:
            raise ReplayError("Combined form input exceeds 32 MiB")
        blobs.append(blob)
    fingerprints = [_digest(x) for x in blobs]
    if len(set(fingerprints)) != len(blobs):
        raise ReplayError("Supply distinct form versions")
    parsed = [load_form(x) for x in blobs]
    if any(target not in f.fields for f in parsed):
        raise ReplayError("Target must exist in every version")
    plans = [Plan(f, target) for f in parsed]
    kinds = [p.nodes[target][1] for p in plans]
    if "begin_group" in kinds:
        raise ReplayError("Cannot measure a group header")
    if positive is None and not set(kinds) <= NUMERIC:
        raise ReplayError(
            "Supply a positive response code or choose a numeric indicator"
        )
    if positive is not None:
        positive = text_value(str(positive))
        if not positive:
            raise ReplayError("Empty positive code")
        for f, kind in zip(parsed, kinds):
            choices = f.fields[target]["choices"]
            if choices and positive not in choices:
                raise ReplayError("Positive code must exist in every version")
            if kind in {"integer", "decimal"}:
                code = number(positive)
                if code is None or (kind == "integer" and code.denominator != 1):
                    raise ReplayError(
                        "Numeric outcome needs a valid numeric positive code"
                    )
    binary = positive is not None
    base = parsed[0]
    covered = set(plans[0].nodes)
    extra = []
    # Determine true historical visibility for all dependencies in later plans.
    for name in sorted(set().union(*(p.nodes.keys() for p in plans))):
        if name in base.fields and name not in covered:
            p = Plan(base, name)
            extra.append(p)
            covered.update(p.nodes)
    deps = covered | set().union(*(p.nodes.keys() for p in plans))
    for i, blob in enumerate(blobs):
        relevant = covered if i == 0 else set(plans[i].nodes)
        check = validate_logic(blob)
        if any(
            issue.get("field") in relevant
            or (
                issue["code"] == "cyclic_dependencies"
                and set(issue.get("related_fields", ())) & relevant
            )
            for issue in check["issues"]
        ):
            raise ReplayError(
                "Multi-version replay has invalid or ambiguous indicator rule semantics; run validate_logic"
            )
    raw = read(data)
    rows = responses(raw)
    pairs = list(combinations(range(len(forms)), 2))
    planned = sum(len(p.nodes) for p in plans + extra) + len(pairs) * 2
    if len(rows) * planned > MAX_WORK:
        raise ReplayError("Multi-version replay exceeds row-by-rule/pair work budget")
    headers = set(rows[0])
    mapping = _columns(base, headers)
    if target not in mapping and not base.fields[target]["calculation"]:
        raise ReplayError("No historical response column for the indicator")
    if any(v and v not in headers for v in (weight, group)):
        raise ReplayError("Weight or group column missing")
    if group and group == weight:
        raise ReplayError("Group and weight must be distinct columns")

    # Baseline-to-scenario changes are also reviewed for later pair deltas.
    # New intermediates may change an indicator meaning even if two scenarios
    # agree with one another; the historic records cannot establish equivalence.
    semantic = []
    historical_missing = {
        n
        for n in covered
        if n not in mapping
        and not base.fields[n]["calculation"]
        and base.fields[n]["type"] != "begin_group"
    }
    unavailable = []
    for f, p in zip(parsed, plans):
        relevant = set(p.nodes) | covered
        semantic.append(
            sorted(
                {
                    c["field"]
                    for c in compare(base, f)
                    if c["field"] in relevant and c["change"] in SEMANTIC
                }
            )
        )
        unavailable.append(
            sorted(
                n
                for n in p.nodes
                if n not in mapping
                and not f.fields[n]["calculation"]
                and f.fields[n]["type"] != "begin_group"
            )
        )
    totals = [Paired() for _ in pairs]
    groups = {}
    for row_id, record in enumerate(rows, 2):
        w = number(record[weight]) if weight else Fraction(1)
        if w is None or w <= 0 or w > 10**100:
            raise ReplayError(
                f"Response row {row_id}: weight must be finite in (0, 1e100]"
            )
        row = {k: record[v] for k, v in mapping.items() if k in deps}
        original = plans[0].run(row)
        for p in extra:
            original.update(p.run(row))
        outcomes = [
            original[target],
            *(p.run(row, original)[target] for p in plans[1:]),
        ]
        subgroup = None
        if group:
            label = record[group] or None
            if label not in groups:
                if len(groups) >= 50:
                    raise ReplayError(
                        "More than 50 groups. Use a low-cardinality category"
                    )
                groups[label] = [Paired() for _ in pairs]
            subgroup = groups[label]
        for pos, (i, j) in enumerate(pairs):
            args = (outcomes[i], outcomes[j], w, positive, (kinds[i], kinds[j]))
            totals[pos].add(*args)
            if subgroup is not None:
                subgroup[pos].add(*args)
    suppress = bool(
        group
        and any(
            _small(p, min_group_size, binary)
            for group_pairs in groups.values()
            for p in group_pairs
        )
    )
    reports = []
    data_digest = _digest(raw)
    for pos, (i, j) in enumerate(pairs):
        reasons = []
        if any(not parsed[k].id for k in (0, i, j)):
            reasons.append("form_identity_unverified")
        elif any(parsed[k].id != base.id for k in (i, j)):
            reasons.append("form_identity_mismatch")
        relevant = set(plans[i].nodes) | set(plans[j].nodes) | covered
        blocked_fields = sorted(
            set(semantic[i])
            | set(semantic[j])
            | {
                c["field"]
                for c in compare(parsed[i], parsed[j])
                if c["field"] in relevant and c["change"] in SEMANTIC
            }
        )
        if blocked_fields:
            reasons.append("semantic_change")
        missing = sorted(set(unavailable[i]) | set(unavailable[j]) | historical_missing)
        if missing:
            reasons.append("unavailable_fields")
        measured = totals[pos].finish(binary, bool(reasons))
        if (
            measured["before"]["estimate"] is None
            or measured["after"]["estimate"] is None
        ):
            reasons.append("undefined_estimate")
        reports.append(
            {
                "before_index": i,
                "after_index": j,
                "sha256": {
                    "historical_form": fingerprints[0],
                    "before": fingerprints[i],
                    "after": fingerprints[j],
                    "data": data_digest,
                },
                "comparability": {
                    "status": "blocked" if reasons else "comparable_subset",
                    "reasons": reasons,
                    "blocked_fields": blocked_fields,
                    "unavailable_fields": missing,
                },
                "result": measured,
                "groups": []
                if suppress
                else [
                    {"label": label, **results[pos].finish(binary, bool(reasons))}
                    for label, results in groups.items()
                ],
            }
        )
    return {
        "schema": 1,
        "version": __version__,
        "analysis": "historical_baseline_replay",
        "form_sha256": fingerprints,
        "data_sha256": data_digest,
        "historical_form_index": 0,
        "pairwise": reports,
        "metric": "proportion" if binary else "mean",
        "options": {
            "target": target,
            "positive": positive,
            "weight": weight,
            "group": group,
            "min_group_size": min_group_size,
        },
        "privacy": {
            "group_requested": bool(group),
            "minimum_cell_count": min_group_size,
            "groups_suppressed": suppress,
            "raw_records_included": False,
        },
        "numeric_policy": "bounded_exact_rational_then_json_number",
    }


def validate_repeat_units(
    parents, children, *, parent_key, child_parent_key, child_key
):
    """Audit normalized one-level child units, NOT execute nested repeat XPath.

    Explicit parent/child correspondence and uniqueness are required. Child
    identifiers need only be unique within one parent. Reports are aggregate
    and intentionally do not disclose identifiers or records.
    """
    for key in (parent_key, child_parent_key, child_key):
        if not isinstance(key, str) or not key.strip():
            raise ReplayError("Repeat unit key columns must be nonempty names")
    if child_parent_key == child_key:
        raise ReplayError("Child parent and child identifiers must be distinct columns")
    parent_blob, child_blob = read(parents), read(children)
    p_rows, c_rows = responses(parent_blob), responses(child_blob)
    if (
        parent_key not in p_rows[0]
        or not {child_parent_key, child_key} <= c_rows[0].keys()
    ):
        raise ReplayError("Explicit repeat unit key column missing")
    parent_ids = set()
    for row in p_rows:
        key = row[parent_key]
        if not key or key in parent_ids:
            raise ReplayError("Missing or duplicate parent identifier")
        parent_ids.add(key)
    child_ids = set()
    represented = set()
    for row in c_rows:
        parent_id, child_id = row[child_parent_key], row[child_key]
        if not parent_id or not child_id:
            raise ReplayError("Missing child unit identifier")
        if parent_id not in parent_ids:
            raise ReplayError("Orphan child unit")
        key = (parent_id, child_id)
        if key in child_ids:
            raise ReplayError("Duplicate child identifier within parent")
        child_ids.add(key)
        represented.add(parent_id)
    return {
        "schema": 1,
        "version": __version__,
        "unit": "normalized_one_level_child",
        "parent_count": len(parent_ids),
        "child_count": len(child_ids),
        "parents_with_children": len(represented),
        "parents_without_children": len(parent_ids - represented),
        "sha256": {"parents": _digest(parent_blob), "children": _digest(child_blob)},
        "nested_xpath_supported": False,
        "replay_performed": False,
    }


def compare_repeat_versions(
    forms,
    parents,
    children,
    *,
    parent_key,
    child_parent_key,
    child_key,
    target,
    positive=None,
    child_weight=None,
    child_group=None,
    min_group_size=5,
):
    """Perform a child-unit replay of normalized one-level repeat exports.

    Parent records are used for key validation only; no implicit join or
    parent-weight inheritance occurs. Each child row is one eligible analysis
    unit. Caller-supplied flat child form versions must describe that same
    normalized unit; nested repeats and XPath repeat traversal remain rejected.
    """
    for key in (
        parent_key,
        child_parent_key,
        child_key,
        target,
        child_weight,
        child_group,
    ):
        if key is not None and (not isinstance(key, str) or not key.strip()):
            raise ReplayError(
                "Repeat unit and analysis option columns must be nonempty names"
            )
    identity_columns = {child_parent_key, child_key}
    if {target, child_weight, child_group} & identity_columns:
        raise ReplayError(
            "Do not use repeat identity columns as indicators, weights or groups"
        )
    # Read each source once. The validation and replay share exactly these
    # bytes, even if the caller supplied a mutable file path.
    parents, children = read(parents), read(children)
    integrity = validate_repeat_units(
        parents,
        children,
        parent_key=parent_key,
        child_parent_key=child_parent_key,
        child_key=child_key,
    )
    report = compare_versions(
        forms,
        children,
        target=target,
        positive=positive,
        weight=child_weight,
        group=child_group,
        min_group_size=min_group_size,
    )
    return {
        "schema": 1,
        "version": __version__,
        "analysis": "normalized_child_unit_replay",
        "unit": "child",
        "parent_data_joined": False,
        "parent_weights_inherited": False,
        "integrity": integrity,
        "replay": report,
    }
