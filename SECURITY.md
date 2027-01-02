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

## 0.1.0a2 dependency review

The optional PDF/Studio dependency graph includes Pillow through ReportLab.
[GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940)](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
affects Pillow 13.0.0 ImageMath integer division/modulo on image pixels. No
fixed PyPI release was confirmed in this review. SurveyReplay generates text
and table PDFs, never evaluates image expressions or accepts image uploads;
XLSX is preflighted and read using read-only mode, without rendering embedded
media. This narrows reachability, not the vulnerability itself. Keep Studio
local and use core/HTML reports for a runtime without the optional image
dependency. The unfiltered optional audit is retained; CI accepts only this
specific reviewed advisory at the tested version without a released fix.
Any other finding, incomplete audit, or a listed fix fails the gate; remove
the temporary exception once a compatible fixed release is reviewed.

CodeQL is configured with a local SARIF findings gate and scoped dashboard
upload; actual hosted scanning, mandatory branch rules, and private reporting
must be verified/enabled separately by the repository owner.

**Bahasa Indonesia:** Pillow pada PDF/Studio memiliki advisory yang masih
terbuka. Aplikasi tidak menggunakan ImageMath atau mengolah unggahan gambar;
ini hanya membatasi jalur yang terdampak, bukan memperbaiki pustaka. Gunakan
core/HTML jika ingin menghindari dependensi opsional, dan gunakan Studio hanya
di perangkat lokal. CI hanya menerima pengecualian yang terdokumentasi ini,
bukan advisory baru. Pengaktifan dashboard CodeQL dan proteksi branch perlu
diverifikasi oleh pemilik.


## Stable offline core and experimental 1.1.x scope

The offline Python core does not depend on Pillow. PDF and Studio are
retained as optional experimental features and must not be described as
Stable or vulnerability-free merely because the core is ready. Review the
official advisory again immediately before publication; until a compatible
fixed release is available or the owner explicitly accepts the scoped
residual risk, public stable publication remains gated. Local-only Studio
restrictions and the existing precise audit exception remain intact.
Input validation rejects terminal control characters and unpaired Unicode
surrogates before report rendering; valid Unicode and quoted line breaks
are preserved. This does not make arbitrary data or reports safe to share.

New experimental multi-version/group and review modules reduce disclosure via bounded processing, aggregate-only exports, and complementary suppression. These are not formal anonymization, differential privacy, signatures or verified author identity. Do not share outputs without disclosure review. Explicit poststratification returns per-unit adjusted weights; treat that output as private.

## 1.5.0 test-dependency review

The test-only `pypdf` extra is restricted to patched 7.x releases (>=7.2),
addressing [CVE-2026-150312](https://github.com/advisories/GHSA-vxwm-8m4v-3m2w).
CI audits the test dependency graph separately from core and Studio. It is
not installed by the core or Studio extras. The scoped optional Pillow
advisory remains open and experimental PDF/Studio are not promoted.
