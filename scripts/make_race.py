"""Animated "race" line chart (MP4, default 1920x1080 @30fps) — e.g. AI assistants' monthly users.

Usage: python3 make_race.py race.json out.mp4
race.json:
{
  "title": "AI poygasi", "subtitle": "Oylik foydalanuvchilar (taxminiy)",
  "unit": "M",
  "periods": ["2024-01", ..., "2025-12"],     # >= 24 months (2 years)
  "series": [{"name": "ChatGPT", "short": "C", "color": "#10A37F", "values": [... null before launch ...]}],
  "source": "Manba: ...",                        # required for real posts
  "size": [1920, 1080], "seconds": 18, "fps": 30
}
Smoothness: monotone cubic interpolation between months, supersampled anti-aliased lines,
eased playback, damped axis rescaling and damped label movement.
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

CANVAS = (11, 12, 16)
GRID = (30, 33, 42)
TXT = (236, 238, 244)
SUB = (148, 153, 168)
UZ_M = ["Yan", "Fev", "Mar", "Apr", "May", "Iyun", "Iyul", "Avg", "Sen", "Okt", "Noy", "Dek"]
SS = 2  # supersampling for lines


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def plabel(p):
    if len(p) >= 7 and p[4] == "-":
        return f"{UZ_M[int(p[5:7]) - 1]} {p[:4]}"
    return p


def fmt_val(v, unit):
    if unit == "%":
        return f"{v:.1f}%"
    if unit.strip() in ("mlrd", "B"):
        return f"{v:.2f}{unit}"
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


class Mono:
    """Monotone cubic (Fritsch–Carlson, non-uniform x) through known points.
    Built from a dense list with None gaps, or from sparse anchors [(x, y), ...]."""

    def __init__(self, vals=None, anchors=None):
        if anchors is None:
            anchors = [(i, v) for i, v in enumerate(vals) if v is not None]
        anchors = sorted(anchors)
        self.xs = [a[0] for a in anchors]
        self.ys = [a[1] for a in anchors]
        self.start = self.xs[0] if anchors else None
        self.end = self.xs[-1] if anchors else None
        n = len(self.xs)
        if n < 2:
            self.m = [0.0] * n
            return
        h = [self.xs[i + 1] - self.xs[i] for i in range(n - 1)]
        dl = [(self.ys[i + 1] - self.ys[i]) / h[i] for i in range(n - 1)]
        m = [0.0] * n
        m[0], m[-1] = dl[0], dl[-1]
        for i in range(1, n - 1):
            if dl[i - 1] * dl[i] <= 0:
                m[i] = 0.0
            else:
                w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
        self.m, self.h = m, h

    def __call__(self, t):
        if self.start is None or t < self.start - 1e-9:
            return None
        if t >= self.end:
            return self.ys[-1]
        if len(self.xs) == 1:
            return self.ys[0]
        i = max(k for k in range(len(self.xs) - 1) if self.xs[k] <= t)
        hh = self.h[i]
        s = (t - self.xs[i]) / hh
        y0, y1, m0, m1 = self.ys[i], self.ys[i + 1], self.m[i] * hh, self.m[i + 1] * hh
        s2, s3 = s * s, s * s * s
        return (2 * s3 - 3 * s2 + 1) * y0 + (s3 - 2 * s2 + s) * m0 + (-2 * s3 + 3 * s2) * y1 + (s3 - s2) * m1


def ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))


class Renderer:
    def __init__(self, c):
        self.c = c
        self.W, self.H = c.get("size", [1920, 1080])
        idx = {p: i for i, p in enumerate(c["periods"])}
        self.funcs = []
        self.anchor_x = []
        for s_ in c["series"]:
            if s_.get("points"):
                anc = [(idx[p], float(v)) for p, v in s_["points"] if p in idx]
                self.funcs.append(Mono(anchors=anc))
                self.anchor_x.append([a[0] for a in anc])
            else:
                self.funcs.append(Mono(s_["values"]))
                self.anchor_x.append([])
        self.cols = [hex2rgb(s["color"]) for s in c["series"]]
        self.n = len(c["periods"])
        self.label_y = {}
        W, H = self.W, self.H
        self.pad = 80
        self.x0, self.x1 = self.pad + 90, W - 420
        self.y0, self.y1 = 230, H - 130
        self.f_title, self.f_sub = font("bold", 66), font("med", 30)
        self.f_ax, self.f_name, self.f_val = font("med", 24), font("semi", 30), font("bold", 34)
        self.f_period = font("bold", 96)

    def frame(self, t, ymax):
        c, W, H = self.c, self.W, self.H
        x0, x1, y0, y1 = self.x0, self.x1, self.y0, self.y1
        img = Image.new("RGB", (W, H), CANVAS)
        d = ImageDraw.Draw(img, "RGBA")
        d.text((self.pad, 60), c["title"], font=self.f_title, fill=TXT)
        if c.get("subtitle"):
            d.text((self.pad, 140), c["subtitle"], font=self.f_sub, fill=SUB)
        # current period, top-right
        p = c["periods"][min(int(t + 0.5), self.n - 1)]
        lab = plabel(p)
        d.text((W - self.pad - d.textlength(lab, font=self.f_period), 52), lab, font=self.f_period, fill=TXT)
        # grid
        raw = ymax / 4
        e = 10 ** math.floor(math.log10(raw))
        step = next(m * e for m in (1, 2, 2.5, 5, 10) if m * e >= raw)
        v = 0.0
        while v <= ymax * 1.001:
            y = y1 - (y1 - y0) * v / ymax
            d.line((x0, y, x1 + 30, y), fill=GRID, width=1)
            txt = "0" if v == 0 else (f"{v:g}" + c.get("unit", ""))
            d.text((self.pad, y - 14), txt, font=self.f_ax, fill=SUB)
            v += step
        tt = max(t, 1e-3)

        def X(i):
            return x0 + (x1 - x0) * i / tt

        def Y(v):
            return y1 - (y1 - y0) * min(v, ymax * 1.02) / ymax

        # year ticks
        for i, per in enumerate(c["periods"]):
            if per[5:7] == "01" and i <= t:
                x = X(i)
                d.line((x, y1, x, y1 + 8), fill=SUB, width=1)
                d.text((x - 28, y1 + 14), per[:4], font=self.f_ax, fill=SUB)
        # lines on supersampled layer
        lw, lh = (x1 - x0 + 60) * SS, (y1 - y0 + 60) * SS
        layer = Image.new("RGBA", (int(lw), int(lh)), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ox, oy = x0 - 30, y0 - 30
        ends = []
        for f, col, s in zip(self.funcs, self.cols, c["series"]):
            if f.start is None or f.start > t:
                continue
            steps = max(8, int((t - f.start) * 14))
            pts = []
            for k in range(steps + 1):
                ti = f.start + (t - f.start) * k / steps
                v = f(ti)
                pts.append(((X(ti) - ox) * SS, (Y(v) - oy) * SS))
            if len(pts) >= 2:
                ld.line(pts, fill=col + (255,), width=5 * SS, joint="curve")
            for ax in self.anchor_x[self.funcs.index(f)]:
                if ax <= t:
                    cx, cy = (X(ax) - ox) * SS, (Y(f(ax)) - oy) * SS
                    rr = 6 * SS
                    ld.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col + (255,))
            ends.append([Y(f(t)), X(t), s, f(t), col])
        glow = layer.resize((layer.width // 4, layer.height // 4)).filter(ImageFilter.GaussianBlur(4)).resize(layer.size)
        a = glow.getchannel("A").point(lambda v: int(v * 0.55))
        glow.putalpha(a)
        small_glow = glow.resize((layer.width // SS, layer.height // SS), Image.LANCZOS)
        small = layer.resize((layer.width // SS, layer.height // SS), Image.LANCZOS)
        img.paste(small_glow, (int(ox), int(oy)), small_glow)
        img.paste(small, (int(ox), int(oy)), small)
        d = ImageDraw.Draw(img, "RGBA")
        # labels: target positions de-overlapped, then damped
        ends.sort(key=lambda e: e[0])
        targets = [e[0] for e in ends]
        minh = 74
        for i in range(1, len(targets)):
            targets[i] = max(targets[i], targets[i - 1] + minh)
        over = (targets[-1] - (y1 + 10)) if targets else 0
        if over > 0:
            targets = [v - over for v in targets]
        lx = x1 + 60
        for e, ty in zip(ends, targets):
            py, ex, s, v, col = e
            key = s["name"]
            prev = self.label_y.get(key, ty)
            ly = prev + (ty - prev) * 0.25
            self.label_y[key] = ly
            d.line((ex + 12, py, lx - 12, ly), fill=col + (120,), width=2)
            d.ellipse((ex - 12, py - 12, ex + 12, py + 12), fill=CANVAS, outline=col, width=5)
            sz = 56
            d.rounded_rectangle((lx, ly - sz / 2, lx + sz, ly + sz / 2), radius=14, fill=col + (55,), outline=col + (210,), width=2)
            ch = s.get("short") or s["name"][0]
            fch = font("bold", 24 if len(ch) > 1 else 28)
            d.text((lx + sz / 2 - d.textlength(ch, font=fch) / 2, ly - 16), ch, font=fch, fill=TXT)
            d.text((lx + sz + 14, ly - 34), s["name"], font=self.f_name, fill=col)
            d.text((lx + sz + 14, ly + 0), fmt_val(v, c.get("unit", "")), font=self.f_val, fill=TXT)
        if c.get("source"):
            d.text((self.pad, H - 58), c["source"], font=font("reg", 22), fill=SUB)
        fa = font("med", 24)
        d.text((W - self.pad - d.textlength("@anvarov_si", font=fa), H - 58), "@anvarov_si", font=fa, fill=SUB)
        return img


def build(c, out):
    if len(c["periods"]) < 24:
        raise SystemExit("race needs at least 24 periods (2 years of data)")
    fps = c.get("fps", 30)
    secs = c.get("seconds", 18)
    r = Renderer(c)
    n = r.n
    total = int(secs * fps)
    hold = int(2.5 * fps)
    anim = total - hold
    ymax_s = None
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(total):
            t = max(0.02, (n - 1) * ease(k / anim))
            peak = 0
            for f in r.funcs:
                if f.start is None or f.start > t:
                    continue
                for j in range(21):
                    tj = f.start + (t - f.start) * j / 20
                    peak = max(peak, f(tj))
            target = nice_max(max(peak * 1.08, float(c.get('y_floor', 0))))
            ymax_s = target if ymax_s is None else ymax_s + (target - ymax_s) * 0.10
            ymax_s = max(ymax_s, peak * 1.06)  # never clip the leader
            r.frame(t, ymax_s).save(f"{tmp}/f{k:04d}.png", compress_level=1)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%04d.png",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", "-an", out], check=True)
    return out


if __name__ == "__main__":
    print("ok", build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))
