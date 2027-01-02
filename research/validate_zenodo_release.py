"""Validate metadata and archive of the immutable 1.1.1 SurveyReplay release.

Inputs are explicit local files. Does not contact external services or deposit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import stat
import subprocess
import tarfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import jsonschema
import yaml
from referencing import Registry

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "docs" / "expansion"
COMMIT = "d763973d54fe7b47056e743f63e7c8a5062c6844"
TREE = "bcf6c39096fb33ea54bd8a7990cd09b6e8e273b6"
VERSION = "1.1.1"
SDIST_SHA = "eb200fff46b590027f90aa816e952f398a77ea0e85247b379446aaff21671630"
WHEEL_SHA = "38c2ed90f7c7ad158204a72e6560794a3e63326ba98c23380430aa8693c765bc"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def verify(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(name):
    path = PurePosixPath(name)
    verify(
        bool(path.parts)
        and not path.is_absolute()
        and ".." not in path.parts
        and ".git" not in path.parts
        and "\\" not in name
        and not any(ord(c) < 32 for c in name),
        f"Unsafe archive path: {name}",
    )
    return path


def zip_files(path, *, strip_root):
    result = {}
    roots = set()
    with ZipFile(path) as archive:
        verify(archive.testzip() is None, "ZIP CRC verification failed")
        for member in archive.infolist():
            source = safe_path(member.filename)
            roots.add(source.parts[0])
            verify(member.file_size <= 10_000_000, "Unexpected ZIP file size")
            if member.is_dir():
                continue
            mode = member.external_attr >> 16
            verify(not stat.S_ISLNK(mode), "ZIP contains symlink")
            name = "/".join(source.parts[1:]) if strip_root else str(source)
            verify(
                bool(name) and name not in result, f"Empty or duplicate path: {name}"
            )
            result[name] = archive.read(member)
    if strip_root:
        verify(len(roots) == 1, "ZIP lacks a single source root")
    return result


def validate_metadata(schema_path, metadata):
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.validators.validator_for(schema)
    validator.check_schema(schema)
    validator(schema, registry=Registry()).validate(metadata)
    print(f"Schema {schema_path.name}: SHA256 {digest(schema_path.read_bytes())} OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "zenodo-schema",
        "cff-schema",
        "source-zip",
        "github-zip",
        "sdist",
        "wheel",
    ):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    verify(
        git("rev-parse", f"{COMMIT}^{{tree}}").decode().strip() == TREE,
        "Git tree mismatch",
    )
    tracked = {}
    for item in git("ls-tree", "-rz", COMMIT).split(b"\0"):
        if not item:
            continue
        descriptor, filename = item.split(b"\t", 1)
        mode, kind, oid = descriptor.decode().split()
        verify(
            kind == "blob" and mode in ("100644", "100755"),
            "Unexpected Git tree member",
        )
        filename = filename.decode()
        safe_path(filename)
        tracked[filename] = git("cat-file", "blob", oid)
    for path in (args.source_zip, args.github_zip):
        entries = zip_files(path, strip_root=True)
        verify(entries == tracked, f"Git tree path/content mismatch: {path.name}")
        print(
            f"{path.name}: {len(entries)} exact Git blobs, SHA256 {digest(path.read_bytes())}"
        )
    for path, expected in ((args.sdist, SDIST_SHA), (args.wheel, WHEEL_SHA)):
        verify(
            digest(path.read_bytes()) == expected,
            f"Registry checksum mismatch: {path.name}",
        )
    wheel = zip_files(args.wheel, strip_root=False)
    package = {
        name.removeprefix("src/"): data
        for name, data in tracked.items()
        if name.startswith("src/surveyreplay/")
    }
    verify(
        {name: data for name, data in wheel.items() if name.startswith("surveyreplay/")}
        == package,
        "Wheel package mismatch",
    )
    sdist = {}
    with tarfile.open(args.sdist, "r:gz") as archive:
        for member in archive:
            name = str(safe_path(member.name))
            verify(member.isfile() or member.isdir(), "Unexpected sdist member type")
            verify(member.size <= 10_000_000, "Unexpected sdist member size")
            if member.isfile() and name.startswith(
                f"surveyreplay-{VERSION}/src/surveyreplay/"
            ):
                rel = name.removeprefix(f"surveyreplay-{VERSION}/src/")
                verify(rel not in sdist, "Duplicate sdist package path")
                stream = archive.extractfile(member)
                verify(stream is not None, "Unreadable sdist package member")
                sdist[rel] = stream.read()
    verify(sdist == package, "Sdist package mismatch")
    print(f"{len(package)} package source files identical Git/ZIP/PyPI wheel/sdist")
    zenodo = json.loads(
        (DRAFTS / "zenodo-1.1.1.json.draft").read_text(encoding="utf-8")
    )
    cff = yaml.safe_load(
        (DRAFTS / "CITATION-1.1.1.cff.draft").read_text(encoding="utf-8")
    )
    validate_metadata(args.zenodo_schema, zenodo)
    validate_metadata(args.cff_schema, cff)
    verify(
        zenodo["title"] == cff["title"]
        and zenodo["upload_type"] == cff["type"] == "software",
        "Metadata identity mismatch",
    )
    verify(
        cff["commit"] == COMMIT
        and cff["version"] == VERSION
        and VERSION in zenodo["notes"],
        "Metadata version mismatch",
    )
    verify(
        cff["date-released"] == zenodo["publication_date"] == "2027-01-01",
        "Release date mismatch",
    )
    verify(
        cff["license"] == zenodo["license"] == "MIT"
        and zenodo["access_right"] == "open",
        "License/access mismatch",
    )
    verify(
        {"doi", "version"}.isdisjoint(zenodo) and "doi" not in cff,
        "Unexpected legacy version field/DOI",
    )
    verify(
        cff["authors"] == [{"given-names": "Prianto Sanema", "family-names": "Wau"}]
        and zenodo["creators"] == [{"name": "Wau, Prianto Sanema"}],
        "Creator identity mismatch",
    )
    verify(
        b"Prianto Sanema Wau" in tracked["pyproject.toml"]
        and b"MIT License" in tracked["LICENSE"],
        "Released author/license mismatch",
    )
    verify(
        any(
            x["identifier"].endswith("/releases/tag/v1.1.1")
            for x in zenodo["related_identifiers"]
        ),
        "Exact tag link missing",
    )
    print("Zenodo/CFF exact-version draft semantics PASS (no server-side submission)")


if __name__ == "__main__":
    main()
