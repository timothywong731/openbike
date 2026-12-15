"""The street adverts' poster atlas (furniture plan §3.7, WP-C): abstract poster art for the 6-sheet panels, the bus shelters' end
panels, the A-boards, the phone hubs' screens and the 48-sheet billboards.

python tools/assets/poster_atlas.py   (plain Python with Pillow, like frontage_signs.py; build_assets.py runs it in --python)

Writes game/assets/textures/street/poster-atlas.png, 2048 x 2048. Every cell is seeded geometry only: flat colour fields, discs,
rings, stripes, waves, blocks and triangles. There is no font, no word list and no lettering, so no cell carries text, a letter, a
logo or a brand (tools/assets/tests/test_street_clutter.py checks this file's source for all three).

Layout (pixels, top-left origin, the same as glTF and Godot UVs). Each cell's art stops GUTTER px inside its edges, with the
background bled to the edge so mipmaps stay clean:
- PORTRAIT: 6 x 2 cells of 336 x 504 (2:3) from (0, 0), for 6-sheet posters (1.2 x 1.8 m: 280 px/m) and A-boards;
- LANDSCAPE: 4 x 4 cells of 512 x 256 (2:1) from (0, 1024), for 48-sheet billboards (6.1 x 3.05 m: 84 px/m, read from 20 m on).
A GLB maps its poster faces to cell 0 of its band; placement picks cell k by adding (k % cols * cell w, k // cols * cell h) / SIZE
to the UVs (the manifest's "poster" entry, `cell_uv`).
"""
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/textures/street/poster-atlas.png"
SIZE, GUTTER = 2048, 8
PORTRAIT = {"origin": (0, 0), "cell": (336, 504), "grid": (6, 2)}
LANDSCAPE = {"origin": (0, 1024), "cell": (512, 256), "grid": (4, 4)}
SCHEMES = [   # background, then accents: bright poster colours, warm where they can be (art bible section 2)
    ("#f1e3c8", "#d2553f", "#2f4f6f", "#e0b23a"),
    ("#1f3b5a", "#f2c14e", "#e8e4dc", "#d9578c"),
    ("#e85d3f", "#fbe3c0", "#3a2f45", "#f6b13d"),
    ("#2e5e4e", "#f4d35e", "#ee964b", "#f5f0e6"),
    ("#f6efe3", "#3f86b8", "#c43d7a", "#26262b"),
    ("#6a3d7a", "#f7c548", "#f2ede4", "#4fb0a5"),
    ("#ffcc4d", "#d63b2f", "#1f2a44", "#ffffff"),
    ("#121a2b", "#4fd1c5", "#f56565", "#f6e05e"),
    ("#d8e6e1", "#e2603b", "#264653", "#e9c46a"),
    ("#b23a48", "#fcb9b2", "#461220", "#fed0bb"),
    ("#264653", "#2a9d8f", "#e9c46a", "#f4a261"),
    ("#f2e9e4", "#9a8c98", "#4a4e69", "#c9ada7"),
]


def cells(band):
    """The pixel rectangles (x0, y0, x1, y1) of a band's cells, row by row."""
    (ox, oy), (w, h), (cols, rows) = band["origin"], band["cell"], band["grid"]
    return [(ox + c * w, oy + r * h, ox + (c + 1) * w, oy + (r + 1) * h) for r in range(rows) for c in range(cols)]


def cell_uv(band, k=0):
    """Cell k's art rectangle as UVs (u0, v0, u1, v1), inside the gutter; v down, as glTF and Godot read it."""
    x0, y0, x1, y1 = cells(band)[k]
    return ((x0 + GUTTER) / SIZE, (y0 + GUTTER) / SIZE, (x1 - GUTTER) / SIZE, (y1 - GUTTER) / SIZE)


