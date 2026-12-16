"""Old Billingsgate, the fish market on Lower Thames Street (Horace Jones, 1872-75; Historic England 1358911, grade II; OSM way
145631775).

python tools/assets/build_assets.py cityeast_old_billingsgate

Jones's market in yellow stock brick with Portland stone dressings, in a French seventeenth-century manner. The road front: a
round-arched arcade, five bays either side of a three-bay stone centrepiece whose pediment carries a seated Britannia (stylised here
as a faceted block figure with her shield and trident), one storey of sashes over the arcade, and raised end blocks with rusticated
stone ground floors and steep slate mansards with round dormers. The river front: a thirteen-arch arcade under two storeys of sashes
and a curved lead mansard with stone dormers (a larger one at the centre), between end blocks of four and a half storeys with
balustraded tops, bell roofs and lanterns. Between them the market hall's ridged roofs and its long central lantern.

Built in the building's frame: u along the river front (6 degrees clockwise of the survey's x, +u east), v across (+v north to Lower
Thames Street), z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_cityeast_survey.json
and DSM probes in this frame): the street and the river walk at 5-6 m OD; the road range's roof at 18 m OD, its end blocks' mansards
22; the river range's mansard 22, its end blocks' roofs 26-27 and the lanterns' tips 29.6 (the DSM top); the hall's ridges about 19
with a north-south lantern to 22 and an east range to 21.5. The bay counts and the arcade's, sashes' and dormers' proportions are from
the list entry and look-only Wikimedia Commons photographs ("North Face of Old Billingsgate Market (01).jpg", "Northwest Corner of Old
Billingsgate Market.jpg", "Old Billingsgate from the Thames - geograph.org.uk - 8208104.jpg"); the storey heights between the LiDAR's
levels and Britannia's height are estimated. No lettering.

Lane rule: every wall stands 0.35 m inside the OSM outline, so nothing below 2.3 m reaches past it (guard()).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import GLASS, feat, gable_x, gable_y, guard, plinth, rect, run, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "old-billingsgate"
INSCRIPTIONS = {}
FINISH = {"ob-brick": "e0b462", "ob-stone": "dccfb6", "ob-slate": "897f80", "ob-lead": "aaa7b0", "ob-granite": "a8a397",
          "ob-figure": "a39c8c", "ob-blind": "6d6358"}
BRICK, STONE, SLATE, LEAD, GRANITE, FIGURE, BLIND = FINISH
TH = math.radians(-6.0)
STREET = 5.0                       # the survey's ground_min: the guard checks everything below 7.3 m OD
G = 6.15                           # the plinth's top: the pavement line the walls rise from
PI = math.pi
# the wall faces, 0.35 m inside the outline
VN, VS, UW, UE = 28.85, -29.1, -26.6, 26.88
NWW = -32.4                        # the north-west end block's west face (it stands out past the hall's west wall)
_k = [0]


def foot():
    """Each solid's foot a little lower than the last: buried in the plinth, never coplanar with another's."""
    _k[0] += 1
    return 5.4 + .013 * _k[0]


def wbox(m, u0, u1, v0, v1, z1, color=BRICK):
    box(m, u0, u1, v0, v1, foot(), z1, color)


def face(side):
    """A wall face: (point at t along it, outward normal angle)."""
    return {"n": (lambda t: (t, VN), PI / 2), "s": (lambda t: (t, VS), -PI / 2), "e": (lambda t: (UE, t), 0.0),
            "w": (lambda t: (UW, t), PI)}[side]


def row(m, f, ts, z0, z1, w, kind="square", **kw):
    at, ang = f
    for t in ts:
        window(m, at(t), ang, w, z0, z1, kind, STONE, **kw)


def band(m, f, t0, t1, z0, z1, out=.1):
    at, ang = f
    feat(m, at((t0 + t1) / 2), ang, rect(-abs(t1 - t0) / 2, abs(t1 - t0) / 2, z0, z1), -.05, out, STONE)


def arcade(m, f, ts, w, apex, key=True):
    """Round arches on stone piers, the iron-and-glass infill at the back of each, a keystone at each crown."""
    at, ang = f
    for t in ts:
        window(m, at(t), ang, w, G + .03, apex, "round", STONE, fw=.28, proud=.14, depth=.3, sill=False, foot=.05, n=5)
        if key:
            feat(m, at(t), ang, [(-.22, apex - .1), (.22, apex - .1), (.3, apex + .55), (-.3, apex + .55)], -.05, .24, STONE)


def bays(a, b, k):
    return [a + (b - a) * (i + .5) / k for i in range(k)]


def dormer(m, u, w, z0, z1, big=False):
    """A stone dormer on the river mansard: a box out of the slope, its sash (round-headed at the centre) and a pediment."""
    v0 = VS - .1
    box(m, u - w / 2, u + w / 2, v0, v0 + 2.6, z0, z1, STONE)
    window(m, (u, v0), -PI / 2, w * (.46 if big else .5), z0 + .3, z1 - .25, "round" if big else "square", STONE, fw=.1,
           proud=.08, depth=.08, sill=False)
    slab_y(m, [(u - w / 2 - .12, z1 - .02), (u + w / 2 + .12, z1 - .02), (u, z1 + (.9 if big else .55))], v0 - .1, v0 + 2.5, STONE)


def oculus(m, a, b, r=.3):
    """A round window: a glazed disc from a to b (the Heritage Window glazing)."""
    n = len(m.finishes)
    m.beam(a, b, r, GLASS, 10)
    m.finishes[n:] = [(GLASS, True)] * (len(m.finishes) - n)


def britannia(m, u, v, z):
    """Britannia seated on the pediment's apex, stylised: pedestal, throne and robe, torso, helmeted head, shield and trident."""
    box(m, u - .85, u + .85, v - .6, v + .6, z - .6, z + .7, STONE)                          # the pedestal
    lathe(m, u, v, [(z + .68, .7), (z + 1.6, .62), (z + 1.62, .46), (z + 2.5, .34), (z + 2.6, .22)], FIGURE, 8)  # robe, torso
    lathe(m, u, v - .04, [(z + 2.56, .17), (z + 2.95, .17), (z + 3.15, .07)], FIGURE, 6)       # the head and helmet
    m.beam((u + .62, v + .05, z + 1.25), (u + .74, v + .05, z + 1.25), .5, FIGURE, 10)        # the shield at her side
    m.beam((u - .25, v - .05, z + 2.25), (u - .72, v - .08, z + 2.9), .07, FIGURE, 4)         # the raised arm
    m.beam((u - .76, v - .1, z + .66), (u - .76, v - .1, z + 4.2), .05, FIGURE, 4)            # the trident's shaft
    for du in (-.16, 0, .16):
        m.beam((u - .76 + du, v - .1, z + 3.95), (u - .76 + du, v - .1, z + 4.5), .035, FIGURE, 4)
    m.beam((u - .94, v - .1, z + 3.95), (u - .58, v - .1, z + 3.95), .04, FIGURE, 4)


