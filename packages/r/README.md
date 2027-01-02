# SurveyReplay R SDK 0.4.1 Beta candidate

The immutable **0.4.0 Beta** is the current published R release; it does not accept Python 1.5.1. For that release, download `surveyreplayr_0.4.0.tar.gz` and `SHA256SUMS.txt` from the [GitHub Beta release](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta). Verify the archive against the manifest. The published file is 35,454 bytes with SHA-256 `5f631137df304a968c75ef64892bf223ea282857b3dfb98627d0b2a52d0f0d7a`. Install `jsonlite` and `processx`, then run `install.packages("surveyreplayr_0.4.0.tar.gz", repos = NULL, type = "source")` from the download directory. Use `replay_overview()` to read a saved report in R alone. For that release use an accepted 1.5.0 or 1.1.1 interpreter. The instructions below concern only the separately reviewed 0.4.1 source candidate, not a published R release.

This R package keeps the SurveyReplay Python engine as the sole source of
statistical calculations. It is not on CRAN or R-universe, and is not a
replacement for the R survey-analysis ecosystem.

## Local setup (explicitly opt in)

- R >= 4.1; R dependencies: jsonlite and processx.
- Python >= 3.11, with exactly **SurveyReplay 0.2.0b1, 0.2.0rc1, 1.0.0, 1.1.0, 1.1.1, 1.5.0 or 1.5.1**
  installed in a dedicated environment. The recommended engine for new users is [public Python 1.5.1](https://pypi.org/project/surveyreplay/1.5.1/); [Python 1.5.0](https://pypi.org/project/surveyreplay/1.5.0/) and [Python 1.1.1](https://pypi.org/project/surveyreplay/1.1.1/) remain supported;
  the older allowlist is retained for existing reviewed installations, not a
  recommendation to install prerelease engines. The compatibility allowlist must be reviewed
  again with every new engine version before adding it.
- From the repository checkout, install the R package yourself:

    R CMD INSTALL packages/r

- Run R with an explicitly configured interpreter:

    library(surveyreplayr)
    python <- "/absolute/path/to/venv/bin/python"
    # Windows: use the absolute path to venv/Scripts/python.exe
    before <- system.file("extdata", "before.json", package = "surveyreplayr")
    after <- system.file("extdata", "after.json", package = "surveyreplayr")
    data <- system.file("extdata", "responses.csv", package = "surveyreplayr")

    diff <- replay_diff(before, after, python = python)
    report <- replay_audit(before, after, data, target = "working",
                          positive = "yes", weight = "weight", python = python)
    report$result$before$estimate    # 60
    report$result$after$estimate     # approximately 66.6667
    report$result$delta              # approximately 6.6667 percentage points
    report$result$flow

Alternatively, set SURVEYREPLAY_PYTHON yourself before calling the exported
functions. There is no package installation, dependency discovery, network
retrieval or subprocess during R package load.

The synthetic data contains four people. Weights sum to 5 and positive
weights to 3 before the age-rule change (60%). The revised eligible weights
sum to 3 and positive weights to 2 (200/3%). The exact difference is 20/3
percentage points. The fixture is not real research data.

## Security, privacy, and reproducibility

- Inputs are existing regular local files, max 16 MiB; URL and UNC inputs
  are refused. R passes literal arguments to the CLI using processx, never
  a constructed shell command. The engine imports in Python isolated mode.
- The configured interpreter is trusted. Use a reviewed virtual environment
  and trusted package dependencies. This wrapper does not enforce an OS-level
  sandbox or deny network access to malicious Python code.
- The subprocess is time-bounded; a private temporary directory is used for
  the JSON output and cleaned on normal/error exits. Do not assume secure
  erasure on crash or disk media. Output is limited to 64 MiB before parsing.
  R does not log engine stderr, because labels and paths may be sensitive.
  For private troubleshooting, use the engine CLI locally with synthetic files.
- Results preserve named lists, array order and JSON nulls. Strictly inspect
  output warnings, provenance hashes and methodology. No CSV conversion or
  reimplementation of the numerical engine. The R wrapper does not run Kobo,
  ODK, Studio, PDF generation, or network connectors.
- Group names and form labels can contain identifying data; small-group
  suppression is opt-in, not anonymization. Do not use real survey data in
  tests or publish report contents with the software.
- Compatibility is explicitly limited to Python 0.2.0b1, 0.2.0rc1, 1.0.0, 1.1.0, 1.1.1, 1.5.0 and 1.5.1,
  all schema 1. Report version must match the subprocess version probe.
  Engine upgrades require fresh fixtures and compatibility tests. Python 1.5.x compatibility does not make the R package Stable; the R SDK has its own Beta release.

## 0.4.1 Beta candidate compatibility

The candidate adds exact Python 1.5.1 to the R replay, logic and experimental
design transport allowlists. It does not change numerical calculations or
schema. The GitHub release of the R candidate requires separate approval and
cross-platform checks; CRAN submission is not implied.

## 0.4.0 Beta compatibility (historical)

This release adds Python 1.5.0 to the list of compatible versions. The numerical engine and report schema are unchanged. The Python 1.5.0 Research Capsule may be run using the Python
SDK or CLI; no R capsule wrapper is included.

## Diagnostics and local overview (introduced in 0.3.0 Beta)

Run static form diagnostics using the Python 1.1.0, 1.1.1, 1.5.0 or 1.5.1 engine:

    diagnostics <- replay_validate(before, python = python)
    diagnostics$status
    diagnostics$issues

This is a supported-subset review, not a full XPath, repeated group or ODK
runtime validation. Findings expose form field names, not respondent records.

Review an existing aggregate report entirely in R, without invoking Python:

    saved <- jsonlite::fromJSON(
      system.file("extdata", "expected-audit.json", package = "surveyreplayr"),
      simplifyVector = FALSE
    )
    view <- replay_overview(saved)
    view$summary
    view$delta
    view$comparison_available

This offline view retains counts and estimates and reports whether a comparison
is withheld. It performs shape and invariant checks but not authentication,
recalculation or hash verification. It excludes labels, group details, form
metadata and raw records. Its small aggregate counts can still disclose
information. Inspect the full report and provenance before sharing.

0.4.1 uses a numeric version compatible with R package version syntax. This is a Beta source candidate, not a GitHub release. The package has not been submitted to CRAN.

## Tests

    R CMD build packages/r
    R CMD check --no-manual surveyreplayr_0.4.1.tar.gz

The default tests use synthetic fixtures and mock execution without needing
Python. To also test the real installed interpreter, set the test-only
SURVEYREPLAY_TEST_PYTHON environment variable to its absolute path before
running check. Set SURVEYREPLAY_TEST_ENGINE_VERSION to the exact tested version
(default 1.1.1; set 1.5.0 or 1.5.1 for the corresponding exact engine). The integration test checks the complete report against the
checked-in Beta fixture, substituting only the separately asserted expected
engine version and comparing the remaining result unchanged. Setup is manual
and should occur before checking. No downloads
occur during package tests or examples.

## CRAN readiness gate (not a submission)

1. Confirm package name availability and an owner-approved maintainer email.
   DESCRIPTION uses the existing repository's author identity and GitHub
   noreply contact for local prototype metadata only; a valid maintainer
   contact is required before a submission.
2. Review Python runtime availability, external-software requirements and
   supported platforms against current [CRAN policy](https://cran.r-project.org/web/packages/policies.html)
   and [external-library guidance](https://cran.r-project.org/web/packages/external_libs.html).
   Runtime requirements must not result in automatic installs or network calls.
3. Freeze and independently review the stable Python engine and supported
   schema versions. Confirm the package's scope (thin wrapper, no native R
   statistical engine) and licensing.
4. Run actual Linux, Windows and macOS R CMD check plus core integration,
   including path encodings, process timeout/cleanup, and independently
   validated survey cases. Confirm all dependencies resolve without paid
   services. Verify package naming, provenance and maintainer obligations.
5. Obtain owner approval before submitting to CRAN. The GitHub Beta has its own version and no separate DOI.

## Bahasa Indonesia

Rilis R yang sudah terbit adalah 0.4.0 Beta, belum mendukung Python 1.5.1. Unduh `surveyreplayr_0.4.0.tar.gz` dan `SHA256SUMS.txt` dari [rilis GitHub 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta). Cocokkan SHA-256 sebelum menginstal. Rilis tersebut mendukung Python SurveyReplay 1.5.0 dan 1.1.1. Kandidat sumber 0.4.1 Beta menambah dukungan tepat 1.5.1; belum dirilis, menunggu validasi lintas platform dan persetujuan. Fungsi `replay_overview()` dapat membaca laporan tersimpan tanpa Python. Fungsi analisis menjalankan mesin SurveyReplay Python
secara lokal. Siapkan Python dan paket engine yang sesuai secara manual.
Gunakan replay_diff() untuk membandingkan dua formulir dan replay_audit()
untuk mengukur perubahan pada data historis yang sama. Tidak ada komputasi
statistik terpisah di R, instalasi otomatis, unggahan, maupun akses konektor.
Hasil adalah list R yang mempertahankan struktur JSON engine. Periksa
peringatan, batasan metodologi, dan keamanan data sebelum membagikan hasil.
Pengujian GitHub 0.4.0 telah lulus di Linux, Windows, dan macOS; validasi lintas platform kandidat 0.4.1 merupakan tahap terpisah. Pengajuan ke CRAN masih memerlukan pemeriksaan lanjutan dan persetujuan pemilik.

## Experimental design integration (0.2.0 Alpha candidate)

The new local bridge is separately gated to exactly Python 1.1.0, 1.1.1, 1.5.0 or 1.5.1. This is
not a stable R release or a CRAN claim. The existing replay functions retain
all prior supported versions, with explicit additional 1.5.1 compatibility subject to the frozen replay fixture and actual engine tests.

    values <- c(1,3,5,7,2,4,6,8)
    weights <- c(1,2,1,2,2,1,2,1)
    strata <- rep(c("a","b"), each = 4)
    psu <- rep(c("p","p","q","q"), 2)
    units <- as.character(seq_along(values))
    estimate <- replay_estimate(values, weights, strata, psu, units,
                   design = "with_replacement_ultimate_psu", python = python)
    estimate$result$estimate       # 4.5
    estimate$result$variance       # 2
    estimate$result$design_df      # 2

    calibrated <- replay_poststratify(c(1,2,4,6), c("a","a","b","b"),
                   as.character(1:4), c(a=30,b=50), python = python)
    unlist(calibrated$result$weights) # 10, 20, 20, 30

These are synthetic examples. The estimate is ratio linearization under
independent strata and a with-replacement ultimate-PSU approximation, with
fixed inverse-inclusion-probability sampling weights. It does not infer
sampling design, handle FPC, multi-stage variance, domains, missingness,
calibration-adjusted uncertainty or return confidence intervals. Proportions
are fractional (0–1), unlike the original replay audit percentages.
Few PSUs and zero estimated variance require caution. Post-stratification
weights are ordered, per-unit local data, not anonymous; calibration does
not guarantee representativeness and must not be used as fixed sampling
weights for this estimator. R numeric inputs have R floating-point precision.

The bridge executes one installed, fixed Python script with literal argv,
isolated import mode, a bounded JSON request and response in a private
temporary directory, and no arbitrary code or network installation.
Only the experimental engine's validated structured output is returned,
not raw identifying labels. The existing trusted-interpreter and crash
limitations apply. Cross-platform CI and separate R publication review
are required before release; no CRAN submission is implied.

## Submission readiness evidence (local preparation only)

The current CRAN package index and archived package directory were checked
case-insensitively on 2027-01-02: no exact entry for `surveyreplayr` was
observed. This does not reserve the name or establish submission acceptance.
Recheck before submitting.

See [CRAN repository policy](https://cran.r-project.org/web/packages/policies.html),
[submission checklist](https://cran.r-project.org/web/packages/submission_checklist.html),
and [external software guidance](https://cran.r-project.org/web/packages/external_libs.html).
The Beta uses an existing repository noreply address, not a
verified public maintainer contact. An owner-approved, monitored address,
current R-devel/Windows/macOS checks, external Python runtime review and
CRAN incoming review remain publication gates. No package, email or account
was submitted. The bundled HTML tutorial is built offline; install Python
and any desired engine manually before exercising its illustrative engine calls.

CRAN is not a Beta development registry. Before requesting submission,
complete R-release/R-devel checks including native Windows/macOS, and
resolve CRAN's external software requirements (the exact SDK allowlist
is intentional schema compatibility, not a build dependency, but still
requires editorial review). Package tests/examples/vignette run offline
without Python by default. The opt-in actual engine tests are additional,
not a prerequisite for installing or checking the R package.

The official checklist also requires reviewed maintainer contact, license,
no significant notes/warnings/errors, and publication-quality software.
No external submission (including win-builder/R-hub), account creation or
mail was performed. The winter CRAN closure announced in the official
checklist is 22 December 2026–7 January 2027. Recheck policy before submission.

For the underlying Python research software, cite the version actually used: Wau (2027),
[Python 1.5.1](https://doi.org/10.5281/zenodo.25901873),
[Python 1.5.0](https://doi.org/10.5281/zenodo.25892851) or
[Python 1.1.1](https://doi.org/10.5281/zenodo.25887478). The [concept DOI](https://doi.org/10.5281/zenodo.25887477) identifies the version series. No Python version DOI identifies the separate R Beta.
