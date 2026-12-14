"""Public spaces of the Wharf. Blender 5.3, BNG and metres OD.
The dock water and lower streets continue below the elevated footways. See content/landmarks/SOURCES.md.

Adams Plaza, Jubilee Place, Adams Plaza Bridge (the Canada Square link) and Crossrail Place's roof-garden rim are built at the levels
in wharf_levels.json (_wharf_levels_survey.py: OSM outlines, EA LiDAR). Each of those GLBs has its origin at its site outline's
centroid (heritage.json's site) and is built in a frame turned by its MODELS bearing.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from city_landmarks import export, lathe, obox, prism, rod, solid
from urban import COLORS, MATERIALS, KitMesh, linear, make_material
from wharf import PAINT, PLOTS, SURVEY

SIGNS = (-1, 1)
LEVELS = json.loads((HERE / "wharf_levels.json").read_text(encoding="utf-8"))["sites"]


def centroid(ring):
    """A polygon's area centroid, to the centimetre (heritage.json's site)."""
    e0, n0 = ring[0]
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        x0, y0, x1, y1 = x0-e0, y0-n0, x1-e0, y1-n0
        k = x0*y1 - x1*y0
        a, cx, cy = a+k, cx+(x0+x1)*k, cy+(y0+y1)*k
    return round(e0+cx/(3*a), 2), round(n0+cy/(3*a), 2)


def frame(name, bearing):
    """A wharf_levels site, its outline in the model frame (x across, y along the bearing) and BNG -> that frame."""
    s = LEVELS[name]
    ce, cn = centroid(s["outline"])
    c, k = math.cos(math.radians(bearing)), math.sin(math.radians(bearing))
    local = lambda e, n: ((e-ce)*c - (n-cn)*k, (e-ce)*k + (n-cn)*c)
    return s, [local(*p) for p in s["outline"]], local


def ccw(ring):
    area = sum(x0*y1 - x1*y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))
    return ring if area > 0 else ring[::-1]


def slab(m, ring, z0, z1, side, top, sheen=False):
    """A prism with its own top colour."""
    ring = ccw(ring)
    m.profile([[(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring]], [side]*(len(ring)+1) + [top], sheen)


def extrude(m, section, x0, x1, color):
    """A (y, z) section run along x; color(a, b) colours the face from section point a to b (treads and risers)."""
    section = ccw(section)
    sides = [color(a, b) for a, b in zip(section, section[1:] + section[:1])]
    m.profile([[(x0, y, z) for y, z in section], [(x1, y, z) for y, z in section]], ["granite"] + sides + ["granite"])


def stair(m, place, u0, u1, z0, z1, base, landing=0.):
    """A solid flight rising from (u0, z0) to (u1, z1), down to base; its last tread runs on `landing` m. place(end, u, z) gives the
    point at either end (0, 1). The ends are triangulated here: a stepped n-gon's nosings are collinear, and Blender's fill of it is not
    reliable."""
    n = max(1, round(abs(z1-z0)/.155))
    us = [u0+(u1-u0)*k/n for k in range(n+1)]
    us[-1] += math.copysign(landing, u1-u0)
    hs = [z0+(z1-z0)*k/n for k in range(n+1)]
    B = [(u, base) for u in us]
    L = [(us[k], hs[k]) for k in range(n+1)]
    U = [(us[k], hs[k+1]) for k in range(n)]
    loop = [B[0]] + [p for k in range(n) for p in (U[k], L[k+1])] + B[:0:-1]
    caps = [(B[0], U[0], L[1]), (B[0], L[1], B[1])]
    caps += [t for k in range(1, n) for t in ((L[k], U[k], L[k+1]), (L[k], L[k+1], B[k+1]), (L[k], B[k+1], B[k]))]
    index = {p: i for i, p in enumerate(loop)}
    count = len(loop)
    verts = [place(e, u, z) for e in (0, 1) for u, z in loop]
    faces = [tuple(index[p] for p in reversed(t)) for t in caps] + [tuple(count+index[p] for p in t) for t in caps]
    colors = ["granite"]*(2*len(caps))
    for i, (a, b) in enumerate(zip(loop, loop[1:] + loop[:1])):
        j = (i+1) % count
        faces.append((i, j, count+j, count+i))
        colors.append("paving" if a[1] == b[1] and a[1] > base else "granite")
    volume = sum(Vector(verts[f[0]]).dot(Vector(verts[f[k]]).cross(Vector(verts[f[k+1]]))) for f in faces for k in range(1, len(f)-1))
    m.add(verts, faces if volume > 0 else [f[::-1] for f in faces], colors)


def per(v, i):
    """v for edge i: one value for every edge, or a dict by edge (0 for the edges it leaves out)."""
    return v.get(i, 0.) if isinstance(v, dict) else v


def offset(ring, d):
    """A ccw ring's corners where its edges meet once each is moved per(d, edge) m outward along its normal (mitres)."""
    out, n = [], len(ring)
    for v in range(n):
        (ax, ay), (bx, by) = normal(ring, v-1), normal(ring, v)
        da, db = per(d, (v-1) % n), per(d, v)
        det = ax*by - ay*bx
        dx, dy = (bx*db, by*db) if abs(det) < 1e-9 else ((da*by - db*ay)/det, (ax*db - bx*da)/det)
        out.append((ring[v][0]+dx, ring[v][1]+dy))
    return out


