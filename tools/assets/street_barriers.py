"""WP-B street barriers (furniture plan 1.4, sections 3.4 and 3.6): pedestrian guard rail, Heras fencing, jersey barriers, anti-ram
and planter blocks, HVM, rising and heritage bollards, car-park lift gates, a cycle chicane, a refuge island, orcas and wands.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_barriers.py
(or: python tools/assets/build_assets.py street_barriers, which also QA's them and renders their review sheets)

Writes game/assets/models/street/<id>.glb (and <id>-lod1.glb where docs/art/street-furniture-names.md says so). Original geometry to
the art bible: metres, Blender +Z up, the pivot at the footprint's centre on the ground, the front (+Y, glTF -Z) toward the road;
linear pieces run along X with their ends at +-half their length (a 2 m guard-rail section at +-1 m, its post at 0, so sections tile
into 2 m post pitch and a run ends on a `guard-rail-end`). Flat shaded; vertex colour `Finish` = swatch x contact occlusion (x cavity
under overhangs), alpha 1; London Finish only. Every mesh carries the Mask UV map (art bible section 3, `_variation`): painted faces
are white x occlusion in paint slot 1-3 and tinted per instance from street-palettes.json; optional faces (stickers, graffiti, a
banner, the plant fill, a raised bollard, a lift-gate arm) carry their state slot. The slot meanings are in the names doc.
Dimensions from published practice (DMRB/TfL guard rail, BS 1722 fencing, CPNI HVM, Heras panel and New Jersey barrier standards);
no brand marks, operator names or lettering anywhere. Sources: content/street-barriers/SOURCES.md.

street_boundaries.py (fences, hedges and walls) builds on the kit below.
"""
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation  # noqa: E402
import urban  # noqa: E402  (KitMesh, the kit's materials, its colours and paint slots, its GLB check, the keep-left bollard)

OUT = urban.ROOT / "game/assets/models/street"
# Art bible section 5 (and the plan's section 3 table): (LOD0, LOD1) triangles per class.
BUDGET = {"flush": (300, None), "small": (400, 150), "medium": (2500, 800), "section": (900, 250)}
SWATCHES = {   # sRGB; art bible section 2 where it has the material, warm greys (the bible: greys lean mauve)
    "galv": "a09f99",            # galvanised steel, unpainted
    "steel": "b4b2ae",           # brushed stainless (HVM sleeves)
    "rubber": "2a282b",          # rubber and recycled plastic feet, orcas
    "concrete": "b5ada2", "concrete-dark": "958d83", "concrete-light": "c9c1b5",
    "granite": "8f8986", "granite-light": "aaa39d",
    "portland": "d3c6af",        # the bible's Portland, scaled 0.78 as on the landmarks facing the sun
    "york": "c9b79c",            # York stone copings and paving
    "paving": "b9ad9c",
    "kerb": "a59d93",
    "timber": "8a6a4a", "timber-dark": "6c513a", "timber-grey": "9d9184",
    "soil": "4b3c2f",
    "barrier-red": "c23b2e", "barrier-white": "e8e3d8",
    "housing": "8c8f91",
    "reflect-white": "ece8de", "reflect-red": "c8302c", "reflect-amber": "e3a92e",
    "box-top": "7d963a", "box-side": "4d6a26", "box-under": "304f11",          # clipped box and privet: the bible's two tones, darker
    "grass-top": "a5b721", "grass-side": "6f8a24",
    "flower-a": "c2588a", "flower-b": "e0b33c", "flower-c": "8a7fc8",
    "sticker-a": "e8e3d8", "sticker-b": "d9563a", "sticker-c": "3a6ad9",   # abstract stickers: blank coloured quads
    "graf-a": "d6408a", "graf-b": "3a9ad9", "graf-c": "e8c03a", "graf-d": "2a2a30",   # abstract graffiti: scribbles, no letters
    "slot": "1c1b20",
}
CAVITY = .88
LAYER = .0015   # decals stand 1.5 mm off their face: over qa_check's 1 mm z-fight distance, inside its 2 mm contact tolerance
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})
for _slot in (1, 2, 3):
    urban.PAINTS[f"paint{_slot}-cavity"] = _slot
    urban.COLORS[f"paint{_slot}-cavity"] = (CAVITY,) * 3


