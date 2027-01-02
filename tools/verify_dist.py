"""Match distribution contents and metadata to source, not timestamps."""

import email
import hashlib
import re
import tarfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
version = config["version"]
stem = f"surveyreplay-{version}"
wheel = ROOT / "dist" / f"{stem}-py3-none-any.whl"
sdist = ROOT / "dist" / f"{stem}.tar.gz"
assert set((ROOT / "dist").iterdir()) == {wheel, sdist}
source = ROOT / "src" / "surveyreplay"
paths = [
    p
    for p in source.rglob("*")
    if p.is_file() and (p.suffix == ".py" or p.name == "py.typed" or "web" in p.parts)
]
with zipfile.ZipFile(wheel) as z, tarfile.open(sdist, "r:gz") as t:
    for path in paths:
        data = path.read_bytes()
        assert z.read(path.relative_to(ROOT / "src").as_posix()) == data
        assert (
            t.extractfile(f"{stem}/{path.relative_to(ROOT).as_posix()}").read() == data
        )
    metadata = email.message_from_bytes(z.read(f"{stem}.dist-info/METADATA"))
    assert metadata["Version"] == version and metadata["Name"] == config["name"]
    # Every PyPI README link into the tagged source must resolve in this tree.
    # The versioned URL becomes available with the corresponding GitHub tag;
    # registry state is intentionally represented by the live PyPI badge.
    for name in ("README.md", "README.id.md"):
        readme = (ROOT / name).read_text(encoding="utf-8")
        assert f"surveyreplay=={version}" in readme
        assert "unpublished" not in readme.lower()
        versioned = re.findall(
            rf"https://github\.com/wauprianto/SurveyReplay/(?:blob|tree)/v{re.escape(version)}/([^#)\s]+)",
            readme,
        )
        assert versioned, name
        for relative in versioned:
            assert (ROOT / relative).exists(), (name, relative)
        for relative in re.findall(
            rf"https://raw\.githubusercontent\.com/wauprianto/SurveyReplay/v{re.escape(version)}/([^#)\s]+)",
            readme,
        ):
            assert (ROOT / relative).is_file(), (name, relative)
    assert metadata.get_payload(decode=True).decode("utf-8") == (
        ROOT / "README.md"
    ).read_text(encoding="utf-8")
    for path in (
        "README.md",
        "README.id.md",
        "SECURITY.md",
        "CHANGELOG.md",
        "LICENSE",
        "pyproject.toml",
        "tools/check_dependency_audit.py",
        "tools/verify_dist.py",
        "docs/methodology.md",
        "docs/design-analysis.md",
        "docs/review.md",
        "docs/innovation-validation.md",
        "docs/expansion/conda-stable-1.0.0/recipe.yaml",
        "research/reproduce_innovation.py",
        "research/benchmark_replay.py",
        "research/evidence/benchmark-2027-01-02.json",
        "docs/research-capsule.md",
        "docs/research-1.5-status.md",
        "docs/expansion/joss-paper-1.5.0rc1.md",
        "docs/expansion/joss-paper-1.5.0rc1.bib",
        "tests/test_research_capsule.py",
        "tests/test_innovation_cli.py",
    ):
        assert t.extractfile(f"{stem}/{path}").read() == (ROOT / path).read_bytes()
for path in (wheel, sdist):
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
print(f"Verified {len(paths)} package files against source")
