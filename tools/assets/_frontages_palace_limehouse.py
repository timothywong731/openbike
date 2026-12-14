"""W5 palace-limehouse (Task 10, R1): the East End's own frontage families along Cable Street, Royal Mint Street and the
Shadwell-Limehouse end of route `palace-limehouse` (LocalDistricts "cable-street"; Core: CableStreet.Style picks the elevation).

- CableTerrace: the Georgian and early Victorian terraces (192-230 Cable Street, Grade II, and their like on Royal Mint Street,
  Cannon Street Road and Horseferry Road): yellow stock brick, three storeys over a basement behind area railings, six-over-six
  sashes under flat gauged-brick arches diminishing upward, a dark panelled door under a fanlight up its steps, a parapet with its
  stack; the same terrace with a shopfront, the corner pub's dark green tiled ground floor, and the four-storey Victorian shops of
  Royal Mint Street.
- StepneyWalkup: the 1930s council walk-ups (Fisher, Chamberlain, Gosling, Newton and Richard Neale Houses): red-brown brick or
  cream render over a red-painted plinth, small-paned sashes under brick lintels, a projecting stair tower with its staggered lights
  and the access balconies beside it behind iron railings, white eaves and a steep dark clay-tile hipped roof with tall stacks;
  three, four or five storeys.
- StepneyDeck: the post-war deck-access and maisonette slabs (1950s-70s): brown or yellow brick, continuous concrete galleries on the
  street side behind solid brick or steel balustrades, a regular rhythm of front doors and windows, a flat roof behind a low parapet.

Proportions from OSM's footprints and building:levels, the EA LiDAR eaves in facades.json and look-only Commons and Geograph
photographs of Cable Street (content/urban/SOURCES.md, W5 palace-limehouse); nothing traced. No lettering: the shop and pub fascias
are plain painted boards (their sign faces repainted), and no family carries a roofline split (CableStreet.Style pins each wall's
elevation by its building's height and use): all are OWN_ROOFS.
"""
import frontages
from _frontages_barnes import steps   # the three steps up to a raised ground floor
from frontages import Bay

# Two finishes of this kit's own: the walk-ups' dark clay roof tiles (plain, so the hipped roof stands apart from the red brick
# under it) and the post-war slabs' brown brick (brick-textured, a brick wall for the kit's dressings).
frontages.FINISH.setdefault("rooftile", ("5d3d33", 1))
frontages.FINISH.setdefault("brownbrick", ("6c5041", .28))
frontages.BRICK_WALLS.add("brownbrick")

TERRACE_W, WALKUP_W, DECK_W = 4.6, 9.0, 7.2


def plain_fascia(b, start):
    """Repaint the sign faces added since `start` as plain fascia paint: these families carry no lettering."""
    b.finishes[start:] = [("paint", s) if f == "sign" else (f, s) for f, s in b.finishes[start:]]


# CableTerrace ----------------------------------------------------------------------------------------------------------------------

def gauged(b, x, z, w, h, cols=3, rows=4):
    """A sash (six over six by default) under a flat arch of rubbed red brick, a stone sill below."""
    b.sash(x, z, w, h, cols=cols, rows=rows, lintel=False)
    b.box(x, .066, z+h+.02, w+.34, .108, .3, "brick")


def area(b, door=None):
    """The basement area: its stone coping along the front and the iron railings on it, broken by the door's steps."""
    w = b.width
    b.box(0, .575, -.06, w-.02, 1.05, .12, "stone")   # 1.10 m out: the kit's deepest projection
    xs = [-w/2+.12 + .2*k for k in range(int((w-.24)/.2)+1)]
    runs = [(-w/2+.06, w/2-.06)] if door is None else [(-w/2+.06, door-.86), (door+.86, w/2-.06)]
    for a, c in runs:
        if c - a < .3:
            continue
        for x in xs:
            if a + .04 < x < c - .04:
                b.beam((x, 1.04, .01), (x, 1.04, 1.08), .014, "iron", 4)
        b.box((a+c)/2, 1.04, 1.03, c-a, .05, .06, "iron")
        b.box((a+c)/2, 1.04, .2, c-a, .04, .04, "iron")


def georgian_door(b, x, base):
    """A panelled door, painted near-black, under a rectangular fanlight and a gauged arch; its steps cross the area."""
    b.box(x, .05, base-.02, 1.16, .105, 2.86, "reveal")
    b.box(x, .085, base, 1.0, .06, 2.16, "ink")
    for dz in (.18, 1.15):
        for side in (-1, 1):
            b.box(x+side*.23, .112, base+dz, .36, .03, .8, "ink", bevel=.012)
    b.box(x+.3, .118, base+1.05, .06, .04, .06, "gold")
    b.cut_glass(x, base+2.25, .98, .5, .108, warm=True)
    b.box(x, .1, base+2.18, 1.04, .07, .08, "sash")
    for dx in (-.25, .25):
        b.box(x+dx, .118, base+2.24, .035, .03, .52, "sash")
    b.box(x, .066, base+2.86, 1.5, .108, .3, "brick")
    b.box(x, .07, base+2.79, 1.24, .12, .09, "stone", bevel=.012)   # the door's head moulding, under the arch


