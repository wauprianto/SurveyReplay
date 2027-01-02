# Synthetic research reproducibility dossier

This standalone local research entry point uses only fixed fictional records
embedded in `reproduce.py`. It does not download or process real submissions.
Use a reviewed SurveyReplay environment (Python 3.11+) and run from the
repository root with a **new** output directory:

```sh
python -m pip install .
python research/reproduce.py out/research-run
```

Create the parent `out/` first (the runner refuses an existing destination).
For exact current checkout testing, use `PYTHONPATH=src python research/reproduce.py out/research-run`
in a clean environment with the core dependencies already installed.
The runner invokes the actual CLI on generated JSON forms and CSV, compares
all counts, flows, weighted sums, bounds and estimates with a deliberately
independent oracle of hand-classified states and exact rational arithmetic,
and checks warnings, suppression and semantic blocking.

## Independent reference equations

For a particular version, E is the set of explicitly eligible records, V
those in E with valid outcomes, positive weights w_i, and y_i equal to a
binary indicator or numeric outcome:

- W_E = sum(i in E) w_i; W_V = sum(i in V) w_i.
- T = sum(i in V) w_i*y_i.
- Mean = T/W_V (if denominator nonzero).
- Binary estimate = 100*T/W_V; worst-case missing/invalid bounds are
  [100*T/W_E, 100*(T+W_E-W_V)/W_E].
- Comparable delta = after minus before; withhold when semantics changed.
- Flow counts are unweighted. In these fixtures, kept + entered + left +
  outside + unknown = total records. Required outcomes with empty values
  remain missing; invalid outcomes are excluded from the valid denominator.

| Fixture | Before | After | Delta | Interpretation |
|---|---:|---:|---:|---|
| Narrowing weighted proportion | 40% | 300/7% | 20/7 percentage points | Missing and invalid outcomes affect bounds; tiny subgroup breakdown withheld. |
| Widening weighted mean | 25 | 25 | 0 | Previously hidden stale value stays unavailable; widening changes eligibility, not its valid mean. |
| Semantic label change | 200/3% | 200/3% | withheld | Numerically equal values cannot establish semantic comparability. |

The narrowing fixture has eligible weights 13 then 10 and valid weights 10
then 7; exact bounds are [400/13, 700/13]% then [30, 60]%.
The widening fixture has eligible weights 7 then 9, valid weights 4 in both,
weighted sum 100 in both, and one entered record represented as missing.

## Reports and provenance

Each case emits exact input bytes, original CLI JSON, explicitly synthetic
annotated JSON, bilingual standalone HTML, and an exact reference JSON with
rational strings. `manifest.json` lists the command, expected states,
input/output SHA-256, generator SHA-256, loaded engine file digests, actual
engine version, Python version and resolved core dependency versions.
Run twice in the same environment to verify deterministic report bytes.
In a later version, match numerical values using the exact references and
review any report/engine byte differences instead of assuming equivalence.
These artifacts are generated output and should remain outside commits; only
the generator is tracked. No genuine respondent identity is embedded.

The sample has no sample design, clustering, time trends, confidence
intervals, or causal claims. All group disclosure suppression is illustrative
and is not anonymization. HTML/JSON are preferred; PDF requires optional
dependencies and is excluded here due to the existing scoped Pillow advisory.
No live ODK/Kobo, external data, browser compatibility, scientific adoption,
or Stable release certification is asserted by this dossier.


## Separate 1.1 innovation examples

Run against GitHub 1.1.0 or a reviewed compatible checkout, not published
PyPI 1.0.0:

```sh
PYTHONPATH=src:research python research/reproduce_innovation.py out/innovation
```

The synthetic complete sample has weighted mean 54/12 = 4.5, two strata
each with squared normalized PSU score difference 1, variance 2, SE sqrt(2),
design df 2 and no CI. Explicit post-stratification matches totals 30 and
50, with returned weights [10,20,20,30]. A separate fictional three-version
timeline uses fixed balanced responses across three age groups; both
comparisons keep 50% and each excludes ten records. An aggregate review
bundle is exported using a clearly fictional note, not a human decision.
The generator writes deterministic JSON, HTML, synthetic fixture inputs
and a manifest of exact expectations, engine version and checksums.
Hashes do not establish reviewer identity; results do not prove real
survey representativeness or complete complex-design support.

## 1.5.0rc1 research capsule and measured benchmark

From the reviewed local candidate, use `surveyreplay research-bundle -o out/research.zip` and `surveyreplay research-verify out/research.zip`. No real input, network or ZIP extraction is supported. See [capsule contract](../docs/research-capsule.md). The weighted and unweighted references and experimental explicit-design fixture are independently checked at generation.

Measure a bounded single-process synthetic replay with `python research/benchmark_replay.py --sizes 1000 10000 50000 --repeats 3`. Timing and traced allocations are machine-dependent and not part of the deterministic capsule. Each run checks the fixed 45→50% result and 20% eligibility decline; no causal/design variance claim is implied.

### Measured checkpoint: 2 January 2027

Actual candidate CPython 3.12.16, Linux x86_64 cloud worker (AMD EPYC 7763,
9 logical CPUs reported, single replay process; shared environment may
have competing work). One warmup, three independent wall-clock repetitions,
one separate `tracemalloc` run, fixed CSV data. No network, XLSX parse, rendering,
browser or real-record performance claimed. Traced Python allocations are not
resident-memory measurements.

| Rows | Median seconds | Peak Python-traced bytes | Verified result |
| ---: | ---: | ---: | --- |
| 1,000 | 0.200 | 342,142 | 45% → 50%, 200 leave |
| 10,000 | 2.278 | 3,232,461 | 45% → 50%, 2,000 leave |
| 50,000 | 10.722 | 16,098,943 | 45% → 50%, 10,000 leave |

[Raw benchmark output](evidence/benchmark-2027-01-02.json), SHA-256
`f6e78b80a594d5a69c2d4e6f509d6290742728c892f77cec5a1076e1df267b9c`.
No timing threshold is asserted; reruns on other environments can vary.
Observed scaling is roughly linear for this specific homogeneous replay.
