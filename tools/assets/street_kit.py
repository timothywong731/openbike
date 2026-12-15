"""D P1 street kit (delivery plan section 4 D): Belisha beacon, bus stop flag and shelter, pillar box, cycle-hire dock, TSRGD signs.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_kit.py
(or: python tools/assets/build_assets.py street_kit, which also QA's them and renders their review sheets)

Writes game/assets/models/street/<name>.glb (and <name>-lod1.glb for the medium props). Original geometry, built to the art bible:
metres, Blender +Z up, the pivot at the footprint's centre on the ground, the front (+Y, glTF -Z) toward the road (a sign's face toward
its traffic); flat shaded; vertex colour `Finish` = the swatches below x the kit's contact occlusion (cavity under overhangs), alpha 1;
London Finish, London Glazing for glass, and one emissive material for the beacon's globe. Budgets: small props (beacon, flag, pillar
box, signs) <= 400 triangles and no LOD1; medium props (shelter, dock) <= 2500, LOD1 <= 40 % of it and <= 800.
No brand marks: the flag carries a generic bus pictogram (no roundel), the pillar box no logo or cypher, the dock and its bikes no
operator's name or livery. The signs follow the Traffic Signs Regulations and General Directions 2016 (Crown copyright, OGL v3):
diagram 670 (20 and 30 mph), 616 (no entry), 652 (one-way traffic), 955 (route for pedal cycles), 801 (parking); their letterforms are
drawn here, not taken from a font.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation as var  # noqa: E402  (paint masks: art bible section 3)
import urban  # noqa: E402  (KitMesh, the kit's materials and its GLB check)

OUT = urban.ROOT / "game/assets/models/street"
SMALL, MEDIUM = 400, {0: 2500, 1: 800}
SWATCHES = {   # art bible section 2 where it has the material; the rest sampled from the concepts named
    "iron": "1c1b20",          # cast iron (bible): beacon pole bands, flag pole, lamp
    "beacon-white": "e8e3d8",  # warm white bands
    "amber": "e9a03a",         # the beacon's globe (glows)
    "pillar-red": "b5231f",    # post-office red, a touch warm (Oxford Street's buses read #c62a24 sunlit)
    "pillar-black": "1c1b20",
    "slot": "0f0e12",
    "plate-white": "e6e1d6",
    "post-grey": "8c8786",     # galvanised posts and sign backs, warm mauve grey (bible: greys lean mauve)
    "sign-red": "c0262c", "sign-blue": "1f5aa8", "sign-white": "ece8de", "sign-black": "1d1c21",
    "frame-grey": "45444b",    # shelter and dock steel
    "glass": "a8c0c6",         # shelter glass (Glazing)
    "roof-red": "b23a2f",      # the Regent Street concept's shelter roof and seat
    "panel-cream": "e9dcc0",   # the shelter's blank map panel, lit
    "bike-grey": "9a9ca2",     # hire bikes: the street survey's grey frame and tan carrier, no operator's colour or livery
    "bike-tan": "c4ad84",
    "tyre": "232226", "metal": "a6a3a6", "screen": "2f4b58",
    "paint": "ffffff",         # painted faces (sign posts, the Westminster lamp), white x occlusion: tinted in game (_variation)
}
CAVITY = .88
GLOW = ("ffb347", .6)   # the globe's emission: Belisha beacons flash amber, so a little more than the lamps' .45
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})
urban.COLORS["glow"] = tuple(urban.linear(int(GLOW[0][i:i + 2], 16) / 255) for i in (0, 2, 4))
LIT = 2       # material index of the beacon globe (a third material: emission is a material constant)
LAYER = .0015  # decals step 1.5 mm off the face below: over qa_check's 1 mm z-fight plane distance, inside its 2 mm contact tolerance


def ring(r, sides, z, x=0., y=0., phase=.5):
    """A horizontal ring, anticlockwise from above; phase .5 puts a flat (not a corner) toward +-X and +-Y when sides % 4 == 0."""
    return [(x + r * math.cos((i + phase) * math.tau / sides), y + r * math.sin((i + phase) * math.tau / sides), z) for i in range(sides)]


def turned(m, levels, colours, sides, x=0., y=0., phase=.5, sheen=False):
    """A solid of revolution through levels [(z, r)]: one colour per band (or one for all), the caps their end band's."""
    if isinstance(colours, str):
        colours = [colours] * (len(levels) - 1)
    m.profile([ring(r, sides, z, x, y, phase) for z, r in levels],
              [colours[0]] + [c for c in colours for _ in range(sides)] + [colours[-1]], sheen)


