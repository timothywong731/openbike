"""Guildhall, Guildhall Yard (the great hall of 1411-30; the south front by George Dance the Younger, 1788-89; Historic England 1064675,
Grade I), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_guildhall.py

The plan is the OSM outline (way 539317283, lm162_city_survey.json): the great hall's rectangle, 49 m east to west and 20 m deep, and the
porch standing 7 m out of its south front into Guildhall Yard. Built square to its walls (14 degrees round from the survey frame: +u
runs west, +v south). The heights are the EA LiDAR DSM over it, above the ground at 14.7 m OD: the hall's walls about 18 m, its roof's
ridge 26-27 m running east-west; the porch 15 m with its pinnacles to 19-21 m, the front's pinnacles about 21 m. The list entry gives the
composition: the medieval hall with tall traceried windows between buttresses, and Dance's "Gothick-Hindoo" south front, its three-bay
porch under pinnacled buttresses with the pointed entrance arch and a great traceried window over it, the wings either side in two
tiers of pointed windows between pinnacled buttresses, a battlemented parapet. Window sizes, bay rhythm and pinnacle forms are stylised
from look-only Commons photographs. No arms or lettering. Everything stands inside the outline: the porch's buttresses finish at the
outline's south edge.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import pinnacle, run, turn_mesh, window

NAME = "guildhall"
FINISH = {"gh-stone": "dccfb6", "gh-dress": "c9bca3", "gh-rag": "b9ae99", "gh-roof": "857e86", "gh-shadow": "4c4741",
          "lm-pane": "3b4a55"}
INSCRIPTIONS = {}
THETA = 14.0

HU0, HU1, HV0, HV1 = -24.9, 24.0, -11.0, 5.0     # the hall
PU0, PU1, PV1 = -5.0, 11.7, 14.4                   # the porch, its front face (buttresses to 15.0)
WALL, RIDGE, PORCH = 18.0, 26.8, 15.0


def build(p):
    from city_landmarks import along_edges, box, slab_x
    from urban import KitMesh
    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .3
    S, D, R = "gh-stone", "gh-dress", "gh-rag"

    # the great hall: its walls, a plinth, the parapet, the pitched roof between stone gables
    box(m, HU0, HU1, HV0, HV1, base, g + WALL, R)
    box(m, HU0 - .12, HU1 + .12, HV0 - .12, HV1 + .12, base - .03, g + .9, D)
    box(m, HU0 - .1, HU1 + .1, HV0 - .1, HV1 + .1, g + WALL - .02, g + WALL + .5, D)
    along_edges(m, [(HU0, HV0), (HU1, HV0), (HU1, HV1), (HU0, HV1)], 1.6, .4, .32, .08, g + WALL + .48, g + WALL + 1.15, D, margin=.8)
    mid = (HV0 + HV1) / 2
    slab_x(m, [(HV0 + .3, g + WALL + .4), (HV1 - .3, g + WALL + .4), (mid, g + RIDGE)], HU0 + .5, HU1 - .5, "gh-roof")
    for u0, u1 in ((HU0 + .05, HU0 + .75), (HU1 - .75, HU1 - .05)):
        slab_x(m, [(HV0 + .1, g + WALL + .3), (HV1 - .1, g + WALL + .3), (mid, g + RIDGE + .55)], u0, u1, D)
        pinnacle(m, (u0 + u1) / 2, mid, g + RIDGE + .3, .3, 1.0, 1.6, D)
    # the north side: tall windows between buttresses
    bays = 8
    for k in range(bays + 1):
        u = HU0 + .6 + (HU1 - HU0 - 1.2) * k / bays
        box(m, u - .45, u + .45, HV0 - .75, HV0 + .1, base - .05, g + WALL - 1.5, D)
        if k < bays:
            c = u + (HU1 - HU0 - 1.2) / bays / 2
            window(m, "v", HV0, -1, c, 2.4, g + 7.5, g + 15.8, D, lights=3, transoms=1)
    # the east and west ends: a great window each
    for face, out in ((HU0, -1), (HU1, 1)):
        window(m, "u", face, out, mid, 5.0, g + 6.0, g + 16.0, D, lights=5, transoms=2, rise=.55)

    # the south front's wings: two tiers of pointed windows between pinnacled buttresses, a terrace before them
    for w0, w1 in ((HU0, PU0), (PU1, HU1)):
        n = max(1, round((w1 - w0) / 6.0))
        for k in range(n + 1):
            u = w0 + .55 + (w1 - w0 - 1.1) * k / n
            box(m, u - .5, u + .5, HV1 - .1, HV1 + .75, base - .07, g + WALL + 1.0, D)
            pinnacle(m, u, HV1 + .3, g + WALL + .98, .36, 1.2, 2.2, D)
            if k < n:
                c = u + (w1 - w0 - 1.1) / n / 2
                window(m, "v", HV1, 1, c, 2.6, g + 2.6, g + 7.6, D, lights=2, transoms=0)
                window(m, "v", HV1, 1, c, 2.6, g + 9.4, g + 15.6, D, lights=2, transoms=1)
        box(m, w0 + .02, w1 - .02, HV1 - .2, 8.0, base - .09, g + .45, D)

    # Dance's porch: three bays under four pinnacled buttresses, the entrance arch and the great window over it
    box(m, PU0, PU1, HV1 - .3, PV1, base - .11, g + PORCH, S)
    box(m, PU0 - .1, PU1 + .1, HV1 - .2, PV1 + .1, g + PORCH - .02, g + PORCH + .55, D)
    along_edges(m, [(PU0, HV1), (PU1, HV1), (PU1, PV1), (PU0, PV1)], 1.3, .32, .3, .1, g + PORCH + .53, g + PORCH + 1.3, D,
                margin=.9, keep=lambda mid_, n_: n_[1] > -.5)
    xs = [PU0 + .5, PU0 + (PU1 - PU0) * .36, PU0 + (PU1 - PU0) * .64, PU1 - .5]
    for i, u in enumerate(xs):
        box(m, u - .55, u + .55, PV1 - .25, 15.0, base - .13, g + PORCH + 1.6, D)
        pinnacle(m, u, PV1 + .1, g + PORCH + 1.58, .42, 1.4, 2.6 if i in (1, 2) else 2.0, D)
    c = (xs[1] + xs[2]) / 2
    window(m, "v", PV1, 1, c, 3.8, g - .2, g + 6.4, D, lights=1, transoms=0, rise=.62, pane="gh-shadow", sheen=False)   # the entrance
    window(m, "v", PV1, 1, c, 3.6, g + 7.6, g + 13.6, D, lights=4, transoms=2, rise=.6)                                    # the great window
    for c2 in ((xs[0] + xs[1]) / 2, (xs[2] + xs[3]) / 2):
        window(m, "v", PV1, 1, c2, 2.2, g + 2.2, g + 6.4, D, lights=2, transoms=0)
        window(m, "v", PV1, 1, c2, 2.2, g + 8.2, g + 13.0, D, lights=2, transoms=1)
    for face, out in ((PU0, -1), (PU1, 1)):    # the porch's sides
        window(m, "u", face, out, (HV1 + PV1) / 2, 2.4, g + 7.6, g + 13.0, D, lights=2, transoms=1)
    return turn_mesh(m, THETA)


if __name__ == "__main__":
    run(NAME, build, FINISH)
