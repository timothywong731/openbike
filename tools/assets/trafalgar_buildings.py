"""Model the buildings round Trafalgar Square with Blender, headless: the National Gallery, St Martin-in-the-Fields, Canada House,
South Africa House and Grand Buildings.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/trafalgar_buildings.py

Writes game/assets/models/landmarks/<name>.glb (and the .blend sources in content/landmarks). Each stands on its OSM building's
footprint (the world data's chunk footprint, which the game then leaves out: NearbySite.Replaces) at its HeritageDressing site, in
metres OD. Open references only (content/landmarks/SOURCES.md): the OSM outlines and building:parts, the EA LiDAR DSM for heights
and the game's own terrain for the ground, and the Historic England list descriptions for the composition; Wikimedia Commons
photographs were looked at, never traced. No Google imagery of any kind.
- The National Gallery (HE 1066236; OSM 1387097848 and its building:parts 1145174470-1145174506): 32 windows wide, two storeys on a
  plinth; the octastyle Corinthian portico two columns deep on its podium with flanking steps (columns 13 m, entablature 13-15 m,
  pediment to 17 m); the dome on its drum behind the pediment (15-27 m; DSM 40.2 m OD); the tetrastyle wing porticoes with raised
  parapets; the terminal pavilions' paired giant pilasters and octagonal stone cupolas (to 23 m; DSM 36.0 m OD); the balustraded
  parapet; the top-lit galleries' glazed roofs (DSM 29-32 m OD). Rear elevations simplified.
- St Martin-in-the-Fields (HE 1217661; OSM 30734422): the giant Corinthian hexastyle portico two columns deep on its steps, its
  pediment the gable of the leaded roof; the tower bays' columns in antis; five bays of two tiers of round-headed windows in Gibbs
  surrounds between giant pilasters; the balustrade; the staged steeple behind the portico (clock stage, belfry, two octagonal stages
  and the obelisk spire, 58.5 m: DSM 59 m OD within 2 m of its axis, ridge 32 m, eaves 28-29 m).
- Canada House (HE 1217724; OSM 20346396): Bath stone, fifteen windows wide to the square, two storeys on a basement with an attic
  under the main entablature and balustrade (DSM 27-29 m OD), the giant engaged Ionic tetrastyle in antis at the centre with the
  added attic over it (DSM 33 m), the giant Ionic tetrastyle portico to Cockspur Street and the hexastyle portico to Pall Mall East;
  the taller block behind (DSM 43-46 m OD) as plain masonry.
- South Africa House (HE 1066238; OSM 30734455): Portland stone on a granite base, seven storeys with two attic storeys above the
  cornice and balustrade (DSM 29-30 m OD, then 36 m), thirteen windows wide, the giant order through the first and second storeys,
  the convex screen of Corinthian columns round the southern apex, and at the centre of the square front four Corinthian columns
  standing on the projecting base of the main entrance and carrying a projecting balcony (the BLB mirror's list text; the DSM's
  projection). The springbok on the apex is a 1930s bronze still in copyright: left out.
- Grand Buildings (OSM 179717015; the 1880 Grand Hotel's front, rebuilt 1986-91): six storeys of stone with shopfronts and a slate
  mansard with dormers (DSM 42-44 m OD) round the curved prow on the square. Shopfronts carry no names.
"""
import json
import math
import sys
from pathlib import Path

import bpy  # noqa: F401  (the kit builds in bpy)
from mathutils import Vector, geometry

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _square_kit as kit  # noqa: E402
from _square_kit import Batch, Frame, offset, ring  # noqa: E402


# ---- footprints ------------------------------------------------------------------------------------------------------------------
def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def ccw(poly):
    return list(poly) if area(poly) > 0 else list(reversed(poly))


def tidy(poly, gap=.3, bend=.08):
    """Anticlockwise, without repeated points or points within `bend` of the line through their neighbours."""
    pts = []
    for p in ccw(poly):
        if not pts or math.dist(p, pts[-1]) > gap:
            pts.append(tuple(p))
    if math.dist(pts[0], pts[-1]) <= gap:
        pts.pop()
    changed = True
    while changed:
        changed = False
        for i, p in enumerate(pts):
            a, c = pts[i - 1], pts[(i + 1) % len(pts)]
            if abs((c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0])) / max(math.dist(a, c), 1e-9) < bend:
                pts.pop(i)
                changed = True
                break
    return pts


def footprint(chunk, osm_id, frame):
    """The world data's footprint of an OSM building, in a frame."""
    world = json.loads((kit.DATA / f"chunks/{chunk}/world.json").read_text(encoding="utf-8"))
    found = next(b for b in world["buildings"] if b["id"] == osm_id)
    return tidy([frame.local(*p[:2]) for p in found["footprint"]])


def inside(poly, x, y):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly[-1:] + poly[:-1], poly):
        if (y1 > y) != (y2 > y) and x < x1 + (x2 - x1) * (y - y1) / (y2 - y1):
            hit = not hit
    return hit


