"""Unsplash photo queue (GitHub Actions). For every photoq/*.json without .result.json:
  {"query": "server room", "orientation": "squarish"|"landscape"|"portrait", "out": "photos/x.jpg", "pick": 0}
Result photoq/<name>.result.json:
  {"ok": true, "out", "id", "author", "author_url", "photo_url", "credit_uz", "alt"} or {"ok": false, "error"}
Follows Unsplash API guidelines: hotlink-free local copy, download endpoint pinged, author credited with UTM links.
Key only from env UNSPLASH_ACCESS_KEY.
"""
import glob, json, os, urllib.error, urllib.parse, urllib.request

API = "https://api.unsplash.com"
UTM = "utm_source=anvarov_si&utm_medium=referral"


def get(url, key, raw=False):
    req = urllib.request.Request(url, headers={"Authorization": f"Client-ID {key}", "Accept-Version": "v1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read() if raw else json.load(r)


def fetch(job, key):
    words = job["query"].split()
    tries = [(job["query"], job.get("orientation", "squarish")), (job["query"], None)]
    if len(words) > 2:
        tries += [(" ".join(words[:2]), None), (words[-1], None)]
    res = []
    for query, orient in tries:  # squarish + strict filter often returns nothing: relax step by step
        params = {"query": query, "per_page": 10, "content_filter": "high"}
        if orient:
            params["orientation"] = orient
        res = get(f"{API}/search/photos?{urllib.parse.urlencode(params)}", key)["results"]
        if res:
            break
    if not res:
        raise RuntimeError(f"no results for {job['query']!r}")
    ph = res[min(int(job.get("pick", 0)), len(res) - 1)]
    img_url = ph["urls"]["raw"] + "&w=1600&fm=jpg&q=85"
    data = urllib.request.urlopen(img_url, timeout=120).read()
    os.makedirs(os.path.dirname(job["out"]) or ".", exist_ok=True)
    open(job["out"], "wb").write(data)
    try:  # required by Unsplash guidelines when a photo is used
        get(ph["links"]["download_location"], key)
    except Exception:
        pass
    name = ph["user"]["name"]
    return {"ok": True, "out": job["out"], "id": ph["id"], "author": name,
            "author_url": f"{ph['user']['links']['html']}?{UTM}",
            "photo_url": f"{ph['links']['html']}?{UTM}",
            "credit_uz": f"📷 Foto: {name} / Unsplash",
            "alt": ph.get("alt_description") or ""}


def main():
    key = os.environ.get("UNSPLASH_ACCESS_KEY", "")
    for p in sorted(glob.glob("photoq/*.json")):
        if p.endswith(".result.json") or os.path.exists(p[:-5] + ".result.json"):
            continue
        job = json.load(open(p))
        try:
            if not key:
                raise RuntimeError("UNSPLASH_ACCESS_KEY not set")
            res = fetch(job, key)
        except urllib.error.HTTPError as e:
            res = {"ok": False, "error": f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}"}
        except Exception as e:
            res = {"ok": False, "error": str(e)[:500]}
        json.dump(res, open(p[:-5] + ".result.json", "w"), ensure_ascii=False, indent=1)
        print(p, res.get("ok"), res.get("error", res.get("author")))


if __name__ == "__main__":
    main()
