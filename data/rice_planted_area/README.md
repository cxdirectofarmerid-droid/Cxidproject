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
