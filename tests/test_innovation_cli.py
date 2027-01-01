import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from surveyreplay.cli import main
from surveyreplay.demo import demo, form
from surveyreplay.review import export_bundle, make_snapshot


class InnovationCLI(unittest.TestCase):
    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(x) for x in args])
        return code, out.getvalue(), err.getvalue()

    def test_validate_compare_and_normalized_repeat_entrypoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            forms = []
            for age in (15, 18, 21):
                p = root / f"form{age}.json"
                p.write_text(json.dumps(form(age)), encoding="utf-8")
                forms.append(p)
            data = root / "cases.csv"
            data.write_text(
                "age,working,household,member\n20,yes,A,1\n22,no,A,2\n16,yes,B,1\n"
            )
            parent = root / "parents.csv"
            parent.write_text("household\nA\nB\n")
            code, out, _ = self.call("validate-logic", forms[0])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["status"], "supported_subset")
            code, out, _ = self.call(
                "compare-versions",
                *forms,
                "--data",
                data,
                "--target",
                "working",
                "--positive",
                "yes",
            )
            self.assertEqual(code, 0)
            self.assertEqual(len(json.loads(out)["pairwise"]), 3)
            code, out, _ = self.call(
                "repeat-versions",
                *forms,
                "--parents",
                parent,
                "--children",
                data,
                "--parent-key",
                "household",
                "--child-parent-key",
                "household",
                "--child-key",
                "member",
                "--target",
                "working",
                "--positive",
                "yes",
            )
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["unit"], "child")
            self.assertEqual(json.loads(out)["integrity"]["child_count"], 3)
            bad = root / "bad.json"
            bad.write_text(
                '{"survey":[{"type":"integer","name":"x","relevant":"random()"}]}'
            )
            self.assertEqual(
                self.call("validate-logic", bad, "--fail-on-blocked")[0], 1
            )

    def test_explicit_design_json_and_output_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            request = root / "design.json"
            request.write_text(
                json.dumps(
                    {
                        "values": [0, 1, 1, 0],
                        "weights": [1, 2, 1, 1],
                        "strata": ["A", "A", "A", "A"],
                        "psu": ["P", "P", "Q", "Q"],
                        "unit_ids": ["SECRET1", "SECRET2", "SECRET3", "SECRET4"],
                        "metric": "proportion",
                        "design": "with_replacement_ultimate_psu",
                        "weight_type": "sampling",
                    }
                )
            )
            code, out, _ = self.call("design-estimate", request)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["estimate"], 0.6)
            self.assertNotIn("SECRET", out)
            request.write_text('{"values":[],"values":[]}')
            code, out, err = self.call("design-estimate", request)
            self.assertEqual(code, 2)
            self.assertIn("Duplicate JSON key", err)
            self.assertFalse(out)
            request.write_text(
                json.dumps(
                    {
                        "weights": [1, 2, 1, 1],
                        "cells": ["a", "a", "b", "b"],
                        "unit_ids": ["S1", "S2", "S3", "S4"],
                        "population_totals": {"a": 3, "b": 4},
                    }
                )
            )
            result = root / "calibrated.json"
            code, out, _ = self.call("poststratify", request, "-o", result)
            self.assertEqual(code, 0)
            self.assertFalse(out)
            self.assertTrue(result.exists())
            self.assertEqual(self.call("poststratify", request, "-o", result)[0], 2)
            self.assertNotIn("S1", result.read_text())

    def test_render_review_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bundle.json"
            path.write_bytes(
                export_bundle([make_snapshot(demo(), "Original", "Revised")])
            )
            code, out, _ = self.call("review-bundle", path)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["kind"], "surveyreplay-review-view")
            code, out, _ = self.call("review-bundle", path, "--format", "html")
            self.assertEqual(code, 0)
            self.assertIn("Local review report", out)
            path.write_text('{"schema":1}')
            self.assertEqual(self.call("review-bundle", path)[0], 2)
