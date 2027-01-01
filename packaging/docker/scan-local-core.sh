#!/usr/bin/env bash
# Read-only scan of a saved local image: no remote image lookup or upload.
# This is a strict release gate, NOT a requirement to merge unrelated source updates.
set -euo pipefail
scanner=$(realpath "${1:?Usage: scan-local-core.sh VERIFIED_TRIVY NEW_LOCAL_REPORT_DIR}")
reports=${2:?Specify a new local report directory}
[[ -z "${DOCKER_HOST:-}" && -z "${DOCKER_CONTEXT:-}" ]]
[[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix://* ]]
[[ "$("$scanner" --version | head -n1)" == "Version: 0.77.0" ]]
mkdir -m 700 -- "$reports"
reports=$(realpath "$reports")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
docker image inspect surveyreplay-local:core --format '{{.Id}}' > "$reports/image-id.txt"
# Exact local image only; no registry fallback. DB download uses official GHCR.
docker save surveyreplay-local:core -o "$tmp/core.tar"
"$scanner" --cache-dir "$tmp/cache" image --input "$tmp/core.tar" --db-repository ghcr.io/aquasecurity/trivy-db:2 \
    --scanners vuln,secret --list-all-pkgs --no-progress --timeout 180s --format json --output "$reports/findings.json"
cp "$tmp/cache/db/metadata.json" "$reports/db-metadata.json"
"$scanner" --cache-dir "$tmp/cache" image --input "$tmp/core.tar" --skip-db-update --no-progress \
    --format cyclonedx --output "$reports/sbom.cdx.json"
python3 - "$reports" <<'PY'
import collections,datetime,json,pathlib,sys
p=pathlib.Path(sys.argv[1]); db=json.loads((p/"db-metadata.json").read_text())
now=datetime.datetime.now(datetime.timezone.utc)
updated=datetime.datetime.fromisoformat(db["UpdatedAt"].replace("Z","+00:00"))
due=datetime.datetime.fromisoformat(db["NextUpdate"].replace("Z","+00:00"))
x=json.loads((p/"findings.json").read_text()); results=x.get("Results",[])
assert results and any(r.get("Class")=="os-pkgs" for r in results)
assert any(r.get("Class")=="lang-pkgs" and r.get("Type")=="python-pkg" for r in results)
v=[i for r in results for i in r.get("Vulnerabilities") or []]
s=[i for r in results for i in r.get("Secrets") or []]
counts=collections.Counter(i.get("Severity","UNKNOWN") for i in v)
print("Complete package-advisory counts:",dict(counts),"Secret scanner findings:",len(s))
for i in v:
    if i.get("Severity") in {"CRITICAL","HIGH","UNKNOWN"}:
        print(i.get("VulnerabilityID"),i.get("PkgName"),i.get("Severity"),i.get("Status"),i.get("FixedVersion") or "no-listed-fix")
assert updated <= now < due, "NO-GO: vulnerability database missing/future/stale"
assert not s, "NO-GO: possible secret finding, review locally"
assert not any(counts.get(level) for level in ("CRITICAL","HIGH","UNKNOWN")), "NO-GO: unresolved critical/high/unknown; no suppression"
print("Strict machine gate passed; lower-severity findings and final source/image review still require human review.")
PY
