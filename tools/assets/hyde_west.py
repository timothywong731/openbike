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
# the pediment gate's centre on the frontage: the DSM's gate spans 527445-527463 E, its apex at 527454, which the DSM's 1.5 m shift
# west of OSM (M10, and the tower here) puts at 527455.5; it is centred on the crossing of the barracks' drive (OSM 447322474, its
# 4 m ribbon crossing the wall line at 527454.9-527458.9 E), so the drive runs clear between the piers' plinths (4.1 m apart)
GATE_E = 527456.9
WALL_OFF = 10.0            # the boundary wall's face from South Carriage Drive's centreline (DSM, and the pediment's photo)
# the wall ends where its line meets the east block's north face (OSM 633596102): east of there the stables' own face is the
# boundary (the line runs 0-1.1 m in front of it), and Park Close (OSM 19851861) beyond the block is open (the DSM at ground)
WALL_END = 527573.5

# Brick (Spence's dark red-brown: the photographs read #603832-#6d3932, hue 0-8 degrees), dark brick, pale concrete, exposed
# aggregate, glass (dark grey), zinc, the pediment's stone, iron, clock face, roof, the bays' pale spandrel panels, grey concrete (the
# gate's posts and beam, the blocks' plinths and arcade). Wave G: the brick a shade cooler and greyer (0.17's 6f3f35 read orange,
# #d66d4b, in the low sun), the pale tones down from near white (d8d0c1, d6c9b0 and ece4d0 burnt out at golden hour).
BARRACKS_PALETTE = "5f3937 4a2c2a c2b9a8 8d7a66 363c41 857e80 bfb5a0 26282c d6cfbd 5f6266 aba08c 8f887d"
BRICK, DARK_BRICK, CONCRETE, AGGREGATE, GLASS, ZINC, STONE, IRON, CLOCK, ROOF, PANEL, GREY = range(12)
PIER = (1.7, BRICK, "Brick")      # the blocks' brick piers: as wide as the window strips between them (photographs)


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
SILL, WINDOW = .9, 1.45      # a ribbon window's sill over its floor line, and its height


def floors(top, pitch, ground, first):
    """Spence's elevation between the piers (the concept, the photographs): pale spandrel panels and horizontal ribbon windows, not a
    full-height glazed core. Per floor line z, from `first` up while a whole window fits under the parapet (1 m below `top`): a pale
    concrete slab band (z-0.3 to z+0.05) and a window from z+SILL, WINDOW tall; the ground storey's window ends 0.35 m under the
    first band. Pale concrete panels fill the rest from the plinth to the parapet, 0.13 m proud of the glazed core (which shows only
    at the windows), the bands proud of them: between block()'s wide brick piers they read as Spence's window strips with pale
    spandrels (wave G; 0.17's brick spandrels made the elevation a brick box). Rings: (z0, z1, tone, part, outer, inner offset)."""
    lines, z = [], first
    while z+SILL+WINDOW < top-1.1:
        lines.append(z)
        z += pitch
    windows = [(first-.65-WINDOW, first-.65)]+[(z+SILL, z+SILL+WINDOW) for z in lines]
    solid = [ground+.88, *(e for w in windows for e in w), top-.98]
    out = [(a, b, PANEL, "Stone", -.22, -.38) for a, b in zip(solid[::2], solid[1::2])]   # -.38: not a party wall's -.4 plane
    return out+[(z-.3, z+.05, CONCRETE, "Stone", -.08, -.45) for z in lines]


def block(m, poly, top, bands, bay=3.4, pier=(.8, BRICK, "Brick"), parapet=(1.0, CONCRETE, "Stone"), plinth=(.9, DARK_BRICK, "Brick"),
          roof=ROOF, core=GLASS, party=None, arcade=None):
    """A flat-roofed block on its footprint: a glazed core 0.35 m in, set-back spandrel rings (bands), piers proud of them at each bay
    on the outer edges, square corner piers, a plinth and a parapet ring whose top is the block's DSM height `top`. Edges made by
    clip() are party walls: a plain brick panel, no piers, up to `party` (the lower neighbour's top) where the block stands higher than
    its neighbour, its own windows and bands above. arcade: the first floor's line; the ground storey toward the park (an edge
    facing north) gets a grey concrete segmental arch head in each bay under it (the photographs' arcade behind the wall)."""
    ground = min(m.grade(x, y) for x, y, *_ in poly)
    plain = [(x, y) for x, y, *_ in poly]
    prism(m, offset(plain, -.35), ground-.35, top-.55, core, "Slate")
    prism(m, offset(plain, -.34), top-.75, top-.5, roof, "Slate")
    if plinth:
        ring(m, offset(plain, -.02), offset(plain, -.42), ground-.3, ground+plinth[0], plinth[1], plinth[2])
    for z0, z1, tone, part, *depth in bands:
        outer, inner = depth or (-.08, -.45)
        ring(m, offset(plain, outer), offset(plain, inner), z0, z1, tone, part)
    ring(m, offset(plain, .12), offset(plain, -.5), top-parapet[0], top, parapet[1], parapet[2])
    k = len(poly)
    for i in range(k):
        a, b = poly[i], poly[(i+1) % k]
        u, n, length = edge(a, b)
        if len(a) > 2:                    # a party wall made by the cut
            obox(m, a, u, n, .03, length-.03, 0, -.4, ground-.25, (top if party is None else party)-.05, BRICK, "Brick")
            if party is not None and pier:                     # the face over the lower neighbour gets its piers too
                count = max(1, round(length/bay))
                ends = (len(poly[i-1]) == 2, len(b) == 2)       # no end pier where the next edge is party too (they would meet)
                for j in range(0 if ends[0] else 1, count+1 if ends[1] else count):
                    t = min(max(j*length/count, pier[0]/2+.06), length-pier[0]/2-.06)
                    obox(m, a, u, n, t-pier[0]/2, t+pier[0]/2, .01, -.55, party-.3, top-.15, pier[1], pier[2])
            continue
        if pier:
            count = max(1, round(length/bay))
            for j in range(1, count):
                t = j*length/count
                obox(m, a, u, n, t-pier[0]/2, t+pier[0]/2, 0, -.55, ground-.25, top-.15, pier[1], pier[2])
            if arcade is not None and n[1] > .5:
                for j in range(count):
                    t0, t1 = max(j*length/count+pier[0]/2, pier[0]+.05), min((j+1)*length/count-pier[0]/2, length-pier[0]-.05)
                    if t1-t0 > .8:
                        arch(m, a, u, n, t0, t1, arcade-1.35, arcade-.75, arcade-.29)
        prev = poly[i-1]
        _, _, before = edge(prev, a)
        turn = (a[0]-prev[0])*(b[1]-a[1])-(a[1]-prev[1])*(b[0]-a[0])
        if len(prev) == 2 and len(a) == 2 and turn > 0 and pier and min(before, length) > 2.5:   # a convex corner, no party wall
            w = pier[0]+.1
            obox(m, a, u, n, -.05, w-.05, .05, -(w-.05), ground-.2, top-.1, pier[1], pier[2])


