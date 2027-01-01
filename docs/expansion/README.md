# Multi-ecosystem preparation — local draft

No external account, feedstock, DOI, deposit, registry, CI integration or publication
was created. Existing public Alpha 0.1.0a3 remains unchanged. Develop and validate
the Beta candidate first; public ecosystem expansion follows a separately approved,
validated stable release. These draft files deliberately do not trigger a service.

## conda-forge

- Draft v1 `conda-recipe.yaml.draft`: noarch core only, CLI and import smoke checks,
  MIT license. Optional Studio/PDF dependencies are excluded until reviewed
  and tested. Owner reviews the maintainer identity and maintenance obligation.
- After stable: verify source artifact provenance, download actual sdist, fill
  exact version and SHA-256, check dependency availability for Python versions,
  review snake-case/normalized package naming and solver compatibility; build
  in rattler-build and verify package on Linux/Windows/macOS before submitting
  the staged-recipes PR. No name reservation or approval is asserted.
- Official guide: https://conda-forge.org/docs/maintainer/example_recipes/pure-python/

## Zenodo citation / archival

- `zenodo.json.draft` is software metadata only. Creator matches the existing
  package author; confirm name ordering and any ORCID/affiliation with the owner.
  No fabricated ORCID, DOI, release date or version.
- After stable, review exact GitHub release/tag, license, citation text and files.
  Add reviewed metadata as `.zenodo.json` only if the owner approves integration.
  Use stable revision URL and exclude private data; verify actual deposited
  version and DOI before citing. Do not submit a DOI for this candidate.
- Official docs: https://developers.zenodo.org/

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
Review current submission and review requirements before applying:
https://joss.readthedocs.io/en/latest/submitting.html

## Decision

GO local draft only. NO-GO external submissions, feeds, deposits, DOI or new
registry publication until stable release criteria and separate owner approval.
