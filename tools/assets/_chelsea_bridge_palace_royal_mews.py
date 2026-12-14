"""The Royal Mews, Buckingham Palace Road (Historic England list entry 1066364, "The Royal Mews, Buckingham Palace"; OSM osm-78961).

The list entry (summary): stables and coach houses round a quadrangle, 1824-5 (John Nash; the entry names no architect), stucco and brick, two storeys under low
pitched slate roofs behind parapets; stone gateways to all sides flanked by coupled Doric columns carrying an entablature, the south
gate crowned by a clock tower; blind walls to Buckingham Palace Road with channelled rustication and architraved upper windows; the
courtyard has thermal windows and an access balcony to the grooms' rooms. The riding school to the north-east (54 x 15 m, thought
to be Chambers's of 1764: Wikipedia, "Royal Mews") is not in the entry's text.
The survey tags it Grade II; the list entry is quoted as Grade I on britishlistedbuildings.co.uk (listed 5 February 1970): check the
grade on the list before it is printed anywhere.
Look-only open photographs (not traced or measured): Commons "The Royal Mews (geograph 2321013)" (Geograph, CC BY-SA 2.0): the
gate from the pavement, the two banded stone piers at the street with the railings and iron gates, the forecourt, the arch between
coupled columns under an entablature with roundels on the frieze and an attic with blocks over the column pairs, the plain square
clock stage behind it with a clock face, a cornice and a weathervane, the buff stuccoed two-storey ranges either side with tall
stacks; Commons "Royal Mews - geograph.org.uk - 1370783" (CC BY-SA 2.0): the brick ranges and slate roofs from above, the clock
stage over them; Commons "Royal Mews (20607495228)" (Flickr, CC BY-SA 2.0): the riding school's round-headed windows. Street View
consulted for comparison only: the three-storey stock-brick houses with stone ground floors that flank the forecourt.
Heights from chelsea_bridge_palace_survey.json and the EA 1 m LiDAR (DSM over the DTM, read in the ranges' own grid): the ranges'
parapets 9.5-10 m over the ground (the survey's eaves, 15.24 OD) with ridges at 11, the clock stage's top at 23.1 OD (17.3 m) over
the gate, the riding school's ridge at 12.8 and its walls at 8.8, the forecourt houses 11-11.4 and the lower wing 8, the blind
screen along Buckingham Palace Road 3.4, the low sheds to the south-west 3.2. The survey's top (26.37) is one of the plane trees in
the quadrangle (frame (4.9, -18.5)), so TOP is the weathervane. The lowest ground (-1.35 OD, frame (-46, 18)) is the ramp down under
the south-west sheds; every block stands from 0.25 m under it.
Built in a local grid (u along Buckingham Palace Road, v toward it) squared to the outline's long edges, which run at -10.45 degrees
in the survey frame; each block is a rectangle of that grid clipped to the OSM outline, so the outline's own corners stay the walls.
No royal arms, crest, cipher or supporters: the lion and unicorn on the gate piers are left out (the piers carry plain urns) and
the clock is a plain dial. Built by chelsea_bridge_palace_landmarks.py.
"""
import math

NAME = "royal-mews"
INSCRIPTIONS = []   # the list entry cites none; no royal cipher or arms
PALETTE = {"royal-mews-stucco": "e6d3ad", "royal-mews-stone": "d6c296", "royal-mews-brick": "d4ac66",
           "royal-mews-slate": "897f80", "royal-mews-iron": "1c1b20", "royal-mews-dial": "f2ede0"}
TH = math.radians(-10.45)   # the ranges' grid in the survey frame
G0 = 5.8                    # the survey's ground (metres OD), the heights' datum
TOP = (G0 + 19.2, "the clock turret's weathervane, 1.9 m over the turret's blocking course (23.1 m OD on the DSM); the survey's "
                  "top, 26.37, is a plane tree in the quadrangle")

STUCCO, STONE, BRICK, SLATE, IRON = "royal-mews-stucco", "royal-mews-stone", "royal-mews-brick", "royal-mews-slate", "royal-mews-iron"
GC = 15.4                   # the gate's axis (u): the forecourt's middle and the clock stage's DSM peak

