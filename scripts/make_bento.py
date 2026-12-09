"""Modern bento compilation image (1080x1080) for «Dasturchilar uchun».

Same list.json as make_list.py (title, subtitle, date, cmd, tiers | items with name/desc/stars/badge).
Neutral dark canvas with one faint accent tint, a huge accent number, opaque L1 cards with 1px subtle
borders laid out as a bento grid (top tier wider), a command bar and @anvarov_si. One accent hue
(default #4CC2FF); metadata as plain secondary text (design-skill rules: 60-30-10, no glass, no pills).
"""
import json
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font, wrap  # noqa: E402

S = 1080


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def fit(d, text, f, maxw):
    if d.textlength(text, font=f) <= maxw:
        return text
    while len(text) > 2 and d.textlength(text + "…", font=f) > maxw:
        text = text[:-1]
    return text + "…"


def kfmt(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    return f"{n/1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(int(n))


CANVAS = (11, 12, 16)      # L0
CARD = (20, 22, 28)        # L1
CARD_S = (24, 27, 35)      # L1 for top tier
TXT = (236, 238, 244)
SUB = (148, 153, 168)


def background(acc, acc2, seed, c=None):
    """Neutral canvas + faint accent tint + translucent ornament / illustration layer.
    cover fields: "bg" (hextech|ornament|circuit|network|globe|waves|matrix|none, default hextech),
    "bg_opacity" (default 0.09), "icon" (optional line illustration from term_icons, top-right behind the header)."""
    c = c or {}
    img = Image.new("RGB", (S, S), CANVAS)
    tint = Image.new("RGB", (S, S), (0, 0, 0))
    ImageDraw.Draw(tint).ellipse((520, -520, 1500, 380), fill=acc)
    img = Image.blend(img, tint.filter(ImageFilter.GaussianBlur(220)), 0.16).convert("RGBA")
    from backgrounds import apply as apply_bg
    img = apply_bg(img, {"title": seed, "bg": c.get("bg", "hextech"),
                         "bg_opacity": c.get("bg_opacity", 0.15),
                         **({"bg_image": c["bg_image"]} if c.get("bg_image") else {})}, acc)
    if c.get("icon"):
        try:
            from term_icons import ICONS, _svg
            import subprocess, io
            svg = _svg(ICONS[c["icon"]]).replace("#5DCAA5", "#%02x%02x%02x" % acc).replace("#1D9E75", "#%02x%02x%02x" % acc).replace("#F0736E", "#%02x%02x%02x" % acc)
            png = subprocess.run(["rsvg-convert", "-w", "360", "-h", "360"], input=svg.encode(), capture_output=True, check=True).stdout
            ill = Image.open(io.BytesIO(png)).convert("RGBA")
            a = ill.getchannel("A").point(lambda v: int(v * 0.16))
            ill.putalpha(a)
            img.alpha_composite(ill, (S - 330, -70))
        except Exception as e:
            print("illustration skipped:", e)
    return img


def glass(base, box, radius=22, fill=CARD, border=30, **_):
    x0, y0, x1, y1 = [int(v) for v in box]
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, fill=fill + (232,))
    od.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=(255, 255, 255, border), width=1)
    od.line((x0 + radius, y0 + 1, x1 - radius, y0 + 1), fill=(255, 255, 255, 16), width=1)
    base.alpha_composite(ov)
    return ImageDraw.Draw(base)


def tile(base, x, y, sz, ch, acc, acc2):
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((x, y, x + sz - 1, y + sz - 1), radius=int(sz * 0.28), fill=acc + (34,),
                         outline=acc + (90,), width=1)
    base.alpha_composite(ov)
    d = ImageDraw.Draw(base)
    f = font("bold", int(sz * 0.46))
    w = d.textlength(ch, font=f)
    d.text((x + (sz - w) / 2, y + sz * 0.2), ch, font=f, fill=acc + (255,))