def compose(draw, box, rng, scheme):
    """One abstract poster in box: a background, one of eight compositions, a footer band. Shapes only, never type."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    bg, a, b, c = scheme
    draw.rectangle(box, fill=bg)
    kind = rng.randrange(8)
    if kind == 0:     # a sun over a horizon of bands
        r = .32 * min(w, h)
        cx, cy = x0 + w * rng.uniform(.35, .65), y0 + h * .42
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=a)
        for i, col in enumerate((b, c, b)):
            top = y0 + h * (.58 + .12 * i)
            draw.rectangle((x0, top, x1, top + h * .12), fill=col)
    elif kind == 1:   # diagonal stripes
        step = max(w, h) / rng.choice((5, 6, 7))
        for i in range(-12, 12):
            col = (a, b, c)[i % 3]
            p = x0 + i * step
            draw.polygon([(p, y1), (p + step * .55, y1), (p + step * .55 + h, y0), (p + h, y0)], fill=col)
    elif kind == 2:   # stacked blocks
        for i in range(rng.randint(3, 5)):
            bx = x0 + w * rng.uniform(.05, .45)
            by = y0 + h * rng.uniform(.05, .65)
            draw.rectangle((bx, by, bx + w * rng.uniform(.3, .5), by + h * rng.uniform(.12, .3)), fill=(a, b, c)[i % 3])
    elif kind == 3:   # concentric rings
        cx, cy = x0 + w * rng.uniform(.3, .7), y0 + h * rng.uniform(.3, .6)
        for i, r in enumerate(reversed([min(w, h) * f for f in (.12, .22, .32, .42)])):
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(a, b, c, bg)[i % 4])
    elif kind == 4:   # waves
        for i, col in enumerate((a, b, c)):
            base, amp, k = y0 + h * (.35 + .18 * i), h * .05, rng.uniform(1.5, 3)
            pts = [(x0 + w * t / 40, base + amp * math.sin(k * math.tau * t / 40 + i)) for t in range(41)]
            draw.polygon(pts + [(x1, y1), (x0, y1)], fill=col)
    elif kind == 5:   # a grid of dots
        n = rng.choice((4, 5, 6))
        r = w / n * .32
        for i in range(n):
            for j in range(int(n * h / w)):
                cx, cy = x0 + (i + .5) * w / n, y0 + (j + .5) * w / n
                draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(a, b, c)[(i + j) % 3])
    elif kind == 6:   # an abstract product: a bottle-like silhouette on a disc
        r = .36 * min(w, h)
        cx, cy = x0 + w / 2, y0 + h * .45
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=a)
        draw.rounded_rectangle((cx - r * .32, cy - r * .55, cx + r * .32, cy + r * .9), r * .12, fill=b)
        draw.rectangle((cx - r * .12, cy - r * .9, cx + r * .12, cy - r * .5), fill=b)
        draw.rectangle((cx - r * .32, cy + r * .1, cx + r * .32, cy + r * .4), fill=c)
    else:             # mountains
        for i, col in enumerate((a, b, c)):
            peak = x0 + w * rng.uniform(.15, .85)
            draw.polygon([(x0 - w * .2, y1), (peak, y0 + h * (.25 + .15 * i)), (x1 + w * .2, y1)], fill=col)
    draw.rectangle((x0, y1 - h * .1, x1, y1), fill=rng.choice((a, b, c)))   # the footer band (blank: no lettering)


def main():
    from PIL import Image, ImageDraw   # Pillow only here: street_clutter.py imports this module's layout inside Blender
    s = 2   # supersampled, so shape edges are smooth after the resize
    image = Image.new("RGB", (SIZE * s, SIZE * s), "#8c8786")
    draw = ImageDraw.Draw(image)
    rng = random.Random(1406)
    for band in (PORTRAIT, LANDSCAPE):
        for k, (x0, y0, x1, y1) in enumerate(cells(band)):
            scheme = SCHEMES[(k * 5 + (band is LANDSCAPE) * 3) % len(SCHEMES)]
            draw.rectangle((x0 * s, y0 * s, x1 * s - 1, y1 * s - 1), fill=scheme[0])   # the bleed
            inner = ((x0 + GUTTER) * s, (y0 + GUTTER) * s, (x1 - GUTTER) * s - 1, (y1 - GUTTER) * s - 1)
            canvas = Image.new("RGB", (inner[2] - inner[0] + 1, inner[3] - inner[1] + 1))
            compose(ImageDraw.Draw(canvas), (0, 0, canvas.width - 1, canvas.height - 1), rng, scheme)
            image.paste(canvas, inner[:2])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.resize((SIZE, SIZE), Image.LANCZOS).quantize(64).convert("RGB").save(OUT, optimize=True)
    print(f"{OUT.relative_to(ROOT)}: {len(cells(PORTRAIT))} portrait + {len(cells(LANDSCAPE))} landscape cells, {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