def normal(ring, i):
    (x0, y0), (x1, y1) = ring[i], ring[(i+1) % len(ring)]
    length = math.hypot(x1-x0, y1-y0)
    return (y1-y0)/length, (x0-x1)/length


def sharp(ring, v):
    """A corner turning more than 120 degrees: its mitre would run far out, so walls end square there."""
    a, b = normal(ring, v-1), normal(ring, v % len(ring))
    return a[0]*b[0] + a[1]*b[1] < -.5


def band(m, ring, edges, inner, outer, z0, z1, color, ramp=.05, inset=0.):
    """Mitred walls on the given edges of a ccw ring, from inner to outer offset (m outward) and from z0 to z1, each one value or a dict
    by edge. One swept solid per chain of neighbouring edges, ending square `inset` m short of a chain's end corners, and stepping to a
    new height over `ramp` m of the lower edge, so no faces meet inside a wall (bands stacked on one another take different insets and
    ramps, so their end and step faces stay apart). color: one, or (top, outer, bottom, inner)."""
    a, b, n = offset(ring, inner), offset(ring, outer), len(ring)
    chains = []
    for i in sorted(edges):
        if chains and chains[-1][-1] == i-1 and not sharp(ring, i):
            chains[-1].append(i)
        else:
            chains.append([i])
    if len(chains) > 1 and chains[0][0] == 0 and chains[-1][-1] == n-1 and not sharp(ring, 0):
        chains[0] = chains.pop() + chains[0]
    section = lambda pa, pb, lo, hi: [(*pa, hi), (*pb, hi), (*pb, lo), (*pa, lo)]
    def end(v, i, into):                    # a chain's end at corner v of edge i, square to the edge
        (x, y), (nx, ny) = ring[v % n], normal(ring, i)
        x, y = x-ny*into, y+nx*into         # (-ny, nx) runs along the edge
        return section((x+nx*per(inner, i), y+ny*per(inner, i)), (x+nx*per(outer, i), y+ny*per(outer, i)), per(z0, i), per(z1, i))
    def toward(v, w):                       # the section `ramp` m from corner v along the edge toward corner w
        t = ramp/math.dist(ring[v], ring[w])
        dx, dy = (ring[w][0]-ring[v][0])*t, (ring[w][1]-ring[v][1])*t
        return [(p[0]+dx, p[1]+dy) for p in (a[v], b[v])]
    colors = None if isinstance(color, str) else lambda count: ["granite"] + list(color)*(count-1) + ["granite"]
    for chain in chains:
        assert len(chain) < n or sharp(ring, chain[0]), "a closed wall needs a gap or a sharp corner"
        rings = [end(chain[0], chain[0], inset)]
        for prev, i in zip(chain, chain[1:]):
            hp, hi = (per(z0, prev), per(z1, prev)), (per(z0, i), per(z1, i))
            if hi[1] > hp[1]:
                rings += [section(*toward(i, prev), *hp), section(a[i], b[i], *hi)]
            else:
                rings.append(section(a[i], b[i], *hp))
                if hi != hp:
                    rings.append(section(*toward(i, (i+1) % n), *hi))
        rings.append(end(chain[-1]+1, chain[-1], -inset))
        m.profile(rings, colors(len(rings)) if colors else color)


