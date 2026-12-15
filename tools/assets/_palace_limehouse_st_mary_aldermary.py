"""St Mary Aldermary, Queen Victoria Street at Watling Street (Historic England 1079145, grade I): the Wren office's Gothic
rebuilding of 1679-82 round the surviving tower, the tower's top stages and pinnacles finished 1701-04. Portland stone.
The south-west tower (+v here, towards Queen Victoria Street, its west face on Bow Lane): square, clasped at each corner by an
octagonal turret panelled in tiers its full height, the turrets rising past an openwork quatrefoil parapet into tall octagonal
pinnacles with gablets at their foot, ogee spirelets and gilt flame finials; pointed windows in three stages, two-light belfry
openings on all four faces, the west doorway. The aisled body runs east behind it: six bays, buttresses with small pinnacles,
battlemented aisle and clerestory parapets, the clerestory over lean-to aisle roofs, the great west window on Bow Lane.
Proportions: the list entry ("aisled body of six bays, clerestory, very short chancel and south-west tower", Portland stone), Allen's
History and Antiquities of London vol. 3, 1827 ("an octangular turret attached to each of the angles", "pierced with open
quaterfoils"), the EA LiDAR DSM (pinnacle tips 54.6 m, clerestory 29-30 m, aisles 24-25 m OD) and look-only Commons photographs
(content/landmarks/SOURCES.md). The stages, window heights, parapet and the pinnacles' share of the tower (a quarter: from 44.4 m)
are scaled off the Geograph photograph from Queen Victoria Street, whose verticals are corrected.
Built in a local frame squared to the OSM outline's long walls (u along the nave, +u west; v across, +v south), then turned into
the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges, box, ccw, lathe, pointed, prism, slab_x, slab_y, solid
from urban import KitMesh

FINISH = {"sma-portland": "dcd1bd", "sma-portland-shade": "c3b8a4", "sma-body": "c7bca7", "sma-shadow": "4a443e"}
INSCRIPTIONS = {}

STONE, SHADE, BODY, DARK, PANE = "sma-portland", "sma-portland-shade", "sma-body", "sma-shadow", "window-dark"
TH = math.radians(7.4)   # the long walls' bearing in the survey frame (north wall 7.5, south 7.0 degrees)
TU0, TU1, TV0, TV1 = 12.15, 18.45, 7.3, 13.1     # the tower's square (OSM's outline vertices 3-7, to 0.15 m)
PAR = 44.4               # the turrets' cornice and the parapet's foot
TIP = 54.61              # the pinnacles' gilt finials: the DSM top


def offset(pts, d):
    """A counter-clockwise polygon moved d out (d < 0 in), mitred."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n = []
        for s, t in ((a, p), (p, b)):
            length = math.dist(s, t)
            n.append(((t[1] - s[1]) / length, -(t[0] - s[0]) / length))
        k = d / (1 + n[0][0] * n[1][0] + n[0][1] * n[1][1])
        out.append((p[0] + (n[0][0] + n[1][0]) * k, p[1] + (n[0][1] + n[1][1]) * k))
    return out


def window(m, axis, face, out, c, w, z0, z1, lights=2, transoms=1, surround=SHADE, rise=.6):
    """A pointed window on a wall square to axis ('u': at u = face, 'v': at v = face), out its outward sign: a stone surround,
    the dark glass 0.04 m proud of the wall, mullions and transoms over it."""
    a, b = c - w / 2, c + w / 2
    zs = z1 - rise * w
    slab = slab_y if axis == "v" else slab_x
    for d, n0, n1, color in ((.14, -.06, .03, surround), (0, -.07, .05, PANE)):
        pts = [(a - d, z0 - d), (b + d, z0 - d), (b + d, zs)] + list(reversed(pointed(a - d, b + d, zs, z1 + d, 3))) + [(a - d, zs)]
        slab(m, pts, face + out * n0, face + out * n1, color)

    def bar(s0, s1, h0, h1, d0=-.05, d1=.09):
        n0, n1 = sorted((face + out * d0, face + out * d1))
        if axis == "v":
            box(m, s0, s1, n0, n1, h0, h1, surround)
        else:
            box(m, n0, n1, s0, s1, h0, h1, surround)
    for i in range(1, lights):
        s = a + w * i / lights
        bar(s - .06, s + .06, z0 + .03, zs + .25 * (z1 - zs))
    for j in range(1, transoms + 1):
        zt = z0 + (zs - z0) * j / (transoms + 1)
        bar(a + .05, b - .05, zt - .06, zt + .06, -.04, .075)


