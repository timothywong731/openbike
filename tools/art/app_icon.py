"""OpenBike app icon: an orange rounded square with a white line-drawn road bike (the owner's design, redrawn as clean geometry).

One geometry, two outputs: an SVG (README, docs) and supersampled PNGs plus a multi-size Windows .ico (window, exe, MSI, splash).
Run with any Python that has Pillow: python tools/art/app_icon.py
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
BOX = (66, 70, 1188, 1192)          # the rounded square on the design grid (units are the design sketch's pixels)
RADIUS = 262
TOP, BOTTOM = (0xF9, 0x6D, 0x0D), (0xE9, 0x4A, 0x00)
W, SADDLE_W = 50, 60                # tube and saddle stroke widths
WHEELS = [((360, 760), 152), ((880, 760), 152)]
TUBES = [  # polylines, round caps and joins
    [(352, 757), (490, 527), (785, 527), (608, 760), (352, 760)],  # seat stay, top tube, down tube, chainstay
    [(490, 527), (608, 760)],                                         # seat tube
    [(486, 527), (455, 452)],                                         # seat post
    [(880, 760), (790, 527), (776, 478)],                             # fork and head tube
    [(776, 478), (845, 478)], [(737, 418), (845, 418)],               # bar: lower and upper run of the hook
]
SADDLE = [(410, 423), (550, 423)]
HOOK = ((845, 448), 30)             # the bar's bend: a half circle on the right joining the two runs


def svg():
    x0, y0, x1, y1 = BOX
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" width="1024" height="1024">',
         '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
         f'<stop offset="0" stop-color="#{bytes(TOP).hex()}"/><stop offset="1" stop-color="#{bytes(BOTTOM).hex()}"/></linearGradient></defs>',
         f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{RADIUS}" fill="url(#g)"/>',
         f'<g fill="none" stroke="#fff" stroke-width="{W}" stroke-linecap="round" stroke-linejoin="round">']
    s += [f'<circle cx="{c[0]}" cy="{c[1]}" r="{r}"/>' for c, r in WHEELS]
    s += ['<polyline points="' + " ".join(f"{x},{y}" for x, y in t) + '"/>' for t in TUBES]
    (cx, cy), r = HOOK
    s.append(f'<path d="M {cx} {cy - r} A {r} {r} 0 0 1 {cx} {cy + r}"/>')
    s.append(f'<line x1="{SADDLE[0][0]}" y1="{SADDLE[0][1]}" x2="{SADDLE[1][0]}" y2="{SADDLE[1][1]}" stroke-width="{SADDLE_W}"/>')
    s += ['</g>', '</svg>']
    return "\n".join(s) + "\n"


def png(size, ss=4):
    x0, y0, x1, y1 = BOX
    k = size * ss / (x1 - x0)
    P = lambda p: ((p[0] - x0) * k, (p[1] - y0) * k)
    n = size * ss
    grad = Image.new("RGB", (1, n))
    for y in range(n):
        t = y / (n - 1)
        grad.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, n - 1, n - 1), radius=RADIUS * k, fill=255)
    img.paste(grad.resize((n, n)), (0, 0), mask)
    d = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)

    def dot(p, w):
        x, y = P(p); r = w * k / 2
        d.ellipse((x - r, y - r, x + r, y + r), fill=white)

    def line(a, b, w):
        d.line([P(a), P(b)], fill=white, width=round(w * k)); dot(a, w); dot(b, w)

    for c, r in WHEELS:
        x, y = P(c); ro, ri = (r + W / 2) * k, (r - W / 2) * k
        d.ellipse((x - ro, y - ro, x + ro, y + ro), fill=white)
        d.ellipse((x - ri, y - ri, x + ri, y + ri), fill=(0, 0, 0, 0))
    # the wheel holes erased the gradient: repaint it there, then draw the tubes on top
    holes = Image.new("L", (n, n), 0); hd = ImageDraw.Draw(holes)
    for c, r in WHEELS:
        x, y = P(c); ri = (r - W / 2) * k
        hd.ellipse((x - ri, y - ri, x + ri, y + ri), fill=255)
    img.paste(grad.resize((n, n)), (0, 0), holes)
    for t in TUBES:
        for a, b in zip(t, t[1:]):
            line(a, b, W)
    (cx, cy), r = HOOK
    for i in range(0, 181, 3):  # the bend as overlapping discs: round, with no seams
        a = math.radians(-90 + i)
        dot((cx + r * math.cos(a), cy + r * math.sin(a)), W)
    line(SADDLE[0], SADDLE[1], SADDLE_W)
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    brand = ROOT / "game" / "assets" / "brand"; brand.mkdir(parents=True, exist_ok=True)
    docs = ROOT / "docs" / "images"; docs.mkdir(parents=True, exist_ok=True)
    (docs / "openbike-icon.svg").write_text(svg(), encoding="utf-8", newline="\n")
    big = png(1024)
    big.resize((256, 256), Image.LANCZOS).save(brand / "icon-256.png")
    big.resize((512, 512), Image.LANCZOS).save(brand / "icon-512.png")
    big.save(brand / "icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    big.resize((256, 256), Image.LANCZOS).save(docs / "openbike-icon-256.png")
    print("wrote", brand, docs)
