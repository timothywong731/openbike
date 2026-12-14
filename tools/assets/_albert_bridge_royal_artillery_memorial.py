"""The Royal Artillery Memorial, Hyde Park Corner (Historic England 1231613, grade I): C.S. Jagger and Lionel Pearson, 1921-25.
A Portland stone cruciform pedestal on a stepped platform, the stone BL 9.2-inch howitzer (one third over life size) on top, its
barrel raised over the south arm, Jagger's four bronzes at the arms' ends (the officer south, the shell carrier east, the driver
west, the dead soldier under his greatcoat north) and the four relief friezes on the long sides (60-pounders NE, anti-aircraft SE,
shell spotting and signallers SW, a horse-drawn 13-pounder NW).
Proportions: 43 by 21 ft, 30 ft high (Wikipedia, "Royal Artillery Memorial"), the list entry and look-only Commons photographs
(content/landmarks/SOURCES.md). The bronzes are built here as blocky faceted figures (controller ruling R5, no image pipeline).
Built in a local frame (u along the memorial's long axis, +u south toward the barrel; v across, +v east) on the OSM platform's axis,
then turned into the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import lathe, prism, solid
from urban import KitMesh
from _lettering import inscription

FINISH = {"ram-bronze": "4d4a3e", "ram-stone": "ddd0b8", "ram-relief": "c9bca4", "ram-step": "cfc3ad"}
INSCRIPTIONS = {"royal-artillery-memorial": [
    ("IN PROUD REMEMBRANCE", "NHLE list entry 1231613: the dedication's opening, on the east and west of the projecting arm"),
]}
TOPS = {"royal-artillery-memorial": (23.9, "the howitzer's muzzle: 30 ft (9.1 m) overall over the DTM median 14.85 m OD "
                                             "(Wikipedia, Royal Artillery Memorial); the LiDAR DSM reads 23.8 m OD over the gun "
                                             "and its 35.02 m top is the park's plane trees")}

STONE, RELIEF, STEP, BRONZE = "ram-stone", "ram-relief", "ram-step", "ram-bronze"
RISE = .5          # the platform's top over the ground's median (DSM 15.3-15.4 m OD)
FIG = 2.5 / 1.8    # the bronzes are larger than life: 2.5 m figures


def cross(lu, lv, tu, tv, d=0.0):
    """A Roman cross in plan, counter-clockwise: the long arm +-lu by +-lv, the cross arm +-tu by +-tv, grown by d."""
    lu, lv, tu, tv = lu + d, lv + d, tu + d, tv + d
    return [(lu, -lv), (lu, lv), (tu, lv), (tu, tv), (-tu, tv), (-tu, lv), (-lu, lv), (-lu, -lv), (-tu, -lv), (-tu, -tv),
            (tu, -tv), (tu, -lv)]


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def put(dst, src, ang, du, dv, dz=0.0, k=1.0):
    """src's mesh scaled by k, turned ang about z and moved to (du, dv, dz), appended to dst."""
    c, s = math.cos(ang), math.sin(ang)
    base = len(dst.verts)
    dst.verts += [(du + k * (x * c - y * s), dv + k * (x * s + y * c), dz + k * z) for x, y, z in src.verts]
    dst.faces += [tuple(base + i for i in f) for f in src.faces]
    dst.finishes += src.finishes


def letters(m, words, width, u, v, z, normal, cap=None):
    """Raised letters on a face whose outward normal points at angle normal (local frame), the face through (u, v)."""
    t = KitMesh()
    inscription(t, words, width, 0, z, STONE, cap=cap)
    put(m, t, normal + math.pi / 2, u, v)


# ---- the bronzes (human metres, standing on z = 0, facing +y; put() scales them by FIG) --------------------------------------

def standing(t, coat_hem, arms):
    for x in (-.11, .11):
        t.beam((x, .0, .03), (x, .01, .62), .075, BRONZE, 6)                       # puttees
        t.box(x, .06, -.02, .12, .27, .1, BRONZE)                                   # boots
    lathe(t, 0, 0, [(coat_hem, .27), (.62, .25), (.95, .21)], BRONZE, 8)            # the greatcoat's skirt
    t.rectangular(0, 0, [(.9, .40, .25), (1.3, .44, .27), (1.46, .42, .24)], BRONZE)
    lathe(t, 0, .01, [(1.44, .055), (1.52, .06), (1.56, .1), (1.66, .1), (1.72, .07)], BRONZE, 6)
    lathe(t, 0, .01, [(1.635, .2), (1.665, .19)], BRONZE, 8)                        # the steel helmet's brim
    lathe(t, 0, .01, [(1.66, .12), (1.73, .1), (1.765, .04)], BRONZE, 8)
    for a, b in zip(arms, arms[1:]):
        for side in (-1, 1):
            t.beam((side * a[0], a[1], a[2]), (side * b[0], b[1], b[2]), .055, BRONZE, 5)


