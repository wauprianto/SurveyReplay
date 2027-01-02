# SurveyReplay local containers (local draft only)

**Status:** local distribution-security candidate for the published Python
1.1.1 core, not a published image. Current preparation is based on exact
reviewed main `65a07e381d293ff263b9c7ef642177d85c4c8a40`; R Beta and
Python registry artifacts are unaffected. The previous Bookworm core
image passed hosted amd64 runtime checks. The revised Trixie installer-pruned candidate requires fresh actual native builds/scans. Studio remains a
separate gated opt-in, never a default release target.

## Prerequisites and trust boundary

Native Linux Docker Engine (local Unix socket), Git, Bash, and a supported
amd64/arm64 host. Select a trusted local context; do not use a remote Docker
daemon or upload private datasets. A later release must test both architectures
and scan the built image's OS + Python dependencies before publishing any digest.
Use current Docker Engine and trusted package sources.

The candidate uses the official `library/python:3.12-slim-trixie`
manifest-list digest independently retrieved and hashed on 2027-01-02:
`sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76`.
Its Linux amd64 manifest is
`sha256:c0f2c86bffc717a7b42cb53ff6022ff5f51f25f355ef496fca4b06b316e78fcd`,
and arm64 is
`sha256:94f81d83e0b4004eac3b36d9895112740bd9d5524a2981fe6fb7b3e4324f7170`.
The previous Bookworm pin and scan evidence remain documented below; a new
digest requires independent verification and security review, not a floating
tag. Both base variants still have known unresolved findings.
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

### Historical base security review: Docker Hub remained NO-GO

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
was promising but still had open findings and **was not adopted in that snapshot**. This is historical evidence. A later separately reviewed candidate is described below.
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
packaging/docker/verify-native-core.sh HEAD /tmp/survey-core-image-id.txt
packaging/docker/fetch-trivy.sh /tmp/survey-scanner-reviewed
packaging/docker/scan-local-core.sh /tmp/survey-scanner-reviewed/trivy /tmp/survey-core-review "$(cat /tmp/survey-core-image-id.txt)"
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

## Docker hardening candidate: 2027-01-02

### What was verified, and what remains blocked

Official Docker registry anonymous index and per-architecture response bytes
were retrieved and individually hash-verified. Both prior Bookworm and
Trixie manifest lists are unchanged. Actual Trivy 0.77.0 read-only scans of
the four exact **public base manifests** reproduced the earlier comparison:

| Base | Architecture | Critical | High | Medium | Low | Unknown | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bookworm | amd64 | 2 | 88 | 207 | 121 | 23 | 441 |
| Bookworm | arm64 | 2 | 88 | 207 | 121 | 23 | 441 |
| Trixie | amd64 | 0 | 54 | 112 | 72 | 23 | 261 |
| Trixie | arm64 | 0 | 54 | 112 | 72 | 23 | 261 |

