# SurveyReplay R SDK — local alpha 0.1.0

This prototype keeps the SurveyReplay Python engine as the sole source of
statistical calculations. It is not on CRAN or R-universe, and is not a
replacement for the R survey-analysis ecosystem.

## Local setup (explicitly opt in)

- R >= 4.1; R dependencies: jsonlite and processx.
- Python >= 3.11, with exactly **SurveyReplay 0.2.0b1, 0.2.0rc1 or 1.0.0**
  installed in a dedicated environment. Install from a trusted checkout,
  reviewed local wheel or verified registry release. Confirm which specific
  versions are published before selecting an artifact: an approved 1.0.0
  Python source candidate does not imply a registry upload. The older public
  Alpha is not a substitute. The compatibility allowlist must be reviewed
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
- Compatibility is explicitly limited to Python 0.2.0b1, 0.2.0rc1 and 1.0.0,
  all schema 1. Report version must match the subprocess version probe.
  Engine upgrades require fresh fixtures and compatibility tests. Python
  1.0.0 compatibility does not make the R package Stable; the R SDK remains
  Alpha 0.1.0 with an independently reviewed release gate.

## Tests

    R CMD build packages/r
    R CMD check --no-manual --no-build-vignettes surveyreplayr_0.1.0.tar.gz

The default tests use synthetic fixtures and mock execution without needing
Python. To also test the real installed interpreter, set the test-only
SURVEYREPLAY_TEST_PYTHON environment variable to its absolute path before
running check. Set SURVEYREPLAY_TEST_ENGINE_VERSION to the exact tested version
(default 1.0.0). The integration test checks the complete report against the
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
5. Obtain explicit owner approval for any distribution. No submission, new
   registry, DOI, or release is part of this local prototype.

## Bahasa Indonesia

Paket R ini adalah prototipe untuk menjalankan engine SurveyReplay Python
secara lokal. Siapkan Python dan paket engine yang sesuai secara manual.
Gunakan replay_diff() untuk membandingkan dua formulir dan replay_audit()
untuk mengukur perubahan pada data historis yang sama. Tidak ada komputasi
statistik terpisah di R, instalasi otomatis, unggahan, maupun akses konektor.
Hasil adalah list R yang mempertahankan struktur JSON engine. Periksa
peringatan, batasan metodologi, dan keamanan data sebelum membagikan hasil.
CRAN belum diajukan; validasi lintas sistem operasi dan persetujuan pemilik
masih diperlukan.
