# Change log / Riwayat perubahan

## 1.5.1 — Stable connector-integrity patch

- Reject short length-delimited KoboToolbox and ODK exports, malformed or duplicate lengths, conflicting or unsupported transfer encodings, and HTTP parser disagreements, including cross-version parsing errors.
- Preserve the trusted HTTPS, read-only request, size/deadline and no-redirect boundaries; close response and connection on errors without exposing credentials.
- Six offline connector tests use in-memory HTTP parser fixtures and synthetic records, including the exact weighted 5/7 to 3/4 replay. Close-delimited transport and source dataset completeness still require independent export counts; no live service test.
- Preserve report schema 1, statistical algorithms, core API, dependency requirements, and experimental scope. Research capsule verification remains exact-version/environment scoped.
- R SDK 0.4.0 Beta still supports exact published Python 1.1.1 and 1.5.0 only. Homebrew, conda recipe and Zenodo version DOI remain 1.5.0; future ecosystem updates are separate.
- Verify-only release preparation; immutable 1.5.0 artifacts remain unchanged.

## 1.5.0 — Stable core and fixed-synthetic Research Capsule

- Promote the reviewed RC's offline core and fixed-synthetic capsule, preserving report schema 1, APIs, and numerical algorithms.
- Verification is version- and environment-scoped: RC archives must be regenerated using the RC release. Stable and RC numerical results may agree while byte digests differ.
- Keep advanced methods, Studio/PDF and their scoped optional advisory experimental; no R SDK version or compatibility expansion.
- Require pypdf 7.2 or later within major version 7 in the test extra to address CVE-2026-150312; audit that extra separately. No new core runtime dependency.
- Default release workflow remains verify-only; publication requires a separately authorized exact stable tag, protected environment, exact owner SHA, and verified TestPyPI before production.

## 1.5.0rc1 — GitHub research pre-release

- Add bounded deterministic fixed-synthetic research capsules and exact offline verification.
- Strengthen independent methodology validation and add measured synthetic benchmark entry point.
- Document seven ecosystem targets and public 1.1.1 Homebrew tap; draft JOSS manuscript only.
- Established paired APIs, report schema and engine computations unchanged; R 0.3.0 Beta continues to target exact published 1.1.1.
- Registry and archive publication require separate authorization; this candidate is verification-only.

## 1.1.1 — Documentation and distribution metadata

- Release-neutral bilingual README, versioned links, package metadata and Stable/experimental scope.
- Preserve numerical engine, public core API/schema and experimental methods from 1.1.0.
- Separate registry approval remains required.

## 1.1.0 — GitHub innovation release

- Experimental bounded logic validation, multi-version comparisons and explicit normalized child-unit replay.
- Explicit stratified/clustered design estimator and joint-cell poststratification experiments; no general raking or complex nested repeats.
- Local aggregate review snapshots, hash-linked timeline and review exports; not signatures or cloud collaboration.
- Redesigned experimental Studio with synthetic playback, aggregate-only upload analysis and minimized review export.
- R adapter remains Alpha 0.2.0; current Stable 1.0.0 public core contract preserved.

## 0.1.0a1 · 2026-12-31

### English

Initial source preview. Compare XLSForms or JSON, replay supported rules on CSV and XLSX records, calculate weighted estimates by group, and inspect newly eligible or missing responses. Includes bilingual local Studio, Python API, CLI, HTML/PDF/JSON/text reports, download adapters, examples and continuous integration. Review [known limitations](docs/methods.en.md) before research use.

### Bahasa Indonesia

Pratinjau awal kode sumber. Bandingkan XLSForm atau JSON, simulasikan aturan pada data CSV dan XLSX, hitung estimasi berbobot per kelompok, serta periksa responden baru dan jawaban kosong. Tersedia Studio lokal dwibahasa, API Python, CLI, laporan HTML/PDF/JSON/teks, konektor unduhan, contoh, dan pengujian otomatis. Tinjau [batasan metode](docs/methods.id.md) sebelum digunakan untuk penelitian.

## 0.1.0a2 — Integrity and reliability candidate

- Bounded exact rational arithmetic for numeric rules, responses, weights and estimate changes; reject unsafe JSON aggregates.
- Reject duplicate normalized JSON/form/workbook keys, ambiguous CSV delimiters and malformed/irregular response data. Check actual XML cell/row coordinates, budget and conversion precision.
- Withhold differences for mismatched form IDs and add optional whole-breakdown low-cell suppression.
- Harden local Studio request checks, read-only connector timing and dependency/build security validation. Pillow's scoped optional advisory remains open; see SECURITY.md.
- Local alpha candidate; release requires reviewed CI and owner approval.

## 0.1.0a3 — Release pipeline candidate

- Separate manually approved TestPyPI/PyPI Trusted Publishing preparation from source releases. Verify-only is the default.
- Validate tag, commit, build contents, installation and SHA-256 manifest before any approved publishing job.
- No new analysis engine functionality or registry publication in this candidate.

## 1.0.0 — Published Stable offline core

- Reject incompatible numeric positive codes for numeric calculated outcomes.
- Reject conflicting choice metadata and unsafe control/Unicode characters before rendering.
- Validate target, weight and group identifiers; preserve schema 1 and ordinary valid replay results.
- Document public core API, compatibility, support scope and release gates. Optional PDF/Studio remain experimental; known Pillow advisory is not fixed.

## 0.2.0rc1 — GitHub pre-release (2027-01-01)

- Preserve displayed fractional estimates near integral boundaries across text/HTML/PDF.
- Validate CSV quoting in all records and reject unsupported field-type suffixes during replay.
- Add cross-format exact-reference and compatibility tests; preserve schema 1.

## 0.2.0b1 — Beta source milestone (not published)

- Preserve explicit all-missing CSV records; do not trust optional workbook sheet dimensions to hide form identity or choice metadata.
- Reject unsafe aggregate magnitudes and exact fractional outputs rounded to integers.
- Normalize top-level form keys consistently and reject whitespace in multi-select codes.
- Add generated exact-reference and boundary regressions.
- Prepare an exact-version release gate; registry publication and environment changes require separate approval.
