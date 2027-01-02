# SurveyReplay ecosystem integration roadmap

Published on PyPI: Python **1.5.1 Stable core and Research Capsule**. GitHub/tag 1.5.1
contains reviewed additive innovation modules with experimental limitations.
The [Zenodo 1.5.1 archive and DOI](expansion/zenodo-1.5.1-publication.md)
are verified, preserving the historical 1.5.0 and 1.1.1 DOIs. The [conda-forge staged-recipes PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480)
is submitted for review, not a published conda-forge package. Historical
Alpha, Beta and RC artifacts remain separate; future releases require approval.

| Track | Current local work | Gate before external release |
|---|---|---|
| Alpha (security) | Input limits, exact arithmetic, local-only Studio and protected publishing already implemented | Preserve previous versions; keep security review current |
| Beta (methods) | 60 previous regression tests and validated Beta CI; independent descriptive estimates and bounds | Verify source/semantic limitations; no claim of full XLSForm/XPath or design-based inference |
| RC (compatibility) | 0.2.0rc1 with numerical display, CSV quoting, supported type corrections; 65 local tests | Exact PR/main CI, real desktop/mobile automated browser and advisory review |
| Stable Python SDK | Published PyPI 1.5.1 core and Research Capsule; advanced modules remain experimental | Reviewed schema/API, security, tests and owner-approved release chain |
| conda-forge / Zenodo | [1.1.1 local conda build and submitted PR](expansion/conda-stable-1.1.1/README.md); [verified public Zenodo 1.5.1 record](expansion/zenodo-1.5.1-publication.md) | Conda community review, acceptance, actual channel artifact and install verification; independent checks for future Zenodo versions |
| R SDK / CRAN | [surveyreplayr 0.4.0 Beta on GitHub](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) with a separate release cycle; 0.4.1 Beta source candidate tests exact Python 1.1.1, 1.5.0 and 1.5.1 | Explicit compatible Python versions, independent R tests/check and CRAN policies; no automatic package setup/network in check or ordinary calls |
| Homebrew | [Project tap](https://github.com/wauprianto/homebrew-surveyreplay) for 1.5.1 with [public macOS and Linux checks](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53319604428) | Keep resources pinned and verify each version. Homebrew Core inclusion is separate. |
| Docker | [Candidate checks](https://github.com/wauprianto/SurveyReplay/actions/runs/53250890634) failed on AMD64 and ARM64 | Resolve full-image findings and retest both platforms before publication. |
| Reproducible research / JOSS | [Offline synthetic dossier](../research/README.md), [manuscript outline](expansion/joss-outline.md) | Independent review, actual research usefulness, citations, limitations, archival stable release and consent before submission |
| Advanced toolkit (future) | [RC validation/advanced roadmap](rc-validation.md) | New methods require numerical reference validation, privacy/schema review and separate release; 2.0.0 not implemented |

## Integration policy

See the dated [seven-target 1.5.0 checkpoint](research-1.5-status.md) for independent GO/NO-GO and public release evidence.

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
The separate innovation runner covers explicit limited-design variance and a
fictional three-version aggregate review timeline; neither is field evidence.
Availability of a recipe, Dockerfile, R package or outline does not establish
registry acceptance or a production deployment. No actual user records, live
ODK/Kobo tests, CRAN release, Docker image publication or
JOSS submission is implied. Zenodo DOI registration verifies archival identity,
not scientific validity.

Retain the existing Alpha artifacts and version history. Owner approves one
exact candidate at a time: push, review/merge, tag/pre-release, TestPyPI,
then PyPI. The protected environments remain separately gated; verify-only
does not publish. Prepare distribution and research tracks concurrently,
but Stable remains the gate for eventual expansion.
