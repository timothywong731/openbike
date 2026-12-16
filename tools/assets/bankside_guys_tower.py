"""Guy's Hospital Tower, the Tower Wing (Watkins Gray, 1968-74; recladded about 2014; not listed; OSM way 952004363, "Tower Wing"),
from open data and its published description.

python tools/assets/build_assets.py bankside_guys_tower

Survey (lm163_bankside_survey.json "guys-tower", bearing 309.8: +y faces north-west, to the tower-bridge ride). The OSM way is square to
a frame turned 12.07 degrees from the survey's, so the model is built in that frame (u along the ward block, v across; to_uv/turn)
and turned back: the ward tower, u -18.7..32.5 by v -3.5..25.0, and the service tower on its south-west corner, u -25.4..-2.5 by
v -37.6..-7.4, joined over u -18.6..-2.7. The EA LiDAR DSM, read in that frame on a 1.5 m grid (m OD; the ground at 3.1-4.4), gives
the heights: the ward tower's roof at 125 over its west third and 121 over the rest, with plant at 124-129; the service tower's
concrete shafts at 137-141, with open gaps between them where the DSM reaches the ground; and its projecting top over the north end
(v -8..-16) at 140-154.5, the DSM top. Wikipedia ("Guy's Tower") gives 148.65 m and 34 floors (1974, Watkins Gray). The storey
height (3.4 m), the ward tower's strip windows and its vertical fins, the three shafts' widths, the glazing between them and on
the top, and the colours are stylised. No lettering.

Lane rule: everything stands inside the OSM way.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bankside import run, turn, window   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "guys-tower"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"gt-clad": "c9c7c1", "gt-fin": "e2e0da", "gt-con": "aba499", "gt-head": "bdb7ac", "gt-roof": "8f8a86", "gt-base": "706c68"}
CLAD, FIN, CON, HEAD, ROOF, BASE = FINISH
TH = math.radians(12.072)
WARD = (-18.4, 32.1, -3.2, 24.3)          # u0, u1, v0, v1: the ward tower, 0.3 m inside the way
WEST, WARD_TOP, WEST_TOP = 2.0, 120.8, 124.8
FLOORS = [8.4 + 3.4 * k for k in range(33)]   # the floor levels (m OD) over the podium
SHAFTS = [(-25.1, -21.2), (-16.2, -12.6), (-6.6, -2.7)]   # the service tower's concrete shafts, u0..u1
S0, S1, SHAFT_TOP = -37.3, -16.5, 141.0   # their south and north ends (v) and top
HEAD_V, HEAD_TOP = (-16.5, -7.6), 154.2   # the projecting top over the north end


def ward(m, g0):
    u0, u1, v0, v1 = WARD
    box(m, u0 + .3, u1 - .3, v0 + .3, v1 - .3, g0, 8.4, BASE)                       # the glazed lobby, set back under the floors
    box(m, u0, u1, v0, v1, 8.0, WARD_TOP, CLAD)
    box(m, u0 + .05, WEST, v0 + .05, v1 - .05, WARD_TOP - .3, WEST_TOP, CLAD)          # the west third, 4 m higher
    for a0, a1 in ((u0 + .05, u0 + 1.6), (u1 - 1.6, u1 - .05)):                       # the corners carried down to the ground
        for b0, b1 in ((v0 + .05, v0 + 1.6), (v1 - 1.6, v1 - .05)):
            box(m, a0, a1, b0, b1, g0 - .02, 8.3, CLAD)
    box(m, 6.0, 20.0, 4.0, 18.5, WARD_TOP - .2, 126.6, ROOF)                          # the roof plant
    box(m, 22.0, 30.0, 8.0, 14.0, WARD_TOP - .2, 128.6, ROOF)
    # a strip window round each floor, and the fins that run up the faces
    faces = [((u0 + u1) / 2, v0, -math.pi / 2, u1 - u0), ((u0 + u1) / 2, v1, math.pi / 2, u1 - u0),
             (u0, (v0 + v1) / 2, math.pi, v1 - v0), (u1, (v0 + v1) / 2, 0.0, v1 - v0)]
    for f in FLOORS[:-1]:
        for cu, cv, ang, L in faces:
            if f + 2.8 > WARD_TOP:
                continue
            window(m, (cu, cv), ang, L - 2.6, f + .9, f + 2.7, "square", FIN, fw=.12, proud=.06, depth=.08, sill=False)
    for cu, cv, ang, L in faces:
        n = int(L / 3.4)
        for k in range(1, n):
            a = -L / 2 + L * k / n
            x, y = cu - a * math.sin(ang), cv + a * math.cos(ang)
            c, s = math.cos(ang), math.sin(ang)
            pts = [(x + nn * c - t * s, y + nn * s + t * c) for nn, t in ((-.1, -.14), (.32, -.14), (.32, .14), (-.1, .14))]
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            box(m, min(xs), max(xs), min(ys), max(ys), 8.2, (WEST_TOP if x < WEST else WARD_TOP) + .3, FIN)


def service(m, g0):
    # the recessed body between the shafts, its gaps glazed dark, and the shafts standing proud of it
    box(m, -24.2, -3.6, -36.4, -7.4, g0, SHAFT_TOP - 3.5, CON)
    box(m, -18.4, -2.9, -7.6, -3.0, g0 + .05, WEST_TOP - .4, CON)                          # the link to the ward tower
    for u0, u1 in SHAFTS:
        box(m, u0, u1, S0, HEAD_V[0] + .3, g0 - .02, SHAFT_TOP, CON)
    for (a0, a1), (b0, b1) in zip(SHAFTS, SHAFTS[1:]):                              # the glazing between the shafts, south face
        window(m, ((a1 + b0) / 2, -36.4), -math.pi / 2, b0 - a1 - .8, 9.0, SHAFT_TOP - 5.0, "square", CON, fw=.15, proud=.05,
               depth=.1, sill=False)
    for u, ang in ((-24.2, math.pi), (-3.6, 0.0)):                                   # and on the sides, north of the shafts
        window(m, (u, -11.0), ang, 3.6, 9.0, SHAFT_TOP - 5.0, "square", CON, fw=.15, proud=.05, depth=.1, sill=False)
    # the projecting top over the north end: a plain neck, then the head standing out to the way's edge
    v0, v1 = HEAD_V
    box(m, -24.0, -3.8, v0, v1, SHAFT_TOP - 3.6, 141.4, HEAD)
    box(m, -25.2, -2.6, v0 - .6, v1 + .2, 141.3, HEAD_TOP, HEAD)
    for z0 in (143.0, 147.6):
        for o, ang, L in (((-13.9, v0 - .6), -math.pi / 2, 21.6), ((-13.9, v1 + .2), math.pi / 2, 21.6),
                          ((-25.2, (v0 + v1) / 2 - .2), math.pi, 9.5), ((-2.6, (v0 + v1) / 2 - .2), 0.0, 9.5)):
            window(m, o, ang, L - 1.6, z0, z0 + 2.4, "square", HEAD, fw=.15, proud=.06, depth=.1, sill=False)
    box(m, -23.0, -4.8, v0 + .8, v1 - .8, HEAD_TOP - .2, HEAD_TOP + .3, ROOF)        # the roof plant over the top


def build(p):
    m = KitMesh()
    g0 = p["ground_min"] - .3
    ward(m, g0)
    service(m, g0)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
