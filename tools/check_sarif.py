"""Check CodeQL output locally without uploading findings or printing source."""

import json
import sys
from pathlib import Path


def review(path):
    reports = list(path.rglob("*.sarif"))
    if not reports:
        raise ValueError("Missing SARIF report")
    count = 0
    for report in reports:
        data = json.loads(report.read_text(encoding="utf-8"))
        if not data.get("runs"):
            raise ValueError("No analysis runs")
        for run in data["runs"]:
            if any(not i["executionSuccessful"] for i in run.get("invocations", [])):
                raise ValueError("Incomplete analysis")
            for result in run["results"]:
                if result.get("kind", "fail") not in ("pass", "notApplicable"):
                    count += 1
    print(f"Checked {len(reports)} SARIF reports. Findings requiring review: {count}")
    if count:
        raise ValueError("Review findings before releasing")


if __name__ == "__main__":
    review(Path(sys.argv[1]))
