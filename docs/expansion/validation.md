# Local expansion verification, 1 January 2027

**GO local preparation only. NO-GO external publication.** Reviewed repository
base `4e19403a4b3b0da82edaa197e091fa293333cdc4`, version 0.2.0b1 in main.
The available public Alpha source and future Stable recipe are distinct.

## Conda recipe

Two v1 YAML drafts were parsed and checked against the applicable Python
`pyproject.toml`: the stable template has deliberate missing version/hash,
while the source-verified dry-run references the original public Alpha sdist:

- PyPI: https://pypi.org/project/surveyreplay/0.1.0a3/
- SHA-256 of actual downloaded 70,770 bytes, matched to PyPI metadata:
  `cc7684c400f22d49bfd5b1218423a6e690df1a9c418fd6299085ebb71d7aeabb`.
- Core deps, minimum Python 3.11 (host minimum pin, runtime lower bound),
  CLI entry point, MIT license and pip-check test were checked.
- No conda, mamba, micromamba or rattler-build executable was installed on the
  local test computer. Recipe solver/build, noarch package install and
  Linux/Windows/macOS conda testing **not performed**. Availability of a
  feedstock/name, maintainer approval and package acceptance not claimed.
  When tools are available, copy the Alpha dry-run draft to a *temporary*
  `recipe.yaml`, perform a local build using official rattler-build tooling
  and conda-forge channel, then test installation from the resulting
  local channel on supported OSes. Never upload this dry-run.
- Stable publication later requires actual reviewed Stable sdist and digest,
  version-specific metadata review, solver testing, maintenance commitment,
  and owner-approved staged-recipes PR. The Alpha checksum must not be reused.

## Citation and archive

The two metadata drafts have no version, DOI, affiliation, ORCID or claim
of archived release. Verify the name ordering and actual contributor list
with the owner before copying to their active root filenames.

Offline structural validation using JSON Schema 4.26.0, fetched from the
official sources listed below and run against the local drafts, passed.
These tests are schema checks only; no server-side deposit or semantic
acceptance was attempted.

- Zenodo legacy deposit schema: https://github.com/zenodo/zenodo/blob/master/zenodo/modules/deposit/jsonschemas/deposits/records/legacyrecord.json
  downloaded bytes SHA-256:
  `e275ddb915367510c4809db54b672fdd1fd31d133b55d9509eb2460022073562`.
- CFF 1.2.0 schema: https://citation-file-format.github.io/1.2.0/schema.json
  downloaded bytes SHA-256:
  `0b8d22140da702d766df318dcff3a91af2f39521298dcf36d76315fd99cc169b`.
- Draft archive metadata license matches MIT; DOI and version are absent by
  design. Future version metadata and exact source archive must agree.

For a repeat offline verification, obtain the exact sdist and official schema
files in a local folder. Use a temporary Python environment with PyYAML and
jsonschema installed (these are development tools, not runtime dependencies):

```sh
python research/validate_metadata.py \
  --alpha-sdist /path/to/surveyreplay-0.1.0a3.tar.gz \
  --zenodo-schema /path/to/legacyrecord.json \
  --cff-schema /path/to/cff-schema.json
```

Schema bytes may change upstream; inspect changes and revalidate before release.
The optional runtime Pillow advisory remains outside the core-only recipe and
research HTML/JSON pathway. No optional PDF/Studio dependency was added to the
conda recipe.

## Reproducible materials

Three independent, fictional reference fixtures passed through the actual
0.2.0b1 Python CLI on Python 3.12 with resolved core dependencies.
Two complete runs from the same environment produced identical input files,
CLI JSON, bilingual report HTML, exact references and provenance manifests.
See [research dossier](../../research/README.md) and its source generator.
The files are offline, synthetic, and not evidence of actual field survey
results, design-based inference or external adoption.

## JOSS

[JOSS outline](joss-outline.md) covers paper requirements and gates.
Six-month open-development history and authentic community engagement are
a significant submission gate for new repositories; not a 30-day milestone.
This round did not prepare a final article, claim a publication, seek reviewers,
or create a DOI. Review the official criteria and secure human author approval
before taking any external action.