def officer():
    t = KitMesh()
    standing(t, .32, [(.25, 0, 1.4), (.27, .03, 1.1), (.21, .12, .92)])
    t.box(-.08, .2, .82, .5, .16, .36, BRONZE)                                      # the greatcoat over his arms
    t.beam((-.25, .2, .9), (-.3, .22, .45), .08, BRONZE, 5)                         # its fall
    return t


def carrier():
    t = KitMesh()
    standing(t, .55, [(.25, 0, 1.4), (.33, .14, 1.16), (.22, .3, 1.08)])
    for x in (-.13, .13):                                                           # the shell panniers on his chest and thighs
        t.box(x, .19, .5, .2, .12, .55, BRONZE)
        for dx in (-.05, .05):
            t.beam((x + dx, .22, 1.0), (x + dx, .22, 1.18), .045, BRONZE, 5, tip=.012)
    return t


def driver():
    t = KitMesh()
    standing(t, .6, [(.24, .04, 1.4), (.3, .12, 1.2), (.18, .26, 1.12)])
    lathe(t, 0, .02, [(.88, .42), (1.2, .33), (1.47, .2)], BRONZE, 10)              # the cape over his shoulders
    t.box(.11, .03, .05, .17, .17, .45, BRONZE)                                     # the leg iron on his right boot
    t.beam((-.18, .26, 1.12), (-.3, .45, 1.55), .02, BRONZE, 4)                     # the whip's stock
    return t


def dead():
    """Lying along x, the greatcoat thrown over him head to shins, the helmet on his chest, the boots out at the foot."""
    t = KitMesh()

    def ring(x, w, h):
        return [(x, -w, -.02), (x, w, -.02), (x, w, h * .6), (x, w * .5, h), (x, -w * .5, h), (x, -w, h * .6)]

    solid(t, [ring(*r) for r in ((-.72, .13, .12), (-.4, .19, .17), (-.05, .25, .21), (.3, .27, .25), (.55, .24, .22),
                                (.66, .13, .15), (.9, .11, .12))], BRONZE)
    lathe(t, .25, 0, [(.22, .17), (.27, .16), (.33, .1), (.355, .04)], BRONZE, 8)   # the helmet on his chest
    for y in (-.08, .08):
        t.beam((-.7, y, .03), (-.88, y, .03), .06, BRONZE, 5)
        t.box(-.9, y, .0, .07, .1, .2, BRONZE)
    t.box(.05, -.26, -.22, .7, .06, .24, BRONZE)                                      # the coat's hem hanging over the ledge
    return t


# ---- the relief friezes ------------------------------------------------------------------------------------------------------