def balustrade(m, ring, edges, tops, d=0., stone=True):
    """A 1.1 m parapet on the centre line d outward of each edge (one value or a dict by edge). Stone: a plinth, square balusters and a
    moulded rail. Otherwise a quayside railing: steel posts and two rails on a granite kerb."""
    by = lambda k: {i: per(d, i)+k for i in d} if isinstance(d, dict) else d+k
    band(m, ring, edges, by(-.2), by(.2), {i: tops[i]-.02 for i in edges}, {i: tops[i]+.17 for i in edges}, "granite", .15, .15)
    band(m, ring, edges, by(-.17 if stone else -.05), by(.17 if stone else .05), {i: tops[i]+(.93 if stone else 1.03) for i in edges},
         {i: tops[i]+1.1 for i in edges}, "pearl" if stone else "silver", .2, .2)
    if not stone:
        band(m, ring, edges, by(-.03), by(.03), {i: tops[i]+.55 for i in edges}, {i: tops[i]+.6 for i in edges}, "silver", .25, .25)
    line = offset(ring, d)
    for i in edges:
        (x0, y0), (x1, y1) = line[i], line[(i+1) % len(ring)]
        count = max(1, int(math.hypot(x1-x0, y1-y0)/(.42 if stone else 1.8)))
        for k in range(1, count):
            x, y, z = x0+(x1-x0)*k/count, y0+(y1-y0)*k/count, tops[i]
            if stone:
                lathe(m, x, y, [(z+.16, .055), (z+.36, .1), (z+.62, .065), (z+.94, .075)], "pearl", 4)
            else:
                m.box(x, y, z+.16, .09, .09, .88, "graphite")


def planter(m, x, y, h, far):
    m.box(x, y, h-.24, 2.7, 3.95, .88, "granite", .24)
    m.box(x, y, h+.56, 2.92, 4.15, .18, "pearl", .28)
    m.box(x, y, h+.71, 2.53, 3.8, .65, "hedge", .46)
    lathe(m, x, y, [(h+1.2, .2), (h+4.64, .12)], "bronze", 6)
    lathe(m, x, y, [(h+3.05, .94), (h+4.18, 2.12), (h+5.77, 1.77), (h+6.41, .76)], "leaves", 7)
    if far:
        return
    for sign in SIGNS:
        lathe(m, x+.44*sign, y+1.15*sign, [(h+3.29, .57), (h+4.36, 1.33), (h+5.52, .86)], "lime", 6)
        for i in range(3):
            m.box(x+sign*(1.41+.135*i), y, h+.45, .106, 3.1, .093, "wood")
        for d in SIGNS:
            m.box(x+sign*1.51, y+d*1.23, h+.29, .54, .13, .18, "graphite")


def lamp(m, x, y, z, h=4.):
    """A plaza lamp standard, h m: a slim graphite column and a warm lantern."""
    lathe(m, x, y, [(z-.05, .13), (z+.35, .1), (z+h-.55, .06)], "graphite", 6)
    lathe(m, x, y, [(z+h-.6, .1), (z+h-.5, .24), (z+h-.1, .2), (z+h, .07)], "lobby", 6)


def bed(m, x, y, z, w=2.7, d=3.95):
    """A granite planter with a clipped hedge, 1.4 m."""
    m.box(x, y, z-.24, w, d, .88, "granite", .24)
    m.box(x, y, z+.56, w+.22, d+.2, .18, "pearl", .28)
    m.box(x, y, z+.71, w-.17, d-.15, .65, "hedge", .46)


# Adams Plaza in its frame (bearing 8.3): the paved walk between the channels, OSM way 342133421, and its level, the median DTM inside it
# (6.16 m OD). The survey's floor (4.47) is the 10th percentile: the two channels, dock water (OSM wet_dock) 1.7 m below the paving.
WALK = [(-13.36, -33.91), (13.8, -33.66), (13.17, 19.69), (18.19, 19.75), (17.95, 36.78), (-18.52, 36.44), (-18.43, 17.86), (-13.66, 17.88)]
PAVING = 6.2
BAY = 5               # the outline edge open to the stair bay that rises to Canada Square (outside it, DTM 7.3-7.6 under a canopy)


# R16: Task 3 levels the terrain to the floor inside each sunken outline with a hard edge, on the game's 2 m grid, so its cells slope
# across the outline within a cell's diagonal (2.83 m) of it. Each sunken edge is a solid band from COVER inside the outline to COVER
# outside it, from below the floor to at least the highest of that ground (the survey's cover heights): a retaining wall inside, paving
# outside. The plaza reads COVER smaller each side than its OSM outline.
COVER = 2.9


