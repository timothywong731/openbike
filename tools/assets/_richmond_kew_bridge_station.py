"""Kew Bridge station building, Kew Bridge Road, Brentford (Historic England 1260672, grade II; Sir William Tite for the London and
South Western Railway, 1850). OSM way 1086799782; heights from the EA 1 m LiDAR (richmond_survey.json).

The list entry: yellow stock brick with stucco bands and quoins; two storeys to the road, three to the rear (the ground falls from the
pavement, 9.0 m OD, to the platforms, 5.7 m); three windows wide; a slated hipped roof with tall brick chimney stacks; a central
round-arched doorway with fanlight, its architraved head tied to the flanking round-arched windows by an impost band (the left one now a
shop front); four-pane sashes on the first floor over a stucco sill band that runs round the building; round-arched windows to the
rear. Photographs (look only): Commons "Kew Bridge Station Building (South Face).jpg" (the road front), "(North Face - 01).jpg" (the
platform side) and "Kew Bridge stn building.JPG". The photographs show a plain stucco frieze and projecting cornice, not brackets.

Heights: the survey's eaves (17.83) and top (19.62) are this building, not a neighbour: the DSM over the footprint reads 16.9-17.4 at
the eaves line, 18.6-18.9 on the hip roof and 19.6 at one stack. The road front is 8 m from pavement to eaves (two tall storeys), the
rear 11.5 m (three storeys), so the "ground" median (7.25) undersells the road side. No TOPS.

Frame: the footprint is a near-rectangle turned about 18 degrees from the survey frame; the building is built on its own axes (u along
the road front, v towards the road) and turned into the survey frame at the end.
"""
import math

from city_landmarks import pointed, solid
from urban import KitMesh

INSCRIPTIONS = {}   # no lettering: the station's name boards are not historic inscriptions
GLASS = {"kew-bridge-station"}
FINISH = {
    "kbs-stock": "eabe5e",       # London stock brick (art bible section 2)
    "kbs-stock-low": "c99f55",   # the platform-side basement storey, weathered
    "kbs-stucco": "eadcc1",      # stucco bands, quoins, architraves, cornice (art bible stucco)
    "kbs-slate": "6f6769",       # the hipped slate roof
    "kbs-lead": "8c8a93",        # hip rolls
    "kbs-glass": "4a5f70",       # window glass (sheen)
    "kbs-sash": "eee5d3",        # painted sashes
    "kbs-navy": "33405a",        # the road front's ground-floor joinery and door
    "kbs-redbrick": "cd673d",    # the basement windows' segmental heads
    "kbs-pot": "c0704a",         # chimney pots
}

FLOOR = 9.05      # the road front's floor, at the pavement (DTM 9.0)
SPRING = 11.72    # ground-floor arches' springing (front and rear)
SILL = 13.2       # first-floor sill band, 13.2-13.45
FRIEZE = 16.25    # stucco frieze, then the cornice to the eaves
EAVES = 17.02     # the roof's eaves line (DSM 16.9-17.4)
RIDGE = 18.9      # the hip roof's short ridge (DSM 18.6-18.9)


def frame(outline):
    """Centre, unit u (along the road front) and half sizes (W along u, D along v) of the near-rectangular outline A B C D
    (A B the rear, C D the road front)."""
    a, b, c, d = outline
    ux, uy = (b[0] - a[0]) + (c[0] - d[0]), (b[1] - a[1]) + (c[1] - d[1])
    k = math.hypot(ux, uy)
    ux, uy = ux / k, uy / k
    cx, cy = sum(p[0] for p in outline) / 4, sum(p[1] for p in outline) / 4
    rel = [(p[0] - cx, p[1] - cy) for p in outline]
    w = sum(abs(x * ux + y * uy) for x, y in rel) / 4
    dd = sum(abs(-x * uy + y * ux) for x, y in rel) / 4
    return (cx, cy), (ux, uy), w, dd


