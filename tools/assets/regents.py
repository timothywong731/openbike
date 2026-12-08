"""Regent's Park's Nash terraces, Park Crescent, the park lodges and a gate pier, from one kit (M11, delivery plan E6).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/regents.py [-- <name> ...]

Reads tools/assets/regents_survey.json (OSM footprints, EA LiDAR heights: _regents_survey.py) and the compositions in _regents.py (from
each terrace's Historic England list entry). Writes game/assets/models/landmarks/<name>.glb (with content/landmarks/<name>.blend) and
game/assets/manifest/regents.json, which RegentsDressing places and SceneryBuilder reads for the buildings each terrace replaces.

A terrace GLB is its own footprint: x east and y north of the terrace's origin (BNG), z metres OD, so it stands where the network's
generic building stood. The kit, per part:
- walls: the footprint from below the lowest ground to the wall top, the ground floor in rusticated stucco;
- storeys: Nash's proportions (raised ground floor 4.4 m, piano nobile 4.6 m, second 3.6 m, third 3.1 m, entablature 1.2 m, a 3.3 m
  mansard or a 3 m attic storey), scaled together so the roof meets the LiDAR's roof line;
- the front (the edges facing the park): sash windows every 2.55 m (three a house) with surrounds, sills and glazing bars, a first-floor
  string course or cast-iron balcony, the main entablature, a balustraded parapet; the ground floor as the entry says (rustication, a
  Greek Doric loggia, a segmental arcade, Park Crescent's coupled Ionic colonnade, engaged Ionic columns); where the entry has them,
  front doors (fanlight, cornice head, steps over the basement area) and cast-iron area railings;
- porticoes (giant Corinthian or Ionic columns on the podium, free-standing or attached, the entablature breaking forward, a low pediment,
  statues), giant pilasters, end pavilions (paired pilasters under a raised attic), triumphal arches between blocks (a carriage arch,
  open, 5.5 m clear, between footway arches; Chester Terrace's across its road, as tall as the LiDAR has them), Sussex Place's
  pointed domes where the DSM peaks;
- the roof: a slate mansard (dormers where the entry has them; or a flat roof behind the attic's parapet; or a low slate roof behind
  a blocking course) with stucco chimney stacks on the party walls.
Other edges get plain sash windows. Nothing stands in the buildings beside a part (the survey's neighbours, the terrace's other parts):
there the cornice keeps to the wall's plane, and windows, balconies and railings stop. One material; the finish is the vertex colour
"Finish", its alpha the stucco class the game's shader reads (1 lined ashlar, 0.75 channelled rustication, 0.5 plain, 0 glass and
iron).
"""
import json
import math
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _regents as spec  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SURVEY = json.loads((Path(__file__).resolve().parent / "regents_survey.json").read_text(encoding="utf-8"))
MANIFEST = ROOT / "game/assets/manifest/regents.json"
PITCH = 2.55          # window pitch along a front: three windows to a 7.65 m house
FLOORS = (4.4, 4.6, 3.6, 3.1)   # raised ground floor (with the podium), piano nobile, second, third
ENTAB, MANSARD, ATTIC, PARAPET = 1.2, 3.3, 3.0, .95
LOW_ROOF = 1.6        # attic "none": the blocking course and a low slate roof behind it (Doric Villa)
AREA = 1.45           # the basement area's width: its railings stand 0.15 m inside it, 1.30 m out from the front
PORCH = 2.85          # a free portico's porch: its face this far out from the front


def linear(code):
    c = [int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


# Art bible palette (docs/art/art-bible.md): Nash stucco, slate, cast iron, lead; alpha is the stucco class (module docstring)
FINISH = {
    "stucco": (linear("eadcc1"), 1.0), "rustic": (linear("e2d3b6"), .75), "shade": (linear("cbbc9f"), .5),
    "slate": (linear("897f80"), .5), "iron": (linear("1c1b20"), 0.0), "glass": (linear("3a4046"), 0.0),
    "bar": (linear("f1ece0"), .5), "lead": (linear("b0aeb7"), .5), "pot": (linear("a8664a"), .5),
    "lamp": (linear("f2d9a0"), 0.0), "stone": (linear("d9d0bd"), 1.0),
}


class Mesh:
    """Faces with a finish each; x east, y north, z up (metres)."""

    def __init__(self):
        self.verts, self.faces, self.finish, self.fixed = [], [], [], []

    def add(self, verts, faces, finish, fixed=False):
        """fixed: lone faces (a door leaf, a railing's bar) keep the winding given (front-facing); write() orients the rest."""
        o = len(self.verts)
        self.verts.extend(verts)
        for f in faces:
            self.faces.append(tuple(o + i for i in f))
            self.finish.append(finish)
            self.fixed.append(fixed)

    def face(self, pts, finish, toward):
        """One flat face on these points, wound to face the direction `toward` (fixed: write() keeps the winding)."""
        n = [sum((p[(k + 1) % 3] - q[(k + 1) % 3]) * (p[(k + 2) % 3] + q[(k + 2) % 3]) for p, q in zip(pts, pts[1:] + pts[:1]))
             for k in range(3)]   # Newell's normal
        if sum(a * b for a, b in zip(n, toward)) < 0:
            pts = pts[::-1]
        self.add(list(pts), [tuple(range(len(pts)))], finish, fixed=True)

    def quad(self, frame, x0, x1, d, z0, z1, finish):
        """One face d metres out from an edge, facing out (a panel, a pane: no thickness)."""
        self.add([frame(x0, d, z0), frame(x1, d, z0), frame(x1, d, z1), frame(x0, d, z1)], [(0, 1, 2, 3)], finish, fixed=True)

    def box(self, frame, x0, x1, d0, d1, z0, z1, finish, back=False, keep=None, slant=(0.0, 0.0)):
        """A box in an edge's frame: x along it, d out from its face, z up. Without its back (inside a wall) unless back; keep "x" or
        "z": only the front and the sides across x (a thin upright: a glazing bar, a baluster) or across z (a thin rail); "cap": the
        front, the sides across x and the top (a dormer standing in a roof slope). slant: each end's x moves slant * d at d out (a
        cornice's end mitred to the next edge's: past_corners())."""
        assert x1 > x0 and d1 > d0 and z1 > z0, (x0, x1, d0, d1, z0, z1)
        v = [frame(x + s * d, d, z) for z in (z0, z1) for d in (d0, d1) for x, s in zip((x0, x1), slant)]
        # 0 (x0,d0,z0) 1 (x1,d0,z0) 2 (x0,d1,z0) 3 (x1,d1,z0) 4..7 the same at z1
        faces = [(2, 3, 7, 6)] + {"x": [(0, 2, 6, 4), (3, 1, 5, 7)], "z": [(4, 6, 7, 5), (0, 1, 3, 2)],
                                  "cap": [(0, 2, 6, 4), (3, 1, 5, 7), (4, 6, 7, 5)]}.get(
            keep, [(0, 2, 6, 4), (3, 1, 5, 7), (4, 6, 7, 5), (0, 1, 3, 2)])
        if back:
            faces.append((1, 0, 4, 5))
        self.add(v, faces, finish)

    def ring(self, cx, cy, rings, sides, finish, phase=0.0, cap=True):
        """A lathe: rings of (z, r) about (cx, cy)."""
        v = [(cx + r * math.cos(phase + math.tau * i / sides), cy + r * math.sin(phase + math.tau * i / sides), z)
             for z, r in rings for i in range(sides)]
        f = []
        for k in range(len(rings) - 1):
            a, b = k * sides, (k + 1) * sides
            f += [(a + i, a + (i + 1) % sides, b + (i + 1) % sides, b + i) for i in range(sides)]
        if cap and rings[-1][1] > 1e-6:
            f.append(tuple(range(len(v) - sides, len(v))))
        self.add(v, f, finish)

    def prism(self, ring, z0, z1, finish, top=True, bottom=False, bands=()):
        """A counter-clockwise ring extruded from z0 to z1; bands: [(z, finish)] change the walls' finish from z up."""
        n = len(ring)
        cuts = [z0] + [z for z, _ in bands] + [z1]
        tones = [finish] + [f for _, f in bands]
        for k in range(len(cuts) - 1):
            v = [(x, y, z) for z in (cuts[k], cuts[k + 1]) for x, y in ring]
            self.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tones[k])
        if top:
            self.add([(x, y, z1) for x, y in ring], [tuple(range(n))], finish if not bands else tones[-1])
        if bottom:
            self.add([(x, y, z0) for x, y in ring], [tuple(reversed(range(n)))], finish)

    def loft(self, lower, upper, z0, z1, finish, top=True):
        """Walls from one ring at z0 to another of as many points at z1 (a mansard), with a lid."""
        n = len(lower)
        v = [(x, y, z0) for x, y in lower] + [(x, y, z1) for x, y in upper]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if top:
            f.append(tuple(range(n, 2 * n)))
        self.add(v, f, finish)

    def band(self, outer, inner, z0, z1, finish, bottom=False):
        """A wall ring between two rings of as many points (a parapet): outer face, inner face, top (and its underside: a course
        projecting over a wall a rider looks up at)."""
        n = len(outer)
        v = [(x, y, z) for z in (z0, z1) for x, y in outer] + [(x, y, z) for z in (z0, z1) for x, y in inner]
        o, i_ = 0, 2 * n
        f = [(o + i, o + (i + 1) % n, o + n + (i + 1) % n, o + n + i) for i in range(n)]
        f += [(i_ + (i + 1) % n, i_ + i, i_ + n + i, i_ + n + (i + 1) % n) for i in range(n)]
        f += [(o + n + i, o + n + (i + 1) % n, i_ + n + (i + 1) % n, i_ + n + i) for i in range(n)]
        if bottom:
            f += [(o + (i + 1) % n, o + i, i_ + i, i_ + (i + 1) % n) for i in range(n)]
        self.add(v, f, finish)

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)


