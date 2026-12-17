"""python3 grade.py cut.png out.webp [--mode warm|bw|color] [--hide x1,y1,x2,y2,...]...
warm: greyscale except red/orange/yellow parts (default); --hide paints a polygon dark (licence plates)."""
import argparse
import numpy as np
from PIL import Image, ImageDraw
a = argparse.ArgumentParser(); a.add_argument("src"); a.add_argument("out")
a.add_argument("--mode", default="warm"); a.add_argument("--hide", action="append", default=[])
a = a.parse_args()
im = Image.open(a.src).convert("RGBA")
al = im.getchannel("A"); rgb = im.convert("RGB")
for h in a.hide:
    v = [float(x) for x in h.split(",")]
    ImageDraw.Draw(rgb).polygon(list(zip(v[::2], v[1::2])), fill=(16, 16, 20))
c = np.asarray(rgb).astype(np.float32) / 255
g = (c @ np.array([.3, .59, .11], np.float32))[..., None]
if a.mode == "bw":
    c = np.repeat(g, 3, 2)
elif a.mode == "warm":
    w = np.clip((c[..., 0] - np.maximum(c[..., 2], c[..., 1] * .95)) * 5, 0, 1)[..., None]
    c = g + (c - g) * w
c = np.clip((c - .5) * 1.12 + .5, 0, 1)
al = np.clip((np.asarray(al).astype(np.float32) / 255 - .35) / .45, 0, 1)
o = Image.fromarray((np.dstack([c, al]) * 255).astype("uint8"), "RGBA")
o = o.crop(o.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox())
o.save(a.out, quality=90, method=6); print(a.out, o.size)
