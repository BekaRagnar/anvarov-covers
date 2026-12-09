"""Channel promo image (1080x1080): voice-clone hook. Usage: make_promo.py out.png"""
import math, os, random, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_scenes import font, wrap  # noqa
from make_bento import background, S, CARD  # noqa

ACC = (229, 72, 77)
WHITE = (238, 240, 245)
MUTED = (150, 156, 170)

def main(out):
    img = background(ACC, ACC, "promo-voice", {"bg": "hextech", "bg_opacity": 0.12})
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    X = 72
    d.text((X, 70), "OGOHLANTIRISH", font=font("bold", 30), fill=ACC)
    d.text((X, 128), "3 soniya", font=font("bold", 168), fill=ACC)
    f = font("bold", 46)
    y = 330
    for ln in wrap(d, "Firibgarlarga ovozingizni AI bilan nusxalash uchun shuncha yozuv kifoya.", f, S - 2 * X):
        d.text((X, y), ln, font=f, fill=WHITE); y += 58
    # waveform card
    top = y + 34; bot = top + 250
    d.rounded_rectangle((X, top, S - X, bot), 22, fill=CARD + (240,), outline=(255, 255, 255, 26), width=1)
    d.line((X + 22, top + 1, S - X - 22, top + 1), fill=(255, 255, 255, 14))
    sf = font("reg", 24)
    d.text((X + 32, top + 24), "Sizning ovozingiz", font=sf, fill=MUTED)
    tw = d.textlength("AI nusxa · 85% o'xshash", font=sf)
    d.text((S - X - 32 - tw, top + 24), "AI nusxa · 85% o'xshash", font=sf, fill=ACC)
    random.seed(7)
    mid = top + 150; x0, x1 = X + 32, S - X - 32
    n = 64; step = (x1 - x0) / n
    amps = [0.25 + 0.75 * abs(math.sin(i * 0.37) * math.sin(i * 0.11 + 1)) * random.uniform(0.6, 1) for i in range(n // 2)]
    for i in range(n):
        a = amps[i % (n // 2)]
        h = 10 + a * 70
        cx = x0 + i * step + step / 2
        col = (210, 214, 224, 255) if i < n // 2 else ACC + (255,)
        d.rounded_rectangle((cx - 3, mid - h, cx + 3, mid + h), 3, fill=col)
    d.line(((x0 + x1) / 2, mid - 92, (x0 + x1) / 2, mid + 92), fill=(255, 255, 255, 40), width=1)
    # bottom
    by = bot + 44
    d.text((X, by), "AI va kiberxavfsizlik yangiliklari —", font=font("bold", 34), fill=WHITE)
    d.text((X, by + 46), "o'zbek tilida, har kuni.", font=font("bold", 34), fill=WHITE)
    bw, bh = 380, 78; bx, byy = S - X - bw, S - 72 - bh
    d.rounded_rectangle((bx, byy, bx + bw, byy + bh), 16, fill=ACC)
    t = "@anvarov_si  →"; ff = font("bold", 36)
    d.text((bx + (bw - d.textlength(t, font=ff)) / 2, byy + 18), t, font=ff, fill=(255, 255, 255))
    d.text((X, byy + 24), "Obuna bo'ling", font=font("reg", 30), fill=MUTED)
    img.alpha_composite(ov)
    img.convert("RGB").save(out)
    print("ok", out)

if __name__ == "__main__":
    main(sys.argv[1])
