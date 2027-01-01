# SurveyReplay ecosystem integration roadmap

Published: Python **1.0.0 Stable core**. Local 1.1.0 additive innovation candidate is not released. RC1 GitHub pre-release is based on `f70adaf2bc002b55453371f21a522232123cb5f9`.
The last published Python distribution is 0.1.0a3 Alpha. Neither Beta nor
RC is a Stable release. No new account, paid service, registry submission,
deployment or public archival deposit follows from this preparation.

| Track | Current local work | Gate before external release |
|---|---|---|
| Alpha (security) | Input limits, exact arithmetic, local-only Studio and protected publishing already implemented | Preserve previous versions; keep security review current |
| Beta (methods) | 60 previous regression tests and validated Beta CI; independent descriptive estimates and bounds | Verify source/semantic limitations; no claim of full XLSForm/XPath or design-based inference |
| RC (compatibility) | 0.2.0rc1 with numerical display, CSV quoting, supported type corrections; 65 local tests | Exact PR/main CI, real desktop/mobile automated browser and advisory review |
| Stable Python SDK | Published 1.0.0 core; local 1.1.0 innovation modules remain experimental | Reviewed schema/API, security, tests and owner-approved release chain |
| conda-forge / Zenodo | [Draft recipes and citation metadata](expansion/README.md) | Stable exact archive/hash; real conda build/install; separate owner approval for recipe submission and archive DOI |
| R SDK / CRAN | Separate R package source and compatibility checks, with its own version | Explicit compatible Python versions, independent R tests/check and CRAN policies; no automatic package setup/network in check or ordinary calls |
| Docker / Homebrew | [Local Docker preparation](../packaging/docker/README.md), [Homebrew draft](../packaging/homebrew/README.md) | Stable source/lock review, actual Docker multiarch runtime and OS scan, actual macOS/Linux Brew validation; owner approval |
| Reproducible research / JOSS | [Offline synthetic dossier](../research/README.md), [manuscript outline](expansion/joss-outline.md) | Independent review, actual research usefulness, citations, limitations, archival stable release and consent before submission |
| Advanced toolkit (future) | [RC validation/advanced roadmap](rc-validation.md) | New methods require numerical reference validation, privacy/schema review and separate release; 2.0.0 not implemented |

## Integration policy

The core Python wheel distributes only its Python package, templates and
license; R, container/formula, research and archive work are separate
source tracks, not install-time actions. The Python source distribution
includes only tracked reproducible research scripts and documentation with
embedded synthetic fixtures. Generated reports, external files, schemas
downloaded for drafts, private data, and credentials must not be committed.
No automatic package installation by the R adapter, no public Studio server,
or automatic registry publication.

The research runner independently validates weighted proportion, weighted mean
and semantic comparability fixtures with exact rational reference arithmetic.
Availability of a recipe, Dockerfile, R package or outline does not establish
registry acceptance or a production deployment. No actual user records, live
ODK/Kobo tests, DOI, CRAN release, Docker image publication, Homebrew tap or
JOSS submission is implied.

Retain the existing Alpha artifacts and version history. Owner approves one
exact candidate at a time: push, review/merge, tag/pre-release, TestPyPI,
then PyPI. The protected environments remain separately gated; verify-only
does not publish. Prepare distribution and research tracks concurrently,
but Stable remains the gate for eventual expansion.
