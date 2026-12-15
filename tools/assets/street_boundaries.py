"""WP-B boundaries (furniture plan 1.4, section 3.5): 2 m modular fence, hedge and wall sections, wall piers.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_boundaries.py
(or: python tools/assets/build_assets.py street_boundaries)

Writes game/assets/models/street/<id>.glb and <id>-lod1.glb (docs/art/street-furniture-names.md, rows 29-30), on the kit and the
conventions of street_barriers.py. **Sections** run along X from -1 to +1 m, their front (+Y) toward the road, the pivot at the middle
on the ground. Every rail, board, coping and mesh runs the full 2 m and stops flush at +-1 m, where the next section's starts, with the
same cross-section at both ends, so sections tile with no seam or overlap (test_street_boundaries.py checks it). Posts, piers and
standards stand at x 0 (2 m pitch along a run), never at the ends, so nothing doubles at a joint; a run ends on `rail-end`, a pier or
nothing, and the dressing (WP-E) cuts it there. The one exception is `wall-pier`, a point piece set at plot boundaries.
Painted faces (palette families): fence slot 1 the timber stain (close-board), slot 2 the metal finish (palisade, chain link,
weldmesh, bow-top); wall slot 1 the brick or render, slot 2 the railing; hedges are foliage (fixed) with a shaggy state.
Dimensions from BS 1722 (fences), London terrace practice (215 mm one-brick walls, piers, copings, railings on dwarf walls) and
Historic England's guidance on boundary walls; sources in content/street-barriers/SOURCES.md.
"""
import math
import random
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import street_barriers as sb  # noqa: E402  (the kit, its helpers and run())
from street_barriers import LAYER, along_x, along_y, placed  # noqa: E402

