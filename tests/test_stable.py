"""Stable core compatibility and fail-closed input regressions."""

import json
import unittest

from surveyreplay import ReplayError, __version__, audit, load_form
from surveyreplay.forms import responses
from surveyreplay.reports import render


def encode(fields, choices=()):
    return json.dumps({"survey": fields, "choices": list(choices)}).encode()


class StableInputBoundary(unittest.TestCase):
    def test_reject_invalid_unicode_and_terminal_controls(self):
        for bad in ("label\ud800", "label\x1b[31m", "label\x85"):
            with (
                self.subTest(bad=repr(bad)),
                self.assertRaisesRegex(ReplayError, "unsupported control or Unicode"),
            ):
                load_form(encode([{"type": "integer", "name": "x", "label": bad}]))
        # Existing text/CSV support for multilingual values, tab and quoted
        # newlines remains; terminal commands are refused before a report.
        self.assertEqual(
            responses('x,y\n1,"Indonesia\n日本"\n'.encode())[0]["y"],
            "Indonesia\n日本",
        )
        for bad in ("\x1b[31m", "\x85"):
            with self.subTest(bad=repr(bad)), self.assertRaises(ReplayError):
                responses(f"x,y\n1,{bad}\n".encode())
        f = encode([{"type": "text", "name": "x"}])
        with self.assertRaisesRegex(ReplayError, "unsupported control or Unicode"):
            audit(f, f, b"x\nyes\n", target="x", positive="\x1b[31m")

    def test_conflicting_choice_aliases_fail_closed(self):
        f = encode(
            [{"type": "select_one codes", "name": "x"}],
            [{"list_name": "codes", "list name": "other", "name": "yes"}],
        )
        with self.assertRaisesRegex(ReplayError, "Conflicting choice"):
            load_form(f)
        compatible = encode(
            [{"type": "select_one codes", "name": "x"}],
            [{"list_name": "codes", "list name": "codes", "name": "yes"}],
        )
        self.assertIn("yes", load_form(compatible).fields["x"]["choices"])

    def test_empty_or_non_string_column_options_fail_closed(self):
        f = encode([{"type": "integer", "name": "x"}])
        for options in (
            {"target": 1},
            {"target": "x", "group": ""},
            {"target": "x", "weight": 2},
        ):
            with (
                self.subTest(options=options),
                self.assertRaisesRegex(ReplayError, "nonempty column or field name"),
            ):
                audit(f, f, b"x\n1\n", **options)
        self.assertEqual(
            audit(f, f, b"x\n1\n", target="x", positive=1)["result"]["before"][
                "estimate"
            ],
            100,
        )

    def test_numeric_calculated_positive_code_does_not_silently_become_zero(self):
        f = encode(
            [
                {"type": "integer", "name": "x"},
                {"type": "calculate", "name": "y", "calculation": "${x} * 2"},
            ]
        )
        data = b"x\n1\n2\n"
        with self.assertRaisesRegex(ReplayError, "valid numeric positive"):
            audit(f, f, data, target="y", positive="yes")
        self.assertEqual(
            audit(f, f, data, target="y", positive="2")["result"]["before"]["estimate"],
            50,
        )
        text = encode([{"type": "calculate", "name": "y", "calculation": "'yes'"}])
        self.assertEqual(
            audit(text, text, data, target="y", positive="yes")["result"]["before"][
                "estimate"
            ],
            100,
        )


class StableContract(unittest.TestCase):
    def test_existing_beta_fixture_schema_and_exact_values(self):
        # Snapshot of the public historical R SDK synthetic fixture. Preserve
        # it here so the standalone Python sdist can test without R sources.
        before = b'{"settings":{"form_id":"work_demo","version":"1"},"survey":[{"type":"integer","name":"age"},{"type":"select_one yn","name":"working","relevant":"${age} >= 15","required":"yes"}],"choices":[{"list_name":"yn","name":"yes","label":"Yes"},{"list_name":"yn","name":"no","label":"No"}]}\n'
        after = b'{"settings":{"form_id":"work_demo","version":"2"},"survey":[{"type":"integer","name":"age"},{"type":"select_one yn","name":"working","relevant":"${age} >= 18","required":"yes"}],"choices":[{"list_name":"yn","name":"yes","label":"Yes"},{"list_name":"yn","name":"no","label":"No"}]}\n'
        data = (
            b"age,working,weight,area\n16,yes,1,A\n17,no,1,A\n18,yes,2,B\n22,no,1,B\n"
        )
        expected = json.loads("""{
  "schema": 1,
  "version": "0.2.0b1",
  "changes": [
    {
      "field": "working",
      "change": "relevant",
      "risk": "impact",
      "before": "${age} >= 15",
      "after": "${age} >= 18"
    }
  ],
  "forms": [
    {
      "id": "work_demo",
      "version": "1",
      "fields": 2
    },
    {
      "id": "work_demo",
      "version": "2",
      "fields": 2
    }
  ],
  "warnings": [],
  "blocked_by": [],
  "groups": [],
  "result": {
    "n": 4,
    "before": {
      "eligible": 4,
      "outside": 0,
      "unknown": 0,
      "valid": 4,
      "missing": 0,
      "required_missing": 0,
      "invalid": 0,
      "unchecked": 0,
      "positive": 2,
      "weight_eligible": 5,
      "weight_valid": 5,
      "weighted_sum": 3,
      "estimate": 60,
      "bounds": [
        60,
        60
      ]
    },
    "after": {
      "eligible": 2,
      "outside": 2,
      "unknown": 0,
      "valid": 2,
      "missing": 0,
      "required_missing": 0,
      "invalid": 0,
      "unchecked": 0,
      "positive": 1,
      "weight_eligible": 3,
      "weight_valid": 3,
      "weighted_sum": 2,
      "estimate": 66.66666666666667,
      "bounds": [
        66.66666666666667,
        66.66666666666667
      ]
    },
    "delta": 6.666666666666667,
    "flow": {
      "kept": 2,
      "entered": 0,
      "left": 2,
      "outside": 0,
      "unknown": 0
    }
  },
  "sha256": {
    "before": "0b7332e76ea02f7191ba069884612d72e0c6359378d0293544b33f312eafbe3d",
    "after": "34185b4dd0135138eb43e6ff11340642d71967b5f23c7e265a40c33f9774c97f",
    "data": "417f794d28c7e5e0693525c576eb26481011f305c59c5f720a94401598c1fe1d"
  },
  "options": {
    "target": "working",
    "positive": "yes",
    "weight": "weight",
    "group": null,
    "metric": "proportion"
  },
  "numeric_policy": "bounded_exact_rational_then_json_number",
  "unavailable": []
}
""")
        expected["version"] = __version__
        report = audit(
            before, after, data, target="working", positive="yes", weight="weight"
        )
        self.assertEqual(report, expected)
        self.assertEqual(json.loads(render(report, "json")), expected)
        self.assertEqual(report["schema"], 1)
