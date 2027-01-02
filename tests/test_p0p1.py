"""Adversarial synthetic integrity and disclosure regression checks."""

import io
import json
import os
import unittest
import zipfile
from email.message import Message
from fractions import Fraction
from unittest.mock import patch

import httpx
from openpyxl import Workbook

from surveyreplay import ReplayError, audit, connectors, load_form
from surveyreplay.demo import form, sample, xlsx
from surveyreplay.forms import responses
from surveyreplay.logic import compile_rule, evaluate
from surveyreplay.reports import render
from surveyreplay.studio import app


def simple(kind="integer", **kwargs):
    return json.dumps({"survey": [{"name": "x", "type": kind, **kwargs}]}).encode()


def workbook_bytes(book):
    stream = io.BytesIO()
    book.save(stream)
    return stream.getvalue()


def replace_xml(data, file, old, new):
    stream = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(stream, "w") as dest:
        for part in src.infolist():
            payload = src.read(part)
            if part.filename == file:
                assert old in payload
                payload = payload.replace(old, new)
            dest.writestr(part.filename, payload)
    return stream.getvalue()


class NumericIntegrity(unittest.TestCase):
    def test_integer_collision_no_false_positive(self):
        f = simple()
        result = audit(
            f, f, b"x\n9007199254740992\n", target="x", positive="9007199254740993"
        )["result"]
        self.assertEqual(result["before"]["estimate"], 0)
        self.assertEqual(result["before"]["valid"], 1)

    def test_underflow_no_false_zero(self):
        f = simple("decimal")
        report = audit(f, f, b"x\n1e-400\n", target="x", positive="0")
        self.assertEqual(report["result"]["before"]["estimate"], 0)
        self.assertEqual(report["result"]["before"]["valid"], 1)
        self.assertEqual(evaluate(compile_rule("1e-400 > 0"), {}), True)
        with self.assertRaisesRegex(ReplayError, "safe JSON numeric range"):
            audit(f, f, b"x\n1e-400\n", target="x")

    def test_exact_rule_and_weighted_outcomes(self):
        self.assertIs(evaluate(compile_rule("0.1 + 0.2 = 0.3"), {}), True)
        self.assertIs(
            evaluate(compile_rule("9007199254740992 != 9007199254740993"), {}), True
        )
        self.assertEqual(evaluate(compile_rule("(-7) mod 3"), {}), -1)
        a = simple("decimal")
        data = b"x,w,g\n0.1,0.1,A\n0.3,0.2,A\n,0.3,B\n"
        r = audit(a, a, data, target="x", weight="w", group="g")["result"]
        expected = (
            Fraction("0.1") * Fraction("0.1") + Fraction("0.3") * Fraction("0.2")
        ) / Fraction("0.3")
        self.assertAlmostEqual(r["before"]["estimate"], float(expected))
        self.assertEqual(r["before"]["missing"], 1)
        self.assertEqual(r["delta"], 0)
        self.assertEqual(r["before"]["weight_eligible"], 0.6)

    def test_invalid_literal_or_fractional_integer_positive(self):
        with self.assertRaises(ReplayError):
            compile_rule("1e999999999")
        f = simple("integer")
        with self.assertRaisesRegex(ReplayError, "numeric positive"):
            audit(f, f, b"x\n1\n", target="x", positive="1.5")


class FormAndCSVIntegrity(unittest.TestCase):
    def test_duplicate_json_normalized_fields(self):
        for obj in (
            b'{"survey":[{"type":"integer","type":"decimal","name":"x"}]}',
            b'{"survey":[{"type":"integer"," type":"decimal","name":"x"}]}',
            b'{"survey":[],"survey":[]}',
            b'{"survey":[{"type":"integer","name":"x","bad":NaN}]}',
        ):
            with self.subTest(obj=obj), self.assertRaises(ReplayError):
                load_form(obj)
        with self.assertRaises(ReplayError):
            load_form(
                {"survey": [{"type": "integer", " type": "decimal", "name": "x"}]}
            )

    def test_csv_header_and_width(self):
        self.assertEqual(responses(b'"a,b";"c,d"\nx;y\n'), [{"a,b": "x", "c,d": "y"}])
        self.assertEqual(responses(b'"a,b",c\nx,y\n'), [{"a,b": "x", "c": "y"}])
        for data in (
            b"a,b;c\nx,y;z\n",
            b'a"b,c\nx,y\n',
            b"a,b\nx\n",
            b"a,b,\nx,y,\n",
            b"a, a\nx,y\n",
        ):
            with self.subTest(data=data), self.assertRaises(ReplayError):
                responses(data)

    def test_workbook_duplicate_normalized_title(self):
        book = Workbook()
        book.active.title = "survey"
        book.active.append(["type", "name"])
        book.active.append(["integer", "x"])
        book.create_sheet(" survey ")
        with self.assertRaisesRegex(ReplayError, "Duplicate normalized"):
            load_form(workbook_bytes(book))

    def test_workbook_false_dimensions_and_precision(self):
        book = Workbook()
        book.active.append(["x"])
        book.active.append([1.5])
        raw = workbook_bytes(book)
        xml = "xl/worksheets/sheet1.xml"
        changed = replace_xml(raw, xml, b"<v>1.5</v>", b"<v>1e-400</v>")
        with self.assertRaisesRegex(ReplayError, "precision loss"):
            responses(changed)
        changed = replace_xml(raw, xml, b'ref="A1:A2"', b'ref="A1:A1"')
        self.assertEqual(responses(changed), [{"x": "1.5"}])
        changed = replace_xml(raw, xml, b'r="A2"', b'r="XFD2"')
        with self.assertRaisesRegex(ReplayError, "coordinate"):
            responses(changed)


