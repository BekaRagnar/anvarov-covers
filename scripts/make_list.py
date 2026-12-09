"""List / tier-list cover (1080x1080) for «Dasturchilar uchun» compilations.

Usage: python3 make_list.py list.json out.png
list.json:
{
  "title": "Web-dizayn skillari",            # short, Uzbek
  "subtitle": "agent uchun 8 ta qoida to'plami",
  "date": "10.12.2026",
  "tiers": [                                  # tier-list mode (S/A/B...)
    {"label": "S", "items": [{"name": "Impeccable", "desc": "sahifa auditi"}, ...]},
    {"label": "A", "items": [...]}
  ]
  # or numbered mode instead of tiers:
  "items": [{"name": "...", "desc": "..."}, ...]   # up to 8
}
Tiles show the first letter of each name (no logos).
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font  # noqa: E402

S = 1080
TIER_COL = {"S": (255, 122, 122), "A": (255, 190, 120), "B": (255, 222, 120), "C": (190, 230, 130), "D": (140, 200, 255)}
TILE = [(124, 92, 255), (34, 197, 94), (59, 130, 246), (236, 72, 153), (245, 158, 11), (20, 184, 166), (239, 68, 68), (168, 85, 247)]


def fit(d, text, f, maxw):
    while d.textlength(text, font=f) > maxw and len(text) > 3:
        text = text[:-2] + "…" if not text.endswith("…") else text[:-2] + "…"
    return text


def wrap2(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > 2:
        lines = [lines[0], fit(d, " ".join(lines[1:]), f, maxw)]
    return [fit(d, ln, f, maxw) for ln in lines]


def tile(d, x, y, sz, name, col):
    d.rounded_rectangle((x, y, x + sz, y + sz), radius=int(sz * 0.22), fill=col)
    ch = (name.strip() or "?")[0].upper()
    f = font("bold", int(sz * 0.5))
    w = d.textlength(ch, font=f)
    d.text((x + (sz - w) / 2, y + sz * 0.18), ch, font=f, fill=(255, 255, 255))


def build(c, out):
    img = Image.new("RGB", (S, S), (17, 17, 20))
    d = ImageDraw.Draw(img)
    pad = 56
    d.text((pad, 46), c["title"], font=font("bold", 58), fill=(255, 255, 255))
    if c.get("subtitle"):
        d.text((pad, 120), c["subtitle"], font=font("med", 28), fill=(150, 152, 165))
    lab = "@anvarov_si"
    fm = font("med", 24)
    d.text((S - pad - d.textlength(lab, font=fm), 128), lab, font=fm, fill=(120, 122, 135))
    top, bottom = 190, S - 40
    k = 0
    if c.get("tiers"):
        tiers = c["tiers"]
        gap = 14
        rh = (bottom - top - gap * (len(tiers) - 1)) / len(tiers)
        for i, t in enumerate(tiers):
            y0 = int(top + i * (rh + gap))
            y1 = int(y0 + rh)
            d.rounded_rectangle((pad, y0, S - pad, y1), radius=18, fill=(30, 30, 36))
            col = TIER_COL.get(t["label"].upper(), (200, 200, 210))
            d.rounded_rectangle((pad, y0, pad + 150, y1), radius=18, fill=col)
            d.rectangle((pad + 130, y0, pad + 150, y1), fill=col)
            fl = font("bold", 96)
            w = d.textlength(t["label"], font=fl)
            d.text((pad + 75 - w / 2, (y0 + y1) / 2 - 60), t["label"], font=fl, fill=(20, 20, 24))
            items = t["items"][:3]
            cw = (S - pad - (pad + 170) - 10) / 3
            for j, it in enumerate(items):
                x = pad + 175 + j * cw
                sz = 64
                ty = (y0 + y1) / 2 - sz / 2
                tile(d, int(x), int(ty), sz, it["name"], TILE[k % len(TILE)])
                k += 1
                tw = cw - sz - 22
                fn, fdsc = font("semi", 24), font("reg", 19)
                nl = wrap2(d, it["name"], fn, tw)
                dl = wrap2(d, it.get("desc", ""), fdsc, tw)
                block = len(nl) * 29 + 6 + len(dl) * 24
                yy = (y0 + y1) / 2 - block / 2
                for ln in nl:
                    d.text((x + sz + 12, yy), ln, font=fn, fill=(240, 240, 245)); yy += 29
                yy += 6
                for ln in dl:
                    d.text((x + sz + 12, yy), ln, font=fdsc, fill=(150, 152, 165)); yy += 24
    else:
        items = c["items"][:8]
        cols = 2 if len(items) > 4 else 1
        rows = (len(items) + cols - 1) // cols
        gap = 14
        rh = min(200, (bottom - top - gap * (rows - 1)) / rows)
        top = top + ((bottom - top) - (rows * rh + gap * (rows - 1))) / 2
        cw = (S - 2 * pad - gap * (cols - 1)) / cols
        for i, it in enumerate(items):
            r, cidx = i % rows, i // rows
            x0, y0 = pad + cidx * (cw + gap), top + r * (rh + gap)
            d.rounded_rectangle((x0, y0, x0 + cw, y0 + rh), radius=18, fill=(30, 30, 36))
            sz = int(min(76, rh - 30))
            ty = y0 + (rh - sz) / 2
            tile(d, int(x0 + 18), int(ty), sz, it["name"], TILE[i % len(TILE)])
            tx, tw = x0 + 18 + sz + 16, cw - sz - 60
            d.text((tx, ty), f"{i + 1}. " + fit(d, it["name"], font("semi", 28), tw - 40), font=font("semi", 28), fill=(240, 240, 245))
            d.text((tx, ty + 42), fit(d, it.get("desc", ""), font("reg", 22), tw), font=font("reg", 22), fill=(150, 152, 165))
    img.save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
