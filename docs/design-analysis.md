# Experimental complex-survey analysis and post-stratification

These **additive experimental modules** are separate from the stable replay engine
and do not change its result schema. They operate only on explicit local analysis
inputs, never infer a survey design from columns, and do not automatically
transform uploaded survey data. They can be used independently of the Studio.
No survey data or identifiers are sent over the network.

## Limited design-based estimator

Use documented, fixed sampling weights (inverse inclusion probabilities), the
**entire complete sample**, explicit independent strata, first-stage sampled
primary sampling units (PSUs), and unique analysis unit identifiers. The design
must justify a with-replacement approximation at the PSU level (the
ultimate-cluster approximation). Repeated PSU labels in different strata are
treated as distinct nested PSUs. Each stratum needs at least two sampled PSUs.
Specify the convention explicitly.

```python
from surveyreplay.design import estimate

result = estimate(
    [1, 3, 5, 7, 2, 4, 6, 8],
    weights=[1, 2, 1, 2, 2, 1, 2, 1],
    strata=["a"] * 4 + ["b"] * 4,
    psu=["p", "p", "q", "q"] * 2,
    unit_ids=[str(i) for i in range(8)],
    metric="mean",
    design="with_replacement_ultimate_psu",
    weight_type="sampling",
)
assert result["estimate"] == 4.5
assert result["variance"] == 2
assert result["design_df"] == 2
```

The weighted ratio is

```text
W = sum_i(w_i)
theta = sum_i(w_i * y_i) / W
z_hj = sum_{i in PSU(h,j)} w_i * (y_i - theta) / W
V(theta) = sum_h [m_h/(m_h - 1) * sum_j (z_hj - mean_j(z_hj))^2]
SE = sqrt(V(theta))
design_df = sum_h(m_h - 1)
```

where h indexes strata, j indexes sampled PSUs and m_h is the number of sampled
PSUs within each stratum. This is a first-order Taylor linearization of the ratio
estimate under the explicitly supplied with-replacement ultimate-PSU
approximation, not an exact finite-population variance estimator. For the
example, PSU outcome totals 7, 19, 8 and 20 each have weight total 3. The
two strata contribute score differences 12/12 and 12/12; with two PSUs per
stratum their variance contributions are respectively 1 and 1. Thus variance
is exactly 2 and SE is sqrt(2).

For `metric="proportion"`, supply a complete binary 0/1 vector. Estimate and SE
are in **fraction units**; multiply by 100 only when presenting percentage
or percentage-point units, and multiply variance by 10,000 accordingly.
For example, replacing the outcomes above with `[0, 0, 1, 1, 0, 1, 1, 1]`
produces estimate 7/12 and variance 13/144.

**Unsupported:** domains/subpopulation filtering, eligibility differences,
missing-value deletion or imputation, paired differences, finite-population
corrections, replication weights, PPS without-replacement algorithms,
calibration-adjusted variance, multistage variance components, singleton PSU
adjustment, confidence intervals, p-values and hypothesis tests. No confidence
interval is computed (`confidence_interval: null`). The design degrees of
freedom are descriptive of the sampled PSUs, not a license to assume a
normal or t-based inference. A zero estimated variance is flagged and does
not establish certainty. Small degrees of freedom produce an additional
warning. Complex designs beyond this approximation require a dedicated,
validated survey package and expert review.

Do **not** treat a subgroup or a filtered response set as the full design.
The input method cannot verify sampling provenance, PSU-selection
probabilities or sample completeness independently. No causal claims,
nonresponse correction or proof of representativeness follow from these
calculations.

## Explicit post-stratification

This experimental feature needs **known external, positive population totals**
for the exhaustive, mutually exclusive joint cells supplied by the caller.
A joint cell can encode a combination of categories with an unambiguous
caller-defined label. Population totals and sample cells must match exactly.
No empty-cell imputation, weight trimming or iterative raking is performed.

```python
from surveyreplay.design import poststratify

original = [1, 2, 4, 6]
adjusted = poststratify(
    weights=original,
    cells=["a", "a", "b", "b"],
    unit_ids=["1", "2", "3", "4"],
    population_totals={"a": 30, "b": 50},
    min_cell_size=2,
)
assert adjusted["weights"] == [10, 20, 20, 30]
assert original == [1, 2, 4, 6]  # no mutation
```

Each original weight is multiplied by the factor

```text
g_c = N_c / sum_{i in cell c}(w_i)
w_i' = g_c * w_i
```

where N_c is the caller-provided population total. The algorithm computes
the factors exactly and then checks totals of the **actual returned** decimal
weights within 10^-12 relative cell tolerance. The minimum-cell constraint
(default two) rejects sparse cells; users can raise it. It is a numerical
and privacy guard, not disclosure-control or anonymization. The method
returns new weights in input order plus aggregate diagnostics. No cell
names, individual IDs or individual outcomes are returned. **The returned
per-unit weights themselves can be sensitive.** Keep these in a trusted
local process; do not export them indiscriminately or treat them as
anonymized data.

Post-stratification does not prove representativeness or eliminate bias.
Calibration-aware variance estimation is not implemented, so the returned
weights carry `weight_type="calibrated"`, and the design estimator rejects
that declared weight type. Never label these as fixed sampling weights to
bypass that check. Revisit the survey design and calibration methodology
before making uncertainty claims.

## Numeric and validation policy

Both APIs require aligned complete sequences of 1–100,000 rows, clean
nonempty string identifiers (up to 128 characters), and unique analysis
units; they never silently strip, merge or coerce IDs. Complete decimals
are bounded to 34 significant digits, raw token length 128, absolute value
up to 10^50 and minimum nonzero magnitude 10^-50. Inputs with unsupported
types, nonfinite values, boolean numbers, zero/negative weights, invalid
cells, singleton strata, and unsafe JSON numeric magnitude or rounding
fail closed. Internally, decimal weights and outcomes are rational
numbers; JSON numbers use the established SurveyReplay safe-range report
policy. This deliberately rejects unsafe output instead of silently
turning a nearly complete proportion into exactly 1. No raw outcome,
stratum, PSU or unit labels appear in aggregate estimation results or
validation errors; the post-stratified vector is the explicit exception
for local caller use described above. No privacy guarantee follows from
aggregation alone.

## Evidence and references

Independent hand-derived rational examples cover weighted means,
proportions, unequal PSU sizes, rescaling invariance, and exact
post-stratification. Tests also exercise malformed data, unsupported
designs, near-boundary unsafe rounding, and protection against accidental
raw label exposure. A separate local validation of these exact two synthetic fixtures against
R 4.5 on Linux with the R survey package 4.4.2 (`svydesign` with
`nest=TRUE`, no finite-population correction, `svymean`) agreed:
mean 4.5, variance 2, SE sqrt(2), design df 2; proportion 7/12 and
variance 13/144. This is fixture-specific cross-validation, not full R
survey parity, production research data validation, or evidence for
unsupported survey designs. Calibration weights were checked against
independent exact analytical totals, not an R calibration runtime.
For the rationale and broader methods see the [CRAN survey reference
manual](https://cran.r-project.org/web/packages/survey/refman/survey.html)
(entries `svymean`, `svyrecvar`, `svydesign`, `postStratify`,
and `rake`); that package supports additional designs and calibration-aware
variance that this experimental module does not.
