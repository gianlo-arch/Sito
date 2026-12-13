#!/usr/bin/env python3
"""Scarica immagini a licenza libera da Wikimedia Commons per il videoclip.
Salva in assets/<tema>/ e registra autore/licenza in assets/credits.json."""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
# Wikimedia richiede un contatto nello User-Agent (https://w.wiki/4wJS):
#   python3 fetch_commons.py --contact tua@email.it   (oppure COMMONS_CONTACT=tua@email.it)
UA = "MusicVideoGenerator/1.0 (generative art script)"
if os.environ.get("COMMONS_CONTACT"):
    UA = f"MusicVideoGenerator/1.0 ({os.environ['COMMONS_CONTACT']})"
if "--contact" in sys.argv:
    UA = f"MusicVideoGenerator/1.0 ({sys.argv[sys.argv.index('--contact') + 1]})"
OK_LIC = re.compile(r"^(public domain|pd|cc0|cc[- ]by(-sa)?[- ]?\d)", re.I)

THEMES = {
    "piazza": ["Palazzo della Civiltà Italiana", "portico Bologna arches"],
    "statue": ["Achilles statue", "marble statue foot"],
    "razionale": ["Casa del Fascio Como", "EUR Rome architecture"],
    "circo": ["circus clowns vintage", "carousel night lights"],
    "mare": ["ocean liner night", "sea moon night"],
    "manichino": ["mannequin vintage", "plaster cast head sculpture"],
}


def api(params):
    params.update(format="json")
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for k in range(8):
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("retry-after", 10)) + 1)
    raise RuntimeError("rate limited")


def search(q, n=8):
    r = api(dict(action="query", generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6,
                 gsrlimit=n * 2, prop="imageinfo", iiprop="url|extmetadata|size", iiurlwidth=1920))
    pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if not OK_LIC.search(lic.strip()) or ii.get("width", 0) < 900 or ii.get("size", 0) > 12e6:
            continue
        artist = re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip()
        out.append(dict(title=p["title"], url=ii["url"], page=ii.get("descriptionurl"),
                        license=lic, artist=artist[:120]))
        if len(out) >= n:
            break
    return out


def thumb(url):
    url = url.split("?")[0]
    pre, name = url.rsplit("/", 1)
    return pre.replace("/commons/", "/commons/thumb/") + "/" + name + "/1280px-" + name


def dl(item, path):
    path = os.path.splitext(path)[0] + ".jpg"
    if os.path.exists(path):
        return True
    for k in range(6):
        try:
            req = urllib.request.Request(thumb(item["url"]), headers={"User-Agent": UA})
            data = urllib.request.urlopen(req, timeout=60).read(); time.sleep(10)
            from PIL import Image
            import io
            im = Image.open(io.BytesIO(data)).convert("RGB")
            im.thumbnail((2200, 2200))
            im.save(os.path.splitext(path)[0] + ".jpg", quality=90)
            return True
        except Exception as e:
            print("retry", e); time.sleep(int(getattr(e, "headers", {}).get("retry-after", 10) if hasattr(e, "headers") and e.headers else 10) + 1)
    return False


def main():
    credits = []
    jobs = []
    cache = os.path.join(OUT, "jobs.json")
    if os.path.exists(cache):
        jobs = [tuple(j) for j in json.load(open(cache))]
    for theme, qs in ([] if jobs else THEMES.items()):
        os.makedirs(os.path.join(OUT, theme), exist_ok=True)
        seen = set()
        for q in qs:
            time.sleep(3)
            try:
                items = search(q, 6)
            except Exception as e:
                print("search fail", q, e); continue
            for it in items:
                if it["title"] in seen:
                    continue
                seen.add(it["title"])
                ext = os.path.splitext(it["url"])[1].split("?")[0].lower() or ".jpg"
                name = re.sub(r"[^A-Za-z0-9]+", "_", it["title"][5:60]) + ext
                path = os.path.join(OUT, theme, name)
                jobs.append((it, path, theme))
    print(len(jobs), "immagini da scaricare")
    json.dump(jobs, open(os.path.join(OUT, "jobs.json"), "w"))
    # alterna i temi, così ogni tema riceve presto almeno qualche immagine
    snap = list(jobs)
    jobs = [(it, os.path.join(OUT, th, re.sub(r"[^A-Za-z0-9]+", "_", it["title"][5:60]) + ".jpg"), th) for it, _, th in snap]
    order = {j[1]: [x[1] for x in jobs if x[2] == j[2]].index(j[1]) for j in jobs}
    jobs.sort(key=lambda j: order[j[1]])
    res = []
    for j in jobs:
        res.append(dl(j[0], j[1]))
        print("ok" if res[-1] else "fail", j[2], flush=True)
    for (it, path, theme), ok in zip(jobs, res):
        if ok:
            credits.append(dict(file=os.path.relpath(os.path.splitext(path)[0] + ".jpg", HERE), **it))
    json.dump(credits, open(os.path.join(OUT, "credits.json"), "w"), indent=1, ensure_ascii=False)
    print(len(credits), "scaricate")


if __name__ == "__main__":
    main()
