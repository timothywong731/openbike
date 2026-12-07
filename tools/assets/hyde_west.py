"""Hyde Park west (M11, delivery plan E5 and E7): Hyde Park Barracks, the Serpentine Lido and its lakeside deck, the Joy of Life
Fountain and Cumberland Gate Lodge, in BNG metres east and north of each origin with terrain-datum heights (HeritageDressing puts
each GLB at its origin, at height 0).

Run with Blender 5.3: blender -b --factory-startup --python-exit-code 1 --python tools/assets/hyde_west.py [-- <model> ...]
References (content/landmarks/SOURCES.md): the OSM footprints named below (ODbL), the EA 1 m LiDAR DSM/DTM (OGL v3) for every
height, Commons/Geograph photos look-only (never traced) and the "Hyde Park Barracks" concept. All geometry is original and
scripted: nothing traced, scanned or generated.
"""
import json
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from palace import triangulate  # noqa: E402
from park_landmarks import DATA, GRAPH, Landmark, bvh, check_ribbon, write  # noqa: E402
from wellington import prepare_mesh  # noqa: E402

# OSM footprints (ways), BNG metres, counter-clockwise or not (ccw() orders them).
OSM = {
    "tower": [(527332.63, 179703.79), (527352.49, 179705.03), (527351.19, 179725.79), (527331.33, 179724.55)],          # 33849701
    "west-a": [(527245.4, 179719.0), (527246.5, 179701.3), (527270.2, 179702.7), (527269.1, 179720.5)],                  # 633596100
    "west-b": [(527274.2, 179718.0), (527274.8, 179706.4), (527320.3, 179708.8), (527319.7, 179720.4)],                  # 633596101
    "school": [(527362.3, 179708.5), (527389.7, 179710.9), (527390.3, 179703.8), (527431.8, 179707.5), (527429.4, 179734.1),
               (527360.5, 179727.9)],                                                                                      # 379084043
    "main": [(527441.0, 179708.4), (527441.5, 179703.1), (527417.9, 179701.0), (527418.4, 179695.8), (527440.5, 179697.8),
             (527441.0, 179692.6), (527524.4, 179700.0), (527520.8, 179740.0), (527497.9, 179738.0), (527500.1, 179713.7)],  # 379084044
    "east": [(527536.2, 179748.2), (527539.6, 179700.3), (527594.9, 179704.1), (527591.6, 179752.1)],                    # 633596102
}
BARRACKS_IDS = ["osm-33849701", "osm-633596100", "osm-633596101", "osm-379084043", "osm-379084044", "osm-633596102"]
BARRACKS = (527420.0, 179720.0)
GATE_E = 527462.0          # the pediment gate's centre on the frontage (DSM: 527452-527471 E, 10 m off the drive's centreline)
WALL_OFF = 10.0            # the boundary wall's face from South Carriage Drive's centreline (DSM, and the pediment's photo)

# Brick (art bible red brick), dark brick, pale concrete, exposed aggregate, glass, zinc, Portland stone, iron, clock face, roof
BARRACKS_PALETTE = "cd673d a3523a d8d0c1 8d7a66 3a4750 857e80 d6c9b0 26282c ece4d0 5f6266"
BRICK, DARK_BRICK, CONCRETE, AGGREGATE, GLASS, ZINC, STONE, IRON, CLOCK, ROOF = range(10)


class Terrain:
    """The game's terrain (2 m grids, one per 500 m chunk), across chunk edges."""
    def __init__(self):
        self.grids = {}

    def __call__(self, e, n):
        key = f"{int(e)//500}_{int(n)//500}"
        if key not in self.grids:
            folder = DATA / "chunks" / key
            grid = json.loads((folder / "world.json").read_bytes())["terrain"]
            heights = [h for (h,) in struct.iter_unpack("<f", (folder / grid["file"]).read_bytes())]
            self.grids[key] = grid, heights
        g, h = self.grids[key]
        q, r = (e-g["e0"])/g["cell_m"], (n-g["n0"])/g["cell_m"]
        i, j = min(int(q), g["cols"]-2), min(int(r), g["rows"]-2)
        p, t = q-i, r-j
        a = i+j*g["cols"]
        b = a+g["cols"]
        return ((1-p)*h[a]+p*h[a+1])*(1-t) + ((1-p)*h[b]+p*h[b+1])*t