class Kit(urban.KitMesh):
    """urban.KitMesh with a level of detail and state slots: faces added inside `with m.shown(slot, mask)` show only in those
    states (art bible section 3). Every Kit mesh writes the Mask UV map, painted or not."""

    def __init__(self, lod=0):
        super().__init__()
        self.lod, self.masked, self.state, self.states, self.split = lod, True, None, [], False

    def add(self, verts, faces, color, sheen=False):
        if self.split:   # fan each face into triangles: a jittered (non-planar) quad then shades as two true facets
            if not isinstance(color, str):
                color = [c for f, c in zip(faces, color) for _ in range(len(f) - 2)]
            faces = [(f[0], f[k], f[k + 1]) for f in faces for k in range(1, len(f) - 1)]
        super().add(verts, faces, color, sheen)
        self.states.extend([self.state] * len(faces))

    @contextmanager
    def shown(self, slot, mask):
        old, self.state = self.state, (slot, mask)
        try:
            yield
        finally:
            self.state = old

    def finish(self, name, budget):
        ob = super().finish(name, budget)
        for key in sorted({s for s in self.states if s}):
            _variation.state(ob.data, *key, [i for i, s in enumerate(self.states) if s == key])
        return ob


# ---------------------------------------------------------------- geometry helpers --------------------------------------------------

def area2(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))


def along_x(m, rings, colour, caps=None):
    """A prism along +X: rings [(x, [(y, z), ...])], every outline the same length, anticlockwise in (y, z) or turned so. colour: a
    name, a list (one per outline edge, every station gap), or f(gap, edge) -> name; caps (first, last) default to the edge 0 colour."""
    flip = area2(rings[0][1]) < 0
    rings = [(x, pts[::-1] if flip else pts) for x, pts in rings]
    n = len(rings[0][1])
    given = (lambda g, e: colour) if isinstance(colour, str) else colour if callable(colour) else (lambda g, e: colour[e])
    side = (lambda g, e: given(g, (n - 2 - e) % n)) if flip else given   # reversed outline: its edge e is the given edge n-2-e
    # urban.KitMesh.profile wants rings anticlockwise about their stacking axis: (y, z, x) is right handed, so this is that
    first, last = caps or (side(0, 0), side(len(rings) - 2, 0))
    m.profile([[(x, y, z) for y, z in pts] for x, pts in rings],
              [first] + [side(g, e) for g in range(len(rings) - 1) for e in range(n)] + [last])


def along_y(m, pts, y0, y1, colour):
    """A flat piece: the outline pts (x, z) extruded from y0 to y1 (> y0)."""
    if area2(pts) > 0:   # (z, x, y) is right handed: anticlockwise in (z, x) is clockwise in (x, z)
        pts = pts[::-1]
    m.profile([[(x, y, z) for x, z in pts] for y in (y0, y1)], colour)


def face(m, origin, u, v, pts, colour, normal):
    """A flat polygon through pts (a, b) at origin + a*u + b*v, wound to face normal."""
    o, u, v = Vector(origin), Vector(u), Vector(v)
    verts = [o + u * a + v * b for a, b in pts]
    newell = sum((Vector(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
                  for p, q in zip(verts, verts[1:] + verts[:1])), Vector())
    if newell.dot(Vector(normal)) < 0:
        verts = verts[::-1]
    m.add([tuple(p) for p in verts], [tuple(range(len(verts)))], colour)


def front(m, y, pts, colour, facing=1):
    """A decal in the plane y through pts (x, z), facing +Y (facing 1) or -Y."""
    face(m, (0, y, 0), (1, 0, 0), (0, 0, 1), pts, colour, (0, facing, 0))


def stroke(pts, w):
    """A polyline of half width w as mitred quads [(a, b) x 4] that meet edge to edge, never overlapping (no z-fighting)."""
    p = [Vector(q) for q in pts]
    nrm = lambda a, b: Vector((-(b - a).normalized().y, (b - a).normalized().x))  # noqa: E731
    off = []
    for i in range(len(p)):
        if 0 < i < len(p) - 1:
            n1, n2 = nrm(p[i - 1], p[i]), nrm(p[i], p[i + 1])
            bis = (n1 + n2).normalized()
            off.append(bis * w / max(.3, bis.dot(n1)))
        else:
            off.append(nrm(p[0], p[1]) * w if i == 0 else nrm(p[-2], p[-1]) * w)
    return [[tuple(p[i] + off[i]), tuple(p[i + 1] + off[i + 1]), tuple(p[i + 1] - off[i + 1]), tuple(p[i] - off[i])]
            for i in range(len(p) - 1)]


def scribble(m, origin, u, v, x0, z0, scale, seed):
    """Abstract graffiti on a face (origin, u along it, v up, facing u x v): a filled blob and three wavy strokes a layer out, no
    letters. Each stroke is a gentle wave, so no stroke crosses itself or another."""
    n = Vector(u).cross(Vector(v)).normalized()
    blob = [(x0 + scale * (.5 + .45 * math.cos(a)) , z0 + scale * (.3 + .26 * math.sin(a) * (1 + .15 * math.cos(3 * a + seed))))
            for a in (k * math.tau / 10 for k in range(10))]
    face(m, Vector(origin) + n * LAYER, u, v, blob, ("graf-a", "graf-b", "graf-c")[seed % 3], n)
    for k in range(3):
        z = z0 + scale * (.14 + .16 * k)
        line = [(x0 + scale * (.08 + .84 * t / 8), z + scale * .05 * math.sin(t * 1.3 + seed + k)) for t in range(9)]
        for q in stroke(line, scale * .018):
            face(m, Vector(origin) + n * 2 * LAYER, u, v, q, ("graf-d", "graf-c", "graf-b")[(seed + k) % 3], n)


def tube(m, pts, r, sides, colour):
    """A bent bar through the points, its rings square to the path (mitred at the bends), anticlockwise about the path."""
    p = [Vector(q) for q in pts]
    rings = []
    for i, q in enumerate(p):
        t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((0, 1, 0)))
        a = (a if a.length > 1e-6 else t.cross(Vector((1, 0, 0)))).normalized()
        b = t.cross(a)
        scale = 1.0
        if 0 < i < len(p) - 1:
            scale = 1 / max(.5, (p[i] - p[i - 1]).normalized().dot(t))
        rings.append([tuple(q + (a * math.cos(k * math.tau / sides) * scale + b * math.sin(k * math.tau / sides)) * r)
                      for k in range(sides)])
    m.profile(rings, colour)