def frame_of(a, b):
    """(frame, length): frame(x, d, z) is x metres along a -> b, d metres out (the outward side of a counter-clockwise ring)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    tx, ty = dx / length, dy / length
    nx, ny = ty, -tx
    return (lambda x, d, z: (a[0] + tx * x + nx * d, a[1] + ty * x + ny * d, z)), length


def inset(ring, d):
    """The ring moved d metres inward along its corners' mitres (None when an edge would turn over)."""
    n = len(ring)
    out = []
    for i in range(n):
        p0, p1, p2 = ring[i - 1], ring[i], ring[(i + 1) % n]
        e0 = (p1[0] - p0[0], p1[1] - p0[1])
        e1 = (p2[0] - p1[0], p2[1] - p1[1])
        l0, l1 = math.hypot(*e0), math.hypot(*e1)
        n0 = (-e0[1] / l0, e0[0] / l0)   # inward normals of a counter-clockwise ring
        n1 = (-e1[1] / l1, e1[0] / l1)
        bx, by = n0[0] + n1[0], n0[1] + n1[1]
        c = bx * n0[0] + by * n0[1]
        if c < .35:
            return None
        out.append((p1[0] + bx / c * d, p1[1] + by / c * d))
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        c, e = out[i], out[(i + 1) % n]
        if (b[0] - a[0]) * (e[0] - c[0]) + (b[1] - a[1]) * (e[1] - c[1]) <= .05:
            return None
    return out


def offset(ring, ds):
    """The counter-clockwise ring with edge i (ring[i] -> ring[i + 1]) moved ds[i] metres outward, each corner where its two moved
    edges meet: a cornice that projects on the free edges and stays in the wall plane on a party wall. Near-parallel neighbours
    take the smaller move. None where inset() would turn an edge over."""
    if inset(ring, -max(ds)) is None or inset(ring, -min(ds)) is None:
        return None
    n = len(ring)
    normals = []
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]
        length = math.hypot(bx - ax, by - ay)
        normals.append(((by - ay) / length, -(bx - ax) / length))
    out = []
    for i in range(n):
        (n0x, n0y), d0 = normals[i - 1], ds[i - 1]
        (n1x, n1y), d1 = normals[i], ds[i]
        det = n0x * n1y - n0y * n1x
        if abs(det) < .05:   # (near) parallel: a straight run, or a step the smaller move keeps flush
            d = min(d0, d1)
            ux, uy = (n0x + n1x) / 2 * d, (n0y + n1y) / 2 * d
        else:                # u . n0 = d0, u . n1 = d1
            ux, uy = (d0 * n1y - d1 * n0y) / det, (n0x * d1 - n1x * d0) / det
        out.append((ring[i][0] + ux, ring[i][1] + uy))
    return out


def inside(p, ring):
    """Is the point in the ring (even-odd)?"""
    x, y = p[0], p[1]
    c = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


def to_ring(p, ring):
    """The point's distance to the ring's outline."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
    return best


def clear(part, frame, xs, d):
    """Do these points d out from an edge all stand outside the buildings beside the part (its neighbours, the terrace's other
    parts)?"""
    return not any(inside(frame(x, d, 0), r) for x in xs for r in part.others)


def free_spans(part, frame, e0, e1, d):
    """The runs from e0 to e1 along an edge whose probes d out, every 0.25 m, stand clear of the buildings beside the part (each
    longer than 0.6 m, from its first clear probe to its last)."""
    ok = [clear(part, frame, (x,), d) for x in (e0 + k * .25 for k in range(int((e1 - e0) / .25) + 1))]
    spans, start = [], None
    for k, c in enumerate(ok + [False]):
        x = e0 + k * .25
        if c and start is None:
            start = x
        elif not c and start is not None:
            if x - .25 - start > .6:
                spans.append((start, x - .25))   # (the last clear probe: the edge's last one, not e1 - 0.25, at its end)
            start = None
    return spans


def past_corners(ring, i, party, a, b, length, out):
    """The ends (x, slant: box()'s) of a cornice's free run a..b along party edge i: an end at a convex corner of a free edge,
    whose own cornice projects `out`, runs on past it to that edge's cornice plane 1 cm further out, so the two meet with no bite
    out of the corner and share no face. Corners from 2.9 degrees (offset()'s mitre bound, |det| >= .05, below which it takes the
    smaller move) to 150: at a shallow one the next edge's band only tapers out from the party edge's line (Cumberland part 3's
    edge 10, 4.3 degrees: a 0.43 m deep, 5 m long notch), and the run-on fills it along that edge's plane."""
    def turn(p, q, r):
        u, v = (q[0] - p[0], q[1] - p[1]), (r[0] - q[0], r[1] - q[1])
        return math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
    n, d = len(ring), out + .01
    convex = lambda t: math.sin(t) >= .05 and math.cos(t) > -.87   # (2.9 to 150 degrees)
    # ponytail: no cap at the next edge's length; every run-on fits (the longest, Cumberland's 7.0 m, on a 9.1 m edge): cap it
    # if a survey change makes one outrun its edge (2.9 degrees: up to 10 m)
    (x0, s0), (x1, s1) = (a, 0.0), (b, 0.0)
    t = turn(ring[i - 1], ring[i], ring[(i + 1) % n])
    if a < .125 and (i - 1) % n not in party and convex(t):
        x0, s0 = -d / math.sin(t), 1 / math.tan(t)
    t = turn(ring[i], ring[(i + 1) % n], ring[(i + 2) % n])
    if b > length - .25 and (i + 1) % n not in party and convex(t):
        x1, s1 = length + d / math.sin(t), -1 / math.tan(t)
    return x0, x1, (s0, s1)


def ccw(ring):
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))
    return ring if area > 0 else ring[::-1]


# ---- architectural pieces --------------------------------------------------------------------------------------------------

def column(m, cx, cy, z0, z1, r, order, finish="stucco", plinth=True):
    """A column standing at z0 with its abacus' top at z1: base, a shaft tapering to 0.85 r, the order's capital."""
    cap = {"corinthian": 2.3 * r, "ionic": 1.0 * r, "doric": .9 * r}[order]
    zb = z0
    if plinth:
        m.box(lambda x, d, z: (cx + x, cy + d, z), -1.25 * r, 1.25 * r, -1.25 * r, 1.25 * r, z0 - .05, z0 + .45 * r, finish, back=True)
        zb = z0 + .45 * r
    shaft_top = z1 - cap
    rings = [(zb - .02, 1.18 * r), (zb + .5 * r, 1.18 * r), (zb + .5 * r, r), (shaft_top, .85 * r)] if order != "doric" else \
        [(zb - .02, r), (shaft_top, .8 * r)]
    m.ring(cx, cy, rings, 12, finish, cap=False)
    if order == "corinthian":   # the bell of acanthus, then the abacus
        m.ring(cx, cy, [(shaft_top - .02, .86 * r), (shaft_top + .5 * cap, 1.05 * r), (z1 - .3 * r, 1.25 * r)], 12, finish)
    elif order == "ionic":      # the volutes
        m.box(lambda x, d, z: (cx + x, cy + d, z), -1.45 * r, 1.45 * r, -.75 * r, .75 * r, shaft_top - .02, z1 - .25 * r, finish, back=True)
    else:                       # the echinus
        m.ring(cx, cy, [(shaft_top - .02, .82 * r), (z1 - .3 * r, 1.12 * r)], 12, finish)
    m.box(lambda x, d, z: (cx + x, cy + d, z), -1.3 * r, 1.3 * r, -1.3 * r, 1.3 * r, z1 - .32 * r, z1, finish, back=True)


def figure(m, cx, cy, z0, h, finish="stone"):
    """A standing statue for a pediment or parapet: plinth, robed body, shoulders, head."""
    f = lambda x, d, z: (cx + x, cy + d, z)
    m.box(f, -.32 * h / 2, .32 * h / 2, -.32 * h / 2, .32 * h / 2, z0 - .05, z0 + .1 * h, finish, back=True)
    m.ring(cx, cy, [(z0 + .1 * h - .02, .17 * h), (z0 + .72 * h, .12 * h), (z0 + .8 * h, .1 * h)], 8, finish)
    m.ring(cx, cy, [(z0 + .79 * h, .055 * h), (z0 + .88 * h, .075 * h), (z0 + .98 * h, .05 * h), (z0 + h, .0)], 8, finish, cap=False)


