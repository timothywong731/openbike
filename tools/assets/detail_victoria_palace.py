"""The Victoria Palace Theatre, Victoria Street (Frank Matcham, 1911; Grade II*, NHLE 1238140), on its OSM footprint.

The white faience front of three bays (a broader, slightly projecting centre) faces Victoria Street on the footprint's south
edge: rusticated stair bays with keyed oculi, paired square-headed windows and oval third-floor windows between niched
Ionic columns; a centre niche through the first and second floors with a balcony, tripartite windows and an oval in the
tympanum; an open third-floor loggia under a pediment; modillion cornice, parapet figures and urns; and the octagonal Ionic
cupola carrying the gilded Pavlova. The ground storey is set back under the 1927 canopy, so the canopy stays inside the
footprint and above 2.3 m. East of it the single-storey triple-arched entrance with its balustraded parapet; the red-brick
Allington Street return of nine bays; the fly tower and auditorium roof at the LiDAR's heights. See
content/landmarks/SOURCES.md.
"""
import math

from city_landmarks import lathe, prism, rod, slab_y
from civic import column, edges, opening, wall
from district_landmarks import dome, pediment
from _lettering import inscription
from urban import COLORS, linear

ART = {"faience": "efe6d6", "gilt": "d9a52a", "lead-dome": "b0aeb7"}   # art bible: Portland-white faience, gilt, lead
D = 1.8          # the ground storey's set-back under the canopy
FRONT = 16.04    # the three-bay faience front; the rest of the edge is the 1911 east entrance


def window(m, x, y, z, w, h, arch=0, trim="faience", reveal=.24):
    """A stone surround with its glass recessed in the reveal, on the glazing material."""
    opening(m, x, y, z, w, h, "glass", arch, trim, reveal)
    m.finishes[-1] = ("glass", True)


def oval(m, x, y, z, rx, rz, glass=True, trim="faience", reveal=.22, n=14):
    def ring(d, depth):
        a, b = rx - d, rz - d
        return [(x + a * math.cos(i * math.tau / n - math.pi / 2), y - depth, z + b * math.sin(i * math.tau / n - math.pi / 2))
                for i in range(n)]
    m.profile([ring(0, -.09), ring(0, reveal), ring(min(.14, rx * .2), .055)], [trim] * (2 * n + 1) + ["glass" if glass else trim])
    if glass:
        m.finishes[-1] = ("glass", True)


def figure(m, x, y, z, s, color):
    """A robed standing figure, s its height."""
    lathe(m, x, y, [(z, .17 * s), (z + .5 * s, .14 * s), (z + .78 * s, .12 * s), (z + .86 * s, .06 * s)], color, 8)
    lathe(m, x, y, [(z + .84 * s, .03 * s), (z + .88 * s, .065 * s), (z + .97 * s, .06 * s), (z + s, .02 * s)], color, 8)


def pavlova(m, x, y, z, s=1.25):
    """The gilded dancer en pointe, arms raised, one leg lifted behind."""
    g = "gilt"
    lathe(m, x, y, [(z - .1, .22), (z + .05, .26), (z + .2, .12), (z + .3, .05)], g, 8)          # orb plinth
    rod(m, (x, y, z + .25), (x, y, z + .9 * s), .05 * s, g, 6)
    rod(m, (x, y, z + .82 * s), (x, y + .62 * s, z + 1.05 * s), .045 * s, g, 6)
    lathe(m, x, y, [(z + .8 * s, .05 * s), (z + .86 * s, .42 * s), (z + .93 * s, .46 * s), (z + .99 * s, .11 * s)], g, 10)
    lathe(m, x, y, [(z + .95 * s, .11 * s), (z + 1.2 * s, .13 * s), (z + 1.42 * s, .15 * s), (z + 1.52 * s, .06 * s)], g, 8)
    lathe(m, x, y, [(z + 1.5 * s, .045 * s), (z + 1.56 * s, .09 * s), (z + 1.7 * s, .085 * s), (z + 1.76 * s, .03 * s)], g, 8)
    for k in (-1, 1):
        rod(m, (x + k * .1 * s, y, z + 1.4 * s), (x + k * .38 * s, y - .05, z + 1.92 * s), .035 * s, g, 6)