@contextmanager
def placed(m, dx=0., dy=0., dz=0., yaw=0.):
    """Turn (about Z, radians) and move whatever the block adds."""
    start = len(m.verts)
    yield
    c, s = math.cos(yaw), math.sin(yaw)
    m.verts[start:] = [(dx + c * x - s * y, dy + s * x + c * y, dz + z) for x, y, z in m.verts[start:]]


def lump(m, centre, scale, colours, seed):
    """A faceted icosphere lump (foliage): its faces take the sky (top), side or under colour by their up component."""
    verts, faces = ICO1
    rng = __import__("random").Random(seed)
    pts = [Vector((v.x * scale[0], v.y * scale[1], v.z * scale[2])) * rng.uniform(.88, 1.12) + Vector(centre) for v in verts]
    cols = []
    for f in faces:
        n = (pts[f[1]] - pts[f[0]]).cross(pts[f[2]] - pts[f[0]]).normalized()
        cols.append(colours[0] if n.z > .45 else colours[2] if n.z < -.35 else colours[1])
    m.add([tuple(p) for p in pts], faces, cols)


ICO1 = None


# ---------------------------------------------------------------- pedestrian guard rail (3.4) -----------------------------------------

def guard_rail(m, kind):
    """A 2 m section of London pedestrian guard rail, 1.05 m: a post at x 0, top and bottom rails across the full 2 m (they butt the
    next section's), infill between them. 'bar' vertical flats at 125 mm; 'visibility' bars below a mid rail and 45-degree slats
    above it, so a driver sees through at an angle; 'westminster' round bars, a second rail and ball-topped posts. Painted
    (palette family pgr) slot 1; stickers on the top rail on state slot 0 (shown in state 1)."""
    lod, west = m.lod, kind == "westminster"
    m.rectangular(0, 0, [(0, .07, .07), (1.07, .07, .07), (1.085, .085, .085), (1.10, .05, .05)], "paint1")    # the post and cap
    if west and not lod:
        m.lathe(0, 0, [(1.095, .02), (1.13, .045), (1.17, .05), (1.20, .035), (1.215, .012)], "paint1", 8)      # ball finial
    m.box(0, 0, 1.0, 2, .05, .05, "paint1")                                                                     # top rail
    m.box(0, 0, .17, 2, .045, .04, "paint1")                                                                    # bottom rail
    pitch = .125 if not lod else .25
    xs = [-1 + pitch / 2 + k * pitch for k in range(round(2 / pitch))]
    if kind == "visibility":
        m.box(0, 0, .60, 2, .04, .035, "paint1")
    if west:
        m.box(0, 0, .85, 2, .04, .03, "paint1")
    for x in xs:
        if kind == "visibility" and lod:
            with placed(m, x, 0, 0, math.pi / 4):
                m.box(0, 0, .19, .05, .008, .83, "paint1")
        elif kind == "visibility":
            m.box(x, 0, .19, .04, .008, .43, "paint1")                                     # flats into the mid rail
            with placed(m, x, 0, 0, math.pi / 4):
                m.box(0, 0, .615, .05, .008, .405, "paint1")                               # slats up into the top rail
        elif west:
            m.lathe(x, 0, [(.19, .009), (1.02, .009)], "paint1", 6 if not lod else 4)
        else:
            m.box(x, 0, .19, .04, .01, .83, "paint1")
    if not lod:
        with m.shown(0, 0b010):
            for x, w, c in ((-.62, .07, "sticker-a"), (-.5, .05, "sticker-b"), (.38, .06, "sticker-c")):
                front(m, .025 + LAYER, [(x - w / 2, 1.007), (x + w / 2, 1.007), (x + w / 2, 1.043), (x - w / 2, 1.043)], c)


