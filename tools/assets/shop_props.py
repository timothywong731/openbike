"""Shop-frontage props, furniture 1.4 WP-C (plan §3.8; ids and kit row 34 in docs/art/street-furniture-names.md): A-boards, café
barriers, market stalls, newsstands, shopping trolleys, nested trolley rows and trolley bays.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/shop_props.py
(or: python tools/assets/build_assets.py shop_props)

Built with street_clutter's VarMesh, so the same rules hold: art bible geometry and vertex colour, the `Mask` UV map with paint slots
("@1".."@3") and state slots (`shown`), poster faces on the atlas. Awnings are not here: the frontages kit already has them (wound in
on a third of units by frontages.gdshader). No text, letters or logos: menu and chalk boards carry abstract shapes, magazines are
coloured blocks, trolleys and bays wear a neutral palette with no chain's colours or names.
"""
import math
import random
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poster_atlas  # noqa: E402
import street_clutter as sc  # noqa: E402  (VarMesh, the shared shapes, the materials and the export)
import street_kit as sk  # noqa: E402

LAYER = sc.LAYER
SWATCHES = {
    "chalk-board": "2a2d2b", "chalk": "e6e2d8", "menu-cream": "ecdfc4", "menu-red": "b5523b", "menu-green": "4c6b4a",
    "menu-gold": "d9a52a", "timber": "8a6845", "crate": "a8865a", "canopy-white": "ece8de", "wire": "8e8b8e", "shutter": "8c8889",
    "fruit-red": "c8372d", "fruit-orange": "e28a2a", "fruit-yellow": "e5c63a", "fruit-green": "6f9a35", "fruit-purple": "5c2f4f",
    "bucket": "3b4c5a", "stem": "4d7a2f", "bloom-pink": "d9578c", "bloom-white": "f0ece0", "bloom-purple": "8a5bb0", "bloom-red": "c43a3a",
    "goods-tan": "c9b48a", "goods-blue": "7a8fa3", "goods-red": "b5523b", "goods-cream": "e8e4dc",
}
sc.register(SWATCHES)
FRUIT = ("fruit-red", "fruit-orange", "fruit-yellow", "fruit-green", "fruit-purple")
BLOOMS = ("bloom-pink", "bloom-white", "bloom-purple", "bloom-red", "fruit-yellow")
GOODS = ("goods-tan", "goods-blue", "goods-red", "goods-cream")


