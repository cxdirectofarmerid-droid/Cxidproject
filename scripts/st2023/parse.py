"""Offline parser: raw/<dom>.json (word boxes) -> parsed/<dom>.json rows.
Picks the pengelola (holder) table, not the household-head table."""
import glob, json, os, re, sys

work = sys.argv[1]
os.makedirs(f"{work}/parsed", exist_ok=True)
NUM = re.compile(r"^(\d+(?:[.,]\d{3})*|[-–—])$")

def is_holder_page(p):
    t = p["text"]
    if re.search(r"(Lanjutan Tabel|Continued Table)\s*/?\s*(Continued Table)?\s*3\.1\b", t, re.I):
        return True
    if re.search(r"Rumah Tangga|Household", t, re.I) and not re.search(r"Pengelola|Holder", t, re.I):
        return False
    # title of the household-head table also mentions "Kepala Rumah Tangga"
    if re.search(r"Kepala Rumah Tangga|Households? Heads?", t, re.I):
        return False
    return bool(re.search(r"Pengelola|Holder", t, re.I))

def lines_of(words, tol=2.5):
    ws = sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    lines = []
    for w in ws:
        yc = (w[1] + w[3]) / 2
        if lines and abs(lines[-1]["y"] - yc) <= tol:
            lines[-1]["w"].append(w)
        else:
            lines.append({"y": yc, "w": [w]})
    for l in lines:
        l["w"].sort(key=lambda w: w[0])
    return lines

def parse_page(p):
    lines = lines_of(p["words"])
    hdr = None
    for i, l in enumerate(lines):
        toks = {w[4]: w for w in l["w"]}
        if all(f"({k})" in toks for k in range(2, 10)):
            hdr = i; merged024 = False
            cols = {k: (toks[f"({k})"][0] + toks[f"({k})"][2]) / 2 for k in range(2, 10)}
            break
        if all(f"({k})" in toks for k in (2, 3, 4, 5, 6, 7, 9)) and "(8)" not in toks:
            # variant: single "<24" column instead of 0-14 and 15-24; columns shift by one
            hdr = i; merged024 = True
            c = {k: (toks[f"({k})"][0] + toks[f"({k})"][2]) / 2 for k in (2, 3, 4, 5, 6, 7, 9)}
            cols = {2: c[2] - (c[3] - c[2]), 3: c[2], 4: c[3], 5: c[4], 6: c[5], 7: c[6], 8: c[7], 9: c[9]}
            break
    if hdr is None:
        return [], "no (1)..(9) header"
    gap = min(cols[k + 1] - cols[k] for k in range(2, 9))
    left = cols[2] - gap * 0.75
    out, pending, pend_vals = [], "", None
    for l in lines[hdr + 1:]:
        name, vals = [], {}
        for w in l["w"]:
            t, xc = w[4], (w[0] + w[2]) / 2
            if w[2] <= left + 2:
                name.append(t)
            elif NUM.match(t):
                k = min(range(2, 10), key=lambda k: abs(cols[k] - xc))
                if abs(cols[k] - xc) < gap * 0.75:
                    vals.setdefault(k, []).append(t)
        # re-join letter-spaced names ("S a l a m" -> "Salam")
        j, run = [], []
        for t in name + [""]:
            if len(t) == 1 and t.isalpha():
                run.append(t); continue
            if run:
                j.append("".join(run)) if len(run) > 1 else j.append(run[0]); run = []
            if t:
                j.append(t)
        name = " ".join(j).strip()
        if not re.search(r"[A-Za-z]{2}", name):
            name = ""
        if not name and len(vals) >= 7 and pending:
            name, pending = pending, ""
        elif not name and len(vals) >= 5:
            pend_vals = vals
            continue
        if name and pend_vals:
            merged = {k: list(v) for k, v in pend_vals.items()}
            for k, v in vals.items():
                if k not in merged:
                    merged[k] = v
            if len(merged) >= 7 and len(vals) < 7:
                vals = merged
            pend_vals = None
        if len(vals) >= 7:
            full = (pending + " " + name).strip()
            pending = ""
            if not full:
                continue
            v = []
            for k in range(2, 10):
                parts = vals.get(k, ["-"])
                s = "".join(x for x in parts if x not in "-–—") or "0"
                v.append(int(re.sub(r"[.,]", "", s)))
            code = ""
            full = re.sub(r"^\d{1,2}\.\s*", "", full)
            m = re.match(r"^(\d{3})\s+(.*)$", full)
            if m:
                code, full = m.group(1), m.group(2)
            out.append({"code": code, "kecamatan": full, "ages": v[:7], "total": v[7], **({"note": "source has one <24 column; stored under 15-24"} if merged024 else {})})
        elif name and not vals:
            if re.search(r"Complete Enumeration|Sensus Pertanian|https?:|Census", name):
                continue
            pending = (pending + " " + name).strip()
    return out, ""

stats = {}
for f in sorted(glob.glob(f"{work}/raw/*.json")):
    r = json.load(open(f))
    res = {k: r.get(k) for k in ("domain", "pub_id", "title", "error")}
    if not r.get("error"):
        pages = [p for p in r["pages"] if is_holder_page(p)]
        rows, seen, notes = [], set(), []
        for p in pages:
            rr, note = parse_page(p)
            if note:
                notes.append(f"p{p['page']}: {note}")
            for x in rr:
                key = (x["kecamatan"].lower(), tuple(x["ages"]), x["total"])
                if key not in seen:
                    seen.add(key); rows.append(x)
        res["rows"], res["holder_pages"] = rows, [p["page"] for p in pages]
        if not pages:
            res["error"] = "holder age table not found"
        elif not rows:
            res["error"] = "table found but no rows parsed; " + "; ".join(notes)
    json.dump(res, open(f"{work}/parsed/{r['domain']}.json", "w"), ensure_ascii=False)
    key = res.get("error") or "parsed"
    stats[key.split(";")[0]] = stats.get(key.split(";")[0], 0) + 1
print(stats)