TERRAIN = Terrain()


class Site(Landmark):
    """A Landmark on BNG axes (azimuth 0) whose grade reads the terrain across chunks."""
    def __init__(self, name, origin, palette, parts=("Brick", "Slate")):
        super().__init__(name, origin, 0, f"{int(origin[0])//500}_{int(origin[1])//500}", palette)
        for part in parts:
            self.parts[part] = ([], [], [])

    def grade(self, x, y):
        return TERRAIN(x+self.origin[0], y+self.origin[1])

    def bng(self, points):
        return ccw([(e-self.origin[0], n-self.origin[1]) for e, n in points])


# ---- plan geometry --------------------------------------------------------------------------------------------------------------
def area(poly):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(poly, poly[1:]+poly[:1]))/2


def ccw(poly):
    return list(poly) if area(poly) > 0 else list(poly)[::-1]


def edge(a, b):
    """Unit direction, outward normal (for a counter-clockwise ring) and length of the edge a -> b."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    u = (dx/length, dy/length)
    return u, (u[1], -u[0]), length


def offset(poly, d):
    """The ring moved d metres outward (negative: inward), mitred."""
    out = []
    for i, p in enumerate(poly):
        _, n1, _ = edge(poly[i-1], p)
        _, n2, _ = edge(p, poly[(i+1) % len(poly)])
        k = 1+n1[0]*n2[0]+n1[1]*n2[1]
        out.append((p[0]+d*(n1[0]+n2[0])/k, p[1]+d*(n1[1]+n2[1])/k))
    return out


def clip(poly, a, b, c):
    """Sutherland-Hodgman: the part of the ring with a*x + b*y <= c. A vertex (x, y, "party") starts a party wall: the edge to the
    next vertex lies on a cut."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i+1) % len(poly)]
        fp, fq = a*p[0]+b*p[1]-c, a*q[0]+b*q[1]-c
        if fp <= 0:
            out.append(p)
        if fp*fq < 0:
            t = fp/(fp-fq)
            x, y = p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])
            out.append((x, y, "party") if fq > 0 else (x, y))
        elif fp == 0 and fq > 0:
            out[-1] = (p[0], p[1], "party")
    return out


def inside(poly, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:]+poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0+(x1-x0)*(y-y0)/(y1-y0):
            hit = not hit
    return hit


# ---- solids: every one closed, so prepare_mesh's normals point out --------------------------------------------------------------
def prism(m, poly, z0, z1, tone, part="Stone"):
    k = len(poly)
    zs0 = z0 if isinstance(z0, (list, tuple)) else [z0]*k
    zs1 = z1 if isinstance(z1, (list, tuple)) else [z1]*k
    verts = [(x, y, z) for (x, y, *_), z in zip(poly, zs0)]+[(x, y, z) for (x, y, *_), z in zip(poly, zs1)]
    tris = triangulate([p[:2] for p in poly])
    faces = [t[::-1] for t in tris]+[tuple(i+k for i in t) for t in tris]
    faces += [(i, (i+1) % k, (i+1) % k+k, i+k) for i in range(k)]
    m.add(verts, faces, tone, part)


def ring(m, outer, inner, z0, z1, tone, part="Stone"):
    k = len(outer)
    verts = [(x, y, z) for z in (z0, z1) for x, y, *_ in outer]+[(x, y, z) for z in (z0, z1) for x, y, *_ in inner]
    faces = []
    for i in range(k):
        j = (i+1) % k
        faces += [(i, j, k+j, k+i), (2*k+j, 2*k+i, 3*k+i, 3*k+j), (k+i, k+j, 3*k+j, 3*k+i), (i, 2*k+i, 2*k+j, j)]
    m.add(verts, faces, tone, part)