class Neighbours:
    """The other OSM buildings round one (the world data's footprints, in its frame): the game draws them, so nothing stands out of a
    party wall into one (no window, pilaster or course; the cornices stop at the neighbour's face)."""
    CHUNKS = ("1059_360", "1060_360", "1059_361", "1060_361")

    def __init__(self, frame, own, poly):
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        self.outlines, self.tops = [], []   # each footprint, and the top the game draws it to (base_h + height_m, m OD)
        for chunk in self.CHUNKS:
            for found in json.loads((kit.DATA / f"chunks/{chunk}/world.json").read_text(encoding="utf-8"))["buildings"]:
                o = [frame.local(*p[:2]) for p in found["footprint"]]
                if (found["id"] != own and len(o) > 2 and min(p[0] for p in o) < max(xs) + 5 and max(p[0] for p in o) > min(xs) - 5
                        and min(p[1] for p in o) < max(ys) + 5 and max(p[1] for p in o) > min(ys) - 5):
                    self.outlines.append(o)
                    self.tops.append(found["base_h"] + found["height_m"])

    def top(self, x, y, d=.5):
        """The highest drawn top of the other buildings (x, y) is inside or within d of, or None."""
        found = None
        for o, top in zip(self.outlines, self.tops):
            hit = inside(o, x, y)
            for (ax, ay), (bx, by) in zip(o, o[1:] + o[:1]):
                dx, dy = bx - ax, by - ay
                t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-12)))
                hit = hit or math.hypot(x - ax - t * dx, y - ay - t * dy) < d
            if hit:
                found = max(found or top, top)
        return found

    def near(self, x, y, d=.5):
        """Is (x, y) inside another building, or within d of one?"""
        return self.top(x, y, d) is not None

    def party(self, poly):
        """Each edge of an anticlockwise polygon: does a neighbour run along most of it?"""
        return [sum(self.near(a[0] + (c[0] - a[0]) * k / 10, a[1] + (c[1] - a[1]) * k / 10, .3) for k in range(1, 10)) > 4
                for a, c in zip(poly, poly[1:] + poly[:1])]

    def runs(self, poly, step=.25, reach=.45):
        """The free stretches of an anticlockwise outline, for its courses: open polylines, each from where one party wall ends round to
        where the next begins, or None when no neighbour stands against it. A party wall is wherever the wall comes within reach of a
        neighbour (sampled every step at most; a step more either side, and free bits under 0.5 m taken in), however short: the
        Sainsbury Wing meets 6.5 m of the National Gallery's 27.5 m west wall, the National Portrait Gallery's corner one point of it."""
        pieces = []     # (point, does a party wall run from it to the next)
        for a, c in zip(poly, poly[1:] + poly[:1]):
            L = math.dist(a, c)
            k = max(1, math.ceil(L / step))
            spans = []
            for i in range(k + 1):
                if self.near(a[0] + (c[0] - a[0]) * i / k, a[1] + (c[1] - a[1]) * i / k, reach):
                    s0, s1 = max(0.0, (i - 1) * L / k), min(L, (i + 1) * L / k)
                    if spans and s0 <= spans[-1][1] + .5:
                        spans[-1][1] = s1
                    else:
                        spans.append([s0, s1])
            for sp in spans:
                sp[0], sp[1] = (0.0 if sp[0] < .5 else sp[0]), (L if sp[1] > L - .5 else sp[1])
            at = lambda s: (a[0] + (c[0] - a[0]) * s / L, a[1] + (c[1] - a[1]) * s / L)     # noqa: E731
            pieces.append((tuple(a), bool(spans) and spans[0][0] == 0))
            for s0, s1 in spans:
                if s0 > 0:
                    pieces.append((at(s0), True))
                if s1 < L:
                    pieces.append((at(s1), False))
        if not any(f for _, f in pieces):
            return None
        k0 = next(i for i, (_, f) in enumerate(pieces) if f)
        pieces = pieces[k0:] + pieces[:k0]
        runs, cur = [], None
        for i, (p, f) in enumerate(pieces):
            if f:
                if cur:
                    runs.append(cur)
                cur = None
            else:
                cur = (cur or [p]) + [pieces[(i + 1) % len(pieces)][0]]
        return runs + ([cur] if cur else [])


def open_offset(line, d):
    """An open polyline (running as an anticlockwise outline does) grown out by d: mitred at its bends, cut square at its ends."""
    out = []
    for i, p in enumerate(line):
        if 0 < i < len(line) - 1:
            out.append(offset([line[i - 1], p, line[i + 1]], d)[1])
        else:
            a, c = line[:2] if i == 0 else line[-2:]
            L = math.dist(a, c)
            out.append((p[0] + (c[1] - a[1]) / L * d, p[1] - (c[0] - a[0]) / L * d))
    return out


def course(b, poly, runs, inner, outer, z0, z1, tone):
    """A plinth, string course or cornice from inner to outer out of a mass's faces: round it whole when no neighbour stands against
    it (runs None), else along each free run (Neighbours.runs) on its own, cut square 3 cm short of its ends: none on a party wall,
    and no mitre swings into the neighbour where a party wall begins."""
    if runs is None:
        b.annulus(poly, inner, outer, z0, z1, tone)
        return
    for run in runs:
        run = list(run)
        for k, j in ((0, 1), (-1, -2)):     # 3 cm short of each end, off the party wall's plane
            (ax, ay), (cx, cy) = run[k], run[j]
            L = math.hypot(cx - ax, cy - ay)
            run[k] = (ax + (cx - ax) * .03 / L, ay + (cy - ay) * .03 / L)
        o, i, m = open_offset(run, outer), open_offset(run, inner), len(run)
        verts = [(x, y, z0) for x, y in o] + [(x, y, z0) for x, y in i] + [(x, y, z1) for x, y in o] + [(x, y, z1) for x, y in i]
        O0, I0, O1, I1 = 0, m, 2 * m, 3 * m
        faces = [(O0, O1, I1, I0), (O0 + m - 1, I0 + m - 1, I1 + m - 1, O1 + m - 1)]       # the two ends
        for k in range(m - 1):
            j = k + 1
            faces += [(O0 + k, O0 + j, O1 + j, O1 + k), (I0 + j, I0 + k, I1 + k, I1 + j),
                      (O1 + k, O1 + j, I1 + j, I1 + k), (O0 + j, O0 + k, I0 + k, I0 + j)]
        b.mesh(verts, faces, tone)


# ---- solids ----------------------------------------------------------------------------------------------------------------------
def solid(b, verts, faces, tone):
    """A closed mesh, turned outward if it was built inside out (by its signed volume)."""
    o = verts[0]     # in doubles, about its first corner (mathutils' single floats lose small parts far from the origin)
    rel = [(x - o[0], y - o[1], z - o[2]) for x, y, z in verts]
    volume = 0.0
    for f in faces:
        ax, ay, az = rel[f[0]]
        for i in range(1, len(f) - 1):
            (bx, by, bz), (cx, cy, cz) = rel[f[i]], rel[f[i + 1]]
            volume += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)
    b.mesh(verts, faces if volume > 0 else [f[::-1] for f in faces], tone)


def tessellate(outline):
    out = []
    for a, c, d in geometry.tessellate_polygon([[Vector((x, y, 0)) for x, y in outline]]):
        pa, pc, pd = outline[a], outline[c], outline[d]
        out.append((a, c, d) if (pc[0] - pa[0]) * (pd[1] - pa[1]) - (pc[1] - pa[1]) * (pd[0] - pa[0]) > 0 else (a, d, c))
    return out


def frustum(b, poly, z0, z1, inset, tone):
    """A prism whose top is the base grown inward by inset (a mansard or hipped roof)."""
    poly = ccw(poly)
    top = offset(poly, -inset)
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in top]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces += [(n + a, n + c, n + d) for a, c, d in tessellate(top)] + [(d, c, a) for a, c, d in tessellate(poly)]
    solid(b, verts, faces, tone)


def gable(b, x0, x1, y0, y1, z0, z1, tone, hip=0.0):
    """A pitched roof on a frame rectangle, its ridge along x (hip: the ridge's ends drawn in so far)."""
    ym = (y0 + y1) / 2
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0 + hip, ym, z1), (x1 - hip, ym, z1)]
    solid(b, verts, [(0, 3, 2, 1), (0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5)], tone)


def rect(s0, s1, z0, z1):
    return [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]


def arc(s, zs, r, t0, t1, k=8):
    return [(s + r * math.cos(t0 + (t1 - t0) * i / k), zs + r * math.sin(t0 + (t1 - t0) * i / k)) for i in range(k + 1)]


