"""The Royal Hospital Chelsea (Sir Christopher Wren, 1682-92; Historic England 1226301, Grade I): the main buildings round Figure
Court and the lower ranges of the two side courts.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/chelsea_royal_hospital_chelsea.py

From the list entry and the look-only Wikimedia Commons photographs "Royal Hospital Chelsea south front.JPG" and "London - North
Front - Royal Hospital Chelsea 1681-92 by Sir Christopher Wren - View SSW.jpg": dark red brick with Portland stone dressings and
hipped slate roofs with dormers and tall brick chimneys. Figure Court opens south-east towards the river. Its north-west side,
the Chapel and Great Hall range, has tall round-headed windows over a stone Tuscan colonnade, and in its middle a giant Tuscan
portico with a pediment (an uncarved clock oculus in the tympanum) and a white lantern on the roof: a square base, an open
octagon and a lead cupola with a finial. Three-storey wings with dormers run down both sides of the court and end in stone-faced
pedimented centres; lower two-storey ranges continue along Royal Hospital Road and along the river side of the side courts.

Survey (lm162_chelsea_survey.json "royal-hospital-chelsea", OSM way 10807065; x east, y north): the plan is square to Figure
Court's axis, so the code works in (u, v), u along the Chapel and Hall range (bearing 43 degrees) and v down the court towards the
river, from the middle of the range's court face. Every block is a rectangle in (u, v) inside the outline. Heights from the EA
LiDAR: the court at 6.9 m OD, the main ranges' eaves about 20 m and the flat tops of their roofs 25 m OD, the chimneys 29 m, the
lower ranges about 17 m. The LiDAR shows no lantern, so its height (finial at about 36 m OD) is scaled from the photograph, as
are the storeys and the window rhythm.

The model is the whole complex, 250 m across, with three courts' worth of ranges; it uses more than the usual 15 000-triangle
budget (up to 22 000) because every range of the replaced footprint has to stand, and each needs its windows to read as Wren's.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _chelsea_kit import edges, hip, main, oculus, section_slab, window

NAME = "royal-hospital-chelsea"
G = 6.9                                   # Figure Court, m OD
O, U, V = (-22.2, 19.6), (.683, .730), (.730, -.683)
BR, ST, SL = "c-red-brick-dark", "c-portland", "c-slate"


def uv(u, v):
    return (O[0] + u * U[0] + v * V[0], O[1] + u * U[1] + v * V[1])


def rect(u0, u1, v0, v1):
    """A CCW plan rectangle: its edges face -u, +v, +u, -v in turn."""
    return [uv(u0, v0), uv(u0, v1), uv(u1, v1), uv(u1, v0)]


def block(m, r, base, eaves, ridge, inset, k):
    """A brick range with a stone cornice and a hipped slate roof; k staggers the levels so overlapping blocks never share a plane."""
    from city_landmarks import prism
    from _chelsea_kit import ring_solid
    prism(m, r, base - .02 * k, eaves + .01 * k, BR)
    ring_solid(m, r, eaves - .1 + .013 * k, eaves + .32 + .013 * k, ST, .28)
    hip(m, r, eaves + .3 + .013 * k, ridge + .01 * k, inset, SL)


def face(m, a, b, rows, pitch, lo=0.0, hi=1e9, quoins=True):
    """Windows on one face (civic.wall frame) in rows of (sill, width, height, arch), kept between lo and hi metres from a."""
    from civic import wall
    with wall(m, a, b) as L:
        hi = min(hi, L)
        n = int((hi - lo) / pitch)
        for j in range(n):
            x = lo + (hi - lo - n * pitch) / 2 + (j + .5) * pitch - L / 2
            for z, w, h, arch in rows:
                window(m, x, z, w, h, arch=arch, trim=ST, reveal=.12)
        if quoins:
            if lo == 0:                                                                   # a stone quoin at the face's first corner
                m.box(.38 - L / 2, -.04, G - .2, .7, .2, rows[-1][0] + rows[-1][2] - G + 1.2, ST)


def dormers(m, a, b, eaves, pitch, lo, hi):
    """Dormers on a roof slope over the face a-b, set back 1.1 m from the wall."""
    from civic import wall
    with wall(m, a, b) as L:
        hi = min(hi, L)
        n = int((hi - lo) / pitch)
        for j in range(n):
            x = lo + (hi - lo - n * pitch) / 2 + (j + .5) * pitch - L / 2
            m.box(x, 1.75, eaves + .2, 1.6, 1.3, 2.3, SL)
            window(m, x, eaves + .65, 1.0, 1.4, reveal=.08, trim=ST, y=1.1)


def chimney(m, u, v, z0, z1, along_u=True):
    from city_landmarks import prism
    du, dv = (1.6, .75) if along_u else (.75, 1.6)
    prism(m, rect(u - du, u + du, v - dv, v + dv), z0, z1, BR)
    prism(m, rect(u - du - .15, u + du + .15, v - dv - .15, v + dv + .15), z1 - .05, z1 + .3, BR)


def portico(m):
    """The giant Tuscan portico on the Chapel and Hall range's court face, and its pediment."""
    from city_landmarks import lathe
    from civic import wall
    with wall(m, uv(-6.1, -3.5), uv(7.3, -3.5)) as L:
        m.box(0, -2.2, G - .45, L, 4.4, .78, ST)                                        # podium
        for x in (-5.0, -1.75, 1.75, 5.0):
            lathe(m, x, -3.75, [(G + .3, .62), (G + .55, .55), (G + 11.0, .47), (G + 11.25, .6), (G + 11.5, .66)], ST, 12)
        m.box(0, -2.15, G + 11.45, L, 4.3, 1.3, ST)                                     # entablature
        m.box(0, -2.3, G + 12.7, L + .3, 4.4, .35, ST)
        sec = [(-L / 2 - .15, G + 13.0), (L / 2 + .15, G + 13.0), (0, G + 16.2)]
        section_slab(m, sec, -4.45, 3.0, ST)
        roof = [(-L / 2 - .35, G + 12.98), (L / 2 + .35, G + 12.98), (0, G + 16.45)]
        section_slab(m, [(x, z + .12) for x, z in roof], -4.6, -.2, SL)
        oculus(m, 0, G + 13.45, 1.6, 1.6, trim=ST, y=-4.45)                             # the clock, uncarved
        window(m, 0, G + .35, 2.0, 4.0, arch=6, trim=ST, reveal=.15)                     # the door into the Octagon
        window(m, 0, G + 6.0, 2.2, 4.6, arch=6, trim=ST, reveal=.15)


