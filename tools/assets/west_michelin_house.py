"""Michelin House, 81 Fulham Road at Brompton Cross (Francois Espinasse, 1909-11; Historic England 1080656, Grade II, "Michelin House
the main part facing the Fulham Road"). No lettering: the company's name and the tyre maker's mascot are left off.

python tools/assets/build_assets.py west_michelin_house

From the list entry: two storeys of concrete and brick faced in glazed terracotta (faience); a three-bay front to Fulham Road with
ornamental piers dividing the ground floor, a large round-arched central window under a shaped gable with tyre models as kneelers,
ornamental panels with wheels over the side windows, small octagonal corner turrets running the full height, and returns of nine
bays (left, Sloane Avenue) and five (right). The turrets' tops are the building's stacks of tyres, drawn as rings of rounded drums
narrowing upward (general knowledge of the building; no photograph, Street View or 3D Tiles was used). The pictorial tile panels
on the returns' ground floor are abstract coloured panels here, with no pictures or words.

Survey (lm163_west_survey.json "michelin-house", OSM way 11833610, run with --route albert-bridge). OSM maps the whole wedge-shaped
block: the 1911 front building and the offices of the 1985-87 redevelopment behind it. In the frame used here (AZ: u square to the
Fulham Road front, pointing south-east down the block) the front is 14.7 m wide at u = -48.6. The EA LiDAR DSM on a 2.5 m grid
gives the front building 10-11 m over the 6.4 m OD ground for its first 19 m, and behind it walls at 18.5 m with set-back upper
storeys at 22.4 m and, at the south-east end, 25.5 m: those are built as plain pale blocks with window rows over the faience
ground storeys. Lane rule: everything stands inside the outline; above 2.3 m the cornice stands 0.15 m proud.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import edges, glass, main, ring_solid, row, section_slab, window   # noqa: E402

NAME = "michelin-house"
AZ = -39.5
G = 6.44                                   # survey ground_min, m OD
FA, FS, RENDER, TYRE = "w-faience", "w-faience-shade", "c-portland", "w-tyre"
PARAPET = G + 10.6
UPPER = (G + 18.5, G + 22.4, G + 25.5)
IN = .3                                    # the ground storey's set-back inside the outline
FRONT_DEPTH = 19.5                         # the 1911 front building, from the front's line


def clip(ring, c, keep_above):
    """The part of a ring with u >= c (keep_above) or u <= c (Sutherland-Hodgman against one line)."""
    out = []
    inside = (lambda p: p[0] >= c) if keep_above else (lambda p: p[0] <= c)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if inside(a):
            out.append(a)
        if inside(a) != inside(b):
            t = (c - a[0]) / (b[0] - a[0])
            out.append((c, a[1] + (b[1] - a[1]) * t))
    return out


def tyre_stack(m, x, y, z, r):
    """A turret's crown: four rounded tyre-like drums, each narrower than the one under it, and a small knop."""
    from city_landmarks import lathe
    levels = []
    for k in range(4):
        rr = r * (1 - .1 * k)
        z0 = z + k * .62
        levels += [(z0 + .02, rr * .8), (z0 + .14, rr * .97), (z0 + .31, rr), (z0 + .48, rr * .97), (z0 + .6, rr * .8)]
    lathe(m, x, y, [(z - .02, r * .8)] + levels + [(z + 2.6, r * .3), (z + 2.95, r * .12)], TYRE, 12)


def front(m, L):
    """The Fulham Road front in civic.wall's frame (x along the front, negative y out to the street)."""
    # ground floor: three openings between ornamental piers
    # (the corner turrets take the front's outer 2.2 m; no two openings share a span, as their back faces share a plane)
    for x, w in ((-3.75, 2.4), (0, 3.9), (3.75, 2.4)):
        window(m, x, G + .25, w, 3.7, trim=FS, reveal=.2, y=IN)
    for x in (-2.25, 2.25):
        m.box(x, IN - .12, G - .2, .4, .34, 4.3, FS)                    # the piers, proud of the set-back ground storey
    m.box(0, -.1, G + 4.2, L - 2.6, .3, .35, FS)                          # string course
    # first floor: the great round-arched window and the side windows with their wheel panels
    window(m, 0, G + 4.75, 5.2, 6.9, arch=10, trim=FS, reveal=.24)
    for x in (-.87, .87):                                                 # its glazing bars: two mullions and a transom
        m.box(x, -.065, G + 4.9, .14, .07, 5.6, FS)
    m.box(0, -.07, G + 7.7, 5.0, .1, .14, FS)
    for x in (-4.2, 4.2):
        window(m, x, G + 5.1, 1.8, 3.1, trim=FS, reveal=.18)
        section_slab(m, [(x - .9, G + 8.6), (x + .9, G + 8.6), (x + .9, G + 10.0), (x - .9, G + 10.0)], -.12, .05, FS)
        m.beam((x, -.08, G + 9.3), (x, -.2, G + 9.3), .55, TYRE, 10)    # the wheel
    # the shaped gable over the central bay, its coping, and the tyre kneelers at its feet
    gable = [(-4.4, PARAPET - .3), (4.4, PARAPET - .3), (4.4, PARAPET + .6), (3.4, PARAPET + 1.1), (2.6, PARAPET + 2.2),
             (1.2, PARAPET + 2.9), (-1.2, PARAPET + 2.9), (-2.6, PARAPET + 2.2), (-3.4, PARAPET + 1.1), (-4.4, PARAPET + .6)]
    section_slab(m, gable, -.1, .55, FA)
    section_slab(m, [(-1.35, PARAPET + 2.85), (1.35, PARAPET + 2.85), (1.35, PARAPET + 3.1), (-1.35, PARAPET + 3.1)], -.16, .6, FS)
    for x in (-4.1, 4.1):
        m.beam((x, .2, PARAPET + .7), (x, -.3, PARAPET + .7), .62, TYRE, 12)