# (u0, u1, v0, v1) of the grid clipped to the outline, the wall's top over the ground, its colour
BLOCKS = {
    "N1": ((-17, GC - 1.9, 20.5, 32), 9.8, STUCCO),       # the range on Buckingham Palace Road, either side of the gate passage
    "N2": ((GC + 1.9, 47.5, 20.5, 32), 9.8, STUCCO),
    "E": ((47.5, 66, -40, 32), 9.85, BRICK),                # the coach-house and stable ranges round the quadrangle
    "S": ((-25, 66, -53, -40), 9.9, BRICK),
    "Wm": ((-26, -17, -40, 20.5), 10.0, BRICK),
    "Wo": ((-41, -26, -44, 20.5), 6.2, BRICK),              # the lower outer range
    "Wl": ((-17, -12, -40, 20.5), 5.4, BRICK),              # the grooms' balcony range on the courtyard
    "RS": ((-101, -17, 20.5, 36.5), 8.8, STUCCO),           # the riding school
    "SC": ((-101, -20, 36.5, 48), 3.4, STUCCO),             # the blind screen along Buckingham Palace Road
    "SW": ((-101, -41, 2, 20.5), 3.2, BRICK),               # the low sheds over the ramp
    "LHA": ((-8, 5.6, 32, 51), 11.0, BRICK),                # the houses flanking the forecourt
    "LHB": ((-17, -8, 32, 51), 8.0, BRICK),
    "RHA": ((24.9, 38.45, 32, 51), 11.4, BRICK),
    "RHB": ((38.45, 46, 32, 51), 10.8, BRICK),
}
HIPS = [((-17, 47.5, 20.5, 31.35), 9.4, 1.6), ((47.5, 64, -40, 31.45), 9.45, 1.7), ((-24.6, 63.6, -51.7, -40), 9.5, 1.7),
        ((-26, -17, -40, 20.5), 9.6, 1.4)]   # the ranges' low hipped slate roofs: plan, foot over the ground, rise
STACKS = [(-1.0, 25.9), (10.0, 25.9), (21.5, 25.9), (32.5, 25.9), (43.0, 25.9), (55.8, 20), (55.8, 0), (55.8, -20),
          (40, -45.9), (20, -45.9), (0, -45.9), (-21.5, -25), (-21.5, -5), (-21.5, 12)]   # tall stacks on the ranges' ridges


