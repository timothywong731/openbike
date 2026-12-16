"""The Monument to the Women of World War II, Whitehall (John W. Mills, unveiled 9 July 2005; OSM way 297183679, building=yes,
height 6.7, building:colour black, on the carriageway's centre island by the Cenotaph). It is not a chunk building (the world build
leaves it out of the road), so it is sited by heritage.json alone and replaces no footprint.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_women_of_world_war_ii.py

Wikipedia ("Monument to the Women of World War II"): hollow bronze, about 6.7 m tall, 4.9 m long and 1.8 m wide, a form like a coat
rack, with seventeen sets of clothes and uniforms hung round its sides (a Women's Land Army uniform, a WRNS uniform, a nurse's cape,
a police overall, a welder's mask among them); its lettering copies the wartime ration books' typeface. Here: a low stone step on
the OSM outline, the dark bronze block, the clothes hanging in relief from a row of pegs round its upper half, and the capping lip.
The clothes are stylised outlines (coats, capes, overalls, a mask, caps), not copied from any photograph; the lettering is not
modelled (it is a 2005 work and its words read only from the pavement).

The EA LiDAR's DSM does not show the monument (its 1 m cells over the island read the DTM, 4.3-4.5 m OD), so the top is cited: the
island at 4.4 m OD plus 6.7 m (TOPS). Built in the outline's own frame (u along its long axis, 3.5 degrees west of grid north;
v across), then turned into the survey frame. The lane rule: whitehall-b's centreline runs 6.6 m from it; everything stands inside
the OSM outline (guard).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import feat, guard, plinth, run, to_uv, turn   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "women-of-world-war-ii"
INSCRIPTIONS = {}
G = 4.4                    # the island round it (DTM 4.3-4.5 m OD)
TOPS = {"women-of-world-war-ii": (11.1, "Wikipedia, Monument to the Women of World War II: about 6.7 m (22 ft) tall, as OSM way 297183679's "
                                  "height=6.7; the island at 4.4 m OD (DTM); the LiDAR DSM misses the monument")}
FINISH = {"ww-bronze": "5c5450", "ww-cloth": "675d57", "ww-step": "c9bda7"}
BRONZE, CLOTH, STEP = FINISH
STREET = 4.21              # Whitehall's carriageway beside it (the graph's road height)
TH = math.radians(93.5)    # u along the outline's long side
HU, HV = 2.28, .74         # the bronze block's half length and half width
TOP = G + 6.7
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2


def garment(m, o, ang, a, kind, k):
    """One set of clothes hung on the face through o (outward normal ang) at a along it: its outline in (a, z), standing proud."""
    peg = TOP - 1.05
    if kind == "coat":
        sec = [(-.27, peg - 1.75), (.27, peg - 1.75), (.33, peg - .2), (.13, peg - .05), (-.13, peg - .05), (-.33, peg - .2)]
    elif kind == "cape":
        sec = [(-.42, peg - 1.15), (.42, peg - 1.15), (.2, peg - .1), (-.2, peg - .1)]
    elif kind == "overall":
        sec = [(-.24, peg - .95), (.24, peg - .95), (.3, peg - .2), (.12, peg - .05), (-.12, peg - .05), (-.3, peg - .2)]
        for s in (-1, 1):
            feat(m, o, ang, [(a + s * .13 - .09, peg - 1.85), (a + s * .13 + .09, peg - 1.85), (a + s * .13 + .1, peg - .9),
                             (a + s * .13 - .1, peg - .9)], .0, .07 + .004 * k, CLOTH)          # the trouser legs
    else:   # a mask or a cap on its own peg
        sec = [(-.16, peg - .45), (.16, peg - .45), (.18, peg - .15), (0, peg + .02), (-.18, peg - .15)]
    feat(m, o, ang, [(a + x, z) for x, z in sec], -.01, .09 + .005 * (k % 3), CLOTH)
    if kind in ("coat", "overall"):
        for s in (-1, 1):                                                                    # the sleeves, a little prouder
            feat(m, o, ang, [(a + s * .27 - .06, peg - 1.2), (a + s * .27 + .06, peg - 1.2), (a + s * .28 + .05, peg - .25),
                             (a + s * .28 - .05, peg - .25)], .02, .115, CLOTH)
    feat(m, o, ang, [(a - .03, peg - .06), (a + .03, peg - .06), (a + .03, peg + .06), (a - .03, peg + .06)], -.025, .12, BRONZE)  # peg


def women(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .1, G + .3, STEP)            # the step, on the OSM outline
    box(m, -HU, HU, -HV, HV, G + .28, TOP - .32, BRONZE)                                 # the bronze block
    box(m, -HU - .08, HU + .08, -HV - .08, HV + .08, TOP - .34, TOP - .16, BRONZE)      # the capping lip, and its top
    box(m, -HU + .05, HU - .05, -HV + .05, HV - .05, TOP - .18, TOP, BRONZE)
    box(m, -HU - .04, HU + .04, -HV - .04, HV + .04, TOP - 1.0, TOP - .93, BRONZE)      # the peg rail
    # seventeen sets round the sides: six on each long face, two and three on the ends
    kinds = ["coat", "cape", "overall", "coat", "mask", "coat", "overall", "coat", "cape", "coat", "cap", "overall",
             "coat", "cape", "mask", "overall", "cap"]
    k = 0
    for ang, o, places in ((N, (0, HV), (-1.85, -1.15, -.42, .3, 1.02, 1.75)), (S, (0, -HV), (-1.75, -1.02, -.3, .42, 1.15, 1.85)),
                           (E, (HU, 0), (-.38, .38)), (W, (-HU, 0), (-.52, 0, .52))):
        for a in places:
            garment(m, o, ang, a, kinds[k], k)
            k += 1
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, women, FINISH)
