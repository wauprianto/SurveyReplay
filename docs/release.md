# SurveyReplay release procedure

**Procedure, not standing authorization.** Stable 1.5.1 core and Research Capsule are already published on GitHub, TestPyPI and PyPI. See [verified release evidence](research-1.5-status.md). Existing artifacts are immutable. A later version requires separate explicit approval and reviewed version-specific workflow changes; no wildcard or bypass. Merging documentation does not authorize publication.

## Pending publisher setup (manual owner action)

The project already exists from Alpha publishing. Verify ownership and existing trusted publishers on [TestPyPI](https://test.pypi.org/project/surveyreplay/) and [PyPI](https://pypi.org/project/surveyreplay/). Use the existing project configuration rather than creating another pending publisher. The owner can inspect publisher settings at [TestPyPI publishing settings](https://test.pypi.org/manage/account/publishing/) and [PyPI publishing settings](https://pypi.org/manage/account/publishing/), signed in with their own account, only after separately approving registry preparation if a change is required.

| Field | TestPyPI | PyPI |
| --- | --- | --- |
| Project name | surveyreplay | surveyreplay |
| Owner | wauprianto | wauprianto |
| Repository | SurveyReplay | SurveyReplay |
| Workflow filename | release.yml | release.yml |
| Environment name | testpypi | pypi |

Use no registry API token. See [official Trusted Publishing setup instructions](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/). GitHub Actions environments must be restricted to the approved exact tag (currently v1.5.1; no branches), once explicitly authorized, require the owner to review before deployment, and forbid administrator bypass. With both environments, leave variable APPROVED_RELEASE_SHA unset until the separate release and registry-specific publish authorization. Do not define these variables at repository or organization scope.

## Verify then publish, only with separate owner approval

1. Obtain green required PR checks, owner-approved merge, and successful main CI/CodeQL. Review the candidate scope (existing offline Stable core with experimental additive modules) and known optional Pillow advisory in SECURITY.md; zero core audit findings does not mean zero risk.
2. Create a **new** GitHub release at the reviewed exact main commit and new version-specific tag after separate approval; never recreate v1.5.0 or v1.5.1.
3. Invoke the release workflow on that tag with mode verify (the default). No publishing job or OIDC permission is used. Review the artifact commit, SHA-256 checksums, build, install and tests.
4. Only after explicit TestPyPI authorization, set the testpypi environment APPROVED_RELEASE_SHA to that exact reviewed commit, dispatch mode testpypi on the tag with the same full SHA, and personally approve the protected environment. Verify downloaded TestPyPI packages, attestations, hashes, clean installs and metadata; compare to that run's build evidence.
5. Only after explicit PyPI authorization and successful TestPyPI verification, set pypi environment APPROVED_RELEASE_SHA and TESTPYPI_VERIFIED_SHA to that exact commit and dispatch mode pypi on the tag with the same SHA. Personally review the environment after inspecting that run's build. The workflow refuses other tags or commit IDs; builds are made afresh from the same source and each run's upload uses only its validated artifact. Byte-for-byte equality across runs is not asserted.
6. Verify production registry digests, attestations and install; remove authorization variables after release without changing owner reviewer settings. Never re-upload or move a published version. Renew the explicit version allowlist by PR for a later release.

For source-only candidate, no TestPyPI or PyPI connection is required. No real survey data may be used in publication workflow tests.

## Reproducibility boundary

A local 1.1.1 experiment used the same fixed SOURCE_DATE_EPOCH and resolved
build tooling in two independent complete builds. Wheel bytes matched;
the sdist archive bytes did not. Therefore neither cross-platform nor
fully byte-reproducible release archives are claimed. Archive timestamps
and build-tool resolution can differ across separate verify and publication
runs. Verify exact source contents, COMMIT.txt and SHA256SUMS.txt against
the artifacts produced by each reviewed run; never substitute another run's
digests. This patch does not change the existing release pipeline architecture.
