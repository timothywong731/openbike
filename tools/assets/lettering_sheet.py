"""Render every logged inscription face-on at 10 m and 30 m in headless Blender 5.3 (build_assets.py calls it).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/lettering_sheet.py -- <out dir> <jsonl> [<jsonl> ...]
blender -b --factory-startup --python-exit-code 1 --python tools/assets/lettering_sheet.py -- <out dir> --compare <ttf> [...]

The first writes <out dir>/lettering--<script>.png per build/lettering/<script>.jsonl, a row per logged inscription at its
cap and font. The second writes <out dir>/lettering--compare.png: SAMPLES set in each font file, roman or sans by its name.
Each row is the letters flat light cream on dark slate under a label, as an orthographic camera sees them at PX_PER_M(10)
(left) and PX_PER_M(30) (right) pixels per metre. One render covers the sheet: the 30 m strip is the same outline scaled by
PX_PER_M(30) / PX_PER_M(10), which an orthographic view rasterises exactly as it would the original at 30 m. A row wider
than the 2048 px canvas scales down, and its label says so. A malformed log line stops the sheet with an error.
"""
import json
import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _lettering as L
from review_sheet import linear, material

WIDTH, PAD, GAP, LABEL = 2048, 16, 40, 30   # canvas width and spacing, px
CREAM, SLATE, SILVER = "fff9e6", "425164", "b2bfca"   # district_landmarks.PALETTE's white, slate and silver
SAMPLES = ("ANNO DECIMO EDWARDI SEPTIMI REGIS", "ACTON TOWN HALL", "BANK OF ENGLAND", "VICTORIA PALACE", "OXFORD STREET",
           "10")
COMPARE_CAP = .3   # m: a typical fascia cap height, 41 px at 10 m and 14 px at 30 m
DEFAULTS = dict(L.FONT_FILES)   # the committed fonts, before --compare points a family at a candidate
FAMILIES = {"cinzel": "roman", "cormorant": "roman", "fira": "sans", "sourcesans": "sans"}   # the plan's font table


def flat(name, hexcode):
    """review_sheet's material, black and emitting hexcode: the exact colour with no lights."""
    m = material(name, "000000")
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*linear(hexcode), 1)
    bsdf.inputs["Emission Strength"].default_value = 1
    return m


def text(body, x, y, size, mat):
    """A label in Blender's built-in font, its baseline's left end at (x, y) px."""
    curve = bpy.data.curves.new("Label", "FONT")
    curve.body, curve.size = body, size
    curve.materials.append(mat)
    ob = bpy.data.objects.new("Label", curve)
    ob.location = (x, y, 0)
    bpy.context.scene.collection.objects.link(ob)


def letters(verts, faces, k, x, y, mat):
    """An outline scaled k px a metre, its left end at x and its cap height centred on y."""
    x0 = min(v[0] for v in verts)
    me = bpy.data.meshes.new("Letters")
    me.from_pydata([(x + (vx - x0) * k, y + vy * k, 0) for vx, vy, _ in verts], [], faces)
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("Letters", me))


def use_font(font, ttf):
    """Point outline's font family at ttf (it reads FONT_FILES and caches measurements per family)."""
    if L.FONT_FILES[font] != ttf:
        L.FONT_FILES[font] = ttf
        L._h_extent.cache_clear()
        L._glyph_islands.cache_clear()


def render(rows, out, title):
    """rows: (font key, font file, text, cap m). Sets each row's text at 10 m and 30 m below its label; writes out."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = "Standard"   # flat palette colours, not the lit AgX look
    sc.render.image_settings.file_format = "PNG"
    cream, silver = flat("Letters", CREAM), flat("Label", SILVER)
    k10, k30 = L.PX_PER_M(10), L.PX_PER_M(30)
    text(title, PAD, -PAD - 16, 20, silver)
    y = PAD + LABEL + 12   # px down from the top
    for font, ttf, body, cap in rows:
        use_font(font, ttf)
        verts, faces, width, min_gap = L.outline(body, font, cap, 0, log=False)
        s = min(1, (WIDTH - 2 * PAD - GAP) / (width * (k10 + k30)))
        note = "" if s == 1 else f"  |  SCALED x{s:.2f} to fit"
        text(f"{body}  |  {font}: {ttf.name}  |  cap {cap:.3f} m  |  min gap {min_gap * 1000:.1f} mm "
             f"({min_gap * k10:.1f} px at 10 m){note}", PAD, -y - 16, 16, silver)
        h = 1.6 * cap * k10 * s   # room for tails and commas below the cap height
        mid = -(y + LABEL + h / 2)
        letters(verts, faces, k10 * s, PAD, mid, cream)
        letters(verts, faces, k30 * s, PAD + width * k10 * s + GAP, mid, cream)
        y += LABEL + h + PAD
    height = int(y + PAD)
    me = bpy.data.meshes.new("Slate")
    me.from_pydata([(0, 0, -1), (WIDTH, 0, -1), (WIDTH, -height, -1), (0, -height, -1)], [], [(0, 3, 2, 1)])
    me.materials.append(flat("Slate", SLATE))
    sc.collection.objects.link(bpy.data.objects.new("Slate", me))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.sensor_fit, cam.data.ortho_scale = "ORTHO", "HORIZONTAL", WIDTH
    cam.location = (WIDTH / 2, -height / 2, 10)   # looking down -z, +y up: face-on to the outlines' fronts
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = WIDTH, height, 100
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[lettering] {out}", flush=True)


def logged(path):
    rows = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        try:
            r = json.loads(line)
            rows.append((r["font"], DEFAULTS[r["font"]], r["text"], float(r["cap"])))
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(f"{path}:{n}: malformed lettering log line {line!r}: {e!r}") from e
    return rows


def compare(ttfs):
    rows = []
    for ttf in map(Path, ttfs):
        font = next((v for k, v in FAMILIES.items() if k in ttf.name.lower().replace("-", "")), None)
        if font is None:
            raise ValueError(f"{ttf.name}: not in the font table ({', '.join(FAMILIES)})")
        rows += [(font, ttf.resolve(), body, COMPARE_CAP) for body in SAMPLES]
    return rows


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(args[0])
    os.makedirs(out_dir, exist_ok=True)
    title = f"Left: 10 m ({L.PX_PER_M(10):.0f} px/m).  Right: 30 m ({L.PX_PER_M(30):.0f} px/m).  Face-on, orthographic."
    if args[1:2] == ["--compare"]:
        render(compare(args[2:]), os.path.join(out_dir, "lettering--compare.png"), title)
    else:
        for path in args[1:]:
            render(logged(path), os.path.join(out_dir, f"lettering--{Path(path).stem}.png"), title)


if __name__ == "__main__":
    main()
