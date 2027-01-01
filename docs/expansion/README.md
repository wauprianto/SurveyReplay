# Multi-ecosystem preparation — local draft

No external account, feedstock, DOI, deposit, registry submission or CI integration
was created in this round. PyPI Stable 1.0.0 and GitHub 1.1.0 exist; the latter
is not available on PyPI at this check. 1.1.1 is a gated metadata candidate.
See [actual Stable conda build and archive validation](stable-1.0.0-validation.md).

## conda-forge

- Published Stable 1.0.0 [local recipe](conda-stable-1.0.0/recipe.yaml) is buildable and
  passed actual Linux Rattler package installation/import/pip check and CLI smoke.
  This is not conda-forge acceptance. Later approved releases need their own
  sdist URL, SHA-256 and build evidence.

- Draft v1 `conda-recipe.yaml.draft`: gated stable placeholders, noarch core only, CLI and import smoke checks,
  MIT license. Optional Studio/PDF dependencies are excluded until reviewed
  and tested. Owner reviews the maintainer identity and maintenance obligation.
- Separate `conda-alpha-dry-run.yaml.draft` uses the already-published Alpha 0.1.0a3 sdist and its independently checked SHA-256. It tests recipe structure and upstream metadata, not a solver or package build. Do not submit Alpha.
- After stable: verify source artifact provenance, download actual sdist, fill
  exact version and SHA-256, check dependency availability for Python versions,
  review snake-case/normalized package naming and solver compatibility; build
  in rattler-build and verify package on Linux/Windows/macOS before submitting
  the staged-recipes PR. No name reservation or approval is asserted.
- Official guide: https://conda-forge.org/docs/maintainer/example_recipes/pure-python/
- [Local validation results and instructions](validation.md). This historical Alpha run did not use a conda builder; the separate Stable test now passed.

## Zenodo citation / archival

- Published 1.0.0 version-specific drafts (not deposits): [Zenodo](zenodo-1.0.0.json.draft)
  and [CFF](CITATION-1.0.0.cff.draft). See exact-source and schema validation above.

- `zenodo.json.draft` and `CITATION.cff.draft` are metadata only. Both passed offline validation using their official schemas. Creator matches the existing
  package author; confirm name ordering and any ORCID/affiliation with the owner.
  No fabricated ORCID, DOI, release date or version.
- After stable, review exact GitHub release/tag, license, citation text and files.
  Add reviewed metadata as `.zenodo.json` only if the owner approves integration.
  If both active files exist, Zenodo uses its JSON for release archiving, so review metadata consistency. Use stable revision URL and exclude private data; verify actual deposited
  version and DOI before citing. Do not submit a DOI for this candidate.
- Official docs: https://help.zenodo.org/docs/vcs/describe-software/ and https://developers.zenodo.org/

## R / CRAN wrapper — Alpha source, not submitted

The independently versioned Alpha R source implements a thin bridge with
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

GO local draft only. NO-GO external submissions, feeds, deposits, DOI or new
registry publication until stable release criteria and separate owner approval.
