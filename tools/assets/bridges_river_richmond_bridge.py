"""Richmond Bridge (1774-77, James Paine and Kenton Couse; widened 1937), seen from Hill Street and the Richmond riverside on
richmond. No ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_richmond_bridge.py   (or build_assets.py bridges_river_richmond_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1180951 (Grade I; read on britishlistedbuildings.co.uk, which
mirrors the list): Portland stone, five moulded segmental arches rising gradually to the widest and tallest in the centre, flanked by
two semicircular land arches; moulded semicircular cutwaters; a bracketed cornice; balustraded parapets, solid over the cutwaters;
iron lamp standards over the cutwaters. OSM: the bridge's way 22957506 and the river's polygon (the arches fill it: its piers are not
mapped); the EA 1 m DSM along the deck (lm164_bridges_river_survey.json: the crown 10.7 m OD, falling to 7.5 m at the Twickenham end
and rising to the Richmond bank at 10.4 m). The spans, the pier widths, the springing and the 11.2 m width are estimated.

Frame: the survey's (bearing 46: +y runs north-east, from East Twickenham to Richmond; +x is downstream). Lane rule: lane_clear,
against Hill Street and the riverside roads ridden at the Richmond end.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh, lathe, rod
from _bridges_river import SIDES, arch_bridge, build, load

NAME = "richmond-bridge"
FINISH = {"rb-stone": "d9d2c2", "rb-stone-shade": "bfb7a6", "rb-stone-light": "e6e0d2", "rb-road": "6c6873", "rb-paving": "c4bfb4",
          "rb-iron": "1d2220", "rb-glass": "e1bd82"}
HALF = 5.6
WATER = (-39.5, 51.7)                   # OSM: the river's polygon across the axis
SPANS = (12.6, 15.5, 18.0, 15.5, 12.6)  # estimated: rising to the centre, the piers sharing the rest of the river
LAND = 7.0                              # the semicircular land arches' span (estimated)


def layout():
    w = (WATER[1] - WATER[0] - sum(SPANS)) / 4
    y, piers = WATER[0], [WATER[0] - 1.25]
    for s in SPANS[:-1]:
        y += s + w / 2
        piers.append(y)
        y += w / 2
    piers.append(WATER[1] + 1.25)
    return piers, [2.5] + [w] * 4 + [2.5]


def richmond():
    m = KitMesh()
    _, road, ground = load(NAME)
    piers, widths = layout()
    faces = (WATER[0] - 2.5 - LAND, WATER[1] + 2.5 + LAND)
    lands = [(faces[0] + WATER[0] - 2.5) / 2, (WATER[1] + 2.5 + faces[1]) / 2]
    springs = [max(ground(lands[0]) + .3, 4.2), 4.0, 4.0, 4.0, 4.0, 4.0, max(ground(lands[1]) + .3, 4.2)]
    drops = [road(lands[0]) - springs[0] - LAND / 2, 1.1, 1.1, 1.1, 1.1, 1.1, road(lands[1]) - springs[-1] - LAND / 2]
    p, road, ground = arch_bridge(m, NAME, dict(
        piers=piers, pier_w=widths, faces=faces, y0=-71.0, y1=71.0,
        half=HALF, road_half=3.6, spring=springs, drop=drops, rib=.9, post=0, nose=2.4, baluster=.9, stations=40,
        barrel="rb-stone-shade", rib_colour="rb-stone-light", post_colour="rb-stone", fascia="rb-stone-light", parapet="rb-stone",
        cap="rb-stone-light", pier="rb-stone", road="rb-road", paving="rb-paving"))
    # Over each river pier: the cutwater carried up to a solid parapet, and an iron lamp standard on it.
    for y, w in zip(piers[1:-1], widths[1:-1]):
        z = road(y)
        for s in SIDES:
            x = s * (HALF + .2)
            m.rectangular(x, y, [(z - .2, 1.3, w - .4), (z + 1.15, 1.3, w - .4)], "rb-stone")
            m.rectangular(x, y, [(z + 1.1, 1.4, w - .2), (z + 1.3, 1.4, w - .2)], "rb-stone-light")
            rod(m, (x, y, z + 1.25), (x, y, z + 4.1), .07, "rb-iron")
            lathe(m, x, y, [(z + 4.0, .18), (z + 4.55, .24)], "rb-glass", 6)
            lathe(m, x, y, [(z + 4.5, .28), (z + 4.8, .04)], "rb-iron", 6)
    return m


if __name__ == "__main__":
    build(NAME, richmond, FINISH)
