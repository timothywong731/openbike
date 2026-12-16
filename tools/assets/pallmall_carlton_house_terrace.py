"""Carlton House Terrace, the western block, 1-9 Carlton House Terrace over The Mall (John Nash, 1827-32; Historic England 1209780,
grade I; OSM way 4266528).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_carlton_house_terrace.py

Nash's long white stucco terrace, its park front raised over The Mall: a Doric base of fluted half-columns with arched windows and
relief panels between them carries a balustraded terrace, and on the terrace a colonnade of giant Corinthian columns rises through
the ground and first floors to a continuous entablature, with a pediment over the middle five bays; above it two attic floors under
the crowning cornice and a parapet; the west end pavilion rises higher, to a double-height attic. The front is 31 windows wide (the
list entry gives Nash's rhythm 5:8:5:8:5). The street front to the north has four storeys over a basement round the wings' recess.

Built in the terrace's axis frame (u along the park front, 31.4 degrees north of east; v across it, +v north; z metres OD), then
turned into the survey frame. Heights from the EA 1 m LiDAR: The Mall's side 5.8-6.5 m OD and the street to the north 11-12; the
colonnade's entablature 25; the main cornice 33-34; the west pavilion 38-39 and its attic 42-43.8. The real terrace walk is about
15 m deep and stands outside the OSM outline, south of it; here the Doric base stands at the outline's south edge with a 2.8 m
terrace behind it, so nothing leaves the footprint. Column and bay counts follow the list entry; the order's proportions, the relief
panels and window sizes are stylised, after the look-only Wikimedia Commons photographs "Carlton House Terrace from The Mall
2025-03-21.jpg" and "London - The Mall - View ENE along Carlton House Terrace 1829 by John Nash.jpg". No lettering.

Budget: 20 000 triangles, not 15 000: the 143 m front carries 61 columns and 31 bays on four tiers, and the order and the bays are
what the terrace is known by; thinning them to fit read as a plain block.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import (balustrade, band, box, cornice, edges, feat, normal, order, pediment, plinth, rect, run, spots,  # noqa: E402
                           to_uv, turn, window, windows)
from urban import KitMesh   # noqa: E402

NAME = "carlton-house-terrace-west"
INSCRIPTIONS = {}
TOPS = {}
BUDGET = 20000
FINISH = {"ct-stucco": "ede5d4", "ct-trim": "f4eee1", "ct-shade": "d8ccb4", "ct-roof": "897f80", "ct-relief": "cfc2a8"}
STUCCO, TRIM, SHADE, ROOF, RELIEF = FINISH
TH = math.radians(31.4)
Z0 = 6.3                          # The Mall's side
TER = 11.0                        # the terrace's floor
US, UE = -67.35, 75.5             # the park front's ends
VS = -14.65                       # the outline's south edge: the Doric base's line
VB = VS + .55                     # the base's wall face (the half-columns stand half out of it)
VH = VS + 2.8                     # the house's park wall, behind the terrace
ENTAB = (23.95, 25.55)
TOP = 33.0
PITCH = (UE - US) / 31
BODY = [(US, VH), (UE, VH), (UE, 17.85), (47.6, 17.85), (47.6, 4.75), (-18.6, 4.75), (-18.6, 19.1), (-26.3, 19.1), (-26.3, 21.5),
        (-31.8, 21.5), (-31.8, 19.6), (-44.9, 19.6), (-44.9, 22.4), (-51.3, 22.4), (-51.3, 20.1), (-67.4, 20.1)]
PAV = -44.0                       # the west end pavilion runs from US to here
S = -math.pi / 2


def bay(k):
    return US + (k + .5) * PITCH


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    # the Doric base: its wall, fluted half-columns at the bays' edges, arched windows and relief panels between, a cornice
    box(m, US + .05, UE - .05, VB, VH + .3, Z0 - .05, TER, STUCCO)
    for k in range(32):
        u = US + k * PITCH + (.6 if k == 0 else -.6 if k == 31 else 0)
        order(m, u, VB - .05, Z0 + .06, TER - .45, .42, TRIM, "doric", sides=6)
    for k in range(31):
        o = (bay(k), VB)
        window(m, o, S, 1.9, 7.6, 10.0, "round", SHADE, fw=.14, proud=.08, depth=.14, sill=False)
        feat(m, o, S, rect(-1.0, 1.0, 6.55, 7.35), -.05, .06, RELIEF)
    band(m, (US + .05, VB), (UE - .05, VB), TER - .5, TER - .1, -.1, .38, TRIM, .1)
    band(m, (US + .05, VB), (UE - .05, VB), TER - .12, TER + .02, -.14, .48, SHADE, .12)
    balustrade(m, (US + .1, VB), (UE - .1, VB), TER, TRIM, 0, pitch=.72, h=.95, back=.04)
    # the house: walls up to the crowning cornice, its parapet and roof
    plinth(m, BODY, Z0 - .02, TOP, STUCCO)
    cornice(m, BODY, TOP, TRIM, SHADE, 0, deep=.5)
    for i, (p0, p1) in enumerate(edges(BODY)):
        band(m, p0, p1, TOP - .02 - .01 * (i % 2), TOP + .85 + .01 * (i % 2), -.45 - .01 * (i % 2), -.05 - .01 * (i % 2), STUCCO, -.08)
    box(m, US + 2.5, 73.0, VH + 2.5, 2.2, TOP - .3, 34.6, ROOF)
    # the colonnade on the terrace: giant Corinthian columns at the bays' edges, its entablature and the pediment over the middle
    for k in range(1, 31):
        order(m, US + k * PITCH, VS + 1.6, TER - .02, ENTAB[0] + .02, .5, TRIM)
    box(m, US + .1, UE - .1, VS + .9, VH + .1, ENTAB[0], ENTAB[1] - .4, TRIM)
    box(m, US + .02, UE - .02, VS + .78, VH + .12, ENTAB[1] - .42, ENTAB[1], SHADE)
    uc, w = bay(15), 5 * PITCH + 1.2
    pediment(m, (uc, VS + .85), S, w, ENTAB[1] - .02, 3.6, -2.0, .05, TRIM)
    pediment(m, (uc, VS + .8), S, w + .5, ENTAB[1] + .1, 3.75, -1.9, .02, SHADE)
    feat(m, (uc, VS + .85), S, [(-w / 2 + 1.2, ENTAB[1] + .2), (w / 2 - 1.2, ENTAB[1] + .2), (0, ENTAB[1] + 2.45)], -.2, .12, RELIEF)
    # the park front's windows: behind the colonnade on the ground and first floors, then the two attic floors
    for k in range(31):
        o = (bay(k), VH)
        window(m, o, S, 1.5, 12.3, 16.2, "square", TRIM, fw=.14, proud=.08, depth=.12, sill=False)
        window(m, o, S, 1.6, 17.6, 22.3, "square", TRIM, fw=.16, proud=.1, depth=.12, sill=False)
        feat(m, o, S, rect(-1.0, 1.0, 17.35, 17.62), -.05, .35, TRIM)                         # the balconette's floor
        if US + 1.0 < o[0] < PAV - 1.0:
            continue                                                                          # the pavilion's own attic
        window(m, o, S, 1.3, 26.6, 28.7, "square", TRIM, fw=.12, proud=.08, depth=.12, sill=False)
        window(m, o, S, 1.2, 29.7, 31.5, "square", TRIM, fw=.12, proud=.08, depth=.12, sill=False)
    # the west end pavilion: a third storey to a higher cornice, then the double-height attic set back over it
    box(m, US + .05, PAV, VH + .02, 20.0, TOP - .5, 38.6, STUCCO)
    cornice(m, [(US + .05, VH + .02), (PAV, VH + .02), (PAV, 20.0), (US + .05, 20.0)], 38.6, TRIM, SHADE, 1, deep=.45)
    box(m, US + 1.0, PAV - 9.0, VH + 1.2, 18.6, 38.4, 43.0, STUCCO)
    cornice(m, [(US + 1.0, VH + 1.2), (PAV - 9.0, VH + 1.2), (PAV - 9.0, 18.6), (US + 1.0, 18.6)], 43.0, TRIM, SHADE, 2, deep=.3)
    box(m, US + 1.6, PAV - 9.6, VH + 1.8, 18.0, 42.9, 43.6, ROOF)
    for k in range(5):
        o = (bay(k), VH)
        for z0, z1 in ((26.6, 28.9), (30.0, 32.0), (34.4, 37.0)):
            window(m, o, S, 1.4, z0, z1, "square", TRIM, fw=.14, proud=.08, depth=.12, sill=False)
        if k < 3:
            window(m, (bay(k), VH + 1.2), S, 1.3, 39.4, 42.0, "square", TRIM, fw=.12, proud=.08, depth=.12, sill=False)
    windows(m, (US + .05, 20.0), (US + .05, VH + .02), 4.4, [(34.4, 37.0, 1.4)], TRIM, margin=2.4)
    windows(m, (US + 1.0, 18.6), (US + 1.0, VH + 1.2), 4.4, [(39.4, 42.0, 1.3)], TRIM, margin=2.4)
    # the street fronts and the ends: four storeys over the area
    rows = [(12.6, 15.6, 1.4), (17.0, 20.8, 1.5), (26.6, 28.7, 1.3)]
    for i, (p0, p1) in enumerate(edges(BODY)):
        if i == 0 or abs(p0[0] - p1[0]) + abs(p0[1] - p1[1]) < 7.0:
            continue
        ang = normal(p0, p1)
        for o in spots(p0, p1, 5.2, 2.4):
            for z0, z1, w in rows:
                window(m, o, ang, w, z0, z1, "square", TRIM, fw=.12, proud=.08, depth=.12, sill=False)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
