# Local survey version timeline and offline review

This opt-in API adds a portable, aggregate-only review workflow. It does not
introduce a database, accounts, network connections, permissions, realtime
collaboration or evidence of genuine identity. A local user can assemble
ordered version comparisons, choose report sections, and record an explicitly
attributed, unverified note. Human decisions are never generated automatically.

## Reproducible example

```python
from pathlib import Path

from surveyreplay.demo import demo
from surveyreplay.review import (
    create_review, export_bundle, import_bundle, make_snapshot,
    render_bundle_html, render_bundle_json,
)

# The demonstration is synthetic; do not enter real participant identifiers.
report = demo(weight="weight")
snapshot = make_snapshot(report, before_label="v1", after_label="v2")
record = create_review(
    snapshot,
    reviewer="reviewer-1",
    role="researcher",
    decision="request_changes",
    comment="Verify eligibility assumptions before any substantive conclusion.",
    timestamp="2027-01-01T00:00:00Z",
)
bundle = export_bundle(
    [snapshot], [record], sections=("timeline", "summary", "reviews")
)
verified = import_bundle(bundle)
assert verified["timeline"][0]["sha256"] == snapshot["sha256"]
# Exclusive creation avoids overwriting existing human-review artifacts.
with Path("review.bundle.json").open("xb") as stream:
    stream.write(bundle)
with Path("review.view.json").open("xb") as stream:
    stream.write(render_bundle_json(bundle))
with Path("review.html").open("xb") as stream:
    stream.write(render_bundle_html(bundle))
```

## API and data boundaries

- `make_snapshot(report, before_label, after_label)` reads schema-1 aggregate
  audit output and creates a fresh, minimized projection. It keeps only
  short caller-supplied aliases, known warning codes, counts of changes by
  risk, and an overall descriptive aggregate summary if disclosure rules
  permit. It never copies raw records, survey form IDs/names, labels, option
  values, rule text, field names, subgroup names/estimates, or source-file
  hashes. It does not claim to uniquely identify original forms or raw
  audit content: the digest binds **this projection only**. Version aliases
  must start with an ASCII letter and may contain letters, digits, dots,
  underscores and hyphens, up to 48 chars (avoid identifier-like digit runs).
  Use generic aliases and reviewer pseudonyms, never respondent names or IDs.
- `build_timeline(snapshots)` preserves explicit caller list order and checks
  contiguous, nonrepeating aliases. It does not infer chronology from version
  numbering or certify that a label denotes the same original file.
- `create_review(snapshot, *, reviewer, role, decision, comment="", timestamp)`
  binds a self-reported pseudonym and role, decision, note and explicit UTC
  timestamp to a validated snapshot. Allowed roles: researcher, reviewer,
  owner, analyst, methodologist, observer. Allowed decisions: approve,
  request_changes, comment, reject. These labels do not grant permissions or
  certify approval. The timestamp must be explicit `YYYY-MM-DDTHH:MM:SSZ`
  and is not verified against external time. Comments are limited to 500
  characters; controls, common identifier/credential patterns and links are
  rejected. This is not complete PII detection: notes may still include
  names or identifying/contextual details that the reviewer must avoid.
- `export_bundle(snapshots, reviews=(), sections=SECTIONS)` creates a
  canonical portable JSON **integrity bundle** with every supplied minimized
  snapshot and review. It does not hide a record solely because a display
  section is disabled. Only explicitly include review records intended for
  the receiving human. The envelope is bounded (64 comparisons, 256 notes,
  512 KiB), validates references, rejects duplicate review records and
  protects object structure and digests.
- `import_bundle(payload)` checks bytes, UTF-8 JSON, duplicate keys,
  closed schema, numeric and count constraints, link integrity,
  contiguous timeline, and canonical SHA-256 values. Unknown core warning
  codes or unsupported future schema fail closed until explicitly supported.
  The JSON SHA-256 uses UTF-8, sorted keys, compact separators and finite
  numbers; report/review hashes exclude their own `sha256` fields.
- `render_bundle_json(payload)` and `render_bundle_html(payload)` validate
  the bundle before displaying only the selected sections, in user-chosen
  order: timeline, summary, changes, warnings, reviews. The rendered JSON
  view is not itself an importable review bundle. The HTML view is
  self-contained, inert, escaped, with a restrictive CSP. Both always show
  a caveat and parent bundle digest.

## Disclosure and integrity limitations

If total N is below five, or an exposed nonzero count (eligibility, flow,
valid/missing/invalid outcomes or positive/negative binary cells) is below
five, the whole numerical summary is replaced by `{"status":"suppressed"}`.
A comparison without response data is `{"status":"not_computed"}`. Otherwise
the numeric summary is `"available"`. Group breakdowns are always discarded,
even for large groups. Only known warning codes and change-risk counts remain
when values are suppressed. Thresholds reduce some small-cell disclosure;
they do not make results anonymous. Consider repeated differences,
outliers, contextual data and manual notes before sharing.

All digests are unkeyed integrity hashes, **not** signatures, access controls,
proof of authenticity, trusted timestamps or independent approvals. Someone
who changes a snapshot or review and recomputes all hashes may generate a
valid-looking bundle. Compare with a digest received via an already trusted
channel; no cryptographic authentication or tamper-proof storage is
provided. A human must decide if, what and with whom to share. Do not use
the review decision as a regulatory or production release sign-off.

This module is local preparation for a future interactive Studio. It performs
no automatic uploads or file writes, requires no new dependencies and
does not modify existing audit report semantics.
