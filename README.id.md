# SurveyReplay

[**English**](README.md) · [Panduan](docs/guide.id.md) · [Metode](docs/methods.id.md) · [Kontribusi](CONTRIBUTING.md#bahasa-indonesia) · [Sponsor](https://github.com/sponsors/wauprianto)

[![Verifikasi SurveyReplay](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/SurveyReplay/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-4054bf)
![Stable core 1.0.0](https://img.shields.io/badge/stable_core-1.0.0-087962)
![Kandidat inovasi lokal](https://img.shields.io/badge/kandidat_lokal-1.1.0-6754dc)
[![MIT](https://img.shields.io/badge/lisensi-MIT-087962)](LICENSE)

**Seberapa besar hasil survei bisa berubah ketika hanya aturan kuesionernya yang diubah?**
SurveyReplay membandingkan dua XLSForm, lalu menerapkan kedua versi aturan pada data historis yang sama. Periksa siapa yang masuk atau keluar dari perhitungan, berapa jawaban yang kosong, dan bagaimana proporsi atau rata-rata berubah.

![Simulasi dengan 1.000 baris yang sama. Batas usia naik dari 15 menjadi 18 tahun. Proporsi berubah dari 450 per 1.000 menjadi 400 per 800, naik 5 poin persentase.](docs/replay.svg)

Dalam contoh sintetis ini, 200 responden keluar dari cakupan. Sebanyak 50 di antaranya menjawab ya. Proporsi naik walaupun jawaban yang tercatat tetap sama. Gunakan pemeriksaan ini **sebelum survei periode berikutnya** atau saat menemukan perubahan tajam pada data antarperiode.

## Coba di komputer sendiri

Gunakan **Python 3.11 atau lebih baru** dan Git. Perintah berikut membuat lingkungan Python terpisah. Alternatifnya, [unduh ZIP kode sumber](https://github.com/wauprianto/SurveyReplay/archive/refs/heads/main.zip), ekstrak, lalu buka terminal di folder proyek dan mulai dari perintah ketiga.

```sh
git clone https://github.com/wauprianto/SurveyReplay.git
cd SurveyReplay
python -m venv .venv
```

Di **Windows PowerShell**, jika Python 3.12 tersedia melalui launcher, perintah ketiga juga bisa ditulis `py -3.12 -m venv .venv`.

```powershell
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m surveyreplay demo
```

Di **macOS atau Linux**, ganti `python` dengan `python3` saat membuat lingkungan jika diperlukan.

```sh
source .venv/bin/activate
python -m pip install .
surveyreplay demo
```

PDF/Studio opsional masih eksperimental dan memiliki **advisory Pillow terbuka**, lihat [SECURITY.md](SECURITY.md). Fitur ini dipertahankan, tetapi bukan bagian cakupan Stable core. Instal dengan pilihan eksplisit, misalnya `python -m pip install ".[studio]"`, lalu `surveyreplay studio` hanya pada perangkat lokal tepercaya. Perintah `pip install surveyreplay==1.0.0` memasang Stable core yang telah diterbitkan. Kandidat 1.1.0 belum tersedia di PyPI.

Buka [Studio Bahasa Indonesia](http://127.0.0.1:8765/?lang=id) atau [English](http://127.0.0.1:8765/?lang=en). Geser batas usia, aktifkan bobot, bandingkan wilayah, kemudian unduh berkas contoh. Tekan Ctrl+C di terminal untuk menghentikan server. Studio berjalan di perangkat sendiri tanpa akun.

## Jalankan audit

Perintah berikut memakai lingkungan Python yang aktif. Di Windows, ganti `surveyreplay` dengan `.\.venv\Scripts\surveyreplay.exe`. Untuk CLI dan Python saja, cukup gunakan `python -m pip install .`. Pilih `".[pdf]"` untuk menambahkan PDF tanpa memasang Studio.

```sh
surveyreplay demo --lang id
surveyreplay examples local/example
surveyreplay diff local/example/before.xlsx local/example/after.xlsx --lang id
surveyreplay run local/example/before.xlsx local/example/after.xlsx local/example/responses.csv --target working --positive yes --lang id --format html -o out/replay.html
surveyreplay demo --weighted --areas --lang id --format pdf -o out/berbobot.pdf
```

Hasil tanpa bobot adalah **45% → 50% (+5 poin persentase)**. Dengan bobot contoh, hasilnya **46,43% → 50% (+3,57 poin)**. Gunakan nama baru setiap kali mengekspor agar berkas lama terlindungi.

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

## Kemampuan kandidat

| Kebutuhan | Fitur |
|---|---|
| Perbandingan formulir | Tipe, label multibahasa, daftar jawaban, grup, urutan, aturan tampil, validasi, isian wajib, dan perhitungan |
| Simulasi | Grup bertingkat, ketergantungan variabel, tiga status kelayakan, pilihan ganda, perubahan cakupan, dan data yang belum tersedia |
| Estimasi | Proporsi dan rata-rata berbobot, rincian kelompok, serta batas proporsi akibat jawaban yang belum diketahui |
| Hasil kerja | Studio lokal dengan dua bahasa dan tema, API Python, CLI, HTML luring, PDF, JSON, dan teks |
| Sumber data | XLSForm atau JSON, CSV/TSV UTF-8 atau XLSX, unduhan opsional dari KoboToolbox dan ODK Central |

**Cakupan.** Kandidat ini mendukung sebagian sintaks XLSForm. Grup berulang perlu disiapkan terlebih dahulu. Ekspresi yang tidak didukung pada jalur indikator akan menghentikan simulasi. Responden baru mungkin tidak memiliki jawaban historis. Perubahan label, tipe, atau daftar kode pada jalur indikator menahan selisih sampai ditinjau. Alat ini tidak memprediksi jawaban baru maupun membuktikan hubungan sebab akibat. Baca [metode dan batasan](docs/methods.id.md).

**Privasi.** Analisis berlangsung di perangkat sendiri. Hanya perintah `kobo` dan `odk` yang menghubungi server pilihan pengguna. Laporan memuat isi formulir, sidik berkas, dan label kelompok jika dipilih. Periksa kelompok kecil sebelum membagikan laporan. Baca [panduan keamanan](SECURITY.md#bahasa-indonesia).

## Ikut berkontribusi

- [Gunakan XLSForm sendiri, CLI, dan konektor server](docs/guide.id.md)
- [Periksa perhitungan dan aturan yang didukung](docs/methods.id.md)
- [Jalankan pengujian atau tambahkan contoh sintetis](CONTRIBUTING.md#bahasa-indonesia) · [Riwayat perubahan](CHANGELOG.md)
- [Dukung pengembangan](https://github.com/sponsors/wauprianto) untuk memelihara contoh dwibahasa, memperluas dukungan aturan survei, dan menguji kompatibilitas format ekspor.

Tersedia dengan [lisensi MIT](LICENSE). Proyek komunitas independen tanpa afiliasi dengan KoboToolbox atau ODK.


[Versi 1.0.0](https://pypi.org/project/surveyreplay/1.0.0/) adalah Stable core Python offline yang telah diterbitkan. Checkout ini adalah **kandidat inovasi lokal 1.1.0**; modul lanjutan masih eksperimental. [0.2.0rc1](https://github.com/wauprianto/SurveyReplay/releases/tag/v0.2.0rc1) adalah pre-release GitHub. [0.1.0a3 Alpha](https://pypi.org/project/surveyreplay/0.1.0a3/) tetap tersedia; lihat [prosedur rilis](docs/release.md), [validasi kandidat](docs/stable-validation.md) · [kontrak API](docs/api-contract.md) dan [rancangan ekosistem](docs/expansion/README.md).

Lihat [roadmap integrasi ekosistem lokal](docs/ecosystem-roadmap.md) untuk tahapan rilis Python, R, distribusi, dan riset secara terpisah.

## Inovasi eksperimental (kandidat lokal 1.1.0)

- [Validasi logika, replay banyak versi, prototipe unit anak ternormalisasi](docs/methodology.md) melalui `surveyreplay.methodology`.
- [Estimasi desain survei eksplisit dan poststratifikasi](docs/design-analysis.md) melalui `surveyreplay.design`; bukan inferensi desain otomatis atau raking umum.
- [Tinjauan agregat lokal, timeline dan laporan berbagian](docs/review.md) melalui `surveyreplay.review`; bukan kolaborasi cloud terautentikasi.

API paired Stable tetap dipertahankan. Dukungan XPath/repeat bertingkat penuh, semua metode desain, dan konektor live belum tervalidasi.
