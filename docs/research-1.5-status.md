# SurveyReplay 1.5.0 — seven-target research integration checkpoint

**2 January 2027 checkpoint.** The 1.5.0 Stable Python core and fixed-synthetic Research Capsule are published on GitHub, TestPyPI and PyPI; the verified GitHub-only [RC1 pre-release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0rc1) remains intact. Main documentation reflects evidence collected after the immutable release. Historical 1.1.1 artifacts and findings remain unchanged.

| Target | Verified evidence | Remaining gate |
| --- | --- | --- |
| PyPI | [Stable 1.5.0](https://pypi.org/project/surveyreplay/1.5.0/) and [GitHub v1.5.0](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0). [TestPyPI run #37](https://github.com/wauprianto/SurveyReplay/actions/runs/53266792498) and [production run #38](https://github.com/wauprianto/SurveyReplay/actions/runs/53270736030) successfully published via Trusted Publishing; independently verified hashes, cryptographic attestations and clean installation. | GO existing release. Future releases need new reviewed exact tag, owner approvals and protected environments; current docs cannot overwrite existing PyPI metadata. |
| CRAN | The [R SDK 0.4.0 GitHub Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) passed checks on Linux, Windows and macOS with both the Python 1.5.0 and 1.1.1 wheels. | PDF manual, incoming checks, clean installation without an engine, monitored contact, external dependency review and submission approval remain open. |
| conda-forge | [Staged recipes PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480), targets 1.1.1. The [1.5.0 recipe](expansion/conda-stable-1.5.0/README.md) is tested separately. | Eight staged-recipes checks passed on the reviewed PR, but human maintainer review, accepted feedstock, actual channel artifact and independent install remain pending; no change to upstream in this work. |
| Docker Hub | [PR #11](https://github.com/wauprianto/SurveyReplay/pull/11) remains open. [Native AMD64/ARM64 run](https://github.com/wauprianto/SurveyReplay/actions/runs/53250890634) built and passed restricted runtime, exact inventory and zero secrets; strict full-image gate failed for stale database and 54 high, 23 unknown per architecture (0 critical, 107 medium, 71 low). | NO-GO publication. Fresh vulnerability feed and resolution of high/unknown, exact new image evidence, no ignores/degraded checks; no modification to PR #11 or publishing. |
| Homebrew | [Project-maintained public 1.5.0 tap](https://github.com/wauprianto/homebrew-surveyreplay), [actual native Linux/macOS CI](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53274182774) 2/2 source install, exact dependencies, capsule/test, strict audit/style/livecheck. Commit `fc29d809ace83a3d218d56bf3058b235b641ac72`, verified exact PyPI source. | GO third-party tap only. Not Core or bottle; new releases require refreshed resources and separate verification. |
| Zenodo | Public [version DOI 10.5281/zenodo.25892851](https://doi.org/10.5281/zenodo.25892851), [concept DOI 10.5281/zenodo.25887477](https://doi.org/10.5281/zenodo.25887477) and immutable prior [version DOI 10.5281/zenodo.25887478](https://doi.org/10.5281/zenodo.25887478). [Archive verification](expansion/zenodo-1.5.0-publication.md). | GO exact version archive only. DOI registration does not establish peer-reviewed research, full methodology validation or adoption. |
| JOSS | [Local outline](expansion/joss-outline.md), synthetic research dossier and manuscript draft; no actual peer review/submission. | NO-GO. Public project created 31 Dec 2026; current JOSS requires >6 months actual iterative public development plus research use, not merely elapsed time or synthetic benchmarks. Earliest age-only threshold around July 2027, not automatic eligibility. Real research use with permission, verified external engagement, independent methodology review, genuine authors/affiliations/AI disclosure, positive review and tagged archive. |

The 1.5 release introduces a deterministic synthetic research capsule. It is
an additive API, not a new inferential estimator or a claim of complete XLSForm
semantics. The established core report schema and previous public versions
remain intact. Current advanced complex-design and review APIs, Studio and PDF
remain experimental. The open moderate Pillow advisory affects optional
Studio/PDF, not the core CLI/HTML or capsule.

Read the [research capsule guide](research-capsule.md), reproducibility runners
and bounded benchmark in `research/`, and current [JOSS criteria](https://joss.readthedocs.io/en/latest/submitting.html),
[paper guide](https://joss.readthedocs.io/en/latest/paper.html) and
[review criteria](https://joss.readthedocs.io/en/latest/review_criteria.html).
The package is not a substitute for scientific peer review.

## Patch 1.5.1 scope and distribution boundary

The 1.5.1 source incorporates [PR #19](https://github.com/wauprianto/SurveyReplay/pull/19)'s HTTP export integrity fix and [PR #20](https://github.com/wauprianto/SurveyReplay/pull/20)'s documentation/independent released-source conda check. These were combined and validated on main (commit `ebd19958eeb6d12e86a18added0bbba7da9e355e`, [CI](https://github.com/wauprianto/SurveyReplay/actions/runs/53295405070)): 116 tests on eight Python/OS configurations and 17 successful main jobs. Release preparation is separately verified. No change to the statistical engine, API or report schema 1 is intended, and the capsule remains version-scoped. See [connector replay](connector-replay.md).

The exact 1.5.1 release is published on GitHub, TestPyPI and PyPI. The following historical evidence is version-specific to 1.5.0 or earlier. The published R SDK 0.4.0 Beta does not support 1.5.1; the 0.4.1 Beta source candidate adds it, pending a separate R release. Homebrew now provides 1.5.1 ([native CI](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53319604428)) and [Zenodo 1.5.1](expansion/zenodo-1.5.1-publication.md) archives the exact immutable tag. The conda noarch check still builds the immutable 1.5.0 PyPI source, not 1.5.1. The 1.1.1 conda-forge PR remains independent. CRAN, Docker Hub and JOSS remain gated. Each registry or archive requires its own authorization and verification.

## Stable 1.5.0 publication evidence

Exact immutable release commit `1bc4920c6d01bb10e2431bff8079fe023a629402`,
tree `47e0bff08eb66e972ad22cc4690c136a9b189151`. Main CI passed
17/17 jobs; 110 Python tests across the eight-platform/version test matrix.
The test-only pypdf advisory was fixed; core/test resolved dependency audit
reported zero known vulnerabilities, while the optional Pillow advisory remains
open. This is not a security guarantee. Verify-only [run #36](https://github.com/wauprianto/SurveyReplay/actions/runs/53265965800) passed without publishing.

Production PyPI sdist SHA-256
`e8167b4ac59aa0f13acf4d90269884e31eebb0d035515ed4adedec4a6f94f6b8`,
wheel SHA-256
`1ed9ee4b90c73576b47048b486701231e36bb1903aca594b2d5954ffe2694f16`.
TestPyPI and GitHub build archive digests differ, but the 25 package files
matched byte-for-byte; each uploaded artifact matched its own CI manifest.
Official attestations were independently cryptographically verified against the
expected repository/workflow and environment, and clean core installs generated
and verified the fictional capsule. Both protected publication environments
retained the exact v1.5.0 tag and owner review, without temporary authorization
variables or secrets after cleanup.

The following RC evidence remains historical and is not a claim that every
previous experiment was re-run for this documentation-only sync.

## Historical RC1 local engineering evidence

The source regression suite has 109/109 passing tests, including three
new capsule regressions. Capsule generator produced 80,438 bytes with
SHA-256 `7bea90d55606c4e98d153eb46907a8c75e73ac2abb6fca613d684dc838d0ef3d`
in the measured CPython 3.12.16 environment; recomputation and tamper rejection
passed. Separate benchmark 1,000/10,000/50,000 records median
0.200/2.278/10.722 s; traced allocations 342,142/3,232,461/16,098,943 bytes.
See [raw evidence and method](../research/README.md). Measurements are
specific to this synthetic workload, not field use, general speed or RSS.

A fresh independent base R-devel 4.7.0 unstable (2027-01-01 r91210)
reference grouped normalized PSU linearization scores by stratum and
reproduced mean 4.5 and variance 2.0. This is a separate base-R calculation,
not a fresh `survey::svymean` run (that package was unavailable), and is not
evidence of general design-estimator validity.

Local package validation: separate wheel and sdist installations both
reported exact candidate version and passed `pip check`; the actual
research ZIP regenerated byte-identically across both. Existing independent
three-case exact research runner and innovation design/review runner each
produced byte-identical repeated outputs. Strict Twine/source matching
passed. Fresh resolved runtime audit: five core dependencies, zero known
vulnerabilities; optional Studio 23 dependencies, one scoped moderate
Pillow 13.0.0 CVE-2026-137940 remains open, not fixed. No local physical
device/browser testing or new live ODK/Kobo data; previous hosted evidence is
for the earlier release.

### R-devel preparation, not CRAN acceptance

In a separate isolated workspace, actual R-devel 4.7.0 unstable
(2027-01-01 r91210) built the unchanged R package 0.3.0 from the exact
reviewed main source and ran a partial `R CMD check --as-cran --ignore-vignettes --no-manual`
with remote incoming checks disabled. Result 0 errors, 0 warnings, 1 note
(no prebuilt vignette index with `--no-build-vignettes`, rmarkdown absent in
that environment). All four test files passed, including actual CLI,
diagnostic and experimental design integration with independently downloaded
official Python 1.1.1 wheel (SHA-256
`38c2ed90f7c7ad158204a72e6560794a3e63326ba98c23380430aa8693c765bc`).
R source tarball SHA-256
`1f6e1c06bb17d33e03c53c34cfb0a554b64c58ac485cdc66948cba7735c0af02`.
The subsequent full vignette source build also passed after restoring all
optional dependencies (rmarkdown 2.33, knitr 1.53, jsonlite 2.1.0,
processx 3.10.0). Exact full R source tarball SHA-256
`9e04fe13f5c61715ae6cc06cc63e01382043587280f3d7e3ba9051f1469c5621`.
Actual `R CMD check --as-cran --no-manual` with remote incoming checks
disabled, but no vignette skip, completed 0 errors, 0 warnings, 0 notes;
all four tests and actual official Python 1.1.1 integration, examples,
installed vignette and vignette rebuild passed. The separate unconstrained
full manual check failed with 1 error, 1 warning, 2 notes due only to missing
host pdflatex.fmt, texi2dvi and tidy (PDF manual/HTML validation tooling,
and leftover manual .tex). Complete CRAN submission remains NO-GO pending
manual tools, monitored owner-approved maintainer email and policy review.
Prior actual three-platform ordinary checks are historical evidence; no
external checks or submissions were requested. That historical 0.3.0 Beta build used the official Python 1.1.1 wheel. The subsequent 0.4.0 Beta release extends the supported versions.

## R SDK 0.4.0 GitHub Beta

The separately versioned R package extends the reviewed Python
bridge to exact released Python 1.5.0, retains historical compatibility and
does not duplicate the Python statistical engine. The existing GitHub R
0.3.0 Beta archive remains immutable. In actual isolated R-devel tests,
all four scripts passed independently against both official Python wheels
(1.1.1 and 1.5.0; eight runs total). The tests cover synthetic CLI output,
logic diagnostics, experimental design/poststratification, malformed or
mismatched versions, group/privacy boundaries, timeouts and offline behavior.
The independent base-R design reference again gives mean 4.5, variance 2.0.
Full R-devel source package build (including vignette) and
`R CMD check --as-cran --no-manual` also passed for each independently
installed official engine, with 0 errors, 0 warnings and 0 notes in both
runs. Remote incoming checks were disabled; the PDF manual and actual
CRAN incoming review were not performed. Installed-package examples,
vignette installation/rebuild and all four test files passed in both runs.
The checked local R source tarball was 35,454 bytes, SHA-256
`5f631137df304a968c75ef64892bf223ea282857b3dfb98627d0b2a52d0f0d7a`.
That exact checksum and size match the [GitHub Beta archive](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta)
built from commit `127f23a917b71666e7f4779a075c9e3b889011cd`. Hosted Linux,
macOS and Windows checks passed against the two reviewed Python versions.
The R release is independent of the Python 1.5.0 DOI. There has been no
CRAN submission.
