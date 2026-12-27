"""Street signs for the 1.4 furniture expansion (furniture plan section 3.3 and the signs of 3.2, WP-A): one parametric TSRGD set,
advance direction signs, London street-name plates and cycle finger posts.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_signs.py
(or: python tools/assets/build_assets.py street_signs, which also QA's them and renders their review sheets)

Writes game/assets/models/street/<name>.glb (and <name>-lod1.glb for the advance direction signs and finger posts). Original geometry
to the art bible, built with street_lighting's helpers: metres, Blender +Z up, the pivot at the post's foot (two posts: midway; a wall
plate: the wall face's foot, the wall the plane y = 0; a plate or bracket for a column: the column's axis), the sign's face toward
Blender +Y (glTF -Z), the traffic it serves. Flat shaded; vertex colour `Finish`, alpha 1; London Finish only.

The signs follow the Traffic Signs Regulations and General Directions 2016 (SI 2016/362, Crown copyright, OGL v3): diagram 602 (give
way), 601.1 (stop), 612/613 (no right/left turn), 614 (no U-turns), 609 (turn left/right ahead), 606 (ahead only), 610 (keep left),
958/959 (with-flow bus lane ahead, with-flow bus lane), 959.1 (with-flow cycle lane), 957 (segregated route for pedal cycles and
pedestrians), 956 (shared route), 642 on a red route plate (no stopping), 545 + 546 plate (school), 557.1 (road hump), 674 (20 mph
zone), 619 (motor vehicles prohibited), 951 (no cycling), and a controlled parking zone entry. Their legends are drawn here as
single-stroke letters on a unit grid (GLYPHS), never from a font; plates and direction signs carry only generic words and real place
names and road numbers (TEXTS), no brand, operator or borough name. Lower edges 2.1 m over the footway (Traffic Signs Manual ch. 4);
an advance direction sign's panel and a finger post's fingers start at 2.45 and 2.42 m: they reach over the footway (plan 4.4).

Paint and state (art bible section 3, docs/art/street-furniture-names.md): a sign's post is painted (slot 1, family `sign`) and sits on
state slot 1 (shown in state 0; state 1 hides it for a sign clamped to a lamp column or signal pole with `sign-bracket`); a sticker on
the post on slot 0 (state 1). The bracket is painted. Name plates: the red postal district code on slot 0 (state 1, palette `plate`
`district-red`), the name stand-in strokes on slot 1 (shown in state 0; state 1 blanks them for the game's own lettering). An advance
direction sign's words and route numbers (not its arrows) on slot 0 likewise (state 1: the game letters its own rows; the far LOD's bars
stay). Advance direction signs and finger posts are untinted (palette none). Sign faces are fixed colours.
"""
import math
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation as var  # noqa: E402
import urban  # noqa: E402
from street_kit import face, quad, turned  # noqa: E402
from street_lighting import LAYER, build_all, on_flat  # noqa: E402

SWATCHES = {   # TSRGD colours as street_kit draws them; painted faces white x occlusion
    "paint": "ffffff", "post": "ffffff",
    "post-grey": "8c8786",                         # galvanised plate backs, clips and direction-sign posts (warm mauve grey)
    "sign-red": "c0262c", "sign-blue": "1f5aa8", "sign-white": "ece8de", "sign-black": "1d1c21",
    "plate-white": "e6e1d6",                       # a name plate's field
    "ads-green": "1d6b47", "ads-yellow": "f2c230",  # primary route panels: white legend, yellow route numbers
    "fp-post": "2b2d33",                           # the finger post's dark pole
    "sign-sticker-a": "dcc63e", "sign-sticker-b": "4a86c0",   # abstract stickers on a post (state), no text
    "district-red": "c43a2c",                      # the name plate's postal district code (state)
    "name-ink": "1f2a44",                          # the name plate's stand-in strokes (state)
    "ads-legend": "e9e9e6", "ads-route": "eec83a",  # a direction sign's words and route numbers (state: the game letters its own;
                                                   # a shade off sign-white and ads-yellow, so a face tells them apart)
}
CAVITY = .88
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})
MASKS = var.NAMED | {"post": (1, (1, 0b001)), "sign-sticker-a": (0, (0, 0b010)), "sign-sticker-b": (0, (0, 0b010)),
                     "district-red": (0, (0, 0b010)), "name-ink": (0, (1, 0b001)),
                     "ads-legend": (0, (0, 0b001)), "ads-route": (0, (0, 0b001))}

LOW = 2.1                  # a plate's lower edge over the footway
SIGN_Z = 2.4               # street_kit's plate centre: where sign-bracket's channel sits
POST_R, PLATE_T = .038, .012
PLATE_Y = POST_R + .012    # a plate's back face: clips span the gap to the post
FRONT = PLATE_Y + PLATE_T  # a plate's face

# Every legend string the script draws (the test checks each word against its allow-list): generic words, real place names and
# road numbers only.
TEXTS = ["GIVE", "WAY", "STOP", "Red route", "School", "ZONE", "Controlled", "zone", "Mon - Fri", "Mon - Sat", "7 am - 7 pm",
         "100 yds", "Except buses", "Central London", "Hammersmith", "Richmond", "A4", "A315", "A316", "Ealing", "Chiswick",
         "Kensington", "2", "6", "20", "P"]


# ---------------------------------------------------------------- single-stroke letters ---------------------------------------------

def ring_(cx, cz, rx, rz, n=8):
    return [(cx + rx * math.cos(k * math.tau / n + math.pi / 2), cz + rz * math.sin(k * math.tau / n + math.pi / 2)) for k in range(n)]


def arc_(cx, cz, rx, rz, a0, a1, n):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


def _flip(paths):   # a glyph turned half round (9 from 6)
    return [([(.56 - x, 1 - z) for x, z in pts], layer, closed) for pts, layer, closed in paths]