def terrace_house(wall="stock"):
    """Three storeys over a basement, two windows wide (192-230 Cable Street's narrow plots): the door and a window on the raised
    ground floor, two tall sashes on the first floor, two shorter on the second, a parapet close over their arches."""
    b = Bay(TERRACE_W, 9.15, wall)
    b.rows = 3
    door = .95
    area(b, door)
    steps(b, door, .44, width=1.3, depth=1.08)
    georgian_door(b, door, .46)
    gauged(b, -.95, 1.0, 1.0, 1.8)
    for x in (-.95, .95):
        gauged(b, x, 3.95, 1.0, 2.05)
        gauged(b, x, 6.85, 1.0, 1.5)
    b.band(3.7, .1, .15, "stone")
    b.roof("parapet")
    return b


def terrace_shop(floors=2):
    """The terrace with a shopfront: a painted shop under two (or, on Royal Mint Street, three) storeys of stock brick."""
    heads = [(4.55, 1.85, 4), (7.3, 1.55, 4), (9.85, 1.3, 4)][:floors]
    top = heads[-1][0] + heads[-1][1] + .6
    b = Bay(TERRACE_W, top, "stock")
    b.rows = 1 + floors
    start = len(b.finishes)
    b.shop(TERRACE_W-.5, 3.25, fabric=True, display="produce" if floors == 2 else "bakery")
    plain_fascia(b, start)
    b.band(3.98, .2, .24, "stone")
    for z, h, rows in heads:
        for x in (-.95, .95):
            gauged(b, x, z, 1.0, h, rows=rows)
    b.roof("parapet")
    return b


def corner_pub():
    """The corner pub: a ground floor of dark green glazed tiles over a black dado, a tall pub window and the door between tiled
    pilasters under a plain black fascia and a cornice, two storeys of stock brick above, their sashes in white stucco architraves
    (pedimented on the first floor), a white cornice and the parapet."""
    b = Bay(TERRACE_W, 9.6, "stock")
    b.rows = 3
    b.band(-.12, 1.0, .2, "ink")                 # the dado
    b.band(.88, 2.92, .16, "glazed-green")       # the tiled face
    for x in (-2.16, .36, 2.16):                 # pilasters between the openings, proud of the tiles
        b.box(x, .14, -.1, .23, .27, 3.92, "glazed-green", bevel=.03)
    for x in (-.9, 1.26):                        # the window, then the door
        door = x > 0
        wide = 1.25 if door else 1.75
        b.box(x, .12, .04 if door else .95, wide+.1, .12, 2.7 if door else 1.85, "reveal")
        if door:
            b.box(x, .2, .06, wide-.25, .06, 2.1, "ink")
            b.cut_glass(x, 2.3, wide-.2, .38, .188, warm=True)
            b.box(x, .2, 2.18, wide-.1, .06, .14, "ink")   # the fanlight's transom
        else:
            b.cut_glass(x, .99, wide, 1.75, .188, warm=True)
            b.box(x, .21, 1.55, wide, .05, .05, "ink")   # the frosted lower lights' transom
            for dx in (-.44, .44):
                b.box(x+dx, .22, .99, .045, .05, 1.75, "ink")
            b.box(x, .24, .87, wide+.3, .2, .1, "stone", bevel=.02)   # the sill
    b.band(3.78, .62, .26, "ink")                # the fascia board, plain
    b.cornice(4.4)
    b.dress = "architrave"   # the pub's upper windows in white stucco surrounds, pedimented on the first floor
    for x in (-.95, .95):
        b.sash(x, 5.15, 1.0, 1.6, cols=2, rows=2)
        b.sash(x, 7.6, .95, 1.2, cols=2, rows=2)
    b.cornice(9.12)
    b.roof("parapet", foot=9.6)
    return b


# StepneyWalkup ---------------------------------------------------------------------------------------------------------------------

WALKUP_PITCH = 2.85


def walkup_window(b, x, z, w=1.25, h=1.55, lintel="brick"):
    """A small-paned sash under a brick soldier lintel."""
    b.sash(x, z, w, h, cols=2, rows=3, lintel=False)
    b.box(x, .066, z+h+.02, w+.22, .108, .24, lintel)


