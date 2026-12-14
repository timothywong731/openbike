"""W5 chelsea-bridge-palace local frontage families (frontages.collect merges this module; LocalDistricts' chelsea-embankment,
pimlico-road and victoria-grosvenor entries and ChelseaBridgePalaceLocal pick them, with albert-bridge's RedMansion and richmond's
RichmondGeorgian for Chelsea's mansion flats and Georgian houses).

- PimlicoParade (5.2 m bay): the Victorian shop parades of the antiques and design shops on Pimlico Road between Lower Sloane Street
  and Ebury Bridge. Every shopfront is dark-painted timber between panelled pilasters under console brackets, its fascia reading
  frontage_signs' generic rows. 0: two storeys of red brick over the shop, stone sill courses and gauged heads with keystones, a
  coped parapet; 1: red brick with a white canted bay to the first floor under a shaped (Dutch) gable; 2: the stucco Georgian shop
  house (Linley's and its neighbour's, OSM material stucco), architraves with pediments to the first floor over iron balconettes, a
  balustraded parapet; 3: the taller stock-brick block (Daylesford's end of the road), a continuous iron balcony to the first floor
  and a slate mansard with dormers. No roofline split (OWN_ROOFS): the core picks each by height and material.
- GrosvenorGardens (6 m bay): 0: Victoria Square's 1838 Regency stucco house (four storeys, rusticated ground floor with a fanlit
  door, a continuous first-floor balcony, pedimented first-floor architraves, cornice and balustraded parapet); 1: the same over a
  dark-painted shopfront (the Buckingham Palace Road and Lower Grosvenor Place houses); 2: Grosvenor Gardens' 1860s French Second
  Empire block in red brick with stone dressings (No. 45's row), a rusticated stone entrance floor with a columned porch, a
  continuous balcony and iron balconettes, four storeys under a steep slate mansard with pedimented dormers and iron cresting;
  3: the five-storey block in pale stone under its taller pavilion roof. Two non-mansards, then two mansards: the roofline split
  holds.

Proportions from OSM footprints, building:levels and EA LiDAR heights (facades.json). The look from look-only Street View along the
route (Pimlico Road at 2.96 and 3.04 km, Grosvenor Gardens at 4.03 and 4.13 km, Victoria Square at 4.21 km, Buckingham Palace Road
at 4.30 km, Chelsea Embankment, Cheyne Court and Royal Hospital Road at 1.75-2.32 km; Street View consulted for comparison only,
nothing saved, traced or measured). No shop, brand or operator names: the fascias read frontage_signs' generic rows. The canted
bay and the Dutch gable are richmond's builders (_frontages_richmond.oriel, dutch_gable)."""
from frontages import Bay
from _frontages_richmond import dutch_gable, oriel

PIMLICO_W = 5.2
GROSVENOR_W = 6.0


# PimlicoParade -----------------------------------------------------------------------------------------------------------------

def pimlico_shop(b, display):
    """A dark-painted timber shopfront (Bay.shop) between panelled pilasters under console brackets, as Pimlico Road's antiques and
    design shops have them."""
    b.shop(b.width-.62, 3.3, display=display)
    for x in (-(b.width/2-.12), b.width/2-.12):
        b.box(x, .17, 0, .2, .3, 3.4, "paint")
        b.box(x, .31, 1.0, .14, .04, 1.9, "ink")   # the pilaster's sunk panel
        b.box(x, .3, 3.36, .24, .5, .61, "paint", bevel=.03)   # the console bracket at the fascia's end
    b.band(3.98, .2, .24, "stone")


def iron_balcony(b, z, width):
    """A continuous wrought-iron balcony on a stone slab across the first floor's foot (b.balcony's slab is stucco)."""
    b.box(0, .3, z, width, .6, .14, "stone", bevel=.025)
    b.box(0, .57, z+.94, width-.05, .05, .05, "iron")
    b.box(0, .57, z+.3, width-.07, .035, .04, "iron")
    n = max(6, round(width/.3))
    for i in range(n):
        b.box(-width/2+.08+i*(width-.16)/(n-1), .57, z+.13, .026, .026, .82, "iron")


def balconette(b, x, z, width):
    """An iron balconette across a window's foot."""
    b.box(x, .3, z-.12, width+.1, .42, .1, "stone", bevel=.02)
    b.box(x, .48, z+.62, width, .04, .04, "iron")
    n = max(3, round(width/.35))
    for i in range(n):
        b.box(x-width/2+.05+i*(width-.1)/(n-1), .48, z-.02, .022, .022, .66, "iron")


PIMLICO_FLOORS = ((4.55, 1.95), (7.3, 1.6))   # (sill, window height) of the two storeys over the shop


