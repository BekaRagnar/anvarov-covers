"""Explainer video (SQUARE=1 → 1080x1080, the channel default; otherwise vertical 1080x1920) with Uzbek voice-over.

Usage: make_explainer.py explainers/<slug>.json out.mp4
Each scene: tag, t1 (white), t2 (accent), animated diagram card (type), takeaway note, progress bar.
Scene length = its voice clip (voice/<slug>_<i>.wav) + padding. Channel style: dark L0 canvas,
L1 cards with 1px subtle border, one accent per scene, @anvarov_si.
"""
import json
import math
import os
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font, wrap  # noqa: E402

SQUARE = os.environ.get("SQUARE") == "1"
W, H, FPS = (1080, 1080, 30) if SQUARE else (1080, 1920, 30)
VH = 1920  # diagrams are always drawn on the vertical canvas
SQ_SCALE, SQ_Y = 0.86, 300
CANVAS = (11, 12, 16)
CARD = (20, 22, 28)
WHITE = (238, 240, 245)
MUTED = (140, 147, 162)
DIM = (60, 66, 80)
X = 72
PAD = 0.6


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wav_len(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


def base_layer(acc):
    img = Image.new("RGB", (W, H), CANVAS)
    try:  # backgrounds.py works on 1080x1080: build a square, mirror it down to fill the height
        from backgrounds import apply as apply_bg
        sq = apply_bg(Image.new("RGB", (W, W), CANVAS), {"title": "explainer", "bg": "hextech", "bg_opacity": 0.10}, acc).convert("RGB")
        img.paste(sq, (0, 0))
        if H > W:
            img.paste(sq.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, W, H - W)), (0, W))
    except Exception as e:  # background is optional
        print("bg skipped:", e)
    tint = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(tint).ellipse((500, -700, 1700, 500), fill=acc)
    img = Image.blend(img, tint.filter(ImageFilter.GaussianBlur(260)), 0.14)
    return img.convert("RGBA")


def card(d, box, r=26):
    d.rounded_rectangle(box, r, fill=CARD + (242,), outline=(255, 255, 255, 26), width=1)
    d.line((box[0] + r, box[1] + 1, box[2] - r, box[1] + 1), fill=(255, 255, 255, 16))


CARD_BOX = (X, 620, W - X, 1320) if SQUARE else (X, 620, W - X, 1400)


def header_sq(d, s, acc, t, i, n, now_t):
    d.text((X, 44), "@anvarov_si", font=font("semi", 26), fill=MUTED)
    lab = f"{i + 1:02d}/{n:02d}"
    d.text((W - X - d.textlength(lab, font=font("mono", 24)), 48), lab, font=font("mono", 24), fill=MUTED)
    a = ease(t / 0.45)
    off = int((1 - a) * 24)
    d.text((X, 100 + off), s["tag"], font=font("mono", 26), fill=acc + (int(255 * a),))
    size = 64
    while size > 44 and max(d.textlength(s["t1"], font=font("bold", size)), d.textlength(s["t2"], font=font("bold", size))) > W - 2 * X:
        size -= 2
    f = font("bold", size)
    d.text((X, 140 + off), s["t1"], font=f, fill=WHITE + (int(255 * a),))
    d.text((X, 212 + off), s["t2"], font=f, fill=acc + (int(255 * a),))
    seg_w = (W - 2 * X - (n - 1) * 12) / n
    for k in range(n):
        x0 = X + k * (seg_w + 12)
        d.rounded_rectangle((x0, H - 30, x0 + seg_w, H - 25), 3, fill=DIM)
        frac = 1 if k < i else (now_t if k == i else 0)
        if frac > 0:
            d.rounded_rectangle((x0, H - 30, x0 + seg_w * frac, H - 25), 3, fill=acc)


