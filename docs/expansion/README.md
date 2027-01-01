# Multi-ecosystem preparation — local draft

No external account, feedstock, DOI, deposit, registry, CI integration or publication
was created. Existing public Alpha 0.1.0a3 remains unchanged. Develop and validate
the Beta candidate first; public ecosystem expansion follows a separately approved,
validated stable release. These draft files deliberately do not trigger a service.

## conda-forge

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
- [Local validation results and instructions](validation.md). No conda/rattler-build executable was available in the test environment.

## Zenodo citation / archival

- `zenodo.json.draft` and `CITATION.cff.draft` are metadata only. Both passed offline validation using their official schemas. Creator matches the existing
  package author; confirm name ordering and any ORCID/affiliation with the owner.
  No fabricated ORCID, DOI, release date or version.
- After stable, review exact GitHub release/tag, license, citation text and files.
  Add reviewed metadata as `.zenodo.json` only if the owner approves integration.
  If both active files exist, Zenodo uses its JSON for release archiving, so review metadata consistency. Use stable revision URL and exclude private data; verify actual deposited
  version and DOI before citing. Do not submit a DOI for this candidate.
- Official docs: https://help.zenodo.org/docs/vcs/describe-software/ and https://developers.zenodo.org/

## R / CRAN wrapper — design only

Use explicit user-configured Python and a thin wrapper, initially API
`replay_diff()` / `replay_audit()` accepting local inputs and readable JSON;
validate schema and propagate errors. Do not duplicate the statistics engine
or auto-install Python at library load, during tests or CRAN checks. Include
mock/fixture-based offline tests, Windows/macOS/Linux R CMD check and
independent R exact/reference comparisons. Preserve license and privacy.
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