def pimlico_red():
    """Two storeys of red brick over the shop: stone sill courses, sashes under gauged heads and keystones, a cornice and a coped
    parapet with a party-wall stack (Pimlico Road's north side)."""
    b = Bay(PIMLICO_W, 9.5, "brick")
    pimlico_shop(b, "books")
    for z, h in PIMLICO_FLOORS:
        b.band(z-.32, .1, .19, "stone", inset=.024, back=.016)
        for x in (-1.3, 1.3):
            b.sash(x, z, 1.15, h, rows=3)
    b.cornice(9.02)
    b.roof("parapet", foot=9.5)
    b.rows = 3
    return b


def pimlico_gable():
    """Red brick over the shop, a white canted bay to the first floor (Richmond's oriel), two sashes over it and a shaped Dutch
    gable over the bay with a round light, coped in stone; the gable stands above the parapet the game fits."""
    b = Bay(PIMLICO_W, 9.5, "brick")
    pimlico_shop(b, "flowers")
    z, h = PIMLICO_FLOORS[0]
    oriel(b, z, h, "cream")
    z, h = PIMLICO_FLOORS[1]
    b.band(z-.32, .1, .19, "stone", inset=.024, back=.016)
    for x in (-1.3, 1.3):
        b.sash(x, z, 1.15, h, rows=3)
    b.cornice(9.02)
    dutch_gable(b, 9.46)
    b.roof("gable")
    b.rows = 3
    return b


def pimlico_stucco():
    """The stucco Georgian shop house: two storeys over the shop, architraves with pediments to the first floor over iron
    balconettes, a dentilled cornice and a balustraded parapet."""
    b = Bay(PIMLICO_W, 9.5, "cream")
    pimlico_shop(b, "fashion")
    for k, (z, h) in enumerate(PIMLICO_FLOORS):
        b.band(z-.32, .08, .16, "stone", inset=.024, back=.016)
        for x in (-1.3, 1.3):
            b.sash(x, z, 1.05, h, rows=3)
            if k == 0:
                balconette(b, x, z, 1.2)
    b.cornice(9.0, dentils=True)
    b.roof("parapet", foot=9.48, accent="cream")
    b.rows = 3
    return b


def pimlico_mansard():
    """The taller stock-brick block: two tall storeys over the shop, a continuous iron balcony to the first floor, sashes under
    stone lintels, a cornice and a slate mansard with two dormers and a stack."""
    b = Bay(PIMLICO_W, 10.3, "stock")
    pimlico_shop(b, "bakery")
    for k, (z, h) in enumerate(((4.65, 2.15), (7.65, 1.85))):
        b.band(z-.32, .1, .19, "stone", inset=.024, back=.016)
        if k == 0:
            iron_balcony(b, z-.3, b.width-.3)
        for x in (-1.3, 1.3):
            b.sash(x, z, 1.15, h, rows=3)
    b.cornice(9.85)
    b.roof("mansard", foot=10.3, xs=(-1.3, 1.3), rise=2.6)
    b.rows = 3
    return b


# GrosvenorGardens ---------------------------------------------------------------------------------------------------------------

def rusticated(b, top, face=None):
    """A rusticated ground floor to `top`: a recessed face banded by courses of `face` (default the wall)."""
    b.band(.23, top-.23, .10, "shadow", inset=.016, back=.012)
    z = .85
    while z < top-.3:
        b.band(z, .045, .13, face or b.wall, inset=.03, back=.09)
        z += .7


def victoria_house(shop):
    """A Victoria Square stucco house (6 m): a rusticated ground floor with the fanlit door up a step and a sash beside it (or, shop,
    a dark-painted shopfront), a continuous first-floor balcony, three windows a floor (pedimented architraves to the first floor,
    moulded ones above), a dentilled cornice and a balustraded parapet."""
    w = GROSVENOR_W
    b = Bay(w, 13.4, "cream")
    if shop:
        pimlico_shop(b, "records")
    else:
        rusticated(b, 3.7)
        b.arch(1.2, 2.4, .42, 1.75)
        b.box(1.75, .265, .22, 1.14, .047, 2.1, "ink")
        for side in (-1, 1):
            for z in (.45, 1.38):
                b.box(1.75+side*.26, .293, z, .38, .032, .72, "ink", bevel=.014)
        b.box(1.75, .301, 1.22, .34, .055, .088, "gold")
        b.box(1.75, .4, .03, 1.9, .8, .2, "stone", bevel=.05)
        b.sash(-1.3, .9, 1.25, 2.1, rows=3, lintel=False)
        b.band(3.7, .3, .26, "stone")
    floors = ((4.55, 2.35), (8.0, 1.85), (10.6, 1.3))   # the second floor's sill above 8 m: its architraves plain, unpedimented
    for k, (z, h) in enumerate(floors):
        if k == 0:
            b.balcony(z-.31, w-.2)
        else:
            b.band(z-.3, .08, .16, "stone", inset=.024, back=.016)
        for x in (-1.95, 0, 1.95):
            b.sash(x, z, 1.0, h, cols=3 if h > 1.5 else 2, rows=3 if h > 1.5 else 2)
    b.cornice(12.45, dentils=True)
    b.roof("parapet", foot=12.93, accent="cream")
    b.rows = 4
    return b