def tower_light(b, x, front, z, w, h):
    """A stair tower's light on its face (front): reveal, glass and glazing bars."""
    b.box(x, front-.01, z-.04, w+.1, .06, h+.08, "reveal")
    b.cut_glass(x, z, w, h, front+.023)
    for t in (1/3, 2/3):
        b.box(x, front+.035, z+h*t-.02, w, .03, .04, "sash")
    b.box(x, front+.045, z, .04, .03, h, "sash")
    b.box(x, front+.06, z-.12, w+.22, .16, .09, "cream", bevel=.015)


def balcony_rail(b, x0, x1, z, y, color="iron", step=.4):
    """An iron railing along a balcony's front: top and foot rails on posts and bars."""
    b.box((x0+x1)/2, y, z+1.0, x1-x0, .05, .06, color)
    b.box((x0+x1)/2, y, z+.12, x1-x0, .04, .04, color)
    n = max(2, round((x1-x0)/step))
    for k in range(n+1):
        x = x0+.03 + (x1-x0-.06)*k/n
        b.beam((x, y, z-.03), (x, y, z+1.03), .016, color, 4)


def hipped_tiles(b, eaves, rise=1.95, run=1.85, dormers=()):
    """White eaves board and the steep clay-tile roof above it (its front slope, ridge and back: the roofline the game fits), tall
    stacks on the ridge and, at dormers, small dormer windows in the slope."""
    w = b.width
    b.box(0, .27, eaves-.2, w-.01, .54, .23, "cream")
    section = [(.6, eaves-.02), (.6-run, eaves+rise), (-3.2, eaves+rise), (-3.2, eaves-.02)]
    b.add([(u, y, z) for u in (-w/2+.003, w/2-.003) for y, z in section],
          [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "rooftile")
    for sx in (-1, 1):
        b.stack(sx*(w/2-.75), -1.9, eaves+1.2, eaves+rise+1.9)
    for x in dormers:   # its face stands clear of the slope from 0.6 m above the eaves
        z0 = eaves + .62
        b.box(x, -.47, z0, 1.2, 1.0, 1.1, "cream")
        b.sash(x, z0+.18, .8, .72, face=.12, rows=2, sill=False, lintel=False)
        b.box(x, -.45, z0+1.1, 1.34, 1.08, .1, "rooftile", bevel=.02)
    b.roof_kind, b.foot, b.top = "hipped", eaves, eaves+rise


def walkup(floors, stair, wall="brick", dressed=False):
    """floors storeys over a red-painted plinth under a clay-tile roof: three windows a floor, or (stair) a stair tower at the bay's
    left with the access balconies on its right, a flat's door and a window behind each. dressed: Gosling House's yellow stock brick
    with red brick strips at the bay's ends, red lintels, a cream band over the ground floor and dormers in the roof."""
    w = WALKUP_W
    eaves = .3 + WALKUP_PITCH*floors + .15
    b = Bay(w, eaves, wall)
    b.rows = floors
    lintel = "darkbrick" if wall == "brick" else "brick"
    b.band(-.1, 1.05, .14, "wine")   # the plinth
    zs = [.3 + WALKUP_PITCH*k for k in range(floors)]
    if dressed:
        for sx in (-1, 1):
            b.box(sx*(w/2-.301), .07, .95, .6, .1, eaves-1.1, "brick")
    if not stair:
        for k, z in enumerate(zs):
            for x in (-2.6, 0, 2.6):
                walkup_window(b, x, z + (.85 if k else 1.05), h=1.55 if k else 1.4, lintel=lintel)
        b.band(.3 + WALKUP_PITCH - .32, .14, .17, "cream" if wall != "cream" else "brick")   # the first floor's band
    else:
        tx, tw, front = -3.15, 2.5, .62
        b.box(tx, (front-.03)/2, -.08, tw, front+.03, eaves+.13, wall)   # the tower, up through the eaves board
        b.box(tx, front/2+.01, eaves+.05, tw+.12, front+.12, .16, "cream", bevel=.02)
        b.box(tx, front+.01, .2, 1.3, .06, 2.3, "reveal")      # the entrance
        b.box(tx, front+.04, .22, 1.1, .05, 2.1, "ink")
        b.box(tx, front+.22, 2.52, 1.9, .46, .14, "concrete")  # its canopy, 1.07 m out (the kit's projections stop at 1.10 m)
        for z in zs[1:]:
            tower_light(b, tx, front, z - .25, .8, 1.55)
        x0, x1 = tx + tw/2 + .02, w/2 - .02
        for k, z in enumerate(zs):
            walkup_window(b, 2.95, z + (.85 if k else 1.05), h=1.55 if k else 1.4, lintel=lintel)
            if k:
                b.box((x0+x1)/2, .54, z-.18, x1-x0, 1.08, .18, "concrete")   # the access balcony's slab
                balcony_rail(b, x0+.02, x1-.02, z, 1.04)
                b.box(.15, .05, z, 1.06, .105, 2.15, "reveal")         # a flat's door
                b.box(.15, .085, z+.02, .9, .06, 1.98, "ink")
                b.box(.15, .066, z+2.17, 1.28, .108, .22, lintel)
            else:
                walkup_window(b, .15, z+1.05, h=1.4, lintel=lintel)
    hipped_tiles(b, eaves, dormers=(-2.6, 2.6) if dressed else ())
    return b


# StepneyDeck -----------------------------------------------------------------------------------------------------------------------

DECK_PITCH = 2.9


def deck(floors, galleries, wall, solid):
    """floors storeys of a post-war slab: a door and two windows a floor (the upper floor of a maisonette three windows), concrete
    galleries along the street side on the given floors behind solid brick or steel balustrades, a flat roof behind a low parapet."""
    w = DECK_W
    eaves = DECK_PITCH*floors + .1
    b = Bay(w, eaves, wall)
    b.rows = floors
    for k in range(floors):
        z = DECK_PITCH*k
        entry = k == 0 or k in galleries
        if entry:
            b.box(2.35, .05, z+.13, 1.12, .105, 2.17, "reveal")
            b.box(2.35, .085, z+.15, .96, .06, 2.0, "wine" if wall == "stock" else "ink")
            b.box(2.35, .066, z+2.32, 1.3, .108, .16, "concrete")
            b.sash(.55, z+1.1, .8, 1.1, cols=1, rows=2, lintel=False)
            b.sash(-1.95, z+.9, 2.2, 1.4, cols=3, rows=1, lintel=False)
            b.box(-1.95, .066, z+2.32, 2.42, .108, .16, "concrete")
        else:
            for x in (-2.3, 0, 2.3):
                b.sash(x, z+.9, 1.5, 1.4, cols=2, rows=1, lintel=False)
                b.box(x, .066, z+2.32, 1.72, .108, .16, "concrete")
        if k in galleries:
            b.box(0, .55, z-.22, w-.01, 1.1, .22, "concrete")   # the gallery's slab, through the bay, 1.10 m out (the kit's limit)
            if solid:
                b.box(0, .99, z-.02, w-.012, .2, 1.04, wall)
                b.box(0, .99, z+.99, w-.008, .22, .09, "concrete")
            else:
                balcony_rail(b, -w/2+.01, w/2-.01, z, 1.04, color="steel", step=.3)
    if 1 not in galleries:
        b.band(DECK_PITCH-.22, .2, .16, "concrete")   # the first floor's slab edge
    b.box(0, .0, eaves-.05, w-.01, .34, .74, wall)   # the parapet
    b.box(0, .0, eaves+.66, w-.006, .42, .1, "concrete")
    b.roof_kind, b.foot, b.top = "flat", eaves, eaves+.76
    return b


MODELS = {
    "cable-georgian": terrace_house,
    "cable-georgian-shop": lambda: terrace_shop(2),
    "cable-corner-pub": corner_pub,
    "cable-victorian-shop": lambda: terrace_shop(3),
    "stepney-walkup-three": lambda: walkup(3, True),
    "stepney-walkup": lambda: walkup(4, False),
    "stepney-walkup-five": lambda: walkup(5, False, wall="stock", dressed=True),
    "stepney-walkup-cream": lambda: walkup(5, True, wall="cream"),
    "stepney-deck-three": lambda: deck(3, (1, 2), "brownbrick", True),
    "stepney-deck-maisonette": lambda: deck(4, (1, 3), "stock", False),
    "stepney-deck-brown": lambda: deck(4, (1, 2, 3), "brownbrick", True),
    "stepney-deck-five": lambda: deck(5, (1, 3), "stock", False),
}
# CableStreet.Style pins each wall's elevation by its building's height and use (these lists' order: keep it in step with
# CableStreet.Tops). No lettering: sign rows unused.
FAMILIES = {family: [(name, 0) for name in names] for family, names in {
    "CableTerrace": ["cable-georgian", "cable-georgian-shop", "cable-corner-pub", "cable-victorian-shop"],
    "StepneyWalkup": ["stepney-walkup-three", "stepney-walkup", "stepney-walkup-five", "stepney-walkup-cream"],
    "StepneyDeck": ["stepney-deck-three", "stepney-deck-maisonette", "stepney-deck-brown", "stepney-deck-five"],
}.items()}
OWN_ROOFS = {"CableTerrace", "StepneyWalkup", "StepneyDeck"}
