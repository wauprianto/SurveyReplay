# SurveyReplay

**Bandingkan kuesioner. Putar ulang jawaban historis. Jelaskan perubahan indikator.**

[**English**](https://github.com/wauprianto/SurveyReplay/blob/main/README.md) · [Panduan](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/guide.id.md) · [Metode](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/methods.id.md) · [Rilis](https://github.com/wauprianto/SurveyReplay/releases) · [Kontribusi](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/CONTRIBUTING.md#bahasa-indonesia)

[![PyPI](https://img.shields.io/pypi/v/surveyreplay)](https://pypi.org/project/surveyreplay/)
[![CI](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-4054bf)](https://pypi.org/project/surveyreplay/)
[![MIT](https://img.shields.io/badge/lisensi-MIT-087962)](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/LICENSE)
[![DOI: 10.5281/zenodo.25901873](https://zenodo.org/badge/DOI/10.5281/zenodo.25901873.svg)](https://doi.org/10.5281/zenodo.25901873)

SurveyReplay adalah toolkit Python offline-first untuk mengukur dampak revisi XLSForm terhadap indikator menggunakan **data historis yang sama**. Peneliti dapat membedakan perubahan aturan kelayakan dan kuesioner dari perubahan jawaban serta mereproduksi pemeriksaan.

![Contoh survei sintetis: 450 dari 1.000 menjadi 400 dari 800, naik 5 poin persentase.](https://raw.githubusercontent.com/wauprianto/SurveyReplay/v1.5.1/docs/replay.svg)

Dalam contoh sintetis ketenagakerjaan pemuda, batas usia naik dari 15 menjadi 18 tahun. Jumlah responden yang memenuhi syarat turun dari 1.000 ke 800, sementara proporsi meningkat dari **45% ke 50% (+5 poin persentase)** tanpa mengubah jawaban yang tercatat. Ini adalah analisis sensitivitas retrospektif, bukan bukti sebab-akibat atau prediksi.

## Instalasi

Gunakan Python 3.11 ke atas dalam lingkungan virtual. Core luring tidak membutuhkan server, akun, atau internet saat berjalan.

Kode dan dokumentasi paket ini menjelaskan **1.5.1**, patch integritas konektor untuk core Stable dan Kapsul Penelitian. [Rilis 1.5.1](https://pypi.org/project/surveyreplay/1.5.1/) telah terbit; [rilis 1.5.0](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0) tetap utuh.

**macOS / Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install surveyreplay==1.5.1
surveyreplay demo --lang id
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install surveyreplay==1.5.1
.\.venv\Scripts\python.exe -m surveyreplay demo --lang id
```

Sesuaikan interpreter yang tersedia. Cek versi di [PyPI](https://pypi.org/project/surveyreplay/#history). Untuk instalasi dari kode sumber, pilih arsip rilis GitHub [v1.5.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.1), ekstrak, lalu jalankan `python -m pip install .` pada folder hasil ekstraksi.

Untuk CLI inti di macOS atau Linux, ikuti [panduan tap Homebrew proyek](https://github.com/wauprianto/homebrew-surveyreplay#install). Tap pihak ketiga ini memasang CLI 1.5.1 dan Kapsul Penelitian tanpa Studio dan PDF; bukan Homebrew Core. Jalankan `surveyreplay demo --format json` untuk memeriksa hasilnya.

## Kapsul penelitian (1.5.1)

Reproduksi studi fiktif tetap secara luring dengan acuan eksak independen, masukan sintetis, HTML dwibahasa, JSON dan manifest checksum dalam ZIP deterministik berbatas ukuran. Tidak menerima data responden nyata. Verifikasi membuat ulang byte secara eksak tanpa mengekstrak arsip asing.

```sh
surveyreplay research-bundle -o out/research.zip
surveyreplay research-verify out/research.zip
```

Gunakan versi dan lingkungan Python/dependensi yang sama untuk verifikasi kapsul historis: 1.5.1 sengaja menolak kapsul 1.5.0 dan 1.5.0rc1 meskipun hasil ilmiah sama. Gunakan [rilis 1.5.0 yang sesuai](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0) untuk arsip 1.5.0. Gunakan [pre-release RC](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0rc1) untuk arsip RC. Lihat [panduan kapsul](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/research-capsule.md) dan [checklist tujuh target](https://github.com/wauprianto/SurveyReplay/blob/main/docs/research-1.5-status.md). Homebrew menyediakan 1.5.1. [SDK R 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) mendukung rilis Python 1.5.0 dan 1.1.1 yang tepat. Kandidat sumber 0.4.1 Beta yang berversi terpisah menambahkan 1.5.1; SDK R tersebut belum dirilis. Pengajuan conda-forge masih menggunakan 1.1.1; resep conda lokal terpisah menargetkan sumber rilis 1.5.0.

## Mulai cepat

```sh
surveyreplay demo --lang id
surveyreplay examples local/example
surveyreplay diff local/example/before.xlsx local/example/after.xlsx --lang id
surveyreplay run local/example/before.xlsx local/example/after.xlsx local/example/responses.csv --target working --positive yes --lang id --format html -o out/replay.html
```

Hasil contoh tanpa bobot: **45% → 50% (+5 poin)**. Dengan bobot sintetis: **46,43% → 50% (+3,57 poin)**. Gunakan nama baru saat mengekspor agar berkas lama terlindungi.

### API Python

```python
from surveyreplay import audit
from surveyreplay.reports import render

laporan = audit(
    "local/example/before.xlsx", "local/example/after.xlsx",
    "local/example/responses.csv", target="working", positive="yes",
)
assert laporan["result"]["flow"]["left"] == 200
assert laporan["result"]["delta"] == 5
print(render(laporan, "text", "id").decode())
```

## Kemampuan dan tingkat kematangan

| Kemampuan | Cakupan |
| --- | --- |
| Perbandingan formulir Stable | Tipe, label dwibahasa, pilihan, grup, urutan, aturan tampil, validasi, isian wajib dan kalkulasi yang didukung |
| Replay historis Stable | Tiga status kelayakan, grup bertingkat non-repeat, pilihan ganda, perubahan penyebut, jawaban kosong/tidak valid |
| Estimasi deskriptif Stable | Rata-rata dan proporsi berbobot, rincian kelompok opsional dan batas proporsi akibat jawaban kosong |
| Kapsul penelitian sintetis Stable | Pembuatan ZIP deterministik khusus versi dan verifikasi regenerasi luring; bukan validator arsip umum atau data nyata |
| Antarmuka Stable | API Python, CLI, teks, JSON schema 1 dan HTML offline |
| Metodologi eksperimental | Validasi logika, 3–8 versi berurutan, unit anak eksplisit ternormalisasi; bukan XPath/repeat bertingkat penuh |
| Desain survei eksperimental | Estimator stratifikasi/klaster dengan asumsi ultimate PSU with-replacement dan poststratifikasi sel gabungan; bukan FPC, raking umum atau varians pascakalibrasi |
| Review eksperimental | Snapshot agregat, timeline hash lokal dan laporan berbagian; bukan kolaborasi terautentikasi |
| Studio / PDF eksperimental | UI lokal dwibahasa, tema terang/gelap, replay individu sintetis, hasil unggahan agregat saja |
| SDK R | [surveyreplayr 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) tersedia di GitHub. Dukungan Python 1.5.0 dan 1.1.1 telah diuji di Linux, Windows, dan macOS. Python 1.5.1 tidak ada dalam daftar versi yang didukung rilis R ini. Kandidat sumber 0.4.1 Beta menambahkan dukungan tepat 1.5.1. SDK R belum terbit di CRAN. |

Core menerima formulir XLSForm/XLSX atau JSON dan data historis CSV/TSV UTF-8 atau XLSX. Konektor baca-saja KoboToolbox dan ODK Central opsional membutuhkan akses layanan yang diizinkan. Kompatibilitas live belum diklaim.

## Studio dan analisis lanjutan eksperimental

Instal Studio atau PDF jika diperlukan. Dependensi opsional ReportLab/Pillow memiliki advisory terbuka; lihat [panduan keamanan](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/SECURITY.md). Core offline/HTML tidak menggunakan Pillow.

```sh
python -m pip install "surveyreplay[studio]==1.5.1"
surveyreplay studio
```

Buka [Bahasa Indonesia](http://127.0.0.1:8765/?lang=id) atau [English](http://127.0.0.1:8765/?lang=en) dari perangkat lokal tepercaya. Hentikan dengan Ctrl+C, jangan buka server ke jaringan publik. Replay individu hanya tersedia pada contoh sintetis. Studi unggahan hanya menghasilkan analisis agregat.

Gunakan `surveyreplay --help` untuk perintah lanjutan. Pelajari asumsi, format masukan dan keluaran:
- [Validasi logika, multi-versi, dan repeat ternormalisasi](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/methodology.md)
- [Desain survei eksplisit dan poststratifikasi](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/design-analysis.md)
- [Paket review lokal dan timeline](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/review.md)
- [Pengujian luring KoboToolbox dan ODK dengan estimasi berbobot](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/connector-replay.md)
- [Penggunaan dan validasi inovasi](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/innovation-validation.md)

## Batasan ilmiah dan keamanan data

Hanya aturan terdokumentasi yang didukung. Ekspresi tak didukung pada jalur indikator menghentikan replay. Perubahan makna indikator dapat menahan selisih hingga ditinjau. Responden baru mungkin tidak memiliki jawaban historis. Repeat perlu data ternormalisasi eksplisit, bukan interpreter XLSForm bertingkat penuh.

Pemrosesan berlangsung di perangkat sendiri kecuali unduhan konektor eksplisit. Metadata, label kelompok, hash dan jumlah kecil dapat membuka informasi. Supresi bukan anonimisasi. Keluaran bobot per unit dari poststratifikasi bersifat privat. Gunakan data berizin, hilangkan pengenal yang tidak diperlukan dan tinjau risiko pengungkapan sebelum berbagi.

[Rilis GitHub 1.1.0](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.0) memiliki validasi contoh sintetis independen, matriks CI, Chromium desktop/mobile viewport dan bridge R. Ini bukan validasi konektor live, perangkat fisik, seluruh aksesibilitas, atau seluruh metode survei.

## Sitasi penelitian dan distribusi

| Kanal | Status |
| --- | --- |
| [PyPI 1.5.1](https://pypi.org/project/surveyreplay/1.5.1/) | Core Stable dan Kapsul Penelitian telah terbit; [TestPyPI](https://test.pypi.org/project/surveyreplay/1.5.1/) juga terverifikasi |
| [GitHub v1.5.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.1) | Sumber versi tetap dan artefak rilis |
| [PyPI 1.5.0](https://pypi.org/project/surveyreplay/1.5.0/) | Core Stable dan Kapsul Penelitian telah terbit; [verifikasi TestPyPI](https://github.com/wauprianto/SurveyReplay/actions/runs/53266792498) dan [produksi](https://github.com/wauprianto/SurveyReplay/actions/runs/53270736030) lulus |
| [GitHub v1.5.0](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.5.0) | Sumber versi tetap dan artefak rilis terverifikasi |
| [PyPI 1.1.1](https://pypi.org/project/surveyreplay/1.1.1/) | Core Python Stable |
| [GitHub v1.1.1](https://github.com/wauprianto/SurveyReplay/releases/tag/v1.1.1) | Rilis sumber versi tetap |
| [Zenodo 1.5.1](https://zenodo.org/records/25901873) | Arsip kode sumber tepat, lisensi MIT; [bukti verifikasi](https://github.com/wauprianto/SurveyReplay/blob/main/docs/expansion/zenodo-1.5.1-publication.md) |
| [Zenodo 1.5.0](https://zenodo.org/records/25892851) | Arsip kode sumber tepat, lisensi MIT; [bukti verifikasi](https://github.com/wauprianto/SurveyReplay/blob/main/docs/expansion/zenodo-1.5.0-publication.md) |
| [Zenodo 1.1.1](https://zenodo.org/records/25887478) | Arsip kode sumber publik, lisensi MIT |
| [Homebrew](https://github.com/wauprianto/homebrew-surveyreplay) | Tap proyek untuk CLI inti dan Kapsul Penelitian 1.5.1. [CI Linux dan macOS](https://github.com/wauprianto/homebrew-surveyreplay/actions/runs/53319604428) lulus. |
| [SDK R 0.4.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.4.0-beta) | [Panduan instalasi](https://github.com/wauprianto/SurveyReplay/blob/main/packages/r/README.md) dan verifikasi arsip. Siapkan Python secara terpisah untuk analisis. |
| [SDK R 0.3.0 Beta](https://github.com/wauprianto/SurveyReplay/releases/tag/v-r-0.3.0-beta) | Unduh arsip R dari GitHub. Fungsi analisis memerlukan Python yang dikonfigurasi terpisah. |
| [conda-forge PR #36480](https://github.com/conda-forge/staged-recipes/pull/36480) | [Build Linux, macOS, dan Windows](https://github.com/conda-forge/staged-recipes/pull/36480/checks) lulus untuk 1.1.1. [Uji paket 1.5.0](https://github.com/wauprianto/SurveyReplay/tree/main/docs/expansion/conda-stable-1.5.0) dilakukan terpisah. Paket masih menunggu peninjauan kanal. |

Jika menggunakan SurveyReplay dalam penelitian, sitasi **versi yang digunakan**:

> Wau, P. S. (2027). *SurveyReplay: Survey Auditing and Reproducibility Toolkit* (Versi 1.5.1) [Perangkat lunak komputer]. Zenodo. https://doi.org/10.5281/zenodo.25901873

- **DOI versi 1.5.1:** [10.5281/zenodo.25901873](https://doi.org/10.5281/zenodo.25901873), menunjuk arsip rilis yang tepat (2 Januari 2027 UTC).
- **DOI versi 1.5.0:** [10.5281/zenodo.25892851](https://doi.org/10.5281/zenodo.25892851), menunjuk arsip rilis yang tepat (2 Januari 2027 UTC).
- **DOI versi 1.1.1:** [10.5281/zenodo.25887478](https://doi.org/10.5281/zenodo.25887478), menunjuk arsip rilis yang tepat (tanggal publikasi pertama: 1 Januari 2027 UTC).
- **DOI seluruh versi:** [10.5281/zenodo.25887477](https://doi.org/10.5281/zenodo.25887477), menunjuk seri arsip yang dapat bertambah dan bukan pengganti DOI versi dalam penelitian reproducible.
- [CITATION.cff](https://github.com/wauprianto/SurveyReplay/blob/main/CITATION.cff) menyediakan metadata sitasi yang dapat dibaca mesin. [Bukti verifikasi arsip](https://github.com/wauprianto/SurveyReplay/blob/main/docs/expansion/zenodo-1.5.1-publication.md) mencatat DOI terdaftar di DataCite dan checksum sumber.

Arsip Zenodo memuat kode dan contoh sintetis, bukan data responden asli. DOI mengidentifikasi artefak yang diarsipkan; bukan sertifikasi metode atau hasil penelitian. DOI 1.5.1 hanya menunjuk tag rilis tetap, bukan pembaruan dokumentasi atau SDK R berikutnya pada main. Deskripsi PyPI dan arsip rilis yang telah terbit tidak bisa ditimpa; perubahan dokumentasi dan SDK R pada main tidak mengubah artefak 1.5.1 yang sudah dirilis.

## Dokumentasi dan proyek

[Kontrak API core](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/docs/api-contract.md) · [Riwayat perubahan](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/CHANGELOG.md) · [Keamanan](https://github.com/wauprianto/SurveyReplay/blob/v1.5.1/SECURITY.md) · [Roadmap ekosistem](https://github.com/wauprianto/SurveyReplay/blob/main/docs/ecosystem-roadmap.md) · [Isu](https://github.com/wauprianto/SurveyReplay/issues)

Dikelola oleh Prianto Sanema Wau. Proyek komunitas independen berlisensi MIT tanpa afiliasi dengan KoboToolbox atau ODK. Kontribusi contoh sintetis reproducible dan dokumentasi disambut baik. [Dukung pengembangan](https://github.com/sponsors/wauprianto).
