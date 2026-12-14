"""W5 palace-tottenham-court-road local frontage families (frontages.collect merges this module; LocalDistricts' charing-cross-road
and covent-garden entries and PalaceTottenhamCourtRoadLocal pick them).

- CharingCrossRoad (6 m bay, three windows): Charing Cross Road north of Cranbourn Street (cut in 1887) and its side streets
  (Denmark, Litchfield, Newport, West, Old Compton, Moor and Manette Streets). Shopfronts between stone piers under console
  brackets on every ground floor. 0: four storeys of late-Victorian red brick over the shop, stone sill bands and buff terracotta
  lintel bands, under a two-tier shaped (Flemish) gable; 1: three storeys of red brick, the top one of arched windows in terracotta
  voussoirs, a brick pier with stone quoins at the unit's end, a coped parapet; 2: the stock-brick range with white segmental window
  heads, two storeys under a slate mansard with dormers, over a music shop (Denmark Street's fronts); 3: three storeys of the banded
  red brick under a slate mansard, over a cafe.
- CoventGardenShop (5.4 m bay, three windows): Bedford, Garrick and east Cranbourn Streets, New Row, Rose and Floral Streets,
  Maiden Lane, Chandos Place, Henrietta Street and St Martin's Court. Dark-painted timber shopfronts between panelled pilasters under
  console brackets. 0: three Georgian storeys of yellow stock brick, the sashes in white architraves (a pediment on the tall first
  floor) over iron balconettes, a cornice and coped parapet; 1: cream stucco Italianate, three storeys in architraves under a
  dentilled cornice and balustrade; 2: stock brick, two storeys under a slate mansard with a dormer over each window (Garrick
  Street); 3: red brick with terracotta sill bands and frieze, three storeys under the mansard (the east side of Bedford Street).

Proportions from OSM footprints, building:levels and EA LiDAR heights (facades.json); the look from look-only Wikimedia Commons
photographs of the streets (content/urban/SOURCES.md). No shop, brand or operator names: the fascias read frontage_signs' invented
names.
"""
import math

from _frontages_albert_bridge import balconette, shaped_gable
from frontages import Bay

CCR_W = 6.0
CG_W = 5.4
CCR_XS = (-1.9, 0, 1.9)
CG_XS = (-1.6, 0, 1.6)
ARCH_XS = (-2.05, -.35, 1.35)   # clear of the pier at the unit's end


def shopfront(b, display, pier="stone"):
    """A shopfront (Bay.shop) between panelled pilasters under console brackets; pier 'paint' for the dark timber fronts."""
    b.shop(b.width-.62, 3.3, fabric=display in ("produce", "bakery"), display=display)
    for x in (-(b.width/2-.12), b.width/2-.12):
        b.box(x, .17, 0, .2, .3, 3.4, pier)
        b.box(x, .31, 2.2, .14, .04, .9, "cream" if pier == "stone" else "reveal")   # the pilaster's raised panel
        b.box(x, .3, 3.36, .24, .5, .61, pier, bevel=.03)   # the console bracket under the fascia's ends
    b.band(3.98, .2, .24, "stone")


def segmental_head(b, x, z, w, color="cream"):
    """A shallow segmental arch of five voussoirs (the crown one a keystone) springing at z over a window w wide."""
    c, s = w/2+.1, .16
    r = (c*c+s*s)/(2*s)
    cz, phi = z+s-r, math.asin(c/r)
    for i in range(5):
        a, e = math.pi/2+phi-2*phi*i/5-.004, math.pi/2+phi-2*phi*(i+1)/5+.004
        out, front = (.3, .16) if i == 2 else (.22, .13)
        pts = [(x+rr*math.cos(t), cz+rr*math.sin(t)) for rr, t in ((r, a), (r+out, a), (r+out, e), (r, e))]
        b.add([(px, y, pz) for y in (.019, front) for px, pz in pts],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], color)


# CharingCrossRoad --------------------------------------------------------------------------------------------------------------