def frustum(m, lower, z0, upper, z1, tone, part="Slate"):
    k = len(lower)
    verts = [(x, y, z0) for x, y, *_ in lower]+[(x, y, z1) for x, y, *_ in upper]
    faces = [t[::-1] for t in triangulate([p[:2] for p in lower])]+[tuple(i+k for i in t) for t in triangulate([p[:2] for p in upper])]
    faces += [(i, (i+1) % k, (i+1) % k+k, i+k) for i in range(k)]
    m.add(verts, faces, tone, part)


def obox(m, o, u, n, t0, t1, d0, d1, z0, z1, tone, part="Stone"):
    """A box in an edge's frame: t along u from o, d along the outward normal n, z absolute (or per-end pairs (z at t0, z at t1))."""
    za = z0 if isinstance(z0, tuple) else (z0, z0)
    zb = z1 if isinstance(z1, tuple) else (z1, z1)
    def at(t, d, z):
        return (o[0]+u[0]*t+n[0]*d, o[1]+u[1]*t+n[1]*d, z)
    verts = [at(t0, d0, za[0]), at(t1, d0, za[1]), at(t1, d1, za[1]), at(t0, d1, za[0]),
             at(t0, d0, zb[0]), at(t1, d0, zb[1]), at(t1, d1, zb[1]), at(t0, d1, zb[0])]
    m.add(verts, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tone, part)


def solid(m, o, u, n, shape, d0, d1, tone, part="Stone"):
    """A (t, z) outline in the vertical plane through o along u, extruded from d0 to d1 along n."""
    if area(shape) < 0:
        shape = shape[::-1]
    k = len(shape)
    verts = [(o[0]+u[0]*t+n[0]*d, o[1]+u[1]*t+n[1]*d, z) for d in (d0, d1) for t, z in shape]
    tris = triangulate(shape)
    faces = [t[::-1] for t in tris]+[tuple(i+k for i in t) for t in tris]
    faces += [(i, (i+1) % k, (i+1) % k+k, i+k) for i in range(k)]
    m.add(verts, faces, tone, part)


def disc(m, o, u, n, t, z, r, d0, d1, tone, part="Stone", sides=16):
    solid(m, o, u, n, [(t+r*math.cos(a*math.tau/sides), z+r*math.sin(a*math.tau/sides)) for a in range(sides)], d0, d1, tone, part)


# ---- buildings ------------------------------------------------------------------------------------------------------------------
def floors(top, pitch, first, band, tone, part="Stone", head=.3):
    """Spandrel bands: one per floor line from `first` up while a full window still fits under the parapet (1 m below `top`)."""
    out, z = [], first
    while z+band-head+1.4 < top-1.0:
        out.append((z-head, z+band-head, tone, part))
        z += pitch
    return out


def block(m, poly, top, bands, bay=3.4, pier=(.8, BRICK, "Brick"), parapet=(1.0, CONCRETE, "Stone"), plinth=(.9, DARK_BRICK, "Brick"),
          roof=ROOF, core=GLASS):
    """A flat-roofed block on its footprint: a glazed core 0.35 m in, set-back spandrel rings (bands), piers proud of them at each bay
    on the outer edges, square corner piers, a plinth and a parapet ring whose top is the block's DSM height `top`. Edges made by
    clip() are party walls: a plain brick panel, no piers."""
    ground = min(m.grade(x, y) for x, y, *_ in poly)
    plain = [(x, y) for x, y, *_ in poly]
    prism(m, offset(plain, -.35), ground-.35, top-.55, core, "Slate")
    prism(m, offset(plain, -.34), top-.75, top-.5, roof, "Slate")
    if plinth:
        ring(m, offset(plain, -.02), offset(plain, -.42), ground-.3, ground+plinth[0], plinth[1], plinth[2])
    for z0, z1, tone, part in bands:
        ring(m, offset(plain, -.08), offset(plain, -.45), z0, z1, tone, part)
    ring(m, offset(plain, .12), offset(plain, -.5), top-parapet[0], top, parapet[1], parapet[2])
    k = len(poly)
    for i in range(k):
        a, b = poly[i], poly[(i+1) % k]
        u, n, length = edge(a, b)
        if len(a) > 2:                    # a party wall made by the cut
            obox(m, a, u, n, .03, length-.03, 0, -.4, ground-.25, top-.05, BRICK, "Brick")
            continue
        if pier:
            count = max(1, round(length/bay))
            for j in range(1, count):
                t = j*length/count
                obox(m, a, u, n, t-pier[0]/2, t+pier[0]/2, 0, -.55, ground-.25, top-.15, pier[1], pier[2])
        prev = poly[i-1]
        _, _, before = edge(prev, a)
        turn = (a[0]-prev[0])*(b[1]-a[1])-(a[1]-prev[1])*(b[0]-a[0])
        if len(prev) == 2 and len(a) == 2 and turn > 0 and pier and min(before, length) > 2.5:   # a convex corner, no party wall
            w = pier[0]+.1
            obox(m, a, u, n, -.05, w-.05, .05, -(w-.05), ground-.2, top-.1, pier[1], pier[2])


