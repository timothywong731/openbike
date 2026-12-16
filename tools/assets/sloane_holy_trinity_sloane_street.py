"""Holy Trinity, Sloane Street (John Dando Sedding, 1888-90; Historic England 1265767, Grade I): the Arts and Crafts Gothic church on
the east side of Sloane Street, by Sloane Square.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/sloane_holy_trinity_sloane_street.py

From the list entry: red brick with stone panels and banding, in a late Gothic style, with an eight-light west window of flowing
tracery and corner turrets. The look-only Wikimedia Commons photographs "Holy Trinity Sloane Street Church Exterior - Diliff.jpg",
"Holy Trinity church, Sloane Street, London.jpg" and "Holy Trinity Sloane Street from Sedding Street, September 2024.jpg" give the
front: the great window between two tall turrets striped in brick and stone, their open octagonal stages under small domed lanterns;
a crenellated parapet over the window with a pinnacle; crenellated aisle fronts either side with a smaller turret at each outer
corner; pointed stone doorways in a red-brick ground storey; a tall nave of stock brick banded in red behind, with a big pointed east
window.

Survey (lm162_sloane_survey.json "holy-trinity-sloane-street", OSM way 223451081, run with --route chelsea-bridge-knightsbridge: +y
faces Sloane Street, +x is north). The front is the outline's run at y 24.1-24.6; its two 1.5 m bumps (x 1.1 to 4.8 and -12.0 to
-8.3) are the big turrets. The EA LiDAR DSM over the 5.8 m OD survey ground gives the nave (x -12 to +2) walls about 20 m and its
ridge 22 m high, a wide north aisle (x +2 to +12) and a narrow south aisle (x -14 to -12) at 11-13 m, and the turrets' tops at
34.15 m OD (the DSM top). Sloane Street's pavement is at 6.1 m OD; the DTM falls to 4.1 m OD inside the footprint, so the walls start
there. Window and door sizes are scaled from the photographs; the tracery is reduced to its mullions, transom and two main bars.
Below 2.3 m everything stands inside the outline; above it the bands and dressings stand at most 0.2 m proud.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sloane_kit import lancet, main, row, section_slab

NAME = "holy-trinity-sloane-street"
G = 6.1                                   # Sloane Street's pavement, m OD
BR, BK, ST, SL, GL = "c-red-brick", "c-stock", "c-portland", "c-slate", "c-glass"
N0, N1 = -12.0, 1.9                       # the nave's south and north walls, x
FRONT, BACK = 24.2, -25.3                 # its west front and east wall, y
TURRETS = (-10.15, 2.95)                  # the big turrets' centres, x (on the outline's bumps), at y TY
TY = 24.15
AISLE_FRONT = 24.35                       # the aisle fronts' plane, y


def front_frame(m, y):
    """civic.wall's frame for a plane facing +y (Sloane Street) at y: local x = -global x, local -y = global +y."""
    from civic import wall
    return wall(m, (40, y), (-40, y))


def battlements(m, x0, x1, z, y=-.05, depth=.5, pitch=1.3):
    """A crenellated parapet's merlons, 0.75 m high, from x0 to x1 standing on z (edge frame)."""
    n = max(1, round((x1 - x0) / pitch))
    w = (x1 - x0) / n
    for k in range(n):
        m.box(x0 + w * (k + .5), y, z, w * .55, depth, .75, ST)


def turret(m, x, y, r, z0, z1, top, stripes):
    """A turret: an octagonal red-brick shaft (circumradius r) from z0 to z1 banded in stone at `stripes`, an open stone stage with a
    dark opening in each face, a lantern and a lead dome with a finial to `top`."""
    from city_landmarks import lathe, obox
    lathe(m, x, y, [(z0, r), (z1, r)], BR, 8)
    for z in stripes:
        lathe(m, x, y, [(z, r + .05), (z + .4, r + .05)], ST, 8)
    h = top - z1
    lathe(m, x, y, [(z1 - .05, r + .12), (z1 + .35, r + .12), (z1 + .35, r * .92)], ST, 8)   # the string under the stage
    lathe(m, x, y, [(z1 + .3, r * .92), (z1 + h * .42, r * .92)], ST, 8)                    # the open stage
    d = r * .92 * math.cos(math.pi / 8)                                                     # its faces' distance from the axis
    for k in range(8):
        a = k * math.tau / 8
        n = len(m.finishes)
        obox(m, x + (d + .01) * math.cos(a), y + (d + .01) * math.sin(a), r * .2, .05, z1 + h * .09, z1 + h * .36, a + math.pi / 2, GL)
        m.finishes[n:] = [(GL, True)] * (len(m.finishes) - n)
    lathe(m, x, y, [(z1 + h * .42, r * 1.02), (z1 + h * .48, r * 1.02), (z1 + h * .48, r * .7), (z1 + h * .72, r * .7),
                    (z1 + h * .72, r * .8), (z1 + h * .78, r * .8)], ST, 8)                 # cornice, lantern, its cap
    lathe(m, x, y, [(z1 + h * .78, r * .72), (z1 + h * .86, r * .62), (z1 + h * .93, r * .36), (z1 + h * .96, r * .1),
                    (z1 + h * .96, .07), (top, .05)], "c-lead", 8)                         # the dome and finial


