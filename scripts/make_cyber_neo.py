"""Cyber cover, "neo-green" style (1080x1080): black canvas, green glow and light streaks,
dot-matrix headline, outlined green callout, green-toned real photo, footer pill.

cover.json:
{"style": "neo", "title": "Telegram akkaunt", "title2": "qanday o'g'irlanadi?",
 "callout": ["\"Ovoz bering\" havolasi —", "*1 bosish* kifoya"],   # *word* = green italic accent
 "tag": "KIBERXAVFSIZLIK", "alert": "SCAM", "photo": "photos/x.jpg", "date": "17.12.2026",
 "credit": "Foto: Name / Unsplash", "accent": "#3DFF8A"}
"""
import json
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font, wrap  # noqa: E402

S = 1080
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOTO = os.path.join(ROOT, "fonts", "Doto.ttf")
BLACK = (4, 8, 6)
WHITE = (240, 246, 242)


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def doto(size, weight=900):
    f = ImageFont.truetype(DOTO, size)
    try:
        f.set_variation_by_axes([0, weight])
    except Exception:
        pass
    return f


def background(acc):
    img = Image.new("RGB", (S, S), BLACK)
    glow = Image.new("RGB", (S, S), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((-200, 700, 1280, 1500), fill=acc)          # bottom glow
    g.ellipse((500, -500, 1500, 350), fill=tuple(int(c * 0.55) for c in acc))  # top-right glow
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(190)), 0.55)
    # vertical light streaks
    st = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(st)
    rnd = random.Random(7)
    for _ in range(70):
        x = rnd.randint(0, S)
        w = rnd.choice([1, 1, 2, 3, 6])
        a = rnd.randint(10, 46)
        d.rectangle((x, 0, x + w, S), fill=a)
    fade = Image.linear_gradient("L").resize((S, S))  # brighter towards bottom
    st = ImageChops.multiply(st, ImageOps.autocontrast(fade))
    st = st.filter(ImageFilter.GaussianBlur(1.2))
    img = Image.composite(Image.new("RGB", (S, S), acc), img, st)
    return img


def tint_photo(path, acc, box):
    w, h = box[2] - box[0], box[3] - box[1]
    ph = ImageOps.fit(Image.open(path).convert("L"), (w, h), centering=(0.5, 0.45))
    ph = ImageOps.autocontrast(ph, cutoff=1)
    col = ImageOps.colorize(ph, black=BLACK, mid=tuple(int(c * 0.6) for c in acc), white=(225, 255, 235), midpoint=150)
    # soft vignette mask so the photo melts into the canvas
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((110, 110, w - 110, h - 40), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(110))
    lum = ph.point(lambda v: min(255, int(v * 1.25)))  # dark parts of the photo dissolve into the canvas
    m = ImageChops.multiply(m, lum)
    return col, m


def rich_line(d, x, y, text, f_reg, f_it, acc):
    """'*word*' parts are drawn in accent colour."""
    parts = text.split("*")
    cx = x
    for i, p in enumerate(parts):
        if not p:
            continue
        f = f_it if i % 2 else f_reg
        d.text((cx, y), p, font=f, fill=acc if i % 2 else WHITE)
        cx += d.textlength(p, font=f)


def rich_width(d, text, f_reg, f_it):
    return sum(d.textlength(p, font=(f_it if i % 2 else f_reg)) for i, p in enumerate(text.split("*")) if p)


def main(cfg_path, out):
    c = json.load(open(cfg_path))
    acc = hx(c.get("accent", "#3DFF8A"))
    img = background(acc)

    # photo in the lower-middle area
    if c.get("photo") and os.path.exists(c["photo"]):
        box = (40, 380, S - 40, S - 110)
        col, m = tint_photo(c["photo"], acc, box)
        img.paste(col, box[:2], m)

    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # top row: handle + tag
    d.text((72, 64), "@anvarov_si", font=font("semi", 28), fill=WHITE + (230,))
    tag = f"{c.get('alert', 'ALERT')} · {c.get('tag', 'KIBERXAVFSIZLIK')}"
    tf = font("mono", 22)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle((S - 72 - tw - 36, 58, S - 72, 102), 8, outline=acc + (220,), width=2, fill=acc + (40,))
    d.text((S - 72 - tw - 18, 68), tag, font=tf, fill=acc)

    # dot-matrix headline (2 lines), auto-fit
    t1, t2 = c.get("title", ""), c.get("title2", "")
    size = 92
    while size > 50 and max(d.textlength(t1, font=doto(size)), d.textlength(t2, font=doto(size))) > S - 144:
        size -= 2
    hf = doto(size)
    y = 140
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for t, colr in ((t1, WHITE), (t2, acc)):
        gd.text((72, y), t, font=hf, fill=acc + (150,))
        d.text((72, y), t, font=hf, fill=colr)
        y += int(size * 1.08)
    ov = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)), ov)
    d = ImageDraw.Draw(ov)

    # outlined callout box
    lines = c.get("callout", [])[:2]
    if lines:
        fr, fi = font("med", 34), font("med", 34)
        try:
            fi = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-MediumItalic.otf", 34)
        except Exception:
            pass
        bw = max(rich_width(d, ln, fr, fi) for ln in lines) + 56
        by = y + 26
        bh = 26 + 46 * len(lines)
        d.rectangle((72, by, 72 + bw, by + bh), fill=(10, 60, 30, 170), outline=acc + (235,), width=2)
        d.rectangle((72, by, 78, by + bh), fill=acc)
        for k, ln in enumerate(lines):
            rich_line(d, 100, by + 14 + k * 46, ln, fr, fi, acc)
        d.ellipse((72 + bw - 6, by + bh - 6, 72 + bw + 6, by + bh + 6), fill=acc)  # corner dot

    # footer pill
    fy = S - 96
    d.rounded_rectangle((72, fy, S - 72, fy + 44), 22, outline=(255, 255, 255, 90), width=2)
    d.text((100, fy + 9), c.get("date", ""), font=font("semi", 22), fill=WHITE + (220,))
    d.line((260, fy + 22, S - 300, fy + 22), fill=(255, 255, 255, 60), width=1)
    lab = "t.me/anvarov_si"
    d.text((S - 100 - d.textlength(lab, font=font("semi", 22)), fy + 9), lab, font=font("semi", 22), fill=WHITE + (220,))
    if c.get("credit"):
        cf = font("reg", 14)
        d.text((S - 72 - d.textlength(c["credit"], font=cf), fy + 54), c["credit"], font=cf, fill=(255, 255, 255, 70))

    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    img.save(out)
    print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