O, C = 0, 1   # path layers: a stroke on layer 1 crosses or meets strokes on layer 0, never one on its own layer
# char: (advance in cap heights, [(points (x right, z up; cap height 1, x-height .7), layer, closed)])
GLYPHS = {
    "A": (.72, [([(0, 0), (.36, 1), (.72, 0)], O, False), ([(.14, .38), (.58, .38)], C, False)]),
    "C": (.7, [(arc_(.38, .5, .38, .5, 50, 310, 7), O, False)]),
    "E": (.58, [([(.58, 1), (0, 1), (0, 0), (.58, 0)], O, False), ([(0, .52), (.5, .52)], C, False)]),
    "F": (.55, [([(.55, 1), (0, 1), (0, 0)], O, False), ([(0, .52), (.47, .52)], C, False)]),
    "G": (.74, [(arc_(.38, .5, .38, .5, 50, 320, 7), O, False), ([(.42, .42), (.71, .42), (.67, .18)], C, False)]),
    "H": (.66, [([(0, 0), (0, 1)], O, False), ([(.66, 0), (.66, 1)], O, False), ([(0, .52), (.66, .52)], C, False)]),
    "I": (0, [([(0, 0), (0, 1)], O, False)]),
    "K": (.6, [([(0, 0), (0, 1)], O, False), ([(.6, 1), (.04, .42), (.62, 0)], C, False)]),
    "L": (.52, [([(0, 1), (0, 0), (.52, 0)], O, False)]),
    "M": (.82, [([(0, 0), (0, 1), (.41, .3), (.82, 1), (.82, 0)], O, False)]),
    "N": (.66, [([(0, 0), (0, 1), (.66, 0), (.66, 1)], O, False)]),
    "O": (.8, [(ring_(.4, .5, .4, .5, 10), O, True)]),
    "P": (.58, [([(0, 0), (0, 1)], O, False), ([(0, 1), (.38, 1), (.58, .86), (.58, .66), (.38, .5), (0, .5)], C, False)]),
    "R": (.62, [([(0, 0), (0, 1)], O, False), ([(0, 1), (.38, 1), (.58, .86), (.58, .66), (.38, .5), (0, .5)], C, False),
                ([(.3, .5), (.62, 0)], O, False)]),
    "S": (.6, [([(.58, .84), (.44, 1), (.16, 1), (.02, .84), (.06, .64), (.52, .38), (.6, .18), (.46, 0), (.14, 0), (0, .14)], O, False)]),
    "T": (.7, [([(0, 1), (.7, 1)], O, False), ([(.35, 1), (.35, 0)], C, False)]),
    "V": (.7, [([(0, 1), (.35, 0), (.7, 1)], O, False)]),
    "W": (.96, [([(0, 1), (.22, 0), (.48, .72), (.74, 0), (.96, 1)], O, False)]),
    "Y": (.7, [([(0, 1), (.35, .48), (.7, 1)], O, False), ([(.35, .5), (.35, 0)], C, False)]),
    "Z": (.62, [([(0, 1), (.62, 1), (0, 0), (.62, 0)], O, False)]),
    "a": (.52, [(ring_(.25, .35, .25, .35), C, True), ([(.52, .7), (.52, 0)], O, False)]),
    "b": (.55, [([(0, 1), (0, 0)], O, False), (ring_(.29, .35, .26, .35), C, True)]),
    "c": (.5, [(arc_(.27, .35, .27, .35, 45, 315, 6), O, False)]),
    "d": (.55, [([(.55, 1), (.55, 0)], O, False), (ring_(.26, .35, .26, .35), C, True)]),
    "e": (.54, [(arc_(.27, .35, .27, .35, 0, 320, 7), O, False), ([(0, .35), (.54, .35)], C, False)]),
    "g": (.52, [(ring_(.25, .42, .25, .28), C, True), ([(.52, .7), (.52, -.12), (.4, -.28), (.12, -.28), (.02, -.18)], O, False)]),
    "h": (.52, [([(0, 1), (0, 0)], O, False), ([(0, .48), (.14, .66), (.32, .7), (.48, .62), (.52, .46), (.52, 0)], C, False)]),
    "i": (0, [([(0, .7), (0, 0)], O, False), ([(0, .86), (0, .98)], O, False)]),
    "k": (.5, [([(0, 1), (0, 0)], O, False), ([(.48, .7), (.04, .3), (.5, 0)], C, False)]),
    "l": (0, [([(0, 1), (0, 0)], O, False)]),
    "m": (.84, [([(0, .7), (0, 0)], O, False), ([(0, .48), (.12, .64), (.27, .7), (.4, .6), (.42, .45), (.42, 0)], C, False),
                ([(.42, .48), (.54, .64), (.69, .7), (.82, .6), (.84, .45), (.84, 0)], O, False)]),
    "n": (.52, [([(0, .7), (0, 0)], O, False), ([(0, .48), (.14, .66), (.32, .7), (.48, .62), (.52, .46), (.52, 0)], C, False)]),
    "o": (.56, [(ring_(.28, .35, .28, .35), O, True)]),
    "p": (.55, [([(0, .7), (0, -.3)], O, False), (ring_(.29, .35, .26, .35), C, True)]),
    "r": (.4, [([(0, .7), (0, 0)], O, False), ([(0, .46), (.12, .64), (.28, .7), (.4, .66)], C, False)]),
    "s": (.48, [([(.46, .6), (.34, .7), (.12, .7), (.02, .6), (.06, .44), (.42, .28), (.48, .13), (.36, 0), (.12, 0), (0, .1)], O, False)]),
    "t": (.38, [([(.13, .92), (.13, .1), (.22, 0), (.36, .02)], O, False), ([(0, .7), (.13, .7), (.36, .7)], C, False)]),
    "u": (.52, [([(0, .7), (0, .2), (.12, .02), (.3, 0), (.46, .1)], O, False), ([(.52, .7), (.52, .1), (.52, 0)], C, False)]),
    "w": (.72, [([(0, .7), (.16, 0), (.36, .5), (.56, 0), (.72, .7)], O, False)]),
    "x": (.5, [([(0, .7), (.5, 0)], O, False), ([(.5, .7), (.25, .35), (0, 0)], C, False)]),
    "y": (.54, [([(0, .7), (.28, .06)], O, False), ([(.54, .7), (.31, .06), (.18, -.3)], C, False)]),
    "z": (.48, [([(0, .7), (.48, .7), (0, 0), (.48, 0)], O, False)]),
    "0": (.56, [(ring_(.28, .5, .28, .5, 10), O, True)]),
    "1": (.32, [([(0, .78), (.3, 1), (.3, 0)], O, False)]),
    "2": (.56, [([(0, .76), (.12, .96), (.3, 1), (.48, .92), (.54, .74), (.44, .5), (0, 0), (.56, 0)], O, False)]),
    "3": (.56, [([(0, .84), (.16, 1), (.4, 1), (.54, .86), (.52, .66), (.28, .54), (.1, .54)], O, False),
                ([(.26, .54), (.5, .44), (.56, .24), (.44, .04), (.24, 0), (.02, .1)], C, False)]),
    "4": (.6, [([(.44, 0), (.44, 1)], O, False), ([(.44, 1), (0, .32), (.6, .32)], C, False)]),
    "5": (.56, [([(.54, 1), (.08, 1), (.03, .56), (.28, .62), (.48, .54), (.56, .32), (.48, .08), (.26, 0), (.02, .08)], O, False)]),
    "6": (.56, [([(.5, .92), (.32, 1), (.12, .92), (.03, .62), (.02, .3)], O, False), (ring_(.29, .3, .27, .3), C, True)]),
    "7": (.54, [([(0, 1), (.54, 1), (.18, 0)], O, False)]),
    "8": (.56, [(ring_(.28, .76, .23, .24), O, True), (ring_(.28, .27, .28, .27), C, True)]),
    "-": (.3, [([(0, .4), (.3, .4)], O, False)]),
    ".": (0, [([(0, 0), (0, .1)], O, False)]),
}
GLYPHS["9"] = (.56, _flip(GLYPHS["6"][1]))
STROKE, GAP, SPACE = .075, .2, .38   # half stroke, letter gap and word space, in cap heights