def face(m, y, pts, colour, facing=1, sheen=False):
    """A flat polygon in the plane y through pts (x, z), facing +Y (facing 1) or -Y, whatever the points' winding."""
    pts = [tuple(p) for p in pts]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if (area > 0) == (facing > 0):   # anticlockwise in (x, z) faces -Y
        pts = pts[::-1]
    m.add([(x, y, z) for x, z in pts], [tuple(range(len(pts)))], colour, sheen)


def disc(m, y, cx, cz, r, sides, colour, facing=1, phase=0.):
    face(m, y, [(cx + r * math.cos((i + phase) * math.tau / sides), cz + r * math.sin((i + phase) * math.tau / sides)) for i in range(sides)],
         colour, facing)


def strip(m, y, pts, w, colour, closed=False, facing=1):
    """A stroke of half width w through pts (x, z) in the plane y, mitred, so its quads meet corner to corner and never overlap one
    another: no z-fighting inside a letter."""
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
            offsets.append(bis * w / max(.25, bis.dot(n1)))   # the exact mitre (glyph corners stay over 30 degrees)
        else:
            offsets.append(normal(p[0], p[1]) * w if i == 0 else normal(p[-2], p[-1]) * w)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        face(m, y, [p[i] + offsets[i], p[j] + offsets[j], p[j] - offsets[j], p[i] - offsets[i]], colour, facing)


def ellipse(cx, cz, rx, rz, sides, phase=0.):
    return [(cx + rx * math.cos((i + phase) * math.tau / sides), cz + rz * math.sin((i + phase) * math.tau / sides)) for i in range(sides)]


# ---------------------------------------------------------------- Belisha beacon (D4) ----------------------------------------------

def belisha_beacon(m):
    """A black-and-white banded pole (0.3 m bands on a black foot), a black collar and the amber globe, 2.78 m: the zebra's beacon."""
    bands = [(0, .052), (.30, .046)] + [(.30 + .30 * k, .046) for k in range(1, 8)]
    turned(m, bands, ["iron"] + ["beacon-white" if k % 2 == 0 else "iron" for k in range(7)], 8)
    turned(m, [(2.39, .046), (2.40, .060), (2.47, .060), (2.49, .040)], ["iron-cavity", "iron", "iron"], 8)   # from 1 cm inside the pole
    verts, faces = urban.ico(1)
    m.add([(v.x * .15, v.y * .15, 2.48 + .15 + v.z * .15) for v in verts], faces, "amber", sheen=LIT)
    # the globe's lowest vertex is 2.48: 1 cm into the collar


# ---------------------------------------------------------------- bus stop (D10) ---------------------------------------------------

def bus_pictogram(m, y, cx, cz, s, facing):
    """A generic double-deck bus side, s m long: a dark body, two window rows, two wheels (no roundel, no operator)."""
    face(m, y, [(cx - s / 2, cz - .22 * s), (cx + s / 2, cz - .22 * s), (cx + s / 2, cz + .30 * s), (cx - s / 2, cz + .30 * s)],
         "sign-red", facing)
    for row in (.17, .02):
        face(m, y + facing * LAYER, [(cx - .44 * s, cz + (row - .055) * s), (cx + .44 * s, cz + (row - .055) * s),
                                     (cx + .44 * s, cz + (row + .055) * s), (cx - .44 * s, cz + (row + .055) * s)], "plate-white", facing)
    for wx in (-.3, .3):
        disc(m, y + facing * LAYER, cx + wx * s, cz - .2 * s, .085 * s, 8, "sign-black", facing)


def bus_flag_plate(m):
    """The flag in the XZ plane (faces +-Y), then turned: a white plate, a red band, the bus pictogram, both faces."""
    w, h, t = .44, .56, .015
    m.box(0, 0, 0, w, 2 * t, h, "plate-white", .01)
    for facing in (1, -1):
        y = facing * (t + LAYER)
        face(m, y, [(-w / 2 + .015, h - .13), (w / 2 - .015, h - .13), (w / 2 - .015, h - .02), (-w / 2 + .015, h - .02)], "sign-red", facing)
        bus_pictogram(m, y, 0, .27, .28, facing)
        face(m, y, [(-.15, .06), (.15, .06), (.15, .1), (-.15, .1)], "sign-black", facing)   # a blank route bar, no lettering


