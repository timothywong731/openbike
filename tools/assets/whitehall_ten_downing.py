"""10 Downing Street: the street front of 1766-75 on Sir George Downing's houses of 1682, rebuilt by Raymond Erith 1960-64.

Historic England list entry 1210759 (Grade I): a large terraced town house of 1682 origin, built as two houses, refronted in the
1760s-70s; brick street front with stone dressings and a slate roof; three storeys, basement and a dormered mansard. The bricks are
painted black, as they have been since the 1960s cleaning showed them yellow. Here: the plain dark brick front with a stone plinth and
string courses, sash windows in a regular rhythm (six over six, white bars, stone sills) recessed in their brick reveals, the attic
storey over a stone band, a stone cornice under a brick parapet with its coping, the slate mansard with dormers, chimney stacks with
pots, and the black door with its fanlight in a white doorcase, the lamp on its iron bracket over it and the area railings either side.

Built on the plot's surveyed outline (districts.json, OSM way 1879842), in civic.wall's frame: x along the edge, -y out to the
pavement, z metres OD. Heights from the EA 1 m DSM over the site: the front parapet about 19.4 m OD, the mansard ridge 23-24 m, the
stacks to about 25-27 m. Nothing below 2.3 m stands more than 0.62 m (the door step) off the outline.
"""
from city_landmarks import lathe
from civic import bars, edges, opening, wall
from urban import COLORS, linear

# Art bible section 2: Portland, slate and lead at the bible's albedo. The brick is the painted black of the Downing Street front, kept
# just bright and red enough (value 0.35, saturation 0.47, hue 16) that the rich materials still read it as brick, not glass or iron.
PALETTE = {"dark-brick": "5a3b30", "portland": "d6c8b0", "portland-lit": "ebddc4", "roof-slate": "897f80", "roof-lead": "b0aeb7",
           "sash": "f4efe4", "door-black": "15151a", "pot": "a8603f", "brass": "d9a52a"}

FRONT, PARTY = 0, (4, 5, 6)   # Downing Street; the party walls with No 11 are blank brick
DOOR = 5                      # the door's bay on the front, counted from the west


def glazed(m, x, y, z, w, h, arch=0, reveal=.18, trim="dark-brick"):
    """A sash recessed in its reveal; the pane is Heritage Window, which the game's glass and lit windows pick out."""
    opening(m, x, y, z, w, h, "glass", arch, trim, reveal)
    m.finishes[-1] = ("glass", True)


def window(m, x, z, w, h, sill=True):
    glazed(m, x, 0, z, w, h)
    bars(m, x, 0, z, w, h, "sash")
    for u in (-w / 3.4, w / 3.4):   # six over six: the outer glazing bars
        m.box(x + u, -.07, z + .09, .05, .07, h - .18, "sash")
    if sill:
        m.box(x, -.1, z - .12, w + .3, .32, .14, "portland")


def door(m, x, g):
    """The black door and fanlight in a white doorcase, the step, letter plate, the '10' and the lamp on its bracket."""
    from _lettering import inscription
    m.box(x, -.32, g - .2, 2.3, .6, .6, "portland")                     # step, top 0.4 m
    opening(m, x, 0, g + .42, 1.2, 2.45, "door-black", 0, "sash", .2)
    glazed(m, x, 0, g + 2.95, 1.2, .68, 6, .2, "sash")                   # semicircular fanlight
    for u in (-.33, 0, .33):
        m.box(x + u, -.07, g + 2.97, .04, .06, .5 - abs(u) * .6, "sash")
    for s in (-1, 1):
        m.box(x + s * .86, -.13, g + .3, .36, .32, 3.35, "sash")        # pilasters
    m.box(x, -.21, g + 3.62, 2.2, .46, .24, "sash")                     # hood
    m.box(x, -.08, g + 1.45, .34, .07, .08, "brass")                    # letter plate
    m.box(x, -.08, g + 2.0, .05, .07, .16, "brass")                     # knocker
    inscription(m, "10", .4, -.07, g + 2.42, "sash", x=x, cap=.17)
    # Lamp: an iron bracket from the wall over the hood to the lantern hung in front of the door.
    z = g + 4.4
    m.beam((x, .05, z), (x, -.7, z), .035, "door-black", 4)
    m.beam((x, .05, g + 4.0), (x, -.5, z), .03, "door-black", 4)
    lathe(m, x, -.7, [(z - .62, .07), (z - .52, .15), (z - .15, .19), (z - .1, .12)], "light", 6)
    lathe(m, x, -.7, [(z - .13, .21), (z - .02, .15), (z + .08, .03)], "door-black", 6)