def guard_rail_end(m):
    """The post that ends a guard-rail run (the rails stop inside it): 80 mm square, a weathered cap."""
    m.rectangular(0, 0, [(0, .08, .08), (1.08, .08, .08), (1.095, .095, .095), (1.11, .055, .055)], "paint1")


# ---------------------------------------------------------------- Heras fencing ----------------------------------------------------------

def heras_panel(m, kind):
    """A 3.5 x 2.0 m temporary fence panel: a tube frame whose legs drop into the feet (`heras-foot`, placed at +-1.75 m and shared
    by the next panel), welded mesh. 'netting': orange debris netting over it; 'scrim': a blank printed scrim (no text) with an
    abstract band. Painted (palette family heras): frame slot 1, netting or scrim slot 2, banner and band slot 3; a banner wrap on
    state slot 0 (shown in state 1) on the plain panel."""
    lod = m.lod
    lx, top, low = 1.72, 1.98, .22
    for x in (-lx, lx):
        m.beam((x, 0, 0), (x, 0, top + .02), .021, "paint1", 6 if not lod else 4)                  # legs, into the feet
    for z in (low, top):
        m.beam((-lx, 0, z), (lx, 0, z), .017, "paint1", 6 if not lod else 4)                       # rails, ends inside the legs
    nx, nz = (13, 7) if not lod else (5, 2)
    for k in range(nx):
        x = -1.5 + 3.0 * k / (nx - 1)
        m.beam((x, 0, low), (x, 0, top), .0035, "paint1", 4)
    for k in range(nz):
        z = low + (top - low) * (k + 1) / (nz + 1)
        m.beam((-lx, 0, z), (lx, 0, z), .0035, "paint1", 4)
    if kind in ("netting", "scrim"):
        m.box(0, .0215, low + .03, 2 * lx, .005, top - low - .06, "paint2")      # into the legs
    if kind == "scrim" and not lod:
        front(m, .024 + LAYER, [(-1.69, .98), (1.69, .98), (1.69, 1.22), (-1.69, 1.22)], "paint3")
    if kind == "plain" and not lod:
        with m.shown(0, 0b010):
            m.box(0, .0045, .95, 3.0, .005, .7, "paint3")                        # through the mesh wires


def heras_foot(m):
    """A recycled-rubber foot, 0.62 x 0.22 m, two holes for the legs of the panels either side."""
    m.rectangular(0, 0, [(0, .62, .22), (.09, .62, .22), (.13, .54, .16), (.15, .48, .12)], "rubber", .02)
    for x in (-.03, .03):
        face(m, (x, 0, .15 + LAYER), (1, 0, 0), (0, 1, 0), [(.018 * math.cos(a), .018 * math.sin(a)) for a in
                                                            (k * math.tau / 8 for k in range(8))], "slot", (0, 0, 1))


# ---------------------------------------------------------------- jersey barriers --------------------------------------------------------

