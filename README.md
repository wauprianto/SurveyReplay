# SurveyReplay

[**Bahasa Indonesia**](README.id.md) · [Field guide](docs/guide.en.md) · [Methods](docs/methods.en.md) · [Contributing](CONTRIBUTING.md) · [Sponsor](https://github.com/sponsors/wauprianto)

[![Verify SurveyReplay](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-4054bf)
![Stable core 1.0.0](https://img.shields.io/badge/stable_core-1.0.0-087962)
![Local innovation candidate](https://img.shields.io/badge/local_candidate-1.1.0-6754dc)
[![MIT](https://img.shields.io/badge/license-MIT-087962)](LICENSE)

**How much can a survey estimate move when only the questionnaire changes?**
SurveyReplay compares two XLSForms and applies both sets of rules to the same historical records. Review who enters or leaves the denominator, check missing answers and inspect the resulting change in a proportion or mean.

![Synthetic example with the same 1,000 records. Raising the age floor from 15 to 18 changes 450 out of 1,000 to 400 out of 800, a rise of 5 percentage points.](docs/replay.svg)

In the synthetic example, 200 respondents leave the eligible group, including 50 who said yes. The estimate rises even though every recorded answer stays fixed. Use this check **before a new survey wave** or when reviewing breaks in a time series.

> [1.0.0](https://pypi.org/project/surveyreplay/1.0.0/) is the published Stable offline Python core. This source checkout is an **unpublished 1.1.0 innovation candidate**: advanced methodology, explicit survey designs, and local review are experimental. [0.2.0rc1](https://github.com/wauprianto/SurveyReplay/releases/tag/v0.2.0rc1) is a GitHub pre-release, not a registry release. The published [0.1.0a3 Alpha](https://pypi.org/project/surveyreplay/0.1.0a3/) remains available. See [release procedure](docs/release.md), [candidate validation](docs/stable-validation.md) · [API contract](docs/api-contract.md) and [ecosystem drafts](docs/expansion/README.md).

## Try it locally

Install from this repository with **Python 3.11+** and Git. The commands below use a virtual environment. You can also download [the source ZIP](https://github.com/wauprianto/SurveyReplay/archive/refs/heads/main.zip) and open a terminal in the extracted project directory.

```sh
git clone https://github.com/wauprianto/SurveyReplay.git
cd SurveyReplay
python -m venv .venv
```

On **Windows PowerShell**, use `py -3.12 -m venv .venv` if Python 3.12 is installed via the launcher.

```powershell
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m surveyreplay demo
```

On **macOS or Linux**, use `python3` for the first step if needed.

```sh
source .venv/bin/activate
python -m pip install .
surveyreplay demo
```

Optional experimental PDF/Studio have a scoped **open Pillow advisory**; see [SECURITY.md](SECURITY.md). They are deliberately retained, but excluded from the Stable core scope. Install explicitly, e.g. `python -m pip install ".[studio]"`, then run `surveyreplay studio` only on a trusted local machine. `pip install surveyreplay==1.0.0` installs the published Stable core. The 1.1.0 candidate is not yet on PyPI.

Open [Studio in English](http://127.0.0.1:8765/?lang=en) or [Bahasa Indonesia](http://127.0.0.1:8765/?lang=id). Move the age slider, toggle survey weights, compare areas, then download the example workbooks. Stop the server with Ctrl+C. Studio runs on loopback. There is no account or hosted service to set up.

## Run an audit

The examples below assume the environment is active. On Windows, substitute `.\.venv\Scripts\surveyreplay.exe` for `surveyreplay`. For CLI and Python only, `python -m pip install .` is sufficient. Use `".[pdf]"` for PDF export without Studio.

```sh
surveyreplay demo
surveyreplay examples local/example
surveyreplay diff local/example/before.xlsx local/example/after.xlsx
surveyreplay run local/example/before.xlsx local/example/after.xlsx local/example/responses.csv --target working --positive yes --format html -o out/replay.html
surveyreplay demo --weighted --areas --lang id --format pdf -o out/weighted.pdf
```

Expected unweighted estimates are **45% → 50% (+5 percentage points)**. With the example weights they are **46.43% → 50% (+3.57 points)**. Outputs use new filenames to protect existing files.

```python
from surveyreplay import audit
from surveyreplay.reports import render

report = audit(
    "local/example/before.xlsx", "local/example/after.xlsx",
    "local/example/responses.csv", target="working", positive="yes",
)
assert report["result"]["flow"]["left"] == 200
assert report["result"]["delta"] == 5
print(render(report, "text", "en").decode())
```

## What the candidate covers

| Task | Included |
|---|---|
| Form comparison | Types, multilingual labels, choices, groups, field order, visibility, constraints, required rules and calculations |
| Replay | Nested groups, dependencies, three-valued eligibility, multi-select answers, change in coverage and disclosure of missing inputs |
| Estimates | Weighted proportions and means, subgroup breakdowns and missing-outcome bounds for proportions |
| Delivery | Local browser UI with two languages and two themes, Python API, CLI, offline HTML, PDF, JSON and text |
| Data sources | XLSForm or JSON, UTF-8 CSV/TSV or XLSX, optional read-only KoboToolbox and ODK Central downloads |

**Scope.** This candidate interprets a documented subset of XLSForm. Repeats need preprocessing. Unknown expressions on the indicator path stop replay. A newly eligible respondent may have no historical answer. A changed label, type or code list on the relevant path suppresses the difference pending review. The tool does not predict new answers or establish causal effects. See [methods and limits](docs/methods.en.md).

**Privacy.** The analysis runs locally. Only explicit `kobo` and `odk` commands connect to your server. Reports contain form content, input digests and optional group labels. Review small cells before sharing. See [security](SECURITY.md).

## Get involved

- [Use your own XLSForm, run the CLI and connect to a server](docs/guide.en.md)
- [Reproduce the calculations and review supported rules](docs/methods.en.md)
- [Run the tests or contribute a synthetic case](CONTRIBUTING.md) · [Change log](CHANGELOG.md)
- [Sponsor development](https://github.com/sponsors/wauprianto) to help maintain bilingual examples, expand the supported rule set and test compatibility with real export formats.

Released under the [MIT license](LICENSE). Independent community project. No affiliation with KoboToolbox or ODK.

See the [local ecosystem integration roadmap](docs/ecosystem-roadmap.md) for separate Python, R, distribution and research release gates.

## Experimental innovation (local 1.1.0 candidate)

- [Logic validation, multi-version replay and normalized child-unit prototype](docs/methodology.md) via `surveyreplay.methodology`.
- [Explicit complex-design estimate and poststratification](docs/design-analysis.md) via `surveyreplay.design`; no inferred design or general raking.
- [Local aggregate review, timeline and sectioned reports](docs/review.md) via `surveyreplay.review`; not authenticated cloud collaboration.

These additions do not establish full ODK XPath/nested-repeat support, all survey-design methods, or validated live connector behavior. Previous Stable paired API remains supported; separate review and validation are required before releasing 1.1.0.
