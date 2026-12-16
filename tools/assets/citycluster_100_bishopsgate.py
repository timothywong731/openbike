"""100 Bishopsgate (Allies and Morrison, 2015-18; not listed; OSM ways 702815278, the whole site, and 665615923, the tower on it), from
open data and look-only photographs.

python tools/assets/build_assets.py citycluster_100_bishopsgate

Survey (lm164_citycluster_survey.json "100-bishopsgate", bearing 0: x east, y north, metres about the site outline's centroid; z metres
OD). Wikipedia's "100 Bishopsgate" gives the scheme: a 40-storey tower whose five lowest floors are its largest (4,100 m2 each) under 32
office floors of 1,800-2,300 m2, and a seven-storey building behind a retained facade. The tower stands on OSM's tower way, a rhomboid
with its sides 24 and 52 degrees off east; the lower building fills the rest of the site to the east. Heights are the EA LiDAR DSM's
over the 12.5 m ground: the lower building's roofs at about 34 m; the tower's roof at 172 m (184.5 m OD; the DSM holds the roof at
182-185 m OD) with its plant to the DSM top (189.1 m OD). The tower's lower floors fill its way 1 m inside the outline, behind a white
diagonal lattice of two rows of crossed braces; the shaft above stands 1.5 m further in, its corners chamfered.

Facade, from the look-only Wikimedia Commons photograph "100 Bishopsgate EC2N 4AA.jpg" (Wikipedia's lead image): blue glass behind close
white vertical fins (every 1.5 m here) with a light band at each floor (4.2 m, estimated), the chamfered corners, and a louvred plant
storey under the roof. The lattice's member count and the retained facade's front (a plain stone-coloured block here) are estimated. No
lettering, no logo.

Lane rule: every wall stands 0.4 m or more inside the OSM outline and the lattice 0.35 m off the glass (guard()).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citycluster_kit import band, guard, plinth, run, tier   # noqa: E402
from _tower import ccw   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "100-bishopsgate"
INSCRIPTIONS = {}
TOPS = {}
BUDGET = 15000
FINISH = {"hb-glass": "6c8ea8", "hb-band": "c4cacd", "hb-fin": "e2e3e0", "hb-louvre": "4a5158", "hb-roof": "9a9ea2",
          "hb-lattice": "e8e8e4", "hb-stone": "d4c8b0", "hb-window": "4b5a66", "hb-pave": "cfc3ab"}
GLASS, BAND, FIN, LOUVRE, ROOF, LATTICE, STONE, WINDOW, PAVE = FINISH
C = {"glass": GLASS, "band": BAND, "louvre": LOUVRE, "coping": ROOF}
STREET, G = 14.6, 12.5
FLOOR = 4.2
# the tower's lower floors (its way 1 m in, corners chamfered), its shaft (2.5 m in), and the lower building east of it
BASE = [(-36.6, 39.2), (-62.7, 2.6), (-61.7, -1.1), (-17.4, -20.8), (-14.4, -20.0), (13.2, 15.7), (12.2, 19.5), (-33.6, 40.0)]
SHAFT = [(-36.9, 36.3), (-59.3, 4.7), (-57.7, -1.2), (-18.9, -18.4), (-14.2, -17.2), (9.7, 13.6), (8.1, 19.7), (-32.0, 37.6)]
LOWER = [(16.5, 18.2), (14.1, 19.3), (-17.4, -21.4), (-15.4, -22.3), (.4, -1.9), (9.0, -8.6), (5.8, -13.2), (41.7, -35.6),
         (52.6, -44.1), (71.4, -22.5), (65.5, -17.4)]
Z_BASE, Z_LOWER, Z_ROOF = G + 30.0, G + 34.0, G + 172.0


def member(m, a, b, r=.24):
    m.beam(a, b, r, LATTICE, 4)


def lattice(m, ring, z0, z1, rows=2):
    """The white diagonal lattice 0.35 m off the base's glass: on every side over 8 m, crossed braces in rows, a tie at each row."""
    ring = ccw(ring)
    zs = [z0 + (z1 - z0) * k / rows for k in range(rows + 1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        if L < 8.0:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        at = lambda t, z: (a[0] + d[0] * t + d[1] * .35, a[1] + d[1] * t - d[0] * .35, z)
        k = max(1, round(L / 8.0))
        ts = [.6 + (L - 1.2) * j / k for j in range(k + 1)]
        for za, zb in zip(zs, zs[1:]):
            for t0, t1 in zip(ts, ts[1:]):
                member(m, at(t0 + .15, za + .2), at(t1 - .15, zb - .2))
                member(m, at(t1 - .15, za + .2), at(t0 + .15, zb - .2))
        for z in zs[1:]:
            member(m, at(ts[0], z), at(ts[-1], z), .2)


def lower(m, lo):
    """The seven-storey building east of the tower: stone-coloured walls, a dark window band at each floor, a roof of plant."""
    plinth(m, LOWER, lo + .01, Z_LOWER, STONE)
    z = STREET + 5.0
    while z < Z_LOWER - 3.0:
        k = len(m.finishes)
        band(m, LOWER, z, z + 2.2, .06, WINDOW)
        m.finishes[k:] = [(WINDOW, True)] * (len(m.finishes) - k)
        z += 4.0
    band(m, LOWER, Z_LOWER - .4, Z_LOWER + .3, .1, ROOF)
    box(m, 25.0, 45.0, -25.0, -10.0, Z_LOWER + .2, Z_LOWER + 3.5, ROOF)


def build(p):
    m = KitMesh()
    lo = p["ground_min"] - .3
    plinth(m, [tuple(q) for q in p["outline"]], lo, STREET - .05, PAVE)
    lower(m, lo)
    tier(m, BASE, lo + .02, Z_BASE, C, 5.0, first=STREET + 7.0)
    lattice(m, BASE, STREET + .3, Z_BASE - .6)
    tier(m, SHAFT, Z_BASE - .05, Z_ROOF, C, FLOOR, first=Z_BASE + FLOOR, fins=(1.5, FIN), louvre=8.0)
    box(m, -40.0, -15.0, 0.0, 15.0, Z_ROOF + .15, 189.0, ROOF)       # the roof plant, to the DSM top
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
