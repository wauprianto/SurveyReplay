"""Read a constrained, auditable subset of XLSForm and comparable JSON."""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook

from .logic import ReplayError

MAX_FILE = 16 * 1024**2
MAX_ROWS = 100_000
NAME = re.compile(r"[A-Za-z_][\w.-]*")
LEVEL = {
    "type": "critical",
    "choices": "critical",
    "added": "review",
    "removed": "critical",
    "labels": "review",
    "group": "review",
    "relevant": "impact",
    "required": "impact",
    "constraint": "impact",
    "calculation": "impact",
    "choice_filter": "critical",
    "position": "review",
}


def read(source: str | Path | bytes) -> bytes:
    if isinstance(source, bytes):
        data = source
    else:
        with Path(source).open("rb") as stream:
            data = stream.read(MAX_FILE + 1)
    if not data or len(data) > MAX_FILE:
        raise ReplayError("Input must contain 1 byte to 16 MiB")
    return data


def cell(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "" if value is None else str(value).strip()


def mappings(rows, *, max_rows, sheet):
    headers = [cell(v) for v in next(rows, [])]
    while headers and not headers[-1]:
        headers.pop()
    if not headers or "" in headers or len(headers) != len(set(headers)):
        raise ReplayError(f"{sheet}: need unique, nonempty column names")
    if len(headers) > 512:
        raise ReplayError(f"{sheet}: more than 512 columns")
    for i, line in enumerate(rows, 2):
        if i - 1 > max_rows:
            raise ReplayError(f"{sheet}: too many rows (limit {max_rows})")
        values = [cell(v) for v in line]
        if not any(values):
            continue
        if any(values[len(headers) :]):
            raise ReplayError(f"{sheet} row {i}: values without headers")
        yield dict(zip(headers, values + [""] * (len(headers) - len(values))))


def workbook(data: bytes, *, forms: bool) -> dict[str, list]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            parts = archive.infolist()
            if len(parts) > 1500 or sum(m.file_size for m in parts) > 64 * 1024**2:
                raise ReplayError("Workbook expands beyond the XLSX limits")
            if any(m.filename.lower().endswith("vbaproject.bin") for m in parts):
                raise ReplayError("Macro-enabled files are not supported")
        book = load_workbook(
            io.BytesIO(data), read_only=True, data_only=False, keep_links=False
        )
        output = {}
        try:
            for sheet in book.worksheets:
                key = sheet.title.lower().strip() if forms else "data"
                if forms and key not in {"survey", "choices", "settings"}:
                    continue
                if (sheet.max_column or 0) > 512 or (sheet.max_row or 0) > MAX_ROWS + 1:
                    raise ReplayError("Workbook sheet exceeds the row or column limit")

                def lines(sheet=sheet):
                    for row in sheet.iter_rows():
                        if any(c.data_type in {"f", "e"} for c in row):
                            raise ReplayError(
                                "Export literal values instead of Excel formulas or errors"
                            )
                        yield [c.value for c in row]

                if (
                    sheet.max_row == 1
                    and sheet.max_column == 1
                    and key in {"settings", "choices"}
                ):
                    continue
                output[key] = list(
                    mappings(lines(), max_rows=10000 if forms else MAX_ROWS, sheet=key)
                )
                if not forms:
                    break
        finally:
            book.close()
        return output
    except ReplayError:
        raise
    except Exception as exc:
        raise ReplayError(
            "Cannot read XLSX workbook. Use an unencrypted .xlsx file"
        ) from exc


def responses(source: str | Path | bytes) -> list[dict[str, str]]:
    data = read(source)
    if data.startswith(b"PK"):
        rows = workbook(data, forms=False).get("data", [])
    else:
        try:
            text = data.decode("utf-8-sig")
            if "\0" in text:
                raise ReplayError("Invalid CSV encoding")
            header = text.splitlines()[0] if text else ""
            sep = max(",;\t", key=header.count)
            rows = list(
                mappings(
                    csv.reader(
                        io.StringIO(text, newline=""), delimiter=sep, strict=True
                    ),
                    max_rows=MAX_ROWS,
                    sheet="CSV",
                )
            )
        except (UnicodeError, csv.Error) as exc:
            raise ReplayError("Expected UTF-8 CSV/TSV or XLSX responses") from exc
    if not rows:
        raise ReplayError("No response rows")
    return rows


def labels(row):
    return {
        k: v for k, v in row.items() if (k == "label" or k.startswith("label::")) and v
    }


@dataclass(frozen=True)
class Form:
    id: str
    version: str
    fields: dict[str, dict]


def _clean(items, key):
    if not isinstance(items, list) or len(items) > 10_000:
        raise ReplayError(f"{key} must be a list of at most 10000 rows")
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict) or any(
            not isinstance(k, str) or isinstance(v, (list, dict))
            for k, v in item.items()
        ):
            raise ReplayError(f"{key} row {i}: expected a flat object")
        yield {k.strip(): cell(v) for k, v in item.items()}


