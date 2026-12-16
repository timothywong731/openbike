"""St Botolph's Aldgate, Aldgate High Street (George Dance the elder, 1741-44; Historic England 1359143, grade I; OSM way 107740117).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_botolph_aldgate.py

The Georgian church at the fork of Houndsditch and Aldgate High Street, built north-south with its tower at the south end, over the
junction: a brick aisled body with stone quoins, two tiers of windows (segment-headed below, round-arched above), an entablature
and parapet, the gabled north end with its central Venetian window; the brick tower with rusticated quoins, an arched doorway in its
pedimented lower stage, arched and circular openings above, a cornice with urns at its corners, the octagonal clock stage and the
stone obelisk spire; and the low domed lobbies with copper roofs and pedimented doorways either side of the tower. The composition
follows the list entry (britishlistedbuildings.co.uk's copy) and Wikipedia ("St Botolph's Aldgate": brick with projecting quoins,
stone window surrounds and a stone cornice; a square brick tower with rusticated quoins and an obelisk spire; two rows of windows,
above and below the galleries).

Built in the church's frame: u along its axis (56.6 degrees clockwise of the survey's x, +u toward the tower, south-south-east), v
across, z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json and
DSM probes on a 2 m grid): the ground at 15.6-16 m OD at the north end, rising to 17-18 by the tower; the body u -15.4..9.3 by v
-9.9..10.2, its parapet at about 30 and its ridge at 33 m OD; the lobbies at about 25; the spire's top 63.0 m OD (the DSM's maximum,
over the tower near u 11.5). The tower's plan (7 m square, centred on the outline's projecting south front), the stage heights, the
window counts, the clock stage and the urns are guessed. No lettering; the clock faces are blank discs.

Lane rule: every wall stands inside the outline, so the windows, quoins, cornices and doorcases (at most 0.3 m proud) stay in;
Aldgate High Street's centreline is 39 m away.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-botolph-aldgate"
INSCRIPTIONS = {}
FINISH = {"bo-brick": "a9674d", "bo-stone": "e2d7c1", "bo-shade": "c9bca4", "bo-lead": "8a8790", "bo-copper": "6f9d8a",
          "bo-louvre": "4f4840", "bo-white": "ece6d8", "bo-gilt": "d9a52a"}
BRICK, STONE, SHADE, LEAD, COPPER, LOUVRE, WHITE, GILT = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2   # in the axis frame: E is +u (the tower's front), N is +v
TH = math.radians(-56.6)
STREET = 15.61                                 # the lowest ground (the north end)
Z0 = STREET - .3
F = 16.3                                       # the floor
U0, U1, V0, V1 = -15.2, 9.15, -9.6, 9.6        # the body
CORNICE, PARAPET, RIDGE = 28.8, 30.2, 33.2
TU0, TU1, TV0, TV1 = 9.05, 16.05, -3.85, 3.15  # the tower
TC = ((TU0 + TU1) / 2, (TV0 + TV1) / 2)
FRONT = 17.3                                   # the ground at the tower's door
LOBBIES = ((9.0, 15.35, 4.3, 8.5), (9.0, 15.3, -9.55, -4.85))


def quoins(m, u0, u1, v0, v1, z0, z1, h=.55, long=.9, short=.55, p=.05):
    """Rusticated stone quoins up a block's four corners, long and short blocks in turn, p proud."""
    z, k = z0, 0
    while z < z1 - .1:
        top = min(z1, z + h - .04)
        a = long if k % 2 == 0 else short
        for u, su in ((u0, 1), (u1, -1)):
            for v, sv in ((v0, 1), (v1, -1)):
                box(m, *sorted((u - su * p, u + su * a)), *sorted((v - sv * p, v + sv * .32)), z, top, STONE)
                q = p - .015   # a little less proud than the long block, so the two share no plane
                box(m, *sorted((u - su * q, u + su * .32)), *sorted((v - sv * q, v + sv * a)), z + .01, top - .01, STONE)
        z, k = z + h, k + 1


def pediment(m, o, ang, half, z, rise, color=STONE, p=.22):
    feat(m, o, ang, [(-half, z), (half, z), (0, z + rise)], -.05, p, color)
    feat(m, o, ang, rect(-half - .1, half + .1, z - .25, z + .02), -.05, p + .03, color)


