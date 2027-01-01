# 1.0.0 stable-core release readiness — historical record

**Historical checklist:** below records the pre-release state, not current registry status. 1.0.0 Stable core was subsequently published to GitHub, TestPyPI and PyPI. See [release v1.0.0](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.0.0) and [PyPI 1.0.0](https://pypi.org/project/surveyreplay/1.0.0/).

Parent: RC1 main `f70adaf2bc002b55453371f21a522232123cb5f9`, tree
`e84e90e3b4d34c0ba88b698927b32b0309e7429a`.
[RC1 GitHub pre-release](https://github.com/wauprianto/SurveyReplay/releases/tag/v0.2.0rc1)
is immutable. Published registry version remains 0.1.0a3 Alpha.
1.0.0 is an unpublished local candidate for the **Python offline core only**.

## Confirmed issues addressed after RC

- An invalid numeric-positive code such as `yes` for a numeric calculated
  outcome previously returned 0% without warning. Reject incompatible codes,
  while retaining text calculation and ordinary numeric-code behavior.
- A choice row containing different `list_name` and `list name` silently chose
  one. Reject disagreement rather than guessing intended metadata.
- JSON escaped unpaired surrogates could survive form parsing and crash UTF-8
  report emission. Reject these and terminal control characters in form,
  CSV/XLSX cell, and positive code input; preserve multiline and Unicode text.
- Reject empty/non-string target, weight and group names explicitly.
- Preserve historical schema-1 fixture results; advance only actual engine
  version. See [core public contract and migration](api-contract.md).

## Release gates (separate owner approval at every irreversible stage)

- [ ] Exact candidate branch CI: 8 Python runtime matrix jobs, strict build,
  clean installs, CodeQL, dependency audit, research, real Chromium, R
  compatibility, Docker core and noninstallable Homebrew checks.
- [ ] Owner approves scope: core offline Stable; optional PDF/Studio still
  experimental and scoped open Pillow advisory is not described as fixed.
  No replacement of the optional features merely to obtain a green audit.
- [ ] Merge reviewed exact commit and validate main. Preserve historical
  Alpha and RC source/tag/distributions.
- [ ] New immutable v1.0.0 release only after approval (verify-only on tag,
  exact commit and artifact checksums, no publishing credentials).
- [ ] Separate owner authorization to renew exact TestPyPI allowlist +
  protected environment, TestPyPI run, download/provenance/clean install.
- [ ] Separate authorization for PyPI exact-tag publication after TestPyPI
  succeeds; verify exact registry bytes and provenance, remove temporary
  approval SHA variables. Current protected environments remain locked to a3.
- [ ] External channel preparation (conda, Zenodo, CRAN, Docker Hub,
  Homebrew, JOSS) is not external acceptance or distribution. Review Stable
  archive/source, checksum, platform/security gates before any submission.

NO-GO for stable **public** distribution until exact hosted checks and the
owner's explicit advisory/scope decision. No real records/live connector
calls, OS-image security scan, arm64 runtime, physical-device accessibility,
or full survey methodology equivalence are claimed. 1.1+/2.0 remains future
work, not implemented in this candidate.