def pediment(m, frame, x0, x1, d0, d1, z, rise, finish="stucco", tympanum="shade"):
    """A pediment over x0..x1 from d0 (in the wall) to d1, its base at z: a raking cornice over a recessed tympanum."""
    mid = (x0 + x1) / 2
    z -= .02
    v = [frame(x0, d0, z), frame(x1, d0, z), frame(mid, d0, z + rise), frame(x0, d1, z), frame(x1, d1, z), frame(mid, d1, z + rise)]
    m.add(v, [(3, 4, 5), (0, 3, 5, 2), (4, 1, 2, 5), (0, 1, 4, 3)], finish)
    # the tympanum: a shaded triangle just proud of the front, inside the raking cornice
    t = [frame(x0 + .9, d1 - .3, z + .25), frame(x1 - .9, d1 - .3, z + .25), frame(mid, d1 - .3, z + rise - .45),
         frame(x0 + .9, d1 + .02, z + .25), frame(x1 - .9, d1 + .02, z + .25), frame(mid, d1 + .02, z + rise - .45)]
    m.add(t, [(3, 4, 5), (0, 3, 5, 2), (4, 1, 2, 5)], tympanum)
    return mid, z + rise


class Part:
    """One block of a terrace: its survey, its composition, its storey heights."""

    def __init__(self, data, comp):
        self.d, self.c = data, comp
        g, top = data["ground"], data["top"]
        storeys = comp["storeys"]
        nominal = sum(FLOORS[:storeys]) + ENTAB
        attic = {"mansard": MANSARD, "storey": ATTIC + PARAPET, "none": LOW_ROOF}[comp["attic"]]
        self.s = max(.75, min(1.35, (top - g - attic) / nominal))
        s = self.s
        self.g, self.top = g, top
        self.levels = [g + .9 * s]               # the raised ground floor
        z = g + FLOORS[0] * s
        self.podium = z                          # the first floor: top of the podium
        for h in FLOORS[1:storeys]:
            self.levels.append(z)
            z += h * s
        self.cornice = z                         # the main entablature's foot
        self.ent = z + ENTAB * s                 # its top
        self.wall = self.ent + (ATTIC * s if comp["attic"] == "storey" else 0.0)
        self.heights = [FLOORS[0] * s - .9 * s] + [h * s for h in FLOORS[1:storeys]]


def half_disc(m, frame, x, zc, r, d, finish):
    """A front-facing half-disc d out from an edge, centred at x, zc, 6 segments: a niche's head, or an arched window's glass or
    rim."""
    pts = [(x + r * math.cos(math.pi * q / 6), zc + r * math.sin(math.pi * q / 6)) for q in range(7)]
    m.add([frame(u, d, z) for u, z in pts] + [frame(x, d, zc)], [(7, q, q + 1) for q in range(6)], finish, fixed=True)


def toward(frame, x, d, z):
    """A direction in an edge's frame (x along it, d out, z up) as a world vector."""
    o, p = frame(0, 0, 0), frame(x, d, z)
    return tuple(b - a for a, b in zip(o, p))


