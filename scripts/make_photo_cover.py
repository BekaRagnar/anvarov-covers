"""Photo cover 1080x1080: real photo (Unsplash/press) full-bleed + dark gradient + rubric + title + credit.

cover.json: {"style": "photo", "photo": "photos/x.jpg", "tag", "title", "accent", "date", "credit": "Foto: Name / Unsplash"}
"""
import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font, wrap  # noqa: E402

S = 1080


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def render(c):
    acc = hex2rgb(c.get("accent", "#7C5CFF"))
    ph = Image.open(c["photo"]).convert("RGB")
    img = ImageOps.fit(ph, (S, S), Image.LANCZOS, centering=(0.5, 0.4)).convert("RGBA")
    # darken + bottom gradient for legibility
    shade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for y in range(S):
        u = y / S
        a = int(70 + 185 * max(0.0, (u - 0.25) / 0.75) ** 1.3)
        d.line((0, y, S, y), fill=(8, 9, 14, min(245, a)))
    img.alpha_composite(shade)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    X = 70
    # title from the bottom up
    f = font("bold", 76)
    lines = wrap(d, c["title"], f, S - 2 * X)[:3]
    y = S - 150 - len(lines) * 90
    tag = c.get("tag", "").upper()
    if tag:
        tf = font("bold", 28)
        tw = d.textlength(tag, font=tf)
        d.rounded_rectangle((X, y - 80, X + tw + 44, y - 26), 27, fill=acc + (255,))
        d.text((X + 22, y - 72), tag, font=tf, fill=(255, 255, 255))
    for ln in lines:
        d.text((X, y), ln, font=f, fill=(255, 255, 255)); y += 90
    d.line((X, S - 110, S - X, S - 110), fill=(255, 255, 255, 40), width=1)
    small = font("reg", 26)
    d.text((X, S - 88), c.get("date", ""), font=small, fill=(200, 204, 214))
    h = "@anvarov_si"
    d.text((S - X - d.textlength(h, font=small), S - 88), h, font=small, fill=(200, 204, 214))
    cr = c.get("credit", "")
    if cr:  # tiny, faint credit right under the handle
        cf = font("reg", 14)
        d.text((S - X - d.textlength(cr, font=cf), S - 48), cr, font=cf, fill=(255, 255, 255, 55))
    img.alpha_composite(ov)
    return img.convert("RGB")