def mansard(m, poly, eaves, top, bay, rows):
    """A zinc mansard rising from inside the parapet (eaves) to a flat top, with a dormer at each bay of the long edges per row."""
    plain = [(x, y) for x, y, *_ in poly]
    base, rise = eaves-.3, top-eaves+.3
    frustum(m, offset(plain, -.2), base, offset(plain, -2.6), top, ZINC)
    k = len(poly)
    for i in range(k):
        a, b = poly[i], poly[(i+1) % k]
        u, n, length = edge(a, b)
        if length < 8 or len(a) > 2:
            continue
        count = max(1, round(length/bay))
        for j in range(count):
            t = (j+.5)*length/count
            if t < 3.2 or t > length-3.2:
                continue
            for z0 in rows:
                inset = .2+(z0-base)/rise*2.4
                front = -(inset-.12)
                obox(m, a, u, n, t-.78, t+.78, front, front-1.9, z0, z0+1.95, ZINC, "Slate")
                obox(m, a, u, n, t-.52, t+.52, front+.03, front-.2, z0+.35, z0+1.6, GLASS, "Slate")


def tower(m):
    """Basil Spence's 1970 tower (OSM 33849701): 30 floors of exposed-aggregate spandrels and ribbon glazing between pale fins on a
    5 m glazed base, a zinc-clad top floor, a concrete parapet and the crown's blades (LiDAR: roof 106 m OD, blades to 114 m)."""
    poly = m.bng(OSM["tower"])
    ground = min(m.grade(x, y) for x, y in poly)
    prism(m, offset(poly, -.4), ground-.35, 105.45, GLASS, "Slate")
    prism(m, offset(poly, -.39), 105.2, 105.5, ROOF, "Slate")
    z = 21.0
    while z < 101.5:
        ring(m, offset(poly, -.05), offset(poly, -.6), z, z+1.05, AGGREGATE)
        z += 2.85
    ring(m, offset(poly, .06), offset(poly, -.62), 102.25, 105.6, ZINC, "Slate")       # the zinc-clad top floor
    ring(m, offset(poly, .14), offset(poly, -.66), 105.6, 108.0, CONCRETE)              # the crown's parapet
    for i in range(4):
        a, b = poly[i], poly[(i+1) % 4]
        u, n, length = edge(a, b)
        for f in (.31, .69):                                                             # two fins each face, the middle bay wider
            t = f*length
            obox(m, a, u, n, t-.45, t+.45, .45, -.9, ground-.3, 107.9, CONCRETE)
            blade = [(t-.45, 107.85), (t+.45, 107.85), (t+.45, 111.4), (t, 114.3), (t-.45, 111.4)]
            solid(m, a, u, n, blade, .4, -1.7, CONCRETE)
        obox(m, a, u, n, -.25, 1.0, .25, -1.0, ground-.25, 109.6, CONCRETE)               # corner piers, stepped above the parapet
        solid(m, a, u, n, [(-.24, 109.55), (.99, 109.55), (.99, 110.4), (-.24, 111.2)], .24, -.99, CONCRETE)