def frieze(m, u0, u1, side, z0, z1, scene):
    """Low relief on the long arm's side (side +1 east, -1 west) between u0 and u1: gunners, guns, wheels and horses, standing a
    little proud of the wall face at v = side * WALL and sunk into it behind."""
    wall = 1.95
    at = lambda s: u0 + (u1 - u0) * s
    zt = lambda t: z0 + (z1 - z0) * t
    v = lambda d: side * (wall + .04 + d)

    def man(s, lean=0.0, h=.85):
        m.beam((at(s), v(0), zt(.04)), (at(s + lean), v(0), zt(h)), .17, RELIEF, 6)
        m.box(at(s + lean), v(.0), zt(h) - .02, .24, .24, .26, RELIEF)

    def wheel(s, t, r):
        m.beam((at(s), v(-.04), zt(t)), (at(s), v(.1), zt(t)), r, RELIEF, 8)

    def barrel(s0, t0, s1, t1, r=.1):
        m.beam((at(s0), v(0), zt(t0)), (at(s1), v(0), zt(t1)), r, RELIEF, 6)

    lo, hi = sorted((v(-.05), v(.04)))
    prism(m, rect(u0 - .1, u1 + .1, lo, hi), z0 - .08, z1 + .08, RELIEF)        # the panel, a little proud of the ashlar
    if scene == "60-pounders":
        wheel(.42, .25, .42), barrel(.42, .32, .95, .75), man(.05, .05), man(.18, .08), man(.3, .1, .7), man(.6, -.05),
        man(.72, -.04, .75), man(.88)
    elif scene == "anti-aircraft":
        barrel(.45, .2, .55, .95, .11), wheel(.45, .18, .3), man(.2, .1), man(.75, -.08), man(.9, -.05, .7)
        for i in range(3):
            m.beam((at(.05 + i * .06), v(0), zt(.04)), (at(.05 + i * .06), v(0), zt(.24)), .07, RELIEF, 5)   # shells
    elif scene == "signallers":
        man(.06), man(.18, .05), man(.32, .1, .7), man(.66), man(.8, -.06), man(.93, -.03, .6)
        for ds in (-.04, .04):
            m.beam((at(.5 + ds), v(0), zt(.04)), (at(.5), v(0), zt(.62)), .04, RELIEF, 4)                   # the spotter's tripod
        barrel(.47, .64, .56, .7, .07)
    else:   # a horse-drawn 13-pounder coming into action
        for s0 in (.08, .38):
            m.beam((at(s0), v(0), zt(.5)), (at(s0 + .22), v(0), zt(.55)), .2, RELIEF, 6)                     # a horse's barrel
            m.beam((at(s0 + .2), v(0), zt(.55)), (at(s0 + .27), v(0), zt(.8)), .1, RELIEF, 5)                # neck and head
            for ds, dt in ((.01, 0), (.07, .02), (.17, -.02), (.21, .03)):
                m.beam((at(s0 + ds), v(0), zt(.45)), (at(s0 + ds + dt), v(0), zt(.04)), .05, RELIEF, 4)
            man(s0 + .1, .02, .95)
        wheel(.78, .24, .34), barrel(.72, .3, .98, .38, .08), man(.9, -.03)


# ---- the memorial --------------------------------------------------------------------------------------------------------------

