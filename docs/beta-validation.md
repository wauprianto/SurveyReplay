# 0.2.0b1 Beta candidate validation — 2027-01-01

Scope: local isolated checkout of commit 974ed38ea2af8b98a24412df1e26dd79aeed62b6;
published Alpha unchanged. Candidate only, not a deployed or released Beta.
No real survey responses, live Kobo/ODK calls or external service changes.

## Reproduced integrity defects and changed behavior

- Alpha returned 100.0 for an exact rational strictly below 100. Beta candidate
  refuses fractional outputs rounded to an integer, and aggregate magnitudes
  outside the interoperable safe range. Ordinary fractional presentation still
  rounds to finite JSON numbers; not arbitrary precision JSON.
- Alpha discarded explicit all-empty rectangular CSV records. Candidate
  preserves such records in denominators and flow; physical blank separator lines
  are ignored. XLSX all-empty layout rows remain ambiguous; preserve a row key.
- Forged optional worksheet dimensions could skip form settings/choice
  sheets; candidate uses actual row content, never the dimension for absence.
- Normalized JSON top-level keys are now used consistently; multi-select choice
  codes with whitespace are rejected instead of silently unmatchable.

## Validation

- Local 60 test methods passed, including 80 deterministic generated datasets
  with exact independent Fraction weighted references, missing/invalid outcomes,
  denominator and flow conservation, and proportion bounds.
- Strict Twine wheel/sdist, 18 package source files matched, clean independent
  installs with no broken requirements, CLI example and independent replay:
  unit 45% to 50%, weighted 46.4286% to 50%.
- Ruff and actionlint v1.7.7 passed. Actual hosted CI/CodeQL is pending separate
  branch push approval. Exact future tag guard is local; remote environments
  still closed for this version.
- Synthetic benchmark `python tools/benchmark_beta.py`: 20,000 records,
  166,685 input bytes; valid eligible 20,000→14,000; exact weighted results
  4167/125%→3001/90% (33.336→33.34444444444444). On this run, 13.634 s and
  6.189 MiB traced Python allocations with tracemalloc enabled. Not process RSS,
  not a throughput promise or representative of maximum-complexity forms.
- Actual loopback HTTP: multipart synthetic CSV/form upload JSON HTTP 200 with
  66.66666666666667%→50%; HTML/PDF attachment export HTTP 200 and untrusted
  cross-origin HTTP 403. No real data.
- Actual Chromium browser smoke tool added, but system browser executable
  was absent and Playwright's official download was HTTP 403 in this environment.
  Browser layout/keyboard/download interaction not certified; test on a
  supported local browser and physical phones with accessibility tools.
- Actual resolved dependency scan: core 5 dependencies / zero known advisories;
  optional Studio 23 dependencies / one existing moderate Pillow 13.0.0
  advisory CVE-2026-137940, GHSA-rr9w-vmjp-9cg9. Official advisory still lists
  no patched version. Scoped exception remains visible (not a fix).
  Core/HTML avoids optional dependency. See SECURITY.md.

## Decision

GO local Beta candidate for review. NO-GO publication as Beta until fresh
cross-platform CI/CodeQL, browser/accessibility checks, documented safe-use
limitations review (including Pillow) and separately approved exact-tag
release gates. No claim of full XPath or survey inference parity; no causal
claims, real-data disclosure guarantees, design-based confidence intervals,
or live connector certification. Subgroup suppression is not anonymization.
See [ecosystem expansion drafts](expansion/README.md) for stable-only work.
