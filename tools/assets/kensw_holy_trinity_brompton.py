"""Holy Trinity Brompton (Historic England 1189293, grade II; OSM way 35393530).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensw_holy_trinity_brompton.py

T L Donaldson's Commissioners' church of 1826-29, its chancel added by Blomfield, set back from Brompton Road at the end of a long
tree-lined drive behind the Brompton Oratory. Gothic Revival in gault brick with stone dressings: a west tower with tall octagonal
corner turrets carrying crocketed pinnacles, battlements between them, a clock and triple belfry lancets; a high nave under a
steep slate roof with small pointed clerestory windows; galleried aisles under lean-to roofs, lit by tall traceried pointed
windows between buttresses with pinnacles; the lower chancel to the east with its big east window; a stone-gabled west doorway;
and the later low ranges round it, the octagonal porch north-west of the tower among them.

Built in the building's frame (u along the nave from the tower, about ENE; v square to it, about NNW; TH from the survey frame;
z metres OD). The outline is OSM's. Heights from the EA 1 m LiDAR (lm163_kensw_survey.json and DSM probes): the ground 6.3-7.6 m
OD; the nave's ridge 29-30 m OD over v = -1.8, its eaves about 23.5; the aisles' roofs 18-19.5; the chancel's ridge about 25; the
low ranges 13-17; the tower's square (about 6 m) and its pinnacles' tips at 42.07 m OD. The bays, the windows, the tower's stages
and turrets and the west doorway are from the look-only Commons photographs "Holy Trinity Brompton-2.jpg" and "Holy Trinity,
Brompton.jpg"; the stage heights are scaled from the first. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensw_kit import aisle, door, feat, guard, house, plinth, run, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset, scaled_solid   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "holy-trinity-brompton"
INSCRIPTIONS = {}
FINISH = {"ht-gault": "b5a78a", "ht-gault-shade": "9f9176", "ht-stone": "dcd2bc", "ht-slate": "7e7371", "ht-louvre": "5a5048",
          "ht-clock": "e9e2cf", "ht-hand": "3a3536"}
GAULT, SHADE, STONE, SLATE, LOUVRE, CLOCK, HAND = FINISH
TH = math.radians(160.75)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
G = 7.4
NV0, NV1 = -7.1, 3.5                                     # the nave (its ridge over v -1.8)
SV, NVA = -11.45, 9.35                                   # the aisles' outer walls, inside the outline for the buttresses
TU0, TU1, TV0, TV1 = -19.8, -13.6, -4.9, 1.3             # the tower
BAYS = [-11.2 + 5.6 * k for k in range(5)]
# the low ranges, inside the OSM outline: the octagonal porch north-west of the tower, the south-west porch, the south-east range
OCT = [(-12.2, 9.7), (-11.2, 11.92), (-11.2, 14.72), (-13.19, 16.93), (-16.8, 17.11), (-18.95, 15.06), (-19.28, 12.46), (-18.2, 10.12)]
SWP = [(-14.35, -10.0), (-14.37, -13.51), (-13.17, -14.98), (-11.1, -15.08), (-9.95, -13.94), (-9.97, -11.4), (-10.0, -10.0)]
SER = [(9.7, -11.37), (8.41, -12.98), (8.44, -14.38), (10.38, -16.45), (12.28, -16.15), (13.83, -14.34), (18.83, -14.35),
       (18.83, -11.37)]


def lancet_group(m, o, ang, z0, z1, w, n, gap, pane=None):
    c, s = math.cos(ang), math.sin(ang)
    for k in range(n):
        a = (k - (n - 1) / 2) * gap
        kw = {} if pane is None else {"pane": pane}
        window(m, (o[0] - a * s, o[1] + a * c), ang, w, z0, z1 if k == (n - 1) / 2 or n < 3 else z1 - .6, "pointed", STONE,
               fw=.12, proud=.1, depth=.2, n=4, sill=False, **kw)


def buttress(m, u, v_wall, v_out, z_top):
    """A stepped buttress from the wall out to v_out, its pinnacle over the aisle's eaves."""
    lo, hi = sorted((v_wall, v_out))
    box(m, u - .4, u + .4, lo, hi, G - .25, z_top - 3.0, SHADE)
    mid = v_wall + (v_out - v_wall) * .55
    lo2, hi2 = sorted((v_wall, mid))
    box(m, u - .32, u + .32, lo2, hi2, z_top - 3.05, z_top, SHADE)
    vm = (v_wall + mid) / 2
    lathe(m, u, vm, [(z_top - .05, .3), (z_top + 1.6, .02)], STONE, 4)


