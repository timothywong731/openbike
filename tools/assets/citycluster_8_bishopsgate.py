"""8 Bishopsgate (WilkinsonEyre, 2019-23; not listed; OSM way 1136851840), from open data and look-only photographs.

python tools/assets/build_assets.py citycluster_8_bishopsgate

Survey (lm164_citycluster_survey.json "8-bishopsgate", bearing 0: x east, y north, metres about the outline's centroid; z metres OD).
The EA LiDAR predates the tower: its DSM holds the 79 m building it replaced (top 79.7 m OD) and its dug basement (3.3 m OD). So only
the plan (OSM) and the street round it (17.0 m OD) are from open data. The height is published: Wikipedia's "8 Bishopsgate" gives 51
storeys and 204 m, opened 2023, so the crown's top is cited at 221.0 m OD (TOPS).

Form, from the look-only Wikimedia Commons photographs "8 Bishopsgate, 11 November 2024.jpg" and "22 Bishopsgate & 8 Bishopsgate
2025-02-28.jpg": three glass boxes stacked, each set back from the one below, the top one capped by a dark louvred crown, with close
pale vertical fins and a light band at each floor. The lowest box fills the tower's part of the OSM plan 0.7 m in; the two above are
squared and set back 1.0-1.5 m on their sides (estimated); a lower block fills the east arm of the plan. The heights of the boxes'
steps (68 and 140 m over the street), the lower block's (26 m), the crown's depth (14 m), the floor height (4.0 m) and the fin pitch
(1.5 m) are estimates. No lettering, no logo.

Lane rule: every wall stands 0.35 m or more inside the OSM outline (guard()).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citycluster_kit import band, glass, guard, plinth, run, tier   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "8-bishopsgate"
INSCRIPTIONS = {}
TOP = 221.0
TOPS = {"8-bishopsgate": (221.0, "Wikipedia, 8 Bishopsgate: 204 m, over the 17.0 m street")}
BUDGET = 15000
FINISH = {"eb-glass": "7f9cb0", "eb-band": "b9c2c8", "eb-fin": "dfe2e2", "eb-louvre": "3a4047", "eb-coping": "c9cdcf", "eb-pave": "cfc3ab"}
GLASS, BAND, FIN, LOUVRE, COPING, PAVE = FINISH
C = {"glass": GLASS, "band": BAND, "louvre": LOUVRE, "coping": COPING}
STREET = 17.0
FLOOR = 4.0
LOW = [(8.6, 28.7), (-17.0, 28.1), (-20.7, 15.0), (-19.6, 15.1), (-21.3, 8.9), (-19.4, 8.9), (-26.0, -10.4), (-20.5, -11.5),
       (-23.3, -38.5), (8.6, -35.8)]
MID = [(-16.5, -33.0), (7.0, -33.0), (7.0, 26.0), (-16.5, 26.0)]
HIGH = [(-15.0, -28.0), (5.5, -28.0), (5.5, 24.5), (-15.0, 24.5)]
EAST = [(7.0, 8.7), (36.6, 8.9), (36.7, 29.7), (7.0, 29.0)]
Z_LOW, Z_MID, Z_EAST = STREET + 68.0, STREET + 140.0, STREET + 26.0


def build(p):
    m = KitMesh()
    lo = p["ground_min"] - .3
    plinth(m, [tuple(q) for q in p["outline"]], lo, STREET - .05, PAVE)
    tier(m, LOW, lo + .02, Z_LOW, C, FLOOR, first=STREET + 8.0, fins=(1.5, FIN))
    tier(m, MID, Z_LOW - .05, Z_MID, C, FLOOR, first=Z_LOW + FLOOR, fins=(1.5, FIN))
    tier(m, HIGH, Z_MID - .05, TOP - .2, C, FLOOR, first=Z_MID + FLOOR, fins=(1.5, FIN), louvre=14.0)
    # the lower east block, its west end inside the tower
    glass(m, EAST, lo + .03, Z_EAST, GLASS)
    z = STREET + 5.0
    while z < Z_EAST - 2.0:
        band(m, EAST, z - .3, z + .3, .05, BAND)
        z += FLOOR
    band(m, EAST, Z_EAST - .3, Z_EAST + .2, .1, COPING)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