def strip(m, y, pts, w, colour, closed=False, facing=1):
    """street_kit.strip with the mitre capped at 1.7 w: the sharp turns of N, V and W stay inside their letter's box. Quads still
    meet on a shared edge (the offset is along the bisector), so they never overlap."""
    p = [Vector(q) for q in pts]
    n = len(p)

    def normal(a, b):
        d = (b - a).normalized()
        return Vector((-d.y, d.x))

    offsets = []
    for i in range(n):
        if closed or 0 < i < n - 1:
            n1, n2 = normal(p[i - 1], p[i]), normal(p[i], p[(i + 1) % n])
            bis = (n1 + n2).normalized()
            offsets.append(bis * w / max(.6, bis.dot(n1)))
        else:
            offsets.append(normal(p[0], p[1]) * w if i == 0 else normal(p[-2], p[-1]) * w)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        face(m, y, [p[i] + offsets[i], p[j] + offsets[j], p[j] - offsets[j], p[i] - offsets[i]], colour, facing)


def width(s):
    """The legend's width in cap heights."""
    w = 0
    for ch in s:
        w += SPACE if ch == " " else GLYPHS[ch][0] + GAP
    return w - GAP


def text(m, y, s, u, v, cap, colour, align="left"):
    """A legend on a face toward +Y at y (its strokes on y and y + LAYER), read from in front: u is the reader's right (Blender -X),
    v up; (u, v) the start of its baseline (align "centre": its middle, "right": its end)."""
    u -= {"left": 0, "centre": .5, "right": 1}[align] * width(s) * cap
    x = 0
    for ch in s:
        if ch == " ":
            x += SPACE
            continue
        adv, paths = GLYPHS[ch]
        for pts, layer, closed in paths:
            strip(m, y + layer * LAYER, [(-(u + (x + px) * cap), v + pz * cap) for px, pz in pts], STROKE * cap, colour, closed)
        x += adv + GAP


def bars(m, y, s, u, v, cap, colour, align="left"):
    """A far LOD's legend: one bar per word, x-height tall."""
    u -= {"left": 0, "centre": .5, "right": 1}[align] * width(s) * cap
    for word in s.split(" "):
        w = width(word) * cap
        rect(m, y, u, v, u + w, v + .7 * cap, colour)
        u += w + SPACE * cap


# ---------------------------------------------------------------- face helpers (viewer coordinates: u right, v up) ------------------

def uv(points):
    return [(-u, v) for u, v in points]


def poly(m, y, points, colour):
    face(m, y, uv(points), colour)


def rect(m, y, u0, v0, u1, v1, colour):
    poly(m, y, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], colour)


def stroke(m, y, points, w, colour, closed=False):
    strip(m, y, uv(points), w, colour, closed)


def ngon(cu, cv, r, n, phase=0.):
    return [(cu + r * math.cos(phase + k * math.tau / n), cv + r * math.sin(phase + k * math.tau / n)) for k in range(n)]


def ring(m, y, cu, cv, r0, r1, n, colour, phase=0.):
    """An annulus between r0 < r1 (one quad a side)."""
    a, b = ngon(cu, cv, r1, n, phase), ngon(cu, cv, r0, n, phase)
    for k in range(n):
        poly(m, y, [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], colour)