def side(m, L, bays):
    """A return: ground-floor windows with coloured tile panels between them, first-floor windows, bays of equal pitch."""
    pitch = L / bays
    for k in range(bays):
        x = -L / 2 + pitch * (k + .5)
        window(m, x, G + .5, min(2.4, pitch - 1.4), 3.0, trim=FS, reveal=.15, y=IN)
        window(m, x, G + 5.2, min(2.0, pitch - 1.6), 3.0, trim=FS, reveal=.15)
        if k < bays - 1:
            xp = x + pitch / 2
            section_slab(m, [(xp - .45, G + .9), (xp + .45, G + .9), (xp + .45, G + 3.1), (xp - .45, G + 3.1)], IN - .04, IN + .02,
                         "w-tile-blue" if k % 2 else "w-tile-ochre")


def upper_windows(m, L, z0, z1):
    for z in [z0 + .9 + 3.4 * i for i in range(int((z1 - z0 - .6) // 3.4))]:
        for x in row(L, 2.6, 1.2):
            glass(m, [(x - .8, z), (x + .8, z), (x + .8, z + 1.8), (x - .8, z + 1.8)], -.03, .05)


def build(m, p, ring):
    base = p["ground_min"] - .3
    uf = min(u for u, _ in ring)
    ring_solid(m, ring, base, G + 4.2, FA, -IN)                             # the ground storey, set back IN (lane rule)
    ring_solid(m, ring, G + 4.0, PARAPET, FA)                               # the faience first storey on the outline
    ring_solid(m, ring, base - .05, G + .25, FS, .06 - IN)                  # plinth
    ring_solid(m, ring, G + 4.05, G + 4.35, FS, .1)                          # first-floor band
    ring_solid(m, ring, PARAPET - .5, PARAPET - .2, FS, .15)                 # cornice
    # the 1980s offices behind, over the faience storeys, and their set-backs
    rear = clip(ring, uf + FRONT_DEPTH, True)
    ring_solid(m, rear, PARAPET - .1, UPPER[0], RENDER, -.03)
    ring_solid(m, rear, UPPER[0] - .05, UPPER[0] + .25, FS, .05)
    t2 = clip(ring, uf + FRONT_DEPTH + 4, True)
    ring_solid(m, t2, UPPER[0] + .2, UPPER[1], RENDER, -2.5)
    t3 = clip(ring, uf + 66, True)
    ring_solid(m, t3, UPPER[1] - .1, UPPER[2], RENDER, -2.8)
    for i, a, b in edges(rear):
        if abs(a[0] - b[0]) > 1:                                             # the long sides, not the cut
            from civic import wall
            with wall(m, a, b) as L:
                upper_windows(m, L, PARAPET, UPPER[0])
    from civic import wall
    for i, a, b in edges(ring):
        nu = b[1] - a[1]                                                     # outward normal's u component (CCW ring)
        with wall(m, a, b) as L:
            if nu < -.9 * math.dist(a, b):
                front(m, L)
            else:
                side(m, L, max(5, round(L / 4.6)))
    # the octagonal corner turrets of the front and their tyre stacks
    from city_landmarks import lathe
    vs = sorted(v for u, v in ring if abs(u - uf) < .5)
    for v, s in ((vs[0], 1), (vs[-1], -1)):
        x, y = uf + .95, v + s * .95                                         # above 2.3 m the turret stands 0.2 m proud
        lathe(m, x, y, [(base - .1, 1.0), (G + 2.4, 1.0)], FS, 8)
        lathe(m, x, y, [(G + 2.3, 1.25), (PARAPET + 1.6, 1.25)], FA, 8)
        lathe(m, x, y, [(PARAPET + 1.55, 1.3), (PARAPET + 1.9, 1.3)], FS, 8)
        tyre_stack(m, x, y, PARAPET + 1.85, 1.15)


if __name__ == "__main__":
    main(NAME, build, AZ)
