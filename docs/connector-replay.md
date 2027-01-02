# Weighted replay from two connectors / Audit berbobot dari dua konektor

## Reproduce offline

Use an installed checkout with the core dependencies. From the repository root run

```sh
python -m unittest discover -s tests -p test_connector_replay.py -v
```

The fixture uses an in-memory HTTP response and synthetic credentials. It retrieves two ODK form versions and compares the same six responses through a KoboToolbox CSV export with a declared length and a chunked ODK submission export. The test parses real XLSX bytes, stores them in a temporary directory, and renders JSON and both HTML languages. It checks that the example contact values and credential markers stay out of the reports.

| Age | Working | Weight | Eligible at 15–24 | Eligible at 18–24 |
|---|---|---|---|---|
| 16 | yes | 2 | yes | no |
| 18 | yes | 3 | yes | yes |
| 24 | no | 1 | yes | yes |
| 25 | — | 7 | no | no |
| 19 | missing | 4 | yes | yes |
| 15 | no | 1 | yes | no |

Raising the minimum age removes two respondents. The weighted share among valid replies changes from **5/7** to **3/4**, an increase of about **3.57 percentage points**. Counting the missing weight of 4 as all negative or all positive yields bounds of 5/11 to 9/11 before and 3/8 to 7/8 after. These are missing-response scenarios. The estimates describe a changed eligibility rule on fixed records.

A second fixture truncates a CSV after a complete row. Both connectors reject an early EOF when a larger valid content length was declared. Additional real HTTP parser fixtures reject malformed length fields, any duplicate length (including identical values), conflicting Content-Length/Transfer-Encoding and unsupported transfer-coding chains. Only a single chunked coding recognized by the HTTP parser, a single valid decimal Content-Length up to 16 MiB, or a close-delimited response is supported. Parser disagreements are rejected rather than repaired. This follows the conservative error handling permitted by [RFC 9112 §6.3](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3) and [RFC 9110 §8.6](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.6).

A close-delimited response without length or transfer coding cannot distinguish a clean finish from a network interruption at a complete row. The HTTP parser also does not establish completeness of the *source dataset*, even if HTTP framing is valid. Compare counts against the authorized export source before using a report.

## Uji luring dan pemeriksaan lapangan

Jalankan perintah di atas dari repositori yang sudah terpasang. Seluruh data dan kredensial uji bersifat sintetis. Unduhan disimulasikan tanpa akses jaringan. Header panjang yang rusak/ganda, konflik panjang dan transfer encoding, serta transfer coding yang tidak didukung ditolak. Respons yang hanya berakhir saat koneksi ditutup tidak menjamin kelengkapan data; cocokkan jumlah baris dengan sumber ekspor berizin. Saat batas usia naik dari 15 ke 18 tahun, dua responden keluar. Satu jawaban kosong berbobot 4 tetap memenuhi syarat. Proporsi berbobot di antara jawaban valid berubah dari **71,43%** menjadi **75,00%**. Batas pada contoh ini menggambarkan skenario jawaban kosong, tanpa mengukur ketidakpastian pengambilan sampel.

Untuk uji layanan langsung, gunakan proyek uji berizin dengan enam baris sintetis di atas. Samakan pengodean pilihan, kolom bobot, dan versi formulir. Cocokkan jumlah baris, bobot valid, batas, dan perubahan persentase dengan tabel. Catat versi layanan serta hasil agregat. Simpan ekspor mentah di lokasi terbatas dan jangan unggah token atau data responden ke laporan publik. Izin berkas POSIX diperiksa pada sistem yang mendukungnya. Periksa ACL secara terpisah di Windows.

Live server compatibility and independent practitioner review remain separate checks. Small groups, labels and form metadata still require disclosure review.
