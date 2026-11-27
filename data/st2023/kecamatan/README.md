# ST2023 farmers (pengelola UTP) by kecamatan: all Indonesia

Source: each regency or city BPS office's *Hasil Pencacahan Lengkap Sensus Pertanian 2023 – Tahap I*, Tabel 3.1
"Jumlah Pengelola Usaha Pertanian Perorangan Menurut Kecamatan dan Kelompok Umur". The reports were found and
downloaded through BPS WebAPI (one publication per regency domain), and the table was read from each PDF's text
layer using word coordinates. Each regency's `pub_id` is in the status file.

## Files
- `st2023_holders_by_kecamatan.csv`: 6,818 kecamatan in 476 regencies and cities; 27,385,296 holders
  (93.3% of the national 29,342,202).
  - `age_*`, `total`: official BPS figures.
  - `row_check`: `ok`, or `total_recomputed` when the PDF's Total column was wrong and the total was rebuilt from the
    age groups. In those reports the age groups still add up to the regency total row.
  - `est_*`: generation **estimate, not published by BPS**. Each 10-year age group is split evenly by age at mid-2023,
    using SP2020 cohorts (Gen Z 1997–2012, Millennial 1981–1996, Gen X 1965–1980, Boomer 1946–1964).
- `st2023_kecamatan_extraction_status.csv`: one line per regency or city: `ok`, `ok_corrected`, `missing` or `invalid_source`, with a reason.
- `st2023_kecamatan_province_check.csv`: kecamatan sums for each province compared with the national Tabel 3.1.

## Checks
Every kecamatan row's age groups equal its Total, and the kecamatan rows add up to the regency total row printed in the
same table. 12 provinces match the national table exactly in every age group. 17 provinces have no missing regency.
Small remaining gaps, for example Banten (−0.3%) and Papua Selatan (−48 holders), are differences between the regency and
national publications. In Gunungkidul (and one regency in Papua Tengah) the source has a single "<24" column, stored
under `age_15_24`.

## Gaps (38 of 514 regencies)
- 25 reports are scanned images with no text layer (for example Aceh Utara, Lamongan, Kubu Raya, Minahasa, Kota Jayapura). They need OCR.
- 11 reports have no machine-readable Tabel 3.1 (the title or rows are images) or have a differently titled publication.
- 2 have broken source tables (Buru and Mamberamo Tengah): template placeholder rows, so they are excluded.

## Regenerate
`scripts/st2023/run.py` downloads the reports (needs `BPS_API_KEY`), `parse.py` parses them and `aggregate.py` builds these CSVs.