def wall_line():
    """South Carriage Drive's centreline moved WALL_OFF to its south side (the barracks' side), as BNG points."""
    road = next(e for e in GRAPH["edges"] if e["id"] == "south-carriage-drive-1")
    pts = [(p["e"], p["n"], p["h"]) for p in road["points"] if 527230 < p["e"] < 527615]
    out = []
    for i, (e, n, h) in enumerate(pts):
        a, b = pts[max(0, i-1)], pts[min(len(pts)-1, i+1)]
        u, right, _ = edge(a, b)
        out.append((e+right[0]*WALL_OFF, n+right[1]*WALL_OFF, h))
    return out


def tube(m, line, low, high, width, tone, part, extend=0):
    """A wall along a polyline of local (x, y, h) points with mitred joints, from low(p) to high(p), its ends pushed out by extend."""
    if extend:
        (u0, _, _), (u1, _, _) = edge(line[0], line[1]), edge(line[-2], line[-1])
        line = [(line[0][0]-u0[0]*extend, line[0][1]-u0[1]*extend, line[0][2]), *line[1:-1],
                (line[-1][0]+u1[0]*extend, line[-1][1]+u1[1]*extend, line[-1][2])]
    k = len(line)
    verts = []
    for i, p in enumerate(line):
        u, n, _ = edge(line[max(0, i-1)], line[min(k-1, i+1)])
        for s in (-1, 1):
            verts.append((p[0]+n[0]*s*width/2, p[1]+n[1]*s*width/2, low(p)))
            verts.append((p[0]+n[0]*s*width/2, p[1]+n[1]*s*width/2, high(p)))
    faces = []
    for i in range(k-1):
        a, b = 4*i, 4*(i+1)
        faces += [(a, b, b+1, a+1), (a+3, b+3, b+2, a+2), (a+1, b+1, b+3, a+3), (a, a+2, b+2, b)]
    faces += [(0, 1, 3, 2), (4*(k-1)+2, 4*(k-1)+3, 4*(k-1)+1, 4*(k-1))]
    m.add(verts, faces, tone, part)


def frontage(m, buildings):
    """The brick boundary wall along the park (3 m, coped), broken by the buildings that stand on the line, and the pediment gate."""
    line = [(*m.local(e, n), h) for e, n, h in wall_line()]
    g = min(range(len(line)-1), key=lambda i: abs(line[i][0]+m.origin[0]-GATE_E))
    a, b = line[g], line[g+1]
    u, n, _ = edge(a, b)
    n = (-n[0], -n[1])                                       # toward the road
    s = ((GATE_E-m.origin[0])-a[0])/u[0]
    o = (a[0]+u[0]*s, a[1]+u[1]*s)
    def clear(p):
        if any(inside(offset(poly, .4), *p[:2]) for poly in buildings):
            return False
        return abs((p[0]-o[0])*u[0]+(p[1]-o[1])*u[1]) > 8.8          # the gate's side panels take over
    dense = []
    for p, q in zip(line, line[1:]):
        steps = max(1, math.ceil(math.hypot(q[0]-p[0], q[1]-p[1])/2))
        dense += [tuple(a+(b-a)*i/steps for a, b in zip(p, q)) for i in range(steps)]
    dense.append(line[-1])
    runs, run = [], []
    for p in dense:
        if clear(p):
            run.append(p)
        elif run:
            runs.append(run)
            run = []
    runs.append(run)
    for run in runs:
        if len(run) > 2:
            # the pavement follows the drive (its graph height): the wall's top runs level with it, its foot below the terrain too
            foot = lambda p: min(m.grade(*p[:2]), p[2])-.45
            tube(m, run, foot, lambda p: p[2]+2.95, .45, BRICK, "Brick")
            tube(m, run, lambda p: p[2]+2.85, lambda p: p[2]+3.1, .6, CONCRETE, "Stone", extend=.05)
    gate(m, o, u, n, line[g][2]+.1)


