"""W5 albert-bridge local frontage families (frontages.collect merges this module; LocalDistricts' putney, wandsworth-riverside and
knightsbridge entries and AlbertBridgeLocal pick them).

- PutneyParade (5.4 m bay): Putney's Victorian and Edwardian parades on Lower Richmond Road, Putney High Street and Putney Bridge
  Road. 0: two storeys of stock brick over a shop, coped parapet; 1: three storeys of red brick with stone bands, sill courses and
  iron balconettes over a shop; 2: a white canted first-floor bay under a pointed gable with a finial over a shop (Lower Richmond
  Road); 3: the two-storey stock-brick terrace house of Putney Bridge Road, a two-storey canted bay beside its door, slate roof.
  Every shopfront stands between panelled pilasters under console brackets.
- RiversideBlock (7 m bay): the Wandsworth and Battersea riverside's flats (York Road, Swandon Way, Lombard Road). A glazed ground
  floor of lobbies and shop units; 0: four storeys of buff brick with a tall glazed bay and a cantilevered balcony with a glass
  balustrade each floor; 1: the 1990s blocks' buff brick with white render bands, white-framed windows and a render strip;
  2: six storeys, the top one set back in dark grey cladding behind a glass balustrade; 3: eight storeys of the rendered kind with
  the set-back attic. Flat roofs.
- RedMansion (6 m bay): Knightsbridge's "Pont Street Dutch" red-brick mansion blocks with buff terracotta dressings (Brompton
  Road, Hans Road, Beauchamp Place, Thurloe Place): a brick oriel column beside a single window column, terracotta sill courses,
  an iron-railed balcony on the top floor. 0: shops and three storeys under a two-tier shaped (Flemish) gable over the oriels;
  1: a stone-faced entrance floor and five storeys under the gable; 2: shops and four storeys under a slate mansard; 3: the
  entrance floor and two storeys under the mansard. The gable rises above the roofline the game fits (as marylebone-mansion-gable).

Proportions from OSM footprints, building:levels and EA LiDAR heights (facades.json); the look from look-only Wikimedia Commons
photographs of the streets (no shop, brand or operator names: the fascias read frontage_signs' generic rows).
"""
import math

from frontages import Bay

PUTNEY_W = 5.4
RIVER_W = 7.0
MANSION_W = 6.0


# PutneyParade -------------------------------------------------------------------------------------------------------------------

def putney_shop(b, display):
    """A Putney shopfront (Bay.shop: glazing, fascia, cornice, awning) between panelled pilasters under console brackets."""
    b.shop(b.width-.62, 3.3, fabric=display in ("produce", "bakery"), display=display)
    for x in (-(b.width/2-.12), b.width/2-.12):
        b.box(x, .17, 0, .2, .3, 3.4, "stone")
        b.box(x, .31, 2.2, .14, .04, .9, "cream")   # the pilaster's raised panel
        b.box(x, .3, 3.36, .24, .5, .61, "stone", bevel=.03)   # the console bracket under the fascia's ends


def balconette(b, x, z, width):
    """A wrought-iron balconette across a window's foot, on two brackets into its sill."""
    for t in (-1, 1):
        b.box(x+t*(width/2-.04), .28, z-.12, .04, .3, .05, "iron")
    b.box(x, .43, z-.1, width, .04, .04, "iron")
    b.box(x, .43, z+.72, width, .04, .04, "iron")
    n = max(4, round(width/.16))
    for i in range(n):
        b.box(x-width/2+.06+i*(width-.12)/(n-1), .43, z-.08, .022, .022, .82, "iron")


def putney_low():
    """Two storeys of stock brick over the shop, a coped parapet (Lower Richmond Road, Putney Bridge Road)."""
    b = Bay(PUTNEY_W, 7.2, "stock")
    putney_shop(b, "bakery")
    b.band(3.98, .2, .24, "stone")
    for x in (-1.3, 1.3):
        b.sash(x, 4.55, 1.2, 1.9, rows=3)
    b.cornice(6.75)
    b.roof("parapet", foot=7.23)
    b.rows = 2
    return b


