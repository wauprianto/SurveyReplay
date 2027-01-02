# How to read a replay

[Bahasa Indonesia](methods.id.md) · [Field guide](guide.en.md) · [Source](../src/surveyreplay/engine.py)

## The question

For the **same historical records**, how does the descriptive estimate change when the questionnaire rules change? A replay cannot reconstruct what someone would have said to a new question. It cannot account for a new sample, changes in interview behaviour or changes over time.

### Worked example

The fictional dataset has 1,000 people aged 15–24. Of the 200 aged 15–17, 50 report working. Of the 800 aged 18–24, 400 report working.

| Age rule | Eligible | Report working | Estimate |
|---|---:|---:|---:|
| 15–24 | 1,000 | 450 | 45% |
| 18–24 | 800 | 400 | 50% |

Holding answers fixed, 50% − 45% = **+5 percentage points**. If younger records receive weight 1 and the rest 1.5, the original estimate is 100 × (50 + 1.5 × 400) / (200 + 1.5 × 800) = 46.43%. The new estimate remains 50%. The change becomes **+3.57 points**. The dataset is deterministic. See [the generator](../src/surveyreplay/demo.py). Run [an independent calculation](../examples/verify.py) with `python examples/verify.py` after installation.

## Evaluation

1. Pair fields by unique name and compare the supported attributes. Types and choice maps, including every stored translation, are compared literally. An edit is a review signal. A wording change may be harmless or consequential. Choice order and formatting are outside the comparison.
2. Build the target's dependency graph separately for each version. Include group ancestry, relevance, constraints, required rules and calculations. Reject cycles, unknown references and unsupported operations on this path. Evaluate calculations again. Also evaluate original visibility for each historical field needed only by the new version.
3. Determine eligibility from group visibility and the target's `relevant` expression. Each can yield true, false or unknown. False dominates AND. True dominates OR. A missing, hidden or invalid dependency normally yields unknown. An explicit `coalesce` fallback can override this.
4. Only visible original responses can supply historical values to the revised questionnaire. An old visible raw value is checked against the revised rules again. A previously hidden raw value remains unavailable. A calculated field can be recomputed from known inputs. A newly added raw field stays unknown even if an extra column has that name.
5. Classify each eligible answer as valid, missing, invalid or unchecked. Required missing is a subset of missing. Blank answers remain missing even for optional questions. An unresolved constraint produces unchecked. Eligibility counts include all four classes. Only valid answers contribute to the point estimate.
6. Keep the estimate difference null when nonempty form IDs differ, a type, label or choice map changes on the dependency path, or either estimate is undefined. Per-version estimates still describe literal codes. Interpret them with caution. There is no automatic recoding. Resolve equivalence independently on a documented harmonized copy.

## Quantities

Let E be the known eligible rows and V the eligible rows with valid outcomes. Use fixed positive weights w, defaulting to one. With `--positive`, y is 1 when the selected code matches and 0 otherwise. Multi-select uses whole-code membership. Without it, y is numeric.

- Weighted mean = Σ(V, w × y) / Σ(V, w). Multiply by 100 for a percentage. An empty V returns null.
- Change = revised estimate minus original estimate. The denominators may differ. Subgroup estimates use the same formulas within the requested group.
- Proportion bounds among E use L = 100 × Σ(V, w × y) / Σ(E, w) and U = L + 100 × [1 − Σ(V, w) / Σ(E, w)]. Unknown eligibility is outside E. If E is empty there are no bounds. These extreme assignments describe missing-outcome sensitivity. They are not confidence intervals.
- A broader rule can add people with no recorded answers. For one recorded no and one newly eligible person without an answer, the observed proportion is 0%, but the bounds span 0–50%. Check the bounds and denominators before quoting any change.
- Flow counts are unweighted and mutually exclusive. `kept` = eligible twice, `entered` = false → true, `left` = true → false, `outside` = false twice, `unknown` = either status unknown. All five sum to the original row count.
- No design-based variance, imputation, calibration, clustering or significance tests. Weights must be finite and in (0, 10¹⁰⁰]. Decimal literals, calculations, weights, outcomes and differences use bounded exact rational arithmetic (128 decimal digits, exponent magnitude ≤500, absolute value ≤10³⁰⁰, numerator and denominator ≤4096 bits). Unsafe conversions are invalid/unknown or fail explicitly. JSON report numbers are rounded float presentations except safe integral values; nonzero underflow, aggregate magnitudes outside ±(2⁵³−1), and fractional results that round to an integer (including a false exact 100% bound) fail closed. Avoid extreme scales.