class Wall:
    """A straight wall face of a building (a footprint edge a to c, the building on its left): s along it from a, o out of it."""
    def __init__(self, b, a, c):
        self.b, self.a = b, Vector(a)
        v = Vector(c) - self.a
        self.L = v.length
        self.d = v / self.L
        self.n = Vector((self.d.y, -self.d.x))

    def at(self, s, o=0.0):
        p = self.a + self.d * s + self.n * o
        return p.x, p.y

    def ground(self, s):
        return self.b.ground(*self.at(s, 1.2))

    def plate(self, outline, o0, o1, tone):
        """An outline in the wall's plane, (s, z) points, standing from o0 to o1 out of it."""
        outline = ccw(outline)
        n = len(outline)
        verts = [(*self.at(s, o0), z) for s, z in outline] + [(*self.at(s, o1), z) for s, z in outline]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        for a, c, d in tessellate(outline):
            faces += [(n + a, n + c, n + d), (d, c, a)]
        solid(self.b, verts, faces, tone)

    def yaw(self):
        return math.atan2(self.d.y, self.d.x)


def walls(b, poly):
    return [Wall(b, a, c) for a, c in zip(poly, poly[1:] + poly[:1])]


# ---- the classical vocabulary ----------------------------------------------------------------------------------------------------
class Tones:
    def __init__(self, wall, trim, glass, sash="Window Sash", roof="Lead", dark="Recess"):
        self.wall, self.trim, self.glass, self.sash, self.roof, self.dark = wall, trim, glass, sash, roof, dark


def window(w, s, z0, h, half, kind, t, f=.2):
    """A sash window: glass, glazing bars, a stone surround, a sill, and its head (hood, pediment, arch keystone, Gibbs blocks)."""
    arch = kind in ("arch", "gibbs")
    zs = z0 + h - (half if arch else 0)
    top = z0 + h
    if arch:
        glass = [(s - half - .06, z0 + .02), (s + half + .06, z0 + .02)] + arc(s, zs, half + .06, 0, math.pi)
        frame = ([(s + half + f, z0)] + arc(s, zs, half + f, 0, math.pi) + [(s - half - f, z0), (s - half, z0)]
                 + arc(s, zs, half, math.pi, 0) + [(s + half, z0)])
    else:
        glass = rect(s - half - .06, s + half + .06, z0 + .02, top + .06)
        frame = [(s + half + f, z0), (s + half + f, top + f), (s - half - f, top + f), (s - half - f, z0), (s - half, z0),
                 (s - half, top), (s + half, top), (s + half, z0)]
    w.plate(glass, -.18, .03, t.glass)
    w.plate(frame, -.12, .12, t.trim)
    w.plate(rect(s - half - f - .08, s + half + f + .08, z0 - .16, z0 + .01), -.14, .17, t.trim)
    w.plate(rect(s - .035, s + .035, z0 + .03, zs - .01), -.05, .06, t.sash)
    w.plate(rect(s - half + .01, s + half - .01, z0 + h * .45, z0 + h * .45 + .07), -.06, .07, t.sash)
    if kind == "hood":
        w.plate(rect(s - half - f - .15, s + half + f + .15, top + f - .02, top + f + .17), -.11, .22, t.trim)
    elif kind == "pediment":
        e = half + f + .15
        w.plate([(s - e, top + f - .02), (s + e, top + f - .02), (s, top + f + .2 + e * .3)], -.11, .22, t.trim)
    elif arch:
        w.plate(rect(s - .17, s + .17, top - .1, top + f + .1), -.09, .16, t.trim)
    if kind == "gibbs":
        for k in range(3):
            zb = z0 + .25 + k * (zs - z0 - .3) / 3
            for side in (-1, 1):
                inner, outer = s + side * (half - .05), s + side * (half + f + .14)
                w.plate(rect(min(inner, outer), max(inner, outer), zb, zb + .34), -.1, .15, t.trim)


def doorway(w, s, g, half, h, t, f=.3):
    """A round-headed doorway from the street g, h to the top of its opening: two dark door leaves with a bronze meeting stile up to
    a stone transom at the springing, a glazed fanlight in the head, and a stone surround with a keystone standing 0.12-0.13 m out of
    the wall, as the windows' (the leaves and the glass run in behind it and below it, so no face meets another in a plane)."""
    zs = g + h - half
    w.plate(rect(s - half - .06, s + half + .06, g - .14, zs - .06), -.18, .04, "Door")
    w.plate(rect(s - .035, s + .035, g - .12, zs - .05), -.1, .07, "Bronze")
    w.plate(rect(s - half - .03, s + half + .03, zs - .1, zs + .04), -.15, .09, t.trim)
    w.plate([(s - half - .06, zs - .02), (s + half + .06, zs - .02)] + arc(s, zs, half + .06, 0, math.pi), -.18, .03, t.glass)
    w.plate([(s + half + f, g - .1)] + arc(s, zs, half + f, 0, math.pi) + [(s - half - f, g - .1), (s - half, g - .1)]
            + arc(s, zs, half, math.pi, 0) + [(s + half, g - .1)], -.12, .12, t.trim)
    w.plate(rect(s - .2, s + .2, zs + half - .12, zs + half + f + .12), -.09, .13, t.trim)


def bays(L, bay):
    n = max(1 if L > 2.4 else 0, round(L / bay))
    return n, [(i + .5) * L / n for i in range(n)]


def facade(b, poly, storeys, bay, t, skip=None, edges=None, nb=None, over=False):
    """Windows on every face of a mass: so many bays to a face, a window per bay per storey [(sill, height, half width, kind)];
    none below the ground beside it, nor where a neighbour (nb) stands against the wall: with over, only the storeys below that
    neighbour's drawn top are left out (an end elevation over a lower link: the National Gallery's west end over the Sainsbury Wing's),
    else the whole bay (a party wall: blank). skip(wall, s): leave that bay out."""
    for w in walls(b, poly):
        if w.L < 2.4 or (edges and not edges(w)):
            continue
        n, places = bays(w.L, bay)
        for s in places:
            roof = nb.top(*w.at(s, .3)) if nb else None
            if skip and skip(w, s) or roof is not None and not over:
                continue
            ground = w.ground(s)
            for z0, h, half, kind in storeys:
                if z0 > ground + .45 and (roof is None or z0 - .2 > roof):
                    window(w, s, z0, h, min(half, w.L / n / 2 - .55), kind, t)


def pilaster(w, s, z0, z1, half, t, proj=.18):
    w.plate(rect(s - half, s + half, z0, z1), -.08, proj, t.trim)
    w.plate(rect(s - half - .08, s + half + .08, z0 - .03, z0 + .4), -.07, proj + .06, t.trim)
    w.plate(rect(s - half - .1, s + half + .1, z1 - .55, z1 + .03), -.075, proj + .08, t.trim)


def balustrade(w, s0, s1, z0, h, t, front=.22):
    w.plate(rect(s0, s1, z0 - .02, z0 + .14), front - .34, front, t.trim)
    k = max(1, int((s1 - s0) / .34))
    for i in range(k):
        s = s0 + (i + .5) * (s1 - s0) / k
        w.plate(rect(s - .065, s + .065, z0 + .12, z0 + h - .12), front - .25, front - .07, t.trim)
    w.plate(rect(s0, s1, z0 + h - .15, z0 + h), front - .36, front + .02, t.trim)


