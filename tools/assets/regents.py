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
  Greek Doric loggia, a segmental arcade, Park Crescent's coupled Ionic colonnade, engaged Ionic columns);
- porticoes (giant Corinthian or Ionic columns on the podium, free-standing or attached, the entablature breaking forward, a low pediment,
  statues), giant pilasters, end pavilions (paired pilasters under a raised attic), triumphal arches between blocks (a carriage arch,
  open, 5.5 m clear, between footway arches), Sussex Place's pointed domes where the DSM peaks;
- the roof: a slate mansard (or a flat roof behind the attic's parapet) with stucco chimney stacks on the party walls.
Other edges get plain sash windows. One material; the finish is the vertex colour "Finish", its alpha the stucco class the game's shader
reads (1 lined ashlar, 0.75 channelled rustication, 0.5 plain, 0 glass and iron).
"""
import json
import math
import struct
import sys
from pathlib import Path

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
        self.verts, self.faces, self.finish = [], [], []

    def add(self, verts, faces, finish):
        o = len(self.verts)
        self.verts.extend(verts)
        for f in faces:
            self.faces.append(tuple(o + i for i in f))
            self.finish.append(finish)

    def box(self, frame, x0, x1, d0, d1, z0, z1, finish, back=False, keep=None):
        """A box in an edge's frame: x along it, d out from its face, z up. Without its back (inside a wall) unless back; keep "x" or
        "z": only the front and the sides across x (a thin upright: a glazing bar, a baluster) or across z (a thin rail)."""
        assert x1 > x0 and d1 > d0 and z1 > z0, (x0, x1, d0, d1, z0, z1)
        v = [frame(x, d, z) for z in (z0, z1) for d in (d0, d1) for x in (x0, x1)]
        # 0 (x0,d0,z0) 1 (x1,d0,z0) 2 (x0,d1,z0) 3 (x1,d1,z0) 4..7 the same at z1
        faces = [(2, 3, 7, 6)] + {"x": [(0, 2, 6, 4), (3, 1, 5, 7)], "z": [(4, 6, 7, 5), (0, 1, 3, 2)]}.get(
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

    def band(self, outer, inner, z0, z1, finish):
        """A wall ring between two rings of as many points (a parapet): outer face, inner face, top."""
        n = len(outer)
        v = [(x, y, z) for z in (z0, z1) for x, y in outer] + [(x, y, z) for z in (z0, z1) for x, y in inner]
        o, i_ = 0, 2 * n
        f = [(o + i, o + (i + 1) % n, o + n + (i + 1) % n, o + n + i) for i in range(n)]
        f += [(i_ + (i + 1) % n, i_ + i, i_ + n + i, i_ + n + (i + 1) % n) for i in range(n)]
        f += [(o + n + i, o + n + (i + 1) % n, i_ + n + (i + 1) % n, i_ + n + i) for i in range(n)]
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
        attic = MANSARD if comp["attic"] == "mansard" else ATTIC + PARAPET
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
        self.wall = self.ent if comp["attic"] == "mansard" else self.ent + ATTIC * s
        self.heights = [FLOORS[0] * s - .9 * s] + [h * s for h in FLOORS[1:storeys]]


def windows(m, frame, length, part, front):
    """Sash windows along one edge: every PITCH, a storey's height apart. Returns the slots' centres."""
    n = int(length / PITCH)
    if n < 1:
        return []
    xs = [(k + .5) * length / n for k in range(n)]
    floors = list(zip(part.levels, part.heights))
    if part.c["attic"] == "storey":
        floors.append((part.ent, part.wall - part.ent))
    skip = getattr(part, "skip", {}).get(id(frame), [])
    for k, (z, h) in enumerate(floors):
        ground = k == 0
        piano = k == 1
        attic = z >= part.ent - .01
        frac = .62 if ground else .7 if piano else .5 if attic else .6
        w = 1.1 if piano else 1.0 if not attic else .95
        zb = z + (.55 if piano else .75 if not attic else .55) * part.s
        zt = min(zb + frac * h, z + h - .45)
        for x in xs:
            if any(abs(x - q) < r for q, r in skip):
                continue
            if not front:
                m.box(frame, x - w / 2, x + w / 2, -.06, .03, zb, zt, "glass")
                continue
            m.box(frame, x - w / 2 - .12, x + w / 2 + .12, -.06, .015, zb - .12, zt + .16, "bar")            # surround
            m.box(frame, x - w / 2, x + w / 2, -.06, .03, zb, zt, "glass")                                   # glass
            m.box(frame, x - .03, x + .03, -.06, .05, zb + .01, zt - .01, "bar", keep="x")                   # glazing bar
            m.box(frame, x - w / 2 + .01, x + w / 2 - .01, -.06, .056, (zb + zt) / 2 - .035, (zb + zt) / 2 + .035, "bar", keep="z")
            m.box(frame, x - w / 2 - .26, x + w / 2 + .26, -.06, .13, zb - .2, zb - .1, "stucco")          # sill
            if piano or (ground and part.c["ground"] not in ("rusticated", "engaged")):   # engaged: the entablature heads them
                m.box(frame, x - w / 2 - .3, x + w / 2 + .3, -.06, .17, zt + .2, zt + .36, "stucco")      # cornice hood
                if piano and part.c.get("hoods") == "pediment":
                    pediment(m, frame, x - w / 2 - .3, x + w / 2 + .3, -.06, .17, zt + .36, .42, "stucco", "stucco")
    return xs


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
    """Giant columns on the podium from the first floor to the cornice; the entablature breaks forward; a pediment and statues."""
    cols, free = f["cols"], f.get("free", False)
    order = f.get("order") or part.c.get("order", "corinthian")
    hc = part.cornice - part.podium
    r = min(.5, hc / 20)
    depth = 2.6 if free else .05
    cd = depth - 1.3 * r - .15 if free else r * .25
    x0, x1 = x - w / 2, x + w / 2
    if free:   # the podium projects under a free portico: a porch on the ground floor
        m.box(frame, x0 - .2, x1 + .2, -.06, depth + .25, part.g - 1.0, part.podium, "rustic")
        balustrade(m, frame, x0 - .15, x1 + .15, depth - .2, depth + .2, part.podium - .02, .8)
    cols = max(2, min(cols, int((w - 1.4) / (2.6 * r + .3)) + 1))   # never closer than their plinths
    xs = [x0 + .7 + i * (w - 1.4) / (cols - 1) for i in range(cols)]
    if not free:
        xs = snap(xs, length)
        x0, x1 = min(xs) - .7, max(xs) + .7
    for cx in xs:
        p = frame(cx, cd, 0)
        column(m, p[0], p[1], part.podium + (.0 if free else .02), part.cornice, r, order)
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


def ground_floor(m, frame, length, part, xs, jz=0.0):
    """The ground floor's treatment in front of the wall, and the balcony or string course over it."""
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
        return
    if kind == "engaged":
        posts = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
        for px in posts:
            p = frame(px, .08, 0)
            column(m, p[0], p[1], z0 + .3, z1 - .5, .3, "ionic")
        m.box(frame, e0, e1, -.06, .4, z1 - .52, z1 - .05, "stucco")
    else:   # a string course over the ground floor
        m.box(frame, e0, e1, -.06, .2, z1 - .28, z1 - .04, "stucco")
    # a continuous cast-iron balcony
    if part.c.get("balcony") and length > 2:
        m.box(frame, e0, e1, -.06, .72, z1 - .02, z1 + .12, "stucco")
        m.box(frame, e0, e1, .62, .68, z1 + .95, z1 + 1.01, "iron", keep="z")
        m.box(frame, e0, e1, .62, .68, z1 + .16, z1 + .22, "iron", keep="z")
        for k in range(max(1, int(length / .9))):
            x = (k + .5) * length / max(1, int(length / .9))
            m.box(frame, x - .025, x + .025, .63, .67, z1 + .11, z1 + .96, "iron", keep="x")


def facade(m, part):
    """Dress one part: walls, front, roof."""
    d = part.d
    ring = [tuple(p) for p in d["footprint"]]
    part.skip, part.solid = {}, {}
    m.prism(ring, d["base"] - .3, part.wall, "rustic", bands=[(part.podium - .3, "stucco")])
    # entablature band round the whole block (cornice over the frieze) and the parapet
    out = inset(ring, -.45)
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
    # windows and the ground floor, edge by edge
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        if math.dist(a, b) < 1.0:
            continue
        e = (a, b)
        front = e in fronts
        frame, length = frames.get(e) or frame_of(a, b)
        xs = windows(m, frame, length, part, front)
        if front:
            jz = .013 * (i % 3)
            ground_floor(m, frame, length, part, xs, jz)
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
    if part.c["attic"] == "mansard":
        upper = inset(roofring, 1.5)
        if upper:
            m.loft(roofring, upper, part.wall - .1, part.top, "slate")
        else:
            m.prism(roofring, part.wall - .1, part.top - .4, "slate")
        stack_top = part.top + 1.5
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
        m.ring(x, y, [(part.wall + .8, r - .1), (part.wall + 1.1, r + .15), (part.wall + 1.3, r + .15), (part.wall + 1.3, r), (h - 1.6, r * .72),
                      (h - .5, r * .3), (h, .05)], 8, "lead", phase=math.pi / 8)
        m.ring(x, y, [(h - .05, .06), (h + 1.1, .0)], 4, "iron", cap=False)


def arch(m, a, b, g, s):
    """A triumphal arch screen from a to b (the blocks' front corners, its ends inside them): an open carriage arch 5.5 m clear,
    a footway arch either side, rusticated screen walls to the blocks, paired Ionic columns flanking the carriage arch on both
    faces, the entablature and an attic."""
    frame, length = frame_of(a, b)
    if length < 7.0:
        return
    t = .9   # half the screen's thickness
    c0, c1 = (length - 5.0) / 2, (length + 5.0) / 2
    clear, top = g + 5.5, g + max(8.0, 9.5 * s)
    f0, f1 = max(.9, c0 - 3.0), min(length - .9, c1 + 3.0)        # the footway arches' outer jambs
    for x0, x1, fin in ((-.3, f0, "rustic"), (c0 - 1.0, c0, "stucco"), (c1, c1 + 1.0, "stucco"), (f1, length + .3, "rustic")):
        m.box(frame, x0, x1, -t, t, g - 1.0, top, fin, back=True)
    for x0, x1 in ((f0, c0 - 1.0), (c1 + 1.0, f1)):              # the footway arches' heads, 3.4 m clear
        if x1 - x0 > .5:
            m.box(frame, x0 - .02, x1 + .02, -t + .02, t - .02, g + 3.4, top - .02, "stucco", back=True)
    m.box(frame, c0 - .02, c1 + .02, -t + .03, t - .03, clear, top - .01, "stucco", back=True)
    m.box(frame, -.35, length + .35, -t - .25, t + .25, top - .02, top + s, "stucco", back=True)            # entablature
    m.box(frame, c0 - 1.6, c1 + 1.6, -t + .2, t - .2, top + s - .02, top + 2.6 * s, "stucco", back=True)  # attic
    for side in (-1, 1):
        for cx in (c0 - .5, c0 - 1.5, c1 + .5, c1 + 1.5):
            p = frame(cx, side * (t + .45), 0)
            column(m, p[0], p[1], g, top, .36, "ionic")


def terrace(t):
    m = Mesh()
    data = SURVEY["terraces"][t["name"]]
    parts = [Part(p, {**c, "order": c.get("order", t.get("order", "corinthian"))}) for p, c in zip(data["parts"], t["parts"])]
    for p in parts:
        facade(m, p)
    for (i, j), a in zip(t.get("arches", []), data["arches"]):
        s = (parts[i].s + parts[j].s) / 2
        arch(m, tuple(a["a"]), tuple(a["b"]), a["ground"], s)
    return m, data["origin"]


def lodge(lg):
    """A park lodge: each of its outlines a stucco block to the eaves, cornice and parapet, a low hipped roof (or a flat one), a
    chimney stack, sash windows on every side, a row a storey (OSM building:levels)."""
    d = SURVEY["lodges"][lg["name"]]
    m = Mesh()
    g = d["ground"]
    # Hanover Gate's LiDAR there is tree canopy: the heights follow Clarence Gate's
    eaves = 4.7 if lg.get("canopy") else d["eaves"] - g
    top = 7.6 if lg.get("canopy") else d["top"] - g
    for footprint in d["footprints"]:
        lodge_block(m, ccw([tuple(p) for p in footprint]), g, d["base"], eaves, top, lg.get("storeys", 1))
    return m, d["origin"]


def lodge_block(m, ring, g, base, eaves, top, storeys):
    apex = max(top - 1.2, eaves + 1.2)   # a low roof, chimneys above it
    top = max(top, apex + .9)
    m.prism(ring, base - .3, g + eaves, "stucco", bands=[])
    out, inn = inset(ring, -.3), inset(ring, .05)
    if out and inn:
        m.band(out, inn, g + eaves - .45, g + eaves - .05, "stucco")
    po, pi = inset(ring, -.02), inset(ring, .3)
    if po and pi:
        m.band(po, pi, g + eaves - .05, g + eaves + .55, "stucco")
    rr = inset(ring, .3)
    if len(ring) == 4 and rr:   # a low hipped roof to a point
        cx = sum(p[0] for p in rr) / 4
        cy = sum(p[1] for p in rr) / 4
        v = [(x, y, g + eaves + .2) for x, y in rr] + [(cx, cy, g + apex)]
        m.add(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "slate")
        stack = (cx, cy)
    else:
        m.prism(rr or ring, g + eaves - .1, g + eaves + .3, "lead")
        stack = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    f = lambda x, dd, z: (stack[0] + x, stack[1] + dd, z)
    m.box(f, -.5, .5, -.9, .9, g + eaves, g + top, "stucco", back=True)
    for k in range(2):
        m.ring(stack[0], stack[1] - .4 + .8 * k, [(g + top - .05, .15), (g + top + .5, .12)], 6, "pot")
    # sash windows on the sides long enough, a row a storey
    h = eaves / storeys
    rows = [(g + 1.0, g + 3.1)] if storeys == 1 else [(g + k * h + .7, g + (k + 1) * h - .75) for k in range(storeys)]
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        fr, L = frame_of(a, b)
        if L < 1.8:
            continue
        k = max(1, int(L / 2.6))
        for j in range(k):
            x = (j + .5) * L / k
            for zb, zt in rows:
                m.box(fr, x - .7, x + .7, -.06, .015, zb - .15, zt + .15, "bar")
                m.box(fr, x - .55, x + .55, -.06, .03, zb, zt, "glass")
                m.box(fr, x - .03, x + .03, -.06, .05, zb + .01, zt - .01, "bar")
                m.box(fr, x - .75, x + .75, -.06, .13, zb - .22, zb - .12, "stucco")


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
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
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
    """game/assets/manifest/regents.json: the park's bounds (RegentsSet.InPark: the gates in it get the Nash pier); each GLB's site (its origin; heights are OD, so h 0; the model's axes are the world's, bearing
    180 in StatueSite's convention), its batch (descriptive only: the east/south/west group; not used for merging), and the OSM
    buildings it replaces."""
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