def arch_head(m, frame, c0, c1, spring, top, t, finish="stucco", n=8):
    """The masonry over a round-arched opening from c0 to c1 in a screen from -t to t: its two faces, each fanned from its top
    corners to the semicircle springing at `spring`, and the soffit in n strips."""
    r, mid = (c1 - c0) / 2, (c0 + c1) / 2
    arc = [(mid - r * math.cos(math.pi * q / n), spring + r * math.sin(math.pi * q / n)) for q in range(n + 1)]
    for d in (-t, t):
        out = toward(frame, 0, d, 0)
        for q in range(n):
            u, z = (c0, top) if q < n / 2 else (c1, top)
            m.face([frame(u, d, z), frame(arc[q][0], d, arc[q][1]), frame(arc[q + 1][0], d, arc[q + 1][1])], finish, out)
        m.face([frame(c0, d, top), frame(arc[n // 2][0], d, arc[n // 2][1]), frame(c1, d, top)], finish, out)
    for (u0, z0), (u1, z1) in zip(arc, arc[1:]):   # the soffit, facing the arch's centre
        m.face([frame(u0, -t, z0), frame(u1, -t, z1), frame(u1, t, z1), frame(u0, t, z0)], finish,
               toward(frame, mid - (u0 + u1) / 2, 0, spring - (z0 + z1) / 2))


def round_head(m, frame, x, zr, rr, zg, rg):
    """A semicircular head over an opening at x: a half-disc of glass (centre height zg, radius rg) 1.5 cm in front of its painted
    rim (zr, rr)."""
    half_disc(m, frame, x, zr, rr, .015, "bar")
    half_disc(m, frame, x, zg, rg, .03, "glass")


def flat_sash(m, frame, x, w, zb, zt):
    """A side or rear sash, flat on its wall: a painted frame 1.5 mm proud, the glass on it and the glazing bars on that, the
    meeting rail either side of the upright bar (each face 1.5 mm from the one under it: QA's contact, not z-fighting); 10 triangles,
    as many as the plain glazed box it replaces."""
    m.quad(frame, x - w / 2 - .12, x + w / 2 + .12, .0015, zb - .12, zt + .16, "bar")
    m.quad(frame, x - w / 2, x + w / 2, .003, zb, zt, "glass")
    m.quad(frame, x - .03, x + .03, .0045, zb + .01, zt - .01, "bar")
    for u0, u1 in ((x - w / 2 + .01, x - .03), (x + .03, x + w / 2 - .01)):
        m.quad(frame, u0, u1, .0045, (zb + zt) / 2 - .035, (zb + zt) / 2 + .035, "bar")


def windows(m, frame, length, part, front):
    """Sash windows along one edge: every PITCH, a storey's height apart (on a free portico's porch, the ground floor's on its
    face). Returns the slots' centres."""
    n = int(length / PITCH)
    if n < 1:
        return []
    xs = [(k + .5) * length / n for k in range(n)]
    floors = list(zip(part.levels, part.heights))
    if part.c["attic"] == "storey":
        floors.append((part.ent, part.wall - part.ent))
    skip = getattr(part, "skip", {}).get(id(frame), [])
    porches = getattr(part, "porches", {}).get(id(frame), [])
    on_porch = lambda x, d, z: frame(x, d + PORCH, z)
    for k, (z, h) in enumerate(floors):
        ground = k == 0
        piano = k == 1
        attic = z >= part.ent - .01
        frac = .62 if ground else .7 if piano else .5 if attic else .6
        w = 1.1 if piano else 1.0 if not attic else .95
        zb = z + (.55 if piano else .75 if not attic else .55) * part.s
        zt = min(zb + frac * h, z + h - .45)
        for j, x in enumerate(xs):
            if any(abs(x - q) < r for q, r in skip):
                continue
            if not front:
                flat_sash(m, frame, x, w, zb, zt)
                continue
            f = frame
            if ground and any(a < x < b for a, b in porches):   # under a free portico: on its porch's face (none at its ends)
                if not any(a + w / 2 + .5 < x < b - w / 2 - .5 for a, b in porches):
                    continue
                f = on_porch
            # the first window of each house, its steps clear
            elif ground and part.c.get("doors") and j % 3 == 0 and clear(part, frame, (x - .9, x + .9), AREA + .4):
                door(m, frame, x, part, zt)
                part.doors.setdefault(id(frame), []).append(x)
                continue
            arched = ground and part.c.get("ground_heads") == "arched"
            top = zt - w / 2 if arched else zt   # a semicircular head springs from the sash's top, its crown at zt
            if arched:   # the surround stops at the springing, open on top (its top would lie in the glass box's)
                m.box(f, x - w / 2 - .12, x + w / 2 + .12, -.06, .015, zb - .12, top, "bar", keep="x")
            else:
                m.box(f, x - w / 2 - .12, x + w / 2 + .12, -.06, .015, zb - .12, zt + .16, "bar")        # surround
            m.box(f, x - w / 2, x + w / 2, -.06, .03, zb, top, "glass")                                  # glass
            m.box(f, x - .03, x + .03, -.06, .05, zb + .01, top - .01, "bar", keep="x")                  # glazing bar
            m.box(f, x - w / 2 + .01, x + w / 2 - .01, -.06, .056, (zb + top) / 2 - .035, (zb + top) / 2 + .035, "bar", keep="z")
            m.box(f, x - w / 2 - .26, x + w / 2 + .26, -.06, .13, zb - .2, zb - .1, "stucco")          # sill
            if arched:
                round_head(m, f, x, top, w / 2 + .12, top, w / 2)
            elif piano or (ground and part.c["ground"] not in ("rusticated", "engaged", "plain")):   # engaged: the entablature heads them
                m.box(f, x - w / 2 - .3, x + w / 2 + .3, -.06, .17, zt + .2, zt + .36, "stucco")      # cornice hood
                if piano and part.c.get("hoods") == "pediment":
                    pediment(m, f, x - w / 2 - .3, x + w / 2 + .3, -.06, .17, zt + .36, .42, "stucco", "stucco")
    return xs


def door(m, frame, x, part, zt):
    """A front door in a ground-floor window's slot, as the list entries describe them: a black panelled leaf under a fanlight in a
    painted architrave, a cornice head (none under an engaged order's entablature), and a flight of steps from the pavement over the
    basement area to the raised ground floor (inside a colonnade or arcade, from its floor).
    The leaf and the fanlight are faces 1.5 mm proud of the architrave (QA: in contact, not z-fighting)."""
    floor, kind = part.levels[0], part.c["ground"]
    if part.c.get("door_heads") == "arched":   # a semicircular fanlight in a round-headed architrave, its crown a square one's top
        spring = zt - .59
        m.box(frame, x - .75, x + .75, -.06, .02, floor - .05, spring, "bar", keep="x")   # architrave (its head goes on round)
        half_disc(m, frame, x, spring, .75, .02, "bar")
        m.quad(frame, x - .55, x + .55, .0215, floor, spring - .07, "iron")                 # the door
        half_disc(m, frame, x, spring, .55, .0215, "glass")                                  # its fanlight
        m.quad(frame, x - .03, x + .03, .023, spring, spring + .53, "bar")                   # the fanlight's glazing
    else:
        m.box(frame, x - .75, x + .75, -.06, .02, floor - .05, zt + .16, "bar")             # architrave
        m.quad(frame, x - .55, x + .55, .0215, floor, zt - .62, "iron")                      # the door
        m.quad(frame, x - .55, x + .55, .0215, zt - .55, zt, "glass")                        # its fanlight
        m.quad(frame, x - .03, x + .03, .023, zt - .55, zt, "bar")                           # the fanlight's glazing
        m.quad(frame, x - .55, x + .55, .023, zt - .3, zt - .25, "bar")
    if kind != "engaged":
        m.box(frame, x - .85, x + .85, -.06, .22, zt + .16, zt + .34, "stucco")        # cornice head
    if any(a < x < b for a, b in part.porches.get(id(frame), [])):
        return
    if kind in ("colonnade", "arcade"):   # up from the colonnade's or arcade's floor, clear of its columns and piers
        steps(m, frame, x, .7, floor, part.g + .15, 1.2, part.g - .95)
    else:                                 # down over the basement area to the pavement, within its 1.83 m
        steps(m, frame, x, .8, floor, part.g, AREA + .38, part.g - .95)


def steps(m, frame, x, half, top, low, d1, foot):
    """A flight of steps centred at x, `half` wide either side, out from the wall: its landing at the door at `top`, then risers of
    about 0.17 m down to the last tread's nosing d1 out, a riser over `low` (the pavement, a colonnade's floor). Stone treads,
    shaded stone risers, stucco cheeks, all down to `foot` (under the ground, which the terrain may lower)."""
    n = max(2, round((top - low) / .17))
    rise = (top - low) / n
    going = min(.3, (d1 - .66) / (n - 1))   # (the landing keeps 0.6 m before the door)
    up, out = toward(frame, 0, 0, 1), toward(frame, 0, 1, 0)
    for k in range(n):
        a, b = (-.06 if k == 0 else d1 - (n - k) * going), d1 - (n - 1 - k) * going
        z = top - k * rise
        zr = z - rise if k < n - 1 else foot   # its riser, down to the next tread (the last to the foot)
        m.face([frame(x - half, a, z), frame(x + half, a, z), frame(x + half, b, z), frame(x - half, b, z)], "stone", up)
        m.face([frame(x - half, b, zr), frame(x + half, b, zr), frame(x + half, b, z), frame(x - half, b, z)], "shade", out)
        for u in (x - half, x + half):
            m.face([frame(u, a, foot), frame(u, b, foot), frame(u, b, z), frame(u, a, z)], "stucco", toward(frame, u - x, 0, 0))


def railing(m, frame, x0, x1, d, z, ends=(None, None)):
    """Cast-iron area railings from x0 to x1, d out, standing at z: a bottom and a top rail and a spearheaded bar every 0.25 m (one
    front-facing spike each, cheap at riding distance). ends: at each end, None for a rail back to the wall (it meets nothing else),
    else how far to run on (into a landing, a porch, the next edge's railing)."""
    a, b = x0 - (ends[0] or 0.0), x1 + (ends[1] or 0.0)
    if b - a < .5:
        return
    for zr in (z + .08, z + .95):
        m.box(frame, a, b, d - .02, d + .02, zr, zr + .05, "iron", keep="z")
    lo, hi = max(x0, a), min(x1, b)   # (a concave corner's run-on is negative: the rail stops short)
    n = max(1, int((hi - lo - .1) / .25))
    for k in range(n):
        x = lo + .05 + (k + .5) * (hi - lo - .1) / n
        m.add([frame(x - .022, d, z + .02), frame(x + .022, d, z + .02), frame(x, d, z + 1.15)], [(0, 1, 2)], "iron", fixed=True)
    for x, e in zip((a, b), ends):
        if e is None:   # a return to the wall, inside the rail (no shared faces)
            for zr in (z + .09, z + .96):
                m.box(frame, x - .02, x + .02, -.04, d, zr, zr + .03, "iron")


def area_railings(m, frame, length, part, z, ends):
    """The front's area railings at AREA - 0.15 m, broken by each door's steps and each free portico's porch (running into them)."""
    d = AREA - .15
    gaps = sorted([(x - .8, x + .8) for x in part.doors.get(id(frame), [])] + part.porches.get(id(frame), []) +
                  [(x - .3, x + .3) for x in (k * .25 for k in range(int(length / .25) + 1))
                   if not clear(part, frame, (x,), d) or not clear(part, frame, (x,), .3)])   # (and its returns to the wall)
    x, start = (0.0, ends[0]) if ends[0] is not None else (.3, None)
    for g0, g1 in gaps:
        if g1 <= x:
            continue
        railing(m, frame, x, max(x, g0), d, z, (start, .05))
        x, start = g1, .05
    railing(m, frame, x, length if ends[1] is not None else length - .3, d, z, (start, ends[1]))


def balustrade(m, frame, x0, x1, d0, d1, z, h=PARAPET):
    """A balustrade from x0 to x1 standing at z: plinth, balusters every 0.42 m in front of a shaded screen, coping."""
    if x1 - x0 < .6:
        return
    m.box(frame, x0, x1, d0, d1, z - .05, z + .18, "stucco")
    m.box(frame, x0 + .05, x1 - .05, d0 + .08, d1 - .08, z + .17, z + h - .12, "shade")
    n = int((x1 - x0 - .3) / .42)
    for k in range(n):
        x = x0 + .15 + (k + .5) * (x1 - x0 - .3) / n
        m.box(frame, x - .09, x + .09, d1 - .16, d1 - .02, z + .16, z + h - .11, "stucco", keep="x")
    m.box(frame, x0, x1, d0 - .02, d1 + .03, z + h - .13, z + h, "stucco")


def snap(xs, length):
    """Positions moved onto the piers between window slots (windows() spaces them), unless two would share one."""
    n = int(length / PITCH)
    if n < 2:
        return xs
    piers = [k * length / n for k in range(1, n)]
    out = [min(piers, key=lambda q: abs(q - x)) for x in xs]
    return out if len(set(out)) == len(out) else xs


def portico(m, frame, length, part, x, w, f):
    """Giant columns on the podium from the first floor to the cornice (from the ground: "full"); the entablature breaks forward; a
    pediment and statues. Behind free columns the wall is in shade, so the portico reads deep in the sun."""
    cols, free = f["cols"], f.get("free", False)
    order = f.get("order") or part.c.get("order", "corinthian")
    foot = part.g + .02 if f.get("full") else part.podium
    hc = part.cornice - foot
    r = min(.5, hc / 20)
    depth = PORCH - .25 if free else .05
    cd = depth - 1.3 * r - .15 if free else r * .25
    x0, x1 = x - w / 2, x + w / 2
    if free:   # the podium projects under a free portico: a porch on the ground floor (its face PORCH out: the windows go on it)
        m.box(frame, x0 - .2, x1 + .2, -.06, depth + .25, part.g - 1.0, part.podium, "rustic")
        balustrade(m, frame, x0 - .15, x1 + .15, depth - .2, depth + .2, part.podium - .02, .8)
        m.quad(frame, x0 + .1, x1 - .1, .0015, part.podium + .05, part.cornice - .05, "shade")   # the recess behind the columns
        part.porches.setdefault(id(frame), []).append((x0 - .2, x1 + .2))
    cols = max(2, min(cols, int((w - 1.4) / (2.6 * r + .3)) + 1))   # never closer than their plinths
    xs = [x0 + .7 + i * (w - 1.4) / (cols - 1) for i in range(cols)]
    if not free:
        xs = snap(xs, length)
        x0, x1 = min(xs) - .7, max(xs) + .7
    if f.get("pediment"):
        part.nodormer.setdefault(id(frame), []).append((x0 - .35, x1 + .35))
    for cx in xs:
        p = frame(cx, cd, 0)
        column(m, p[0], p[1], foot + (.0 if free else .02), part.cornice, r, order)
    m.box(frame, x0 - .25, x1 + .25, -.06, depth + .32, part.cornice - .01, part.ent + .08, "stucco")   # entablature
    m.box(frame, x0 - .35, x1 + .35, -.06, depth + .48, part.ent - .25, part.ent + .1, "stucco")       # its cornice
    if not free:
        part.skip.setdefault(id(frame), []).extend((cx, 1.3 * r + .62) for cx in xs)
    if f.get("pediment"):
        apex = pediment(m, frame, x0 - .35, x1 + .35, -1.5, depth + .45, part.ent + .1, .13 * (w + .7))
        for i in range(f.get("statues", 0)):   # acroteria: one on the apex, one on each end
            px = (x0, apex[0], x1)[i] if f["statues"] == 3 else apex[0]
            pz = apex[1] - .05 if px == apex[0] else part.ent + .1
            p = frame(px, depth - .2, 0)
            figure(m, p[0], p[1], pz, 2.2 * part.s)
    return xs


def pilasters(m, frame, length, part, x, w, n, pair=False):
    """Giant pilasters from the first floor to the cornice, on the piers between windows; paired at a pavilion's angles."""
    n = max(1, min(n, int(w / PITCH) + 1))   # a feature squeezed onto a short edge keeps them a window apart
    xs = snap([x] if n == 1 else [x - w / 2 + i * w / (n - 1) for i in range(n)], length)
    half, cap = (.26, .3) if pair else (.36, .46)
    for px in xs:
        for q in ((px - .34, px + .34) if pair else (px,)):
            m.box(frame, q - half, q + half, -.06, .24, part.podium + .1, part.cornice - .1, "stucco")
            m.box(frame, q - cap, q + cap, -.06, .32, part.cornice - .45, part.cornice + .0, "stucco")
            m.box(frame, q - cap + .02, q + cap - .02, -.06, .3, part.podium + .02, part.podium + .32, "stucco")
    part.skip.setdefault(id(frame), []).extend((q, (.64 if pair else .46) + .6) for q in xs)


def pavilion(m, frame, length, part, x, w, f):
    x0, x1 = x - w / 2, x + w / 2
    part.solid.setdefault(id(frame), []).append((x0 - .3, x1 + .3))   # the parapet is solid there (an attic stands on it)
    plain = not f.get("pilasters", True)
    if not plain:
        pilasters(m, frame, length, part, x0 + .6, 0, 1, pair=True)
        pilasters(m, frame, length, part, x1 - .6, 0, 1, pair=True)
    if part.c["attic"] == "mansard":   # a raised attic over the pavilion, its own cornice and blocking course
        m.box(frame, x0, x1, -4.0, .08, part.ent - .05, part.ent + 2.6 * part.s, "stucco")
        m.box(frame, x0 - .15, x1 + .15, -4.15, .3, part.ent + 2.6 * part.s - .3, part.ent + 2.6 * part.s + .05, "stucco")
        if plain:   # a plain advanced block's attic storey: its windows over the slots below
            n = int(length / PITCH)
            for x in ((k + .5) * length / n for k in range(n)):
                if x0 + .6 < x < x1 - .6:
                    m.box(frame, x - .5, x + .5, .02, .12, part.ent + .45 * part.s, part.ent + 2.0 * part.s, "glass")
    if f.get("pediment"):
        pediment(m, frame, x0, x1, -1.0, .4, part.wall + .05, .13 * w)


def ground_floor(m, frame, length, part, xs, jz=0.0, ends=(None, None)):
    """The ground floor's treatment in front of the wall, the balcony or string course over it, and the area railings (in a
    colonnade, between its column pairs, open before each door)."""
    kind = part.c["ground"]
    e0, e1 = .02, length - .02           # continuous elements stop short of a neighbouring wall's plane
    z0, z1 = part.g + jz, part.podium + jz   # jz: a centimetre or two per edge, so elements meeting at a corner never share a face
    if kind in ("loggia", "arcade", "colonnade") and length > 3.0:
        depth = {"loggia": 2.4, "arcade": 2.2, "colonnade": 2.6}[kind]
        m.box(frame, e0, e1, -.06, depth + .1, z0 - 1.2, z0 + .15, "stone")                           # its floor
        top = z1 - .02
        beam = .75 * part.s
        posts = [(a + b) / 2 for a, b in zip(xs, xs[1:])]   # on the piers between windows; the corners stay open
        for i, px in enumerate(posts):
            p = frame(px, depth - .45, 0)
            if kind == "arcade":
                m.box(frame, px - .38, px + .38, depth - .85, depth - .05, z0 + .15, top - beam + .02, "rustic", back=True)
            elif kind == "loggia":
                column(m, p[0], p[1], z0 + .15, top - beam + .02, .32, "doric", plinth=False)
            else:   # coupled Ionic columns on square plinths
                for q in (-.42, .42):
                    p = frame(px + q, depth - .45, 0)
                    column(m, p[0], p[1], z0 + .15, top - beam + .02, .26, "ionic")
        if kind == "arcade":   # segmental arches: the haunches between the piers
            for a, b in zip(posts, posts[1:]):
                m.box(frame, a + .38, b - .38, depth - .85, depth - .05, top - beam - .55, top - beam + .03, "rustic")
        m.box(frame, e0, e1, -.06, depth + .02, top - beam, top, "stucco")                             # entablature
        m.box(frame, e0 + .03, e1 - .03, depth + .02 - .3, depth + .18, top - .25, top + .04, "stucco")
        balustrade(m, frame, e0, e1, depth - .35, depth + .1, top + .02, .9)
        if kind == "colonnade" and part.c.get("railings"):   # Park Crescent: "area railings in the intercolumniations"
            doors = part.doors.get(id(frame), [])
            for a, b in zip(posts, posts[1:]):
                if not any(a < x < b for x in doors):
                    railing(m, frame, a + .72, b - .72, depth - .45, z0 + .15, (.05, .05))
        return
    # where a neighbour stands against the front, the string course and the balcony stop at it (probes 0.8 m out, every 0.25 m)
    spans = free_spans(part, frame, e0, e1, .8) if id(frame) in part.party_frames else [(e0, e1)]
    if kind == "engaged":
        posts = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
        for px in posts:
            if any(a < px < b for a, b in spans):
                p = frame(px, .08, 0)
                column(m, p[0], p[1], z0 + .3, z1 - .5, .3, "ionic")
        for a, b in spans:
            m.box(frame, a, b, -.06, .4, z1 - .52, z1 - .05, "stucco")
    else:   # a string course over the ground floor
        for a, b in spans:
            m.box(frame, a, b, -.06, .2, z1 - .28, z1 - .04, "stucco")
    # a continuous cast-iron balcony
    if part.c.get("balcony") and length > 2:
        for a, b in spans:
            m.box(frame, a, b, -.06, .72, z1 - .02, z1 + .12, "stucco")
            m.box(frame, a, b, .62, .68, z1 + .95, z1 + 1.01, "iron", keep="z")
            m.box(frame, a, b, .62, .68, z1 + .16, z1 + .22, "iron", keep="z")
            n = max(1, int((b - a) / .9))
            for k in range(n):
                x = a + (k + .5) * (b - a) / n
                m.box(frame, x - .025, x + .025, .63, .67, z1 + .11, z1 + .96, "iron", keep="x")
    if part.c.get("railings") and length > 2:
        area_railings(m, frame, length, part, part.g - .02 + jz, ends)


def run_on(u, v, d):
    """How far a railing d out from an edge runs past its end to meet the next edge's (the turn from direction u to v): the corner
    of their offset lines (plus 3 cm, so they cross); None (a return to the wall instead) at a sharp corner."""
    turn = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
    return d * math.tan(turn / 2) + .03 if abs(turn) < math.radians(100) else None


def facade(m, part):
    """Dress one part: walls, front, roof."""
    d = part.d
    ring = [tuple(p) for p in d["footprint"]]
    part.skip, part.solid, part.doors, part.porches, part.nodormer, part.slots = {}, {}, {}, {}, {}, []
    m.prism(ring, d["base"] - .3, part.wall, "stucco" if part.c["ground"] == "plain" else "rustic", bands=[(part.podium - .3, "stucco")])
    # entablature band round the whole block (cornice over the frieze) and the parapet; where an edge meets a neighbour (a probe
    # 0.6 m out, every metre along it, in another building) the cornice stays in the wall's plane, so nothing stands in it
    n = len(ring)
    party = set()
    for i in range(n):
        frame, length = frame_of(ring[i], ring[(i + 1) % n]) if math.dist(ring[i], ring[(i + 1) % n]) > 1e-6 else (None, 0)
        if frame and not clear(part, frame, [length * (k + .5) / max(1, round(length)) for k in range(max(1, round(length)))] +
                               [0.0, length], .6):
            party.add(i)
    part.party_frames = set()
    out = offset(ring, [.02 if i in party else .45 for i in range(n)])
    inn = inset(ring, .05)
    if out and inn:
        m.band(out, inn, part.cornice + .55 * part.s, part.ent + .02, "stucco")
    par_o, par_i = inset(ring, -.02), inset(ring, .32)
    if par_o and par_i:
        m.band(par_o, par_i, part.wall - .05, part.wall + PARAPET, "stucco")
    fronts = {tuple(map(tuple, e)) for e in d["front"]}
    # features along the front: cumulative length
    edges = [tuple(map(tuple, e)) for e in d["front"]]
    lengths = [math.dist(a, b) for a, b in edges]
    total = sum(lengths)
    frames = {}
    for e in edges:
        frames[e] = frame_of(*e)
    placed = []
    for f in part.c.get("features", []):
        s = f["at"] * total
        i = 0
        while i < len(edges) - 1 and s > lengths[i]:
            s -= lengths[i]
            i += 1
        frame, length = frames[edges[i]]
        w = min(f["w"], max(1.5, length - .6))
        w = min(w, max(1.5, length - 1.4))
        x = min(max(s, w / 2 + .7), length - w / 2 - .7) if length > w + 1.4 else length / 2
        placed.append((f, frame, length, x, w))
    for f, frame, length, x, w in placed:
        if f["kind"] == "pilasters":
            pilasters(m, frame, length, part, x, w, f["n"])
        elif f["kind"] == "pavilion":
            pavilion(m, frame, length, part, x, w, f)
    for f, frame, length, x, w in placed:
        if f["kind"] == "portico":
            portico(m, frame, length, part, x, w, f)
    # on an edge only partly against a neighbour, the cornice projects along its free runs (stopping a probe short of it, running
    # on round a free corner; a centimetre higher or lower per edge, so two meeting at a corner never share a face)
    for i in party:
        frame, length = frame_of(ring[i], ring[(i + 1) % n])
        jz = .01 * (i % 3 if i < n - 1 or n % 3 != 1 else 1)   # (a ring of 3k + 1 edges: its last between a 2 and the first's 0)
        for a, b in free_spans(part, frame, 0.0, length, .6):
            if b - a > 1.0:
                x0, x1, slant = past_corners(ring, i, party, a, b, length, .45)
                m.box(frame, x0, x1, -.06, .45, part.cornice + .55 * part.s + jz, part.ent + .03 + jz, "stucco", slant=slant)
    # windows and the ground floor, edge by edge; none where a sill or a hood would stand in a neighbour
    unit = lambda e: ((e[1][0] - e[0][0]) / math.dist(*e), (e[1][1] - e[0][1]) / math.dist(*e))
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        if math.dist(a, b) < 1.0:
            continue
        e = (a, b)
        front = e in fronts
        frame, length = frames.setdefault(e, frame_of(a, b))   # (kept: the lists keyed by id(frame) must not outlive it)
        if i in party:
            part.party_frames.add(id(frame))
            k = int(length / PITCH)
            part.skip.setdefault(id(frame), []).extend(
                (x, .05) for x in ((j + .5) * length / k for j in range(k)) if not clear(part, frame, (x - .9, x, x + .9), .3))
        xs = windows(m, frame, length, part, front)
        if front:
            jz = .013 * (i % 3)
            k = edges.index(e)   # the railing runs on round a corner into the next front edge's
            ends = (run_on(unit(edges[k - 1]), unit(e), AREA - .15) if k > 0 and edges[k - 1][1] == a else None,
                    run_on(unit(e), unit(edges[k + 1]), AREA - .15) if k + 1 < len(edges) and edges[k + 1][0] == b else None)
            ground_floor(m, frame, length, part, xs, jz, ends)
            part.slots.append((frame, length, xs))
            if length > 1.5:   # the parapet's balusters on the front, in front of a shaded screen
                z = part.wall + .2 + jz
                m.box(frame, .12, length - .12, -.06, .045, z, z + PARAPET - .42, "shade")
                k = int((length - .3) / .42)
                for j in range(k):
                    x = .15 + (j + .5) * (length - .3) / k
                    if any(a0 < x < a1 for a0, a1 in part.solid.get(id(frame), [])):
                        continue
                    m.box(frame, x - .09, x + .09, -.06, .1, z - .03, z + PARAPET - .39, "stucco", keep="x")
    roof(m, part, ring)


def roof(m, part, ring):
    d = part.d
    roofring = ccw([tuple(p) for p in d["roof"]])
    if part.c["attic"] in ("mansard", "none"):   # "none": a low slate roof behind the blocking course
        upper = inset(roofring, 1.5)
        if upper:
            m.loft(roofring, upper, part.wall - .1, part.top, "slate")
        else:
            m.prism(roofring, part.wall - .1, part.top - .4, "slate")
        stack_top = part.top + 1.5
        if part.c.get("dormers") and part.c["attic"] == "mansard":
            dormers(m, part, roofring, sloped=upper is not None)
    else:
        m.prism(roofring, part.wall - .1, part.wall + .45, "lead")
        stack_top = part.wall + 2.2
    fronts = [tuple(map(tuple, e)) for e in d["front"]]
    for cx, cy in d["chimneys"]:
        a, b = min(fronts, key=lambda e: min(math.dist((cx, cy), e[0]), math.dist((cx, cy), e[1]))) if fronts else (ring[0], ring[1])
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        tx, ty = dx / L, dy / L
        f = lambda x, dd, z: (cx + tx * x + ty * dd, cy + ty * x - tx * dd, z)
        m.box(f, -.45, .45, -1.3, 1.3, part.wall - .5, stack_top, "stucco", back=True)
        for k in range(4):
            p = f(0, -.9 + .6 * k, 0)
            m.ring(p[0], p[1], [(stack_top - .05, .16), (stack_top + .55, .13)], 6, "pot")
    for x, y, h in d.get("peaks", []):   # Sussex Place's pointed domes over the canted bay-turrets
        z0 = part.wall - .2
        r = 2.1
        m.ring(x, y, [(z0, r), (part.wall + 1.0, r)], 8, "stucco", phase=math.pi / 8)
        m.ring(x, y, [(part.wall + .8, r - .1), (part.wall + 1.1, r + .15), (part.wall + 1.3, r + .15), (part.wall + 1.3, r),
                      (h - 1.6, r * .72), (h - .5, r * .3), (h, .05)], 8, "lead", phase=math.pi / 8)
        m.ring(x, y, [(h - .05, .06), (h + 1.1, .0)], 4, "iron", cap=False)


def dormers(m, part, roofring, sloped):
    """Dormers in the mansard behind the front's parapet, one over each window slot clear of the edge's ends, a pavilion's attic
    and a pediment, where the roof stands its 1.6 m behind the front: lead cheeks and top, a painted front, a glazed sash. Their
    foot stands in the flat roof inside the parapet; their back in the slope (rising 1.5 m inward), or, where the outline is too
    ragged for a slope and the mansard is upright, in its face."""
    rise = part.top - part.wall
    z1 = part.wall + min(2.0, .62 * rise, rise - .6)
    if z1 - (part.wall + PARAPET) < .6:   # nothing would show over the parapet
        return
    d0, d1 = (-3.2, -1.75) if sloped else (-1.8, -1.45)
    for frame, length, xs in part.slots:
        keep_out = part.solid.get(id(frame), []) + part.nodormer.get(id(frame), [])
        for x in xs:
            if x < 2.4 or x > length - 2.4 or any(a - .7 < x < b + .7 for a, b in keep_out):
                continue
            if max(to_ring(frame(x + u, -1.6, 0), roofring) for u in (-.65, 0, .65)) > .3:   # the roof is not behind it here
                continue
            m.box(frame, x - .65, x + .65, d0, d1, part.wall - .05, z1, "lead", keep="cap")
            m.quad(frame, x - .55, x + .55, d1 + .0015, part.wall + .5, z1 - .1, "bar")
            m.quad(frame, x - .42, x + .42, d1 + .003, part.wall + .95, z1 - .22, "glass")


def arch(m, a, b, g, s, top=None, inner=None):
    """A triumphal arch screen from a to b (the blocks' front corners, its ends inside them): an open carriage arch 5.5 m clear,
    a footway arch either side, rusticated screen walls to the blocks, paired Ionic columns flanking the carriage arch on both
    faces, the entablature and an attic. Chester Terrace's links (top: their entablature's foot, from the LiDAR; inner: the side
    their attached Corinthian columns face, +1 or -1 in the arch's frame) rise with their height and have pilasters outside; their
    carriage arch is round-headed (list entry 1271885: "round-arched vehicle entrance"), springing at 5.5 m or more."""
    frame, length = frame_of(a, b)
    if length < 7.0:
        return
    t = .9   # half the screen's thickness
    c0, c1 = (length - 5.0) / 2, (length + 5.0) / 2
    clear, top = g + 5.5, top or g + max(8.0, 9.5 * s)
    if inner:
        clear = g + max(5.5, .45 * (top - g))   # the springing: the crown 2.5 m higher, about two thirds of the way up
    f0, f1 = max(.9, c0 - 3.0), min(length - .9, c1 + 3.0)        # the footway arches' outer jambs
    for x0, x1, fin in ((-.3, f0, "rustic"), (c0 - 1.0, c0, "stucco"), (c1, c1 + 1.0, "stucco"), (f1, length + .3, "rustic")):
        m.box(frame, x0, x1, -t, t, g - 1.0, top, fin, back=True)
    for x0, x1 in ((f0, c0 - 1.0), (c1 + 1.0, f1)):              # the footway arches' heads, 3.4 m clear
        if x1 - x0 > .5:
            m.box(frame, x0 - .02, x1 + .02, -t + .02, t - .02, g + (3.4 if not inner else max(3.4, .35 * (top - g))), top - .02,
                  "stucco", back=True)
    if inner:
        arch_head(m, frame, c0, c1, clear, top - .01, t - .03)
    else:
        m.box(frame, c0 - .02, c1 + .02, -t + .03, t - .03, clear, top - .01, "stucco", back=True)
    m.box(frame, -.35, length + .35, -t - .25, t + .25, top - .02, top + s, "stucco", back=True)            # entablature
    m.box(frame, c0 - 1.6, c1 + 1.6, -t + .2, t - .2, top + s - .02, top + 2.6 * s, "stucco", back=True)  # attic
    for side in (-1, 1):
        for cx in (c0 - .5, c0 - 1.5, c1 + .5, c1 + 1.5):
            if not inner:
                p = frame(cx, side * (t + .45), 0)
                column(m, p[0], p[1], g, top, .36, "ionic")
            elif side == inner:   # attached Corinthian columns
                p = frame(cx, side * (t + .09), 0)   # (as thick as the Ionic pairs: their capitals a metre apart, their abaci
                column(m, p[0], p[1], g, top - .01, .36, "corinthian")   # a centimetre under the piers' tops, in the entablature)
            else:                 # pilasters, a cap under the entablature
                f = lambda x, d, z, side=side: frame(x, side * d, z)   # the outer face, d outward
                m.box(f, cx - .35, cx + .35, t - .02, t + .14, g, top - .45, "stucco")      # (its top inside the cap)
                m.box(f, cx - .42, cx + .42, t - .02, t + .22, top - .5, top - .01, "stucco")   # (the cap's inside the entablature)


def terrace(t):
    m = Mesh()
    data = SURVEY["terraces"][t["name"]]
    flags = {k: t[k] for k in ("dormers", "doors", "railings") if k in t}   # the terrace's, unless a part says otherwise
    parts = [Part(p, {**flags, **c, "order": c.get("order", t.get("order", "corinthian"))}) for p, c in zip(data["parts"], t["parts"])]
    for p in parts:   # the buildings beside each part: no cornice, window or railing of ours stands in them
        p.others = ([[tuple(q) for q in n["footprint"]] for n in data["neighbours"]] +
                    [[tuple(q) for q in o.d["footprint"]] for o in parts if o is not p])
        facade(m, p)
    for (i, j), a in zip(t.get("arches", []), data["arches"]):
        s = (parts[i].s + parts[j].s) / 2
        arch(m, tuple(a["a"]), tuple(a["b"]), a["ground"], s)
    for (i, j), a in zip(t.get("links", []), data["links"]):   # Chester Terrace's arches across its road
        s = (parts[i].s + parts[j].s) / 2
        frame, _ = frame_of(tuple(a["a"]), tuple(a["b"]))
        o, q = frame(0, 0, 0), frame(0, 1, 0)   # which face of the arch looks along the road to the block's middle
        inner = 1 if (q[0] - o[0]) * a["inner"][0] + (q[1] - o[1]) * a["inner"][1] > 0 else -1
        arch(m, tuple(a["a"]), tuple(a["b"]), a["ground"], s, top=a["top"] - 2.6 * s, inner=inner)
    return m, data["origin"]


def lodge(lg):
    """A park lodge: each of its outlines a stucco block to the eaves, cornice and parapet, a low hipped roof (or a flat one), a
    chimney stack, tall sash windows on every side from the sill to under the cornice (round-headed where arched), none on a wall
    against a neighbour (the survey's, within 3 m); or, at two storeys, Hanover Gate Lodge (lodge2)."""
    d = SURVEY["lodges"][lg["name"]]
    m = Mesh()
    g = d["ground"]
    others = [[tuple(q) for q in n["footprint"]] for n in d["neighbours"]]
    for footprint in d["footprints"]:
        ring = ccw([tuple(p) for p in footprint])
        if lg.get("storeys") == 2:
            lodge2(m, ring, g, d["base"], lg["blind"])
        else:
            lodge_block(m, ring, g, d["base"], d["eaves"] - g, d["top"] - g, lg.get("arched", False), lg.get("bays"),
                        stack=not lg.get("under_canopy"), others=others)
    return m, d["origin"]


# lodge2's heights over the ground, chosen (its LiDAR is canopy; _regents.LODGES): the ground storey to 4.0 m, its blocking course
# to 4.6 m (Clarence Gate Lodge's measured storey), the eaves 7.5 m, the pyramid's apex 8.8 m, the stack 10.2 m
L2_GROUND, L2_COURSE, L2_EAVES, L2_APEX = 4.0, 4.6, 7.5, 8.8


def lodge2(m, ring, g, base, blind):
    """Hanover Gate Lodge (list entry 1066689): two storeys on a square plan with chamfered corners. The channelled ground storey
    has a doorway with a fanlight in each face and a semicircular-arched niche (a shaded panel) in each built-out corner; a
    blocking course carries the first storey, set in, with one window to each face on a pair of consoles (plain blocks for the
    entry's scrolled ones) with a panel for the swag between, the two windows turned most nearly to the bearing `blind` blind (a
    painted panel in the surround); a dentil cornice; a leaded pyramidal roof to an octagonal central stack."""
    assert len(ring) == 4, "a four-sided outline"
    oct_ = []   # the outline's corners chamfered 0.75 m back along each side
    for i in range(4):
        p1 = ring[i]
        for q in (ring[i - 1], ring[(i + 1) % 4]):
            k = .75 / math.dist(p1, q)
            oct_.append((p1[0] + (q[0] - p1[0]) * k, p1[1] + (q[1] - p1[1]) * k))
    upper = inset(oct_, .2)
    gf, bc, eaves = g + L2_GROUND, g + L2_COURSE, g + L2_EAVES
    m.prism(oct_, base - .3, gf + .02, "rustic", top=False)                       # the channelled ground storey
    m.prism(upper, bc - .05, eaves - .3, "stucco", top=False)                     # the first storey
    m.band(inset(oct_, -.12), inset(oct_, .3), gf, bc, "stucco", bottom=True)     # the blocking course
    m.band(inset(upper, -.3), inset(upper, .15), eaves - .45, eaves, "stucco", bottom=True)   # the cornice
    rr = inset(upper, .1)
    cx, cy = sum(p[0] for p in rr) / 8, sum(p[1] for p in rr) / 8
    m.add([(x, y, eaves - .02) for x, y in rr] + [(cx, cy, g + L2_APEX)], [(i, (i + 1) % 8, 8) for i in range(8)], "lead")
    # the octagonal stack, square to the walls, its cap and two pots
    t = math.atan2(oct_[2][1] - oct_[1][1], oct_[2][0] - oct_[1][0])
    m.ring(cx, cy, [(g + L2_APEX - .4, .5), (g + 9.95, .5), (g + 9.95, .6), (g + 10.2, .6)], 8, "stucco", phase=t + math.pi / 8)
    for k in (-1, 1):
        m.ring(cx + .25 * k * math.cos(t), cy + .25 * k * math.sin(t), [(g + 10.15, .14), (g + 10.6, .11)], 6, "pot")
    # oct_ alternates a corner's chamfer (i even: oct_[i] -> oct_[i + 1]) and a main face; upper (inset) keeps its order
    edge = lambda ring, i: frame_of(ring[i], ring[(i + 1) % len(ring)])
    bearing = lambda i: math.degrees(math.atan2(oct_[(i + 1) % 8][1] - oct_[i][1], oct_[i][0] - oct_[(i + 1) % 8][0])) % 360
    mains = range(1, 8, 2)
    shut = sorted(mains, key=lambda i: abs((bearing(i) - blind + 180) % 360 - 180))[:2]
    for i in range(0, 8, 2):   # each corner built out (to the blocking course's foot), a plain semicircular-arched niche in it
        fr, L = edge(oct_, i)
        m.box(fr, .05, L - .05, -.3, .12, base - .3, gf, "rustic")
        m.quad(fr, L / 2 - .3, L / 2 + .3, .1215, g + .7, g + 2.3, "shade")
        half_disc(m, fr, L / 2, g + 2.3, .3, .1215, "shade")
    for i in mains:            # each face's doorway: step, architrave, door, fanlight, cornice head
        fr, L = edge(oct_, i)
        x = L / 2
        m.box(fr, x - .8, x + .8, -.06, .35, base - .3, g + .15, "stone")
        m.box(fr, x - .75, x + .75, -.06, .02, g + .14, g + 3.35, "bar")
        m.quad(fr, x - .55, x + .55, .0215, g + .15, g + 2.62, "iron")
        m.quad(fr, x - .55, x + .55, .0215, g + 2.72, g + 3.2, "glass")
        m.box(fr, x - .85, x + .85, -.06, .22, g + 3.34, g + 3.53, "stucco")
        # its first-floor window (or a blind panel in the surround) on a pair of consoles with a swag between
        fr, L = edge(upper, i)
        x, zb, zt = L / 2, bc + .55, eaves - .75
        m.box(fr, x - .62, x + .62, -.06, .015, zb - .12, zt + .12, "bar")
        m.box(fr, x - .5, x + .5, -.06, .03, zb, zt, "shade" if i in shut else "glass")
        if i not in shut:
            m.box(fr, x - .03, x + .03, -.06, .05, zb + .01, zt - .01, "bar", keep="x")
            m.box(fr, x - .49, x + .49, -.06, .056, (zb + zt) / 2 - .035, (zb + zt) / 2 + .035, "bar", keep="z")
        m.box(fr, x - .76, x + .76, -.06, .13, zb - .2, zb - .1, "stucco")
        for u in (-.55, .55):
            m.box(fr, x + u - .09, x + u + .09, -.06, .2, bc - .02, zb - .19, "stone")
        m.box(fr, x - .4, x + .4, -.06, .07, zb - .45, zb - .25, "stone")
    for i in range(8):         # the dentils under the cornice, on every face
        fr, L = edge(upper, i)
        k = max(1, int((L - .2) / .28))
        for j in range(k):
            u = .1 + (j + .5) * (L - .2) / k
            m.box(fr, u - .06, u + .06, -.06, .16, eaves - .62, eaves - .44, "stucco")


def lodge_block(m, ring, g, base, eaves, top, arched, bays, stack=True, others=()):
    """One lodge outline; others: the buildings beside it. As a terrace's: on an edge against one (a probe 0.6 m out, every metre,
    in it) the cornice keeps to the wall's plane but projects along the free runs, and a window whose sill would stand in it goes."""
    apex = max(top - 1.2, eaves + 1.2)   # a low roof, chimneys above it
    top = max(top, apex + .9)
    n = len(ring)
    beside = SimpleNamespace(others=others)   # (what clear() and free_spans() read)
    party = set()
    for i in range(n):
        fr, L = frame_of(ring[i], ring[(i + 1) % n])
        if not clear(beside, fr, [L * (k + .5) / max(1, round(L)) for k in range(max(1, round(L)))] + [0.0, L], .6):
            party.add(i)
    m.prism(ring, base - .3, g + eaves, "stucco", bands=[])
    # (on a party edge 1 cm out: the parapet's face stands 2 cm out from the cornice's top edge, so they share no edge)
    out, inn = offset(ring, [.01 if i in party else .3 for i in range(n)]), inset(ring, .05)
    if out and inn:
        m.band(out, inn, g + eaves - .45, g + eaves - .05, "stucco")
    for i in party:
        fr, L = frame_of(ring[i], ring[(i + 1) % n])
        jz = .01 * (i % 3 if i < n - 1 or n % 3 != 1 else 1)   # (as the terraces': two meeting at a corner share no face)
        for a, b in free_spans(beside, fr, 0.0, L, .6):
            if b - a > 1.0:
                x0, x1, slant = past_corners(ring, i, party, a, b, L, .3)
                m.box(fr, x0, x1, -.06, .3, g + eaves - .45 + jz, g + eaves - .04 + jz, "stucco", slant=slant)
    po, pi = inset(ring, -.02), inset(ring, .3)
    if po and pi:
        m.band(po, pi, g + eaves - .05, g + eaves + .55, "stucco")
    rr = inset(ring, .3)
    if len(ring) == 4 and rr:   # a low hipped roof to a point
        cx = sum(p[0] for p in rr) / 4
        cy = sum(p[1] for p in rr) / 4
        v = [(x, y, g + eaves + .2) for x, y in rr] + [(cx, cy, g + apex)]
        m.add(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "slate")
        stack = stack and (cx, cy)
    else:
        m.prism(rr or ring, g + eaves - .1, g + eaves + .3, "lead")
        stack = stack and (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    if stack:   # (the garden office has none)
        f = lambda x, dd, z: (stack[0] + x, stack[1] + dd, z)
        m.box(f, -.5, .5, -.9, .9, g + eaves, g + top, "stucco", back=True)
        for k in range(2):
            m.ring(stack[0], stack[1] - .4 + .8 * k, [(g + top - .05, .15), (g + top + .5, .12)], 6, "pot")
    # tall sashes on the sides long enough: from 0.9 m over the ground to under the cornice; arched, a semicircular head (a fan of
    # glass over the sash, its painted rim)
    zb, zt = g + .9, g + eaves - .7
    if zt - zb < 1.2:
        return
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        fr, L = frame_of(a, b)
        if L < 1.8:
            continue
        k = bays or max(1, int(L / 2.6))
        for j in range(k):
            x = (j + .5) * L / k
            if i in party and not clear(beside, fr, (x - .9, x, x + .9), .3):
                continue
            spring = zt - .55 if arched else zt
            m.box(fr, x - .7, x + .7, -.06, .015, zb - .15, spring + .15, "bar")
            m.box(fr, x - .55, x + .55, -.06, .03, zb, spring, "glass")
            m.box(fr, x - .03, x + .03, -.06, .05, zb + .01, spring - .01, "bar", keep="x")
            m.box(fr, x - .53, x + .53, -.06, .05, (zb + spring) / 2 - .03, (zb + spring) / 2 + .03, "bar", keep="z")
            m.box(fr, x - .75, x + .75, -.06, .13, zb - .22, zb - .12, "stucco")
            if arched:
                round_head(m, fr, x, spring + .15, .7, spring, .55)


def gate_pier():
    """A Nash gate pier: stucco on a plinth, a sunk panel, a cornice cap and blocking course, a cast-iron lamp. Base centre at the
    origin, front +Y; no wider than 1.15 m, as the generic pier it replaces, so it stands where that did, clear of the lane."""
    m = Mesh()
    f = lambda x, d, z: (x, d, z)
    m.box(f, -.5, .5, -.5, .5, 0.0, .45, "stucco", back=True)
    m.box(f, -.42, .42, -.42, .42, .4, 2.85, "stucco", back=True)
    for side in range(4):
        ang = side * math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        g = lambda x, d, z, c=c, s=s: (x * c - d * s, x * s + d * c, z)
        m.box(g, -.27, .27, .38, .45, .75, 2.45, "shade")
    m.box(f, -.575, .575, -.575, .575, 2.8, 3.05, "stucco", back=True)
    m.box(f, -.36, .36, -.36, .36, 3.0, 3.3, "stucco", back=True)
    m.box(f, -.06, .06, -.06, .06, 3.25, 3.95, "iron", back=True)
    m.box(f, -.2, .2, -.2, .2, 3.9, 3.98, "iron", back=True)
    m.box(f, -.17, .17, -.17, .17, 3.95, 4.42, "lamp", back=True)
    m.ring(0, 0, [(4.36, .15), (4.44, .27), (4.64, .05), (4.76, .0)], 4, "iron", phase=math.pi / 4, cap=False)
    return m, (0.0, 0.0)


# ---- writing ------------------------------------------------------------------------------------------------------------------

def write(name, m, origin):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["bng_origin"] = list(origin)
    scene["authorship"] = "OpenBike original geometry (tools/assets/regents.py). See content/landmarks/SOURCES.md."
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(m.verts, [], m.faces)
    mesh.update()
    finish = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
    for poly, key in zip(mesh.polygons, m.finish):
        rgb, alpha = FINISH[key]
        for li in poly.loop_indices:
            finish.data[li].color = (*rgb, alpha)
    keep = mesh.attributes.new("fixed", "INT", "FACE")
    keep.data.foreach_set("value", [int(f) for f in m.fixed])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    fixed = bm.faces.layers.int.get("fixed")
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not f[fixed]])   # lone faces keep the winding they were given
    bm.to_mesh(mesh)
    mesh.attributes.remove(mesh.attributes["fixed"])
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name="Stucco coordinates")
    for p in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((v.y, v.z), (v.x, v.z), (v.x, v.y))[axis]
    material = bpy.data.materials.new("Stucco and finish")
    nodes = material.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    color = nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Finish"
    material.node_tree.links.new(color.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = .85
    mesh.materials.append(material)
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "content/landmarks" / f"{name}.blend"), compress=True)
    path = ROOT / "game/assets/models/landmarks" / f"{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_animations=False,
                              export_cameras=False, export_lights=False, export_yup=True, export_vertex_color="ACTIVE")
    raw = path.read_bytes()
    magic, version, length, json_size = struct.unpack_from("<4sIII", raw)
    assert magic == b"glTF" and version == 2 and length == len(raw)
    gltf = json.loads(raw[20:20 + json_size])
    assert len(gltf["meshes"]) == 1 and all("COLOR_0" in p["attributes"] for p in gltf["meshes"][0]["primitives"])
    print(f"[regents] {name}: {m.tris()} tris")


