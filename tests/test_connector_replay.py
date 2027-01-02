"""Offline HTTP fixtures through XLSForm, private storage and weighted reports."""

import io
import json
import os
import stat
import tempfile
import unittest
from http.client import HTTPResponse
from pathlib import Path
from unittest.mock import Mock, patch

from surveyreplay import ReplayError, audit, connectors
from surveyreplay.demo import form, xlsx
from surveyreplay.reports import html

HOST = "https://example.org"
TOKENS = {"KOBO_TOKEN": "fixture-kobo", "ODK_TOKEN": "fixture-odk"}
DATA = (
    b"\xef\xbb\xbfage,working,weight,contact\r\n"
    b"16,yes,2,user_001\r\n"
    b"18,yes,3,user_002\r\n"
    b"24,no,1,user_003\r\n"
    b"25,,7,user_004\r\n"
    b"19,,4,user_005\r\n"
    b"15,no,1,user_006\r\n"
)


def response(body, *, length=None, chunked=False):
    """Use the real HTTP parser without a network connection."""
    if chunked:
        header = b"Transfer-Encoding: chunked"
        body = b"%x\r\n" % len(body) + body + b"\r\n0\r\n\r\n"
    else:
        size = len(body) if length is None else length
        header = f"Content-Length: {size}".encode()
    sock = Mock()
    sock.makefile.return_value = io.BytesIO(
        b"HTTP/1.1 200 OK\r\n" + header + b"\r\n\r\n" + body
    )
    result = HTTPResponse(sock)
    result.begin()
    return result


@patch.dict(os.environ, TOKENS)
@patch("surveyreplay.connectors.HTTPSConnection")
class ConnectorReplayTests(unittest.TestCase):
    def test_private_download_to_weighted_reports(self, https):
        conn = https.return_value
        conn.getresponse.side_effect = [
            response(xlsx(form(15))),
            response(xlsx(form(18))),
            response(DATA),
            response(DATA, chunked=True),
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "private"
            forms = []
            for version in ("1", "2"):
                data = connectors.odk(HOST, "123", "youth_work", version)
                path = root / f"{version}.xlsx"
                connectors.save_private(path, data, is_form=True)
                forms.append(path.read_bytes())
            kobo = connectors.kobo(HOST, "asset", "export")
            odk = connectors.odk(HOST, "123", "youth_work")
            for source, payload in (("kobo", kobo), ("odk", odk)):
                with self.subTest(source=source):
                    path = root / f"{source}.csv"
                    connectors.save_private(path, payload)
                    self.assertEqual(path.read_bytes(), DATA)
                    if os.name == "posix":
                        self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)
                    report = audit(
                        *forms,
                        path.read_bytes(),
                        target="working",
                        positive="yes",
                        weight="weight",
                    )
                    self.check_weighted_result(report)
        self.assertEqual(conn.close.call_count, 4)

    def check_weighted_result(self, report):
        self.assertEqual(report["blocked_by"], [])
        result = report["result"]
        self.assertEqual(result["n"], 6)
        self.assertEqual(
            result["flow"],
            {"kept": 3, "entered": 0, "left": 2, "outside": 1, "unknown": 0},
        )
        for key, eligible, total, valid, positive in (
            ("before", 5, 11, 7, 5),
            ("after", 3, 8, 4, 3),
        ):
            row = result[key]
            self.assertEqual(row["eligible"], eligible)
            self.assertEqual(row["required_missing"], 1)
            self.assertEqual(row["weight_eligible"], total)
            self.assertEqual(row["weight_valid"], valid)
            self.assertEqual(row["weighted_sum"], positive)
            self.assertAlmostEqual(row["estimate"], 100 * positive / valid)
            self.assertAlmostEqual(row["bounds"][0], 100 * positive / total)
            self.assertAlmostEqual(row["bounds"][1], 100 * (positive + 4) / total)
        self.assertAlmostEqual(result["delta"], 100 * (3 / 4 - 5 / 7))
        for output in (json.dumps(report), html(report, "id"), html(report, "en")):
            for marker in (*TOKENS.values(), "user_00"):
                self.assertNotIn(marker, output)

    def test_complete_csv_rows_in_incomplete_download_are_rejected(self, https):
        # A clean row boundary can hide missing respondents from a CSV parser.
        partial = DATA.split(b"24,no")[0]
        conn = https.return_value
        conn.getresponse.side_effect = [
            response(partial, length=len(DATA)),
            response(partial, length=len(DATA)),
        ]
        with self.assertRaisesRegex(ReplayError, "Incomplete"):
            connectors.odk(HOST, "123", "youth_work")
        with self.assertRaisesRegex(ReplayError, "Incomplete"):
            connectors.kobo(HOST, "asset", "export")
        self.assertEqual(conn.close.call_count, 2)