def ccr_red(upper, roof, display):
    """Late-Victorian red brick over the shop: stone sill bands, buff terracotta lintel bands, sashes diminishing upward, a cornice;
    roof 'gable' (the shaped gable over the middle window between coped parapets) or 'mansard'."""
    w, z0, pitch = CCR_W, 4.55, 3.2
    cornice = z0 + upper*pitch - .15
    b = Bay(w, cornice+1.49, "brick")
    shopfront(b, display)
    for k in range(upper):
        z = z0 + k*pitch
        h = 2.1 if k == 0 else 1.6 if k == upper-1 else 1.9
        b.band(z-.34, .1, .19, "stone", inset=.024, back=.016)
        b.band(z+h+.06, .14, .17, "sandstone", inset=.024, back=.016)
        for x in CCR_XS:
            b.sash(x, z, 1.1, h, rows=3, lintel=False)
    b.cornice(cornice)
    foot = cornice + .43
    if roof == "gable":
        for side in (-1, 1):   # the coped parapets either side, their inner ends inside the gable
            b.box(side*2.097, 0, foot-.04, 1.794, .28, 1.0, "brick")
            b.box(side*2.097, 0, foot+.96, 1.794, .36, .1, "sandstone", bevel=.02)
        b.stack(2.35, -.45, foot+.2, foot+3.4)
        shaped_gable(b, -1.7, 1.7, foot, "brick")
        b.roof("gable")
        b.top = b.height
    else:
        b.roof("mansard", foot=foot, xs=(-1.9, 1.9))
    b.rows = 1 + upper
    return b


def ccr_arched():
    """Three storeys of red brick over a cafe: the top floor's arched windows in terracotta voussoirs over a terracotta sill band, a
    brick pier with stone quoins at the unit's end, a cornice and coped brick parapet."""
    w, z0, pitch, upper = CCR_W, 4.55, 3.2, 3
    top_h = 1.45
    cornice = z0 + (upper-1)*pitch + top_h + .9
    b = Bay(w, cornice+.48, "brick")
    shopfront(b, "bakery")
    for k in range(upper):
        z = z0 + k*pitch
        if k == upper-1:
            b.band(z-.34, .12, .21, "terra", inset=.024, back=.016)
            for x in ARCH_XS:
                b.arched_sash(x, z, 1.1, top_h)
            continue
        h = 2.1 if k == 0 else 1.9
        b.band(z-.34, .1, .19, "stone", inset=.024, back=.016)
        b.band(z+h+.06, .14, .17, "sandstone", inset=.024, back=.016)
        for x in ARCH_XS:
            b.sash(x, z, 1.1, h, rows=3, lintel=False)
    # The pier at the unit's end, brick with stone quoins, from the shop's band to the cornice.
    px = w/2 - .25
    b.box(px, .1, 4.1, .49, .2, cornice-4.1+.05, "brick")
    n = int((cornice-4.4)/.62)
    for i in range(n):
        b.box(px, .2, 4.4+i*.62, .46 if i % 2 else .32, .05, .3, "stone")
    b.cornice(cornice)
    b.roof("parapet")
    b.rows = 1 + upper
    return b


def ccr_stock():
    """The stock-brick range over a music shop: two storeys of sashes under white segmental heads, a stone string course, a cornice
    and a slate mansard with dormers."""
    w, z0 = CCR_W, 4.55
    b = Bay(w, 0, "stock")
    shopfront(b, "records")
    floors = ((z0, 2.0), (z0+3.1, 1.75))
    for z, h in floors:
        for x in CCR_XS:
            b.sash(x, z, 1.1, h, rows=3, lintel=False)
            segmental_head(b, x, z+h+.04, 1.1)
    z, h = floors[-1]
    cornice = z + h + .9
    b.band(z0+2.0+.62, .16, .2, "stone", inset=.024, back=.016)
    b.cornice(cornice)
    b.height = cornice + .48
    b.roof("mansard", foot=cornice+.43, xs=(-1.9, 0, 1.9))
    b.rows = 3
    return b


# CoventGardenShop --------------------------------------------------------------------------------------------------------------