def tower(m):
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    box(m, TU0, TU1, TV0, TV1, G - .27, 35.8, GAULT)
    for z0, z1 in ((17.0, 17.3), (24.0, 24.3), (30.2, 30.5)):
        box(m, TU0 - .1, TU1 + .1, TV0 - .1, TV1 + .1, z0, z1, STONE)
    for x in (TU0, TU1):                                                   # octagonal corner turrets, battlements, pinnacles
        for y in (TV0, TV1):
            lathe(m, x, y, [(G + 2.5, .4), (G + 3.3, .85), (36.9, .85)], SHADE, 8)   # corbelled out over the ground
            lathe(m, x, y, [(36.85, 1.0), (37.25, 1.0)], STONE, 8)
            lathe(m, x, y, [(37.2, .8), (39.2, .8)], STONE, 8)
            lathe(m, x, y, [(39.15, .95), (39.45, .95)], STONE, 8)
            lathe(m, x, y, [(39.4, .6), (42.07, .03)], STONE, 8)
    box(m, TU0 + .05, TU1 - .05, TV0 + .05, TV1 - .05, 35.75, 36.3, STONE)       # the parapet's string course and the merlons
    for k in range(4):
        for ang, o, L in ((N, (cu, TV1), TU1 - TU0), (S, (cu, TV0), TU1 - TU0), (W, (TU0, cv), TV1 - TV0), (E, (TU1, cv), TV1 - TV0)):
            a = -L / 2 + 1.3 + k * (L - 2.6) / 3
            feat(m, o, ang, [(a - .38, 36.25), (a + .38, 36.25), (a + .38, 37.5), (a - .38, 37.5)], -.4, -.02, GAULT)
    for ang, o in ((N, (cu, TV1)), (S, (cu, TV0)), (W, (TU0, cv)), (E, (TU1, cv))):
        lancet_group(m, o, ang, 30.9, 34.9, .62, 3, .95, pane=LOUVRE)
        if ang != E:
            ring = lambda r, z=27.6: [(r * math.cos(t), z + r * math.sin(t)) for t in (math.tau * k / 16 for k in range(16))]
            feat(m, o, ang, ring(1.05), -.05, .12, STONE)
            feat(m, o, ang, ring(.88), -.04, .16, CLOCK)
            feat(m, o, ang, [(-.04, 27.6), (.04, 27.6), (.04, 28.25), (-.04, 28.25)], .1, .19, HAND)
            feat(m, o, ang, [(-.02, 27.56), (.45, 27.56), (.45, 27.64), (-.02, 27.64)], .1, .21, HAND)
            window(m, o, ang, .7, 24.9, 26.4, "pointed", STONE, fw=.12, proud=.1, depth=.2, n=4)
        if ang != E and ang != W:
            window(m, o, ang, 1.0, 20.6, 23.6, "pointed", STONE, fw=.14, proud=.1, depth=.2, n=4)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G + .35, SHADE)            # the base meets the lowest ground
    # ---- the nave, the aisles and the chancel ----
    house(m, "u", TU1 - .2, 14.9, NV0, NV1, G - .2, 23.5, 30.0, GAULT, SLATE, ov=.35)
    for v0, v1 in ((NV0 - .1, TV0 + .05), (TV1 - .05, NV1 + .1)):                          # beside the tower, to the aisles' roofs
        box(m, -18.1, TU1, v0, v1, G - .3, 19.9, GAULT)
        box(m, -18.2, TU1 - .1, v0 - .05, v1 + .05, 19.85, 20.15, STONE)
    box(m, TU1 - .1, 14.8, NV0 - .1, NV1 + .1, 22.6, 22.9, STONE)                            # the clerestory's string course
    aisle(m, "u", -18.1, -14.2, -10.0, NV0, G - .2, 18.1, 19.9, GAULT, SLATE)        # narrower west of the south-west porch
    aisle(m, "u", -14.25, 14.95, SV, NV0, G - .21, 17.9, 19.9, GAULT, SLATE)
    aisle(m, "u", -19.95, 14.95, NVA, NV1, G - .22, 17.9, 19.9, GAULT, SLATE)
    house(m, "u", 14.85, 21.75, -4.75, 3.45, G - .23, 20.6, 25.2, GAULT, SLATE, ov=.15)   # the chancel
    window(m, (21.75, -.65), E, 3.0, 11.6, 19.8, "pointed", STONE, fw=.25, proud=.12, depth=.25, n=6, lights=3)
    aisle(m, "u", 14.95, 20.1, SV, -4.75, G - .24, 14.6, 18.4, GAULT, SLATE)               # the vestries south of the chancel
    house(m, "u", 2.6, 15.55, 9.25, 13.55, G - .25, 15.0, 17.8, GAULT, SLATE, ov=.2)        # the north range
    box(m, 14.8, 17.65, 3.4, 8.5, G - .26, 16.0, GAULT)
    box(m, 14.75, 17.7, 3.35, 8.55, 15.95, 16.3, STONE)
    for u in BAYS:
        for v, ang in ((SV, S), (NVA, N)):
            window(m, (u, v), ang, 2.1, 9.9, 16.4, "pointed", STONE, fw=.2, proud=.12, depth=.2, n=5, lights=2)
        for v, ang in ((NV0, S), (NV1, N)):
            window(m, (u, v), ang, 1.0, 20.4, 22.3, "pointed", STONE, fw=.14, proud=.1, depth=.15, n=4)
    for u in [b - 2.8 for b in BAYS] + [BAYS[-1] + 2.8]:
        buttress(m, u, SV + .1, -11.72, 18.4)
        if not 2.4 < u < 15.7:
            buttress(m, u, NVA - .1, 9.55, 18.4)
    # ---- the low ranges ----
    for ring, top in ((OCT, 12.9), (SWP, 12.6), (SER, 14.6)):
        plinth(m, ring, G - .28, top, GAULT)
        plinth(m, offset(ring, -.1), top - .05, top + .3, STONE)
    scaled_solid(m, OCT, [(13.15, .97), (15.0, .35)], SLATE)
    for ring in (SWP, SER):
        plinth(m, offset(ring, .25), 12.85 if ring is SWP else 14.85, 13.1 if ring is SWP else 15.1, SLATE)
    for a, b in zip(OCT, OCT[1:]):
        o = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        window(m, o, math.atan2(-(b[0] - a[0]), b[1] - a[1]), 1.0, 9.9, 11.9, "pointed", STONE, fw=.12, proud=.08, depth=.12, n=4)
    # ---- the west front: a low stone-dressed projection with the gabled doorway, then the tower ----
    box(m, -21.6, -19.5, -5.05, 6.2, G - .29, 13.4, GAULT)
    box(m, -21.68, -19.4, -5.1, 6.25, 13.35, 13.75, STONE)
    cv = (TV0 + TV1) / 2
    door(m, (-21.6, cv), W, 2.2, G, G + 4.4, "pointed", STONE)
    feat(m, (-21.6, cv), W, [(-1.9, G + 4.2), (1.9, G + 4.2), (0, G + 6.2)], -.2, .16, STONE)
    for v in (-4.0, 3.4):
        window(m, (-21.6, v), W, 1.0, 10.0, 12.6, "pointed", STONE, fw=.12, proud=.1, depth=.15, n=4)
    tower(m)
    turn(m, TH)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
