# JOSS readiness dossier — outline only, not a submission

**Decision: NO-GO for submission now.** Python core and Research Capsule 1.5.1 are on PyPI and GitHub; the [Zenodo archive and DOI](zenodo-1.5.1-publication.md) are verified. The RC1 manuscript remains a historical draft citing 1.1.1; revise only after research evidence and author review. The new methods remain experimental; the first repository commit is dated 2026-12-31. A documented public history of substantial development and external engagement is not yet established.
See the local [candidate manuscript](joss-paper-1.5.0rc1.md) and [bibliography](joss-paper-1.5.0rc1.bib). This is a planning outline, not a DOI, and not
an acceptance promise. Review the current [submission guide](https://joss.readthedocs.io/en/latest/submitting.html),
[paper format](https://joss.readthedocs.io/en/latest/paper.html), and
[review criteria](https://joss.readthedocs.io/en/latest/review_criteria.html)
again at submission.

The current paper format requests a concise article (750–1750 words) with
summary, need, field comparison, design choices, research impact evidence,
AI use disclosure, acknowledgements and references. A recent public project
must establish a credible history of open development, more than six months of
actual iterative public development, including releases and public review activity.
Current JOSS pre-review criteria also require demonstrated research use, at least
in the developers own research; synthetic engineering fixtures alone do not meet that gate. Solo-maintainer
projects need evidence of community engagement, external use, or collaborative
input. An accelerated one-month development plan is not a substitute for this
evidence. Do not fabricate adoption, collaborators, authors, affiliations,
ORCID, funding or publications.

## Working title

SurveyReplay: retrospective comparison of questionnaire versions on fixed
historical survey records

## Planned sections

- **Summary:** Compare two questionnaire definitions and evaluate descriptive
  shifts attributable to distinct eligibility/validation rules while holding
  historical records fixed.
- **Statement of need:** Researchers and survey teams reviewing instrument changes
  need transparent comparability checks. Distinguish change in question logic
  or eligible records from a change in population, interviewer behavior, or
  unobserved counterfactual answers.
- **State of the field:** Build a verified related-work matrix against the
  XLSForm specification, ODK Central and KoboToolbox official references,
  and survey methodology software. Establish, with citations and actual
  comparative tests, why a separate retrospective replay tool is necessary.
  Do not claim that alternatives lack capabilities before checking their docs.
- **Software design:** A single bounded parser and exact-rational descriptive
  engine, version-specific dependency graphs, explicit missing outcomes, risk
  flags and aggregate reports. CLI and local Studio share the engine. Evaluate
  explicit trade-offs: inspectability versus subset support, precision versus
  interoperable JSON, and raw-data privacy versus group-level disclosures.
- **Research impact statement:** The local synthetic reproducibility dossier
  in `research/` demonstrates weighting, prescribed missing-data bounds,
  stale answer exclusion, and blocked semantic comparisons. The separate 1.1 research example checks limited explicit-design mean/variance, post-stratification and an aggregate timeline. These are validation
  fixtures, not proof of scientific novelty or real-world adoption. Collect
  independent domain review, documented real-use cases with permission,
  competing-method comparisons, benchmark design and authentic community feedback.
- **AI use disclosure:** AI assistance was used to prepare this local validation
  code and outline. The owner must document actual tools/models/versions
  and where used across software, documentation and manuscript, independently
  check all scientific claims and code, and approve the final disclosure.
- **Acknowledgements:** Confirm funding and conflicts with all actual authors.
  Do not infer sponsorship, grants, or affiliations.
- **References:** Add verified scholarly and software citations, with complete
  bibliographic information, actual version identifiers, and final archived DOI
  if issued by an approved archival deposit.

## Submission gates

1. Reviewed Stable Python release and exact tagged archive, supported
   platform matrix, independent reference checks, security limitations
   documented, unresolved optional dependency risk explicitly reviewed.
2. Evidence of sufficient public history, contribution pathways, responses
   to real user feedback and public domain expert review; not just fast
   version changes. Evidence of scientific research contribution beyond a
   one-off demo.
3. Reviewable reproducibility artifact with fixtures, scripts, expected
   results, dependencies and checksums; documented CLI and local Studio workflow.
4. Real data permission and ethics/privacy plan if used. Synthetic cases alone
   make no causal, general-population, design-based confidence interval or
   live XPath/connector parity claims.
5. Author-controlled archival metadata, approved authors/affiliations, full
   COI/funding and AI disclosure, genuine references and a fresh scope check.
6. Separate owner approval before any Zenodo deposit or JOSS submission.
