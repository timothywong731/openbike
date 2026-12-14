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
BANDS = 10   # outline's min_gap: horizontal slices of the text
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


def _labels(verts, faces):
    """Each vertex's connected mesh island, as a union-find root."""
    parent = list(range(len(verts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for f in faces:
        for v in f[1:]:
            parent[find(v)] = find(f[0])
    return [find(i) for i in range(len(verts))]


def _spans(verts, labels):
    """{island: (min x, max x)}."""
    spans = {}
    for r, v in zip(labels, verts):
        lo, hi = spans.get(r, (v[0], v[0]))
        spans[r] = min(lo, v[0]), max(hi, v[0])
    return spans


def _islands(verts, faces):
    """Connected mesh islands as (min x, max x), sorted by min x."""
    return sorted(_spans(verts, _labels(verts, faces)).values())


def _script():
    """The script Blender was launched with, e.g. city_landmarks for civic.py's calls from city_landmarks.py."""
    a = sys.argv
    return Path(a[a.index("--python") + 1] if "--python" in a else a[0]).stem


def outline(text, font, cap, depth, log=True):
    """(verts, faces, width, min_gap) of text set with cap-height cap (m): x along the line centred on 0, y up with the cap
    height centred on 0, z from -depth/2 (back) to depth/2 (front). min_gap is the narrowest level gap between neighbouring
    glyphs. Each process truncates build/lettering/<script>.jsonl on its first logged call, so a partial rebuild (one landmark
    by name, say) leaves a partial log until the next full build."""
    global _log_started
    for ch in text:
        if ch not in CHARSET:
            raise ValueError(f"{text!r}: {ch!r} is not in the lettering charset")
    if not text.strip():
        raise ValueError(f"{text!r}: no glyphs")
    lo, hi = _h_extent(font)
    size = cap / (hi - lo)
    counts = [_glyph_islands(font, ch) for ch in text if ch != " "]
    for ch, n in zip(text.replace(" ", ""), counts):
        if not n:
            raise ValueError(f"{text!r}: {ch!r} gives no geometry in {FONT_FILES[font].name}")
    verts, faces = _mesh(text, font, size, depth / 2)
    labels = _labels(verts, faces)
    spans = _spans(verts, labels)
    if len(spans) != sum(counts):
        raise ValueError(f"{text!r}: {len(spans)} islands where its glyphs have {sum(counts)}: glyphs touch")
    # Islands sorted by x, grouped back into glyphs (K is two islands in both fonts: its arms stand clear of the stem).
    # ponytail: assumes glyphs' islands do not interleave in x, true unless neighbours overlap, which the gap shows anyway.
    glyph = dict(zip(sorted(spans, key=spans.get), (g for g, n in enumerate(counts) for _ in range(n))))
    xs, ys = [v[0] for v in verts], [v[1] for v in verts]
    width, cx, cy = max(xs) - min(xs), (min(xs) + max(xs)) / 2, (lo + hi) / 2 * size
    # The gap is measured level, in BANDS horizontal slices of the text: AV's nearest points sit at different heights, so
    # whole-extent x spans under-report it. Each edge, clipped to a band, widens its glyph's x-extent in that band.
    y0, h = min(ys), (max(ys) - min(ys)) / BANDS
    ext = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            (xa, ya, _), (xb, yb, _) = verts[a], verts[b]
            for k in range(min(BANDS - 1, int((min(ya, yb) - y0) / h)), min(BANDS, int((max(ya, yb) - y0) / h) + 1)):
                ts = [0, 1] if ya == yb else sorted(min(1, max(0, (y0 + j * h - ya) / (yb - ya))) for j in (k, k + 1))
                key, (p, q) = (glyph[labels[a]], k), (xa + (xb - xa) * t for t in ts)
                lo_x, hi_x = ext.get(key, (p, p))
                ext[key] = min(lo_x, p, q), max(hi_x, p, q)
    min_gap = min((ext[g + 1, k][0] - ext[g, k][1] for g in range(len(counts) - 1) for k in range(BANDS)
                   if (g, k) in ext and (g + 1, k) in ext), default=math.inf)
    if log:
        LOGS.mkdir(parents=True, exist_ok=True)
        with open(LOGS / f"{_script()}.jsonl", "a" if _log_started else "w", encoding="utf-8") as f:
            f.write(json.dumps({"script": _script(), "text": text, "font": font, "cap": cap, "width": width,
                                "min_gap": min_gap}) + "\n")
        _log_started = True
    return [(x - cx, y - cy, z) for x, y, z in verts], faces, width, min_gap


def inscription(m, words, width, y, z, color, x=0, font="roman", cap=None):
    """Raised letters on a fascia facing -Y (the street): front at y - .04, back at y + .03, centred on x, cap height
    centred on z, never wider than width. cap None: the old fascia size, 4*min(width/(3.7*len), .24) (at most a 0.96 m
    cap), shrunk to fit width; it never grows. A given cap likewise only shrinks to fit."""
    if not words.strip():
        raise ValueError(f"{words!r}: no glyphs")
    if cap is None:
        cap = 4 * min(width / (3.7 * len(words)), .24)
    cap *= min(1, width / outline(words, font, cap, .07, log=False)[2])
    verts, faces, _, _ = outline(words, font, cap, .07)
    m.add([(x + lx, y - .005 - lz, z + ly) for lx, ly, lz in verts], faces, color)
