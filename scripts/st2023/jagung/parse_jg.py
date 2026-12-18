"""Parse ST2023 Tahap II (UTP Tanaman Pangan) corn tables by kecamatan.
raw/<dom>.json (word boxes of candidate pages) -> parsed/<dom>.json
Tables: 'Rumah Tangga Usaha Tanaman Jagung Menurut Kecamatan ... Subsektor, dan Jenis Tanaman' (households)
        'Usaha Pertanian Perorangan Tanaman Jagung Menurut Kecamatan ... Subsektor, dan Jenis Tanaman' (UTP)
Columns: (2) jagung TP+horti, (3) jagung TP, (4) hibrida, (5) komposit, (6) lokal,
         (7) jagung horti, (8) manis, (9) baby corn."""
import glob, json, os, re, sys

work = sys.argv[1]
os.makedirs(f"{work}/parsed", exist_ok=True)
NUM = re.compile(r"^(\d+(?:[.,]\d{3})*|[-–—]|NA)$")
COLS = {2: "jagung_total", 3: "jagung_tp", 4: "hibrida", 5: "komposit", 6: "lokal",
        7: "jagung_horti", 8: "jagung_manis", 9: "baby_corn"}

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

def join_spaced(tokens):
    out, run = [], []
    for t in tokens + [""]:
        if len(t) == 1 and t.isalpha():
            run.append(t); continue
        if run:
            out.append("".join(run)); run = []
        if t:
            out.append(t)
    return out

def is_header(l):
    ks = {}
    for w in l["w"]:
        m = re.fullmatch(r"\((\d)\)", w[4])
        if m:
            ks[int(m.group(1))] = (w[0] + w[2]) / 2
    return ks if 1 in ks and len([k for k in ks if k >= 2]) >= 3 else None

def parse_page(p):
    """list of (rows, cols) segments: a page may stack both halves of a table, each under its own header"""
    lines = lines_of(p["words"])
    idx = [i for i, l in enumerate(lines) if is_header(l)]
    segs = []
    for a, b in zip(idx, idx[1:] + [len(lines)]):
        rows, cols = parse_segment(lines[a:b])
        if rows:
            segs.append((rows, cols))
    return segs

def parse_segment(lines):
    hdr, cols = None, {}
    for i, l in enumerate(lines):
        ks = {}
        for w in l["w"]:
            m = re.fullmatch(r"\((\d)\)", w[4])
            if m:
                ks[int(m.group(1))] = (w[0] + w[2]) / 2
        if 1 in ks and len([k for k in ks if k >= 2]) >= 3:
            hdr, cols = i, {k: v for k, v in ks.items() if k >= 2}
            break
    if hdr is None:
        return [], {}
    keys = sorted(cols)
    gap = min(cols[b] - cols[a] for a, b in zip(keys, keys[1:]))
    left = cols[keys[0]] - gap * 0.75
    need = len(keys)
    out, pending, pend_vals = [], "", None
    for l in lines[hdr + 1:]:
        # re-join split thousands: "2" ".170" -> "2.170"
        ws = []
        for w in l["w"]:
            if ws and re.fullmatch(r"[.,]\d{3}", w[4]) and re.fullmatch(r"\d{1,3}(?:[.,]\d{3})*", ws[-1][4]) and w[0] - ws[-1][2] < 6:
                ws[-1] = [ws[-1][0], ws[-1][1], w[2], ws[-1][3], ws[-1][4] + w[4]]
            else:
                ws.append(list(w))
        name, vals = [], {}
        for w in ws:
            t, xc = w[4], (w[0] + w[2]) / 2
            if w[2] <= left + 2:
                name.append(t)
            elif NUM.match(t):
                k = min(keys, key=lambda k: abs(cols[k] - xc))
                if abs(cols[k] - xc) < gap * 0.75:
                    vals.setdefault(k, []).append(t)
        name = [t for t in join_spaced(name) if not (len(t) <= 3 and not re.match(r"^[A-Z0-9(]", t)) and not re.search(r"//|:|^\.|\.[a-z]{1,3}$", t)]
        name = " ".join(name).strip()
        if not re.search(r"[A-Za-z]{2}", name) or re.search(r"Complete Enumeration|Sensus Pertanian|https?:|Census|Catatan|Note", name):
            name = ""
        if not name and len(vals) >= need and pending:
            name, pending = pending, ""
        elif not name and len(vals) >= max(2, need - 1):
            pend_vals = vals; continue
        if name and pend_vals:
            merged = {k: list(v) for k, v in pend_vals.items()}
            for k, v in vals.items():
                merged.setdefault(k, v)
            if len(merged) >= need and len(vals) < need:
                vals = merged
            pend_vals = None
        if len(vals) >= need or (name and len(vals) == need - 1 and need >= 4):
            full = (pending + " " + name).strip(); pending = ""
            if not full:
                continue
            full = re.sub(r"^\d{1,2}\.\s*", "", full)
            code = ""
            m = re.match(r"^(\d{3})\s+(.*)$", full)
            if m:
                code, full = m.group(1), m.group(2)
            v = {}
            for k in keys:
                if k not in vals:
                    v[k] = None; continue
                if "NA" in vals[k]:
                    v[k] = "NA"; continue
                s = "".join(x for x in vals[k] if x not in "-–—") or "0"
                v[k] = int(re.sub(r"[.,]", "", s))
            out.append({"code": code, "kecamatan": full, "v": v})
        elif name and not vals:
            pending = (pending + " " + name).strip()
    return out, cols

