"""The Albert Memorial (the Prince Consort National Memorial), Kensington Gardens (George Gilbert Scott, 1864-76; Historic England list
entry 1217741, grade I). OSM ways 372965957 (the canopy's podium) and 372965958-372965961 (the America, Asia, Africa and Europe
groups).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensington_albert_memorial.py

The model, in the memorial's frame (x along AZ 8.5 degrees, the group footprints' edges; y north, the memorial facing south to the
Royal Albert Hall; z metres OD): the broad granite steps rising on all four sides to a terrace and on to the upper platform; the
four continent groups on their pedestals at the steps' outer corners; the podium with its white marble frieze and the four
industrial-arts groups on its diagonal corners; the Gothic canopy on four clustered granite piers, a pointed arch and a steep gable
with a gilt mosaic tympanum on each face, crocketed rakes, corner pinnacles and crossing lead roofs; the gilt seated figure under
it, facing south; and the spire: an arcaded stage, a ring of gilt angels and the tapering lead spire with its orb and cross.

Heights from the EA 1 m LiDAR (lm162_kensington_survey.json and the DSM over the site): the park at 22.6 m OD; the steps' terrace
24.9 and the upper platform 27.1; the continent groups' tops about 28.5; the industrial groups about 31.5; the canopy's gables and
roofs 50.5; the corner pinnacles about 46. The DSM's 1 m cells catch the spire only to 67.2 m, so the top is set by the memorial's
published height (TOP). The LiDAR shows the whole memorial about 2 m west of the OSM ways; the model follows OSM, as the game's
paths do. The groups' positions are the OSM ways' centres (below). The sculpture is stylised massing (no figure is modelled in
detail); the frieze, mosaics, crockets and the gilding are stylised from the memorial's well-known composition, not measured or
traced from any photograph. No lettering. Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensington import gable, outline, run  # noqa: E402

NAME = "albert-memorial"
AZ = 8.5
INSCRIPTIONS = []
TOP = (75.6, "the published height, 176 ft (53.6 m) over the park at 22.6 m OD; the 1 m DSM loses the slender spire above 67.2 m")
PALETTE = {"am-granite": "b9b3a8", "am-pier": "a88f8a", "am-marble": "eeeae0", "am-gilt": "d8a830", "am-lead": "8f949e",
           "am-mosaic": "c38f3a", "am-blue": "5f7fb4", "am-bronze": "9a7a4a"}
GR, PR, MB, GI, LD = "am-granite", "am-pier", "am-marble", "am-gilt", "am-lead"
C = (-.05, -.35)          # the steps', podium's and canopy's centre (the OSM ways')
G0, TER, PLAT = 22.6, 24.9, 27.1
ZG = 26.15                # the continent groups' plinths
S = 4.6                   # the canopy's half side
PIER, SPRING, CROWN, EAVE, APEX = 36.9, 37.2, 43.2, 44.2, 50.5
# the continent groups: OSM way centres in the frame, and the beast each is grouped round
GROUPS = (("america", -18.10, 18.00, "bison"), ("africa", 18.55, 17.86, "camel"),
          ("asia", 18.43, -18.73, "elephant"), ("europe", -18.25, -18.61, "bull"))


def figure(m, x, y, z, h, color, r=.34):
    """A standing draped figure: a tapering body and a head, h tall."""
    from city_landmarks import lathe
    lathe(m, x, y, [(z, r), (z + .55 * h, r * .82), (z + .8 * h, r * .7), (z + .86 * h, r * .4)], color, 6)
    lathe(m, x, y, [(z + .85 * h, r * .38), (z + .93 * h, r * .45), (z + h, r * .2)], color, 6)


def beast(m, x, y, kind, ang, z):
    """A stylised beast on the plinth at z, its head toward ang."""
    from city_landmarks import obox, rod
    c, s = math.cos(ang), math.sin(ang)
    at = lambda u, v=0.0: (x + u * c - v * s, y + u * s + v * c)
    tall = {"elephant": 1.9, "camel": 1.5, "bison": 1.4, "bull": 1.3}[kind]
    obox(m, *at(0), 1.35, .55, z, z + .4, ang, MB)                     # the legs as a block
    obox(m, *at(0), 1.45, .62, z + .4, z + tall, ang, MB)              # the body
    if kind == "elephant":
        obox(m, *at(1.6), .35, .5, z + .9, z + tall + .25, ang, MB)
        rod(m, (*at(1.9), z + 1.3), (*at(2.15), z + .2), .14, MB)
    elif kind == "camel":
        obox(m, *at(.1), .45, .4, z + tall - .05, z + tall + .45, ang, MB)                # the hump
        rod(m, (*at(1.3), z + tall - .2), (*at(1.9), z + tall + .9), .17, MB)
        obox(m, *at(2.0), .3, .16, z + tall + .75, z + tall + 1.05, ang, MB)
    else:
        if kind == "bison":
            obox(m, *at(.9), .5, .58, z + tall - .1, z + tall + .35, ang, MB)
        obox(m, *at(1.65), .3, .3, z + .6, z + tall - .1, ang, MB)
    return at


def build(p):
    from city_landmarks import arcade, box, lathe, obox, prism, slab_x, slab_y
    from civic import wall
    from urban import KitMesh

    m = KitMesh()
    cx, cy = C

    # the steps: seven up to the terrace, seven more to the upper platform
    prev = p["ground_min"] - .3
    for k in range(7):
        top, h = G0 + (TER - G0) * (k + 1) / 7, 21.0 - .48 * k
        box(m, cx - h, cx + h, cy - h, cy + h, prev, top, GR)
        prev = top - .1
    for k in range(7):
        top, h = TER + (PLAT - TER) * (k + 1) / 7, 14.0 - .87 * k
        box(m, cx - h, cx + h, cy - h, cy + h, prev, top, GR)
        prev = top - .1

    # the continent groups on their pedestals at the steps' corners
    for name, gx, gy, kind in GROUPS:
        box(m, gx - 2.0, gx + 2.0, gy - 2.2, gy + 2.2, p["ground_min"] - .25, ZG - .55, GR)
        box(m, gx - 2.15, gx + 2.15, gy - 2.35, gy + 2.35, ZG - .55, ZG - .25, GR)
        box(m, gx - 1.85, gx + 1.85, gy - 2.05, gy + 2.05, ZG - .26, ZG, MB)
        ang = math.atan2(gy - cy, gx - cx) + math.pi / 2                # the beast faces round the memorial
        at = beast(m, gx, gy, kind, ang, ZG)
        figure(m, *at(-.1, 0), ZG + (1.9 if kind == "elephant" else 1.5) - .02, 1.4, MB, .3)   # the rider, seated high
        for u, v, h in ((-1.1, 1.3, 2.3), (.9, 1.35, 2.1), (-.2, -1.45, 2.4), (1.5, -1.2, 1.9)):
            figure(m, *at(u, v), ZG - .01, h, MB)

    # the podium on the OSM way, its frieze and the industrial-arts groups on its diagonal corners
    ring = outline(p, AZ)
    prism(m, ring, p["ground_min"] - .25, 28.95, GR)
    box(m, cx - S - .15, cx + S + .15, cy - S - .15, cy + S + .15, 28.9, 29.15, GR)       # the cornice
    for i in (3, 7, 11, 15):                                                              # the core's four faces
        with wall(m, ring[i], ring[(i + 1) % 16]) as w:
            box(m, -w / 2 + .15, w / 2 - .15, -.1, .02, 27.45, 28.7, MB)
    for i in (1, 5, 9, 13):
        ox, oy = (ring[i][0] + ring[i + 1][0]) / 2, (ring[i][1] + ring[i + 1][1]) / 2
        gx, gy = ox + (cx - ox) * .14, oy + (cy - oy) * .14
        lathe(m, gx, gy, [(28.94, 1.05), (29.4, 1.05)], MB, 8)
        for j in range(3):
            a = j * math.tau / 3 + math.atan2(gy - cy, gx - cx)
            figure(m, gx + .55 * math.cos(a), gy + .55 * math.sin(a), 29.39, 2.1 - .15 * j, MB, .3)

    # the canopy: four clustered piers
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = cx + sx * (S - .75), cy + sy * (S - .75)
            box(m, px - .75, px + .75, py - .75, py + .75, 29.05, PIER, PR)
            for dx in (-1, 1):
                for dy in (-1, 1):
                    qx, qy = px + dx * .72, py + dy * .72
                    lathe(m, qx, qy, [(29.1, .36), (29.6, .36), (29.65, .26), (PIER - .75, .26), (PIER - .7, .36), (PIER - .1, .42)], PR, 6)
            box(m, px - 1.05, px + 1.05, py - 1.05, py + 1.05, PIER - .12, PIER + .25, GI)   # the gilt capitals
            # the corner pinnacle: a niche turret and a spirelet
            lathe(m, px, py, [(PIER + .2, .95), (44.25, .95), (44.25, 1.1), (44.6, 1.1)], MB, 4)
            lathe(m, px, py, [(44.55, .85), (47.6, .08)], LD, 4)
            lathe(m, px, py, [(47.5, .1), (48.1, .02)], GI, 4)

    # the four gables: a pointed arch through each, a gilt mosaic tympanum, crocketed rakes
    a = S - 1.55
    def gable_section(h):
        sec = arcade(-h, h, PIER - .1, EAVE, [(-a, a, SPRING, CROWN)], 8)
        return sec[:-1] + [(0, APEX)] + sec[-1:]
    section, inner = gable_section(S + .05), gable_section(S - .7)     # east and west run in between north and south
    tymp = [(-2.7, EAVE + .2), (2.7, EAVE + .2), (0, APEX - 1.6)]
    for sy in (-1, 1):
        y0, y1 = sorted((cy + sy * (S + .05), cy + sy * (S - .8)))
        slab_y(m, [(cx + x, z) for x, z in section], y0, y1, MB)
        yf = cy + sy * (S + .05)
        slab_y(m, [(cx + x, z) for x, z in tymp], *sorted((yf - sy * .05, yf + sy * .06)), "am-mosaic")
    for sx in (-1, 1):
        x0, x1 = sorted((cx + sx * (S + .05), cx + sx * (S - .8)))
        slab_x(m, [(cy + x, z) for x, z in inner], x0, x1, MB)
        xf = cx + sx * (S + .05)
        slab_x(m, [(cy + x, z) for x, z in tymp], *sorted((xf - sx * .05, xf + sx * .06)), "am-mosaic")
    # the blue enamelled band and the crockets along each face's rakes
    for k, (fa, fb) in enumerate(((( -S, -S), (S, -S)), ((S, -S), (S, S)), ((S, S), (-S, S)), ((-S, S), (-S, -S)))):
        with wall(m, (cx + fa[0], cy + fa[1]), (cx + fb[0], cy + fb[1])):
            box(m, -S + 1.6, S - 1.6, -.11, .03, EAVE - .55, EAVE - .1, "am-blue")
            for j in range(1, 6):
                t = j / 6
                for side in (-1, 1):
                    x, z = side * (S if k % 2 == 0 else S - .75) * (1 - t), EAVE + (APEX - EAVE) * t
                    box(m, x - .16, x + .16, -.12 - .004 * k, .1, z - .2, z + .45, GI)
            box(m, -.12, .12, -.1, .1, APEX - .1, APEX + 1.2, GI)                       # the gable's finial
    # the crossing roofs
    gable(m, cx - S + .3, cx + S - .3, cy - S + .3, cy + S - .3, EAVE, APEX - .15, LD, along="y")
    gable(m, cx - S + .3, cx + S - .3, cy - S + .3, cy + S - .3, EAVE + .02, APEX - .16, LD, along="x")
    box(m, cx - S + .85, cx + S - .85, cy - S + .85, cy + S - .85, EAVE - .6, EAVE + .01, MB)   # the vault's ceiling

    # the seated figure, facing south, on its pedestal
    box(m, cx - 1.3, cx + 1.3, cy - 1.5, cy + 1.5, 29.1, 31.0, MB)
    box(m, cx - 1.4, cx + 1.4, cy - 1.6, cy + 1.6, 30.95, 31.2, GI)
    box(m, cx - .95, cx + .95, cy - .2, cy + .9, 31.15, 32.4, GI)                              # the chair
    box(m, cx - .95, cx + .95, cy + .5, cy + .9, 32.35, 34.6, GI)                              # its back
    box(m, cx - .8, cx + .8, cy - 1.2, cy - .15, 31.15, 31.9, GI)                              # the robe over the knees
    box(m, cx - .75, cx + .75, cy - 1.05, cy + .2, 31.85, 32.45, GI)                           # the lap
    lathe(m, cx, cy + .2, [(32.4, .62), (33.6, .55), (34.2, .5), (34.35, .3)], GI, 8)          # the body
    lathe(m, cx, cy + .15, [(34.3, .24), (34.55, .3), (34.9, .28), (35.15, .14)], GI, 8)      # the head
    for side in (-1, 1):
        box(m, cx + side * .45 - .12, cx + side * .45 + .12, cy - 1.0, cy - .5, 32.4, 33.2, GI)  # the arms, the catalogue

    # the spire: an arcaded stage, a ring of angels, the tapering spire, the orb and cross
    lathe(m, cx, cy, [(APEX - 1.9, 2.6), (54.5, 2.6), (54.5, 2.95), (55.0, 2.95)], MB, 8)
    lathe(m, cx, cy, [(53.0, 2.66), (53.4, 2.66)], GI, 8)
    lathe(m, cx, cy, [(54.95, 2.0), (58.2, 2.0), (58.2, 2.15), (58.5, 2.15)], LD, 8)
    for j in range(8):
        t = j * math.tau / 8 + math.pi / 8
        lathe(m, cx + 2.45 * math.cos(t), cy + 2.45 * math.sin(t), [(54.98, .3), (56.5, .26), (57.1, .14), (57.6, .02)], GI, 4)
    lathe(m, cx, cy, [(58.45, 1.9), (62.0, 1.0), (68.0, .5), (73.3, .15)], LD, 8)
    for z, r in ((60.0, 1.55), (64.0, .9), (68.0, .55)):
        lathe(m, cx, cy, [(z, r + .1), (z + .3, r + .06)], GI, 8)
    lathe(m, cx, cy, [(73.2, .2), (73.5, .45), (73.95, .45), (74.25, .12)], GI, 8)
    box(m, cx - .07, cx + .07, cy - .07, cy + .07, 74.2, TOP[0], GI)
    box(m, cx - .45, cx + .45, cy - .06, cy + .06, 74.9, 75.08, GI)
    return m


if __name__ == "__main__":
    run(sys.modules[__name__])
