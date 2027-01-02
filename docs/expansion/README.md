# Multi-ecosystem expansion — readiness and evidence

The public Python core and Research Capsule are [1.5.1 on PyPI](https://pypi.org/project/surveyreplay/1.5.1/).
The [Zenodo 1.5.1 archive and DOI](zenodo-1.5.1-publication.md) are published and
verified. [conda-forge staged-recipes PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480)
is submitted, awaiting review; the channel package is not published. Earlier
Alpha/1.0.0 drafts below are retained as historical evidence.

## conda-forge

- [1.5.0 isolated package check](conda-stable-1.5.0/README.md) uses the released Python source. The existing 1.1.1 submission remains separate.

- [1.1.1 exact recipe and local build](conda-stable-1.1.1/README.md); see the
  open PR above for current external status. No feedstock or public package
  installation is claimed.

- Published Stable 1.0.0 [local recipe](conda-stable-1.0.0/recipe.yaml) is buildable and
  passed actual Linux Rattler package installation/import/pip check and CLI smoke.
  This is not conda-forge acceptance. Later approved releases need their own
  sdist URL, SHA-256 and build evidence.

- Draft v1 `conda-recipe.yaml.draft`: gated stable placeholders, noarch core only, CLI and import smoke checks,
  MIT license. Optional Studio/PDF dependencies are excluded until reviewed
  and tested. Owner reviews the maintainer identity and maintenance obligation.
- Separate `conda-alpha-dry-run.yaml.draft` uses the already-published Alpha 0.1.0a3 sdist and its independently checked SHA-256. It tests recipe structure and upstream metadata, not a solver or package build. Do not submit Alpha.
- For a future approved version: verify source artifact provenance, download actual sdist, fill
  exact version and SHA-256, check dependency availability for Python versions,
  review snake-case/normalized package naming and solver compatibility; build
  in rattler-build and verify package on Linux/Windows/macOS before submitting
  a new or updated staged-recipes/feedstock PR as appropriate. No name reservation or acceptance is asserted.
- Official guide: https://conda-forge.org/docs/maintainer/example_recipes/pure-python/
- [Local validation results and instructions](validation.md). This historical Alpha run did not use a conda builder; the separate Stable test now passed.

## Zenodo citation / archival

- **Published 1.5.1:** [version DOI](https://doi.org/10.5281/zenodo.25901873), [verification evidence](zenodo-1.5.1-publication.md). Public [Homebrew tap 1.5.1](https://github.com/wauprianto/homebrew-surveyreplay) native Linux/macOS verification passed.
- **Published 1.5.0 (historical):** [version DOI](https://doi.org/10.5281/zenodo.25892851),
  [verification evidence](zenodo-1.5.0-publication.md). Historical [Homebrew tap 1.5.0](https://github.com/wauprianto/homebrew-surveyreplay) native Linux/macOS verification passed.
- **Published 1.1.1 (historical):** [version DOI](https://doi.org/10.5281/zenodo.25887478)
  and [all-versions concept DOI](https://doi.org/10.5281/zenodo.25887477).
  [Verification evidence](zenodo-1.1.1-publication.md) and root
  [CITATION.cff](../../CITATION.cff). The earlier [1.1.1 preflight](zenodo-1.1.1-deposit.md)
  and draft files are historical, not instructions to submit again.

- Published 1.0.0 version-specific drafts (not deposits): [Zenodo](zenodo-1.0.0.json.draft)
  and [CFF](CITATION-1.0.0.cff.draft). See the [historical 1.0.0 validation](stable-1.0.0-validation.md).

- `zenodo.json.draft` and `CITATION.cff.draft` are metadata only. Both passed offline validation using their official schemas. Creator matches the existing
  package author; confirm name ordering and any ORCID/affiliation with the owner.
  No fabricated ORCID, DOI, release date or version.
- For future versions, review exact GitHub release/tag, license, citation text and files.
  Add reviewed metadata as `.zenodo.json` only if the owner approves integration.
  If both active files exist, Zenodo uses its JSON for release archiving, so review metadata consistency. Use stable revision URL and exclude private data; verify actual deposited
  version and DOI before citing. Avoid duplicate records; use the existing version series.
- Official docs: https://help.zenodo.org/docs/vcs/describe-software/ and https://developers.zenodo.org/

## R SDK on GitHub and CRAN preparation

The [0.4.0 Beta release](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) supports Python 1.5.0 and retains 1.1.1.
Both integrations passed hosted checks on Linux, macOS and Windows. The 0.4.1 Beta source candidate adds exact Python 1.5.1 support while retaining prior versions; the R candidate is not published.
See the [archive and installation guide](../../packages/r/README.md).
CRAN submission remains a separate step.
The [0.3.0 Beta release](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.3.0-beta) adds `replay_validate()` and an R-only `replay_overview()` for saved reports. It keeps a bridge with
explicit user-configured Python. APIs `replay_diff()` / `replay_audit()` and
experimental `replay_estimate()` / `replay_poststratify()` accept local inputs;
validate schema and propagate errors. Do not duplicate the statistics engine
or auto-install Python at library load, during tests or CRAN checks. Mock/fixture-based offline tests, Windows/macOS/Linux R CMD check and
independent R exact/reference comparisons passed for the 1.1.0 GitHub release. Preserve license and privacy.
Assess CRAN external dependency policy and whether all checks can run offline;
if not, keep a separately reviewed GitHub R wrapper before CRAN.
Official policy: https://cran.r-project.org/web/packages/policies.html

## JOSS — future, not submitted

Prepare a methods paper only when the scientific contribution and reusable
research workflow are established: independently reproducible cases across
questionnaire types (not merely the demo), validation against documented
reference behavior, clear unsupported XPath/repeats/causal inference limits,
open licensing, tests, documentation and a sustainable maintenance/contribution
process. Prioritize scientific validation and verified stable archival citation.
Current [review criteria](https://joss.readthedocs.io/en/latest/review_criteria.html) require evidence of meaningful research contribution and, for a recent public repository, generally at least six months of documented public development. A solo project must also establish authentic engagement or external research use. No 30-day submission promise. See the [JOSS readiness outline](joss-outline.md) and [independent synthetic research materials](../../research/README.md).

## Decision

GO for the verified 1.5.1 PyPI/Zenodo release and third-party Homebrew tap, preserving 1.5.0 and 1.1.1 archives; review of the submitted
conda-forge PR. Other channels, future versions, and new submissions still
require their own readiness criteria and separate owner approval.