def jersey_barrier(m):
    """A precast New Jersey barrier, 3.0 x 0.6 x 0.81 m: the 75 mm toe, the 55-degree and near-vertical faces. Concrete (fixed);
    drainage slots at the toe; graffiti on state slot 0 (shown in state 1)."""
    lod = m.lod
    nj = [(-.3, 0), (.3, 0), (.3, .075), (.2, .33), (.075, .81), (-.075, .81), (-.2, .33), (-.3, .075)]
    if lod:
        along_x(m, [(-1.5, nj), (1.5, nj)], "concrete")
        return
    ch = .03   # the ends chamfered: an inset outline at the ends
    inset = [(y * .9, z * .96) for y, z in nj]
    along_x(m, [(-1.5, inset), (-1.5 + ch, nj), (1.5 - ch, nj), (1.5, inset)],
            lambda g, e: "concrete-dark" if g != 1 else ("concrete-light" if e in (3, 4, 5) else "concrete"))
    for x in (-.9, .9):
        for s in (1, -1):
            front(m, s * (.3 + LAYER), [(x - .12, 0), (x + .12, 0), (x + .12, .05), (x - .12, .05)], "slot", s)
    # graffiti on the near-vertical front face (from (0.2, 0.33) to (0.075, 0.81))
    a, b = Vector((0, .2, .33)), Vector((0, .075, .81))
    v = (b - a).normalized()
    with m.shown(0, 0b010):
        scribble(m, a + v * .06, (-1, 0, 0), tuple(v), -.6, 0, .4, 3)


def jersey_plastic(m):
    """A water-filled plastic barrier, 1.5 x 0.5 x 0.8 m, interlocking knuckles at the ends, a fill cap on top. Painted (palette
    family jersey, red or white) slot 1."""
    lod = m.lod
    pr = [(-.25, 0), (.25, 0), (.25, .1), (.16, .3), (.12, .72), (.07, .8), (-.07, .8), (-.12, .72), (-.16, .3), (-.25, .1)]
    along_x(m, [(-.69, pr), (.69, pr)], "paint1")
    if lod:
        return
    for x, zs in ((.69, ((.1, .3), (.5, .7))), (-.69, ((.3, .5),))):
        for z0, z1 in zs:
            m.lathe(x, 0, [(z0, .06), (z1, .06)], "paint1-cavity", 8)
    m.lathe(-.3, 0, [(.79, .07), (.83, .07), (.84, .05)], "rubber", 8)
    for x in (-.35, .35):
        for s in (1, -1):
            front(m, s * (.25 + LAYER), [(x - .1, 0), (x + .1, 0), (x + .1, .07), (x - .1, .07)], "slot", s)


# ---------------------------------------------------------------- HVM blocks --------------------------------------------------------------

def anti_ram_block(m, length):
    """A granite-faced anti-ram block, length x 0.8 x 0.75 m: a shadow gap at its foot, chamfered arrises. Painted (palette family
    block: the stone's tone) slot 1."""
    b = .03 if not m.lod else 0
    L, D = length, .8
    m.rectangular(0, 0, [(0, L - .06, D - .06), (.05, L - .06, D - .06), (.05, L, D), (.70, L, D), (.75, L - .06, D - .06)],
                  ["paint1-cavity"] + ["paint1-cavity"] * (8 if b else 4) * 2 + ["paint1"] * (8 if b else 4) * 2 + ["paint1"], b)
    if not m.lod and length > 1.5:   # joints between the facing stones
        for x in ((0,) if length < 2 else (-L / 6, L / 6)):
            for s in (1, -1):
                front(m, s * (D / 2 + LAYER), [(x - .006, .06), (x + .006, .06), (x + .006, .69), (x - .006, .69)], "slot", s)


def planter_block(m):
    """A granite planter block, 1.5 x 1.0 x 0.8 m, its soil 0.18 m down. Granite (fixed). The plant fill on state slot 0: a clipped
    box (state 0) or grasses and flowers (state 1)."""
    lod = m.lod
    b = .03 if not lod else 0
    n = 8 if b else 4
    m.rectangular(0, 0, [(0, 1.44, .94), (.06, 1.44, .94), (.06, 1.5, 1.0), (.8, 1.5, 1.0), (.8, 1.36, .86), (.62, 1.36, .86)],
                  ["granite-cavity"] + ["granite-cavity"] * n * 2 + ["granite"] * n + ["granite-light"] * n + ["granite-cavity"] * n
                  + ["soil"], b)
    with m.shown(0, 0b001):
        k = 8 if not lod else 4
        m.rectangular(0, 0, [(.58, 1.28, .78), (.92, 1.28, .78), (1.02, 1.12, .62), (1.07, .84, .38)],
                      ["box-under"] + ["box-side"] * k + ["box-top"] * k * 2 + ["box-top"], .06 if not lod else 0)
    with m.shown(0, 0b010):
        spots = [(-.42, -.2), (-.1, .22), (.25, -.18), (.45, .2), (-.45, .22), (.08, -.25)][:6 if not lod else 2]
        for k, (x, y) in enumerate(spots):
            lump(m, (x, y, .72), (.22, .2, .2), ("grass-top", "grass-side", "box-under"), 11 + k)
            if not lod:
                lump(m, (x + .05, y - .03, .93), (.06, .06, .05), ("flower-" + "abc"[k % 3],) * 3, 31 + k)


