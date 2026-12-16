"""Custom House, Lower Thames Street (David Laing, 1813-17; the centre rebuilt by Robert Smirke, 1825-28; Historic England 1359193,
grade I; OSM way 1924304).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityeast_custom_house.py

The long Portland stone river front between London Bridge and the Tower: a rusticated ground storey of round-arched windows, two
storeys of plain sashes over it and a balustraded parapet along the wings; at the centre Smirke's portico of six giant Ionic columns
standing on a projecting rusticated podium, with a deep loggia behind them, and over the centre block an attic storey with the
clock and a low hipped roof; near each end a pavilion breaking forward, its upper storeys framed by four engaged Ionic columns round
a pedimented centre bay. The Lower Thames Street front and the ends are plainer: the same stone, the same window rows, no columns.

Built in the building's frame: u along the river front (9.5 degrees clockwise of the survey's x, +u downstream), v across (+v north
towards Lower Thames Street), z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR
(lm163_cityeast_survey.json and DSM/DTM probes in this frame): the river walk 5 m OD (3.5 at the low south-east corner), Lower Thames
Street 6-7; the wings' parapet and roofs 26-27 m OD, the centre block 28-30, the portico's entablature 23-25 over a podium 6 m out
from the front, the end pavilions' 1.5-2 m projections and their centre bays from the outline. The storey heights, window rows,
column counts and the attic's clock are stylised after the look-only Wikimedia Commons photograph "Custom House City of London.jpg"
(Dhowes9, CC BY-SA 3.0). The open lightwells inside the wings are roofed over. No royal arms and no lettering.

Lane rule: below 2.3 m over the river walk every part stands inside the OSM outline (the walls 0.3 m in from it); the cornices and
the pavilions' column bases reach at most 0.35 m past the walls, all above 12 m OD.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import column, door, guard, plinth, run, turn, window   # noqa: E402
from _chelsea_kit import hip, offset   # noqa: E402
from city_landmarks import box, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "custom-house"
FINISH = {"ch-stone": "d3c6af", "ch-dress": "ddd1ba", "ch-rustic": "c9bca4", "ch-shadow": "7d7468", "ch-roof": "8a8b80",
          "ch-gilt": "d9a52a", "ch-dial": "2c2b29"}
STONE, DRESS, RUSTIC, SHADOW, ROOF, GILT, DIAL = FINISH
TH = math.radians(-9.5)
STREET = 3.5                     # the lowest ground (the river walk's south-east corner)
BASE = 3.2                       # ground_min less 0.3
S, N, E, W = -math.pi / 2, math.pi / 2, 0.0, math.pi
# the body's plan, 0.3 m inside the outline: the long wings, the centre block's north front set back 2 m
BODY = [(-73.8, -14.4), (74.2, -14.4), (74.2, 16.9), (28.8, 16.9), (28.8, 14.9), (-29.3, 14.9), (-29.3, 16.9), (-73.8, 16.9)]
TOP = 23.3                       # the walls' top, under the cornice
PITCH = 3.8
# the pavilions: (u0, u1, centre-bay u0, u1, its front v, the front v)
PAVILIONS = [(-60.5, -41.6, -53.1, -49.1, -18.0, -16.1), (42.7, 60.9, 49.1, 53.6, -18.2, -16.1)]
PORTICO = (-11.6, 11.6, -20.2)   # the podium's u span and front v
# storeys: (z0, z1) of the window openings
GROUND_S, GROUND_N, FIRST, SECOND, ATTIC = (6.2, 9.4), (7.4, 10.4), (13.2, 16.6), (17.8, 20.6), (24.3, 26.5)


def row(a, b, pitch=PITCH, margin=.6):
    n = max(0, int((b - a - 2 * margin) // pitch))
    return [(a + b) / 2 + (k - (n - 1) / 2) * pitch for k in range(n)]


def body(m):
    plinth(m, BODY, BASE, TOP, STONE)
    for k in range(12):                                              # the rusticated ground storey's courses
        z = 5.55 + k * .56
        plinth(m, offset(BODY, -.05), z, z + .48, RUSTIC)
    plinth(m, offset(BODY, -.12), 12.25, 12.6, DRESS)                # the string course over it
    plinth(m, offset(BODY, -.35), 22.6, 23.4, DRESS)                 # the cornice
    plinth(m, offset(BODY, -.05), 23.39, 23.65, DRESS)               # the balustrade: plinth, shadowed balusters, rail
    plinth(m, offset(BODY, .3), 23.6, 24.45, SHADOW)
    plinth(m, offset(BODY, -.06), 24.4, 24.7, DRESS)
    for u0, u1 in ((-73.3, -29.6), (29.1, 73.7)):                    # the wings' low hipped roofs
        r = [(u0, -13.9), (u1, -13.9), (u1, 16.4), (u0, 16.4)]
        hip(m, r, 24.65, 26.6, 4.5, ROOF)


def balusters(m):
    """Dies over the window piers and balusters between them, along the river front's wings."""
    for a, b in ((-73.8, -29.3), (28.8, 74.2)):
        for k, u in enumerate(row(a, b, .6, .3)):
            w = .5 if k % 6 == 0 else .16
            box(m, u - w / 2, u + w / 2, -14.47, -14.2, 23.62, 24.43, DRESS)
    for a, b, v in ((-73.8, -29.3, 16.9), (28.8, 74.2, 16.9), (-29.3, 28.8, 14.9)):   # elsewhere dies only
        for u in row(a, b, 2 * PITCH, 0):
            box(m, u - .25, u + .25, v - .27, v + .07, 23.62, 24.43, DRESS)
    for v in row(-14.4, 16.9, 2 * PITCH, 0):
        box(m, -73.87, -73.53, v - .25, v + .25, 23.62, 24.43, DRESS)
        box(m, 73.93, 74.27, v - .25, v + .25, 23.62, 24.43, DRESS)


