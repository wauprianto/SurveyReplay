"""Release-candidate regressions and independent cross-format reference cases."""

import csv
import io
import json
import unittest
from fractions import Fraction

from openpyxl import Workbook
from pypdf import PdfReader

from surveyreplay import ReplayError, audit
from surveyreplay.demo import xlsx
from surveyreplay.forms import responses
from surveyreplay.reports import render


def encoded(fields, *, choices=(), form_id="reference"):
    return json.dumps(
        {
            "settings": {"form_id": form_id},
            "survey": fields,
            "choices": list(choices),
        }
    ).encode()


class ReportIntegrity(unittest.TestCase):
    def test_fractional_boundary_stays_fractional_in_all_renderers(self):
        form = encoded([{"type": "integer", "name": "x"}])
        report = audit(
            form,
            form,
            b"x,w\n1,999999\n0,1\n",
            target="x",
            positive="1",
            weight="w",
        )
        self.assertEqual(report["result"]["before"]["estimate"], 99.9999)
        for lang, expected in (("en", "99.9999%"), ("id", "99,9999%")):
            for fmt in ("text", "html", "pdf"):
                with self.subTest(lang=lang, fmt=fmt):
                    output = render(report, fmt, lang)
                    body = (
                        "\n".join(
                            page.extract_text()
                            for page in PdfReader(io.BytesIO(output)).pages
                        )
                        if fmt == "pdf"
                        else output.decode()
                    )
                    self.assertIn(expected, body)
                    self.assertNotIn(
                        "<strong>100%</strong>" if fmt == "html" else "100%", body
                    )
        self.assertEqual(json.loads(render(report, "json"))["result"], report["result"])

    def test_malformed_quotes_rejected_in_every_record(self):
        for data in (
            b'x,y\n1,no"quote\n',
            b'x,y\n1,"no"suffix\n',
            b'x;y\n1;"unterminated\n',
            b'x,y\n1,yes\n2,ba"d\n',
        ):
            with self.subTest(data=data), self.assertRaises(ReplayError):
                responses(data)
        self.assertEqual(
            responses(b'x,y\r\n1,"double ""quotes""\r\nnext"\r\n'),
            [{"x": "1", "y": 'double "quotes"\r\nnext'}],
        )

    def test_type_suffix_is_not_silently_ignored(self):
        for kind in ("integer unsupported", "text file", "calculate unknown"):
            form = encoded([{"name": "x", "type": kind, "calculation": "1"}])
            self.assertEqual(audit(form, form)["changes"], [])
            with (
                self.subTest(kind=kind),
                self.assertRaisesRegex(ReplayError, "unsupported field type"),
            ):
                audit(form, form, b"x\n1\n", target="x", positive="1")


class IndependentCompatibility(unittest.TestCase):
    def test_weighted_numeric_replay_across_json_xlsx_csv(self):
        # Fully synthetic respondents, grouped threshold and revised calculation.
        # Independent explicit expected weighted sums; no engine helper in reference.
        forms = []
        for threshold, multiplier in ((15, 2), (18, 3)):
            forms.append(
                encoded(
                    [
                        {"name": "age", "type": "integer"},
                        {
                            "name": "adult",
                            "type": "begin_group",
                            "relevant": f"${{age}} >= {threshold}",
                        },
                        {"name": "income", "type": "decimal"},
                        {
                            "name": "score",
                            "type": "calculate",
                            "calculation": f"${{income}} * {multiplier}",
                        },
                        {"type": "end_group"},
                    ]
                )
            )
        rows = [
            [16, "1.25", "0.5", "A"],
            [18, "2.50", "1.5", "A"],
            [21, "4.25", "2.0", "B"],
            [22, "", "1.0", "B"],
            ["", "", "0.5", "B"],
            [14, "100.0", "1.0", "A"],
        ]
        header = ["age", "adult/income", "w", "group"]
        csv_buffer = io.StringIO(newline="")
        writer = csv.writer(csv_buffer)
        writer.writerow(header)
        writer.writerows(rows)
        book = Workbook()
        book.active.append(header)
        for row in rows:
            book.active.append(row)
        binary = io.BytesIO()
        book.save(binary)
        expected = {
            "before": Fraction(2)
            * (
                Fraction("1.25") * Fraction("0.5")
                + Fraction("2.50") * Fraction("1.5")
                + Fraction("4.25") * 2
            )
            / 4,
            "after": Fraction(3)
            * (Fraction("2.50") * Fraction("1.5") + Fraction("4.25") * 2)
            / Fraction("3.5"),
        }
        for inputs in (
            [*forms, csv_buffer.getvalue().encode()],
            [*(xlsx(json.loads(f)) for f in forms), binary.getvalue()],
        ):
            result = audit(*inputs, target="score", weight="w", group="group")["result"]
            self.assertEqual(
                result["flow"],
                {"kept": 3, "entered": 0, "left": 1, "outside": 1, "unknown": 1},
            )
            self.assertEqual(result["before"]["valid"], 3)
            self.assertEqual(result["after"]["valid"], 2)
            self.assertEqual(result["before"]["missing"], 1)
            self.assertAlmostEqual(
                result["before"]["estimate"], float(expected["before"])
            )
            self.assertAlmostEqual(
                result["after"]["estimate"], float(expected["after"])
            )
            self.assertAlmostEqual(
                result["delta"], float(expected["after"] - expected["before"])
            )

    def test_repeated_and_malformed_forms_are_explicitly_rejected(self):
        for kind in ("begin_repeat", "begin repeat"):
            source = encoded([{"name": "repeat", "type": kind}])
            with (
                self.subTest(kind=kind),
                self.assertRaisesRegex(ReplayError, "Repeats"),
            ):
                audit(source, source)
        before = encoded([{"name": "x", "type": "integer"}], form_id="one")
        after = encoded([{"name": "x", "type": "integer"}], form_id="two")
        report = audit(before, after, b"x\n1\n2\n", target="x")
        self.assertIsNone(report["result"]["delta"])
        self.assertIn("form_id", report["warnings"])


if __name__ == "__main__":
    unittest.main()