def pieces(heights, length, tol=.3):
    """The survey's cover heights (one per 2 m along an edge) joined into runs a metre or more long that stay within tol of each other:
    [(t0, t1, highest)]. The runs at either end are COVER + .5 m or more, since a band's offset corners reach that far along them."""
    out = []
    for k, h in enumerate(heights):
        t0, t1 = 2*k, min(2*k+2, length)
        if out and (max(out[-1][3], h) - min(out[-1][2], h) <= tol or t1 - t0 < 1 or t0 < COVER+.5 or length - t0 < COVER+.5):
            out[-1] = [out[-1][0], t1, min(out[-1][2], h), max(out[-1][3], h)]
        else:
            out.append([t0, t1, h, h])
    return [(t0, t1, hi) for t0, t1, _, hi in out]


def cover(m, ring, s, inner, skip=(), full=(), bare=(), stairs=()):
    """A sunken outline's cover bands: the outline cut where the survey's cover height changes, and on each piece a granite mass from below
    the floor to a paved top at the ground beside it (the cover height and the rim, at least .3 m over the level inside, and the street on
    the edges in full), COVER m inside and outside the outline, with a pearl coping and a balustrade or railing on its inner edge where
    the drop is a metre or more. skip: no band (an opening). bare: no band outside (other pieces cover it). stairs: no band inside (a
    flight does) and one height along the edge. -> (the cut ring, its edges' outline edges, their tops)."""
    fine, owner, height = [], [], []
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        length = math.dist(p, q)
        runs = pieces(s["cover"][i], length)
        for t0, t1, h in [(0, length, max(h for *_, h in runs))] if i in stairs else runs:
            fine.append((p[0]+(q[0]-p[0])*t0/length, p[1]+(q[1]-p[1])*t0/length))
            owner.append(i)
            height.append(h)
    tops = {k: round(max(s["rim"][i], inner+.3, height[k]+.05, s["street"] if i in full else 0), 2)
            for k, i in enumerate(owner) if i not in skip}
    n = len(fine)
    for k in [k for k in tops if owner[k] in bare]:       # at a corner the apron beside it meets this edge's band: stand as high as it
        tops[k] = max([tops[k]] + [tops[j] for j in ((k-1) % n, (k+1) % n) if j in tops and owner[j] not in bare])
    walled = [k for k in tops if owner[k] not in stairs]
    # The bottoms differ by edge, where a narrow arm's bands overlap (Jubilee Place's hairpin); a bare edge's band stops 2 cm outside.
    band(m, fine, list(tops), {k: -COVER for k in walled}, {k: .02 if owner[k] in bare else COVER for k in tops},
         {k: s["floor"]-.5-.01*(owner[k] % 5) for k in tops}, tops, ("paving", "granite", "granite", "granite"))
    band(m, fine, walled, {k: -COVER-.08 for k in walled}, {k: -COVER+.5 for k in walled}, {k: tops[k]-.14 for k in walled},
         {k: tops[k]+.04 for k in walled}, "pearl", .1, .1)
    rail = [k for k in walled if tops[k] - min(inner, s["floor"]+.01) >= 1]
    d = {k: -COVER+.25 for k in walled}
    balustrade(m, fine, [k for k in rail if tops[k] >= s["street"]-.5], tops, d)
    balustrade(m, fine, [k for k in rail if tops[k] < s["street"]-.5], tops, d, False)
    return fine, owner, tops


