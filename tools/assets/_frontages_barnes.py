"""W5 barnes: the route's local frontage families (LocalDistricts castelnau, barnes-village and shepherds-bush-road; Barnes.Style
picks the elevation). Composed from frontages.py's Bay builders and look-only open photographs (content/urban/SOURCES.md, W5 barnes):

CastelnauVilla: Castelnau's paired villas of the 1840s (Nos. 113/115 and their neighbours, geograph 3417208): one house of a pair a
bay, London stock brick between white stucco quoin pilasters, a stucco plinth with steps up to a ground floor of round-headed door and
window in stucco rings, a first floor of two architraved sashes, a deep stucco eaves frieze and a low hipped slate roof with the pair's
chimney stack at the party wall, 6.6 m to the ridge to fit OSM's two-storey houses. Two stock elevations (door left, then right:
LondonFrontages.Appearance alternates them along a wall, so a pair's two bays mirror), the white-painted stucco house with its Doric
porch, and the three-storey house with a two-storey canted bay for the taller plots.

BarnesVillage: Church Road and Barnes High Street (geograph 4837228, 2336468): two-storey shops (red brick under a tile-hung gable;
painted stucco under a blocking course) and the three-storey parades by the Green (stock brick with red segmental arches under a
shaped gable with its roof running back; red brick with a canted oriel through two floors under a coped parapet), painted timber shopfronts and awnings.

BushTerrace: Shepherd's Bush Road's Victorian terraces (the street's Geograph photographs on Commons): shops under two storeys of stock brick or
cream stucco, and the houses (many now hotels) over a semi-basement, a columned porch up its steps beside a two-storey cream canted
bay, a second floor of sashes and a parapet.

No family carries a roofline split (Barnes.Style pins each wall's elevation by height and use): all are OWN_ROOFS. No real shop
names: the fascias read the kit's invented names (frontage_signs.py).
"""
import math

from frontages import Bay

VILLA_W, SHOP_W, TERRACE_W = 7.2, 5.0, 6.0


def steps(b, x, top, width=1.6, depth=1.05):
    """A flight of three steps up to a raised ground floor at `top`, its foot `depth` out from the front."""
    for k in range(3):
        h = top * (k + 1) / 3 + (.02 if k == 2 else 0)   # the top step stands just proud of the plinth
        # Each step's back and foot sit a little deeper than the one below's: no two faces share a plane.
        b.box(x, (depth - .27 * k) / 2, .007 * k, width - .1 * k, depth - .25 * k, h - .007 * k, "stone")


def round_head(b, x, z, w, h, ring="cream", door=False):
    """A round-headed opening, a sash or a panelled door under a fanlight, in a ring of stucco voussoirs; spring at z+h."""
    if door:
        b.box(x, .05, z - .035, w + .12, .105, h + .07, "reveal")
        b.box(x, .09, z, w - .06, .08, h - .06, "paint", bevel=.02)
        for dz in (.3, 1.2):
            for side in (-1, 1):
                b.box(x + side * w * .21, .135, z + dz, w * .3, .03, .75, "paint", bevel=.012)
        b.box(x + w * .3, .14, z + 1.0, .07, .05, .07, "gold")
        b.box(x, .105, z + h - .07, w, .08, .09, "sash")   # the transom under the fanlight
    else:
        b.sash(x, z, w, h, face=.208, rows=2, lintel=False)
    spring, radius = z + h + .02, w / 2
    b.dressed.append((x - radius - .25, x + radius + .25, z, spring + radius + .25))
    arc = [(x + radius * math.cos(i * math.pi / 12), spring + radius * math.sin(i * math.pi / 12)) for i in range(13)]
    b.front(.106, arc, "glass")
    for i in range(7):
        a, c = math.pi * i / 7, math.pi * (i + 1) / 7
        points = [(x + r * math.cos(t), spring + r * math.sin(t))
                  for r, t in ((radius - .012, a + .006), (radius + .2, a + .006), (radius + .2, c - .006), (radius - .012, c - .006))]
        depth = .2 if i == 3 else .15   # the keystone stands proud
        b.add([(xx, y, zz) for y in (.019, depth) for xx, zz in points],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], ring)
    for a, c in zip(arc, arc[1:]):
        b.beam((a[0], .15, a[1]), (c[0], .15, c[1]), .03, "sash", 4)
    b.box(x, .143, spring, .04, .055, radius - .02, "sash")


