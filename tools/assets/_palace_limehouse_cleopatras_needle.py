"""Cleopatra's Needle, Victoria Embankment (Historic England 1066169, grade I): the pink Aswan granite obelisk of Thutmose III,
erected here in 1878 on a stepped grey granite pedestal on the river wall, its bronze base fittings (the winged corner pieces with
the cartouche and uraei on each face, the cavetto cornice, the rope-moulded corners and the plaques), and G. J. Vulliamy's two bronze
sphinxes (1881) on their own granite pedestals either side, facing the needle.
Sizes: the obelisk 20.88 m (68 ft 6 in; Wikipedia, "Cleopatra's Needle, London"), about 2.4 m square at the foot; the pedestal
18 ft 8 in (5.69 m) high (Muirhead, "London and its Environs", 1927). The sphinxes' places are OSM nodes 12647568724 and 12647568725
(tourism=artwork "Sphynx"), on the river side of the pavement; the stages, fittings and sphinxes are proportioned from look-only
Commons photographs (content/landmarks/SOURCES.md). No hieroglyphs and no plaque lettering.
The survey's DSM reads 7.1 m OD over the pedestal: its 1 m cells miss the shaft altogether, hence TOPS.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import lathe, prism, solid
from urban import KitMesh

FINISH = {"cn-granite": "a3897c", "cn-grey": "aba79d", "cn-grey-dark": "96928a", "cn-bronze": "3b3f39", "cn-tablet": "cfcab9"}
INSCRIPTIONS = {}
TOPS = {"cleopatras-needle": (30.5, "the obelisk 20.88 m (68 ft 6 in; Wikipedia, Cleopatra's Needle, London) on its 18 ft 8 in "
                                    "(5.69 m) pedestal (Muirhead, London and its Environs, 1927) from the river-side landing at "
                                    "3.9 m OD (DTM); the LiDAR DSM misses the shaft and reads 7.1 m OD")}

PINK, GREY, DARK, BRONZE, TABLET = "cn-granite", "cn-grey", "cn-grey-dark", "cn-bronze", "cn-tablet"
LAND = 3.9                 # the river-side landing the pedestal's 18 ft 8 in is measured from (DTM 3.8-3.9 m OD)
FOOT = LAND + 5.69         # the obelisk's foot
HALF0, HALF1 = 1.2, .8     # the shaft's half-width at the foot and at the pyramidion
SHAFT = 18.9               # foot to the pyramidion's base
SPHINXES = ((10.2, .8), (-11.1, .4))   # OSM nodes 12647568724 and 12647568725 in the survey frame


def put(dst, src, ang, du, dv, dz=0.0):
    """src's mesh turned ang about z and moved to (du, dv, dz), appended to dst."""
    c, s = math.cos(ang), math.sin(ang)
    base = len(dst.verts)
    dst.verts += [(du + x * c - y * s, dv + x * s + y * c, dz + z) for x, y, z in src.verts]
    dst.faces += [tuple(base + i for i in f) for f in src.faces]
    dst.finishes += src.finishes


def square(h, z):
    return [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)]


def shaft_half(z):
    return HALF0 - (HALF0 - HALF1) * (z - FOOT) / SHAFT


# ---- the bronze fittings on one face (the face's outward normal +y, about the obelisk's axis) -----------------------------------

# One wing's outline on the face (across from the face's centre, up from the obelisk's foot): flared past the corner at its foot,
# its feathered top at the corner
WING = [(.32, 0), (1.58, 0), (1.5, .06), (1.4, .25), (1.32, .6), (1.28, 1.1), (1.28, 1.6), (1.3, 1.95), (1.27, 2.2),
        (1.17, 2.08), (1.1, 2.14), (1.0, 2.0), (.93, 2.02), (.85, 1.82), (.75, 1.45), (.62, .95), (.5, .5), (.4, .2)]