def bus_stop_flag(m):
    """A 3.0 m pole, the flag on top sticking out over the kerb (its faces toward the buses either way), a timetable case behind."""
    turned(m, [(0, .05), (.06, .05), (.08, .036), (2.96, .036), (3.0, .02)], ["iron", "frame-grey", "frame-grey", "frame-grey"], 8)
    start = len(m.verts)
    bus_flag_plate(m)
    # turn the plate a quarter about z (its faces from +-Y to +-X, toward the buses) and hang it from the pole over the kerb side
    m.verts[start:] = [(-y, .25 + x, 2.34 + z) for x, y, z in m.verts[start:]]
    m.box(0, -.0575, 1.15, .36, .055, .58, "frame-grey", .01)       # the timetable case (3 mm into the pole), facing the footway
    m.box(0, -.0865, 1.19, .30, .002, .50, "panel-cream")


def bus_shelter(m, lod):
    """A 3.6 m open-fronted shelter (after the Regent Street concept): four posts, a red roof with a dark soffit, three glass panes at
    the back, a glass end and a blank lit panel at the other, a red perch seat against the back glass. Open to the road (+Y)."""
    px, py, bevel = 1.76, (-.62, .55), (.012 if not lod else 0)
    for x in (-px, px):
        for y in py:
            m.box(x, y, 0, .08, .08, 2.39, "frame-grey", bevel)          # 1 cm into the soffit
    # the roof, one block: a dark soffit band under the red
    m.rectangular(0, -.035, [(2.38, 3.84, 1.52), (2.42, 3.84, 1.52), (2.52, 3.84, 1.52)],
                  ["roof-red-cavity"] * 5 + ["roof-red"] * 5)
    mull = (-.59, .59) if not lod else ()
    edges = [-px + .04] + [e for x in mull for e in (x - .02, x + .02)] + [px - .04]
    for a, b in zip(edges[::2], edges[1::2]):
        m.box((a + b) / 2, -.62, .12, b - a, .02, 2.26, "glass", sheen=True)
    for x in mull:
        m.box(x, -.62, .12, .04, .05, 2.26, "frame-grey")
    m.box(px, -.035, .12, .02, 1.09, 2.26, "glass", sheen=True)      # the glass end, between the end posts
    m.box(-px, -.035, 0, .12, 1.09, 2.06, "frame-grey", bevel)        # the map panel between the end posts, its two lit faces
    if not lod:
        m.box(-px, -.10, .24, .14, .80, 1.74, "panel-cream")
    m.box(0, -.47, .48, 2.0, .28, .05, "roof-red", bevel)             # the perch seat, its back edge on the glass
    if not lod:
        for x in (-.8, .8):
            m.box(x, -.5, 0, .05, .05, .48, "frame-grey")


# ---------------------------------------------------------------- pillar box (D11) ---------------------------------------------------

def pillar_box(m):
    """A cylindrical pillar box, 1.63 m: black plinth, post-office red body, a cornice and a stepped domed cap; the posting slot under
    its hood and a blank collection plate face the footway (-Y). No logo, no cypher."""
    s = 12
    turned(m, [(0, .29), (.12, .29), (.12, .265), (1.38, .265), (1.38, .30), (1.45, .30), (1.47, .28), (1.53, .25), (1.58, .19),
               (1.615, .10), (1.63, .04)],
           ["pillar-black", "pillar-black", "pillar-red", "pillar-red", "pillar-red", "pillar-red", "pillar-red", "pillar-red", "pillar-red",
            "pillar-red"], s, phase=.5)
    a = .265 * math.cos(math.pi / s)   # the body's apothem: a flat faces -Y (phase .5)
    m.box(0, -(a + .015), 1.225, .30, .07, .05, "pillar-red", .008)   # the hood
    m.box(0, -(a + .006), 1.165, .26, .052, .045, "slot")             # the slot below it, 1.5 cm back
    m.box(0, -a, .93, .12, .012, .10, "plate-white")                  # the collection plate, proud of the flat


