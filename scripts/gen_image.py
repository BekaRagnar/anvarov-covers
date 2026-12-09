"""Image generation queue via Gemini API (Nano Banana). Runs in GitHub Actions.

For every imgq/*.json without a matching .result.json:
  {"action": "list_models"}                       -> result lists image-capable models
  {"prompt": "...", "out": "2026-12-10/0900_x_bg.png",
   "model": "<optional>", "aspect": "1:1"}         -> writes the image to `out`
Result: imgq/<name>.result.json  {"ok": true, "out": ..., "model": ...} or {"ok": false, "error": ...}
Daily cap: MAX_PER_DAY successful generations (UTC day), extra jobs fail with "daily limit".
"""
import base64
import datetime
import glob
import json
import os
import urllib.error
import urllib.request

KEY = os.environ.get("GEMINI_API_KEY", "")
API = "https://generativelanguage.googleapis.com/v1beta"
MAX_PER_DAY = int(os.environ.get("IMG_MAX_PER_DAY", "12"))
PREFERRED = ["nano-banana-3", "gemini-4", "gemini-3-pro-image", "gemini-3.1-flash-image"]


def call(method, path, body=None):
    req = urllib.request.Request(f"{API}/{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode()[:500]}")


def image_models():
    out, token = [], ""
    while True:
        data = call("GET", "models?pageSize=200" + (f"&pageToken={token}" if token else ""))
        for m in data.get("models", []):
            name = m["name"].split("/", 1)[1]
            text = (name + " " + m.get("displayName", "") + " " + m.get("description", "")).lower()
            if "image" in text or "banana" in text:
                out.append({"name": name, "displayName": m.get("displayName"),
                            "methods": m.get("supportedGenerationMethods")})
        token = data.get("nextPageToken")
        if not token:
            return out


def pick_model(models):
    names = [m["name"] for m in models if "generateContent" in (m.get("methods") or [])]
    for pref in PREFERRED:
        for n in names:
            if pref in n and "image" in n or pref in n and "banana" in n:
                return n
    return names[0] if names else None


def generated_today():
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    n = 0
    for f in glob.glob("imgq/*.result.json"):
        try:
            r = json.load(open(f))
            if r.get("ok") and r.get("day") == today and r.get("out"):
                n += 1
        except Exception:
            pass
    return n


def generate(job, cache):
    if generated_today() >= MAX_PER_DAY:
        return {"ok": False, "error": f"daily limit {MAX_PER_DAY} reached"}
    model = job.get("model")
    if not model:
        if "models" not in cache:
            cache["models"] = image_models()
        model = pick_model(cache["models"])
        if not model:
            return {"ok": False, "error": "no image model available for this key"}
    body = {"contents": [{"parts": [{"text": job["prompt"]}]}],
            "generationConfig": {"responseModalities": ["IMAGE"],
                                 "imageConfig": {"aspectRatio": job.get("aspect", "1:1")}}}
    data = call("POST", f"models/{model}:generateContent", body)
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                out = job["out"]
                os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
                open(out, "wb").write(base64.b64decode(inline["data"]))
                return {"ok": True, "out": out, "model": model,
                        "day": datetime.datetime.utcnow().strftime("%Y-%m-%d"),
                        "usage": data.get("usageMetadata")}
    return {"ok": False, "error": "no image in response: " + json.dumps(data)[:400], "model": model}


def main():
    if not KEY:
        print("GEMINI_API_KEY missing")
    cache = {}
    for f in sorted(glob.glob("imgq/*.json")):
        if f.endswith(".result.json"):
            continue
        res_path = f[:-5] + ".result.json"
        if os.path.exists(res_path):
            continue
        job = json.load(open(f, encoding="utf-8"))
        try:
            if not KEY:
                res = {"ok": False, "error": "GEMINI_API_KEY secret is not set"}
            elif job.get("action") == "list_models":
                models = image_models()
                res = {"ok": True, "models": models, "picked": pick_model(models)}
            else:
                res = generate(job, cache)
        except Exception as e:
            res = {"ok": False, "error": str(e)[:800]}
        json.dump(res, open(res_path, "w"), ensure_ascii=False, indent=1)
        print(f, "->", {k: v for k, v in res.items() if k != "models"})


if __name__ == "__main__":
    main()
