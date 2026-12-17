"""WasIs slide renderer: python3 wasis/tools/render.py wasis/decks/<slug>/deck.json
Writes 01.jpg, 02.jpg... (1080x1350) and sheet.jpg next to deck.json. Format: wasis/README.md.
Photos are placed and headlines are shrunk automatically; text that still does not fit stops the run."""
import html, json, os, re, sys
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O, K, W = "#2446FF", "#090B14", "#FFFFFF"
H = "font-family:Unbounded;font-weight:800;"
H9 = "font-family:Unbounded;font-weight:900;"
B5 = "font-family:Golos;font-weight:500;"
B6 = "font-family:Golos;font-weight:600;"
GLOW = "#4A6BFF 0%,#2446FF 24%,#11228A 52%,#0A1136 80%,#090B14 100%"
T = {
    "light": dict(bg="linear-gradient(180deg,#FFFFFF 0%,#E6E9EF 50%,#AAB1BF 100%)", fg=K, sub="#252936", big="linear-gradient(180deg,#090B14 20%,#2446FF 95%)", card=O, cfg=W, inv=W),
    "dark": dict(bg="radial-gradient(ellipse 75% 62% at 60% 58%,#4A6BFF 0%,#2446FF 22%,#11228A 48%,#0A1136 72%,#090B14 100%)", fg=W, sub="#E3E8FA", big="linear-gradient(180deg,#FFFFFF 10%,#7F98FF 92%)", card=O, cfg=W, inv=O),
    "blue": dict(bg="radial-gradient(ellipse 80% 70% at 60% 45%,#4A68FF 0%,#2446FF 55%,#1632D6 100%)", fg=W, sub="#EEF1FF", big="linear-gradient(180deg,#FFFFFF 30%,#A9BAFF 100%)", card=W, cfg=K, inv=O),
}
PAIRS = [("light", "dark"), ("blue", "light"), ("dark", "blue"), ("light", "blue"), ("dark", "light"), ("blue", "dark")]


def tx(s):
    s = html.escape(str(s))
    s = re.sub(r"(?<![\w-])([А-Яа-яЁёA-Za-z]{1,2}) ", r"\1&nbsp;", s)
    s = re.sub(r"(?<![\w&;-])(\w{1,3}-\w+(?:-\w+)?)", r'<span style="white-space:nowrap">\1</span>', s)
    return s.replace("\n", "<br>")


def box(x, y, w, h, size, s, c, f, lh=1.1, ex=""):
    return f'<div data-fit style="position:absolute;left:{x}px;top:{y}px;width:{w}px;max-height:{h}px;{f}font-size:{size}px;line-height:{lh};color:{c};{ex}">{tx(s)}</div>'


def big(x, y, w, size, s, g):
    return f'<div data-fit style="position:absolute;left:{x}px;top:{y}px;width:{w}px;max-height:{int(size*1.35)}px;{H9}font-size:{size}px;line-height:1;letter-spacing:-.055em;white-space:nowrap;padding-bottom:.12em;background:{g};-webkit-background-clip:text;color:transparent">{tx(s)}</div>'


def mark(sz, fg, inv):
    return f'<span style="{H}font-size:{sz}px;line-height:1;letter-spacing:-.03em;color:{fg};white-space:nowrap">was<span style="background:{fg};color:{inv};padding:0 .14em .08em;margin-left:.06em">is</span></span>'


def head(t, r):
    q = T[t]
    return f'<div style="position:absolute;left:56px;right:56px;top:44px;display:flex;justify-content:space-between;align-items:center">{mark(38, q["fg"], q["inv"])}<span style="{B6}font-size:28px;color:{q["fg"]}">{tx(r)}</span></div>'


def panel(y, h, bg):
    return f'<div style="position:absolute;left:0;top:{y}px;width:1080px;height:{h}px;background:{bg}"></div>'


