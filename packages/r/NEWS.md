# surveyreplayr 0.3.0 (local Beta candidate)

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
