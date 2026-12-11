"""Telegram bot inbox (GitHub Actions, every ~5 min).

- Pulls new bot updates (getUpdates, offset in inbox/offset.txt).
- Owner lock: the first private chat that writes to the bot becomes inbox/owner.json; others are ignored.
- Owner messages -> inbox/msg_<update_id>.json (+ media in inbox/files/, Bot API limit 20 MB).
- Approvals: owner replies "ok"/"ок"/"да"/"ha"/"+" (to a draft, or plain = latest draft)
  -> pending/<file>.json gets "approved": true; bot confirms. Other replies to a draft are saved
  as edit requests ("kind": "edit", "draft_for": ...), handled by the hourly Claude task.
Token only from env TELEGRAM_BOT_TOKEN.
"""
import json, os, re, sys, urllib.parse, urllib.request

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
API = f"https://api.telegram.org/bot{TOKEN}"
OK_WORDS = {"ok", "ок", "окей", "okay", "да", "ha", "xa", "+", "👍", "publish", "публикуй", "tasdiq"}


def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(f"{API}/{method}", data=data, timeout=60) as r:
        return json.load(r)


def load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def save(p, obj):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def download(file_id, stem):
    try:
        f = call("getFile", file_id=file_id)["result"]
    except Exception as e:  # >20 MB or other error
        return {"error": str(e)[:200]}
    path = f["file_path"]
    ext = os.path.splitext(path)[1] or ".bin"
    out = f"inbox/files/{stem}{ext}"
    os.makedirs("inbox/files", exist_ok=True)
    urllib.request.urlretrieve(f"https://api.telegram.org/file/bot{TOKEN}/{path}", out)
    return {"path": out}


def latest_unapproved(drafts):
    for d in reversed(drafts):
        pj = load(d["pending"], None)
        if pj is not None and not pj.get("approved"):
            return d
    return None


def main():
    if not TOKEN:
        print("no token"); return
    if not os.path.exists("inbox/bot.json"):
        me = call("getMe").get("result", {})
        save("inbox/bot.json", {"username": me.get("username"), "name": me.get("first_name")})
    offset = int(open("inbox/offset.txt").read().strip()) if os.path.exists("inbox/offset.txt") else 0
    res = call("getUpdates", offset=offset, timeout=0, allowed_updates=json.dumps(["message"]))
    if not res.get("ok"):
        print("getUpdates failed", res); sys.exit(1)
    owner = load("inbox/owner.json", None)
    drafts = load("inbox/drafts.json", [])
    for up in res["result"]:
        offset = up["update_id"] + 1
        m = up.get("message")
        if not m or m["chat"]["type"] != "private":
            continue
        if owner is None:
            owner = {"chat_id": m["chat"]["id"], "username": m["from"].get("username"), "name": m["from"].get("first_name")}
            save("inbox/owner.json", owner)
            call("sendMessage", chat_id=owner["chat_id"], text="✅ Bot ulandi. Yangiliklarni shu yerga yuboring — men ularni tayyorlab, sizga qoralama sifatida qaytaraman.")
            if (m.get("text") or "").startswith("/start"):
                continue
        if m["chat"]["id"] != owner["chat_id"]:
            continue
        text = (m.get("text") or m.get("caption") or "").strip()
        if text.startswith("/start"):
            continue
        reply_id = (m.get("reply_to_message") or {}).get("message_id")
        draft = next((d for d in drafts if d["message_id"] == reply_id), None) if reply_id else None
        norm = re.sub(r"[!.\s]+$", "", text.lower())
        if norm in OK_WORDS:
            draft = draft or latest_unapproved(drafts)
            if draft:
                pj = load(draft["pending"], None)
                if pj is not None:
                    pj["approved"] = True
                    save(draft["pending"], pj)
                    when = pj.get("publish_at", "")[11:16] or "yaqin vaqtda"
                    call("sendMessage", chat_id=owner["chat_id"], reply_to_message_id=m["message_id"],
                         text=f"✅ Tasdiqlandi. Kanalda {when} da chiqadi.")
                    continue
        item = {"update_id": up["update_id"], "message_id": m["message_id"], "date": m["date"],
                "kind": "edit" if draft else "news", "draft_for": draft["pending"] if draft else None,
                "text": text, "status": "new",
                "forward_from": (m.get("forward_origin") or {}).get("chat", {}).get("title")
                                or (m.get("forward_origin") or {}).get("sender_user_name"),
                "urls": [e.get("url") or text[e["offset"]:e["offset"] + e["length"]]
                         for e in (m.get("entities") or m.get("caption_entities") or [])
                         if e["type"] in ("url", "text_link")]}
        stem = f"{up['update_id']}"
        if m.get("photo"):
            item["media"] = {"type": "photo", **download(m["photo"][-1]["file_id"], stem)}
        elif m.get("video"):
            item["media"] = {"type": "video", **download(m["video"]["file_id"], stem)}
        elif m.get("animation"):
            item["media"] = {"type": "animation", **download(m["animation"]["file_id"], stem)}
        elif m.get("document"):
            item["media"] = {"type": "document", "name": m["document"].get("file_name"), **download(m["document"]["file_id"], stem)}
        if (item.get("media") or {}).get("error"):
            call("sendMessage", chat_id=owner["chat_id"], reply_to_message_id=m["message_id"],
                 text="⚠️ Fayl 20 MB dan katta — bot uni yuklab ololmaydi. Matnni qabul qildim; videoni Claude chatiga yuboring.")
        save(f"inbox/msg_{up['update_id']}.json", item)
        if item["kind"] == "news":
            call("sendMessage", chat_id=owner["chat_id"], reply_to_message_id=m["message_id"],
                 text="📥 Qabul qilindi. Bir soat ichida tekshirib, qoralamani yuboraman.")
    os.makedirs("inbox", exist_ok=True)
    open("inbox/offset.txt", "w").write(str(offset))


if __name__ == "__main__":
    main()
