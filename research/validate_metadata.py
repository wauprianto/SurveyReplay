"""Validate local ecosystem metadata against explicit, independently sourced files."""

from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
import tomllib
from pathlib import Path

import jsonschema
import yaml
from referencing import Registry

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "docs" / "expansion"
ALPHA_VERSION = "0.1.0a3"
STABLE_VERSION = "1.0.0"
STABLE_SHA256 = "6f8be0b92d19d4d83bdc97353d20c3508daf2dbd69ea5b2f669b52e0630f7b7e"
ALPHA_SHA256 = "cc7684c400f22d49bfd5b1218423a6e690df1a9c418fd6299085ebb71d7aeabb"


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_recipe(path, project, build_system):
    # This is a static project metadata check, NOT Rattler's recipe schema.
    r = yaml.safe_load(path.read_text(encoding="utf-8"))
    check(r["schema_version"] == 1, "Recipe must use v1 schema")
    check(r["package"]["name"] == project["name"], "Package name mismatch")
    check(
        project["requires-python"] == ">=3.11" and r["context"]["python_min"] == "3.11",
        "Python minimum mismatch",
    )
    check(r["build"]["noarch"] == "python", "Only core pure-Python noarch expected")
    check(
        r["build"]["python"]["entry_points"]
        == [f"{name} = {entry}" for name, entry in project["scripts"].items()],
        "CLI entry point mismatch",
    )
    check(
        set(r["requirements"]["host"])
        == {
            "python ${{ python_min }}.*",
            "pip",
            *(
                requirement.replace(">=", " >=")
                for requirement in build_system["requires"]
            ),
        },
        "Build dependency mismatch",
    )
    check(
        set(r["requirements"]["run"])
        == {
            "python >=${{ python_min }}",
            *(
                requirement.replace(">=", " >=")
                for requirement in project["dependencies"]
            ),
        },
        "Core dependency mismatch",
    )
    check(
        r["about"]["license"] == "MIT" and r["about"]["license_file"] == "LICENSE",
        "License mismatch",
    )
    check(r["tests"][0]["python"]["pip_check"] is True, "Missing pip_check")
    check(
        "--no-deps --no-build-isolation" in r["build"]["script"],
        "Build isolation flags",
    )
    return r


def verify(args):
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    stable = check_recipe(
        DRAFTS / "conda-recipe.yaml.draft", project["project"], project["build-system"]
    )
    check(
        stable["context"]["version"] == "__APPROVED_STABLE_VERSION__",
        "Stable draft must remain gated",
    )
    check(
        stable["source"]["sha256"] == "__VERIFIED_STABLE_SDIST_SHA256__",
        "Stable checksum must be pending",
    )
    check(args.alpha_sdist.stat().st_size <= 2_000_000, "Unexpected Alpha archive size")
    check(sha256(args.alpha_sdist) == ALPHA_SHA256, "Unexpected Alpha source bytes")
    with tarfile.open(args.alpha_sdist, "r:gz") as archive:
        member = archive.getmember(f"surveyreplay-{ALPHA_VERSION}/pyproject.toml")
        check(member.isfile() and member.size <= 20_000, "Invalid source metadata")
        stream = archive.extractfile(member)
        check(stream is not None, "Source metadata unavailable")
        alpha = tomllib.loads(stream.read().decode("utf-8"))
    draft = check_recipe(
        DRAFTS / "conda-alpha-dry-run.yaml.draft",
        alpha["project"],
        alpha["build-system"],
    )
    check(
        draft["context"]["version"] == alpha["project"]["version"] == ALPHA_VERSION,
        "Alpha version mismatch",
    )
    check(
        sha256(args.alpha_sdist) == draft["source"]["sha256"],
        "Alpha source checksum mismatch",
    )
    print("PASS static recipes + Alpha source metadata and SHA256 (not a conda build).")

    zenodo = json.loads((DRAFTS / "zenodo.json.draft").read_text(encoding="utf-8"))
    cff = yaml.safe_load((DRAFTS / "CITATION.cff.draft").read_text(encoding="utf-8"))
    for schema_path, metadata in ((args.zenodo_schema, zenodo), (args.cff_schema, cff)):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        # Explicit official schemas are local input; this script does no downloads.
        validator = jsonschema.validators.validator_for(schema)
        validator.check_schema(schema)
        validator(schema, registry=Registry()).validate(metadata)
        print(
            f"PASS local official schema: {schema_path.name}; sha256={sha256(schema_path)}"
        )
    check(
        zenodo["upload_type"] == "software"
        and zenodo["license"] == cff["license"] == "MIT",
        "Archive license/type mismatch",
    )
    check("doi" not in zenodo and "doi" not in cff, "Draft must not assert DOI")
    check(
        "version" not in zenodo and "version" not in cff,
        "Draft must not assert release version",
    )
    print("PASS citation metadata drafts; not a deposit or publication.")


def verify_stable(args):
    """Validate exact published 1.0.0 source and its independent citation drafts."""
    if args.stable_sdist is None:
        return
    check(args.stable_sdist.stat().st_size <= 2_000_000, "Unexpected archive size")
    check(sha256(args.stable_sdist) == STABLE_SHA256, "Stable SHA256 mismatch")
    with tarfile.open(args.stable_sdist, "r:gz") as archive:
        member = archive.getmember("surveyreplay-1.0.0/pyproject.toml")
        check(member.isfile() and member.size <= 20_000, "Invalid source metadata")
        source = archive.extractfile(member)
        check(source is not None, "Source metadata unavailable")
        project = tomllib.loads(source.read().decode("utf-8"))
    recipe = check_recipe(
        DRAFTS / "conda-stable-1.0.0" / "recipe.yaml",
        project["project"],
        project["build-system"],
    )
    check(
        recipe["context"]["version"] == project["project"]["version"] == STABLE_VERSION,
        "Published version mismatch",
    )
    check(recipe["source"]["sha256"] == STABLE_SHA256, "Recipe source digest mismatch")
    zenodo = json.loads((DRAFTS / "zenodo-1.0.0.json.draft").read_text())
    cff = yaml.safe_load((DRAFTS / "CITATION-1.0.0.cff.draft").read_text())
    for schema_path, metadata in ((args.zenodo_schema, zenodo), (args.cff_schema, cff)):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        validator = jsonschema.validators.validator_for(schema)
        validator.check_schema(schema)
        validator(schema, registry=Registry()).validate(metadata)
        check(
            metadata.get("version", STABLE_VERSION) == STABLE_VERSION,
            "Archive version mismatch",
        )
        check(metadata["license"] == "MIT" and "doi" not in metadata, "Citation scope")
    check(
        " ".join((cff["authors"][0]["given-names"], cff["authors"][0]["family-names"]))
        == project["project"]["authors"][0]["name"],
        "CFF author mismatch",
    )
    check(
        cff["version"] == STABLE_VERSION and "1.0.0" in zenodo["notes"],
        "Archive exact version mismatch",
    )
    check(
        zenodo["creators"][0]["name"] == "Wau, Prianto Sanema",
        "Zenodo creator mismatch",
    )
    print(
        "PASS published Stable source, recipe and exact-version citation drafts (no deposit)."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alpha-sdist", required=True, type=Path)
    parser.add_argument("--zenodo-schema", required=True, type=Path)
    parser.add_argument("--cff-schema", required=True, type=Path)
    parser.add_argument("--stable-sdist", type=Path)
    args = parser.parse_args()
    verify(args)
    verify_stable(args)


if __name__ == "__main__":
    main()
