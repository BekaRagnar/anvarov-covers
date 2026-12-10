"""Uzbek voice-over queue (GitHub Actions). For every ttsq/*.json without .result.json:
  {"provider": "gemini"|"elevenlabs", "text": "...", "voice": "Kore" | "<eleven voice_id>",
   "model": "<optional>", "style": "<optional delivery hint, gemini>", "out": "voice/x.wav|.mp3"}
Result: ttsq/<name>.result.json {"ok": true, "out": ..., "model": ...} or {"ok": false, "error": ...}
Keys only from env: GEMINI_API_KEY, ELEVENLABS_API_KEY.
"""
import base64, glob, io, json, os, urllib.error, urllib.request, wave

GEM = "https://generativelanguage.googleapis.com/v1beta"
GEM_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]


def post(url, body, headers, raw=False):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read() if raw else json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:400]}")


def write_clean_wav(raw, mime, out):
    """Gemini may return raw PCM (audio/L16;rate=24000) or a full WAV that carries trailing
    metadata chunks (SynthID/C2PA). Keep only the audio samples, so no metadata gets played as noise."""
    if raw[:4] == b"RIFF":
        with wave.open(io.BytesIO(raw)) as r:
            ch, sw, rate = r.getnchannels(), r.getsampwidth(), r.getframerate()
            pcm = r.readframes(r.getnframes())
    else:
        ch, sw, rate = 1, 2, 24000
        if "rate=" in mime:
            rate = int(mime.split("rate=")[1].split(";")[0])
        pcm = raw
    with wave.open(out, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(sw); w.setframerate(rate); w.writeframes(pcm)


def gemini(job):
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    voice = job.get("voice", "Kore")
    text = job["text"]
    if job.get("style"):
        text = f"{job['style']}: {text}"
    errs = []
    for m in ([job["model"]] if job.get("model") else GEM_MODELS):
        body = {"contents": [{"parts": [{"text": text}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
        try:
            d = post(f"{GEM}/models/{m}:generateContent", body, {"x-goog-api-key": key})
            part = d["candidates"][0]["content"]["parts"][0]["inlineData"]
            raw = base64.b64decode(part["data"])
            out = job["out"]
            os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
            write_clean_wav(raw, part.get("mimeType", ""), out)
            return m
        except Exception as e:
            errs.append(f"{m}: {e}")
    raise RuntimeError(" | ".join(errs))


def eleven(job):
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not key:
        raise RuntimeError("ELEVENLABS_API_KEY not set")
    model = job.get("model", "eleven_v3")
    audio = post(f"https://api.elevenlabs.io/v1/text-to-speech/{job['voice']}?output_format=mp3_44100_128",
                 {"text": job["text"], "model_id": model, "language_code": "uz"}, {"xi-api-key": key}, raw=True)
    os.makedirs(os.path.dirname(job["out"]) or ".", exist_ok=True)
    open(job["out"], "wb").write(audio)
    return model


def main():
    for p in sorted(glob.glob("ttsq/*.json")):
        if p.endswith(".result.json") or os.path.exists(p[:-5] + ".result.json"):
            continue
        job = json.load(open(p))
        try:
            m = eleven(job) if job.get("provider") == "elevenlabs" else gemini(job)
            res = {"ok": True, "out": job["out"], "model": m}
        except Exception as e:
            res = {"ok": False, "error": str(e)[:1500]}
        json.dump(res, open(p[:-5] + ".result.json", "w"), ensure_ascii=False, indent=1)
        print(p, res)


if __name__ == "__main__":
    main()