def note_sq(d, s, acc, t):
    a = ease((t - 0.5) / 0.5)
    if a <= 0:
        return
    off = int((1 - a) * 16)
    box = (X, 936 + off, W - X, 1036 + off)
    d.rounded_rectangle(box, 18, fill=CARD + (int(242 * a),), outline=(255, 255, 255, int(26 * a)), width=1)
    d.rounded_rectangle((X, box[1], X + 6, box[3]), 3, fill=acc + (int(255 * a),))
    l1 = wrap(d, s["note1"], font("bold", 32), W - 2 * X - 70)[0]
    l2 = wrap(d, s["note2"], font("reg", 26), W - 2 * X - 70)[0]
    d.text((X + 34, box[1] + 16), l1, font=font("bold", 32), fill=WHITE + (int(255 * a),))
    d.text((X + 34, box[1] + 60), l2, font=font("reg", 26), fill=MUTED + (int(255 * a),))


def header(d, s, acc, t, i, n, total_t, now_t):
    d.text((X, 96), "@anvarov_si", font=font("semi", 30), fill=MUTED)
    lab = f"{i + 1:02d}/{n:02d}"
    d.text((W - X - d.textlength(lab, font=font("mono", 28)), 100), lab, font=font("mono", 28), fill=MUTED)
    a = ease(t / 0.45)
    off = int((1 - a) * 30)
    d.text((X, 230 + off), s["tag"], font=font("mono", 30), fill=acc + (int(255 * a),))
    size = 92
    while size > 60 and max(d.textlength(s["t1"], font=font("bold", size)), d.textlength(s["t2"], font=font("bold", size))) > W - 2 * X:
        size -= 2
    f = font("bold", size)
    d.text((X, 290 + off), s["t1"], font=f, fill=WHITE + (int(255 * a),))
    d.text((X, 395 + off), s["t2"], font=f, fill=acc + (int(255 * a),))
    # progress segments
    seg_w = (W - 2 * X - (n - 1) * 12) / n
    for k in range(n):
        x0 = X + k * (seg_w + 12)
        d.rounded_rectangle((x0, H - 110, x0 + seg_w, H - 104), 3, fill=DIM)
        frac = 1 if k < i else (now_t if k == i else 0)
        if frac > 0:
            d.rounded_rectangle((x0, H - 110, x0 + seg_w * frac, H - 104), 3, fill=acc)


def note(d, s, acc, t):
    a = ease((t - 0.5) / 0.5)
    if a <= 0:
        return
    off = int((1 - a) * 24)
    box = (X, 1460 + off, W - X, 1670 + off)
    d.rounded_rectangle(box, 22, fill=CARD + (int(242 * a),), outline=(255, 255, 255, int(26 * a)), width=1)
    d.rounded_rectangle((X, box[1], X + 6, box[3]), 3, fill=acc + (int(255 * a),))
    y = box[1] + 40
    for ln in wrap(d, s["note1"], font("bold", 40), W - 2 * X - 80)[:2]:
        d.text((X + 40, y), ln, font=font("bold", 40), fill=WHITE + (int(255 * a),)); y += 52
    for ln in wrap(d, s["note2"], font("reg", 32), W - 2 * X - 80)[:2]:
        d.text((X + 40, y + 6), ln, font=font("reg", 32), fill=MUTED + (int(255 * a),)); y += 42


def wave_pts(x0, x1, mid, amp, t, freq=0.045, seed=0.0, decay=True):
    pts = []
    for x in range(int(x0), int(x1), 3):
        u = (x - x0) / (x1 - x0)
        env = (0.25 + 0.75 * math.exp(-((u - 0.25) ** 2) / 0.05)) if decay else 0.7
        y = mid + amp * env * (math.sin(x * freq + t * 6 + seed) * 0.7 + math.sin(x * freq * 2.3 - t * 4 + seed) * 0.3)
        pts.append((x, y))
    return pts


def bars(d, x0, x1, mid, t, col, n=40, seed=0):
    step = (x1 - x0) / n
    for k in range(n):
        a = 0.25 + 0.75 * abs(math.sin(k * 0.37 + seed) * math.sin(k * 0.11 + 1 + seed))
        a *= 0.7 + 0.3 * math.sin(t * 5 + k * 0.6)
        h = 8 + a * 70
        cx = x0 + k * step + step / 2
        d.rounded_rectangle((cx - 4, mid - h, cx + 4, mid + h), 4, fill=col)


# ---- diagrams -------------------------------------------------------------