def gate(m, o, u, n, ground):
    """The park gate: two Portland piers 6.5 m apart carrying a long entablature and an 18 m pediment (apex 11 m) with a clock and two
    horses' heads among scrolls in the tympanum (no cypher, no arms); brick panels under the entablature's ends; iron gates."""
    z0 = min(ground, m.grade(*o))-.4
    for side in (-1, 1):
        t = side*3.25
        obox(m, o, u, n, t-1.12, t+1.12, .55, -.65, z0+.03, ground+4.6, STONE)                # piers
        obox(m, o, u, n, t-1.2, t+1.2, .63, -.73, z0, ground+.55, STONE)                       # their plinths
        a, b = sorted((side*4.37, side*8.9))
        obox(m, o, u, n, a, b, .2, -.25, z0+.02, ground+4.55, BRICK, "Brick")                 # panels under the beam's ends
        a, b = sorted((side*.05, side*2.15))
        for z in (.1, 4.2):                                                                    # the gate leaves' rails
            obox(m, o, u, n, a, b, .06, -.06, ground+z, ground+z+.2, IRON, "Slate")
        for k in range(9):                                                                     # the gate leaves' bars
            x = side*(.25+k*.23)
            obox(m, o, u, n, x-.025, x+.025, .1, -.1, ground+.15, ground+4.35, IRON, "Slate")
    obox(m, o, u, n, -9.0, 9.0, .62, -.72, ground+4.6, ground+5.3, STONE)                    # entablature
    obox(m, o, u, n, -9.25, 9.25, .78, -.86, ground+5.3, ground+5.75, STONE)                 # cornice
    apex = ground+11.0
    solid(m, o, u, n, [(-9.2, ground+5.75), (9.2, ground+5.75), (0, apex)], .5, -.6, STONE)  # tympanum
    for side in (-1, 1):                                                                       # raking cornices
        if side > 0:   # the two meet at the apex without sharing a vertex (welded, they would wind against each other)
            obox(m, o, u, n, 0, 9.45, .8, -.84, (apex-.16, ground+5.55), (apex+.31, ground+6.0), STONE)
        else:
            obox(m, o, u, n, -9.45, 0, .8, -.84, (ground+5.55, apex-.15), (ground+6.0, apex+.3), STONE)
    disc(m, o, u, n, 0, ground+7.9, 1.05, .62, .5, CLOCK)                                    # the clock
    disc(m, o, u, n, 0, ground+7.9, 1.22, .58, .45, STONE, sides=20)
    for ang, length in ((30, .72), (240, .52)):                                             # its hands at twenty past eight
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        hand = [(-.1*c+.035*sn, -.1*sn-.035*c), (length*c+.035*sn, length*sn-.035*c), (length*c-.035*sn, length*sn+.035*c),
                (-.1*c-.035*sn, -.1*sn+.035*c)]
        solid(m, o, u, n, [(t, ground+7.9+z) for t, z in hand], .66 if ang == 30 else .68, .6 if ang == 30 else .61, IRON, "Slate")
    for side in (-1, 1):                                                                       # horses' heads, necks arched
        head = [(1.6, 6.3), (2.2, 6.25), (2.9, 6.6), (3.3, 7.3), (3.1, 8.2), (2.55, 8.95), (2.05, 9.15), (1.55, 9.0), (1.2, 8.45),
                (1.45, 7.7), (1.75, 7.2), (1.5, 6.7)]
        solid(m, o, u, n, [(side*t, ground+z) for t, z in head], .7, .5, STONE)
        for k in range(3):                                                                     # scrolls toward the corners
            t = side*(4.2+k*1.45)
            disc(m, o, u, n, t, ground+6.35+.42*(2-k), .48-.08*k, .62, .5, STONE, sides=10)


def low(m, poly):
    return min(m.grade(x, y) for x, y, *_ in poly)