def road_front(m):
    """Lower Thames Street: the north range, its centrepiece and the raised end blocks."""
    wbox(m, -25.6, 20.4, 22.6, VN, 16.25)
    n = face("n")
    left, right = bays(-25.4, -7.75, 5), bays(2.55, 20.2, 5)
    arcade(m, n, left + right, 2.5, 11.1)
    band(m, n, -25.42, 20.22, 11.95, 12.25)                                                  # the sill band
    row(m, n, left + right, 12.85, 15.0, 1.05, fw=.17)
    band(m, n, -25.42, 20.22, 15.55, 16.3, .3)                                              # the cornice
    gable_x(m, -25.6, 20.4, 22.6, VN, 16.2, 18.45, SLATE, ov=.32)
    # the centrepiece: stone, three arches between pilasters, three sashes, entablature, pediment, Britannia
    box(m, -7.6, 2.4, 28.5, 29.9, foot(), 16.45, STONE)
    c = (lambda t: (t, 29.9), PI / 2)
    mids = bays(-7.6, 2.4, 3)
    arcade(m, c, mids, 2.2, 10.9, key=False)
    for t in (-7.4, -4.27, -.93, 2.2):
        feat(m, (t, 29.9), PI / 2, rect(-.22, .22, G, 15.9), -.05, .2, STONE)              # the pilasters
    row(m, c, mids, 12.7, 15.0, 1.1, fw=.17)
    box(m, -7.75, 2.55, 28.45, 30.08, 16.4, 16.95, STONE)                                  # the entablature
    slab_y(m, [(-7.85, 16.9), (2.65, 16.9), (-2.6, 19.55)], 28.4, 30.06, STONE)            # the pediment
    britannia(m, -2.6, 29.15, 19.45)
    for t in (-7.05, 1.85):                                                                # the seated figures at its feet
        box(m, t - .45, t + .45, 29.0, 29.85, 16.87, 17.3, STONE)
        lathe(m, t, 29.42, [(17.28, .4), (17.9, .34), (18.0, .22), (18.4, .17), (18.55, .05)], FIGURE, 6)
    # the raised end blocks: rusticated stone below, brick with stone pilasters above, a steep slate mansard with round dormers
    for u0, u1, side, ang in ((NWW, -25.4, NWW, PI), (20.2, UE + .02, UE + .02, 0.0)):
        box(m, u0 - .02, u1 + .02, 22.56, VN + .04, foot(), 12.05, STONE)
        for z in (7.9, 9.9):                                                               # rustication joints
            box(m, u0 - .06, u1 + .06, 22.52, VN + .08, z, z + .08, STONE)
        wbox(m, u0, u1, 22.58, VN + .02, 18.75)
        nf, sf = (lambda t: (t, VN + .02), PI / 2), (lambda t: (side, t), ang)
        us, vs = bays(u0, u1, 2), bays(22.6, VN, 2)
        row(m, (lambda t: (t, VN + .04), PI / 2), us, 7.2, 10.6, 1.3, pane=BLIND, fw=.12, sill=False)   # on the stone
        row(m, (lambda t: (side + (.02 if ang else -.02), t), ang), vs, 7.2, 10.6, 1.3, pane=BLIND, fw=.12, sill=False)
        for f, ts in ((nf, us), (sf, vs)):
            row(m, f, ts, 12.6, 14.8, 1.0, fw=.17)
            row(m, f, ts, 15.8, 18.0, 1.0, fw=.17)
        for uu, vv in ((u0, VN), (u1, VN), (u0, 22.6), (u1, 22.6), ((u0 + u1) / 2, VN)):  # the pilasters
            box(m, uu - .25, uu + .25, vv - .25, vv + .25, 12.0, 18.6, STONE)
        cu, cv, W, D = (u0 + u1) / 2, (22.58 + VN) / 2, u1 - u0, VN - 22.58
        m.rectangular(cu, cv, [(18.55, W + .5, D + .5), (19.05, W + .5, D + .5), (19.06, W + .1, D + .1), (21.9, W - 2.2, D - 2.2),
                               (22.35, W - 2.6, D - 2.6)], SLATE)
        lathe(m, cu, VN - .4, [(19.0, .55), (20.6, .5), (21.3, .3), (21.6, .08)], STONE, 6)    # the round dormer, north
        oculus(m, (cu, VN - .4, 20.15), (cu, VN + .2, 20.15))
        for uu, vv in ((u0 - .05, VN + .05), (u1 + .05, VN + .05), (u0 - .05, 22.58), (u1 + .05, 22.58)):
            lathe(m, uu, vv, [(19.0, .2), (19.4, .26), (19.75, .14), (19.95, .03)], STONE, 6)  # the urns


