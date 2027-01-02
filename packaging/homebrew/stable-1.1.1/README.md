# SurveyReplay 1.1.1 Homebrew verification

The [project tap](https://github.com/wauprianto/homebrew-surveyreplay#install) now distributes the core CLI. [Public tap CI](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53254799956) passed on Linux and macOS. The local checks and submission plan below describe the earlier rehearsal. They do not describe the live tap.

## Package scope and exact sources

- Published [PyPI 1.1.1](https://pypi.org/project/surveyreplay/1.1.1/),
  [GitHub tag v1.1.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.1)
  commit `d763973d54fe7b47056e743f63e7c8a5062c6844`; package source
  SHA-256 `eb200fff46b590027f90aa816e952f398a77ea0e85247b379446aaff21671630`
  (159030 bytes). It is the actual public PyPI sdist, not the subsequent
  main checkout. Project source tag, engine version, PyPI and Zenodo
  publication are unchanged.
- Formula uses MIT license, immutable PyPI 1.1.1 sdist, private virtualenv
  with supported Homebrew `python@3.12` (official API: 3.12.16, neither
  deprecated nor disabled at verification); native rehearsal matches this.
  A third-party tap may deliberately choose a supported minor. Recheck
  compatibility, preferred Python and Homebrew policy at any future
  reconsideration of core inclusion. No claim of Python 3.15 support.
- Five exact recursive core runtime sdists: defusedxml 0.7.1, et-xmlfile 2.0.0,
  openpyxl 3.1.5, MarkupSafe 3.0.4, Jinja2 3.1.6. No optional Studio/PDF/Pillow.
  Four portable build-tool wheels: packaging 26.4, setuptools 84.2.1,
  wheel 0.48.0, flit-core 3.12.0. All ten registry artifact metadata and
  downloaded source SHA-256 values were independently matched. All selected
  files were not yanked; actual build-backend requirements were verified
  from the six sdists. Every resource URL and hash, including build tools,
  is in [sources.lock.json](sources.lock.json). Source signatures are not
  reverified by these digest checks.
- Explicit build-tool and runtime stages are used instead of the helper's
  default build isolation, because 3.12 omits bundled setuptools and isolated
  PEP 517 could otherwise fetch new build backends. Homebrew's official
  `virtualenv_create`, `pip_install` and `pip_install_and_link` methods
  install local staged files, with `PIP_NO_INDEX=1` and build isolation disabled.
  The official helper at Homebrew 7.0.25 supports staging pure Python wheel
  resources and installing them by filename. Normal Homebrew resource
  downloads are expected; the installed CLI does not require network access
  for its synthetic demonstration or local reports. No automatic self-update.
- The formula uses PyPI livecheck and tests actual installed CLI version,
  synthetic JSON estimates 45% and 50%, +5 points and 200 no longer eligible,
  and absence of PIL/FastAPI. Statistical claims remain descriptive; see
  the release security and method documentation for limits and connectors.

## Validation evidence (2 January 2027)

| Check | Result |
| --- | --- |
| Source and resource hashes against public registry | 10/10 exact, verified downloaded bytes |
| Official Homebrew client | Fresh local non-system Linux x86_64 prefix bootstrapped, HEAD `4c23a85fb09a162b9ca9b04c70c35b2fd8e2a831`; actual formula metadata parsed as 1.1.1, MIT, sole runtime formula python@3.12, exact source SHA, no bottle |
| Ruby portable syntax | Ruby 4.0.10, `ruby -c` returned Syntax OK |
| Native CPython 3.12.16 | Offline source rehearsal installed build tools and five actual runtime sdists, plus app sdist; `pip check` passed |
| Native CLI test | Version 1.1.1; exact 45 to 50, +5 points, 200 left; PIL and FastAPI absent |
| Artifact identity | 24 original tag package files and MIT LICENSE match the actual PyPI source archive byte-for-byte |
| PyPI version advisory metadata | All ten pinned versions returned empty vulnerability arrays at check; not an exhaustive audit or OS-level scan |
| Homebrew audit | Blocked by Bundler RubyGems TLS certificate verification on both original attempt and system-CA retry; not passed |
| Homebrew style/livecheck | Developer-gem bootstrap not available; no passing official style/livecheck result |
| Homebrew source install/test | Attempted in a workspace-only prefix; 24 dependencies planned, including nine source builds due nondefault prefix and incompatible bottle relocation. Homebrew also reported its own sandbox unavailable. No successful application installation or `brew test` claim. |

The native source rehearsal is not an actual Homebrew installation, and does
not demonstrate bottles, relocation or a native macOS build. Reproduce it on
CPython 3.12 using a private venv and actual locked archives:

```sh
python3.12 packaging/homebrew/stable-1.1.1/rehearse.py --archives /path/to/verified-archives
```

Omit `--archives` to fetch only the exact pinned public objects; all installs
use no index, no dependency resolution and no build isolation. Rehearsal uses
synthetic data only, an isolated temporary directory, and local cleanup.

## Submission gates

The appropriate eventual route is a separately owner-authorized third-party
tap, not an immediate `homebrew/core` PR. Homebrew's
[package acceptance policy](https://docs.brew.sh/Package-Acceptance-Policy)
has public-interest and maintenance criteria, a higher normal threshold for
self-submission, and a documented age expectation for new repositories. The
canonical project was created 31 December 2026; at the 2 January check GitHub
reported zero forks/watchers/stars. It does not meet the normal core acceptance
thresholds; no exception or endorsement is claimed. Homebrew's official formula
API returned 404 for `surveyreplay`, and the core PR/issue search returned no
matching entry at verification. These checks do not reserve the name or
exclude all third-party taps; repeat them before publication.

Before a separately approved public tap or future official submission,
run complete Homebrew formula audit/style, source install, livecheck and
functional test in a supported clean prefix; repeat on macOS Apple Silicon,
Intel where supported, and Linux. Recheck the latest relevant dependencies and
advisories, license, release provenance, install/uninstall/reinstall and
bottle policy. The optional Studio/PDF Pillow advisory remains out of scope
and those dependencies must not be added silently. Do not create a public
tap or announce an install command until separately approved and verified.

Official references:
[Language-Specific Formulae](https://docs.brew.sh/Language-Specific-Formulae),
[Virtualenv helper](https://docs.brew.sh/rubydoc/Language/Python/Virtualenv.html),
[Formula Cookbook](https://docs.brew.sh/Formula-Cookbook),
[Acceptable Formulae](https://docs.brew.sh/Acceptable-Formulae),
[Homebrew Linux](https://docs.brew.sh/Linuxbrew),
[Support Tiers](https://docs.brew.sh/Support-Tiers),
[Adding Software](https://docs.brew.sh/Adding-Software-to-Homebrew).

## Authorized verification-only PR workflow

The same repository's selected PR branch `codex/surveyreplay-docker-homebrew`
has a separately authorized verification-only workflow using standard
Ubuntu 24.04 and macOS 15 runners with Homebrew's supported local prefixes.
It copies this formula to an ephemeral local tap (`tap-new --no-git`),
checks its source identity and explicitly trusts only that copied formula
(on the ephemeral runner, never the whole tap), runs a real source install, functional test
and pip check, and independently runs the official strict online audit,
style and livecheck even if an earlier install step fails. Each failing
check retains its actual non-zero status. No public tap/core PR, bottle,
registry upload, payment, or TLS bypass occurs. Passing one platform
does not imply the other or official Homebrew acceptance.