# ---------------------------------------------------------------- bollards ----------------------------------------------------------------

def hvm_bollard(m, kind):
    """A crash-rated (HVM) bollard sleeve, 220 mm across, 1.0 m: a flush collar, a chamfered head. 'stainless' brushed steel (fixed);
    'black' painted slot 1 with a band slot 2; 'city' black slot 1 with a white head band slot 2 (palette family bollard)."""
    sides = 10 if not m.lod else 6
    m.lathe(0, 0, [(0, .135), (.012, .135), (.018, .114)], "galv" if kind == "stainless" else "paint1-cavity", sides)
    body = "steel" if kind == "stainless" else "paint1"
    if kind == "city":
        turned(m, [(.005, .11), (.86, .11), (.86, .112), (.98, .112), (1.0, .10), (1.025, .07)],
               [body, body, "paint2", "paint2", body], sides)
    else:
        m.lathe(0, 0, [(.005, .11), (.98, .11), (1.0, .10), (1.025, .07)], body, sides)
    if kind == "black" and not m.lod:
        m.lathe(0, 0, [(.80, .114), (.86, .114)], "paint2", sides)


def turned(m, levels, colours, sides, x=0., y=0.):
    """A solid of revolution through levels [(z, r)], one colour per band; the caps take their end band's."""
    m.profile([[(x + r * math.cos(k * math.tau / sides), y + r * math.sin(k * math.tau / sides), z) for k in range(sides)]
               for z, r in levels], [colours[0]] + [c for c in colours for _ in range(sides)] + [colours[-1]])


def rising_bollard(m):
    """An automatic rising bollard, 270 mm across, raised 0.7 m from its flush ring. State slot 0: up (state 0) or down (state 1: only
    the ring, flush with the road). Steel and a reflective band (fixed)."""
    m.lathe(0, 0, [(0, .24), (.012, .24), (.016, .215)], "galv", 12)
    with m.shown(0, 0b001):
        turned(m, [(.004, .135), (.52, .135), (.52, .137), (.60, .137), (.70, .135), (.72, .12), (.725, .05)],
               ["steel", "steel", "reflect-amber", "steel", "steel", "steel"], 12)


def bollard_timber(m):
    """A Royal Parks timber bollard, 200 mm square oak, 0.95 m, its top weathered to a shallow pyramid (fixed colours)."""
    m.rectangular(0, 0, [(0, .2, .2), (.9, .2, .2), (.95, .07, .07)], ["timber-dark"] + ["timber"] * 8 + ["timber-grey"] * 8
                  + ["timber-grey"], .018)


def bollard_concrete(m):
    """A precast concrete bollard (Canary Wharf), 340 mm across, 0.8 m: a slight batter, a domed head (fixed colours)."""
    turned(m, [(0, .17), (.7, .155), (.74, .145), (.78, .11), (.80, .05)],
           ["concrete", "concrete-light", "concrete-light", "concrete-light"], 12)


def bollard_doric(m):
    """A Doric cast-iron bollard (Kensington and Chelsea), 0.95 m: a moulded base, a fluted shaft, an echinus and abacus, a dome.
    Painted (palette family bollard) slot 1."""
    m.lathe(0, 0, [(0, .13), (.05, .13), (.07, .115), (.11, .105), (.66, .085), (.68, .095), (.72, .11), (.755, .125),
                   (.765, .125)], "paint1", 12)
    m.rectangular(0, 0, [(.75, .27, .27), (.79, .27, .27)], "paint1")      # the square abacus
    m.lathe(0, 0, [(.78, .1), (.86, .09), (.92, .06), (.95, .02)], "paint1", 12)


# ---------------------------------------------------------------- lift gates, chicane ---------------------------------------------------

