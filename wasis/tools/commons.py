"""Wikimedia Commons photo queue for WasIs (runs in GitHub Actions).

wasis/photoq/<name>.json without <name>.result.json:
  {"query": "Nokia 3310", "limit": 9}
      -> contact sheet wasis/photoq/<name>.jpg + result.items [{n, title, license, author, page, w, h}]
  {"title": "File:Example.jpg", "out": "wasis/photos/x.jpg", "width": 1920}
      -> downloads the photo; result has license, author, page
Only CC0 / public domain / CC BY / CC BY-SA files are accepted.
"""
import glob, html, io, json, os, re, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "WasIsBot/1.0 (https://github.com/BekaRagnar/anvarov-covers)"}
OK = re.compile(r"^(cc0|public domain|pd\b|cc by(-sa)? \d)", re.I)

STATS = {}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1:
                raise
            time.sleep(20 * (i + 1))


def info(params, width):
    q = {"action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
         "iiprop": "url|size|mime|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist", "iiurlwidth": width, **params}
    out = []
    for i in range(3):  # Commons sometimes answers 200 with an error or an empty body when it is busy
        data = json.loads(get(API + "?" + urllib.parse.urlencode(q)))
        pages = data.get("query", {}).get("pages", [])
        if pages or i == 2:
            break
        time.sleep(15 * (i + 1))
    STATS.update(raw="" if pages else json.dumps(data)[:300], pages=len(pages), no_info=0, mime=0, licence=[])
    for p in pages:
        ii = (p.get("imageinfo") or [None])[0]
        if not ii:
            STATS["no_info"] += 1
            continue
        if ii.get("mime") not in ("image/jpeg", "image/png"):
            STATS["mime"] += 1
            continue
        m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "")
        if not OK.match(lic):
            STATS["licence"].append(lic)
            continue
        au = html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", ""))).strip()
        out.append({"title": p["title"], "license": lic, "author": au[:80], "page": ii["descriptionurl"],
                    "w": ii["width"], "h": ii["height"], "index": p.get("index", 0),
                    "thumb": ii.get("thumburl") or ii["url"], "url": ii["url"]})
    return sorted(out, key=lambda x: x["index"])


def run(job, stem):
    if job.get("query"):
        words, items, log = job["query"].split(), [], []
        for n in range(len(words), max(0, len(words) - 2), -1):  # relax: drop the last words
            q = " ".join(words[:n])
            found = info({"generator": "search", "gsrnamespace": 6, "gsrlimit": 30, "gsrsearch": q}, 500)
            log.append(f"{q}: {STATS}")
            items = [i for i in found if min(i["w"], i["h"]) >= 600][: int(job.get("limit", 9))]
            if items:
                break
        if not items:
            return {"ok": False, "error": "no free photos found", "log": log}
        sheet = Image.new("RGB", (1260, 340 * ((len(items) + 2) // 3)), "white")
        for n, it in enumerate(items, 1):
            im = Image.open(io.BytesIO(get(it["thumb"]))).convert("RGB")
            im.thumbnail((410, 310))
            x, y = (n - 1) % 3 * 420 + 5, (n - 1) // 3 * 340 + 25
            sheet.paste(im, (x, y))
            ImageDraw.Draw(sheet).text((x, y - 18), f"{n}. {it['title'][5:60]}", fill="black")
            it["n"] = n
            time.sleep(1.5)
        sheet.save(stem + ".jpg", quality=85)
        for it in items:
            for k in ("thumb", "url", "index"):
                it.pop(k)
        return {"ok": True, "sheet": stem + ".jpg", "items": items}
    items = info({"titles": job["title"]}, int(job.get("width", 1920)))
    if not items:
        return {"ok": False, "error": "file not found or licence not allowed"}
    it = items[0]
    out = os.path.normpath(job["out"])
    if not out.startswith("wasis/photos/"):
        return {"ok": False, "error": "out must be inside wasis/photos/"}
    im = Image.open(io.BytesIO(get(it["thumb"]))).convert("RGB")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=90)
    return {"ok": True, "out": out, "size": im.size, **{k: it[k] for k in ("title", "license", "author", "page")}}


for p in sorted(glob.glob("wasis/photoq/*.json")):
    if p.endswith(".result.json") or os.path.exists(p[:-5] + ".result.json"):
        continue
    try:
        res = run(json.load(open(p, encoding="utf-8")), p[:-5])
    except Exception as e:  # noqa: BLE001
        res = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    json.dump(res, open(p[:-5] + ".result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(p, res.get("ok"), res.get("error", ""))
    time.sleep(3)
