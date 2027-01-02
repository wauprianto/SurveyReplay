import io
import json
import os
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from unittest.mock import patch

import httpx
from pypdf import PdfReader

from surveyreplay import ReplayError, audit, connectors
from surveyreplay.cli import main
from surveyreplay.demo import demo, form, sample, xlsx
from surveyreplay.reports import html, render
from surveyreplay.studio import app


class ReportTests(unittest.TestCase):
    def test_static_outputs(self):
        obj = demo(group="area", weight="weight")
        for lang, text in [("en", "Indicator impact"), ("id", "Dampak pada indikator")]:
            self.assertIn(text, html(obj, lang))
            self.assertNotIn("<script", html(obj, lang))
            doc = PdfReader(io.BytesIO(render(obj, "pdf", lang)))
            content = "".join(p.extract_text() for p in doc.pages)
            self.assertIn(text, content)
            self.assertIn(obj["sha256"]["data"], content)
            self.assertEqual(json.loads(render(obj, "json", lang)), obj)

    def test_no_raw_values_and_escape(self):
        a, b = form(15), form(18)
        b["survey"][1]["label"] = "<script>alert('bad')</script>"
        obj = audit(
            xlsx(a),
            xlsx(b),
            b"age,working,name\n18,yes,SecretName",
            target="working",
            positive="yes",
        )
        out = html(obj)
        self.assertNotIn("<script", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("SecretName", out)
        self.assertNotIn("SecretName", render(obj, "json").decode())
        self.assertIn("withheld", out)

    def test_diff_only(self):
        obj = audit(xlsx(form(15)), xlsx(form(18)))
        for fmt in ["html", "pdf", "json", "text"]:
            self.assertGreater(len(render(obj, fmt, "id")), 80)
        self.assertIsNone(obj["result"])

    def test_empty_estimate(self):
        obj = audit(
            xlsx(form(15)),
            xlsx(form(18)),
            b"age,working\n15,no",
            target="working",
            positive="yes",
        )
        self.assertIn("—", html(obj))
        self.assertIsNone(json.loads(render(obj, "json"))["result"]["delta"])

    def test_cli_outputs_exit_codes_and_no_overwrite(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            folder = Path(tmp)
            self.assertEqual(main(["examples", tmp]), 0)
            self.assertEqual(main(["examples", tmp]), 2)
            files = [
                str(folder / name)
                for name in ("before.xlsx", "after.xlsx", "responses.csv")
            ]
            self.assertEqual(main(["diff", *files[:2], "--fail-on", "change"]), 1)
            self.assertEqual(main(["diff", *files[:2], "--fail-on", "critical"]), 0)
            out = folder / "a.json"
            cmd = [
                "run",
                *files,
                "--positive",
                "yes",
                "--target",
                "working",
                "--format",
                "json",
                "-o",
                str(out),
            ]
            self.assertEqual(main(cmd), 0)
            self.assertEqual(json.loads(out.read_bytes())["result"]["delta"], 5)
            self.assertEqual(main(cmd), 2)
            self.assertEqual(main(["demo", "--format", "pdf"]), 2)
            self.assertEqual(main(["demo", "--lang", "id", "--fail-on", "warning"]), 0)


class ConnectorTests(unittest.TestCase):
    @patch.dict(os.environ, {"KOBO_TOKEN": "fake", "ODK_TOKEN": "fake"})
    @patch("surveyreplay.connectors.HTTPSConnection")
    def test_requests(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.headers = Message()
        response.length = None
        response.chunked = False
        response.read1.side_effect = [sample(), b"", sample(), b"", sample(), b""]
        host = "https://survey.example.org"
        self.assertEqual(connectors.kobo(host, "abc", "s01"), sample())
        client.request.assert_called_with(
            "GET",
            "/api/v2/assets/abc/export-settings/s01/data.csv",
            headers={"Authorization": "Token fake"},
        )
        connectors.odk(host, "1", "survey")
        client.request.assert_called_with(
            "GET",
            "/v1/projects/1/forms/survey/submissions.csv",
            headers={"Authorization": "Bearer fake"},
        )
        connectors.odk(host, "1", "survey", "2")
        client.request.assert_called_with(
            "GET",
            "/v1/projects/1/forms/survey/versions/2.xlsx",
            headers={"Authorization": "Bearer fake"},
        )

    @patch.dict(os.environ, {"KOBO_TOKEN": "fake"})
    @patch("surveyreplay.connectors.HTTPSConnection")
    def test_no_redirects(self, connection):
        client = connection.return_value
        client.getresponse.return_value.status = 302
        with self.assertRaisesRegex(ReplayError, "302"):
            connectors.kobo("https://example.org", "abc", "xyz")
        self.assertEqual(client.request.call_count, 1)
        client.close.assert_called()

    @patch.dict(os.environ, {}, clear=True)
    def test_no_secret_or_untrusted_origin(self):
        for host in [
            "http://example.org",
            "https://u@example.org",
            "https://example.org/path",
            "https://example.org?query",
            "https://example.org",
        ]:
            with self.assertRaises(ReplayError):
                connectors.odk(host, "1", "survey")
        with self.assertRaises(ReplayError):
            connectors.kobo("https://example.org", "abc", "../")

    def test_private_download_file(self):
        with tempfile.TemporaryDirectory() as base:
            path = Path(base) / "private" / "data.csv"
            connectors.save_private(path, sample())
            if os.name != "nt":
                self.assertEqual(path.stat().st_mode & 0o077, 0)
            with self.assertRaises(FileExistsError):
                connectors.save_private(path, sample())


class StudioTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.http = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://127.0.0.1",
            headers={"X-Replay": "studio"},
        )

    async def asyncTearDown(self):
        await self.http.aclose()

    async def test_locale_and_assets(self):
        home = await self.http.get("/?lang=id")
        self.assertIn("Dampak pada indikator", home.text)
        self.assertIn("no-store", home.headers["cache-control"])
        for path in ["/studio.js", "/style.css"]:
            self.assertEqual((await self.http.get(path)).status_code, 200)
        archive = await self.http.get("/examples.zip")
        with zipfile.ZipFile(io.BytesIO(archive.content)) as files:
            self.assertEqual(files.read("responses.csv"), sample())

    async def test_scenario(self):
        r = await self.http.post(
            "/run", data={"mode": "example", "age": "18", "fmt": "json"}
        )
        self.assertEqual(r.json()["result"]["delta"], 5)
        bad = await self.http.post("/run", data={"mode": "example", "age": "10"})
        self.assertEqual(bad.status_code, 422)

    async def test_multipart_run(self):
        files = {
            "before": ("a.xlsx", xlsx(form(15))),
            "after": ("b.xlsx", xlsx(form(18))),
            "data": ("records.csv", sample()),
        }
        for fmt in ["json", "html", "pdf", "fragment"]:
            r = await self.http.post(
                "/run",
                files=files,
                data={"target": "working", "positive": "yes", "fmt": fmt},
            )
            self.assertEqual(r.status_code, 200)
            if fmt == "json":
                self.assertEqual(r.json()["result"], demo()["result"])
            if fmt == "pdf":
                self.assertTrue(r.content.startswith(b"%PDF-"))
        bad = await self.http.post("/run", files=files)
        self.assertEqual(bad.status_code, 422)

    async def test_guard(self):
        self.assertEqual(
            (await self.http.get("/", headers={"Host": "example.org"})).status_code, 400
        )
        for headers in [{"X-Replay": ""}, {"Sec-Fetch-Site": "cross-site"}]:
            r = await self.http.post("/run", data={"mode": "example"}, headers=headers)
            self.assertEqual(r.status_code, 403)
