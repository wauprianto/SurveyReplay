"""User-facing commands. Inputs are never overwritten by report export."""

from __future__ import annotations

import argparse
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

from . import ReplayError, __version__, audit, connectors
from .demo import demo, examples
from .forms import read
from .reports import MIME, render


def parser():
    p = argparse.ArgumentParser(
        prog="surveyreplay",
        description="Compare XLSForms and replay historical responses.",
    )
    p.add_argument("--version", action="version", version="%(prog)s " + __version__)
    tasks = p.add_subparsers(dest="command", required=True)
    for cmd, help_text in [
        ("demo", "Replay a synthetic survey"),
        ("diff", "Compare two forms"),
        ("run", "Measure a change on the same records"),
    ]:
        q = tasks.add_parser(cmd, help=help_text)
        if cmd != "demo":
            q.add_argument("before", type=Path)
            q.add_argument("after", type=Path)
        if cmd == "run":
            q.add_argument("data", type=Path)
            q.add_argument("--target", required=True, help="Field name in both forms")
            q.add_argument(
                "--positive", help="Code for a proportion. Omit for a numeric mean"
            )
            q.add_argument("--weight", help="Column of positive analysis weights")
            q.add_argument(
                "--group", help="Column for subgroup estimates. Exposes group labels"
            )
            q.add_argument(
                "--min-group-size",
                type=int,
                help="Withhold all subgroup results when any subgroup cell is too small",
            )
        if cmd == "demo":
            q.add_argument("--weighted", action="store_true")
            q.add_argument("--areas", action="store_true")
        q.add_argument("--lang", choices=["en", "id"], default="en")
        q.add_argument("--format", choices=list(MIME), default="text")
        q.add_argument("-o", "--output", type=Path, help="New file. Required for PDF")
        q.add_argument(
            "--fail-on",
            choices=["critical", "change", "warning"],
            help="Return 1 on matching review conditions",
        )
    tasks.add_parser("examples", help="Write two XLSForms and a CSV").add_argument(
        "directory"
    )
    studio = tasks.add_parser("studio", help="Open a local web workspace")
    studio.add_argument("--port", default=8765, type=int)
    for name in ["kobo", "odk"]:
        q = tasks.add_parser(
            name, help=f"Download a {name.upper()} snapshot over HTTPS"
        )
        q.add_argument("--host", required=True)
        if name == "kobo":
            q.add_argument("--asset", required=True)
            q.add_argument("--export-id", required=True)
        else:
            q.add_argument("--project", required=True)
            q.add_argument("--form", required=True)
            q.add_argument(
                "--form-version",
                help="Get this XLSForm version instead of submissions CSV",
            )
        q.add_argument("-o", "--output", type=Path, required=True)
    # Experimental additive entry points; stable paired flags are unchanged.
    q = tasks.add_parser(
        "validate-logic",
        help="Inspect all-form supported rule diagnostics (experimental)",
    )
    q.add_argument("form", type=Path)
    q.add_argument("--fail-on-blocked", action="store_true")
    q.add_argument("-o", "--output", type=Path)
    for command in ("compare-versions", "repeat-versions"):
        q = tasks.add_parser(
            command,
            help="Replay 3–8 scenario forms against the original records (experimental)",
        )
        q.add_argument("forms", type=Path, nargs="+")
        if command == "compare-versions":
            q.add_argument("--data", required=True, type=Path)
            q.add_argument("--weight")
            q.add_argument("--group")
        else:
            q.add_argument("--parents", required=True, type=Path)
            q.add_argument("--children", required=True, type=Path)
            q.add_argument("--parent-key", required=True)
            q.add_argument("--child-parent-key", required=True)
            q.add_argument("--child-key", required=True)
            q.add_argument("--child-weight")
            q.add_argument("--child-group")
        q.add_argument("--target", required=True)
        q.add_argument("--positive")
        q.add_argument("--min-group-size", type=int, default=5)
        q.add_argument("-o", "--output", type=Path)
    for command in ("design-estimate", "poststratify"):
        q = tasks.add_parser(
            command, help="Explicit design vectors as JSON (experimental)"
        )
        q.add_argument("input", type=Path)
        q.add_argument("-o", "--output", type=Path, required=command == "poststratify")
    q = tasks.add_parser(
        "review-bundle", help="Validate and render a local review bundle (experimental)"
    )
    q.add_argument("input", type=Path)
    q.add_argument("--format", choices=("json", "html"), default="json")
    q.add_argument("-o", "--output", type=Path)
    q = tasks.add_parser(
        "research-bundle", help="Create a fixed, fictional reproducible research ZIP"
    )
    q.add_argument("-o", "--output", type=Path, required=True, help="New ZIP file")
    q = tasks.add_parser(
        "research-verify",
        help="Verify exact synthetic ZIP regeneration without extraction",
    )
    q.add_argument("input", type=Path)
    return p


def _write_payload(payload, output):
    if output:
        output.parent.mkdir(exist_ok=True, parents=True)
        with open(
            output, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)
        ) as stream:
            stream.write(payload)
    else:
        text = payload.decode("utf-8")
        try:
            sys.stdout.write(text)
        except UnicodeEncodeError:
            sys.stdout.buffer.write(payload)