def arch(m, o, u, n, t0, t1, spring, crown, top):
    """A grey concrete segmental arch head across a bay from t0 to t1 (along u from o): its soffit springs at `spring` and rises to
    `crown`, its face 0.09 m behind the bay's line (in front of the panels, behind the piers), up to `top`."""
    half, rise = (t1-t0)/2, crown-spring
    r = (half*half+rise*rise)/(2*rise)
    mid, z0 = (t0+t1)/2, crown-r
    a0 = math.asin(half/r)
    soffit = [(mid+r*math.sin(a0-2*a0*i/8), z0+r*math.cos(a0-2*a0*i/8)) for i in range(9)]    # t1 -> t0 over the crown
    solid(m, o, u, n, [(t0, top), (t1, top)]+soffit, -.09, -.3, GREY)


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
    return [p for p in out if p[0] < WALL_END]


def crossings(line, chunks=("1054_359", "1055_359")):
    """(e, n, half width) where a mapped road (world.json) or footpath (footpaths.json, taken as 2 m) crosses the BNG polyline."""
    ways = []
    for key in chunks:
        folder = DATA / "chunks" / key
        ways += [(r["points"], r["width_m"]/2) for r in json.loads((folder / "world.json").read_bytes())["roads"]]
        ways += [(p["points"], 1.0) for p in json.loads((folder / "footpaths.json").read_bytes())["paths"]]
    out = []
    for points, half in ways:
        for a, b in zip(points, points[1:]):
            for p, q in zip(line, line[1:]):
                d = (b[0]-a[0])*(q[1]-p[1])-(b[1]-a[1])*(q[0]-p[0])
                if abs(d) < 1e-12:
                    continue
                t = ((p[0]-a[0])*(q[1]-p[1])-(p[1]-a[1])*(q[0]-p[0]))/d
                s = ((p[0]-a[0])*(b[1]-a[1])-(p[1]-a[1])*(b[0]-a[0]))/d
                if 0 <= t <= 1 and 0 <= s <= 1:
                    out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]), half))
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
    """The brick boundary wall along the park (3 m, coped), broken by the buildings that stand on the line, by every mapped road and
    footpath that crosses it (the path's width and 0.5 m each side) and by the pediment gate. The line is searched every 0.1 m so the
    wall runs exactly to each break: 0.1 m into a block's footprint, then on 0.35 m where it meets the block, past its brick face
    (which stands 0.22 m behind the footprint: wave G's through-rays found a 0.12 m slot there; a 0.45 m stop instead ran the wall
    along the riding school's face, which the line meets at 5 degrees), and into the gate's side panels (0.15's 2 m samples and
    0.4 m clearance left 1-2 m slots), with a cross-section about every 2 m between."""
    bng_line = wall_line()
    line = [(*m.local(e, n), h) for e, n, h in bng_line]
    ways = [(*m.local(e, n), half+.5) for e, n, half in crossings(bng_line)]
    g = min(range(len(line)-1), key=lambda i: abs(line[i][0]+m.origin[0]-GATE_E))
    a, b = line[g], line[g+1]
    u, n, _ = edge(a, b)
    n = (-n[0], -n[1])                                       # toward the road
    s = ((GATE_E-m.origin[0])-a[0])/u[0]
    o = (a[0]+u[0]*s, a[1]+u[1]*s)
    blocks = [offset(poly, -.1) for poly in buildings]
    def clear(p):
        if any(inside(b, *p[:2]) for b in blocks):
            return False
        if any(math.hypot(p[0]-x, p[1]-y) < half for x, y, half in ways):
            return False
        return abs((p[0]-o[0])*u[0]+(p[1]-o[1])*u[1]) > 8.8          # the gate's side panels (to 8.9) take over
    dense = []                                                       # (point, keep: a corner of the line or a 2 m section)
    for p, q in zip(line, line[1:]):
        steps = max(1, math.ceil(math.hypot(q[0]-p[0], q[1]-p[1])/.1))
        dense += [(tuple(a+(b-a)*i/steps for a, b in zip(p, q)), i == 0 or i % 20 == 0) for i in range(steps)]
    dense.append((line[-1], True))
    runs, run = [], []
    for p, keep in dense:
        if clear(p):
            run.append((p, keep))
        elif run:
            runs.append(run)
            run = []
    runs.append(run)
    for run in runs:
        run = [p for i, (p, keep) in enumerate(run) if keep or i in (0, len(run)-1)]
        while len(run) > 2 and math.dist(run[-1][:2], run[-2][:2]) < .5:
            del run[-2]                                              # no sliver section just short of either end
        while len(run) > 2 and math.dist(run[0][:2], run[1][:2]) < .5:
            del run[1]
        if len(run) > 1:
            def into(a, b):                                          # b, pushed on 0.35 m if the line meets a block there
                u, _, _ = edge(a, b)
                q = (b[0]+u[0]*.35, b[1]+u[1]*.35, b[2])
                return q if any(inside(k, *q[:2]) for k in blocks) else b
            run[0], run[-1] = into(run[1], run[0]), into(run[-2], run[-1])
        if len(run) > 1 and math.dist(run[0][:2], run[-1][:2]) > .5:
            # the pavement follows the drive (its graph height): the wall's top runs level with it, its foot below the terrain too
            foot = lambda p: min(m.grade(*p[:2]), p[2])-.45
            tube(m, run, foot, lambda p: p[2]+2.95, .45, BRICK, "Brick")
            tube(m, run, lambda p: p[2]+2.85, lambda p: p[2]+3.1, .6, CONCRETE, "Stone", extend=.05)
    gate(m, o, u, n, line[g][2]+.1)


