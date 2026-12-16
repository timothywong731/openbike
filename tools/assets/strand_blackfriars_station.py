"""Blackfriars station, the platforms across the Thames on Blackfriars Railway Bridge (St Paul's Railway Bridge, 1886; Wolfe Barry and
H. M. Brunel for the London, Chatham and Dover Railway: five wrought-iron arch spans faced in cast iron on stone-faced brick piers;
rebuilt as the through station with its photovoltaic roof, 2009-12). OSM way 147969007 (the station's outline, from the Bankside entrance
to the concourse by Queen Victoria Street) and, under its deck, the river columns OSM maps as small buildings: ways 147968999, 147969002,
147969004 (east row) and 164438911, 164438912, 164438919, 164438920 (west row).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/strand_blackfriars_station.py

Measured (EA LiDAR 1 m DSM and DTM, lm162_strand_survey.json and probes along and across the outline; railways.json for the rails):
the roof runs from the Bankside abutment to the concourse (x -182.5 to 161.6), 35 m across, its photovoltaic field in 7 m sawtooth rows
(each rising some 1.2 m to the north, the DSM's 19.0 to 20.3 m OD ramps, the drops at x = -0.5 + 7k) over a crown at y 3.5 (20.4); the
outline's 14 m zigzag eaves; the rails 13.4 (the approach viaducts) and platforms 14.35-14.4 OD; the river 3.06 OD (the game's water;
its bed 2.56); the Thames path under the south end, the Blackfriars Underpass and Passage (x 102-122) under the north span; the east
platform extension at 14.4 (x 42-162) with its canopy at 18.3 north of x 136; the concourse's flat roof at 18.3 (x 122-163, west); the
north block's roofs at 18.4-19.1, 22.8 and 21.0-21.8 OD round the light well; the Bankside entrance's roof at 9.5 and its lift tower at
16.3. The river piers stand on the OSM columns' centres (x -107.7, -48.3, 15.2, 73.6: clear spans 54-60 m, the published 175-185 ft).
Guessed (look-only photographs and the published descriptions, not measured): the arches' 4 m rise and their soffit, the deck's depth,
the piers' cutwaters and caps, the spandrel posts' rhythm, the side screens' mullions, every colour, the north block's and the Bankside
entrance's glazing. The panels sit on the Heritage Window material (glass-faced modules, a mid blue-grey, not near-black).
No lettering, signs or logos; no trains. The game's railway layer still draws the platforms, their furniture and the approach tracks.

Frame: the survey's (x across bearing 269.7 deg, which runs along the bridge: +x north to Queen Victoria Street, -x south to Bankside;
+y west, toward Blackfriars Bridge). Everything stands inside the OSM outline (checked below); the deck, girders and piers stand in its
river reach, where the outline's LiDAR runs from the water (3.1) to the roof (20.5). Each part goes down to the lowest game terrain under
it: the piers to 2.4 (the river bed 2.56), the abutments, entrances and concourse to their ground, the north block to the light well's
1.0 m OD (the survey's ground_min 1.06), the lowest ground point.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _strand_kit import Edge, KitMesh, build, edges, offset, prism, rect, simplify  # noqa: F401
from city_landmarks import slab_y, solid  # noqa: E402

NAME = "blackfriars-station"
FINISH = {"bf-pv": "6e7c8e", "bf-pv2": "7a889a", "bf-steel": "c9cccb", "bf-soffit": "b9bcb8", "bf-edge": "d6d8d4",
          "bf-iron": "a3a49c", "bf-iron-dk": "8c8d86", "bf-pier": "b0aa9c", "bf-pier-cap": "c4bdae", "bf-brick": "9c8462",
          "bf-brick-dk": "86704f", "bf-clad": "cfd0cb", "bf-deck": "9a978f"}

ROW0, PITCH = -0.5, 7.0            # the sawtooth's drops (DSM)
ROOF_X = (-182.5, 161.6)
PIERS = (-107.7, -48.3, 15.2, 73.6)
ABUT_S, ABUT_N = -161.0, 122.0     # the abutments' river faces (the Thames path and the Underpass pass under the end spans)
SPRING, CROWN, GIRDER_TOP = 7.3, 11.3, 13.7
DECK_S, DECK_N = -16.1, 18.5       # the outer girders' faces
WALL_S, WALL_N = -15.75, 18.1      # the glazed side screens


def inside(ring, p):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def span(ring, x, y=1.5):
    """The outline's crossing interval (y) at x containing y."""
    ys = sorted(y0 + (x - x0) * (y1 - y0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])
                if (x0 > x) != (x1 > x))
    return max(v for v in ys if v < y), min(v for v in ys if v > y)


