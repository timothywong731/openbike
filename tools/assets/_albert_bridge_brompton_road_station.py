"""The former Brompton Road station (Leslie Green, 1906, for the Great Northern, Piccadilly and Brompton Railway; closed 1934; not
on the National Heritage List), OSM way 231522322: the whole block between Brompton Road and the Oratory's Cottage Place.
The station's Brompton Road front was demolished in 1972 (road widening); what survives is its Cottage Place front (+x here,
seen obliquely from Brompton Road), built here: two storeys of ox-blood glazed faience in four bays, the ground floor a doorway,
two wide windows under white panels and a bricked-up bay between proud pilasters under a moulded entablature; above, two wide
semicircular windows of small panes under archivolts flanked by oeil-de-boeuf windows in scrolled surrounds, and a deep
modillion cornice. Over it the later red-brick storey of eight sashes, to the left the tall brown-brick stair block with its
chimney, to the right the stucco-based red-brick block on the Brompton Road corner, behind the brown-brick military block.
No lettering: the surviving faience frieze is blank in every photograph (the station's name was on the demolished front).
Heights from the EA LiDAR (albert_bridge_survey.json; DSM over the outline: front block roof 20 m, stair block 24 m, rear block 21 m OD;
the 17-18 m patch north of the stair is folded into the rear block); bays, storeys and mouldings from look-only Commons photographs
(content/landmarks/SOURCES.md).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import ccw, clip, scaled, solid
from urban import KitMesh

FINISH = {"brs-faience": "8a2620", "brs-faience-dark": "6a1c19", "brs-brick": "a24f37", "brs-stock": "7f6651",
          "brs-stucco": "e4ddcf", "brs-frame": "e9e6de", "brs-panel": "ddd6c6", "brs-glass": "3f4b55", "brs-door": "2b2624",
          "brs-stone": "a9a398", "brs-roof": "6f6769", "brs-grille": "2f2b2b", "brs-iron": "1c1b20"}
GLASS = {"brompton-road-station"}
INSCRIPTIONS = {}

FAI, FAID, BRICK, STOCK, STUCCO = "brs-faience", "brs-faience-dark", "brs-brick", "brs-stock", "brs-stucco"
FRAME, PANEL, GLAZE, DOOR, STONE, ROOF = "brs-frame", "brs-panel", "brs-glass", "brs-door", "brs-stone", "brs-roof"
FRONT_ROOF, STAIR_ROOF, REAR_ROOF = 20.0, 24.0, 21.0   # m OD, DSM
FAIENCE = 9.1        # the faience front's height to the cornice top over the ground (photos: 2 storeys, about 9 m)


def tidy(pts):
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-3:
            out.append(p)
    while len(out) > 2 and math.dist(out[0], out[-1]) <= 1e-3:
        out.pop()
    return ccw(out)


def block(m, pts, z0, z1, wall, roof=ROOF):
    """A prism over pts, each wall coloured by wall(a, b) (its edge), the roof and floor roof."""
    pts = tidy(pts)
    n = len(pts)
    m.profile([[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]],
              [roof] + [wall(pts[i], pts[(i + 1) % n]) for i in range(n)] + [roof])
    return pts


def outward(a, b):
    length = math.dist(a, b)
    return (b[1] - a[1]) / length, (a[0] - b[0]) / length, length


def windows(m, pts, rows, pitch, half, keep, color=GLAZE, frame=FRAME, margin=1.2, min_edge=3.0):
    """Framed glass windows along the outward edges keep(nx, ny, mid) picks: a white frame 0.05 m and the glass 0.07 m proud."""
    for a, b in zip(pts, pts[1:] + pts[:1]):
        nx, ny, length = outward(a, b)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if length < min_edge or length - 2 * margin < 2 * half or not keep(nx, ny, mid):
            continue
        tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        k = max(1, int((length - 2 * margin) // pitch))
        for j in range(k):
            u = margin + (length - 2 * margin) * (j + .5) / k
            f = lambda uu, vv: (a[0] + tx * uu + nx * vv, a[1] + ty * uu + ny * vv)
            for z0, z1 in rows:
                quad = lambda h, v0, v1: [f(u - h, v0), f(u + h, v0), f(u + h, v1), f(u - h, v1)]
                solid(m, [[(x, y, z) for x, y in quad(half + .07, -.05, .05)] for z in (z0 - .07, z1 + .07)], frame)
                solid(m, [[(x, y, z) for x, y in quad(half, -.04, .07)] for z in (z0, z1)], color, sheen=color == GLAZE)


class Front:
    """The local frame of the Cottage Place front: u along the wall from its stair-block end, v out of it, h over the ground."""

    def __init__(self, m, a, b, ground):
        self.m, self.a, self.g = m, a, ground
        self.nx, self.ny, self.L = outward(a, b)
        self.tx, self.ty = (b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L

    def at(self, u, v, h):
        return (self.a[0] + self.tx * u + self.nx * v, self.a[1] + self.ty * u + self.ny * v, self.g + h)

    def box(self, u0, u1, v0, v1, h0, h1, color, sheen=False):
        solid(self.m, [[self.at(u, v, h) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))] for h in (h0, h1)], color, sheen)

    def shape(self, uh, v0, v1, color, sheen=False):
        """A (u, h) polygon run out from v0 to v1."""
        solid(self.m, [[self.at(u, v, h) for u, h in uh] for v in (v0, v1)], color, sheen)

    def section(self, vh, u0, u1, color):
        """A (v, h) section run along the wall from u0 to u1."""
        solid(self.m, [[self.at(u, v, h) for v, h in vh] for u in (u0, u1)], color)

    def arch(self, c, r, z0, spring, v0, v1, color, sheen=False, n=12):
        """A round-headed plate: a rectangle from z0 to the springing under a semicircle of radius r about (c, spring)."""
        self.shape([(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n))
                                                for i in range(n + 1)], v0, v1, color, sheen)


def arched_window(f, c, R, r, sill, spring):
    """A wide semicircular window of small panes in layers proud of the faience: the archivolt (radius R) with its keyblock,
    the white frame (r), the dark glass and the white glazing bars over it (six lights, three transoms)."""
    f.arch(c, R, 5.2, spring, .1, .2, FAI)
    f.box(c - .2, c + .2, .12, .32, spring + R - .12, spring + R + .3, FAI)
    f.arch(c, r, sill - .02, spring, .12, .215, FRAME)
    g = r - .08
    f.arch(c, g, sill + .06, spring, .14, .23, GLAZE, sheen=True)
    for k in range(1, 6):
        du = g * (k / 3 - 1)
        f.box(c + du - .035, c + du + .035, .2, .245, sill + .08, spring + math.sqrt(g * g - du * du) - .05, FRAME)
    for hh in ((sill + spring) / 2, spring, spring + .55 * g):
        w = g if hh <= spring else math.sqrt(g * g - (hh - spring) ** 2)
        f.box(c - w + .04, c + w - .04, .21, .25, hh - .035, hh + .035, FRAME)


def oeil(f, c, hc):
    """An oeil-de-boeuf: round glass in a white frame on a moulded disc, scrolled consoles either side and a keyblock over it."""
    disc = lambda r, n: [(c + r * math.cos(t * math.tau / n), hc + r * math.sin(t * math.tau / n)) for t in range(n)]
    f.shape(disc(.66, 12), .06, .22, FAI)
    f.shape(disc(.45, 12), .1, .235, FRAME)
    f.shape(disc(.37, 10), .12, .25, GLAZE, sheen=True)
    for side in (-1, 1):
        f.box(c + side * .62 - .14, c + side * .62 + .14, .07, .38, hc - .3, hc + .42, FAI)
        f.box(c + side * .62 - .2, c + side * .62 + .2, .09, .46, hc + .42, hc + .56, FAI)     # the console's cap
    f.box(c - .16, c + .16, .08, .36, hc + .58, hc + .95, FAI)                                 # the keyblock


def faience_front(f):
    """The surviving Leslie Green front: four bays, h over the ground, v out of the brick wall behind it."""
    L = f.L
    e, mid, r = .85, .75, 1.95                 # end pilasters, piers between the arches' bays, the arches' radius
    c1, c2 = L / 2 - r - mid / 2, L / 2 + r + mid / 2
    bays = [(e, c1 - r - mid), (c1 - r, c1 + r), (c2 - r, c2 + r), (c2 + r + mid, L - e)]
    piers = [(0, e), (bays[0][1], bays[1][0]), (bays[1][1], bays[2][0]), (bays[2][1], bays[3][0]), (L - e, L)]
    foot = f.m.foot - f.g
    f.box(.02, L - .02, -.05, .1, foot + .05, FAIENCE - .1, FAI)                           # the faience skin
    f.box(.005, L, -.03, .17, foot + .08, .42, STONE)                                 # the stone plinth
    f.box(.01, L - .01, .1, .2, .42, .62, FAID)                                      # the faience base course
    for u0, u1 in piers:                                                     # ground-floor pilasters: base, shaft, capital
        f.box(u0, u1, .105, .38, .45, .95, FAID)
        f.box(u0 + .04, u1 - .04, .1, .32, .95, 3.95, FAI)
        f.box(u0, u1, .1, .38, 3.95, 4.2, FAI)
    for u0, u1 in (piers[0], piers[-1]):                                     # the end pilasters run up to the frieze
        f.box(u0 + .06, u1 - .06, .1, .26, 5.2, 7.95, FAI)
    f.section([(.1, 4.2), (.36, 4.2), (.36, 4.95), (.48, 4.95), (.48, 5.1), (.36, 5.2), (.1, 5.2)], 0, L, FAI)   # the entablature
    # ground floor: the doorway and fanlight, two wide windows under white panels, the bricked-up bay
    a, b = bays[0]
    f.box(a + .28, b - .28, .04, .22, .44, 2.75, DOOR)
    f.box(a + .2, b - .2, .04, .115, 2.75, 4.0, FRAME)
    f.box(a + .3, b - .3, .05, .125, 2.85, 3.9, GLAZE, sheen=True)
    for k in range(1, 3):
        u = a + .3 + (b - a - .6) * k / 3
        f.box(u - .03, u + .03, .1, .14, 2.9, 3.85, FRAME)
    f.box(a + .32, b - .32, .105, .145, 3.35, 3.41, FRAME)
    for a, b in bays[1:3]:
        f.box(a + .12, b - .12, .04, .115, 1.95, 4.0, FRAME)
        f.box(a + .2, b - .2, .05, .125, 2.05, 3.05, GLAZE, sheen=True)
        f.box(a + .2, b - .2, .05, .125, 3.13, 3.92, PANEL)
        for k in range(1, 3):
            u = a + .12 + (b - a - .24) * k / 3
            f.box(u - .04, u + .04, .1, .145, 2.0, 3.95, FRAME)
        f.box(a + .05, b - .05, .1, .22, 1.82, 1.95, FAI)                  # the sill
        for k in range(3):                                                  # the basement grilles in the plinth
            u = a + .3 + (b - a - .6) * (k + .5) / 3
            f.box(u - .45, u + .45, .17, .19, .08, .34, "brs-grille")
    a, b = bays[3]
    f.box(a + .04, b - .04, .04, .13, .62, 3.95, STOCK)
    # first floor: the two arches under their archivolts and keyblocks, the oeils-de-boeuf in the outer bays
    sill, spring = 5.25, 5.6
    for c in (c1, c2):
        arched_window(f, c, r + .27, r - .05, sill, spring)
    for a, b in (bays[0], bays[3]):
        oeil(f, (a + b) / 2, 6.75)
    # the frieze and the deep modillion cornice
    f.section([(-.04, 7.95), (.16, 7.95), (.16, 8.28), (.28, 8.28), (.28, 8.58), (.82, 8.58), (.82, 8.9), (.88, 8.9), (.88, 8.98),
               (.6, FAIENCE), (-.04, FAIENCE)], .005, L, FAI)
    n = int(L / .55)
    for k in range(n):
        u = (k + .5) * L / n
        f.box(u - .08, u + .08, .27, .76, 8.36, 8.585, FAID)
    # the later red-brick storey over the station: eight sashes with white frames and meeting rails
    for k in range(8):
        u = .9 + (L - 1.8) * (k + .5) / 8
        f.box(u - .55, u + .55, -.05, .05, 9.55, 11.45, FRAME)
        f.box(u - .46, u + .46, -.04, .07, 9.65, 11.35, GLAZE, sheen=True)
        f.box(u - .45, u + .45, -.03, .09, 10.47, 10.53, FRAME)
        f.box(u - .03, u + .03, -.02, .085, 9.7, 11.3, FRAME)
        f.box(u - .62, u + .62, -.06, .08, 11.45, 11.62, STONE)           # the stone lintel band
    f.box(-.02, L, -.08, .08, FRONT_ROOF - f.g - .18, FRONT_ROOF - f.g + .08, STONE)   # the parapet's coping


def railing(m, pts, z, height=1.0, pitch=1.8):
    """A roof railing round pts at z: posts and a top rail (iron)."""
    pts = [(x * .985 + sum(p[0] for p in pts) / len(pts) * .015, y * .985 + sum(p[1] for p in pts) / len(pts) * .015) for x, y in pts]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        length = math.dist(a, b)
        if length < .5:
            continue
        m.beam((a[0], a[1], z + height), (b[0], b[1], z + height), .03, "brs-iron", 4)
        for j in range(int(length // pitch) + 1):
            t = j * pitch / length
            m.beam((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z - .05),
                   (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z + height + .03), .025, "brs-iron", 4)


def brompton_road_station(p):
    m = KitMesh()
    g = p["ground"]
    m.foot = foot = p["ground_min"] - .2
    outline = [tuple(v) for v in p["outline"]]
    # the front block (station, brick storey over it, the corner block): everything south of the rear block
    front = block(m, clip(outline, lambda q: q[1] + .5), foot, FRONT_ROOF, lambda a, b: STOCK if (a[1] + b[1]) / 2 < 2.5 else BRICK)
    rear = block(m, clip(outline, lambda q: -.5 - q[1]), foot - .01, REAR_ROOF, lambda a, b: STOCK)
    stair = clip(clip(clip(outline, lambda q: q[1] - 2.0), lambda q: 6.5 - q[1]), lambda q: 8.0 - q[0])
    stair = block(m, scaled(tidy(stair), .998), FRONT_ROOF, STAIR_ROOF, lambda a, b: STOCK)   # scaled: no edge shared with the roof
    m.box(5.4, 3.4, STAIR_ROOF - .1, 1.1, .8, 25.6 - STAIR_ROOF + .1, STOCK)        # the stair block's chimney (photos)
    m.box(5.4, 3.4, 25.6, 1.3, 1.0, .12, STONE)
    railing(m, stair, STAIR_ROOF)
    m.box(-4.0, -12.0, REAR_ROOF - .1, 3.0, 2.4, 1.6, STOCK)                          # a lift overrun on the rear block
    # the faience front on Cottage Place: the longest +x-facing edge of the front block
    edges = list(zip(outline, outline[1:] + outline[:1]))
    a, b = max((e for e in edges if outward(*e)[0] > .8 and (e[0][1] + e[1][1]) / 2 > 0), key=lambda e: math.dist(*e))
    faience_front(Front(m, a, b, g))
    # the corner block on Brompton Road: a stucco ground storey under a band, red brick over it; doors and sashes
    for q0, q1 in zip(front, front[1:] + front[:1]):
        nx, ny, length = outward(q0, q1)
        if min(q0[1], q1[1]) > 14.5 and nx > -.7 and length > 1:
            f = Front(m, q0, q1, g)
            f.box(-.02, length + .02, -.05, .08, foot - g + .05, 4.3, STUCCO)
            f.box(-.01, length + .01, -.05, .14, 4.3, 4.55, STUCCO)
            k = int((length - 1.6) // 2.8)
            for j in range(k):
                u = .8 + (length - 1.6) * (j + .5) / k
                f.box(u - .55, u + .55, .04, .1, .15, 2.7, DOOR if j % 2 == 0 else GLAZE, sheen=j % 2 == 1)
    corner = lambda nx, ny, mid: mid[1] > 14.5 and nx > -.7
    windows(m, front, [(g + 5.4, g + 7.3), (g + 8.6, g + 10.6)], 2.6, .5, corner, min_edge=3.5)
    windows(m, front, [(g + 4.4, g + 6.0), (g + 7.6, g + 9.2)], 3.0, .55, lambda nx, ny, mid: nx < -.7, min_edge=6)
    # the rear (military) block: brown brick, a ribbon of windows and rows of sashes
    rows = [(g + 4.4, g + 5.8), (g + 7.6, g + 9.0), (g + 10.6, g + 12.0)]
    windows(m, rear, rows, 2.2, .7, lambda nx, ny, mid: nx > .5 or ny < -.5)
    windows(m, rear, rows, 3.0, .6, lambda nx, ny, mid: nx < -.5, min_edge=8)
    return m


MODELS = {"brompton-road-station": brompton_road_station}
