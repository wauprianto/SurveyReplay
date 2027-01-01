# Python core API and report schema 1

This is the published public contract for the 1.0.0 **Stable offline core**. The additive 1.1.0 local candidate modules are experimental and documented separately in methodology.md, design-analysis.md and review.md.
It describes the offline Python core and CLI. It does not certify optional
Studio/PDF, a remote connector service, a full XPath implementation, or
external distribution. Preserve previous release artifacts and source hashes.

## Supported interfaces

| Interface | Contract |
|---|---|
| `surveyreplay.__version__` | Installed distribution version (PEP 440). |
| `surveyreplay.load_form(source)` | Path, raw bytes, or JSON-style dictionary → parsed Form. |
| `surveyreplay.compare(before, after)` | Parsed Forms → ordered list of change records. |
| `surveyreplay.audit(before, after, data=None, *, target=None, positive=None, weight=None, group=None, min_group_size=None)` | Byte strings or paths → JSON-serializable aggregate report. |
| `surveyreplay.ReplayError` | Explicit validation/unsupported-input exception (subclass of ValueError). |
| `surveyreplay.reports.render(report, fmt="html", lang="en")` | Supported schema-1 report → bytes (`text`, `json`, `html`; optional `pdf`). |
| `surveyreplay diff`, `run`, `demo`, `examples` | Local CLI. Review failure signal and file errors remain distinct (exits 1 and 2). |

Audit comparison-only does not receive replay options. Replay requires target
name present in both forms; `positive` selects a proportion, omitted selects
a numeric mean. Weight/group are optional exact exported column names; weights
are strictly positive finite bounded values. `min_group_size` requires a group
and integer threshold (2–100000); whole breakdown is withheld when any
relevant subgroup cell is too small. This does not anonymize overall output.
Do not treat mutable implementation classes/functions as stable beyond the
documented public surface. Use `OSError` handling for file I/O failures.

## Report keys and invariants

- `schema`: integer schema version **1**, not the distribution version.
- `version`: actual installed engine version. Retain this in saved reports.
- `forms`: before/after objects with `id`, `version`, `fields`.
- `changes`: ordered records `field`, `change`, `risk`, `before`, `after`;
  before/after may be null for removals/additions. Review all, not just critical.
- `warnings`, `blocked_by`, `groups`: arrays. `warnings` are diagnostic codes;
  consumers must tolerate additional documented codes rather than equating
  missing code text with a successful check.
- `sha256`: SHA-256 of exact supplied bytes per input; this is provenance,
  not a signature, anonymization mechanism, or guarantee of data quality.
- In comparison-only reports, `result` is null; `options`, `numeric_policy`,
  and `unavailable` are absent. In replay, these record the selected metric,
  columns, optional suppression threshold, numeric policy and unavailable
  dependency names. Built-in demo adds `synthetic`.
- Replay `result`: `n`, `before`, `after`, `delta`, `flow`.
  Flow counts kept/entered/left/outside/unknown are unweighted and sum to n.
  Each side includes eligible/outside/unknown, valid/missing/invalid/unchecked,
  required_missing (subset of missing), eligible and valid weight sums,
  weighted sum and estimate. Positive count and worst-case bounds apply to
  proportions; bounds may be absent when no known eligible weight.
- `estimate` is null when no valid weight remains. `delta` is null when
  either estimate is undefined or semantics/form identity conflict blocks
  comparison. Never silently coerce null or absent bounds to zero.
- Group entries have `label` (string or null) and the same replay quantities.
  No individual historical responses are emitted, but fields/labels/group
  names, small counts, and fingerprints can still be sensitive.

## Numeric and version policy

Computations use bounded exact rational arithmetic and safe JSON numbers.
Ordinary fractional JSON values are finite binary float presentations, not
arbitrary-precision decimal strings. Exact integer values within safe bounds
remain integers; nonzero underflow, unsafe magnitude and integral rounding
of a fractional result fail explicitly. Rendered reports round for reading
except where that rounding would falsely turn a fraction into an integer.
Use machine JSON for comparisons and independently verified exact reference
arithmetic for sensitive results. See [methods](methods.en.md).

A change to required schema shape, meaning or supported API cannot be made
silently in a patch. Preserve schema 1 and CLI invocation compatibility for
ordinary supported inputs in the 1.x line; explicitly document stricter
validation, added optional keys/warnings, and any future breaking change.
Use an explicit schema version and migration guide before a breaking output
shape/meaning change. Package version and schema version are distinct.

## Migration from prior Alpha / RC

- Keep the original input bytes and saved historical report version. Use a
  separate virtual environment for each exact old/new version.
- Compare numerical results, denominators, warnings and source hashes, not
  blindly report byte equality across different engine versions.
- Reject malformed CSV quoting, unsupported types, duplicate/conflicting
  choice metadata, escaped unpaired Unicode surrogates and control characters
  (except tab/CR/LF). Correct the source/export; do not silently sanitize
  records or reinterpret choice codes. Numeric calculated outcomes require
  a valid numeric positive code; literal text calculations still support a
  text code. Empty or non-string target/weight/group identifiers are invalid.
- Alpha/RC historical output remains unchanged and replay with old packages
  remains possible. No claim is made for unsupported forms or every past bug.

## Support and scope

Python core candidate requires 3.11+, tested CI matrix from RC: Python 3.11–3.14
Linux and Windows (rerun on exact Stable candidate). Core/macOS is exercised
through R integration; full core macOS matrix and Python versions after 3.14
are not certified. R SDK is separate Alpha. Optional PDF/Studio remain
experimental/local-only; Pillow's scoped advisory is open, see [security](../SECURITY.md).
No remote ODK/Kobo, physical-device accessibility, survey design variance,
causal inference, or anonymization guarantees. There is no paid service or
hosted Studio.
