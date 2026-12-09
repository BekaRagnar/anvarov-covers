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
from make_scenes import font, wrap  # noqa: E402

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


def _kfmt(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    return f"{n/1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(int(n))


def build(c, out):
    """Channel style: same background/rubric/footer as make_square.py; big title with the
    number in accent colour; the compilation sits in a glowing app window with a terminal
    command line, star badges and a tier list or numbered list."""
    import re
    from PIL import ImageFilter
    from make_square import layout
    import make_scenes as ms
    cc = dict(c)
    cc.setdefault("tag", "Dasturchilar uchun")
    cc.setdefault("accent", "#F59E0B")
    cc.setdefault("bg", "circuit")
    cc.setdefault("bg_opacity", 0.13)
    cc.setdefault("hide_tag", True)
    title = cc.get("title", "")
    cc["title"] = ""
    base, acc, box = layout(cc)
    pad, top, ww, wh = box
    S_ = base.size[0]
    d0 = ImageDraw.Draw(base)

    # --- watermark number + title with accent number
    m = re.match(r"\s*(\d+)\s*(.*)", title)
    num, rest = (m.group(1), m.group(2)) if m else ("", title)
    if num:
        fw = font("bold", 420)
        wm = Image.new("RGBA", base.size, (0, 0, 0, 0))
        ImageDraw.Draw(wm).text((S_ - pad - ImageDraw.Draw(wm).textlength(num, font=fw) + 20, -40), num,
                                 font=fw, fill=acc + (34,))
        base.alpha_composite(wm)
        d0 = ImageDraw.Draw(base)
    for size in (74, 66, 58, 52):
        fb = font("bold", size)
        lines = wrap(d0, (num + " " + rest).strip(), fb, S_ - 2 * pad)
        if len(lines) <= 2:
            break
    y = 96
    for li, ln in enumerate(lines[:2]):
        x = pad
        if li == 0 and num and ln.startswith(num):
            # glow under the number
            g = Image.new("RGBA", base.size, (0, 0, 0, 0))
            ImageDraw.Draw(g).text((x, y), num, font=fb, fill=acc + (200,))
            base.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
            d0 = ImageDraw.Draw(base)
            d0.text((x, y), num, font=fb, fill=acc + (255,))
            x += d0.textlength(num + " ", font=fb)
            ln = ln[len(num):].lstrip()
        d0.text((x, y), ln, font=fb, fill=(255, 255, 255, 255))
        y += int(size * 1.12)
    if cc.get("subtitle"):
        d0.text((pad, y + 6), cc["subtitle"], font=font("med", 28), fill=(175, 180, 200, 255))

    # --- window with accent glow
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((pad - 4, top - 4, pad + ww + 4, top + wh + 4), radius=30,
                                           outline=acc + (200,), width=6)
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    win, d = ms.window(ww, wh, c.get("window_title", ""), acc)
    d.rounded_rectangle((0, 0, ww - 1, wh - 1), radius=26, outline=ms.mix(ms.LINE, acc, 0.55) + (255,), width=2)
    PANEL, LINE, TXT = ms.PANEL, ms.LINE, ms.TXT
    SUB = (150, 155, 175)
    x0, x1, y0, y1 = 20, ww - 20, 78, wh - 20

    if c.get("cmd"):
        fm = font("mono", 21)
        d.rounded_rectangle((x0, y0, x1, y0 + 44), radius=10, fill=(14, 15, 24, 255), outline=LINE + (255,), width=1)
        d.text((x0 + 14, y0 + 10), "$", font=fm, fill=acc + (255,))
        d.text((x0 + 34, y0 + 10), fit(d, c["cmd"], fm, x1 - x0 - 60), font=fm, fill=TXT + (255,))
        y0 += 56

    def tile_acc(x, y, sz, name, strength):
        t = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        td = ImageDraw.Draw(t)
        top_c, bot_c = ms.mix(PANEL, acc, min(1, strength + 0.15)), ms.mix(PANEL, acc, strength * 0.55)
        for yy in range(sz):
            td.line((0, yy, sz, yy), fill=ms.mix(top_c, bot_c, yy / sz) + (255,))
        mask = Image.new("L", (sz, sz), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, sz - 1, sz - 1), radius=int(sz * 0.28), fill=255)
        win.paste(t, (int(x), int(y)), mask)
        d.rounded_rectangle((x, y, x + sz - 1, y + sz - 1), radius=int(sz * 0.28), outline=(255, 255, 255, 40), width=1)
        ch = (name.strip() or "?")[0].upper()
        f = font("bold", int(sz * 0.46))
        w = d.textlength(ch, font=f)
        d.text((x + (sz - w) / 2, y + sz * 0.2), ch, font=f, fill=(255, 255, 255, 255))

    def badge(x, y, text):
        f = font("semi", 17)
        w = d.textlength(text, font=f)
        d.rounded_rectangle((x, y, x + w + 18, y + 26), radius=13, fill=ms.mix(PANEL, acc, 0.18) + (255,))
        d.text((x + 9, y + 3), text, font=f, fill=ms.mix(TXT, acc, 0.5) + (255,))
        return w + 18

    def item_text(x, yc, tw, it, fn, fdsc):
        nl = wrap2(d, it["name"], fn, tw)
        dl = wrap2(d, it.get("desc", ""), fdsc, tw)
        has_b = bool(it.get("stars") or it.get("badge"))
        lh_n, lh_d = fn.size + 5, fdsc.size + 5
        block = len(nl) * lh_n + 4 + len(dl) * lh_d + (32 if has_b else 0)
        yy = yc - block / 2
        for ln in nl:
            d.text((x, yy), ln, font=fn, fill=TXT + (255,)); yy += lh_n
        yy += 4
        for ln in dl:
            d.text((x, yy), ln, font=fdsc, fill=SUB + (255,)); yy += lh_d
        if has_b:
            bx = x
            if it.get("stars"):
                bx += badge(bx, yy + 4, "★ " + _kfmt(it["stars"])) + 6
            if it.get("badge"):
                badge(bx, yy + 4, str(it["badge"]))

    if c.get("tiers"):
        tiers = c["tiers"]
        gap = 12
        rh = (y1 - y0 - gap * (len(tiers) - 1)) / len(tiers)
        strengths = [1.0, 0.62, 0.4, 0.28, 0.2]
        for i, t in enumerate(tiers):
            ty0 = y0 + i * (rh + gap)
            ty1 = ty0 + rh
            st = strengths[min(i, len(strengths) - 1)]
            d.rounded_rectangle((x0, ty0, x1, ty1), radius=16, fill=PANEL + (255,),
                                outline=(ms.mix(LINE, acc, 0.6) if i == 0 else LINE) + (255,), width=2)
            lab_col = ms.mix(PANEL, acc, st)
            d.rounded_rectangle((x0, ty0, x0 + 92, ty1), radius=16, fill=lab_col + (255,))
            d.rectangle((x0 + 76, ty0, x0 + 92, ty1), fill=lab_col + (255,))
            fl = font("bold", 56)
            lw = d.textlength(t["label"], font=fl)
            d.text((x0 + 46 - lw / 2, (ty0 + ty1) / 2 - 37), t["label"], font=fl, fill=(255, 255, 255, 255))
            items = t["items"][:3]
            cw = (x1 - (x0 + 104)) / 3
            for j, it in enumerate(items):
                x = x0 + 108 + j * cw
                sz = 52
                tile_acc(int(x), int((ty0 + ty1) / 2 - sz / 2), sz, it["name"], 0.35 + 0.55 * st)
                item_text(x + sz + 12, (ty0 + ty1) / 2, cw - sz - 22, it, font("semi", 21), font("reg", 17))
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
            fnum = font("bold", 22)
            d.text((rx0 + cw - 16 - d.textlength(f"{i + 1:02d}", font=fnum), ry0 + 12), f"{i + 1:02d}",
                   font=fnum, fill=ms.mix(PANEL, acc, 0.7) + (255,))
            sz = int(min(56, rh - 26))
            tile_acc(int(rx0 + 16), int(ry0 + (rh - sz) / 2), sz, it["name"], 0.85)
            big = cols == 1
            item_text(rx0 + 16 + sz + 14, ry0 + rh / 2, cw - sz - 80,
                      it, font("semi", 26 if big else 22), font("reg", 20 if big else 17))
    base.alpha_composite(win, (pad, top))
    base.convert("RGB").save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
