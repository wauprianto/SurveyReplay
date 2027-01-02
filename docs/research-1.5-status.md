# SurveyReplay 1.5.0 — seven-target research integration checkpoint

**2 January 2027 checkpoint.** The 1.5.0 Stable candidate follows the verified GitHub-only [RC1 pre-release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0rc1). Registry publication, new archive and ecosystem upgrades require separate approval. Historical 1.1.1 artifacts and findings remain unchanged.

| Target | Existing evidence | Candidate gate |
| --- | --- | --- |
| PyPI | [Stable Python core 1.1.1](https://pypi.org/project/surveyreplay/1.1.1/) and [immutable GitHub v1.1.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.1). | 1.5.0 requires regression, reviewed CI, exact stable tag and separate TestPyPI then production approval. Verify-only is default; publication requires exact tag/commit, protected environment and owner SHA gates. Immutable RC remains verification-only. |
| CRAN | [R SDK 0.3.0 Beta pre-release](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.3.0-beta) and local/cross-OS R checks; no CRAN submission. | R-devel source checks, supported-platform evidence, owner-approved monitored maintainer email, external-engine eligibility editorial review, nontrivial offline R functionality and separate submission approval. R Beta explicitly supports released Python 1.1.1, not 1.5.0. |
| conda-forge | [Staged recipes PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480), submitted exact 1.1.1; local Linux noarch build/install. | Eight staged-recipes checks passed on the reviewed PR, but human maintainer review, accepted feedstock, actual channel artifact and independent install remain pending; no change to upstream in this work. |
| Docker Hub | [PR #11](https://github.com/wauprianto/SurveyReplay/pull/11) remains open. [Native AMD64/ARM64 run](https://github.com/wauprianto/SurveyReplay/actions/runs/53250890634) built and passed restricted runtime, exact inventory and zero secrets; strict full-image gate failed for stale database and 54 high, 23 unknown per architecture (0 critical, 107 medium, 71 low). | NO-GO publication. Fresh vulnerability feed and resolution of high/unknown, exact new image evidence, no ignores/degraded checks; no modification to PR #11 or publishing. |
| Homebrew | [Project-maintained public 1.1.1 tap](https://github.com/wauprianto/homebrew-surveyreplay), [actual public native Linux/macOS CI](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53254799956) 2/2 source install, dependency verification, test, audit/style/livecheck. | GO existing third-party tap only. Not Core or bottle. Candidate not in tap; new exact PyPI source, resources and approval required for future upgrade. |
| Zenodo | Public exact historical [version DOI 10.5281/zenodo.25887478](https://doi.org/10.5281/zenodo.25887478), [concept DOI 10.5281/zenodo.25887477](https://doi.org/10.5281/zenodo.25887477) and verified source provenance, version 1.1.1. | New approved exact tagged archive and metadata validation. Do not attach historical DOI to the candidate or invent a new DOI. |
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
external checks or submissions were requested. The R bridge stays at 0.3.0 Beta and requires a
declared supported Python version. This candidate's CI rechecks the exact
official Python 1.1.1 wheel rather than falsely adding 1.5.0 to its allowlist.