def river_front(m):
    """The Thames: the thirteen-arch range under a curved lead mansard, between end blocks with bell roofs and lanterns."""
    wbox(m, -18.6, 18.9, VS, -20.5, 19.0)
    s = face("s")
    mids = bays(-18.4, 18.7, 13)
    arcade(m, s, mids, 2.15, 10.7)
    band(m, s, -18.42, 18.72, 11.35, 11.7)
    row(m, s, mids, 12.3, 14.4, .95, fw=.14)
    band(m, s, -18.42, 18.72, 14.8, 15.0, .06)
    row(m, s, mids, 15.3, 17.3, .95, fw=.14)
    band(m, s, -18.42, 18.72, 18.25, 18.85, .35)                                            # the cornice
    W, D = 37.4, VS - -20.5
    m.rectangular(.15, (VS - 20.5) / 2, [(18.8, W + .4, -D + .5), (19.6, W - .3, -D - .3), (20.8, W - 1.6, -D - 1.6),
                                          (21.6, W - 3.0, -D - 3.0), (21.95, W - 4.2, -D - 4.2)], LEAD)
    for k in (1, 3, 5, 7, 9, 11):
        dormer(m, mids[k], 1.3, 19.15, 20.8)
    dormer(m, mids[6], 2.4, 19.1, 21.4, big=True)
    for u0, u1, side in ((UW - .02, -18.4, "w"), (18.7, UE + .04, "e")):
        wbox(m, u0, u1, VS - .02, -20.48, 22.6)
        sf = (lambda t: (t, VS - .02), -PI / 2)
        of = (lambda t, x=(u0 if side == "w" else u1): (x, t), PI if side == "w" else 0.0)
        bf = (lambda t: (t, -20.48), PI / 2)
        us, vs = bays(u0, u1, 3), bays(VS, -20.5, 3)
        for f, ts in ((sf, us), (of, vs)):
            row(m, f, ts, 6.9, 8.7, .9, fw=.14)
            row(m, f, ts, 9.4, 10.95, .9, fw=.14)
            row(m, f, ts, 12.3, 14.4, .95, fw=.14)
            row(m, f, ts, 15.3, 17.3, .95, fw=.14)
        for f, ts in ((sf, us), (of, vs)) + (((bf, us),) if side == "w" else ()):   # the east one's back is under the roofs
            row(m, f, ts, 19.4, 21.3, .95, fw=.14)
        for uu in (u0, u1):                                                                # the quoins
            for vv in (VS - .02, -20.48):
                box(m, uu - .3, uu + .3, vv - .3, vv + .3, foot(), 22.1, STONE)
        cu, cv, Wp, Dp = (u0 + u1) / 2, (VS - 20.48) / 2, u1 - u0, -20.48 - VS
        box(m, u0 - .35, u1 + .35, VS - .37, -20.13, 22.05, 22.5, STONE)                  # the cornice
        box(m, u0 - .1, u1 + .1, VS - .12, -20.38, 22.45, 23.25, STONE)                   # the balustrade
        m.rectangular(cu, cv, [(23.2, Wp - .5, Dp - .5), (24.3, Wp - 1.0, Dp - 1.0), (25.4, Wp - 2.4, Dp - 2.4), (26.3, Wp - 4.3, Dp - 4.3),
                               (26.7, Wp - 5.6, Dp - 5.6)], LEAD, bevel=.6)
        for f, o in ((-PI / 2, (cu, VS + .4)), (PI if side == "w" else 0.0, (u0 + .4 if side == "w" else u1 - .4, cv))):
            c, sn = math.cos(f), math.sin(f)                                               # round dormers on the bell roof
            lathe(m, o[0] - c * .3, o[1] - sn * .3, [(23.15, .5), (24.6, .46), (25.05, .25), (25.3, .05)], STONE, 6)
            oculus(m, (o[0] - c * .3, o[1] - sn * .3, 24.0), (o[0] + c * .32, o[1] + sn * .32, 24.0), .26)
        lathe(m, cu, cv, [(26.6, .95), (27.9, .95), (27.95, 1.1), (28.15, 1.1), (28.2, .9), (28.8, .45), (29.0, .12)], LEAD, 8)
        m.beam((cu, cv, 28.95), (cu, cv, 29.6), .05, STONE, 4)                             # the fish vane's staff
        m.beam((cu - .5, cv, 29.35), (cu + .5, cv, 29.35), .09, STONE, 4)