def plaza(far):
    """Adams Plaza: the walk between twin dock channels, sunk 3 m below Canada Square, with a broad stair and an escalator pair up to
    Canada Square at its south end. The footbridge over it is canada-square-link."""
    s, ring, _ = frame("adams-plaza", 8.3)
    floor, street = s["floor"], s["street"]
    m = KitMesh()
    slab(m, ring, floor-.22, floor+.08, "graphite", "lagoon", True)            # the channels' water, just clear of the lowered terrain
    slab(m, WALK, floor-.1, PAVING, "granite", "paving")
    cover(m, ring, s, PAVING, skip=(BAY,), full=(BAY-1, BAY+1), bare=(BAY-1, BAY+1))   # the bay's stair, escalators and landing cover it
    # Granite kerbs along the channels, and paving bands across the walk.
    for x0, y0, x1, y1 in ((-13.36, -33.91, -13.66, 17.88), (13.8, -33.66, 13.17, 19.69)):
        sign = 1 if x0 < 0 else -1
        obox(m, (x0+x1)/2 + sign*.3, (y0+y1)/2, math.hypot(x1-x0, y1-y0)/2 - .05, .25, PAVING-.05, PAVING+.42,
             math.atan2(y1-y0, x1-x0), "granite")
    for y in range(-30, 36, 6 if far else 3):
        m.box(.15, y, PAVING-.02, 35.9 if y > 20 else 25.9, .5, .04, "granite")     # full width north of the channels' ends
    # Planters and benches down the west half (the bridge's piers stand on the east half).
    for y in (-20, -6, 8, 26):
        bed(m, -5.5, y, PAVING)
        for d in SIGNS:
            m.box(-9.1, y+d*1.6, PAVING, .55, 2.1, .45, "wood", .08)
    for y in (-24, -12, 0, 12):            # a metre inside the kerbs, which follow the walk's edges
        lamp(m, -12.36-.3*(y+33.91)/51.79, y, PAVING)
        lamp(m, 12.8-.63*(y+33.66)/53.35, y, PAVING)
    for x in (-15.4, 15.4):                # glass reeds standing in the channels' water, as in the earlier model
        for y in (-27, -13, 1, 13):
            for i in range(-2, 3):
                lathe(m, x, y+i*1.4, [(floor, .2), (floor+.5, .14), (floor+1.4-abs(i)*.25, .05)], "frit", 6)
    # The stair bay: an escalator pair on the west, the broad stair, and the landing under the bridge, up to Canada Square at the
    # outline's south rim (y -39.3). The bay (edge BAY, y -33.85) is open, so its pieces cover the ground R16 asks of a band: the stair
    # starts COVER inside it and stays over the DTM, which climbs 1.7 m in the bay's first 2 m; a fill under the escalators stands at
    # their incline; and the landing reaches COVER inside the walk, to the channel.
    edge, ya, yb = -33.85, -33.85+COVER, -39.3
    stair(m, lambda e, u, z: ((-3.3, 4.7)[e], u, z), ya, yb, PAVING, street, floor-.2)
    for x0, x1 in ((-3.9, -3.3), (4.7, 5.3)):
        extrude(m, [(ya+.6, floor-.25), (ya+.6, PAVING+1), (yb, street+1), (yb, floor-.25)], x0, x1, lambda a, b: "granite")
    m.box(9.35, (ya+yb)/2-.02, floor-.15, 8.1, abs(yb-ya)+.04, street-floor+.13, "granite")
    foot, head = edge+2.2, yb
    incline = lambda y: PAVING + (street-PAVING)*(y-foot+1.2)/(head-foot+2.4) - .02
    extrude(m, [(edge+.1, floor-.25), (edge+.1, incline(edge+.1)), (head+1.2, street-.02), (yb+.05, street-.02), (yb+.05, floor-.25)],
            -8.1, -3.85, lambda a, b: "granite")
    for x in (-6.75, -4.75):
        extrude(m, [(foot+1.4, PAVING-.06), (foot+1.4, PAVING+.06), (foot-1.2, PAVING+.06), (head+1.2, street+.06),
                    (head, street+.06), (head, street-1), (head+1.4, street-1), (foot-1.2, PAVING-1)],
                x-.75, x+.75, lambda a, b: "graphite" if abs(a[1]-b[1]) > .2 or a[1] < PAVING else "silver")
        for d in SIGNS:
            extrude(m, [(foot+.4, PAVING+.06), (foot-.6, PAVING+1.02), (head+1.2, street+1.02), (head+.3, street+1.02),
                        (head+.3, street+.06), (head+1.2, street-.4), (foot-1.2, PAVING-.4)], x+d*.75-.05, x+d*.75+.05,
                    lambda a, b: "frit")
    # The landing's open edges over the walk.
    balustrade(m, [(5.4, yb), (13.2, yb), (13.2, edge+.1), (13.2, ya-.2), (5.4, ya-.2)], [2, 3], {2: street, 3: street})
    return m


def flight(m, ring, i, floor, top, base, going=.42):
    """A broad stair along edge i of a ccw ring, inside it: from the floor up to 2 cm under top at the outline, where its cover band's
    paving goes on at top, swept between the edge's mitres."""
    n = max(1, round((top-floor)/.155))
    place = lambda e, u, z: (*offset(ring, u)[(i+e) % len(ring)], z)
    stair(m, place, .03-going*n, .03, floor, top-.02, base)