def gate(m, o, u, n, ground):
    """The park gate: two grey concrete piers 6.5 m apart, each a pair of posts, carrying a long concrete entablature and an 18 m
    pediment (apex 11 m) whose pale stone tympanum holds a clock and two horses' heads among scrolls (no cypher, no arms); brick
    panels under the entablature's ends; iron gates. Wave G (photographs, look only): the piers and frame grey board-marked concrete,
    only the carving pale (0.17 had the whole gate in one near-white Portland tone that burnt out at golden hour)."""
    z0 = min(ground, m.grade(*o))-.4
    for side in (-1, 1):
        t = side*3.25
        a, b = sorted((side*2.13, side*3.25))
        obox(m, o, u, n, a, b, .55, -.65, z0+.03, ground+4.6, GREY)                           # the inner post (the opening's)
        a, b = sorted((side*3.2, side*4.37))
        obox(m, o, u, n, a, b, .45, -.55, z0+.04, ground+4.59, GREY)                          # the outer post, set back 0.1 m
        obox(m, o, u, n, t-1.2, t+1.2, .63, -.73, z0, ground+.55, GREY)                        # their plinth
        a, b = sorted((side*4.37, side*8.9))
        obox(m, o, u, n, a, b, .2, -.25, z0+.02, ground+4.55, BRICK, "Brick")                 # panels under the beam's ends
        a, b = sorted((side*.05, side*2.15))
        for z in (.1, 4.2):                                                                    # the gate leaves' rails
            obox(m, o, u, n, a, b, .06, -.06, ground+z, ground+z+.2, IRON, "Slate")
        for k in range(9):                                                                     # the gate leaves' bars
            x = side*(.25+k*.23)
            obox(m, o, u, n, x-.025, x+.025, .1, -.1, ground+.15, ground+4.35, IRON, "Slate")
    obox(m, o, u, n, -9.0, 9.0, .62, -.72, ground+4.6, ground+5.3, GREY)                     # entablature
    obox(m, o, u, n, -9.25, 9.25, .78, -.86, ground+5.3, ground+5.75, GREY)                  # cornice
    apex = ground+11.0
    solid(m, o, u, n, [(-9.2, ground+5.75), (9.2, ground+5.75), (0, apex)], .5, -.6, STONE)  # tympanum
    for side in (-1, 1):                                                                       # raking cornices
        if side > 0:   # the two meet at the apex without sharing a vertex (welded, they would wind against each other)
            obox(m, o, u, n, 0, 9.45, .8, -.84, (apex-.16, ground+5.55), (apex+.31, ground+6.0), GREY)
        else:
            obox(m, o, u, n, -9.45, 0, .8, -.84, (ground+5.55, apex-.15), (ground+6.0, apex+.3), GREY)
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


def spence(m, poly, first):
    """block()'s Spence elevation for a block of floors(): wide brick piers, a grey concrete plinth, the arcade toward the park."""
    return dict(pier=PIER, plinth=(.9, GREY, "Stone"), arcade=low(m, poly)+first)


