#!/usr/bin/env bash
# Read-only scan of an exact saved local image, no remote image lookup/upload.
# Strict release gate, NOT a requirement to merge unrelated source updates.
set -euo pipefail
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
scanner=$(realpath "${1:?Usage: scan-local-core.sh VERIFIED_TRIVY NEW_LOCAL_REPORT_DIR [VERIFIED_IMAGE_ID]}")
reports=${2:?Specify a new local report directory}
[[ -z "${DOCKER_HOST:-}" && -z "${DOCKER_CONTEXT:-}" ]]
[[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix://* ]]
[[ "$("$scanner" --version | head -n1)" == "Version: 0.77.0" ]]
# Trivy environment-based configuration could otherwise hide findings.
if compgen -e | grep '^TRIVY_' >/dev/null; then
    echo "Unset TRIVY_* variables before running the strict gate." >&2
    exit 2
fi
image_id=${3:-$(docker image inspect surveyreplay-local:core --format '{{.Id}}')}
[[ "$image_id" =~ ^sha256:[a-f0-9]{64}$ ]]
[[ "$(docker image inspect "$image_id" --format '{{.Id}}')" == "$image_id" ]]
mkdir -m 700 -- "$reports"
reports=$(realpath "$reports")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Save the immutable image ID, not a mutable local tag, and hash its actual
# config and archive. Run the scanner outside the repository to exclude any
# implicit local Trivy configuration; explicitly disable ignore files.
docker save "$image_id" -o "$tmp/core.tar"
python3 "$script_dir/verify-scan-evidence.py" archive "$tmp/core.tar" "$image_id" "$reports/image-evidence.json"
# Bind lock, base and Python version to the source tree recorded in the image,
# not whatever happens to be in the current working tree.
python3 "$script_dir/verify-scan-evidence.py" source "$reports/image-evidence.json" "$(git -C "$script_dir" rev-parse --show-toplevel)" "$tmp/core.lock"
cd "$tmp"
"$scanner" --cache-dir "$tmp/cache" image --download-db-only \
    --db-repository ghcr.io/aquasecurity/trivy-db:2 --no-progress --timeout 180s
cp "$tmp/cache/db/metadata.json" "$reports/db-metadata.json"
# Same database for findings and SBOM, independent of registry image lookups.
scan_args=(--cache-dir "$tmp/cache" image --input "$tmp/core.tar" --skip-db-update
           --offline-scan --ignorefile "" --ignore-unfixed=false --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL
           --list-all-pkgs --no-progress --timeout 180s)
"$scanner" "${scan_args[@]}" --scanners vuln,secret --image-config-scanners secret \
    --format json --output "$reports/findings.json"
"$scanner" "${scan_args[@]}" --scanners vuln \
    --format cyclonedx --output "$reports/sbom.cdx.json"
# Findings may contain sensitive secret excerpts; the script prints only
# summary counts and advisory identifiers and never uploads reports.
python3 "$script_dir/verify-scan-evidence.py" report "$reports" "$tmp/core.lock"