def lift_gate(m, length):
    """A car-park barrier: a 1.1 m housing (its pivot here) and a length m arm at 0.95 m along +X, red and white in 0.5 m bands.
    State slot 0: the arm down (state 0) or raised (state 1). Fixed colours: lift gates take no palette."""
    lod = m.lod
    m.rectangular(0, 0, [(0, .40, .36), (.04, .40, .36), (.04, .32, .30), (1.0, .32, .30), (1.0, .36, .34), (1.1, .36, .34),
                         (1.12, .30, .28)], "housing")
    if not lod:
        m.beam((.16, -.07, .97), (.16, .07, .97), .055, "slot", 8)            # the hub
    n = round(length / .5) if not lod else 3
    xs = [.05] + [.16 + length * (k + 1) / n for k in range(n)]
    arm = [(-.02, .93), (.02, .93), (.02, 1.01), (-.02, 1.01)]
    with m.shown(0, 0b001):
        along_x(m, [(x, arm) for x in xs], lambda g, e: "barrier-white" if g % 2 == 0 else "barrier-red")
    with m.shown(0, 0b010):   # raised: the arm turned up about the hub, a touch thinner (its faces never share the lowered arm's)
        zs = [.90] + [.97 + length * (k + 1) / n for k in range(n)]
        m.profile([[(.16 + dx, dy, z) for dx, dy in ((-.039, -.018), (.039, -.018), (.039, .018), (-.039, .018))] for z in zs],
                  ["barrier-white"] + [("barrier-white" if g % 2 == 0 else "barrier-red") for g in range(n) for _ in range(4)]
                  + ["barrier-red" if (n - 1) % 2 else "barrier-white"])


def cycle_chicane(m):
    """Staggered cycle barriers on a path (the path runs along Y through them): two 1.2 m galvanised hoops, 1.0 m, 1.2 m apart, one
    from each side, overlapping by 0.6 m (fixed colours)."""
    top, r = 1.0, .12
    for y, x0 in ((-.6, -.9), (.6, -.3)):
        x1 = x0 + 1.2
        left = [(x0 + r + r * math.cos(a), y, top - r + r * math.sin(a)) for a in (math.pi, 5 * math.pi / 6, 2 * math.pi / 3, math.pi / 2)]
        right = [(x1 - r + r * math.cos(a), y, top - r + r * math.sin(a)) for a in (math.pi / 2, math.pi / 3, math.pi / 6, 0)]
        tube(m, [(x0, y, 0)] + left + right + [(x1, y, 0)], .03, 6, "galv")
        m.beam((x0, y, .5), (x1, y, .5), .022, "galv", 6)
        face_y = y + .022 * math.cos(math.pi / 6) + LAYER                         # the mid rail's +Y facet
        front(m, face_y, [(x0 + .35, .49), (x1 - .35, .49), (x1 - .35, .51), (x0 + .35, .51)], "reflect-white")


# ---------------------------------------------------------------- refuge island ---------------------------------------------------------

def stadium(r, half, z, n=8):
    """The outline of a refuge island: straight sides +-r about the X axis between noses of radius r centred at +-half."""
    right = [(half + r * math.sin(a), -r * math.cos(a), z) for a in (k * math.pi / n for k in range(n + 1))]
    return right + [(-x, -y, z) for x, y, z in right]


def island_nose(m, bollards):
    """A kerbed pedestrian refuge, 4.0 x 1.6 m (noses of 0.8 m radius), 125 mm granite kerbs round York stone paving; under the lane
    rule's 0.15 m. 'bollards': the kit's keep-left bollard on each nose, its sign toward the traffic that meets that nose."""
    rings = [stadium(.8, 1.2, 0), stadium(.8, 1.2, .105), stadium(.78, 1.2, .125), stadium(.63, 1.2, .125),
             stadium(.63, 1.2, .118)]
    k = len(rings[0])
    m.profile(rings, ["kerb-cavity"] + ["kerb"] * k + ["kerb"] * k + ["granite-light"] * k + ["kerb-cavity"] * k + ["paving"])
    if bollards:
        for x, yaw in ((1.45, -math.pi / 2), (-1.45, math.pi / 2)):
            with placed(m, x, 0, .118, yaw):
                start = len(m.verts)
                urban.bollard(m, "keep-left")
                # the kit bollard's sign layers (y .113, .115, .117) stand 8.5 mm off its body, which qa_check only lets through
                # by a ray-parity "enclosed" test that the turn upsets: here they sit on the body, 1.5 mm apart
                seat = {.113: .1055, .115: .107, .117: .1085}
                m.verts[start:] = [(vx, next((w for k, w in seat.items() if abs(vy - k) < 1e-9), vy), vz) for vx, vy, vz in m.verts[start:]]


# ---------------------------------------------------------------- orca, wand (3.6) ------------------------------------------------------

