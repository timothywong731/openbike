"""One New Change, Cheapside (Jean Nouvel for Land Securities, opened 2010; not listed; OSM way 33083748), the "stealth bomber".

python tools/assets/build_assets.py cityeast_one_new_change

A low, faceted block of eight storeys (about 34 m) east of St Paul's: walls of dark brown and grey fritted glass broken into big
folded facets that rake back to a sharp roof edge, a glazed shop storey recessed under them, and the deep open cut from New Change
towards the heart of the block that frames the cathedral's dome. The dark facets are on the Heritage Window glazing, so they read as
glass and light at night; thin light-grey frame lines mark the floors and the panel joints.

Survey frame (lm163_cityeast_survey.json "one-new-change", bearing 13.97: +y faces Cheapside and the royal-exchange ride, +x Bread
Street). The outline, the open cut and the three masses' heights are from OSM and the EA 1 m LiDAR (DSM probes in this frame): the
streets at 16-18 m OD; the north wing's roof at 49-50 m OD, falling to 44-45 at its west nose and along the cut; the east block at
50-51, falling to 46-47 over Watling Street; the south wing at 40-41, rising to about 43 along the cut; the roof pavilion at 54.5
(the survey top), x 38-44, y -27..-15. The DTM's 11-13 m inside the footprint is the service ramp, so the base runs down to it.
The masses are split by me (they overlap inside), and the fold heights, the rake (3.5-4.5 m back over the upper storeys), the floor
pitch (3.9 m) and the panel pitch (5.5 m) are guessed from look-only photographs. No lettering.

Lane rule: the shop storey stands 0.6 m inside the outline; the upper walls start at the outline 22 m OD (5 m over the street), and
only the frame bars (floor bands and panel joints) stand up to 9 cm proud of the glass up there.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import GLASS, guard, run, triangulate   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from city_landmarks import box, prism   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "one-new-change"
FINISH = {"onc-glass1": "4b4139", "onc-glass2": "5a524b", "onc-glass3": "403a37", "onc-frame": "bdb9b2", "onc-roof": "8f8985",
          "onc-base": "9c958c"}
GLASS1, GLASS2, GLASS3, FRAME, ROOF, BASE = FINISH
TONES = (GLASS1, GLASS2, GLASS3)
STREET = 16.0
Z0 = 22.0                     # the underside of the upper storeys, over the shop storey
FLOOR = 3.9
PANEL = 5.5
FACET = 12.0                  # the longest facet along a wall before it folds
FOLD, RAKE = .9, .8           # how much further in every other vertex folds (at the fold) and rakes (at the top)

# The three masses (survey frame, CCW): each (ring, its underside, fold height, inset at the fold, inset at the top, top z of
# each vertex). Their inner boundaries run well inside one another, so the raked walls never open a gap between them.
NORTH = [(-69.09, 45.73), (-81.61, 24.20), (-81.89, 19.47), (-51.31, -8.43), (-41.97, -9.46), (-25.49, -6.47), (-18.79, -4.27),
         (-2.96, -.49), (4.10, 5.65), (10.51, 7.29), (35.0, 11.5), (35.0, 43.86), (-45.22, 45.78)]
EAST = [(14.0, -51.71), (60.27, -50.99), (59.15, 43.26), (0.0, 44.57), (10.51, 7.29), (12.17, 1.18)]
SOUTH = [(-44.97, -22.42), (-38.44, -33.56), (-28.67, -58.09), (7.49, -51.10), (12.78, -51.73), (30.0, -51.47), (30.0, 4.0),
         (12.17, 1.18), (-5.28, -4.02), (-11.97, -7.71), (-31.37, -13.95), (-37.64, -17.16)]


def north_top(x, y):
    nose = max(0.0, min(1.0, (x + 62) / 25))          # the west nose falls to 44
    return 45.5 if y < 8 else 44.0 + 5.8 * nose        # the cut side at 45.5


def east_top(x, y):
    return 47.0 if y < -45 else 50.6


def south_top(x, y):
    return 43.2 if y > -20 else 41.0


MASSES = [(NORTH, Z0, 31.0, .3, 4.0, north_top), (EAST, Z0 + .05, 33.0, 1.6, 4.5, east_top), (SOUTH, Z0 + .1, 30.0, .3, 3.5, south_top)]


def ccw(r):
    return r if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1])) > 0 else r[::-1]


def on_outline(a, b, ring):
    """Is the edge a-b part of the OSM outline (its midpoint within 5 cm of an outline edge)?"""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    for p, q in zip(ring, ring[1:] + ring[:1]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        t = max(0, min(1, ((mx - p[0]) * dx + (my - p[1]) * dy) / (dx * dx + dy * dy)))
        if math.hypot(mx - p[0] - t * dx, my - p[1] - t * dy) < .05:
            return True
    return False


def lerp3(p, q, t):
    return tuple(p[c] + (q[c] - p[c]) * t for c in range(3))


def normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    k = math.sqrt(sum(x * x for x in n))
    return tuple(x / k for x in n)


def bar(m, a, b, nn, d, r):
    """A frame bar from a to b, d off its glass along nn, 1 cm longer at each end: bars meeting on a flat facet overlap rather
    than share an end."""
    L = math.dist(a, b)
    e = [(b[c] - a[c]) / L * .01 for c in range(3)]
    m.beam(tuple(a[c] + nn[c] * d - e[c] for c in range(3)), tuple(b[c] + nn[c] * d + e[c] for c in range(3)), r, FRAME, 4)


def subdivide(ring):
    """The ring with every edge longer than FACET split evenly."""
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        k = max(1, math.ceil(math.dist(a, b) / FACET))
        out += [(a[0] + (b[0] - a[0]) * s / k, a[1] + (b[1] - a[1]) * s / k) for s in range(k)]
    return out


def tri(m, a, b, c, color, sheen=False):
    m.add([a, b, c], [(0, 1, 2)], color, sheen)


def mass(m, ring, zb, zf, df, dt, top, outline, k):
    """One raked mass: the outline at zb, folded at zf (df in), raked to the top ring (dt in) at each vertex's own height; each wall
    facet a glass tone, the top a roof of flat triangles (the sharp edge), floor bands and panel joints on the outline's walls."""
    ring = subdivide(ccw(ring))
    n = len(ring)
    out = offset(ring, 1.0)                                                      # each vertex's mitred inward step per metre
    # the folds: alternate vertices fold and rake further in, so each wall breaks into facets of different slopes (the crumple)
    dfs = [df + FOLD * (i % 2) for i in range(n)]
    dts = [dt + RAKE * ((i // 2) % 2) for i in range(n)]
    rf = [(p[0] + (q[0] - p[0]) * d, p[1] + (q[1] - p[1]) * d) for p, q, d in zip(ring, out, dfs)]
    rt = [(p[0] + (q[0] - p[0]) * d, p[1] + (q[1] - p[1]) * d) for p, q, d in zip(ring, out, dts)]
    assert simple(rf) and simple(rt), ("a raked ring folds", k)
    zt = [top(*p) for p in ring]
    levels = [[(x, y, zb) for x, y in ring], [(x, y, zf) for x, y in rf], [(x, y, z) for (x, y), z in zip(rt, zt)]]
    for a, b, c in triangulate(ring):                                             # the underside
        tri(m, levels[0][c], levels[0][b], levels[0][a], FRAME)
    for a, b, c in triangulate(rt):                                               # the roof: flat triangles, cut on its own plan
        tri(m, levels[2][a], levels[2][b], levels[2][c], ROOF)
    for i in range(n):
        j = (i + 1) % n
        tone = TONES[(i + k) % 3]
        for lo, hi in ((levels[0], levels[1]), (levels[1], levels[2])):
            tri(m, lo[i], lo[j], hi[j], tone, True)
            tri(m, lo[i], hi[j], hi[i], tone, True)

    zmin = min(zt)
    z = zb + FLOOR + .03 * k
    while z < zmin - .8:                                                          # the floor bands, on the outline's walls
        lo, hi = (levels[0], levels[1]) if z <= zf else (levels[1], levels[2])
        cut = lambda p, q: (p[0] + (q[0] - p[0]) * (z - p[2]) / (q[2] - p[2]), p[1] + (q[1] - p[1]) * (z - p[2]) / (q[2] - p[2]), z)
        for i in range(n):
            j = (i + 1) % n
            if not on_outline(ring[i], ring[j], outline):
                continue
            # the wall's section at z runs on its two triangles exactly: up edge i to the diagonal (on lo_i, hi_j, hi_i), then on
            # to edge j (on lo_i, lo_j, hi_j); each piece a bar 3 cm off its own triangle
            P, K, Q = cut(lo[i], hi[i]), cut(lo[i], hi[j]), cut(lo[j], hi[j])
            for a, b, (u, v, w), r in ((P, K, (lo[i], hi[j], hi[i]), .06), (K, Q, (lo[i], lo[j], hi[j]), .054)):
                bar(m, a, b, normal(u, v, w), .03, r)        # the two pieces differ in size: on a flat facet they overlap
        z += FLOOR
    for i in range(n):                                                            # the panel joints, on the outline's walls only
        j = (i + 1) % n
        if not on_outline(ring[i], ring[j], outline):
            continue
        L = math.dist(ring[i], ring[j])
        for s in range(1, int(L / PANEL)):
            t = s / int(L / PANEL)
            for lo, hi in ((levels[0], levels[1]), (levels[1], levels[2])):
                # the facet's two triangles (lo_i, lo_j, hi_j) and (lo_i, hi_j, hi_i): the joint runs B-D on the first and D-T on
                # the second, so it lies on the glass exactly, 2.5 cm off it
                lerp = lambda p, q: tuple(p[c] + (q[c] - p[c]) * t for c in range(3))
                B, D, T = lerp(lo[i], lo[j]), lerp(lo[i], hi[j]), lerp(hi[i], hi[j])
                B, T = lerp3(B, D, .012), lerp3(D, T, .99)                    # clear of the underside and the roof
                for p, q, (u, v, w), r in ((B, D, (lo[i], lo[j], hi[j]), .045), (D, T, (lo[i], hi[j], hi[i]), .04)):
                    bar(m, p, q, normal(u, v, w), .025, r)


def build(p):
    m = KitMesh()
    outline = ccw([tuple(q) for q in p["outline"]])
    prism(m, outline, p["ground_min"] - .3, STREET, BASE)                           # the base, down to the service ramp (n-gon
    shop = offset(outline, .6)                                                     # caps: Blender's fill takes the concave ring)
    assert simple(shop)
    prism(m, shop, STREET - .05, Z0 + .3, GLASS, True)                             # the glazed shop storey, recessed
    for a, b in zip(shop, shop[1:] + shop[:1]):                                    # its mullions, every 3 m
        L = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        for s in range(1, int(L / 3)):
            t = s / int(L / 3)
            x, y = a[0] + (b[0] - a[0]) * t + nx * .03, a[1] + (b[1] - a[1]) * t + ny * .03
            m.beam((x, y, STREET + .1), (x, y, Z0 - .05), .06, FRAME, 4)
    for k, (ring, zb, zf, df, dt, top) in enumerate(MASSES):
        mass(m, ring, zb, zf, df, dt, top, outline, k)
    box(m, 38.0, 44.0, -27.0, -15.0, 49.0, 54.5, ROOF)                            # the roof pavilion (the survey top)
    box(m, 31.0, 33.6, -21.0, -18.0, 49.0, 53.2, GLASS, sheen=True)               # the terrace's glazed lift head
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