def d_wave(d, s, acc, t, L):
    card(d, CARD_BOX)
    x0, x1 = CARD_BOX[0] + 50, CARD_BOX[2] - 50
    d.text((x0, CARD_BOX[1] + 44), "SIZNING OVOZINGIZ", font=font("mono", 26), fill=MUTED)
    bars(d, x0, x1, CARD_BOX[1] + 250, t, (210, 214, 224))
    # recording window: 3 seconds highlighted
    p = ease(t / 2.0)
    wx1 = x0 + (x1 - x0) * 0.32 * p
    d.rounded_rectangle((x0 - 10, CARD_BOX[1] + 150, wx1 + 10, CARD_BOX[1] + 350), 14, outline=acc, width=3)
    if p > 0.5:
        d.text((x0, CARD_BOX[1] + 370), "3 soniya", font=font("bold", 34), fill=acc)
    d.text((x0, CARD_BOX[1] + 470), "AI NUSXA", font=font("mono", 26), fill=acc)
    c = ease((t - 1.5) / 1.5)
    if c > 0:
        xc = x0 + (x1 - x0) * c
        pts = wave_pts(x0, xc, CARD_BOX[1] + 600, 60, t, seed=1.3)
        if len(pts) > 1:
            d.line(pts, fill=acc, width=5, joint="curve")


