# ST2023: petani jagung per kecamatan (seluruh Indonesia)

Sumber: publikasi BPS kabupaten/kota *Hasil Pencacahan Lengkap Sensus Pertanian 2023 – Tahap II: Usaha Pertanian
Perorangan (UTP) Tanaman Pangan*. Data diambil dari dua tabel:
- Tabel 5.8, "Jumlah Usaha Pertanian Perorangan Tanaman Jagung Menurut Kecamatan, Subsektor, dan Jenis Tanaman": kolom `utp_*`.
- Tabel 5.7, "Jumlah Rumah Tangga Usaha Tanaman Jagung Menurut Kecamatan…": kolom `rt_*`.

Publikasi dicari dan diunduh lewat BPS WebAPI, lalu tabel dibaca dari lapisan teks PDF berdasarkan posisi kata.
`pub_id` tiap kabupaten tercantum di file status.

**UTP vs petani.** BPS tidak menerbitkan "jumlah petani jagung". UTP adalah satu unit usaha yang dikelola satu orang,
jadi `utp_jagung_total` paling mendekati jumlah petani jagung. `rt_*` adalah jumlah rumah tangga.

## Kolom
| kolom | arti |
|---|---|
| `*_jagung_total` | jagung tanaman pangan dan/atau hortikultura (dihitung sekali) |
| `*_jagung_tp` | jagung tanaman pangan |
| `*_hibrida`, `*_komposit`, `*_lokal` | jenis jagung pangan. Satu UTP bisa menanam lebih dari satu jenis, jadi jumlahnya bisa melebihi `jagung_tp` |
| `*_jagung_horti`, `*_jagung_manis`, `*_baby_corn` | jagung hortikultura |
| `check` | `ok`: total kabupaten dan konsistensi baris lolos. `total_ok`: total jagung terverifikasi, tetapi ada kolom rincian yang tidak cocok. `check`: total tidak cocok, perlu dicek manual |

Sel kosong berarti kolom tidak ada di tabel sumber. Sel `NA` berarti BPS tidak menampilkan nilainya.

## Cakupan
- 6.939 kecamatan di 485 kabupaten/kota. Total UTP jagung 4.060.393 dan rumah tangga 3.997.908.
- Status per kabupaten: 435 `ok`, 33 `ok_with_notes`, 17 `check`, 29 `missing`.
  Lihat `st2023_jagung_extraction_status.csv`.
- Yang hilang antara lain Grobogan, Mappi, Intan Jaya, Kota Sorong dan Jakarta Barat (PDF hasil scan),
  Tegal dan Halmahera Utara (publikasi tidak ditemukan di API), serta sekitar 20 kabupaten yang tabel jagung
  per kecamatannya tidak ada atau berupa gambar.

## Regenerasi
`scripts/st2023/jagung/run_jg.py` (butuh `BPS_API_KEY`), lalu `parse_jg.py`, lalu `aggregate_jg.py`.
