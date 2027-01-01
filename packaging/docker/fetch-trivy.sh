#!/usr/bin/env bash
# Fetch only the official checksum-pinned scanner into a new local directory.
# No sudo, system-wide install, login or registry publish.
set -euo pipefail
out=${1:?Usage: fetch-trivy.sh NEW_LOCAL_DIRECTORY}
case "$(uname -s):$(uname -m)" in
    Linux:x86_64) suffix=64bit; sha=c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6 ;;
    Linux:aarch64|Linux:arm64) suffix=ARM64; sha=fd74c0251b136a68532f1cdbe38c3a52c2da1b4f11b0b81f643babfbc36ca595 ;;
    *) echo "Native Linux amd64 or arm64 required." >&2; exit 2 ;;
esac
mkdir -m 700 -- "$out"
cd "$out"
file="trivy_0.77.0_Linux-$suffix.tar.gz"
origin=https://github.com/aquasecurity/trivy/releases/download/v0.77.0
curl --fail --silent --show-error --location --proto '=https' --max-time 120 --output "$file" "$origin/$file"
curl --fail --silent --show-error --location --proto '=https' --max-time 45 --output checksums.txt "$origin/trivy_0.77.0_checksums.txt"
printf '%s  %s\n' '8bae635124385ea8e63dfbf5308ea30df8de6326a01be38368360b67de65977a' checksums.txt | sha256sum -c -
printf '%s  %s\n' "$sha" "$file" | sha256sum -c -
grep -F "  $file" checksums.txt | sha256sum -c -
tar -xzf "$file" trivy
./trivy --version
