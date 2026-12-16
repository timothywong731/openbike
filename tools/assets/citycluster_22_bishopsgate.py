"""22 Bishopsgate (PLP Architecture, 2016-20; not listed; OSM way 717332347), the City's tallest tower, from open data and look-only
photographs.

python tools/assets/build_assets.py citycluster_22_bishopsgate

Survey (lm164_citycluster_survey.json "22-bishopsgate", bearing 0: x east, y north, metres about the outline's centroid; z metres OD).
The plan is square to a frame turned 57.3 degrees from east (the OSM outline's long axis: u to the north-east along Bishopsgate's
block, v to the north-west), so the model is built in that frame and turned back. The EA LiDAR DSM holds the finished tower: its body
rises from the whole footprint, the south corner and the north-east end stop at about 212 m over the street, the middle block at 257 m
(the DSM's 60th percentile, 273.9 m OD) and the top block on the north-west side at 278 m, as published (293.9 m OD over the 15.9 m
ground), with the roof plant and the cleaning gantry to the DSM's 297.9 m. Each tier's plan is the DSM's contour at that height,
squared up and held 0.3-0.5 m inside the tier below; the lowest is the OSM outline 0.5 m in (its stepped, chamfered corners), less
the low entrance wing on the west, which stands as a paved forecourt (the DSM there is the ground).

Facade, from look-only Wikimedia Commons photographs ("22 Bishopsgate seen from Undershaft.jpg", "22 Bishopsgate Dec 2025.jpg",
"22 Bishopsgate 2025-02-10.jpg", "City of London Eastern Cluster.jpg"): silver-blue glass in a tight grid, a thin light spandrel at
every floor (4.4 m here, 62 storeys) and slim mullions every 3 m, the notched corners breaking each face into narrow facets, and a dark
louvred plant band crowning each setback. The glass is on the Heritage Window glazing, so it lights at night. No lettering, no logo.

Lane rule: everything below 2.3 m over the street stands inside the OSM outline (guard()); the tiers above stay inside it too.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citycluster_kit import guard, plinth, run, tier, turn   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "22-bishopsgate"
INSCRIPTIONS = {}
TOPS = {}
BUDGET = 15000
FINISH = {"22-glass": "86a0b3", "22-band": "c5ccd2", "22-fin": "d6dadc", "22-louvre": "3c4148", "22-roof": "9a9ea3",
          "22-pave": "cfc3ab"}
GLASS, BAND, FIN, LOUVRE, ROOF, PAVE = FINISH
C = {"glass": GLASS, "band": BAND, "louvre": LOUVRE, "coping": ROOF}
TH = math.radians(57.3)
STREET = 15.1
FLOOR, LOBBY = 4.4, 24.9          # the floor height; the first spandrel over the double-height lobby
# (u, v) rings, CCW: the body on the OSM outline less the entrance wing; the middle block; the top block
BODY = [(-37.2, -9.6), (-39.0, 17.8), (-39.0, 20.6), (-18.8, 20.6), (-15.7, 19.1), (5.4, 19.9), (8.9, 18.2), (30.5, 17.9),
        (42.9, 12.3), (42.6, 1.9), (44.8, .8), (45.1, -9.3), (47.2, -10.5), (47.2, -20.4), (35.9, -20.5), (29.3, -17.0), (9.7, -17.8),
        (-4.8, -24.1), (-15.3, -24.1), (-26.2, -18.6), (-30.2, -8.6)]
MIDDLE = [(-36.6, -8.6), (-30.0, -8.0), (-3.5, -15.5), (26.5, -15.5), (26.5, 17.4), (8.8, 17.7), (5.3, 19.4), (-15.8, 18.6),
          (-18.9, 20.2), (-38.6, 20.2)]
TOP = [(-37.2, 5.5), (2.0, -9.8), (19.8, -9.8), (19.8, 7.0), (11.0, 13.5), (-37.7, 13.5)]
Z_BODY, Z_MIDDLE, Z_TOP = 228.0, 273.0, 293.9


def build(p):
    m = KitMesh()
    lo = p["ground_min"] - .3
    tier(m, BODY, STREET - .02, Z_BODY, C, FLOOR, first=LOBBY, fins=(3.0, FIN), louvre=9.0)
    tier(m, MIDDLE, Z_BODY - .05, Z_MIDDLE, C, FLOOR, first=Z_BODY + 4.4, fins=(3.0, FIN), louvre=9.0)
    tier(m, TOP, Z_MIDDLE - .05, Z_TOP, C, FLOOR, first=Z_MIDDLE + 4.4, fins=(3.0, FIN), louvre=8.0)
    box(m, -18.0, 12.0, 0.0, 10.0, Z_TOP + .1, Z_TOP + 2.6, ROOF)            # the roof plant
    for v in (6.0, 11.5):                                                   # the cleaning gantry's rails, to the DSM top
        box(m, -30.0, 13.0, v - .25, v + .25, Z_TOP + .15, 297.4, FIN)
    turn(m, TH)
    plinth(m, [tuple(q) for q in p["outline"]], lo, STREET, PAVE)          # the forecourt and the entrance wing's ground (survey frame)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