def arrow(m, y, path, w, head, colour):
    """A stroke through path ending in a head (length head, width 1.8 head) along its last segment; the shaft stops at the head's base."""
    p = [Vector(q) for q in path]
    d = (p[-1] - p[-2]).normalized()
    n = Vector((-d.y, d.x))
    base = p[-1] - d * head
    stroke(m, y, [tuple(q) for q in p[:-1]] + [tuple(base)], w, colour)
    poly(m, y, [tuple(base + n * head * .9), tuple(p[-1]), tuple(base - n * head * .9)], colour)


def bicycle(m, y, cu, cv, s, colour):
    """A pedal cycle (side view, facing the reader's right), s m wheelbase: two tyre rings, then one frame stroke over them."""
    r = .32 * s
    for hu in (-.5 * s, .5 * s):
        ring(m, y, cu + hu, cv, r * .72, r, 10, colour)
    crank, seat, head = Vector((cu, cv)), Vector((cu - .14 * s, cv + .5 * s)), Vector((cu + .3 * s, cv + .52 * s))
    rear, front = Vector((cu - .5 * s, cv)), Vector((cu + .5 * s, cv))
    ends = [rear + (crank - rear).normalized() * r * .86, front + (head - front).normalized() * r * .86]   # on the tyres: touching
    stroke(m, y + LAYER, [tuple(v) for v in (ends[0], crank, seat, head, ends[1])], .045 * s, colour)
    stroke(m, y, [(seat[0] - .14 * s, seat[1] + .1 * s), (seat[0] + .08 * s, seat[1] + .1 * s)], .04 * s, colour)   # saddle
    stroke(m, y, [(head[0] - .04 * s, head[1] + .14 * s), (head[0] + .1 * s, head[1] + .14 * s)], .04 * s, colour)   # handlebar


def person(m, y, cu, cv, h, colour, stride=1.):
    """A walking figure h tall, its feet at v: legs and torso one stroke, the head and arms on the next layer."""
    w = .07 * h
    hip, neck = (cu, cv + .5 * h), (cu + .03 * h, cv + .82 * h)
    stroke(m, y, [(cu - .22 * h * stride, cv + w), hip, (cu + .2 * h * stride, cv + w)], w, colour)
    stroke(m, y + LAYER, [(cu, cv + .4 * h), neck], w * 1.1, colour)   # from inside the legs, so it touches them
    poly(m, y, ngon(neck[0] + .02 * h, cv + .93 * h, .075 * h, 8), colour)
    stroke(m, y, [(cu - .18 * h * stride, cv + .55 * h), (neck[0], cv + .76 * h), (cu + .2 * h * stride, cv + .58 * h)], w * .8, colour)


def bus(m, y, cu, cv, s, body, window):
    """A bus (side view) s m long: the body, then a window band and two wheels in the background colour."""
    rect(m, y, cu - s / 2, cv, cu + s / 2, cv + .55 * s, body)
    rect(m, y + LAYER, cu - .42 * s, cv + .3 * s, cu + .36 * s, cv + .46 * s, window)
    for wu in (-.28 * s, .3 * s):
        poly(m, y + LAYER, ngon(cu + wu, cv + .02 * s, .09 * s, 8), window)


# ---------------------------------------------------------------- plates and posts --------------------------------------------------