class Deck:
    def __init__(self, path):
        self.dir = os.path.dirname(os.path.abspath(path))
        self.d = json.load(open(path, encoding="utf-8"))

    def src(self, p):
        p = p if os.path.isabs(p) else os.path.join(self.dir, p)
        if not os.path.exists(p):
            raise SystemExit(f"photo not found: {p}")
        return p

    def obj(self, p, x0, y0, x1, y1, shadow=True, align="center"):
        """Fit a cut-out into the box, standing on its bottom edge."""
        p = self.src(p)
        w, h = Image.open(p).size
        k = min((x1 - x0) / w, (y1 - y0) / h)
        w, h = round(w * k), round(h * k)
        x = x1 - w if align == "right" else x0 + (x1 - x0 - w) // 2
        y = y1 - h
        s = f'<div style="position:absolute;left:{x+10}px;top:{y1-36}px;width:{w-20}px;height:56px;background:radial-gradient(ellipse 50% 50% at 50% 50%,rgba(0,0,0,.65),rgba(0,0,0,0))"></div>' if shadow else ""
        return s + f'<img src="file://{p}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px">'

    def photo(self, p, y, h):
        return f'<img src="file://{self.src(p)}" style="position:absolute;left:0;top:{y}px;width:1080px;height:{h}px;object-fit:cover">' \
               f'<div style="position:absolute;left:0;top:{y}px;width:1080px;height:{h}px;background:linear-gradient(180deg,rgba(9,11,20,.92),rgba(9,11,20,.45) 45%,rgba(9,11,20,.15))"></div>'

    def card(self, t, title, text, w):
        q = T[t]
        return f'<div style="position:absolute;left:56px;bottom:692px;width:{w}px;box-sizing:border-box;background:{q["card"]};border-radius:34px;padding:30px 32px 34px;color:{q["cfg"]}"><div data-wfit style="{H}font-size:36px;line-height:1.12">{tx(title)}</div><div style="{B5}font-size:28px;line-height:1.3;margin-top:14px">{tx(text)}</div></div>'

    def credit(self, s, c):
        return box(56, 1306, 968, 30, 20, s, c, B5, 1.2, "white-space:nowrap;")

    # ---- slide types
    def cover(self, s, n):
        r = s.get("rubric") or self.d["rubric"]
        arrow = f'<div style="position:absolute;right:56px;bottom:44px;display:flex;align-items:center;gap:16px;{B6}font-size:30px;color:{W}">Листайте<svg viewBox="0 0 48 24" width="48" height="24"><path d="M2 12H44M34 3L44 12L34 21" fill="none" stroke="#fff" stroke-width="4"/></svg></div>'
        return panel(0, 1350, f"radial-gradient(ellipse 78% 46% at 50% 66%,{GLOW})") + head("dark", r) \
            + box(52, 140, 980, 400, 90, s["title"], W, H9, 1.06, "letter-spacing:-.045em;") \
            + self.obj(s["img"], 90, 560, 990, 1236) + box(56, 1276, 640, 60, 22, s.get("credit", ""), "#E3E8FA", B5, 1.25) + arrow

    def thennow(self, s, n):
        a, b = PAIRS[s.get("theme", n) % len(PAIRS)]
        th, nw = s["then"], s["now"]
        o = panel(0, 690, T[a]["bg"])
        if th.get("photo"):
            a = "dark"
            o = self.photo(th["photo"], 0, 690)
        o += head(a, s["name"]) + big(44, 128, 1000, 256, th["year"], T[a]["big"])
        if th.get("img"):
            o += self.obj(th["img"], 520, 250, 1040, 676, align="right")
        o += self.card(a, th["title"], th["text"], 440 if th.get("img") else 520)
        o += panel(690, 660, T[b]["bg"]) + big(50, 706, 980, 132, nw.get("label", "сейчас"), T[b]["big"])
        o += self.obj(nw["img"], 130, 790, 950, 1174)
        o += box(56, 1192, 968, 44, 36, nw["title"], T[b]["fg"], H, 1.1, "white-space:nowrap;") + box(56, 1244, 968, 40, 27, nw["text"], T[b]["sub"], B5, 1.25, "white-space:nowrap;")
        return o + self.credit(s["credit"], T[b]["sub"])

    def change(self, s, n):
        """Law / news: what was on top (with a cut-out), what changes below."""
        o = panel(0, 690, T["light"]["bg"]) + head("light", s.get("rubric") or self.d["rubric"])
        o += big(40, 118, 720, 200, s["was"].get("label", "было"), T["light"]["big"])
        o += self.obj(s["was"]["img"], 600, 130, 1050, 690, shadow=False) + self.card("light", s["was"]["title"], s["was"]["text"], 520)
        o += panel(690, 660, T["dark"]["bg"]) + big(40, 730, 1000, 190, s["now"].get("label", "станет"), T["dark"]["big"])
        o += box(56, 960, 968, 215, 52, s["now"]["text"], W, B6, 1.25) + box(56, 1216, 968, 76, 30, s["now"].get("note", ""), "#E3E8FA", B5, 1.25)
        return o + self.credit(s["credit"], "#E3E8FA")

    def points(self, s, n):
        li = "".join(f'<div style="display:flex;gap:28px;align-items:center;background:{O};border-radius:28px;padding:24px 30px;color:{W}"><span style="{H}font-size:44px;line-height:1;width:50px;flex:none">{i}</span><span style="{B6}font-size:33px;line-height:1.22">{tx(p)}</span></div>' for i, p in enumerate(s["items"][:5], 1))
        return panel(0, 1350, T["light"]["bg"]) + head("light", s.get("rubric") or self.d["rubric"]) \
            + box(52, 140, 860, 300, 86, s["title"], K, H9, 1.06, "letter-spacing:-.045em;") + self.obj(s["img"], 600, 400, 1230, 1240, shadow=False) \
            + f'<div data-max="1230" style="position:absolute;left:56px;width:610px;top:470px;display:flex;flex-direction:column;gap:20px">{li}</div>' \
            + panel(1240, 110, K) + box(56, 1262, 968, 36, 28, s.get("note", ""), W, B5, 1.2) + self.credit(s["credit"], "#E3E8FA")

    def number(self, s, n):
        return panel(0, 1350, f"radial-gradient(ellipse 90% 44% at 50% 40%,{GLOW})") + head("dark", s.get("rubric") or self.d["rubric"]) \
            + box(56, 160, 960, 130, 56, s["title"], W, H, 1.1, "letter-spacing:-.03em;") + self.obj(s["img"], 200, 310, 880, 1010, shadow=False) \
            + f'<div style="position:absolute;left:0;top:560px;width:1080px;height:790px;background:linear-gradient(180deg,rgba(9,11,20,0),rgba(9,11,20,.95) 48%,#090B14)"></div>' \
            + big(44, 815, 1000, 190, s["value"], T["dark"]["big"]) + box(56, 1040, 968, 60, 44, s["text"], W, B6, 1.2) \
            + box(56, 1110, 968, 130, 34, s.get("note", ""), "#E3E8FA", B5, 1.3) + self.credit(s["credit"], "#E3E8FA")

    def final(self, s, n):
        c = "text-align:center;"
        return panel(0, 1350, K) + '<div style="position:absolute;left:-160px;top:640px;width:1400px;height:1400px;border-radius:50%;background:radial-gradient(circle at 50% 18%,#4A68FF 0%,#2446FF 34%,#1632D6 70%)"></div>' \
            + head("dark", s.get("rubric") or self.d["rubric"]) + box(52, 150, 980, 310, 92, s["title"], W, H9, 1.08, "letter-spacing:-.045em;") \
            + self.obj(s["img"], 150, 480, 930, 980) + box(90, 1035, 900, 105, 38, s["cta"], W, B6, 1.3, c) \
            + f'<div style="position:absolute;left:0;width:1080px;top:1176px;text-align:center">{mark(60, W, O)}</div>' + box(60, 1276, 960, 56, 20, s["sources"], W, B5, 1.25, c)


