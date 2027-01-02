# Cara membaca hasil simulasi

[English](methods.en.md) · [Panduan](guide.id.md) · [Kode](../src/surveyreplay/engine.py)

## Pertanyaan analisis

Jika **baris data historis dipertahankan**, berapa perubahan estimasi deskriptif akibat perubahan aturan kuesioner? Simulasi tidak dapat memulihkan jawaban yang belum pernah dikumpulkan. Perubahan sampel, perilaku saat wawancara, dan perkembangan dari waktu ke waktu berada di luar perhitungan.

### Contoh perhitungan

Data sintetis terdiri dari 1.000 orang usia 15–24 tahun. Sebanyak 50 dari 200 orang usia 15–17 tahun dan 400 dari 800 orang usia 18–24 tahun menjawab bekerja.

| Aturan usia | Memenuhi syarat | Menjawab bekerja | Estimasi |
|---|---:|---:|---:|
| 15–24 | 1.000 | 450 | 45% |
| 18–24 | 800 | 400 | 50% |

Dengan jawaban yang sama, 50% − 45% = **+5 poin persentase**. Jika bobot usia muda 1 dan sisanya 1,5, estimasi awal menjadi 100 × (50 + 1,5 × 400) / (200 + 1,5 × 800) = 46,43%. Estimasi baru tetap 50%. Selisih menjadi **+3,57 poin**. Data contoh dapat dibuat ulang dengan [skrip pembangkit](../src/surveyreplay/demo.py). Jalankan [perhitungan terpisah](../examples/verify.py) dengan `python examples/verify.py` sesudah instalasi.

## Proses evaluasi

1. Cocokkan nama variabel unik dan bandingkan atribut yang didukung. Tipe serta daftar kode dan terjemahannya dibandingkan secara harfiah. Perubahan redaksi perlu ditinjau manusia untuk menilai apakah makna berubah. Urutan pilihan dan format tampilan tidak dibandingkan.
2. Susun urutan evaluasi terpisah untuk kedua versi berdasarkan ketergantungan indikator, grup induk, aturan tampil, validasi, isian wajib, dan perhitungan. Tolak ketergantungan melingkar, referensi tak dikenal, dan operasi yang tidak didukung pada jalur tersebut. Hitung ulang variabel turunan. Periksa juga apakah variabel historis yang baru diperlukan pada versi revisi pernah ditampilkan.
3. Tentukan kelayakan berdasarkan grup induk dan ekspresi `relevant`. Statusnya benar, salah, atau belum diketahui. Pada AND, satu nilai salah cukup untuk menghasilkan salah. Pada OR, satu nilai benar cukup untuk menghasilkan benar. Dependensi yang kosong, tersembunyi, atau tidak valid biasanya menghasilkan status belum diketahui. Fungsi `coalesce` dapat menentukan nilai pengganti secara eksplisit.
4. Hanya jawaban asli yang pernah ditampilkan yang dapat memasok nilai historis ke versi revisi. Nilai mentah tersebut diperiksa lagi menggunakan aturan baru. Jawaban tersembunyi tetap tidak tersedia. Variabel turunan bisa dihitung ulang dari masukan yang diketahui. Variabel mentah baru tetap tidak diketahui walaupun ada kolom tambahan bernama sama.
5. Bagi jawaban responden yang memenuhi syarat menjadi valid, kosong, tidak valid, atau belum dapat diperiksa. Isian wajib yang kosong merupakan bagian dari jawaban kosong. Isian opsional yang kosong tetap dikategorikan kosong. Syarat validasi yang tidak dapat dihitung menghasilkan status belum dapat diperiksa. Semua kategori masuk dalam jumlah yang memenuhi syarat. Hanya jawaban valid yang masuk estimasi titik.
6. Tahan selisih jika tipe, label, atau daftar kode pada jalur indikator berubah, atau salah satu estimasi tidak tersedia. Estimasi tiap versi masih menggambarkan kode secara harfiah. Tinjau dengan hati-hati. Tidak ada pengodean ulang otomatis. Samakan definisi secara terpisah pada salinan terdokumentasi jika kesetaraannya dapat dibuktikan.

## Ukuran yang dilaporkan

Misalkan E adalah baris yang diketahui memenuhi syarat dan V adalah anggota E dengan jawaban valid. Gunakan bobot positif tetap w, secara bawaan bernilai satu. Jika `--positive` diisi, y bernilai 1 saat kode cocok dan 0 jika berbeda. Untuk pilihan jamak, kode harus cocok sebagai satu unsur utuh. Tanpa opsi ini, y berupa nilai numerik.

- Rata-rata berbobot = Σ(V, w × y) / Σ(V, w). Kalikan 100 untuk persentase. Jika V kosong, hasilnya null.
- Selisih = estimasi revisi dikurangi estimasi awal. Penyebut bisa berbeda. Estimasi per kelompok menggunakan rumus yang sama pada anggota kelompok.
- Batas proporsi pada E adalah L = 100 × Σ(V, w × y) / Σ(E, w) dan U = L + 100 × [1 − Σ(V, w) / Σ(E, w)]. Kelayakan yang belum diketahui dikeluarkan dari E. Batas tidak tersedia jika E kosong. Rentang ini menggambarkan sensitivitas terhadap jawaban yang belum diketahui dan tidak mengukur galat sampling.
- Perluasan cakupan bisa memasukkan orang yang belum pernah menjawab. Jika satu orang menjawab tidak dan satu orang baru memenuhi syarat tanpa jawaban, proporsi teramati 0% dengan batas 0–50%. Periksa batas dan penyebut sebelum mengutip perubahan.
- Jumlah pada diagram cakupan tidak berbobot dan saling lepas. `kept` memenuhi syarat pada kedua versi, `entered` baru masuk, `left` keluar, `outside` di luar keduanya, dan `unknown` berarti setidaknya satu status belum pasti. Jumlahnya sama dengan banyak baris awal.
- Belum mencakup varians berbasis desain survei, imputasi, kalibrasi, klaster, atau uji signifikansi. Bobot harus berhingga, lebih dari nol, dan maksimal 10¹⁰⁰. Perhitungan memakai rasional eksak terbatas; tampilan angka JSON dapat dibulatkan. Hindari skala ekstrem.