def small_pinnacle(m, x, y, z0, half, shaft, spire):
    box(m, x - half, x + half, y - half, y + half, z0, z0 + shaft, STONE)
    lathe(m, x, y, [(z0 + shaft - .03, half * 1.25 * math.sqrt(2)), (z0 + shaft + spire, .02)], STONE, 4)


def turret(m, x, y, base):
    """A corner turret: an octagon panelled in tiers from the ground to the cornice, then its pinnacle: the shaft, eight
    gablets at the spirelet's foot, the ogee spirelet and the gilt flame finial at the DSM top."""
    r = .9
    lathe(m, x, y, [(base - .04, r + .12), (15.4, r + .12), (15.7, r)], SHADE, 8)                  # the plinth and its set-off
    lathe(m, x, y, [(15.6, r), (PAR + .15, r)], STONE, 8)
    for i in range(14):                                                                     # the panel tiers' heads
        z = 17.4 + 2.0 * i
        lathe(m, x, y, [(z, r + .07), (z + .18, r + .07)], SHADE, 8)
    lathe(m, x, y, [(PAR - .1, r + .16), (PAR + .35, r + .16)], SHADE, 8)                   # the cornice ring
    rs = .82
    lathe(m, x, y, [(PAR + .2, rs), (48.9, rs), (50.0, rs * .86), (51.2, rs * .66), (52.3, rs * .45), (53.05, .24),
                    (53.25, .2)], STONE, 8)
    lathe(m, x, y, [(47.55, rs + .07), (47.75, rs + .07)], SHADE, 8)                       # the band under the gablets
    apo = rs * math.cos(math.pi / 8)
    half = rs * math.sin(math.pi / 8) * .92
    for k in range(8):                                                                      # gablets on the eight faces
        a = k * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        tri = [(-half, 47.8), (half, 47.8), (0, 49.6)]
        solid(m, [[(x + (apo + d) * c - t * s, y + (apo + d) * s + t * c, z) for t, z in tri] for d in (-.05, .07)], SHADE)
    lathe(m, x, y, [(53.15, .15), (53.35, .3), (53.8, .38), (54.2, .24), (TIP, .02)], "gilt", 6)