def barracks():
    m = Site("hyde-park-barracks", BARRACKS, BARRACKS_PALETTE)
    tower(m)
    for key, top in (("west-a", 31.0), ("west-b", 30.0)):                   # DSM 30-31 (and a 35 m plant room, left out)
        poly = m.bng(OSM[key])
        block(m, poly, top, floors(top, 3.0, low(m, poly), low(m, poly)+4.0), **spence(m, poly, 4.0))
    # 379084043: the riding school (DSM 24 m OD) west of 527405.5 E, a four-storey block (31 m) east of it
    school = m.bng(OSM["school"])
    cut = 527405.5-m.origin[0]
    hall, east = clip(school, 1, 0, cut), clip(school, -1, 0, -cut)
    block(m, hall, 22.6, [(low(m, hall)+.9, 20.75, BRICK, "Brick")], bay=5.2, roof=ZINC)
    span = [p[:2] for p in clip(hall, 0, -1, -(179711.2-m.origin[1]))]
    frustum(m, offset(span, -.2), 22.3, offset(span, -7.6), 24.2, ZINC)
    block(m, east, 31.0, floors(31.0, 3.1, low(m, east), low(m, east)+3.9), party=22.62, **spence(m, east, 3.9))  # windowed over the hall
    # 379084044: the low range to the west (DSM 23 m), the main range along Knightsbridge (eaves 31, zinc mansard to 39.9 m; DSM
    # 40-41) and its north wing (36 m). Split on the OSM corners; "party" marks an edge shared with the next part.
    o = m.origin
    L = lambda e, n, *f: (e-o[0], n-o[1], *f)
    nub = ccw([L(527417.9, 179701.0), L(527418.4, 179695.8), L(527440.5, 179697.8, "party"), L(527441.2, 179703.1)])
    rng = ccw([L(527441.0, 179692.6), L(527524.4, 179700.0), L(527523.15, 179713.9, "party"), L(527500.1, 179713.7),
               L(527441.0, 179708.4)])
    wing = ccw([L(527500.1, 179713.7, "party"), L(527523.15, 179713.9), L(527520.8, 179740.0), L(527497.9, 179738.0)])
    for poly, top, first in ((nub, 23.0, 3.6), (rng, 31.0, 4.4), (wing, 36.0, 4.4)):
        block(m, poly, top, floors(top, 3.15, low(m, poly), low(m, poly)+first), **spence(m, poly, first))
    mansard(m, rng, 31.0, 39.9, 3.6, (31.55, 35.25))
    # 633596102: the east block, four storeys (DSM 31 m) to the south-west, the stables lower (25.5 m) to the north and east
    east_block = m.bng(OSM["east"])
    west_part = clip(east_block, 1, 0, 527571.5-o[0])
    stables = clip(east_block, -1, 0, -(527571.5-o[0]))
    south = clip(west_part, 0, 1, 179736.5-o[1])
    north = clip(west_part, 0, -1, -(179736.5-o[1]))
    for poly, top in ((south, 31.0), (north, 25.42), (stables, 25.5)):   # 8 cm apart: their parapets cross the party line
        block(m, poly, top, floors(top, 3.0, low(m, poly), low(m, poly)+3.8), party=25.5 if top > 30 else None, **spence(m, poly, 3.8))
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


# ---- the Serpentine Lido and its lakeside deck ----------------------------------------------------------------------------------
# OSM way 27186053 (the lido's buildings) in the building's own frame: s along its lake front (8.64 degrees south of east) from the
# north-west corner, t north. EA DSM (tile 527000_179500): the pavilion's eaves 19.5, its hipped roof's ridge 21.5-22 and the clock
# cupola 23.9 m OD; the west wing and the range behind flat at 18.8-19.0; the east wing's roof 18.6-19.2, level with the slope
# behind it (the DTM's ground there); the lake front 15.8-15.9, the shore 15.4, the lake 14.98.
LIDO = (527140.0, 179995.0)
LIDO_ID = "osm-27186053"
LIDO_P0 = (527118.6, 180010.3)
LIDO_U = (0.98864, -0.15027)
LIDO_N = (0.15027, 0.98864)
# Brick (the lido's dark stock), painted white, slate, glass, iron, gravel, timber, canvas, clock dial, lead
LIDO_PALETTE = "7b4636 ece8df 5c6269 35424a 26282c b9a98b 8a6a4c f0ece2 2f5f66 6f7378"
L_BRICK, L_WHITE, L_SLATE, L_GLASS, L_IRON, L_GRAVEL, L_TIMBER, L_CANVAS, L_DIAL, L_LEAD = range(10)


def lido_frame(m):
    o = (LIDO_P0[0]-m.origin[0], LIDO_P0[1]-m.origin[1])
    def at(s, t, *flag):
        return (o[0]+s*LIDO_U[0]+t*LIDO_N[0], o[1]+s*LIDO_U[1]+t*LIDO_N[1], *flag)
    return at


def facing(normal):
    """(u, n) for obox/solid/disc on a face with outward `normal` (u runs with the face, n to its right, as edge() gives them)."""
    return (-normal[1], normal[0]), normal