def face_fittings(k):
    t = KitMesh()
    z0 = FOOT - .03 - .006 * k   # buried in the plinth; staggered so the corner wings' feet are not coplanar
    for side in (1, -1):   # the two wings, swept up from the bronze plinth toward the corners
        pts = [(side * u, h) for u, h in WING]
        solid(t, [[(u, shaft_half(z0 + h) + d, z0 + h) for u, h in pts] for d in (-.04, .16)], BRONZE)
    n = shaft_half(FOOT)
    prism(t, [(-.17, n - .04), (.17, n - .04), (.17, n + .1), (-.17, n + .1)], FOOT - .07, FOOT + 1.2, BRONZE)   # the cartouche
    lathe(t, 0, n + .03, [(FOOT + 1.18, .16), (FOOT + 1.3, .13), (FOOT + 1.36, .05)], BRONZE, 6)
    prism(t, [(-.07, n - .05), (.07, n - .05), (.07, n + .06), (-.07, n + .06)], FOOT + 1.3, FOOT + 1.62, BRONZE)   # its plumes
    for side in (1, -1):   # the uraei either side, rearing
        t.beam((side * .34, n + .02, FOOT - .08), (side * .34, n + .05, FOOT + .85), .07, BRONZE, 6, tip=.05)
        t.beam((side * .34, n + .05, FOOT + .84), (side * .32, n + .14, FOOT + 1.0), .06, BRONZE, 5, tip=.035)
    return t


def die_face(k):
    """A plaque on the die's face k (0 road, 1 the -x side, 2 river, 3 the +x side): bronze, but the crew's tablet on face 3."""
    t = KitMesh()
    w, z0, z1 = (1.05, 6.6, 8.2) if k in (0, 2) else (.85, 6.75, 8.15)
    prism(t, [(-w, 1.58), (w, 1.58), (w, 1.66), (-w, 1.66)], z0, z1, TABLET if k == 3 else BRONZE)
    return t


# ---- the needle ------------------------------------------------------------------------------------------------------------------

def needle(outline):
    m = KitMesh()
    # The pedestal: two stepped courses (the first fills the OSM outline down to the lowest ground), the die's chamfered base, the
    # die with its rope-moulded bronze corners and band, then the bronze cavetto cornice and the plinth the obelisk stands in
    prism(m, outline, 3.79, 5.2, DARK)
    prism(m, [p[:2] for p in square(2.12, 0)], 5.18, 5.88, GREY)
    solid(m, [square(1.9, 5.86), square(1.9, 6.0), square(1.63, 6.17)], GREY)
    prism(m, [p[:2] for p in square(1.6, 0)], 6.15, 8.85, GREY)
    for x, y in ((-1.6, -1.6), (1.6, -1.6), (1.6, 1.6), (-1.6, 1.6)):
        m.beam((x, y, 6.1), (x, y, 8.9), .065, BRONZE, 6)
    solid(m, [square(1.67, 8.8), square(1.67, 8.95), square(1.74, 9.17), square(1.86, 9.36), square(1.94, 9.42),
              square(1.94, 9.5)], BRONZE)
    prism(m, [p[:2] for p in square(1.45, 0)], 9.48, FOOT, BRONZE)
    # The obelisk, the pyramidion's tip worn round
    solid(m, [square(HALF0, FOOT - .05), square(HALF1, FOOT + SHAFT), square(.56, FOOT + 19.75), square(.3, FOOT + 20.45),
              square(.07, FOOT + 20.88)], PINK)
    for k in range(4):
        put(m, face_fittings(k), k * math.pi / 2, 0, 0)
        put(m, die_face(k), k * math.pi / 2, 0, 0)
    return m


# ---- a sphinx (Vulliamy's: lion body, nemes headdress, forepaws out; local, facing +x, on z = 0) ----------------------------------

