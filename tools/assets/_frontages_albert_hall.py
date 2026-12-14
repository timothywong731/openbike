"""W5 albert-hall: the route's local frontage families (LocalDistricts chiswick-king-street and kensington; AlbertHallLocal.Style picks
the elevation by street, use and height). Composed from frontages.py's Bay and look-only open photographs of the streets
(Geograph via Wikimedia Commons; content/urban/SOURCES.md, W5 albert-hall):

ChiswickParade (5.4 m plots): Chiswick High Road's and King Street's Victorian and Edwardian shop parades. 0: King Street's two-storey
shop cottage, painted render under a slate roof with a lead dormer and a chimney stack; 1: three storeys of red brick over the shops,
round-arched first-floor windows in rubbed-brick arches, stone bands, quoin strips and a coped parapet; 2: the same in yellow stock
with white stucco architraves (pedimented on the first floor), quoins and a dentilled cornice; 3: four storeys of red brick, a
two-storey canted oriel beside a column of sashes, under a stone-coped shaped gable at the corner of each plot.

KensingtonTerrace (6 m plots): Kensington High Street west's and Hammersmith Road's four-storey yellow-brown stock terraces. Three
windows a floor in stucco architraves (pedimented on the first floor), stucco quoin strips and a dentilled cornice. 0: shops and three
storeys under a coped parapet; 1: the houses' rusticated stucco ground floor and fanlit door instead of shops; 2: shops, three storeys
and a slate mansard with dormers; 3: shops, round-arched first-floor windows, a second floor and the mansard (Hammersmith Road).

The red-brick mansion blocks of Hammersmith Road and Kensington High Street east reuse albert-bridge's RedMansion (no new model).
No family carries a roofline split (AlbertHallLocal.Style pins each wall's elevation): both are OWN_ROOFS. No real shop, brand or
operator names: the fascias read the kit's invented names (frontage_signs.py).
"""
from frontages import Bay

PARADE_W, TERRACE_W = 5.4, 6.0


def quoins(b, z0, z1, finish="cream", size=.4):
    """Raised strips at the plot's two edges (a pair of neighbours' strips reads as one pilaster between them)."""
    for side in (-1, 1):
        b.box(side*(b.width/2-.006-size/2), .1, z0, size, .2, z1-z0, finish)


def pilastered_shop(b, display, h=3.3):
    """A shopfront (Bay.shop: glazing, fascia, cornice, awning) between panelled stone pilasters under console brackets."""
    b.shop(b.width-.62, h, fabric=display in ("produce", "bakery"), display=display)
    for x in (-(b.width/2-.12), b.width/2-.12):
        b.box(x, .17, 0, .2, .3, h+.1, "stone")
        b.box(x, .31, 2.2, .14, .04, .9, "cream")   # the pilaster's raised panel
        b.box(x, .3, h+.06, .24, .5, .61, "stone", bevel=.03)   # the console bracket under the fascia's ends


def canted(b, x, floors, w, finish):
    """A canted oriel through the given floors (z, height): a chamfered box a floor with three lights on its face and a stone cap."""
    for z, h in floors:
        b.box(x, .45, z, w, .9, h-.06, finish, bevel=.34)
        b.box(x, .47, z+.3, w+.06, .96, .14, "stone", bevel=.35)   # the sill course
        b.box(x, .46, z+h-.24, w+.1, 1.0, .28, "stone", bevel=.36)   # the cap, over the joint
        face = w-.68
        for j in (-1, 0, 1):
            px = x+face/3*j
            b.cut_glass(px, z+.5, face/3-.16, h-1.0, .908)
            b.box(px, .915, z+.5+(h-1.0)*.62, face/3-.17, .05, .05, "sash")
        for j in (-1.5, -.5, .5, 1.5):
            b.box(x+face/3*j, .92, z+.47, .07, .07, h-.94, "sash")


# ChiswickParade ----------------------------------------------------------------------------------------------------------------

