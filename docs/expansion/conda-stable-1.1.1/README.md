# SurveyReplay 1.1.1: conda-forge preparation

**Status update:** [staged-recipes PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480)
was submitted after separate owner approval and is awaiting external review.
[Eight upstream checks](https://github.com/conda-forge/staged-recipes/pull/36480/checks) passed on the submitted commit `391a5c6`, including the linter and builds for Linux, macOS and Windows. The PyPI source checksum in the PR matches the archive used here. After merge, verify the feedstock build and test the published package in a new environment before announcing availability.

```sh
conda create -n surveyreplay-111 --override-channels -c conda-forge python=3.11 surveyreplay=1.1.1
conda run -n surveyreplay-111 surveyreplay --version
conda run -n surveyreplay-111 surveyreplay demo --format json
```

The synthetic demo should report 1,000 historical records, 45% before, 50% after and 200 leaving the eligible population. No public channel package or feedstock is claimed. The original below
records local build and pre-submission evidence. This
version-specific directory is independent of the historical 1.0.0 rehearsal.
The Python core is Stable; optional Studio and PDF support are experimental
and intentionally not dependencies of this recipe.

## Submitted recipe (original preparation instructions)

The only staged-recipes submission content is
`recipes/surveyreplay/recipe.yaml` in this directory. Copy that directory into
a separately owner-approved fork of the current
[conda-forge/staged-recipes](https://github.com/conda-forge/staged-recipes)
main branch, without changing examples, infrastructure or unrelated recipes.
The v1 pure Python recipe uses the published sdist, SHA-256, MIT license,
noarch Python entry point, minimum Python 3.11 host pin, and compatible core
dependency ranges from PyPI metadata. Its smoke tests import the installed
package, run pip consistency checks and validate a synthetic CLI result.
There is no auto-upload script or token.

The published Python metadata lists Python >=3.11, with documented
tested support through 3.14. The recipe matches the metadata rather than
inventing an upper-bound constraint. An unpinned solver selecting 3.15 is
not equivalent to a full upstream 3.15 support claim. Do not promote the
experimental extras or add unreviewed native dependencies.

## Validation evidence

- Exact upstream main/tag: `d763973d54fe7b47056e743f63e7c8a5062c6844`;
  tree `bcf6c39096fb33ea54bd8a7990cd09b6e8e273b6`. The recipe itself
  is prepared after the release, not claimed part of the immutable tag.
- [Actual public PyPI release](https://pypi.org/project/surveyreplay/1.1.1/),
  [version-specific registry metadata](https://pypi.org/pypi/surveyreplay/1.1.1/json)
  and [release workflow](https://github.com/wauprianto/SurveyReplay/actions/runs/53222737838).
  The recipe source SHA-256
  `eb200fff46b590027f90aa816e952f398a77ea0e85247b379446aaff21671630`
  matches registry metadata, the independently downloaded production sdist
  and the source archive actually downloaded during Rattler build.
  Publishing attestations were verified at release; a matching source
  hash is integrity verification, not a fresh signature verification.
- [Package endpoint](https://api.anaconda.org/package/conda-forge/surveyreplay)
  and [feedstock endpoint](https://api.github.com/repos/conda-forge/surveyreplay-feedstock)
  both returned HTTP 404 during this preparation. This does not reserve
  a name and does not establish that no competing staged-recipes PR exists.
- Rattler v0.82.0 Linux x86_64 musl executable verified against
  [official release](https://github.com/prefix-dev/rattler-build/releases/tag/v0.82.0)
  binary SHA-256 `bb190b3d366f064586f18efcaac4c06bed9d1a5b34a413706972e0561f410431`
  prior to execution. Actual build command from SurveyReplay checkout:

  ```sh
  rattler-build build --recipe docs/expansion/conda-stable-1.1.1/recipes/surveyreplay/recipe.yaml -c conda-forge --output-dir /tmp/surveyreplay-conda
  ```

  The final package `surveyreplay-1.1.1-pyh4616a5c_0.conda` SHA-256
  `3dd9c6d4d1ec776fb60bb58cf4a1887d77f884879deeebc3ffaa66dd9b5684eb`.
  This hash identifies one actual local build, not a reproducibility claim
  or conda-forge distribution digest. The artifact metadata reports noarch
  Python, version 1.1.1, build 0, canonical repository/version docs,
  reviewed core dependencies and CLI entry point. Its 24 package source/data
  files exactly match the official PyPI 1.1.1 wheel. MIT license was packaged.
- Rattler installed the built package in separately solved Linux test
  environments. Minimum 3.11.18 and unpinned-current 3.15.3 both passed
  import and pip check. The two script test environments selected 3.11.18
  and 3.12.16 respectively and both passed the CLI and exact synthetic
  replay assertions: 1000 rows, 45% before, 50% after, +5 points, 200 left,
  and pip check.

- A separate `rattler-build test --package-file <exact-local-conda-file> -c conda-forge`
  run repeated the actual package installation/test matrix successfully.
  This verifies the completed package, independently of the build phase.
  An extra Micromamba 2.10.0 trial resolved the local artifact and minimum
  Python 3.11 environment, but was stopped during package download after
  prolonged shard metadata retrieval. It is not claimed as a second
  installer result or full research-fixture run; the verified package
  installation and synthetic CLI results above are Rattler's independent
  test environments.

## Original pre-submission gates (historical)

- Maintainer `wauprianto` must explicitly accept ongoing maintenance
  responsibility and community review obligations.
- Repeat name availability (including staged-recipes open work), source
  hash and exact release before a separate submission authorization.
- Run [official staged-recipes lint](https://conda-forge.org/docs/tutorials/first-recipe/)
  and current CI. Linux local build and solver tests do not imply native
  Windows/macOS installation or full upstream review.
- After owner approves, follow
  [contributing packages](https://conda-forge.org/docs/maintainer/adding_pkgs/),
  [staged-recipes workflow](https://conda-forge.org/docs/maintainer/understanding_conda_forge/staged_recipes/),
  and [noarch guidelines](https://conda-forge.org/docs/how-to/basics/noarch/).
  No public fork, PR, feedstock, package upload, account or setting was
  created in this preparation. Do not advertise a conda installation
  command from the public channel until it actually exists.

## Current remaining gates

Review/acceptance by conda-forge, feedstock creation, build/upload of actual
channel artifacts and independently verified installation remain necessary.
Passing PR checks is not registry publication; do not advertise a public
conda-forge installation command until the package exists.
