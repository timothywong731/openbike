"""Putney Bridge (1884-86, Sir Joseph Bazalgette), seen from Putney High Street, Lower Richmond Road and the Embankment on
albert-bridge, whose route turns at its south end. No ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_putney_bridge.py   (or build_assets.py bridges_river_putney_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1079799 (Grade II; read on britishlistedbuildings.co.uk, which
mirrors the list): grey granite, five segmental arches of channelled masonry, plain buttresses over the cutwaters, a bold cornice, a
plain solid parapet, three-light lamp standards centred over each arch. OSM: the piers' stations (the river's polygon stops at each),
the carriageway's pieces 739664513, 739664512, 739664511, 1443360236 and 220100006 and the footways 292718364 and 292718369; the EA 1 m
DSM along the deck (lm164_bridges_river_survey.json: the crown 11.3 m OD, 8.8 m where the deck meets the banks). The springing and
the 74 ft (22.6 m) width after the 1933 widening (OSM's footways 10-11 m off the axis) are estimated.

Frame: the survey's (bearing 33: +y runs north, from Putney to Fulham; +x is downstream). Lane rule: lane_clear, against the graph's
ridden roads at the Putney end.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh, lathe, rod
from _bridges_river import SIDES, arch_bridge, build

NAME = "putney-bridge"
FINISH = {"pb-granite": "a6a39c", "pb-granite-dark": "8c8a84", "pb-granite-light": "bdb9b0", "pb-road": "6c6873",
          "pb-paving": "c4bfb4", "pb-iron": "1d2220", "pb-glass": "e1bd82"}
PIERS = (-78.5, -33.5, 16.55, 61.45)   # OSM: the gaps in the river's polygon
PIER_W = (5.2, 4.8, 5.5, 5.1)
FACES = (-114.8, 99.2)
HALF = 11.6


def putney():
    m = KitMesh()
    p, road, ground = arch_bridge(m, NAME, dict(
        piers=PIERS, pier_w=PIER_W, faces=FACES, y0=-124.0, y1=106.0,
        half=HALF, road_half=7.6, spring=3.0, drop=1.4, rib=1.1, post=0, nose=2.8, solid=True, stations=46,
        barrel="pb-granite-dark", rib_colour="pb-granite-light", post_colour="pb-granite", fascia="pb-granite-light",
        parapet="pb-granite", cap="pb-granite-light", pier="pb-granite", road="pb-road", paving="pb-paving"))
    # The plain buttresses over the cutwaters, up to the parapet's coping.
    for y, w in zip(PIERS, PIER_W):
        z = road(y)
        for s in SIDES:
            m.rectangular(s * (HALF + .35), y, [(2.85, 1.0, w - .8), (z + 1.3, 1.0, w - .8)], "pb-granite")
    # A three-light standard on the parapet over each arch's crown.
    ends = [FACES[0]] + [y + k * w / 2 for y, w in zip(PIERS, PIER_W) for k in (-1, 1)] + [FACES[1]]
    for lo, hi in zip(ends[::2], ends[1::2]):
        y = (lo + hi) / 2
        z = road(y)
        for s in SIDES:
            x = s * (HALF - .25)
            m.rectangular(x, y, [(z + 1.1, .6, .6), (z + 1.5, .5, .5)], "pb-granite")
            rod(m, (x, y, z + 1.45), (x, y, z + 5.6), .1, "pb-iron")
            for k in (-1, 0, 1):
                ly = y + k * .75
                lz = z + (5.8 if k == 0 else 5.2)
                if k:
                    rod(m, (x, y, z + 5.0), (x, ly, lz - .1), .05, "pb-iron")
                lathe(m, x, ly, [(lz - .15, .17), (lz + .4, .22)], "pb-glass", 6)
                lathe(m, x, ly, [(lz + .35, .27), (lz + .6, .04)], "pb-iron", 6)
    return m


if __name__ == "__main__":
    build(NAME, putney, FINISH)
