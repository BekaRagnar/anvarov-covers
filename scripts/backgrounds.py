"""Semi-transparent background pictures for covers (1080x1080).

apply(img, c, acc, opacity=None) -> img with a themed picture blended in.

cover.json fields:
  "bg": "hextech" | "ornament" | "matrix" | "circuit" | "network" | "globe" | "waves" | "none"
        (default chosen by tag: Kiberxavfsizlik -> matrix, Yangi model -> network,
         Vosita -> circuit, Qo'llanma -> waves, otherwise globe)
  "bg_image": "<path in repo to a PNG/JPG>"  -- a real picture (e.g. a frame the user sent);
        it is cover-cropped, tinted to the accent colour and blended at low opacity.
  "bg_opacity": 0.0-1.0  (default 0.22 for patterns, 0.28 for bg_image)
"""
import hashlib
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

S = 1080
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
_here = os.path.dirname(os.path.abspath(__file__))


def _rng(c):
    return random.Random(int(hashlib.md5(c.get("title", "x").encode()).hexdigest()[:8], 16))


def _matrix(r, col):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = os.path.join(_here, "fonts", "JetBrainsMono-Regular.ttf")
    f = ImageFont.truetype(p if os.path.exists(p) else MONO, 22)
    for x in range(10, S, 34):
        y = r.randint(-400, 300)
        n = r.randint(8, 30)
        for i in range(n):
            a = int(255 * (i + 1) / n)
            d.text((x, y + i * 28), r.choice("01アイウ#$%<>/\\{}=+*ABCDEF0123456789"), font=f, fill=col + (a,))
    return im


def _circuit(r, col):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(46):
        x, y = r.randrange(0, S, 30), r.randrange(0, S, 30)
        pts = [(x, y)]
        for _ in range(r.randint(3, 7)):
            dx, dy = r.choice([(1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (1, -1)])
            L = r.randint(2, 6) * 30
            x, y = x + dx * L, y + dy * L
            pts.append((x, y))
        d.line(pts, fill=col + (255,), width=3)
        for px, py in (pts[0], pts[-1]):
            d.ellipse((px - 7, py - 7, px + 7, py + 7), outline=col + (255,), width=3)
    return im


def _network(r, col):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    nodes = [(r.randint(0, S), r.randint(0, S)) for _ in range(70)]
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            if math.dist(a, b) < 170:
                d.line((a, b), fill=col + (150,), width=2)
    for x, y in nodes:
        rad = r.choice([4, 5, 7, 10])
        d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=col + (255,))
    return im


def _globe(r, col):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, R = 760, 620, 520
    for lat in range(-80, 81, 8):
        for lon in range(-180, 180, 6):
            la, lo = math.radians(lat), math.radians(lon + 20)
            x3, y3, z3 = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
            if z3 < 0:
                continue
            x, y = cx + R * x3, cy - R * y3
            rad = 2 + 2.5 * z3
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=col + (int(110 + 145 * z3),))
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=col + (160,), width=3)
    return im


def _waves(r, col):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(22):
        amp, ph, base = r.randint(20, 70), r.random() * 6.28, 120 + k * 42
        pts = [(x, base + amp * math.sin(x / 140 + ph + k * 0.3)) for x in range(0, S + 10, 10)]
        d.line(pts, fill=col + (255,), width=2)
    return im


def _ornament(r, col):
    """Geometric 8-point star lattice (girih-like line ornament)."""
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    step = 120
    for gy in range(-step, S + step, step):
        for gx in range(-step, S + step, step):
            cx, cy = gx + (step // 2 if (gy // step) % 2 else 0), gy
            R = step * 0.42
            sq1 = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in (0, 90, 180, 270)]
            sq2 = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
            d.polygon(sq1, outline=col + (255,), width=2)
            d.polygon(sq2, outline=col + (255,), width=2)
            d.ellipse((cx - R * 0.32, cy - R * 0.32, cx + R * 0.32, cy + R * 0.32), outline=col + (200,), width=2)
            d.line((cx + R, cy, cx + step - R, cy), fill=col + (140,), width=1)
    return im


