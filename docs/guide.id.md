# Panduan penggunaan

[English](guide.en.md) · [Instalasi](../README.id.md#coba-di-komputer-sendiri) · [Metode](methods.id.md)

## Siapkan perbandingan

1. Pilih satu periode survei sebagai acuan. Simpan formulir asli dan revisi secara terpisah. Pastikan unit observasinya sama, misalnya satu baris untuk satu orang.
2. Ekspor data dengan **nama variabel dan kode jawaban yang disimpan**. Pertahankan nol di depan kode sebagai teks. Satukan kode pilihan jamak dalam satu kolom dengan spasi sebagai pemisah. Simpan berkas asli tanpa perubahan.
3. Pilih indikator yang ada pada kedua formulir. Isi kode positif untuk menghitung persentase. Kosongkan untuk rata-rata variabel angka atau hasil perhitungan numerik. Pilih kolom bobot positif yang tetap jika sesuai dengan populasi sasaran.
4. Bandingkan struktur terlebih dahulu. Perubahan nama terbaca sebagai penghapusan dan penambahan variabel. Periksa terjemahan, kode, grup, dan asumsi. Jika perlu menyamakan nama, gunakan salinan terpisah dan dokumentasikan pemetaannya.
5. Jalankan simulasi. Periksa terlebih dahulu cakupan responden, kemudian jumlah jawaban valid, peringatan, dan batas akibat jawaban yang belum diketahui. Selidiki penyebab data hilang sebelum mengutip selisih.

## Studio di peramban

Jalankan `surveyreplay studio --port 8765` dan buka [Studio lokal](http://127.0.0.1:8765/?lang=id). Studio tidak mengirim berkas ke layanan luar maupun memasang pelacak.

- **Contoh** menghitung ulang survei sintetis saat batas usia berubah dari 15 sampai 24 tahun. Wilayah A/B dan bobot juga sintetis. Unduh contoh untuk mengulangi skenario awal 15 dan 18 tahun.
- **Berkas saya** menerima dua formulir. Kosongkan berkas jawaban dan semua pengaturan indikator untuk membandingkan struktur saja. Untuk berkas contoh, isikan `working` dan `yes`. Kolom opsionalnya `weight` dan `area`.
- Tekan **Jalankan simulasi**, lalu unduh HTML, JSON, atau PDF. Penanda sintetis berlaku untuk skenario bawaan. Berkas yang dimuat sendiri, termasuk contoh yang dimuat ulang, diperlakukan sebagai masukan pengguna. Angka di bawah estimasi berbobot menampilkan jumlah responden tanpa bobot. Periksa jumlah bobot pada bagian audit.
- Saat berkas diganti, ekspor lama dinonaktifkan. Aplikasi tidak menyimpan riwayat. Unduhan dan berkas lokal tetap ada sampai dihapus. Hindari membuka akses Studio ke internet.

## Format berkas

| Masukan | Ketentuan |
|---|---|
| XLSForm | `.xlsx` tanpa enkripsi, lembar `survey` berisi `name` dan `type`. Lembar `choices` berisi `list_name`, `name`, dan label. Lembar opsional `settings` memuat satu baris `form_id` dan `version`. Tulis ekspresi sebagai teks biasa. Hindari rumus Excel. |
| Formulir JSON | Daftar objek datar `survey`, daftar opsional `choices`, dan objek opsional `settings`. Lihat [versi awal](../examples/before.json) dan [revisi](../examples/after.json). |
| Jawaban | CSV/TSV UTF-8 dengan judul kolom, atau lembar kerja pertama XLSX. Pemisah dipilih dari koma, titik koma, atau tab yang paling sering muncul pada baris judul. Gunakan judul sederhana. Baris kosong dilewati. Spasi di awal dan akhir dihapus. |
| Pemetaan | Pakai nama langsung atau jalur grup lengkap dengan pemisah `/`, `-`, atau `.`. Nama ambigu ditolak. Tulis nama kolom bobot dan kelompok persis seperti hasil ekspor. Tidak ada penggabungan atau penghapusan duplikat otomatis. |

Batas tiap berkas 16 MiB. XLSX dibatasi 64 MiB setelah diekstrak, 1.500 komponen arsip, dan 512 kolom. Batas lain meliputi 1.000 variabel bernama, 10.000 baris per lembar formulir, 100.000 baris jawaban, dan 50 kelompok. Gunakan berkas lokal berukuran wajar. Waktu dan memori tergantung jumlah kolom serta kerumitan aturan.

## CLI dan Python

```sh
surveyreplay diff examples/before.json examples/after.json --format json
surveyreplay examples local/study
surveyreplay run local/study/before.xlsx local/study/after.xlsx local/study/responses.csv --target working --positive yes --group area --weight weight --lang id --format html -o out/tinjauan.html
surveyreplay demo --format pdf --lang id -o out/contoh.pdf
surveyreplay --help
```

Pilihan format keluaran adalah `text` (bawaan), `html`, `json`, dan `pdf`. Gunakan `--lang id` atau `--lang en` untuk bahasa laporan. Kunci JSON, pesan diagnostik teknis, dan opsi CLI tetap memakai bahasa Inggris. Gunakan jalur keluaran baru setiap kali. PDF memerlukan `--output` dan paket tambahan PDF atau Studio. PDF memakai fon Latin dan menampilkan kode untuk karakter yang tidak didukung. Gunakan HTML untuk mempertahankan seluruh aksara.

Kode keluar **0** berarti perintah selesai. **1** berarti kondisi pemeriksaan yang diminta terpenuhi. Pilih `--fail-on change` untuk semua perubahan, `critical` untuk penghapusan, perubahan tipe, daftar jawaban, atau filter, dan `warning` untuk peringatan laporan. **2** berarti kesalahan berkas atau masukan. Jalankan perbandingan dan simulasi untuk pemeriksaan lebih ketat. Perubahan label bisa menahan selisih meskipun pemeriksaan struktur tidak menilainya kritis.

```python
from surveyreplay import audit, load_form, compare
from surveyreplay.reports import render

a = load_form("examples/before.json")
b = load_form("examples/after.json")
assert compare(a, b)[0]["change"] == "relevant"
laporan = audit("examples/before.json", "examples/after.json",
                "local/study/responses.csv", target="working", positive="yes")
print(laporan["result"]["flow"])
with open("local/study/simulasi.html", "xb") as berkas:
    berkas.write(render(laporan, "html", "id"))
```

`audit` menerima jalur berkas atau data biner. `load_form` juga menerima kamus Python. `render` menghasilkan data biner. Tangani `surveyreplay.ReplayError` untuk kegagalan validasi dan `OSError` untuk kesalahan berkas. Simpan berkas sumber untuk mengulang hasil. Laporan tidak memuat jawaban individu untuk diproses ulang.

## Unduhan opsional dari server

Gunakan hanya server dan proyek yang boleh Anda baca. Atur variabel lingkungan melalui pengelola rahasia lokal. Jangan menaruh token dalam URL, argumen terminal, notebook, isu, atau repositori. Periksa alamat server sebelum mengirim permintaan GET melalui HTTPS. Konektor menolak pengalihan.

**KoboToolbox** — simpan pengaturan ekspor sinkron dengan nama variabel XML dan kode pilihan. Ambil ID aset dan pengaturan ekspor dari `data_url_csv`. Atur `KOBO_TOKEN`. Simpan masing-masing XLSForm secara terpisah. Data pada tautan ekspor bisa diperbarui sehingga sebaiknya simpan salinan bertanggal.

```sh
surveyreplay kobo --host https://kf.kobotoolbox.org --asset ASSET_UID --export-id EXPORT_UID -o local/kobo.csv
```

**ODK Central** — atur `ODK_TOKEN` dengan token sesi Bearer yang aktif. Ganti alamat dan ID contoh. Opsi `--form-version` mengambil XLSX versi tersebut jika formulir awal diunggah sebagai XLSX. Tanpa opsi ini, perintah mengunduh CSV jawaban tingkat utama. Berkas bisa mencakup beberapa versi. Saring periode acuan terlebih dahulu di luar SurveyReplay.

```sh
surveyreplay odk --host https://central.example.org --project 7 --form youth --form-version 1 -o local/v1.xlsx
surveyreplay odk --host https://central.example.org --project 7 --form youth --form-version 2 -o local/v2.xlsx
surveyreplay odk --host https://central.example.org --project 7 --form youth -o local/central.csv
```

Konektor diuji dengan respons tiruan. Cocokkan unduhan pertama dengan ekspor manual. Pengujian tidak memakai akun langsung, tabel berulang, enkripsi terkelola, lampiran, atau operasi tulis pada server.

### Rujukan

[Ekspor sinkron Kobo](https://support.kobotoolbox.org/synchronous_exports.html) · [API Kobo](https://support.kobotoolbox.org/api.html) · [Versi formulir ODK](https://docs.getodk.org/central-api-form-management/) · [Jawaban ODK](https://docs.getodk.org/central-api-submission-management/) · [Logika ODK](https://docs.getodk.org/form-logic/) · [XLSForm](https://xlsform.org/en/)

Versi 0.1.0a2 menolak delimiter ambigu, header/kutipan cacat, jumlah kolom tidak konsisten, kunci duplikat setelah trim, dan judul sheet duplikat setelah normalisasi. Batas aktual grid XLSX satu juta sel; nilai numerik presisi tinggi sebaiknya berupa teks literal. Gunakan `--min-group-size 5` bersama `--group` untuk menahan rincian kelompok kecil. Konektor baca-saja memakai anggaran lunak 60 detik dan timeout soket maksimal 40 detik; batas keras seluruh operasi memerlukan pengawas proses eksternal.

Pengerjaan simulasi dibatasi sepuluh juta evaluasi node terencana agar kombinasi banyak baris dan aturan tidak berjalan tanpa batas.