def canted_bay(b, x, floors, w, finish="cream"):
    """A canted bay through the given floors (z, height): a chamfered stucco box a floor, three lights on its face, a cap."""
    for z, h in floors:
        b.box(x, .45, z, w, .96, h - .06, finish, bevel=.36)
        b.box(x, .47, z + .32, w + .06, 1.02, .14, "stone", bevel=.37)   # the sill course
        b.box(x, .46, z + h - .25, w + .1, 1.06, .3, "cream" if finish != "cream" else "stone", bevel=.38)   # the cap, over the joint
        face = w - .72
        for j in (-1, 0, 1):
            px = x + face / 3 * j
            b.cut_glass(px, z + .5, face / 3 - .16, h - 1.0, .938)
            b.box(px, .945, z + .5 + (h - 1.0) * .62, face / 3 - .17, .05, .05, "sash")
        for j in (-1.5, -.5, .5, 1.5):
            b.box(x + face / 3 * j, .95, z + .47, .07, .07, h - .94, "sash")


def porch(b, x, base, top, width=2.0, finish="cream"):
    """A Doric porch: two columns from the top step to an entablature over the door."""
    for side in (-1, 1):
        cx = x + side * (width / 2 - .2)
        b.box(cx, .78, base, .4, .4, .14, finish, bevel=.03)
        b.lathe(cx, .78, [(base + .13, .15), (top - .3, .13), (top - .12, .17)], finish, 8)
    b.box(x, .5, top - .14, width + .1, .98, .44, finish)
    b.box(x, .52, top + .28, width + .2, 1.06, .12, "stone", bevel=.03)


def quoins(b, z0, z1, finish="cream", size=.46):
    """Giant stucco pilasters at the bay's ends (a pair's corners and its party wall)."""
    for side in (-1, 1):
        b.box(side * (b.width / 2 - .006 - size / 2), .11, z0, size, .22, z1 - z0, finish)


def rusticated(b, z0, z1):
    """A painted ground floor's banded rustication: a stucco face with sunk joints."""
    b.band(z0, z1 - z0, .08, "cream", inset=.02)
    for z in [z0 + .7 * k for k in range(1, int((z1 - z0) / .7) + 1)]:
        b.band(z, .035, .1, "shadow", inset=.04, back=.06)


