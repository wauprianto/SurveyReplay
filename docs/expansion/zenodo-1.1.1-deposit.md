# SurveyReplay 1.1.1 — manual Zenodo archival preflight

> Historical preflight: the approved record has since been published. See
> [public DOI and verification evidence](zenodo-1.1.1-publication.md). Do not
> submit this version again. The original preflight below is preserved.

**GO for owner review of a local deposit package only. No Zenodo deposit,
registration, DOI, account linkage or external publication has been performed.**

## Exact public release

- [GitHub v1.1.1 release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.1):
  commit `d763973d54fe7b47056e743f63e7c8a5062c6844`, tree
  `bcf6c39096fb33ea54bd8a7990cd09b6e8e273b6`. GitHub API `published_at` was
  `2027-01-01T23:47:07Z` (2 January 2027, 06:47:07 WIB). Use **2027-01-01 (UTC)**
  as the first publication date, not the future Zenodo deposit date.
- [PyPI 1.1.1](https://pypi.org/project/surveyreplay/1.1.1/) wheel/sdist were
  uploaded on 2 January 2027 UTC and use the exact same 24 package-source files.
  Actual locally downloaded PyPI archive bytes were independently checked against
  the versioned registry JSON and the previously verified release run:
  wheel SHA-256 `38c2ed90f7c7ad158204a72e6560794a3e63326ba98c23380430aa8693c765bc`;
  sdist SHA-256 `eb200fff46b590027f90aa816e952f398a77ea0e85247b379446aaff21671630`.
  These are different archives from the GitHub CI wheel/sdist, not evidence of changed code.
- [Production publication #21](https://github.com/wauprianto/SurveyReplay/actions/runs/53222737838)
  passed the release verification and production publishing jobs. Trusted Publishing
  attestations were independently cryptographically verified in the publication
  round; this local archival preflight checks source/hash identity, not signatures again.

## One source ZIP for the record

Prepare only `SurveyReplay-1.1.1-source.zip` for upload, not the wheel, sdist,
ZIP manifest, raw validation evidence, or metadata draft files as separate attachments.
The single source ZIP is required for the documented Software Heritage archive
path via Zenodo. This is an exact **Git archive of the published tag**, not a modified
checkout or a new software release; the new metadata is separate and is not injected
into the immutable source archive.

| Item | Result |
| --- | --- |
| Local source ZIP size | 284,659 bytes |
| Local source ZIP SHA-256 | `28db29d0f7233049f110892a12e5b62fe65638263786716725d05220768b64c5` |
| Independently downloaded GitHub automatic ZIP SHA-256 | `4b0033cccd512e243b7c9550bb038bce8aa6aeb408bf1f78adab7481401f028b` |
| Git source comparison | 132 tracked file paths and bytes exact in both ZIPs and the tag tree |
| Repeated local archive build | byte-identical in the same Git/tool/timezone environment |
| ZIP integrity | CRC check, one source root, no traversal, duplicate paths or symlinks |
| PyPI source comparison | 24 package files byte-identical in Git, ZIPs, wheel and sdist |

The ZIP contains release documentation, tests, original MIT license, public
configuration, Python package, experimental Studio, Alpha R source and packaging
and research drafts; survey records in the checked-in examples are explicitly synthetic
(see `research/README.md` and `packages/r/README.md`). No untracked local files,
actual respondent uploads, generated local reports, credentials or external-service
settings were added. This does not assert a new exhaustive secret scan or privacy
certification of every public file.

Recreate the local archive using the reviewed commit, not current `HEAD`:

```sh
git archive --format=zip --prefix=SurveyReplay-1.1.1/ \
  --output=SurveyReplay-1.1.1-source.zip \
  d763973d54fe7b47056e743f63e7c8a5062c6844
sha256sum SurveyReplay-1.1.1-source.zip
python research/validate_zenodo_release.py \
  --source-zip SurveyReplay-1.1.1-source.zip \
  --github-zip /path/to/downloaded-github-release-source.zip \
  --zenodo-schema /path/to/legacyrecord.json \
  --cff-schema /path/to/cff-schema.json \
  --wheel /path/to/surveyreplay-1.1.1-py3-none-any.whl \
  --sdist /path/to/surveyreplay-1.1.1.tar.gz
```

Archive bytes can vary with the archive tool or timezone; source paths and blob
bytes are the immutable identity. In particular GitHub's prefix and ZIP metadata
are not expected to match the locally staged ZIP. Keep just one validated archive
in the record.

## Copy-ready owner-approved form fields

The local [metadata draft](zenodo-1.1.1.json.draft) and
[CFF draft](CITATION-1.1.1.cff.draft) passed the official legacy Zenodo deposit
JSON schema and CFF 1.2.0 schema respectively. Downloaded schema SHA-256:

- [Zenodo legacy schema](https://github.com/zenodo/zenodo/blob/master/zenodo/modules/deposit/jsonschemas/deposits/records/legacyrecord.json):
  `e275ddb915367510c4809db54b672fdd1fd31d133b55d9509eb2460022073562`.
- [CFF 1.2.0 schema](https://citation-file-format.github.io/1.2.0/schema.json):
  `0b8d22140da702d766df318dcff3a91af2f39521298dcf36d76315fd99cc169b`.

Enter the fields in the current Zenodo deposit UI after explicit owner approval:

- Title: **SurveyReplay: Survey Auditing and Reproducibility Toolkit**.
- Resource type: **Software**; version: **1.1.1** (enter explicitly in UI: the
  legacy integration JSON schema does not allow a top-level version field).
- Creator: **Prianto Sanema Wau** (given names Prianto Sanema, family name Wau,
  based on the published author and preceding drafts; owner confirms spelling,
  ordering, contributor attribution and right to deposit). Do not fabricate ORCID,
  affiliation, funding, grants or coauthors.
- Date: **2027-01-01** (UTC), MIT license, public files/open access, primary
  programming language Python, repository `https://github.com/wauprianto/SurveyReplay`.
  R is the independent 0.2.1 Alpha wrapper, not a CRAN release.
- Description, keywords, related release/registry/documentation links and notes:
  take exact content from the JSON draft. Scope must stay accurate: Stable Python
  core/CLI/text/JSON/HTML, experimental advanced features/Studio/PDF, known optional
  Pillow advisory, no causal/forecasting/full XLSForm/real survey records claims.
- No DOI is known from this preflight. Do not populate a fabricated DOI or claim
  a pending reservation. Reserve or publish only after a separate decision.

The CFF and legacy JSON drafts are structural checks only; no Zenodo account or
server-side form validation was attempted. Software-specific UI fields, name,
related identifier relation vocabulary and record visibility should be confirmed
in a saved draft before final publication. The owner may optionally insert their
verified ORCID; omission is intentional.

## Avoid duplicate records and preserve the immutable release

The public Zenodo API search `https://zenodo.org/api/records?q=%22SurveyReplay%22&size=20`
returned 0 hits at the preflight on 2 January 2027. This is not proof that no
private draft, prior record under another title, or pending record exists. Before
creating anything, the owner should inspect their own dashboard and the public
search for this software/tag. If an exact record exists, reuse it; if an earlier
version exists, use **New version** on that record rather than a disconnected one.
If there is an existing DOI for the same resource, use it rather than minting a duplicate.

Because v1.1.1 was already published before this preparation and no integration
is assumed enabled, prefer the official **manual software upload** route for this
exact version. Zenodo's repository linkage is intended for newly released versions.
Do not recreate or move v1.1.1 or publish an extra version just to trigger it.
The owner may separately authorize GitHub linkage for future releases after checking
whether it has already archived these versions. Keep `.zenodo.json`/`CITATION.cff`
activation separate; Zenodo uses the JSON exclusively if both active files exist.

Steps after separate approval and owner account verification:

1. Open [Zenodo](https://zenodo.org/) and sign in. Review existing uploads and
   confirm there is no duplicate or existing version series before starting.
2. Open New upload (or New version as appropriate), add **only** the single
   SHA-256-verified source ZIP, choose Software, complete the fields above and
   save the draft. No publication until the owner reviews the resulting preview.
3. With separate publication approval, publish; read back DOI, version, license,
   author, release links, file size/checksum, visibility, and download/check the
   archived file bytes. Check the Software Heritage archival status under External
   resources > Archived in; it may remain pending. No archive claim before confirmation.
4. Once the version DOI resolves, use it in future citations or a new separately
   approved metadata update. Keep existing immutable release and older PyPI artifacts.

Official guidance:
[manual software upload](https://help.zenodo.org/docs/vcs/archive-software/manual-upload/),
[repository enablement](https://help.zenodo.org/docs/vcs/enable-repository/),
[publication date](https://help.zenodo.org/docs/deposit/describe-records/publication-date/),
[versioning](https://help.zenodo.org/docs/deposit/manage-versions/),
[describe software](https://help.zenodo.org/docs/vcs/describe-software/),
[DOI reservation](https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/).
