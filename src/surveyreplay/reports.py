"""Render the same aggregates for the CLI, Studio, standalone HTML and PDF."""

from __future__ import annotations

import io
import json
from xml.sax.saxutils import escape

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape

from .i18n import language
from .logic import ReplayError

ENV = Environment(
    loader=PackageLoader("surveyreplay", "web"),
    undefined=StrictUndefined,
    autoescape=select_autoescape(("html", "svg")),
)
MIME = {
    "html": "text/html",
    "json": "application/json",
    "pdf": "application/pdf",
    "text": "text/plain",
}


def show(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def context(report, lang):
    t = language(lang)
    opt = report.get("options", {})
    binary = opt.get("metric") == "proportion"
    result = report["result"]

    def fmt(value, *, signed=False):
        if value is None:
            return "—"
        if 0 < abs(value) < 0.005 or abs(value) > 1e10:
            s = f"{value:.3g}"
        else:
            s = f"{value:,.2f}".rstrip("0").rstrip(".")
        # Do not display a fractional result as an exact integer (especially
        # 0%/100% or an integral change). Preserve the JSON presentation here.
        if (
            isinstance(value, float)
            and not value.is_integer()
            and float(s.replace(",", "")).is_integer()
        ):
            s = str(value)
        if lang == "id":
            s = s.translate(str.maketrans(",.", ".,"))
        return ("+" if signed and value > 0 else "") + s

    def metric(v):
        return fmt(v) + ("%" if v is not None and binary else "")

    warnings = []
    for key in report["warnings"]:
        suffix = {
            "semantics": report["blocked_by"],
            "unavailable": report.get("unavailable", []),
        }.get(key)
        warnings.append(
            t["warn_" + key] + (" · " + ", ".join(suffix) if suffix else "")
        )
    diff = [
        [
            c["field"],
            t["parent" if c["change"] == "group" else c["change"]],
            show(c["before"]),
            show(c["after"]),
            t[c["risk"]],
        ]
        for c in report["changes"]
    ]
    quality, groups, settings, bands = [], [], [], []
    if result:
        settings = [t[opt["metric"]], opt["target"]]
        if report.get("synthetic"):
            settings.insert(0, t["synthetic"])
        for key in ("positive", "weight", "group"):
            if opt[key] is not None:
                settings.append(f"{t[key]} = {opt[key]}")
        for key in (
            "eligible",
            "valid",
            "positive",
            "missing",
            "required_missing",
            "invalid",
            "unchecked",
            "outside",
            "unknown",
            "weight_eligible",
            "weight_valid",
            "weighted_sum",
            "bounds",
        ):
            if key.startswith("weight") and not opt["weight"]:
                continue
            if key not in result["before"] and key not in result["after"]:
                continue
            cells = [t["hits" if key == "positive" else key]]
            for side in ("before", "after"):
                v = result[side].get(key)
                cells.append(
                    " – ".join(map(metric, v)) if isinstance(v, list) else fmt(v)
                )
            quality.append(cells)
        for g in report["groups"]:
            groups.append(
                [
                    g["label"] or t["missing_label"],
                    fmt(g["n"]),
                    metric(g["before"]["estimate"]),
                    metric(g["after"]["estimate"]),
                    fmt(g["delta"], signed=True),
                ]
            )
        start = 0
        parts = [(k, n) for k, n in result["flow"].items() if n]
        for i, (key, count) in enumerate(parts):
            h = count * 88 / result["n"]
            y1 = 7 + start
            y2 = y1 + (i - (len(parts) - 1) / 2) * 10
            path = (
                f"M 2 {y1} C 190 {y1} 190 {y2} 378 {y2} v {h} "
                f"C 190 {y2 + h} 190 {y1 + h} 2 {y1 + h} Z"
            )
            bands.append(
                {"key": key, "count": fmt(count), "path": path, "y": y2, "height": h}
            )
            start += h
    return {
        "t": t,
        "lang": lang,
        "report": report,
        "r": result,
        "binary": binary,
        "metric": metric,
        "opt": opt,
        "fmt": fmt,
        "warnings": warnings,
        "diff": diff,
        "quality": quality,
        "groups": groups,
        "settings": " · ".join(settings),
        "bands": bands,
        "units": t["points" if binary else "unit"],
        "dh": [t[k] for k in ("field", "attribute", "before", "after", "risk")],
        "qh": [t[k] for k in ("field", "before", "after")],
        "gh": [t["group"], "n", t["before"], t["after"], "Δ"],
    }


def html(report, lang="en", template="standalone.html", **extra):
    return ENV.get_template(template).render(**context(report, lang), **extra)


def plain(report, lang="en"):
    c = context(report, lang)
    t, r, fmt = c["t"], c["r"], c["fmt"]
    lines = [f"SurveyReplay {report['version']} · {t['report']}"]
    if r:
        lines.append(c["settings"])
        for key in ("before", "after"):
            lines.append(
                f"{t[key]}  {c['metric'](r[key]['estimate'])}  "
                f"({r[key]['valid']}/{r[key]['eligible']} {t['observed']})"
            )
        lines.append(f"{t['difference']}  {fmt(r['delta'], signed=True)} {c['units']}")
        lines.extend(f"{t[k]}  {v}" for k, v in r["flow"].items())
        lines.extend(" | ".join(row) for row in c["quality"])
        if c["groups"]:
            lines.extend(" | ".join(row) for row in [c["gh"], *c["groups"]])
    lines.extend("! " + note for note in c["warnings"])
    lines.append(f"{t['changed']}  {len(c['diff'])}")
    lines.extend(" | ".join(row) for row in c["diff"])
    if r:
        lines.append(t["method"])
    return "\n".join(lines) + "\n"


def pdf(report, lang="en"):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import (
            CondPageBreak,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:
        raise ReplayError('Install the pdf extra with pip install ".[pdf]"') from exc
    c = context(report, lang)
    t, r, fmt = c["t"], c["r"], c["fmt"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        title=t["report"],
        author="SurveyReplay",
        leftMargin=40,
        rightMargin=40,
        topMargin=48,
        bottomMargin=40,
    )
    story = []

    def p(value, size=9, color="#243350", bold=False):
        # Built-in PDF fonts target Latin script. Keep other glyphs explicit.
        text = (
            str(value)
            .replace("Δ", t["difference"])
            .encode("cp1252", "backslashreplace")
            .decode("cp1252")
        )
        return Paragraph(
            escape(text),
            ParagraphStyle(
                "sr",
                fontName="Helvetica-Bold" if bold else "Helvetica",
                fontSize=size,
                leading=size * 1.35,
                textColor=colors.HexColor(color),
            ),
        )

    def heading(value):
        story.extend([Spacer(1, 8), p(value, 12, "#383899", True), Spacer(1, 5)])

    def table(headers, rows, widths):
        values = [[p(v, 8, "#FFFFFF", True) for v in headers]]
        values.extend([[p(v, 8) for v in row] for row in rows])
        tab = Table(values, colWidths=widths, repeatRows=1, splitInRow=1)
        tab.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#343585")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.HexColor("#F0F2FA"), colors.white],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        story.append(tab)

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#595E7B"))
        canvas.drawString(44, 24, "SurveyReplay   /   " + report["version"])
        canvas.drawRightString(550, 24, str(doc.page))

    story.extend(
        [
            p("SURVEYREPLAY", 10, "#5653CA", True),
            p(t["report"], 21, bold=True),
            p("   /   ".join(f"{x['id']}   v{x['version']}" for x in report["forms"])),
        ]
    )
    if r:
        story.extend([Spacer(1, 6), p(c["settings"])])
        heading(t["summary"])
        table(
            [t["before"], t["after"], t["difference"]],
            [
                [
                    c["metric"](r["before"]["estimate"]),
                    c["metric"](r["after"]["estimate"]),
                    fmt(r["delta"], signed=True) + " " + c["units"],
                ]
            ],
            [150, 150, 200],
        )
    if c["warnings"]:
        heading(t["notes"])
        story.extend(p(v, 9, "#944409") for v in c["warnings"])
    if r:
        heading(t["movement"] + "   /   n = " + fmt(r["n"]))
        table(
            [t[k] for k in r["flow"]], [[fmt(n) for n in r["flow"].values()]], [100] * 5
        )
        heading(t["quality"])
        table(c["qh"], c["quality"], [200, 150, 150])
        if c["groups"]:
            heading(t["by"])
            table(c["gh"], c["groups"], [160, 60, 95, 95, 90])
        heading(t["read"])
        story.append(p(t["method"]))
        if c["binary"]:
            story.append(p(t["limits"]))
    story.append(CondPageBreak(138))
    heading(t["changed"])
    if c["diff"]:
        table(c["dh"], c["diff"], [85, 75, 132, 132, 76])
    else:
        story.append(p(t["none"]))
    story.append(p(t["diffnote"]))
    heading(t["hash"] + "   /   SHA-256")
    for k, digest in report["sha256"].items():
        story.append(p(t[k] + "   " + digest, 8))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def render(report, fmt="html", lang="en"):
    if fmt == "json":
        return (
            json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        ).encode()
    if fmt == "pdf":
        return pdf(report, lang)
    if fmt == "text":
        return plain(report, lang).encode()
    if fmt == "html":
        return html(report, lang).encode()
    raise ReplayError("Unknown report format")
