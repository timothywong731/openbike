"""Tower 42, 25 Old Broad Street, the former NatWest Tower (R. Seifert and Partners, 1971-80; reclad after 1993; not listed; OSM way
166431059), from open data and look-only photographs.

python tools/assets/build_assets.py cityeast_tower_42

Survey (lm163_cityeast_survey.json "tower-42", bearing 0: x east, y north, metres about the outline's centroid; z metres OD). The plan
is the three-chevron plan (the bank's old logo from above): three cantilevered wings ("leaves") round a big concrete core. The OSM
outline holds the tower and the entrance forecourt to its north-west, where the EA LiDAR DSM is the ground (14-15 m OD); the wings,
the core and their heights are from the DSM: the core and its plant crown at 200 m OD (the DSM top 202, the cradle on the roof), the
north-west wing at 184, the east wing at 177, the south wing at 170, over the 14.4 m street (183 m to the core's roof, as published).
The wing polygons are the DSM's 165/174/181 m contours, squared up and pulled inside the OSM outline. Each wing's floors start
where published (levels 1-2 one leaf, 3-4 two, 5 up all three); the floor heights (6.5 m ground floor, 3.9 m above) are guessed.

Facade, from look-only Wikimedia Commons photographs ("Tower 42, London 2015.jpg", "Tower 42 from street level.jpg"): dark glass
behind dense full-height stainless-steel fins (here every 1.2 m) over a grey spandrel at each floor, the dark sky-lobby band
(levels 23-24) and a second dark plant band higher up, and the dark core rising as the crown above the wings. The glass is on the Heritage Window glazing, so it lights at night;
the fins are light grey. The glazed ground-floor lobby wraps the core under the cantilevers. No lettering, no logo.

Lane rule: everything below 2.3 m over the street stands inside the OSM outline (guard()); the wings, from 20.5 m OD, stay
inside it too.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import GLASS, guard, plinth, run   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from _tower import ccw, grow   # noqa: E402
from city_landmarks import along_edges, box, inside   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "tower-42"
INSCRIPTIONS = {}
FINISH = {"t42-fin": "c9cbc8", "t42-band": "2b2e33", "t42-core": "3d4045", "t42-roof": "8e9094", "t42-pave": "cfc3ab",
          "t42-spandrel": "6b6862"}
FIN, BAND, CORE, ROOF, PAVE, SPANDREL = FINISH
STREET = 14.4
PLAZA = 13.6                      # the forecourt's slab top: just under the street (the DTM's lowest outline vertex is 13.5)
CORE_RING = ccw([(-3.5, -2.5), (-3, 4.5), (8.5, 7.5), (19.5, 3), (19.5, -5.5), (10, -17.5), (5, -17.5), (.5, -11.5)])
CORE_TOP = 199.6
# (ring, underside, roof): the north-west leaf from level 1, the east from level 3, the south from level 5
WINGS = [(ccw([(-9.5, -9), (-15, 1), (-15, 4.5), (-11, 12), (-5, 14), (1.5, 13.5), (9.5, 12.5), (10.5, 9.5), (6, 3), (2, -4),
               (.5, -8)]), 20.5, 184.4),
         (ccw([(14, 12.4), (25.2, 11.9), (29, 5), (29.2, 0), (25.6, -12.6), (23, -14.4), (17.5, -14.5), (15, -8), (12, 2)]), 28.3, 177.3),
         (ccw([(-8.3, -13.5), (-2.4, -20.5), (2.9, -26.4), (12.8, -26.9), (14.6, -25.2), (17.5, -19), (17, -14.8), (12, -10), (1, -9.5),
               (-4.5, -10)]), 36.1, 170.6)]
DARK = [(99.4, 106.6), (140.2, 143.8)]   # the sky lobby (levels 23-24) and the upper plant floors
FLOOR, L1 = 3.9, 20.5                     # the floor height and level 1 (guessed)


def ring(m, r, z0, z1, d, color):
    """A prism on the ring grown d out."""
    g = offset(r, -d)
    assert simple(g), ("ring folds", d)
    plinth(m, g, z0, z1, color)


def glass(m, r, z0, z1):
    """A prism of dark glass on the Heritage Window glazing."""
    k = len(m.finishes)
    plinth(m, r, z0, z1, GLASS)
    m.finishes[k:] = [(GLASS, True)] * (len(m.finishes) - k)


def outer(r, others):
    """Fin the edges that face out: not inside the core nor another wing."""
    return lambda mid, n: not any(inside((mid[0] + n[0] * .6, mid[1] + n[1] * .6), o) for o in others)


def build(p):
    m = KitMesh()
    plinth(m, [tuple(q) for q in p["outline"]], p["ground_min"] - .3, PLAZA, PAVE)          # the forecourt; meets the lowest ground
    plinth(m, CORE_RING, PLAZA - .02, CORE_TOP, CORE)                                        # the core, its top the dark crown
    lobby = grow(CORE_RING, 2.4)
    glass(m, lobby, PLAZA - .01, 21.0)
    ring(m, lobby, 20.4, 21.15, .06, FIN)                                                     # the lobby's fascia
    along_edges(m, lobby, 2.0, .07, .3, .22, PLAZA, 20.45, FIN, margin=.5)                   # its mullions
    rings = [w[0] for w in WINGS]
    for r, z0, z1 in WINGS:
        glass(m, r, z0, z1)                                                                   # the dark glass
        ring(m, r, z0 - .45, z0 + .05, .05, ROOF)                                             # the soffit's edge
        for a, b in DARK:
            if z0 < a and b < z1:
                ring(m, r, a, b, .04, BAND)
        z = L1
        while z < z1 - 1.5:                                                                   # each floor's spandrel
            if z > z0 + .5 and not any(a - .8 < z < b + .1 for a, b in DARK):
                ring(m, r, z - .3, z + .3, .03, SPANDREL)
            z += FLOOR
        ring(m, r, z1 - .5, z1 + .15, .1, ROOF)                                               # the coping and the roof
        along_edges(m, r, 1.2, .1, .5, .38, z0 + .1, z1 - .4, FIN, margin=.45,
                    keep=outer(r, [CORE_RING] + [q for q in rings if q is not r]))           # the full-height steel fins
    along_edges(m, CORE_RING, 1.2, .1, .4, .3, 170.7, CORE_TOP - .3, FIN, margin=.5,
                keep=outer(CORE_RING, []))                                                   # the crown's fins over the wings
    ring(m, CORE_RING, CORE_TOP - .4, CORE_TOP + .2, .08, ROOF)                              # the crown's coping
    box(m, 3.0, 13.0, -10.0, 2.0, CORE_TOP + .1, 201.0, CORE)                                 # plant on the roof
    for y in (-11.0, 3.5):                                                                   # the cradle's rails
        box(m, 1.0, 14.0, y - .2, y + .2, CORE_TOP + .15, 201.8, FIN)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