def d_pipeline(d, s, acc, t, L):
    card(d, CARD_BOX)
    cy = CARD_BOX[1] + 300
    bx = (W // 2 - 130, cy - 110, W // 2 + 130, cy + 110)
    left = wave_pts(CARD_BOX[0] + 40, bx[0] - 30, cy, 50, t, decay=False)
    d.line(left, fill=(210, 214, 224), width=4)
    rp = ease((t - 0.8) / 1.5)
    if rp > 0:
        right = wave_pts(bx[2] + 30, bx[2] + 30 + (CARD_BOX[2] - 40 - bx[2] - 30) * rp, cy, 50, t, seed=0.4, decay=False)
        if len(right) > 1:
            d.line(right, fill=acc, width=4)
    # pulse moving through
    ph = (t * 0.7) % 1
    px = CARD_BOX[0] + 40 + (CARD_BOX[2] - CARD_BOX[0] - 80) * ph
    d.ellipse((px - 10, cy - 10, px + 10, cy + 10), fill=acc)
    d.rounded_rectangle(bx, 24, fill=(28, 31, 40), outline=acc, width=3)
    tw = d.textlength("AI", font=font("bold", 80))
    d.text((W // 2 - tw / 2, cy - 52), "AI", font=font("bold", 80), fill=acc)
    labels = s.get("labels", ["TEMBR", "OHANG", "TEZLIK"])[:3]
    for k, lab in enumerate(labels):
        a = ease((t - 0.4 - k * 0.5) / 0.4)
        if a <= 0:
            continue
        f = font("mono", 30)
        w = d.textlength(lab, font=f) + 48
        xx = CARD_BOX[0] + 60 + k * ((CARD_BOX[2] - CARD_BOX[0] - 120) / 3)
        yy = CARD_BOX[1] + 520
        d.rounded_rectangle((xx, yy, xx + w, yy + 70), 14, outline=acc + (int(200 * a),), width=2)
        d.text((xx + 24, yy + 18), lab, font=f, fill=WHITE + (int(255 * a),))


def d_match(d, s, acc, t, L):
    card(d, CARD_BOX)
    x0, x1 = CARD_BOX[0] + 50, CARD_BOX[2] - 50
    d.text((x0, CARD_BOX[1] + 44), "ASL OVOZ", font=font("mono", 26), fill=MUTED)
    d.line(wave_pts(x0, x1, CARD_BOX[1] + 160, 55, t), fill=(210, 214, 224), width=4)
    d.text((x0, CARD_BOX[1] + 260), "AI NUSXA", font=font("mono", 26), fill=acc)
    d.line(wave_pts(x0, x1, CARD_BOX[1] + 380, 55, t + 0.03, seed=0.15), fill=acc, width=4)
    p = ease((t - 0.6) / 2.2)
    by = CARD_BOX[1] + 540
    d.rounded_rectangle((x0, by, x1, by + 34), 17, fill=(32, 35, 45))
    d.rounded_rectangle((x0, by, x0 + max(34, (x1 - x0) * 0.85 * p), by + 34), 17, fill=acc)
    val = f"{int(round(85 * p))}%"
    d.text((x0, by + 60), val, font=font("bold", 64), fill=WHITE)
    lab = "o'xshashlik"
    d.text((x0 + d.textlength(val, font=font("bold", 64)) + 18, by + 84), lab, font=font("reg", 34), fill=MUTED)


def d_call(d, s, acc, t, L):
    card(d, CARD_BOX)
    cx = W // 2
    cy = CARD_BOX[1] + 220
    for k in range(3):  # ringing pulses
        ph = (t * 0.9 + k / 3) % 1
        r = 70 + ph * 120
        a = int(140 * (1 - ph))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=acc + (a,), width=3)
    d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=acc)
    # phone glyph
    d.rounded_rectangle((cx - 22, cy - 38, cx + 22, cy + 38), 10, outline=(255, 255, 255), width=5)
    d.ellipse((cx - 5, cy + 22, cx + 5, cy + 32), fill=(255, 255, 255))
    f = font("bold", 44)
    name = "Onam"
    d.text((cx - d.textlength(name, font=f) / 2, cy + 120), name, font=f, fill=WHITE)
    sub = "Kiruvchi qo'ng'iroq..."
    d.text((cx - d.textlength(sub, font=font("reg", 30)) / 2, cy + 175), sub, font=font("reg", 30), fill=MUTED)
    a = ease((t - 1.2) / 0.5)
    if a > 0:
        msg = "“Muammoga tushdim, tezda pul o'tkaz!”"
        bf = font("semi", 36)
        lines = wrap(d, msg, bf, CARD_BOX[2] - CARD_BOX[0] - 140)
        bh = 40 + 48 * len(lines)
        by = CARD_BOX[3] - 60 - bh + int((1 - a) * 20)
        d.rounded_rectangle((CARD_BOX[0] + 50, by, CARD_BOX[2] - 50, by + bh), 22, fill=(40, 30, 28, int(255 * a)), outline=acc + (int(180 * a),), width=2)
        for j, ln in enumerate(lines):
            d.text((CARD_BOX[0] + 80, by + 22 + j * 48), ln, font=bf, fill=WHITE + (int(255 * a),))


def d_checklist(d, s, acc, t, L):
    card(d, CARD_BOX)
    items = s.get("items", [])
    span = max(1.0, (L - 1.5) / max(1, len(items)))
    for k, it in enumerate(items):
        a = ease((t - 0.8 - k * span) / 0.4)
        if a <= 0:
            continue
        yy = CARD_BOX[1] + 60 + k * 210 + int((1 - a) * 20)
        box = (CARD_BOX[0] + 40, yy, CARD_BOX[2] - 40, yy + 170)
        d.rounded_rectangle(box, 20, fill=(28, 31, 40, int(255 * a)), outline=(255, 255, 255, int(24 * a)), width=1)
        cx, cy = box[0] + 70, yy + 85
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=acc + (int(255 * a),))
        d.line([(cx - 14, cy), (cx - 4, cy + 11), (cx + 15, cy - 12)], fill=CANVAS, width=7, joint="curve")
        f = font("semi", 38)
        lines = wrap(d, it, f, box[2] - box[0] - 160)
        ty = cy - 24 * len(lines)
        for ln in lines:
            d.text((box[0] + 130, ty), ln, font=f, fill=WHITE + (int(255 * a),)); ty += 48


# ---- generic diagrams (for automated topics) ------------------------------