def manifest():
    """game/assets/manifest/regents.json: the park's bounds (RegentsSet.InPark: the gates in it get the Nash pier); each GLB's site
    (its origin; heights are OD, so h 0; the model's axes are the world's, bearing 180 in StatueSite's convention), its batch
    (descriptive only: the east/south/west group; not used for merging), and the OSM buildings it replaces."""
    assets = []
    for t in spec.TERRACES:
        o = SURVEY["terraces"][t["name"]]["origin"]
        ways = sorted({w for p in t["parts"] for w in p["ways"]})
        assets.append(dict(name=t["name"], kit_only=True, batch=t["batch"], replaces=[f"osm-{w}" for w in ways],
                           site=dict(e=o[0], n=o[1], h=0, bearing=180)))
    for lg in spec.LODGES:
        o = SURVEY["lodges"][lg["name"]]["origin"]
        assets.append(dict(name=lg["name"], kit_only=True, batch=lg["batch"], replaces=[f"osm-{w}" for w in lg["ways"]],
                           site=dict(e=o[0], n=o[1], h=0, bearing=180)))
    assets.append(dict(name="regents-gate-pier", kit_only=True))
    lines = ",\n".join("  " + json.dumps(a) for a in assets)
    park = json.dumps(dict(zip(("e0", "n0", "e1", "n1"), spec.PARK)))   # the park's bounds: _regents.PARK reads them from here
    MANIFEST.write_text('{\n "dir": "res://assets/models/landmarks/",\n "park": ' + park + ',\n "assets": [\n' + lines + "\n ]\n}\n",
                        encoding="utf-8")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    jobs = [(t["name"], lambda t=t: terrace(t)) for t in spec.TERRACES]
    jobs += [(lg["name"], lambda lg=lg: lodge(lg)) for lg in spec.LODGES]
    jobs.append(("regents-gate-pier", gate_pier))
    for name, build in jobs:
        if argv and name not in argv:
            continue
        m, origin = build()
        assert m.tris() <= 50000, (name, m.tris())
        write(name, m, origin)
    manifest()


if __name__ == "__main__":
    main()