def slab(m, at, s0, s1, t0, t1, step, lift, tone, part="Slate", flat=False):
    """A closed slab draped on the terrain: its top `lift` over the grade on a grid of about `step` metres, its sides down to 0.3 m
    under the lowest grade. flat: a paved terrace, level on a plane fitted to the grade (refitted without the rises standing 0.3 m
    over it) and 0.2 m over it, so the ground's small undulations do not show through; where the ground rises higher, the terrain
    comes up through it as a grass bank (not paved over). Returns the flat slab's top at (s, t), or the bank's, for what stands on it."""
    ns, nt = max(1, round((s1-s0)/step)), max(1, round((t1-t0)/step))
    top = [[at(s0+(s1-s0)*i/ns, t0+(t1-t0)*j/nt) for i in range(ns+1)] for j in range(nt+1)]
    grade = [[m.grade(x, y) for x, y in row] for row in top]
    z = [[h+lift for h in row] for row in grade]
    if flat:
        import numpy as np
        g = np.array(grade)
        jj, ii = np.mgrid[0:nt+1, 0:ns+1]
        keep = np.ones(g.shape, bool)
        for _ in range(4):
            a = np.linalg.lstsq(np.c_[np.ones(keep.sum()), ii[keep], jj[keep]], g[keep], rcond=None)[0]
            plane = a[0]+a[1]*ii+a[2]*jj
            keep = g-plane < .3
        z = (plane+.2+lift).tolist()

        def level(s, t):
            i, j = (s-s0)/(s1-s0)*ns, (t-t0)/(t1-t0)*nt
            return max(a[0]+a[1]*i+a[2]*j+.2+lift, m.grade(*at(s, t)))
    floor = min(min(r) for r in grade)-.3
    verts = [(x, y, z[j][i]) for j, row in enumerate(top) for i, (x, y) in enumerate(row)]
    idx = lambda i, j: j*(ns+1)+i
    faces = [(idx(i, j), idx(i+1, j), idx(i+1, j+1), idx(i, j+1)) for j in range(nt) for i in range(ns)]
    rim = [(i, 0) for i in range(ns)]+[(ns, j) for j in range(nt)]+[(i, nt) for i in range(ns, 0, -1)]+[(0, j) for j in range(nt, 0, -1)]
    base = len(verts)
    verts += [(*top[j][i], floor) for i, j in rim]
    k = len(rim)
    faces += [(idx(*rim[(r+1) % k]), idx(*rim[r]), base+r, base+(r+1) % k) for r in range(k)]
    cx = sum(x for x, _, _ in verts[base:])/k
    cy = sum(y for _, y, _ in verts[base:])/k
    verts.append((cx, cy, floor))                         # the floor as a fan: a rim n-gon's collinear points make slivers
    faces += [(base+k, base+(r+1) % k, base+r) for r in range(k)]
    m.add(verts, faces, tone, part)
    return level if flat else None


def column(m, x, y, foot, head, r=.2):
    """A white Tuscan column from foot (let into the paving) to head (let into the beam over it)."""
    m.rings(x, y, [(foot, r*1.4, r*1.4), (foot+.3, r*1.4, r*1.4), (foot+.3, r*1.05, r*1.05), (head-.45, r*.9, r*.9),
                   (head-.32, r*1.0, r*1.0), (head-.32, r*1.35, r*1.35), (head, r*1.35, r*1.35)], 12, L_WHITE, phase=math.pi/12)


def window(m, at, s, t, normal, a, w, z0, z1, door=False):
    """A white-framed opening on a wall face through (s, t) with outward `normal`, centred `a` metres along the face."""
    u, n = facing(normal)
    o = at(s, t)
    obox(m, o, u, n, a-w/2-.12, a+w/2+.12, -.03, .06, z0-.1, z1+.12, L_WHITE)                 # frame and sill
    obox(m, o, u, n, a-w/2, a+w/2, .04, .085, z0, z1, L_GLASS, "Slate")                       # glazing, proud of the frame's face
    for k in (1, 2) if not door else (1,):
        b = a-w/2+w*k/(3 if not door else 2)
        obox(m, o, u, n, b-.03, b+.03, .06, .1, z0+.01, z1-.01, L_WHITE)                      # glazing bars


def parasol(m, x, y, ground):
    m.rings(x, y, [(ground-.05, .22, .22), (ground+.06, .22, .22)], 8, L_IRON, "Slate")
    m.rings(x, y, [(ground+.05, .03, .03), (ground+2.45, .03, .03)], 6, L_IRON, "Slate")
    m.rings(x, y, [(ground+2.08, 1.35, 1.35), (ground+2.12, 1.35, 1.35), (ground+2.62, .06, .06)], 8, L_CANVAS, "Slate",
            phase=math.pi/8)


