"""Fail closed on audit errors or vulnerabilities except a documented optional risk."""

import json
import sys
from pathlib import Path

CVE = "CVE-2026-137940"
GHSA = "GHSA-rr9w-vmjp-9cg9"


def check(report, profile, status):
    if status not in (0, 1) or not isinstance(report, dict):
        raise ValueError("Dependency audit did not complete")
    dependencies = report.get("dependencies")
    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError("Dependency audit had no evidence")
    findings = 0
    for dep in dependencies:
        if dep.get("skip_reason") or "vulns" not in dep:
            raise ValueError("Dependency audit skipped an installed dependency")
        for vuln in dep["vulns"]:
            findings += 1
            aliases = {vuln["id"], *vuln.get("aliases", [])}
            # Only the explicitly reviewed ImageMath denial-of-service risk in
            # the optional PDF/Studio dependency graph, without a fixed version.
            if (
                profile != "studio"
                or dep["name"].lower() != "pillow"
                or dep["version"] != "13.0.0"
                or not ({CVE, GHSA} & aliases)
                or vuln.get("fix_versions")
            ):
                raise ValueError(
                    f"Unapproved dependency advisory: {dep['name']} {vuln['id']}"
                )
            print(
                f"OPEN SCOPED EXCEPTION (not fixed): {dep['name']} {dep['version']} {vuln['id']}; see SECURITY.md"
            )
    if bool(findings) != (status == 1):
        raise ValueError("Dependency audit status disagrees with report")
    print(
        f"{profile}: {len(dependencies)} dependencies audited; {findings} open findings"
    )


if __name__ == "__main__":
    path, profile, status = sys.argv[1:]
    check(json.loads(Path(path).read_text(encoding="utf-8")), profile, int(status))
