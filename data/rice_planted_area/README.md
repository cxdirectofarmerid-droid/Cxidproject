# Rice planted area (luas tanam padi) by kecamatan

## `bps_luas_tanam_padi_kecamatan_2023_2024.csv`

Source: BPS WebAPI dynamic tables (`list/model/data`). All 549 BPS domains were searched
for "padi" tables; 17 tables give rice **planted area by kecamatan**, and only these 3 have data for 2023 or later:

| Kabupaten | BPS domain | var_id | Years | Crops |
|---|---|---|---|---|
| Tapanuli Tengah (Sumut) | 1204 | 345 | 2023, 2024 | Padi Sawah, Padi Gogo |
| Cirebon (Jabar) | 3209 | 98 | 2023, 2024 | Padi (total) |
| Karanganyar (Jateng) | 3313 | 300 | 2023 | Padi Sawah |

No BPS table has 2025 or 2026 kecamatan planted-area data yet.

Columns: `provinsi, kabupaten, kecamatan, is_kabupaten_total, year, crop, luas_tanam_ha, bps_domain, bps_var_id, bps_title`.
Rows with `is_kabupaten_total=True` are BPS's own kabupaten total rows. Exclude them when summing kecamatan.

### Data-quality notes
- **Cirebon 2023:** the kecamatan values sum to 78,854 ha, but BPS's published total is 92,777 ha.
  Five kecamatan look about 10× too small compared with 2024 (Sedong 27, Astanajapura 155,
  Gunungjati 191, Kapetakan 609, Suranenggala 295). The values are kept as published.
- Tapanuli Tengah's table is titled "Luas Areal Tanaman" (crop area). Rice is planted over several seasons a year, so
  planted area can be larger than the paddy-field baseline.
