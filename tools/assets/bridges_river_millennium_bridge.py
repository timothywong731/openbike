"""The Millennium Bridge (2000, Foster and Partners with Arup and Sir Anthony Caro), seen from the City and Bankside on canary-wharf.
A footbridge: no ride crosses it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/bridges_river_millennium_bridge.py   (or build_assets.py bridges_river_millennium_bridge)

References (content/landmarks/SOURCES.md): the Wikipedia article "Millennium Bridge, London" (read): 325 m long, sections of 81 m
(north), 144 m (the main span) and 108 m (south), an aluminium deck 4 m wide, two river piers, eight suspension cables below the
deck's level (a very shallow profile) pulling against the banks. OSM: the deck's way 7225371, the south landing's ramps 7225360 and
7225364 and their ends 3713268 and 7225356; the EA 1 m DSM along the deck (lm164_bridges_river_survey.json: from 7.6 m OD on the
Bankside landing up to 14.2 m by the north pier and 11.3 m where it lands at the north end). The piers' stations (laid from the north
end by the listed spans), the V-shaped arms carrying the cables over the piers, the transverse arms every 8 m and the balustrade are
estimated; the landing's two ramps are drawn as one landing.

Frame: the survey's (bearing 1: +y runs north, from Bankside to the City; +x is downstream). Lane rule: lane_clear (no ridden road
within 60 m).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bridges_deck import KitMesh, rod, sweep
from _bridges_river import SIDES, build, load, pier

NAME = "millennium-bridge"
FINISH = {"mb-alu": "c3c7c9", "mb-steel": "8d9296", "mb-steel-dark": "5e6367", "mb-concrete": "b8b3a8", "mb-deck": "9fa3a3"}
Y0, Y1 = -164.0, 162.0
PIERS = (-63.0, 81.0)               # the north end less 81 m, and 144 m more
ANCHOR = (-150.0, 158.0)            # where the cables come down into the banks
HALF, CABLE_X, LIFT = 2.0, 3.8, 2.3


def millennium():
    m = KitMesh()
    p, raw, ground = load(NAME)
    ys, hs, _ = np.array(p["profile"]).T
    smooth = np.array([np.median(hs[max(0, i - 4):i + 5]) for i in range(len(hs))])   # drops the lamps and the odd spike
    deck = lambda y: float(np.interp(y, ys, smooth))
    river = p["river"]
    st = np.linspace(Y0, Y1, 82)

    # The deck: the aluminium tray, its edge beams and the balustrade's posts and rails; the Bankside landing is wider.
    sweep(m, st, deck, -HALF, HALF, -.4, 0, "mb-deck", -118.0, Y1)
    sweep(m, st, deck, -4.6, 4.6, -.42, -.02, "mb-deck", Y0, -117.0, .05)
    for lo, hi, x in ((-117.5, Y1, HALF), (Y0, -117.0, 4.6)):
        for s in SIDES:
            sweep(m, st, deck, s * (x - .15), s * (x + .05), -.55, .1, "mb-steel", lo, hi, .1)
            sweep(m, st, deck, s * (x - .12), s * (x + .02), 1.0, 1.1, "mb-steel", lo, hi, .2)
            sweep(m, st, deck, s * (x - .1), s * x, .5, .56, "mb-steel", lo, hi, .3)
            for y in np.arange(lo + 1.0, hi - .5, 2.0):
                m.box(s * (x - .05), y, deck(y) + .05, .06, .06, 1.0, "mb-steel")
    m.rectangular(0, Y0 + 1.5, [(ground(Y0) - .3, 9.4, 3.0), (deck(Y0) - .35, 9.4, 3.0)], "mb-concrete")
    m.rectangular(0, Y1 - 1.5, [(ground(Y1) - .5, 6.0, 4.0), (deck(Y1) - .35, 6.0, 4.0)], "mb-concrete")

    # The cables, four a side drawn as one bundle: from the banks, lifted over the piers by the V-shaped arms, sagging to the deck's
    # level in each span.
    supports = [(ANCHOR[0], -.5), (PIERS[0], LIFT), (PIERS[1], LIFT), (ANCHOR[1], -.5)]
    def cable(y):
        for (ya, oa), (yb, ob) in zip(supports, supports[1:]):
            if ya <= y <= yb:
                t = (y - ya) / (yb - ya)
                sag = 2.6 * ((yb - ya) / 144.0) ** 2
                return deck(y) + oa + (ob - oa) * t - 4 * sag * t * (1 - t)
        return deck(y) - .5
    cy = np.linspace(ANCHOR[0], ANCHOR[1], 60)
    for s in SIDES:
        for a, b in zip(cy, cy[1:]):
            rod(m, (s * CABLE_X, a, cable(a)), (s * CABLE_X, b, cable(b)), .2, "mb-steel-dark")
    # The transverse arms every 8 m, from cable to cable under the deck, where the cable is near the deck's level.
    for y in np.arange(ANCHOR[0] + 8, ANCHOR[1] - 4, 8.0):
        z = deck(y)
        if abs(cable(y) - z) < .9 and min(abs(y - q) for q in PIERS) > 6:
            m.box(0, y, z - .75, 2 * CABLE_X, .35, .35, "mb-steel")
    # The piers: a tapering concrete pier in the river, the steel V of arms reaching out to the cables over it.
    for y in PIERS:
        z = deck(y)
        pier(m, y, 1.4, -2.6, 2.6, 1.8, river - 1.0, z - 1.6, "mb-concrete", .35)
        for s in SIDES:
            rod(m, (s * .8, y, z - 1.8), (s * CABLE_X, y, z + LIFT + .1), .28, "mb-steel-dark")
            rod(m, (s * .5, y, z - 1.7), (s * HALF, y, z - .45), .2, "mb-steel")
    return m


if __name__ == "__main__":
    build(NAME, millennium, FINISH)