def d_steps(d, s, acc, t, L):
    """s["items"]: 2-4 short steps shown as a numbered vertical flow."""
    card(d, CARD_BOX)
    items = s.get("items", [])[:4]
    n = max(1, len(items))
    span = max(0.6, (L - 1.2) / n)
    gap = (CARD_BOX[3] - CARD_BOX[1] - 80) / n
    for k, it in enumerate(items):
        a = ease((t - 0.5 - k * span) / 0.4)
        yy = CARD_BOX[1] + 40 + k * gap
        cx, cy = CARD_BOX[0] + 80, yy + gap / 2 - 10
        if k < n - 1:
            d.line((cx, cy + 36, cx, cy + gap - 36), fill=(255, 255, 255, 30), width=3)
        if a <= 0:
            d.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), outline=DIM, width=3)
            continue
        d.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=acc + (int(255 * a),))
        num = str(k + 1)
        f = font("bold", 34)
        d.text((cx - d.textlength(num, font=f) / 2, cy - 22), num, font=f, fill=CANVAS)
        tf = font("semi", 38)
        lines = wrap(d, it, tf, CARD_BOX[2] - CARD_BOX[0] - 190)[:2]
        ty = cy - 24 * len(lines) + int((1 - a) * 14)
        for ln in lines:
            d.text((cx + 70, ty), ln, font=tf, fill=WHITE + (int(255 * a),)); ty += 48


def d_stat(d, s, acc, t, L):
    """s["value"] (number), s["unit"], s["label"], optional s["compare"]: [[label, value], ...]."""
    card(d, CARD_BOX)
    x0, x1 = CARD_BOX[0] + 50, CARD_BOX[2] - 50
    p = ease((t - 0.3) / 2.0)
    v = float(s.get("value", 0))
    txt = (f"{v * p:,.0f}" if v >= 10 else f"{v * p:.1f}").replace(",", " ") + s.get("unit", "")
    f = font("bold", 150)
    d.text((x0, CARD_BOX[1] + 50), txt, font=f, fill=acc)
    d.text((x0, CARD_BOX[1] + 230), s.get("label", ""), font=font("semi", 36), fill=MUTED)
    rows = s.get("compare", [])[:3]
    if rows:
        mx = max(float(r[1]) for r in rows) or 1
        for k, (lab, val) in enumerate(rows):
            a = ease((t - 1.0 - k * 0.5) / 0.6)
            yy = CARD_BOX[1] + 340 + k * 130
            d.text((x0, yy), str(lab), font=font("reg", 30), fill=WHITE)
            d.rounded_rectangle((x0, yy + 48, x1, yy + 78), 15, fill=(32, 35, 45))
            w = (x1 - x0) * (float(val) / mx) * a
            col = acc if k == 0 else (120, 128, 146)
            if w > 30:
                d.rounded_rectangle((x0, yy + 48, x0 + w, yy + 78), 15, fill=col)


def d_compare(d, s, acc, t, L):
    """s["left"]: {"title", "items"}, s["right"]: {"title", "items"} — bad vs good."""
    card(d, CARD_BOX)
    mid = (CARD_BOX[0] + CARD_BOX[2]) / 2
    d.line((mid, CARD_BOX[1] + 40, mid, CARD_BOX[3] - 40), fill=(255, 255, 255, 26), width=1)
    for side, (key, col, mark) in enumerate([("left", (229, 72, 77), "×"), ("right", acc, "✓")]):
        blk = s.get(key, {})
        x = CARD_BOX[0] + 40 if side == 0 else mid + 30
        wmax = mid - CARD_BOX[0] - 70
        a0 = ease((t - 0.3 - side * 1.2) / 0.5)
        d.text((x, CARD_BOX[1] + 40), blk.get("title", ""), font=font("bold", 40), fill=col + (int(255 * a0),))
        y = CARD_BOX[1] + 120
        for k, it in enumerate(blk.get("items", [])[:4]):
            a = ease((t - 0.6 - side * 1.2 - k * 0.35) / 0.4)
            if a <= 0:
                continue
            d.text((x, y), mark, font=font("bold", 34), fill=col + (int(255 * a),))
            for ln in wrap(d, it, font("reg", 32), wmax - 44)[:3]:
                d.text((x + 40, y), ln, font=font("reg", 32), fill=WHITE + (int(255 * a),)); y += 42
            y += 26


