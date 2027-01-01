# SurveyReplay local containers (local draft only)

**Status:** preparatory packaging for a future stable release. No image has
been published, no Docker Hub account or service was created. The CLI is the
offline scientific core; Studio remains a local, opt-in application.
The original draft was checked on the 0.2.0b1 Beta tree and the RC1 hosted
core runtime passed on Linux/amd64. The 1.0.0 local Stable-core candidate must
be rerun in hosted CI; its dependency constraints are unchanged. The build
reads the selected tree's own version, not a separately hard-coded version.
No current image is published.

## Prerequisites and trust boundary

Native Linux Docker Engine (local Unix socket), Git, Bash, and a supported
amd64/arm64 host. Select a trusted local context; do not use a remote Docker
daemon or upload private datasets. A later release must test both architectures
and scan the built image's OS + Python dependencies before publishing any digest.
Use current Docker Engine and trusted package sources.

The base image uses the official `library/python:3.12-slim-bookworm`
manifest-list digest observed on 2027-01-01:
`sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2`.
The actual response bytes hashed to that digest. Registry entries included
Linux amd64 (`sha256:139b4d7d7a59d354cc889099e972f4b3e1652b71ee03209024e74c76660d8ac7`)
and arm64 (`sha256:413bab3bc2e1bc14f71d29c71d145ea22d68feec25963f766508908417faec71`).
A new digest requires independent verification and security review, not a floating tag.
Python dependency locks use pinned versions and official PyPI wheel SHA-256,
restricted to CPython 3.12 compatible glibc Linux wheels. These are a draft
snapshot, not an indefinite guarantee of patch freshness.
No credentials in image layers; no downloads at runtime. Build uses an
allowlisted Git tree archive, never the entire working directory, so local
untracked data, Git history and .env files are excluded.
Review tracked package source before build.

## Default CLI: offline, nonroot, read-only

From the repository root, for a reviewed **committed** revision:

```bash
packaging/docker/build.sh core HEAD
packaging/docker/verify-local.sh
docker run --pull=never --rm --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --cpus 2 --pids-limit 128 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777 \
  surveyreplay-local:core demo --weighted --format json
```

For a separately reviewed staged local candidate, stage the exact files, then
replace HEAD with `"$(git write-tree)"`. Unstaged/untracked changes do not
silently enter the build.

Real input files are never copied into an image. Only mount a specifically
approved, de-identified input directory as read-only and a fresh output directory
writable by your **nonroot** UID/GID. Avoid paths containing comma characters;
do not mount home directories, secrets, Docker sockets, or arbitrary disks.

```bash
# Linux host, nonroot user; input/ and output/ already exist.
test "$(id -u)" -ne 0
docker run --pull=never --rm --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --cpus 2 --pids-limit 128 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777 \
  --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD/input,dst=/input,readonly" \
  --mount "type=bind,src=$PWD/output,dst=/output" \
  surveyreplay-local:core run /input/before.json /input/after.json /input/responses.csv \
    --target working --positive yes --format json -o /output/report.json
```

This profile intentionally disables live Kobo/ODK downloads and PDF
dependencies. Connector network access is not enabled merely for convenience.
Use the separately reviewed native CLI workflow if an authorized connector
download is needed, then process its sanitized snapshot offline.

## Studio: opt-in synthetic QA only

**Known open advisory:** Pillow 13.0.0 (GHSA-rr9w-vmjp-9cg9 /
CVE-2026-137940) is in the optional PDF/Studio dependency set. Read
[SECURITY.md](../../SECURITY.md). The build will fail unless the exact scoped
advisory is consciously accepted for local QA. That does **not** fix it, permit
new findings, or authorize publication. Other dependency/base findings are
also release blockers until reviewed. Do not load external or untrusted data.

SurveyReplay intentionally binds to 127.0.0.1, validates loopback client
addresses and Host/Origin, and disables proxy headers. Do not change those
guards just to make containers work. Normal bridged `-p` port publishing
cannot reach the container's private loopback safely. **No public port mapping,
proxy, tunnel, port forwarding, public deployment, or wildcard bind.**

For trusted, native **Linux Docker Engine** only, explicit host networking lets
the existing loopback-only service share the host's loopback.
Host networking sacrifices network namespace isolation and grants the container
access to local host network services. Use it only after reviewing the image and
on a trusted single-user machine. Do not use on shared or remote machines; run
Studio natively instead if host-network isolation is not acceptable. Docker
Desktop, other platforms, and physical browser devices are unverified here.

```bash
packaging/docker/build.sh studio HEAD --accept-known-pillow-advisory
# Explicitly opt into the local loopback smoke check.
packaging/docker/verify-local.sh --studio-local
docker run --pull=never --rm --network host --read-only --cap-drop ALL \
  --security-opt no-new-privileges --memory 512m --cpus 2 --pids-limit 128 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777 \
  surveyreplay-local:studio studio --port 8765
```

