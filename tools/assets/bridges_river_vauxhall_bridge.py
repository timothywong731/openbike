"""Vauxhall Bridge (1904-6, Sir Alexander Binnie and Sir Maurice Fitzmaurice; sculpture by Frederick Pomeroy and Alfred Drury), seen
from Millbank and Grosvenor Road on chelsea-bridge-westminster. No ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_vauxhall_bridge.py   (or build_assets.py bridges_river_vauxhall_bridge)

References (content/landmarks/SOURCES.md): Historic England list entry 1393011 (Grade II*; read on britishlistedbuildings.co.uk, which
mirrors the list): five two-pinned steel arches of thirteen ribs on concrete piers and abutments faced with granite, 231.6 m overall,
a 45.4 m centre span, 43.9 m intermediate and 39.6 m shore spans, a 15.2 m carriageway with footways either side, the parapets
renewed late in the 20th century, bronze female figures on each pier (Drury's downstream, Pomeroy's upstream, each with an
attribute), painted burgundy and orange with blue and white trim. OSM: the piers' stations (the river's polygon stops at each), the
carriageway 749336136, the cycle track 742204210 and the footways 742204207, 742204209 and 1083956949; the EA 1 m DSM along the deck
(lm164_bridges_river_survey.json: the crown 11.1 m OD, 8.4 m where the deck meets the banks).

Frame: the survey's (bearing 305: +y runs north-west, from Vauxhall to Pimlico; +x is downstream). Lane rule: no ridden road reaches
the model (Grosvenor Road and Millbank meet the north end 60 m and more off its axis).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh
from _bridges_river import SIDES, arch_bridge, build, figure

NAME = "vauxhall-bridge"
FINISH = {"vb-burgundy": "7a2535", "vb-burgundy-shade": "5c1c29", "vb-orange": "d9782d", "vb-white": "e6e4dc", "vb-blue": "3d5a8c",
          "vb-granite": "a7a39a", "vb-road": "6c6873", "vb-paving": "c4bfb4", "vb-bronze": "4f4a33"}
PIERS = (-70.6, -21.4, 28.7, 77.25)   # OSM: the gaps in the river's polygon
PIER_W = 4.4
HALF = 12.0                           # 24 m overall: the 15.2 m carriageway and its footways


def vauxhall():
    m = KitMesh()
    p, road, ground = arch_bridge(m, NAME, dict(
        piers=PIERS, pier_w=PIER_W, faces=(PIERS[0] - PIER_W / 2 - 39.6, PIERS[-1] + PIER_W / 2 + 39.6), y0=-131.0, y1=133.0,
        half=HALF, road_half=7.6, spring=5.5, drop=1.9, rib=1.3, post=2.6, nose=3.0, solid=True, stations=50,
        barrel="vb-burgundy-shade", rib_colour="vb-burgundy", post_colour="vb-orange", fascia="vb-orange", parapet="vb-burgundy",
        cap="vb-white", pier="vb-granite", road="vb-road", paving="vb-paving"))
    # The blue trim: a band along the fascia's foot.
    from _bridges_deck import sweep
    for s in SIDES:
        sweep(m, [-131.0 + 4 * k for k in range(67)], road, s * (HALF - .02), s * (HALF + .1), -1.4, -1.2, "vb-blue", -131.0, 133.0)
    # The eight bronze figures, one on each pier's cutwater up- and downstream, standing on a granite plinth before the pier.
    for y in PIERS:
        for s in SIDES:
            x = s * (HALF + .9)
            m.rectangular(x, y, [(5.45, 1.5, 1.5), (6.2, 1.3, 1.3)], "vb-granite")
            figure(m, x, y, 6.15, 3.4, s, "vb-bronze", 1.6 if (y > 0) == (s > 0) else None)
    return m


if __name__ == "__main__":
    build(NAME, vauxhall, FINISH)