# ---------------------------------------------------------------- cycle-hire dock (D12) ----------------------------------------------

def wheel(m, x, y, z, r, lod):
    """A wheel in the YZ plane: a tyre ring (an annulus prism), three spokes through the hub; LOD1 a solid disc."""
    sides, t = (10, .04) if not lod else (6, .05)
    pts = [(math.cos(i * math.tau / sides), math.sin(i * math.tau / sides)) for i in range(sides)]
    if lod:
        m.profile([[(x + dx, y + r * c, z + r * s_) for c, s_ in pts] for dx in (-t / 2, t / 2)], "tyre")
        return
    inner = r - .04
    for i in range(sides):
        (c0, s0), (c1, s1) = pts[i], pts[(i + 1) % sides]
        rim = lambda rr, dx: [(x + dx, y + rr * c0, z + rr * s0), (x + dx, y + rr * c1, z + rr * s1)]   # noqa: E731
        o0, o1, i0, i1 = rim(r, -t / 2), rim(r, t / 2), rim(inner, -t / 2), rim(inner, t / 2)
        radial = (0, c0 + c1, s0 + s1)
        quad(m, [o0[0], o0[1], o1[1], o1[0]], radial, "tyre")
        quad(m, [i0[0], i0[1], i1[1], i1[0]], tuple(-v for v in radial), "tyre")
        quad(m, [o0[0], o0[1], i0[1], i0[0]], (-1, 0, 0), "tyre")
        quad(m, [o1[0], o1[1], i1[1], i1[0]], (1, 0, 0), "tyre")
    for k in range(3):
        a = k * math.pi / 3 + .3
        m.beam((x, y + (inner + .01) * math.cos(a), z + (inner + .01) * math.sin(a)),
               (x, y - (inner + .01) * math.cos(a), z - (inner + .01) * math.sin(a)), .006 + .002 * k, "metal", 4)


def hire_bike(m, x, lod):
    """A step-through hire bike along Y, its front wheel at +Y in the dock: grey frame, a tan front carrier, no livery."""
    r = .33
    front, rear = (x, .45, r), (x, -.62, r)
    head, seat = (x, .28, .86), (x, -.28, .80)
    wheel(m, *front, r, lod)
    wheel(m, *rear, r, lod)
    # tubes meet a little apart (never at one point: two end caps there would coincide)
    tubes = [(rear, (x, -.13, .30)), ((x, -.11, .31), head), ((x, .285, .85), front)] + \
        ([((x, -.61, .34), (x, -.275, .78)), ((x, -.12, .31), seat)] if not lod else [])
    for a, b in tubes:
        m.beam(a, b, .022, "bike-grey", 4)
    m.beam(seat, (x, -.31, .93), .016, "metal", 4)
    m.box(x, -.33, .93, .07, .22, .05, "tyre", .015 if not lod else 0)   # saddle
    m.beam((x, .275, .87), (x, .24, 1.04), .018, "metal", 4)
    m.beam((x - .28, .22, 1.04), (x + .28, .22, 1.04), .015, "tyre", 4)  # handlebar
    if not lod:
        m.box(x, .45, .80, .30, .26, .14, "bike-tan", .02)             # the front carrier over the wheel, braced to the head tube
        m.beam((x, .29, .865), (x, .38, .84), .012, "metal", 4)


def cycle_hire_dock(m, lod):
    """One 6 m module: a terminal at -X, six docking posts on a rail along the kerb side (+Y), four of them holding a bike."""
    bevel = .02 if not lod else 0
    m.box(.3, .78, 0, 5.4, .30, .05, "frame-grey", bevel)                # the base rail
    m.box(-2.65, .70, .002, .52, .34, 1.73, "frame-grey", bevel)         # the terminal (its foot 2 mm up: not coplanar with the rail's)
    m.box(-2.65, .52, 1.10, .36, .03, .42, "screen", sheen=True)
    for k in range(6):
        x = -1.6 + k * .76
        m.box(x, .80, .04, .13, .22, .75, "frame-grey", bevel)           # 1 cm into the rail
        if k in (0, 1, 3, 4):
            hire_bike(m, x, lod)
    # bikes reach -Y from the posts: the module spans y -0.95 .. 0.95 about its pivot


# ---------------------------------------------------------------- TSRGD signs (D15) ------------------------------------------------