FIT = """()=>{const bad=[];
for(const e of document.querySelectorAll('[data-fit]')){let f=parseFloat(getComputedStyle(e).fontSize),m=Math.max(18,f*.5);const mh=parseFloat(e.style.maxHeight);
 while((e.scrollHeight>mh+2||e.scrollWidth>e.clientWidth+1)&&f>m){f-=1;e.style.fontSize=f+'px'}
 if(e.scrollHeight>mh+2||e.scrollWidth>e.clientWidth+1)bad.push('too long: '+e.textContent)}
for(const e of document.querySelectorAll('[data-wfit]')){let f=36;while(e.scrollWidth>e.clientWidth&&f>24){f-=1;e.style.fontSize=f+'px'}if(e.scrollWidth>e.clientWidth)bad.push('long word: '+e.textContent);
 if(e.parentElement.getBoundingClientRect().top<380)bad.push('card text too long: '+e.parentElement.textContent)}
for(const e of document.querySelectorAll('[data-max]'))if(e.getBoundingClientRect().bottom>+e.dataset.max)bad.push('list too long');
return bad}"""


def main(path):
    d = Deck(path)
    face = "".join(f"@font-face{{font-family:{n};src:url(file://{ROOT}/fonts/{f}-{s}-wght-normal.woff2);font-weight:200 900;unicode-range:{u}}}"
                   for n, f in (("Unbounded", "unbounded"), ("Golos", "golos-text"))
                   for s, u in (("cyrillic", "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116"), ("latin", "U+0000-00FF,U+2000-206F,U+20AC")))
    files, errors = [], []
    tmp = os.path.join(d.dir, "_slide.html")
    with sync_playwright() as p:
        chrome = next((c for c in ("/usr/bin/google-chrome", "/opt/pw-browsers/chromium") if os.path.isfile(c)), None)
        b = p.chromium.launch(executable_path=chrome)
        pg = b.new_page(viewport=dict(width=1080, height=1350))
        for i, s in enumerate(d.d["slides"]):
            if s["type"] not in ("cover", "thennow", "change", "points", "number", "final"):
                raise SystemExit(f"unknown slide type {s['type']}")
            open(tmp, "w", encoding="utf-8").write(f'<!doctype html><meta charset=utf-8><style>{face}body{{margin:0}}</style><div style="position:relative;width:1080px;height:1350px;overflow:hidden;background:{K}">{getattr(d, s["type"])(s, i)}</div>')
            pg.goto("file://" + tmp)
            pg.evaluate("document.fonts.ready")
            errors += [f"slide {i+1}: {e}" for e in pg.evaluate(FIT)]
            f = os.path.join(d.dir, f"{i+1:02d}.jpg")
            pg.screenshot(path=f, type="jpeg", quality=92)
            files.append(f)
    os.remove(tmp)
    cols = 3
    sheet = Image.new("RGB", (cols * 600, (len(files) + cols - 1) // cols * 750), "#888")
    for i, f in enumerate(files):
        sheet.paste(Image.open(f).resize((600, 750)), (i % cols * 600, i // cols * 750))
    sheet.save(os.path.join(d.dir, "sheet.jpg"), quality=85)
    print("\n".join(errors) or f"ok: {len(files)} slides")
    sys.exit(bool(errors))


main(sys.argv[1])