def build(m, p):
    from civic import wall
    from city_landmarks import box, lathe
    base = p["ground_min"] - .3
    # ---- masses ----
    box(m, N0, N1, BACK, FRONT - .3, base, G + 19.7, BK)                                       # the nave
    section_slab(m, [(N0 - .25, G + 19.6), (N1 + .25, G + 19.6), ((N0 + N1) / 2, G + 22.2)], BACK - .2, FRONT - .45, SL)
    section_slab(m, [(N0, G + 19.55), (N1, G + 19.55), ((N0 + N1) / 2, G + 22.45)], BACK - .1, BACK + .5, BK)   # the east gable
    box(m, N0 - .2, N1 + .2, BACK - .15, FRONT - .25, G + 19.45, G + 19.75, ST)               # eaves course
    box(m, N1 - .3, 12.1, -22.5, 21.0, base - .02, G + 10.6, BK)                                     # the wide north aisle
    section_slab(m, [(N1 - .4, G + 10.5), (12.3, G + 10.5), (12.3, G + 10.75), (N1 - .4, G + 13.3)], -22.7, 20.8, SL)
    box(m, 12.0, 14.5, -22.5, 21.0, base - .04, G + 5.0, BK)                                         # the low range along the north side
    box(m, -14.0, N0 + .3, -25.2, 20.6, base - .06, G + 11.6, BK)                                    # the narrow south aisle
    # the street fronts in red brick, inside the outline
    box(m, N1 - .35, 14.35, 20.9, AISLE_FRONT, base - .08, G + 11.4, BR)                             # north aisle front
    box(m, -18.45, N0 + .35, 20.75, AISLE_FRONT, base - .1, G + 11.4, BR)                           # south aisle front
    box(m, N0 - .1, N1 + .1, FRONT - .45, FRONT, base - .12, G + 21.2, BR)                           # the nave's west front
    # ---- the turrets ----
    for x in TURRETS:
        turret(m, x, TY, 1.95, base - .14, G + 21.3, p["top"], [G + .4 + 1.25 * k for k in range(16)])
    for x, y in ((13.25, 23.1), (-17.3, 23.2)):
        turret(m, x, y, 1.05, base - .16, G + 11.9, G + 15.6, [G + .4 + 1.25 * k for k in range(9)])
    # ---- the west front ----
    with front_frame(m, FRONT):
        c = -(TURRETS[0] + TURRETS[1]) / 2
        lancet(m, c, G + 10.2, 7.4, 9.9, reveal=.2, n=6)                                       # the great west window
        for k in range(1, 8):                                                                  # its eight lights
            m.box(c - 3.3 + k * 6.6 / 8, -.07, G + 10.35, .13, .16, 6.0, ST)
        m.box(c, -.06, G + 13.4, 6.9, .2, .15, ST)                                            # transom
        for dx in (-1.65, 1.65):                                                               # the tracery's two main bars
            m.box(c + dx, -.07, G + 16.3, .11, .14, 2.4, ST)
        m.box(c, -.08, G + 9.6, 8.2, .3, .6, ST)                                              # sill course
        lancet(m, c, G + .15, 3.6, 6.6, reveal=.2, n=5)                                       # the west door
        m.finishes[-1] = ("c-door", False)
        for z in (G + 7.3, G + 8.6):
            m.box(c, -.06, z, 9.0, .2, .45, ST)                                               # bands over the door
        m.box(c, .18, G + 20.8, 9.0, .56, .5, ST)                                              # the parapet's coping
        battlements(m, c - 4.3, c + 4.3, G + 21.3, y=.18)
        lathe(m, c, .2, [(G + 21.25, .5), (G + 22.4, .45), (G + 22.4, .3), (G + 25.2, .04)], ST, 6)   # the central pinnacle
    # ---- the aisle fronts: a door each, blind stone panels over it, battlements ----
    with front_frame(m, AISLE_FRONT):
        for gx0, gx1 in ((4.8, 12.2), (-16.3, -12.0)):
            a, b = -gx1, -gx0
            mid = (a + b) / 2
            lancet(m, mid, G + .15, 2.6, 5.1, reveal=.18, n=5)
            m.finishes[-1] = ("c-door", False)
            for x in row(b - a, 1.6, .6):
                m.box(mid + x, -.04, G + 6.4, .22, .12, 4.3, ST)
            m.box(mid, -.06, G + 6.0, b - a, .18, .4, ST)
            m.box(mid, -.06, G + 10.75, b - a, .2, .75, ST)                                     # coping under the battlements
            battlements(m, a + .2, b - .2, G + 11.5, y=.1)
    # ---- the nave's sides: clerestory windows over the aisles; the east end ----
    for a, b, sill in (((N1, BACK), (N1, FRONT - 3), G + 14.2), ((N0, FRONT - 3), (N0, BACK), G + 13.0)):
        with wall(m, a, b) as L:
            for x in row(L, 6.0, 2.0):
                lancet(m, x, sill, 2.2, G + 18.9 - sill, reveal=.15)
    with wall(m, (N0, BACK), (N1, BACK)) as L:
        lancet(m, 0, G + 8.5, 8.0, 10.6, reveal=.2, n=6)                                       # the east window
        for k in range(1, 8):
            m.box(-3.5 + k * 7.0 / 8, -.07, G + 8.65, .13, .16, 6.1, ST)
        for z in (G + 5.0, G + 7.5):
            m.box(0, -.04, z, L - .1, .1, .35, BR)                                             # red bands in the stock brick
    with wall(m, (12.1, -22.5), (12.1, 21.0)) as L:                                            # the north aisle's windows
        for x in row(L, 4.5, 1.5):
            lancet(m, x, G + 5.8, 1.8, 4.0, reveal=.12)


if __name__ == "__main__":
    main(NAME, build)