## Supported syntax

| Feature | Subset |
|---|---|
| Fields | `integer`, `decimal`, `text`, `select_one list`, `select_multiple list`, `calculate`, nested `begin_group` / `end_group` and space variants. `hidden`, `date`, `time`, `dateTime`, `start` and `end` are opaque strings. |
| References | `${age}`, `.` for a constraint's current value, quoted strings, decimal literals (including exponent notation), parentheses. Names start with an ASCII letter or underscore, then word characters, dots or hyphens. |
| Operators | `and or = != < <= > >= + - * div mod` with arithmetic before comparisons, then AND, then OR. Compare stored string codes using quoted strings. |
| Functions | `selected(list, code)`, `count-selected(list)`, `string-length(x)`, `number(x)`, `not(x)`, `if(test, yes, no)`, `coalesce(a, b)`, `abs(x)`, `floor(x)`, `ceiling(x)`, `true()` and `false()`. A whole rule may be `yes`, `no`, `true` or `false`. |

Example rule — `${age} >= 18 and selected(${services}, 'school')`. Each expression allows up to 160 tokens and 2,048 characters. Expressions are parsed into a fixed grammar. The engine never runs expression text as Python.

This is a retrospective subset of XLSForm. Empty-value comparisons may differ from live XPath engines because blanks propagate unknown. Avoid numeric comparisons of date strings. Repeats are rejected on import. External lists, dynamic filters, XPath paths, regex, date arithmetic and unsupported functions on the target path cannot be replayed. The comparison ignores other workbook sheets and untracked columns, e.g. hints, appearance and media. Check the original form in its authoring tool as well.

## Report contract, schema 1

`forms` describes each source. `changes` gives field, attribute, before/after and review level. `options` records the target and optional columns. `result` contains n, flow, per-version counts, weight sums, estimates, optional bounds and delta. `groups` repeats those quantities by label. `warnings`, `blocked_by` and `unavailable` identify interpretability problems. `sha256` identifies the exact input bytes. XLSX files re-saved by Excel can have new digests. `result` is null in a comparison without responses.

Archive the input snapshots, command, JSON report and commit ID privately to support independent replication.

Optional `min_group_size` (CLI `--min-group-size`, 2–100000) suppresses the entire group breakdown if any group count, eligible/valid denominator, nonzero missing/invalid/unchecked or nonzero binary outcome count falls below the threshold. This prevents simple subtraction from displayed subgroup totals, not all disclosure. The overall report is still sensitive.

An explicit rectangular CSV record of empty fields counts as a missing record; physical blank separator lines are ignored. XLSX blank rows without values remain indistinguishable from layout gaps and are ignored; preserve a non-identifying row key when exporting fully missing records. These choices affect denominators.

RC1 rejects malformed quote characters in any CSV field (quote a field and double embedded quote characters); non-list types must use the exact supported spelling. Ordinary report display rounds for readability, but retains the JSON number when that rounding would falsely show an integer such as 100%. JSON remains the precise report representation.

The 1.0.0 core candidate rejects a nonnumeric positive code when a visible calculated outcome is numeric (rather than reporting a false 0%). Text-valued calculated outcomes keep literal text-code matching. Conflicting choice list aliases and unsafe Unicode/control characters fail closed; repair the original export rather than guessing. See [API contract and migration](api-contract.md).