def pill(base, x, y, text, f, fg, bg):
    d = ImageDraw.Draw(base)
    w = d.textlength(text, font=f)
    h = f.size + 12
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle((x, y, x + w + 22, y + h), radius=h // 2, fill=bg)
    base.alpha_composite(ov)
    ImageDraw.Draw(base).text((x + 11, y + 5), text, font=f, fill=fg)
    return w + 22


def card(base, box, it, rank, acc, acc2, big=False):
    x0, y0, x1, y1 = box
    glass(base, box, fill=CARD_S if big else CARD, border=40 if big else 28)
    sz = 60 if big else 48
    tile(base, x0 + 22, y0 + 22, sz, (it["name"].strip() or "?")[0].upper(), acc, acc2)
    d = ImageDraw.Draw(base)
    fr = font("semi", 20)
    d.text((x1 - 22 - d.textlength(rank, font=fr), y0 + 24), rank, font=fr, fill=acc + (255,) if big else SUB + (255,))
    tw = x1 - x0 - 44
    fn = font("bold", 30 if big else 24)
    fd = font("reg", 21 if big else 18)
    y = y0 + 22 + sz + 16
    for ln in wrap(d, it["name"], fn, tw)[:2]:
        d.text((x0 + 22, y), fit(d, ln, fn, tw), font=fn, fill=TXT + (255,))
        y += fn.size + 6
    for ln in wrap(d, it.get("desc", ""), fd, tw)[:2]:
        d.text((x0 + 22, y), fit(d, ln, fd, tw), font=fd, fill=SUB + (255,))
        y += fd.size + 5
    meta = []
    if it.get("stars"):
        meta.append("★ " + kfmt(it["stars"]))
    if it.get("badge"):
        meta.append(str(it["badge"]))
    if meta:
        fm = font("med", 17)
        ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).line((x0 + 22, y1 - 50, x1 - 22, y1 - 50), fill=(255, 255, 255, 22), width=1)
        base.alpha_composite(ov)
        d = ImageDraw.Draw(base)
        d.text((x0 + 22, y1 - 38), "  ·  ".join(meta), font=fm, fill=SUB + (255,))


def build(c, out):
    acc = hex2rgb(c.get("accent", "#4CC2FF"))
    acc2 = hex2rgb(c.get("accent2", "#8B5CF6"))
    base = background(acc, acc2, c.get("title", "x"), c)
    d = ImageDraw.Draw(base)
    pad = 56
    title = c.get("title", "")
    m = re.match(r"\s*(\d+)\s*(.*)", title)
    num, rest = (m.group(1), m.group(2)) if m else ("", title)
    x = pad
    if num:
        fnum = font("bold", 168)
        d.text((pad, 18), num, font=fnum, fill=acc + (255,))
        x = pad + d.textlength(num, font=fnum) + 22
    ft = font("bold", 50)
    lines = wrap(d, rest, ft, S - x - pad)[:2]
    ty = 58 if len(lines) == 2 else 84
    for ln in lines:
        d.text((x, ty), ln, font=ft, fill=(255, 255, 255, 255))
        ty += 58
    if c.get("subtitle"):
        d.text((x, ty + 6), fit(d, c["subtitle"], font("med", 24), S - x - pad), font=font("med", 24),
               fill=SUB + (255,))
    if c.get("date"):
        fdt = font("med", 20)
        d.text((S - pad - d.textlength(c["date"], font=fdt), 30), c["date"], font=fdt, fill=(200, 203, 215, 200))

    # flatten tiers to ranked items
    ranked = []
    if c.get("tiers"):
        for t in c["tiers"]:
            for it in t["items"]:
                ranked.append((t["label"].upper(), it))
    else:
        ranked = [(f"{i + 1:02d}", it) for i, it in enumerate(c["items"][:8])]
    ranked = ranked[:8]

    top, bottom = 250, S - (130 if c.get("cmd") else 80)
    gap = 14
    W = S - 2 * pad
    n = len(ranked)
    # bento rows: first row 2 big cards, then rows of 3
    plan = {1: [1], 2: [2], 3: [1, 2], 4: [2, 2], 5: [2, 3], 6: [3, 3], 7: [2, 2, 3], 8: [2, 3, 3]}[max(1, n)]
    rows, k = [], 0
    for cnt in plan:
        rows.append(ranked[k:k + cnt])
        k += cnt
    weights = [1.25] + [1.0] * (len(rows) - 1)
    H = bottom - top - gap * (len(rows) - 1)
    y = top
    for ri, row in enumerate(rows):
        rh = H * weights[ri] / sum(weights)
        cw = (W - gap * (len(row) - 1)) / len(row)
        for ci, (rank, it) in enumerate(row):
            bx = pad + ci * (cw + gap)
            card(base, (bx, y, bx + cw, y + rh), it, rank, acc, acc2, big=(ri == 0))
        y += rh + gap

    d = ImageDraw.Draw(base)
    if c.get("cmd"):
        cy0 = S - 112
        glass(base, (pad, cy0, S - pad, cy0 + 58), radius=14, fill=(16, 17, 22), border=34)
        d = ImageDraw.Draw(base)
        fm = font("mono", 22)
        d.text((pad + 24, cy0 + 16), "$", font=fm, fill=acc + (255,))
        d.text((pad + 48, cy0 + 16), fit(d, c["cmd"], fm, W - 80), font=fm, fill=TXT + (255,))
    fm2 = font("med", 22)
    lab = "@anvarov_si"
    d.text((S - pad - d.textlength(lab, font=fm2), S - 44), lab, font=fm2, fill=SUB + (255,))
    base.convert("RGB").save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
