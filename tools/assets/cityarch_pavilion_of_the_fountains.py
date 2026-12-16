"""The Pavilion of the Fountains, the former pump house at the head of the Italian Gardens, Kensington Gardens (Sir Charles Barry with
Robert Richardson Banks, about 1860, reliefs by John Thomas; Grade II, Historic England list entry 1217601; OSM way 27186037).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityarch_pavilion_of_the_fountains.py

The list entry (read through its britishlistedbuildings.co.uk copy): mid-19th-century Italianate, Portland stone with a pantiled roof,
one storey, three bays, square in plan; open arches to the front with carved capitals and spandrels, channelled quoins, a console
cornice at the eaves, and a square panelled and pilastered tower rising from the middle of the roof with cast-iron cresting. The
Victorian Web's page on the Italian Gardens gives the designers and the sculptor. The loggia's three round arches on panelled piers,
the masks over them, the low hipped roof with its iron railing round the tower, the tower's scrolled base, panels, cornice and iron
crown, and the arched windows and door on the other sides are from the look-only Wikimedia Commons photographs "The Pumphouse,
Kensington Gardens - geograph.org.uk - 7626486.jpg" and "London - Kensington Gardens - Italian Gardens - Pavilion of the Fountains and
fountains.jpg".

Built in the pavilion's axis frame, its +v toward the Bayswater Road (grid north) so the loggia faces the gardens on -v, then turned into
the survey frame (lm164_cityarch_survey.json). The plan (a 12 m square) is from OSM; the ground (15.6-16.3 m OD), the eaves (about
6 m over it) and the tower's crown (28.45 m OD) are from the LiDAR. The arches' spans and heights, the loggia's depth (about 2.9 m,
from the photographs), the tower's stages and the window sizes are estimated. The urns either side of the steps stand outside the
OSM outline and are left out. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityarch_kit import (axis, band_arch, arcaded, box, door, feat, guard, north_v, rect, run, slab_v, solid, to_uv,   # noqa: E402
                           turn, window)
from urban import KitMesh   # noqa: E402

NAME = "pavilion-of-the-fountains"
FINISH = {"pf-stone": "d6cab2", "pf-shade": "c2b59c", "pf-niche": "b5a892", "pf-tile": "a8604a", "pf-iron": "1c1b20"}
STONE, SHADE, NICHE, TILE, IRON = FINISH
BAYS = (-3.2, 0.0, 3.2)


def rings(levels):
    """Rectangular rings (z, half-width u, half-depth v) for solid()."""
    return [[(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)] for z, a, b in levels]


def build(p):
    g = p["ground_min"]
    th = axis(p)
    if north_v(p, th) < 0:
        th += math.pi
    uv = to_uv([tuple(q) for q in p["outline"]], th)
    cu, cv = sum(q[0] for q in uv) / len(uv), sum(q[1] for q in uv) / len(uv)
    HL = min(abs(q[0] - cu) for q in uv) - .1
    HD = min(abs(q[1] - cv) for q in uv) - .1
    W, D = HL - .25, HD - .25                 # the wall faces; the cornice and the eaves reach out to HL, HD
    F = p["ground"] + .1                      # the floor
    E = F + 5.0                               # the wall head, under the cornice
    L0, L1 = -D + .7, -D + 2.95               # the loggia, behind the arcade
    m = KitMesh()
    z0 = g - .3
    # ---- the body: the arcaded front, the loggia's side walls, floor and ceiling, the closed block behind ----
    arches = [(c - .925, c + .925, F + 3.0, F + 3.925) for c in BAYS]
    slab_v(m, arcaded(-W, W, z0, E, arches, 10), -D, L0, STONE)
    for s in (1, -1):
        box(m, *sorted((s * (W - .6), s * (W - .01))), L0 - .02, L1 + .02, z0 + .03, E - .01, STONE)
    box(m, -W + .6, W - .6, -D - .15, L1, g - .25, F, SHADE)
    box(m, -W + .6, W - .6, L0, L1, F + 4.4, E - .03, NICHE)
    box(m, -W, W, L1, D, z0, E, STONE)
    box(m, -W + .62, W - .62, L1 - .03, L1 + .01, F, F + 4.38, NICHE)
    # ---- the front: archivolts, masks, impost band and panelled piers, channelled quoins at the corners ----
    for a, b, zs, za in arches:
        slab_v(m, band_arch(a - .02, b + .02, zs, za + .02, .2, 10), -D - .07, -D + .02, STONE)
        box(m, (a + b) / 2 - .16, (a + b) / 2 + .16, -D - .12, -D + .035, za - .05, za + .42, SHADE)
    for c in (-1.6, 1.6, -4.8, 4.8):
        x0, x1 = (c - .5, c + .5) if abs(c) < 3 else ((c - .55, c + .45) if c > 0 else (c - .45, c + .55))
        box(m, x0, x1, -D - .06, -D + .05, F + 2.9, F + 3.06, SHADE)                       # the impost
        box(m, x0 + .14, x1 - .14, -D - .04, -D + .03, F + .4, F + 2.75, NICHE)             # the pier's panel
    for s in (1, -1):                                       # the quoins, one block on each face at every corner
        for k in range(10):
            za, zb = F + .02 + .49 * k, F + .45 + .49 * k
            for (ua, ub), (va, vb) in ((((W - .85), (W + .05)), (-D - .05, -D + .3)), (((W - .3), (W + .05)), (-D + .32, -D + .85)),
                                       (((W - .3), (W + .05)), (D - .85, D - .32)), (((W - .85), (W + .05)), (D - .3, D + .05))):
                box(m, *sorted((s * ua, s * ub)), va, vb, za, zb, STONE)
    box(m, -W - .03, W + .03, -D - .03, D + .03, g - .28, F + .02, SHADE)                  # the plinth course
    # ---- the other three sides: an arched window, the door and a window, pilasters between ----
    for ang, o in ((0.0, (W, 0.0)), (math.pi / 2, (0.0, D)), (math.pi, (-W, 0.0))):
        for t in BAYS:
            if ang != math.pi / 2 and (t if ang == 0 else -t) < -2:    # the sides' southern bay is the loggia's wall: a blind panel
                feat(m, o, ang, rect(t - .55, t + .55, F + .5, F + 3.4), -.02, .03, NICHE)
                continue
            ot = (o[0] - t * math.sin(ang), o[1] + t * math.cos(ang))
            if t == 0:
                door(m, ot, ang, 1.3, F + .03, F + 3.7, kind="round", frame=STONE, n=8)
            else:
                window(m, ot, ang, 1.2, F + 1.05, F + 3.7, kind="round", frame=STONE, n=8)
        for t in (-1.6, 1.6):
            feat(m, o, ang, rect(t - .25, t + .25, F + .03, F + 4.5), -.02, .06, STONE)
    # ---- the frieze's consoles, the cornice and the low hipped roof of pantiles; the iron railing on its flat ----
    for t in [i * .7 for i in range(-8, 9)]:
        for s in (1, -1):
            if abs(t) < W - .1:
                box(m, t - .07, t + .07, *sorted((s * (D - .01), s * (D + .17))), F + 4.68, E + .07, SHADE)
            if abs(t) < D - .1:
                box(m, *sorted((s * (W - .01), s * (W + .17))), t - .07, t + .07, F + 4.68, E + .07, SHADE)
    solid(m, rings([(E - .04, W + .02, D + .02), (E + .1, W + .1, D + .1), (E + .26, W + .24, D + .24), (E + .4, W + .25, D + .25)]),
          STONE)
    solid(m, rings([(E + .38, W + .2, D + .2), (E + .48, W + .2, D + .2), (E + 1.5, 3.1, 3.1)]), TILE)
    for s in (1, -1):
        box(m, -3.0, 3.0, *sorted((s * 2.98, s * 3.02)), E + 1.35, E + 1.85, IRON)
        box(m, *sorted((s * 2.98, s * 3.02)), -2.97, 2.97, E + 1.35, E + 1.85, IRON)
    # ---- the tower: a scrolled base, the panelled stage between corner pilasters, its cornice, a low cap and the iron crown ----
    T = E + 1.45
    solid(m, rings([(T - .05, 1.5, 1.5), (T + .25, 1.5, 1.5), (T + .35, 1.38, 1.38), (T + 1.0, 1.38, 1.38), (T + 1.08, 1.3, 1.3)]),
          STONE)
    for k in range(4):
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        for a in (-.95, .95):
            prof = [(1.37, 1.05), (1.37, .35), (1.62, .3), (1.7, .42), (1.6, .55), (1.48, .55), (1.44, .9)]
            solid(m, [[(c * r - s * (a + w), s * r + c * (a + w), T + z) for r, z in prof] for w in (-.09, .09)], SHADE)
    Z = T + 1.06
    box(m, -1.12, 1.12, -1.12, 1.12, Z, Z + 3.0, STONE)
    for su in (1, -1):
        for sv in (1, -1):
            box(m, *sorted((su * .82, su * 1.2)), *sorted((sv * .82, sv * 1.2)), Z + .01, Z + 2.99, SHADE)
    for k in range(4):
        o = (math.cos(k * math.pi / 2) * 1.12, math.sin(k * math.pi / 2) * 1.12)
        feat(m, o, k * math.pi / 2, rect(-.5, .5, Z + .35, Z + 2.0), -.02, .05, NICHE)                # the long panel
        feat(m, o, k * math.pi / 2, [(.42 * math.cos(i * math.pi / 8), Z + 2.3 + .42 * math.sin(i * math.pi / 8)) for i in range(9)],
             -.02, .05, NICHE)                                                                          # the shell over it
    solid(m, rings([(Z + 2.98, 1.22, 1.22), (Z + 3.12, 1.3, 1.3), (Z + 3.3, 1.42, 1.42), (Z + 3.42, 1.42, 1.42)]), STONE)
    solid(m, rings([(Z + 3.4, 1.3, 1.3), (Z + 3.62, .9, .9)]), TILE)
    C = Z + 3.6
    for su in (1, -1):
        for sv in (1, -1):
            m.beam((su * .85, sv * .85, C - .03), (su * .85, sv * .85, C + .75), .035, IRON, 4)
            m.beam((su * .85, sv * .85, C + .7), (su * .3, sv * .3, C + 1.15), .03, IRON, 4)
            m.beam((su * .85, sv * .85, C + .74), (su * .85, sv * .85, C + 1.0), .02, IRON, 4, tip=.004)
    for s in (1, -1):
        m.beam((-.85, s * .85, C + .45), (.85, s * .85, C + .45), .02, IRON, 4)
        m.beam((s * .85, -.85, C + .5), (s * .85, .85, C + .5), .02, IRON, 4)
    m.beam((0, 0, C - .03), (0, 0, C + 1.08), .05, IRON, 6, tip=.008)
    m.verts = [(u + cu, v + cv, z) for u, v, z in m.verts]
    turn(m, th)
    guard(m, p, g)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
