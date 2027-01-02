# surveyreplayr 0.4.1 (Beta candidate, not published)

- Extend the reviewed exact core, logic and fixed design bridge allowlists to Python 1.5.1; retain all prior explicitly supported engines.
- Preserve schema, transport, privacy and numeric behavior; reject mismatched report versions and unreviewed versions (including 1.5.2).
- Run released-wheel compatibility checks for Python 1.1.1, 1.5.0 and 1.5.1, plus the independent no-engine R check. This does not change the Python distribution or authorize CRAN submission.

# surveyreplayr 0.4.0 ([GitHub Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta))

- Extend only the reviewed engine-version allowlists to exact Python 1.5.0
  for replay, logic diagnostics and experimental design bridges.
- Retain all prior supported versions and schema-1 contracts. Reject engine
  and report version mismatches in both directions; no additional engine
  versions are implied or automatically installed.
- Recheck both public Python 1.1.1 and 1.5.0 wheel identities with frozen
  reports, synthetic design reference, privacy and malformed-output tests.
- Research Capsule remains available from the Python SDK/CLI, not a new
  R API. Published R 0.3.0 Beta remains immutable. No CRAN submission.

# surveyreplayr 0.3.0 (GitHub Beta)

- Add static supported-subset logic diagnostics through the reviewed Python
  1.1.0/1.1.1 CLI and offline aggregate report overview in base R.
- Validate strict scalar inputs and reject complex numeric values, remote
  resolved UNC paths and linked private output files.
- Keep the existing exact engine compatibility and report contracts; no
  underlying Python statistical or package-version changes.
- Offline examples do not execute an ambient Python interpreter. Additional
  opt-in integration and malformed-report tests exercise new boundaries.
- No CRAN or R-universe submission or external check service.

# surveyreplayr 0.2.1 (local Alpha candidate)

- Add separately verified exact Python 1.1.1 compatibility while retaining
  earlier supported versions; design APIs remain experimental.
- Add package overview, runnable offline examples and tutorial vignette.
- Clarify CRAN readiness and external-engine limitations. No submission.

# surveyreplayr 0.1.0 (local alpha prototype)

- Introduces `replay_diff()` and `replay_audit()`, a thin local interface to
  the explicitly supported SurveyReplay Python 0.2.0b1, 0.2.0rc1 and 1.0.0 CLIs.
- Preserves schema-1 JSON results and refuses unsupported engine versions.
  Python 1.0.0 compatibility is not an R SDK stable release: R remains Alpha.
- No R-native statistical implementation, service integration, automatic
  Python installation, or CRAN submission.

## 0.2.0 (local Alpha candidate)

* Add exact 1.1.0 support to existing replay functions after a frozen
  replay fixture comparison; retain all previously verified versions.
* Add experimental, exact-version-gated design estimation and
  post-stratification wrappers through a fixed local Python bridge.
* No independent statistical implementation, arbitrary Python code,
  automatic installation, or R registry submission.