def putney_high():
    """Three storeys of red brick over the shop: stone bands and sill courses, stone heads, balconettes to the first floor, a
    cornice and coped parapet (Putney High Street)."""
    b = Bay(PUTNEY_W, 10.2, "brick")
    putney_shop(b, "fashion")
    b.band(3.98, .2, .24, "stone")
    for k, z in enumerate((4.65, 7.55)):
        b.band(z-.34, .1, .19, "stone", inset=.024, back=.016)
        for x in (-1.3, 1.3):
            b.sash(x, z, 1.15, 2.0 if k == 0 else 1.7, rows=3)
            if k == 0:
                balconette(b, x, z, 1.3)
    b.cornice(9.72)
    b.roof("parapet", foot=10.2)
    b.rows = 3
    return b


def putney_gabled():
    """A white-painted canted bay to the first floor under a small pointed (Dutch) gable with a finial, two sashes over it and one
    beside, over the shop (Lower Richmond Road). The gable stands above the coped parapet the game fits."""
    b = Bay(PUTNEY_W, 9.8, "stock")
    putney_shop(b, "produce")
    b.band(3.98, .2, .24, "stone")
    x, z = -.6, 4.3
    b.box(x, .43, z+.1, 2.9, .95, 2.75, "cream", bevel=.42)   # the canted bay
    b.box(x, .46, z+.48, 2.96, 1.03, .14, "stone", bevel=.39)
    b.box(x, .45, z+2.82, 3.06, 1.08, .2, "cream", bevel=.4)
    for j in (-1, 0, 1):
        px = x + .8*j
        b.cut_glass(px, z+.66, .74, 1.95, .913)
        for dz in (.72, 1.6, 2.24, 2.58):
            b.box(px, .935, z+dz, .73, .076, .05, "sash")
    for j in (-1.5, -.5, .5, 1.5):
        b.box(x+.8*j, .945, z+.65, .08, .09, 1.99, "sash")
    b.box(x, .44, z+3.0, 3.12, 1.12, .16, "slate", bevel=.42)   # the bay's lead cap
    b.sash(1.95, z+.6, .95, 1.95, rows=3)
    b.band(7.38, .1, .19, "stone", inset=.024, back=.016)
    for px in (x-.75, x+.75, 1.95):
        b.sash(px, 7.7, .9, 1.55, rows=3)
    b.cornice(9.32)
    b.roof("parapet", foot=9.8)
    # The white-painted pointed gable over the bay, coped in stone with a ball finial.
    base, peak, half = 10.0, 12.05, 1.55
    tri = [(x-half, base), (x+half, base), (x, peak)]
    b.add([(u, y, v) for y in (-.12, .24) for u, v in tri], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "cream")
    for side in (-1, 1):
        b.beam((x+side*(half+.04), .27, base-.02), (x, .27, peak+.05), .07, "stone", 4)
    b.lathe(x, .1, [(peak-.1, .1), (peak+.25, .1), (peak+.33, .15), (peak+.55, .02)], "stone", 6)
    b.box(x, .23, base+.55, .62, .06, .8, "reveal")
    b.cut_glass(x, base+.6, .52, .7, .262)
    b.box(x, .262, base+.93, .52, .03, .04, "sash")   # the light's transom, through which its glass meets the reveal
    b.roof_kind = "gable"   # the game fits the parapet's top; the gable stands above it (as marylebone-mansion-gable)
    b.rows = 3
    return b