sb.urban.COLORS.update({k: tuple(sb.urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in {
    "tile": "7a4a3c",                                                   # creasing tiles under a brick-on-edge coping
    "privet-top": "5f7c26", "privet-side": "3d5719", "privet-under": "263b10",     # the bible's two foliage tones, darker: clipped
    "laurel-top": "74913a", "laurel-side": "466625", "laurel-under": "2c4515",     # privet is dark and matt, laurel brighter, glossy
}.items()})
sb.urban.COLORS.update({k + "-cavity": tuple(c * sb.CAVITY for c in sb.urban.COLORS[k]) for k in ("tile", "portland", "york")})


# ---------------------------------------------------------------- fences ----------------------------------------------------------------

def post(m, x, y, h, w=.1, d=.1, colour="paint1", z0=0.):
    """A square post with a weathered (pyramid) top."""
    m.rectangular(x, y, [(z0, w, d), (h, w, d), (h + .04, w * .35, d * .35)], colour)


def closeboard(m, kind):
    """A close-board fence: feather-edge boards (a zigzag face) on arris rails, a gravel board, a capping rail and a counter batten,
    the post behind at x 0. 'timber' 1.8 m on a timber post; '1200' 1.2 m; 'concrete' a slotted concrete post and gravel board;
    'trellis' 1.5 m of boards under 0.3 m of square trellis. Timber painted slot 1 (the stain); concrete fixed."""
    lod = m.lod
    top = {"1200": 1.2, "trellis": 1.5}.get(kind, 1.8)
    z0 = .155   # the boards stand on the gravel board and stop under the capping rail: their end faces at +-1 m never overlap
    step = .05 if not lod else .25
    zig = [(1 - k * step, .005 if k % 2 == 0 else .02) for k in range(round(2 / step) + 1)]   # +1 to -1: front, both ends at .005
    if lod:
        zig = [(1, .02), (-1, .02)]
    outline = [(-1, -.01), (1, -.01)] + zig
    m.profile([[(x, y, z) for x, y in outline] for z in (z0, top - .006)], "paint1")
    concrete = kind == "concrete"
    board = "concrete" if concrete else "paint1"
    m.box(0, .004, .002, 2, .036, z0 - .002, board)                                          # gravel board (y -.014 .. .022)
    m.box(0, .005, top - .006, 2, .042, .03, "paint1")                                       # capping rail
    if not lod:
        m.box(0, .025, top - .06, 2, .016, .045, "paint1")                                   # counter batten, into the board peaks
    if concrete:
        post(m, 0, 0, top + .06, .1, .11, "concrete")                                        # boards slide into its slots
    else:
        post(m, 0, -.056, top + .05, .1, .104, "paint1")                                     # y -.108 .. -.004, into the boards
        for z in ((.3, top - .3) if top < 1.5 else (.3, (top + .3) / 2, top - .3)):
            m.box(0, -.0413, z, 2, .0615, .07, "paint1")                                     # arris rails, 0.5 mm behind the boards
    if kind == "trellis":
        lz0, lz1 = top + .024, top + .32
        if not lod:
            for k in range(16):
                m.box(-.9375 + k * .125, 0, lz0 - .01, .02, .02, lz1 - lz0 + .01, "paint1")
        for z in ((lz0 + .1, lz0 + .2) if not lod else ()):
            m.box(0, .0105, z, 2, .02, .02, "paint1")
        m.box(0, .004, lz1, 2, .042, .03, "paint1")                                           # trellis cap
        if lod:
            m.box(0, 0, lz0 - .01, .04, .02, lz1 - lz0 + .02, "paint1")


def palisade(m):
    """A steel palisade fence, 2.4 m: W-section pales with triple-pointed heads on two angle rails, the post (an RSJ) behind at x 0.
    Painted slot 2 (galvanised or green)."""
    lod = m.lod
    n = 15 if not lod else 8
    for k in range(n):
        x = -1 + (k + .5) * 2 / n
        w = .0325 if not lod else .06
        head = [(x + w, 2.3), (x + w * .8, 2.4), (x + w * .4, 2.33), (x, 2.42), (x - w * .4, 2.33), (x - w * .8, 2.4), (x - w, 2.3)] \
            if not lod else [(x + w, 2.3), (x, 2.42), (x - w, 2.3)]
        along_y(m, [(x - w, .05), (x + w, .05)] + head, -.012, 0, "paint2")
    for z in (.3, 2.0):
        m.box(0, -.035, z, 2, .05, .05, "paint2")                                             # angle rails (y -.06 .. -.01)
    post(m, 0, -.088, 2.38, .1, .06, "paint2")                                                 # y -.118 .. -.058


def chainlink(m, barbed):
    """A chain-link fence, 1.8 m: a round post at x 0, a top rail and a tension wire, the diamond mesh as two crossing sets of
    diagonal wires (one each side of the plane, so none overlap). 'barbed': a cranked arm and three barbed strands, leaning in (-Y),
    away from the footway. Painted slot 2 (galvanised or green)."""
    lod = m.lod
    m.lathe(0, 0, [(0, .03), (1.86, .03), (1.875, .036), (1.9, .012)], "paint2", 8 if not lod else 6)
    m.beam((-1, 0, 1.8), (1, 0, 1.8), .019, "paint2", 6 if not lod else 4)
    m.beam((-1, 0, .06), (1, 0, .06), .004, "paint2", 4)
    lo, hi, edge = .06, 1.8, .995
    pitch = .15 if not lod else .8
    for sign, dy in ((1, .002), (-1, -.002)):
        c = -edge + lo - 2 * edge
        while c < hi + edge:
            # the wire z = sign * x + c, clipped to the panel
            ends = []
            for x in (-edge, edge):
                z = sign * x + c
                if lo <= z <= hi:
                    ends.append((x, z))
            for z in (lo, hi):
                x = (z - c) * sign
                if -edge <= x <= edge:
                    ends.append((x, z))
            ends = sorted(set((round(x, 6), round(z, 6)) for x, z in ends))
            if len(ends) >= 2 and math.dist(ends[0], ends[-1]) > .05:
                (x0, z0), (x1, z1) = ends[0], ends[-1]
                m.beam((x0, dy, z0), (x1, dy, z1), .0028, "paint2", 4)
            c += pitch
    if barbed:
        m.beam((0, 0, 1.86), (0, -.32, 2.18), .018, "paint2", 4)                              # the cranked arm
        for t in (.25, .6, .95):
            y, z = -.32 * t, 1.86 + .32 * t
            m.beam((-1, y, z), (1, y, z), .003, "paint2", 4)


def weldmesh(m, height):
    """A welded-mesh (twin-wire) panel fence: vertical wires at 100 mm between pairs of horizontal wires at 200 mm, a square post at
    x 0. Painted slot 2 (green, black or galvanised)."""
    lod = m.lod
    post(m, 0, 0, height + .03, .06, .06, "paint2")
    nv = 20 if not lod else 5
    for k in range(nv):
        x = -1 + (k + .5) * 2 / nv
        m.beam((x, 0, .05), (x, 0, height), .003, "paint2", 4)
    levels = [.05 + (height - .05) * k / round((height - .05) / .2) for k in range(round((height - .05) / .2) + 1)]
    if lod:
        levels = [levels[0], levels[len(levels) // 2], levels[-1]]
    for z in levels:
        for dy in ((-.0045, .0045) if not lod else (0,)):
            m.beam((-1, dy, z), (1, dy, z), .003 if not lod else .004, "paint2", 4)


def bowtop(m):
    """A bow-top park railing, 1.2 m: round bars at 125 mm, each bent over into a bow that comes down two bars on (the bows
    overlapping), top and bottom flat rails, a post at x 0. Painted slot 2 (green or black)."""
    lod = m.lod
    post(m, 0, 0, 1.18, .05, .05, "paint2")
    for z in (.1, .86):
        m.box(0, 0, z, 2, .012, .035, "paint2")
    pitch, r, leg = .125, .0625, 1.02
    xs = [-1 + pitch / 2 + k * pitch for k in range(16)]
    pairs = [(i, i + 2) for i in range(16) if i % 4 in (0, 1)]
    if lod:
        pairs = [(i, i + 2) for i in range(0, 16, 4)]
    for i, j in pairs:
        x0, x1 = xs[i], xs[j]
        cx = (x0 + x1) / 2
        arc = [(cx - (r * 2) * math.cos(a), 0, leg + r * 1.2 * math.sin(a)) for a in ((k * math.pi / 6 for k in range(1, 6)) if not lod else (math.pi / 2,))]
        sb.tube(m, [(x0, 0, .05), (x0, 0, leg)] + arc + [(x1, 0, leg), (x1, 0, .05)], .008, 4, "paint2")


# ---------------------------------------------------------------- hedges ----------------------------------------------------------------

HEDGES = {   # species: (height, half depth, facet jitter m, colours, lumps when shaggy)
    "privet": (1.2, .3, .035, ("privet-top", "privet-side", "privet-under"), 12),
    "laurel": (1.5, .4, .07, ("laurel-top", "laurel-side", "laurel-under"), 9),
}


def hedge(m, species):
    """A clipped front-garden hedge, 2 m: a faceted box, battered in toward a rounded top; jittered facets between the ends (which
    keep the plain outline, so sections tile). Sky-facing facets the light green, sides the mid, under the dark (art bible section
    3). State slot 0: trimmed sharp (state 0) or shaggy (state 1: tufts breaking the outline)."""
    h, d, j, cols, tufts = HEDGES[species]
    lod = m.lod
    rng = random.Random(species)
    base = [(-d * .9, 0), (d * .9, 0), (d * .97, h * .18), (d, h * .45), (d * .98, h * .72), (d * .88, h * .9), (d * .55, h * .99),
            (0, h), (-d * .55, h * .99), (-d * .88, h * .9), (-d * .98, h * .72), (-d, h * .45), (-d * .97, h * .18)]
    if lod:
        base = [(-d * .9, 0), (d * .9, 0), (d, h * .5), (d * .7, h), (-d * .7, h), (-d, h * .5)]
    xs = [-1 + k * (.2 if not lod else 1) for k in range(11 if not lod else 3)]
    rings = []
    for x in xs:
        if abs(x) > .999 or lod:
            rings.append((x, base))
        else:
            rings.append((x, [(y + rng.uniform(-j, j) * (y != 0 and z > 0), z + (rng.uniform(-j, j) if z > 0 else 0))
                              for y, z in base]))

    def colour(g, e):
        (x0, p0), (x1, p1) = rings[g], rings[g + 1]
        a, b = p0[e], p0[(e + 1) % len(p0)]
        nz = Vector((0, b[0] - a[0], b[1] - a[1])).cross(Vector((1, 0, 0))).normalized().z   # the edge's outward normal (y, z)
        return cols[0] if nz > .5 else cols[2] if nz < -.5 else cols[1]

    m.split = True
    along_x(m, rings, colour, caps=(cols[1], cols[1]))
    m.split = False
    if not lod:
        with m.shown(0, 0b010):
            for k in range(tufts):
                x = -.85 + 1.7 * (k + .5) / tufts + rng.uniform(-.05, .05)
                side = (-1, 1, 0)[k % 3]
                y, z = (side * d * .92, h * rng.uniform(.45, .85)) if side else (rng.uniform(-d * .4, d * .4), h * .98)
                sb.lump(m, (x, y, z), (.16, .13, .12), cols, 200 + k)


# ---------------------------------------------------------------- walls -----------------------------------------------------------------

T = .1075   # half a 215 mm one-brick wall
PLINTH = [(-T - .02, 0), (T + .02, 0), (T + .02, .2), (T, .225)]   # a brick plinth, its splayed top


def wall_section(m, outline, colours):
    """A wall's cross-section (y, z), anticlockwise from the plinth, swept from -1 to +1 m; colours one per outline edge."""
    along_x(m, [(-1, outline), (1, outline)], colours, caps=("paint1-cavity", "paint1"))


def dwarf_wall(m, coping, height):
    """A front-garden dwarf wall, one brick (215 mm), on a splayed plinth, 0.6 or 0.9 m to the top of its coping: 'brick' a
    brick-on-edge course over two creasing-tile courses; 'saddle' a stone saddleback coping with drips; 'flat' a flat stone coping
    with weathered arrises. Brick painted slot 1 (yellow stock, red, render), stone and tiles fixed."""
    lod = m.lod
    right, left = [(T + .02, 0), (T + .02, .2), (T, .225)], [(-T, .225), (-T - .02, .2), (-T - .02, 0)]
    if lod:
        right, left = [(T + .02, 0), (T, .225)], [(-T, .225), (-T - .02, 0)]
    if coping == "brick":
        hb = height - .13
        top = [(T, hb), (T + .022, hb), (T + .022, hb + .03), (T, hb + .03), (T, height), (-T, height), (-T, hb + .03),
               (-T - .022, hb + .03), (-T - .022, hb), (-T, hb)]
        tc = ["paint1", "tile-cavity", "tile", "tile", "paint1", "paint1", "paint1", "tile", "tile", "tile-cavity"]
    elif coping == "saddle":
        hc = height - .12
        top = [(T, hc), (T + .045, hc), (T + .045, hc + .05), (0, height), (-T - .045, hc + .05), (-T - .045, hc), (-T, hc)]
        tc = ["paint1", "york-cavity", "york", "york", "york", "york", "york-cavity"]
    else:
        hc = height - .07
        top = [(T, hc), (T + .04, hc), (T + .04, hc + .055), (T + .025, height), (-T - .025, height), (-T - .04, hc + .055),
               (-T - .04, hc), (-T, hc)]
        tc = ["paint1", "york-cavity", "york", "york", "york", "york", "york", "york-cavity"]
    outline = [left[-1], right[0]] + right[1:] + top + left[:-1]
    # edges: the bottom, the front plinth, the body and coping (tc), the back body and plinth
    colours = ["paint1-cavity"] + ["paint1"] * (len(right) - 1) + tc + ["paint1"] * len(left)
    assert len(colours) == len(outline), (len(colours), len(outline))
    wall_section(m, outline, colours)


def pier(m, ball):
    """A brick pier at a plot boundary or gate, 440 mm square, 1.05 m, on a plinth: a weathered stone cap; 'ball' a flat cap with a
    ball finial on a plinth. Brick painted slot 1 (palette family wall), stone fixed."""
    lod = m.lod
    if lod:   # a plain shaft and a pyramid cap
        m.rectangular(0, 0, [(0, .46, .46), (1.02, .46, .46)], "paint1")
        m.rectangular(0, 0, [(1.0, .52, .52), (1.16 if not ball else 1.08, .1, .1)], "york")
        if ball:
            verts, faces = sb.urban.ico(1)
            m.add([(v.x * .13, v.y * .13, 1.2 + v.z * .13) for v in verts], faces, "york")
        return
    m.rectangular(0, 0, [(0, .48, .48), (.2, .48, .48), (.225, .44, .44), (1.02, .44, .44)],
                  ["paint1-cavity"] + ["paint1"] * 12 + ["paint1"])
    if ball:
        m.rectangular(0, 0, [(1.0, .52, .52), (1.07, .52, .52), (1.08, .48, .48)], ["york-cavity"] + ["york"] * 8 + ["york"])
        m.rectangular(0, 0, [(1.07, .24, .24), (1.13, .2, .2)], "york")
        verts, faces = sb.urban.ico(2)
        m.add([(v.x * .13, v.y * .13, 1.245 + v.z * .13) for v in verts], faces, "york")
    else:
        m.rectangular(0, 0, [(1.0, .52, .52), (1.06, .52, .52), (1.16, .08, .08)], ["york-cavity"] + ["york"] * 8 + ["york"])


def railing_on_wall(m, finial):
    """A Victorian terrace front: a 0.45 m dwarf wall with a flat stone coping and a cast-iron railing leaded into it, bars at 125 mm
    to 1.35 m, top and bottom rails, a standard at x 0. Finials: 'spear', 'fleur' (a flat fleur-de-lis head) or 'plain' (the bars end
    in the top rail). Brick slot 1, railing slot 2 (palette family wall); one bar on state slot 1, shown in state 0 only (missing in
    state 1)."""
    lod = m.lod
    hc, height = .39, .45
    outline = [(-T - .02, 0), (T + .02, 0), (T + .02, .2), (T, .225), (T, hc), (T + .04, hc), (T + .04, hc + .045), (T + .025, height),
               (-T - .025, height), (-T - .04, hc + .045), (-T - .04, hc), (-T, hc), (-T, .225), (-T - .02, .2)]
    colours = ["paint1-cavity", "paint1", "paint1", "paint1", "york-cavity", "york", "york", "york", "york", "york", "york-cavity",
               "paint1", "paint1", "paint1"]
    wall_section(m, outline, colours)
    top = 1.25 if finial != "plain" else 1.3
    for z, hz in ((.55, .03), (top - .08, .03)):
        m.box(0, 0, z, 2, .014, hz, "paint2")
    if finial == "plain":
        m.box(0, 0, top, 2, .03, .03, "paint2")
    m.box(0, 0, .43, .035, .035, top + .07 - .43, "paint2")                                     # the standard at x 0
    pitch = .125 if not lod else .25
    xs = [-1 + pitch / 2 + k * pitch for k in range(round(2 / pitch))]
    for k, x in enumerate(xs):
        def bar():
            if lod:   # one square bar with a pointed top (a flat top under a plain rail)
                m.lathe(x, 0, [(.43, .0095), (top, .0095)] + ([(top + .09, .002)] if finial != "plain" else []), "paint2", 4)
                return
            m.lathe(x, 0, [(.43, .0095), (top + (.01 if finial == "plain" else 0), .0095)], "paint2", 6)
            if finial == "spear":
                m.rectangular(x, 0, [(top - .005, .03, .03), (top + .025, .03, .03), (top + .09, .004, .004)], "paint2")
            elif finial == "fleur":
                along_y(m, [(x - .008, top - .01), (x + .008, top - .01), (x + .036, top + .04), (x + .012, top + .03), (x, top + .1),
                            (x - .012, top + .03), (x - .036, top + .04)], -.005, .005, "paint2")
        if k == 5 and not lod:
            with m.shown(1, 0b001):
                bar()
        else:
            bar()


def brick_wall_tall(m):
    """A tall garden or yard wall, 2.1 m, one brick on a splayed plinth, a brick-on-edge coping on creasing tiles, a projecting pier
    at x 0 with its own coping. Brick painted slot 1 (palette family wall); graffiti on state slot 0 (shown in state 1)."""
    lod = m.lod
    h, hb = 2.1, 1.97
    outline = [(-T - .02, 0), (T + .02, 0), (T + .02, .3), (T, .325), (T, hb), (T + .022, hb), (T + .022, hb + .03), (T, hb + .03),
               (T, h), (-T, h), (-T, hb + .03), (-T - .022, hb + .03), (-T - .022, hb), (-T, hb), (-T, .325), (-T - .02, .3)]
    colours = ["paint1-cavity", "paint1", "paint1", "paint1", "tile-cavity", "tile", "tile", "paint1", "paint1", "paint1", "tile",
               "tile", "tile-cavity", "paint1", "paint1", "paint1"]
    wall_section(m, outline, colours)
    # the pier: 330 mm square, from 3 mm up (its foot never coplanar with the wall's), its own creasing and brick-on-edge
    m.rectangular(0, 0, [(.003, .37, .37), (.3, .37, .37), (.325, .33, .33), (h + .04, .33, .33)],
                  ["paint1-cavity"] + ["paint1"] * 12 + ["paint1"])
    m.rectangular(0, 0, [(h + .02, .374, .374), (h + .05, .374, .374)], ["tile-cavity"] + ["tile"] * 4 + ["tile"])
    m.rectangular(0, 0, [(h + .045, .33, .33), (h + .15, .33, .33)], "paint1")
    if not lod:
        with m.shown(0, 0b010):
            sb.scribble(m, (0, T, .45), (-1, 0, 0), (0, 0, 1), -.95, 0, .7, 5)


def stone_parapet(m, moulded):
    """A stone parapet (the Embankment, bridges), 1.0 m, 350 mm thick on a plinth: 'moulded' a rolled coping over a fillet; 'plain'
    a chamfered coping. Granite, fixed; ashlar joints at x 0 front and back."""
    lod = m.lod
    t = .175
    if moulded and not lod:
        top = [(t, .78), (t + .015, .8), (t + .04, .84), (t + .045, .9), (t + .03, .95), (t + .005, .985), (t - .02, 1.0), (-t + .02, 1.0),
               (-t - .005, .985), (-t - .03, .95), (-t - .045, .9), (-t - .04, .84), (-t - .015, .8), (-t, .78)]
    else:
        top = [(t, .82), (t + .03, .82), (t + .03, .93), (t, .96), (-t, .96), (-t - .03, .93), (-t - .03, .82), (-t, .82)]
        if moulded:
            top = [(t, .8), (t + .045, .88), (t + .03, .96), (-t + .02, 1.0), (-t - .03, .96), (-t - .045, .88), (-t, .8)]
    outline = [(-t - .045, 0), (t + .045, 0), (t + .045, .15), (t, .2)] + top + [(-t, .2), (-t - .045, .15)]
    n = len(outline)
    colours = ["granite-cavity", "granite", "granite"] + ["granite"] * (len(top) + 1) + ["granite", "granite"]
    colours[3 + 1] = "granite-cavity"       # the coping's soffit
    colours[3 + len(top) - 1] = "granite-cavity"
    along_x(m, [(-1, outline), (1, outline)], colours[:n], caps=("granite", "granite"))
    if not lod:
        for s in (1, -1):
            sb.front(m, s * (t + LAYER), [(-.004, .2), (.004, .2), (.004, .76), (-.004, .76)], "slot", s)


# ---------------------------------------------------------------- build ---------------------------------------------------------------

ASSETS = [   # id, builder, budget class, LOD1? (docs/art/street-furniture-names.md, rows 29-30)
    ("fence-closeboard", lambda m: closeboard(m, "timber"), "section", True),
    ("fence-closeboard-1200", lambda m: closeboard(m, "1200"), "section", True),
    ("fence-closeboard-concrete", lambda m: closeboard(m, "concrete"), "section", True),
    ("fence-closeboard-trellis", lambda m: closeboard(m, "trellis"), "section", True),
    ("fence-palisade", palisade, "section", True),
    ("fence-chainlink", lambda m: chainlink(m, False), "section", True),
    ("fence-chainlink-barbed", lambda m: chainlink(m, True), "section", True),
    ("fence-weldmesh", lambda m: weldmesh(m, 2.4), "section", True),
    ("fence-weldmesh-1800", lambda m: weldmesh(m, 1.8), "section", True),
    ("fence-bowtop", bowtop, "section", True),
    ("front-hedge-privet", lambda m: hedge(m, "privet"), "section", True),
    ("front-hedge-laurel", lambda m: hedge(m, "laurel"), "section", True),
    ("dwarf-wall-brick-600", lambda m: dwarf_wall(m, "brick", .6), "section", True),
    ("dwarf-wall-brick-900", lambda m: dwarf_wall(m, "brick", .9), "section", True),
    ("dwarf-wall-saddle-600", lambda m: dwarf_wall(m, "saddle", .6), "section", True),
    ("dwarf-wall-saddle-900", lambda m: dwarf_wall(m, "saddle", .9), "section", True),
    ("dwarf-wall-flat-600", lambda m: dwarf_wall(m, "flat", .6), "section", True),
    ("dwarf-wall-flat-900", lambda m: dwarf_wall(m, "flat", .9), "section", True),
    ("wall-pier", lambda m: pier(m, False), "section", True),
    ("wall-pier-ball", lambda m: pier(m, True), "section", True),
    ("railing-on-wall", lambda m: railing_on_wall(m, "spear"), "section", True),
    ("railing-on-wall-fleur", lambda m: railing_on_wall(m, "fleur"), "section", True),
    ("railing-on-wall-plain", lambda m: railing_on_wall(m, "plain"), "section", True),
    ("brick-wall-tall", brick_wall_tall, "section", True),
    ("stone-parapet", lambda m: stone_parapet(m, True), "section", True),
    ("stone-parapet-plain", lambda m: stone_parapet(m, False), "section", True),
]


if __name__ == "__main__":
    sb.run(ASSETS)
