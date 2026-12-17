"""WasIs draft bot (GitHub Actions, secret WASIS_BOT_TOKEN). Separate from the Anvarov bot.

1. Sends wasis/outbox/<name>.json {"media": [jpg...], "caption", "info", "draft_for": "wasis/pending/x.json"}
   to the owner (chat id from inbox/owner.json) and writes <name>.result.json.
2. Reads the owner's answers: "ok" -> "approved": true in the draft; any other text -> wasis/inbox/msg_<id>.json (edit).
Messages from anyone else are ignored. Nothing is ever sent to a channel."""
import glob, json, os, re, uuid, urllib.error, urllib.request

TOKEN = os.environ.get("WASIS_BOT_TOKEN", "").strip()
OK = {"ok", "ок", "окей", "okay", "да", "ha", "xa", "+", "👍", "публикуй"}
DRAFTS, OFFSET = "wasis/inbox/drafts.json", "wasis/inbox/offset.txt"


def load(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return d


def save(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def call(method, fields, files=()):
    b = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        v = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, p in files:
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{k}.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + open(p, "rb").read() + b"\r\n"
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=body + f"--{b}--\r\n".encode(),
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(json.loads(e.read() or b"{}").get("description", f"HTTP {e.code}")) from None


def send(owner):
    for p in sorted(glob.glob("wasis/outbox/*.json")):
        res_p = p[:-5] + ".result.json"
        if p.endswith(".result.json") or os.path.exists(res_p):
            continue
        try:
            j = load(p)
            ids = []
            if j.get("media"):
                media = [{"type": "photo", "media": f"attach://f{i}", **({"caption": j["caption"]} if i == 0 else {})} for i in range(len(j["media"]))]
                ids = [m["message_id"] for m in call("sendMediaGroup", {"chat_id": str(owner), "media": media}, [(f"f{i}", m) for i, m in enumerate(j["media"])])]
            if j.get("info"):
                ids.append(call("sendMessage", {"chat_id": str(owner), "text": j["info"]})["message_id"])
            if j.get("draft_for"):
                save(DRAFTS, (load(DRAFTS, []) + [{"ids": ids, "pending": j["draft_for"]}])[-50:])
            res = {"ok": True}
        except Exception as e:  # noqa: BLE001
            res = {"ok": False, "error": str(e).replace(TOKEN, "***")[:300]}
        save(res_p, res)
        print(p, res)


def read(owner):
    off = int(open(OFFSET).read()) if os.path.exists(OFFSET) else 0
    for u in call("getUpdates", {"offset": str(off), "allowed_updates": ["message"]}):
        off = u["update_id"] + 1
        m = u.get("message") or {}
        text = (m.get("text") or "").strip()
        if m.get("chat", {}).get("id") != owner or not text:
            continue
        if text.startswith("/start"):
            call("sendMessage", {"chat_id": str(owner), "text": "Бот WasIs на связи. Сюда будут приходить черновики слайдеров."})
            continue
        drafts = load(DRAFTS, [])
        rid = (m.get("reply_to_message") or {}).get("message_id")
        d = next((x for x in drafts if rid in x["ids"]), None) if rid else None
        waiting = [x for x in {x["pending"]: x for x in drafts}.values() if (load(x["pending"]) or {"approved": True}).get("approved") is False]
        if d is None and len(waiting) == 1:
            d = waiting[0]
        if d is None:
            answer = "Не понял, о каком черновике речь. Ответьте прямо на его сообщение." if waiting else "Сейчас нет черновиков, которые ждут ответа."
        elif re.sub(r"[!.\s]+$", "", text.lower()) in OK:
            j = load(d["pending"])
            if j is None:
                answer = "Этот черновик уже закрыт."
            else:
                j["approved"] = True
                save(d["pending"], j)
                answer = "✅ Одобрено. Выйдет в Instagram в ближайшее время публикации, 19:30." if os.path.exists("wasis/instagram.json") else "✅ Одобрено. Опубликую, когда подключим Instagram."
        else:
            save(f"wasis/inbox/msg_{u['update_id']}.json", {"text": text, "draft_for": d["pending"], "status": "new"})
            answer = "✏️ Записал правку. Исправленный черновик придёт после утреннего запуска."
        call("sendMessage", {"chat_id": str(owner), "text": answer, "reply_parameters": {"message_id": m["message_id"]}})
    open(OFFSET, "w").write(str(off))


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("secret WASIS_BOT_TOKEN is not set")
    owner = load("inbox/owner.json")["chat_id"]
    send(owner)
    read(owner)