## Sintaks yang didukung

| Bagian | Cakupan |
|---|---|
| Variabel | `integer`, `decimal`, `text`, `select_one list`, `select_multiple list`, `calculate`, grup bertingkat `begin_group` / `end_group` dan versi dengan spasi. `hidden`, `date`, `time`, `dateTime`, `start`, dan `end` dibaca sebagai teks. |
| Referensi | `${age}`, `.` untuk nilai saat ini dalam validasi, teks dalam tanda petik, desimal, dan tanda kurung. Nama diawali huruf Latin ASCII atau garis bawah, dilanjutkan karakter kata, titik, atau tanda hubung. |
| Operator | `and or = != < <= > >= + - * div mod`. Urutan evaluasi mulai dari aritmetika, perbandingan, AND, lalu OR. Bandingkan kode teks dengan teks dalam tanda petik. |
| Fungsi | `selected(list, code)`, `count-selected(list)`, `string-length(x)`, `number(x)`, `not(x)`, `if(test, yes, no)`, `coalesce(a, b)`, `abs(x)`, `floor(x)`, `ceiling(x)`, `true()`, dan `false()`. Aturan tunggal bisa berupa `yes`, `no`, `true`, atau `false`. |

Contoh aturan adalah `${age} >= 18 and selected(${services}, 'school')`. Setiap ekspresi dibatasi 160 token dan 2.048 karakter. Ekspresi diuraikan dengan tata bahasa terbatas dan tidak dijalankan sebagai kode Python.

Versi ini memakai sebagian aturan XLSForm untuk memeriksa data historis. Perbandingan dengan nilai kosong bisa berbeda dari XPath pada formulir langsung karena jawaban kosong dianggap belum diketahui. Hindari perbandingan numerik pada teks tanggal. Grup berulang ditolak saat impor. Daftar eksternal, filter dinamis, jalur XPath, regex, operasi tanggal, dan fungsi yang belum didukung pada jalur indikator tidak dapat disimulasikan. Lembar tambahan dan kolom seperti petunjuk, tampilan, dan media diabaikan. Periksa formulir asli di aplikasi pembuatnya.

## Struktur laporan, skema 1

`forms` menjelaskan sumber. `changes` mencatat variabel, atribut, nilai lama dan baru, serta tingkat tinjauan. `options` menyimpan indikator dan kolom opsional. `result` berisi n, cakupan, jumlah per versi, jumlah bobot, estimasi, batas jika tersedia, dan selisih. `groups` merinci hasil menurut kelompok. `warnings`, `blocked_by`, dan `unavailable` menunjukkan hal yang perlu diperiksa. `sha256` mengidentifikasi isi berkas secara persis. Menyimpan ulang XLSX di Excel bisa mengubah sidik berkas. `result` bernilai null untuk perbandingan tanpa jawaban.

Simpan berkas masukan, perintah, laporan JSON, dan ID commit secara privat agar pemeriksaan dapat diulang.

Engine menghitung literal desimal, bobot, hasil, dan selisih dengan rasional eksak terbatas (128 digit, eksponen ≤500, magnitudo ≤10³⁰⁰, pembilang/penyebut ≤4096 bit). Tampilan JSON dibulatkan ke float kecuali integer aman; underflow nonnol, magnitudo agregat di luar ±(2⁵³−1), dan pecahan yang dibulatkan menjadi bilangan bulat (termasuk batas 100% palsu) ditolak. ID formulir berbeda menahan selisih. Opsi `min_group_size` (CLI `--min-group-size`, 2–100000) menahan seluruh rincian kelompok jika satu sel atau denominator kecil; tidak menganonimkan keseluruhan laporan.

Baris CSV eksplisit berisi kolom kosong dihitung sebagai rekaman hilang, sedangkan baris kosong pemisah diabaikan. Baris XLSX tanpa nilai tidak bisa dibedakan dari spasi tata letak; gunakan kunci baris nonidentitas saat mengekspor rekaman yang seluruh nilainya hilang.

RC1 menolak tanda kutip CSV yang tidak sah pada semua kolom (apit kolom dengan tanda kutip dan gandakan tanda kutip di dalamnya); tipe selain daftar harus ditulis persis sesuai dukungan. Tampilan laporan membulatkan angka agar mudah dibaca, tetapi mempertahankan angka JSON bila pembulatan akan menampilkan bilangan bulat yang keliru, seperti 100%. JSON tetap menjadi representasi laporan yang lebih presisi.

Kandidat core 1.0.0 menolak kode positif bukan angka ketika nilai calculate yang terlihat berupa angka (bukan menyajikan 0% secara keliru). Nilai calculate berupa teks tetap memakai pencocokan kode literal. Alias daftar pilihan yang bertentangan serta karakter kontrol/Unicode tidak sah ditolak; perbaiki ekspor asal. Lihat [kontrak dan migrasi API](api-contract.md).