# Jubilee Place's east terraces (frame bearing 8.3): the upper level the survey reads 6-12 m east of the court lies at the flanks of the
# Jubilee line's west canopy (wharf-station-west, y -45 to -20 here), so the terraces stand at y -55 to -46.5 and -19 to -10.
TERRACES = ((-55, -46.5), (-19, -10))


def jubilee_place(far):
    """Jubilee Place: the court over the mall (Jubilee and Reuters Plazas), sunk to the survey floor behind low granite walls at the
    ground beside it. Broad stairs rise to Bank Street on the south and to the canopy's forecourt on the east, and at the canopy's flanks
    two terraces climb to the upper level, each behind a stone balustrade."""
    s, ring, _ = frame("jubilee-place", 8.3)
    floor, street = s["floor"], s["street"]
    m = KitMesh()
    slab(m, ring, floor-.22, floor+.08, "granite", "paving")                   # 0.3 m, just clear of the lowered terrain
    east, south = 0, len(ring)-1           # (16.4, -57.6) -> (16.2, 2.0) faces the canopy; (-15.0, -56.8) -> (16.4, -57.6) Bank Street
    fine, owner, tops = cover(m, ring, s, floor, stairs=(east, south))
    for i, base in ((east, floor-.1), (south, floor-.12)):
        k = owner.index(i)
        flight(m, fine, k, floor, tops[k], base)
    forecourt, x0 = tops[owner.index(east)], 16.3+COVER-.1     # the terraces rise from the forecourt's cover band
    n = max(1, round((street-forecourt)/.155))
    for y0, y1 in TERRACES:
        stair(m, lambda e, u, z: (u, (y0, y1)[e], z), x0, x0+.4*n, forecourt, street, floor-.15, 5)   # up, then into the slope
        for side in (y0-.15, y1+.15):
            solid(m, [[(x0, side-.15, floor-.2), (x0, side+.15, floor-.2), (x0, side+.15, forecourt+.6), (x0, side-.15, forecourt+.6)],
                      [(x0+.4*n, side-.15, floor-.2), (x0+.4*n, side+.15, floor-.2), (x0+.4*n, side+.15, street+.16),
                       (x0+.4*n, side-.15, street+.16)]], "granite")
        x2 = x0+.4*n+5
        box = [(x0+.4*n, y0), (x2, y0), (x2, y1), (x0+.4*n, y1)]
        balustrade(m, box, [0, 2], {0: street, 2: street}, .15)
    court = floor+.08
    for (y0, y1), (x0, x1) in (((-55, -46.5), (-14.4, 15.4)), ((-43, -12.5), (-4.2, 15.4)), ((-8, 1.5), (-14.4, 15.4)),
                               ((5.5, 42), (-22.3, 20.4))):
        for y in range(math.ceil(y0), math.floor(y1)+1, 4):
            m.box((x0+x1)/2, y, court-.02, x1-x0, .5, .04, "granite")
    for x, y in ((0, -51), (1, -37), (1, -24), (-9, -3), (-12, 13), (4, 13), (-12, 29), (4, 29)):
        bed(m, x, y, court)
        m.box(x-2.4, y, court, .55, 2.1, .45, "wood", .08)
    for x, y in ((5, -44), (5, -30), (5, -16), (5, -2), (-4, 21), (12, 21), (-4, 37), (12, 37)):
        lamp(m, x, y, court, 3.3)          # the balustrades, 1.1 m over the street, stay the court's highest point
    return m


# Adams Plaza Bridge's section about its centre line (m across, m over the deck): the faceted shell of the earlier plaza model, fitted to
# the DSM's 6 m width and to its south end, which lands on Canada Square (9.6 m OD) 3.1 m under the first DSM sample.
RISE = 3.1
SHELL = [(-2.42, -.05), (-3, .72), (-2.81, 2.17), (-1.65, RISE), (1.65, RISE), (2.81, 2.17), (3, .72), (2.42, -.05)]