def _hextech(r, col):
    """Tech ornament: hexagon mesh + PCB-style traces with nodes + small code glyphs."""
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    R = 46
    w, h = math.sqrt(3) * R, 1.5 * R
    centers = []
    row = 0
    y = -R
    while y < S + R:
        x = -w + (w / 2 if row % 2 else 0)
        while x < S + w:
            pts = [(x + R * math.cos(math.radians(60 * k - 30)), y + R * math.sin(math.radians(60 * k - 30))) for k in range(6)]
            d.polygon(pts, outline=col + (210,), width=1)
            centers.append((x, y))
            x += w
        y += h
        row += 1
    # traces: right-angle/45° paths between random hex centers, with via nodes
    for _ in range(18):
        x, y = r.choice(centers)
        pts = [(x, y)]
        for _ in range(r.randint(2, 4)):
            dx, dy = r.choice([(1, 0), (0, 1), (1, 1), (-1, 1), (1, -1)])
            L = r.choice([1, 2, 3]) * w
            x, y = x + dx * L, y + dy * L * 0.866
            pts.append((x, y))
        d.line(pts, fill=col + (255,), width=3)
        for px, py in (pts[0], pts[-1]):
            d.ellipse((px - 8, py - 8, px + 8, py + 8), outline=col + (255,), width=3)
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=col + (255,))
    # filled "active" cells
    for _ in range(10):
        x, y = r.choice(centers)
        pts = [(x + R * 0.82 * math.cos(math.radians(60 * k - 30)), y + R * 0.82 * math.sin(math.radians(60 * k - 30))) for k in range(6)]
        d.polygon(pts, fill=col + (70,))
    # code glyphs
    p = os.path.join(_here, "fonts", "JetBrainsMono-Regular.ttf")
    f = ImageFont.truetype(p if os.path.exists(p) else MONO, 18)
    for _ in range(14):
        x, y = r.choice(centers)
        d.text((x - 16, y - 11), r.choice(["</>", "{ }", "0x1F", "=>", "&&", "fn()", "[ ]", "#!", "01"]), font=f, fill=col + (200,))
    return im


PATTERNS = {"hextech": _hextech, "ornament": _ornament, "matrix": _matrix, "circuit": _circuit, "network": _network, "globe": _globe, "waves": _waves}


def default_bg(c):
    t = str(c.get("tag", "")).lower()
    if "kiber" in t:
        return "matrix"
    if "model" in t:
        return "network"
    if "vosita" in t:
        return "circuit"
    if "qo'llanma" in t or "qollanma" in t:
        return "waves"
    return "globe"


def _photo(path, acc):
    im = Image.open(path).convert("RGB")
    im = ImageOps.fit(im, (S, S), method=Image.LANCZOS)
    g = ImageOps.grayscale(im)
    g = ImageOps.autocontrast(g, cutoff=2)
    tinted = ImageOps.colorize(g, black=(0, 0, 0), white=acc)
    return tinted.convert("RGBA")


def apply(img, c, acc, base_dir="."):
    """Blend the background picture into img (RGB or RGBA); returns RGBA."""
    img = img.convert("RGBA")
    bg_img = c.get("bg_image")
    if bg_img:
        p = bg_img if os.path.isabs(bg_img) else os.path.join(base_dir, bg_img)
        if os.path.exists(p):
            layer = _photo(p, acc)
            op = float(c.get("bg_opacity", 0.28))
            layer.putalpha(int(255 * op))
            # fade the picture towards the top so the title stays readable
            mask = Image.linear_gradient("L").resize((S, S))
            alpha = Image.composite(layer.getchannel("A"), Image.new("L", (S, S), 0), mask)
            layer.putalpha(alpha)
            return Image.alpha_composite(img, layer)
    kind = c.get("bg") or default_bg(c)
    if kind == "none" or kind not in PATTERNS:
        return img
    layer = PATTERNS[kind](_rng(c), tuple(acc))
    layer = layer.filter(ImageFilter.GaussianBlur(0.6))
    op = float(c.get("bg_opacity", 0.22))
    a = layer.getchannel("A").point(lambda v: int(v * op))
    layer.putalpha(a)
    return Image.alpha_composite(img, layer)
