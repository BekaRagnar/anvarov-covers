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
    """Channel style: same background, rubric pill, title and footer as make_square.py,
    with the compilation shown inside an app window (tier list or numbered list)."""
    from make_square import layout
    import make_scenes as ms
    cc = dict(c)
    cc.setdefault("tag", "Dasturchilar uchun")
    cc.setdefault("accent", "#F59E0B")
    cc.setdefault("bg", "circuit")
    cc.setdefault("bg_opacity", 0.13)
    base, acc, box = layout(cc)
    pad, top, ww, wh = box
    win, d = ms.window(ww, wh, c.get("window_title", c.get("subtitle", "")), acc)
    BGc, PANEL, LINE, TXT = ms.BG, ms.PANEL, ms.LINE, ms.TXT
    SUB = (150, 155, 175)
    x0, y0, x1, y1 = 22, 84, ww - 22, wh - 22

    def tile_acc(x, y, sz, name, strength):
        col = ms.mix(PANEL, acc, strength)
        d.rounded_rectangle((x, y, x + sz, y + sz), radius=int(sz * 0.26), fill=col + (255,))
        ch = (name.strip() or "?")[0].upper()
        f = font("bold", int(sz * 0.48))
        w = d.textlength(ch, font=f)
        d.text((x + (sz - w) / 2, y + sz * 0.2), ch, font=f, fill=(255, 255, 255, 255))

    if c.get("tiers"):
        tiers = c["tiers"]
        gap = 12
        rh = (y1 - y0 - gap * (len(tiers) - 1)) / len(tiers)
        strengths = [1.0, 0.62, 0.38, 0.25, 0.18]
        for i, t in enumerate(tiers):
            ty0 = y0 + i * (rh + gap)
            ty1 = ty0 + rh
            d.rounded_rectangle((x0, ty0, x1, ty1), radius=16, fill=PANEL + (255,), outline=LINE + (255,), width=2)
            st = strengths[min(i, len(strengths) - 1)]
            lab_col = ms.mix(PANEL, acc, st)
            d.rounded_rectangle((x0, ty0, x0 + 96, ty1), radius=16, fill=lab_col + (255,))
            d.rectangle((x0 + 80, ty0, x0 + 96, ty1), fill=lab_col + (255,))
            fl = font("bold", 58)
            lw = d.textlength(t["label"], font=fl)
            d.text((x0 + 48 - lw / 2, (ty0 + ty1) / 2 - 38), t["label"], font=fl, fill=(255, 255, 255, 255))
            items = t["items"][:3]
            cw = (x1 - (x0 + 110)) / 3
            for j, it in enumerate(items):
                x = x0 + 112 + j * cw
                sz = 54
                tw = cw - sz - 22
                fn, fdsc = font("semi", 22), font("reg", 18)
                nl = wrap2(d, it["name"], fn, tw)
                dl = wrap2(d, it.get("desc", ""), fdsc, tw)
                block = len(nl) * 27 + 4 + len(dl) * 23
                yy = (ty0 + ty1) / 2 - block / 2
                tile_acc(int(x), int((ty0 + ty1) / 2 - sz / 2), sz, it["name"], 0.35 + 0.5 * st)
                for ln in nl:
                    d.text((x + sz + 12, yy), ln, font=fn, fill=TXT + (255,)); yy += 27
                yy += 4
                for ln in dl:
                    d.text((x + sz + 12, yy), ln, font=fdsc, fill=SUB + (255,)); yy += 23
    else:
        items = c["items"][:8]
        cols = 2 if len(items) > 4 else 1
        rows = (len(items) + cols - 1) // cols
        gap = 12
        rh = (y1 - y0 - gap * (rows - 1)) / rows
        cw = (x1 - x0 - gap * (cols - 1)) / cols
        for i, it in enumerate(items):
            r, ci = i % rows, i // rows
            rx0, ry0 = x0 + ci * (cw + gap), y0 + r * (rh + gap)
            d.rounded_rectangle((rx0, ry0, rx0 + cw, ry0 + rh), radius=16, fill=PANEL + (255,), outline=LINE + (255,), width=2)
            sz = int(min(56, rh - 24))
            tile_acc(int(rx0 + 16), int(ry0 + (rh - sz) / 2), sz, it["name"], 0.85)
            tx, tw = rx0 + 16 + sz + 14, cw - sz - 46
            fn, fdsc = font("semi", 24 if cols == 2 else 28), font("reg", 19 if cols == 2 else 22)
            num = f"{i + 1}. "
            d.text((tx, ry0 + rh / 2 - 30), num, font=fn, fill=acc + (255,))
            nw = d.textlength(num, font=fn)
            d.text((tx + nw, ry0 + rh / 2 - 30), fit(d, it["name"], fn, tw - nw), font=fn, fill=TXT + (255,))
            d.text((tx, ry0 + rh / 2 + 4), fit(d, it.get("desc", ""), fdsc, tw), font=fdsc, fill=SUB + (255,))
    img = base.copy()
    img.alpha_composite(win, (pad, top))
    img.convert("RGB").save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