def body(m):
    box(m, U0, U1, V0, V1, Z0, CORNICE, BRICK)
    box(m, U0 - .07, U1 + .07, V0 - .07, V1 + .07, Z0 - .01, F + .45, SHADE)              # the plinth
    quoins(m, U0, U1, V0, V1, F + .45, CORNICE - .4)
    box(m, U0 - .2, U1 + .2, V0 - .2, V1 + .2, CORNICE - .4, CORNICE + .02, STONE)          # the entablature
    box(m, U0 - .28, U1 + .28, V0 - .28, V1 + .28, CORNICE, CORNICE + .3, SHADE)
    for v0, v1 in ((V0, V0 + .4), (V1 - .4, V1)):                                           # the parapet on the long sides
        box(m, U0 + .02, U1 - .02, v0 + .02, v1 - .02, CORNICE + .28, PARAPET, BRICK)
        box(m, U0 - .03, U1 + .03, v0 - .05, v1 + .05, PARAPET - .02, PARAPET + .16, STONE)
    slab_x(m, [(V0 + .3, CORNICE + .25), (V1 - .3, CORNICE + .25), (0, RIDGE)], U0 + .5, U1 - .1, LEAD)
    # the gabled north end: a brick gable with its stone coping and the cornice returned as a pediment
    slab_x(m, [(V0 + .1, CORNICE + .25), (V1 - .1, CORNICE + .25), (0, RIDGE + .2)], U0 + .02, U0 + .55, BRICK)
    for a, e in ((V0 - .2, .08), (V1 + .2, -.08)):
        slab_x(m, [(a, CORNICE + .1), (e, RIDGE + .1), (e, RIDGE + .45), (a, CORNICE + .45)], U0 - .2, U0 + .6, STONE)
    # two tiers on the long sides: segment-headed below (a keystone), round-arched above
    for u in (-12.2, -7.6, -3.0, 1.6, 6.2):
        for v, ang in ((V0, S), (V1, N)):
            window(m, (u, v), ang, 1.7, 18.0, 21.0, "square", STONE, fw=.2, proud=.1, depth=.12)
            feat(m, (u, v), ang, [(-.25, 21.1), (.25, 21.1), (.32, 21.75), (-.32, 21.75)], -.05, .16, STONE)
            window(m, (u, v), ang, 1.8, 23.0, 27.4, "round", STONE, fw=.2, proud=.1, depth=.12)
    # the north end: the Venetian window between two upper windows, and two lower ones
    window(m, (U0, 0), W, 2.2, 21.2, 27.0, "round", STONE, fw=.24, proud=.12, depth=.15)
    for v in (-2.3, 2.3):
        window(m, (U0, v), W, 1.0, 21.2, 24.6, "square", STONE, fw=.18, proud=.12, depth=.15, sill=False)
    for v in (-1.48, 1.48):                                                                 # its columns
        feat(m, (U0, v), W, rect(-.17, .17, 21.0, 24.9), -.08, .26, STONE)
    feat(m, (U0, 0), W, rect(-3.1, 3.1, 24.85, 25.15), -.04, .3, STONE)
    for v in (-6.4, 6.4):
        window(m, (U0, v), W, 1.7, 18.0, 21.0, "square", STONE, fw=.2, proud=.1, depth=.12)
        window(m, (U0, v), W, 1.8, 23.0, 27.4, "round", STONE, fw=.2, proud=.1, depth=.12)


def lobbies(m):
    """The low lobbies either side of the tower: brick with quoins and a cornice, a pedimented doorway on the front, a copper dome."""
    for u0, u1, v0, v1 in LOBBIES:
        box(m, u0, u1, v0, v1, Z0 - .01, 24.0, BRICK)
        quoins(m, u0 + .02, u1, v0, v1, FRONT + .3, 23.6, p=.04)
        box(m, u0 - .15, u1 + .15, v0 - .15, v1 + .15, 23.95, 24.35, STONE)
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        lathe(m, cu, cv, [(24.3, 1.95), (24.8, 1.9), (25.4, 1.6), (25.9, 1.05), (26.2, .4), (26.3, .05)], COPPER, sides=12)
        lathe(m, cu, cv, [(26.25, .12), (26.6, .05)], STONE, sides=6)
        door(m, (u1, cv), E, 1.4, FRONT, 20.4, "square", STONE)
        pediment(m, (u1, cv), E, 1.25, 20.95, .7)
        window(m, (cu, v1 if v1 > 0 else v0), N if v1 > 0 else S, 1.3, 19.6, 22.6, "round", STONE, fw=.18, proud=.1, depth=.12)


