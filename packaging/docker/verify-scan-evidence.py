"""Strict local release gate; no ignore lists, network or source mutation."""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tarfile
import tomllib


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def name(value):
    return re.sub(r"[-_.]+", "-", value).lower()


def check_archive(archive, expected_id, target):
    """Bind the exact single image archive config bytes to Docker's immutable ID."""
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", expected_id):
        raise ValueError("Invalid local image ID")
    with tarfile.open(archive, "r:*") as handle:
        manifest = json.load(handle.extractfile("manifest.json"))
        if len(manifest) != 1:
            raise ValueError("Expected exactly one saved local image")
        config_path = manifest[0]["Config"]
        member = handle.getmember(config_path)
        if not member.isfile() or member.size > 1024 * 1024:
            raise ValueError("Invalid image configuration member")
        config_bytes = handle.extractfile(member).read()
    actual = "sha256:" + hashlib.sha256(config_bytes).hexdigest()
    if actual != expected_id:
        raise ValueError("Saved image config digest does not match inspected image ID")
    image = json.loads(config_bytes)
    config = image["config"]
    labels = config.get("Labels", {})
    if (
        image["os"] != "linux"
        or image["architecture"] not in {"amd64", "arm64"}
        or config.get("User") != "10001:10001"
        or config.get("ExposedPorts")
        or config.get("Entrypoint") != ["/opt/surveyreplay/bin/surveyreplay"]
        or config.get("Cmd") != ["demo"]
    ):
        raise ValueError("Not the reviewed restricted CLI core image")
    base = labels.get("org.opencontainers.image.base.name", "")
    if not re.fullmatch(r"docker\.io/library/python:3\.12-slim-(bookworm|trixie)@sha256:[a-f0-9]{64}", base):
        raise ValueError("Missing exact reviewed base pin")
    tree = labels.get("io.github.wauprianto.surveyreplay.source-tree", "")
    context = labels.get("io.github.wauprianto.surveyreplay.context-sha256", "")
    version = labels.get("org.opencontainers.image.version", "")
    if not (
        re.fullmatch(r"[a-f0-9]{40}", tree)
        and re.fullmatch(r"[a-f0-9]{64}", context)
        and re.fullmatch(r"[0-9A-Za-z.+!-]+", version)
    ):
        raise ValueError("Missing source tree, context or package version evidence")
    with archive.open("rb") as stream:
        archive_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    data = {
        "image_id": expected_id,
        "archive_sha256": archive_hash,
        "os": image["os"],
        "architecture": image["architecture"],
        "base": base,
        "source_tree": tree,
        "source_commit": labels.get("org.opencontainers.image.revision"),
        "context_sha256": context,
        "version": version,
    }
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    return data


def bind_source(evidence_path, repository, lock_output):
    identity = read_json(evidence_path)
    tree = identity["source_tree"]
    if not re.fullmatch(r"[a-f0-9]{40}", tree):
        raise ValueError("Invalid source tree")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repository), *args])
    commit = identity.get("source_commit")
    if commit is not None:
        if not re.fullmatch(r"[a-f0-9]{40}", commit):
            raise ValueError("Invalid source commit")
        if git("rev-parse", f"{commit}^{{tree}}").decode().strip() != tree:
            raise ValueError("Source commit does not resolve to recorded tree")
    version = tomllib.loads(git("show", f"{tree}:pyproject.toml").decode())["project"]["version"]
    dockerfile = git("show", f"{tree}:packaging/docker/Dockerfile").decode()
    bases = re.findall(r"^FROM (docker.io/library/python:[^\s]+@sha256:[a-f0-9]{64}) AS base$", dockerfile, re.M)
    if version != identity["version"] or bases != [identity["base"]]:
        raise ValueError("Source base pin or version differs from saved image")
    lock_output.write_bytes(git("show", f"{tree}:packaging/docker/core.lock"))


def db_fresh(db, now):
    updated = dt.datetime.fromisoformat(db["UpdatedAt"].replace("Z", "+00:00"))
    due = dt.datetime.fromisoformat(db["NextUpdate"].replace("Z", "+00:00"))
    return db.get("Version") == 2 and updated <= now < due


