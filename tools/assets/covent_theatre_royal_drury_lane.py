"""The Theatre Royal, Drury Lane (Benjamin Dean Wyatt's theatre of 1811-12, its Catherine Street portico of 1820 and Russell Street
colonnade of 1831, the auditorium rebuilt in 1921-22; Historic England 1357276, grade I; OSM way 81071485).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/covent_theatre_royal_drury_lane.py

A restrained Grecian block in stucco under slate: on Catherine Street a front of five windows (1:3:1), its centre three bays screened
at the ground floor by the large austere portico of coupled square piers under an entablature with an anthemion band, three arched
doorways behind it and arched openings in the outer bays, eared and corniced windows over them, giant pilasters carrying the deep
entablature and the parapet; on Russell Street the long cast-iron colonnade of coupled Ionic columns with its entablature, brick
behind it and stucco above with the upper windows; behind them the auditorium's roof, the tall fly tower and the lower block on
Drury Lane.

Built in the survey frame (+x toward Catherine Street, -y toward Russell Street), z metres OD. From OSM and the EA 1 m LiDAR
(lm163_covent_survey.json and DSM probes): the streets at 20-22 m OD; the portico's top at 28; the fronts' parapets at 37-38; the
auditorium's roof up to 43; the fly tower at 47-48 with plant to 52; the Drury Lane block at 30-33; the Russell Street colonnade's
top at 27, standing out over the pavement (here kept inside the OSM outline). The storey heights, the pier and column pitch and the
window sizes are from the list entry and the look-only Wikimedia Commons photographs "Theatre Royal Drury Lane, Catherine Street -
geograph.org.uk - 5368887.jpg" and "Theatre Royal Drury Lane - geograph.org.uk - 1708555.jpg". The Augustus Harris memorial fountain on the corner stands outside the outline and is left out. No lettering, no company or show names.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _covent_kit import (box, feat, guard, hip, lathe, plinth, rect, rect_ring, ringband, run, spots, strips, to_uv, turn,   # noqa: E402
                         window)
from urban import KitMesh   # noqa: E402

NAME = "theatre-royal-drury-lane"
FINISH = {"dl-stucco": "e4dac4", "dl-band": "cfc3ab", "dl-brick": "a8735a", "dl-slate": "5d6269", "dl-lead": "8f969b",
          "dl-iron": "ddd5c4", "dl-shadow": "4a4540", "dl-door": "5a3b2c"}
STUCCO, BAND, BRICK, SLATE, LEAD, IRON, SHADOW, DOOR = FINISH
TH = 0.0
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 20.0
G = 21.0
X0, X1, Y0, Y1 = -33.3, 36.1, -21.0, 19.6      # the main block: Drury Lane end of the fly tower to Catherine Street, Russell Street to
FRONT = [-13.6, -5.3, 0.0, 5.3, 13.6]           # the Catherine Street windows (1:3:1)                                   Vinegar Yard


def ionic(m, x, y, z0, z1, r=.2):
    lathe(m, x, y, [(z0, r * 1.5), (z0 + .35, r * 1.5), (z0 + .4, r), (z1 - .45, r * .9), (z1 - .4, r * 1.2)], IRON, 8)
    box(m, x - r * 1.9, x + r * 1.9, y - r * 1.3, y + r * 1.3, z1 - .4, z1, IRON)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G, BAND)                        # the base meets the lowest ground
    main = rect_ring(X0, X1, Y0, Y1)
    box(m, X0, X1, Y0, Y1, G - .05, 37.6, STUCCO)
    ringband(m, main, .12, 26.2, 26.6, BAND)                                                 # the first-floor band
    ringband(m, main, .22, 35.8, 36.45, BAND)                                                # the deep entablature
    ringband(m, main, .42, 36.45, 37.15, STUCCO)                                             # its cornice
    ringband(m, main, .05, 37.15, 38.5, STUCCO)                                              # the parapet
    # ---- Catherine Street: the portico, the doorways, the windows, the giant pilasters ----
    for y in FRONT:
        outer = abs(y) > 10
        window(m, (X1, y), E, 2.2 if outer else 2.4, G + .03, 25.6, "round", STUCCO, fw=.3, proud=.08, depth=.5,
               pane=SHADOW if outer else DOOR, n=5, sill=False, foot=.02)
        window(m, (X1, y), E, 1.9, 28.6, 33.4, "square", STUCCO, fw=.3, proud=.12, depth=.2, lights=2)
        feat(m, (X1, y), E, rect(-1.45, 1.45, 33.55, 33.9), -.05, .3, BAND)                  # the window's cornice
    for y in (-18.6, -17.6, -10.3, -9.3, 9.3, 10.3, 17.6, 18.6):
        feat(m, (X1, y), E, rect(-.4, .4, 26.6, 35.8), -.05, .2, STUCCO)
    for y in (-8.45, -7.05, -2.85, -1.35, .85, 2.35, 6.55, 7.95):                            # the portico's coupled piers
        box(m, 39.9, 40.8, y - .4, y + .4, G, 26.6, STUCCO)
    box(m, 36.05, 40.9, -8.95, 8.45, 26.6, 27.4, STUCCO)                                      # its entablature
    box(m, 36.05, 41.0, -9.0, 8.5, 27.4, 27.75, BAND)                                         # the anthemion band
    box(m, 36.05, 41.05, -9.05, 8.55, 27.75, 28.2, STUCCO)                                    # the cornice
    # ---- Russell Street: the cast-iron colonnade, brick behind it, stucco and windows above ----
    box(m, X0 + .3, X1 - .3, Y0 - .02, Y0 + .3, G - .06, 26.15, BRICK)
    strips(m, (X0 + .3, Y0 - .02), (X1 - .3, Y0 - .02), 4.6, 2.0, G + .4, 25.4, 2.0, pane=SHADOW)
    strips(m, (X0, Y0), (X1, Y0), 3.45, 1.3, 27.6, 35.2, 2.2)
    box(m, X0 + .2, X1 - .2, Y0 - .1, Y0 + .5, 30.6, 31.3, BAND)                                # the second-floor band
    box(m, X0 + .6, X1 - .4, -22.7, Y0 - .1, 26.0, 26.9, IRON)                                # the colonnade's entablature
    box(m, X0 + .5, X1 - .3, -22.78, Y0 - .1, 26.9, 27.3, IRON)
    for o in spots((X0 + .6, -22.3), (X1 - .4, -22.3), 4.6, 1.2):
        for d in (-.42, .42):
            ionic(m, o[0] + d, -22.3, G, 26.0)
    # ---- the auditorium's roof, the fly tower, the lower blocks ----
    hip(m, -15.0, 34.0, -19.5, 18.5, 38.5, 42.6, LEAD)
    box(m, -33.0, -15.5, -15.0, 10.5, 38.4, 48.3, STUCCO)
    ringband(m, rect_ring(-33.0, -15.5, -15.0, 10.5), .3, 47.6, 48.4, BAND)
    box(m, -30.0, -25.0, -4.5, 2.5, 48.35, 51.6, BAND)                                       # plant on the fly tower
    hip(m, -33.3, -15.4, Y0 + .2, Y1 - .2, 38.5, 40.2, SLATE)
    box(m, -39.6, X0 + .1, -19.9, 19.4, G - .08, 32.4, STUCCO)                               # the Drury Lane block
    ringband(m, rect_ring(-39.6, X0 + .1, -19.9, 19.4), .25, 31.8, 32.5, BAND)
    strips(m, (-39.6, 19.4), (-39.6, -19.9), 3.4, 1.2, 23.0, 31.0, 1.8)
    box(m, -39.7, -38.0, -19.6, 19.1, 26.6, 27.3, BAND)
    box(m, -0.4, 35.9, Y1 - .1, 23.4, G - .07, 32.6, STUCCO)                                  # the Vinegar Yard ranges
    ringband(m, rect_ring(-0.4, 35.9, Y1 - .1, 23.4), .2, 32.0, 32.7, BAND)
    strips(m, (35.9, 23.4), (-0.4, 23.4), 3.4, 1.2, 23.0, 31.4, 1.8)
    box(m, -0.1, 35.6, 22.0, 23.5, 26.65, 27.35, BAND)
    box(m, -19.8, -7.7, Y1 - .1, 24.4, G - .09, 30.2, STUCCO)
    ringband(m, rect_ring(-19.8, -7.7, Y1 - .1, 24.4), .2, 29.6, 30.3, BAND)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
