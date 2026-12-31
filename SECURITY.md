# Data handling and security

## English

Run locally on a trusted machine. Studio binds to `127.0.0.1` and has no user accounts. Never publish the server or forward the port. File uploads may be temporarily spooled by the local framework. Processing limits reduce accidental overload. They do not isolate untrusted files. Inspect unknown workbooks in an isolated environment before use.

Use only approved exports. Remove identifiers and free text that analysis does not require. Review field names, changed labels, group names, file fingerprints and small counts before sharing any report. A group column containing identifiers can disclose personal data. The software does not anonymize output. Store files under `local/` and `out/` or outside the repository. Check staged changes before pushing.

Supply connector credentials through the environment and verify the exact HTTPS server origin. Use a read-only account where possible. A download may contain sensitive submissions. Remove local copies and unset tokens after use per your retention rules.

For sensitive reports use [GitHub private vulnerability reporting](https://github.com/wauprianto/SurveyReplay/security/advisories/new) if enabled. Otherwise open an issue asking for a private contact without including details. Refer to the current `main` commit and supply only a synthetic reproduction.

## Bahasa Indonesia

Jalankan di perangkat tepercaya. Studio menggunakan `127.0.0.1` tanpa akun pengguna. Jangan memublikasikan server atau meneruskan port ke internet. Kerangka kerja lokal bisa menulis berkas sementara saat unggahan. Pembatasan ukuran mengurangi risiko kelebihan beban tetapi tidak mengisolasi berkas asing. Periksa buku kerja dari sumber yang belum dipercaya dalam lingkungan terisolasi.

Gunakan hanya ekspor yang diizinkan. Hilangkan identitas dan teks bebas yang tidak dibutuhkan. Periksa nama variabel, perubahan label, nama kelompok, sidik berkas, dan jumlah anggota kelompok kecil sebelum membagikan laporan. Kolom kelompok berisi identitas bisa membocorkan data pribadi. Keluaran tidak dianonimkan secara otomatis. Simpan berkas pada `local/` dan `out/` atau di luar repositori. Periksa perubahan yang akan dikirim.

Masukkan kredensial konektor melalui variabel lingkungan dan pastikan alamat server HTTPS benar. Gunakan akun baca saja bila tersedia. Unduhan bisa memuat jawaban sensitif. Hapus salinan lokal dan bersihkan variabel token sesuai kebijakan retensi.

Gunakan [pelaporan privat GitHub](https://github.com/wauprianto/SurveyReplay/security/advisories/new) bila aktif. Jika belum tersedia, buka isu untuk meminta jalur komunikasi privat tanpa memuat rincian masalah. Cantumkan commit `main` yang diperiksa dan gunakan hanya data sintetis.