def cottage_shop():
    """King Street's two-storey shop cottage: painted render over a shopfront, two sashes, an eaves band and a slate roof running
    back with a lead dormer and a chimney stack. The roofline is a gable in the manifest (its ridge under 2 m above the eaves)."""
    w = PARADE_W
    b = Bay(w, 6.1, "cream")
    b.rows = 2
    pilastered_shop(b, "bakery", 3.2)
    b.band(3.94, .18, .24, "stone")
    b.dress = None   # plain stone sills and lintels, as the cottages have
    for x in (-1.25, 1.25):
        b.sash(x, 4.4, 1.1, 1.25, rows=2)
    b.band(5.9, .2, .28, "cream")   # the eaves band
    top, eave = 7.75, 6.06
    section = [(.38, eave), (.38-(top-eave)*1.3, top), (-2.4, top), (-2.4, eave)]
    b.add([(u, y, z) for u in (-(w/2-.01), w/2-.01) for y, z in section],
          [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "slate")
    b.box(0, -.47, eave+.1, .95, 1.0, 1.12, "lead")   # the dormer, its face standing out of the slope
    b.sash(0, eave+.42, .55, .6, face=.12, rows=1, sill=False, lintel=False)
    b.box(0, -.45, eave+1.22, 1.08, 1.08, .08, "lead", bevel=.02)
    b.stack(w/2-.5, -1.5, eave+.4, top+.9)
    b.roof_kind, b.top = "gable", top
    return b


def brick_parade(stock):
    """Three storeys over the shops: red brick with round-arched first-floor windows in rubbed-brick arches, stone bands and quoin
    strips (stock: yellow stock with white stucco architraves, pedimented on the first floor, and a dentilled cornice), a coped parapet."""
    w = PARADE_W
    b = Bay(w, 9.5, "stock" if stock else "brick")
    b.rows = 3
    pilastered_shop(b, "books" if stock else "fashion")
    b.band(3.98, .2, .24, "cream" if stock else "stone")
    quoins(b, 4.18, 8.98, "cream" if stock else "stone", .34)
    if stock:
        b.dress = "architrave"
        for x in (-1.25, 1.25):
            b.sash(x, 4.65, 1.05, 1.8, rows=3)
            b.sash(x, 7.2, .98, 1.35, rows=2)
        b.band(4.38, .08, .16, "cream", inset=.7)   # the first floor's sill course, between the quoins
        b.cornice(9.0, True)
    else:
        for x in (-1.25, 1.25):
            b.arched_sash(x, 4.6, 1.15, 1.7)
            b.sash(x, 7.45, 1.1, 1.3, rows=2)
        b.band(4.38, .1, .19, "stone", inset=.7)
        b.band(7.2, .1, .19, "stone", inset=.7)
        b.cornice(9.0)
    b.roof("parapet", foot=9.5)
    return b


def shaped_gable(b, x0, x1, base):
    """A shaped (Dutch) gable from x0 to x1 over the oriel, its foot at base: shoulders, a stepped neck and a ball finial, coped in
    stone, with a round-headed light."""
    cx, h = (x0+x1)/2, (x1-x0)/2
    right = [(x1, base), (x1, base+.9), (cx+h*.66, base+1.25), (cx+h*.66, base+1.95), (cx+h*.4, base+2.25), (cx+h*.4, base+2.75)]
    shape = right + [(cx, base+3.15)] + [(2*cx-u, v) for u, v in reversed(right)]
    n = len(shape)
    b.add([(x, y, z) for y in (-.06, .2) for x, z in shape],
          [tuple(range(n)), tuple(reversed(range(n, 2*n)))] + [(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)], b.wall)
    for (xa, za), (xb, zb) in zip(shape[1:-2], shape[2:-1]):
        b.beam((xa, .23, za+.04), (xb, .23, zb+.04), .06, "stone", 4)
    b.box(cx, .07, base+.84, x1-x0+.06, .34, .12, "stone")
    b.lathe(cx, .07, [(base+3.05, .09), (base+3.3, .08), (base+3.38, .13), (base+3.58, .02)], "stone", 6)
    b.box(cx, .2, base+1.15, .7, .06, .8, "reveal")
    b.cut_glass(cx, base+1.2, .6, .7, .232)
    b.box(cx, .232, base+1.52, .6, .03, .04, "sash")


def gabled_parade():
    """Four storeys of red brick over the shops: a two-storey canted oriel beside a column of sashes, the top floor's sashes over it,
    stone bands and a cornice, then a shaped gable over the oriel beside a coped parapet and a party-wall stack. The game fits the
    parapet's top; the gable stands above it (as RedMansion's)."""
    w = PARADE_W
    foot = 12.36   # the gable and parapet stand on the cornice's top course
    b = Bay(w, foot+1.06, "brick")
    b.rows = 4
    pilastered_shop(b, "produce")
    b.band(3.98, .2, .24, "stone")
    quoins(b, 4.18, 11.9, "stone", .3)
    xo, xs = -.9, 1.55
    b.box(xo, .3, 4.18, 2.5, .6, .24, "stone", bevel=.2)   # the corbel under the oriel
    canted(b, xo, [(4.42, 2.9), (7.32, 2.8)], 2.6, "brick")
    for z, h in ((4.7, 1.8), (7.55, 1.7), (10.4, 1.25)):
        b.sash(xs, z, .95, h, rows=3)
    b.sash(xo, 10.4, 1.3, 1.25, rows=2)
    b.band(10.12, .1, .19, "stone", inset=.7)
    b.cornice(11.9)
    b.box(1.645, 0, foot-.04, 2.09, .28, 1.0, "brick")   # the coped parapet beside the gable
    b.box(1.645, 0, foot+.96, 2.09, .36, .1, "stone", bevel=.02)
    b.stack(2.25, -.45, foot+.2, foot+2.6)
    shaped_gable(b, -2.63, .7, foot)   # its right shoulder buried 0.1 m in the parapet: no shared face
    b.roof("gable")
    b.top = b.height
    return b


# KensingtonTerrace -------------------------------------------------------------------------------------------------------------

def terrace(shops=True, mansard=False, arched=False):
    """A Kensington plot: stock brick, three windows a floor in stucco architraves, stucco quoin strips, a dentilled cornice. shops:
    a shopfront, else the house's rusticated stucco ground floor and fanlit door; mansard: a slate mansard with three dormers over
    the cornice, else a coped parapet; arched: round-arched first-floor windows and only two upper floors."""
    w = TERRACE_W
    floors = [(4.75, 1.7), (7.65, 1.45)] if arched else [(4.7, 2.0), (7.8, 1.7), (10.3, 1.35)]
    cornice = 9.55 if arched else 12.15
    b = Bay(w, cornice+.5, "stock")
    b.rows = 1+len(floors)
    xs = (-1.8, 0, 1.8)
    if shops:
        pilastered_shop(b, "fashion" if mansard and not arched else "books" if arched else "produce", 3.5)
        b.band(4.18, .2, .24, "cream")
    else:
        b.band(.02, 4.12, .08, "cream")   # the rusticated stucco ground floor
        for z in (.7, 1.4, 2.1, 2.8, 3.5):
            b.band(z, .035, .1, "shadow", inset=.04, back=.06)
        b.arch(1.2, 2.55, .42, 1.8)
        b.box(1.8, .265, .22, 1.08, .047, 2.05, "paint")
        b.box(1.8, .38, .03, 1.7, .79, .21, "stone", bevel=.05)   # the door step
        for x in (-1.8, 0):
            b.sash(x, .95, 1.1, 2.1, rows=3, lintel=False)
        b.band(4.12, .2, .26, "cream")
    quoins(b, 4.38, cornice)
    b.dress = "architrave"
    for k, (z, h) in enumerate(floors):
        for x in xs:
            if arched and k == 0:
                b.arched_sash(x, z, 1.0, h)
            else:
                b.sash(x, z, 1.02 if k == 0 else .96, h, rows=3 if k < 2 else 2)
    b.band(floors[0][0]-.3, .08, .17, "cream", inset=.8)   # the first floor's sill course, between the quoins
    b.cornice(cornice, True)
    if mansard:
        b.roof("mansard", foot=cornice+.5, xs=xs, accent="cream")
    else:
        b.roof("parapet", foot=cornice+.5)
    return b


MODELS = {
    "king-street-shop-cottage": cottage_shop,
    "chiswick-red-parade": lambda: brick_parade(False),
    "chiswick-stock-parade": lambda: brick_parade(True),
    "chiswick-gabled-oriel-parade": gabled_parade,
    "kensington-stock-shops": lambda: terrace(),
    "kensington-stucco-house": lambda: terrace(shops=False),
    "kensington-mansard-shops": lambda: terrace(mansard=True),
    "kensington-arched-mansard": lambda: terrace(mansard=True, arched=True),
}
# Elevation order is AlbertHallLocal's. Sign rows (frontage_signs.py, eight names a block: cafés 8, fashion 32, books 40, grocers 56):
# the shops read their display's block; the house carries no fascia, and no family keeps the pub block (0).
FAMILIES = {
    "ChiswickParade": list(zip(list(MODELS)[:4], (8, 32, 40, 56))),
    "KensingtonTerrace": list(zip(list(MODELS)[4:], (56, 8, 32, 40))),
}
OWN_ROOFS = {"ChiswickParade", "KensingtonTerrace"}
