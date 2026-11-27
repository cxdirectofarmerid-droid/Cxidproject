# ST2023 farmers (pengelola UTP) by age and generation

Source: BPS, *Hasil Pencacahan Lengkap Sensus Pertanian 2023 – Tahap I* (pub_id `def0edfb13a6b16411ec8c80`,
released 2023-12-15), Tabel 3.1 "Jumlah Pengelola Usaha Pertanian Perorangan Menurut Provinsi dan Kelompok Umur".
Retrieved via BPS WebAPI (`/v1/api/view/model/publication/...`); the table exists only in the PDF. BPS WebAPI has no
dynamic variable or static table for ST2023 by age or generation.

- `st2023_holders_by_age_province.csv`: official BPS figures for 38 provinces plus Indonesia (total 29,342,202 holders).
- `st2023_holders_by_generation_ESTIMATE_province.csv`: **estimate, not published by BPS.** Each 10-year age bin is split
  evenly by age at mid-2023, using BPS SP2020 cohorts (Gen Z 1997–2012, Millennial 1981–1996, Gen X 1965–1980,
  Boomer 1946–1964). Pre-Boomers are merged into "boomer_and_older" because the 65+ bin is open-ended.

Official related figure (BRS No. 86/12/Th. XXVI, 4 Dec 2023): **petani milenial aged 19–39 = 6,183,009 (21.93% of
28,192,693 petani)**. "Petani" here covers food crops, horticulture, plantation and livestock only, and 19–39 is the
Ministry of Agriculture (Permentan 4/2019) definition, not a birth-year cohort.