def fronts(m):
    """The window rows: the river front's wings (arched below), the north and end fronts (square throughout)."""
    def storeys(o, ang, ground, arched):
        kind = "round" if arched else "square"
        window(m, (o[0] + .05 * math.cos(ang), o[1] + .05 * math.sin(ang)), ang, 1.5, *ground, kind, DRESS, fw=.18, proud=.1,
               depth=.15, sill=False, n=3)
        window(m, o, ang, 1.5, *FIRST, "square", DRESS, fw=.18, proud=.12, depth=.12, sill=arched)   # sills on the river front
        window(m, o, ang, 1.4, *SECOND, "square", DRESS, fw=.15, proud=.1, depth=.12, sill=False)
    south = [(-73.8, -60.5), (-41.6, PORTICO[0]), (PORTICO[1], 42.7), (60.9, 74.2)]
    for a, b in south:
        for u in row(a, b):
            storeys((u, -14.4), S, GROUND_S, True)
    for a, b, v in ((-73.8, -29.3, 16.9), (-29.3, 28.8, 14.9), (28.8, 74.2, 16.9)):
        for u in row(a, b):
            storeys((u, v), N, GROUND_N, False)
    for u, ang in ((-73.8, W), (74.2, E)):
        for v in row(-14.4, 16.9):
            storeys((u, v), ang, GROUND_N, False)


def attic(m):
    """The centre block's attic storey, its cornice, the clock and the low hipped roof."""
    r = [(-29.0, -14.3), (28.5, -14.3), (28.5, 14.8), (-29.0, 14.8)]
    plinth(m, r, TOP, 27.9, STONE)
    plinth(m, offset(r, -.25), 27.5, 27.95, DRESS)

    hip(m, offset(r, .2), 27.93, 30.2, 5.5, ROOF)
    for a, b, v, ang in ((-29.0, -2.2, -14.3, S), (2.2, 28.5, -14.3, S), (-29.0, 28.5, 14.8, N)):
        for u in row(a, b):
            window(m, (u, v), ang, 1.3, *ATTIC, "square", DRESS, fw=.14, proud=.08, depth=.1, sill=False)
    m.beam((0, -14.25, 25.75), (0, -14.47, 25.75), 1.05, GILT, 16)      # the clock: a gilt ring round a dark dial
    m.beam((0, -14.46, 25.75), (0, -14.53, 25.75), .88, DIAL, 16)
    box(m, -2.0, 2.0, -14.5, -14.25, 26.95, 27.6, DRESS)               # the blocking over it


