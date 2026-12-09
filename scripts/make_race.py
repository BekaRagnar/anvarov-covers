"""Animated "race" line chart (MP4) — e.g. monthly users of AI assistants over time.

Usage: python3 make_race.py race.json out.mp4
race.json:
{
  "title": "AI poygasi", "subtitle": "Oylik foydalanuvchilar (taxminiy)",
  "unit": "M",                      # suffix for values
  "periods": ["2023-01", "2023-02", ...],   # x axis labels (months)
  "period_fmt": "uz",               # show "Yan 2024" style labels
  "series": [{"name": "ChatGPT", "color": "#10A37F", "values": [..one per period, null = not launched..]}, ...],
  "source": "Manba: Similarweb, kompaniya ma'lumotlari",
  "size": [1080, 1350], "seconds": 14
}
Values must be REAL data from a cited source.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font  # noqa: E402

FPS = 24
CANVAS = (11, 12, 16)
GRID = (32, 35, 44)
TXT = (236, 238, 244)
SUB = (148, 153, 168)
UZ_M = ["Yan", "Fev", "Mar", "Apr", "May", "Iyun", "Iyul", "Avg", "Sen", "Okt", "Noy", "Dek"]


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def label(p, fmt):
    if fmt == "uz" and len(p) >= 7 and p[4] == "-":
        return f"{UZ_M[int(p[5:7]) - 1]} {p[:4]}"
    return p


def fmt_val(v, unit):
    if v >= 100:
        return f"{v:.0f}{unit}"
    if v >= 10:
        return f"{v:.1f}{unit}"
    return f"{v:.2f}{unit}"


def nice_max(v):
    if v <= 0:
        return 1
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * e >= v:
            return m * e
    return 10 * e


def value_at(vals, t):
    """Linear interpolation at fractional index t (None before launch)."""
    i = int(math.floor(t))
    i = min(i, len(vals) - 1)
    a = vals[i]
    b = vals[min(i + 1, len(vals) - 1)]
    if a is None:
        return None
    if b is None:
        return a
    f = t - i
    return a + (b - a) * f


def smoothstep(x):
    return x * x * (3 - 2 * x)


def render(c, t, ymax, W, H):
    img = Image.new("RGB", (W, H), CANVAS)
    d = ImageDraw.Draw(img, "RGBA")
    pad = 64
    d.text((pad, 56), c["title"], font=font("bold", 72), fill=TXT)
    if c.get("subtitle"):
        d.text((pad, 144), c["subtitle"], font=font("med", 30), fill=SUB)
    x0, x1 = pad + 70, W - 330
    y0, y1 = 240, H - 250
    n = len(c["periods"])
    unit = c.get("unit", "")
    # grid + y labels
    fy = font("med", 22)
    for k in range(5):
        v = ymax * k / 4
        y = y1 - (y1 - y0) * k / 4
        d.line((x0, y, x1 + 20, y), fill=GRID, width=1)
        if v:
            e = 10 ** (math.floor(math.log10(v)) - 1)
            v = round(v / e) * e
        d.text((pad - 4, y - 13), fmt_val(v, unit) if v else "0", font=fy, fill=SUB)
    # x year ticks
    seen = set()
    for i, p in enumerate(c["periods"]):
        if i > t:
            break
        yr = p[:4]
        if yr not in seen and p[5:7] == "01":
            seen.add(yr)
            x = x0 + (x1 - x0) * i / max(1, n - 1) * (n - 1) / max(t, 1)
            if x0 <= x <= x1:
                d.text((x - 26, y1 + 14), yr, font=fy, fill=SUB)

    def X(i):
        return x0 + (x1 - x0) * (i / max(t, 1e-6)) if t > 0 else x0

    ends = []
    for s in c["series"]:
        col = hex2rgb(s["color"])
        pts = []
        steps = max(2, int(t * 8))
        for k in range(steps + 1):
            ti = t * k / steps
            v = value_at(s["values"], ti)
            if v is None:
                if pts:
                    break
                continue
            pts.append((X(ti), y1 - (y1 - y0) * min(v, ymax * 1.05) / ymax))
        if len(pts) >= 2:
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(glow).line(pts, fill=col + (90,), width=12, joint="curve")
            img.paste(glow.filter(ImageFilter.GaussianBlur(8)), (0, 0), glow.filter(ImageFilter.GaussianBlur(8)))
            d = ImageDraw.Draw(img, "RGBA")
            d.line(pts, fill=col + (255,), width=5, joint="curve")
        v = value_at(s["values"], t)
        if v is not None and pts:
            ex, ey = pts[-1]
            ends.append([ey, ex, s, v, col])
    # labels on the right, de-overlapped
    ends.sort(key=lambda e: e[0])
    minh = 62
    for i in range(1, len(ends)):
        if ends[i][0] - ends[i - 1][0] < minh:
            ends[i][0] = ends[i - 1][0] + minh
    over = ends[-1][0] - (y1 + 20) if ends else 0
    if over > 0:
        for e in ends:
            e[0] -= over
    fn, fv = font("semi", 30), font("bold", 32)
    for ly, ex, s, v, col in ends:
        ey = None
        for e2 in ends:
            pass
        lx = x1 + 40
        # leader line from point to label
        py = y1 - (y1 - y0) * min(v, ymax * 1.05) / ymax
        d.line((ex, py, lx - 10, ly), fill=col + (140,), width=2)
        d.ellipse((ex - 11, py - 11, ex + 11, py + 11), fill=CANVAS, outline=col, width=5)
        sz = 50
        d.rounded_rectangle((lx, ly - sz / 2, lx + sz, ly + sz / 2), radius=12, fill=col + (60,), outline=col + (200,), width=2)
        ch = s.get("short", s["name"][:2] if " " not in s["name"] else "".join(w[0] for w in s["name"].split()[:2]))
        fch = font("bold", 22 if len(ch) > 1 else 26)
        d.text((lx + sz / 2 - d.textlength(ch, font=fch) / 2, ly - 14), ch, font=fch, fill=TXT)
        d.text((lx + sz + 12, ly - 30), s["name"], font=fn, fill=col)
        d.text((lx + sz + 12, ly + 2), fmt_val(v, unit), font=fv, fill=TXT)
    # big period label
    p = c["periods"][min(int(round(t)), n - 1)]
    lab = label(p, c.get("period_fmt", "uz"))
    fl = font("bold", 76)
    d.text((W / 2 - d.textlength(lab, font=fl) / 2, H - 200), lab, font=fl, fill=TXT)
    if c.get("source"):
        d.text((pad, H - 64), c["source"], font=font("reg", 20), fill=SUB)
    fa = font("med", 22)
    d.text((W - pad - d.textlength("@anvarov_si", font=fa), H - 64), "@anvarov_si", font=fa, fill=SUB)
    return img


def build(c, out):
    W, H = c.get("size", [1080, 1350])
    secs = c.get("seconds", 14)
    n = len(c["periods"])
    total = int(secs * FPS)
    hold = 2 * FPS
    anim = total - hold
    ymax_s = None
    with tempfile.TemporaryDirectory() as tmp:
        for f in range(total):
            t = (n - 1) * smoothstep(min(1, f / anim)) if anim > 0 else n - 1
            t = max(t, 0.05)
            cur = max((value_at(s["values"], t) or 0) for s in c["series"])
            seen = max((value_at(s["values"], k * t / 40) or 0) for s in c["series"] for k in range(41))
            target = nice_max(max(cur, seen) * 1.06)
            ymax_s = target if ymax_s is None else ymax_s + (target - ymax_s) * 0.12
            render(c, t, ymax_s, W, H).save(f"{tmp}/f{f:04d}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%04d.png",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", "-an", out], check=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
