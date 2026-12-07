"""Generate the road markings atlas: game/assets/textures/ground/markings.png (PIL; system python).

python tools/assets/road_markings.py

4 x 4 cells of 256 px in the order of OpenBike.Core.World.Glyph: plain white, LOOK RIGHT, LOOK LEFT, BUS LANE, the lane arrows (ahead,
left, right, ahead+left, ahead+right), the cycle symbol, the give-way triangle and blister tactile paving. White on transparent (the
game's vertex colour paints it); the tactile cell is opaque grey with lighter blisters. Each glyph fills its cell: the game stretches a
cell over the mark's real size (an arrow 4 m by 1 m, LOOK RIGHT 2.4 m by 0.6 m), so the letters come out elongated like the Traffic
Signs Regulations and General Directions 2016 legends (Crown copyright, used under the Open Government Licence v3.0); the shapes are
drawn fresh here. Text in Nunito (SIL OFL 1.1, game/assets/fonts).
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/textures/ground/markings.png"
FONT = ROOT / "game/assets/fonts/Nunito.ttf"
C = 256          # cell size
SS = 4           # supersampling for clean edges
W = (255, 255, 255, 255)


def text_cell(text, margin=10):
    font = ImageFont.truetype(str(FONT), 200)
    try:
        font.set_variation_by_axes([900])   # the heaviest weight
    except (OSError, AttributeError):
        pass
    l, t, r, b = font.getbbox(text)
    im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), text, font=font, fill=W)
    cell = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    cell.paste(im.resize((C - 2 * margin, C - 2 * margin), Image.LANCZOS), (margin, margin))
    return cell


def metric_cell(w_m, h_m, draw_fn):
    """Draw in metres (x across from the centre, y up from the tail), true to shape, then squash into a cell: the game stretches the
    cell back over a w_m by h_m mark."""
    k = C * SS / max(w_m, h_m)
    big = Image.new("RGBA", (round(w_m * k), round(h_m * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)

    def P(x, y):
        return ((x + w_m / 2) * k, (h_m - y) * k)
    draw_fn(d, P, k)
    return big.resize((C, C), Image.LANCZOS)


def _head(d, P, end, toward, length, half):
    dx, dy = toward[0] - end[0], toward[1] - end[1]
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    tip = (end[0] + ux * length, end[1] + uy * length)
    d.polygon([P(*tip), P(end[0] + uy * half, end[1] - ux * half), P(end[0] - uy * half, end[1] + ux * half)], fill=W)


def arrow(ahead=True, side=0):
    """Diagrams 1038/1039 at 4 m by 1 m: ahead, a turn (side -1 left, 1 right) or both (the ahead arrow then stands off to the far side)."""
    def draw(d, P, k):
        x = -side * 0.2 if ahead and side else 0
        if ahead:
            hw = 0.3 if side else 0.5
            d.line([P(x, 0), P(x, 2.7)], fill=W, width=round(0.2 * k))
            d.polygon([P(x - hw, 2.6), P(x + hw, 2.6), P(x, 4.0)], fill=W)
        if side:
            if ahead:
                a, b, half, length = (x, 1.4), (x + side * 0.25, 1.85), 0.25, 0.5
                toward = (b[0] + side, b[1] + 1)                     # the head points out at 45 degrees
            else:
                a, b, half, length = (-side * 0.2, 1.9), (side * 0.05, 2.45), 0.42, 0.9
                d.line([P(-side * 0.2, 0), P(*a)], fill=W, width=round(0.2 * k))
                toward = (b[0] + (b[0] - a[0]), b[1] + (b[1] - a[1]))
            d.line([P(*a), P(*b)], fill=W, width=round(0.2 * k), joint="curve")
            d.ellipse([P(a[0] - 0.1, a[1] + 0.1), P(a[0] + 0.1, a[1] - 0.1)], fill=W)
            _head(d, P, b, toward, length, half)
    return metric_cell(1.0, 4.0, draw)


def cycle():
    """Diagram 1057's bicycle laid along the lane, front wheel ahead (up): 0.9 m by 1.8 m."""
    def draw(d, P, k):
        lw = round(0.07 * k)
        for cy in (0.38, 1.42):
            d.ellipse([P(-0.3, cy + 0.3), P(0.3, cy - 0.3)], outline=W, width=lw)
        frame = [P(0, 0.38), P(0.12, 0.85), P(0, 1.42)]
        d.line(frame, fill=W, width=lw, joint="curve")
        d.line([P(0.12, 0.85), P(0.22, 0.62)], fill=W, width=lw)      # seat tube up to the saddle
        d.line([P(0.16, 0.56), P(0.30, 0.66)], fill=W, width=lw)      # saddle
        d.line([P(0.12, 0.85), P(0.04, 1.18)], fill=W, width=lw)      # top tube to the head
        d.line([P(-0.18, 1.2), P(0.18, 1.2)], fill=W, width=lw)       # bars
    return metric_cell(0.9, 1.8, draw)


def triangle():
    """Diagram 1023: an elongated triangle outline 2.8 m by 1.25 m, its point (up) toward the approaching driver."""
    def draw(d, P, k):
        d.polygon([P(0, 2.8), P(0.625, 0), P(-0.625, 0)], outline=W, width=round(0.15 * k))
    return metric_cell(1.25, 2.8, draw)


def blister():
    """400 mm blister slabs, 7 across by 3 deep over the cell (the patch is 2.8 m by up to 1.2 m), raised domes lighter."""
    im = Image.new("RGBA", (C * SS, C * SS), (205, 205, 205, 255))
    d = ImageDraw.Draw(im)
    s = C * SS
    cols, rows, dots = 7, 3, 5
    for i in range(cols):
        for j in range(rows):
            x0, y0, x1, y1 = i * s / cols, j * s / rows, (i + 1) * s / cols, (j + 1) * s / rows
            d.rectangle([x0, y0, x1, y1], outline=(150, 150, 150, 255), width=6)
            for a in range(dots):
                for b in range(dots):
                    cx = x0 + (a + 0.5) * (x1 - x0) / dots
                    cy = y0 + (b + 0.5) * (y1 - y0) / dots
                    rx, ry = 0.28 * (x1 - x0) / dots, 0.28 * (y1 - y0) / dots
                    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(255, 255, 255, 255))
    return im.resize((C, C), Image.LANCZOS)


def main():
    cells = [
        Image.new("RGBA", (C, C), W),
        text_cell("LOOK RIGHT"), text_cell("LOOK LEFT"), text_cell("BUS LANE"),
        arrow(), arrow(False, -1), arrow(False, 1), arrow(True, -1), arrow(True, 1),
        cycle(), triangle(), blister(),
    ]
    atlas = Image.new("RGBA", (4 * C, 4 * C), (0, 0, 0, 0))
    for i, cell in enumerate(cells):
        atlas.paste(cell, ((i % 4) * C, (i // 4) * C))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT, optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {len(cells)} cells)")


if __name__ == "__main__":
    main()