def canada_square_link(far):
    """Adams Plaza Bridge (OSM 704503449, covered): from Canada Square over Adams Plaza to Crossrail Place. Its ridge follows the
    survey's DSM profile; under it a 0.6 m deck with a lit stone soffit, a faceted glass shell with steel ribs and coloured diagonal
    reveals, and round steel piers about 14 m apart on the plaza's walk. Built unturned: x east, y north from the outline's centroid."""
    s, _, local = frame("canada-square-link", 0)
    deck = [(*local(e, n), h) for e, n, h in s["deck"]]
    (xa, ya, ha), (xb, yb, _) = deck[0], deck[-1]
    length = math.hypot(xb-xa, yb-ya)
    t = ((xb-xa)/length, (yb-ya)/length)
    across = (t[1], -t[0])
    stations = [(xa-4*t[0], ya-4*t[1], ha)] + deck            # 4 m back to the landing on Canada Square
    at = lambda st, u, z: (st[0]+across[0]*u, st[1]+across[1]*u, st[2]-RISE+z)
    m = KitMesh()
    solid(m, [[at(st, u, z) for u, z in ((-2.75, -.6), (2.75, -.6), (2.75, 0), (-2.75, 0))] for st in stations], "pearl")
    for side in SIGNS:                     # graphite fascia along the deck edges
        solid(m, [[at(st, u, z) for u, z in ((side*2.75, -.62), (side*2.9, -.62), (side*2.9, .1), (side*2.75, .1))]
                  for st in stations], "graphite")
    solid(m, [[at(st, u, z) for u, z in SHELL] for st in stations], "teal", True)
    ribs = stations[::4] if far else stations[::2]
    for i, st in enumerate(ribs):
        for a, b in zip(SHELL, SHELL[1:]):
            rod(m, at(st, *a), at(st, *b), .12, "pearl", 5)
            if i+1 < len(ribs) and not far:
                rod(m, at(st, *a), at(ribs[i+1], *b), .09, ("coral", "brass", "silver", "teal")[i % 4], 4)
    for d in (14, 28, 42, 56, 70):         # piers on the walk, clear of the stair bay and the channels
        st = deck[round(d/2)]
        soffit = st[2]-RISE-.6
        lathe(m, st[0], st[1], [(5.9, .36), (soffit-1, .3), (soffit+.05, .62)], "silver", 8)
    return m


def crossrail_edge(far):
    """Crossrail Place's roof garden seen from outside: a timber eaves beam under the lattice's edge, and a planted rim of timber
    troughs, hedges and shrubs on the top floor's edge, along both sides. The lattice and the building are crossrail-place (wharf.py,
    the same frame and heights: eaves at the roof's spring, 19 m OD, the garden on the 17.9 m floor)."""
    _, _, local = frame("crossrail-place-edge", 8.3)
    ox, oy = local(*SURVEY["281015404"]["site"])
    _, top, _, _, _, _, rise = PLOTS["281015404"]
    spring, w, garden = top-rise, 17.1, 17.89
    m = KitMesh()
    for side in SIGNS:
        y = oy+side*(w+.85)
        m.box(ox, y, garden-.45, 250, 1.5, 1, "sand", .1)
        m.box(ox, y, garden+.5, 248, 1.2, .7, "hedge", .35)
        m.box(ox, oy+side*(w+.3), spring-.3, 252, .3, .35, "sand")
        for i, x in enumerate(range(-120, 121, 12 if far else 6)):
            lathe(m, ox+x+side*1.5, y+side*.2, [(garden+1, .45), (garden+1.9, 1.1), (garden+2.8+.3*(i % 3), .8),
                                                 (garden+3.1+.3*(i % 3), .25)], ("leaves", "lime")[i % 2], 6)
    for x in (-125, 125):                  # ring beams inside the building tie the two rims
        m.box(ox+x, oy, garden-.4, .4, 2*w+1.6, .3, "sand")
    return m


def clocks(far):
    """Station clock row on the plaza west of the station mouth. Twelve single-index dials."""
    m = KitMesh()
    m.box(0, 0, 5.14, 5.6, 31, 1.5, "granite", .65)
    for sign in SIGNS:
        for i in range(6):
            x, y = sign*2, i*5-12.5
            lathe(m, x, y, [(6.42, .31), (6.93, .29), (7.04, .12), (10.1, .12)], "graphite", 8)
            rod(m, (x-.2, y, 10.36), (x+.2, y, 10.36), .84, "graphite", 16)
            rod(m, (x-.23, y, 10.36), (x+.23, y, 10.36), .735, "pearl", 16)
            if not far:
                a = math.pi*(i+(.5+.5*sign)*6)/6
                rod(m, (x-.25, y+.56*math.sin(a), 10.36+.56*math.cos(a)),
                    (x+.25, y+.56*math.sin(a), 10.36+.56*math.cos(a)), .078, "graphite")
                for d in SIGNS:
                    for dy, dz in [(-.35, .21), (.35, .39)]:
                        rod(m, (x+d*.24, y, 10.36), (x+d*.24, y+dy, 10.36+dz), .047, "graphite", 5)
    return m