SIGN_Z = 2.40          # the plate's centre: its lower edge 2.1 m over the footway (TSM chapter 4: 2.1 m headroom over a footway)
POST_R, PLATE_T = .038, .012
PLATE_Y = POST_R + .012  # the plate's back face: clips span the gap to the post


def quad(m, verts, outward, colour, sheen=False):
    """A quad facing outward (a vector): flipped when its winding would face in."""
    a, b, c = (Vector(v) for v in verts[:3])
    if (b - a).cross(c - a).dot(Vector(outward)) < 0:
        verts = verts[::-1]
    m.add(verts, [(0, 1, 2, 3)], colour, sheen)


def plate(m, pts, front, back="post-grey", z=SIGN_Z):
    """A sign plate: the outline pts (x, z about the plate's centre) extruded from PLATE_Y (back) to PLATE_Y + PLATE_T (its face, +Y)."""
    y0, y1 = PLATE_Y, PLATE_Y + PLATE_T
    pts = [(x, z + v) for x, v in pts]
    face(m, y1, pts, front, 1)
    face(m, y0, pts, back, -1)
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        quad(m, [(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], ((ax + bx) / 2 - cx, 0, (az + bz) / 2 - cz), back)
    for dz in (-.16, .16):   # two clips from inside the post to halfway into the plate
        m.box(0, (PLATE_Y + PLATE_T / 2) / 2, z + dz - .02, .05, PLATE_Y + PLATE_T / 2, .04, "post-grey")
    return y1


def sign_post(m, top):
    """The post: painted (the sign palette, 1.4; galvanised by default)."""
    turned(m, [(0, POST_R + .006), (.04, POST_R + .006), (.05, POST_R), (top, POST_R), (top + .012, POST_R * .6)],
           ["paint-cavity", "paint", "paint", "paint"], 8)


def annulus(m, y, cx, cz, r0, r1, sides, colour):
    """A ring between radii r0 < r1 in the plane y, facing +Y: one quad a side, no two overlapping."""
    for i in range(sides):
        a0, a1 = i * math.tau / sides, (i + 1) * math.tau / sides
        face(m, y, [(cx + r1 * math.cos(a0), cz + r1 * math.sin(a0)), (cx + r1 * math.cos(a1), cz + r1 * math.sin(a1)),
                    (cx + r0 * math.cos(a1), cz + r0 * math.sin(a1)), (cx + r0 * math.cos(a0), cz + r0 * math.sin(a0))], colour)


# Original single-stroke figures on a unit box (x -0.5..0.5, z -1..1), drawn for these plates (no font): one open or closed path each,
# so a stroke never lies over another stroke of the same layer. TSRGD's figures are taller than wide (diagram 670).
# (path, closed, layer): the 3's lower bowl starts under its upper one, so it lies one layer further out.
GLYPHS = {
    "0": [([(.5 * math.cos(a * math.pi / 5), .5 + .5 * math.sin(a * math.pi / 5)) for a in range(6)]
           + [(.5 * math.cos(a * math.pi / 5), -.5 + .5 * math.sin(a * math.pi / 5)) for a in range(5, 11)], True, 0)],   # a stadium: two half rounds (their radius well over the stroke's) and straight sides
    "2": [([(-.46, .52), (-.32, .86), (0, 1), (.32, .86), (.46, .52), (.36, .16), (-.5, -1), (.5, -1)], False, 0)],
    "3": [([(-.46, .72), (-.2, .98), (.2, .98), (.44, .74), (.44, .4), (.2, .1), (-.12, .06)], False, 0),
          ([(-.04, .06), (.3, -.02), (.48, -.36), (.46, -.72), (.2, -.98), (-.2, -.98), (-.48, -.72)], False, 1)],
    "P": [([(-.5, -1), (-.5, 1), (.18, 1), (.46, .82), (.5, .44), (.44, .1), (.16, -.08), (None, -.08)], False, 0)],
}


def glyph(m, y, ch, cx, cz, h, w, colour):
    """A figure on a face toward +Y, read from in front: the reader's right is -X, so the unit box's x runs along -X from cx."""
    for pts, closed, layer in GLYPHS[ch]:
        # None: the stem's right edge (x -0.5 + the stroke's half width), where the P's bowl closes on it without overlapping
        pts = [(cx - (x if x is not None else -.5 + 2 * w / h) * h / 2, cz + z * h / 2) for x, z in pts]
        strip(m, y + layer * LAYER, pts, w, colour, closed)


def roundel(m, figures):
    """Diagram 670 (maximum speed): a 600 mm white disc in a red ring (75 mm), black figures."""
    y = plate(m, ellipse(0, 0, .3, .3, 20), "sign-white")
    annulus(m, y + LAYER, 0, SIGN_Z, .225, .3, 20, "sign-red")
    for k, ch in enumerate(figures):
        glyph(m, y + LAYER, ch, -(k - (len(figures) - 1) / 2) * .16, SIGN_Z, .22, .019, "sign-black")   # left to right as read
    sign_post(m, SIGN_Z + .25)


def no_entry(m):
    """Diagram 616: a 600 mm red disc with a white bar."""
    y = plate(m, ellipse(0, 0, .3, .3, 20), "sign-red")
    face(m, y + LAYER, [(-.21, SIGN_Z - .055), (.21, SIGN_Z - .055), (.21, SIGN_Z + .055), (-.21, SIGN_Z + .055)], "sign-white")
    sign_post(m, SIGN_Z + .25)


def one_way(m):
    """Diagram 652: a blue 450 x 600 plate (portrait here: the arrow points along the street, up), a white arrow; mounted with its arrow
    toward the one-way street (placement turns it)."""
    y = plate(m, [(-.225, -.3), (.225, -.3), (.225, .3), (-.225, .3)], "sign-blue")
    z = SIGN_Z
    face(m, y + LAYER, [(-.045, z - .22), (.045, z - .22), (.045, z + .06), (.12, z + .06), (0, z + .22), (-.12, z + .06),
                        (-.045, z + .06)], "sign-white")
    sign_post(m, SIGN_Z + .25)


def cycle_route(m):
    """Diagram 955 (route for pedal cycles only): a blue 600 mm disc, a white bicycle (wheels on one layer, frame on the next)."""
    y = plate(m, ellipse(0, 0, .3, .3, 20), "sign-blue") + LAYER
    z, r0, r1 = SIGN_Z - .02, .062, .082
    rear, front, crank, seat, head = (-.13, z - .03), (.13, z - .03), (0, z - .03), (-.05, z + .09), (.07, z + .12)
    for hub in (rear, front):
        annulus(m, y, *hub, r0, r1, 12, "sign-white")
    w, joint, tyre = .012, .03, r1 + .002

    def stroke(a, b, cut_a, cut_b):   # one layer, so each stroke stops short of the strokes and tyres it meets
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        strip(m, y, [a + d * cut_a, b - d * cut_b], w, "sign-white")

    stroke(crank, seat, joint, joint)
    stroke(seat, rear, joint, tyre)
    stroke(crank, head, joint, joint)
    stroke(seat, head, joint, joint)
    stroke(head, front, joint, tyre)
    strip(m, y, [(-.09, z + .125), (-.02, z + .125)], w, "sign-white")      # saddle
    strip(m, y, [(.05, z + .16), (.1, z + .16)], w, "sign-white")           # handlebar
    sign_post(m, SIGN_Z + .25)


def parking(m):
    """Diagram 801: a blue 600 mm square, a white P."""
    y = plate(m, [(-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3)], "sign-blue")
    glyph(m, y + LAYER, "P", 0, SIGN_Z, .4, .034, "sign-white")
    sign_post(m, SIGN_Z + .25)


# ---------------------------------------------------------------- Westminster lamp column (D3) ------------------------------------

def westminster_lamp(m, lod):
    """A Westminster-pattern cast-iron column, 5.6 m: a fluted base with mouldings, a tapering shaft, the ladder bar with ball ends
    under a square tapered lantern (glass in Glazing) and its cap and finial. After Baker Street's columns (Historic England list
    entries for Westminster's cast-iron lamp standards; Geograph look-only)."""
    sides = 12 if not lod else 8
    base = [(0, .20), (.10, .20), (.13, .17), (.62, .15), (.66, .17), (.72, .12), (.80, .09)] if not lod else \
        [(0, .20), (.13, .17), (.72, .12), (.80, .09)]
    turned(m, base, ["paint-cavity"] + ["paint"] * (len(base) - 2), sides)
    if not lod:   # flutes on the base: ribs half proud of it
        for k in range(6):
            a = k * math.tau / 6
            m.beam((.168 * math.cos(a), .168 * math.sin(a), .16), (.150 * math.cos(a), .150 * math.sin(a), .6), .012, "paint", 4)
    turned(m, [(.78, .075), (4.30, .052), (4.34, .07), (4.40, .07), (4.44, .05)], "paint", sides if not lod else 6)
    m.beam((-.32, 0, 4.36), (.32, 0, 4.36), .016, "paint", 6 if not lod else 4)   # the ladder bar
    if not lod:
        for x in (-.32, .32):
            verts, faces = urban.ico(1)
            m.add([(x + v.x * .032, v.y * .032, 4.36 + v.z * .032) for v in verts], faces, "paint")
    # the square lantern, its faces to the road and along it; each piece starts 1 cm inside the one below
    turned(m, [(4.43, .05), (4.56, .12), (4.62, .12)], "paint", 4)
    turned(m, [(4.61, .11), (5.14, .19)], "glass", 4, sheen=True)                # the glass, wider at the top
    turned(m, [(5.13, .23), (5.20, .23), (5.36, .10), (5.42, .05)], "paint", 4)
    turned(m, [(5.41, .03), (5.50, .045), (5.60, .008)], "paint", 4 if lod else 6)
    if not lod:   # the lantern's corner bars over the glass
        for k in range(4):
            a = (k + .5) * math.tau / 4
            m.beam((.11 * math.cos(a), .11 * math.sin(a), 4.62), (.19 * math.cos(a), .19 * math.sin(a), 5.14), .012, "paint", 4)


# ---------------------------------------------------------------- build ---------------------------------------------------------------

ASSETS = [   # name, builder, LOD1 builder or None, budget
    ("belisha-beacon", belisha_beacon, None, SMALL),
    ("bus-stop-flag", bus_stop_flag, None, SMALL),
    ("bus-shelter", lambda m: bus_shelter(m, 0), lambda m: bus_shelter(m, 1), MEDIUM),
    ("pillar-box", pillar_box, None, SMALL),
    ("cycle-hire-dock", lambda m: cycle_hire_dock(m, 0), lambda m: cycle_hire_dock(m, 1), MEDIUM),
    ("sign-20-mph", lambda m: roundel(m, "20"), None, SMALL),
    ("sign-30-mph", lambda m: roundel(m, "30"), None, SMALL),
    ("sign-no-entry", no_entry, None, SMALL),
    ("sign-one-way", one_way, None, SMALL),
    ("sign-cycle-route", cycle_route, None, SMALL),
    ("sign-parking", parking, None, SMALL),
    ("westminster-lamp", lambda m: westminster_lamp(m, 0), lambda m: westminster_lamp(m, 1), MEDIUM),
]


def glow_material():
    material = urban.make_material("Beacon Glow", .33, 0)
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*urban.COLORS["glow"], 1)
    bsdf.inputs["Emission Strength"].default_value = GLOW[1]
    return material


