---
title: "SurveyReplay: Retrospective comparison of questionnaire versions on fixed historical survey records"
tags:
  - survey methodology
  - reproducibility
  - XLSForm
  - Python
bibliography: joss-paper-1.5.0rc1.bib
---

> **LOCAL WORKING DRAFT — NOT A JOSS SUBMISSION.** This is a manuscript
> scaffold for the proposed 1.5.0 research-integration candidate. The
> corresponding author, complete authorship, affiliations, ORCID (if any),
> date, funding, conflicts, AI disclosure and actual research-use evidence
> require owner verification. The archived software cited below is
> SurveyReplay **1.1.1**, not a published 1.5.0 or a JOSS paper. Candidate capsule reference results were checked locally by the
> generation/verification regression tests; this is engineering validation,
> not demonstrated field research use or peer review. Do not include this warning in a future submitted
> article without resolving the outstanding requirements.

# Summary

Survey questionnaires evolve during pilots and data collection. A change
to an eligibility criterion, skip rule, response code or question
definition can affect a reported indicator even if the collected responses
have not changed. SurveyReplay is offline-first software for investigating
this situation retrospectively. Given two questionnaire definitions and a
fixed set of historical records, it compares supported form logic, classifies
record eligibility, evaluates valid and missing answers, and reports changes
in descriptive indicators and denominators. Reports identify unsupported or
noncomparable inputs rather than silently interpreting them. A separate
research-integration candidate packages synthetic examples and independent
reference calculations for reproducibility. The archived Stable Python core
is version 1.1.1 [@surveyreplay2027].

# Statement of need

An instrument revision and a change in the observed population are distinct
events, but a numerical comparison of survey indicators can conflate them.
For example, an increased minimum age changes who is eligible to answer a
question. A higher indicator proportion does not necessarily indicate an
improvement in the population. Conversely, widening eligibility does not
make uncollected answers available. Researchers, questionnaire designers and
survey quality-assurance teams need a traceable account of which records
and weights contribute to a calculation under stated instrument versions.

For eligible records with valid binary outcomes, the descriptive estimate is
the weighted positive sum divided by the valid weight denominator, expressed
as a percentage. The eligible weight denominator is tracked separately.
Unknown or invalid responses are not silently interpreted as negative
outcomes, and missing-outcome bounds make the effect of incomplete
information explicit. Comparing versions on the same historical records is
a sensitivity analysis, not a causal design or simulation of answers that
would have been given under a different questionnaire.

# State of the field

XLSForm represents electronic questionnaire structures and rule expressions
in a spreadsheet [@xlsform]. ODK Central supports form drafts, published
versions and data export; users can retrieve older definitions and export
records, including repeat tables where present [@odkforms; @odksubmissions].
KoboToolbox likewise supports downloading and editing XLSForms and preparing
forms for downstream analysis [@koboxls; @kobodata]. These systems are
important upstream sources and can validate instruments in their own
execution environments. SurveyReplay does not replace them or claim
compatibility with the complete expression language of their clients.

For design-based statistical analysis, the R survey package supports
multistage, stratified and clustered samples, with linearisation and replicate
weight methods [@lumley2004; @survey2026]. SurveyReplay does not attempt to
supersede that package or replicate its general inference capabilities.
Its intended complementary contribution is the combination of bounded form
comparison, explicit replay of recorded responses, rule-dependent eligibility
flows, indicator comparability diagnostics and a reproducible audit artifact.
This is a design rationale for a separate tool, not proof of novelty or
that no other implementation exists; a systematic comparison of available
alternatives and feedback from survey practitioners remain necessary before
a credible submission.

# Software design

The parser interprets a documented subset of questionnaire rules rather than
executing arbitrary XPath or general-purpose code. This trades language
coverage for inspectability and bounded evaluation. An unsupported expression,
unknown field reference or noncomparable indicator is reported explicitly.
Historical answers hidden in the original instrument cannot automatically
be recovered as valid observations under a revised rule. The implementation
separates observed answers, eligibility decisions, missing or invalid
outcomes and descriptive estimates to preserve those distinctions.

The Python engine uses bounded rational arithmetic for core calculations and
emits structured reports plus human-readable output. The command line and
local Studio share the engine; the independently versioned experimental R
bridge invokes a user-selected local Python environment rather than creating
a second implementation. Advanced methods and the optional Studio/PDF
path have separate validation and security boundaries. The design estimator
is limited to declared sampling weights and a with-replacement ultimate-PSU
approximation under independent strata. It does not provide a general
finite-population correction, confidence interval, or variance after
calibration. A local workflow minimises transfer of confidential records
but cannot guarantee anonymity: metadata, small counts and detailed weights
can still disclose sensitive information.

# Research impact statement

The proposed reproducibility capsule uses deliberately synthetic records,
explicit input forms, exact reference equations and versioned outputs.
Its fixed employment-indicator reference is 45% before and 50% after a
narrowed age-defined sample without weighting, and 325/7% before and 50%
after weighting. A separate synthetic declared-design case has mean 4.5
and variance 2. These are locally checked synthetic validation results, not observations
from an actual labour-force survey. The reference checks also
confirm that unsupported conclusions are withheld, that reports preserve
denominator and eligibility information, and that regeneration of the
capsule archive in the same verified environment produces identical bytes.

These examples are aimed at making a methodology audit independently
inspectable. They do not demonstrate adoption or research impact in the
field. The current research program should obtain documented real research
use, independent domain review and transparent public feedback before a
JOSS submission, without disclosing respondent records. Sustained public
development and demonstrated scholarly contribution must accompany the
engineering evidence. No external users, publications, performance
advantage or general scientific validation are established by this draft.

# AI usage disclosure

Generative AI assistance has been used during development and preparation
of software, tests, documentation and this manuscript draft. The human
author must complete the disclosure of tools and identifiable model versions,
where they were used and the actual scope of assistance; independently
review, edit and validate the material; and confirm their own substantive
design contributions before signing the final statement. This draft does
not assert that this human review has already taken place.

# Acknowledgements

Author confirmation is pending for contributor acknowledgements, funding
and conflicts. No grant, affiliation or sponsor is asserted here.

# References
