"""Paired, descriptive replay over fixed historical records."""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter

from . import __version__
from .forms import Form, compare, load_form, read, responses, text_value
from .logic import (
    ReplayError,
    both,
    compile_rule,
    evaluate,
    number,
    refs,
    report_number,
    truth,
)

NUMERIC = {"decimal", "integer", "calculate"}
SUPPORTED = NUMERIC | {
    "text",
    "select_one",
    "select_multiple",
    "date",
    "time",
    "dateTime",
    "begin_group",
    "hidden",
    "start",
    "end",
}
SEMANTIC = {"labels", "choices", "type"}
STATES = ("kept", "entered", "left", "outside", "unknown")


@dataclass
class Outcome:
    visible: bool | None
    status: str
    value: object = None
    required_missing: bool = False


def validated(raw, kind, choices):
    if raw is None or raw == "":
        return "missing", None
    if kind in {"integer", "decimal"}:
        x = number(raw)
        if x is None or (kind == "integer" and x.denominator != 1):
            return "invalid", None
        return "valid", x
    if kind == "select_one" and raw not in choices:
        return "invalid", None
    if kind == "select_multiple":
        codes = str(raw).split()
        if len(codes) != len(set(codes)) or not set(codes) <= set(choices):
            return "invalid", None
    return "valid", raw


class Plan:
    """Compile only the target and its transitive dependencies, including groups."""

    def __init__(self, form: Form, target: str):
        self.target = target
        self.nodes = {}
        deps = {}
        todo = [target]
        while todo:
            name = todo.pop()
            if name in deps:
                continue
            if name not in form.fields:
                raise ReplayError(f"Missing field or rule reference: {name}")
            item = form.fields[name]
            kind = item["type"].split()[0]
            parent = item["group"].split("/")[-1]
            if (
                kind not in SUPPORTED
                or item["choice_filter"]
                or (
                    kind not in {"select_one", "select_multiple"}
                    and item["type"] != kind
                )
            ):
                raise ReplayError(
                    f"{name}: unsupported field type or dynamic choice filter"
                )
            if kind == "calculate" and not item["calculation"]:
                raise ReplayError(f"{name}: empty calculation")
            rules = {}
            dependencies = {parent} if parent else set()
            for key in ("relevant", "required", "constraint", "calculation"):
                try:
                    tree = compile_rule(
                        item[key], default=key in {"constraint", "relevant"}
                    )
                except ReplayError as exc:
                    raise ReplayError(f"{name}.{key}: {exc}") from exc
                names = refs(tree)
                if "." in names and key != "constraint":
                    raise ReplayError(f"{name}: use dot only in constraints")
                names.discard(".")
                if key == "constraint":
                    names.discard(name)
                dependencies.update(names)
                rules[key] = tree
            self.nodes[name] = (item, kind, parent, rules)
            deps[name] = dependencies
            todo.extend(sorted(dependencies))
        try:
            self.order = list(TopologicalSorter(deps).static_order())
        except CycleError as exc:
            raise ReplayError("Cyclic rule or group dependency") from exc

    def run(self, row, historical=None):
        env = {}
        outcomes = {}
        for name in self.order:
            item, kind, parent, rules = self.nodes[name]
            parent_visible = outcomes[parent].visible if parent else True
            visible = both(parent_visible, truth(evaluate(rules["relevant"], env)))
            if visible is not True:
                status = "outside" if visible is False else "unknown"
                result = Outcome(visible, status)
            elif kind == "begin_group":
                result = Outcome(True, "valid", True)
            else:
                if item["calculation"]:
                    raw = evaluate(rules["calculation"], env)
                elif historical is not None and (
                    name not in historical or historical[name].visible is not True
                ):
                    raw = None
                else:
                    raw = row.get(name)
                status, value = validated(raw, kind, item["choices"])
                if status == "valid":
                    ok = truth(
                        evaluate(rules["constraint"], {**env, name: value}, value)
                    )
                    if ok is not True:
                        status, value = (
                            ("invalid" if ok is False else "unchecked"),
                            None,
                        )
                required = (
                    status == "missing"
                    and truth(evaluate(rules["required"], env)) is True
                )
                result = Outcome(True, status, value, required)
            outcomes[name] = result
            env[name] = result.value
        return outcomes