def gem(m, x, y, z, r, colour):
    """A fruit or a bloom: an octahedron, 8 triangles."""
    v = [(x + r, y, z), (x, y + r, z), (x - r, y, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
    m.add(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], colour)


# ---------------------------------------------------------------- A-boards ---------------------------------------------------------
# a-board: slot 1 the frame

def a_board(m, lod, face):
    """An A-board, 0.6 wide, 1.0 m high, its feet 0.5 m apart: two framed boards leaning together, the same face on both: a chalk
    board with chalk shapes, a poster (atlas cell 0) or a café menu of colour blocks. No lettering."""
    t, w = .025, .6
    for side in (1, -1):
        n = Vector((0, side, .24)).normalized()        # the outer face: toward +-Y and a little up
        up = Vector((0, -side * .24, 1)).normalized()
        length = (1 - t * n.z) / up.z
        with m.frame((0, side * .25, t * n.z), n, up):
            m.box(0, -t / 2, 0, w, t, length, "@1")
            z0, z1 = .12, length - .08
            if face == "poster":
                m.poster(-.24, .24, z0 + .02, z0 + .74, poster_atlas.PORTRAIT)
                continue
            sc.rect_decal(m, -.25, .25, z0, z1, "chalk-board" if face == "chalk" else "menu-cream")
            if face == "chalk":
                sk.annulus(m, 2 * LAYER, 0, z1 - .2, .07, .09, 10, "chalk")
                for k, zc in enumerate((.42, .26)):
                    pts = [(-.18 + .045 * i, zc + .025 * math.sin(i * 1.3 + k)) for i in range(9)]
                    sk.strip(m, 2 * LAYER, pts, .008, "chalk")
            else:
                sk.disc(m, 2 * LAYER, 0, z1 - .19, .11, 10, "menu-red")
                sc.rect_decal(m, -.2, .2, .40, .5, "menu-green", 2)
                sc.rect_decal(m, -.2, .2, .2, .32, "menu-gold", 2)


# ---------------------------------------------------------------- café barriers ------------------------------------------------------
# cafe-barrier: slot 1 the panel (fabric, timber stain, or the glass panel's frame)

def cafe_barrier(m, lod, kind):
    """A café barrier section, 1.5 m along X (ends at +-0.75), 1.0 m high: two black posts on flat feet, a top rail, and a fabric
    banner, a framed glass panel or three timber slats."""
    for x in (-.72, .72):
        m.box(x, 0, 0, .06, .40, .02, "frame-dark")
        m.beam((x, 0, .01), (x, 0, 1.0), .022, "frame-dark", 6)
    m.beam((-.72, 0, .97), (.72, 0, .97), .015, "frame-dark" if kind != "glass" else "@1", 4)
    if kind == "fabric":
        m.box(0, 0, .25, 1.42, .01, .68, "@1")
    elif kind == "glass":
        m.box(0, 0, .15, 1.42, .012, .78, "glass", sheen=True)
        m.beam((-.72, 0, .14), (.72, 0, .14), .015, "@1", 4)
    else:
        for z in (.22, .47, .72):
            m.box(0, 0, z, 1.42, .02, .18, "@1")


# ---------------------------------------------------------------- market stalls, newsstands ---------------------------------------
# market: slot 1 the canopy's coloured stripes; state 0 a newsstand's shutter closed (0) / open (1)

def stall_frame(m, lod):
    """A 3.0 x 2.0 m market barrow: a timber top at 0.85 m on legs, four poles and a striped pitched canopy (eaves 2.22 m, ridge
    2.55 m) of eight stripes, slot 1 alternating with white."""
    m.box(0, 0, .80, 3.0, 1.4, .05, "timber")
    if not lod:
        for x in (-1.4, 1.4):
            for y in (-.6, .6):
                m.box(x, y, 0, .06, .06, .81, "timber-dark")
    for x in (-1.45, 1.45):
        m.beam((x, -.95, .82), (x, .95, .82), .015, "frame-dark", 4)          # the poles' cross brace, through the top
        for y in (-.95, .95):
            m.beam((x, y, 0), (x, y, 2.30), .022, "frame-dark", 6 if not lod else 4)
    gable = [(-1.05, 2.22), (-1.05, 2.25), (0, 2.55), (1.05, 2.25), (1.05, 2.22), (0, 2.52)]
    k = 8 if not lod else 4
    sc.prism_x(m, gable, [-1.6 + 3.2 * i / k for i in range(k + 1)], ["@1" if i % 2 == 0 else "canopy-white" for i in range(k)])


def heaps(m, colours):
    """LOD1 goods: four low heaps on the top, one colour each."""
    for i, (x, y) in enumerate(((-.75, -.35), (.75, -.35), (-.75, .35), (.75, .35))):
        sc.rect(m, x, y, [(.845, 1.3, .55), (.95, 1.3, .55), (1.0, 1.0, .35)], colours[i % len(colours)])


def market_stall(m, lod, goods):
    """A market stall: the barrow and canopy with fruit and veg in crates, buckets of flowers, or general goods (boxes on the top,
    goods hanging from a rail between the front poles)."""
    stall_frame(m, lod)
    rng = random.Random({"fruit": 1, "flowers": 2, "general": 3}[goods])
    if goods == "general" and not lod:
        m.beam((-1.45, .95, 2.0), (1.45, .95, 2.0), .015, "frame-dark", 4)
        for i in range(6):
            m.box(-1.1 + .44 * i, .95, 1.45, .32, .04, .56, GOODS[i % 4])   # hung from the rail
    if lod:
        return heaps(m, FRUIT if goods == "fruit" else BLOOMS if goods == "flowers" else GOODS)
    for row, y in enumerate((-.33, .33)):
        for i in range(4):
            x = -1.1 + i * .73
            if goods == "fruit":
                m.box(x, y, .845, .6, .5, .13, "crate")
                colour = FRUIT[(i + 2 * row) % 5]
                for gx in (-.18, 0, .18):
                    for gy in (-.12, .12):
                        gem(m, x + gx, y + gy, 1.0, .085, colour)
            elif goods == "flowers":
                for bx in (-.15, .15):
                    sk.turned(m, [(.845, .11), (1.12, .14)], "bucket", 6, x=x + bx, y=y)
                    for j in range(3):
                        a = j * math.tau / 3 + bx
                        gem(m, x + bx + .07 * math.cos(a), y + .07 * math.sin(a), 1.19, .08, BLOOMS[(i + j + row) % 5])
            else:
                h = rng.uniform(.15, .35)
                m.box(x + rng.uniform(-.05, .05), y + rng.uniform(-.04, .04), .845, rng.uniform(.4, .6), rng.uniform(.35, .5), h,
                      GOODS[(i + row) % 4])
                h2 = rng.uniform(.1, .2)
                m.box(x + rng.uniform(-.08, .08), y + rng.uniform(-.06, .06), .84 + h, rng.uniform(.22, .32), rng.uniform(.2, .3), h2,
                      GOODS[(i + row + 1) % 4])
                m.box(x + rng.uniform(-.05, .05), y + rng.uniform(-.04, .04), .835 + h + h2, rng.uniform(.12, .18), rng.uniform(.12, .18),
                      rng.uniform(.08, .14), GOODS[(i + row + 2) % 4])


def newsstand(m, lod, flower=False):
    """A street kiosk, 2.0 x 1.2 x 2.4 m: its counter opening toward the footway (+Y) under a roof lip; the shutter down (state 0) or
    up (state 1) over a sloped rack of magazines (coloured blocks, no titles), or of flower buckets on the flower stand."""
    m.box(0, 0, 0, 2.0, 1.2, 2.22, "@1")
    sc.rect(m, 0, .1, [(2.2, 2.2, 1.6), (2.32, 2.2, 1.6), (2.4, 2.0, 1.4)], ["@1-cavity", "@1"])
    with m.frame((0, .6, 0)):
        sc.rect_decal(m, -.85, .85, .95, 2.0, "liner-cavity")
    m.box(0, .7, .9, 1.8, .22, .05, "timber")                                    # the counter, from inside the wall
    with m.shown(0, 0b001):
        m.box(0, .615, .92, 1.78, .03, 1.1, "shutter")
        if not lod:
            with m.frame((0, .63, 0)):
                for k in range(5):
                    sc.rect_decal(m, -.86, .86, 1.08 + k * .2, 1.095 + k * .2, "seam")
    with m.shown(0, 0b010):
        p0, p1 = Vector((0, 1.0, .3)), Vector((0, .55, .88))
        sc.prism_x(m, [(.55, .3), (1.0, .3), (.55, .88)], (-.85, .85), "timber")
        if lod:
            return
        up = (p1 - p0).normalized()
        if flower:
            for i in range(6):
                for j, (y, z) in enumerate(((.88, .45), (.70, .70))):
                    x = -.7 + i * .28
                    sk.turned(m, [(z - .05, .08), (z + .18, .1)], "bucket", 6, x=x, y=y)
                    gem(m, x, y, z + .26, .09, BLOOMS[(i + j) % 5])
            return
        with m.frame(p0, up.cross(Vector((1, 0, 0))), up):
            for i in range(6):
                for j in range(2):
                    x0 = -.78 + i * .265
                    sc.rect_decal(m, x0, x0 + .2, .08 + j * .33, .32 + j * .33, (sc.STICKERS + BLOOMS)[(i * 3 + j) % 9])


# ---------------------------------------------------------------- trolleys -------------------------------------------------------------
# trolley: slot 1 the handle (a neutral set: no chain's colours); state 0 shopping bags in the basket (1)
# trolley-bay: slot 1 the frame; state slots 0-2 the first, second and third (and fourth) rows

def trolley(m, y0=0., z0=0., lod=0, bags=False):
    """A shopping trolley along Y, 0.95 x 0.56 x 1.0 m, its handle at -Y: a tapered wire basket (an open tray: outer wall, rim, inner
    wall, floor), a chassis on four castors, the coloured handle. A nested trolley rides z0 higher, as the real ones lift."""
    def ring(d, z):
        return [(x, y0 + y, z0 + z) for x, y in ((-.27 + d, -.40 + d), (.27 - d, -.40 + d), (.22 - d, .45 - d), (-.22 + d, .45 - d))]
    if lod:
        m.profile([ring(0, .45), ring(0, .90)], ["wire"] * 6)
        m.box(0, y0 + .40, 0, .36, .03, z0 + .47, "steel")
        for x in (-.23, .23):
            m.box(x, y0 - .405, 0, .03, .03, z0 + 1.0, "steel")
        m.box(0, y0 - .41, z0 + .98, .56, .04, .04, "@1")
        return
    m.profile([ring(0, .45), ring(0, .90), ring(.015, .90), ring(.015, .47)], ["wire"] * 9 + ["wire-cavity"] * 5)
    for s in (-1, 1):
        m.beam((s * .20, y0 - .38, z0 + .13), (s * .16, y0 + .42, z0 + .13), .012, "steel", 4)
        m.beam((s * .16, y0 + .40, z0 + .13), (s * .17, y0 + .40, z0 + .46), .012, "steel", 4)
        m.beam((s * .20, y0 - .39, z0 + .13), (s * .25, y0 - .43, z0 + 1.0), .012, "steel", 4)
        for x, y in ((s * .22, -.38), (s * .17, .40)):
            m.box(x, y0 + y, .05, .02, .04, z0 + .10, "steel")   # the fork, inside the wheel's width
            m.beam((x - .015, y0 + y, .055), (x + .015, y0 + y, .055), .055, "tyre", 6)
    m.beam((-.28, y0 - .43, z0 + 1.0), (.28, y0 - .43, z0 + 1.0), .02, "@1", 6)
    if bags:
        with m.shown(0, 0b010):
            for k, (x, y, c) in enumerate(((-.1, -.15, "bag-white"), (.1, .05, "bag-green"), (-.05, .25, "bag-white"))):
                sc.lump(m, x, y0 + y, z0 + .68, .12, .12, .22, c, 50 + k)


def trolley_row(m, lod, n):
    """n trolleys nested 0.24 m apart (each 12 mm higher), centred on the pivot: 4 is 1.7 m, 8 is 2.7 m."""
    shift = (n - 1) * .24 / 2
    for k in range(n):
        trolley(m, shift - k * .24, k * .012, lod)


def trolley_bay(m, lod, lanes):
    """A trolley bay, 2.5 m deep, 0.75 m a lane: four posts under a flat roof (soffit 2.2 m), lane rails, a stop bar at the front
    (+Y) the rows nose into; rows of five nested trolleys, lane 1-3 on state slots 0-2 (lane 4 with lane 3)."""
    w = lanes * .75 + .3
    for x in (-w / 2, w / 2):
        for y in (-1.1, 1.1):
            m.box(x, y, 0, .08, .08, 2.21, "@1", .01 if not lod else 0)
    sc.rect(m, 0, 0, [(2.2, w + .2, 2.7), (2.32, w + .2, 2.7)], ["@1"])
    m.box(0, 1.08, .6, w, .06, .15, "@1")                                       # the stop bar, into the front posts
    for k in range(lanes + 1 if not lod else 0):
        x = -w / 2 + .15 + k * .75
        m.beam((x, -1.1, .45), (x, 1.08, .45), .02, "@1", 4)
        m.box(x, -1.1, 0, .05, .05, .46, "@1")
    for k in range(lanes):
        x = -w / 2 + .15 + (k + .5) * .75
        with m.shown(min(k, 2), 0b010), m.moved(lambda p, x=x: p + Vector((x, 0, 0))):
            if lod:
                m.box(0, .14, .05, .5, 1.85, .85, "wire")                         # the row as one block, its nose in the bar
                m.box(0, -.79, .88, .56, .05, .05, "@1")
            else:
                for j in range(5):
                    trolley(m, .64 - j * .24, j * .012, 1)


# ---------------------------------------------------------------- build ---------------------------------------------------------------

L, O, SMALL, MEDIUM = sc.lods, sc.one, sc.SMALL, sc.MEDIUM
ASSETS = [
    ("a-board-chalk", O(a_board, face="chalk"), SMALL),
    ("a-board-poster", O(a_board, face="poster"), SMALL),
    ("a-board-menu", O(a_board, face="menu"), SMALL),
    ("cafe-barrier-fabric", O(cafe_barrier, kind="fabric"), SMALL),
    ("cafe-barrier-glass", O(cafe_barrier, kind="glass"), SMALL),
    ("cafe-barrier-timber", O(cafe_barrier, kind="timber"), SMALL),
    ("market-stall-fruit", L(market_stall, goods="fruit"), MEDIUM),
    ("market-stall-flowers", L(market_stall, goods="flowers"), MEDIUM),
    ("market-stall-general", L(market_stall, goods="general"), MEDIUM),
    ("newsstand", L(newsstand), MEDIUM),
    ("newsstand-flower", L(newsstand, flower=True), MEDIUM),
    ("shopping-trolley", (lambda m: trolley(m, bags=True), lambda m: trolley(m, lod=1)), SMALL),
    ("trolley-row-4", L(trolley_row, n=4), MEDIUM),
    ("trolley-row-8", L(trolley_row, n=8), MEDIUM),
    ("trolley-bay-4", L(trolley_bay, lanes=4), MEDIUM),
    ("trolley-bay-2", L(trolley_bay, lanes=2), MEDIUM),
]

if __name__ == "__main__":
    sc.run(ASSETS)
