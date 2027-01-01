# Advanced logic, multi-version and normalized repeat-unit replay (local innovation)

These additive Python APIs live in `surveyreplay.methodology`. They are
separate from the existing stable `audit()` and schema-1 paired reports.
They require no network and use only caller-supplied, local input. They are
a limited retrospective method, not an implementation of the full XLSForm/
ODK XPath specification or a population survey inference engine.

## Validate form logic

```python
from surveyreplay.methodology import validate_logic
report = validate_logic("baseline.xlsx")
assert report["status"] in {"supported_subset", "review", "blocked"}
```

The validator examines every named field, not only a chosen indicator.
It reports structural errors, unsupported types/dynamic choice filters,
invalid/unsupported grammar, unknown references, a witness dependency cycle,
invalid dot scope, missing calculations and suspicious choice operands/literals.
Literal rule strings, choice labels and survey response data are not returned.
Dependency field names are form metadata and may be sensitive. A dictionary input
is accepted but does not claim a byte hash. Files use the exact SHA-256 of their bytes.
I/O errors still propagate. A supported static subset is **not** proof that all
possible historical rows or live ODK runtime behavior are valid. Unknown-data
paths, type coercion, skipped/required semantics and survey design assumptions
still require manual review. The validator reports one cycle witness, not all cycles.

The closed grammar supports existing arithmetic, relational and boolean
operators, `if`, `not`, `selected`, `count-selected`, `number`,
`string-length`, `coalesce`, and new single-argument `abs`, `floor`,
`ceiling`. Numeric calculations use bounded exact rationals; invalid or
missing numeric values remain unknown. `floor(-2.1) = -3`, `ceiling(-2.1) = -2`.
`count-selected` counts whitespace-delimited codes and `coalesce` only
substitutes when the first value is missing/empty. The stable grammar permits
string expressions, but the new validator flags unverified choice operands
or direct text truth evaluation for review. Dynamic choices, external
instances, repeat indexing/aggregation, arbitrary XPath/functions and
time-dependent logic are not supported. Do not use static diagnostics as
a substitute for actual ODK/Kobo validation.

## Compare 3–8 versions over one original dataset

```python
from surveyreplay.methodology import compare_versions
report = compare_versions(
    ["wave1.xlsx", "scenario2.xlsx", "scenario3.xlsx"], "wave1.csv",
    target="working", positive="yes", weight="person_weight",
)
for pair in report["pairwise"]:
    print(pair["before_index"], pair["after_index"],
          pair["result"]["delta"], pair["comparability"]["status"])
```

The caller supplies the actual historical form first; later files are
alternative scenarios, not later collected observations. Exact input-byte
SHA-256 makes pairwise reports traceable to the baseline and shared dataset.
Each scenario is replayed **independently against original visibility**.
A stale CSV value that was hidden historically is not revived merely because
a later scenario makes it eligible. No new responses are imputed.

Every distinct pair is reported (3 versions → 3 pairs, max 8 versions → 28
pairs). Indexes are zero-based, not raw form IDs. Weighted estimates and
pairwise deltas are calculated using exact rationals before JSON presentation.
Both summaries may be descriptive even when delta is withheld. Comparability
is `comparable_subset` only when form identity is present and agrees across
the original and pair, relevant semantic type/choice/label changes are absent,
historical response dependencies are available and estimates exist. Rule
changes themselves may change eligibility/calculation by design; this is
not proof of measurement invariance. Invalid/ambiguous indicator rules fail
closed: call `validate_logic` to inspect them. Differences do not identify
causal effects, sampling uncertainty, secular changes or actual future-wave
outcomes. Weights must be positive bounded numbers; no complex-design variance
estimation is performed by this API.

The group breakdown is absent by default. For an explicitly selected
low-cardinality category, a minimum cell threshold (default 5, lower values
not permitted) applies to all pairwise states, valid/eligible denominators
and nonzero status/outcome cells. If a single group/pair has a small cell,
**all** subgroup outputs are suppressed, including labels, to mitigate
simple subtraction. Even with this protection, overall summaries, weights,
fingerprints and repeated queries may disclose information; this is not
anonymization, differential privacy or a disclosure certification. Choose
only approved non-identifier group categories. Do not publish sensitive
outputs without review. No raw response rows or respondent IDs are returned.

## Explicit normalized child units (limited repeat prototype)

```python
from surveyreplay.methodology import validate_repeat_units, compare_repeat_versions
integrity = validate_repeat_units(
    "households.csv", "members.csv", parent_key="household_id",
    child_parent_key="household_id", child_key="member_id",
)
report = compare_repeat_versions(
    ["member_v1.xlsx", "member_v2.xlsx", "member_v3.xlsx"],
    "households.csv", "members.csv",
    parent_key="household_id", child_parent_key="household_id", child_key="member_id",
    target="working", positive="yes", child_weight="member_weight",
)
```

Use only normalized **one-level child** tables. Parent keys must be nonempty
and unique; each (parent, child) key must be nonempty and unique, and every
child must have an existing parent. Identifier normalization follows the
existing CSV/XLSX parser (trimmed strings; export numeric-looking IDs as text).
Missing/duplicate/orphan records fail closed without disclosing identifiers.
At least one parent and child record is required by the parser.
The integrity report has aggregate counts and exact source fingerprints,
not the raw keys. The replay's unit is explicitly the child row. Parent data
is **not joined**, and parent weights are **not inherited**. All necessary
historical child dependencies must already be in the child export. Identity
columns are disallowed as target, group or weight options. Parent counts and
child counts are descriptive, not a household-level estimate or a clustering
correction. Parent-specific aggregation/household weighting needs another
explicit validated design.

The caller must supply flat normalized child forms describing that child
unit; original nested XLSForms with begin/end repeat remain rejected. Nested
hierarchies, cross-repeat operations, repeat-count expressions, internal
repeat identity reconstruction and multi-level joins are outside this local
prototype. No live Kobo/ODK connector was used in these tests.

## Validation

Synthetic tests cover exact rational math, existing grammar, all-fields
static validation, 3-way independent historical visibility and all pairwise
provenance, semantic/identity gates, unavailable historical dependencies,
cross-pair privacy suppression, duplicate/missing/orphan keys, and explicit
child weighting. Existing stable paired API is not replaced.
