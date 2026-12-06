"""Measure the light and palette of the concept images (the art bible's light chapter, docs/art/light-and-palette.md).

usage: python tools/art/sample_concepts.py <folder of concept .png/.jpg> [--json out.json]

Per image the pixels above the handlebars (the bottom 22 % is arms and bars) are sorted into classes by hue, saturation, value and
height in the frame. Each class gives its median colour, the median of its brightest quarter (sunlit) and of its darkest quarter (shade).
The last row is the median over all images. Colours print as sRGB hex. Needs PIL and numpy only.
"""
import colorsys, glob, json, os, sys

import numpy as np
from PIL import Image

CUT = 0.78  # rows below this fraction of the height are the rider's arms and handlebars


def hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    h = np.zeros_like(mx)
    dd = np.maximum(d, 1e-6)
    h = np.where(mx == r, ((g - b) / dd) % 6, h)
    h = np.where(mx == g, (b - r) / dd + 2, h)
    h = np.where(mx == b, (r - g) / dd + 4, h)
    return np.where(d > 0, h * 60, 0), s, mx


def luma(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722])


def stats(px):
    """median, sunlit (top luminance quartile) and shade (bottom quartile) medians of an (n, 3) array, or None when too few pixels"""
    if len(px) < 200:
        return None
    y = luma(px)
    lo, hi = np.quantile(y, [0.25, 0.75])
    return {"all": np.median(px, 0), "lit": np.median(px[y >= hi], 0), "shade": np.median(px[y <= lo], 0), "n": len(px)}


def measure(path):
    im = Image.open(path).convert("RGB")
    im = im.resize((im.width // 2, im.height // 2), Image.BILINEAR)
    a = np.asarray(im, dtype=np.float64) / 255.0
    H = a.shape[0]
    a = a[: int(H * CUT)]
    rows = np.repeat((np.arange(a.shape[0]) / H)[:, None], a.shape[1], 1)
    h, s, v = hsv(a)
    out = {}
    sky = (h >= 185) & (h <= 240) & (s > 0.25) & (v > 0.45) & (rows < 0.6)
    out["sky zenith"] = stats(a[sky & (rows < 0.08)])
    if sky.sum() > 400:
        lowest = np.quantile(rows[sky], 0.9)  # the sky's lowest tenth, just above the skyline
        out["sky horizon"] = stats(a[sky & (rows >= lowest)])
    cloud = (s < 0.12) & (v > 0.8) & (rows < 0.3)
    out["cloud"] = stats(a[cloud])
    out["foliage"] = stats(a[(h >= 55) & (h <= 150) & (s > 0.3) & (v > 0.12)])
    out["road"] = stats(a[(s < 0.2) & (v > 0.12) & (v < 0.75) & (rows > 0.58)])
    out["stone"] = stats(a[(h >= 25) & (h <= 55) & (s > 0.08) & (s < 0.45) & (v > 0.35) & (rows < 0.7) & (rows > 0.05)])
    out["brick"] = stats(a[((h < 25) | (h > 345)) & (s > 0.4) & (s < 0.85) & (v > 0.25) & (v < 0.8) & (rows < 0.7)])
    y = luma(a.reshape(-1, 3))
    flat = a.reshape(-1, 3)
    top = flat[y >= np.quantile(y, 0.995)]
    out["highlight"] = {"all": np.median(top, 0), "lit": np.median(top, 0), "shade": np.median(top, 0), "n": len(top)}
    hh, ss, vv = hsv(flat)
    out["_frame"] = {"mean luma": float(y.mean()), "mean sat": float(ss.mean()), "contrast p95-p5": float(np.quantile(y, 0.95) - np.quantile(y, 0.05))}
    return out


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in np.clip(c, 0, 1))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    files = sorted(f for f in glob.glob(os.path.join(sys.argv[1], "*")) if f.lower().endswith((".png", ".jpg", ".jpeg")))
    results = {os.path.splitext(os.path.basename(f))[0]: measure(f) for f in files}
    classes = ["sky zenith", "sky horizon", "cloud", "foliage", "road", "stone", "brick", "highlight"]
    print("| image | " + " | ".join(classes) + " | mean luma | mean sat |")
    print("|---" * (len(classes) + 3) + "|")
    for name, r in results.items():
        cells = []
        for c in classes:
            st = r.get(c)
            cells.append("-" if st is None else (hexc(st["all"]) if c.startswith("sky") or c in ("cloud", "highlight") else f"{hexc(st['lit'])} / {hexc(st['shade'])}"))
        print(f"| {name} | " + " | ".join(cells) + f" | {r['_frame']['mean luma']:.2f} | {r['_frame']['mean sat']:.2f} |")
    summary = {}
    for c in classes:
        got = [r[c] for r in results.values() if r.get(c)]
        if not got:
            continue
        summary[c] = {k: np.median([g[k] for g in got], 0) for k in ("all", "lit", "shade")}
        summary[c]["images"] = len(got)
    print("\nMedian over all images (sRGB 0-1 and hex): class, all, sunlit, shade, sunlit/shade per channel (linear light)")
    lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    for c, m in summary.items():
        ratio = lin(m["lit"]) / np.maximum(lin(m["shade"]), 1e-4)
        hsv_all = colorsys.rgb_to_hsv(*m["all"])
        print(f"{c:12s} {hexc(m['all'])} {hexc(m['lit'])} {hexc(m['shade'])}  lit/shade lin = {np.round(ratio, 2).tolist()}  "
              f"hsv(all) = ({hsv_all[0] * 360:.0f}, {hsv_all[1]:.2f}, {hsv_all[2]:.2f})  n = {m['images']}")
    frames = [r["_frame"] for r in results.values()]
    print("frame: mean luma %.3f, mean sat %.3f, contrast p95-p5 %.3f" % tuple(np.median([f[k] for f in frames]) for k in ("mean luma", "mean sat", "contrast p95-p5")))
    if "--json" in sys.argv:
        conv = lambda o: o.tolist() if isinstance(o, np.ndarray) else o
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump({"images": {n: {c: ({k: conv(v) for k, v in st.items()} if st else None) for c, st in r.items()} for n, r in results.items()},
                       "summary": {c: {k: conv(v) for k, v in m.items()} for c, m in summary.items()}}, f, indent=1)


if __name__ == "__main__":
    main()
