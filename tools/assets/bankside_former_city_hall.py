"""The former City Hall, 110 The Queen's Walk (Foster + Partners with Arup, 2002; the Greater London Authority's until 2021; not
listed; OSM way 8877349), from open data only.

python tools/assets/build_assets.py bankside_former_city_hall

Survey (lm163_bankside_survey.json "former-city-hall", bearing 204.7: +y faces south-south-west, to Tooley Street and the
tower-bridge ride; -y is the river). The OSM outline is the building's widest extent, an egg about 50 by 54 m. The EA LiDAR DSM (2.5 m
grid, m OD; the ground at 3.9-5.0) gives the form: a ten-storey lens leaning south, its roof highest (49.8, the DSM top) over the south
half and falling to about 41 at y -10, the north side curving down to the river walk (26 at y -21, 19 at y -24), the east and west
sides at 38-41 at 21 m out. The south side overhangs: the published descriptions (Wikipedia, "110 The Queen's Walk") give a 45 m,
ten-storey, bulbous building whose southern side slants, in a double glass facade. So each floor ring here is an ellipse fitted to
those heights (half width a, north edge yn, south edge ys, in m from the site), the south edge running out as the floors rise; the
north edge's DSM falls to the ground in a wedge north-east of the centre (glass the LiDAR did not return), so the north side is
modelled whole. The storey bands (a pale aluminium spandrel standing 0.2 m proud of the glass at each floor, a darker glass on the north face), the 40 facets round,
the glazed top storey and the roof (falling 3.4 m to the north, as the DSM's) are stylised; the paving under the overhangs fills the
rest of the outline, its top 15 cm over the lowest ground. No lettering.

Lane rule: every ring is fitted 0.15 m inside the OSM outline; nothing stands outside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bankside import face, grow, plinth, run   # noqa: E402
from city_landmarks import inside   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "former-city-hall"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"ch-glass": "93a9b4", "ch-band": "cfd1d0", "ch-nband": "7f96a3", "ch-roof": "b7b3ad", "ch-base": "8e8f8e",
          "ch-pave": "cbbfae"}
GLASS, BAND, NBAND, ROOF, BASE, PAVE = FINISH
SIDES = 40
# (height over the ground, half width, north edge, south edge): read off the DSM, the south edge stepping out as the floors rise
PROFILE = [(0.0, 19.5, -23.5, 13.0), (4.4, 22.0, -25.6, 17.0), (8.4, 23.8, -26.5, 20.2), (12.4, 24.6, -26.6, 22.6),
           (16.4, 24.8, -25.6, 24.3), (20.4, 24.6, -24.0, 25.5), (24.4, 23.8, -21.8, 26.4), (28.4, 22.3, -19.0, 26.9),
           (32.4, 20.2, -15.6, 27.0), (36.4, 17.6, -11.4, 26.6), (40.4, 14.4, -6.5, 25.6)]
TOP = 44.8   # the roof over the ground (49.8 m OD, the DSM top)


def ellipse(a, yn, ys, z, room):
    """An ellipse ring at z, shrunk about its centre until every point lies inside room."""
    cy, b = (yn + ys) / 2, (ys - yn) / 2
    k = 1.0
    while True:
        pts = [(a * k * math.sin(t), cy - b * k * math.cos(t)) for t in (i * math.tau / SIDES for i in range(SIDES))]
        if all(inside(p, room) for p in pts):
            return [(x, y, z) for x, y in pts]
        k -= .005


def scale(ring, d):
    """The ring pushed d metres out from its centre in plan."""
    cx, cy = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
    out = []
    for x, y, z in ring:
        r = math.hypot(x - cx, y - cy)
        out.append((cx + (x - cx) * (r + d) / r, cy + (y - cy) * (r + d) / r, z))
    return out


def band(m, lo, hi, color, sheen=False):
    """The facets between two rings, faced outward from the building's axis. color may be a function of the facet's outward
    direction in plan, giving (color, sheen)."""
    ax, ay = (sum(p[0] for p in lo) / SIDES, sum(p[1] for p in lo) / SIDES)
    for i in range(SIDES):
        j = (i + 1) % SIDES
        q = [lo[i], lo[j], hi[j], hi[i]]
        d = (sum(p[0] for p in q) / 4 - ax, sum(p[1] for p in q) / 4 - ay)
        c, sh = color(d) if callable(color) else (color, sheen)
        face(m, q, (d[0], d[1], 0), c, sh)


def step(m, a, b, hint):
    """The annulus between two rings at one height (a slab's soffit or top)."""
    for i in range(SIDES):
        j = (i + 1) % SIDES
        face(m, [a[i], a[j], b[j], b[i]], hint, BAND)


def spandrel(d):
    """The floor bands read on the south and the sides, where the floors step out; the north is one sweep of glass, its bands a
    darker glass."""
    return (NBAND, True) if d[1] < -.35 * math.hypot(*d) else (BAND, False)


def roof_z(y, g):
    """The roof falls from the DSM top over the south half to the north edge (49.8 m OD at y 12, 46.4 at y -6.5)."""
    return g + TOP - max(0.0, min(1.0, (12 - y) / 18.5)) * 3.4


def build(p):
    m = KitMesh()
    g = p["ground"]
    room = grow(p["outline"], -.15)
    rings = [ellipse(a, yn, ys, g + h, room) for h, a, yn, ys in PROFILE]
    top = [(x, y, roof_z(y, g)) for x, y, _ in ellipse(*PROFILE[-1][1:], g + TOP, room)]
    # the base: a dark plinth from below the lowest ground up into the glazed ground storey, 5 cm inside its glass, and the
    # paving under the overhangs over the whole outline, its top 15 cm over the lowest ground (buried where the ground rises)
    foot = [(x, y) for x, y, _ in rings[0]]
    plinth(m, grow(foot, -.05), p["ground_min"] - .3, g + .3, BASE)
    plinth(m, grow(p["outline"], -.05), p["ground_min"] - .25, p["ground_min"] + .15, PAVE)
    face(m, rings[0], (0, 0, -1), BASE)
    for k in range(len(rings)):
        lo = rings[k]
        hi = rings[k + 1] if k + 1 < len(rings) else top
        if k == 0:
            glass0 = lo
        else:   # the floor's spandrel: 0.9 m standing 0.2 m proud
            out0 = scale(lo, .2)
            out1 = [(x, y, z + .9) for x, y, z in out0]
            back = [(x, y, z + .9) for x, y, z in lo]
            step(m, lo, out0, (0, 0, -1))
            band(m, out0, out1, spandrel)
            step(m, out1, back, (0, 0, 1))
            glass0 = back
        mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2) for a, b in zip(glass0, hi)]
        band(m, glass0, mid, GLASS, True)
        band(m, mid, hi, GLASS, True)
    # the roof: the top ring's slab edge and the roof over it, falling to the north
    lip = scale(top, .2)
    edge = [(x, y, z + .5) for x, y, z in lip]
    step(m, top, lip, (0, 0, -1))
    band(m, lip, edge, BAND)
    cx, cy = sum(q[0] for q in edge) / SIDES, sum(q[1] for q in edge) / SIDES
    for i in range(SIDES):
        face(m, [edge[i], edge[(i + 1) % SIDES], (cx, cy, roof_z(cy, g) + .5)], (0, 0, 1), ROOF)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
