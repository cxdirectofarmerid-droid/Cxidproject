"""Fetch ST2023 Tahap I regency reports from BPS WebAPI and extract
Tabel 3.1 (pengelola UTP by kecamatan x age group).
usage: python3 -I run.py <workdir> <domain_id> [<domain_id> ...]
Writes <workdir>/out/<domain>.json with rows or an error. Deletes PDFs."""
import json, os, re, subprocess, sys, time, urllib.request, urllib.parse

KEY = os.environ["BPS_API_KEY"]
API = "https://webapi.bps.go.id/v1/api"
work = sys.argv[1]
os.makedirs(f"{work}/raw", exist_ok=True)
os.makedirs(f"{work}/pdf", exist_ok=True)

def get(url, tries=4, timeout=120):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            err = e
            time.sleep(3 * (i + 1))
    raise err

def api(path):
    return json.loads(get(f"{API}/{path}/key/{KEY}/"))

def find_pub(dom):
    kw = urllib.parse.quote("sensus pertanian")
    cands, allp = [], []
    for page in (1, 2, 3, 4):
        d = api(f"list/model/publication/lang/ind/domain/{dom}/keyword/{kw}/page/{page}")
        if not isinstance(d.get("data"), list):
            break
        for p in d["data"][1]:
            t = re.sub(r"\s+", " ", p["title"]).lower()
            if "2023" in t and re.search(r"tahap\s*(i|1)\b", t) and not re.search(r"tahap\s*(ii|2)\b", t) and "buklet" not in t \
               and "infografis" not in t and "pencacahan lengkap" in t:
                cands.append(p)
        allp += d["data"][1]
        if page >= d["data"][0]["pages"]:
            break
    if not cands:
        for p in allp:
            t = re.sub(r"\s+", " ", p["title"]).lower()
            if "pencacahan lengkap sensus pertanian" in t and not re.search(r"tahap\s*(ii|2)\b", t) \
               and not re.search(r"buklet|booklet|infografis|2013", t):
                cands.append(p)
    return cands

NUM = re.compile(r"^(\d+(?:\.\d{3})*|[-–])$")
HDR = re.compile(r"\((\d)\)")

def parse_page(txt):
    lines = txt.splitlines()
    hi = next((i for i, l in enumerate(lines) if "(1)" in l and "(9)" in l), None)
    if hi is None:
        return []
    cols = {int(m.group(1)): (m.start() + m.end()) / 2 for m in HDR.finditer(lines[hi])}
    if not all(k in cols for k in range(2, 10)):
        return []
    left = cols[2] - (cols[3] - cols[2]) * 0.6
    rows, cur = [], None
    def flush():
        if cur and cur["name"]:
            rows.append(cur)
    for l in lines[hi + 1:]:
        if not l.strip():
            continue
        name_toks, vals = [], {}
        for m in re.finditer(r"\S+", l):
            t, c = m.group(), (m.start() + m.end()) / 2
            if m.end() <= left:
                name_toks.append(t)
            elif NUM.match(t):
                k = min(range(2, 10), key=lambda k: abs(cols[k] - c))
                vals.setdefault(k, []).append(t)
        name = " ".join(name_toks).strip()
        if re.search(r"[A-Za-z]{2}", name):
            flush()
            code = ""
            mm = re.match(r"^(\d{3})\s+(.*)$", name)
            if mm:
                code, name = mm.group(1), mm.group(2)
            cur = {"code": code, "name": name, "v": vals}
        elif cur:
            for k, v in vals.items():
                cur["v"].setdefault(k, []).extend(v)
    flush()
    out = []
    for r in rows:
        if not all(k in r["v"] for k in range(2, 10)):
            continue
        v = []
        for k in range(2, 10):
            s = "".join(x for x in r["v"][k] if x not in "-–") or "0"
            v.append(int(s.replace(".", "")))
        out.append({"code": r["code"], "kecamatan": r["name"], "ages": v[:7], "total": v[7]})
    return out

def parse_pages(texts):
    seen, out = set(), []
    for t in texts:
        for r in parse_page(t):
            key = (r["code"], r["kecamatan"])
            if key not in seen:
                seen.add(key); out.append(r)
    return out

import html
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')

def candidate_pages(pdf):
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    pages = []
    alltxt = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout.split("\f")
    for p, t in enumerate(alltxt[:n], start=1):
        flat = re.sub(r"\s+", " ", t)
        if "(9)" in flat and re.search(r"Kelompok Umur|Age Group", flat, re.I) and re.search(r"Kecamatan|Distrik|Subdistrict|District", flat, re.I) \
           and not re.search(r"Daftar Tabel|List of Tables|\.{12,}", flat, re.I):
            bb = subprocess.run(["pdftotext", "-bbox", "-f", str(p), "-l", str(p), pdf, "-"], capture_output=True, text=True).stdout
            words = [[round(float(a), 1), round(float(b), 1), round(float(c), 1), round(float(d), 1), html.unescape(w)]
                     for a, b, c, d, w in WORD.findall(bb)]
            pages.append({"page": p, "text": flat, "words": words})
    return pages, n, sum(1 for _ in [0])

def do(dom):
    res = {"domain": dom}
    try:
        cands = find_pub(dom)
        if not cands:
            res["error"] = "no Tahap I publication found"; return res
        pub = cands[0]
        res["pub_id"], res["title"] = pub["pub_id"], pub["title"]
        v = api(f"view/model/publication/lang/ind/domain/{dom}/id/{pub['pub_id']}")
        pdf = f"{work}/pdf/{dom}.pdf"
        open(pdf, "wb").write(get(v["data"]["pdf"], timeout=400))
        txt = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
        res["text_chars"] = len(txt)
        res["pages"], res["n_pages"], _ = candidate_pages(pdf)
        os.remove(pdf)
        if not res["pages"]:
            res["error"] = "image-only PDF (no text layer)" if len(txt) < 60000 else "age table page not found"
    except Exception as e:
        res["error"] = f"{type(e).__name__}: {e}"
    return res

for dom in sys.argv[2:]:
    out = f"{work}/raw/{dom}.json"
    if os.path.exists(out) and "error" not in json.load(open(out)):
        continue
    time.sleep(2)
    r = do(dom)
    json.dump(r, open(out, "w"), ensure_ascii=False)
    print(dom, r.get("error") or f"{len(r['pages'])} candidate pages", flush=True)
