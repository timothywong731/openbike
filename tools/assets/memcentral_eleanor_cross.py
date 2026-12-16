"""The Eleanor Cross in the forecourt of Charing Cross station (E. M. Barry, carved by Thomas Earp, 1864-65; Historic England
1236708, grade II*; OSM node 10969212579). A node, not a chunk building: sited by heritage.json alone, replacing no footprint; its
plan, a 2.6 m octagon about the node, stands 17 m clear of the station's footprint (osm-27038418).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_eleanor_cross.py

The list entry: an octagonal memorial rising in three main stages to a spire and cross, in Portland stone on an Aberdeen granite
plinth with Mansfield stone details; shields in the first stage's panels (copying the original crosses': England, Castile, Leon and
Ponthieu); above the second parapet, eight statues of Queen Eleanor in niches. Wikipedia ("Charing Cross"): about 70 ft (21 m) tall.
Here: the granite steps and plinth, the first stage with a pointed panel, a shield and a gable on each face and a pinnacle at each
corner, the second parapet, the eight robed statues of Eleanor standing in the open stage under their canopy and gables, the third
stage's tabernacle, the spire and its cross. The statues are stylised faceted figures (controller ruling R5, no image pipeline); the
shields are plain (no heraldry is lettered or painted).

Heights: the forecourt at 12.7 m OD (EA 1 m LiDAR DTM); the DSM's top over the plan, 26.0 m OD, catches the lower spire, not its
slender tip, so the top is cited (TOPS): 12.74 m OD plus 21.3 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import feat, guard, person, plinth, put, run, shape   # noqa: E402
from city_landmarks import lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "eleanor-cross"
INSCRIPTIONS = {}
G = 12.74                  # the forecourt (DTM median)
TOPS = {"eleanor-cross": (34.04, "Wikipedia, Charing Cross: the cross is about 70 ft (21.3 m) tall; the forecourt at 12.74 m OD "
                                 "(EA LiDAR DTM); the DSM misses the spire's tip")}
FINISH = {"ec-portland": "e3d6be", "ec-mansfield": "d3c29e", "ec-granite": "a9a49d"}
STONE, MANS, GRANITE = FINISH
C8 = math.cos(math.pi / 8)
FACES = [k * math.pi / 4 for k in range(8)]                 # the octagons' face normals (lathe: flats square to the axes)
CORNERS = [a + math.pi / 8 for a in FACES]


def at(r, a, z=0.0):
    return (r * math.cos(a), r * math.sin(a), z)


def eleanor_cross(p):
    m = KitMesh()
    plinth(m, p["outline"], p["ground_min"] - .1, G + .25, GRANITE)                    # the lowest step, on the plan
    lathe(m, 0, 0, [(G + .23, 2.25), (G + .5, 2.25)], GRANITE)
    lathe(m, 0, 0, [(G + .48, 1.95), (G + .75, 1.95)], GRANITE)
    lathe(m, 0, 0, [(G + .73, 1.75), (G + 1.9, 1.75)], GRANITE)                       # the granite plinth
    lathe(m, 0, 0, [(G + 1.88, 1.86), (G + 2.1, 1.86)], MANS)                          # the first parapet's moulding
    # the first stage: panels with shields and gables, a pinnacle at each corner
    lathe(m, 0, 0, [(G + 2.08, 1.55), (G + 6.62, 1.55)], STONE)
    for a in FACES:
        o = at(1.55 * C8, a)[:2]
        feat(m, o, a, shape("pointed", -.42, .42, G + 2.5, G + 5.55), -.02, .05, MANS)
        feat(m, o, a, [(0, G + 3.35), (.22, G + 3.75), (.22, G + 4.3), (-.22, G + 4.3), (-.22, G + 3.75)], .04, .1, STONE)   # shield
        feat(m, o, a, [(-.6, G + 5.5), (.6, G + 5.5), (0, G + 7.05)], -.03, .09, STONE)   # the gable
    for a in CORNERS:
        x, y, _ = at(1.55, a)
        lathe(m, x, y, [(G + 2.0, .15), (G + 6.9, .15), (G + 7.0, .17), (G + 7.95, .02)], MANS, 4)
    # the second parapet
    lathe(m, 0, 0, [(G + 6.6, 1.72), (G + 6.98, 1.72)], MANS)
    lathe(m, 0, 0, [(G + 6.96, 1.6), (G + 7.5, 1.6)], STONE)
    # the second stage: Eleanor's eight statues round the core, the canopy on its shafts, a gable over each niche
    lathe(m, 0, 0, [(G + 7.48, .72), (G + 10.45, .72)], STONE)
    for a in FACES:
        put(m, person(STONE, 1.55, arms=((.12, -.12, .45), (.14, .1, .52))), a, *at(1.05, a)[:2], G + 7.47, 1.0)
    for a in CORNERS:
        m.beam(at(1.32, a, G + 7.45), at(1.32, a, G + 9.95), .07, MANS, 6)
    lathe(m, 0, 0, [(G + 9.9, 1.42), (G + 10.4, 1.42)], STONE)                         # the canopy band
    for a in FACES:
        feat(m, at(1.42 * C8, a)[:2], a, [(-.5, G + 10.36), (.5, G + 10.36), (0, G + 11.35)], -.02, .08, STONE)
    # the third stage: the tabernacle, its pinnacles and cornice
    lathe(m, 0, 0, [(G + 10.38, .95), (G + 13.25, .95)], STONE)
    for a in FACES:
        feat(m, at(.95 * C8, a)[:2], a, shape("pointed", -.2, .2, G + 10.9, G + 12.7), -.02, .03, MANS)
    for a in CORNERS:
        x, y, _ = at(1.1, a)
        lathe(m, x, y, [(G + 10.38, .1), (G + 13.2, .1), (G + 13.95, .015)], MANS, 4)
    lathe(m, 0, 0, [(G + 13.2, 1.06), (G + 13.5, 1.06)], MANS)
    # the spire, its bands, the knop and the cross
    lathe(m, 0, 0, [(G + 13.48, .82), (G + 16.3, .5), (G + 16.3, .56), (G + 16.5, .53), (G + 19.6, .1)], STONE)
    lathe(m, 0, 0, [(G + 19.4, .14), (G + 19.6, .22), (G + 19.85, .2), (G + 19.95, .06)], MANS)
    m.beam((0, 0, G + 19.88), (0, 0, G + 21.3), .07, STONE, 4)
    m.beam((0, -.36, G + 20.75), (0, .36, G + 20.75), .065, STONE, 4)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, eleanor_cross, FINISH)
