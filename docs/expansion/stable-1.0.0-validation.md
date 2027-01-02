# Published Stable source: local expansion verification

**GO for local conda packaging and academic preparation; NO-GO for external
submission, archive deposit, or publication.** Exact reviewed main is
`5a6f75094dab5c6c662fbdaea93025cd913cf823` (GitHub 1.1.0), whereas PyPI
Stable was 1.0.0 at this historical check. A later metadata patch 1.1.1 was a separate candidate at that point; see its [subsequent verified archival status](zenodo-1.1.1-publication.md).
Do not publish an older recipe as latest or assign a PyPI checksum to
an unpublished version.

## Public archive provenance and conda

- [Stable 1.0.0 tag](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.0.0):
  `7a2e5d58b1d96d0b55272d58c7d07c815703d2e7`.
- [PyPI 1.0.0 metadata](https://pypi.org/pypi/surveyreplay/1.0.0/json) independently
  confirms the local previously verified sdist (102,568 bytes) SHA-256
  `6f8be0b92d19d4d83bdc97353d20c3508daf2dbd69ea5b2f669b52e0630f7b7e`
  and wheel (43,775 bytes) SHA-256
  `57737e1c16b1460c3cef3f42919855c45017ca49cd4b8f3a75620e69353db6ca`.
  Existing registry provenance JSON is retained separately from these drafts;
  matching a hash is integrity verification, not repeating signature validation.
- Conda-forge's [official package API](https://api.anaconda.org/package/conda-forge/surveyreplay)
  returned HTTP 404, indicating no package at that endpoint during this
  check, not a guaranteed available/reserved name or a staged-recipes search.
- [Official Rattler release v0.82.0](https://github.com/prefix-dev/rattler-build/releases/tag/v0.82.0),
  Linux x86_64 musl binary, downloaded to a temporary local directory, checked
  SHA-256 `bb190b3d366f064586f18efcaac4c06bed9d1a5b34a413706972e0561f410431`
  against official GitHub release asset metadata before execution.
  Actual `rattler-build build --recipe docs/expansion/conda-stable-1.0.0/recipe.yaml -c conda-forge --output-dir /tmp/conda-output`
  completed with package `surveyreplay-1.0.0-pyh4616a5c_0.conda`
  SHA-256 `9024174cbfa391f45901c327f3191e2ff57e85fe090db9fc5f077208bc82ce67`.
  The actual package was installed by Rattler into its independently solved
  Linux test environments; min Python 3.11 and unpinned-current import/pip
  check passed, CLI help and synthetic demo gave 45% to 50% with +5 points.
  Hash denotes this build only, not deterministic package bytes on rebuild.
- No optional Studio/PDF dependencies included. Cross-platform native
  Windows/macOS conda tests and conda-forge review remain outstanding.
  The maintainer must confirm maintenance responsibility and repeat name
  check, staged-recipes review, version/hash/provenance and build for the
  latest approved artifact. No upstream PR or feedstock created.
  See [official conda-forge pure Python recipe guide](https://conda-forge.org/docs/maintainer/example_recipes/pure-python/)
  and [contributing packages](https://conda-forge.org/docs/maintainer/adding_pkgs/).

## Zenodo metadata and source archive

Version-specific drafts `zenodo-1.0.0.json.draft` and `CITATION-1.0.0.cff.draft`
identify only the real Stable source. The version in CFF is exactly 1.0.0.
The official legacy Zenodo deposit schema rejects a top-level version;
the exact version is instead recorded in notes and release URL. Current
Zenodo UI version should be entered explicitly at approved deposit time.
Both schemas were downloaded again from official sources and checked
using the hashes in [historical validation](validation.md).
No activation of root metadata files, DOI, ORCID, affiliation, external
contributor, funding, or actual archival claim. Compare names with existing
published package metadata and confirm actual authorship/name ordering.
If using GitHub integration after approval, note that Zenodo prioritizes
its JSON over CFF when both exist ([official guidance](https://help.zenodo.org/docs/vcs/describe-software/)).
Do not upload generated reports or synthetic evidence as if they were part
of the earlier version. Keep source archive checksums and documentation.

## Research and JOSS

The 1.1.0 new synthetic design/review runner is separate from the published
1.0.0 baseline. See [research dossier](../../research/README.md).
The first local repository commit is dated 2026-12-31; a public
history of substantial development and real outside engagement is
not established. [JOSS review criteria](https://joss.readthedocs.io/en/latest/review_criteria.html)
emphasize research contribution and public development history; generally
at least six months for recent projects, plus community evidence and
transparent AI disclosure. An internal synthetic test suite does not show
external research impact. Keep the outline a draft, pursue independent
scientific review and genuine use before revisiting submission eligibility.