def quay(far, bank=True):
    """The flat Bank Street crossing and the rising eastern approach to South Colonnade.
    Section heights come from the final 2 m road samples. Keep a small reveal under the asphalt.
    """
    m = KitMesh()
    stations = ([(-64, 5.66), (-23, 5.66), (0, 5.51), (22, 5.52), (52, 5.83)] if bank else
                [(-32, 10.44), (-22, 10.24), (-14, 10.08), (-6, 9.42), (10, 7.5), (21, 6.36), (29, 6.19)])
    half = 12 if bank else 14
    solid(m, [[(x, -half, h-1.45), (x, half, h-1.45), (x, half, h), (x, -half, h)] for x, h in stations], "paving")
    for side in SIGNS:
        y = side*(9.83 if bank else half-.61)
        # The north side of Bank Street opens directly into the retail arcade.
        if bank and side == 1:
            continue
        rim = [(stations[0][0]-.12, stations[0][1]), *stations[1:-1], (stations[-1][0]+.12, stations[-1][1])]
        solid(m, [[(x, y-.52, h-1.56), (x, y+.52, h-1.56), (x, y+.52, h+.27),
                   (x, y-.52, h+.27)] for x, h in rim], "granite")
        for (x0, h0), (x1, h1) in zip(stations, stations[1:]):
            for dz in ([1.45] if far else [.47, .78, 1.1, 1.45]):
                rod(m, (x0-.035, y, h0+dz), (x1+.035, y, h1+dz), .082, "silver", 5)
            count = math.ceil((x1-x0)/(5 if far else 2.4))
            for i in range(count):
                x, h = x0+(x1-x0)*i/count, h0+(h1-h0)*i/count
                m.box(x, y, h+.11, .14, .17, 1.39, "graphite")
            x, h = (x0+x1)/2, (h0+h1)/2
            lathe(m, x, y, [(h-4, .84), (h-1.82, .84), (h-.76, 1.31)], "granite", 6 if far else 8)
    if bank:
        for x in (-58, -39, -20):
            planter(m, x, -7.2, 5.69, far)
    return m


def fountain(far):
    m = KitMesh()
    lathe(m, 0, 0, [(8, 10.1), (12.6, 10.1), (12.91, 9.6)], "granite", 32)
    lathe(m, 0, 0, [(12.88, 8.45), (13.04, 8.45)], "lagoon", 32, True)
    lathe(m, 0, 0, [(12.95, 2.1), (14, 1.75), (14.87, 3.85), (15.08, 3.86)], "graphite", 16)
    lathe(m, 0, 0, [(15, .76), (16.1, .58), (17.61, .15)], "frit", 8)
    if not far:
        for i in range(24):
            a = math.tau*i/24
            points = [(math.sin(a)*r, math.cos(a)*r, h) for r, h in [(3.72, 15), (4.41, 15.23), (5.16, 14.74), (5.87, 13)]]
            for p, q in zip(points, points[1:]):
                rod(m, p, q, .085, "frit", 5)
    return m


MODELS = {
    "adams-plaza": (8.3, plaza),
    "canada-square-link": (0, canada_square_link),
    "jubilee-place": (8.3, jubilee_place),
    "crossrail-place-edge": (8.3, crossrail_edge),
    "station-clocks": (8.3, clocks),
    "bank-street-quay": (8.3, quay),
    "churchill-quay": (0, lambda far: quay(far, False)),
    "cabot-fountain": (0, fountain),
}


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("Quayside", .74, .04)
    MATERIALS[True] = make_material("Reflecting Pool", .24, .18)
    colors = dict(granite="898884", paving="b8aea2", lagoon="4da7af", hedge="43613b", leaves="528946",
                  lime="86b94e", wood="92593a", coral="d35b43")
    for key, value in (PAINT | colors).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    for name, (angle, make) in MODELS.items():
        export(name, make(False), 15000, angle)