def build(p):
    from civic import opening, wall, bars
    from city_landmarks import arcade, box, clip, lathe, prism, rod, scaled, slab_x, slab_y, solid
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    c, s = math.cos(TH), math.sin(TH)
    U = [(x * c + y * s, -x * s + y * c) for x, y in p["outline"]]   # the outline in the grid (counter-clockwise)

    def plan(u0, u1, v0, v1):
        ring = U
        for side in (lambda q: q[0] - u0, lambda q: u1 - q[0], lambda q: q[1] - v0, lambda q: v1 - q[1]):
            ring = clip(ring, side)
        out = list(ring)
        while True:   # drop the repeats and the zero-width spikes a clip leaves along a cut where the outline doubles back
            for i, q in enumerate(out):
                a, b = out[i - 1], out[(i + 1) % len(out)]
                cross = (q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0])
                if math.dist(a, q) < .01 or abs(cross) < 1e-4 * max(1.0, math.dist(a, q) * math.dist(q, b)):
                    del out[i]
                    break
            else:
                return out

    def inset(ring, d):
        """A counter-clockwise ring with every edge moved d inward (mitred; any simple ring, d small against its edges)."""
        out = []
        for i, q in enumerate(ring):
            a, b = ring[i - 1], ring[(i + 1) % len(ring)]
            n = []
            for p0, p1 in ((a, q), (q, b)):
                L = math.dist(p0, p1)
                n.append((-(p1[1] - p0[1]) / L, (p1[0] - p0[0]) / L))
            k = d / max(.2, 1 + n[0][0] * n[1][0] + n[0][1] * n[1][1])
            out.append((q[0] + (n[0][0] + n[1][0]) * k, q[1] + (n[0][1] + n[1][1]) * k))
        return out

    def face(i, j=None):
        """The outline's edge U[i] -> U[j] (default i + 1) as a wall: x along it from its middle, -y outward."""
        return wall(m, U[i], U[(i + 1) % len(U) if j is None else j])

    def sash(x, z, w, h, trim=STONE, sill=True):
        opening(m, x, 0, z, w, h, "glass", trim=trim)
        bars(m, x, 0, z, w, h)
        if sill:
            box(m, x - w / 2 - .15, x + w / 2 + .15, -.2, .05, z - .14, z + .02, trim)

    def strips(half, z0, z1, pitch, color, proud=.05, trim=.12, at=0.0):
        """Channelled rustication: thin courses proud of a wall from at - half to at + half, trim clear of its ends."""
        t0, t1 = trim if isinstance(trim, tuple) else (trim, trim)
        z = z0
        while z + .1 <= z1:
            box(m, at - half + t0, at + half - t1, -proud, .02, z, z + .1, color)
            z += pitch

    with wall(m, (-c, -s), (c, s)):   # everything below is in the grid (u, v), turned into the survey frame on exit
        # ---- the blocks -------------------------------------------------------------------------------------------------------
        for k, (name, (rect, h, color)) in enumerate(BLOCKS.items()):
            ring, foot, dz = plan(*rect), base - .01 * k, .01 * k   # each block's foot and storey line its own: no shared edges
            if name in ("LHA", "LHB", "RHA", "RHB"):   # the houses: a stone ground storey under the stock brick
                prism(m, ring, foot, g + 3.9 + dz, STONE)
                prism(m, inset(ring, .02), g + 3.9 + dz, g + h, color)   # 2 cm in: no edge shared with the storey under it
            elif color == BRICK and h > 6:             # the ranges: a stucco ground storey under the brick
                prism(m, ring, foot, g + 4.3 + dz, STUCCO)
                prism(m, inset(ring, .02), g + 4.3 + dz, g + h, color)
            else:
                prism(m, ring, foot, g + h, color)
        prism(m, [(GC - 1.9, 21.2), (GC + 1.9, 21.2), (GC + 1.9, 31.0), (GC - 1.9, 31.0)], g + 7.2, g + 9.8, STUCCO)  # over the passage

        # ---- the slate roofs --------------------------------------------------------------------------------------------------
        for (u0, u1, v0, v1), z0, rise in HIPS:
            u0, u1, v0, v1 = u0 + .35, u1 - .35, v0 + .35, v1 - .35
            half = min(u1 - u0, v1 - v0) / 2 - .2
            top = [(u0 + half, v0 + half), (u1 - half, v0 + half), (u1 - half, v1 - half), (u0 + half, v1 - half)]
            solid(m, [[(u0, v0, g + z0), (u1, v0, g + z0), (u1, v1, g + z0), (u0, v1, g + z0)],
                      [(u, v, g + z0 + rise) for u, v in top]], SLATE)
        for i, (q, h, rise) in enumerate(((((-7.4, 35.2), (5.3, 35.2), (4.8, 50.1), (-7.4, 49.7)), 11.0, 1.5),
                           (((-14.4, 35.4), (-7.4, 35.2), (-7.4, 47.9), (-14.6, 47.7)), 8.0, 1.3),
                           (((25.1, 34.8), (38.4, 34.45), (38.4, 47.9), (38.1, 49.7), (25.2, 49.7)), 11.4, 1.6),
                           (((38.4, 34.45), (45.3, 34.3), (45.6, 47.7), (38.4, 47.9)), 10.8, 1.4))):
            ring = offset(list(q), [.35] * len(q))
            solid(m, [[(u, v, g + h - .4) for u, v in ring], [(u, v, g + h - .4 + rise) for u, v in scaled(ring, .3)]], SLATE)
            # the houses' cornice and band, round the whole body
            prism(m, offset(list(q), [-.28] * len(q)), g + h - .95, g + h - .62, STONE)
            prism(m, offset(list(q), [-.12] * len(q)), g + 3.85 + .02 * i, g + 4.2 + .02 * i, STONE)   # off each other's planes
        # the riding school: a long slate gable with stucco pediments at its ends
        slab_x(m, [(20.2, g + 8.5), (36.8, g + 8.5), (28.5, g + 12.8)], -94.0, -22.4, SLATE)
        for u0, u1 in ((-94.3, -93.9), (-22.6, -22.2)):
            slab_x(m, [(20.4, g + 8.45), (36.6, g + 8.45), (28.5, g + 12.6)], u0, u1, STUCCO)
        for u, v in STACKS:
            box(m, u - .45, u + .45, v - .8, v + .8, g + 9.0, g + 13.0, STONE)
            box(m, u - .55, u + .55, v - .9, v + .9, g + 13.0, g + 13.3, STONE)
        for u, v, z in ((-6.7, 42.5, 11.0), (4.2, 42.5, 11.0), (25.9, 42.0, 11.4), (37.7, 42.0, 11.4)):
            box(m, u - .4, u + .4, v - 1.1, v + 1.1, g + z - 1.0, g + z + 2.0, BRICK)
            box(m, u - .5, u + .5, v - 1.2, v + 1.2, g + z + 2.0, g + z + 2.25, STONE)
            for dv in (-.6, 0, .6):
                lathe(m, u, v + dv, [(g + z + 2.2, .14), (g + z + 2.6, .11)], "clay", 6)

        # ---- the gateway: an arch between coupled Doric columns, entablature, attic -----------------------------------------
        for u0, u1, v0, v1, z1 in ((GC - 4.3, GC + 4.3, 30.9, 32.3, 7.7), (GC - 2.6, GC + 2.6, 20.1, 21.3, 7.6)):   # front, back
            slab_y(m, arcade(u0, u1, base + .2, g + z1, [(GC - 1.8, GC + 1.8, g + 5.3, g + 7.1)], 8), v0, v1, STONE)   # jambs 0.1 proud
        for side in (-1, 1):
            for d in (2.55, 3.6):
                u = GC + side * d
                lathe(m, u, 32.62, [(g - .4, .52), (g + .45, .52), (g + .45, .44), (g + .6, .4), (g + 7.05, .34), (g + 7.15, .44),
                                    (g + 7.3, .44), (g + 7.3, .54), (g + 7.75, .54)], STONE, 12)
            lo, hi = sorted((GC + side * 2.1, GC + side * 4.05))
            box(m, lo, hi, 30.9, 33.25, g + 9.65, g + 11.15, STONE)                 # the attic's blocks over the column pairs
        box(m, GC - 4.5, GC + 4.5, 30.9, 33.2, g + 7.7, g + 8.3, STONE)          # architrave
        box(m, GC - 4.42, GC + 4.42, 30.9, 33.1, g + 8.3, g + 9.2, STONE)        # frieze, with seven roundels
        for k in range(7):
            u = GC - 3.6 + k * 1.2
            rod(m, (u, 33.05, g + 8.75), (u, 33.2, g + 8.75), .24, STUCCO, 8)
        box(m, GC - 4.75, GC + 4.75, 30.9, 33.5, g + 9.2, g + 9.65, STONE)       # cornice
        box(m, GC - 2.05, GC + 2.05, 30.9, 32.75, g + 9.65, g + 10.9, STONE)     # attic between the blocks

        # ---- the clock turret on the range's ridge ------------------------------------------------------------------------
        V0, V1 = 23.75, 27.85
        vm = (V0 + V1) / 2
        box(m, GC - 2.7, GC + 2.7, V0 - .45, V1 + .45, g + 9.3, g + 11.9, STONE)    # the pedestal through the roof
        box(m, GC - 2.95, GC + 2.95, V0 - .7, V1 + .7, g + 11.9, g + 12.2, STONE)
        box(m, GC - 2.25, GC + 2.25, V0, V1, g + 12.2, g + 16.5, STONE)              # the clock stage
        for su in (-1, 1):
            for sv, cv in ((-1, V0), (1, V1)):
                cu = GC + su * 2.25
                (u0, u1), (v0, v1) = sorted((cu - su * .55, cu + su * .1)), sorted((cv - sv * .55, cv + sv * .1))
                box(m, u0, u1, v0, v1, g + 12.15, g + 16.55, STONE)                   # corner pilasters, 0.1 proud
        box(m, GC - 2.6, GC + 2.6, V0 - .35, V1 + .35, g + 16.5, g + 16.95, STONE)    # cornice
        box(m, GC - 2.3, GC + 2.3, V0 - .05, V1 + .05, g + 16.95, g + 17.3, STONE)    # blocking course
        zc = g + 14.35
        for a, b in (((GC + 1, V1), (GC - 1, V1)), ((GC - 1, V0), (GC + 1, V0)), ((GC + 2.25, V0 + 1), (GC + 2.25, V1 - 1)),
                     ((GC - 2.25, V1 - 1), (GC - 2.25, V0 + 1))):
            with wall(m, a, b):                                                        # a plain dial on each face
                box(m, -1.45, 1.45, -.06, .02, zc - 1.45, zc + 1.45, STONE)
                rod(m, (0, -.03, zc), (0, -.13, zc), 1.12, "royal-mews-dial", 16)
                for k in range(12):
                    t = k * math.pi / 6
                    x, z = .95 * math.sin(t), .95 * math.cos(t)
                    box(m, x - .06, x + .06, -.16, -.1, z + zc - .06, z + zc + .06, IRON)
                rod(m, (0, -.16, zc), (.45, -.16, zc + .3), .05, IRON)
                rod(m, (0, -.2, zc), (-.1, -.2, zc + .8), .05, IRON)
        rod(m, (GC, vm, g + 17.25), (GC, vm, g + 19.2), .06, IRON, 6)                 # the weathervane
        lathe(m, GC, vm, [(g + 18.05, .05), (g + 18.2, .16), (g + 18.35, .05)], "gilt", 6)
        rod(m, (GC - .5, vm, g + 18.6), (GC + .5, vm, g + 18.6), .03, IRON)
        rod(m, (GC, vm - .5, g + 18.6), (GC, vm + .5, g + 18.6), .03, IRON)
        rod(m, (GC - .9, vm, g + 18.95), (GC + .9, vm, g + 18.95), .04, "gilt")

        # ---- the gate piers and railings at the street ----------------------------------------------------------------------
        VP = 48.9
        for u in (GC - 4.75, GC + 4.75):
            box(m, u - .85, u + .85, VP - .85, VP + .85, g - 1.0, g + .5, STONE)
            box(m, u - .62, u + .62, VP - .62, VP + .62, g + .5, g + 4.3, STONE)
            for k in range(5):
                z = g + .62 + k * .76
                box(m, u - .74, u + .74, VP - .74, VP + .74, z, z + .38, STONE)
            box(m, u - .88, u + .88, VP - .88, VP + .88, g + 4.3, g + 4.65, STONE)
            box(m, u - .6, u + .6, VP - .6, VP + .6, g + 4.65, g + 5.35, STONE)
            lathe(m, u, VP, [(g + 5.3, .3), (g + 5.45, .3), (g + 5.6, .16), (g + 5.8, .36), (g + 6.15, .42), (g + 6.4, .3),
                             (g + 6.5, .14), (g + 6.75, .05)], STONE, 8)

        def railing(u0, u1, h, pitch=.19):
            box(m, u0, u1, VP + .18, VP + .26, g + .1, g + .22, IRON)
            box(m, u0, u1, VP + .18, VP + .26, g + h - .35, g + h - .25, IRON)
            n = int((u1 - u0) / pitch)
            for k in range(1, n):
                u = u0 + (u1 - u0) * k / n
                box(m, u - .02, u + .02, VP + .2, VP + .24, g - .3, g + h, IRON)
            for k in range(1, n, 2):
                u = u0 + (u1 - u0) * k / n
                box(m, u - .035, u + .035, VP + .185, VP + .255, g + h - .02, g + h + .1, "gilt")
        railing(GC - 4.15, GC + 4.15, 2.5)
        railing(4.7, GC - 5.35, 2.1)
        railing(GC + 5.35, 25.35, 2.1)

        # ---- the range's front in the forecourt (U16 -> U17): channelled rustication, architraved upper windows, cornice ----
        with face(16) as w:
            mid = (U[16][0] + U[17][0]) / 2
            xg = mid - GC                                   # the gate's axis on this wall: rustication and band stop in its front
            for x0, x1 in ((-w / 2, xg - 4.2), (xg + 4.2, w / 2)):
                strips((x1 - x0) / 2, g + .6, g + 4.1, .55, STUCCO, at=(x0 + x1) / 2, trim=(.12 if x0 == -w / 2 else 0, .12 if x1 == w / 2 else 0))
                box(m, x0 + (.05 if x0 == -w / 2 else 0), x1 - (.05 if x1 == w / 2 else 0), -.12, .02, g + 4.3, g + 4.55, STUCCO)
            box(m, -w / 2 + .05, w / 2 - .05, -.35, .02, g + 9.0, g + 9.35, STUCCO)       # cornice
            for k in range(8):
                for sgn in (-1, 1):
                    u = GC + sgn * (6.0 + 3.4 * k)
                    if U[17][0] + .9 < u < U[16][0] - .9:
                        sash(mid - u, g + 5.6, 1.1, 2.0, trim=STUCCO)
        # the riding school's round-headed windows over the screen, the screen's rustication and coping
        with wall(m, (-17.2, 36.5), (-93.8, 36.5)):
            for k in range(12):                                         # west of the notch at u -22 (no wall at v 36.5 there)
                opening(m, -30.0 + k * 5.6, 0, g + 4.3, 2.0, 3.3, "glass", arch=6, trim=STUCCO)
        for i in (33, 34, 35):
            with face(i) as w:
                strips(w / 2, g + .5, g + 3.0, .5, STUCCO, trim=.2)
                box(m, -w / 2 + .1, w / 2 - .1, -.1, .2, g + 3.4, g + 3.6, STONE)

        # ---- the quadrangle: thermal windows over the ground storey's doors, square windows above, the grooms' balcony range
        for a, b, z0, lunettes in (((-12, 20.5), (47.5, 20.5), 5.6, True), ((47.5, 20.5), (47.5, -40), 5.6, True),
                                   ((47.5, -40), (-12, -40), 5.6, True), ((-12, -40), (-12, 20.5), 0, True),
                                   ((-17, -40), (-17, 20.5), 6.4, False)):
            with wall(m, a, b) as w:
                n = int((w - 3) / 3.6)
                for k in range(n):
                    x = -w / 2 + 1.5 + (w - 3) * (k + .5) / n
                    if a[1] == b[1] == 20.5 and abs(a[0] + w / 2 + x - GC) < 3.4:
                        continue                                       # the passage's back arch
                    if lunettes:
                        slab_y(m, [(x + .85 * math.cos(math.pi * j / 4), g + 2.7 + .85 * math.sin(math.pi * j / 4)) for j in range(5)],
                               -.06, .02, "glass")
                    if z0:
                        box(m, x - .5, x + .5, -.06, .02, g + z0, g + z0 + 1.7, "glass")

        # ---- the houses flanking the forecourt: stone ground storey, two storeys of sashes, porch -------------------------
        def house_front(i, xs, ground=True, upper=(4.7, 7.6), h2=1.6):
            with face(i):
                for x in xs:
                    if ground:
                        sash(x, g + 1.0, 1.1, 2.0)
                    sash(x, g + upper[0], 1.15, 2.1)
                    if upper[1]:
                        sash(x, g + upper[1], 1.1, h2)
        house_front(20, (-4.1, 0, 4.1))                               # LHA's street front
        house_front(19, (-5.4, -1.8, 1.8, 5.4))                       # LHA on the forecourt
        house_front(22, (-1.8, 1.8), upper=(4.6, 0))                  # LHB, the lower wing
        house_front(10, (-1.8, 1.8))                                   # RHB
        house_front(9, (-3.6, 0, 3.6))                                 # RHB's flank, seen riding north-east
        house_front(23, (-3.6, 0, 3.6), upper=(4.6, 0))                # LHB's flank, seen riding south-west
        house_front(13, (-5.4, -1.8, 1.8, 5.4))                       # RHA on the forecourt
        with face(12):                                                 # RHA's street front: a Doric porch on the middle bay
            for x in (-4.2, 4.2):
                sash(x, g + 1.0, 1.1, 2.0)
            for x in (-4.2, 0, 4.2):
                sash(x, g + 4.7, 1.15, 2.1)
                sash(x, g + 7.6, 1.1, 1.6)
            opening(m, 0, 0, g + .15, 1.2, 2.7, IRON, trim=STONE)
            for x in (-.85, .85):
                lathe(m, x, -1.25, [(g - .3, .24), (g + .2, .24), (g + .2, .19), (g + 2.95, .16), (g + 3.1, .25)], STONE, 8)
            box(m, -1.3, 1.3, -1.6, .02, g + 3.1, g + 3.6, STONE)
    return m