class ComparabilityAndPrivacy(unittest.TestCase):
    def test_form_id_mismatch_withholds_deltas(self):
        a, b = form(15), form(18)
        b["settings"]["form_id"] = "different-form"
        report = audit(
            xlsx(a), xlsx(b), sample(), target="working", positive="yes", group="area"
        )
        self.assertIn("form_id", report["warnings"])
        self.assertIsNone(report["result"]["delta"])
        self.assertTrue(all(g["delta"] is None for g in report["groups"]))
        self.assertIn("withheld", render(report, "text").decode())

    def test_group_threshold_withholds_all_labels_and_cells(self):
        f = simple("decimal")
        data = b"x,g\n1,PRIVATE_SINGLE\n2,Large\n3,Large\n4,Large\n"
        report = audit(f, f, data, target="x", group="g", min_group_size=2)
        self.assertEqual(report["groups"], [])
        self.assertIn("small_groups", report["warnings"])
        self.assertNotIn("PRIVATE_SINGLE", render(report, "json").decode())
        self.assertNotIn("PRIVATE_SINGLE", render(report, "html").decode())
        self.assertEqual(
            audit(f, f, data, target="x", group="g")["groups"][0]["label"],
            "PRIVATE_SINGLE",
        )
        with self.assertRaises(ReplayError):
            audit(f, f, data, target="x", min_group_size=2)


class LocalBoundary(unittest.IsolatedAsyncioTestCase):
    async def test_loopback_origin_and_duplicate_fields(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://127.0.0.1",
            headers={"X-Replay": "studio"},
        ) as client:
            self.assertEqual(
                (
                    await client.post(
                        "/run",
                        data={"mode": "example"},
                        headers={"Origin": "https://untrusted.example"},
                    )
                ).status_code,
                403,
            )
            self.assertEqual(
                (
                    await client.post(
                        "/run",
                        content="mode=example",
                        headers={
                            "Content-Length": "1",
                            "Content-Type": "application/x-www-form-urlencoded",
                        },
                    )
                ).status_code,
                413,
            )
            self.assertEqual(
                (
                    await client.post(
                        "/run",
                        content="mode=example&mode=example",
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )
                ).status_code,
                422,
            )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("192.0.2.1", 123)),
            base_url="http://127.0.0.1",
        ) as client:
            self.assertEqual((await client.get("/")).status_code, 403)


class ConnectorBudget(unittest.TestCase):
    @patch.dict(os.environ, {"KOBO_TOKEN": "test-token"})
    @patch("surveyreplay.connectors.HTTPSConnection")
    def test_timeout_and_no_credential_leak(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.headers = Message()
        response.length = None
        response.chunked = False
        response.read1.side_effect = [b"x\n1\n", b""]
        with (
            patch("surveyreplay.connectors.time.monotonic", side_effect=[0, 1, 61]),
            self.assertRaisesRegex(ReplayError, "time budget"),
        ):
            connectors.kobo("https://example.org", "a", "b")
        client.close.assert_called()
        client.request.side_effect = OSError("test-token")
        with self.assertRaises(ReplayError) as error:
            connectors.kobo("https://example.org", "a", "b")
        self.assertNotIn("test-token", str(error.exception))


class DependencyAuditPolicy(unittest.TestCase):
    def test_scoped_exception(self):
        from tools.check_dependency_audit import check

        report = {
            "dependencies": [
                {
                    "name": "pillow",
                    "version": "13.0.0",
                    "vulns": [
                        {
                            "id": "GHSA-rr9w-vmjp-9cg9",
                            "aliases": ["CVE-2026-137940"],
                            "fix_versions": [],
                        }
                    ],
                }
            ]
        }
        check(report, "studio", 1)
        for profile in ("core",):
            with self.assertRaises(ValueError):
                check(report, profile, 1)
        report["dependencies"][0]["vulns"][0]["fix_versions"] = ["13.1.0"]
        with self.assertRaises(ValueError):
            check(report, "studio", 1)
        with self.assertRaises(ValueError):
            check(
                {"dependencies": [{"name": "package", "skip_reason": "lookup failed"}]},
                "studio",
                0,
            )