def kew_bridge_station(p):
    m = KitMesh()
    (cx, cy), (ux, uy), W, D = frame(p["outline"])
    base = p["ground_min"] - .15

    # faces: centre, tangent (s runs left to right seen from outside... front: +u), outward normal
    faces = {"front": ((0, D), (1, 0), (0, 1)), "rear": ((0, -D), (-1, 0), (0, -1)),
             "east": ((W, 0), (0, 1), (1, 0)), "west": ((-W, 0), (0, -1), (-1, 0))}

    def at(face, s, z, d):
        (ox, oy), (tx, ty), (nx, ny) = faces[face]
        return (ox + tx * s + nx * d, oy + ty * s + ny * d, z)

    def section(face, pts, d0, d1, color, sheen=False):
        solid(m, [[at(face, s, z, d0) for s, z in pts], [at(face, s, z, d1) for s, z in pts]], color, sheen)

    def panel(face, s0, s1, z0, z1, d0, d1, color, sheen=False):
        section(face, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], d0, d1, color, sheen)

    def rect(o):
        return [(-W - o, -D - o), (W + o, -D - o), (W + o, D + o), (-W - o, D + o)]

    def ring(levels, colors):
        """A wrap-round solid through (z, offset) levels of the outline rectangle."""
        solid(m, [[(x, y, z) for x, y in rect(o)] for z, o in levels], colors)

    def bars(face, s, half, z0, z1, rails):
        panel(face, s - .025, s + .025, z0 - .035, z1 + .035, -.02, .035, "kbs-sash")
        for z in rails:
            panel(face, s - half - .02, s + half + .02, z - .025, z + .025, -.015, .04, "kbs-sash")

    def sash(face, s, half, z0, z1):
        panel(face, s - half - .1, s + half + .1, z0 - .12, z0, -.05, .09, "kbs-stucco")      # stone sill
        panel(face, s - half, s + half, z0 - .02, z1, -.1, .015, "kbs-glass", True)
        bars(face, s, half, z0, z1, [(z0 + z1) / 2])

    def arch(face, s, r, z0, fill, frame_color="kbs-sash"):
        """A round-arched opening r wide each side of s, springing at SPRING, with its stucco architrave. fill: glass from z0,
        "door" (a door to the springing under a fanlight) or "shop" (glass over a stall riser)."""
        a, b, top = s - r, s + r, SPRING + r
        w = .2
        section(face, [(a - w, SPRING)] + pointed(a - w, b + w, SPRING, top + w, 8) + [(b + w, SPRING), (b, SPRING)]
                + pointed(a, b, SPRING, top, 8)[::-1] + [(a, SPRING)], -.04, .07, "kbs-stucco")
        g0 = z0
        if fill == "door":
            panel(face, a + .01, b - .01, z0, SPRING + .02, -.12, .02, "kbs-navy")
            g0 = SPRING
        elif fill == "shop":
            panel(face, a + .02, b - .02, z0, z0 + .42, -.12, .03, "kbs-navy")
            g0 = z0 + .4
        else:
            panel(face, a - .1, b + .1, z0 - .12, z0, -.05, .09, "kbs-stucco")
            g0 = z0 - .02
        low = [(a + .01, g0), (b - .01, g0)] if g0 < SPRING else []   # a door's fanlight is the half-disc alone
        section(face, low + [(b - .01, SPRING)] + pointed(a + .01, b - .01, SPRING, top - .01, 8)[::-1] + [(a + .01, SPRING)],
                -.1, .015, "kbs-glass", True)
        bars(face, s, r, max(g0, SPRING - 1.2) if fill == "door" else g0, top, [SPRING])
        if fill != "door":
            panel(face, s - r - .02, s + r + .02, (g0 + SPRING) / 2 - .025, (g0 + SPRING) / 2 + .025, -.015, .04, frame_color)

    def impost(face, spans):
        """The impost band at the springing, tying the arches between the quoins."""
        edges = [-W + .3] + [e for s, r in spans for e in (s - r, s + r)] + [W - .3]
        for s0, s1 in zip(edges[::2], edges[1::2]):
            panel(face, s0, s1, SPRING - .2, SPRING + .02, -.025, .05, "kbs-stucco")

    # walls: the weathered basement storey below the floor band, stock brick above
    solid(m, [[(x, y, z) for x, y in rect(0)] for z in (base, 8.95, 17.0)], ["kbs-stock-low"] * 5 + ["kbs-stock"] * 5)
    # floor band, sill band, frieze and the chamfered cornice
    ring([(8.85, .05), (9.1, .05)], "kbs-stucco")
    ring([(SILL, .06), (SILL + .25, .06)], "kbs-stucco")
    ring([(FRIEZE, .03), (16.67, .03)], "kbs-stucco")
    ring([(16.65, .2), (16.8, .2), (16.95, .5), (EAVES + .02, .5)], "kbs-stucco")

    # quoins: long-and-short stucco blocks wrapping each corner, floor band to frieze
    n, z = 15, 9.12
    step = (FRIEZE - .03 - z) / n
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(n):
                lu, lv = (.8, .45) if (i + (sx * sy > 0)) % 2 else (.45, .8)
                po, e = .04, .03
                pts = [(sx * (W + po), sy * (D + po)), (sx * (W - lu), sy * (D + po)), (sx * (W - lu), sy * (D - e)),
                       (sx * (W - e), sy * (D - e)), (sx * (W - e), sy * (D - lv)), (sx * (W + po), sy * (D - lv))]
                z0 = z + i * step
                solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z0 + step - .05) for x, y in pts]], "kbs-stucco")

    bay, r = min(3.15, W * .6), .85
    spans = [(-bay, r), (0, r), (bay, r)]
    # road front: shop (left seen from the road, +u), door, window; three four-pane sashes over the sill band
    arch("front", bay, r, FLOOR - .01, "shop", "kbs-navy")
    arch("front", 0, r, FLOOR - .01, "door")
    arch("front", -bay, r, FLOOR + .75, "glass", "kbs-navy")
    impost("front", spans)
    for s in (-bay, 0, bay):
        sash("front", s, .52, SILL + .27, 15.3)
    # platform side: segmental-headed basement windows, round-arched windows, first-floor sashes
    for s in (-bay, 0, bay):
        a, b, zs, rise, w = s - .6, s + .6, 7.9, .28, .2
        seg = lambda a, b, h: [(a + (b - a) * i / 6, zs + h - (((b - a) / 2) ** 2 + h * h) / (2 * h)
                                + math.sqrt((((b - a) / 2) ** 2 + h * h) ** 2 / (4 * h * h) - (a + (b - a) * i / 6 - (a + b) / 2) ** 2))
                               for i in range(1, 6)]
        section("rear", [(a - w, zs)] + seg(a - w, b + w, rise + w) + [(b + w, zs), (b, zs)] + seg(a, b, rise)[::-1] + [(a, zs)],
                -.04, .05, "kbs-redbrick")
        panel("rear", a - .1, b + .1, 6.18, 6.3, -.05, .09, "kbs-stucco")
        section("rear", [(a + .01, 6.28), (b - .01, 6.28), (b - .01, zs)] + seg(a + .01, b - .01, rise - .01)[::-1] + [(a + .01, zs)],
                -.1, .015, "kbs-glass", True)
        bars("rear", s, .6, 6.3, zs + rise, [7.1])
        arch("rear", s, r, 9.75, "glass")
        sash("rear", s, .52, SILL + .27, 15.3)
    impost("rear", spans)
    # the side walls: one window to each floor, towards the road
    for face, s in (("east", 1.2), ("west", -1.2)):
        sash(face, s, .5, 10.0, 12.2)
        sash(face, s, .5, SILL + .27, 15.3)

    # hipped slate roof over the cornice, with lead hip rolls
    o = .6
    wo, do = W + o, D + o
    rr = max(wo - do, .3)
    ridge = RIDGE
    m.add([(-wo, -do, EAVES), (wo, -do, EAVES), (wo, do, EAVES), (-wo, do, EAVES), (-rr, 0, ridge), (rr, 0, ridge)],
          [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], "kbs-slate")
    for (x, y), (rx, ry) in (((-wo, -do), (-rr, 0)), ((wo, -do), (rr, 0)), ((wo, do), (rr, 0)), ((-wo, do), (-rr, 0))):
        m.beam((x * .985, y * .985, EAVES + .02), (rx + (x - rx) * .02, ry + (y - ry) * .02, ridge + .01), .05, "kbs-lead", 4)   # short of the ridge end: no shared caps
    m.beam((-rr - .1, 0, ridge + .02), (rr + .1, 0, ridge + .02), .06, "kbs-lead", 4)

    # chimney stacks: one on the road slope's left half (the DSM's 19.6 m), one on the platform-side hip
    for sx, sy, hu, hv, top in ((bay * .52, -.5, .55, .36, 19.85), (-W + 1.0, -1.2, .38, .58, 20.0)):
        m.box(sx, sy, 17.1, 2 * hu, 2 * hv, top - 17.1, "kbs-stock")
        m.box(sx, sy, top - .02, 2 * hu + .16, 2 * hv + .16, .2, "kbs-stucco")
        along = hu >= hv
        for k in (-1, 1):
            px, py = (sx + k * hu * .45, sy) if along else (sx, sy + k * hv * .45)
            m.lathe(px, py, [(top + .16, .14), (top + .44, .11), (top + .44, .14), (top + .52, .14)], "kbs-pot", 8)

    # into the survey frame
    m.verts = [(cx + x * ux - y * uy, cy + x * uy + y * ux, z) for x, y, z in m.verts]
    return m


MODELS = {"kew-bridge-station": kew_bridge_station}