def cg_georgian():
    """Three Georgian storeys of stock brick over a timber shopfront: the tall first floor's sashes in white architraves under
    pediments over iron balconettes, the upper ones architraved, a cornice and coped parapet."""
    w = CG_W
    b = Bay(w, 0, "stock")
    shopfront(b, "fashion", pier="paint")
    floors = ((4.55, 2.1), (8.0, 1.75), (10.65, 1.35))
    for k, (z, h) in enumerate(floors):
        for x in CG_XS:
            b.sash(x, z, 1.0, h, rows=3, lintel=False)
            b.surround(x, z, 1.0, h, .18)
            if k == 0:
                balconette(b, x, z, 1.2)
    z, h = floors[-1]
    cornice = z + h + .55
    b.cornice(cornice)
    b.height = cornice + .48
    b.roof("parapet")
    b.rows = 4
    return b


def cg_stucco():
    """Cream stucco Italianate over a timber shopfront: three storeys of architraved sashes (a pediment over the first floor's)
    on stone sill courses, a dentilled cornice and a balustrade."""
    w = CG_W
    b = Bay(w, 0, "cream")
    shopfront(b, "bakery", pier="paint")
    floors = ((4.55, 2.2), (8.05, 2.0), (11.25, 1.6))
    for z, h in floors:
        b.band(z-.34, .1, .19, "stone", inset=.024, back=.016)
        for x in CG_XS:
            b.sash(x, z, 1.0, h, rows=3)
    z, h = floors[-1]
    cornice = z + h + .65
    b.cornice(cornice, dentils=True)
    b.height = cornice + .48
    b.roof("parapet")
    b.rows = 4
    return b


def cg_mansard(wall, upper, display):
    """Stock or red brick over a timber shopfront: sashes under keystoned lintels (terracotta sill bands and frieze on red brick), a
    cornice and a slate mansard with a dormer over each window."""
    w, z0, pitch = CG_W, 4.55, 3.05
    b = Bay(w, 0, wall)
    shopfront(b, display, pier="paint")
    accent = "terra" if wall == "brick" else "stone"
    for k in range(upper):
        z = z0 + k*pitch
        h = 2.0 if k == 0 else 1.6 if k == upper-1 else 1.8
        b.band(z-.34, .1, .19, accent, inset=.024, back=.016)
        for x in CG_XS:
            b.sash(x, z, 1.0, h, rows=3)
    cornice = z + h + .85
    if wall == "brick":
        b.band(cornice-.42, .3, .16, "terra", inset=.024, back=.016)   # the terracotta frieze under the cornice
    b.cornice(cornice)
    b.height = cornice + .48
    b.roof("mansard", foot=cornice+.43, xs=CG_XS)
    b.rows = 1 + upper
    return b


MODELS = {
    "ccr-red-gable": lambda: ccr_red(4, "gable", "books"),
    "ccr-red-arched": ccr_arched,
    "ccr-stock-mansard": ccr_stock,
    "ccr-red-mansard": lambda: ccr_red(3, "mansard", "bakery"),
    "covent-stock-georgian": cg_georgian,
    "covent-stucco-italianate": cg_stucco,
    "covent-stock-mansard": lambda: cg_mansard("stock", 2, "books"),
    "covent-red-mansard": lambda: cg_mansard("brick", 3, "bakery"),
}

# Elevation order is PalaceTottenhamCourtRoadLocal's: two non-mansards, then two mansards (the roofline split). Sign blocks: books
# and records 40, cafes 8, tailors and outfitters 32, dining rooms 16 (no pub front: 0 is the pub's).
FAMILIES = {
    "CharingCrossRoad": [("ccr-red-gable", 40), ("ccr-red-arched", 8), ("ccr-stock-mansard", 40), ("ccr-red-mansard", 8)],
    "CoventGardenShop": [("covent-stock-georgian", 32), ("covent-stucco-italianate", 16), ("covent-stock-mansard", 40),
                         ("covent-red-mansard", 8)],
}
OWN_ROOFS = set()
