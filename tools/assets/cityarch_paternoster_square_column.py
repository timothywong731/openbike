"""Paternoster Square Column, Paternoster Square (Whitfield Partners, 2003; not listed; OSM way 1244235520, its octagonal base,
and way 1243927880, the column, tagged height 23.3 m).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityarch_paternoster_square_column.py

A Corinthian column of Portland stone, 75 ft (23 m) tall, topped by a flaming copper urn covered in gold leaf and lit at night; it
also ventilates the service road under the square (Wikipedia, "Paternoster Square"). It stands on a broad octagonal pedestal over two
low steps, the pedestal's long faces carrying tall dark vent grilles, its top corners scroll consoles leaning in to the square die
under the column's base.

Built in the survey frame (lm164_cityarch_survey.json: x across, y along the bearing, z metres OD) about the octagon's centre. The
steps fill the OSM octagon down to the lowest ground (17.2 m OD); the pedestal's top at 6 m over it follows OSM's height=6 on the
base and the DSM (22-23.5 m OD over the octagon, 25.3 over the die). The column's 23.3 m (OSM height, Wikipedia's 75 ft) sets the
urn's top at 40.5 m OD: the 1 m DSM misses the shaft. The stages, the shaft's 1.4 m diameter, the capital and the urn's proportions
are guessed from the look-only Wikimedia Commons photographs "Paternoster Square Column.jpg" and "Paternoster Square Column -
geograph.org.uk - 550607.jpg". The gilt urn takes the Heritage Window material, as the lit glazing does. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityarch_kit import box, guard, lathe, plinth, run, solid   # noqa: E402
from _chelsea_kit import offset   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "paternoster-square-column"
FINISH = {"pc-stone": "d8ccb4", "pc-shade": "c4b79f", "pc-grille": "625c57", "pc-gilt": "d9a52a"}
STONE, SHADE, GRILLE, GILT = FINISH
HEIGHT = 23.3     # OSM height on way 1243927880


def ring_at(ring, z):
    return [(x, y, z) for x, y in ring]


def build(p):
    g = p["ground_min"]
    out = [tuple(q) for q in p["outline"]]
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(out, out[1:] + out[:1])) < 0:
        out = out[::-1]
    cx, cy = sum(q[0] for q in out) / len(out), sum(q[1] for q in out) / len(out)
    m = KitMesh()
    # ---- the steps and the octagonal pedestal, its plinth course, grilles on the long faces, cornice ----
    plinth(m, out, g - .3, g + .18, SHADE)
    plinth(m, offset(out, .35), g + .17, g + .36, SHADE)
    ped = offset(out, .7)
    solid(m, [ring_at(offset(out, .62), g + .35), ring_at(offset(out, .62), g + .7), ring_at(ped, g + .78), ring_at(ped, g + 4.9)], STONE)
    for a, b in zip(ped, ped[1:] + ped[:1]):
        L = math.dist(a, b)
        if L < 2.2:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (d[1], -d[0])                                  # outward on an anticlockwise ring
        for t0, t1 in ((.16, .46), (.54, .84)):
            u0, u1 = L * t0, L * t1
            q = lambda u, w: (a[0] + d[0] * u + n[0] * w, a[1] + d[1] * u + n[1] * w)
            solid(m, [[(*q(u0, w), z) for z in (g + 1.0, g + 4.3)] + [(*q(u1, w), z) for z in (g + 4.3, g + 1.0)]
                      for w in (-.03, .04)], GRILLE)
    solid(m, [ring_at(offset(ped, -.02), g + 4.88), ring_at(offset(ped, -.2), g + 5.1), ring_at(offset(ped, -.28), g + 5.3),
              ring_at(offset(ped, -.28), g + 5.42)], SHADE)
    # ---- the attic block, its scroll consoles on the diagonals, the die and its cornice ----
    lathe(m, cx, cy, [(g + 5.4, 1.9), (g + 6.05, 1.9)], STONE, 8)
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        prof = [(1.05, 5.9), (2.55, 5.4), (2.62, 5.62), (2.55, 5.88), (2.32, 6.02), (2.1, 5.95), (1.75, 6.4), (1.32, 7.05),
                (1.05, 7.3)]
        solid(m, [[(cx + r * c - w * s, cy + r * s + w * c, g + z) for r, z in prof] for w in (-.2, .2)], STONE)
    box(m, cx - 1.0, cx + 1.0, cy - 1.0, cy + 1.0, g + 6.0, g + 7.6, STONE)
    solid(m, [[(cx + u, cy + v, g + z) for u, v in ((-r, -r), (r, -r), (r, r), (-r, r))]
              for z, r in ((7.58, 1.02), (7.72, 1.14), (7.88, 1.14))], SHADE)
    # ---- the column: Attic base, the shaft with its entasis, the Corinthian capital and its abacus ----
    lathe(m, cx, cy, [(g + 7.86, .95), (g + 8.05, .95), (g + 8.12, .86), (g + 8.25, .82), (g + 8.32, .76)], SHADE, 16)
    lathe(m, cx, cy, [(g + 8.3, .7), (g + 12.0, .7), (g + 16.0, .66), (g + 19.25, .6), (g + 19.35, .65), (g + 19.42, .6)], STONE, 16)
    lathe(m, cx, cy, [(g + 19.4, .6), (g + 19.9, .7), (g + 20.4, .8), (g + 20.62, .88)], STONE, 16)     # the bell
    for tier, (z0, z1, r) in enumerate(((19.42, 19.95, .64), (19.85, 20.45, .74))):                        # two rows of leaves
        for k in range(8):
            a = math.tau * (k + .5 * tier) / 8
            m.beam((cx + r * math.cos(a), cy + r * math.sin(a), g + z0), (cx + (r + .16) * math.cos(a), cy + (r + .16) * math.sin(a),
                                                                            g + z1), .1, STONE, 4, tip=.05)
    for k in range(4):                                                                                    # the corner volutes
        a = math.pi / 4 + k * math.pi / 2
        m.beam((cx + .7 * math.cos(a), cy + .7 * math.sin(a), g + 20.2), (cx + 1.12 * math.cos(a), cy + 1.12 * math.sin(a),
                                                                       g + 20.62), .12, STONE, 6)
    solid(m, [[(cx + u, cy + v, g + z) for u, v in ((-r, -r * .55), (-r * .55, -r), (r * .55, -r), (r, -r * .55), (r, r * .55),
                                                    (r * .55, r), (-r * .55, r), (-r, r * .55))]
              for z, r in ((20.6, .98), (20.92, 1.05))], SHADE)
    # ---- the urn: its pedestal, the gilt body and the flames ----
    lathe(m, cx, cy, [(g + 20.9, .5), (g + 21.15, .42), (g + 21.35, .48), (g + 21.45, .48)], STONE, 12)
    lathe(m, cx, cy, [(g + 21.43, .18), (g + 21.6, .2), (g + 21.75, .42), (g + 22.05, .55), (g + 22.35, .5), (g + 22.48, .34),
                      (g + 22.56, .3)], GILT, 12, True)
    n0 = len(m.finishes)
    for k in range(7):                                                                                    # the flames
        a, r = math.tau * k / 7, .14 if k else 0
        tip = (cx + (r + .08) * math.cos(a), cy + (r + .08) * math.sin(a), g + (HEIGHT if not k else 22.95 + .05 * (k % 3)))
        m.beam((cx + r * math.cos(a), cy + r * math.sin(a), g + 22.5), tip, .13 if not k else .09, GILT, 5, tip=.015)
    m.finishes[n0:] = [(f, True) for f, _ in m.finishes[n0:]]
    guard(m, p, g)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