def build(name, builder, budget, glow):
    m = urban.KitMesh()
    builder(m)
    lit = any(s == LIT for _, s in m.finishes)
    ob = m.finish(name, budget)   # KitMesh.finish indexes materials by int(sheen): Finish 0, Glazing 1 (added for any sheen), the glow 2
    var.by_name(ob.data, [c for c, _ in m.finishes])   # Mask (UV2) on the painted posts and the Westminster lamp
    if lit:
        ob.data.materials.append(glow)
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    glow = glow_material()
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, near, far, budget) in enumerate(ASSETS):
        tris = {}
        for lod, builder in enumerate((near, far) if far else (near,)):
            ob = build(name + ("-lod1" if lod else ""), builder, budget[lod] if isinstance(budget, dict) else budget, glow)
            bpy.context.scene.collection.objects.link(ob)
            for other in bpy.context.scene.objects:
                other.select_set(other == ob)
            path = OUT / f"{ob.name}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                                      export_vertex_color="NAME", export_vertex_color_name="Finish")
            urban.inspect_glb(path, ob)
            tris[lod] = len(ob.data.loop_triangles)
            ob.location = (i * 2.5, lod * 3.0, 0)
        assert len(tris) == 1 or tris[1] <= .4 * tris[0], (name, tris)


if __name__ == "__main__":
    main()