def column(b, x, y, z0, z1, r, t, order="corinthian", yaw=0.0, flutes=True):
    """A column from z0 (its base) to z1 (its abacus top): Attic base, a shaft diminishing to 0.86, the capital."""
    b.lathe(x, y, [(r * 1.32, z0 - .05), (r * 1.32, z0 + .2), (r * 1.12, z0 + .32), (r * 1.06, z0 + .4)], t.trim, sides=16)
    ch = 2.4 * r if order == "corinthian" else .9 * r
    b.lathe(x, y, [(r, z0 + .3), (r * .86, z1 - ch + .05)], t.trim, sides=16, flutes=12 if flutes else 0, depth=.06)
    if order == "corinthian":
        b.lathe(x, y, [(r * .86, z1 - ch), (r * 1.0, z1 - ch * .6), (r * 1.18, z1 - ch * .3), (r * 1.32, z1 - .12)], t.trim, sides=12)
        b.obox(x, y, z1 - .2, z1, r * 1.45, r * 1.45, yaw, t.trim)
    else:   # Ionic: the volutes' cushion and a thin abacus
        b.lathe(x, y, [(r * .86, z1 - ch), (r * .95, z1 - ch * .55)], t.trim, sides=12)
        b.obox(x, y, z1 - ch * .62, z1 - .1, r * 1.5, r * .95, yaw, t.trim)
        b.obox(x, y, z1 - .14, z1, r * 1.25, r * 1.25, yaw, t.trim)


def entablature(b, poly, zc0, zc1, t, cornice=.5, parapet=0.0, runs=None):
    """Architrave and frieze, the cornice, and a parapet set back behind it, round a mass (along its free runs: none on a party wall)."""
    zb = zc0 + (zc1 - zc0) * .55
    course(b, poly, runs, -.3, .09, zc0, zb + .02, t.trim)
    course(b, poly, runs, -.31, cornice, zb, zc1, t.trim)
    if parapet:
        b.annulus(poly, -.45, -.08, zc1 - .02, zc1 + parapet, t.wall)
        b.annulus(poly, -.5, -.03, zc1 + parapet, zc1 + parapet + .12, t.trim)


def roof_slab(b, poly, z, t, inset=.5):
    b.prism(offset(poly, -inset), z - .06, z + .08, t.roof)