def putney_house():
    """The two-storey stock-brick terrace house of Putney Bridge Road: a canted bay through both floors (stone-dressed below,
    white above) beside the round-headed door, a sash over the door, eaves band and a slate roof with a party-wall stack."""
    b = Bay(PUTNEY_W, 6.5, "stock")
    b.rows = 2
    door = 1.72
    b.arch(1.18, 2.3, .4, door)
    b.box(door, .265, .22, 1.1, .047, 2.0, "paint")
    for z in (.43, 1.34):
        for side in (-1, 1):
            b.box(door+side*.25, .293, z, .36, .032, .7, "paint", bevel=.014)
    b.box(door, .38, .03, 1.7, .79, .21, "stone", bevel=.05)
    b.sash(door, 3.95, 1.1, 1.75, rows=3)
    x = -.75
    for i in range(2):
        z = i * 3.15
        b.box(x, .43, z+.18, 3.0, .95, 2.86, "cream" if i else "stone", bevel=.42)
        b.box(x, .46, z+.56, 3.06, 1.03, .14, "stone", bevel=.39)
        b.box(x, .45, z+2.66, 3.1, 1.08, .18, "cream", bevel=.4)
        for j in (-1, 0, 1):
            px = x + .8*j
            b.cut_glass(px, z+.71, .74, 1.88, .913)
            for dz in (.76, 1.62, 2.24, 2.54):
                b.box(px, .935, z+dz, .73, .076, .05, "sash")
        for j in (-1.5, -.5, .5, 1.5):
            b.box(x+.8*j, .945, z+.7, .08, .09, 1.92, "sash")
        b.box(x, .44, z+2.86, 3.14, 1.12, .17, "slate" if i else "cream", bevel=.42)
    b.band(6.2, .23, .29, "cream")
    b.roof_kind = "gable"
    b.top = 8.4
    section = [(.36, 6.42), (-1.9, b.top), (-2.2, b.top), (-2.2, 6.42)]
    b.add([(u, y, z) for u in (-(PUTNEY_W/2-.01), PUTNEY_W/2-.01) for y, z in section],
          [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "slate")
    b.stack(PUTNEY_W/2-.5, -1.3, 7.0, 9.1)
    return b


# RiversideBlock -----------------------------------------------------------------------------------------------------------------

def riverside(upper, attic, render):
    """upper: storeys over the glazed ground floor; attic: the top one set back in dark grey cladding behind a glass balustrade;
    render: the 1990s blocks' buff brick with white render bands, white-framed pairs of windows and a render strip, else the
    2000s-2010s buff brick with a tall steel-framed glazed bay. Each glazed bay has a cantilevered balcony with a glass balustrade."""
    w, pitch = RIVER_W, 3.05
    wall = "honeybrick" if render else "stock"
    brick = upper - attic
    main = 4.4 + brick*pitch
    b = Bay(w, main, wall)
    b.backed = False   # the backing stops at the brick's top: the attic stands back behind its terrace
    b.box(0, -.057, -1.65, w, .16, main+1.641, wall)
    b.shop(w*.9, 3.4, framed=False, display="bakery" if render else "books")
    b.band(4.08, .3, .26, "concrete")
    xg = -1.0 if not render else -1.55
    for k in range(brick):
        z = 4.4 + k*pitch + .35
        if render:
            b.band(z-.6, .34, .1, "cream", inset=.02)
            for px in (xg-.85, xg+.85):
                b.sash(px, z, 1.4, 2.2, face=.18, frame="sash", cols=2, rows=1, sill=False, lintel=False)
        else:
            b.box(xg, .04, z-.6, 3.25, .07, .42, "steel")   # the glazed bay's spandrel panel
            b.sash(xg, z, 2.9, 2.4, face=.2, frame="steel", cols=3, rows=1, sill=False, lintel=False)
        span = 3.7 if render else 3.2
        b.box(xg, .72, z-.2, span, 1.4, .16, "concrete" if render else "steel")   # the balcony's slab
        b.front(1.36, [(xg-span/2+.05, z-.04), (xg+span/2-.05, z-.04), (xg+span/2-.05, z+1.0), (xg-span/2+.05, z+1.0)], "glasshi")
        b.box(xg, 1.36, z+.98, span-.07, .05, .05, "sash" if render else "steel")
        for t in (-1, 1):
            b.box(xg+t*(span/2-.05), 1.36, z-.06, .04, .04, 1.06, "sash" if render else "steel")
        b.sash(2.45, z+.25, .9, 1.95, face=.18, frame="sash" if render else "steel", cols=1, rows=1, lintel=False)
    if render:
        b.box(2.45, .03, 4.3, 1.75, .05, main-4.3, "cream")   # the render strip the single windows stand in
    if attic:
        b.box(0, -.9, main-.2, w-.05, 1.62, .15, "concrete")   # the roof terrace's deck
        b.box(0, -1.25, main-.06, w-.012, 1.3, pitch+.06, "slate")
        za = main + .35
        for px in (-2.1, 0, 2.1):
            b.cut_glass(px, za, 1.6, 2.3, -.595)
            for t in (-.5, .5):
                b.box(px+1.6*t, -.575, za-.06, .06, .06, 2.42, "steel")
            b.box(px, -.575, za-.03, 1.6, .05, .06, "steel")
            b.box(px, -.575, za+2.27, 1.6, .05, .06, "steel")
        b.box(0, -1.25, main+pitch-.02, w-.04, 1.36, .17, "metal")
        b.box(0, -.04, main-.06, w-.02, .36, .18, "concrete")
        b.front(.1, [(-w/2+.08, main+.12), (w/2-.08, main+.12), (w/2-.08, main+1.05), (-w/2+.08, main+1.05)], "glasshi")
        b.box(0, .1, main+1.03, w-.13, .05, .05, "steel")
        for t in (-1, 1):
            b.box(t*(w/2-.08), .1, main+.08, .04, .04, .98, "steel")
        b.top = main + pitch + .15
        b.foot = b.top - 1.0   # the eaves the manifest gives: the attic is a storey of the flat roofline, not a mansard
    else:
        b.box(0, -.02, main-.06, w-.02, .38, .2, "concrete")   # the parapet's coping
        b.top = main + .14
        b.foot = main
    b.roof_kind = "flat"
    b.rows = 1 + upper
    return b


# RedMansion ---------------------------------------------------------------------------------------------------------------------

def shaped_gable(b, x0, x1, base, wall):
    """A two-tier shaped (Flemish) gable from x0 to x1, its foot at base: shoulders, a stepped neck and a small pediment with a
    finial, coped in buff terracotta, a terracotta string across it and an arched window."""
    cx, h = (x0+x1)/2, (x1-x0)/2
    right = [(x1, base), (x1, base+1.2), (cx+h*.72, base+1.6), (cx+h*.72, base+2.5), (cx+h*.45, base+2.85), (cx+h*.45, base+3.55),
             (cx+h*.3, base+3.55)]
    shape = right + [(cx, base+4.2)] + [(2*cx-u, v) for u, v in reversed(right)]
    n = len(shape)
    b.add([(x, y, z) for y in (-.06, .2) for x, z in shape],
          [tuple(range(n)), tuple(reversed(range(n, 2*n)))] + [(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)], wall)
    for (xa, za), (xb, zb) in zip(shape[1:-2], shape[2:-1]):
        b.beam((xa, .23, za+.04), (xb, .23, zb+.04), .06, "sandstone", 4)
    b.box(cx, .07, base+1.12, x1-x0+.1, .34, .12, "sandstone")
    b.box(cx, .07, base+2.42, h*1.44+.1, .32, .1, "sandstone")
    b.lathe(cx, .07, [(base+4.1, .1), (base+4.45, .09), (base+4.55, .14), (base+4.8, .02)], "sandstone", 6)
    b.box(cx, .2, base+1.45, .86, .06, .92, "reveal")
    b.cut_glass(cx, base+1.5, .76, .82, .232)
    b.box(cx, .232, base+1.86, .76, .03, .04, "sash")


def red_mansion(shops, upper, roof):
    """A Pont Street Dutch mansion bay (6 m): shops (else the stone-faced entrance floor) and `upper` storeys of red brick, a
    brick oriel column (x -1.25) with terracotta transoms beside a single window column (x 1.75), terracotta sill courses, the top
    floor's iron-railed balcony; under a shaped gable over the oriels ('gable') or a slate mansard ('mansard')."""
    w, pitch, wall = MANSION_W, 3.2, "brick"
    z0 = 4.9 if shops else 4.4
    cornice = z0 + upper*pitch - .15
    b = Bay(w, cornice+1.49, wall)
    if shops:
        b.shop(w*.89, 3.5, display="fashion" if roof == "gable" else "books")
        b.band(4.22, .3, .26, "sandstone")
    else:
        b.band(.22, 3.48, .10, "sandstone", inset=.016, back=.012)   # the terracotta-faced entrance floor
        for z in (.9, 1.6, 2.3, 3.0):
            b.band(z, .04, .13, "shadow", inset=.03, back=.09)
        b.box(1.75, .08, .26, 1.4, .16, 2.9, "reveal")
        b.box(1.75, .2, .3, 1.1, .09, 2.2, "paint", bevel=.02)
        b.cut_glass(1.75, 2.6, 1.1, .45, .17)
        b.box(1.75, .17, 2.55, 1.1, .06, .06, "sash")
        b.box(1.75, .22, 3.16, 1.7, .3, .26, "sandstone", bevel=.03)
        b.sash(-1.25, .95, 1.7, 2.2, face=.24, rows=3, lintel=False)
        b.band(3.7, .22, .25, "sandstone")
    for k in range(upper):
        z = z0 + k*pitch
        last = k == upper-1
        b.band(z-.32, .1, .19, "sandstone", inset=.024, back=.016)
        b.sash(1.75, z, 1.25, 1.8 if last else 2.1, rows=3)
        if not last:
            levels = [(z-.18, 3.1, .5), (z-.06, 3.0, .56), (z+2.3, 3.0, .56), (z+2.44, 3.14, .52)]
            b.rectangular(-1.25, .2, levels, wall, bevel=.16)
            for x, lw in ((-2.25, .62), (-1.25, 1.06), (-.25, .62)):
                b.box(x, .49, z+.17, lw+.08, .04, 1.98, "reveal")
                b.cut_glass(x, z+.21, lw, 1.86, .513)
                for t in (-.5, .5):
                    b.box(x+lw*t, .5, z+.18, .05, .04, 1.96, "sash")
                b.box(x, .5, z+1.3, lw, .04, .05, "sash")
            b.box(-1.25, .26, z+.06, 3.1, .58, .1, "sandstone", bevel=.04)
        else:
            b.sash(-1.25, z, 1.6, 1.8, rows=3)
            b.box(-1.25, .28, z-.3, 3.1, .56, .16, "sandstone", bevel=.03)   # the balcony's slab
            b.box(-1.25, .52, z+.75, 3.0, .05, .05, "iron")
            for i in range(7):
                b.box(-1.25-1.45+i*2.9/6, .52, z-.16, .03, .03, .94, "iron")
    b.cornice(cornice)
    foot = cornice + .43
    if roof == "gable":
        b.box(1.497, 0, foot-.04, 2.988, .28, 1.0, wall)   # the coped parapet beside the gable
        b.box(1.497, 0, foot+.96, 2.988, .36, .1, "sandstone", bevel=.02)
        b.stack(2.35, -.45, foot+.2, foot+3.4)   # the tall party-wall stack of the Knightsbridge blocks
        shaped_gable(b, -2.95, .45, foot, wall)
        b.roof("gable")
        b.top = b.height
    else:
        b.roof("mansard", foot=foot, xs=(-1.25, 1.75))
    b.rows = 1 + upper
    return b


MODELS = {
    "putney-stock-parade": putney_low,
    "putney-red-parade": putney_high,
    "putney-gabled-bay-parade": putney_gabled,
    "putney-bay-terrace": putney_house,
    "riverside-brick-flats": lambda: riverside(3, False, False),
    "riverside-render-flats": lambda: riverside(3, False, True),
    "riverside-attic-flats": lambda: riverside(5, True, False),
    "riverside-render-tower": lambda: riverside(7, True, True),
    "brompton-gabled-shops": lambda: red_mansion(True, 3, "gable"),
    "hans-gabled-mansion": lambda: red_mansion(False, 5, "gable"),
    "brompton-mansard-shops": lambda: red_mansion(True, 4, "mansard"),
    "thurloe-mansard-mansion": lambda: red_mansion(False, 2, "mansard"),
}

# Elevation order is AlbertBridgeLocal's: PutneyParade and RiversideBlock keep their own roofs (no roofline split); RedMansion's
# gables come first, then its mansards. No sign row block is the pub's (0): only a pub front reads the pub names.
FAMILIES = {
    "PutneyParade": [("putney-stock-parade", 8), ("putney-red-parade", 32), ("putney-gabled-bay-parade", 56), ("putney-bay-terrace", 8)],
    "RiversideBlock": [("riverside-brick-flats", 16), ("riverside-render-flats", 8), ("riverside-attic-flats", 16),
                       ("riverside-render-tower", 8)],
    "RedMansion": [("brompton-gabled-shops", 32), ("hans-gabled-mansion", 32), ("brompton-mansard-shops", 40),
                   ("thurloe-mansard-mansion", 32)],
}
OWN_ROOFS = {"PutneyParade", "RiversideBlock"}