The scanner archive and checksum file match the pinned official release.
Neither official DB source was current: freshly downloaded GHCR **and**
the documented AWS ECR alternate both returned DB UpdatedAt
2026-12-31 07:08:14 UTC and NextUpdate 2027-01-01 07:08:14 UTC.
The new scans are unsuppressed stale-database measurements, not current
clean-image assurance. See [Trivy database locations](https://trivy.dev/docs/dev/configuration/db/).
The exact digests, report hashes and scan counts are in
`hardening-base-review.json`. Historical reports remain untouched.

Fresh Debian vendor tracking confirms SQLite
[CVE-2025-7458](https://security-tracker.debian.org/tracker/CVE-2025-7458)
fixed in Trixie while Bookworm remains listed vulnerable (minor/no DSA).
The separate [CVE-2023-45853](https://security-tracker.debian.org/tracker/CVE-2023-45853)
record lists Trixie fixed and notes that the affected MiniZip code is not
built by the older Bookworm zlib source. These observations support the
pinned Trixie **candidate**, not a blanket exploitability determination
or finding suppression. Trixie still has 54 high and 23 unknown matches
per architecture in this snapshot, none of the high/critical matches
with listed fixes. No release waiver.

### Runtime hardening and verification

The initial candidate removed only the older redundant system pip. Actual
hosted full-image scan then identified the remaining venv pip 26.3 and its
18 bundled libraries, including setuptools 70.3.0 with HIGH CVE-2025-47273.
Both native images built and ran successfully, but the strict scans were
NO-GO (stale DB, 55 high, 108 medium, 72 low, 23 unknown, 0 critical, 0
secrets per architecture, plus unexpected vendored inventory). See the
initial [native verification run](https://github.com/wauprianto/SurveyReplay/actions/runs/53249963009).
No findings were ignored.

The revised core prunes the installation-only venv pip **after** the actual
build-stage `pip check`, metadata installation and CLI smoke test. Other
build stages retain the tools needed to install packages; Studio remains
separately gated. Final runtime tests assert the exact six locked application
distributions, import every core dependency and the engine, repeat actual
synthetic CLI checks, and require both system and venv pip imports to be
absent, no Pillow/FastAPI, non-root identity, read-only filesystem, no
external network interfaces, no capabilities and no-new-privileges.
This does not erase lower layers or claim that OS/ensurepip advisories have
disappeared. The full-image scan still sees and rejects any leaked installer
or vendored packages, and fails on unresolved high/critical/unknown findings
and stale DB. Native hosted revalidation is mandatory.

A fresh native CPython 3.12 installation of the actual published 1.1.1
wheel (verified SHA256
`38c2ed90f7c7ad158204a72e6560794a3e63326ba98c23380430aa8693c765bc`)
with exact hashed core dependencies passed pip check and synthetic CLI
45% → 50%, no Pillow. All six arm64-compatible core dependency wheels
were downloaded and hash-verified (not executed). Current exact-version PyPI
JSON metadata for all seven installed packages, including locked pip 26.3,
listed no advisories. That metadata is not a comprehensive full-image check.
This is not the Trixie application container.

Docker daemon/CLI, Podman, Buildah and native arm64 were unavailable in
the local environment. A complete built application image, new runtime
pip removal, restricted runtime assertions, full-image OS/Python/secret
scan and full-image SBOM **were not tested locally**. The earlier hosted
Bookworm runtime proof is historical, not evidence for Trixie. The
reviewed multiarch workflow remains an inactive draft for explicit
approval and trusted native CI runners; no new image was pushed.

The scanner now binds the exact immutable Docker image ID from native
runtime checks to its saved archive config SHA-256, source tree, base
pin, version and exact core lock. It rejects mismatched image identity,
missing OS/Python inventory, extra or outdated Python packages, incomplete
CycloneDX SBOM, stale DB, secret findings and high/critical/unknown
advisories. It operates outside the repository with ignore-file loading
disabled, no ignore-unfixed filter, all severities and explicit offline
dependency resolution. Reports may contain sensitive scanner excerpts;
keep them private and never upload them automatically. Local gate unit
tests exercise synthetic positive/negative evidence; they are not a
container scan or evidence of exploitability.

**GO:** local review of the pinned Trixie security candidate and separately
approved native amd64/arm64 CI to actually build, run and scan it.
**NO-GO:** Docker Hub or other registry publication pending actual dual-arch
complete-image scans with a current database, unresolved finding review,
supply-chain identity/SBOM verification and separate owner approval.
The Studio/PDF Pillow advisory is unchanged; no optional Studio image was
built or published.

## Authorized verification-only PR workflow

The separately authorized `.github/workflows/distribution-review.yml`
is restricted to the selected same-repository PR branch
`codex/surveyreplay-docker-homebrew`. It uses standard public GitHub Actions
Linux amd64 and arm64 runners, not paid or remote Docker infrastructure.
Native build/runtime and strict full-image scan are separate steps: a
red scan caused by stale data, unresolved findings, missing inventory or
scanner failure is a real **NO-GO**, not a passing security check. The
workflow never uploads an image or logs in to a registry. Its small,
short-retention Actions artifacts include only exact identity, DB metadata,
sanitized advisory/count summary and vulnerability-only CycloneDX SBOM
(not raw secret scan excerpts). This addition is verification-only;
no release or merge is authorized by its result.
