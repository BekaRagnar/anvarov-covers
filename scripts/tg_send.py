"""Send queued posts to Telegram (run by GitHub Actions).

For every queue/*.json that has no matching queue/*.result.json yet:
  {"chat_id": "@anvarov_si", "kind": "animation"|"video"|"photo",
   "media": "2026-11-24/1130_slug.mp4", "caption": "..."}
  or a slideshow post (Rich Message, Bot API 10.1+: article text + swipeable slideshow;
  falls back to an album automatically if Telegram rejects it):
  {"chat_id": "@anvarov_si", "kind": "slideshow",
   "media": ["2026-11-24/1400_slug/01.png", "..."], "caption": "plain post text"}
  or an album (carousel, 2-10 images; caption goes on the first one):
  {"chat_id": "@anvarov_si", "kind": "album",
   "media": ["2026-11-24/1400_slug/01.png", "..."], "caption": "..."}
sends the file from the repo via the Bot API and writes <name>.result.json:
  {"ok": true, "message_id": 47, "link": "https://t.me/anvarov_si/47"} or
  {"ok": false, "error": "..."}
The token comes from the TELEGRAM_BOT_TOKEN secret only.
"""
import glob
import json
import os
import subprocess
import sys

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
METHODS = {"animation": ("sendAnimation", "animation"),
           "video": ("sendVideo", "video"),
           "photo": ("sendPhoto", "photo")}


