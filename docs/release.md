# SurveyReplay release procedure

**Preparation only.** The historical 0.1.0a2 source release, 0.1.0a3 Alpha registry release, and GitHub 0.2.0rc1 pre-release remain immutable. This local 1.0.0 stable-core candidate is not authorized for publication. The existing protected environments still allow only v0.1.0a3; update their exact allowlists separately after review, with no wildcard or bypass. No publishing action is authorized merely by merging this workflow.

## Pending publisher setup (manual owner action)

The project already exists from Alpha publishing. Verify ownership and existing trusted publishers on [TestPyPI](https://test.pypi.org/project/surveyreplay/) and [PyPI](https://pypi.org/project/surveyreplay/). Use the existing project configuration rather than creating another pending publisher. The owner can inspect publisher settings at [TestPyPI publishing settings](https://test.pypi.org/manage/account/publishing/) and [PyPI publishing settings](https://pypi.org/manage/account/publishing/), signed in with their own account, only after separately approving registry preparation if a change is required.

| Field | TestPyPI | PyPI |
| --- | --- | --- |
| Project name | surveyreplay | surveyreplay |
| Owner | wauprianto | wauprianto |
| Repository | SurveyReplay | SurveyReplay |
| Workflow filename | release.yml | release.yml |
| Environment name | testpypi | pypi |

Use no registry API token. See [official Trusted Publishing setup instructions](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/). GitHub Actions environments must be restricted to exact tag v1.0.0 (no branches), once explicitly authorized, require the owner to review before deployment, and forbid administrator bypass. With both environments, leave variable APPROVED_RELEASE_SHA unset until the separate release and registry-specific publish authorization. Do not define these variables at repository or organization scope.

## Verify then publish, only with separate owner approval

1. Obtain green required PR checks, owner-approved merge, and successful main CI/CodeQL. Review the candidate scope (offline core Stable only) and known optional Pillow advisory in SECURITY.md; zero core audit findings does not mean zero risk.
2. Create a **new** GitHub Stable release v1.0.0 at the reviewed exact main commit after separate approval.
3. Invoke the release workflow on that tag with mode verify (the default). No publishing job or OIDC permission is used. Review the artifact commit, SHA-256 checksums, build, install and tests.
4. Only after explicit TestPyPI authorization, set the testpypi environment APPROVED_RELEASE_SHA to that exact reviewed commit, dispatch mode testpypi on the tag with the same full SHA, and personally approve the protected environment. Verify downloaded TestPyPI packages, attestations, hashes, clean installs and metadata; compare to that run's build evidence.
5. Only after explicit PyPI authorization and successful TestPyPI verification, set pypi environment APPROVED_RELEASE_SHA and TESTPYPI_VERIFIED_SHA to that exact commit and dispatch mode pypi on the tag with the same SHA. Personally review the environment after inspecting that run's build. The workflow refuses other tags or commit IDs; builds are made afresh from the same source and each run's upload uses only its validated artifact. Byte-for-byte equality across runs is not asserted.
6. Verify production registry digests, attestations and install; remove authorization variables after release without changing owner reviewer settings. Never re-upload or move a published version. Renew the explicit version allowlist by PR for a later release.

For source-only candidate, no TestPyPI or PyPI connection is required. No real survey data may be used in publication workflow tests.