def victoria_palace(m, p):
    m.verts.clear(), m.faces.clear(), m.finishes.clear()   # the plain massing goes: this one is set back under the canopy
    for key, value in ART.items():
        COLORS.setdefault(key, tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4)))
    g, t, ring = p["ground"], p["eaves"], p["outline"]
    P0, P1, A, B, P4, P5 = ring
    mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    w = math.dist(A, B)
    c, s = (B[0] - A[0]) / w, (B[1] - A[1]) / w

    def loc(q):
        u, v = q[0] - mid[0], q[1] - mid[1]
        return (u * c + v * s, -u * s + v * c)

    def on(q, r, y):
        """The point of edge q-r (local) at local depth y."""
        f = (y - q[1]) / (r[1] - q[1])
        return (q[0] + f * (r[0] - q[0]), y)

    x0, xe = -w / 2, -w / 2 + FRONT
    cx, deep = (x0 + xe) / 2, 9
    a1, b4 = loc(P1), loc(P4)

    def e1(y):
        return on((x0, 0), a1, y)

    with wall(m, A, B):
        # Massing: the tall block behind the set-back ground storey, the low east entrance, the faience front over the canopy.
        prism(m, [loc(P0), a1, e1(D), (xe + .1, D), (xe + .1, deep), on((w / 2, 0), b4, deep), b4, loc(P5)], g - 1.8, t, p["wall"])
        prism(m, [(xe, 0), (w / 2, 0), on((w / 2, 0), b4, deep), (xe, deep)], g - 1.75, g + 5, "faience")
        prism(m, [(x0, 0), (xe, 0), (xe, D), e1(D)], g + 4.2, t + 1.2, "faience")
        prism(m, [(x0, 0), (xe - .2, 0), (xe - .2, D), e1(D)], g - 1.8, g + .15, "flint")          # entrance steps
        # Ground storey: piers to the front, the polished hardwood doors and keyed oculi on the set-back wall.
        prism(m, [(x0 + .01, 0), (x0 + .8, 0), (x0 + .8, D), (e1(D)[0] + .01, D)], g + .15, g + 4.2, "faience")
        for x in (cx - 3.72, cx + 3.72, xe - .4):
            m.box(x, D / 2 + .225, g - 1.7, .7, D - .35, 5.95, "faience")   # behind the fascia
        for k in (-1, 0, 1):
            window(m, cx + k * 1.6, D, g + .15, 1.3, 2.55, trim="umber", reveal=.18)
        for x in (cx - 5.88, cx + 5.88):
            oval(m, x, D, g + 1.75, .6, .6)
            m.box(x, D - .2, g + 2.2, .26, .4, .32, "faience")
        # The 1927 canopy: a coloured-glass fascia with the name, bulbs under its soffit, all within the footprint.
        m.box(cx, D / 2 + .1, g + 3.05, FRONT - 1.8, D - .1, .25, "bronze")
        m.box(cx, .2, g + 3, FRONT - 1.7, .3, 1.35, "wine")
        m.box(cx, .2, g + 2.9, FRONT - 1.66, .34, .16, "gilt")
        inscription(m, "VICTORIA PALACE", 9, .05, g + 3.68, "white", x=cx, font="sans")
        for j in range(26):
            m.box(x0 + 1.1 + j * (FRONT - 2.2) / 25, 1, g + 2.97, .16, .16, .1, "light")
        # The front: quoins, rusticated stair bays with paired windows, ovals between niched Ionic columns at the third floor.
        for x in (x0 + .32, xe - .32):
            m.box(x, -.05, g + 4.25, .6, .2, t - g - 4.85, "faience")
        for bx in (cx - 5.88, cx + 5.88):
            for k in range(4):
                m.box(bx, -.03, g + 4.3 + k * .6, 3.9, .12, .52, "faience")
            for k in (-1, 1):
                window(m, bx + k * .62, -.09, g + 4.55, .95, 1.6)
                window(m, bx + k * .62, 0, g + 7.05, .95, 2.2)
                window(m, bx + k * .62, 0, g + 9.95, .95, 1.85)
                column(m, bx + k * 1.45, -.3, g + 12.4, 3.2, .16)
            m.box(bx, -.15, g + 6.75, 3.6, .38, .16, "faience")
            m.box(bx, -.15, g + 9.65, 3.6, .38, .16, "faience")
            m.box(bx, -.25, g + 12.25, 3.9, .6, .18, "faience")
            m.box(bx, -.25, g + 15.57, 3.9, .6, .2, "faience")
            oval(m, bx, 0, g + 14, .7, .95)
            m.box(bx, -.16, g + 14.82, .3, .32, .42, "faience")                                      # cherub keystone
        # The centre: piers round the niche (balcony, tripartite windows, a bust, the tympanum's oval) and the open loggia.
        for k in (-1, 1):
            m.box(cx + k * 2.81, -.17, g + 4.25, 1.82, .56, t - g - 4.85, "faience")
            m.box(cx + k * 2.81, -.5, g + 12.75, .55, .12, 2.55, "white")                            # pilasters
            oval(m, cx + k * 2.81, -.56, g + 14.2, .32, .45, glass=False, trim="white", reveal=.12)     # cartouches
            spandrel = [(cx + k * 1.9, g + 10.3)] + [(cx + k * 1.9 * math.cos(i * math.pi / 16), g + 10.3 + 1.9 * math.sin(i * math.pi / 16))
                                                    for i in range(1, 8)] + [(cx + k * .02, g + 12.2), (cx + k * 1.9, g + 12.2)]
            slab_y(m, spandrel, -.4, .05, "faience")
            column(m, cx + k * 1.45, -.3, g + 12.7, 2.65, .16)
            window(m, cx + k * 1.3, 0, g + 6.95, .8, 2.3)
        m.box(cx, -.16, g + 4.27, 3.84, .54, 2.48, "faience")
        window(m, cx, -.43, g + 4.9, 1.1, 1.4)
        m.box(cx, -.42, g + 6.55, 3.87, .84, .25, "faience")                                        # balcony
        m.box(cx, -.78, g + 7.75, 3.8, .08, .07, "iron")
        for j in range(15):
            m.box(cx - 1.82 + j * .26, -.78, g + 6.79, .04, .04, .98, "iron")
        window(m, cx, 0, g + 6.85, 1.15, 2.75, trim="umber")                                        # French doors
        m.box(cx, -.2, g + 9.6, .7, .4, .25, "faience")
        figure(m, cx, -.2, g + 9.83, .75, "white")                                                  # the bust with a key
        oval(m, cx, 0, g + 11.3, .55, .65)
        m.box(cx, -.16, g + 12.2, 3.84, .54, .55, "faience")
        window(m, cx, 0, g + 12.95, 2.3, 2.1)
        m.box(cx, -.16, g + 15.3, 3.84, .54, t - g - 15.91, "faience")
        inscription(m, "VICTORIA PALACE", 6.6, -.45, g + 16.05, "red", x=cx, font="roman")
        # Modillion cornice, parapet, pediment, corner figures and urns.
        m.box(cx, -.3, t - .62, FRONT + .25, .9, .42, "faience")
        m.box(cx, -.35, t - .22, FRONT + .5, 1.1, .24, "white")
        for j in range(28):
            m.box(x0 + .25 + j * (FRONT - .5) / 27, -.62, t - .4, .14, .5, .19, "faience")
        m.box(cx, .55, t + 1.15, FRONT - .1, 1.3, .18, "white")
        pediment(m, cx, -.3, t + .02, 7.8, 1.9, "faience")
        for x in (x0 + .9, xe - .9):
            m.box(x, .55, t + 1.3, .95, .95, .5, "faience")
            figure(m, x, .55, t + 1.8, 2.3, "white")
            lathe(m, x + (1.25 if x < cx else -1.25), .55, [(t + 1.3, .2), (t + 1.5, .2), (t + 1.6, .12), (t + 1.95, .3), (t + 2.2, .26),
                                                         (t + 2.3, .1), (t + 2.5, .05)], "white", 8)
        # The octagonal Ionic cupola over the centre, its lead dome and the gilded Pavlova.
        cy = D + 3.2
        lathe(m, cx, cy, [(t - .2, 2.3), (t + 1.3, 2.3), (t + 1.45, 2.4)], "faience", 8)
        lathe(m, cx, cy, [(t + 1.4, 1.5), (t + 4.45, 1.5)], "iron", 8)
        for i in range(8):
            a = (i + .5) * math.tau / 8
            column(m, cx + 1.95 * math.cos(a), cy + 1.95 * math.sin(a), t + 1.4, 3.0, .14)
        lathe(m, cx, cy, [(t + 4.35, 2.2), (t + 4.75, 2.25), (t + 4.8, 2.4), (t + 5.05, 2.4)], "faience", 8)
        dome(m, cx, cy, t + 5.05, 2.1, 2.5, "lead-dome", 8)
        lathe(m, cx, cy, [(t + 7.35, .45), (t + 8.05, .45), (t + 8.15, .55), (t + 8.3, .3)], "faience", 8)
        pavlova(m, cx, cy, t + 8.35)
        # The 1911 east entrance: three arches, cornice and the balustraded parapet with the name.
        ex = (xe + w / 2) / 2
        for k in (-1, 0, 1):
            window(m, ex + k * 2.45, 0, g + .1, 1.9, 3.4, arch=6, reveal=.3)
        m.box(ex, .1, g + 4.3, w / 2 - xe + .1, .5, .4, "faience")
        m.box(ex, .35, g + 4.95, w / 2 - xe - .3, .5, .16, "faience")
        m.box(ex, .35, g + 5.85, w / 2 - xe - .3, .55, .14, "faience")
        for j in range(17):
            x = xe + .3 + j * (w / 2 - xe - .6) / 16
            if abs(x - ex) > 1.7:
                lathe(m, x, .35, [(g + 5.1, .09), (g + 5.3, .13), (g + 5.65, .07), (g + 5.86, .1)], "faience", 6)
        m.box(ex, .35, g + 5.11, 3.3, .5, .74, "faience")
        inscription(m, "VICTORIA PALACE", 3.1, .1, g + 5.48, "red", x=ex, font="sans")

    # The Allington Street return: nine bays, rusticated ground floor, red brick above, coupled Ionic columns in the centre.
    for i, (a, b) in edges(ring):
        if i not in (5, 0, 1):
            continue
        with wall(m, a, b) as span:
            if i == 5:
                m.box(0, -.06, g + 4.2, span - .8, .14, t - g - 5, "brick")
                m.box(0, -.1, g - 1.7, span - .8, .2, 5.9, "faience")
                n = 9
                for j in range(n):
                    x = (j + .5 - n / 2) * (span - 1.6) / n
                    for z, h in ((g + 4.7, 1.9), (g + 8.3, 1.9), (g + 11.7, 1.7), (g + 14.5, 1.5)):
                        for k in (-1, 1):
                            window(m, x + k * .45, -.13, z, .72, h)
                    if j in (3, 4, 5, 6):
                        xc = x - (span - 1.6) / n / 2
                        for k in (-1, 1):
                            column(m, xc + k * .4, -.42, g + 4.2, 11.4, .24)
                    if j in (0, 8):
                        window(m, x, -.22, g + .1, 2.6, 3.2, arch=6, trim="faience")
                    elif j == 4:
                        window(m, x, -.22, g + .1, 1.8, 3, arch=6, trim="faience")
                with_cornice(m, span, t, 0)
            else:
                for j in range(4 if i == 1 else 3):
                    x = (j + .5 - 2) * 3.2 if i == 1 else (j - 1) * 3.4
                    for z in ((g + 4.9, g + 8.3, g + 11.7) if i == 1 else (g + 1, g + 4.9, g + 8.3, g + 11.7)):
                        window(m, x, 0, z, 1.1, 2)
                with_cornice(m, span, t, .06 if i == 1 else .03)

    # The fly tower and the auditorium roof, to the LiDAR (30.3 m and 24 m OD).
    prism(m, [(-13.3, 11), (14, 11.5), (14.5, 24), (-11.5, 26)], t - .2, 30.3, "brick")
    prism(m, [(-12.5, -8.3), (-5.3, -9.4), (-5, -12.5), (7, -12.5), (7, 9.5), (-12.5, 9.5)], t - .2, t + 1.2, "faience")
    slab_y(m, [(-12.3, t + 1.1), (6.8, t + 1.1), (-2.75, t + 2.6)], -8, 9.3, "slate")


def with_cornice(m, span, t, dz):
    m.box(0, -.18, t - .6 + dz, span - .2, .6, .45, "faience")
    m.box(0, -.25, t - .18 + dz, span - .1, .8, .22, "white")