def tower(m):
    u0, u1, v0, v1 = TU0, TU1, TV0, TV1
    cu, cv = TC
    box(m, u0, u1, v0, v1, Z0 - .02, 33.6, BRICK)
    quoins(m, u0 - .01, u1, v0, v1, FRONT + .2, 33.2, h=.6, long=1.0, short=.6, p=.07)
    # the lower stage: the arched doorway under a pediment, string course
    door(m, (u1, cv), E, 2.0, FRONT, 22.6, "round", STONE)
    pediment(m, (u1, cv), E, 3.1, 24.4, 1.3)
    box(m, u0 - .12, u1 + .12, v0 - .12, v1 + .12, 26.4, 26.75, STONE)
    # the second stage: an arched window and a circular opening over it on the three free faces
    for o, ang in (((u1, cv), E), ((cu, v0), S), ((cu, v1), N)):
        window(m, o, ang, 1.5, 27.6, 30.6, "round", STONE, fw=.2, proud=.12, depth=.12)
        oculus(m, o, ang, 31.95)
    box(m, u0 - .25, u1 + .25, v0 - .25, v1 + .25, 33.5, 34.0, STONE)                      # the cornice under the belfry
    # the belfry: inset, pilasters at the corners, a tall arched opening each side
    b0, b1, w0, w1 = u0 + .3, u1 - .3, v0 + .3, v1 - .3
    box(m, b0, b1, w0, w1, 33.9, 39.6, BRICK)
    for u in (b0, b1):
        for v in (w0, w1):
            box(m, *sorted((u - (.06 if u == b0 else -.06), u + (.6 if u == b0 else -.6))),
                *sorted((v - (.06 if v == w0 else -.06), v + (.6 if v == w0 else -.6))), 33.98, 39.45, STONE)
    for o, ang in (((b1, cv), E), ((b0, cv), W), ((cu, w0), S), ((cu, w1), N)):
        window(m, o, ang, 1.7, 34.8, 38.7, "round", STONE, fw=.22, proud=.12, depth=.2, pane=LOUVRE)
    box(m, b0 - .3, b1 + .3, w0 - .3, w1 + .3, 39.55, 40.15, STONE)                        # the cornice
    box(m, b0 - .1, b1 + .1, w0 - .1, w1 + .1, 40.1, 40.6, SHADE)
    for u in (b0 + .25, b1 - .25):                                                         # urns at the corners
        for v in (w0 + .25, w1 - .25):
            lathe(m, u, v, [(40.55, .3), (40.8, .3), (40.85, .14), (41.0, .14), (41.15, .36), (41.6, .4), (41.95, .26), (42.1, .1),
                            (42.4, .03)], STONE, sides=8)
    # the octagonal clock stage, its clock faces, the obelisk spire, a ball and a vane
    lathe(m, cu, cv, [(40.55, 2.25), (44.2, 2.1)], STONE, sides=8)
    lathe(m, cu, cv, [(44.15, 2.45), (44.6, 2.45)], SHADE, sides=8)
    ap = 2.17 * math.cos(math.pi / 8)
    for o, ang in (((cu + ap, cv), E), ((cu - ap, cv), W), ((cu, cv + ap), N), ((cu, cv - ap), S)):
        disc(m, o, ang, 42.35, .8, WHITE, LOUVRE)
    lathe(m, cu, cv, [(44.55, 1.75), (45.1, 1.65), (45.1, 1.45), (62.0, .2), (62.3, .02)], STONE, sides=8)
    lathe(m, cu, cv, [(62.1, .05), (62.3, .26), (62.7, .26), (62.9, .05)], GILT, sides=8)
    m.beam((cu, cv, 62.85), (cu, cv, 63.6), .035, GILT, 4)
    m.beam((cu - .15, cv, 63.3), (cu + .6, cv, 63.3), .03, GILT, 4)


def oculus(m, o, ang, z, r=.45):
    """A circular opening: a stone ring with a dark louvred disc behind it."""
    ring = [(r * 1.4 * math.cos(k * math.tau / 12), z + r * 1.4 * math.sin(k * math.tau / 12)) for k in range(12)]
    feat(m, o, ang, ring, -.05, .1, STONE)
    feat(m, o, ang, [(r * math.cos(k * math.tau / 12), z + r * math.sin(k * math.tau / 12)) for k in range(12)], .09, .13, LOUVRE)


def disc(m, o, ang, z, r, face, hands):
    """A blank clock face on the octagon: a stone rim, the white dial and two dark hands."""
    pts = lambda rr: [(rr * math.cos(k * math.tau / 16), z + rr * math.sin(k * math.tau / 16)) for k in range(16)]
    feat(m, o, ang, pts(r + .12), -.05, .08, STONE)
    feat(m, o, ang, pts(r), .07, .1, face)
    feat(m, o, ang, rect(-.04, .04, z - .05, z + .6), .09, .12, hands)
    feat(m, o, ang, [(-.05, z - .04), (.45, z + .2), (.42, z + .26), (-.05, z + .04)], .1, .13, hands)


def build(p):
    m = KitMesh()
    body(m)
    lobbies(m)
    tower(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
