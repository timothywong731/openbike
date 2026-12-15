"""The Hammersmith Apollo, former Gaumont Palace, Queen Caroline Street (Robert Cromie, 1932; Grade II*), on its OSM footprint.

The cream faience Art Deco front faces Queen Caroline Street on the footprint's east edge: a tall central tower bay with
vertical fins and long windows, stepped back in three stages; higher inner wings and lower outer wings, banded in faience
with rows of windows. The ground storey of the entrance is set back under a wide canopy, so the canopy stays inside the
footprint and above 2.3 m. Behind it the long brick auditorium fills the rest of the plot. See content/landmarks/SOURCES.md.
"""
from city_landmarks import prism
from civic import wall
from urban import COLORS, linear

ART = {"apollo-faience": "ebddc4", "apollo-band": "d8c6a6"}   # art bible Portland cream, a deeper faience band
D = 2.4      # the entrance set-back under the canopy
DEEP = 10    # depth of the faience front block
CW = 13      # half-width of the centre (tower and inner wings) over the entrance


def window(m, x, y, z, w, h, trim="apollo-faience", reveal=.2):
    """A faience surround with its glass recessed in the reveal, on the glazing material."""
    from civic import opening
    opening(m, x, y, z, w, h, "glass", 0, trim, reveal)
    m.finishes[-1] = ("glass", True)


def build(m, p):
    m.verts.clear(), m.faces.clear(), m.finishes.clear()   # the plain prism goes: the front is stepped and set back
    for key, value in ART.items():
        COLORS.setdefault(key, tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4)))
    F, BAND = "apollo-faience", "apollo-band"
    g, t, ring = p["ground"], p["eaves"], p["outline"]
    A, B = ring[8], ring[0]          # the Queen Caroline Street front
    mx, my = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
    with wall(m, A, B) as w:
        c, s = (B[0] - A[0]) / w, (B[1] - A[1]) / w

        def loc(q):
            u, v = q[0] - mx, q[1] - my
            return (u * c + v * s, -u * s + v * c)

        def on(q, r, y):
            f = (y - q[1]) / (r[1] - q[1])
            return (q[0] + f * (r[0] - q[0]), y)

        a, b = (-w / 2, 0), (w / 2, 0)
        pa, pb = loc(ring[7]), loc(ring[1])

        def ea(y):
            return on(a, pa, y)

        def eb(y):
            return on(b, pb, y)

        h1, h2 = t - 2.5, t + 1
        # The brick auditorium behind the front, on the rest of the outline.
        prism(m, [eb(DEEP)] + [loc(q) for q in ring[1:8]] + [ea(DEEP)], g - 1.8, t, "brick")
        # Outer wings, full height to the ground; the set-back entrance block between them.
        prism(m, [a, (-CW - .05, 0), (-CW - .05, DEEP + .5), ea(DEEP)], g - 1.75, h1, F)
        prism(m, [(CW + .05, 0), b, eb(DEEP), (CW + .05, DEEP + .5)], g - 1.75, h1, F)
        prism(m, [(-CW - .15, D), (CW + .15, D), (CW + .15, DEEP - .3), (-CW - .15, DEEP - .3)], g - 1.7, g + 4.35, F)
        # Inner wings, slightly proud, and the three-stage central tower.
        for k in (-1, 1):
            xs = sorted((k * 4.4, k * (CW + .1)))
            prism(m, [(xs[0], -.06), (xs[1], -.06), (xs[1], DEEP + .2), (xs[0], DEEP + .2)], g + 4.25, h2, F)
        prism(m, [(-4.5, -.15), (4.5, -.15), (4.5, DEEP + .3), (-4.5, DEEP + .3)], g + 4.25, t + 3, F)
        prism(m, [(-3.5, .35), (3.5, .35), (3.5, DEEP), (-3.5, DEEP)], t + 2.9, t + 5, F)
        prism(m, [(-2.2, .85), (2.2, .85), (2.2, DEEP - .4), (-2.2, DEEP - .4)], t + 4.9, t + 7, F)
        # Tower: long windows between vertical fins rising above the first stage.
        for x in (-3, -1, 1, 3):
            m.box(x, -.33, g + 4.6, .3, .45, (t + 3.6 if abs(x) < 2 else t + 3.3) - g - 4.6, F)
        for x in (-2, 0, 2):
            window(m, x, -.15, g + 5.4, 1.1, t - g - 2.6)
        # Inner wings: stacked tall windows and faience bands.
        for k in (-1, 1):
            xc = k * (4.4 + CW + .1) / 2
            for x in (xc - 2.6, xc, xc + 2.6):
                for z in (g + 5.5, g + 9.4, g + 13.3):
                    window(m, x, -.06, z, 1.2, 3)
            for z in (g + 8.85, g + 12.75, h2 - 1.2):
                m.box(xc, -.09, z, CW - 4.6, .14, .3, BAND)
            m.box(xc, -.12, h2 - .35, CW - 4.2, .3, .4, F)                       # coping
        # Outer wings: rows of windows under horizontal banding.
        for k in (-1, 1):
            x0, x1 = CW + 1, w / 2 - 1.2
            xc = k * (x0 + x1) / 2
            n = int((x1 - x0) / 2.6)
            for j in range(n):
                x = k * (x0 + (j + .5) * (x1 - x0) / n)
                for z in (g + 1.2, g + 5.6, g + 8.9, g + 12.2):
                    window(m, x, 0, z, 1.3, 1.9 if z > g + 2 else 2.2)
            for z in (g + 4.45, g + 7.95, g + 11.25, h1 - .9):
                m.box(xc, -.03, z, x1 - x0 + 1.2, .14, .3, BAND)
            m.box(xc, -.06, h1 - .3, x1 - x0 + 1.4, .3, .35, F)                 # coping
        # The entrance: glazed doors on the set-back wall, piers, the wide canopy with its fascia.
        for x in (-11.2, -6.6, -2.6, 0, 2.6, 6.6, 11.2):
            window(m, x, D, g + .15, 1.6, 2.7, trim="umber", reveal=.15)
        for x in (-8.75, -4.45, 4.45, 8.75):
            m.box(x, (D + .15) / 2, g - 1.65, .7, D + .05, 5.95, F)
        m.box(0, D / 2 + .1, g + 3.3, 2 * CW - .6, D - .1, .3, F)
        m.box(0, .25, g + 3.1, 2 * CW - .4, .3, .8, "red")
        m.box(0, .25, g + 3.0, 2 * CW - .36, .34, .12, BAND)
        m.box(0, .25, g + 3.9, 2 * CW - .36, .34, .12, BAND)

    # The long brick side walls: pilaster strips along the two long auditorium edges.
    for i in (1, 3):
        q, r = ring[i], ring[i + 1]
        with wall(m, q, r) as span:
            n = int(span / 5)
            for j in range(1, n):
                m.box(-span / 2 + j * span / n, -.05, g - 1, .6, .2, t - g + .6, "brick")
            m.box(0, -.06, t - 1.2, span - 1, .26, .5, F)