@dataclass
class Summary:
    counts: Counter = field(default_factory=Counter)
    eligible_weight: Fraction = Fraction(0)
    weight: Fraction = Fraction(0)
    total: Fraction = Fraction(0)

    def add(self, result, weight, positive, kind):
        if result.visible is not True:
            self.counts[result.status] += 1
            return
        self.counts["eligible"] += 1
        self.eligible_weight += weight
        if number(self.eligible_weight) is None:
            raise ReplayError("Numeric range limit in eligible weight")
        self.counts["required_missing"] += int(result.required_missing)
        if result.status != "valid":
            self.counts[result.status] += 1
            return
        if positive is None:
            value = number(result.value)
            if value is None:
                self.counts["invalid"] += 1
                return
        else:
            raw = result.value
            if kind == "select_multiple":
                value = int(positive in str(raw).split())
            elif kind in {"integer", "decimal"} or (
                kind == "calculate"
                and isinstance(raw, (int, float, Fraction))
                and not isinstance(raw, bool)
            ):
                code = number(positive)
                if code is None:
                    raise ReplayError(
                        "Numeric calculated outcome needs a valid numeric positive code"
                    )
                value = int(code == raw)
            else:
                value = int(str(raw) == positive)
            self.counts["positive"] += value
        self.counts["valid"] += 1
        self.weight += weight
        self.total += weight * value
        if any(
            number(v) is None for v in (self.total, self.weight, self.eligible_weight)
        ):
            raise ReplayError("Numeric range limit in weighted outcome")

    def estimate(self, binary):
        return (
            (self.total / self.weight) * (100 if binary else 1) if self.weight else None
        )

    def finish(self, binary):
        keys = [
            "eligible",
            "outside",
            "unknown",
            "valid",
            "missing",
            "required_missing",
            "invalid",
            "unchecked",
        ] + (["positive"] if binary else [])
        output = {key: self.counts[key] for key in keys}
        output["weight_eligible"] = report_number(self.eligible_weight)
        output["weight_valid"] = report_number(self.weight)
        output["weighted_sum"] = report_number(self.total)
        estimate = self.estimate(binary)
        output["estimate"] = report_number(estimate) if estimate is not None else None
        if binary and self.eligible_weight:
            low = self.total / self.eligible_weight
            high = low + (1 - self.weight / self.eligible_weight)
            output["bounds"] = [
                report_number(low * 100),
                report_number(min(Fraction(1), high) * 100),
            ]
        return output


@dataclass
class Paired:
    before: Summary = field(default_factory=Summary)
    after: Summary = field(default_factory=Summary)
    flow: Counter = field(default_factory=Counter)

    def add(self, a, b, weight, positive, kinds):
        if None in (a.visible, b.visible):
            key = "unknown"
        elif a.visible:
            key = "kept" if b.visible else "left"
        else:
            key = "entered" if b.visible else "outside"
        self.flow[key] += 1
        self.before.add(a, weight, positive, kinds[0])
        self.after.add(b, weight, positive, kinds[1])

    def finish(self, binary, blocked):
        a = self.before.finish(binary)
        b = self.after.finish(binary)
        delta = None
        if not blocked and a["estimate"] is not None and b["estimate"] is not None:
            # Subtract the underlying exact estimates before JSON conversion.
            delta = report_number(
                self.after.estimate(binary) - self.before.estimate(binary)
            )
        return {
            "n": self.flow.total(),
            "before": a,
            "after": b,
            "delta": delta,
            "flow": {key: self.flow[key] for key in STATES},
        }


def _columns(form, headers):
    """Resolve flat names, Kobo paths and Central's group-name convention."""
    mapping = {}
    for name, item in form.fields.items():
        paths = {name}
        if item["group"]:
            full = item["group"] + "/" + name
            paths.update({full, full.replace("/", "-"), full.replace("/", ".")})
        present = paths & headers
        if len(present) > 1:
            raise ReplayError(f"{name}: ambiguous columns in data")
        if present:
            mapping[name] = present.pop()
    if len(set(mapping.values())) != len(mapping):
        raise ReplayError("A column matches multiple fields")
    return mapping


