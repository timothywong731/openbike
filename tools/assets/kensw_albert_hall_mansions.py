"""Albert Hall Mansions, Nos 1-30, Kensington Gore (OSM way 5547383).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensw_albert_hall_mansions.py

Richard Norman Shaw's red-brick Queen Anne mansion flats of 1879, beside the Royal Albert Hall, among the first purpose-built
mansion blocks in London. This is the long north block, Nos 1-30, whose 67 m front faces Kensington Gore and Kensington Gardens: ten
storeys of red brick with white-painted sashes, full-height canted bays rising into tall shaped (Dutch) gables, iron balconies, stone string courses,
a cornice, a slate mansard with dormers between the gables, and tall chimney stacks; the rear, to Albert Court, has its stair towers.
Nos 31-48 and 49-86 (OSM ways 5547236 and 81742939), the two southern blocks, are separate footprints and are not modelled here.

Built in the building's frame (u along the Kensington Gore front, TH from the survey frame, whose +y faces the albert-hall ride;
v towards the front; z metres OD). The outline is OSM's: the front wall stands 0.7 m inside it so the bays stay within it. Heights
from the EA 1 m LiDAR (lm163_kensw_survey.json and DSM probes): the ground 15.9-16.2 m OD; the roof 49.5-51 m OD; the gables and
stacks 53-55.4 (the DSM top, 55.37). The gables' rhythm, their shaped outline, the bays and the window grid are from the look-only
Commons photograph "Edificios en Kensington Gore, Londres, Inglaterra, 2014-08-11, DD 068.JPG" and Wikipedia's article ("ten
storeys", "tall gables and pitched mansard roofs"); the five gables' spacing is a guess fitted to the DSM's bumps. A long window grid
is this building's identity, so its budget is 22 000 triangles. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensw_kit import door, feat, guard, plinth, run, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset   # noqa: E402
from city_landmarks import box, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "albert-hall-mansions"
INSCRIPTIONS = {}
BUDGET = 22000
FINISH = {"am-brick": "a8523a", "am-brick-shade": "91462f", "am-white": "ece8dd", "am-stone": "e3d5bc", "am-slate": "7e7371",
          "am-door": "4a3a30", "am-iron": "3b3633"}
BRICK, SHADE, WHITE, STONE, SLATE, DOOR, IRON = FINISH
BALCONY = (2, 4, 6)                              # the floors with iron balconies along the front between the bays
TH = math.radians(1.66)
N, S, E, W = math.pi / 2, -math.pi / 2, 0.0, math.pi
G = 16.2
FRONT = 13.6                                     # the front wall, 0.7 m inside the outline: the bays come out to it
CORN = 46.5                                      # the main cornice
FLOORS = [G + .9 + 3.32 * k for k in range(9)]   # the sills of the nine floors under the cornice
GABLES = [-26.0, -13.0, 0.0, 13.0, 26.0]


def sash(m, o, ang, w, z0, h=1.9, sill=False):
    window(m, o, ang, w, z0, z0 + h, "square", WHITE, fw=.1, proud=.07, depth=.1, sill=sill)


def gable(m, u):
    """A shaped gable over a bay: stepped, its shoulders curving in, a pediment top; built of convex slices so no cap is concave."""
    steps = [(3.0, CORN - .15, 48.6), (2.3, 49.3, 50.9), (1.5, 51.6, 53.2)]
    o = (u, FRONT)
    prev = None
    for half, z0, z1 in steps:
        if prev:
            feat(m, o, N, [(-prev, z0 - .69), (prev, z0 - .69), (half, z0 + .02), (-half, z0 + .02)], -1.3, .62, BRICK)   # shoulder
        feat(m, o, N, [(-half, z0), (half, z0), (half, z1), (-half, z1)], -1.3, .62, BRICK)
        feat(m, o, N, [(-half - .12, z1 - .02), (half + .12, z1 - .02), (half + .12, z1 + .22), (-half - .12, z1 + .22)], -1.35,
             .7, STONE)
        prev = half
    feat(m, o, N, [(-1.5, 53.4), (1.5, 53.4), (0, 54.9)], -1.3, .62, BRICK)
    for z in (CORN + .6, 49.6, 51.9):
        sash(m, (u, FRONT + .62), N, 1.0 if z > 50 else 1.3, z, 1.5)


def bay(m, u):
    """A full-height canted bay from the front wall out to the outline, three windows a floor."""
    ring = [(u - 2.2, FRONT - .2), (u + 2.2, FRONT - .2), (u + 1.6, FRONT + .68), (u - 1.6, FRONT + .68)]
    plinth(m, ring, G - .25, CORN - .05, BRICK)
    plinth(m, offset(ring, -.08), CORN - .1, CORN + .2, STONE)
    for z in FLOORS[1:]:
        sash(m, (u, FRONT + .68), N, 1.4, z)
        for sgn in (-1, 1):
            ang = N - sgn * (math.pi / 2 - math.atan2(.6, .88))
            sash(m, (u + sgn * 1.9, FRONT + .24), ang, .55, z)


def build(p):
    m = KitMesh()
    ring = to_uv(p["outline"], TH)
    plinth(m, ring, p["ground_min"] - .3, G + .35, SHADE)                                  # the base meets the lowest ground
    body = [(x, min(y, FRONT)) for x, y in offset(ring, .05)]
    plinth(m, body, G - .2, CORN, BRICK)
    plinth(m, offset(body, -.3), CORN - .05, CORN + .45, STONE)                             # the cornice
    for z in (FLOORS[1] - .55, FLOORS[3] - .55):                                            # string courses
        plinth(m, offset(body, -.06), z, z + .25, STONE)
    # the mansard over the main block, the gables and the stacks
    u0, u1, v0, v1 = -32.6, 32.4, -10.6, FRONT - .5
    solid(m, [[(u0, v0, CORN + .4), (u1, v0, CORN + .4), (u1, v1, CORN + .4), (u0, v1, CORN + .4)],
              [(u0 + 1.4, v0 + 1.4, 49.8), (u1 - 1.4, v0 + 1.4, 49.8), (u1 - 1.4, v1 - 1.4, 49.8), (u0 + 1.4, v1 - 1.4, 49.8)]], SLATE)
    for k in range(len(GABLES) - 1):
        u = (GABLES[k] + GABLES[k + 1]) / 2
        for du in (-2.6, 2.6):                                                               # dormers
            box(m, u + du - .9, u + du + .9, v1 - 1.5, v1 - .3, CORN + .3, 49.2, BRICK)
            box(m, u + du - 1.0, u + du + 1.0, v1 - 1.6, v1 - .2, 49.15, 49.4, STONE)
            sash(m, (u + du, v1 - .3), N, 1.0, CORN + .9, 1.6)
    for u in (-31.4, -19.5, -6.5, 6.5, 19.5, 31.2):
        box(m, u - .7, u + .7, -2.0, 2.0, 49.0, 54.3, BRICK)
        box(m, u - .8, u + .8, -2.1, 2.1, 54.25, 54.55, STONE)
    for a, b in ((-27.6, -16.8), (-5.7, 5.6), (17.0, 27.8)):                                # the rear stair towers' heads
        box(m, a, b, -15.7, -11.0, CORN, 50.6, BRICK)
        box(m, a - .15, b + .15, -15.85, -10.9, 50.55, 50.85, STONE)
    for u in GABLES:
        bay(m, u)
        gable(m, u)
    # ---- the windows: the front between the bays, the ends and the rear ----
    for k in range(len(GABLES) + 1):
        lo = -33.0 if k == 0 else GABLES[k - 1] + 2.6
        hi = 33.0 if k == len(GABLES) else GABLES[k] - 2.6
        n = max(1, int((hi - lo) / 2.6))
        for i in range(n):
            u = lo + (hi - lo) * (i + .5) / n
            for j, z in enumerate(FLOORS):
                if j == 0 and i == n // 2 and 0 < k < len(GABLES):
                    door(m, (u, FRONT), N, 1.5, G, G + 3.0, "round", WHITE, leaf=DOOR)
                elif j:
                    sash(m, (u, FRONT), N, 1.2, z, sill=j not in BALCONY)
                else:
                    sash(m, (u, FRONT), N, 1.2, z + .4, 1.5)
        if 0 < k < len(GABLES):
            for j in BALCONY:
                z = FLOORS[j]
                box(m, lo + .2, hi - .2, FRONT - .05, FRONT + .55, z - .34, z - .2, STONE)
                box(m, lo + .25, hi - .25, FRONT + .47, FRONT + .52, z - .23, z + .8, IRON)
    for a, b in zip(body, body[1:] + body[:1]):
        L = math.dist(a, b)
        if L < 3.5 or min(a[1], b[1]) >= FRONT - .01:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ang = math.atan2(-d[0], d[1])
        n = int(L / 3.2)
        for i in range(n):
            t = L * (i + .5) / n
            for z in FLOORS[1:]:
                sash(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, 1.0, z, 1.7)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