def send_album(job):
    files = job.get("media") or []
    if not isinstance(files, list) or not 2 <= len(files) <= 10:
        return {"ok": False, "error": "album needs 2-10 files in media"}
    for f in files:
        if not os.path.isfile(f):
            return {"ok": False, "error": f"file not found: {f}"}
    items = []
    for i, f in enumerate(files):
        it = {"type": "video" if str(f).lower().endswith((".mp4", ".mov")) else "photo", "media": f"attach://f{i}"}
        if it["type"] == "video":
            it["supports_streaming"] = True
        if i == 0 and job.get("caption"):
            it["caption"] = job["caption"]
        items.append(it)
    mfile = "/tmp/media.json"
    with open(mfile, "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False)
    cmd = ["curl", "-sS", "--max-time", "180",
           f"https://api.telegram.org/bot{TOKEN}/sendMediaGroup",
           "--form-string", f"chat_id={job.get('chat_id', '@anvarov_si')}",
           "-F", f"media=<{mfile}"]
    for i, f in enumerate(files):
        cmd += ["-F", f"f{i}=@{f}"]
    return cmd


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def slideshow_html(caption, n):
    """First line of the post -> bold lead, then the slideshow, then the rest as paragraphs."""
    lines = caption.strip().split("\n")
    head, rest = (lines[0], lines[1:]) if lines else ("", [])
    imgs = "".join(f'<img src="tg://photo?id=s{i}"/>' for i in range(n))
    paras, buf = [], []
    for ln in rest:
        if ln.strip():
            buf.append(_esc(ln))
        elif buf:
            paras.append("<p>" + "<br/>".join(buf) + "</p>")
            buf = []
    if buf:
        paras.append("<p>" + "<br/>".join(buf) + "</p>")
    return f"<p><b>{_esc(head)}</b></p><tg-slideshow>{imgs}</tg-slideshow>" + "".join(paras)


def send_slideshow(job):
    files = job.get("media") or []
    if not isinstance(files, list) or not 2 <= len(files) <= 20:
        return {"ok": False, "error": "slideshow needs 2-20 files in media"}
    for f in files:
        if not os.path.isfile(f):
            return {"ok": False, "error": f"file not found: {f}"}
    rich = {"html": slideshow_html(job.get("caption", ""), len(files)),
            "media": [{"id": f"s{i}", "media": {"type": "photo", "media": f"attach://f{i}"}}
                      for i in range(len(files))]}
    rfile = "/tmp/rich.json"
    with open(rfile, "w", encoding="utf-8") as fh:
        json.dump(rich, fh, ensure_ascii=False)
    cmd = ["curl", "-sS", "--max-time", "180",
           f"https://api.telegram.org/bot{TOKEN}/sendRichMessage",
           "--form-string", f"chat_id={job.get('chat_id', '@anvarov_si')}",
           "-F", f"rich_message=<{rfile}"]
    if job.get("disable_notification"):
        cmd += ["--form-string", "disable_notification=true"]
    for i, f in enumerate(files):
        cmd += ["-F", f"f{i}=@{f}"]
    return run(cmd)


def delete_message(chat_id, message_id):
    subprocess.run(["curl", "-sS", "--max-time", "60",
                    f"https://api.telegram.org/bot{TOKEN}/deleteMessage",
                    "--form-string", f"chat_id={chat_id}",
                    "--form-string", f"message_id={message_id}"], capture_output=True, text=True)


FOOTER = "@anvarov_si"


def with_footer(job):
    """Every post in @anvarov_si ends with the channel line (added if missing and it fits)."""
    cap = (job.get("caption") or "").rstrip()
    if job.get("chat_id", "@anvarov_si") != "@anvarov_si" or "@anvarov_si" in cap:
        return job
    new = (cap + "\n\n" + FOOTER) if cap else FOOTER
    limit = 4096 if job.get("kind") == "slideshow" else 1024
    return dict(job, caption=new) if len(new) <= limit else job


def send(job):
    job = with_footer(job)
    kind = job.get("kind", "animation")
    if kind == "slideshow":
        if not TOKEN:
            return {"ok": False, "error": "secret TELEGRAM_BOT_TOKEN is not set"}
        res = send_slideshow(job)
        if res.get("ok"):
            res["sent_as"] = "slideshow"
            return res
        if len(job.get("media") or []) > 10:
            job = dict(job, media=job["media"][:10])
        cmd = send_album(job)
        alb = cmd if isinstance(cmd, dict) else run(cmd)
        alb["sent_as"] = "album"
        alb["slideshow_error"] = res.get("error", "")
        return alb
    if kind == "album":
        if not TOKEN:
            return {"ok": False, "error": "secret TELEGRAM_BOT_TOKEN is not set"}
        cmd = send_album(job)
        if isinstance(cmd, dict):
            return cmd
        return run(cmd)
    if kind == "text":
        if not TOKEN:
            return {"ok": False, "error": "secret TELEGRAM_BOT_TOKEN is not set"}
        txt = "/tmp/text.txt"
        with open(txt, "w", encoding="utf-8") as f:
            f.write(job.get("caption") or job.get("text", ""))
        cmd = ["curl", "-sS", "--max-time", "60", f"https://api.telegram.org/bot{TOKEN}/sendMessage",
               "--form-string", f"chat_id={job.get('chat_id', '@anvarov_si')}", "-F", f"text=<{txt}",
               "--form-string", "disable_web_page_preview=true"]
        if job.get("format") == "html":
            cmd += ["--form-string", "parse_mode=HTML"]
        return run(cmd)
    if kind not in METHODS:
        return {"ok": False, "error": f"unknown kind {kind}"}
    if not TOKEN:
        return {"ok": False, "error": "secret TELEGRAM_BOT_TOKEN is not set"}
    media = job["media"]
    if not os.path.isfile(media):
        return {"ok": False, "error": f"file not found: {media}"}
    method, field = METHODS[kind]
    cap = "/tmp/caption.txt"
    with open(cap, "w", encoding="utf-8") as f:
        f.write(job.get("caption", ""))
    cmd = ["curl", "-sS", "--max-time", "120",
           f"https://api.telegram.org/bot{TOKEN}/{method}",
           "--form-string", f"chat_id={job.get('chat_id', '@anvarov_si')}",
           "-F", f"{field}=@{media}",
           "-F", f"caption=<{cap}"]
    if kind == "video":
        cmd += ["--form-string", "supports_streaming=true"]
    if job.get("format") == "html":
        cmd += ["--form-string", "parse_mode=HTML"]
    return run(cmd)


def run(cmd):
    out = subprocess.run(cmd, capture_output=True, text=True)
    try:
        r = json.loads(out.stdout)
    except ValueError:
        return {"ok": False, "error": (out.stderr or out.stdout)[:300].replace(TOKEN, "***")}
    if not r.get("ok"):
        return {"ok": False, "error": str(r.get("description", r))[:300]}
    msg = r["result"][0] if isinstance(r["result"], list) else r["result"]
    chat = msg.get("chat", {})
    res = {"ok": True, "message_id": msg["message_id"]}
    if chat.get("username"):
        res["link"] = f"https://t.me/{chat['username']}/{msg['message_id']}"
    return res


def main():
    done = 0
    for path in sorted(glob.glob("queue/*.json")):
        if path.endswith(".result.json"):
            continue
        result_path = path[:-5] + ".result.json"
        if os.path.exists(result_path):
            continue
        try:
            job = json.load(open(path, encoding="utf-8"))
            res = send(job)
            if res.get("ok") and job.get("test_delete"):
                delete_message(job.get("chat_id", "@anvarov_si"), res["message_id"])
                res["deleted"] = True
        except Exception as e:  # noqa: BLE001
            res = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
        if res.get("ok") and job.get("draft_for"):
            dp = "inbox/drafts.json"
            try:
                drafts = json.load(open(dp, encoding="utf-8"))
            except Exception:
                drafts = []
            drafts.append({"message_id": res["message_id"], "pending": job["draft_for"]})
            os.makedirs("inbox", exist_ok=True)
            json.dump(drafts[-50:], open(dp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(res, open(result_path, "w", encoding="utf-8"), ensure_ascii=False)
        print(path, "->", json.dumps(res, ensure_ascii=False))
        done += 1
    print("processed", done)


if __name__ == "__main__":
    sys.exit(main())
