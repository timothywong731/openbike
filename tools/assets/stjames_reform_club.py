"""The Reform Club, 104 Pall Mall (Charles Barry, 1837-41; Historic England 1225841, grade I; OSM way 157534204).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/stjames_reform_club.py

Barry's Italian palazzo in pale stone, after the Palazzo Farnese: a plain ashlar block of three storeys, nine bays to Pall Mall and
nine to the garden, under a deep crowning cornice. The windows are the elevation: aedicules with triangular pediments on the ground
floor and the piano nobile, the piano nobile's with balustraded balconettes, plain architraves on the top floor, string courses
between the storeys, and the central door on Pall Mall. Behind the cornice the ranges ring the glass-roofed Saloon in the middle.

Built in the club's axis frame (u along Pall Mall, 30.8 degrees north of east; v across it, +v facing Pall Mall; z metres OD), then
turned into the survey frame. Heights from the EA 1 m LiDAR: the ground 9.4-10.5 m OD at the fronts, with the basement areas down
to 5.4; the cornice 31.5-32.5; the Saloon's glass roof 24-30; chimneys and roof structures to 34.7. The walls stand 35 cm inside
the OSM outline so the cornice reaches 40 cm past it, high over the pavement. Window sizes, the cornice's profile and the door are
stylised, after look-only Wikimedia Commons photographs. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stjames_kit import GLASS, box, door, feat, plinth, rect, run, spots, to_uv, turn, window   # noqa: E402
from city_landmarks import slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "reform-club"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"rf-stone": "dccfb6", "rf-shade": "c9bca2", "rf-trim": "e6dac3", "rf-roof": "8a7f81"}
STONE, SHADE, TRIM, ROOF = FINISH
TH = math.radians(30.8)
Z0 = 9.4
U0, U1, V0, V1 = -18.45, 18.4, -16.65, 16.65          # the walls, 35 cm inside the outline
TOP = 28.6                                             # the walls' top, under the frieze
N, S, E, W = math.pi / 2, -math.pi / 2, 0.0, math.pi


def fronts():
    """The four walls as (p0, p1) counter-clockwise: garden, east, Pall Mall, west."""
    r = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    return list(zip(r, r[1:] + r[:1]))


def band(m, z0, z1, proud, k, color=SHADE):
    """A course right round the block from z0 to z1, proud of the walls. Each side runs round the corner to 2 cm short of its
    neighbour's face, and the sides' depths and heights step by a centimetre, so no two faces share a plane."""
    for i, (p0, p1) in enumerate(fronts()):
        L = math.dist(p0, p1)
        o, ang = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), math.atan2(-(p1[0] - p0[0]), p1[1] - p0[1])
        j = i % 2
        feat(m, o, ang, rect(-L / 2 - proud + .02, L / 2 + proud - .02, z0 + .01 * j, z1 + .01 * j + .005 * k), -.3 - .01 * k, proud + .01 * j,
             color)


def bay(m, o, ang, storey):
    """One window of a storey: ground (pedimented aedicule), noble (pedimented, with a balconette) or top (architrave)."""
    if storey == "ground":
        w, z0, z1 = 1.5, 11.4, 14.6
    elif storey == "noble":
        w, z0, z1 = 1.7, 18.0, 22.0
    else:
        w, z0, z1 = 1.4, 24.4, 27.0
    window(m, o, ang, w, z0, z1, "square", TRIM, fw=.2, proud=.12, depth=.14, sill=storey != "noble")
    if storey == "top":
        return
    zb = z1 + .32
    feat(m, o, ang, rect(-w / 2 - .4, w / 2 + .4, z1 + .2, zb), -.05, .3, TRIM)                       # the hood's cornice
    feat(m, o, ang, [(-w / 2 - .45, zb - .02), (w / 2 + .45, zb - .02), (0, zb + .62)], -.08, .26, TRIM)   # the pediment
    for a in (-w / 2 - .32, w / 2 + .32):                                                             # the aedicule's pilasters
        feat(m, o, ang, rect(a - .14, a + .14, z0 - .1, z1 + .21), -.06, .18, TRIM)
    if storey == "noble":                                                                             # the balconette
        feat(m, o, ang, rect(-w / 2 - .5, w / 2 + .5, z0 - .9, z0 - .7), -.05, .42, TRIM)
        feat(m, o, ang, rect(-w / 2 - .45, w / 2 + .45, z0 - .7, z0 - .05), -.07, .36, SHADE)
        feat(m, o, ang, rect(-w / 2 - .5, w / 2 + .5, z0 - .05, z0 + .08), -.09, .4, TRIM)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    # the ranges round the Saloon, and its glass roof
    box(m, U0, U1, V0, V1, Z0 - .05, 24.6, STONE)
    for k, (a, b, c, d) in enumerate(((U0, U1, 8.6, V1), (U0, U1, V0, -8.6), (U0, -10.5, -8.62, 8.62), (10.2, U1, -8.62, 8.62))):
        box(m, a + .01 * (k + 1), b - .01 * (k + 1), c, d, 24.6, TOP + .02 * k, STONE)
    slab_x(m, [(-8.7, 24.55), (8.7, 24.55), (0, 28.4)], -10.6, 10.3, GLASS)
    m.finishes[-5:] = [(GLASS, True)] * 5
    # the base course, the string courses, the frieze and the crowning cornice
    band(m, Z0 - .02, 10.4, .12, 0)
    band(m, 16.1, 16.6, .14, 1)
    band(m, 22.9, 23.3, .12, 2)
    band(m, TOP - .1, 29.9, .06, 3, STONE)                      # the frieze
    band(m, 29.8, 30.4, .28, 4)                                  # bed mouldings
    band(m, 30.35, 31.6, .75, 5, TRIM)                           # the corona
    band(m, 31.55, 32.1, .62, 6)                                 # the cymatium
    # the roofs behind the cornice and the chimney stacks
    slab_x(m, [(8.9, 31.6), (V1 - .4, 31.6), (V1 - 2.0, 33.2), (10.5, 33.2)], U0 + .5, U1 - .5, ROOF)
    slab_x(m, [(V0 + .4, 31.6), (-8.9, 31.6), (-10.5, 33.2), (V0 + 2.0, 33.2)], U0 + .55, U1 - .55, ROOF)
    for u, v in ((-14.0, 12.6), (-4.0, 12.6), (4.0, 12.6), (14.0, 12.6), (-14.0, -12.6), (14.0, -12.6)):
        box(m, u - .9, u + .9, v - .45, v + .45, 32.4, 34.5, SHADE)
        box(m, u - 1.0, u + 1.0, v - .55, v + .55, 34.4, 34.7, TRIM)
    # Pall Mall and the garden: nine bays a storey, the door in the middle of Pall Mall
    for (p0, p1), ang in ((fronts()[2], N), (fronts()[0], S)):
        for i, o in enumerate(spots(p0, p1, 3.9, 2.6)):
            for storey in ("ground", "noble", "top"):
                if storey == "ground" and i == 4 and ang == N:
                    door(m, o, ang, 2.0, 10.42, 14.2, "round", TRIM)
                    for a in (-1.6, 1.6):
                        feat(m, o, ang, rect(a - .22, a + .22, Z0 + .05, 15.0), -.05, .3, TRIM)
                    feat(m, o, ang, rect(-2.1, 2.1, 15.0, 15.6), -.05, .45, TRIM)
                    continue
                bay(m, o, ang, storey)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
