"""Measure the ground surfaces of the concept images (art bible chapter 2, docs/art/surfaces.md).

usage: python tools/art/sample_surfaces.py <folder of concept .png> [--boxes <out.png>]

Each surface is sampled in hand-picked boxes (concept pixels, 1672 x 941) on clear stretches of road, red road, pavement flags and grass, so lane paint, cars and people stay out. Per surface it prints the median colour of every box's pixels and of their brightest
quarter (sunlit) and darkest quarter (shade), sRGB hex, then the median over the images. --boxes writes a contact sheet with the boxes
drawn, to check them. Needs PIL and numpy only.
"""
import glob, os, sys

import numpy as np
from PIL import Image, ImageDraw

# (x0, y0, x1, y1) per surface per concept image
BOXES = {
    "Constitution Hill": {"red road": [(560, 650, 700, 700), (300, 720, 520, 780)], "pavement": [(50, 702, 120, 724)],
                          "grass": [(1600, 590, 1660, 625)]},
    "Buckingham Palace": {"red road": [(150, 640, 420, 720), (870, 610, 1000, 700)], "pavement": [(1380, 655, 1480, 680)],
                          "grass": [(1590, 492, 1665, 508)]},
    "Baker Street": {"road": [(860, 690, 1040, 760)], "pavement": [(20, 735, 130, 775)]},
    "Trafalgar Square": {"road": [(1112, 650, 1210, 690)], "pavement": [(60, 665, 225, 715)]},
    "Oxford Street": {"road": [(1180, 690, 1360, 730)], "pavement": [(1438, 668, 1482, 690)]},
    "Apsley Gate": {"road": [(200, 640, 520, 690), (1000, 660, 1110, 710)]},
    "Horse Guards Parade": {"road": [(600, 690, 820, 770)], "pavement": [(20, 760, 140, 800)]},
    "Westminster": {"road": [(775, 705, 850, 755)]},
    "Whitehall Cenotaph": {"road": [(740, 700, 960, 760)]},
}
SURFACES = ["road", "red road", "pavement", "grass"]


def luma(px):
    return px @ np.array([0.2126, 0.7152, 0.0722])


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in np.clip(c, 0, 1))


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def stats(px):
    y = luma(px)
    lo, hi = np.quantile(y, [0.25, 0.75])
    return {"all": np.median(px, 0), "lit": np.median(px[y >= hi], 0), "shade": np.median(px[y <= lo], 0)}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    folder = sys.argv[1]
    got = {s: [] for s in SURFACES}
    sheet = []
    print("| image | surface | all | sunlit | shade |\n|---|---|---|---|---|")
    for name, surfaces in BOXES.items():
        path = glob.glob(os.path.join(folder, name + ".*"))
        if not path:
            continue
        im = Image.open(path[0]).convert("RGB")
        a = np.asarray(im, dtype=np.float64) / 255.0
        for s, boxes in surfaces.items():
            px = np.concatenate([a[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in boxes])
            if s == "grass":  # only the green blades, not the railings in front
                mx, mn = px.max(1), px.min(1)
                px = px[(px[:, 1] >= px[:, 0]) & (px[:, 1] > px[:, 2]) & ((mx - mn) / np.maximum(mx, 1e-6) > 0.3)]
            st = stats(px)
            got[s].append(st)
            print(f"| {name} | {s} | {hexc(st['all'])} | {hexc(st['lit'])} | {hexc(st['shade'])} |")
        if "--boxes" in sys.argv:
            d = ImageDraw.Draw(im)
            for s, boxes in surfaces.items():
                for b in boxes:
                    d.rectangle(b, outline=(255, 0, 255), width=3)
                    d.text((b[0] + 3, b[1] + 3), s, fill=(255, 0, 255))
            sheet.append(im.resize((836, 470)))
    print("\nMedian over the images: surface, all, sunlit, shade (sRGB hex); all in linear light; sunlit/shade (linear)")
    for s, l in got.items():
        if not l:
            continue
        m = {k: np.median([g[k] for g in l], 0) for k in ("all", "lit", "shade")}
        print(f"{s:9s} {hexc(m['all'])} {hexc(m['lit'])} {hexc(m['shade'])}  linear {np.round(lin(m['all']), 3).tolist()}  "
              f"lit/shade {np.round(lin(m['lit']) / np.maximum(lin(m['shade']), 1e-4), 2).tolist()}  n = {len(l)}")
    if sheet:
        cols = 2
        out = Image.new("RGB", (836 * cols, 470 * ((len(sheet) + cols - 1) // cols)))
        for i, im in enumerate(sheet):
            out.paste(im, ((i % cols) * 836, (i // cols) * 470))
        out.save(sys.argv[sys.argv.index("--boxes") + 1])


if __name__ == "__main__":
    main()