def lido():
    m = Site("serpentine-lido", LIDO, LIDO_PALETTE, parts=("Brick", "Slate"))
    at = lido_frame(m)
    N, S, E, W = LIDO_N, (-LIDO_N[0], -LIDO_N[1]), LIDO_U, (-LIDO_U[0], -LIDO_U[1])
    poly = lambda pts: ccw([at(s, t, *f) for s, t, *f in pts])
    g = lambda s, t: m.grade(*at(s, t))
    # The lake front: gravel paving draped on the shore, then the timber deck over the water's edge on posts.
    pave = slab(m, at, -12.0, 56.0, -12.5, 7.0, 1.0, .1, L_GRAVEL, flat=True)   # level; pads.py levels the terrain to it up to the cafe
    u, n = facing(N)
    deck0 = at(-4.0, 6.9)
    obox(m, deck0, (-u[0], -u[1]), (-n[0], -n[1]), 0, 50.0, 0, -5.6, 15.52, 15.72, L_TIMBER, "Slate")    # deck (u, n) mirrored
    for i in range(21):
        x, y = at(-3.8+i*2.48, 12.25)[:2]
        m.rings(x, y, [(14.3, .12, .12), (15.53, .12, .12)], 4, L_TIMBER, "Slate", phase=math.pi/4)
    # The pavilion: brick round a loggia on the lake side, white Tuscan columns, a deep white entablature, a hipped slate roof and
    # the clock cupola (DSM 23.9 m OD).
    ground = min(g(s, t) for s in (0, 25.3) for t in (0, -9.2))
    prism(m, poly([(0, -9.2), (25.3, -9.2), (25.3, 0), (22.8, 0), (22.8, -2.6), (2.5, -2.6), (2.5, 0), (0, 0)]),
          ground-.45, 18.97, L_BRICK, "Brick")
    prism(m, poly([(-.35, -9.55), (25.65, -9.55), (25.65, .35), (-.35, .35)]), 18.95, 19.44, L_WHITE)
    frustum(m, poly([(-.45, -9.65), (25.75, -9.65), (25.75, .45), (-.45, .45)]), 19.43,
            poly([(4.6, -4.61), (20.7, -4.61), (20.7, -4.59), (4.6, -4.59)]), 22.0, L_SLATE)
    for k in range(10):
        s = 3.25+k*(18.8/9)                               # clear of the brick ends (2.5 and 22.8)
        x, y = at(s, -.3)[:2]
        column(m, x, y, pave(s, -.3)-.05, 18.96)
    for s, door in ((5.2, False), (8.6, False), (12.65, True), (16.7, False), (20.1, False)):
        window(m, at, 0, -2.6, N, -s, 1.5 if door else 1.2, 16.0 if door else 16.6, 18.4 if door else 18.2, door)
    for t in (-3.2, -6.6):                                # facing() runs a face's own way: west faces south, east faces north
        window(m, at, 0, 0, W, -t, 1.1, 16.6, 18.2)
        window(m, at, 25.3, 0, E, t, 1.1, 16.6, 18.2)
    cx, cy = at(12.65, -4.6)[:2]
    prism(m, poly([(11.85, -5.4), (13.45, -5.4), (13.45, -3.8), (11.85, -3.8)]), 21.2, 22.9, L_WHITE)
    prism(m, poly([(11.7, -5.55), (13.6, -5.55), (13.6, -3.65), (11.7, -3.65)]), 22.88, 23.06, L_WHITE)
    for normal, (s, t) in ((N, (12.65, -3.8)), (S, (12.65, -5.4)), (E, (13.45, -4.6)), (W, (11.85, -4.6))):
        u, n = facing(normal)
        disc(m, at(s, t), u, n, 0, 22.1, .45, -.02, .05, L_DIAL, "Slate")
        disc(m, at(s, t), u, n, 0, 22.1, .5, -.03, .03, L_WHITE)
    m.rings(cx, cy, [(23.05, .5, .5), (23.55, .5, .5), (23.55, .6, .6), (23.65, .6, .6), (23.95, .12, .12)], 8, L_WHITE,
            phase=math.pi/8)
    m.rings(cx, cy, [(23.9, .03, .03), (24.6, .03, .03)], 4, L_IRON, "Slate")
    # The low range behind the pavilion and the west wing (flat roofs at 18.85, DSM 18.8-19.0), a loggia along the west wing.
    low_ring = [(-11.9, -6.87), (-11.85, -14.55), (27.6, -14.53), (27.55, -9.0), (.05, -9.0), (.05, -8.6), (-2.64, -8.59),
                (-2.61, -6.77)]
    body = clip(poly(low_ring), LIDO_N[0], LIDO_N[1], LIDO_N[0]*at(0, -8.1)[0]+LIDO_N[1]*at(0, -8.1)[1])   # t <= -8.1
    low_ground = min(g(s, t) for s, t in low_ring)
    prism(m, body, low_ground-.4, 18.47, L_BRICK, "Brick")
    prism(m, offset(poly(low_ring), .2), 18.45, 18.85, L_WHITE)
    for k in range(4):
        s = -11.2+k*2.6
        x, y = at(s, -7.2)[:2]
        column(m, x, y, pave(s, -7.2)-.05, 18.47, .18)
    for s in (-9.9, -7.3, -4.7):
        window(m, at, 0, -8.1, N, -s, 1.0, 16.6, 18.0)
    # The east wing, built into the slope (its roof terrace level with the ground behind, 18.6-19.1), and the cafe's front on the
    # lake terrace (photographs, look only): white Tuscan columns between brick end piers before a brick wall 1.5 m back with French
    # doors and windows, under the white entablature that runs the whole front. The loggia's floor is the gravel terrace, which
    # pads.py levels up to the wall behind (0.17's pilasters on the brick's face were a workaround from when the terrain climbed to
    # the roof there). A railing round the roof terrace.
    wing_ring = [(25.3, -9.21), (27.9, -9.21), (27.88, -7.09), (32.65, -7.18), (37.4, -7.16), (37.36, -10.91), (52.74, -10.9),
                 (56.38, -16.21), (49.58, -22.71), (27.43, -23.44), (27.5, -14.6), (25.3, -14.6)]
    loggia = (39.0, 51.2, -12.4)                          # s between the end piers, the wall behind
    walls = wing_ring[:6]+[(loggia[0], -10.91), (loggia[0], loggia[2]), (loggia[1], loggia[2]), (loggia[1], -10.9)]+wing_ring[6:]
    wing_ground = min(g(s, t) for s, t in wing_ring)
    prism(m, poly(walls), wing_ground-.45, 18.82, L_BRICK, "Brick")
    prism(m, offset(poly(wing_ring), .2), 18.8, 19.2, L_WHITE)
    prism(m, poly([(37.42, loggia[2]-.05), (52.7, loggia[2]-.05), (52.7, -10.75), (37.42, -10.75)]), 18.35, 18.81, L_WHITE)
    bay = (loggia[1]-loggia[0])/6
    for k in range(1, 6):
        s = loggia[0]+k*bay
        x, y = at(s, -11.05)[:2]
        column(m, x, y, pave(s, -11.05)-.05, 18.4, .15)
    for k, door in enumerate((False, True, False, False, True, False)):
        s = loggia[0]+(k+.5)*bay
        foot = pave(s, loggia[2])
        window(m, at, 0, loggia[2], N, -s, 1.3 if door else 1.1, foot+.05 if door else max(16.6, foot+.6), 18.2, door)
    for s in (29.6, 32.4, 35.4):
        window(m, at, 0, -7.17, N, -s, 1.1, 16.6, 18.2)
    rail_pts = [(27.95, -7.29), (37.25, -7.27), (37.22, -11.0), (52.6, -11.0)]
    for (s0, t0), (s1, t1) in zip(rail_pts, rail_pts[1:]):
        a, b = at(s0, t0), at(s1, t1)
        m.beam((*a, 19.2+.95), (*b, 19.2+.95), .05, L_IRON, "Slate")
        m.beam((*a, 19.2+.5), (*b, 19.2+.5), .03, L_IRON, "Slate")
        steps = max(1, round(math.dist(a, b)/1.2))
        for i in range(steps+1):
            x, y = a[0]+(b[0]-a[0])*i/steps, a[1]+(b[1]-a[1])*i/steps
            m.rings(x, y, [(19.15, .03, .03), (20.17, .03, .03)], 4, L_IRON, "Slate")
    # The cafe terrace's parasols (the DSM's 2.5 m canopies east of the pavilion; the three that stood over the DTM's rise in front of
    # the cafe, before pads.py levelled the terrace, stand beside it)
    for s, t in ((31.5, 4.0), (35.5, 4.0), (40.5, 0.0), (44.5, -2.5), (51.0, -5.5), (41.5, -5.5), (46.5, -6.0)):
        x, y = at(s, t)[:2]
        parasol(m, x, y, pave(s, t))
    return m


