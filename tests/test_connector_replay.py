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


def raw_response(body, header, *, begin=True):
    """Use the real HTTP parser without a network connection."""
    sock = Mock()
    sock.makefile.return_value = io.BytesIO(
        b"HTTP/1.1 200 OK\r\n" + header + b"\r\n\r\n" + body
    )
    result = HTTPResponse(sock)
    if begin:
        result.begin()
    return result


def response(body, *, length=None, chunked=False):
    """Use the real HTTP parser without a network connection."""
    if chunked:
        header = b"Transfer-Encoding: chunked"
        body = b"%x\r\n" % len(body) + body + b"\r\n0\r\n\r\n"
    else:
        size = len(body) if length is None else length
        header = f"Content-Length: {size}".encode()
    return raw_response(body, header)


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

    def test_ambiguous_or_unsupported_http_framing_fails_closed(self, https):
        size = str(len(DATA)).encode()
        cases = (
            (b"Content-Length: invalid-framing-secret", DATA),
            (b"Content-Length: -1", DATA),
            (b"Content-Length: +" + size, DATA),
            (b"Content-Length: 1_00", DATA),
            (b"Content-Length:", DATA),
            (b"Content-Length: " + b"9" * 5000, DATA),
            (b"Content-Length: " + size + b", " + size, DATA),
            (b"Content-Length: " + size + b"\r\nContent-Length: " + size, DATA),
            (b"Content-Length: " + size + b"\r\nContent-Length: 999", DATA),
            (b"Content-Length : " + size, DATA),
            (b"Transfer-Encoding: gzip", DATA),
            (b"Transfer-Encoding: identity", DATA),
            (b"Content-Length: 1\r\n 2", DATA),
            (b"Transfer-Encoding: gzip, chunked", DATA),
            (b"Transfer-Encoding: chunked, chunked", DATA),
            (b"Transfer-Encoding: chunked\r\nTransfer-Encoding: gzip", DATA),
            (
                b"Transfer-Encoding: chunked\r\nContent-Length: " + size,
                b"%x\r\n" % len(DATA) + DATA + b"\r\n0\r\n\r\n",
            ),
        )
        conn = https.return_value
        for header, body in cases:
            with self.subTest(framing=header[:100]):
                for download in (
                    lambda: connectors.kobo(HOST, "asset", "export"),
                    lambda: connectors.odk(HOST, "123", "youth_work"),
                ):
                    raw = raw_response(body, header, begin=False)

                    def begin_response(raw=raw):
                        # Match HTTPConnection.getresponse: the real parser
                        # runs inside the download and closes on parse error.
                        try:
                            raw.begin()
                        except Exception:
                            raw.close()
                            raise
                        return raw

                    conn.getresponse.side_effect = begin_response
                    with self.assertRaises(ReplayError) as caught:
                        download()
                    self.assertNotIn("fixture-", str(caught.exception))
                    self.assertNotIn("invalid-framing-secret", str(caught.exception))
                    self.assertTrue(raw.isclosed())
        self.assertEqual(conn.close.call_count, len(cases) * 2)

    def test_supported_framing_and_truncated_chunks(self, https):
        conn = https.return_value
        size = str(len(DATA)).encode()
        chunk = b"%x\r\n" % len(DATA) + DATA + b"\r\n"
        valid = (
            (b"Content-Length: 000" + size, DATA),
            (b"Content-Length: " + size + b" \t", DATA),
            (b"Transfer-Encoding: Chunked", chunk + b"0\r\n\r\n"),
            (b"Connection: close", DATA),
        )
        for header, body in valid:
            conn.getresponse.return_value = raw_response(body, header)
            self.assertEqual(connectors.odk(HOST, "123", "youth_work"), DATA)
        for incomplete in (chunk, b"%x\r\n" % (len(DATA) + 10) + DATA):
            conn.getresponse.return_value = raw_response(
                incomplete, b"Transfer-Encoding: chunked"
            )
            with self.assertRaises(ReplayError):
                connectors.odk(HOST, "123", "youth_work")
        self.assertEqual(conn.close.call_count, len(valid) + 2)

    def test_size_limit_before_and_during_body_read(self, https):
        conn = https.return_value
        with patch("surveyreplay.connectors.MAX_FILE", len(DATA)):
            conn.getresponse.return_value = response(DATA)
            self.assertEqual(connectors.odk(HOST, "123", "youth_work"), DATA)
            oversized = (
                response(DATA, length=len(DATA) + 1),
                raw_response(DATA + b"x", b"Connection: close"),
                response(DATA + b"x", chunked=True),
            )
            for raw in oversized:
                with self.subTest(chunked=raw.chunked, length=raw.length):
                    conn.getresponse.return_value = raw
                    with self.assertRaisesRegex(ReplayError, "over 16 MiB"):
                        connectors.odk(HOST, "123", "youth_work")
                    self.assertTrue(raw.isclosed())
        self.assertEqual(conn.close.call_count, 4)

    def test_header_parser_valueerror_is_private_and_connection_closed(self, https):
        conn = https.return_value
        conn.getresponse.side_effect = ValueError("private-framing-secret")
        with self.assertRaisesRegex(
            ReplayError, "Invalid HTTP response framing"
        ) as err:
            connectors.odk(HOST, "123", "youth_work")
        self.assertNotIn("private-framing-secret", str(err.exception))
        self.assertEqual(conn.close.call_count, 1)
