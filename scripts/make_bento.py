"""Modern "bento + glass" compilation image (1080x1080) for «Dasturchilar uchun».

Same list.json as make_list.py (title, subtitle, date, cmd, tiers | items with name/desc/stars/badge).
Mesh-gradient background with film grain, a huge accent number, frosted-glass cards laid out as
a bento grid (S-tier cards are wider), a glass command bar and @anvarov_si.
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


def background(acc, acc2, seed):
    r = random.Random(seed)
    img = Image.new("RGB", (S, S), (8, 9, 14))
    blobs = Image.new("RGB", (S, S), (0, 0, 0))
    b = ImageDraw.Draw(blobs)
    b.ellipse((560, -260, 1360, 520), fill=acc)
    b.ellipse((-320, 520, 520, 1360), fill=acc2)
    b.ellipse((300, 380, 900, 980), fill=mix(acc, acc2, 0.5))
    blobs = blobs.filter(ImageFilter.GaussianBlur(190))
    img = Image.blend(img, blobs, 0.62)
    # film grain
    noise = Image.effect_noise((S, S), 28).convert("RGB")
    img = Image.blend(img, noise, 0.045)
    # dotted grid
    d = ImageDraw.Draw(img)
    for x in range(30, S, 40):
        for y in range(30, S, 40):
            d.point((x, y), fill=(255, 255, 255))
    return img.convert("RGBA")


def glass(base, box, radius=26, tint=(255, 255, 255), alpha=22, border=46):
    x0, y0, x1, y1 = [int(v) for v in box]
    region = base.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(22))
    over = Image.new("RGBA", region.size, tint + (alpha,))
    region = Image.alpha_composite(region.convert("RGBA"), over)
    mask = Image.new("L", region.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), radius=radius, fill=255)
    base.paste(region, (x0, y0), mask)
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=(255, 255, 255, border), width=2)
    od.line((x0 + radius, y0 + 1, x1 - radius, y0 + 1), fill=(255, 255, 255, 90), width=1)
    base.alpha_composite(ov)
    return ImageDraw.Draw(base)


def tile(base, x, y, sz, ch, acc, acc2):
    t = Image.new("RGBA", (sz, sz))
    td = ImageDraw.Draw(t)
    for i in range(sz):
        td.line((0, i, sz, i), fill=mix(acc, acc2, i / sz) + (255,))
    m = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, sz - 1, sz - 1), radius=int(sz * 0.3), fill=255)
    base.paste(t, (int(x), int(y)), m)
    d = ImageDraw.Draw(base)
    f = font("bold", int(sz * 0.46))
    w = d.textlength(ch, font=f)
    d.text((x + (sz - w) / 2, y + sz * 0.2), ch, font=f, fill=(255, 255, 255, 255))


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
    d = glass(base, box, radius=26, alpha=26 if big else 18, border=70 if big else 40)
    sz = 64 if big else 50
    tile(base, x0 + 22, y0 + 22, sz, (it["name"].strip() or "?")[0].upper(), acc, acc2)
    d = ImageDraw.Draw(base)
    fr = font("bold", 22)
    d.text((x1 - 22 - d.textlength(rank, font=fr), y0 + 22), rank, font=fr, fill=acc + (230,))
    tw = x1 - x0 - 44
    fn = font("bold", 30 if big else 24)
    fd = font("reg", 21 if big else 18)
    y = y0 + 22 + sz + 16
    for ln in wrap(d, it["name"], fn, tw)[:2]:
        d.text((x0 + 22, y), fit(d, ln, fn, tw), font=fn, fill=(255, 255, 255, 255))
        y += fn.size + 6
    for ln in wrap(d, it.get("desc", ""), fd, tw)[:2]:
        d.text((x0 + 22, y), fit(d, ln, fd, tw), font=fd, fill=(205, 208, 222, 255))
        y += fd.size + 5
    px, py = x0 + 22, y1 - 22 - 30
    fb = font("semi", 17)
    if it.get("stars"):
        px += pill(base, px, py, "★ " + kfmt(it["stars"]), fb, (255, 255, 255, 255), acc + (210,)) + 8
    if it.get("badge"):
        pill(base, px, py, str(it["badge"]), fb, (255, 255, 255, 235), (255, 255, 255, 38))


def build(c, out):
    acc = hex2rgb(c.get("accent", "#F59E0B"))
    acc2 = hex2rgb(c.get("accent2", "#8B5CF6"))
    base = background(acc, acc2, c.get("title", "x"))
    d = ImageDraw.Draw(base)
    pad = 56
    title = c.get("title", "")
    m = re.match(r"\s*(\d+)\s*(.*)", title)
    num, rest = (m.group(1), m.group(2)) if m else ("", title)
    x = pad
    if num:
        fnum = font("bold", 168)
        g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((pad, 18), num, font=fnum, fill=acc + (255,))
        base.alpha_composite(g.filter(ImageFilter.GaussianBlur(24)))
        # gradient number
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).text((pad, 18), num, font=fnum, fill=255)
        grad = Image.new("RGBA", (S, S))
        gd = ImageDraw.Draw(grad)
        for yy in range(0, 240):
            gd.line((0, yy, S, yy), fill=mix((255, 255, 255), acc, min(1, yy / 200)) + (255,))
        base.paste(grad, (0, 0), mask)
        d = ImageDraw.Draw(base)
        x = pad + d.textlength(num, font=fnum) + 22
    ft = font("bold", 50)
    lines = wrap(d, rest, ft, S - x - pad)[:2]
    ty = 58 if len(lines) == 2 else 84
    for ln in lines:
        d.text((x, ty), ln, font=ft, fill=(255, 255, 255, 255))
        ty += 58
    if c.get("subtitle"):
        d.text((x, ty + 6), fit(d, c["subtitle"], font("med", 24), S - x - pad), font=font("med", 24),
               fill=(215, 218, 230, 255))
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
        glass(base, (pad, cy0, S - pad, cy0 + 58), radius=29, alpha=30, border=60)
        d = ImageDraw.Draw(base)
        fm = font("mono", 22)
        d.text((pad + 24, cy0 + 16), "$", font=fm, fill=acc + (255,))
        d.text((pad + 48, cy0 + 16), fit(d, c["cmd"], fm, W - 80), font=fm, fill=(240, 242, 250, 255))
    fm2 = font("med", 22)
    lab = "@anvarov_si"
    d.text((S - pad - d.textlength(lab, font=fm2), S - 44), lab, font=fm2, fill=(220, 222, 235, 220))
    base.convert("RGB").save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