def _json_input(source, required, optional=()):
    # Bounded source, duplicate key rejection, exact decimal parsing. Never
    # echo user records, identifier values or unexpected keys in errors.
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ReplayError("Duplicate JSON key in design input")
            result[key] = value
        return result

    def constant(_value):
        raise ReplayError("Nonfinite JSON constant in design input")

    try:
        obj = json.loads(
            read(source).decode("utf-8-sig"),
            object_pairs_hook=pairs,
            parse_float=Decimal,
            parse_constant=constant,
        )
    except ReplayError:
        raise
    except (UnicodeError, ValueError, RecursionError, ArithmeticError) as exc:
        raise ReplayError("Invalid bounded JSON design input") from exc
    if (
        not isinstance(obj, dict)
        or not set(required) <= obj.keys()
        or not obj.keys() <= set(required) | set(optional)
    ):
        raise ReplayError("Design input does not match the required documented keys")
    return obj


def _innovation(args):
    from . import design, methodology, review

    if args.command == "validate-logic":
        result = methodology.validate_logic(args.form)
        code = int(args.fail_on_blocked and result["status"] == "blocked")
    elif args.command == "compare-versions":
        result = methodology.compare_versions(
            args.forms,
            args.data,
            target=args.target,
            positive=args.positive,
            weight=args.weight,
            group=args.group,
            min_group_size=args.min_group_size,
        )
        code = 0
    elif args.command == "repeat-versions":
        result = methodology.compare_repeat_versions(
            args.forms,
            args.parents,
            args.children,
            parent_key=args.parent_key,
            child_parent_key=args.child_parent_key,
            child_key=args.child_key,
            target=args.target,
            positive=args.positive,
            child_weight=args.child_weight,
            child_group=args.child_group,
            min_group_size=args.min_group_size,
        )
        code = 0
    elif args.command == "design-estimate":
        result = design.estimate(
            **_json_input(
                args.input,
                (
                    "values",
                    "weights",
                    "strata",
                    "psu",
                    "unit_ids",
                    "metric",
                    "design",
                    "weight_type",
                ),
            )
        )
        code = 0
    elif args.command == "poststratify":
        result = design.poststratify(
            **_json_input(
                args.input,
                ("weights", "cells", "unit_ids", "population_totals"),
                ("min_cell_size",),
            )
        )
        code = 0
    elif args.command == "review-bundle":
        payload = (
            review.render_bundle_html
            if args.format == "html"
            else review.render_bundle_json
        )(read(args.input))
        _write_payload(payload, args.output)
        return 0
    else:
        raise ReplayError("Unknown innovation command")
    _write_payload(
        (
            json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        ).encode("utf-8"),
        args.output,
    )
    return code


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command in {"research-bundle", "research-verify"}:
            from .research import research_capsule, verify_research_capsule

            if args.command == "research-bundle":
                _write_payload(research_capsule(), args.output)
            else:
                print(
                    json.dumps(
                        verify_research_capsule(args.input),
                        sort_keys=True,
                        allow_nan=False,
                    )
                )
            return 0
        if args.command in {
            "validate-logic",
            "compare-versions",
            "repeat-versions",
            "design-estimate",
            "poststratify",
            "review-bundle",
        }:
            return _innovation(args)
        if args.command == "studio":
            if not 1 <= args.port <= 65535:
                raise ReplayError("Port must be in 1..65535")
            try:
                import uvicorn

                from .studio import app
            except ImportError as exc:
                raise ReplayError(
                    'Install Studio with pip install ".[studio]"'
                ) from exc
            print(f"http://127.0.0.1:{args.port}/?lang=id", flush=True)
            uvicorn.run(
                app,
                host="127.0.0.1",
                port=args.port,
                access_log=False,
                proxy_headers=False,
            )
            return 0
        if args.command == "examples":
            examples(args.directory)
            return 0
        if args.command == "kobo":
            data = connectors.kobo(args.host, args.asset, args.export_id)
            connectors.save_private(args.output, data)
            return 0
        if args.command == "odk":
            data = connectors.odk(args.host, args.project, args.form, args.form_version)
            connectors.save_private(args.output, data, is_form=bool(args.form_version))
            return 0
        if args.command == "demo":
            result = demo(
                weight="weight" if args.weighted else None,
                group="area" if args.areas else None,
            )
        elif args.command == "diff":
            result = audit(args.before, args.after)
        else:
            result = audit(
                args.before,
                args.after,
                args.data,
                target=args.target,
                positive=args.positive,
                weight=args.weight,
                group=args.group,
                min_group_size=args.min_group_size,
            )
        if args.format == "pdf" and not args.output:
            raise ReplayError("Specify --output report.pdf")
        payload = render(result, args.format, args.lang)
        _write_payload(payload, args.output)
        if args.fail_on == "critical":
            return int(any(c["risk"] == "critical" for c in result["changes"]))
        if args.fail_on == "change":
            return int(bool(result["changes"]))
        if args.fail_on == "warning":
            return int(bool(result["warnings"]))
        return 0
    except (OSError, ValueError) as exc:
        print(f"surveyreplay: {exc}", file=sys.stderr)
        return 2
