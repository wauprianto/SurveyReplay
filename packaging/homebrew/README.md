# Homebrew for SurveyReplay

Install the stable 1.5.0 CLI and Research Capsule from the [project-maintained tap](https://github.com/wauprianto/homebrew-surveyreplay#install). The [tap tests](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53274182774) passed on Linux and macOS. The exact [public formula commit](https://github.com/wauprianto/homebrew-surveyreplay/commit/fc29d809ace83a3d218d56bf3058b235b641ac72) installed the verified PyPI 1.5.0 sdist SHA-256 `e8167b4ac59aa0f13acf4d90269884e31eebb0d035515ed4adedec4a6f94f6b8`. Native Ubuntu 24.04 x86_64 and macOS 15 ARM64 source install, CLI and deterministic capsule tests, strict online audit, style and livecheck passed. The local files below remain historical 1.1.1/1.0.0 preparation; the current formula is maintained at the linked tap. No Homebrew Core or bottles.

**Bahasa Indonesia.** Panduan instalasi CLI inti tersedia di [tap proyek](https://github.com/wauprianto/homebrew-surveyreplay#install). Studio dan PDF tetap opsional melalui Python.

## Preparation history

**Original 1.1.1 local tap candidate:**
[Formula](stable-1.1.1/Formula/surveyreplay.rb),
[locked sources](stable-1.1.1/sources.lock.json) and
[validation evidence](stable-1.1.1/README.md). It packages the Stable CLI
core only; Studio and PDF dependencies are intentionally excluded. This is
not a submitted or published tap, bottle, or official Homebrew formula.
The previous blocked draft and 1.0.0 rehearsal below are retained as
historical evidence, not future setup instructions.

## Historical draft (not installable)

`surveyreplay.rb.draft` is intentionally not a formula Homebrew can install.
The project is a Beta candidate, so this does not invent the future stable
source URL or checksum. Existing PyPI release stays unchanged. A real stable
release, verified PyPI sdist and separate owner approval are prerequisites.

The formula packages **Python CLI core** only, using a Homebrew-managed
Python runtime and private virtualenv. Optional PDF/Studio are excluded due
to the larger dependency surface and open Pillow advisory. No tap, public
formula PR, bottle, submission, or publication has been created.

## Future maintainer checklist

1. Confirm a stable SurveyReplay tag and PyPI version; independently download
   the exact sdist and compare computed SHA-256 with the registry and signed
   publishing provenance. Fill only actual URL and SHA-256 in the draft.
2. Check supported Python version and compatible Homebrew interpreter for
   that release. Re-resolve/verify the stable runtime dependency graph.
3. Set up the completed formula in an approved, local test tap. Rename
   `surveyreplay.rb.draft` to `Formula/surveyreplay.rb` in that separate tap.
   Replace placeholders with exact stable values, generate resource blocks
   using `brew update-python-resources` for that formula, and independently
   verify every dependency source distribution's checksum. Git/PyPI URLs
   and all resource hashes must be real; never leave a placeholder.
4. Remove the deliberate `odie` guard only after resources/source are reviewed.
   Use `virtualenv_install_with_resources` so runtime installation does not
   perform uncontrolled pip dependency discovery. Re-review build requirements
   for PEP 517 and native compilation requirements.
5. On clean compatible macOS (Intel and Apple Silicon where available), run
   `brew audit --strict`, source install, `brew test`, and uninstall/reinstall.
   Also test Linux where supported. Ensure no auto-download on ordinary CLI
   run, no secret or private data, correct version, expected synthetic JSON
   45%→50%, input/output behavior, and license attribution.
6. Audit complete dependencies and verify source/bottle checksums. Publishing
   a tap or proposing Homebrew core requires explicit approval and adherence
   to current upstream acceptance policies. Never promise Homebrew inclusion.

Official Homebrew guidance:
[Language-Specific Formulae](https://docs.brew.sh/Language-Specific-Formulae),
[Formula Cookbook](https://docs.brew.sh/Formula-Cookbook),
[brew(1)](https://docs.brew.sh/Manpage).

**Local validation limitation:** Ruby and Homebrew execution are not assumed
available in the development environment; this draft is not a completed
Homebrew install or an accepted external formula.

**ID:** Template Homebrew CLI core dibuat secara lokal. Isi URL dan SHA-256
dari rilis stable yang benar-benar terverifikasi, lengkapi semua resource dan
uji macOS/Linux sebelum pengajuan. Tidak ada publikasi atau instalasi saat ini.

## 1.0.0 published-source rehearsal (2027-01-02)

Separate local `rehearsal/Formula/surveyreplay.rb` is a **source-verified
1.0.0 rehearsal**, not an approved public tap or a latest release formula.
The blocked `surveyreplay.rb.draft` above remains the future submission
gate, pending 1.1.1 release and exact public artifact verification.

- Actual PyPI 1.0.0 sdist (fresh independently downloaded, SHA-256
  `6f8be0b92d19d4d83bdc97353d20c3508daf2dbd69ea5b2f669b52e0630f7b7e`)
  equals the previously verified published source bytes.
- `rehearsal/sources.lock.json` and the Ruby recipe match the actual
  source URL/hash and the five recursive core runtime sdists
  (openpyxl 3.1.5, et-xmlfile 2.0.0, defusedxml 0.7.1, Jinja2 3.1.6,
  MarkupSafe 3.0.4). All six sdists were independently downloaded and
  SHA-256 checked; four pure Python build-tool wheels (packaging 26.4,
  setuptools 84.2.1, wheel 0.48.0, flit-core 3.12.0) also verified.
- Actual PEP 517 backends inspected: legacy setuptools, setuptools>=77
  plus wheel, and flit_core<4. The formula uses the documented
  virtualenv_create/pip_install/pip_install_and_link methods with build
  isolation disabled and PIP_NO_INDEX=1, pinned build tools first so
  implicit backend downloads are avoided, and no PDF/Studio extras.
- Official Homebrew formula API confirmed python@3.12 3.12.16 available,
  not deprecated/disabled, for this rehearsal. Recheck the preferred
  Homebrew Python minor for future submission. The helper API is
  implementation-dependent and actual Brew tests remain essential.
  [Language-Specific Formulae](https://docs.brew.sh/Language-Specific-Formulae),
  [Virtualenv helper](https://docs.brew.sh/rubydoc/Language/Python/Virtualenv.html).
- **Actual native CPython 3.12 rehearsal passed**: fresh venv built
  SurveyReplay and all five runtime resources from verified local
  sdists, installed four build-tool wheels, no dependency discovery,
  pip check clean, CLI version 1.0.0, exact synthetic JSON 45%→50%, Pillow
  absent. The script verifies every pinned URL/hash and rejects hidden
  placeholders; it may be rerun with already downloaded archives:

```bash
python3 packaging/homebrew/rehearsal/rehearse.py --archives /path/to/verified-downloads
# Or omit --archives to fetch only the locked official public objects.
```

**Not tested as a Homebrew formula:** Ruby and Brew are absent in this local
environment. Native Python source rehearsal does not prove the Homebrew helper
implementation, formula syntax under Ruby, source compiler behavior on macOS,
install/uninstall/reinstall, bottles, audit or acceptance. No tap created or
published. Test rubric: isolated local tap on macOS Intel/Apple Silicon and
Linux, `ruby -c`, actual `brew install` / `brew audit --strict` /
`brew test` only after separate approval. Re-resolve dependencies and source
from the actual 1.1.1 stable artifact, refresh security audit and verify
license/provenance; do not promote 1.0.0 rehearsal automatically.
