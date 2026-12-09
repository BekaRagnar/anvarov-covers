"""Line-art vector illustrations (SVG) for terminal-style cybersecurity covers.

icon(name) -> SVG string, 400x400, neon-green strokes with red accents.
Names: leak, breach, cve, patch, scam, alert, card, ai, phone, password.
"""
G = "#5DCAA5"   # main stroke
D = "#1D9E75"   # dim stroke
R = "#F0736E"   # danger accent
W = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'


def _svg(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400">'
            f'<g {W}>{body}</g></svg>')


ICONS = {
    "leak": f'''
      <ellipse cx="200" cy="90" rx="110" ry="34" stroke="{G}" stroke-width="10"/>
      <path d="M90 90v150c0 19 49 34 110 34s110-15 110-34V90" stroke="{G}" stroke-width="10"/>
      <path d="M90 165c0 19 49 34 110 34s110-15 110-34" stroke="{D}" stroke-width="8"/>
      <path d="M250 272l-14 40" stroke="{R}" stroke-width="10"/>
      <path d="M232 330c0-10 8-22 8-22s8 12 8 22a8 8 0 0 1-16 0z" stroke="{R}" stroke-width="8"/>
      <path d="M262 352c0-8 6-17 6-17s6 9 6 17a6 6 0 0 1-12 0z" stroke="{R}" stroke-width="7"/>
      <text x="120" y="250" font-family="monospace" font-size="30" fill="{D}" stroke="none">1010 01</text>''',
    "breach": f'''
      <rect x="95" y="175" width="210" height="170" rx="22" stroke="{G}" stroke-width="11"/>
      <path d="M140 175v-55a60 60 0 0 1 112-30" stroke="{G}" stroke-width="11"/>
      <path d="M200 225v50" stroke="{G}" stroke-width="11"/>
      <circle cx="200" cy="225" r="16" stroke="{G}" stroke-width="9"/>
      <path d="M262 175l-22 50 30 20-28 55" stroke="{R}" stroke-width="9"/>
      <path d="M300 70l30-20M318 110l38 0M296 40l8-30" stroke="{R}" stroke-width="8"/>''',
    "cve": f'''
      <ellipse cx="200" cy="225" rx="62" ry="88" stroke="{G}" stroke-width="11"/>
      <path d="M200 140v170M146 205h108M150 260h100" stroke="{D}" stroke-width="8"/>
      <circle cx="200" cy="118" r="30" stroke="{G}" stroke-width="10"/>
      <path d="M178 94l-24-34M222 94l24-34M138 190l-50-20M138 240h-58M146 290l-46 30M262 190l50-20M262 240h58M254 290l46 30" stroke="{G}" stroke-width="9"/>
      <path d="M40 80l-26 26 26 26M360 80l26 26-26 26" stroke="{R}" stroke-width="9"/>''',
    "patch": f'''
      <path d="M200 40l135 50v95c0 88-58 150-135 180C123 335 65 273 65 185V90z" stroke="{G}" stroke-width="11"/>
      <path d="M200 80l100 37v68c0 64-42 110-100 133" stroke="{D}" stroke-width="7"/>
      <path d="M140 200l42 42 82-86" stroke="{G}" stroke-width="14"/>''',
    "scam": f'''
      <rect x="40" y="120" width="210" height="150" rx="16" stroke="{G}" stroke-width="10"/>
      <path d="M40 135l105 75 105-75" stroke="{G}" stroke-width="10"/>
      <path d="M320 30v170a50 50 0 1 1-100 0" stroke="{R}" stroke-width="11"/>
      <path d="M220 200l-22-18M220 200l24-10" stroke="{R}" stroke-width="10"/>
      <circle cx="320" cy="30" r="10" stroke="{R}" stroke-width="8"/>
      <text x="60" y="340" font-family="monospace" font-size="30" fill="{D}" stroke="none">http://bank-l0gin</text>''',
    "alert": f'''
      <path d="M200 45l165 290H35z" stroke="{G}" stroke-width="12"/>
      <path d="M200 140v100" stroke="{R}" stroke-width="16"/>
      <circle cx="200" cy="285" r="10" stroke="{R}" stroke-width="12"/>''',
    "card": f'''
      <rect x="40" y="90" width="320" height="210" rx="22" stroke="{G}" stroke-width="11"/>
      <path d="M40 145h320" stroke="{D}" stroke-width="22"/>
      <rect x="75" y="185" width="60" height="44" rx="8" stroke="{G}" stroke-width="8"/>
      <rect x="230" y="235" width="100" height="40" rx="8" stroke="{R}" stroke-width="8"/>
      <text x="244" y="265" font-family="monospace" font-size="26" fill="{R}" stroke="none">***</text>
      <path d="M75 262h120" stroke="{D}" stroke-width="8"/>''',
    "ai": f'''
      <rect x="85" y="110" width="230" height="190" rx="36" stroke="{G}" stroke-width="11"/>
      <path d="M200 110V65" stroke="{G}" stroke-width="10"/><circle cx="200" cy="52" r="14" stroke="{R}" stroke-width="9"/>
      <rect x="128" y="165" width="50" height="40" rx="10" stroke="{G}" stroke-width="9"/>
      <rect x="222" y="165" width="50" height="40" rx="10" stroke="{G}" stroke-width="9"/>
      <path d="M140 250h120" stroke="{D}" stroke-width="10"/>
      <path d="M85 200H50M315 200h35M150 300v40M250 300v40" stroke="{D}" stroke-width="10"/>''',
    "phone": f'''
      <rect x="120" y="40" width="160" height="320" rx="26" stroke="{G}" stroke-width="11"/>
      <path d="M180 75h40" stroke="{D}" stroke-width="9"/>
      <rect x="150" y="120" width="100" height="70" rx="12" stroke="{R}" stroke-width="8"/>
      <path d="M168 160l16-20 16 20 16-20 16 20" stroke="{R}" stroke-width="7"/>
      <path d="M150 220h100M150 250h70" stroke="{D}" stroke-width="9"/>
      <circle cx="200" cy="320" r="12" stroke="{G}" stroke-width="8"/>''',
    "password": f'''
      <rect x="45" y="140" width="310" height="110" rx="20" stroke="{G}" stroke-width="11"/>
      <text x="80" y="215" font-family="monospace" font-size="56" fill="{G}" stroke="none">******</text>
      <path d="M120 300l40 40 80-80" stroke="{G}" stroke-width="12"/>
      <path d="M300 300l50 50M350 300l-50 50" stroke="{R}" stroke-width="12"/>''',
}

ALERT_ICON = {"LEAK": "leak", "BREACH": "breach", "CVE": "cve", "PATCH": "patch",
              "SCAM": "scam", "ALERT": "alert"}


def svg_for(c):
    name = c.get("icon") or ALERT_ICON.get(str(c.get("alert", "ALERT")).upper(), "alert")
    return _svg(ICONS.get(name, ICONS["alert"]))


def render_png(c, size):
    """Rasterize the illustration to a PIL RGBA image of size x size."""
    import io
    import shutil
    import subprocess
    from PIL import Image
    svg = svg_for(c).encode()
    if shutil.which("rsvg-convert"):
        out = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), "-f", "png"],
                             input=svg, capture_output=True, check=True).stdout
    else:
        try:
            import cairosvg
        except ImportError:
            subprocess.run(["pip", "install", "-q", "--break-system-packages", "cairosvg"], check=True)
            import cairosvg
        out = cairosvg.svg2png(bytestring=svg, output_width=size, output_height=size)
    return Image.open(io.BytesIO(out)).convert("RGBA")
