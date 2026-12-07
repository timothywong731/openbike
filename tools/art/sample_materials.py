"""Measure the art bible's material palette from the concept images (docs/art/art-bible.md, section 2).

usage: python tools/art/sample_materials.py <folder of concept .png> [--sheet out.png] [--json out.json]

Each material is a few hand-picked crops of the concepts (pixel boxes on the 1672 x 941 frames) where that material fills most of the
box, filtered by hue, saturation and value so window glass, sky and markings inside a box drop out. Per material: the median colour
of what is left, the median of its brightest quarter (sunlit) and of its darkest quarter (shade), as sRGB hex; foliage also gives the
highlight (the median of its brightest 5 %). --sheet draws every crop beside its swatches, to check the crops by eye.
Needs PIL and numpy only.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sample_concepts import hexc as hex_, hsv, luma  # noqa: E402

# name: (filter (hue ranges in degrees, saturation lo-hi, value lo-hi), [(image, x0, y0, x1, y1)])
MATERIALS = {
    "portland-stone": ((((20, 50),), (.05, .40), (.35, 1)), [
        ("Westminster", 0, 0, 125, 520), ("Horse Guards Parade", 1150, 250, 1672, 560), ("Trafalgar Square", 622, 130, 690, 390)]),
    "stucco": ((((20, 50),), (.04, .32), (.45, 1)), [
        ("Park Cresent", 195, 70, 560, 470), ("Park Cresent", 560, 120, 980, 440)]),
    "stock-brick": ((((25, 50),), (.35, .85), (.30, 1)), [
        ("Baker Street", 1240, 0, 1672, 560)]),
    "red-brick": ((((0, 22), (345, 360)), (.40, .90), (.25, 1)), [
        ("Hyde Park Barracks", 1020, 520, 1520, 640), ("Hyde Park Barracks", 1300, 160, 1672, 500), ("Oxford Street", 140, 20, 430, 480)]),
    "slate": ((((0, 360),), (0, .25), (.18, .62)), [
        ("Hyde Park Barracks", 930, 140, 1672, 240), ("Westminster", 125, 240, 320, 300)]),
    "lead": ((((0, 360),), (0, .30), (.25, .80)), [
        ("Trafalgar Square", 325, 295, 410, 345), ("Horse Guards Parade", 1160, 40, 1300, 110), ("Westminster", 498, 160, 582, 205)]),
    "gilt": ((((35, 60),), (.50, 1), (.45, 1)), [
        ("Buckingham Palace", 478, 65, 565, 200), ("Park Cresent", 360, 15, 400, 60), ("Park Cresent", 1062, 50, 1098, 95),
        ("Buckingham Palace", 1030, 115, 1062, 140)]),
    "bronze": ((((0, 360),), (0, .55), (0, .45)), [
        ("Trafalgar Square", 515, 470, 605, 528), ("Trafalgar Square", 775, 480, 860, 528), ("Buckingham Palace", 215, 345, 285, 440),
        ("Buckingham Palace", 700, 345, 770, 440)]),
    "cast-iron": ((((0, 360),), (0, .35), (0, .32)), [
        ("Buckingham Palace", 1037, 200, 1068, 585), ("Westminster", 90, 620, 130, 735), ("Park Cresent", 320, 330, 440, 520)]),
    "red-tarmac": ((((0, 30), (300, 360)), (.12, .60), (.20, .80)), [
        ("Buckingham Palace", 100, 600, 950, 720), ("Constitution Hill", 300, 640, 1100, 760), ("Hyde Park Barracks", 250, 700, 950, 800)]),
    "asphalt": ((((0, 360),), (0, .22), (.15, .70)), [
        ("Westminster", 560, 690, 1000, 760), ("Horse Guards Parade", 650, 700, 1050, 800)]),
    "york-stone-paving": ((((0, 60), (300, 360)), (0, .30), (.45, 1)), [
        ("Buckingham Palace", 1240, 600, 1500, 740), ("Horse Guards Parade", 0, 700, 240, 790), ("Trafalgar Square", 0, 640, 300, 760)]),
    "foliage": ((((55, 150),), (.30, 1), (.08, 1)), [
        ("Constitution Hill", 0, 0, 800, 300), ("Baker Street", 600, 170, 1000, 450), ("Buckingham Palace", 1380, 100, 1672, 420)]),
}


def pixels(folder, image, box, rule):
    im = Image.open(os.path.join(folder, image + ".png")).convert("RGB")
    sx, sy = im.width / 1672, im.height / 941
    x0, y0, x1, y1 = box
    a = np.asarray(im.crop((round(x0 * sx), round(y0 * sy), round(x1 * sx), round(y1 * sy))), dtype=np.float64) / 255
    px = a.reshape(-1, 3)
    h, s, v = hsv(px)
    hues, (slo, shi), (vlo, vhi) = rule
    keep = (s >= slo) & (s <= shi) & (v >= vlo) & (v <= vhi) & np.any([(h >= lo) & (h <= hi) for lo, hi in hues], axis=0)
    return px[keep], a


def linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)])


# The one calibration point, from the light chapter (docs/art/light-and-palette.md section 4): the frontages' stone vertex colour
# #ded0b6 renders as #f0dac0 sunlit under the golden-hour rig on High. Albedo = the concept's sunlit colour scaled by that ratio in
# linear light: the vertex colour that lands on the concept's sunlit colour in game.
GAIN = linear(rgb("#ded0b6")) / linear(rgb("#f0dac0"))


def albedo(sunlit_hex):
    return hex_(srgb(linear(rgb(sunlit_hex)) * GAIN))


def measure(folder):
    out = {}
    for name, (rule, crops) in MATERIALS.items():
        px = np.concatenate([pixels(folder, img, box, rule)[0] for img, *box in crops])
        y = luma(px)
        lo, hi, top = np.quantile(y, [.25, .75, .95])
        row = {"median": hex_(np.median(px, 0)), "sunlit": hex_(np.median(px[y >= hi], 0)),
               "shade": hex_(np.median(px[y <= lo], 0)), "pixels": int(len(px))}
        if name == "foliage":
            row["highlight"] = hex_(np.median(px[y >= top], 0))
            row["albedo-shade"] = albedo(row["shade"])
        row["albedo"] = albedo(row["sunlit"])
        out[name] = row
    return out


def sheet(folder, result, path):
    rows, h, sw = [], 96, 72
    for name, (rule, crops) in MATERIALS.items():
        thumbs = []
        for img, *box in crops:
            _, crop = pixels(folder, img, box, rule)
            t = Image.fromarray((crop * 255).astype(np.uint8))
            thumbs.append(t.resize((max(1, round(t.width * h / t.height)), h)))
        rows.append((name, thumbs))
    width = 240 + max(sum(t.width + 6 for t in th) for _, th in rows)
    im = Image.new("RGB", (width, len(rows) * (h + 8) + 8), (40, 40, 44))
    d = ImageDraw.Draw(im)
    for i, (name, thumbs) in enumerate(rows):
        y = 8 + i * (h + 8)
        d.text((8, y + 4), name, fill=(235, 235, 235))
        r = result[name]
        keys = [k for k in ("sunlit", "median", "shade", "highlight", "albedo") if k in r]
        for j, k in enumerate(keys):
            x = 8 + j * 45
            d.rectangle((x, y + 24, x + 40, y + h), fill=r[k])
            d.text((x, y + h - 12), k[:5], fill=(255, 255, 255) if k == "shade" else (0, 0, 0))
        x = 240
        for t in thumbs:
            im.paste(t, (x, y))
            x += t.width + 6
    im.save(path)


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    result = measure(argv[0])
    print("| material | sunlit | median | shade | albedo (vertex colour) | pixels |\n|---|---|---|---|---|---|")
    for name, r in result.items():
        extra = f" (highlight {r['highlight']})" if "highlight" in r else ""
        under = f" (underside {r['albedo-shade']})" if "albedo-shade" in r else ""
        print(f"| {name} | {r['sunlit']} | {r['median']} | {r['shade']}{extra} | {r['albedo']}{under} | {r['pixels']} |")
    if "--sheet" in argv:
        sheet(argv[0], result, argv[argv.index("--sheet") + 1])
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
