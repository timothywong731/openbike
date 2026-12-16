"""The Guards Crimean War Memorial, Waterloo Place (John Bell, unveiled 1861, moved north in 1914; Historic England 1066141, grade
II; OSM way 572758808's outline, a chunk building: the memorial replaces it).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_guards_crimean_war_memorial.py

The list entry: a bronze statuary group on a granite base and plinth, the symbolic figure of Honour on a taller granite pedestal rising
above three Guardsmen grouped in front, on an island in the middle of the road. Wikipedia ("Guards Crimean War Memorial"): bronze, some
of it cast from guns captured at Sevastopol; the female figure of Honour (called Victory after 1914) holding out wreaths; the back
faces the road up to Piccadilly, the back plaque's shield mounted on guns. Here: the stepped granite base on the OSM outline, the
Guardsmen's low plinth in front (south-south-east, down Waterloo Place), the tall pedestal behind with its bronze back panel and two
crossed guns, and Honour on top, arms held out with a laurel wreath in each hand. The Guardsmen wear bearskins and greatcoats, their
rifles grounded; all the figures are stylised faceted forms (controller ruling R5, no image pipeline), proportioned from the list
entry and Wikipedia's description, not from any photograph. No lettering ("CRIMEA" and the plaques are not modelled).

Heights from the EA 1 m LiDAR: the island at 10.4-11.1 m OD (the street falls toward Pall Mall); the DSM's top over the outline
17.58 m OD (its 1 m cells catch the pedestal's top and Honour's body; the highest cell, 18.3 m OD, is 1.5 m west of the OSM way,
which the model follows). Honour's head and wreaths reach 18.9 m OD. Built in the outline's own frame (u along its long axis toward
the front, 152.8 degrees from grid north; v across), then turned into the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, person, plinth, put, run, to_uv, turn   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "guards-crimean-war-memorial"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"gc-granite": "a9a49d", "gc-dark": "8f8a84", "gc-bronze": "59504e"}
GRANITE, DARK, BRONZE = FINISH
STREET = 10.05             # Pall Mall's carriageway beside it (the graph's road height)
TH = math.radians(-62.8)   # u toward the front, bearing 152.8
G = 10.74                  # the island (DTM median)


def guardsman(k):
    """A Guardsman, bareheaded under his bearskin, greatcoat to the knee, his rifle grounded at his right side."""
    t = person(BRONZE, 1.9, robe=False, arms=((.05, -.3, .5), (.08, .2, .55)))
    lathe(t, 0, 0, [(1.68, .12), (1.78, .15), (2.12, .14), (2.28, .08)], BRONZE, 8)      # the bearskin
    t.beam((.06, -.3, .02), (.07, -.31, 1.32), .03, BRONZE, 4)                           # the rifle
    return t


def honour():
    """Honour, robed, standing, her arms held out forward and wide with a laurel wreath hanging from each hand."""
    t = person(BRONZE, 2.0, arms=((.42, -.38, .78), (.42, .38, .78)))
    for s in (-1, 1):                                                                    # the wreaths: rings of six rods
        c = (.84, s * .76, 1.32)
        pts = [(c[0] + .02 * math.cos(a), c[1] + .22 * math.cos(a), c[2] - .22 * math.sin(a))
               for a in (math.tau * i / 6 + .1 for i in range(6))]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            t.beam(a, b, .045, BRONZE, 4)
        t.beam((c[0], c[1], c[2] + .2), (c[0], c[1], c[2] + .27), .04, BRONZE, 4)       # hung from her hand
    return t


def crimean(p):
    m = KitMesh()
    out = to_uv(p["outline"], TH)
    plinth(m, out, p["ground_min"] - .1, G + .2, DARK)                                  # the base course on the OSM outline
    box(m, -1.95, 1.95, -1.45, 1.45, G + .18, G + .5, GRANITE)                           # the step
    box(m, -.05, 1.85, -1.35, 1.35, G + .48, G + 1.35, GRANITE)                          # the Guardsmen's plinth
    box(m, -.1, 1.9, -1.4, 1.4, G + 1.33, G + 1.45, DARK)                                # its capping
    # the pedestal: base mould, the tall die, its cornice and the block Honour stands on
    box(m, -1.85, .25, -1.25, 1.25, G + .46, G + 1.8, DARK)
    box(m, -1.7, .1, -1.1, 1.1, G + 1.78, G + 5.0, GRANITE)
    box(m, -1.82, .22, -1.22, 1.22, G + 4.98, G + 5.3, DARK)
    box(m, -1.45, -.15, -.85, .85, G + 5.28, G + 5.62, GRANITE)
    # the back: the bronze shield panel mounted on two crossed guns, toward Piccadilly
    box(m, -1.76, -1.69, -.6, .6, G + 2.4, G + 4.1, BRONZE)
    for s in (-1, 1):
        m.beam((-1.78, s * .95, G + 1.95), (-1.78, -s * .75, G + 3.9), .1, BRONZE, 8, tip=.08)
    # bronze plaques beside the Guardsmen on the plinth's front
    for s in (-1, 1):
        box(m, 1.85, 1.88, s * .95 - .3, s * .95 + .3, G + .7, G + 1.15, BRONZE)
    for k, v in enumerate((-.9, 0, .9)):
        put(m, guardsman(k), 0, .95 + .1 * (k == 1), v, G + 1.44, 1.2)
    put(m, honour(), 0, -.8, 0, G + 5.6, 1.22)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, crimean, FINISH)
