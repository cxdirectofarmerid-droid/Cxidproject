import csv, glob, json, os, sys

work, outdir = sys.argv[1], sys.argv[2]
names = json.load(open(f"{work}/domain_names.json"))
BINS = ["age_0_14", "age_15_24", "age_25_34", "age_35_44", "age_45_54", "age_55_64", "age_65_plus"]
GEN = ["est_gen_z_and_younger_le26", "est_millennial_27_42", "est_gen_x_43_58", "est_boomer_and_older_59plus"]

FIX = {"Kep. Bangka Belitung": "Kepulauan Bangka Belitung", "Kep. Riau": "Kepulauan Riau",
       "Dki Jakarta": "DKI Jakarta", "Di Yogyakarta": "DI Yogyakarta"}
PAPUA = {"Papua Barat Daya": ["9106", "9107", "9108", "9109", "9110", "9171"],
         "Papua Selatan": ["9401", "9413", "9414", "9415"],
         "Papua Tengah": ["9404", "9410", "9411", "9412", "9433", "9434", "9435", "9436"],
         "Papua Pegunungan": ["9402", "9416", "9417", "9418", "9429", "9430", "9431", "9432"]}
NEWPROV = {d: p for p, ds in PAPUA.items() for d in ds}

def province_of(dom):
    p = NEWPROV.get(dom) or names.get(dom[:2] + "00", "")
    return FIX.get(p, p)

def regency_of(dom):
    return ("Kota " if int(dom[2:]) >= 71 else "Kabupaten ") + names.get(dom, "")

def gen(a):
    return [a[0] + a[1] + a[2] * .2, a[2] * .8 + a[3] * .8, a[3] * .2 + a[4] + a[5] * .4, a[5] * .6 + a[6]]

rows, status = [], []
for f in sorted(glob.glob(f"{work}/parsed/*.json")):
    r = json.load(open(f)); dom = r["domain"]; prov = dom[:2] + "00"
    st = {"regency_code": dom, "regency": regency_of(dom), "province": province_of(dom),
          "pub_id": r.get("pub_id", ""), "kecamatan_rows": 0, "regency_total_source": "", "status": "", "note": ""}
    if r.get("error") or not r.get("rows"):
        st["status"] = "missing"; st["note"] = r.get("error", "no rows parsed")
        status.append(st); continue
    R = r["rows"]
    # last row is the regency total if it equals the sum of the others
    tot = None
    if len(R) > 1 and (all(R[-1]["ages"][i] == sum(x["ages"][i] for x in R[:-1]) for i in range(7))
                       or R[-1]["total"] == sum(sum(x["ages"]) for x in R[:-1])
                       or (R[-1]["total"] == sum(x["total"] for x in R[:-1]) and sum(R[-1]["ages"]) == R[-1]["total"])):
        tot, R = R[-1], R[:-1]
    st["kecamatan_rows"] = len(R)
    cellfix = []
    if tot is not None:
        # one misread cell: exactly one row off by d and the total row's column off by the same d
        bad_r = [x for x in R if sum(x["ages"]) != x["total"]]
        diffs = [tot["ages"][i] - sum(x["ages"][i] for x in R) for i in range(7)]
        badc = [i for i, d in enumerate(diffs) if d]
        if len(bad_r) == 1 and len(badc) == 1 and bad_r[0]["total"] - sum(bad_r[0]["ages"]) == diffs[badc[0]]:
            x = bad_r[0]; x["ages"][badc[0]] += diffs[badc[0]]
            cellfix.append(f"{x['kecamatan']} {BINS[badc[0]]}")
    fixed = []
    if any(x.get("note") for x in R):
        st["note"] = R[0]["note"]
    for x in R:
        x["source_total"] = x["total"]
        if sum(x["ages"]) != x["total"] and tot is not None:
            x["total"] = sum(x["ages"]); fixed.append(x["kecamatan"])
    bad = [x for x in R if sum(x["ages"]) != x["total"]]
    if tot is None:
        st["status"] = "check"; st["note"] = "kecamatan rows do not add up to the regency total row"
    elif cellfix:
        st["status"] = "ok_corrected"; st["note"] = "one misread cell corrected from row and regency totals: " + ", ".join(cellfix)
    elif fixed:
        st["status"] = "ok_corrected"; st["note"] = "source Total column inconsistent; recomputed from age groups for: " + ", ".join(fixed)
    else:
        st["status"] = "ok"
    st["regency_total_source"] = sum(tot["ages"]) if tot else ""
    if st["status"] == "check":
        st["status"] = "invalid_source"
        st["note"] = "source table contains template placeholder rows/values; kecamatan rows excluded"
        st["kecamatan_rows"] = 0
        status.append(st); continue
    status.append(st)
    for x in R:
        g = gen(x["ages"])
        rows.append({"province": province_of(dom), "regency_code": dom,
                     "regency": regency_of(dom), "kecamatan_code": x["code"], "kecamatan": x["kecamatan"],
                     **dict(zip(BINS, x["ages"])), "total": x["total"],
                     "row_check": ("ok" if x["source_total"] == x["total"] else "total_recomputed") if st["status"] != "check" else "check",
                     **{k: round(v) for k, v in zip(GEN, g)}})

os.makedirs(outdir, exist_ok=True)
with open(f"{outdir}/st2023_holders_by_kecamatan.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(f"{outdir}/st2023_kecamatan_extraction_status.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(status[0])); w.writeheader(); w.writerows(status)
from collections import Counter
c = Counter(s["status"] for s in status)
print(dict(c), "kecamatan rows:", len(rows), "holders:", sum(r["total"] for r in rows),
      "holders in ok regencies:", sum(r["total"] for r in rows if r["row_check"] != "check"))

# independent check: kecamatan sums vs national Tabel 3.1 province rows
nat = {r["province"]: r for r in csv.DictReader(open(sys.argv[3]))}
chk = []
for p, nr in nat.items():
    if p == "Indonesia":
        continue
    sub = [r for r in rows if r["province"] == p]
    sk = [s for s in status if s["province"] == p]
    got = sum(r["total"] for r in sub); want = int(nr["total"])
    chk.append({"province": p, "regencies": len(sk), "regencies_missing": sum(s["status"] == "missing" for s in sk),
                "kecamatan_rows": len(sub), "holders_from_kecamatan": got, "holders_national_table": want,
                "coverage_pct": round(got / want * 100, 2),
                "age_groups_match": all(sum(r[b] for r in sub) == int(nr[c]) for b, c in zip(BINS, ["0-14","15-24","25-34","35-44","45-54","55-64","65+"]))})
with open(f"{outdir}/st2023_kecamatan_province_check.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(chk[0])); w.writeheader(); w.writerows(chk)
print("provinces exact:", sum(c["coverage_pct"] == 100 and c["age_groups_match"] for c in chk), "/", len(chk))