def barracks():
    m = Site("hyde-park-barracks", BARRACKS, BARRACKS_PALETTE)
    tower(m)
    for key, top in (("west-a", 31.0), ("west-b", 30.0)):                   # DSM 30-31 (and a 35 m plant room, left out)
        poly = m.bng(OSM[key])
        block(m, poly, top, floors(top, 3.0, low(m, poly)+4.0, 1.05, CONCRETE))
    # 379084043: the riding school (DSM 24 m OD) west of 527405.5 E, a four-storey block (31 m) east of it
    school = m.bng(OSM["school"])
    cut = 527405.5-m.origin[0]
    hall, east = clip(school, 1, 0, cut), clip(school, -1, 0, -cut)
    block(m, hall, 22.6, [(low(m, hall)+.9, 20.75, BRICK, "Brick")], bay=5.2, roof=ZINC)
    span = [p[:2] for p in clip(hall, 0, -1, -(179711.2-m.origin[1]))]
    frustum(m, offset(span, -.2), 22.3, offset(span, -7.6), 24.2, ZINC)
    block(m, east, 31.0, floors(31.0, 3.1, low(m, east)+3.9, 1.05, CONCRETE))
    # 379084044: the low range to the west (DSM 23 m), the main range along Knightsbridge (eaves 31, zinc mansard to 39.9 m; DSM
    # 40-41) and its north wing (36 m). Split on the OSM corners; "party" marks an edge shared with the next part.
    o = m.origin
    L = lambda e, n, *f: (e-o[0], n-o[1], *f)
    nub = ccw([L(527417.9, 179701.0), L(527418.4, 179695.8), L(527440.5, 179697.8, "party"), L(527441.2, 179703.1)])
    rng = ccw([L(527441.0, 179692.6), L(527524.4, 179700.0), L(527523.15, 179713.9, "party"), L(527500.1, 179713.7),
               L(527441.0, 179708.4)])
    wing = ccw([L(527500.1, 179713.7, "party"), L(527523.15, 179713.9), L(527520.8, 179740.0), L(527497.9, 179738.0)])
    for poly, top, first in ((nub, 23.0, 3.6), (rng, 31.0, 4.4), (wing, 36.0, 4.4)):
        block(m, poly, top, floors(top, 3.15, low(m, poly)+first, 1.1, CONCRETE))
    mansard(m, rng, 31.0, 39.9, 3.6, (31.55, 35.25))
    # 633596102: the east block, four storeys (DSM 31 m) to the south-west, the stables lower (25.5 m) to the north and east
    east_block = m.bng(OSM["east"])
    west_part = clip(east_block, 1, 0, 527571.5-o[0])
    stables = clip(east_block, -1, 0, -(527571.5-o[0]))
    south = clip(west_part, 0, 1, 179736.5-o[1])
    north = clip(west_part, 0, -1, -(179736.5-o[1]))
    for poly, top in ((south, 31.0), (north, 25.42), (stables, 25.5)):   # 8 cm apart: their parapets cross the party line
        block(m, poly, top, floors(top, 3.0, low(m, poly)+3.8, 1.0, CONCRETE))
    frontage(m, [m.bng(OSM[k]) for k in OSM])
    return m


def verify_barracks(m):
    tree, verts, tris = bvh(m)
    assert 8000 < tris <= 50000, tris                    # art bible: hero landmark LOD0
    top = max(v[2] for v in verts)
    assert 113.8 < top < 114.8, top                      # the crown's blades (LiDAR p99 114.4 m OD)
    road = next(e for e in GRAPH["edges"] if e["id"] == "south-carriage-drive-1")
    points = [(p["e"], p["n"], p["h"]) for p in road["points"] if 527230 < p["e"] < 527615]
    check_ribbon(m, tree, points, road["widthM"], 4.5, (-40, 60, -200, 200))   # (y0, y1, x0, x1)
    print(f"{m.name}: {tris} triangles, top {top:.2f}")


BUILDERS = {"hyde-park-barracks": (barracks, verify_barracks)}


if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else list(BUILDERS)
    for name in wanted:
        build, verify = BUILDERS[name]
        asset = build()
        verify(asset)
        write(asset, prepare_mesh)