def ground(site, ring, step=1.5):
    """The lowest game terrain along a ring and 0.5 m out of it."""
    return min(site.grade(*E.at(min(k * step, E.L), w)) for E in edges(ring) for k in range(int(E.L // step) + 1) for w in (0, .5))


def crown(y, lo, hi):
    t = ((y - 3.5) / 21.0) ** 2
    return lo + hi * (1 - t)


def roof(m, fp):
    bounds = [ROOF_X[0]] + [ROW0 + PITCH * k for k in range(-25, 23)] + [ROOF_X[1]]
    for k, (x0, x1) in enumerate(zip(bounds, bounds[1:])):
        ends = []
        for j, x in enumerate((x0, x1)):
            even = round((x - ROW0) / PITCH) % 2 == 0
            ys, yn = (-17.75, 20.05) if even else (-16.35, 18.65)
            lo, hi = span(fp, x)
            ends.append([max(ys, lo + .15) + .012 * (k % 2), min(yn, hi - .15) - .012 * (k % 2)])
        for x in [x0 + (x1 - x0) * i / 8 for i in range(1, 8)]:   # held inside where the outline is not a zigzag
            lo, hi = span(fp, x)
            f = (x - x0) / (x1 - x0)
            dn = hi - .15 - (ends[0][1] * (1 - f) + ends[1][1] * f)
            ds = (ends[0][0] * (1 - f) + ends[1][0] * f) - (lo + .15)
            for e in ends:
                e[1] += min(0, dn)
                e[0] -= min(0, ds)
        xa = x0 - (.03 if k else 0)
        zb = 18.75 + .02 * (k % 2)
        rings = []
        for x, (ys, yn), (lo, hi) in ((xa, ends[0], (19.0, .25)), (x1, ends[1], (19.75, .5))):
            top = [(y, crown(y, lo, hi)) for y in (ys, -11, -5, 2.5, 4.5, 10, 15, yn)]
            rings.append([(x, ys, zb)] + [(x, y, z) for y, z in top] + [(x, yn, zb)])
        # turn so the x1 cap faces +x (KitMesh.profile: ring 0's cap reversed, side quads, ring 1's cap)
        n = sum((a[1] - b[1]) * (a[2] + b[2]) for a, b in zip(rings[1], rings[1][1:] + rings[1][:1]))
        if n < 0:
            rings = [r[::-1] for r in rings]
        base = len(m.faces)
        m.profile(rings, "bf-edge")
        cnt = len(rings[0])
        for i in range(cnt):
            a, b = rings[0][i], rings[0][(i + 1) % cnt]
            if a[2] > zb + .1 and b[2] > zb + .1:                  # a strip of panels
                strip = sum(1 for y in (-11, -5, 2.5, 4.5, 10, 15) if y < (a[1] + b[1]) / 2)
                m.finishes[base + 1 + i] = ("bf-pv" if (k + strip) % 2 == 0 else "bf-pv2", True)
            elif a[2] < zb + .01 and b[2] < zb + .01:
                m.finishes[base + 1 + i] = ("bf-soffit", False)
    # the crown's ridge walk over the rows
    prism(m, [(ROOF_X[0] + .2, 2.4), (ROOF_X[1] - .2, 2.4), (ROOF_X[1] - .2, 4.6), (ROOF_X[0] + .2, 4.6)], 19.05, 20.5, "bf-steel")
    return bounds


def screens(m, bounds):
    """The glazed side screens on the deck's edges, a steel post at each row, a mullion between, a transom."""
    xa, xb = ROOF_X[0] + .1, ROOF_X[1] - .05
    for y in (WALL_S, WALL_N):
        prism(m, [(xa, y - .03), (xb, y - .03), (xb, y + .03), (xa, y + .03)], 13.6, 18.83, "glass", True)
        prism(m, [(xa + .1, y - .08), (xb - .1, y - .08), (xb - .1, y + .08), (xa + .1, y + .08)], 16.2, 16.35, "bf-steel")
        for x in bounds:
            x = min(max(x, ROOF_X[0] + .3), ROOF_X[1] - .3)
            rect(m, x, y, .17, .2, 13.62, 18.85, 0, "bf-steel")
        for a, b in zip(bounds, bounds[1:]):
            rect(m, (a + b) / 2, y, .05, .09, 13.64, 18.87, 0, "bf-steel")


def arch_bottom():
    """The girders' soffit, south to north: arches between the abutments and piers, flat over the piers' caps."""
    faces = [ABUT_S] + [v for p in PIERS for v in (p - 3, p + 3)] + [ABUT_N]
    pts = [(ABUT_S - .4, SPRING)]
    for a, b in zip(faces[::2], faces[1::2]):
        mid, half = (a + b) / 2, (b - a) / 2
        pts += [(a + (b - a) * i / 14, SPRING + (CROWN - SPRING) * (1 - ((a + (b - a) * i / 14 - mid) / half) ** 2)) for i in range(15)]
    pts.append((ABUT_N + .4, SPRING))
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-3:
            out.append(p)
    return out


def soffit_at(bottom, x):
    for (x0, z0), (x1, z1) in zip(bottom, bottom[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return SPRING


def bridge(m, site):
    bottom = arch_bottom()
    xs, xn = bottom[0][0], bottom[-1][0]
    # the outer girders (cast-iron faced arches) and two inner ribs; the deck between
    for y0, y1, top, col in ((DECK_S, DECK_S + .7, GIRDER_TOP, "bf-iron"), (DECK_N - .7, DECK_N, GIRDER_TOP, "bf-iron"),
                             (-6.0, -5.4, 12.0, "bf-iron-dk"), (9.0, 9.6, 12.0, "bf-iron-dk")):
        slab_y(m, [(xs, top), (xn, top)] + bottom[::-1], y0, y1, col)
    prism(m, [(-182.8, -15.95), (161.8, -15.95), (161.8, 18.35), (-182.8, 18.35)], 11.9, 13.1, "bf-deck")
    # the outer faces' spandrel posts and cornice
    faces = [ABUT_S] + [v for p in PIERS for v in (p - 3, p + 3)] + [ABUT_N]
    for y0, y1 in ((DECK_S - .12, DECK_S + .1), (DECK_N - .1, DECK_N + .12)):
        prism(m, [(xs + .1, y0 - .03), (xn - .1, y0 - .03), (xn - .1, y1 + .03), (xs + .1, y1 + .03)], 13.35, 13.75, "bf-iron-dk")
        for a, b in zip(faces[::2], faces[1::2]):
            n = int((b - a) // 5.0)
            for i in range(1, n):
                x = a + (b - a) * i / n
                prism(m, [(x - .12, y0), (x + .12, y0), (x + .12, y1), (x - .12, y1)], soffit_at(bottom, x) + .15, 13.6, "bf-iron-dk")
    # the river piers: stone-faced, cutwaters both ends, a cap under the arches' springing
    for p in PIERS:
        plan = [(p - 3, -15.4), (p - 1.5, -16.2), (p + 1.5, -16.2), (p + 3, -15.4),
                (p + 3, 17.8), (p + 1.5, 18.55), (p - 1.5, 18.55), (p - 3, 17.8)]
        prism(m, plan, 2.4, 7.05, "bf-pier")
        prism(m, offset(plan, .15), 7.0, 7.45, "bf-pier-cap")
        prism(m, offset(plan, .08), 3.2, 3.5, "bf-pier-cap")        # the plinth's string course at the water
    return bottom


def blind_arches(m, E, us, g, zs, width):
    for u in us:
        E.arched(m, u, g, zs, width, -.1, .05, "bf-brick-dk")
        E.ring_arch(m, u, zs, width / 2, width / 2 + .55, -.08, .12, "st-shade")


def abutments(m, site):
    # Bankside: brick, the old Westminster stone in its dressings
    sring = [(-183.0, -15.9), (ABUT_S, -15.9), (ABUT_S, 18.3), (-183.0, 18.3)]
    gs = ground(site, sring) - .1
    prism(m, sring, gs, 13.0, "bf-brick")
    blind_arches(m, edges(sring)[2], (3.7, 11.0, 18.3), gs + .02, 9.0, 4.6)
    # the Embankment side: brick under the concourse and the east platform
    nring = [(ABUT_N, -22.6), (162.0, -22.6), (162.0, 18.3), (ABUT_N, 18.3)]
    gn = ground(site, nring) - .1
    prism(m, nring, gn - .013, 13.0, "bf-brick")
    blind_arches(m, edges(nring)[0], [3.6 + 6.6 * i for i in range(6)], gn + .02, 9.5, 4.4)
    # edge beams over the abutments, under the screens
    for x0, x1 in ((-182.9, ABUT_S - .2), (ABUT_N + .1, 161.9)):
        for y0, y1 in ((-16.0, -15.5), (17.85, 18.4)):
            prism(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 12.9, 13.78, "bf-iron-dk")
    return gs, gn


def ribbons(m, ring, bands, fins=3.6, skip=()):
    for i, E in enumerate(edges(ring)):
        if i in skip or E.L < 1.5:
            continue
        for z0, z1 in bands:
            E.box(m, .3, E.L - .3, -.2, .03, z0, z1, "glass", True)
        if fins:
            n = int((E.L - .6) // fins)
            for k in range(1, n + 1):
                u = .3 + (E.L - .6) * k / (n + 1)
                E.box(m, u - .06, u + .06, -.05, .16, bands[0][0] - .1, bands[-1][1] + .1, "bf-steel")


def north(m, site, fp):
    # the east platform extension over the river and the Embankment, its canopy, the concourse, the north block
    slab = [(42.6, -15.6), (69.9, -22.15), (77.1, -23.0), (161.75, -23.0), (161.75, -15.6)]
    prism(m, slab, 12.95, 14.35, "bf-deck")
    for x in (92.0, 99.0):
        g = site.grade(x, -22.3)
        rect(m, x, -22.3, .25, .25, g - .2, 13.0, 0, "bf-steel")
    prism(m, [(136.5, -22.8), (161.6, -22.8), (161.6, -15.5), (136.5, -15.5)], 18.0, 18.4, "bf-steel")
    for x in (141.0, 148.0, 155.0):
        rect(m, x, -22.3, .14, .14, 14.3, 18.05, 0, "bf-steel")
    west = [(122.2, 18.2), (162.9, 18.2), (162.9, 31.25), (122.2, 31.25)]
    gw = ground(site, west) - .1
    prism(m, west, gw - .027, 18.3, "bf-clad")
    ribbons(m, west, [(gw + 2.6, 9.6), (11.0, 17.4)], skip=(0, 1))
    b1 = [(161.5, -23.1), (175.5, -23.1), (175.5, 3.55), (161.5, 3.55)]
    b2 = [(175.0, -23.2), (179.0, -23.2), (179.0, 3.9), (175.0, 3.9)]
    b3 = [(178.5, -24.9), (194.7, -24.8), (194.7, -6.1), (187.6, -6.1), (184.55, -.2), (184.45, 5.15), (178.5, 4.05)]
    gb = min(ground(site, r) for r in (b1, b2, b3))
    gb = min(gb, site.p["ground_min"]) - .05
    prism(m, b1, gb, 18.9, "bf-clad")
    prism(m, b2, gb + .013, 22.8, "bf-steel")
    prism(m, b3, gb + .026, 21.5, "bf-clad")
    ribbons(m, b1, [(4.8, 8.4), (14.6, 17.9)], skip=(1, 3))
    ribbons(m, b3, [(4.8, 8.4), (9.8, 13.2), (14.6, 20.5)], skip=(1, 6))
    return west, b1, b2, b3, slab


def bankside(m, site, fp):
    pts = [(-183.1, -16.0)] + [p for p in fp if p[0] < -165.0 and p[1] < -19.0] + [(-162.6, -26.0), (-162.6, -16.0)]
    # the curved Bankside front: the outline's vertices 65-82, kept in ring order
    ring = simplify(pts, .25)
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) < 0:
        ring.reverse()
    g = ground(site, ring) - .1
    roof_ring = offset(ring, -.15)
    body = offset(ring, -.5)
    prism(m, body, g, 9.25, "bf-clad")
    prism(m, roof_ring, 8.9, 9.5, "bf-steel")
    ribbons(m, body, [(g + .35, 8.2)], fins=2.4, skip=(len(body) - 1, len(body) - 2))
    prism(m, [(-169.0, -22.6), (-164.7, -22.6), (-164.7, -15.8), (-169.0, -15.8)], g + .03, 16.3, "bf-clad")
    return roof_ring


def make(site):
    m = KitMesh()
    fp = site.footprint(147969007)
    bounds = roof(m, fp)
    screens(m, bounds)
    bridge(m, site)
    gs, gn = abutments(m, site)
    parts = north(m, site, fp)
    pav = bankside(m, site, fp)
    print(f"ground: Bankside abutment {gs:.2f}, Embankment abutment {gn:.2f}")
    # every plan point inside the outline
    for v in m.verts:
        if not inside(fp, v):
            lo_hi = None
            try:
                lo_hi = span(fp, v[0], v[1])
            except ValueError:
                pass
            print(f"OUTSIDE outline: ({v[0]:.2f}, {v[1]:.2f}, {v[2]:.2f}) {lo_hi}")
    return m


if __name__ == "__main__":
    build(NAME, make, 15000, FINISH)
