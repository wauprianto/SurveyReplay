# 0.2.0rc1 release-candidate review

This is a local source candidate based on the reviewed Beta main
`4e19403a4b3b0da82edaa197e091fa293333cdc4`. PyPI remains at the Alpha release.
No GitHub tag, registry, deployment or ecosystem submission is implied.

## Corrections after Beta

- The JSON estimate 99.9999% must not render as 100% in a text, HTML or PDF
  report. Preserve fractional precision when ordinary display rounding would
  produce an integer. JSON schema 1 and underlying arithmetic are unchanged.
- Reject ambiguous bare quotes in response records as well as the CSV header.
  RFC-style quoted fields, doubled quote escapes and quoted newlines remain
  supported. Malformed CSV must be corrected at export.
- Reject unsupported suffixes on non-list field types on the replay path.
  Comparison-only still reports form changes without claiming replay support.
- Add independent exact-fraction weighted, nested-group, missing-input and
  cross-format JSON/XLSX/CSV checks. Unsupported repetitions and non-equivalent
  form identities remain rejected or comparison-blocked; no imputation.

## Gate for the stable Python SDK

1. Review the limited supported XLSForm grammar and confirm schema 1 remains
   stable; document any deliberate fail-closed compatibility changes.
2. Require green Linux and Windows Python 3.11–3.14, CodeQL, strict wheel/sdist
   checks and automated desktop/mobile browser checks on the exact new commit.
3. Review optional Pillow's open scoped advisory, all runtime dependencies,
   and consider compatible fixed releases only when available. Local-only
   Studio is not a sandbox; no real data or live network connector testing.
4. Compare independently reproduced synthetic examples and report limitations;
   test assistive technology and physical devices separately before claiming
   accessibility. No design-based variance, causal inference or live XPath
   equivalence is claimed.
5. Release-candidate review, tag and TestPyPI/PyPI publication require separate
   owner decisions. Never overwrite a previous tag or published distribution.
   Only after a reviewed candidate with no unresolved release-blocking issues
   should a separately validated 1.0.0 Python SDK be considered.

## Advanced toolkit scope (future)

Do not widen the grammar or infer survey methods merely to claim 2.0.0.
Potential research work: documented repeat normalization with explicit unit
of analysis, design-based survey weights/variance and independent validation
against R survey fixtures, formal comparability/recode maps, and a machine-
readable provenance contract. Each feature needs explicit methodology,
reference tests on synthetic data, privacy review, schema-versioning policy
and a separate release decision. Existing descriptive methods stay available.