def kind_of(p):
    t = p["text"]
    if not re.search(r"Subsektor|Subsector", t, re.I):
        main = None
    elif re.search(r"Rumah Tangga Usaha Tanaman Jagung Menurut (Kecamatan|Distrik)", t, re.I):
        main = "rt"
    elif re.search(r"Usaha Pertanian Perorangan Tanaman Jagung Menurut (Kecamatan|Distrik)", t, re.I):
        main = "utp"
    else:
        main = None
    if main:
        return main
    if re.search(r"Lanjutan Tabel|Continued Table", t, re.I):
        return "cont"
    return None

def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())

stats = {}
for f in sorted(glob.glob(f"{work}/raw/*.json")):
    r = json.load(open(f))
    res = {k: r.get(k) for k in ("domain", "pub_id", "title", "error")}
    if not r.get("error"):
        tables, cur, last, num = {"rt": [], "utp": []}, None, None, None
        for p in sorted(r["pages"], key=lambda p: p["page"]):
            k = kind_of(p)
            if k in ("rt", "utp"):
                cur = k
                m = re.search(r"Tabel\s*(\d+(?:\.\d+)+)", p["text"])
                num = m.group(1) if m else None
            elif k == "cont" and cur and last == p["page"] - 1 and re.search(r"Jagung", p["text"]) \
                    and not re.search(r"Palawija", p["text"], re.I) \
                    and (num is None or re.search(r"(Continued Table|Lanjutan Tabel)\s*/?\s*(Continued Table)?\s*" + re.escape(num) + r"\b", p["text"], re.I)):
                pass
            else:
                cur = None
            if cur:
                tables[cur].append(p); last = p["page"]
        for t in ("rt", "utp"):
            rows, order, colset = {}, [], set()
            first = None
            for p in tables[t]:
              for rr, cols in parse_page(p):
                seen_n = {}
                for x in rr:
                    b = norm(x["kecamatan"]); seen_n[b] = seen_n.get(b, 0) + 1
                    x["_key"] = f"{b}#{seen_n[b]}"
                if first is None:
                    first = [x["_key"] for x in rr]
                elif len(rr) == len(first) and [x["_key"] for x in rr] != first:
                    # same table continued with the same row order: align by position
                    for x, k in zip(rr, first):
                        x["kecamatan_alt"] = x["kecamatan"]; x["_key"] = k
                colset |= set(cols)
                for x in rr:
                    key = x["_key"]
                    if key not in rows:
                        rows[key] = {"code": x["code"], "kecamatan": x["kecamatan"], "v": {}}; order.append(key)
                    for c, val in x["v"].items():
                        if c in rows[key]["v"] and rows[key]["v"][c] != val:
                            rows[key].setdefault("conflict", []).append(c)
                        rows[key]["v"].setdefault(c, val)
            res[t] = {"pages": [p["page"] for p in tables[t]], "cols": sorted(colset),
                      "rows": [{"code": rows[k]["code"], "kecamatan": rows[k]["kecamatan"],
                                **{COLS[c]: rows[k]["v"].get(c) for c in COLS},
                                **({"conflict": rows[k]["conflict"]} if rows[k].get("conflict") else {})} for k in order]}
        if not res["utp"]["rows"] and not res["rt"]["rows"]:
            res["error"] = "corn tables found but no rows parsed" if tables["utp"] or tables["rt"] else "corn by kecamatan table not found"
    json.dump(res, open(f"{work}/parsed/{r['domain']}.json", "w"), ensure_ascii=False)
    key = (res.get("error") or "parsed")
    stats[key] = stats.get(key, 0) + 1
print(stats)