Open `http://127.0.0.1:8765/?lang=id` in the same host's browser. Ctrl+C
terminates the foreground process. Browser export goes to downloads on the host;
no persistent volumes are required for Studio. Multipart spooling has a bounded
tmpfs, but local resource limits do **not** make arbitrary untrusted spreadsheets
safe. The smoke check verifies loopback listener, positive synthetic JSON export,
CSP/no-store and cross-origin rejection, not all browser or OS combinations.

No image push, login, Docker Hub namespace or account setup is part of these
scripts.

## Before eventual publication (separate approval)

1. Verify stable source, lock compatibility, package version/CLI and upstream
   provenance; refresh lock hashes and base digest after dependency review.
2. Build both architectures with native or trusted local builders and verify
   exact image digests. Repeat core and local Studio checks; validate mount/UID
   behavior, resource limits, permissions and real browser accessibility.
3. Scan built images + SBOM, OS/base and all Python dependencies. No open
   unreviewed vulnerabilities; for Studio, resolve or explicitly review the
   optional Pillow advisory. Prefer core-only distribution if Studio gate closed.
4. Verify source-to-image linkage, supply-chain signature/attestation and
   SHA-256. Owner separately approves exact repository, tag, digest and visibility.
5. Only then consider Docker Hub publish. No tag or registry credential now.