def parse_form(obj: dict) -> Form:
    if not isinstance(obj, dict):
        raise ReplayError("Expected a form object")
    lists = {}
    for row in _clean(obj.get("choices", []), "choices"):
        key = row.get("list_name") or row.get("list name")
        code = row.get("name")
        if not key or not code or code in lists.setdefault(key, {}):
            raise ReplayError("Missing or duplicate choice name within list")
        lists[key][code] = labels(row)
    settings = obj.get("settings", [])
    options = list(
        _clean([settings] if isinstance(settings, dict) else settings, "settings")
    )
    if len(options) > 1:
        raise ReplayError("Expected one settings row")
    meta = options[0] if options else {}
    groups = []
    fields = {}
    for i, row in enumerate(_clean(obj.get("survey", []), "survey"), 2):
        kind = " ".join(row.get("type", "").split())
        if kind in {"end_group", "end group"}:
            if not groups:
                raise ReplayError(f"survey row {i}: unexpected end_group")
            groups.pop()
            continue
        if kind in {"begin_repeat", "end_repeat", "begin repeat", "end repeat"}:
            raise ReplayError("Repeats require person-level flattening before replay")
        if kind == "begin group":
            kind = "begin_group"
        name = row.get("name", "")
        if not kind or not NAME.fullmatch(name) or name in fields:
            raise ReplayError(f"survey row {i}: check type and unique field name")
        choices = {}
        if kind.split()[0] in {"select_one", "select_multiple"}:
            parts = kind.split()
            if len(parts) != 2 or parts[1] not in lists:
                raise ReplayError(f"{name}: supply a single, existing choice list")
            choices = lists[parts[1]]
        fields[name] = {
            "type": kind,
            "labels": labels(row),
            "choices": choices,
            "group": "/".join(groups),
            "position": len(fields) + 1,
            **{
                key: row.get(key, "")
                for key in (
                    "relevant",
                    "constraint",
                    "calculation",
                    "required",
                    "choice_filter",
                )
            },
        }
        if kind == "begin_group":
            groups.append(name)
    if groups:
        raise ReplayError("Unclosed group")
    if not fields or len(fields) > 1000:
        raise ReplayError("Supply between 1 and 1000 named survey fields")
    return Form(meta.get("form_id", ""), meta.get("version", ""), fields)


def load_form(source: str | Path | bytes | dict) -> Form:
    if isinstance(source, dict):
        return parse_form(source)
    data = read(source)
    if data.startswith(b"PK"):
        return parse_form(workbook(data, forms=True))
    try:
        return parse_form(json.loads(data.decode("utf-8-sig")))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ReplayError("Expected an XLSForm (.xlsx) or a JSON form") from exc


def compare(before: Form, after: Form) -> list[dict]:
    """Compare by unique field name. Renames remain removals plus additions."""
    changes = []
    for name in dict.fromkeys([*before.fields, *after.fields]):
        a, b = before.fields.get(name), after.fields.get(name)
        if a is None or b is None:
            kind = "removed" if a else "added"
            changes.append(
                {
                    "field": name,
                    "change": kind,
                    "risk": LEVEL[kind],
                    "before": a and a["type"],
                    "after": b and b["type"],
                }
            )
            continue
        for key in a:
            if a[key] != b[key]:
                changes.append(
                    {
                        "field": name,
                        "change": key,
                        "risk": LEVEL[key],
                        "before": a[key],
                        "after": b[key],
                    }
                )
    return changes