def railings(m, x0, x1, g):
    """Area railings from the doorcase towards each end, returned to the wall at both ends."""
    y = -.38
    for z, h in ((g + .1, .05), (g + .95, .05)):
        m.box((x0 + x1) / 2, y, z, x1 - x0, .05, h, "door-black")
    for x in (x0, x1):
        m.box(x, y / 2, g + .86, .05, -y + .1, .05, "door-black")
        m.box(x, y, g - .05, .07, .07, 1.25, "door-black")
    n = int((x1 - x0) / .18)
    for k in range(1, n):
        m.box(x0 + k * (x1 - x0) / n, y, g - .05, .025, .025, 1.15, "door-black")


def stack(m, x, y, t, top, n):
    m.box(x, y, t + 1.5, .95, 2.7, top - t - 1.5, "dark-brick")
    m.box(x, y, top - .05, 1.15, 2.9, .2, "portland")
    for k in range(n):
        v = y + (k - (n - 1) / 2) * .78
        lathe(m, x, v, [(top + .1, .17), (top + .55, .13), (top + .62, .16)], "pot", 6)


def ten_downing(m, p):
    for key, value in PALETTE.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    # The plot's massing (district_landmarks.build) is the only mesh so far: brick walls under a lead flat.
    m.finishes = [("dark-brick", False)] * (len(m.finishes) - 1) + [("roof-lead", False)]
    g, t = p["ground"], p["eaves"]
    rows = ((g + 1.05, 2.2), (g + 4.65, 2.55), (g + 7.9, 2.15), (g + 11.35, 1.45))
    for i, (a, b) in edges(p["outline"]):
        with wall(m, a, b) as w:
            if w < 5:
                continue
            dz = .006 * i
            L = w + .1
            m.box(0, -.06, g - .4 + dz, L, .22, .75, "portland")              # plinth
            m.box(0, -.06, g + 3.95 + dz, L, .22, .24, "portland")            # first-floor string course
            m.box(0, -.06, g + 10.85 + dz, L, .22, .22, "portland")           # band under the attic storey
            m.box(0, -.09, t - .9 + dz, L - .02, .26, .3, "portland")               # cornice bed
            m.box(0, -.2, t - .62 + dz, L + .03, .5, .42, "portland-lit")          # cornice
            m.box(0, .18, t - .3 + dz, L - .05, .42, 1.55, "dark-brick")           # parapet
            m.box(0, .18, t + 1.2 + dz, L + .04, .56, .22, "portland-lit")   # coping, about 19.4 m OD
            if w >= 10:   # slate mansard behind the parapet, ridge about 23 m OD
                m.rectangular(0, 5.1, [(t - .3 + dz, w - 1.0, 9.0), (t + 4.9 + dz, w - 6.0, 3.0)], "roof-slate")
            if i in PARTY:
                continue
            n = round((w - 1.6) / 3.05)
            pitch = (w - 1.6) / n
            for k in range(n):
                x = (k - (n - 1) / 2) * pitch
                for j, (z, h) in enumerate(rows):
                    if i == FRONT and k == DOOR and j == 0:
                        door(m, x, g)
                        continue
                    window(m, x, z, 1.2 if j < 3 else 1.1, h, j > 0 or i == FRONT)
                if i in (FRONT, 3) and abs(x) < (w - 6.0) / 2:
                    # Dormer on the mansard's lower slope, its glass behind the parapet's line.
                    m.box(x, 2.35, t + 1.35, 1.5, 2.2, 1.8, "roof-slate")
                    m.box(x, 2.3, t + 3.1, 1.75, 2.5, .18, "roof-lead")
                    glazed(m, x, 1.25, t + 1.55, .9, 1.3, reveal=.12, trim="sash")
            if i == FRONT:
                xd = (DOOR - (n - 1) / 2) * pitch
                railings(m, -w / 2 + .4, xd - 1.25, g)
                railings(m, xd + 1.25, w / 2 - .4, g)
                for x in (-w / 2 + 2.5, -1.0, w / 2 - 4.0):
                    stack(m, x, 5.1, t, t + 6.6, 3)
            if i == 3:
                for x in (-7.0, 6.0):
                    stack(m, x, 5.1, t, t + 6.2, 2)
