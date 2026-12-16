"""Battersea Bridge (1890, Sir Joseph Bazalgette), seen from Chelsea Embankment and Cheyne Walk on albert-bridge. No ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_battersea_bridge.py   (or build_assets.py bridges_river_battersea_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1080752 (Grade II; read on britishlistedbuildings.co.uk, which
mirrors the list): five spans of unequal radii rising to a distinct central apex; stone-faced cutwaters with channelled rustication,
each pier carrying a stone pilaster up to the road; wrought-iron spans springing from the piers, their outer margins swept back in a
concave, ribbed section; iron spandrel panels with foliage in flat relief; a cornice along the road line breaking round the
pilasters, a stone pedestal with a swept cornice over each, and between the pedestals an iron balustrade of coupled colonnettes
carrying stilted arches. OSM: the piers' stations (the river's polygon stops at each), the carriageway 23017704 and the footways
536788085 and 536788089; the EA 1 m DSM along the deck (lm164_bridges_river_survey.json: the apex 11.2 m OD, 7.2 m where the deck
meets the banks). The green and gold paint and the lamps on the pedestals are estimated.

Frame: the survey's (bearing 329: +y runs north, from Battersea to Chelsea; +x is downstream). Lane rule: lane_clear, against the
graph's ridden roads near the bridge.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh, lathe, rod
from _bridges_river import SIDES, arch_bridge, build

NAME = "battersea-bridge"
FINISH = {"bt-green": "2f5a45", "bt-green-shade": "234536", "bt-gold": "c9a24a", "bt-stone": "b3ab9c", "bt-road": "6c6873",
          "bt-paving": "c4bfb4", "bt-iron": "1d2220", "bt-glass": "e1bd82"}
PIERS = (-71.3, -24.35, 29.7, 76.3)   # OSM: the gaps in the river's polygon
PIER_W = (4.0, 5.5, 5.2, 5.4)
HALF = 6.5                            # 40 ft between the parapets, the footways 5 m off the axis


def battersea():
    m = KitMesh()
    p, road, ground = arch_bridge(m, NAME, dict(
        piers=PIERS, pier_w=PIER_W, faces=(-110.3, 115.3), y0=-120.0, y1=120.0,
        half=HALF, road_half=3.9, spring=4.6, drop=1.3, rib=1.0, post=0, nose=2.6, baluster=.9, stations=48,
        barrel="bt-green-shade", rib_colour="bt-gold", post_colour="bt-green", fascia="bt-green", parapet="bt-green",
        cap="bt-stone", pier="bt-stone", road="bt-road", paving="bt-paving"))
    # Over each cutwater the stone pilaster rises to the road, with its pedestal and swept cornice through the balustrade, and a lamp.
    for y, w in zip(PIERS, PIER_W):
        z = road(y)
        for s in SIDES:
            x = s * (HALF + .3)
            m.rectangular(x, y, [(4.45, 1.0, w - 1.2), (z - .2, 1.0, w - 1.2)], "bt-stone")
            m.rectangular(x - s * .1, y, [(z - .25, 1.4, w - .8), (z + 1.3, 1.4, w - .8)], "bt-stone")
            m.rectangular(x - s * .1, y, [(z + 1.25, 1.4, w - .8), (z + 1.6, 1.8, w - .4)], "bt-stone")
            rod(m, (x - s * .1, y, z + 1.55), (x - s * .1, y, z + 4.3), .08, "bt-iron")
            lathe(m, x - s * .1, y, [(z + 4.2, .2), (z + 4.8, .26)], "bt-glass", 6)
            lathe(m, x - s * .1, y, [(z + 4.75, .3), (z + 5.05, .04)], "bt-gold", 6)
    return m


if __name__ == "__main__":
    build(NAME, battersea, FINISH)
