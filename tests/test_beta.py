"""Beta-candidate boundary and generated exact-reference regressions."""

import json
import random
import unittest
from fractions import Fraction

from openpyxl import Workbook
from test_p0p1 import replace_xml, workbook_bytes

from surveyreplay import ReplayError, audit, load_form
from surveyreplay.forms import responses
from surveyreplay.logic import report_number


def form(relevant=""):
    return json.dumps(
        {
            "settings": {"form_id": "study"},
            "survey": [
                {"name": "age", "type": "integer"},
                {"name": "x", "type": "integer", "relevant": relevant},
            ],
        }
    ).encode()


class AdditionalIntegrity(unittest.TestCase):
    def test_fraction_cannot_be_rounded_into_an_integer(self):
        for exact in (
            Fraction(2**53) + Fraction(1, 2),
            Fraction(100) - Fraction(1, 10**30),
            Fraction(1) + Fraction(1, 10**30),
        ):
            with (
                self.subTest(exact=exact),
                self.assertRaisesRegex(ReplayError, "safe JSON numeric range"),
            ):
                report_number(exact)
        self.assertEqual(report_number(Fraction(7, 2)), 3.5)

    def test_proportion_at_extreme_weight_ratio_fails_closed(self):
        f = form()
        with self.assertRaisesRegex(ReplayError, "safe JSON numeric range"):
            audit(
                f,
                f,
                b"age,x,w\n20,1,1\n20,0,1e-30\n",
                target="x",
                positive="1",
                weight="w",
            )

    def test_explicit_empty_record_is_not_silently_discarded(self):
        self.assertEqual(
            responses(b"age,x\n20,1\n,\n\n"),
            [{"age": "20", "x": "1"}, {"age": "", "x": ""}],
        )
        r = audit(form(), form(), b"age,x\n20,1\n,\n\n", target="x", positive="1")[
            "result"
        ]
        self.assertEqual(r["n"], 2)
        self.assertEqual(r["before"]["missing"], 1)
        self.assertEqual(r["before"]["bounds"], [50, 100])

    def test_false_optional_sheet_dimension_cannot_hide_form_id(self):
        b = Workbook()
        b.active.title = "survey"
        b.active.append(["name", "type"])
        b.active.append(["x", "integer"])
        sheet = b.create_sheet("settings")
        sheet.append(["form_id"])
        sheet.append(["first"])
        data = workbook_bytes(b)
        modified = replace_xml(
            data, "xl/worksheets/sheet2.xml", b'ref="A1:A2"', b'ref="A1:A1"'
        )
        self.assertEqual(load_form(modified).id, "first")
        self.assertEqual(load_form(data).id, "first")

    def test_normalized_top_level_keys_and_multi_select_codes(self):
        f = load_form({" survey ": [{"name": "x", "type": "integer"}]})
        self.assertIn("x", f.fields)
        with self.assertRaisesRegex(ReplayError, "whitespace"):
            load_form(
                {
                    "survey": [{"name": "x", "type": "select_multiple list"}],
                    "choices": [{"list_name": "list", "name": "yes no"}],
                }
            )


class GeneratedReference(unittest.TestCase):
    def test_fixed_sample_weighted_flow_and_bounds(self):
        rng = random.Random(91287)
        for trial in range(80):
            records = [
                (
                    rng.randrange(14, 24),
                    rng.choice(["0", "1", "", "invalid"]),
                    Fraction(rng.randrange(1, 20), 10),
                )
                for _ in range(rng.randrange(4, 31))
            ]
            before, after = sorted(rng.sample(range(15, 23), 2))
            payload = (
                "age,x,w\n"
                + "\n".join(f"{age},{x},{float(w):.1f}" for age, x, w in records)
            ).encode()
            r = audit(
                form(f"${{age}} >= {before}"),
                form(f"${{age}} >= {after}"),
                payload,
                target="x",
                positive="1",
                weight="w",
            )["result"]
            with self.subTest(trial=trial):
                self.assertEqual(sum(r["flow"].values()), len(records))
                self.assertEqual(r["flow"]["entered"], 0)
                self.assertEqual(
                    r["flow"]["left"],
                    sum(before <= age < after for age, _, _ in records),
                )
                for key, bound in (("before", before), ("after", after)):
                    rowset = [(x, w) for age, x, w in records if age >= bound]
                    denominator = sum((w for _, w in rowset), Fraction())
                    valid = [(x, w) for x, w in rowset if x in {"0", "1"}]
                    valid_weight = sum((w for _, w in valid), Fraction())
                    positive = sum((w for x, w in valid if x == "1"), Fraction())
                    side = r[key]
                    self.assertEqual(side["eligible"], len(rowset))
                    self.assertEqual(side["valid"], len(valid))
                    self.assertEqual(
                        side["eligible"],
                        sum(
                            side[k]
                            for k in ("valid", "missing", "invalid", "unchecked")
                        ),
                    )
                    if valid_weight:
                        self.assertAlmostEqual(
                            side["estimate"], float(100 * positive / valid_weight)
                        )
                    else:
                        self.assertIsNone(side["estimate"])
                    if denominator:
                        expected = [
                            100 * positive / denominator,
                            100 * (positive + denominator - valid_weight) / denominator,
                        ]
                        for actual, exact in zip(side["bounds"], expected):
                            self.assertAlmostEqual(actual, float(exact))
                    else:
                        self.assertNotIn("bounds", side)
