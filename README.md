# SurveyReplay

**Compare survey questionnaires. Replay historical answers. Explain changes in indicators.**

[**Bahasa Indonesia**](https://github.com/wauprianto/SurveyReplay/blob/main/README.id.md) · [User guide](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/guide.en.md) · [Methods](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/methods.en.md) · [Releases](https://github.com/wauprianto/SurveyReplay/releases) · [Contribute](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/CONTRIBUTING.md)

[![PyPI](https://img.shields.io/pypi/v/surveyreplay)](https://pypi.org/project/surveyreplay/)
[![CI](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-4054bf)](https://pypi.org/project/surveyreplay/)
[![MIT](https://img.shields.io/badge/license-MIT-087962)](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/LICENSE)
[![DOI: 10.5281/zenodo.25901873](https://zenodo.org/badge/DOI/10.5281/zenodo.25901873.svg)](https://doi.org/10.5281/zenodo.25901873)

SurveyReplay is an offline-first Python toolkit for evaluating how revisions to XLSForms affect estimates using the **same historical records**. It helps researchers distinguish a changed eligibility rule or questionnaire from a changed answer, making revisions easier to audit and reproduce.

![Synthetic survey example: 450 of 1,000 becomes 400 of 800, or +5 percentage points.](https://raw.githubusercontent.com/wauprianto/SurveyReplay/v1.5.1/docs/replay.svg)

A synthetic youth employment survey raises the minimum age from 15 to 18. The eligible population falls from 1,000 to 800 and the estimate rises from **45% to 50% (+5 percentage points)**, although the historical answers stay the same. This is retrospective sensitivity analysis, not causal inference or a forecast.

## Installation

Use Python 3.11 or later in a virtual environment. The offline core does not need a server, account, or network at runtime.

This source and package documentation describe **1.5.1**, a connector-integrity patch for the Stable core and Research Capsule. The exact [1.5.1 release](https://pypi.org/project/surveyreplay/1.5.1/) is published; the immutable [1.5.0 release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0) remains available.

**macOS / Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install surveyreplay==1.5.1
surveyreplay demo
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install surveyreplay==1.5.1
.\.venv\Scripts\python.exe -m surveyreplay demo
```

Use the Python interpreter available on your machine. Registry availability and earlier versions are listed on [PyPI](https://pypi.org/project/surveyreplay/#history). For source installation, choose the corresponding GitHub [v1.5.1 release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.1), extract its source archive, and run `python -m pip install .` in the extracted directory.

For the core CLI on macOS or Linux, follow the [project Homebrew tap instructions](https://github.com/wauprianto/homebrew-surveyreplay#install). The third-party tap installs CLI 1.5.1 and Research Capsule without Studio or PDF; it is not Homebrew Core. Run `surveyreplay demo --format json` to check the result.

## Research capsule (1.5.1)

Reproduce a fixed fictional study offline with independent exact reference values, source inputs, bilingual HTML, JSON and a checksum manifest in a deterministic bounded ZIP. No real survey responses are accepted. Verification regenerates exact bytes without extracting foreign archives.

```sh
surveyreplay research-bundle -o out/research.zip
surveyreplay research-verify out/research.zip
```

Install the matching version and resolved Python/dependency environment to verify a historical capsule: 1.5.1 deliberately rejects 1.5.0 and 1.5.0rc1 capsules even when scientific results agree. Use the [matching 1.5.0 release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0) for 1.5.0 archives. Use the [RC pre-release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0rc1) for RC archives. See the [capsule guide](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/research-capsule.md) and [seven-target checklist](https://github.com/wauprianto/SurveyReplay/blob/main/docs/research-1.5-status.md). Homebrew now provides 1.5.1. The [R SDK 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) supports the exact published Python 1.5.0 and 1.1.1 releases; The separately versioned 0.4.1 Beta source candidate adds 1.5.1; it is not yet a published R release. The pending conda-forge recipe still targets 1.1.1; the separate local conda recipe targets the published 1.5.0 source.

## Quickstart

Run a synthetic example or compare exported forms with a historical dataset.

```sh
surveyreplay demo
surveyreplay examples local/example
surveyreplay diff local/example/before.xlsx local/example/after.xlsx
surveyreplay run local/example/before.xlsx local/example/after.xlsx local/example/responses.csv --target working --positive yes --format html -o out/replay.html
```

Expected example: **45% → 50% (+5 points)** unweighted, or **46.43% → 50% (+3.57 points)** with the bundled example weights. Export to a new filename rather than overwriting an existing report.

### Python API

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

## Capabilities and maturity

| Capability | Scope |
| --- | --- |
| Stable paired form comparison | Types, multilingual labels, choices, groups, field order, supported relevance, constraints, required and calculations |
| Stable historical replay | Three-valued eligibility, nested non-repeat groups, supported multi-select, denominator changes, missing/invalid outcomes |
| Stable descriptive estimates | Weighted means and proportions, optional subgroups and missing-outcome bounds for proportions |
| Stable fixed-synthetic research capsule | Deterministic version-scoped ZIP generation and exact offline regeneration; not a generic archive or real-record validator |
| Stable interfaces | Python API, CLI, text, JSON (schema 1) and offline HTML |
| Experimental methodology | Logic validation, ordered 3–8 form comparisons, explicit normalized single-level child units; not full nested XLSForm/XPath |
| Experimental survey design | Explicit stratified/clustered with-replacement ultimate PSU estimator and joint-cell poststratification; no FPC, general raking or post-calibration variance claims |
| Experimental review | Minimized aggregate snapshots, local hash-linked timeline and sectioned reports; not authenticated collaboration |
| Experimental Studio / PDF | Local bilingual interface, light/dark themes, synthetic individual replay and aggregate-only uploaded studies |
| R SDK | [surveyreplayr 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) is available on GitHub. Its bridge was tested with Python 1.5.0 and 1.1.1 on Linux, Windows and macOS. Python 1.5.1 is not on this release’s allowlist. The 0.4.1 Beta source candidate adds exact 1.5.1 support; CRAN submission remains pending. |

The core accepts XLSForm/XLSX or JSON forms, and UTF-8 CSV/TSV or XLSX historical records. Optional explicit read-only KoboToolbox and ODK Central download commands require your own authorized service access; live connector compatibility is not claimed.

## Experimental Studio and advanced analysis

Install Studio or PDF only if needed. The optional ReportLab/Pillow dependency graph has a scoped open advisory; see [security guidance](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/SECURITY.md). The offline core/HTML path does not depend on Pillow.

```sh
python -m pip install "surveyreplay[studio]==1.5.1"
surveyreplay studio
```

Open [English](http://127.0.0.1:8765/?lang=en) or [Bahasa Indonesia](http://127.0.0.1:8765/?lang=id) on the same trusted device. Stop with Ctrl+C. Keep Studio loopback-only. Individual playback is available only for bundled synthetic records; uploaded studies expose aggregate results.

Use `surveyreplay --help` for advanced CLI commands. Read the exact assumptions, input formats and output contracts:
- [Logic validation, multi-version and normalized repeats](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/methodology.md)
- [Explicit survey designs and poststratification](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/design-analysis.md)
- [Local review bundles and timelines](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/review.md)
- [Offline KoboToolbox and ODK test with weighted estimates](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/connector-replay.md)
- [Innovation usage and validation](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/innovation-validation.md)

## Scientific limitations and data security

Only documented rules are supported. Unsupported expressions on the indicator path fail closed. Changed indicator semantics may suppress the reported difference pending review. Newly eligible respondents may lack historical answers. Repeats require explicit normalized inputs; there is no full nested-repeat interpreter.

Processing happens locally except explicit connector downloads. Report metadata, group labels, hashes and small counts may disclose information. Suppression is not anonymization. Poststratification output includes private per-unit weights. Use authorized data, remove identifying fields, and apply disclosure review before sharing reports.

The [1.1.0 GitHub release](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.0) includes independently checked synthetic examples, CI matrix, Chromium desktop/mobile viewport and R bridge checks. This does not establish live connector, physical device, full accessibility or all survey methodology validation.

## Research citation and distribution

| Channel | Status |
| --- | --- |
| [PyPI 1.5.1](https://pypi.org/project/surveyreplay/1.5.1/) | Published Stable core and Research Capsule; [TestPyPI](https://test.pypi.org/project/surveyreplay/1.5.1/) also verified |
| [GitHub v1.5.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.1) | Immutable source and release artifacts |
| [PyPI 1.5.0](https://pypi.org/project/surveyreplay/1.5.0/) | Published Stable core and Research Capsule; [TestPyPI verification](https://github.com/wauprianto/SurveyReplay/actions/runs/53266792498) and [production verification](https://github.com/wauprianto/SurveyReplay/actions/runs/53270736030) passed |
| [GitHub v1.5.0](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0) | Immutable source and verified release artifacts |
| [PyPI 1.1.1](https://pypi.org/project/surveyreplay/1.1.1/) | Stable Python core |
| [GitHub v1.1.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.1) | Immutable source release |
| [Zenodo 1.5.1](https://zenodo.org/records/25901873) | Public MIT-licensed exact source archive; [verification evidence](https://github.com/wauprianto/SurveyReplay/blob/main/docs/expansion/zenodo-1.5.1-publication.md) |
| [Zenodo 1.5.0](https://zenodo.org/records/25892851) | Public MIT-licensed exact source archive; [verification evidence](https://github.com/wauprianto/SurveyReplay/blob/main/docs/expansion/zenodo-1.5.0-publication.md) |
| [Zenodo 1.1.1](https://zenodo.org/records/25887478) | Public MIT-licensed source archive |
| [Homebrew](https://github.com/wauprianto/homebrew-surveyreplay) | Project tap for the core CLI and Research Capsule 1.5.1. [Linux and macOS CI](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53319604428) passed. |
| [R SDK 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) | [Installation and archive checks](https://github.com/wauprianto/SurveyReplay/blob/main/packages/r/README.md). Configure a separate Python engine for analysis. |
| [R SDK 0.3.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.3.0-beta) | Download the R archive from GitHub. Analysis functions require a separately configured Python engine. |
| [conda-forge PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480) | [Linux, macOS and Windows builds](https://github.com/conda-forge/staged-recipes/pull/36480/checks) passed for 1.1.1. The [separate 1.5.0 package check](https://github.com/wauprianto/SurveyReplay/tree/main/docs/expansion/conda-stable-1.5.0) is independent of the pending channel review. |

If you use SurveyReplay in research, cite **the exact version used**:

> Wau, P. S. (2027). *SurveyReplay: Survey Auditing and Reproducibility Toolkit* (Version 1.5.1) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25901873

- **Version 1.5.1 DOI:** [10.5281/zenodo.25901873](https://doi.org/10.5281/zenodo.25901873) identifies the exact archived release (2 January 2027 UTC).
- **Version 1.5.0 DOI:** [10.5281/zenodo.25892851](https://doi.org/10.5281/zenodo.25892851) identifies the exact archived release (2 January 2027 UTC).
- **Version 1.1.1 DOI:** [10.5281/zenodo.25887478](https://doi.org/10.5281/zenodo.25887478) identifies the exact archived release (first published 1 January 2027 UTC).
- **All-versions concept DOI:** [10.5281/zenodo.25887477](https://doi.org/10.5281/zenodo.25887477) identifies the evolving archive series, not a substitute for the version DOI in reproducible research.
- [CITATION.cff](https://github.com/wauprianto/SurveyReplay/blob/main/CITATION.cff) provides machine-readable citation metadata. [Archive verification evidence](https://github.com/wauprianto/SurveyReplay/blob/main/docs/expansion/zenodo-1.5.1-publication.md) records DataCite registration and the source checksum.

The Zenodo archive contains source and synthetic examples, not actual respondents' records. A DOI identifies an archived artifact; it does not certify methodology or research outcomes. The DOI for 1.5.1 identifies its immutable tag, not later documentation or R SDK changes on main. Published PyPI descriptions and release archives cannot be overwritten. These later main documentation and R SDK source changes do not change the released 1.5.1 artifacts.

## Documentation and project

[Core API contract](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/api-contract.md) · [Changelog](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/CHANGELOG.md) · [Security](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/SECURITY.md) · [Ecosystem roadmap](https://github.com/wauprianto/SurveyReplay/blob/main/docs/ecosystem-roadmap.md) · [Issues](https://github.com/wauprianto/SurveyReplay/issues)

Maintained by Prianto Sanema Wau. MIT-licensed independent community project, not affiliated with KoboToolbox or ODK. Contributions of synthetic reproducible cases and documentation improvements are welcome. [Sponsor development](https://github.com/sponsors/wauprianto).
