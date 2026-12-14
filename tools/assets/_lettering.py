"""Raised lettering for landmark fascias, set in OFL fonts (game/assets/fonts) through Blender text curves.

bpy is imported inside the functions so pytest can import the constants. Every logged call appends one JSON line to
build/lettering/<main script>.jsonl, which tools/assets/tests/test_lettering.py checks for legibility at 10 m.
"""
import functools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "game/assets/fonts"
FONT_FILES = {"roman": FONTS / "Cinzel.ttf", "sans": FONTS / "FiraSans-SemiBold.ttf"}
LICENCES = {"roman": FONTS / "Cinzel-OFL.txt", "sans": FONTS / "FiraSans-OFL.txt"}
CHARSET = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 &.,'-")
TRACKING = {"roman": 1.12, "sans": 1.04}   # Blender space_character
LOGS = ROOT / "build/lettering"
_log_started = False


def PX_PER_M(d):
    """Pixels per metre at distance d on a 1920-px-wide, 70-degree view."""
    return 1920 / (2 * d * math.tan(math.radians(35)))


def font_data(font):
    import bpy
    return bpy.data.fonts.load(str(FONT_FILES[font]), check_existing=True)


def _mesh(text, font, size, extrude):
    """The welded mesh of a text curve: (verts, faces) in the curve's frame (x along the line, y up, front +z)."""
    import bmesh
    import bpy
    curve = bpy.data.curves.new("Lettering", "FONT")
    curve.body, curve.font, curve.size = text, font_data(font), size
    curve.resolution_u, curve.extrude, curve.space_character = 2, extrude, TRACKING[font]
    obj = bpy.data.objects.new("Lettering", curve)
    bpy.context.scene.collection.objects.link(obj)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)   # caps and walls come apart: weld them into one solid per glyph
    verts = [v.co[:] for v in bm.verts]
    bm.verts.index_update()
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    bpy.data.curves.remove(curve)
    return verts, faces


@functools.cache
def _h_extent(font):
    ys = [v[1] for v in _mesh("H", font, 1, 0)[0]]
    return min(ys), max(ys)


@functools.cache
def _glyph_islands(font, ch):
    return len(_islands(*_mesh(ch, font, 1, 0)))


def _islands(verts, faces):
    """Connected mesh islands as (min x, max x), sorted by min x."""
    parent = list(range(len(verts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for f in faces:
        for v in f[1:]:
            parent[find(v)] = find(f[0])
    spans = {}
    for i, v in enumerate(verts):
        lo, hi = spans.get(find(i), (v[0], v[0]))
        spans[find(i)] = min(lo, v[0]), max(hi, v[0])
    return sorted(spans.values())


def _script():
    """The script Blender was launched with, e.g. city_landmarks for civic.py's calls from city_landmarks.py."""
    a = sys.argv
    return Path(a[a.index("--python") + 1] if "--python" in a else a[0]).stem


def outline(text, font, cap, depth, log=True):
    """(verts, faces, width, min_gap) of text set with cap-height cap (m): x along the line centred on 0, y up with the cap
    height centred on 0, z from -depth/2 (back) to depth/2 (front)."""
    global _log_started
    for ch in text:
        if ch not in CHARSET:
            raise ValueError(f"{text!r}: {ch!r} is not in the lettering charset")
    lo, hi = _h_extent(font)
    size = cap / (hi - lo)
    counts = [_glyph_islands(font, ch) for ch in text if ch != " "]
    for ch, n in zip(text.replace(" ", ""), counts):
        if not n:
            raise ValueError(f"{text!r}: {ch!r} gives no geometry in {FONT_FILES[font].name}")
    verts, faces = _mesh(text, font, size, depth / 2)
    islands = _islands(verts, faces)
    if len(islands) != sum(counts):
        raise ValueError(f"{text!r}: {len(islands)} islands where its glyphs have {sum(counts)}: glyphs touch")
    # Group the sorted islands back into glyphs (K is two islands in both fonts: its arms stand clear of the stem).
    # ponytail: assumes glyphs' islands do not interleave in x, true unless neighbours overlap, which the gap shows anyway.
    glyphs, i = [], 0
    for n in counts:
        glyphs.append((min(a for a, _ in islands[i:i + n]), max(b for _, b in islands[i:i + n])))
        i += n
    x0, x1 = glyphs[0][0], max(b for _, b in glyphs)
    cx, cy = (x0 + x1) / 2, (lo + hi) / 2 * size
    width = x1 - x0
    min_gap = min((b[0] - a[1] for a, b in zip(glyphs, glyphs[1:])), default=math.inf)
    if log:
        LOGS.mkdir(parents=True, exist_ok=True)
        with open(LOGS / f"{_script()}.jsonl", "a" if _log_started else "w", encoding="utf-8") as f:
            f.write(json.dumps({"script": _script(), "text": text, "font": font, "cap": cap, "width": width,
                                "min_gap": min_gap}) + "\n")
        _log_started = True
    return [(x - cx, y - cy, z) for x, y, z in verts], faces, width, min_gap


def inscription(m, words, width, y, z, color, x=0, font="roman", cap=None):
    """Raised letters on a fascia facing -Y (the street): front at y - .04, back at y + .03, centred on x, cap height
    centred on z, never wider than width. cap=None keeps the old stroke font's fascia sizes."""
    if cap is None:
        cap = 4 * min(width / (3.7 * len(words)), .24)
    cap *= min(1, width / outline(words, font, cap, .07, log=False)[2])
    verts, faces, _, _ = outline(words, font, cap, .07)
    m.add([(x + lx, y - .005 - lz, z + ly) for lx, ly, lz in verts], faces, color)