def royal_artillery_memorial(p):
    out = [tuple(q) for q in p["outline"]]
    (ax, ay), (bx, by) = out[1], out[2]                      # the platform's long south-west edge, run toward the south end
    ang = math.atan2(by - ay, bx - ax)
    cx, cy = sum(q[0] for q in out) / 4, sum(q[1] for q in out) / 4
    half_u = (math.dist(out[1], out[2]) + math.dist(out[3], out[0])) / 4
    half_v = (math.dist(out[0], out[1]) + math.dist(out[2], out[3])) / 4
    g, base = p["ground"], p["ground_min"] - .1
    P = g + RISE                                             # the platform's top (DSM 15.3-15.4 m OD), level

    # The platform (DSM): level to the OSM edge on the north and west, two steps down to the road on the east, and on the south the
    # lower 1949 forecourt with the Second World War tablets. The OSM outline itself goes down to the lowest ground.
    plat, world = KitMesh(), KitMesh()
    prism(world, out, base, P - .62, STEP)
    for d, foot, top in ((.4, P - .7, P - .3), (0, P - .4, P)):
        prism(plat, rect(-half_u + .2 - d / 4, 6.3 + d, -half_v + .2 - d / 4, 3.5 + d), foot, top, STEP)
    for v0 in (-2.4, -.6, 1.2):
        prism(plat, rect(7.4, 9.0, v0, v0 + 1.2), P - .64, P - .56, BRONZE)

    m = KitMesh()   # the memorial, about its own centre: the DSM's mass sits 2 m north and 0.7 m west of the platform's
    # The cruciform pedestal: base course with its chamfered cap, the relief storey, a band, the countries course, the upper stage
    solid(m, [[(u, v, P - .03) for u, v in cross(6.1, 2.3, 1.8, 2.85)], [(u, v, P + .85) for u, v in cross(6.1, 2.3, 1.8, 2.85)],
              [(u, v, P + .95) for u, v in cross(6.1, 2.3, 1.8, 2.85, -.1)]], STONE)
    prism(m, cross(5.3, 1.95, 1.6, 2.4), P + .92, P + 2.9, STONE)
    solid(m, [[(u, v, P + 2.88) for u, v in cross(5.3, 1.95, 1.6, 2.4, .1)],
              [(u, v, P + 3.06) for u, v in cross(5.3, 1.95, 1.6, 2.4, .1)]], RELIEF)
    prism(m, cross(4.9, 1.85, 1.5, 2.3), P + 3.04, P + 3.76, STONE)
    prism(m, rect(-4.3, 4.3, -1.7, 1.7), P + 3.74, P + 4.26, STONE)
    prism(m, rect(-1.4, 1.4, -2.15, 2.15), P + 3.72, P + 4.75, STONE)        # the projecting arm's dedication block
    prism(m, rect(-1.48, 1.48, -2.23, 2.23), P + 4.73, P + 4.85, RELIEF)
    prism(m, rect(-1.0, 2.8, -1.3, 1.3), P + 4.2, P + 4.79, STONE)           # the gun deck over the south arm

    # The figures' blocks at the arms' ends
    prism(m, rect(5.95, 7.15, -.8, .8), P - .06, P + 1.0, STONE)
    for s in (-1, 1):
        prism(m, rect(-.8, .8, *sorted((s * 2.75, s * 3.85))), P - .06, P + 1.0, STONE)
    prism(m, rect(-7.3, -5.95, -1.5, 1.5), P - .06, P + .82, STONE)
    put(m, officer(), -math.pi / 2, 6.55, 0, P + 1.0, FIG)
    put(m, carrier(), 0, 0, 3.3, P + 1.0, FIG)
    put(m, driver(), math.pi, 0, -3.3, P + 1.0, FIG)
    put(m, dead(), -math.pi / 2, -6.93, 0, P + .82, FIG)

    # The friezes and the lettering
    for u0, u1, side, scene in ((-5.0, -1.9, 1, "60-pounders"), (1.9, 5.0, 1, "anti-aircraft"),
                                (1.9, 5.0, -1, "signallers"), (-5.0, -1.9, -1, "13-pounder")):
        frieze(m, u0, u1, side, P + 1.12, P + 2.72, scene)
    # Lettering costs about 200 triangles a glyph, so only the dedication's first line on each face of the projecting arm;
    # "HERE WAS A ROYAL FELLOWSHIP OF DEATH", the countries and the rest of the dedication are under 0.1 m high on the stone
    # and do not read from the carriageway.
    for s in (-1, 1):
        letters(m, "IN PROUD REMEMBRANCE", 2.5, 0, s * 2.15, P + 4.4, s * math.pi / 2)

    # The howitzer, in stone, a third over life size: bed, earth box, carriage cheeks, handwheels, the cradle with its recuperator
    # and buffers, and the barrel raised 42 degrees over the south arm (DSM: its muzzle 4 m south of the centre at 23.8 m OD)
    D = P + 4.83
    prism(m, rect(-.8, 2.4, -.95, .95), D - .06, D + .35, STONE)
    prism(m, rect(2.0, 2.7, -.9, .9), D - .04, D + .85, STONE)                  # the earth box
    for s in (-1, 1):
        sec = [(-.7, D + .3), (2.2, D + .3), (1.95, D + 1.6), (.5, D + 1.55)]
        v0, v1 = s * .55, s * .85
        solid(m, [[(u, v0, z) for u, z in sec], [(u, v1, z) for u, z in sec]], STONE)
        m.beam((.55, s * .8, D + .95), (.55, s * 1.12, D + .95), .36, STONE, 10)   # elevating and traversing handwheels
        m.beam((1.6, s * .8, D + .7), (1.6, s * 1.05, D + .7), .22, STONE, 8)
    el = math.radians(42)
    du, dz = math.cos(el), math.sin(el)
    nu, nz = -dz, du                                          # square to the barrel, upward
    tu, tz = 1.5, D + 1.28                                    # the trunnions
    at = lambda t, o=0.0: (tu + du * t + nu * o, tz + dz * t + nz * o)
    m.beam((tu, -.75, tz), (tu, .75, tz), .2, STONE, 8)
    a, b = at(-.9, -.3), at(1.9, -.3)
    m.beam((a[0], 0, a[1]), (b[0], 0, b[1]), .62, STONE, 4)                     # the cradle
    a, b = at(-.9, .55), at(1.0, .55)
    m.beam((a[0], 0, a[1]), (b[0], 0, b[1]), .3, STONE, 4)                      # the cradle's top over the barrel
    for t0, t1, r in ((-1.5, -.5, .5), (-.6, 1.2, .44), (1.1, 3.0, .36), (2.95, 3.2, .4)):
        a, b = at(t0), at(t1)
        m.beam((a[0], 0, a[1]), (b[0], 0, b[1]), r, STONE, 12)
    for s in (-1, 1):
        a, b = at(-.7, .42), at(1.4, .42)
        m.beam((a[0], s * .34, a[1]), (b[0], s * .34, b[1]), .12, STONE, 8)     # the recoil buffers

    put(plat, m, 0, -2.0, -.7)
    put(world, plat, ang, cx, cy)
    return world


MODELS = {"royal-artillery-memorial": royal_artillery_memorial}
