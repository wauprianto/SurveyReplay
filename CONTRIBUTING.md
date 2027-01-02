# Contributing

[English](#english) · [Bahasa Indonesia](#bahasa-indonesia)

## English

Open a [GitHub issue](https://github.com/wauprianto/SurveyReplay/issues) with a small synthetic case, your Python version, the observed result and a hand calculation. Please omit real survey responses, sensitive labels and server information. For security issues, follow [SECURITY.md](SECURITY.md).

Fork the repository, create a focused branch and run the commands below from a fresh Python 3.11+ environment. On Windows, run the final package checks in GitHub Actions if Bash is unavailable.

```sh
python -m pip install -e ".[studio,test]" build ruff==0.17.8
python -m unittest discover -s tests -v
ruff check src tests
ruff format --check src tests
python -m build
```

For rules, add a minimal fixture, a missing-input case and an independent expected value. Include both translations for UI or method changes. Test `surveyreplay demo --lang id` and `surveyreplay demo --lang en`. Keep server calls mocked and ensure the core runs offline. Include a note if a change can affect existing analyses.

For research claims, include a synthetic capsule or small reproducible fixture, independent reference calculations, exact software versions and limitations. Run `surveyreplay research-bundle -o capsule.zip` and `surveyreplay research-verify capsule.zip` in the reviewed candidate environment. Never upload real respondent data, credentials, confidential forms, or merely invented adoption/impact claims. Report benchmarks with actual machine/runtime, sizes and repetitions.

Submit a pull request to `main` with checks run and known limitations. All contributions use the MIT license. Be respectful, focus on reproducible evidence and welcome first-time contributors.

## Bahasa Indonesia

Buka [isu GitHub](https://github.com/wauprianto/SurveyReplay/issues) dengan contoh sintetis kecil, versi Python, hasil teramati, dan perhitungan manual. Hindari jawaban asli, label sensitif, dan informasi server. Untuk masalah keamanan, ikuti [SECURITY.md](SECURITY.md#bahasa-indonesia).

Buat fork dan branch khusus. Jalankan perintah pada bagian English di lingkungan Python 3.11 atau lebih baru. Di Windows, gunakan GitHub Actions untuk pemeriksaan paket yang memerlukan Bash.

Untuk aturan baru, sertakan contoh minimal, kasus data hilang, dan nilai acuan yang dihitung secara terpisah. Perbarui kedua bahasa jika antarmuka atau metode berubah. Uji `surveyreplay demo --lang id` dan `surveyreplay demo --lang en`. Gunakan respons tiruan untuk konektor dan pertahankan fungsi luring. Jelaskan bila perubahan dapat memengaruhi analisis terdahulu.

Untuk klaim penelitian, sertakan kapsul sintetis atau contoh kecil yang dapat diulang, perhitungan acuan independen, versi perangkat lunak dan batasan. Jangan unggah data pribadi, kredensial, kuesioner rahasia atau klaim adopsi/dampak fiktif. Lapor benchmark dengan lingkungan, ukuran dan pengulangan yang sebenarnya.

Kirim pull request ke `main` dengan daftar pengujian dan batasan. Kontribusi menggunakan lisensi MIT. Utamakan diskusi yang saling menghargai, bukti yang bisa diperiksa, dan dukungan bagi kontributor baru.