def plate(m, points, front, back="post-grey", clips=True, y0=PLATE_Y):
    """A sign plate: points (u, v) extruded from y0 (its back) to y0 + PLATE_T (its face, +Y); two clips from the post to its back."""
    y1 = y0 + PLATE_T
    pts = uv(points)
    face(m, y1, pts, front, 1)
    face(m, y0, pts, back, -1)
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        quad(m, [(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], ((ax + bx) / 2 - cx, 0, (az + bz) / 2 - cz), back)
    if clips:
        lo, hi = min(p[1] for p in pts), max(p[1] for p in pts)
        mid, dz = (lo + hi) / 2, min(.16, (hi - lo) / 2 - .06)
        for z in ((mid - dz, mid + dz) if dz > .03 else (mid,)):
            m.box(0, (y0 + PLATE_T / 2) / 2, z - .02, .05, y0 + PLATE_T / 2, .04, "post-grey")
    return y1


def post(m, top, seed=0):
    """The sign's painted post (state slot 1: hidden on a bracket) and its sticker (state slot 0)."""
    # Ribbed ground socket, reflective sleeve and capped post.
    turned(m, [(0,.057),(.048,.057),(.056,.048),(.105,.048),(.124,POST_R),
               (.87,POST_R),(.951,POST_R),(.99,POST_R),(top,POST_R),(top+.012,POST_R*.6)],
           ["post-cavity","post-grey","post","post-cavity","post","sign-white","sign-red","post","post"], 6)
    k = (3, 5, 6, 7)[seed % 4]   # a back flat, never the +Y flat behind the plate's clips
    z = 1.3 + .07 * (seed % 5)
    on_flat(m, POST_R, 6, k, z, z + .1 + .02 * (seed % 3), -.012, .011, ("sign-sticker-a", "sign-sticker-b")[seed % 2])


def rect_pts(w, h, v0):
    return [(-w / 2, v0), (w / 2, v0), (w / 2, v0 + h), (-w / 2, v0 + h)]


def tri_pts(side, v0, up=True):
    h = side * math.sqrt(3) / 2
    return [(-side / 2, v0), (side / 2, v0), (0, v0 + h)] if up else [(-side / 2, v0 + h), (0, v0), (side / 2, v0 + h)]


def shrink(points, k):
    cu, cv = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
    return [(cu + (u - cu) * k, cv + (v - cv) * k) for u, v in points]


# ---------------------------------------------------------------- TSRGD signs (row 26) -----------------------------------------------

def roundel(m, ground, ring_colour=None, v=LOW + .3, r=.3, seed=0):
    """A 600 mm disc sign on its post: the plate (ground colour), a red ring when given; returns (face y, centre v)."""
    y = plate(m, ngon(0, v, r, 20), ground)
    if ring_colour:
        ring(m, y + LAYER, 0, v, .75 * r, r, 20, ring_colour)
    post(m, v + r - .05, seed)
    return y, v


def bar(m, y, v):
    """The prohibition's red diagonal, from the reader's top left, over the ring and the symbol."""
    stroke(m, y + 2 * LAYER, [(-.2, v + .2), (.2, v - .2)], .03, "sign-red")


def no_turn(m, side, seed):
    """612 (side 1: no right turn) and 613 (side -1): a black bent arrow on white, the red bar over it."""
    y, v = roundel(m, "sign-white", "sign-red", seed=seed)
    arrow(m, y + LAYER, [(-.06 * side, v - .15), (-.06 * side, v + .04), (.16 * side, v + .04)], .028, .075, "sign-black")
    bar(m, y, v)


def no_u_turn(m):
    """614: a black U-turn arrow on white, the red bar."""
    y, v = roundel(m, "sign-white", "sign-red", seed=2)
    path = [(.07, v - .15), (.07, v + .04)] + [(.07 * math.cos(a), v + .04 + .08 * math.sin(a)) for a in (math.pi / 4, math.pi / 2, 3 * math.pi / 4)] + \
        [(-.07, v + .04), (-.07, v - .13)]
    arrow(m, y + LAYER, path, .026, .07, "sign-black")
    bar(m, y, v)


def blue_arrow(m, path, seed):
    """606 / 609 / 610: a white arrow on a blue disc."""
    y, v = roundel(m, "sign-blue", seed=seed)
    arrow(m, y + LAYER, [(u, v + dv) for u, dv in path], .035, .1, "sign-white")


def give_way(m):
    """602: an inverted red triangle (750 mm), a white field, GIVE WAY in black."""
    pts = tri_pts(.75, LOW, up=False)
    y = plate(m, pts, "sign-red")
    poly(m, y + LAYER, shrink(pts, .72), "sign-white")
    top = LOW + .75 * math.sqrt(3) / 2
    text(m, y + 2 * LAYER, "GIVE", 0, top - .19, .075, "sign-black", "centre")
    text(m, y + 2 * LAYER, "WAY", 0, top - .3, .075, "sign-black", "centre")
    post(m, top - .05, 1)


def stop(m):
    """601.1: a red octagon (750 mm), a white border, STOP in white."""
    v = LOW + .375
    rad = .375 / math.cos(math.pi / 8)
    y = plate(m, ngon(0, v, rad, 8, math.pi / 8), "sign-red")
    poly(m, y + LAYER, ngon(0, v, rad * .95, 8, math.pi / 8), "sign-white")
    poly(m, y + 2 * LAYER, ngon(0, v, rad * .9, 8, math.pi / 8), "sign-red")
    text(m, y + 3 * LAYER, "STOP", 0, v - .07, .14, "sign-white", "centre")
    post(m, v + .3, 3)


def warning(m, base, seed):
    """A warning triangle (750 mm, point up) from base: the red plate and its white field; returns (face y, centroid v)."""
    pts = tri_pts(.75, base)
    y = plate(m, pts, "sign-red")
    poly(m, y + LAYER, shrink(pts, .66), "sign-white")
    post(m, base + .6, seed)
    return y, base + .75 * math.sqrt(3) / 6


def school(m):
    """545 with its 546 plate: two children on a warning triangle over a white SCHOOL plate."""
    plate(m, rect_pts(.45, .18, LOW), "sign-white")
    text(m, FRONT + LAYER, "School", 0, LOW + .05, .09, "sign-black", "centre")
    y, v = warning(m, LOW + .21, 4)
    person(m, y + 2 * LAYER, .06, v - .1, .2, "sign-black", 1.2)
    person(m, y + 2 * LAYER, -.07, v - .1, .16, "sign-black", 1.1)


def hump(m):
    """557.1: a road hump on a warning triangle."""
    y, v = warning(m, LOW, 5)
    rect(m, y + 2 * LAYER, -.15, v - .09, .15, v - .055, "sign-black")
    poly(m, y + 3 * LAYER, [(-.1, v - .06)] + [(-.1 * math.cos(a), v - .06 + .09 * math.sin(a)) for a in (.5, 1.1, 1.6, 2.1, 2.65)]
         + [(.1, v - .06)], "sign-black")


def no_motor(m):
    """619: a car over a motorcycle, black, in the red ring."""
    y, v = roundel(m, "sign-white", "sign-red", seed=6)
    yy = y + LAYER
    poly(m, yy, [(-.16, v + .05), (.16, v + .05), (.16, v + .1), (.09, v + .1), (.05, v + .16), (-.08, v + .16), (-.12, v + .1),
                 (-.16, v + .1)], "sign-black")
    for wu in (-.09, .09):
        poly(m, yy + LAYER, ngon(wu, v + .05, .035, 8), "sign-black")
    for wu in (-.09, .09):
        poly(m, yy, ngon(wu, v - .12, .04, 8), "sign-black")
    stroke(m, yy + LAYER, [(-.09, v - .12), (-.02, v - .06), (.06, v - .06), (.09, v - .12)], .02, "sign-black")
    stroke(m, yy, [(.03, v - .05), (.045, v - .02), (.08, v - .02)], .015, "sign-black")


def no_cycling(m):
    """951: a black pedal cycle in the red ring."""
    y, v = roundel(m, "sign-white", "sign-red", seed=7)
    bicycle(m, y + LAYER, 0, v - .06, .26, "sign-black")


def shared_route(m):
    """956: a white cycle over an adult and a child on a blue disc."""
    y, v = roundel(m, "sign-blue", seed=8)
    bicycle(m, y + LAYER, 0, v + .06, .22, "sign-white")
    person(m, y + LAYER, -.06, v - .2, .17, "sign-white")
    person(m, y + LAYER, .08, v - .2, .12, "sign-white", .8)


def segregated(m):
    """957: the disc split by a white upright, a cycle on the reader's left, pedestrians on the right."""
    y, v = roundel(m, "sign-blue", seed=9)
    rect(m, y + LAYER, -.012, v - .29, .012, v + .29, "sign-white")
    bicycle(m, y + LAYER, -.15, v - .03, .14, "sign-white")
    person(m, y + LAYER, .1, v - .1, .17, "sign-white")
    person(m, y + LAYER, .19, v - .1, .12, "sign-white", .8)


def lane_sign(m, kind, seed):
    """958 (bus lane ahead), 959 (with-flow bus lane), 959.1 (with-flow cycle lane): a blue upright plate, the lane line, an arrow in
    each lane and the lane's symbol in the nearside (reader's left) lane."""
    w, h = .6, .78
    v0 = LOW
    y = plate(m, rect_pts(w, h, v0), "sign-blue")
    yy = y + LAYER
    line_lo = v0 + (.4 if kind == "ahead" else .05)
    rect(m, yy, -.02, line_lo, .02, v0 + h - .05, "sign-white")
    for lu in (-.15, .15):
        arrow(m, yy, [(lu, v0 + .06), (lu, v0 + .34)], .025, .08, "sign-white")
    if kind == "cycle":
        bicycle(m, yy, -.15, v0 + .5, .16, "sign-white")
    else:
        bus(m, yy, -.15, v0 + .45, .22, "sign-white", "sign-blue")
    post(m, v0 + h - .05, seed)


def red_route(m):
    """A red route clearway plate: a red band with its words over the 642 roundel (no stopping: a red cross in a red ring on blue)."""
    w, h = .6, .78
    y = plate(m, rect_pts(w, h, LOW), "sign-white")
    rect(m, y + LAYER, -w / 2 + .03, LOW + h - .2, w / 2 - .03, LOW + h - .03, "sign-red")
    text(m, y + 2 * LAYER, "Red route", 0, LOW + h - .15, .08, "sign-white", "centre")
    v = LOW + .27
    poly(m, y + LAYER, ngon(0, v, .2, 16), "sign-blue")
    ring(m, y + 2 * LAYER, 0, v, .15, .2, 16, "sign-red")
    stroke(m, y + 3 * LAYER, [(-.13, v + .13), (.13, v - .13)], .022, "sign-red")
    stroke(m, y + 4 * LAYER, [(-.13, v - .13), (0, v), (.13, v + .13)], .022, "sign-red")
    post(m, LOW + h - .05, 10)


def zone_20(m):
    """674: the 20 roundel over ZONE on a white plate."""
    w, h = .6, .82
    y = plate(m, rect_pts(w, h, LOW), "sign-white")
    v = LOW + .52
    ring(m, y + LAYER, 0, v, .17, .23, 20, "sign-red")
    text(m, y + LAYER, "20", 0, v - .085, .17, "sign-black", "centre")
    text(m, y + LAYER, "ZONE", 0, LOW + .08, .11, "sign-black", "centre")
    post(m, LOW + h - .05, 11)


def cpz(m):
    """A controlled zone entry plate: a parking square, the words and the days in black on white (generic, no borough)."""
    w, h = .7, .86
    y = plate(m, rect_pts(w, h, LOW), "sign-white")
    rect(m, y + LAYER, -.09, LOW + h - .22, .09, LOW + h - .04, "sign-blue")
    text(m, y + 2 * LAYER, "P", 0, LOW + h - .19, .12, "sign-white", "centre")
    text(m, y + LAYER, "Controlled", 0, LOW + .42, .085, "sign-black", "centre")
    text(m, y + LAYER, "zone", 0, LOW + .29, .085, "sign-black", "centre")
    text(m, y + LAYER, "Mon - Fri", 0, LOW + .1, .07, "sign-black", "centre")
    post(m, LOW + h - .05, 12)


def sub_plate(m, lines, w, h):
    """A supplementary plate for a column (no post): its lower edge at 2.1 m, so a sign stacked on it rises by its height + 25 mm."""
    plate(m, rect_pts(w, h, LOW), "sign-white")
    cap = .07 if len(lines) > 1 else .08
    assert max(width(s) for s in lines) * cap + .05 < w, (lines, "wider than its plate")
    for k, s in enumerate(lines):
        text(m, FRONT + LAYER, s, 0, LOW + h / 2 - cap / 2 + (len(lines) / 2 - k - .5) * cap * 1.6, cap, "sign-black", "centre")


def bracket(m):
    """A clamp for a sign on a lamp column or a signal pole (up to 160 mm): two bands round the column and an upright channel in front
    of it the sign's plate bolts to, about SIGN_Z; all painted."""
    for z in (SIGN_Z - .18, SIGN_Z + .14):
        turned(m, [(z, .085), (z + .04, .085)], "paint", 12)
    m.box(0, .095, SIGN_Z - .24, .05, .03, .48, "paint", .006)


# ---------------------------------------------------------------- advance direction signs (row 25) -----------------------------------

def ads(m, lod, w, h, ground, rows, legend="sign-white", diagram=None):
    """An advance direction sign on two posts: the panel (its lower edge 2.45 m) with a white border, rows of (arrow path, words,
    route number) laid out from the top, or a junction diagram. Far LOD: the words as bars."""
    v0 = 2.45
    px = w / 2 - .3
    for x in (-px, px):
        turned(m, [(0, .065), (.04, .057), (v0 + h - .08, .057), (v0 + h - .07, .03)],
               ["post-grey-cavity", "post-grey", "post-grey"], 4 if lod else 6, x, phase=0)
    m.box(0, .065, v0, w, .04, h, "post-grey")   # the panel: its back 4 mm into the posts (their flats at .049)
    y = .085
    rect(m, y + LAYER, -w / 2, v0, w / 2, v0 + h, "sign-white")
    rect(m, y + 2 * LAYER, -w / 2 + .04, v0 + .04, w / 2 - .04, v0 + h - .04, ground)
    yy = y + 3 * LAYER
    write = bars if lod else text
    if diagram:
        diagram(m, yy, v0, lod)
    for k, (path, words, route) in enumerate(rows):
        base = v0 + h - .24 - k * .34
        u0 = -w / 2 + .14
        if path:
            arrow(m, yy, [(u0 + .1 + du, base + .06 + dv) for du, dv in path], .03, .09, legend)
            u0 += .3
        assert base - .04 > v0 + .04, (words, "row below the panel")
        end = w / 2 - .12 - (width(route) * .12 + .1 if route else 0)
        assert not words or u0 + width(words) * .12 < end, (words, "runs into its route number or off the panel")
        if words:
            write(m, yy, words, u0, base, .12, legend if lod else "ads-legend")
        if route:
            write(m, yy, route, w / 2 - .12, base, .12, "ads-yellow" if lod else "ads-route", "right")


UP, LEFT, RIGHT = [(0, -.08), (0, .14)], [(.1, -.08), (.1, .04), (-.1, .04)], [(-.1, -.08), (-.1, .04), (.1, .04)]


def ads_map(m, lod):
    """The map type (local roads: black on white): a junction diagram, a place at each arm."""
    def diagram(m, y, v0, lod):
        c = v0 + .7
        stroke(m, y, [(0, v0 + .12), (0, c - .07)], .045, "sign-black")
        arrow(m, y, [(-.07, c), (-.55, c)], .045, .12, "sign-black")
        arrow(m, y, [(.07, c), (.55, c)], .045, .12, "sign-black")
        poly(m, y, [(-.07, c - .07), (.07, c - .07), (.07, c + .07), (-.07, c + .07)], "sign-black")
        arrow(m, y, [(0, c + .07), (0, c + .42)], .045, .12, "sign-black")
        write = bars if lod else text
        write(m, y, "Ealing", 0, c + .5, .12, "sign-black", "centre")
        write(m, y, "Chiswick", -.78, c + .16, .12, "sign-black", "centre")
        write(m, y, "Kensington", .78, c + .16, .12, "sign-black", "centre")
    ads(m, lod, 2.6, 1.5, "sign-white", [], diagram=diagram)


# ---------------------------------------------------------------- street-name plates (row 25) ----------------------------------------

def stand_in(m, y, u0, v, n, seed):
    """Word-shaped stems (no letters): the name stand-in, slot 1."""
    u = u0
    for k in range(n):
        tall = (k * 7 + seed) % 5 == 0
        rect(m, y, u, v, u + .016, v + (.075 if tall else .05), "name-ink")
        u += .028 + (.03 if (k * 3 + seed) % 6 == 5 else 0)
    return u


def name_plate(m, kind):
    """The London plate: a black frame, a white field, the name stand-in and the red district code at its end."""
    w, h, t = (.92, .22, .035) if kind == "cast" else (.9, .2, .02)
    zc = .72 if kind == "posts" else 2.25
    y0 = .028 if kind == "posts" else 0     # a wall plate is on the wall (y = 0); a posted one just in front of its posts
    m.box(0, y0 + t / 2, zc - h / 2, w, t, h, "sign-black", .02 if kind == "cast" else 0)
    y = y0 + t + LAYER
    rect(m, y, -w / 2 + .03, zc - h / 2 + .03, w / 2 - .03, zc + h / 2 - .03, "plate-white")
    end = stand_in(m, y + LAYER, -w / 2 + .07, zc - .035, 16, 3 if kind == "cast" else 1)
    rect(m, y + LAYER, end + .03, zc - .035, end + .15, zc + .04, "district-red")
    if kind == "cast":   # fixing bosses at the ends
        for u in (-w / 2 + .025, w / 2 - .025):
            poly(m, y + LAYER, ngon(u, zc, .012, 6), "sign-black")
    if kind == "posts":
        for x in (-.38, .38):
            turned(m, [(0, .035), (zc + h / 2 - .02, .03), (zc + h / 2, .02)], "fp-post", 8, x)


# ---------------------------------------------------------------- cycle finger posts (row 25) ----------------------------------------

FINGER_Z = (2.42, 2.6, 2.78)
FINGER_ANGLE = (0, math.pi, math.pi / 2)


def finger(m, z0, angle, lod):
    """A finger along +X turned to angle: a blue blade with a pointed tip, both faces a white cycle and a word bar."""
    start = len(m.verts)
    L, H, t = .68, .15, .02
    outline = [(-.02, z0), (L - .07, z0), (L, z0 + H / 2), (L - .07, z0 + H), (-.02, z0 + H)]
    for side in (1, -1):
        face(m, side * t / 2, outline, "sign-blue", side)
    for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]):
        quad(m, [(ax, -t / 2, az), (bx, -t / 2, bz), (bx, t / 2, bz), (ax, t / 2, az)], ((ax + bx) / 2 - .3, 0, (az + bz) / 2 - z0 - H / 2),
             "sign-blue")
    if not lod:
        for side in (1, -1):
            y = side * (t / 2 + LAYER)
            for wx in (.42, .56):
                face(m, y, [(wx + .028 * math.cos(k * math.tau / 6), z0 + .055 + .028 * math.sin(k * math.tau / 6)) for k in range(6)],
                     "sign-white", side)
            frame = [(.42, z0 + .055), (.48, z0 + .055), (.47, z0 + .1), (.53, z0 + .1), (.56, z0 + .055)]   # over the wheels
            strip(m, y + side * LAYER, frame, .006, "sign-white", facing=side)
            face(m, y, [(.06, z0 + .06), (.34, z0 + .06), (.34, z0 + .09), (.06, z0 + .09)], "sign-white", side)
    c, s = math.cos(angle), math.sin(angle)
    m.verts[start:] = [(x * c - y * s, x * s + y * c, z) for x, y, z in m.verts[start:]]


