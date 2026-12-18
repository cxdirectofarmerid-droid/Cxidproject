import csv, glob, json, os, re, sys

work, outdir = sys.argv[1], sys.argv[2]
names = json.load(open(f"{work}/domain_names.json"))
C = ["jagung_total", "jagung_tp", "hibrida", "komposit", "lokal", "jagung_horti", "jagung_manis", "baby_corn"]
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

def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())

def num(v):
    return v if isinstance(v, int) else 0

def row_ok(x):
    """consistency within a row; None (column absent) and NA (withheld) are skipped"""
    v = {k: x[k] for k in C}
    if not isinstance(v["jagung_total"], int):
        return v["jagung_total"] == "NA"
    def chk(parent, kids):
        if not isinstance(v[parent], int) or any(not isinstance(v[k], int) for k in kids):
            return True
        return max(v[k] for k in kids) <= v[parent] <= sum(v[k] for k in kids)
    return chk("jagung_total", ["jagung_tp", "jagung_horti"]) and chk("jagung_tp", ["hibrida", "komposit", "lokal"]) \
        and chk("jagung_horti", ["jagung_manis", "baby_corn"])

def split_total(R):
    """return (kecamatan rows, total row or None, mismatching columns)"""
    if len(R) < 2:
        return R, None, C
    t, o = R[-1], R[:-1]
    bad = [k for k in C if num(t[k]) != sum(num(x[k]) for x in o) and not any(x[k] == "NA" for x in o + [t])
           and not all(x[k] is None for x in o + [t])]
    if num(t["jagung_total"]) == sum(num(x["jagung_total"]) for x in o) and isinstance(t["jagung_total"], int):
        return o, t, bad
    return R, None, C

rows, status = [], []
for f in sorted(glob.glob(f"{work}/parsed/*.json")):
    r = json.load(open(f)); dom = r["domain"]
    st = {"regency_code": dom, "regency": regency_of(dom), "province": province_of(dom), "pub_id": r.get("pub_id") or "",
          "kecamatan_rows": 0, "utp_jagung_regency_total": "", "rt_jagung_regency_total": "", "status": "", "note": ""}
    if r.get("error"):
        st["status"] = "missing"; st["note"] = r["error"]; status.append(st); continue
    tabs, notes = {}, []
    for t in ("utp", "rt"):
        R = r.get(t, {}).get("rows", [])
        o, tot, bad = split_total(R)
        tabs[t] = (o, tot, bad)
        if not R:
            notes.append(f"{t}: table not parsed")
        elif tot is None:
            notes.append(f"{t}: kecamatan rows do not add up to the regency total row")
        elif bad:
            notes.append(f"{t}: columns off vs total row: " + ", ".join(bad))
        badrows = [x["kecamatan"] for x in o if not row_ok(x)]
        if badrows:
            notes.append(f"{t}: inconsistent rows: " + ", ".join(badrows[:6]))
        if tot:
            st[f"{t}_jagung_regency_total"] = tot["jagung_total"]
    u, rt = tabs["utp"][0], {norm(x["kecamatan"]): x for x in tabs["rt"][0]}
    if not u:
        u = tabs["rt"][0]
    st["kecamatan_rows"] = len(u)
    st["status"] = "ok" if not notes else ("check" if tabs["utp"][1] is None or tabs["rt"][1] is None else "ok_with_notes")
    st["note"] = "; ".join(notes)
    status.append(st)
    for x in u:
        h = rt.get(norm(x["kecamatan"]))
        rows.append({"province": st["province"], "regency_code": dom, "regency": st["regency"],
                     "kecamatan_code": x["code"], "kecamatan": x["kecamatan"],
                     **({f"utp_{k}": x[k] for k in C} if r.get("utp", {}).get("rows") else {f"utp_{k}": "" for k in C}),
                     **{f"rt_{k}": (h[k] if h else "") for k in C},
                     "check": ("ok" if row_ok(x) and (h is None or row_ok(h)) else "total_ok") if st["status"] == "ok"
                              else "total_ok" if st["status"] == "ok_with_notes" else "check"})

os.makedirs(outdir, exist_ok=True)
with open(f"{outdir}/st2023_petani_jagung_by_kecamatan.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(f"{outdir}/st2023_jagung_extraction_status.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(status[0])); w.writeheader(); w.writerows(status)
from collections import Counter
print(dict(Counter(s["status"] for s in status)), "kecamatan rows:", len(rows),
      "UTP jagung:", sum(num(x["utp_jagung_total"]) for x in rows),
      "UTP jagung (ok rows):", sum(num(x["utp_jagung_total"]) for x in rows if x["check"] == "ok"))
