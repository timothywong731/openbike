"""The Athenaeum, 107 Pall Mall at Waterloo Place (Decimus Burton, 1827-30, attic storey 1899-1900; Historic England 1225842,
grade I; OSM way 38446815).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/stjames_the_athenaeum.py

Burton's Greek Revival club house in cream stucco: two tall storeys over a basement, the ground floor plain, a balcony course under
the tall first-floor windows with their cornice hoods, and over them the frieze band that runs round the fronts (a copy of the
Parthenon frieze: here a stylised rhythm of raised figures on a darker ground) under a deep cornice, with the later attic storey
set back above it. On Waterloo Place the Greek Doric porch, two pairs of columns carrying an entablature, bridges the basement area
to the door, and the gilded statue of Athena stands on top of it.

Built in the club's axis frame (u along Pall Mall, 31 degrees north of east; v across it, +v facing Pall Mall, +u facing Waterloo
Place; z metres OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: the pavements 8.4 (Pall Mall) to 9.9 m OD
(Waterloo Place), the basement areas down to 6.0; the cornice 27-28; the attic 30.5-31.5; chimney stacks on the west to 34. The
DSM puts the Waterloo Place wall 3.5 m inside the OSM outline, behind the basement area that the porch crosses (19-20 m OD over
it, the statue's top). Bay counts, window sizes, the frieze's rhythm and the statue are stylised, after look-only Wikimedia Commons
photographs. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stjames_kit import (box, column, disc, door, feat, lathe, plinth, prism, rect, run, spots, to_uv, turn,   # noqa: E402
                          window, windows)
from urban import KitMesh   # noqa: E402

NAME = "the-athenaeum"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"at-stucco": "e6d6b8", "at-trim": "efe3cb", "at-shade": "d2c3a6", "at-frieze": "c9b99a", "at-gilt": "d9a52a",
          "at-roof": "8a7f81"}
STUCCO, TRIM, SHADE, FRIEZE, GILT, ROOF = FINISH
TH = math.radians(31.0)
Z0 = 8.3
U0, U1, V0, V1 = -14.5, 10.8, -16.4, 16.0           # the walls (the west notch below); U1 is the Waterloo Place wall
BODY = [(U0, V0), (U1, V0), (U1, V1), (-14.6, V1), (-14.6, 4.1), (-12.2, 4.1), (-12.2, -4.8), (U0, -4.8)]
CORNICE = 27.6
N, S, E = math.pi / 2, -math.pi / 2, 0.0
FRONTS = [((U0, V0), (U1, V0), S), ((U1, V0), (U1, V1), E), ((U1, V1), (-14.6, V1), N)]   # garden, Waterloo Place, Pall Mall


def course(m, z0, z1, proud, k, color):
    """A course along the three street fronts, z0 to z1, proud of the walls: round the two east corners each side runs to 2 cm
    short of its neighbour's face, and the sides' heights and depths step by a centimetre so no faces share a plane."""
    for i, (p0, p1, ang) in enumerate(FRONTS):
        L = math.dist(p0, p1)
        o = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        a0 = -L / 2 - (proud - .02 if i > 0 else .03 + .005 * k)          # the west ends run 3 cm past the party wall
        a1 = L / 2 + (proud - .02 if i < 2 else .03 + .005 * k)
        j = i % 2
        feat(m, o, ang, rect(a0, a1, z0 + .01 * j, z1 + .01 * j + .004 * k), -.3 - .01 * k, proud + .01 * j, color)


def statue(m, x, y, z):
    """Athena, gilded and stylised: a robed figure with her helmet's crest, a spear in her right hand and a shield at her side."""
    lathe(m, x, y, [(z, .5), (z + .25, .5), (z + .25, .44), (z + 1.3, .36), (z + 1.95, .27), (z + 2.1, .2)], GILT, 8, True)
    lathe(m, x, y, [(z + 2.08, .12), (z + 2.2, .16), (z + 2.42, .15), (z + 2.55, .08)], GILT, 8, True)     # the head and helmet
    box(m, x - .03, x + .03, y - .2, y + .22, z + 2.35, z + 2.75, GILT, True)                               # its crest
    box(m, x - .05, x + .05, y - .62, y - .52, z - .02, z + 3.3, GILT, True)                                # the spear
    box(m, x - .09, x + .23, y - .64, y - .5, z + 1.6, z + 1.72, GILT, True)                                # the arm on it
    disc(m, (x, y + .3), math.pi / 2, z + 1.1, .42, -.02, .1, GILT, 10, True)                               # the shield


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    prism(m, BODY, Z0 - .05, CORNICE - 1.9, STUCCO)
    # the basement plinth, the balcony course, the architrave, the frieze and the cornice
    course(m, Z0 - .02, 10.0, .1, 0, SHADE)
    course(m, 16.0, 16.4, .42, 1, TRIM)
    course(m, 23.0, 23.6, .08, 2, TRIM)
    course(m, 23.55, 25.75, .04, 3, FRIEZE)
    course(m, 25.7, 26.2, .3, 4, TRIM)
    course(m, 26.15, 27.2, .78, 5, TRIM)
    course(m, 27.15, CORNICE, .66, 6, SHADE)
    box(m, -14.52, U1 - .1, V0 + .1, V1 - .1, 25.6, CORNICE - .05, STUCCO)       # the wall up behind the cornice
    # the frieze's figures, a stylised procession
    for p0, p1, ang in FRONTS:
        for o in spots(p0, p1, .75, .5):
            feat(m, o, ang, rect(-.18, .18, 23.85, 25.45), -.02, .12, TRIM)
    # the attic storey, set back, its cornice and a low roof; chimney stacks on the party wall
    box(m, -14.3, U1 - 1.2, V0 + 3.6, V1 - .8, CORNICE - .1, 30.9, STUCCO)
    box(m, -14.35, U1 - 1.0, V0 + 3.4, V1 - .6, 30.9, 31.4, TRIM)
    box(m, -13.6, U1 - 2.2, V0 + 4.6, V1 - 1.8, 31.3, 31.9, ROOF)
    for v in (-10.0, -2.0, 8.0):
        box(m, -14.2, -12.6, v - .8, v + .8, 31.2, 33.6, STUCCO)
        box(m, -14.3, -12.5, v - .9, v + .9, 33.5, 33.9, TRIM)
    windows(m, (U1 - 1.2, V1 - .8), (-14.3, V1 - .8), 3.5, [(28.4, 30.0, 1.1)], TRIM, margin=1.8)
    windows(m, (U1 - 1.2, V0 + 3.6), (U1 - 1.2, V1 - .8), 3.5, [(28.4, 30.0, 1.1)], TRIM, margin=1.8)
    # the fronts' windows: plain on the ground floor, tall with cornice hoods over the balcony course on the first
    for p0, p1, ang in FRONTS:
        porch_front = ang == E
        for i, o in enumerate(spots(p0, p1, 3.6, 2.2)):
            if porch_front and abs(o[1]) < 3.0:
                continue
            window(m, o, ang, 1.5, 11.4, 14.6, "square", TRIM, fw=.18, proud=.1, depth=.14)
            window(m, o, ang, 1.7, 17.2, 21.8, "square", TRIM, fw=.22, proud=.12, depth=.14, sill=False)
            feat(m, o, ang, rect(-1.25, 1.25, 22.06, 22.4), -.05, .36, TRIM)                  # the hood
            for a in (-1.05, 1.05):
                feat(m, o, ang, rect(a - .12, a + .12, 21.4, 22.08), -.06, .3, TRIM)           # its consoles
    # the Waterloo Place porch over the basement area, and Athena on it
    uc = 13.0
    box(m, U1 - .1, 13.85, -3.4, 3.4, 6.6, 9.75, SHADE)                          # its floor and steps, bridging the area
    for v in (-2.55, -1.45, 1.45, 2.55):
        column(m, uc, v, 9.73, 15.3, .36, TRIM, along_u=False, ionic=False)
    box(m, U1 - .1, 13.7, -3.1, 3.1, 15.28, 16.0, TRIM)                          # the architrave
    box(m, U1 - .1, 13.75, -3.15, 3.15, 15.98, 16.7, SHADE)                      # the triglyph frieze
    box(m, U1 - .1, 13.85, -3.3, 3.3, 16.68, 17.1, TRIM)                         # the cornice
    box(m, uc - .55, uc + .55, -.55, .55, 17.08, 17.9, TRIM)                     # the statue's pedestal
    statue(m, uc, 0.0, 17.88)
    door(m, (U1, 0.0), E, 2.2, 9.8, 14.6, "square", TRIM)
    window(m, (U1, 0.0), E, 1.7, 17.2, 21.8, "square", TRIM, fw=.22, proud=.12, depth=.14, sill=False)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