def cresting(b, y, z):
    """Iron cresting along a mansard's lead flat: a rail on standards with finials."""
    w = b.width - .1
    b.box(0, y, z+.32, w, .04, .04, "iron")
    for i in range(7):
        x = -w/2+.06+i*(w-.12)/6
        b.box(x, y, z, .035, .035, .46 if i % 2 else .58, "iron")
    b.top = z + .58   # the game fits the building's height to the cresting's finials


def grosvenor_block(upper, rise, dressed, wall="stone"):
    """A Grosvenor Gardens block (6 m) in pale stone or (wall 'brick') red brick with stone dressings, as No. 45's: stone
    pilaster strips at the bay's ends, stone architraves all the same; a rusticated stone entrance floor with a porch of two columns under an entablature,
    a continuous iron balcony to the first floor, `upper` storeys of sashes in moulded architraves (pedimented on the first floor)
    with iron balconettes to the second (plain stone lintels above the `dressed` storeys), stone string courses, a modillion cornice and a steep slate mansard (rise) with
    pedimented dormers and iron cresting."""
    w = GROSVENOR_W
    pitch = 3.45
    z0 = 5.1
    cornice = z0 + upper*pitch - .25
    b = Bay(w, cornice+.48, wall)
    b.dress = "architrave"
    rusticated(b, 4.3, "stone")
    if wall != "stone":
        for x in (-(w/2-.21), w/2-.21):   # the stone pilaster strips framing the brick, clear of the bay's ends and the bands
            b.box(x, .075, 4.33, .38, .13, cornice-4.35, "stone")
    door = 1.65
    b.box(door, .08, .26, 1.5, .16, 3.0, "reveal")
    b.box(door, .2, .3, 1.2, .09, 2.35, "ink", bevel=.02)
    b.cut_glass(door, 2.75, 1.2, .5, .17)
    b.box(door, .17, 2.7, 1.2, .06, .06, "sash")
    for side in (-1, 1):   # the porch's columns, on a step, under an entablature
        b.lathe(door+side*.95, .95, [(.2, .17), (.45, .15), (3.25, .12), (3.4, .17)], "cream", 6)
    b.box(door, .7, .03, 2.4, 1.4, .2, "stone", bevel=.04)
    b.box(door, .6, 3.4, 2.5, 1.2, .45, "cream", bevel=.03)
    b.box(door, .62, 3.85, 2.6, 1.26, .12, "stone", bevel=.02)
    for x in (-2.0, -.45):
        b.sash(x, 1.0, 1.0, 2.3, rows=3, lintel=False)
    b.band(4.3, .35, .28, "cream")
    dress = b.dress
    for k in range(upper):
        z = z0 + k*pitch
        h = 2.45 if k == 0 else 2.2 if k == 1 else 2.0 if k < upper-1 else 1.7
        b.dress = dress if k < dressed else None
        if k == 0:
            iron_balcony(b, z-.3, w-.2)
        else:
            b.band(z-.32, .1, .19, "cream", inset=.024, back=.016)
        for x in (-1.85, 0, 1.85):
            b.sash(x, z, 1.05, h, rows=3 if k < dressed else 2)
            if k == 1:
                balconette(b, x, z, 1.15)
    b.dress = dress
    b.cornice(cornice, dentils=True)
    b.roof("mansard", foot=cornice+.48, xs=(-1.85, 0, 1.85), rise=rise)
    cresting(b, -rise*.36-.25, b.top)
    b.rows = 1 + upper
    return b


MODELS = {
    "pimlico-red-parade": pimlico_red,
    "pimlico-gabled-bay-parade": pimlico_gable,
    "pimlico-stucco-shop-house": pimlico_stucco,
    "pimlico-mansard-parade": pimlico_mansard,
    "victoria-square-house": lambda: victoria_house(False),
    "victoria-square-shop-house": lambda: victoria_house(True),
    "grosvenor-gardens-block": lambda: grosvenor_block(4, 4.4, 2, "brick"),
    "grosvenor-gardens-pavilion": lambda: grosvenor_block(5, 4.9, 1),
}

# Elevation order is ChelseaBridgePalaceLocal's: PimlicoParade keeps its own roofs (no roofline split); GrosvenorGardens' two
# stucco houses come first, then its two mansard blocks. No sign row block is the pub's (0): only a pub front reads the pub names.
FAMILIES = {
    "PimlicoParade": [("pimlico-red-parade", 40), ("pimlico-gabled-bay-parade", 48), ("pimlico-stucco-shop-house", 32),
                      ("pimlico-mansard-parade", 8)],
    "GrosvenorGardens": [("victoria-square-house", 32), ("victoria-square-shop-house", 40), ("grosvenor-gardens-block", 32),
                         ("grosvenor-gardens-pavilion", 32)],
}
OWN_ROOFS = {"PimlicoParade"}