def audit(
    before,
    after,
    data=None,
    *,
    target=None,
    positive=None,
    weight=None,
    group=None,
    min_group_size=None,
):
    """Return a serializable, aggregate-only form comparison or indicator report.

    Inputs are byte strings or paths. Omitting positive requests a numeric mean.
    Group labels are disclosed only when the caller opts into a breakdown.
    """
    for name, option in (("target", target), ("weight", weight), ("group", group)):
        if option is not None and (not isinstance(option, str) or not option.strip()):
            raise ReplayError(f"{name} must be a nonempty column or field name")
    inputs = {"before": read(before), "after": read(after)}
    a, b = load_form(inputs["before"]), load_form(inputs["after"])
    changes = compare(a, b)
    info = {
        "schema": 1,
        "version": __version__,
        "changes": changes,
        "forms": [
            {"id": f.id, "version": f.version, "fields": len(f.fields)} for f in (a, b)
        ],
        "warnings": [],
        "blocked_by": [],
        "groups": [],
        "result": None,
    }
    mismatch = bool(a.id and b.id and a.id != b.id)
    if mismatch:
        info["warnings"].append("form_id")
    if min_group_size is not None and (
        not group
        or type(min_group_size) is not int
        or not 2 <= min_group_size <= 100_000
    ):
        raise ReplayError(
            "Minimum group size requires a group and an integer in 2..100000"
        )
    if data is not None:
        inputs["data"] = read(data)
    info["sha256"] = {k: hashlib.sha256(v).hexdigest() for k, v in inputs.items()}
    if data is None:
        if any(
            v is not None for v in (target, positive, weight, group, min_group_size)
        ):
            raise ReplayError("Replay options need response data")
        return info
    if not target or any(target not in f.fields for f in (a, b)):
        raise ReplayError("Supply an indicator field present in both forms")
    old, new = Plan(a, target), Plan(b, target)
    # Old visibility for *all* new dependencies is needed to avoid reviving
    # stale answers that were originally hidden. Newly added fields stay unknown.
    extra = []
    covered = set(old.nodes)
    for dep in new.order:
        if dep in a.fields and dep not in covered:
            plan = Plan(a, dep)
            extra.append(plan)
            covered.update(plan.nodes)
    kinds = [plan.nodes[target][1] for plan in (old, new)]
    if "begin_group" in kinds:
        raise ReplayError("Cannot measure a group header")
    if positive is None and not set(kinds) <= NUMERIC:
        raise ReplayError(
            "Supply the positive response code or choose a numeric indicator"
        )
    if positive is not None:
        positive = text_value(str(positive))
        if not positive:
            raise ReplayError("Empty positive code")
        for form, kind in zip((a, b), kinds):
            choices = form.fields[target]["choices"]
            if choices and positive not in choices:
                raise ReplayError("Positive code must exist in both forms")
            if kind in {"integer", "decimal"}:
                code = number(positive)
                if code is None or (kind == "integer" and code.denominator != 1):
                    raise ReplayError(
                        "Numeric outcome needs a valid numeric positive code"
                    )
    binary = positive is not None
    info["options"] = {
        "target": target,
        "positive": positive,
        "weight": weight,
        "group": group,
        "metric": "proportion" if binary else "mean",
    }
    if min_group_size is not None:
        info["options"]["min_group_size"] = min_group_size
    info["numeric_policy"] = "bounded_exact_rational_then_json_number"
    deps = set(old.nodes) | set(new.nodes) | covered
    info["blocked_by"] = sorted(
        {c["field"] for c in changes if c["field"] in deps and c["change"] in SEMANTIC}
    )
    rows = responses(inputs["data"])
    planned_nodes = (
        len(old.nodes) + len(new.nodes) + sum(len(plan.nodes) for plan in extra)
    )
    if len(rows) * planned_nodes > 10_000_000:
        raise ReplayError(
            "Replay exceeds the row-by-rule work budget; narrow the input"
        )
    headers = set(rows[0])
    mapping = _columns(a, headers)
    if target not in mapping and not a.fields[target]["calculation"]:
        raise ReplayError("No historical response column for the indicator")
    if any(v and v not in headers for v in (weight, group)):
        raise ReplayError("Weight or group column missing")
    missing_fields = sorted(
        name
        for name in deps
        if name not in mapping
        and not all(
            f.fields[name]["calculation"] or f.fields[name]["type"] == "begin_group"
            for f in (a, b)
            if name in f.fields
        )
    )
    info["unavailable"] = missing_fields
    totals = Paired()
    groups = {}
    for i, record in enumerate(rows, 2):
        w = number(record[weight]) if weight else Fraction(1)
        if w is None or w <= 0 or w > 10**100:
            raise ReplayError(f"Response row {i}: weight must be finite in (0, 1e100]")
        row = {k: record[v] for k, v in mapping.items() if k in deps}
        original = old.run(row)
        for plan in extra:
            original.update(plan.run(row))
        simulated = new.run(row, original)
        pair = (original[target], simulated[target], w, positive, kinds)
        totals.add(*pair)
        if group:
            label = record[group] or None
            if label not in groups:
                if len(groups) >= 50:
                    raise ReplayError(
                        "More than 50 groups. Use a low-cardinality category"
                    )
                groups[label] = Paired()
            groups[label].add(*pair)
    blocked = mismatch or bool(info["blocked_by"])
    info["result"] = totals.finish(binary, blocked)

    # Suppress the entire breakdown if a group has a small denominator or
    # nonzero outcome cell; partial suppression can reveal values by subtraction.
    def small(summary):
        counts = [summary.flow.total(), *(n for n in summary.flow.values() if n)]
        for side in (summary.before, summary.after):
            counts.extend(side.counts[key] for key in ("eligible", "valid"))
            counts.extend(
                side.counts[key]
                for key in (
                    "missing",
                    "required_missing",
                    "invalid",
                    "unchecked",
                    "unknown",
                    "outside",
                )
                if side.counts[key]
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
        return any(n < min_group_size for n in counts)

    if min_group_size is not None and any(
        small(summary) for summary in groups.values()
    ):
        info["warnings"].append("small_groups")
    else:
        info["groups"] = [
            {"label": label, **summary.finish(binary, blocked)}
            for label, summary in groups.items()
        ]
    if info["blocked_by"]:
        info["warnings"].append("semantics")
    if missing_fields:
        info["warnings"].append("unavailable")
    for key in ("unknown", "missing", "invalid", "unchecked"):
        if any(info["result"][v][key] for v in ("before", "after")):
            info["warnings"].append(key)
    if info["result"]["flow"]["entered"]:
        info["warnings"].append("entered")
    if any(info["result"][v]["estimate"] is None for v in ("before", "after")):
        info["warnings"].append("empty")
    return info
