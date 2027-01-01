"""Read a constrained, auditable subset of XLSForm and comparable JSON."""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from itertools import chain
from pathlib import Path

from defusedxml.ElementTree import iterparse
from openpyxl import load_workbook

from .logic import ReplayError, number

MAX_FILE = 16 * 1024**2
MAX_ROWS = 100_000
MAX_CELLS = 1_000_000
NAME = re.compile(r"[A-Za-z_][\w.-]*")
UNSAFE_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]")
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


def text_value(value: str) -> str:
    # Unsafe terminal controls and unpaired UTF-16 surrogate escapes can
    # otherwise survive JSON parsing and corrupt text/PDF/JSON exports.
    if UNSAFE_TEXT.search(value):
        raise ReplayError("Input contains unsupported control or Unicode characters")
    return value.strip()


def cell(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "" if value is None else text_value(str(value))


def mappings(rows, *, max_rows, sheet, rectangular=False):
    headers = [cell(v) for v in next(rows, [])]
    while not rectangular and headers and not headers[-1]:
        headers.pop()
    if not headers or "" in headers or len(headers) != len(set(headers)):
        raise ReplayError(f"{sheet}: need unique, nonempty column names")
    if len(headers) > 512:
        raise ReplayError(f"{sheet}: more than 512 columns")
    for i, line in enumerate(rows, 2):
        if i - 1 > max_rows:
            raise ReplayError(f"{sheet}: too many rows (limit {max_rows})")
        if i * len(headers) > MAX_CELLS:
            raise ReplayError(f"{sheet}: exceeds the cell budget")
        values = [cell(v) for v in line]
        if rectangular and values and len(values) != len(headers):
            raise ReplayError(f"{sheet} row {i}: inconsistent column count")
        # An explicit rectangular CSV record (e.g. ",,") is a row
        # with missing values, not a physical blank separator line.
        if not any(values) and not (rectangular and values):
            continue
        if any(values[len(headers) :]):
            raise ReplayError(f"{sheet} row {i}: values without headers")
        yield dict(zip(headers, values + [""] * (len(headers) - len(values))))


def _xml_preflight(archive):
    """Check OOXML coordinates, duplicate names and lossy numeric tokens."""
    names, normalized_sheets = set(), set()
    cells = grid = 0
    for item in archive.infolist():
        name = item.filename
        if name.casefold() in names:
            raise ReplayError("Duplicate workbook ZIP member")
        names.add(name.casefold())
        if not name.lower().endswith((".xml", ".rels")):
            continue
        root = None
        max_row = max_col = last_row = last_col = 0
        with archive.open(item) as stream:
            for event, element in iterparse(
                stream,
                events=("start", "end"),
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            ):
                tag = element.tag.rsplit("}", 1)[-1]
                if event == "start":
                    if root is None:
                        root = tag
                    if root == "workbook" and tag == "sheet":
                        label = element.get("name", "").strip().casefold()
                        if not label or label in normalized_sheets:
                            raise ReplayError(
                                "Duplicate normalized workbook sheet title"
                            )
                        normalized_sheets.add(label)
                    if root == "worksheet" and tag == "row":
                        raw = element.get("r", "")
                        if not raw.isascii() or not raw.isdigit() or len(raw) > 6:
                            raise ReplayError("Invalid worksheet row coordinate")
                        row = int(raw)
                        if not last_row < row <= MAX_ROWS + 1:
                            raise ReplayError(
                                "Invalid or duplicate worksheet row coordinate"
                            )
                        last_row, last_col = row, 0
                        max_row = row
                    continue
                if root == "worksheet" and tag == "c":
                    cells += 1
                    match = re.fullmatch(
                        r"([A-Z]{1,3})([0-9]{1,6})", element.get("r", "")
                    )
                    if cells > MAX_CELLS or match is None:
                        raise ReplayError(
                            "Workbook exceeds cell budget or has invalid coordinates"
                        )
                    col = 0
                    for char in match[1]:
                        col = col * 26 + ord(char) - ord("A") + 1
                    if not last_col < col <= 512 or int(match[2]) != last_row:
                        raise ReplayError(
                            "Invalid or duplicate worksheet cell coordinate"
                        )
                    last_col = col
                    max_col = max(max_col, col)
                    if element.get("t", "n") == "n":
                        raw = next(
                            (
                                v.text
                                for v in element
                                if v.tag.rsplit("}", 1)[-1] == "v"
                            ),
                            None,
                        )
                        if raw is not None:
                            if number(raw) is None:
                                raise ReplayError(
                                    "Workbook numeric value exceeds the supported range"
                                )
                            if any(c in raw for c in ".eE"):
                                try:
                                    if Decimal(str(float(raw))) != Decimal(raw):
                                        raise ReplayError(
                                            "Workbook numeric precision loss; export the value as literal text"
                                        )
                                except (InvalidOperation, OverflowError):
                                    raise ReplayError(
                                        "Invalid workbook numeric value"
                                    ) from None
                    element.clear()
                elif root != "worksheet" or tag not in {"v", "f", "is", "t"}:
                    element.clear()
        if root == "worksheet":
            grid += max_row * max_col
            if grid > MAX_CELLS:
                raise ReplayError("Workbook exceeds the cell budget")


def workbook(data: bytes, *, forms: bool) -> dict[str, list]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            parts = archive.infolist()
            if len(parts) > 1500 or sum(m.file_size for m in parts) > 64 * 1024**2:
                raise ReplayError("Workbook expands beyond the XLSX limits")
            if any(m.filename.lower().endswith("vbaproject.bin") for m in parts):
                raise ReplayError("Macro-enabled files are not supported")
            _xml_preflight(archive)
        book = load_workbook(
            io.BytesIO(data), read_only=True, data_only=False, keep_links=False
        )
        output = {}
        try:
            sheet_names = [s.title.strip().casefold() for s in book.worksheets]
            if len(sheet_names) != len(set(sheet_names)):
                raise ReplayError("Duplicate normalized workbook sheet title")
            for sheet in book.worksheets:
                key = sheet.title.lower().strip() if forms else "data"
                if forms and key not in {"survey", "choices", "settings"}:
                    continue
                if (sheet.max_column or 0) > 512 or (sheet.max_row or 0) > MAX_ROWS + 1:
                    raise ReplayError("Workbook sheet exceeds the row or column limit")

                def lines(sheet=sheet):
                    sheet.reset_dimensions()
                    for row in sheet.iter_rows():
                        if any(c.data_type in {"f", "e"} for c in row):
                            raise ReplayError(
                                "Export literal values instead of Excel formulas or errors"
                            )
                        yield [c.value for c in row]

                # Do not trust the declared worksheet dimensions to decide
                # whether settings/choices are absent. A false A1 dimension
                # must not silently hide form identity or choice metadata.
                rows = lines()
                if key in {"settings", "choices"}:
                    first = next(rows, [])
                    if not any(cell(v) for v in first):
                        if any(any(cell(v) for v in row) for row in rows):
                            raise ReplayError(f"{key}: data without headers")
                        continue
                    rows = chain([first], rows)
                output[key] = list(
                    mappings(rows, max_rows=10000 if forms else MAX_ROWS, sheet=key)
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


def _check_csv_quoting(text, sep):
    # csv.reader(strict=True) accepts a bare quote in an unquoted token.
    # Refuse ambiguous quotes in both identifiers and response values.
    state = "start"
    for ch in text:
        if state == "quoted":
            if ch == '"':
                state = "closed"
        elif state == "closed" and ch == '"':
            state = "quoted"
        elif ch in "\r\n" or ch == sep:
            state = "start"
        elif ch == '"':
            if state != "start":
                raise ReplayError("Malformed quoted CSV field")
            state = "quoted"
        elif state == "closed":
            raise ReplayError("Malformed quoted CSV field")
        else:
            state = "plain"
    if state == "quoted":
        raise ReplayError("Unterminated quoted CSV field")


def responses(source: str | Path | bytes) -> list[dict[str, str]]:
    data = read(source)
    if data.startswith(b"PK"):
        rows = workbook(data, forms=False).get("data", [])
    else:
        try:
            text = data.decode("utf-8-sig")
            if "\0" in text:
                raise ReplayError("Invalid CSV encoding")
            candidates = []
            for delimiter in ",;\t":
                try:
                    first = next(
                        csv.reader(
                            io.StringIO(text, newline=""),
                            delimiter=delimiter,
                            strict=True,
                        ),
                        [],
                    )
                except csv.Error:
                    continue
                if len(first) > 1:
                    candidates.append(delimiter)
            if len(candidates) > 1:
                raise ReplayError(
                    "Ambiguous CSV delimiter; quote embedded delimiters or export consistent CSV/TSV"
                )
            sep = candidates[0] if candidates else ","
            _check_csv_quoting(text, sep)
            rows = list(
                mappings(
                    csv.reader(
                        io.StringIO(text, newline=""), delimiter=sep, strict=True
                    ),
                    max_rows=MAX_ROWS,
                    sheet="CSV",
                    rectangular=True,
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
        keys = [text_value(k) for k in item]
        if "" in keys or len(keys) != len(set(keys)):
            raise ReplayError(f"{key} row {i}: duplicate or empty normalized keys")
        yield {text_value(k): cell(v) for k, v in item.items()}


def parse_form(obj: dict) -> Form:
    if not isinstance(obj, dict):
        raise ReplayError("Expected a form object")
    keys = [text_value(k) for k in obj if isinstance(k, str)]
    if len(keys) != len(obj) or "" in keys or len(set(keys)) != len(keys):
        raise ReplayError("Duplicate or invalid normalized form keys")
    obj = {text_value(key): value for key, value in obj.items()}
    lists = {}
    for row in _clean(obj.get("choices", []), "choices"):
        canonical, alias = row.get("list_name"), row.get("list name")
        if canonical and alias and canonical != alias:
            raise ReplayError("Conflicting choice list_name and list name values")
        key = canonical or alias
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
            if kind.startswith("select_multiple ") and any(
                len(code.split()) != 1 for code in choices
            ):
                raise ReplayError(
                    f"{name}: multi-select choice codes cannot contain whitespace"
                )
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


def _unique_json_fields(pairs):
    keys = [text_value(key) for key, _ in pairs]
    if "" in keys or len(set(keys)) != len(keys):
        raise ReplayError("Duplicate or empty normalized JSON keys")
    return dict(pairs)


def _json_constant(value):
    raise ReplayError("Nonfinite JSON number")


def load_form(source: str | Path | bytes | dict) -> Form:
    if isinstance(source, dict):
        return parse_form(source)
    data = read(source)
    if data.startswith(b"PK"):
        return parse_form(workbook(data, forms=True))
    try:
        return parse_form(
            json.loads(
                data.decode("utf-8-sig"),
                object_pairs_hook=_unique_json_fields,
                parse_float=Decimal,
                parse_constant=_json_constant,
            )
        )
    except ReplayError:
        raise
    except (UnicodeError, ValueError, RecursionError, InvalidOperation) as exc:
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
