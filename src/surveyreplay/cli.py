"""User-facing commands. Inputs are never overwritten by report export."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import ReplayError, __version__, audit, connectors
from .demo import demo, examples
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
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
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
        if args.output:
            args.output.parent.mkdir(exist_ok=True, parents=True)
            with open(
                args.output, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)
            ) as stream:
                stream.write(payload)
        else:
            text = payload.decode()
            try:
                sys.stdout.write(text)
            except UnicodeEncodeError:
                sys.stdout.buffer.write(payload)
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