def d_chat(d, s, acc, t, L):
    """s["messages"]: [["them"|"me", text], ...] — chat/SMS bubbles appearing one by one."""
    card(d, CARD_BOX)
    msgs = s.get("messages", [])[:4]
    span = max(0.7, (L - 1.0) / max(1, len(msgs)))
    y = CARD_BOX[1] + 50
    for k, (who, text) in enumerate(msgs):
        a = ease((t - 0.4 - k * span) / 0.35)
        if a <= 0:
            break
        f = font("reg", 34)
        maxw = (CARD_BOX[2] - CARD_BOX[0]) * 0.72
        lines = wrap(d, text, f, maxw - 50)[:4]
        bw = max(d.textlength(ln, font=f) for ln in lines) + 50
        bh = 30 + 44 * len(lines)
        if who == "me":
            x1 = CARD_BOX[2] - 40; x0 = x1 - bw; fill = acc + (int(230 * a),); tc = CANVAS + (int(255 * a),)
        else:
            x0 = CARD_BOX[0] + 40; x1 = x0 + bw; fill = (40, 44, 56, int(255 * a)); tc = WHITE + (int(255 * a),)
        yy = y + int((1 - a) * 16)
        d.rounded_rectangle((x0, yy, x1, yy + bh), 24, fill=fill)
        for j, ln in enumerate(lines):
            d.text((x0 + 25, yy + 15 + j * 44), ln, font=f, fill=tc)
        y += bh + 28


DIAGRAMS = {"wave": d_wave, "pipeline": d_pipeline, "match": d_match, "call": d_call, "checklist": d_checklist,
            "steps": d_steps, "stat": d_stat, "compare": d_compare, "chat": d_chat}


def main(cfg_path, out):
    c = json.load(open(cfg_path))
    slug, scenes = c["slug"], c["scenes"]
    n = len(scenes)
    clips = [f"voice/{slug}_{i + 1}.wav" for i in range(n)]
    lens = [wav_len(p) + PAD for p in clips]
    tmp = f"/tmp/expl_{slug}"
    os.makedirs(tmp, exist_ok=True)
    # audio: each clip padded to scene length, concatenated
    parts = []
    for i, (p, L) in enumerate(zip(clips, lens)):
        o = f"{tmp}/a{i}.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", p, "-af", f"afade=t=in:d=0.01,areverse,afade=t=in:d=0.04,areverse,adelay=200|200,apad=whole_dur={L:.3f}",
                        "-ar", "48000", "-ac", "1", o], check=True)
        parts.append(o)
    lst = f"{tmp}/list.txt"
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    audio = f"{tmp}/voice.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", audio], check=True)

    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio,
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    prev = None
    for i, (s, L) in enumerate(zip(scenes, lens)):
        acc = hx(s.get("acc", "#4CC2FF"))
        base = base_layer(acc)
        frames = int(round(L * FPS))
        for fidx in range(frames):
            t = fidx / FPS
            img = base.copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            if SQUARE:
                header_sq(d, s, acc, t, i, n, t / L)
                lay = Image.new("RGBA", (W, VH), (0, 0, 0, 0))
                DIAGRAMS[s["type"]](ImageDraw.Draw(lay), s, acc, t, L)
                cb = lay.crop(CARD_BOX)
                cw, ch = int(cb.width * SQ_SCALE), int(cb.height * SQ_SCALE)
                ov.alpha_composite(cb.resize((cw, ch), Image.BILINEAR), ((W - cw) // 2, SQ_Y))
                note_sq(d, s, acc, t)
            else:
                header(d, s, acc, t, i, n, sum(lens), t / L)
                DIAGRAMS[s["type"]](d, s, acc, t, L)
                note(d, s, acc, t)
            img.alpha_composite(ov)
            # smooth crossfade from the previous scene's last frame (no dip to black)
            xf = 0.35
            if t < xf:
                k = ease(t / xf)
                src = prev if prev is not None else Image.new("RGBA", (W, H), CANVAS + (255,))
                img = Image.blend(src, img, k)
            elif i == n - 1 and t > L - 0.4:
                img = Image.blend(Image.new("RGBA", (W, H), CANVAS + (255,)), img, max(0.0, (L - t) / 0.4))
            if fidx == frames - 1:
                prev = img.copy()
            ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    print("ok", out, f"{sum(lens):.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
