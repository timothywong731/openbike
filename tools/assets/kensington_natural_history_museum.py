"""The Natural History Museum, Cromwell Road (Alfred Waterhouse, 1873-81; Historic England list entry 1080675, grade I, with its front lodge,
gates and railings; the OSM way tags it II), with the 1933-35 Geological Museum block on Exhibition Road. OSM way 24436446.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensington_natural_history_museum.py

The model, in the building's frame (x along Cromwell Road at AZ 8.3 degrees, the outline's dominant edges; y north; z metres OD):
Waterhouse's Romanesque front of buff terracotta banded in blue-grey, 208 m long and symmetric about the great entrance (x -19.8):
two long wings of round-arched windows in four storeys between shallow piers, a slate roof with a dormer over every bay; the end
pavilions with their steep pyramid roofs; the twin central towers with their arcaded belfries, corner pinnacles and slate spires
flanking the recessed, many-ordered round arch and its gable. Behind: the central hall's long pitched roof with its two slim north
towers, the west range on Queen's Gate with its corner pavilion, the north ranges and pavilions, the top-lit galleries' ridged
roofs, and the Portland stone 1930s ranges of the former Geological Museum on Exhibition Road (plain: windows in rows).

Heights from the EA 1 m LiDAR (lm162_kensington_survey.json and the DSM over the plan): ground 6.5-7.0 m OD on Cromwell Road (9.7 at
the north-east corner); the wings' eaves 29.3 and ridge 33.6; the end pavilions' bodies 42.3 under pyramids to 55.1 (west) and 54.0
(east); the towers' spires to 62.3 and 61.8 (the survey's top), their bodies to about 47.5; the entrance gable 39-40; the central
hall's ridge 34; the north towers 57 and 49; the west range's ridge 39.7; the galleries' roofs 17.6-23.5 in three ridges each side;
the Exhibition Road blocks 28-34.5. Every position and height is the LiDAR's; the window rhythm, banding, arch orders, pinnacles and
dormers are stylised from the building's well-known composition, not measured or traced from any photograph. No lettering. Sources:
content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensington import gable, hip, outline, run, window

NAME = "natural-history-museum"
AZ = 8.3
INSCRIPTIONS = []
PALETTE = {"nhm-buff": "dbc7a2", "nhm-shade": "c6b18c", "nhm-blue": "8f96a0", "nhm-slate": "857f8a", "nhm-door": "6e5c4c",
           "nhm-portland": "d9d0bd"}
# 22000: a 208 m front modelled bay by bay (four storeys of round-arched windows, piers, banding and a dormer over each of 24 bays),
# two pavilions and two towers, on top of an 18 000 m2 plan of back ranges; 15000 left the wings bare.
BUDGET = 22000
B, S, BL, SL, PO = "nhm-buff", "nhm-shade", "nhm-blue", "nhm-slate", "nhm-portland"
G = 6.8           # Cromwell Road, m OD
AXIS = -19.8      # the front's axis of symmetry: the great arch
FRONT = -53.1     # the wings' face
EAVE, RIDGE = 29.3, 33.6
PAV = ((-123.5, -106.6, -55.7, -35.6, 55.1), (67.1, 84.4, -55.2, -33.3, 54.0))   # x0, x1, y0, y1, pyramid apex
TOWERS = ((-35.5, -25.9, 62.3), (-13.7, -4.1, 61.8))                             # x0, x1, spire apex; y -61.0 to -51.6


def build(p):
    from city_landmarks import box, lathe, prism, slab_y
    from civic import wall
    from urban import KitMesh

    m = KitMesh()
    k = [0]

    def lift():
        """A fresh small offset, so no two overlapping masses share a top or bottom plane."""
        k[0] += 1
        return k[0] * .007

    def block(x0, x1, y0, y1, top, color=B):
        box(m, x0, x1, y0, y1, G - .2 + lift(), top, color)

    def band(x0, x1, y, z0, z1, color=BL, p=.06, dz=0.0):
        """A course standing p proud of a south face at y (dz: lifted clear of a neighbouring course's planes)."""
        box(m, x0, x1, y - p, y + .05, z0 + dz, z1 + dz, color)

    ring = outline(p, AZ)
    prism(m, ring, p["ground_min"] - .3, G + .45, BL)      # the blue-grey base course on the whole outline

    # ---------------- the Cromwell Road wings ----------------
    block(-107.0, 67.5, FRONT, -37.2, EAVE)
    gable(m, -107.0, 67.5, FRONT - .45, -36.75, EAVE - .1, RIDGE, SL)
    levels = ((G + 1.6, 3.6), (G + 8.0, 4.2), (G + 14.4, 3.4), (G + 18.9, 2.4))   # sill and height of each storey's windows
    for z0, z1 in ((G + .45, G + 1.25), (G + 6.4, G + 7.0), (G + 12.9, G + 13.4), (G + 18.2, G + 18.6), (EAVE - .9, EAVE + .05)):
        band(-106.9, -35.3, FRONT, z0, z1)
        band(-4.3, 67.4, FRONT, z0, z1)
    for x0, x1 in ((-106.6, -35.6), (-4.0, 67.1)):
        n = 12
        pitch = (x1 - x0) / n
        for j in range(n + 1):                               # the piers between the bays
            x = x0 + j * pitch
            box(m, x - .45, x + .45, FRONT - .32, FRONT + .08, G + .3, EAVE - .95, S)
        for j in range(n):
            x = x0 + (j + .5) * pitch
            for i, (z, h) in enumerate(levels):
                if i == 1:                                   # the first floor's paired lights
                    for dx in (-.85, .85):
                        window(m, x + dx, FRONT - .02, z, 1.25, h, S, 4)
                else:
                    window(m, x, FRONT - .02, z, 1.9 if i == 0 else 1.6, h, S, 4)
            # a gabled dormer on the slope over each bay
            yd = FRONT + 1.6
            zd = EAVE + (RIDGE - EAVE) * (yd - FRONT) / ((-37.2 - FRONT) / 2)
            box(m, x - 1.2, x + 1.2, yd, yd + 2.6, EAVE - .4, zd + 2.0, B)
            gable(m, x - 1.45, x + 1.45, yd - .15, yd + 2.8, zd + 1.95, zd + 3.3, SL, along="y")
            window(m, x, yd - .02, zd + .3, .9, 1.45, S, 4)

    # ---------------- the end pavilions ----------------
    for i, (x0, x1, y0, y1, apex) in enumerate(PAV):
        top = 42.3
        block(x0, x1, y0, y1, top)
        box(m, x0 - .3, x1 + .3, y0 - .3, y1 + .3, top - .6, top + .1, BL)          # the cornice
        hip(m, x0 - .2, x1 + .2, y0 - .2, y1 + .2, top + .05, apex - 1.2, SL)
        lathe(m, (x0 + x1) / 2, (y0 + y1) / 2, [(apex - 1.6, .45), (apex - .9, .3), (apex, .05)], BL, 6)   # the finial
        for z0, z1 in ((G + 6.4, G + 7.0), (G + 12.9, G + 13.4), (G + 18.2, G + 18.6), (G + 23.6, G + 24.0), (G + 29.4, G + 29.8)):
            box(m, x0 - .06, x1 + .06, y0 - .06, y1 + .06, z0 + .02, z1 + .02, BL)
        outer = (x0, y1, x0, y0) if i == 0 else (x1, y0, x1, y1)   # the Queen's Gate or Exhibition Road side
        for a, b in (((x0, y0), (x1, y0)), (outer[:2], outer[2:])):
            with wall(m, a, b) as w:
                for x in (-w / 3, 0, w / 3):
                    for z, h in levels + ((G + 24.6, 3.6), (G + 30.4, 3.0)):
                        window(m, x, -.06, z, 1.7, h, S, 4)
                for x in (-w / 2 + .7, w / 2 - .7):           # corner shafts
                    box(m, x - .45, x + .45, -.4, .05, G + .3, top - .6, S)

    # ---------------- the entrance: twin towers and the great arch ----------------
    for x0, x1, apex in TOWERS:
        y0, y1, top = -61.0, -51.6, 47.4
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        block(x0, x1, y0, y1, top)
        for z0, z1 in ((G + 6.4, G + 7.0), (G + 12.9, G + 13.4), (G + 18.2, G + 18.6), (G + 23.6, G + 24.0), (G + 29.4, G + 29.8),
                       (39.0, 39.5)):
            box(m, x0 - .07, x1 + .07, y0 - .07, y1 + .07, z0 + .04, z1 + .04, BL)
        box(m, x0 - .35, x1 + .35, y0 - .35, y1 + .35, top - .5, top + .2, BL)       # the belfry's cornice
        for f, (a, b) in enumerate((((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x0, y1), (x0, y0)))):
            with wall(m, a, b) as w:
                for x in (-w / 2 + .55, w / 2 - .55):
                    hw = .5 - .03 * f                         # the faces' corner shafts never share an edge
                    box(m, x - hw, x + hw, -.35 + .02 * f, .05, G + .3, top - .5, S)
                for z, h in ((G + 8.0, 4.2), (G + 14.4, 3.4), (G + 19.4, 3.0), (G + 25.0, 3.4)):
                    window(m, 0, -.06, z, 1.5, h, S, 4)
                for dx in (-1.55, 1.55):                      # the belfry's paired arches
                    window(m, dx, -.06, 39.9, 1.6, 6.3, S, 4)
        hip(m, x0 - .15, x1 + .15, y0 - .15, y1 + .15, top + .15, apex - 1.0, SL)          # the spire
        lathe(m, cx, cy, [(apex - 1.4, .3), (apex, .04)], BL, 6)
        for sx in (x0 + .5, x1 - .5):                         # corner pinnacles
            for sy in (y0 + .5, y1 - .5):
                lathe(m, sx, sy, [(top + .11, .55), (top + 1.6, .55), (top + 1.6, .62), (top + 4.2, .05)], B, 4)
    # the centre between the towers: the recessed arch, an arcaded gallery and the gable
    cx0, cx1, yf = -25.9, -13.7, -60.6
    block(cx0, cx1, yf, -50.0, 34.6)
    slab_y(m, [(cx0 + .05, 34.5), (cx1 - .05, 34.5), (AXIS, 40.0)], yf, yf + .5, B)           # the gable wall
    gable(m, cx0 - .1, cx1 + .1, yf + .3, -45.0, 34.45, 40.1, SL, along="y")
    for z0, z1 in ((G + 18.2, G + 18.6), (G + 23.6, G + 24.0), (33.8, 34.6)):
        band(cx0 - .2, cx1 + .2, yf, z0, z1, dz=.06)
    for j in range(5):                                       # the gallery of small arches over the entrance
        window(m, cx0 + 1.6 + j * 2.25, yf - .02, G + 19.2, 1.2, 3.4, S, 4)
    window(m, AXIS, yf - .02, 34.9, 1.8, 2.6, S, 4)          # the gable's light
    for r, d, color in ((5.6, .9, S), (4.9, .65, B), (4.2, .4, BL), (3.5, .15, S)):   # the arch's orders, stepping in
        n = 10
        outer_ = [(AXIS + r * math.cos(math.pi * i / n), G + 9.2 + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
        inner = [(AXIS + (r - .55) * math.cos(math.pi * i / n), G + 9.2 + (r - .55) * math.sin(math.pi * i / n)) for i in range(n + 1)]
        slab_y(m, outer_ + inner[::-1], yf - d, yf + .05, color)
        for s in (-1, 1):                                     # the jamb shafts under each order
            lathe(m, AXIS + s * (r - .27), yf - d + .3, [(G + .45, .32), (G + 9.0, .26), (G + 9.0, .34), (G + 9.27, .34)], color, 8)
    slab_y(m, [(AXIS - 2.95, G + .45), (AXIS + 2.95, G + .45), (AXIS + 2.95, G + 9.2)]
           + [(AXIS + 2.95 * math.cos(math.pi * i / 10), G + 9.2 + 2.95 * math.sin(math.pi * i / 10)) for i in range(1, 10)]
           + [(AXIS - 2.95, G + 9.2)], yf - .06, yf + .1, "nhm-door")
    box(m, AXIS - 7.2, AXIS + 7.2, yf - 6.0, yf - .02, G - .15, G + .55, BL)              # the entrance's landing
    box(m, AXIS - 6.0, AXIS + 6.0, yf - 4.0, yf - .01, G + .5, G + .95, BL)

    # ---------------- the central hall and its north towers ----------------
    block(-34.5, -5.0, -50.5, 16.0, 29.6)
    gable(m, -34.8, -4.7, -50.5, 16.3, 29.5, 34.0, SL, along="y")
    block(-34.4, -4.9, 15.9, 24.5, 25.2)
    for cx, apex in ((-30.0, 57.0), (-3.5, 49.0)):
        block(cx - 2.2, cx + 2.2, 17.8, 23.2, apex - 8.0)
        box(m, cx - 2.45, cx + 2.45, 17.55, 23.45, apex - 8.4, apex - 7.8, BL)
        hip(m, cx - 2.3, cx + 2.3, 17.7, 23.3, apex - 7.85, apex, SL)
        for a, b in (((cx - 2.2, 17.8), (cx + 2.2, 17.8)), ((cx + 2.2, 17.8), (cx + 2.2, 23.2)), ((cx - 2.2, 23.2), (cx - 2.2, 17.8))):
            with wall(m, a, b) as w:
                window(m, 0, -.06, apex - 13.0, 1.3, 4.0, S, 4)

    # ---------------- the west range on Queen's Gate, its corner pavilion, the north ranges ----------------
    block(-122.3, -100.8, -35.8, 62.3, 35.3)
    gable(m, -122.6, -100.5, -35.8, 48.2, 35.2, 39.7, SL, along="y")
    block(-121.9, -101.2, 48.0, 62.4, 40.3)
    hip(m, -122.1, -101.0, 47.8, 62.6, 40.25, 42.5, SL)
    with wall(m, (-122.3, 47.5), (-122.3, -35.5)) as w:     # Queen's Gate: windows in four storeys
        for j in range(14):
            x = -w / 2 + (j + .5) * w / 14
            for z, h in levels:
                window(m, x, -.02, z, 1.5, h, S, 4)
    for z0, z1 in ((G + 6.4, G + 7.0), (G + 12.9, G + 13.4), (G + 18.2, G + 18.6), (34.6, 35.4)):
        box(m, -122.36, -122.0, -35.5, 47.5, z0, z1, BL)
    block(-100.9, -61.3, 30.1, 60.0, 21.0)
    gable(m, -100.9, -61.3, 30.0, 60.2, 20.95, 27.4, SL)
    block(-61.4, -44.0, 30.2, 65.5, 36.5)
    hip(m, -61.6, -43.8, 30.0, 65.7, 36.45, 41.2, SL)
    block(-44.1, 10.1, 24.4, 60.1, 19.5)
    block(10.0, 23.5, 26.5, 60.2, 37.5)
    hip(m, 9.8, 23.7, 26.3, 60.4, 37.45, 44.0, SL)
    block(23.4, 32.4, 26.5, 60.1, 18.4)
    for x0, x1, y1 in ((-44.1, 10.1, 60.1), (-100.9, -61.3, 60.0), (23.4, 32.4, 60.1)):     # the north faces' windows
        with wall(m, (x1, y1), (x0, y1)) as w:
            n = int(w // 4.5)
            for j in range(n):
                window(m, -w / 2 + (j + .5) * w / n, -.02, G + 2.0, 1.4, 3.0, S)
                window(m, -w / 2 + (j + .5) * w / n, -.02, G + 7.0, 1.4, 3.0, S)

    # ---------------- the top-lit galleries ----------------
    for j, (x0, x1) in enumerate(((-100.9, -80.0), (-80.0, -58.0), (-58.0, -34.4), (-5.1, 16.0), (16.0, 35.0), (35.0, 57.4))):
        block(x0, x1, -37.3, 30.2, 17.6 + .013 * j)
        gable(m, x0 + .05, x1 - .05, -37.0, 30.0, 17.55, 23.4, SL, along="y")

    # ---------------- the former Geological Museum, Exhibition Road (Portland stone) ----------------
    block(57.3, 151.8, 2.2, 34.0, 34.0, PO)
    box(m, 57.0, 152.0, 1.7, 34.3, 33.7, 34.5, PO)
    block(84.5, 136.7, -32.5, -6.0, 28.0, PO)
    block(57.3, 84.6, -33.0, 2.1, 18.0, PO)
    block(136.6, 151.8, -32.7, 2.2, 30.5, PO)
    box(m, 136.3, 152.1, -33.0, 2.4, 30.2, 30.9, PO)
    lathe(m, 139.8, -39.8, [(G - .2 + lift(), 6.2), (G + 9.0, 6.2), (G + 9.0, 6.5), (G + 9.6, 6.5)], PO, 8)   # the corner entrance
    with wall(m, (151.8, -32.7), (151.8, 34.0)) as w:        # Exhibition Road: four storeys in rows
        for j in range(16):
            for z in (G + 3.0, G + 9.0, G + 14.5, G + 19.5):
                window(m, -w / 2 + (j + .5) * w / 16, -.02, z, 1.6, 3.2, PO)
    with wall(m, (84.5, -32.5), (136.6, -32.5)) as w:
        for j in range(11):
            for z in (G + 3.0, G + 9.0, G + 14.5):
                window(m, -w / 2 + (j + .5) * w / 11, -.02, z, 1.6, 3.0, PO)
    return m


if __name__ == "__main__":
    import sys
    run(sys.modules[__name__])