def portico(m):
    """Smirke's centre: the rusticated podium with its arched porch, six giant Ionic columns, the entablature and blocking course,
    and the loggia's windows behind the columns."""
    u0, u1, vf = PORTICO
    box(m, u0, u1, vf, -14.2, BASE, 12.4, RUSTIC)
    for z in (6.2, 8.2, 10.2):
        box(m, u0 - .04, u1 + .04, vf - .04, -14.3, z, z + .08, SHADOW)       # the podium's rustication joints
    box(m, -6.3, 6.6, -22.6, vf + .1, BASE, 10.8, RUSTIC)                      # the porch
    box(m, -6.42, 6.72, -22.72, vf + .05, 10.75, 11.25, DRESS)
    for u in (-3.9, .15, 4.2):
        door(m, (u, -22.6), S, 2.2, 5.0, 9.6, "round", DRESS)
    for u in (-8.95, 9.1):
        window(m, (u, vf), S, 1.5, *GROUND_S, "round", DRESS, fw=.18, proud=.1, depth=.15, sill=False, n=3)
    box(m, u0 - .05, u1 + .05, vf - .05, -14.3, 12.35, 12.6, DRESS)             # the podium's cornice
    xs = [-10.6 + 4.24 * k for k in range(6)]
    for u in xs:
        column(m, u, -19.35, 12.58, 21.82, .55, STONE, sides=10)
    for a, b in zip(xs, xs[1:]):                                               # the loggia's windows between the columns
        u = (a + b) / 2
        window(m, (u, -14.4), S, 1.5, *FIRST, "square", DRESS, fw=.18, proud=.12, depth=.12)
        window(m, (u, -14.4), S, 1.4, *SECOND, "square", DRESS, fw=.15, proud=.1, depth=.12, sill=False)
    box(m, u0, u1, vf, -14.35, 21.8, 22.9, DRESS)                              # the architrave and frieze
    box(m, u0 - .3, u1 + .3, vf - .3, -14.32, 22.88, 23.5, DRESS)              # the cornice
    box(m, u0 - .1, u1 + .1, vf - .1, -14.34, 23.48, 24.45, STONE)             # the blocking course


def pavilions(m):
    for p0, p1, c0, c1, vc, vf in PAVILIONS:
        box(m, p0, p1, vf, -14.2, BASE, 12.4, RUSTIC)                          # the rusticated ground storey
        box(m, p0 - .05, p1 + .05, vf - .05, -14.3, 12.35, 12.6, DRESS)
        box(m, p0, p1, -15.3, -14.2, 12.55, 22.7, STONE)                        # the upper storeys, behind the columns
        box(m, c0, c1, vc, -15.9, BASE, 22.7, STONE)                             # the centre bay
        box(m, p0 - .35, p1 + .35, vf - .35, -14.3, 22.65, 23.45, DRESS)
        box(m, c0 - .25, c1 + .25, vc - .3, -15.95, 22.55, 23.5, DRESS)
        uc = (c0 + c1) / 2
        slab_y(m, [(c0 - .2, 23.48), (c1 + .2, 23.48), (uc, 24.75)], vc - .25, -15.5, STONE)   # the centre bay's pediment
        door(m, (uc, vc), S, 2.0, 5.0, 9.4, "round", DRESS)
        window(m, (uc, vc), S, 1.5, *FIRST, "square", DRESS, fw=.18, proud=.12, depth=.12)
        window(m, (uc, vc), S, 1.4, *SECOND, "square", DRESS, fw=.15, proud=.1, depth=.12, sill=False)
        for a, b in ((p0, c0), (c1, p1)):
            cols = (a + .9, b - .7) if a == p0 else (a + .7, b - .9)
            for u in cols:
                column(m, u, -15.75, 12.58, 22.67, .42, STONE, sides=10)
            u = (a + b) / 2
            window(m, (u, vf), S, 1.5, *GROUND_S, "round", DRESS, fw=.18, proud=.1, depth=.15, sill=False, n=3)
            window(m, (u, -15.3), S, 1.5, *FIRST, "square", DRESS, fw=.18, proud=.12, depth=.12)
            window(m, (u, -15.3), S, 1.4, *SECOND, "square", DRESS, fw=.15, proud=.1, depth=.12, sill=False)


def build(p):
    m = KitMesh()
    body(m)
    balusters(m)
    fronts(m)
    attic(m)
    portico(m)
    pavilions(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