def verify_lido(m):
    _, verts, tris = bvh(m)
    assert 3000 < tris <= 50000, tris
    top = max(v[2] for v in verts)
    assert 23.8 < top < 24.8, top                        # the cupola (DSM 23.9 m OD) and its vane
    print(f"{m.name}: {tris} triangles, top {top:.2f}")


# ---- the Joy of Life Fountain ---------------------------------------------------------------------------------------------------
# OSM way 554688834 (the outer pool, 8.6 m across the radius); the game's pool water at 26.44 m OD over its carved floor (25.9).
# EA DSM (tile 528000_180000): the pavement 26.4-26.5, the outer kerb's coping 26.8-26.9, the inner bowl's rim 27.3 m OD. The 1963
# bronze group is in copyright (T. B. Huxley-Jones, d. 1968) and is omitted, as the 1948 bronzes are at Trafalgar Square: the bowl
# plays plain jets.
JOY = (528076.5, 180452.6)
# Stone, coping, spray
JOY_PALETTE = "dcd4c2 e6dfcf e6eef0"
J_STONE, J_COPING, J_SPRAY = range(3)


def circle(r, sides=48, cx=0.0, cy=0.0, phase=0.0):
    return [(cx+r*math.cos(phase+math.tau*i/sides), cy+r*math.sin(phase+math.tau*i/sides)) for i in range(sides)]


def joy_of_life():
    m = Site("joy-of-life-fountain", JOY, JOY_PALETTE, parts=("Water", "Fountain spray"))
    floor = 25.8
    # the outer pool's kerb and broad coping (the pool's own water is the world's, 26.44)
    ring(m, circle(8.62), circle(8.0), floor, 26.62, J_STONE)
    ring(m, circle(8.78), circle(7.86), 26.6, 26.86, J_COPING)
    # the inner bowl on its drum: flared, its rim 27.3 (DSM), a shallow dish (the profile runs up the outside, over the rim and
    # down the inside to the dish's floor), its water standing 0.1 m under the rim
    m.rings(0, 0, [(floor-.05, 2.6, 2.6), (26.75, 2.6, 2.6), (26.75, 2.9, 2.9), (27.12, 4.75, 4.75), (27.3, 4.95, 4.95),
                   (27.3, 4.78, 4.78), (27.0, 4.5, 4.5)], 48, J_STONE)
    m.rings(0, 0, [(27.03, 4.6, 4.6), (27.2, 4.75, 4.75)], 48, 0, "Water")
    # plain jets: a central plume and eight low parabolic arcs from the bowl's rim toward it (peak 27.95)
    m.rings(0, 0, [(26.97, .12, .12), (28.3, .08, .08), (29.2, .03, .03)], 8, J_SPRAY, "Fountain spray")   # from the dish
    for k in range(8):
        a = math.tau*k/8
        arc = [((4.3-2.1*u)*math.cos(a), (4.3-2.1*u)*math.sin(a), 26.97+3.92*u*(1-u)) for u in (i/6 for i in range(7))]
        for p, q in zip(arc, arc[1:]):
            m.beam(p, q, .06, J_SPRAY, "Fountain spray")
    return m


def verify_joy(m):
    _, verts, tris = bvh(m)
    assert 500 < tris <= 20000, tris
    top = max(v[2] for v in verts)
    assert 29.1 < top < 29.3, top                        # the central jet
    print(f"{m.name}: {tris} triangles, top {top:.2f}")


