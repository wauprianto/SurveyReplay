# 1.1.x innovation usage and validation

The 1.1.0 GitHub innovation release introduced additive experimental APIs. Existing 1.0.0 Stable offline core contract
remains in force; the new methods and Studio/PDF are experimental. The R
adapter remains independently versioned Alpha 0.2.x.

## Entrypoints

Run `surveyreplay --help` and each subcommand's `--help` for options.

- `surveyreplay validate-logic FORM.json --fail-on-blocked`
- `surveyreplay compare-versions V1.json V2.json V3.json --data data.csv --target working --positive yes`
- `surveyreplay repeat-versions V1.json V2.json V3.json --parents parents.csv --children children.csv --parent-key parent --child-parent-key parent --child-key child --target outcome`
- `surveyreplay design-estimate design.json`
- `surveyreplay poststratify design.json -o private-weights.json` (private per-unit weights, not a shareable aggregate)
- `surveyreplay review-bundle bundle.json --format json` (accepts review bundle input; see command help)
- Experimental local Studio: Impact, Replay and Reports. Individual replay is
  limited to bundled synthetic records; uploads yield aggregate results only.
  Reports can download a minimized local review bundle.

See [methodology](methodology.md), [design](design-analysis.md) and
[review](review.md) for exact inputs, outputs and assumptions. Logic
validation is not a full XLSForm/ODK interpreter. Repeat support requires
explicit normalized child records rather than full nested form semantics.
Design estimates are limited to explicitly documented sampling assumptions;
poststratification is not iterative raking. Review hashes detect changed bytes,
not author identity or authenticity. Disclosure suppression is not anonymization.

## Release gates

Validate Python suite, package contents/metadata, independent synthetic
reference results, repeatable research, R bridge, dependency audit and
hosted Chromium desktop/mobile upload/replay/export. Review physical devices,
live connectors and methodological applicability separately; not validated by
synthetic tests. The open optional Pillow advisory is not fixed. No CRAN,
Docker registry, Conda, Zenodo or JOSS submission is authorized here.
