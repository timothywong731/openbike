"""Model Horse Guards (William Kent, 1750-59) at its OS grid position, from open references only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/horse_guards.py

References (content/landmarks/SOURCES.md): the plan from the cached OSM footprint (way 133153176) and the EA LiDAR 1 m DSM, which
also gives every height (the Parade at 3.9 m OD, the courtyard at 4.0); the composition from Historic England's list entry 1066100
(Portland stone and slate; the centre block with inscribed Venetian windows and a balustraded parapet over the vaulted carriage
archway and its side footways; the octagonal domed clock tower; set-back five-window wings with arcaded ground floors; pedimented
terminal pavilions with Venetian windows; pyramidal slate roofs over the towers). Frame: x along the Parade front (negative north), y across it (negative toward
the Parade), z m OD. Measured from the DSM in this frame:
- centre block x -18..15 (its axis x -1.5), Parade front y -27, back on the Whitehall courtyard y -3.5; front cornice 18.0-18.9,
  roof 19-20; corner towers x -18..-12 and 9..15 to 21.7, their pyramid roofs 23.9; the clock turret 6 m square at y -18.5..-12.5,
  its cupola 35.4;
- links x -35..-18 and 15..31: a two-storey range y -14..1 to 17.6 behind a single-storey front y -21..-14 to 9.5;
- end pavilions x -49.3..-35.3 and 31..45, y -26..-9.5: eaves 17.7, ridge 20.3 running back from the Parade (a pediment on the front);
- courtyard wings x -36..-19 and 15..30 toward Whitehall, y 1..25.5, to 14.0.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from london_landmarks import balustrade, clock, face, glazing, pediment
from park_landmarks import Landmark, bvh, cornice, write
from wellington import prepare_mesh

ORIGIN, AZIMUTH = (530088.6, 180090.0), -77.3
# The route landmarks' 14 tones (stone, trim, shade, plinth, glass, bronze, light bronze, brick, dark brick, slate, sod, water, clay,
# warm glass) from the art bible's palette: slate, bronze, gilt, brick, and glass as the frontage kit's. The stone is Portland #ebddc4
# and its shades at 0.70 in linear light: the Parade front faces the golden-hour sun square on and, at Admiralty Arch's 0.78, read
# #fff7d8 in game from the Parade (the concept's sunlit Portland is #fee8cf).
PALETTE = ("c9bda7 cfc6b5 b4a790 c3b59d 526b7e 59504e d9a52a "
           "cd673d a85a3c 897f80 547218 458482 a87b61 7193a6")
AX = -1.5           # the centre block's axis
FRONT, BACK = -27.0, -3.5
CORNICE = 14.0      # above the ground: the front cornice's foot (18.0 m OD)
TOWER = 17.7        # the corner towers' cornice (21.7 m OD)
TOWER_ROOF = 19.9   # their pyramid roofs' apex (23.9 m OD)
CUPOLA = 31.4       # the clock turret's top (35.4 m OD)
LINK, LINK_FRONT = 13.6, 5.5
EAVES, RIDGE = 13.7, 16.3
WING = 10.0


def pyramid(m, x0, x1, y0, y1, z, apex, tone=9, part="Slate"):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    m.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (cx, cy, apex)],
          [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], tone, part)


def hip(m, x0, x1, y0, y1, z, rise, tone=9, part="Slate"):
    """A hipped roof, its ridge along x."""
    inset = min(rise, (y1 - y0) / 2 - .01)
    cy = (y0 + y1) / 2
    m.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0 + inset, cy, z + rise), (x1 - inset, cy, z + rise)],
          [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], tone, part)


def gable(m, x0, x1, y0, y1, z, rise, tone=9, part="Slate"):
    """A pitched roof, its ridge along y (from the Parade back), closed by stone gables."""
    cx = (x0 + x1) / 2
    m.add([(x0, y0, z), (x0, y1, z), (cx, y1, z + rise), (cx, y0, z + rise)], [(0, 1, 2, 3)], tone, part)
    m.add([(x1, y0, z), (cx, y0, z + rise), (cx, y1, z + rise), (x1, y1, z)], [(0, 1, 2, 3)], tone, part)
    for y in (y0, y1):
        m.add([(x0 + .01, y, z), (x1 - .01, y, z), (cx, y, z + rise - .01)], [(0, 1, 2) if y == y0 else (2, 1, 0)], 0)


def rustication(m, x0, x1, y, z0, z1):
    """Channelled courses standing proud of a face (y, facing -y)."""
    for j in range(int((z1 - z0) / .62)):
        h = z0 + .16 + j * .62
        m.box(x0, x1, y - .07, y + .05, h, h + .5, 0)


def back(m, x, y, build):
    face(m, math.pi, x, y, build)


def centre(m, z):
    left, right = AX - 16.5, AX + 16.5
    # The ground storey stands between the archway to the Whitehall courtyard and the two footways either side of it
    openings = ((AX - 5.2, .9, 2.0), (AX, 2.6, 3.1), (AX + 5.2, .9, 2.0))
    piers = [left, *(x for cx, rx, _ in openings for x in (cx - rx, cx + rx)), right]
    for a, b in zip(piers[::2], piers[1::2]):
        m.box(a, b, FRONT, BACK, z - .5, z + 5.5, 0)
        rustication(m, max(a, left + 6) + .2, min(b, right - 6) - .2, FRONT, z, z + 5.4)
    m.box(left, right, FRONT, BACK, z + 5.5, z + CORNICE, 0)
    for cx, rx, spring in openings:
        points = [(cx + rx * math.cos(math.pi * (1 - j / 12)), z + spring + rx * .71 * math.sin(math.pi * (1 - j / 12)))
                  for j in range(13)]
        m.profile(points + [(cx + rx, z + 5.52), (cx - rx, z + 5.52)], FRONT - .01, BACK + .01, 2)
    for lower, upper, lip in ((5.55, 5.75, .22), (5.85, 6.15, .36), (11.4, 11.6, .2)):
        m.box(left + 6, right - 6, FRONT - lip, FRONT + .03, z + lower, z + upper, 1)
    cornice(m, left - .02, right + .02, FRONT - .02, BACK + .02, z + CORNICE, .85)
    balustrade(m, left + 6.2, right - 6.2, FRONT + .2, z + CORNICE + .57)
    hip(m, left + 6.1, right - 6.1, FRONT + .9, BACK - .9, z + CORNICE + .5, 2.0)
    # Seven bays between the towers: tall first-floor windows (the middle arched) over the archways, small square ones above
    for i in range(7):
        x = AX + (i - 3) * 2.9
        glazing(m, x, FRONT - .02, z + 6.75, 1.6 if i != 3 else 1.75, 3.5, .9 if i == 3 else 0)
        glazing(m, x, FRONT - .02, z + 11.95, 1.1, 1.05)
        back(m, x, BACK + .02, lambda: glazing(m, 0, 0, z + 6.8, 1.55, 3.4))
    # The four corner towers rise a storey higher under pyramid roofs; a Venetian window lights each on the Parade
    for a, b in ((left - .15, left + 6), (right - 6, right + .15)):
        for y0, y1 in ((FRONT - .4, FRONT + 8), (BACK - 4.5, BACK + .2)):
            m.box(a, b, y0, y1, z - .6, z + TOWER, 0)
            cornice(m, a, b, y0, y1, z + TOWER - .55, .65)
            pyramid(m, a - .25, b + .25, y0 - .25, y1 + .25, z + TOWER, z + TOWER_ROOF)
        x = (a + b) / 2
        rustication(m, a + .1, b - .1, FRONT - .4, z, z + 5.4)
        glazing(m, x, FRONT - .42, z + 2.2, 1.5, 2.4, .6)
        face(m, 0, x, FRONT - .42, lambda: glazing(m, 0, 0, z + 6.75, 3.3, 3.5, 1.1, 3))
        glazing(m, x, FRONT - .42, z + 12.2, 1.2, 1.2)
        glazing(m, x, FRONT - .42, z + 15.1, 1.2, 1.4)
        back(m, x, BACK + .22, lambda: glazing(m, 0, 0, z + 6.8, 2.6, 3.4, .9, 3))


def turret(m, z):
    """The clock turret over the archway: a square stage with four dials, an octagonal drum and the lead cupola."""
    x, y = AX - .5, -15.5
    m.box(x - 3, x + 3, y - 3, y + 3, z + CORNICE + .5, z + 21.0, 0)
    cornice(m, x - 3, x + 3, y - 3, y + 3, z + 20.5, .6)   # its top z + 20.91
    for i in range(4):
        def dial():
            m.box(-1.2, 1.2, -3.08, -2.9, z + 17.0, z + 19.4, 1)
            clock(m, 0, -3.1, z + 18.2, 1.05)
        face(m, i * math.tau / 4, x, y, dial)
    m.rings(x, y, [(z + 20.9, 2.7, 2.7), (z + 24.2, 2.6, 2.6), (z + 24.5, 2.85, 2.85)], 8, 0)
    for i in range(8):
        t = (i + .5) * math.tau / 8
        def opening():
            glazing(m, 0, 0, z + 21.9, .8, 1.7, .4, 1, tone=5)
        face(m, t + math.pi / 2, x + 2.47 * math.cos(t), y + 2.47 * math.sin(t), opening)   # the drum's apothem
    m.rings(x, y, [(z + 24.5, 2.75, 2.75), (z + 25.6, 2.55, 2.55), (z + 27.0, 1.95, 1.95), (z + 28.1, 1.0, 1.0),
                   (z + 28.5, .55, .55)], 16, 9, "Slate")
    m.rings(x, y, [(z + 28.4, .6, .6), (z + 29.6, .55, .55), (z + 29.8, .7, .7), (z + 30.6, .35, .35), (z + CUPOLA, .12, .12)], 8, 1)
    m.beam((x, y, z + CUPOLA - .1), (x, y, z + CUPOLA + 1.2), .06, 6, "Iron")


def links(m, z):
    for a, b in ((-35.3, -18.0), (15.0, 31.0)):
        m.box(a, b, -14.0, 1.0, z - .5, z + LINK, 0)
        cornice(m, a, b, -14.02, 1.02, z + LINK - .5, .6)
        hip(m, a + .4, b - .4, -13.6, .6, z + LINK, 1.2)
        # The single-storey front toward the Parade, balustraded
        m.box(a, b, -21.0, -14.0, z - .5, z + LINK_FRONT - .9, 0)
        cornice(m, a, b, -21.02, -13.98, z + LINK_FRONT - .9, .45)
        balustrade(m, a + .3, b - .3, -20.75, z + LINK_FRONT - .9 + .3)
        bays = [a + (b - a) * (i + .5) / 5 for i in range(5)]
        for x in bays:
            glazing(m, x, -21.02, z + 1.2, 1.5, 2.4, .7)
            glazing(m, x, -14.02, z + 6.2, 1.4, 2.9)
            glazing(m, x, -14.02, z + 10.0, 1.3, 2.2)
            back(m, x, 1.02, lambda: glazing(m, 0, 0, z + 6.2, 1.4, 2.9))


def pavilions(m, z):
    for cx in (-42.3, 38.0):
        a, b, y0, y1 = cx - 7, cx + 7, -26.0, -9.5
        m.box(a, b, y0, y1, z - .5, z + EAVES, 0)
        cornice(m, a, b, y0, y1, z + EAVES - .55, .7)
        gable(m, a - .2, b + .2, y0 - .2, y1 + .2, z + EAVES, RIDGE - EAVES)
        face(m, 0, cx, y0 - .25, lambda: pediment(m, 14.3, -.09, .06, z + EAVES, RIDGE - EAVES))
        rustication(m, a + .1, b - .1, y0, z, z + 4.9)
        m.box(a, b, y0 - .3, y0 + .02, z + 4.95, z + 5.3, 1)
        for u in (-4.2, 0, 4.2):
            glazing(m, cx + u, y0 - .05, z + 1.8, 1.6, 2.6, .6)
            if u:
                glazing(m, cx + u, y0 - .05, z + 6.6, 1.8, 3.6, .7)
        face(m, 0, cx, y0 - .05, lambda: glazing(m, 0, 0, z + 6.6, 3.4, 3.6, 1.1, 3))
        outer = (-1, a) if cx < 0 else (1, b)
        for side, x, y in ((*outer, -21.5), (*outer, -14.0), (-outer[0], b if cx < 0 else a, -22.5)):
            face(m, side * math.pi / 2, x + side * .02, y, lambda: glazing(m, 0, 0, z + 6.6, 1.6, 3.4))


def wings(m, z):
    for a, b in ((-36.0, -19.0), (15.0, 30.0)):
        m.box(a, b, 1.0, 25.5, z - .5, z + WING - 1.4, 0)
        cornice(m, a, b, .98, 25.52, z + WING - 1.9, .55)
        m.box(a + .3, b - .3, 1.3, 25.2, z + WING - 1.4, z + WING, 9, "Slate")   # the flat-topped roofs, LiDAR 14.0
        inner, outer = (b, a) if a < 0 else (a, b)
        side = 1 if a < 0 else -1
        for k in range(6):
            y = 3.5 + k * 3.8
            for zz in (1.2, 4.8):
                for x, facing in ((inner, side), (outer, -side)):
                    face(m, facing * math.pi / 2, x + facing * .02, y, lambda: glazing(m, 0, 0, z + zz, 1.4, 2.6))
        # The Whitehall end: three bays, a Venetian window over an arched door
        cx = (a + b) / 2
        back(m, cx, 25.52, lambda: glazing(m, 0, 0, z + 4.6, 3.1, 2.6, .9, 3))
        back(m, cx, 25.52, lambda: glazing(m, 0, 0, z + .3, 1.6, 2.7, .7))
        for u in (-5.2, 5.2):
            for zz in (1.2, 4.8):
                back(m, cx + u, 25.52, lambda: glazing(m, 0, 0, z + zz, 1.4, 2.6))
    # Railings close the courtyard toward Whitehall
    for i in range(int((15.0 + 19.0) / .25) + 1):
        x = -19.0 + i * .25
        m.beam((x, 25.2, z), (x, 25.2, z + 2.1), .035, 4, "Iron")
    for zz in (.15, 1.9):
        m.beam((-19.0, 25.2, z + zz), (15.0, 25.2, z + zz), .06, 4, "Iron")


def horse_guards():
    m = Landmark("horse-guards", ORIGIN, AZIMUTH, f"{int(ORIGIN[0]) // 500}_{int(ORIGIN[1]) // 500}", PALETTE)
    for part in ("Brick", "Slate", "Paving", "Water", "Fountain spray"):
        m.parts[part] = ([], [], [])
    z = round(m.grade(AX, FRONT - 2), 2)
    assert abs(z - 3.9) < .25, z   # the Parade, LiDAR 3.9 m OD
    centre(m, z)
    turret(m, z)
    links(m, z)
    pavilions(m, z)
    wings(m, z)
    return m


if __name__ == "__main__":
    asset = horse_guards()
    _, verts, triangles = bvh(asset)
    assert 8000 <= triangles <= 50000, triangles   # hero landmark LOD0 (art bible section 5)
    top = max(v[2] for v in verts)
    print(f"{asset.name}: {triangles} triangles, top {top:.2f} m OD")
    write(asset, prepare_mesh)