# ---- Cumberland Gate Lodge ------------------------------------------------------------------------------------------------------
# OSM way 186635648 (6.9 x 12.4 m, its long axis 10.9 degrees west of north). EA DSM (tile 527500_180500): the two-storey centre's
# parapet 30.5 m OD (6.4 m over the ground, 24.0), its chimneys 31.9-32.1, the single-storey ends 27.3; stucco, the clock in an
# attic over Bayswater Road (look-only photograph, SOURCES.md).
LODGE = (527675.0, 180885.5)
LODGE_C = (527674.72, 180885.77)
LODGE_U = (0.9824, 0.1870)       # across the lodge, east-north-east
LODGE_V = (-0.1887, 0.9820)      # along it, north-north-west
# Stucco, cornice white, slate and lead, glass, clock dial, chimney brick
LODGE_PALETTE = "e2d9c6 efeadf 5b6068 34414a 1f2a36 a0604a"
G_STUCCO, G_WHITE, G_LEAD, G_GLASS, G_DIAL, G_CHIMNEY = range(6)


def lodge():
    m = Site("cumberland-gate-lodge", LODGE, LODGE_PALETTE, parts=("Slate",))
    o = (LODGE_C[0]-m.origin[0], LODGE_C[1]-m.origin[1])
    at = lambda s, t: (o[0]+s*LODGE_U[0]+t*LODGE_V[0], o[1]+s*LODGE_U[1]+t*LODGE_V[1])
    box = lambda s0, s1, t0, t1: ccw([at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)])
    ground = min(m.grade(*at(s, t)) for s in (-3.45, 3.45) for t in (-6.2, 6.2))
    # the single-storey ends and the two-storey centre, each with its cornice and blocking course
    for t0, t1 in ((-6.2, -2.9), (2.9, 6.2)):
        prism(m, box(-3.15, 3.15, t0, t1), ground-.4, 26.95, G_STUCCO)
        prism(m, box(-3.35, 3.35, t0-(.2 if t0 < 0 else 0), t1+(.2 if t1 > 0 else 0)), 26.93, 27.12, G_WHITE)
        prism(m, box(-3.2, 3.2, t0-(.05 if t0 < 0 else 0), t1+(.05 if t1 > 0 else 0)), 27.1, 27.3, G_STUCCO)
    prism(m, box(-3.45, 3.45, -3.0, 3.0), ground-.42, 29.85, G_STUCCO)
    prism(m, box(-3.68, 3.68, -3.23, 3.23), 29.83, 30.1, G_WHITE)
    prism(m, box(-3.5, 3.5, -3.05, 3.05), 30.08, 30.5, G_STUCCO)
    prism(m, box(-3.38, 3.38, -2.93, 2.93), 30.2, 30.44, G_LEAD, "Slate")           # the lead flat inside the parapet
    # the clock's attic over the north end, facing Bayswater Road
    prism(m, box(-1.25, 1.25, 2.2, 3.12), 30.4, 31.3, G_STUCCO)
    prism(m, box(-1.4, 1.4, 2.08, 3.24), 31.28, 31.45, G_WHITE)
    north, east, west = LODGE_V, LODGE_U, (-LODGE_U[0], -LODGE_U[1])
    u, n = facing(north)
    disc(m, at(0, 3.12), u, n, 0, 30.82, .4, -.02, .05, G_DIAL, "Slate")
    disc(m, at(0, 3.12), u, n, 0, 30.82, .46, -.03, .03, G_WHITE)
    # chimneys on the centre (DSM 31.9-32.1)
    for t in (-1.6, 1.6):
        prism(m, box(-1.4, -.6, t-.45, t+.45), 30.25, 31.9, G_CHIMNEY, "Slate")
        prism(m, box(-1.5, -.5, t-.55, t+.55), 31.88, 32.05, G_WHITE)
    # sash windows: two storeys on the centre's long faces, one on the ends
    def sash(face, a, z0, z1, w=.95):
        normal, (s, t) = face
        u, n = facing(normal)
        obox(m, at(s, t), u, n, a-w/2-.1, a+w/2+.1, -.02, .07, z0-.12, z1+.1, G_WHITE)
        obox(m, at(s, t), u, n, a-w/2, a+w/2, .05, .09, z0, z1, G_GLASS, "Slate")
        obox(m, at(s, t), u, n, a-w/2+.005, a+w/2-.005, .07, .11, (z0+z1)/2-.03, (z0+z1)/2+.03, G_WHITE)   # meeting rail
    for normal, s, sign in ((east, 3.45, 1), (west, -3.45, -1)):
        for t in (-1.5, 1.5):
            sash((normal, (s, 0)), sign*t, 24.75, 26.55)
            sash((normal, (s, 0)), sign*t, 27.75, 29.25)
        for t in (-4.55, 4.55):
            sash((normal, (sign*3.15, 0)), sign*t, 24.75, 26.45)
    u, n = facing(north)
    for t, normal in ((6.2, north), (-6.2, (-north[0], -north[1]))):
        sash((normal, (0, t)), 0, 24.75, 26.45, 1.1)
    return m


def verify_lodge(m):
    _, verts, tris = bvh(m)
    assert 300 < tris <= 20000, tris
    top = max(v[2] for v in verts)
    assert 31.9 < top < 32.2, top                        # the chimneys (DSM 31.9-32.1)
    print(f"{m.name}: {tris} triangles, top {top:.2f}")


BUILDERS = {"hyde-park-barracks": (barracks, verify_barracks), "serpentine-lido": (lido, verify_lido),
            "joy-of-life-fountain": (joy_of_life, verify_joy), "cumberland-gate-lodge": (lodge, verify_lodge)}


if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else list(BUILDERS)
    for name in wanted:
        build, verify = BUILDERS[name]
        asset = build()
        verify(asset)
        write(asset, prepare_mesh)
