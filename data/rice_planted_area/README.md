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

## `lbs2024_sawah_kecamatan_sumatra.csv`: paddy-field baseline (Lahan Baku Sawah 2024) by kecamatan, Sumatra

This is the **standing paddy-field area**, not planted area. A field planted two or three times a year counts once here.

- Source: Kementan geoportal `LBS_2024/MapServer` (ATR/BPN Lahan Baku Sawah 2024), dissolved by kabupaten.
  Kecamatan boundaries: geoportal `Batas_Administrasi/MapServer` (Batas_wilayah, field `WADMKC`).
- Method: each kabupaten's LBS polygons were intersected with the kecamatan polygons and the area computed
  in an equal-area projection (EPSG:6933).
- Coverage: the 148 kabupaten/kota of Sumatra, 1,699,165 ha in total. The service names only Sumatra by kabupaten.
  The rest of Indonesia (about 5.52 Mha) is one unlabelled feature that the server fails to return, even simplified.
- Check: in every kabupaten the kecamatan pieces sum to 96–102% of the kabupaten's LBS area. Overlaps and gaps
  between the two boundary sets cause the difference.
- `boundary_sliver=True` marks a piece under 5 ha that is also under 2% of that kecamatan's LBS area. These usually come from
  the LBS kabupaten edge not lining up with the kecamatan boundary. Drop them for a clean one-kabupaten-per-kecamatan table.
- `bps_kab_code` is the 4-digit BPS kabupaten code, matched by name. `kec_oid` is the kecamatan polygon's OBJECTID in the geoportal layer.

## `simotandi_fase_tanam_kecamatan_2025-02-18_2025-03-05.csv`: SIMOTANDI rice growth phase by kecamatan (all Indonesia)

This is Kementan's SIMOTANDI Sentinel-1 analysis, from the geoportal service
`Pusdatin/simontadi3/MapServer`, layer 52 "Data Tabular Periode 18 Februari - 5 Maret 2025".
Only this period has a kecamatan table. The four earlier periods (18 Dec 2024 to 17 Feb 2025) are published as rasters only.

- 7,066 rows covering 34 provinces and 515 kabupaten/kota. All areas are in **ha**.
- Phase columns: `bera` (fallow), `air` (flooded), `tanam` (planting, 0–15 days after planting),
  `veg_1` (16–30), `veg_2` (31–40), `max_veg` (41–54), `gen_1` (55–71), `gen_2` (72–110), `panen` (harvest).
  `lbs` is the kecamatan's paddy-field baseline (Lahan Baku Sawah).
- `standing_crop` was added here: `tanam + veg_1 + veg_2 + max_veg + gen_1 + gen_2`. It is the area under rice during that period.
- **How to read planted area:** `tanam` is the area newly planted in this 16-day window (380,638 ha nationally).
  `standing_crop` is everything planted in roughly the last 110 days that has not yet been harvested (3.51 Mha).
  Neither column is an annual planted-area figure like BPS's.
- Checks: the phases sum to 99.1% of `lbs` nationally (median per kecamatan 99.7%). Total `lbs` is 7.50 Mha,
  close to the official LBS 2024 figure of 7.38 Mha.
- 1,615 rows have `lbs = 0` (kecamatan with no paddy fields). 106 rows share a province, kabupaten and kecamatan name with another row.
  They are separate polygons of the same kecamatan (`id` differs), so sum them when aggregating.

## `big_lbs2019_kabupaten.csv`: Lahan Baku Sawah 2019 per kabupaten (BIG Satu Peta)

- Source: BIG Satu Peta, `kspservices.big.go.id/satupeta/rest/services/PUBLIK/SUMBER_DAYA_ALAM_DAN_LINGKUNGAN/MapServer/36`
  "Peta Lahan baku Sawah Nasional skala minimal 1:50.000". It has 1,242,551 polygons with fields `wadmpr`, `wadmkk`, `q_name19`, `luas_polyg` (ha).
- The total is 7,463,948 ha, which matches the official **LBS 2019** figure (Kepmen ATR/BPN 686/2019) exactly. So this is the 2019 baseline,
  not 2024. It is paddy-field area, not planted area.
- The layer has no kecamatan field. Sums here are grouped on the server by province and kabupaten (`n_poligon`, `luas_ha`).
- For kecamatan-level baseline area, use the `lbs` column of the SIMOTANDI file (all Indonesia, about 7.50 Mha).
