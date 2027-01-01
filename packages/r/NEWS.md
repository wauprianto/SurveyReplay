# surveyreplayr 0.1.0 (local alpha prototype)

- Introduces `replay_diff()` and `replay_audit()`, a thin local interface to
  the explicitly supported SurveyReplay Python 0.2.0b1, 0.2.0rc1 and 1.0.0 CLIs.
- Preserves schema-1 JSON results and refuses unsupported engine versions.
  Python 1.0.0 compatibility is not an R SDK stable release: R remains Alpha.
- No R-native statistical implementation, service integration, automatic
  Python installation, or CRAN submission.
