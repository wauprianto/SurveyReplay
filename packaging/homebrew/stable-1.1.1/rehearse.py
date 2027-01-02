"""Verify the exact local tap candidate lock and build from local sdists, not Homebrew.

Usage: python3 rehearse.py [--archives <local directory>]
With no --archives, downloads only the explicitly hash-pinned public
files.pythonhosted.org objects. Never uploads or installs system-wide.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

here = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def assert_lock_formula(spec):
    formula = (here / "Formula/surveyreplay.rb").read_text(encoding="utf-8")
    assert not re.search(
        r"__VERIFIED_|RESOURCE-ERROR|REPLACE_ME|PLACEHOLDER|TODO", formula
    )
    assert 'depends_on "python@3.12"' in formula
    assert 'ENV["PIP_NO_INDEX"] = "1"' in formula
    assert formula.count("build_isolation: false") == 3
    urls = re.findall(r'^\s*url "([^"]+)"$', formula, re.MULTILINE)
    sums = re.findall(r'^\s*sha256 "([a-f0-9]{64})"$', formula, re.MULTILINE)
    expected = [spec["source"]]
    expected += [spec["build_tools"][n] for n in spec["build_order"]]
    expected += [spec["runtime_resources"][n] for n in spec["runtime_order"]]
    # livecheck uses url :stable, not a quoted source URL.
    assert urls == [x["url"] for x in expected]
    assert sums == [x["sha256"] for x in expected]
    assert set(spec["build_order"]) == set(spec["build_tools"])
    assert set(spec["runtime_order"]) == set(spec["runtime_resources"])
    return expected


def archive(record, directory, supplied):
    filename = record["filename"]
    assert Path(filename).name == filename
    url = urllib.parse.urlparse(record["url"])
    assert url.scheme == "https" and url.netloc == "files.pythonhosted.org"
    assert urllib.parse.unquote(Path(url.path).name) == filename
    assert re.fullmatch("[a-f0-9]{64}", record["sha256"])
    if supplied:
        path = supplied / filename
    else:
        path = directory / filename
        with urllib.request.urlopen(record["url"], timeout=45) as res:
            assert (
                urllib.parse.urlparse(res.geturl()).netloc == "files.pythonhosted.org"
            )
            body = res.read(16 * 1024 * 1024 + 1)
            assert len(body) <= 16 * 1024 * 1024
        path.write_bytes(body)
    assert digest(path) == record["sha256"], filename
    return str(path.resolve())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archives", type=Path)
    args = p.parse_args()
    assert sys.version_info[:2] == (3, 12), "Rehearsal is pinned to CPython 3.12"
    spec = json.loads((here / "sources.lock.json").read_text(encoding="utf-8"))
    ordered = assert_lock_formula(spec)
    with tempfile.TemporaryDirectory(prefix="surveyreplay-brew-111-rehearsal-") as base:
        tmp = Path(base)
        paths = [archive(r, tmp, args.archives) for r in ordered]
        env = dict(
            os.environ,
            PIP_NO_INDEX="1",
            PIP_DISABLE_PIP_VERSION_CHECK="1",
            PIP_NO_CACHE_DIR="1",
            PYTHONNOUSERSITE="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        # Explicit local venv; no pip dependency discovery or build isolation.
        subprocess.run(
            [sys.executable, "-m", "venv", str(tmp / "venv")],
            check=True,
            env=env,
            timeout=90,
        )
        py = tmp / "venv/bin/python"
        for path in paths[1:] + paths[:1]:
            subprocess.run(
                [
                    py,
                    "-m",
                    "pip",
                    "install",
                    "--no-index",
                    "--no-deps",
                    "--no-build-isolation",
                    path,
                ],
                check=True,
                env=env,
                timeout=180,
            )
        subprocess.run([py, "-m", "pip", "check"], check=True, env=env, timeout=30)
        cli = tmp / "venv/bin/surveyreplay"
        version = subprocess.check_output(
            [cli, "--version"], text=True, env=env, timeout=30
        )
        assert version.strip() == "surveyreplay 1.1.1"
        r = json.loads(
            subprocess.check_output(
                [cli, "demo", "--format", "json"], text=True, env=env, timeout=30
            )
        )
        assert r["synthetic"] and r["result"]["before"]["estimate"] == 45
        assert r["result"]["after"]["estimate"] == 50
        assert r["result"]["delta"] == 5
        assert r["result"]["flow"]["left"] == 200
        subprocess.run(
            [
                py,
                "-c",
                "import importlib.util; assert importlib.util.find_spec('PIL') is None; assert importlib.util.find_spec('fastapi') is None",
            ],
            check=True,
            env=env,
            timeout=30,
        )
        print(
            "PASS: 1.1.1 and exact resources built/installed from verified local files, "
            "pip check, synthetic 45->50 (+5 points, 200 left), PIL/FastAPI absent. "
            "Not a Homebrew install."
        )


if __name__ == "__main__":
    main()