def validate_report(report_dir, lock_path, now=None):
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    identity = read_json(report_dir / "image-evidence.json")
    db = read_json(report_dir / "db-metadata.json")
    findings = read_json(report_dir / "findings.json")
    sbom = read_json(report_dir / "sbom.cdx.json")
    results = findings.get("Results", [])
    errors = []
    if not db_fresh(db, now):
        errors.append("vulnerability database missing/future/stale")
    image_id = findings.get("Metadata", {}).get("ImageID")
    if image_id != identity["image_id"]:
        errors.append("Trivy report image ID mismatch")
    os_inventory = [p for r in results if r.get("Class") == "os-pkgs" for p in r.get("Packages") or []]
    py_inventory = [
        p for r in results
        if r.get("Class") == "lang-pkgs" and r.get("Type") == "python-pkg"
        for p in r.get("Packages") or []
    ]
    if not os_inventory or not py_inventory:
        errors.append("missing complete OS/Python package inventory")
    observed = collections.defaultdict(set)
    for package in py_inventory:
        observed[name(package["Name"])].add(package["Version"])
    expected = {"surveyreplay": identity["version"]}
    for line in lock_path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            package, version = line.split()[0].split("==", 1)
            if name(package) != "pip":
                expected[name(package)] = version
    if dict(observed) != {package: {version} for package, version in expected.items()}:
        errors.append("Python inventory differs from exact locked CLI core (including any leftover pip or vendored packages)")
    components = {
        (name(c["name"]), str(c.get("version", "")))
        for c in sbom.get("components", []) if isinstance(c.get("name"), str)
    }
    if sbom.get("bomFormat") != "CycloneDX" or not all((n, v) in components for n, v in expected.items()):
        errors.append("CycloneDX SBOM missing required core packages")
    vulnerabilities = [v for r in results for v in r.get("Vulnerabilities") or []]
    secrets = [v for r in results for v in r.get("Secrets") or []]
    counts = collections.Counter(v.get("Severity", "UNKNOWN") for v in vulnerabilities)
    print("Complete package-advisory counts:", dict(counts), "Secret scanner findings:", len(secrets))
    for value in vulnerabilities:
        if value.get("Severity") not in {"LOW", "MEDIUM"}:
            print(
                value.get("VulnerabilityID"), value.get("PkgName"), value.get("Severity", "UNKNOWN"),
                value.get("Status"), value.get("FixedVersion") or "no-listed-fix",
            )
    if secrets:
        errors.append("possible secret finding, review locally")
    if any(level not in {"LOW", "MEDIUM"} for level in counts):
        errors.append("unresolved critical/high/unknown severity; no suppression")
    # Public CI evidence contains advisory identifiers and package metadata only.
    # Never include raw secret records, excerpts, paths, environment or image config.
    summary = {
        "image_id": identity["image_id"],
        "source_tree": identity["source_tree"] if "source_tree" in identity else None,
        "database_fresh": db_fresh(db, now),
        "database_updated_at": db.get("UpdatedAt"),
        "database_next_update": db.get("NextUpdate"),
        "os_package_count": len(os_inventory),
        "python_packages": {k: sorted(v) for k, v in sorted(observed.items())},
        "advisory_counts": dict(counts),
        "secret_finding_count": len(secrets),
        "advisories": [
            {key: v.get(key) for key in (
                "VulnerabilityID", "PkgName", "InstalledVersion", "Severity",
                "Status", "FixedVersion", "SeveritySource"
            )}
            for v in vulnerabilities
        ],
        "sbom_sha256": hashlib.sha256((report_dir / "sbom.cdx.json").read_bytes()).hexdigest(),
        "findings_sha256": hashlib.sha256((report_dir / "findings.json").read_bytes()).hexdigest(),
        "strict_gate": "NO-GO" if errors else "PASS",
        "gate_reasons": errors,
    }
    (report_dir / "scan-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    if errors:
        raise ValueError("NO-GO: " + "; ".join(errors))
    print("Strict machine gate passed; lower-severity findings and final source/image review still require human review.")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 5 and sys.argv[1] == "archive":
            check_archive(pathlib.Path(sys.argv[2]), sys.argv[3], pathlib.Path(sys.argv[4]))
        elif len(sys.argv) == 5 and sys.argv[1] == "source":
            bind_source(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4]))
        elif len(sys.argv) == 4 and sys.argv[1] == "report":
            validate_report(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
        else:
            raise ValueError("Usage: verify-scan-evidence.py archive ARCHIVE ID EVIDENCE | source EVIDENCE REPO LOCK_OUTPUT | report REPORT_DIR CORE_LOCK")
    except (ValueError, KeyError, TypeError, OSError, tarfile.TarError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
