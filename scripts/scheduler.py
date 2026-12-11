"""Move approved pending posts whose publish_at has come into queue/ (GitHub Actions, every ~5 min).
Only files with both "approved": true and "publish_at" (ISO, Asia/Tashkent offset) are handled;
everything else in pending/ is left to its own scheduled task. Then tg_send sends them right away
(pushes made by Actions don't trigger other workflows)."""
import datetime as dt, glob, json, os, subprocess

now = dt.datetime.now(dt.timezone.utc)
moved = 0
for p in sorted(glob.glob("pending/*.json")):
    try:
        j = json.load(open(p, encoding="utf-8"))
    except Exception:
        continue
    if not (j.get("approved") and j.get("publish_at")):
        continue
    if dt.datetime.fromisoformat(j["publish_at"]) <= now:
        dst = "queue/" + os.path.basename(p)
        subprocess.run(["git", "mv", p, dst], check=True)
        moved += 1
print("moved", moved)
if moved:
    subprocess.run(["python3", "scripts/tg_send.py"], check=False)