Official references:
- [Docker host networking](https://docs.docker.com/engine/network/drivers/host/)
- [Docker networking](https://docs.docker.com/engine/network/)
- [Docker official Python image](https://hub.docker.com/_/python)

## Ringkas (ID)

CLI core dapat dibuat terpisah dan dijalankan offline tanpa akses data host
kecuali mount eksplisit. Studio tetap localhost (jangan pakai `-p` atau
`0.0.0.0`), hanya opsi uji sintetis pada Linux tepercaya. Belum ada
publikasi Docker Hub. Pillow masih advisory terbuka; jangan klaim image
aman/stable sebelum build, smoke test kedua arsitektur, dan pemindaian aktual.

## Observed local QA (2027-01-01; draft)

- Reviewed input source main commit
  `4e19403a4b3b0da82edaa197e091fa293333cdc4` (0.2.0b1 Beta).
- The official Docker manifest-list bytes match the declared digest and
  include both required Linux architectures. All 27 unique build/runtime
  wheel pins were also downloaded and hash-verified for arm64; arm64
  execution was not performed.
- A fresh native CPython 3.12 amd64 builder installed the hashed wheels
  and produced the project wheel from the explicitly allowlisted tracked
  source archive. Separate core and Studio venvs installed that wheel without
  dependency discovery, then `pip check` passed. Force-reinstall of all pinned
  dependencies after tightening the Dockerfile commands also passed.
- Native core: exact Beta imported, no Pillow, synthetic JSON before 45% /
  after 50%. Native Studio: PDF generated, actual local GET 200 (security
  headers present), synthetic same-origin POST JSON 200 45%→50%, foreign
  origin POST 403. Server stopped after the check. No real survey rows.
- Independent dependency scan (including pip): core 6 packages / 0 known
  findings, optional Studio 24 / 1 known open CVE-2026-137940 in Pillow 13.0.0,
  no listed fixed version. Scoped check passed with the open advisory explicitly
  reported. Not an OS/base-image scan.
- Bash syntax checks, lock format, exact source allowlist, nonroot/default core
  structure, advisory build refusal and remote daemon override refusal passed
  using a recording mock Docker command. That mock is **not an image build**.
- Docker/Podman CLI and daemon, Ruby and Homebrew are absent here. No image
  was built or run, no native arm64 execution, no formula install/test, no
  container/browser accessibility or base image CVE scan. Integration into
  a later RC/stable tree requires rechecking the package's changed dependencies.

**GO:** review the local packaging source/drafts and perform a separately
authorized real local Docker build/test when available.
**NO-GO:** publishing images/formula or claiming container/Homebrew readiness
until the actual runtime/security and stable release gates are verified.

## Local 1.1.1 preparation: provenance and distribution security (2027-01-02)

The current reviewed source input is main commit
`5a6f75094dab5c6c662fbdaea93025cd913cf823` (1.1.0); a proposed RC/1.1.1
integration is separately reviewed. Prior hosted 1.1.0 amd64 core CI passed.
The new wrapper's image build and native arm64 execution are **not tested here**:
there is no Docker daemon on this local development computer.

### Base security review: Docker Hub remains NO-GO

Current anonymous official Python 3.12-slim-bookworm manifest digest remains
`sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2`.
Trivy 0.77.0 binary and checksum manifest were downloaded from its [official
release](https://github.com/aquasecurity/trivy/releases/tag/v0.77.0), checked
against the independently verified release asset SHA-256 and checksum file.
The scanner inspected exact **public base images** remotely, read-only, using
a DB downloaded from the mirror at 2027-01-01 17:15:20 UTC. DB UpdatedAt
2026-12-31 07:08:14 UTC; NextUpdate 2027-01-01 07:08:14 UTC was already past.
A direct upstream GHCR refresh was attempted but the temporary disk filled.
The result is a preliminary snapshot, not a current clean release certificate.

Each architecture had these unsuppressed package/advisory match counts.
Counts include duplicate CVEs across packages; they do **not** represent
independent exploitable defects in SurveyReplay.

| Official Python base | Arch | Critical | High | Medium | Low | Unknown | Total / unique CVE IDs |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.12-slim-bookworm (Debian 12.15) | amd64, arm64 (each) | 2 | 88 | 207 | 121 | 23 | 441 / 238 |
| 3.12-slim-trixie (Debian 13.8) | amd64, arm64 (each) | 0 | 54 | 112 | 72 | 23 | 261 / 152 |

Both bookworm and the trixie comparison report no listed fixed versions for
HIGH or CRITICAL findings. Trixie current official index
`sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76`
is promising but still has open findings and is **not adopted**. Do not change
the reviewed base or run unpinned apt upgrades simply to improve counts.
The six findings with listed fixes in each base are in its system pip 25.0.1
(five MEDIUM and one LOW); a separately reviewed targeted cleanup/upgrade of
the redundant system pip could improve the final image, but only a rebuilt
image scan can verify the result. The runtime venv already pins pip 26.3.

Critical bookworm results (Trivy uses NVD severity here):
- [CVE-2025-7458](https://security-tracker.debian.org/tracker/CVE-2025-7458):
  libsqlite3-0 3.40.1-2+deb12u2, affected, no listed fix; Debian labels the
  bookworm issue minor/no-DSA, and trixie fixed. The vulnerability requires
  arbitrary SQL execution; SurveyReplay exposes no SQL API. That observation
  is not proof of non-exploitability or a security waiver.
- [CVE-2023-45853](https://security-tracker.debian.org/tracker/CVE-2023-45853):
  zlib1g 1:1.2.13.dfsg-1+deb12u1, flagged will_not_fix with no listed fix.
  Debian notes the affected contrib/minizip code is not built in bookworm's
  zlib, distinct from the fixed separate minizip source. This is a potential
  source-package matching issue requiring final-image review, not an automatic
  suppression.

`base-scan-summary.json` records digest, timestamps and raw report checksums;
`base-vulnerability-review.csv` preserves every match per architecture, with
package/version, severity, status, listed fix and source. Neither verifies
the final image, application deps, runtime reachability or exploitability.
Fresh vulnerability DB + exact final-image scans, independent policy review
and signed release approval remain mandatory. The optional Studio Pillow
advisory is also still explicitly blocked.

### Reproducible-source and local multiarchitecture preparation

`build.sh` now emits a JSON **local evidence record** with inspected image ID,
architecture, exact tree/commit (tree-only builds have null revision), version
from reviewed pyproject, pinned base index, SHA-256 of the actual allowlisted
tar context and source epoch. BuildKit receives SOURCE_DATE_EPOCH; tracked
commit archives use their commit times, staged raw trees use an explicitly
normalized ZIP-safe fixed epoch (requires Git supporting archive --mtime).
OCI labels mirror these values. Python dependency bytecode generation is
disabled during packaging. This improves reproducible inputs; image
bit-for-bit reproducibility and signed attestation have **not** been proved.
Do not treat self-authored image labels as third-party provenance.
See official [Docker reproducible builds](https://docs.docker.com/build/ci/github-actions/reproducible-builds/)
and [build attestations](https://docs.docker.com/build/metadata/attestations/).

```bash
# On separately authorized trusted native Linux amd64 AND arm64 hosts:
packaging/docker/verify-native-core.sh HEAD
packaging/docker/fetch-trivy.sh /tmp/survey-scanner-reviewed
packaging/docker/scan-local-core.sh /tmp/survey-scanner-reviewed/trivy /tmp/survey-core-review
```

Native QA refuses remote Docker contexts or mismatched daemon architecture,
never opts into Studio, and verifies exact package version, offline read-only
nonroot runtime and capability/no-new-privileges assertions. The scanner
saves only the exact local image (temporary file), produces unsuppressed
vulnerability/secret JSON and CycloneDX SBOM using the checksum-pinned Trivy
helper, verifies a fresh DB and both OS/Python scan results, and fails closed
on secret or HIGH/CRITICAL/UNKNOWN findings. Lower severity findings still
require review; this is a **separate release gate**, not a merge bypass.
Official [Trivy image scan docs](https://trivy.dev/docs/latest/target/container_image/).
No image, report or credential is uploaded by these scripts.

`multiarch-ci.yml.draft` is deliberately outside active workflows. It
proposes separate native standard runners ubuntu-24.04 / ubuntu-24.04-arm
([official GitHub runner labels and free public standard runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)),
no push/registry credentials, and manual invocation only if separately
activated. It is expected to block publication on current unresolved
findings. Do not automatically enable it as a required merge check or run
it without owner approval. Existing CI workflows and release settings are
untouched. **GO for local source/testing preparation, NO-GO Docker Hub.**
