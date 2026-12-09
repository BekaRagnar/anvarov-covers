"""Terminal-style 1080x1080 cover for CYBERSECURITY posts (@anvarov_si).

Used automatically by make_square.py / make_anim.py when cover.json has
"style": "terminal" or the tag is "Kiberxavfsizlik".

Extra optional fields in cover.json:
  "alert": "ALERT" | "LEAK" | "CVE" | "PATCH" ...   (short label, default ALERT)
  "lines": ["184 965 karta · CVV bilan", "26 ta tashkilot tekshirilgan"]  (up to 3 short REAL facts)
  "icon": leak|breach|cve|patch|scam|alert|card|ai|phone|password  (vector illustration; default by alert)
"""
import os

from PIL import Image, ImageDraw, ImageFilter

S = 1080
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
BG = (11, 18, 16)
GREEN = (93, 202, 165)
GREEN_D = (29, 158, 117)
TEXT = (225, 245, 238)
RED = (240, 115, 110)


def mono(size, bold=False):
    from PIL import ImageFont
    p = os.path.join(FD, "JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf")
    if not os.path.exists(p):
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    return ImageFont.truetype(p, size)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def date_iso(c):
    dt = c.get("date", "")
    p = dt.split(".")
    return f"{p[2]}-{p[1]}-{p[0]}" if len(p) == 3 else dt


def render(c, t=1.0, cursor_on=True):
    """t in 0..1: typing progress (prompt -> meta -> title -> facts)."""
    img = Image.new("RGB", (S, S), BG)
    # faint scanlines + soft green glow in a corner
    glow = Image.new("RGB", (S, S), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((560, -380, 1460, 420), fill=(14, 80, 60))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(180)), 0.45)
    d = ImageDraw.Draw(img)
    for y in range(0, S, 4):
        d.line((0, y, S, y), fill=(14, 22, 20))
    from backgrounds import apply as apply_bg
    img = apply_bg(img, dict(c, bg_opacity=c.get("bg_opacity", 0.16)), GREEN_D).convert("RGB")
    d = ImageDraw.Draw(img)
    pad = 72

    try:
        from term_icons import render_png
        ill = render_png(c, 270)
        glow_l = Image.new("RGB", (S, S), (0, 0, 0))
        ImageDraw.Draw(glow_l).ellipse((660, 90, 1020, 450), fill=(20, 90, 70))
        img = Image.blend(img, glow_l.filter(ImageFilter.GaussianBlur(90)), 0.35)
        img.paste(ill, (S - pad - 270, 135), ill)
        d = ImageDraw.Draw(img)
    except Exception as e:  # illustration is optional
        print("illustration skipped:", e)
    prompt = "$ anvarov --news --kiber"
    meta = f"> {date_iso(c)} · {c.get('alert', 'ALERT').upper()}"
    title = c["title"]
    facts = [f"[!] {x}" for x in (c.get("lines") or [])[:3]]

    # typing budget split
    seq = [prompt, meta, title] + facts
    total = sum(len(s) for s in seq)
    shown = int(total * max(0.0, min(1.0, t)))

    def take(s):
        nonlocal shown
        n = min(len(s), shown)
        shown -= n
        return s[:n], n == len(s)

    fp = mono(30)
    p_txt, p_done = take(prompt)
    d.text((pad, 74), p_txt, font=fp, fill=GREEN)
    d.text((S - pad - d.textlength(c.get("tag", "Kiberxavfsizlik").upper(), font=mono(22)), 82),
           c.get("tag", "Kiberxavfsizlik").upper(), font=mono(22), fill=GREEN_D)

    fm = mono(28, True)
    m_txt, m_done = take(meta)
    y = 330
    d.text((pad, y), m_txt, font=fm, fill=RED if any(k in meta for k in ("ALERT", "LEAK", "BREACH", "SCAM")) else GREEN_D)
    y += 70

    # title size to fit <= 5 lines
    for size in (58, 52, 48, 44, 40):
        ft = mono(size, True)
        lines = wrap(d, title, ft, S - 2 * pad)
        if len(lines) <= 4:
            break
    t_txt, t_done = take(title)
    # render typed part of the wrapped lines
    left = len(t_txt)
    last_xy = (pad, y)
    for ln in lines:
        part = ln[:max(0, left)]
        if part:
            d.text((pad, y), part, font=ft, fill=TEXT)
            last_xy = (pad + d.textlength(part, font=ft), y)
        left -= len(ln) + 1
        y += int(size * 1.25)

    cur_font, cur_xy = ft, last_xy
    y += 26
    ff = mono(30)
    for fx in facts:
        f_txt, _ = take(fx)
        if f_txt:
            d.text((pad, y), f_txt, font=ff, fill=GREEN)
            cur_font, cur_xy = ff, (pad + d.textlength(f_txt, font=ff), y)
        y += 46

    if cursor_on:
        cw = d.textlength("_", font=cur_font)
        h = cur_font.size
        x0, y0 = cur_xy
        d.rectangle((x0 + 4, y0 + int(h * 0.15), x0 + 4 + cw, y0 + int(h * 1.05)), fill=GREEN)

    fo = mono(26)
    d.line((pad, S - 112, S - pad, S - 112), fill=(30, 60, 50), width=2)
    d.text((pad, S - 86), "ANVAROV", font=mono(26, True), fill=TEXT)
    lab = "@anvarov_si"
    d.text((S - pad - d.textlength(lab, font=fo), S - 86), lab, font=fo, fill=GREEN)
    return img


def is_terminal(c):
    return c.get("style") == "terminal" or "kiberxavfsizlik" in str(c.get("tag", "")).lower()
