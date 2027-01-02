import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from surveyreplay import ReplayError, __version__
from surveyreplay.cli import main
from surveyreplay.research import (
    MAX_CAPSULE_BYTES,
    research_capsule,
    verify_research_capsule,
)


class ResearchCapsuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blob = research_capsule()

    def test_deterministic_and_manifest(self):
        self.assertEqual(self.blob, research_capsule())
        check = verify_research_capsule(self.blob)
        self.assertTrue(check["verified"])
        self.assertEqual(check["sha256"], hashlib.sha256(self.blob).hexdigest())
        with zipfile.ZipFile(io.BytesIO(self.blob)) as archive:
            self.assertEqual(archive.namelist(), sorted(archive.namelist()))
            manifest = json.loads(archive.read("manifest.json"))
            self.assertTrue(manifest["synthetic"])
            self.assertEqual(manifest["engine_version"], __version__)
            self.assertEqual(
                set(manifest["files"]), set(archive.namelist()) - {"manifest.json"}
            )
            for name, item in manifest["files"].items():
                data = archive.read(name)
                self.assertEqual(
                    item,
                    {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)},
                )
            refs = json.loads(archive.read("exact-reference.json"))
            self.assertEqual(refs["descriptive"]["weighted"]["before"], "325/7")
            self.assertEqual(refs["design"]["variance"], "2")
            raw = json.loads(archive.read("reports/unweighted.json"))
            self.assertEqual(raw["result"]["delta"], 5)
            self.assertIn(b"45%", archive.read("reports/unweighted.en.html"))
            self.assertIn(b"50%", archive.read("reports/unweighted.id.html"))

    def test_untrusted_tamper_and_size(self):
        # Even an internally consistent foreign ZIP must not pass or extract.
        other = io.BytesIO()
        with zipfile.ZipFile(other, "w") as archive:
            archive.writestr("../untrusted.txt", "not a capsule")
        for blob in (
            b"",
            b"not zip",
            self.blob[:-1],
            self.blob + b"extra",
            other.getvalue(),
            b"x" * (MAX_CAPSULE_BYTES + 1),
        ):
            with self.assertRaises(ReplayError):
                verify_research_capsule(blob)

    def test_verification_is_version_scoped(self):
        # A scientific match is not an exact archive match across versions.
        for version in ("1.5.0rc1", "1.5.0"):
            with self.subTest(version=version):
                with patch("surveyreplay.research.__version__", version):
                    historical_identity = research_capsule()
                self.assertNotEqual(historical_identity, self.blob)
                with self.assertRaises(ReplayError):
                    verify_research_capsule(historical_identity)

    def test_cli_file_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "capsule.zip"
            self.assertEqual(main(["research-bundle", "-o", str(path)]), 0)
            self.assertEqual(path.read_bytes(), self.blob)
            self.assertEqual(main(["research-verify", str(path)]), 0)
            self.assertEqual(main(["research-bundle", "-o", str(path)]), 2)
            self.assertEqual(path.read_bytes(), self.blob)
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(ReplayError):
                verify_research_capsule(Path(d))
            path.write_bytes(b"invalid")
            self.assertEqual(main(["research-verify", str(path)]), 2)