def corner_piers(b, cx, cy, half, z0, z1, t):
    """Square piers wrapping the four corners of a square tower stage."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * half, cy + sy * half
            b.box(x - .55 if sx > 0 else x - .15, x + .15 if sx > 0 else x + .55, y - .55 if sy > 0 else y - .15,
                  y + .15 if sy > 0 else y + .55, z0, z1, t.trim)


def mass(b, poly, top, t, base=None):
    """A block on a footprint from below its lowest ground to `top`."""
    b.prism(poly, (base if base is not None else b.lowest(poly, step=3)) - .4, top, t.wall)


def pediment(w, s0, s1, z0, rise, depth, t, o=0.0, tone=None):
    """A pediment over s0..s1 on a wall, its tympanum `depth` deep behind o, raking and level cornices before it."""
    sm = (s0 + s1) / 2
    w.plate([(s0, z0), (s1, z0), (sm, z0 + rise)], o - depth, o, tone or t.wall)
    for sa in (s0, s1):
        w.b.beam((*w.at(sa, o + .12), z0 + .12), (*w.at(sm, o + .12), z0 + rise + .12), .3, .32, t.trim)
    w.plate(rect(s0 - .25, s1 + .25, z0 - .2, z0 + .14), o - depth + .02, o + .3, t.trim)


# ---- the National Gallery --------------------------------------------------------------------------------------------------------
SQUARE = Frame(530018.74, 180419.57, 16.7)   # trafalgar.py's frame: x along bearing 73.3 (the gallery's front), y along 343.3


def national_gallery():
    b = Batch("national-gallery", (529970.0, 180557.0), SQUARE)
    t = Tones("Limestone", "Limestone Pale", "Window Glass")
    poly = footprint("1059_361", "osm-1387097848", SQUARE)
    G = sorted(b.ground(u, 100.5) for u in range(-60, 61, 6))[10]      # the terrace before the front (game terrain)

    def body_line(u, w):        # the porticoes stand clear of the body: the front wall behind them
        if -9.8 < u < 11.4 and w < 102.4:
            return u, 102.55
        if (-37.3 < u < -24.7 or 26.4 < u < 39.0) and w < 104.8:
            return u, 105.15
        return u, w
    body = tidy([body_line(*p) for p in poly])
    nb = Neighbours(SQUARE, "osm-1387097848", body)     # the Sainsbury Wing and the National Portrait Gallery
    runs = nb.runs(body)
    zc0, zc1 = G + 12.4, G + 14.6
    mass(b, body, zc1 + .1, t)
    course(b, body, runs, -.25, .11, b.lowest(body, 3) - .45, G + 1.0, t.trim)    # the plinth
    course(b, body, runs, -.25, .14, G + 5.55, G + 5.9, t.trim)                   # the string course
    entablature(b, body, zc0, zc1, t, parapet=.95, runs=runs)
    roof_slab(b, body, zc1 + .1, t)
    front = lambda w: w.n.y < -.9 and min(w.a.y, w.a.y + w.d.y * w.L) < 110      # noqa: E731

    def in_portico(w, s):
        u, y = w.at(s)
        return front(w) and (-10.5 < u < 12 or -37.5 < u < -24.5 or 26 < u < 39.5)
    storeys = [(G + 1.9, 3.0, .75, "hood"), (G + 7.6, 3.5, .8, "pediment")]
    facade(b, body, storeys, 4.6, t, skip=in_portico, edges=front, nb=nb)
    facade(b, body, [(G + 1.9, 2.8, .7, "rect"), (G + 7.6, 3.2, .75, "rect")], 5.5, t, edges=lambda w: not front(w), nb=nb, over=True)
    for w in walls(b, body):
        if front(w) and w.L > 3:
            for s in (.55, w.L - .55):
                pilaster(w, s, G + 1.0, zc0, .42, t)
            balustrade(w, .3, w.L - .3, zc1, 1.0, t)

    # the central portico: podium with flanking steps, eight columns and two returns, entablature, pediment
    b.box(-9.6, 11.2, 94.5, 102.75, b.lowest([(-9.6, 94.5), (11.2, 94.5), (11.2, 102.7), (-9.6, 102.7)]) - .4, G + 2.6, t.wall)
    for side, edge in ((-1, -9.6), (1, 11.2)):
        low = b.lowest([(edge, 95.2), (edge + side * 7.5, 95.2), (edge + side * 7.5, 101.9), (edge, 101.9)]) - .4
        for k in range(13):         # thirteen risers of 0.2 m down to the terrace, the lowest tread reaching 7 m out
            x0, x1 = sorted((edge - side * (.1 + .004 * k), edge + side * (.5 + k * .54)))
            b.box(x0, x1, 95.2 + .004 * k, 101.9 - .004 * k, low - .004 * k, G + 2.6 - (k + 1) * .2, t.trim)
    shafts = [(u, 95.15) for u in (-8.65, -5.9, -3.25, -.5, 2.25, 4.95, 7.65, 10.35)] + [(-8.75, 98.3), (10.45, 98.3)]
    for u, y in shafts:
        column(b, u, y, G + 2.6, zc0, .48, t, yaw=0)
    b.box(-9.7, 11.3, 94.6, 102.7, zc0 - .03, zc1 - .1, t.trim)
    b.box(-10.0, 11.6, 94.25, 102.68, zc1 - .55, zc1 + .02, t.trim)
    portico = Wall(b, (-10.0, 94.2), (11.6, 94.2))
    pediment(portico, .05, 21.55, zc1 + .02, 2.4, 8.4, t, o=-.3)
    # the wing porticoes: four columns in pairs on their pedestals, the raised parapet over them
    for u0, u1, pairs in ((-37.2, -24.8, (-36.35, -33.85, -28.45, -25.65)), (26.5, 38.9, (27.4, 29.85, 35.25, 38.1))):
        for a, c in ((u0, u0 + 4.4), (u1 - 4.4, u1)):
            b.box(a, c, 101.75, 105.3, b.lowest([(a, 101.75), (c, 101.75), (c, 105.3), (a, 105.3)]) - .4, G + 3.5, t.wall)
        for u in pairs:
            column(b, u, 102.5, G + 3.5, zc0, .45, t)
        b.box(u0 - .1, u1 + .1, 101.7, 105.4, zc0 - .03, zc1 - .1, t.trim)
        b.box(u0 - .35, u1 + .35, 101.45, 105.38, zc1 - .55, zc1 + .02, t.trim)
        b.box(u0 + .37, u1 - .37, 101.9, 105.6, zc1 - .01, zc1 + 2.1, t.wall)
        b.box(u0 + .1, u1 - .1, 101.7, 105.65, zc1 + 2.08, zc1 + 2.3, t.trim)
    # the dome on its drum, behind the pediment
    cx, cy = .8, 105.05
    b.lathe(cx, cy, [(4.6, zc1 - .3), (4.6, G + 20.6)], t.wall, sides=24, flutes=12, depth=.03)
    b.lathe(cx, cy, [(4.95, G + 20.4), (5.05, G + 21.0)], t.trim, sides=24)
    b.lathe(cx, cy, [(4.75, G + 20.95), (4.4, G + 22.6), (3.6, G + 24.0), (2.2, G + 25.0), (1.0, G + 25.4)], t.roof, sides=24)
    b.lathe(cx, cy, [(.95, G + 25.3), (.95, G + 26.6), (1.1, G + 26.85), (.5, G + 27.5), (0, G + 28.0)], t.trim, sides=8)
    # the terminal pavilions' octagonal cupolas
    for cx, cy in ((52.6, 107.75), (-50.75, 108.3)):
        b.lathe(cx, cy, [(1.6, zc1), (1.6, G + 19.6)], t.wall, sides=8, phase=math.pi / 8)
        for i in range(8):
            a = math.pi / 8 + i * math.tau / 8
            p0 = (cx + 1.6 * math.cos(a), cy + 1.6 * math.sin(a))
            p1 = (cx + 1.6 * math.cos(a + math.tau / 8), cy + 1.6 * math.sin(a + math.tau / 8))
            face = Wall(b, p0, p1)
            face.plate([(face.L / 2 - .32, G + 16.4), (face.L / 2 + .32, G + 16.4)] + arc(face.L / 2, G + 18.3, .32, 0, math.pi, 4),
                       -.2, .04, t.dark)
        b.lathe(cx, cy, [(1.85, G + 19.4), (1.85, G + 19.9)], t.trim, sides=8, phase=math.pi / 8)
        b.lathe(cx, cy, [(1.7, G + 19.85), (1.2, G + 21.1), (.4, G + 21.9), (.12, G + 22.6), (0, G + 23.0)], t.wall, sides=8,
                phase=math.pi / 8)
    # the galleries' glazed roofs, in rows across the top-lit ranges
    roof_in = offset(body, -2.5)
    for y0 in range(112, 206, 9):
        for u0 in range(-76, 70, 12):
            r = (u0, u0 + 10, y0, y0 + 5.5)
            corners = [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
            if all(inside(roof_in, *p) for p in corners) and not (-6 < u0 + 5 < 8 and y0 < 114):
                gable(b, *r, zc1 + .05, zc1 + 1.9, t.glass, hip=1.2)
    return b


# ---- St Martin-in-the-Fields ------------------------------------------------------------------------------------------------------
def st_martin():
    frame = Frame(530093.98, 180540.79, 1.9)
    b = Batch("st-martin-in-the-fields", (530102.7, 180541.3), frame)
    t = Tones("Limestone", "Limestone Pale", "Window Glass")
    poly = footprint("1060_361", "osm-30734422", frame)
    body = tidy([p for p in poly if p[0] > -9])          # the portico stands clear of the body's west front
    G = sorted(b.ground(-16.8, y) for y in range(-9, 10, 2))[5]          # St Martin's Place before the steps
    zc0, zc1 = G + 11.6, G + 13.6        # the balustrade to the DSM's 29 m OD over the eaves, the ridge to its 32 m
    mass(b, body, zc1 + .1, t)
    b.annulus(body, -.25, .11, b.lowest(body, 3) - .45, G + .7, t.trim)
    entablature(b, body, zc0, zc1, t, parapet=.9)
    roof_slab(b, body, zc1 + .1, t)
    side = lambda w: abs(w.n.y) > .9           # noqa: E731
    for w in walls(b, body):
        if side(w):
            n, places = bays(w.L, 7.0)
            for i in range(n + 1):
                pilaster(w, max(.75, min(w.L - .75, i * w.L / n)), G + .7, zc0, .5, t)
            for s in places:
                window(w, s, G + 1.7, 3.5, .95, "gibbs", t)
                window(w, s, G + 6.6, 4.3, 1.05, "gibbs", t)
            balustrade(w, .3, w.L - .3, zc1, .93, t)
        elif w.n.x > .9:           # the east end: the great round-headed window between two bays
            window(w, w.L / 2, G + 5.0, 5.9, 1.6, "gibbs", t)
            for s in (w.L / 2 - 7.5, w.L / 2 + 7.5):
                window(w, s, G + 1.7, 3.5, .95, "gibbs", t)
                window(w, s, G + 6.6, 4.3, 1.05, "gibbs", t)
        elif w.n.x < -.9:          # the west front's tower bays: columns in antis, a door in each
            for s in (1.6, w.L - 1.6):
                column(b, *w.at(s, .25), G + .7, zc0, .5, t, yaw=0)
                w.plate(rect(s - .8, s + .8, G + .5, G + 3.6), -.15, .05, t.dark)
    # the portico: steps, six columns and their returns, entablature, the pediment gable of the leaded roof
    for k in range(7):
        b.box(-16.1 + k * .25, -8.3 + .004 * k, -10.1 + .004 * k, 10.1 - .004 * k, G - 1.0 - .004 * k, G + .22 * (k + 1) - .04, t.trim)
    ys = [-8.55 + i * 3.42 for i in range(6)]
    for y in ys:
        column(b, -13.85, y, G + 1.5, zc0 - .4, .52, t)
    for y in (ys[0], ys[-1]):
        column(b, -10.7, y, G + 1.5, zc0 - .4, .52, t)
    b.box(-14.75, -8.2, -9.4, 9.4, zc0 - .43, zc1 - .45, t.trim)
    b.box(-15.05, -8.25, -9.7, 9.7, zc1 - .95, zc1 - .38, t.trim)
    west = Wall(b, (-15.05, 9.7), (-15.05, -9.7))
    pediment(west, 0, 19.4, zc1 - .38, 4.1, 1.0, t, o=-.1)
    gable(b, -14.2, 33.0, -9.6, 9.6, zc1 - .4, zc1 + 3.6, t.roof)
    east = Wall(b, (33.45, -9.7), (33.45, 9.7))
    east.plate([(0, zc1 - .38), (19.4, zc1 - .38), (9.7, zc1 + 3.72)], -.9, 0, t.wall)
    # the steeple: tower and clock stage, belfry, two octagonal stages, the obelisk spire
    sx, sy = -6.2, .3
    b.box(sx - 3.5, sx + 3.5, sy - 3.5, sy + 3.5, zc1 - .5, G + 22.9, t.wall)
    b.box(sx - 3.85, sx + 3.85, sy - 3.85, sy + 3.85, G + 22.8, G + 23.45, t.trim)
    sq = [(sx - 3.5, sy - 3.5), (sx + 3.5, sy - 3.5), (sx + 3.5, sy + 3.5), (sx - 3.5, sy + 3.5)]
    for w in walls(b, sq):
        disc = [(w.L / 2 + 1.15 * math.cos(i * math.tau / 20), G + 20.3 + 1.15 * math.sin(i * math.tau / 20)) for i in range(20)]
        w.plate(disc, -.1, .06, "Gilt")
        w.plate([(w.L / 2 + 1.0 * math.cos(i * math.tau / 20), G + 20.3 + math.sin(i * math.tau / 20)) for i in range(20)],
                -.09, .1, "Glass Dark")
    corner_piers(b, sx, sy, 3.5, G + 16.9, G + 22.85, t)
    b.box(sx - 3.1, sx + 3.1, sy - 3.1, sy + 3.1, G + 23.4, G + 29.6, t.wall)
    sq = [(sx - 3.1, sy - 3.1), (sx + 3.1, sy - 3.1), (sx + 3.1, sy + 3.1), (sx - 3.1, sy + 3.1)]
    for w in walls(b, sq):
        w.plate([(w.L / 2 - .85, G + 24.3), (w.L / 2 + .85, G + 24.3)] + arc(w.L / 2, G + 27.6, .85, 0, math.pi, 6), -.2, .04, t.dark)
        w.plate(([(w.L / 2 + 1.1, G + 24.2)] + arc(w.L / 2, G + 27.6, 1.1, 0, math.pi, 6)
                 + [(w.L / 2 - 1.1, G + 24.2), (w.L / 2 - .85, G + 24.2)] + arc(w.L / 2, G + 27.6, .85, math.pi, 0, 6)
                 + [(w.L / 2 + .85, G + 24.2)]), -.1, .12, t.trim)
    corner_piers(b, sx, sy, 3.1, G + 23.42, G + 29.55, t)
    b.box(sx - 3.5, sx + 3.5, sy - 3.5, sy + 3.5, G + 29.5, G + 30.1, t.trim)
    b.lathe(sx, sy, [(2.85, G + 30.0), (2.85, G + 34.6)], t.wall, sides=8, phase=math.pi / 8)
    for i in range(8):
        a = i * math.tau / 8
        column(b, sx + 3.05 * math.cos(a), sy + 3.05 * math.sin(a), G + 30.05, G + 34.4, .2, t, yaw=a)
    b.lathe(sx, sy, [(3.45, G + 34.35), (3.45, G + 34.95)], t.trim, sides=8, phase=math.pi / 8)
    b.lathe(sx, sy, [(2.1, G + 34.9), (2.1, G + 38.4)], t.wall, sides=8, phase=math.pi / 8)
    for i in range(8):
        a = math.pi / 8 + i * math.tau / 8
        p0, p1 = (sx + 2.1 * math.cos(a), sy + 2.1 * math.sin(a)), (sx + 2.1 * math.cos(a + math.tau / 8), sy + 2.1 * math.sin(a + math.tau / 8))
        face = Wall(b, p0, p1)
        face.plate([(face.L / 2 + .3 * math.cos(k * math.tau / 12), G + 36.6 + .55 * math.sin(k * math.tau / 12)) for k in range(12)],
                   -.2, .04, t.dark)
    b.lathe(sx, sy, [(2.45, G + 38.3), (2.45, G + 38.8)], t.trim, sides=8, phase=math.pi / 8)
    b.lathe(sx, sy, [(1.75, G + 38.75), (.14, G + 55.0), (0, G + 55.1)], t.wall, sides=8, phase=math.pi / 8)
    b.ellipsoid(sx, sy, G + 55.25, .32, .32, .32, "Gilt", segments=8, rings_=4)
    b.lathe(sx, sy, [(.06, G + 55.0), (.06, G + 58.5)], "Gilt", sides=4)
    return b


# ---- Canada House ------------------------------------------------------------------------------------------------------------------
def canada_house():
    frame = Frame(529919.7, 180433.01, 106.7)     # x along bearing 343.3 (the square front), y west
    b = Batch("canada-house", (529919.7, 180433.01), frame)
    t = Tones("Bath Stone", "Bath Stone", "Glass Dark", roof="Roof Slate", dark="Bath Shade")
    poly = footprint("1059_360", "osm-20346396", frame)
    body = tidy([(max(-27.0, min(28.4, x)), y) if y < 3 else (x, y) for x, y in poly])
    nb = Neighbours(frame, "osm-20346396", body)        # Oceanic House against the west side
    runs = nb.runs(body)
    G = sorted(b.ground(x, -22.5) for x in range(-24, 25, 3))[8]
    zc0, zc1 = G + 15.5, G + 17.6         # the DSM's 28-29 m OD over the front range (the street 9.9, its basement areas lower)
    mass(b, body, zc1 + .1, t)
    course(b, body, runs, -.25, .11, b.lowest(body, 3) - .45, G + 1.6, "Bath Shade")    # the rusticated basement
    course(b, body, runs, -.25, .14, G + 6.95, G + 7.3, t.trim)
    entablature(b, body, zc0, zc1, t, parapet=1.0, runs=runs)
    roof_slab(b, body, zc1 + .1, t)
    centre = Wall(b, *[(p, q) for p, q in zip(body, body[1:] + body[:1]) if p[1] < -20 and q[1] < -20 and q[0] - p[0] > 10][0])
    centre_s = centre.L / 2 + (1.2 - (centre.a.x + centre.L / 2 * centre.d.x))

    def in_centre(w, s):
        x, y = w.at(s)
        return y < -19 and abs(x - 1.2) < 6.5 and w.n.y < -.9
    storeys = [(G + 2.4, 3.0, .75, "hood"), (G + 7.9, 3.4, .8, "pediment"), (G + 12.7, 1.7, .7, "rect")]
    def behind_portico(w, s):
        x, y = w.at(s)
        return (w.n.x < -.9 and -16.8 < y < -2.9) or (w.n.x > .9 and -18.0 < y < 2.9)
    facade(b, body, storeys, 3.6, t, skip=lambda w, s: in_centre(w, s) or behind_portico(w, s), nb=nb)
    for s in (centre_s + d for d in (-4.35, -1.45, 1.45, 4.35)):
        column(b, *centre.at(s, .4), G + 1.8, zc0, .72, t, order="ionic", yaw=centre.yaw(), flutes=False)
    for s in (centre_s - 2.9, centre_s, centre_s + 2.9):
        window(centre, s, G + 7.9, 3.4, .42, "hood", t)
        window(centre, s, G + 2.4, 3.0, .42, "rect", t)
    for s in (centre_s - 6.2, centre_s + 6.2):
        pilaster(centre, s, G + 1.8, zc0, .55, t)
    for w in walls(b, body):
        if w.n.y < -.9 and w.L > 3:
            balustrade(w, .3, w.L - .3, zc1, 1.05, t)
    attic = [(-5.6, -19.6), (8.0, -19.9), (8.0, -4.0), (-5.6, -4.0)]
    mass(b, attic, G + 23.4, t, base=zc1 - .2)
    entablature(b, attic, G + 22.1, G + 23.2, t, cornice=.35)
    facade(b, attic, [(G + 19.4, 2.0, .6, "rect")], 3.4, t)
    # the porticoes: Cockspur Street (four columns) and Pall Mall East (six, pedimented)
    for x, ys, xa, xb in ((-27.55, [-15.25 + 3.6 * i for i in range(4)], -28.6, -26.9), (31.85, [-16.4 + 3.55 * i for i in range(6)], 28.2, 33.0)):
        y0, y1 = ys[0] - 1.2, ys[-1] + 1.2
        b.box(min(xa, xb), max(xa, xb), y0, y1, b.lowest([(xa, y0), (xb, y0), (xb, y1), (xa, y1)]) - .4, G + 1.8, t.trim)
        for y in ys:
            column(b, x, y, G + 1.8, zc0, .72, t, order="ionic", yaw=math.pi / 2, flutes=False)
        b.box(min(xa, xb) - .05, max(xa, xb) + .05, y0 - .05, y1 + .05, zc0 - .03, zc1 - .1, t.trim)
        if len(ys) == 6:
            face = Wall(b, (33.1, y0 - .1), (33.1, y1 + .1))
            pediment(face, 0, face.L, zc1 - .1, 2.4, 4.6, t, o=-.1)
    # the taller block behind
    rear = tidy(offset([(-24.0, 6.2), (28.0, 6.2), (21.0, 35.4), (-12.6, 29.2), (-14.6, 25.4)], -.6))   # LiDAR's tall block
    mass(b, rear, G + 34.6, t, base=zc1 - .2)
    entablature(b, rear, G + 33.4, G + 34.4, t, cornice=.3, parapet=.6)
    facade(b, rear, [(G + 19.8 + 3.2 * k, 2.1, .7, "rect") for k in range(4)], 3.6, t)
    roof_slab(b, rear, G + 34.62, t)
    return b


# ---- South Africa House ------------------------------------------------------------------------------------------------------------
def south_africa_house():
    frame = Frame(530094.86, 180466.32, 91.5)     # x along bearing 358.5 (the square front, facing +y), y west
    b = Batch("south-africa-house", (530094.86, 180466.32), frame)
    t = Tones("Limestone Warm", "Limestone Trim", "Glass Dark", roof="Lead")
    poly = footprint("1060_360", "osm-30734455", frame)
    nb = Neighbours(frame, "osm-30734455", poly)        # osm-2034084 against the east side
    party, runs = nb.party(poly), nb.runs(poly)
    G = sorted(b.ground(x, 8.0) for x in range(-6, 37, 3))[7]
    zc0, zc1 = G + 17.2, G + 18.6
    mass(b, poly, zc1 + .1, t)
    course(b, poly, runs, -.25, .12, b.lowest(poly, 3) - .45, G + .9, "Granite")
    course(b, poly, runs, -.25, .14, G + 4.95, G + 5.3, t.trim)
    course(b, poly, runs, -.25, .1, G + 12.7, G + 13.8, t.trim)
    entablature(b, poly, zc0, zc1, t, parapet=.9, runs=runs)
    roof_slab(b, poly, zc1 + .1, t)
    apex = (-8.4, 2.4)          # the centre of the footprint's rounded southern end
    storeys = [(G + 1.3, 2.9, .78, "rect"), (G + 6.1, 2.7, .75, "pediment"), (G + 9.7, 2.5, .75, "rect"), (G + 14.4, 2.1, .7, "rect")]
    facade(b, poly, storeys, 3.55, t, nb=nb)
    for w, p in zip(walls(b, poly), party):
        if w.L > 8 and math.dist(w.at(w.L / 2), apex) > 6 and not p:
            n = round(w.L / 3.55)
            for i in range(1, n):
                pilaster(w, i * w.L / n, G + 5.3, G + 12.7, .3, t, proj=.16)
            if w.n.y > .9:
                balustrade(w, .3, w.L - .3, zc1, 1.0, t)
    # the convex screen of Corinthian columns round the apex, through the first and second storeys
    for i in range(6):
        a = math.radians(98 + i * 24.5)
        column(b, apex[0] + 5.05 * math.cos(a), apex[1] + 5.05 * math.sin(a), G + 5.3, G + 12.75, .42, t)
    # the centre of the square front (HE 1066238: four Corinthian columns carry a projecting balcony and rest on a projecting base,
    # the main entrance; EA LiDAR DSM: the projection 12 m wide about frame x 18, its top at the main balustrade's height): the
    # rusticated base with the round-headed doorway of the main entrance (doors to the street, a fanlight in its head; wave G), the columns standing on it through three storeys, the entablature broken forward
    # over them as the balcony, its balustrade at the attic floor
    front = max(walls(b, poly), key=lambda w: w.L if w.n.y > .9 else 0)
    s_mid = (18.0 - front.a.x) / front.d.x
    base = Wall(b, front.at(s_mid - 5.5, 2.2), front.at(s_mid + 5.5, 2.2))
    low = min(base.ground(s) for s in (0, base.L / 2, base.L)) - .45
    front.plate(rect(s_mid - 5.5, s_mid + 5.5, low, G + 5.0), -.2, 2.2, t.wall)        # (each level clear of the front's courses)
    for s0, s1 in ((s_mid - 5.62, s_mid - 1.38), (s_mid + 1.38, s_mid + 5.62)):     # the granite foot, broken by the doorway
        front.plate(rect(s0, s1, low - .05, G + .93), -.15, 2.3, "Granite")
    front.plate(rect(s_mid - 5.64, s_mid + 5.64, G + 4.92, G + 5.37), -.15, 2.34, t.trim)
    doorway(base, base.L / 2, base.ground(base.L / 2), 1.05, 4.0, t)                        # the main entrance
    for s in (base.L / 2 - 3.55, base.L / 2 + 3.55):
        window(base, s, G + 1.3, 2.9, .7, "rect", t)
    for d in (-4.2, -1.4, 1.4, 4.2):
        column(b, *front.at(s_mid + d, 1.3), G + 5.35, zc0, .55, t)
    front.plate(rect(s_mid - 5.2, s_mid + 5.2, zc0 - .03, zc1 + .04), -.2, 2.15, t.trim)
    balustrade(front, s_mid - 5.1, s_mid + 5.1, zc1 + .04, 1.0, t, front=2.12)
    for d in (-5.03, 5.03):                                                                 # its returns
        b.obox(*front.at(s_mid + d, 1.2), zc1 + .04, zc1 + .97, .09, .9, front.yaw(), t.trim)
    # the attic storeys behind the balustrade, and the roof
    attic = offset(poly, -2.4)
    mass(b, attic, G + 25.9, t, base=zc1)
    entablature(b, attic, G + 24.9, G + 25.7, t, cornice=.3)
    facade(b, attic, [(G + 20.1, 1.9, .65, "rect"), (G + 22.8, 1.8, .65, "rect")], 3.55, t)
    roof_slab(b, attic, G + 25.95, t)
    frustum(b, [(8.0, -9.0), (20.0, -9.0), (20.0, -1.0), (8.0, -1.0)], G + 25.8, G + 29.2, 3.0, t.roof)
    return b


# ---- Grand Buildings ---------------------------------------------------------------------------------------------------------------
def grand_buildings():
    frame = Frame(530142.23, 180389.0, -15.1)     # x along bearing 105.1, y north-north-east; the prow on the square at -x
    b = Batch("grand-buildings", (530142.23, 180389.0), frame)
    t = Tones("Limestone", "Limestone Pale", "Glass Dark", roof="Roof Slate")
    poly = tidy(footprint("1060_360", "osm-179717015", frame), gap=1.2, bend=.25)
    G = sorted(b.ground(-56.5, y) for y in range(-10, 11, 2))[5]
    zc0, zc1 = G + 24.0, G + 25.2
    mass(b, poly, zc1 + .1, t)
    b.annulus(poly, -.25, .12, G + 5.0, G + 5.45, t.trim)
    entablature(b, poly, zc0, zc1, t, parapet=.6)
    for w in walls(b, poly):            # shopfronts between stone piers
        if w.L < 3:
            continue
        n, places = bays(w.L, 4.2)
        for s in places:
            g = w.ground(s)
            half = min(1.5, w.L / n / 2 - .5)
            # wave G (Northumberland Street): one 3 by 4 m pane read as a flat blue panel. A shopfront is a painted stallriser, display
            # lights onto the lit shop with the sky caught slantwise in their upper glass (as the frontage kit's cut_glass), between
            # glazing bars, a transom with dark lights over it and a fascia board, its sign left blank. The sky band overlaps the shop
            # 2 cm and stands 5 mm behind it, so no two faces share a plane; the transom lights stop 2 cm clear inside the transom.
            rise = G + 3.05 - (g + .62)
            low, high = g + .62 + .5 * rise, g + .62 + .62 * rise
            w.plate([(s - half, g + .35), (s + half, g + .35), (s + half, high), (s - half, low)], -.19, .035, "Shop Window")
            w.plate([(s - half, low - .02), (s + half, high - .02), (s + half, G + 3.05), (s - half, G + 3.05)], -.2, .03, "Glass Sky")
            w.plate(rect(s - half, s + half, G + 3.07, G + 4.35), -.2, .03, t.glass)
            # Their ends run 2 cm into the piers and no face lies in another's plane (the QA gate's z-fighting rule).
            w.plate(rect(s - half - .02, s + half + .02, g - .28, g + .62), -.18, .08, "Door")
            w.plate(rect(s - half - .02, s + half + .02, G + 3.62, G + 4.37), -.18, .11, "Door")
            w.plate(rect(s - half - .02, s + half + .02, G + 3.0, G + 3.12), -.045, .065, "Bronze")
            for k in (-1, 1):
                w.plate(rect(s + k * half / 3 - .04, s + k * half / 3 + .04, g + .6, G + 3.64), -.03, .05, "Bronze")
            w.plate([(s + half + .25, g - .3), (s + half + .25, G + 4.6), (s - half - .25, G + 4.6), (s - half - .25, g - .3),
                     (s - half, g - .3), (s - half, G + 4.35), (s + half, G + 4.35), (s + half, g - .3)], -.12, .13, t.trim)
    storeys = [(G + 6.3 + 3.6 * k, 2.3, .68, "pediment" if k == 0 else "hood" if k < 3 else "rect") for k in range(5)]
    facade(b, poly, storeys, 3.5, t)
    roof = offset(poly, -.6)
    frustum(b, roof, zc1 + .05, G + 34.2, 2.9, t.roof)           # the slate mansard to the DSM's 42-44 m OD
    for w in walls(b, offset(poly, -1.0)):     # dormers rising behind the parapet
        if w.L < 3:
            continue
        for s in bays(w.L, 3.5)[1]:
            if not 2.4 < s < w.L - 2.4:         # clear of the corners, where the next face's dormers stand
                continue
            w.plate(rect(s - .7, s + .7, zc1 + .3, G + 28.5), -2.2, .45, t.wall)
            w.plate(rect(s - .45, s + .45, G + 26.2, G + 28.0), -.3, .5, t.glass)
            w.plate([(s - .85, G + 28.45), (s + .85, G + 28.45), (s, G + 29.2)], -2.25, .52, t.trim)
    return b


BUILDINGS = (national_gallery, st_martin, canada_house, south_africa_house, grand_buildings)


def main(names=None):
    for build in BUILDINGS:
        if names and build.__name__ not in names:
            continue
        kit.reset("OpenBike original geometry from OSM, EA LiDAR and Historic England list descriptions")
        b = build()
        b.finish()
        kit.export(b, "OSM/EA LiDAR/Historic England")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