def lantern(m, u, v):
    """The lantern on the ridge over the portico: a square stone base, an open octagon, a lead cupola, a finial."""
    from city_landmarks import lathe, prism
    from civic import wall
    z0 = G + 17.6
    prism(m, rect(u - 2.4, u + 2.4, v - 2.4, v + 2.4), z0 - 2.0, z0 + 3.2, ST)
    prism(m, rect(u - 2.65, u + 2.65, v - 2.65, v + 2.65), z0 + 3.15, z0 + 3.55, ST)
    for a, b in (((u - 2.4, v + 2.4), (u + 2.4, v + 2.4)), ((u + 2.4, v - 2.4), (u - 2.4, v - 2.4)),
                 ((u - 2.4, v - 2.4), (u - 2.4, v + 2.4)), ((u + 2.4, v + 2.4), (u + 2.4, v - 2.4))):
        with wall(m, uv(*a), uv(*b)):
            window(m, 0, z0 + .3, 1.3, 2.4, arch=6, trim=ST, reveal=.1)
    cx, cy = uv(u, v)
    lathe(m, cx, cy, [(z0 + 3.5, 1.95), (z0 + 6.6, 1.95)], ST, 8)                         # the octagon
    lathe(m, cx, cy, [(z0 + 6.55, 2.2), (z0 + 6.95, 2.2)], ST, 8)
    lathe(m, cx, cy, [(z0 + 6.9, 1.9), (z0 + 7.6, 1.75), (z0 + 8.5, 1.3), (z0 + 9.1, .6), (z0 + 9.3, .4)], "c-lead", 8)
    lathe(m, cx, cy, [(z0 + 9.25, .42), (z0 + 10.0, .42), (z0 + 10.05, .5), (z0 + 10.3, .08), (z0 + 11.4, .04)], "c-lead-dark", 6)
    lathe(m, cx, cy, [(z0 + 10.6, .02), (z0 + 10.75, .26), (z0 + 11.0, .02)], "c-gilt", 6)             # the ball
    for k in range(8):                                                                         # the octagon's open bays
        t = math.pi / 8 + k * math.tau / 8
        a = (cx + 1.97 * math.cos(t - .32), cy + 1.97 * math.sin(t - .32))
        b = (cx + 1.97 * math.cos(t + .32), cy + 1.97 * math.sin(t + .32))
        with wall(m, b, a):
            window(m, 0, z0 + 3.9, .9, 2.4, arch=6, trim=ST, reveal=.06)