def st_mary_aldermary(p):
    cs, sn = math.cos(TH), math.sin(TH)
    local = lambda q: (q[0] * cs + q[1] * sn, -q[0] * sn + q[1] * cs)
    out = ccw([local(q) for q in p["outline"]])
    G = p["ground"]
    base = p["ground_min"] - .15
    m = KitMesh()

    # ---- the body: the outline without the tower (its corner run into the tower's square) ------------------------------
    i3 = min(range(len(out)), key=lambda i: math.dist(out[i], (14.88, 7.22)))
    i7 = min(range(len(out)), key=lambda i: math.dist(out[i], (12.05, 10.38)))
    body = out[:i3 + 1] + [(14.84, 8.0), (12.7, 10.42)] + out[i7:]    # keeps OSM's corners at the tower's foot
    AT = 24.0                                                                              # the aisle walls' top (DSM 24-25)
    prism(m, offset(body, .06), base, G + .9, SHADE)                                       # the plinth, a touch proud
    prism(m, offset(body, -.08), base + .02, AT, BODY)
    prism(m, offset(body, -.5), AT - .1, AT + .15, "lead-dark")                            # the aisles' flats
    prism(m, offset(body, .04), AT - .05, AT + .55, SHADE)                                 # the parapet ...
    prism(m, offset(body, -.28), AT + .5, AT + .6, "lead-dark")                            # ... its walk behind
    along_edges(m, body, 1.5, .38, .32, 0, AT + .52, AT + 1.05, SHADE, margin=.7,          # ... and battlements
                keep=lambda mid, n: not (mid[0] > 12.0 and mid[1] > 6.5))

    # the clerestory, its battlemented parapet, the low lead roof
    NU0, NU1, NV0, NV1 = -15.9, 14.55, -4.3, 3.55
    box(m, NU0, NU1, NV0, NV1, AT - .3, 29.0, BODY)
    box(m, NU0 - .06, NU1 + .06, NV0 - .06, NV1 + .06, 28.9, 29.45, SHADE)
    along_edges(m, [(NU0, NV0), (NU1, NV0), (NU1, NV1), (NU0, NV1)], 1.5, .38, .3, .03, 29.4, 29.95, SHADE, margin=.6)
    slab_x(m, [(NV0 + .25, 29.3), (NV1 - .25, 29.3), ((NV0 + NV1) / 2, 30.1)], NU0 + .3, NU1 - .3, "lead-dark")
    slab_x(m, [(NV1 - .05, AT + .3), (10.1, AT + .3), (10.1, AT + .45), (NV1 - .05, AT + 1.3)], -12.7, 12.0, "lead-dark")   # lean-tos
    slab_x(m, [(-10.1, AT + .3), (NV0 + .05, AT + .3), (NV0 + .05, AT + 1.3), (-10.1, AT + .45)], -16.0, 12.0, "lead-dark")
    window(m, "u", NU0, -1, (NV0 + NV1) / 2, 2.6, AT + 1.5, 28.5, lights=3, transoms=0)      # the east window over the aisles

    # six bays: aisle windows between buttresses (south and north), clerestory windows over them
    k0, k6 = -12.55, 11.6
    bay = (k6 - k0) / 6
    lines = [k0 + k * bay for k in range(7)]
    # the aisle walls' faces: the walls' prism's south and north edges (the south one runs 0.3 degrees off the frame)
    walls = offset(body, -.08)
    (a0, b0), (a1, b1) = walls[i3 + 3], walls[i3 + 4]
    faces = ((lambda u: b0 + (u - a0) * (b1 - b0) / (a1 - a0), 1), (lambda u: -10.465, -1))
    for wall_at, s in faces:
        for i, u in enumerate(lines):
            wall = wall_at(u)
            if s > 0 and i == 6:
                continue                                                                   # the tower stands there
            lo, hi = sorted((wall - s * .25, wall + s * .75))
            box(m, u - .4, u + .4, lo, hi, base + .01, AT - 1.6, STONE)
            lo, hi = sorted((wall - s * .3, wall + s * .45))
            box(m, u - .36, u + .36, lo, hi, AT - 1.7, AT + .9, STONE)
            small_pinnacle(m, u, wall + s * .2, AT + .85, .24, 1.0, 1.3)
        for a, b in zip(lines, lines[1:]):
            window(m, "v", wall_at((a + b) / 2), s, (a + b) / 2, 2.4, G + 2.8, G + 8.6, lights=3, transoms=1)
            window(m, "v", NV1 if s > 0 else NV0, s, (a + b) / 2, 1.9, AT + 1.5, 28.4, lights=2, transoms=0, rise=.75)
    window(m, "v", -10.465, -1, 13.2, 1.8, G + 2.8, G + 8.6, lights=2, transoms=1)           # the north aisle's west bay

    # the west front on Bow Lane: the great west window over the nave, the north aisle's west window
    west = lambda v: 15.12 - abs(v + 1.33) * (.32 / 8.55 if v > -1.33 else .33 / 9.2)       # the west wall's face (bows out)
    window(m, "u", west(-.4) + .02, 1, -.4, 3.4, G + 3.0, AT - .9, lights=4, transoms=2)
    window(m, "u", west(-7.4) + .02, 1, -7.4, 2.0, G + 3.0, G + 8.4, lights=2, transoms=1)
    window(m, "u", NU1, 1, (NV0 + NV1) / 2, 2.2, AT + 1.5, 28.5, lights=2, transoms=0, rise=.75)   # the clerestory's west window

    # ---- the tower ------------------------------------------------------------------------------------------------------------
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    hu, hv = (TU1 - TU0) / 2, (TV1 - TV0) / 2
    box(m, TU0, TU1, TV0, TV1, base - .03, PAR + .22, STONE)
    box(m, TU0 - .12, TU1 + .12, TV0 - .12, TV1 + .12, base - .05, G + .95, SHADE)          # its plinth
    for z in (G + 7.9, G + 13.4, G + 20.6):                                                 # string courses between the stages
        box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV1 + .1, z, z + .3, SHADE)
    box(m, TU0 - .18, TU1 + .18, TV0 - .18, TV1 + .18, PAR - .35, PAR + .05, SHADE)          # the cornice under the parapet
    # the openwork parapet: a rail, pierced panels between posts, the coping; sky shows through it
    lu0, lu1, lv0, lv1 = TU0 - .1, TU1 + .1, TV0 - .1, TV1 + .1
    for z0, z1 in ((PAR, PAR + .32), (PAR + 1.08, PAR + 1.36)):                              # the rail and the coping, a ring
        box(m, lu0, lu1, lv0, lv0 + .3, z0, z1, SHADE)
        box(m, lu0, lu1, lv1 - .3, lv1, z0, z1, SHADE)
        box(m, lu0 + .02, lu0 + .28, lv0 + .12, lv1 - .12, z0 + .01, z1 - .01, SHADE)
        box(m, lu1 - .28, lu1 - .02, lv0 + .12, lv1 - .12, z0 + .01, z1 - .01, SHADE)
    for along, (a0, a1), fixed in (("u", (TU0, TU1), (lv0 + .05, lv0 + .25)), ("u", (TU0, TU1), (lv1 - .25, lv1 - .05)),
                                   ("v", (TV0, TV1), (lu0 + .05, lu0 + .25)), ("v", (TV0, TV1), (lu1 - .25, lu1 - .05))):
        span0, span1 = a0 + 1.0, a1 - 1.0
        n = 7
        for i in range(n + 1):
            t = span0 + (span1 - span0) * i / n
            if along == "u":
                box(m, t - .09, t + .09, *fixed, PAR + .31, PAR + 1.09, SHADE)
            else:
                box(m, *fixed, t - .09, t + .09, PAR + .3, PAR + 1.1, SHADE)
            if i < n:                                                                       # a quatrefoil's cusps
                c = t + (span1 - span0) / n / 2
                zc = PAR + .7
                if along == "u":
                    box(m, c - .07, c + .07, fixed[0] + .04, fixed[1] - .04, zc - .4, zc - .2, SHADE)
                    box(m, c - .07, c + .07, fixed[0] + .04, fixed[1] - .04, zc + .2, zc + .4, SHADE)
                else:
                    box(m, fixed[0] + .04, fixed[1] - .04, c - .07, c + .07, zc - .4, zc - .2, SHADE)
                    box(m, fixed[0] + .04, fixed[1] - .04, c - .07, c + .07, zc + .2, zc + .4, SHADE)
    box(m, TU0 + .4, TU1 - .4, TV0 + .4, TV1 - .4, PAR + .25, PAR + .45, "lead-dark")        # the roof
    for su in (TU0 + .55, TU1 - .55):
        for sv in (TV0 + .55, TV1 - .55):
            turret(m, su, sv, base)
    # windows: three pointed stages on the south and west faces, the belfry on all four, the west doorway
    for axis, face, sgn, c in (("v", TV1, 1, cu), ("u", TU1, 1, cv)):
        window(m, axis, face, sgn, c, 1.5, G + 9.1, G + 12.6, lights=2, transoms=0, rise=.85)
        window(m, axis, face, sgn, c, 1.7, G + 14.3, G + 19.0, lights=2, transoms=1, rise=.85)
    for axis, face, sgn, c in (("v", TV1, 1, cu), ("u", TU1, 1, cv), ("v", TV0, -1, cu), ("u", TU0, -1, cv)):
        window(m, axis, face, sgn, c, 2.0, G + 21.9, G + 27.4, lights=2, transoms=1, rise=.85)
    window(m, "u", TU1, 1, cv, 1.9, G + .2, G + 4.6, lights=1, transoms=0, rise=.75)
    slab_x(m, [(cv - 1.45, G + 4.45), (cv + 1.45, G + 4.45), (cv, G + 6.0)], TU1 - .05, TU1 + .14, SHADE)   # its hood

    m.verts = [(u * cs - v * sn, u * sn + v * cs, z) for u, v, z in m.verts]
    return m


MODELS = {"st-mary-aldermary": st_mary_aldermary}