def finger_post(m, lod, count):
    if lod:
        turned(m, [(0, .055), (3.0, .05), (3.06, .012)], "fp-post", 4)
    else:
        turned(m, [(0, .055), (.03, .055), (.04, .045), (2.98, .045), (3.0, .05), (3.03, .03), (3.06, .012)], "fp-post", 8)
    for k in range(count):
        finger(m, FINGER_Z[k], FINGER_ANGLE[k], lod)


# ---------------------------------------------------------------- build --------------------------------------------------------------

def no_lod(fn):
    return lambda m, lod: fn(m)


ADS_STACK = [(UP, "Central London", "A4"), (LEFT, "Hammersmith", "A315"), (RIGHT, "Richmond", "A316")]
ADS_SMALL = [(None, "Hammersmith", "2"), (None, "Central London", "6")]
SMALL_SIGN = (400, None)
ASSETS = [   # name, builder(m, lod), (LOD0, LOD1 budget), mount
    ("ads-sign", lambda m, lod: ads(m, lod, 2.4, 1.24, "ads-green", ADS_STACK), (700, 250), "ground"),
    ("ads-sign-map", ads_map, (700, 250), "ground"),
    ("ads-sign-small", lambda m, lod: ads(m, lod, 1.9, 1.15, "ads-green", [(None, "", "A4")] + ADS_SMALL), (700, 250), "ground"),
    ("street-name-plate", no_lod(lambda m: name_plate(m, "wall")), (150, None), "wall"),
    ("street-name-plate-posts", no_lod(lambda m: name_plate(m, "posts")), (150, None), "ground"),
    ("street-name-plate-cast", no_lod(lambda m: name_plate(m, "cast")), (150, None), "wall"),
    ("cycle-finger-post-1", lambda m, lod: finger_post(m, lod, 1), (300, 120), "ground"),
    ("cycle-finger-post-2", lambda m, lod: finger_post(m, lod, 2), (300, 120), "ground"),
    ("cycle-finger-post-3", lambda m, lod: finger_post(m, lod, 3), (300, 120), "ground"),
    ("sign-give-way", no_lod(give_way), SMALL_SIGN, "ground"),
    ("sign-stop", no_lod(stop), SMALL_SIGN, "ground"),
    ("sign-no-right-turn", no_lod(lambda m: no_turn(m, 1, 0)), SMALL_SIGN, "ground"),
    ("sign-no-left-turn", no_lod(lambda m: no_turn(m, -1, 1)), SMALL_SIGN, "ground"),
    ("sign-no-u-turn", no_lod(no_u_turn), SMALL_SIGN, "ground"),
    ("sign-turn-left-ahead", no_lod(lambda m: blue_arrow(m, [(.07, -.17), (.07, .03), (-.18, .03)], 2)), SMALL_SIGN, "ground"),
    ("sign-turn-right-ahead", no_lod(lambda m: blue_arrow(m, [(-.07, -.17), (-.07, .03), (.18, .03)], 3)), SMALL_SIGN, "ground"),
    ("sign-ahead-only", no_lod(lambda m: blue_arrow(m, [(0, -.19), (0, .19)], 4)), SMALL_SIGN, "ground"),
    ("sign-keep-left", no_lod(lambda m: blue_arrow(m, [(.13, .13), (-.14, -.14)], 5)), SMALL_SIGN, "ground"),
    ("sign-bus-lane-ahead", no_lod(lambda m: lane_sign(m, "ahead", 6)), SMALL_SIGN, "ground"),
    ("sign-bus-lane", no_lod(lambda m: lane_sign(m, "bus", 7)), SMALL_SIGN, "ground"),
    ("sign-cycle-lane", no_lod(lambda m: lane_sign(m, "cycle", 8)), SMALL_SIGN, "ground"),
    ("sign-cycle-track", no_lod(segregated), SMALL_SIGN, "ground"),
    ("sign-shared-route", no_lod(shared_route), SMALL_SIGN, "ground"),
    ("sign-red-route", no_lod(red_route), SMALL_SIGN, "ground"),
    ("sign-school", no_lod(school), SMALL_SIGN, "ground"),
    ("sign-hump", no_lod(hump), SMALL_SIGN, "ground"),
    ("sign-zone-20", no_lod(zone_20), SMALL_SIGN, "ground"),
    ("sign-no-motor-vehicles", no_lod(no_motor), SMALL_SIGN, "ground"),
    ("sign-no-cycling", no_lod(no_cycling), SMALL_SIGN, "ground"),
    ("sign-cpz", no_lod(cpz), SMALL_SIGN, "ground"),
    ("sign-plate-time", no_lod(lambda m: sub_plate(m, ["Mon - Sat", "7 am - 7 pm"], .55, .25)), SMALL_SIGN, "column"),
    ("sign-plate-distance", no_lod(lambda m: sub_plate(m, ["100 yds"], .45, .15)), SMALL_SIGN, "column"),
    ("sign-plate-text", no_lod(lambda m: sub_plate(m, ["Except buses"], .7, .15)), SMALL_SIGN, "column"),
    ("sign-bracket", no_lod(bracket), SMALL_SIGN, "column"),
]


def main():
    build_all(ASSETS, masks=MASKS, sheen="London Glazing")


if __name__ == "__main__":
    main()