def hall_and_sides(m):
    """The market hall between the fronts: its side walls, the east range, the ridged roofs and the central lantern."""
    wbox(m, UW, 20.8, -20.7, 22.7, 16.6)
    row(m, face("w"), bays(-20.0, 22.0, 11), 12.0, 15.2, 1.2, "round", fw=.17)
    wbox(m, 20.6, UE, -20.7, 22.8, 18.35)
    e = face("e")
    vs = bays(-20.3, 22.4, 12)
    row(m, e, vs, 6.9, 10.2, 1.2, "round", fw=.17)
    row(m, e, vs, 11.9, 13.9, .95, fw=.14)
    row(m, e, vs, 14.9, 16.9, .95, fw=.14)
    band(m, e, -20.4, 22.5, 17.6, 18.4, .25)
    gable_y(m, -20.7, 22.75, 20.6, UE, 18.3, 21.55, SLATE, ov=.25)
    edges = [-20.5 + 43.1 * k / 6 for k in range(7)]
    for k, (v0, v1) in enumerate(zip(edges, edges[1:])):                                    # the hall's east-west ridges
        gable_x(m, UW - .1 - .01 * k, 20.62, v0, v1, 16.55 - .003 * k, 19.05, SLATE, ov=0)
    box(m, -6.6, -1.4, -20.3, 22.3, 18.2, 21.0, GLASS, sheen=True)                     # the central lantern
    gable_y(m, -20.5, 22.5, -6.6, -1.4, 20.95, 22.05, SLATE, ov=.3)


def build(p):
    m = KitMesh()
    plinth(m, to_uv([tuple(q) for q in p["outline"]], TH), p["ground_min"] - .3, G, GRANITE)
    road_front(m)
    river_front(m)
    hall_and_sides(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