def hipped(b, foot, rise=.56, stack_x=0.0, dormer_x=None):
    """The villa's low hipped slate roof over deep eaves (Castelnau's Italianate pitch, so the front fits OSM's two-storey height near
    1:1), the pair's chimney stack at the party wall and, when dormer_x is given, a lead dormer. The roofline is a gable in the
    manifest (eaves at foot, its ridge under 2 m above)."""
    width = b.width - .01
    run = rise * 1.75
    section = [(.62, foot - .02), (.62 - run, foot + rise), (-3.2, foot + rise), (-3.2, foot - .02)]
    b.add([(u, y, z) for u in (-width / 2, width / 2) for y, z in section],
          [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "slate")
    if dormer_x is not None:
        b.box(dormer_x, -.47, foot + .1, .95, 1.0, 1.12, "lead")
        b.sash(dormer_x, foot + .42, .55, .6, face=.12, rows=1, sill=False, lintel=False)
        b.box(dormer_x, -.45, foot + 1.22, 1.08, 1.08, .08, "lead", bevel=.02)
    b.stack(stack_x, -1.9, foot + .3, foot + 1.3)
    b.roof_kind, b.foot, b.top = "gable", foot, foot + rise


def villa(wall="stock", hand=-1, porched=False):
    """CastelnauVilla, two storeys over a stucco plinth, 6.6 m to its ridge (most of Castelnau's houses are OSM's 6.4 m): hand -1 the
    door on the left and the stack on the right, +1 mirrored. LondonFrontages.Appearance alternates 0 and 1 along a wall, so a pair's
    two bays read doors outside, stacks paired at the party wall."""
    b = Bay(VILLA_W, 6.06, wall)
    b.rows = 2
    door, window = hand * 1.75, -hand * 1.75
    b.band(.02, .53, .17, "cream", back=.02)   # the stucco plinth
    quoins(b, .55, 5.62)
    steps(b, door, .55)
    if wall == "cream":
        rusticated(b, .56, 2.95)
    round_head(b, door, .6, 1.05, 2.05, door=True)
    round_head(b, window, .9, 1.2, 1.75)
    if porched:
        porch(b, door, .55, 3.45)
    b.band(3.55, .1, .2, "cream")   # the first floor's sill course
    b.dress = "architrave"
    for x in (door, window):
        b.sash(x, 3.9, 1.1, 1.4, rows=3)
    b.band(5.62, .4, .34, "cream" if wall != "cream" else "stone")   # the deep eaves frieze
    hipped(b, 6.06, stack_x=-hand * (b.width / 2 - .7))
    return b


def bay_villa(wall="stock", hand=1):
    """CastelnauVilla's taller plot: three storeys over a semi-basement, a two-storey canted bay beside the columned porch."""
    b = Bay(VILLA_W, 9.4, wall)
    b.rows = 3
    door, window = hand * 1.9, -hand * 1.35
    b.band(.02, .78, .17, "cream", back=.02)
    quoins(b, .78, 8.96)
    steps(b, door, .8, width=1.5)
    round_head(b, door, .86, 1.05, 2.2, door=True)
    porch(b, door, .8, 3.86, width=1.9)
    canted_bay(b, window, [(.8, 3.1), (3.9, 2.85)], 3.1)
    b.dress = "architrave"
    b.band(3.86, .12, .2, "cream")
    b.sash(door, 4.3, 1.05, 1.7, rows=3)
    b.band(6.6, .1, .18, "cream")
    for x in (door, window - .7, window + .7):
        b.sash(x, 7.0, .95, 1.45, rows=2)
    b.band(8.96, .44, .34, "cream")
    hipped(b, 9.4, rise=.6, stack_x=-hand * (b.width / 2 - .7))
    return b


def village_shop(gable):
    """BarnesVillage, two storeys: red brick under a tile-hung gable, or painted stucco under a blocking course."""
    wall = "brick" if gable else "cream"
    b = Bay(SHOP_W, 6.2 if gable else 6.5, wall)
    b.rows = 2
    b.shop(SHOP_W - .5, 3.1, fabric=gable, display="bakery" if gable else "books")
    b.band(3.84, .18, .24, "stone" if gable else "cream")
    if gable:
        # A three-light window, then the gable: hung tiles under white bargeboards, a small light and a finial at the apex.
        b.sash(0, 4.3, 2.5, 1.45, frame="sash", cols=3, rows=2)
        b.band(5.98, .22, .26, "stone")
        # The hung tiles are darker than the brick below, kicked out in three shadow courses.
        apex, eave = 7.7, 6.2
        b.add([(x, y, z) for y in (-1.5, .05) for x, z in [(-2.35, eave), (2.35, eave), (0, apex)]],
              [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "darkbrick")
        for z in (6.5, 6.85, 7.2):
            half = 2.35 * (apex - z - .05) / (apex - eave) - .14
            b.box(0, .06, z, 2 * half, .04, .05, "wine")
        for side in (-1, 1):
            b.beam((side * 2.45, .1, eave - .02), (0, .1, apex + .06), .09, "sash", 4)
        b.box(0, .1, apex - .05, .12, .12, .45, "sash")
        b.sash(0, 6.45, .7, .55, face=.2, rows=1, sill=False, lintel=False)
        b.roof_kind, b.foot, b.top = "gable", eave, apex
    else:
        b.dress = "architrave"
        for x in (-1.2, 1.2):
            b.sash(x, 4.3, 1.1, 1.55, rows=3)
        b.cornice(6.02)
        b.band(6.5, .66, .16, "cream")   # the blocking course
        b.band(7.16, .12, .24, "stone")
        b.top = 7.28
    return b


def village_parade(oriel):
    """BarnesVillage, three storeys: stock brick with red segmental arches under a shaped gable, or red brick with a canted oriel through
    the upper floors under a coped parapet."""
    wall = "brick" if oriel else "stock"
    b = Bay(SHOP_W, 9.4, wall)
    b.rows = 3
    b.shop(SHOP_W - .5, 3.3, fabric=not oriel, display="produce" if not oriel else "records")
    b.band(4.04, .2, .24, "stone")
    if oriel:
        # The oriel's face stands at y .5; its lights' reveals sink into it and the glass stands just proud.
        b.rectangular(-.75, .25, [(4.5, 2.6, .44), (4.62, 2.5, .5), (8.85, 2.5, .5), (9.0, 2.66, .46)], "cream", bevel=.2)
        for z in (4.9, 7.0):
            for x, lw in ((-1.75, .42), (-.75, .92), (.25, .42)):
                b.box(x, .515, z - .03, lw + .07, .05, 1.66, "reveal")
                b.cut_glass(x, z, lw, 1.6, .547)
                for t in (-.5, .5):
                    b.box(x + lw * t, .55, z - .02, .05, .04, 1.64, "sash")
            b.box(-.75, .3, z - .27, 2.62, .62, .1, "stone", bevel=.04)
        for z in (4.9, 7.0):
            b.sash(1.65, z, .95, 1.6, rows=3)
        b.cornice(8.92)
        b.roof("parapet", foot=9.4)
    else:
        for z, h in ((4.6, 1.8), (6.95, 1.6)):
            for x in (-1.2, 1.2):
                b.sash(x, z, 1.12, h, rows=3, lintel=False)
                # A segmental arch of red brick over the window, a stone key.
                b.rectangular(x, .1, [(z + h + .02, 1.42, .16), (z + h + .3, 1.42, .16)], "brick")
                b.box(x, .14, z + h, .2, .2, .36, "stone", bevel=.02)
        b.band(4.4, .08, .14, "brick")
        b.band(6.75, .08, .14, "brick")
        b.cornice(8.92)
        # The shaped (Dutch) gable over the bay, coped in stone, with a round window.
        base = 9.4
        shape = [(-2.3, base), (2.3, base), (2.3, base + .7), (1.7, base + .7), (1.7, base + 1.3), (1.0, base + 1.9),
                 (-1.0, base + 1.9), (-1.7, base + 1.3), (-1.7, base + .7), (-2.3, base + .7)]
        n = len(shape)
        b.add([(x, y, z) for y in (-.06, .2) for x, z in shape],
              [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], wall)
        for (xa, za), (xc, zc) in zip(shape[2:-1], shape[3:]):
            b.beam((xa, .23, za + .04), (xc, .23, zc + .04), .06, "cream", 4)
        # The roof behind it runs back from the street, its slates seen past the gable's shoulders.
        b.add([(x, y, z) for y in (-.05, -2.6) for x, z in [(-2.25, base), (2.25, base), (0, base + 1.75)]],
              [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "slate")
        b.box(0, .2, base + .55, .8, .06, .8, "reveal")
        b.cut_glass(0, base + .6, .7, .7, .232)
        b.roof_kind, b.foot, b.top = "gable", base, base + 1.9
    return b


def bush_shop(stucco):
    """BushTerrace's shop: a shopfront under two storeys of stock brick, or of cream stucco with an iron balcony and a balustrade."""
    wall = "cream" if stucco else "stock"
    b = Bay(TERRACE_W, 9.6, wall)
    b.rows = 3
    b.shop(TERRACE_W - .6, 3.4, fabric=not stucco, display="produce" if not stucco else "bakery")
    b.band(4.14, .2, .24, "cream")
    for k, (z, h) in enumerate(((4.75, 1.9), (7.5, 1.4))):
        b.dress = "architrave" if k == 0 else None   # plain stone lintels on the second floor, under the cornice
        for x in (-1.45, 1.45):
            b.sash(x, z, 1.2, h, rows=3)
        if stucco and k == 0:
            b.balcony(z - .3, 4.6)
    b.cornice(9.12, True)
    b.roof("parapet", foot=9.6, accent="cream")
    return b


def bush_house(stucco, hand=1):
    """BushTerrace's house (many now hotels): over a semi-basement a columned porch up its steps beside a two-storey cream canted
    bay, a sash over the porch, a second floor of sashes, a cornice and a parapet."""
    wall = "cream" if stucco else "stock"
    b = Bay(TERRACE_W, 9.9, wall)
    b.rows = 3
    door, window = hand * 1.7, -hand * 1.15
    b.band(.02, .98, .17, "cream", back=.02)
    if stucco:
        rusticated(b, 1.01, 3.97)
    steps(b, door, 1.0, width=1.5, depth=1.1)
    round_head(b, door, 1.06, 1.0, 2.15, door=True)
    porch(b, door, 1.0, 4.0, width=1.85)
    canted_bay(b, window, [(1.0, 3.0), (4.0, 2.8)], 3.0)
    b.dress = "architrave"
    b.band(3.97, .12, .2, "cream")
    b.sash(door, 4.6, .95, 1.6, rows=3)
    b.band(6.85, .1, .18, "cream")
    for x in (door, window - .65, window + .65):
        b.sash(x, 7.15, .9, 1.55, rows=3)
    b.cornice(9.42, True)
    b.roof("parapet", foot=9.9, accent="cream")
    return b


MODELS = {
    "castelnau-villa": lambda: villa("stock", -1),
    "castelnau-villa-pair": lambda: villa("stock", 1),
    "castelnau-stucco-villa": lambda: villa("cream", -1, porched=True),
    "castelnau-bay-villa": lambda: bay_villa("stock", 1),
    "barnes-gable-shop": lambda: village_shop(True),
    "barnes-stucco-shop": lambda: village_shop(False),
    "barnes-shaped-gable": lambda: village_parade(False),
    "barnes-oriel-parade": lambda: village_parade(True),
    "bush-shop-terrace": lambda: bush_shop(False),
    "bush-stucco-shops": lambda: bush_shop(True),
    "bush-bay-house": lambda: bush_house(False, 1),
    "bush-stucco-house": lambda: bush_house(True, -1),
}
# Sign rows (frontage_signs.py, eight names a block: pubs 0, cafés 8, ... books and records 40, grocers 56): the shops read their display's block. The houses carry no fascia,
# but a lettered family keeps the pub block (0) for its pub fronts only, so they name their row's blocks.
FAMILIES = {
    "CastelnauVilla": [(name, 0) for name in list(MODELS)[:4]],
    "BarnesVillage": list(zip(list(MODELS)[4:8], (8, 40, 56, 40))),   # cafés, books, grocers, records (the books block)
    "BushTerrace": list(zip(list(MODELS)[8:], (56, 8, 56, 8))),        # grocers, cafés
}
OWN_ROOFS = {"CastelnauVilla", "BarnesVillage", "BushTerrace"}