def build(m, p):
    from city_landmarks import lathe, prism
    from civic import wall
    base = p["ground_min"] - .3
    big = [(G + 1.0, 1.25, 2.4, 0), (G + 5.0, 1.3, 2.7, 0), (G + 9.2, 1.25, 2.4, 0)]
    low = [(G + .9, 1.2, 2.2, 0), (G + 4.0, 1.2, 2.2, 0)]
    # Figure Court: the Chapel and Hall range and the two wings
    hall, west, east = rect(-36.0, 36.0, -17.5, -3.5), rect(-48.6, -34.8, -20.2, 94.3), rect(35.0, 50.6, -22.8, 93.8)
    block(m, west, base, G + 13.0, G + 18.2, 5.4, 0)
    block(m, east, base, G + 13.0, G + 18.2, 5.4, 1)
    block(m, hall, base, G + 13.05, G + 18.3, 5.7, 2)
    for (u0, u1, v0, v1), k in (((-121.9, -48.4, -19.8, -8.3), 3), ((50.4, 122.8, -21.3, -10.8), 4),
                                ((-120.9, -48.3, 82.6, 94.5), 5), ((50.3, 123.4, 79.8, 90.9), 6)):
        block(m, rect(u0, u1, v0, v1), base, G + 7.0, G + 10.6, 4.0, k)
    # the colonnade along the court face either side of the portico
    for u0, u1 in ((-34.8, -6.2), (7.4, 34.9)):
        prism(m, rect(u0, u1, -3.6, -.15), G + 3.8, G + 4.45, ST)
        prism(m, rect(u0 - .02, u1 + .02, -3.55, .05), G + 4.4, G + 4.75, ST)
        n = int((u1 - u0) / 3.1)
        for j in range(n + 1):
            lathe(m, *uv(u0 + .4 + j * (u1 - u0 - .8) / n, -.65), [(G - .3, .34), (G + 3.85, .3)], ST, 6)
        with wall(m, uv(u0, -3.5), uv(u1, -3.5)) as L:
            for j in range(n):
                x = -L / 2 + (j + .5) * L / n
                window(m, x, G + .3, 1.3, 2.8, arch=6, trim=ST, reveal=.1)
                window(m, x, G + 5.4, 2.1, 6.0, arch=6, trim=ST, reveal=.16)                # the Chapel and Hall windows
                m.box(x, -.05, G + 11.85, 2.3, .14, .9, ST)                                   # the panel over each
    portico(m)
    lantern(m, .6, -10.5)
    # the Hall range's north face, towards Royal Hospital Road
    face(m, uv(34.8, -17.5), uv(-34.8, -17.5), [(G + 1.0, 1.3, 2.6, 0), (G + 5.4, 2.1, 6.0, 6)], 4.4, quoins=False)
    # the wings: court faces, outer faces, ends
    face(m, *rect(-48.6, -34.8, -20.2, 94.3)[2:4], big, 4.2, 0, 94.3)                  # west wing, court face (+u)
    face(m, *rect(35.0, 50.6, -22.8, 93.8)[0:2], big, 4.2, 22.8, 116.6)                 # east wing, court face (-u)
    face(m, *rect(-48.6, -34.8, -20.2, 94.3)[0:2], big, 5.0, 12.2, 102.6)              # west wing, outer face (-u)
    face(m, *rect(35.0, 50.6, -22.8, 93.8)[2:4], big, 5.0, 14.2, 102.4)                 # east wing, outer face (+u)
    for r, top in ((west, G + 13.0), (east, G + 13.0)):
        with wall(m, r[1], r[2]) as L:                                                   # the river end: a stone centre, a pediment
            m.box(0, -.1, G - .4, 6.8, .3, top - G + .35, ST)
            sec = [(-4.2, top + .2), (4.2, top + .2), (0, top + 2.9)]
            section_slab(m, sec, -.3, 2.2, ST)
            for x in (-4.6, 4.6):
                for z, w, h, a in big:
                    window(m, x, z, w, h, arch=a, trim=ST, reveal=.12)
            window(m, 0, G + .1, 1.8, 3.4, arch=6, trim=ST, reveal=.16)
            window(m, 0, G + 5.0, 1.4, 2.8, trim=ST, reveal=.16)
            window(m, 0, G + 9.2, 1.4, 2.4, trim=ST, reveal=.16)
            oculus(m, 0, top + .75, 1.0, 1.0, trim=ST, y=-.3)
        with wall(m, r[3], r[0]) as L:                                                   # the road end
            for x in (-3.6, 0, 3.6):
                for z, w, h, a in big:
                    window(m, x, z, w, h, arch=a, trim=ST, reveal=.12)
    dormers(m, west[0], west[1], G + 13.3, 5.2, 14, 102)
    dormers(m, west[2], west[3], G + 13.3, 5.2, 3, 92)
    dormers(m, east[0], east[1], G + 13.3, 5.2, 25, 114)
    dormers(m, east[2], east[3], G + 13.3, 5.2, 3, 100)
    for v in (8.0, 30.0, 52.0, 74.0):
        chimney(m, -41.7, v, G + 15.5, G + 22.2)
        chimney(m, 42.8, v - 2.0, G + 15.5, G + 22.2)
    # the lower ranges
    for (u0, u1, v0, v1) in ((-121.9, -48.4, -19.8, -8.3), (50.4, 122.8, -21.3, -10.8), (-120.9, -48.3, 82.6, 94.5),
                             (50.3, 123.4, 79.8, 90.9)):
        r = rect(u0, u1, v0, v1)
        west_side = u0 < 0
        face(m, r[1], r[2], low, 5.4, 0 if west_side else 1.5, (u1 - u0) - (1.5 if west_side else 0))
        face(m, r[3], r[0], low, 5.4, 1.5 if west_side else 0, (u1 - u0) - (0 if west_side else 1.5))
        end = (r[0], r[1]) if west_side else (r[2], r[3])
        face(m, *end, low, 3.6, 0, 1e9)
        uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
        for du in (-.25, .25):
            chimney(m, uc + du * (u1 - u0), vc, G + 9.0, G + 12.6)


if __name__ == "__main__":
    main(NAME, build, budget=22000)