def sphinx():
    t = KitMesh()

    def ring(x, w, h, lift=0.0):
        return [(x, -w, lift), (x, w, lift), (x, w, lift + h * .55), (x, w * .8, lift + h * .86), (x, w * .38, lift + h),
                (x, -w * .38, lift + h), (x, -w * .8, lift + h * .86), (x, -w, lift + h * .55)]

    solid(t, [ring(*r) for r in ((-2.0, .32, .7, .05), (-1.85, .5, 1.02), (-1.5, .58, 1.14), (-1.0, .55, 1.12),
                                (-.45, .5, 1.06), (.1, .58, 1.2), (.55, .55, 1.3), (.9, .38, .95, .12))], BRONZE)
    for s in (1, -1):
        t.beam((-1.8, s * .5, .48), (-1.05, s * .56, .3), .36, BRONZE, 8, tip=.28)    # the haunches, tucked under
        t.box(-.95, s * .66, -.03, .9, .2, .23, BRONZE)                                     # the hind paws under them
        t.beam((.35, s * .42, .7), (.95, s * .36, .14), .2, BRONZE, 6)                  # the forelegs, out along the plinth
        t.beam((.9, s * .36, .12), (1.8, s * .34, .11), .15, BRONZE, 6)
        t.box(1.88, s * .34, -.04, .32, .3, .24, BRONZE)                                    # the forepaws
    t.beam((-1.98, .2, .28), (-1.6, .62, .1), .07, BRONZE, 5)                           # the tail, round the right flank
    t.beam((-1.6, .62, .1), (-.95, .82, .1), .06, BRONZE, 5, tip=.03)
    # The head: the nemes headdress widening to its lappets, the face, the false beard and the queue behind
    nemes = [((.3, .95), .58, 1.2), ((.38, 1.0), .52, 1.72), ((.45, .96), .38, 1.98), ((.52, .88), .22, 2.08)]
    solid(t, [[(x0, -w, z), (x1, -w, z), (x1, w, z), (x0, w, z)] for (x0, x1), w, z in nemes], BRONZE)
    for s in (1, -1):
        t.box(.98, s * .32, .9, .12, .18, .66, BRONZE)                                  # the lappets on the chest
    t.box(1.03, 0, 1.38, .16, .36, .52, BRONZE)                                         # the face
    t.box(1.13, 0, 1.55, .06, .1, .18, BRONZE)                                          # the nose
    t.beam((1.06, 0, 1.4), (1.1, 0, 1.12), .06, BRONZE, 5)                              # the beard
    t.beam((1.0, 0, 1.92), (1.1, 0, 2.02), .05, BRONZE, 5, tip=.03)                     # the uraeus on the brow
    t.beam((.38, 0, 1.75), (.12, 0, 1.25), .13, BRONZE, 6, tip=.08)                     # the queue
    return t


def sphinx_pedestal(facing, plaque):
    """About its own centre, long along x, the sphinx facing +x (facing 1) or -x (-1): a granite base down to the landing, the
    block, its cap and the sphinx's bronze bed."""
    t = KitMesh()
    prism(t, [(-2.55, -1.4), (2.55, -1.4), (2.55, 1.4), (-2.55, 1.4)], 3.45, 4.9, DARK)
    prism(t, [(-2.35, -1.22), (2.35, -1.22), (2.35, 1.22), (-2.35, 1.22)], 4.88, 5.67, GREY)
    solid(t, [[(-2.45, -1.32, 5.65), (2.45, -1.32, 5.65), (2.45, 1.32, 5.65), (-2.45, 1.32, 5.65)],
              [(-2.52, -1.38, 5.76), (2.52, -1.38, 5.76), (2.52, 1.38, 5.76), (-2.52, 1.38, 5.76)],
              [(-2.4, -1.26, 5.86), (2.4, -1.26, 5.86), (2.4, 1.26, 5.86), (-2.4, 1.26, 5.86)]], GREY)
    prism(t, [(-2.25, -.95), (2.25, -.95), (2.25, .95), (-2.25, .95)], 5.84, 5.94, BRONZE)
    if plaque:   # the 1917 bomb plaque, road side
        prism(t, [(-.7, 1.2), (.7, 1.2), (.7, 1.27), (-.7, 1.27)], 5.0, 5.5, BRONZE)
    put(t, sphinx(), 0 if facing > 0 else math.pi, -.12 * facing, 0, 5.94)
    return t


def cleopatras_needle(p):
    out = [tuple(q) for q in p["outline"]]
    (ax, ay), (bx, by) = out[1], out[0]                          # the road (+y) edge, run toward +x
    ang = math.atan2(by - ay, bx - ax)
    cx, cy = sum(q[0] for q in out) / 4, sum(q[1] for q in out) / 4
    c, s = math.cos(-ang), math.sin(-ang)
    local = [((x - cx) * c - (y - cy) * s, (x - cx) * s + (y - cy) * c) for x, y in out]
    world = KitMesh()
    put(world, needle(local), ang, cx, cy)
    for x, y in SPHINXES:                                        # each faces the needle
        put(world, sphinx_pedestal(-1 if x > 0 else 1, x < 0), 0, x, y)
    return world


MODELS = {"cleopatras-needle": cleopatras_needle}
