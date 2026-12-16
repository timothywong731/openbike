"""Southwark Bridge (1913-21, Basil Mott of Mott, Hay and Anderson; piers and turrets by Sir Ernest George), seen from Bankside on
south-bank-bank. No ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_southwark_bridge.py   (or build_assets.py bridges_river_southwark_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1252452 (Grade II; read on britishlistedbuildings.co.uk, which
mirrors the list): five steel arches on rusticated granite piers, the spans 123, 131, 141, 131 and 123 ft (37.5, 39.9, 43.0, 39.9
and 37.5 m), the piers spaced to line up with Blackfriars' and Rennie's London Bridge, piers and turrets by Sir Ernest George. OSM:
the piers' stations (the river's polygon stops at each), the carriageway 2700151, the cycle tracks 290644470 and 1555346830 and the
footways 290644472 and 1555346833; the EA 1 m DSM along the deck (lm164_bridges_river_survey.json: the crown 12.9 m OD, 10.6 m at the
south end and 10.4 m at the north, where the deck runs on over Upper Thames Street).

Frame: the survey's (bearing 19: +y runs north, from Bankside to the City; +x is downstream). Lane rule: lane_clear, against the
graph's ridden roads near the bridge.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh, lathe, rod
from _bridges_river import SIDES, arch_bridge, build

NAME = "southwark-bridge"
FINISH = {"sb-green": "3e6b4d", "sb-green-shade": "2f5039", "sb-yellow": "d6b54c", "sb-granite": "a9a49a", "sb-road": "6c6873",
          "sb-paving": "c4bfb4", "sb-iron": "1d2220", "sb-glass": "e1bd82"}
PIERS = (-63.2, -18.55, 28.9, 73.5)   # OSM: the gaps in the river's polygon
PIER_W = 4.6
HALF = 8.4                            # 55 ft overall (estimated from OSM's footways, 7-7.5 m off the axis)


def southwark():
    m = KitMesh()
    p, road, ground = arch_bridge(m, NAME, dict(
        piers=PIERS, pier_w=PIER_W, faces=(PIERS[0] - PIER_W / 2 - 37.5, PIERS[-1] + PIER_W / 2 + 37.5), y0=-113.0, y1=121.0,
        half=HALF, road_half=5.6, spring=5.0, drop=1.6, rib=1.2, post=2.2, nose=2.8, stations=48,
        barrel="sb-green-shade", rib_colour="sb-green", post_colour="sb-yellow", fascia="sb-green", parapet="sb-green",
        cap="sb-granite", pier="sb-granite", road="sb-road", paving="sb-paving"))
    # Sir Ernest George's turrets: a rusticated granite pier-head on each face of each pier, standing out from the parapet with a
    # cornice and a stepped cap, and a lamp on it.
    for y in PIERS:
        z = road(y)
        for s in SIDES:
            x = s * (HALF + .5)
            m.rectangular(x, y, [(5.0, 1.76, PIER_W + .4), (z + 1.6, 1.76, PIER_W + .4)], "sb-granite")
            for k in range(6):
                m.rectangular(x + s * .96, y, [(6.0 + k * 1.0, .2, PIER_W + .2), (6.55 + k * 1.0, .2, PIER_W + .2)], "sb-granite")
            m.rectangular(x, y, [(z + 1.55, 1.9, PIER_W + .7), (z + 1.9, 1.9, PIER_W + .7)], "sb-granite")
            m.rectangular(x, y, [(z + 1.85, 1.4, PIER_W - .2), (z + 2.5, .9, PIER_W - .9)], "sb-granite")
            rod(m, (x, y, z + 2.45), (x, y, z + 4.6), .08, "sb-iron")
            lathe(m, x, y, [(z + 4.5, .2), (z + 5.1, .26)], "sb-glass", 6)
            lathe(m, x, y, [(z + 5.05, .3), (z + 5.35, .04)], "sb-iron", 6)
    return m


if __name__ == "__main__":
    build(NAME, southwark, FINISH)
