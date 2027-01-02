"""Synthetic unit tests of the release gate; never claims an image was built."""
import datetime as dt
import hashlib
import importlib.util
import io
import json
import pathlib
import tarfile
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "verify", pathlib.Path(__file__).with_name("verify-scan-evidence.py")
)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.now = dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc)
        self.id = "sha256:" + "a" * 64
        self.lock = self.root / "core.lock"
        self.lock.write_text("pip==26.3 --hash=sha256:dummy\ndefusedxml==0.7.1 --hash=sha256:dummy\n")
        self.write("image-evidence.json", {"image_id": self.id, "version": "1.1.1"})
        self.write("db-metadata.json", {
            "Version": 2, "UpdatedAt": "2027-01-01T22:00:00Z", "NextUpdate": "2027-01-02T06:00:00Z"
        })
        self.report = {
            "Metadata": {"ImageID": self.id},
            "Results": [
                {"Class": "os-pkgs", "Packages": [{"Name": "base-files", "Version": "13"}]},
                {"Class": "lang-pkgs", "Type": "python-pkg", "Packages": [
                    {"Name": "surveyreplay", "Version": "1.1.1"},
                    {"Name": "defusedxml", "Version": "0.7.1"},
                ]},
            ],
        }
        self.sbom = {
            "bomFormat": "CycloneDX",
            "components": [{"name": "surveyreplay", "version": "1.1.1"}, {"name": "defusedxml", "version": "0.7.1"}],
        }

    def write(self, filename, data):
        (self.root / filename).write_text(json.dumps(data))

    def check(self):
        self.write("findings.json", self.report)
        self.write("sbom.cdx.json", self.sbom)
        verify.validate_report(self.root, self.lock, self.now)

    def test_valid_complete_report(self):
        self.check()

    def test_stale_database_fails(self):
        self.write("db-metadata.json", {
            "Version": 2, "UpdatedAt": "2026-12-30T00:00:00Z", "NextUpdate": "2027-01-01T00:00:00Z"
        })
        with self.assertRaisesRegex(ValueError, "stale"):
            self.check()

    def test_incomplete_inventory_fails(self):
        self.report["Results"][0]["Packages"] = []
        with self.assertRaisesRegex(ValueError, "missing complete OS/Python"):
            self.check()

    def test_leftover_installer_or_vendored_packages_fail(self):
        self.report["Results"][1]["Packages"].append({"Name": "pip", "Version": "26.3"})
        with self.assertRaisesRegex(ValueError, "differs from exact locked"):
            self.check()

    def test_wrong_scan_image_fails(self):
        self.report["Metadata"]["ImageID"] = "sha256:" + "b" * 64
        with self.assertRaisesRegex(ValueError, "image ID mismatch"):
            self.check()

    def test_missing_sbom_component_fails(self):
        self.sbom["components"].pop()
        with self.assertRaisesRegex(ValueError, "SBOM missing"):
            self.check()

    def test_high_unfixed_is_not_ignored(self):
        self.report["Results"][0]["Vulnerabilities"] = [
            {"Severity": "HIGH", "VulnerabilityID": "synthetic", "PkgName": "base-files"}
        ]
        with self.assertRaisesRegex(ValueError, "unresolved critical/high/unknown"):
            self.check()

    def test_secret_fails(self):
        self.report["Results"][1]["Secrets"] = [{"RuleID": "synthetic"}]
        self.report["Results"][1]["Secrets"][0]["Match"] = "synthetic-private-marker"
        with self.assertRaisesRegex(ValueError, "possible secret"):
            self.check()
        summary = (self.root / "scan-summary.json").read_text()
        self.assertNotIn("synthetic-private-marker", summary)
        self.assertEqual(json.loads(summary)["secret_finding_count"], 1)
        self.assertEqual(json.loads(summary)["strict_gate"], "NO-GO")

    def test_config_digest_matches(self):
        config = {
            "os": "linux", "architecture": "amd64",
            "config": {
                "User": "10001:10001", "Entrypoint": ["/opt/surveyreplay/bin/surveyreplay"],
                "Cmd": ["demo"], "Labels": {
                    "org.opencontainers.image.base.name": "docker.io/library/python:3.12-slim-trixie@sha256:" + "b" * 64,
                    "org.opencontainers.image.version": "1.1.1",
                    "io.github.wauprianto.surveyreplay.source-tree": "c" * 40,
                    "io.github.wauprianto.surveyreplay.context-sha256": "d" * 64,
                }
            }
        }
        config_bytes = json.dumps(config).encode()
        exact_id = "sha256:" + hashlib.sha256(config_bytes).hexdigest()
        archive = self.root / "synthetic.tar"
        with tarfile.open(archive, "w") as handle:
            for name, data in [
                ("manifest.json", json.dumps([{"Config": "config.json", "Layers": []}]).encode()),
                ("config.json", config_bytes),
            ]:
                member = tarfile.TarInfo(name)
                member.size = len(data)
                handle.addfile(member, io.BytesIO(data))
        target = self.root / "archive-evidence.json"
        self.assertEqual(verify.check_archive(archive, exact_id, target)["image_id"], exact_id)
        with self.assertRaisesRegex(ValueError, "does not match inspected"):
            verify.check_archive(archive, self.id, target)


if __name__ == "__main__":
    unittest.main()
