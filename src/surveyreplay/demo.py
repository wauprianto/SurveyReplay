"""Deterministic fictional youth employment survey. No external dataset."""

import io
import json
from pathlib import Path

from openpyxl import Workbook

from .engine import audit
from .logic import ReplayError


def form(age):
    return {
        "settings": {"form_id": "youth_work", "version": "1" if age == 15 else "2"},
        "survey": [
            {
                "type": "integer",
                "name": "age",
                "label::English (en)": "Age in years",
                "label::Bahasa Indonesia (id)": "Usia dalam tahun",
                "required": "yes",
                "constraint": ". >= 0 and . <= 120",
            },
            {
                "type": "select_one yn",
                "name": "working",
                "label::English (en)": "Did you work last week?",
                "label::Bahasa Indonesia (id)": "Apakah Anda bekerja minggu lalu?",
                "required": "yes",
                "relevant": f"${{age}} >= {age} and ${{age}} <= 24",
            },
        ],
        "choices": [
            {
                "list_name": "yn",
                "name": "yes",
                "label::English (en)": "Yes",
                "label::Bahasa Indonesia (id)": "Ya",
            },
            {
                "list_name": "yn",
                "name": "no",
                "label::English (en)": "No",
                "label::Bahasa Indonesia (id)": "Tidak",
            },
        ],
    }


def sample():
    rows = ["age,working,area,weight"]
    for i in range(1000):
        age = 15 + i % 3 if i < 200 else 18 + i % 7
        works = (i * 37) % 100 < (25 if i < 200 else 50)
        area = "A" if i % 5 < 2 else "B"
        rows.append(f"{age},{'yes' if works else 'no'},{area},{1 if i < 200 else 1.5}")
    return ("\n".join(rows) + "\n").encode()


def demo(*, age=18, **options):
    result = audit(
        json.dumps(form(15)).encode(),
        json.dumps(form(age)).encode(),
        sample(),
        target="working",
        positive="yes",
        **options,
    )
    result["synthetic"] = True
    return result


def xlsx(obj):
    book = Workbook()
    book.remove(book.active)
    for key in ("survey", "choices", "settings"):
        tab = book.create_sheet(key)
        items = [obj[key]] if key == "settings" else obj[key]
        headers = list(dict.fromkeys(k for row in items for k in row))
        tab.append(headers)
        for row in items:
            tab.append([row.get(k) for k in headers])
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def examples(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        "before.xlsx": xlsx(form(15)),
        "after.xlsx": xlsx(form(18)),
        "responses.csv": sample(),
    }
    if any((directory / name).exists() for name in files):
        raise ReplayError("Example files already exist. Choose a fresh directory")
    for name, data in files.items():
        with (directory / name).open("xb") as stream:
            stream.write(data)