def orca(m):
    """A rubber lane separator, 0.5 x 0.25 x 0.09 m, its steep face toward the traffic lane (+Y), white reflectors on its slope
    (fixed colours)."""
    full = [(-.125, 0), (.125, 0), (.12, .015), (.03, .07), (-.05, .09), (-.11, .045)]
    end = [(y * .7, z * .55) for y, z in full]
    along_x(m, [(-.25, end), (-.17, full), (.17, full), (.25, end)], "rubber")
    a, b = Vector((0, .03, .07)), Vector((0, .12, .015))
    v = (b - a).normalized()
    n = Vector((1, 0, 0)).cross(v)                                               # up and toward +Y
    for x in (-.08, .08):
        face(m, a + v * .015 + n * LAYER, (1, 0, 0), tuple(v), [(x - .04, 0), (x + .04, 0), (x + .04, .06), (x - .04, .06)],
             "reflect-white", n)


def wand(m):
    """A flexible lane wand, 1.0 m, 80 mm across, white with two red reflective bands, on a rubber base plate (fixed colours)."""
    m.lathe(0, 0, [(0, .1), (.02, .1), (.028, .06)], "rubber", 10)
    turned(m, [(.02, .04), (.72, .04), (.72, .041), (.79, .041), (.79, .04), (.86, .04), (.86, .041), (.93, .041), (.93, .04),
               (.985, .035), (1.0, .015)],
           ["barrier-white", "barrier-white", "reflect-red", "barrier-white", "barrier-white", "barrier-white", "reflect-red",
            "barrier-white", "barrier-white", "barrier-white"], 8)


# ---------------------------------------------------------------- build ---------------------------------------------------------------

ASSETS = [   # id, builder, budget class, LOD1? (docs/art/street-furniture-names.md, rows 27-28 and 30)
    ("guard-rail", lambda m: guard_rail(m, "bar"), "section", True),
    ("guard-rail-visibility", lambda m: guard_rail(m, "visibility"), "section", True),
    ("guard-rail-westminster", lambda m: guard_rail(m, "westminster"), "section", True),
    ("guard-rail-end", guard_rail_end, "small", False),
    ("heras-panel", lambda m: heras_panel(m, "plain"), "small", True),
    ("heras-panel-netting", lambda m: heras_panel(m, "netting"), "small", True),
    ("heras-panel-scrim", lambda m: heras_panel(m, "scrim"), "small", True),
    ("heras-foot", heras_foot, "small", False),
    ("jersey-barrier", jersey_barrier, "small", True),
    ("jersey-barrier-plastic", jersey_plastic, "small", True),
    ("anti-ram-block-1200", lambda m: anti_ram_block(m, 1.2), "small", True),
    ("anti-ram-block-1800", lambda m: anti_ram_block(m, 1.8), "small", True),
    ("anti-ram-block-2400", lambda m: anti_ram_block(m, 2.4), "small", True),
    ("planter-block", planter_block, "small", True),
    ("hvm-bollard", lambda m: hvm_bollard(m, "stainless"), "small", True),
    ("hvm-bollard-black", lambda m: hvm_bollard(m, "black"), "small", True),
    ("hvm-bollard-city", lambda m: hvm_bollard(m, "city"), "small", True),
    ("rising-bollard", rising_bollard, "small", False),
    ("bollard-timber", bollard_timber, "small", False),
    ("bollard-concrete", bollard_concrete, "small", False),
    ("bollard-doric", bollard_doric, "small", False),
    ("lift-gate-3", lambda m: lift_gate(m, 3.0), "small", True),
    ("lift-gate-5", lambda m: lift_gate(m, 5.0), "small", True),
    ("cycle-chicane", cycle_chicane, "small", False),
    ("island-nose", lambda m: island_nose(m, False), "small", False),
    ("island-nose-bollards", lambda m: island_nose(m, True), "medium", False),
    ("orca", orca, "flush", False),
    ("wand", wand, "small", False),
]


def run(assets):
    """Build, export and check each asset (and its LOD1) to OUT."""
    global ICO1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    ICO1 = urban.ico(1)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, builder, cls, lod1) in enumerate(assets):
        tris = []
        for lod in ((0, 1) if lod1 else (0,)):
            m = Kit(lod)
            builder(m)
            ob = m.finish(name + ("-lod1" if lod else ""), BUDGET[cls][lod])
            bpy.context.scene.collection.objects.link(ob)
            for other in bpy.context.scene.objects:
                other.select_set(other == ob)
            path = OUT / f"{ob.name}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                                      export_vertex_color="NAME", export_vertex_color_name="Finish")
            urban.inspect_glb(path, ob)
            tris.append(len(ob.data.loop_triangles))
            ob.location = (i * 4.0, lod * 4.0, 0)
        assert len(tris) == 1 or tris[1] < tris[0], (name, tris)


if __name__ == "__main__":
    run(ASSETS)
