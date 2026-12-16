"""The Daily Express Building, 120 Fleet Street (Owen Williams with Ellis and Clarke, 1930-32; Historic England 1064659, grade II*;
OSM way 32893368).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/fleet_daily_express_building.py

London's art deco newspaper building: a curtain wall of black Vitrolite glass panels and clear glass ribbons, floor over floor,
crossed by thin chromium strips, wrapping round the curved corner into Shoe Lane, its top two storeys set back in rounded tiers.
The black panels are Vitrolite (opaque glass), so their dark colour reading as glass in the rich materials is right; the clear ribbons
are on the Heritage Window glazing, so they light at night.

Built in the building's frame: u along its Fleet Street front (6.3 degrees clockwise of the survey's x, +u west towards Shoe Lane),
v across (+v towards Fleet Street), z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR
(lm163_fleet_survey.json and DSM probes in this frame): the ground 9.6-10.2 m OD; the main wall's top at 31 m OD, the first set-back
tier at 35 (about 2 m back from the front and Shoe Lane), the second at 38.6 (the survey's eaves; about 4 m back); the curved Shoe
Lane corners rounded from the outline's arcs. The survey's top (55 m OD) is the taller neighbour behind, not this building. The
floor heights, the ribbons and the strips' pitch are guessed from look-only Wikimedia Commons photographs ("Daily Express Building,
Fleet Street.jpg", "Daily Express Building London.jpg"). No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fleet_kit import GLASS, feat, guard, plinth, rect, run, turn   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "daily-express-building"
FINISH = {"de-black": "1c1d22", "de-chrome": "c9ced6"}
BLACK, CHROME = FINISH
TH = math.radians(-6.3)
STREET = 9.6
# the three tiers' walls: the outline 0.15 m in with its convex corners rounded (2.6 m), then cut back to the LiDAR's set-backs and
# rounded again (2.2 and 1.8 m) (shapely, simplified 3 cm)
R0 = [(-11.45, -13.13), (8.71, -13.35), (10.61, -13.20), (11.62, -12.90), (12.29, -12.55), (13.08, -11.90), (13.56, -11.00),
      (13.80, -10.17), (13.91, -9.43), (13.90, 10.16), (13.83, 10.83), (13.34, 12.02), (13.23, 12.18), (12.53, 12.82), (11.11, 13.25),
      (-10.65, 13.22), (-11.56, 13.06), (-12.35, 12.59), (-12.75, 12.25), (-13.40, 11.38), (-13.65, 10.33), (-14.02, -10.49),
      (-13.83, -11.49), (-13.28, -12.34), (-12.44, -12.92)]
R1 = [(11.40, -11.10), (11.40, 9.10), (11.23, 9.94), (10.76, 10.66), (10.04, 11.13), (9.20, 11.30), (-7.40, 11.30), (-8.24, 11.13),
      (-8.96, 10.66), (-9.43, 9.94), (-9.60, 9.10), (-9.60, -10.98), (-9.43, -11.81), (-8.96, -12.52), (-8.26, -13.00), (-7.43, -13.18),
      (8.76, -13.35), (9.37, -13.30), (10.16, -13.08), (10.82, -12.60), (11.25, -11.91)]
R2 = [(9.00, -11.54), (9.00, 7.60), (8.86, 8.29), (8.47, 8.87), (7.89, 9.26), (7.20, 9.40), (-5.80, 9.40), (-6.49, 9.26), (-7.07, 8.87),
      (-7.46, 8.29), (-7.60, 7.60), (-7.60, -11.40), (-7.46, -12.08), (-7.08, -12.66), (-6.50, -13.05), (-5.82, -13.20), (7.18, -13.34),
      (7.87, -13.21), (8.47, -12.82), (8.86, -12.24)]
# (ring, wall bottom, wall top, its glass ribbons)
TIERS = [(R0, 9.95, 31.0, [(10.9, 14.4)] + [(f + 1.0, f + 2.85) for f in (15.2, 18.4, 21.6, 24.8, 28.0)]),
         (R1, 30.95, 35.3, [(31.9, 34.6)]),
         (R2, 35.25, 38.7, [(36.1, 38.0)])]


def ring(m, r, z0, z1, d, color, sheen=False):
    """A prism on the ring grown d out (d < 0: in)."""
    g = offset(r, -d)
    assert simple(g), ("ring folds", d)
    n = len(m.finishes)
    plinth(m, g, z0, z1, color)
    if sheen:
        m.finishes[n:] = [(color, True)] * (len(m.finishes) - n)


def strips(m, r, z0, z1):
    """The chromium strips up the street faces (Fleet Street, the corner and Shoe Lane) every 1.6 m, measured round the corner."""
    carry = .8
    for a, b in zip(r, r[1:] + r[:1]):
        L = math.dist(a, b)
        nu, nv = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        if max(nu, nv) < .5:
            carry = .8
            continue                                                            # the party walls behind and to the east
        t = carry
        while t < L:
            o = (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
            feat(m, o, math.atan2(nv, nu), rect(-.035, .035, z0, z1), -.05, .09, CHROME)
            t += 1.6
        carry = t - L


def build(p):
    m = KitMesh()
    plinth(m, [(x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)) for x, y in p["outline"]],
           p["ground_min"] - .3, 10.15, BLACK)                                   # the base meets the lowest ground
    for r, z0, z1, ribbons in TIERS:
        plinth(m, r, z0, z1, BLACK)                                               # the black Vitrolite wall
        for g0, g1 in ribbons:
            ring(m, r, g0, g1, .04, GLASS, sheen=True)                            # a clear glass ribbon
            for z in (g0, g1):
                ring(m, r, z - .03, z + .03, .065, CHROME)                        # its chromium frame
        ring(m, r, z1 - .02, z1 + .2, .08, CHROME)                                # the chromium coping
        strips(m, r, (10.85 if r is R0 else z0 + .25), z1 - .1)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
