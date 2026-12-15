"""W5 richmond (Task 7): Richmond's own frontage families, for route `richmond` between its landmarks (Core: Richmond.Style).

- RichmondParade: the Victorian and Edwardian shops of George Street, The Quadrant, Hill Street, Hill Rise and Kew Road by the
  station: continuous shopfronts under three or four storeys of stock or red brick with stone dressings, sashes under stone
  lintels or arched heads, a shaped Dutch gable, a canted oriel under a slate mansard.
- RichmondGeorgian: the Georgian terraces of Richmond Hill, Hill Rise, Petersham Road and Kew Green: brown or stock brick (a few
  stucco fronts), parapets hiding the roof over a white cornice, tall sashes diminishing upward, a fanlit door up stone steps.
- KewRoadVilla: the Victorian villas of Kew Road and Kew Bridge Road: yellow stock brick with white trims, a canted bay through two
  storeys, a gabled or hipped slate roof, a pillared porch.

Proportions from OSM's footprints and building:levels and look-only Commons and Geograph photographs of George Street, the Terrace
on Richmond Hill and Kew Road (content/urban/SOURCES.md, W5 richmond); nothing traced. No lettering of their own: the parade's
fascias read the frontage sign atlas's invented names (frontage_signs.py), as every kit shopfront does.
"""
import math

from frontages import Bay

PARADE_W, GEORGIAN_W, VILLA_W = 5.0, 5.8, 6.6


def dutch_gable(b, base):
    """A shaped (Dutch) gable over the bay, coped in stone, with a round window, as mansion_block's, and a coped parapet at its sides."""
    w = b.width
    x0, x1 = -w/2+.25, w/2-.25
    shape = [(x0, base), (x1, base), (x1, base+.9), (x1-.45, base+.9), (x1-.45, base+1.75), (x1-1.05, base+2.35),
             (x0+1.05, base+2.35), (x0+.45, base+1.75), (x0+.45, base+.9), (x0, base+.9)]
    n = len(shape)
    b.add([(x, y, z) for y in (-.06, .2) for x, z in shape],
          [tuple(range(n)), tuple(reversed(range(n, 2*n)))] + [(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)], b.wall)
    for (xa, za), (xb, zb) in zip(shape[2:-1], shape[3:]):
        b.beam((xa, .23, za+.04), (xb, .23, zb+.04), .06, "stone", 4)
    for side in (-1, 1):   # the parapet either side, overlapping the gable's foot
        b.box(side*(w/2-.203), 0, base-.04, .394, .28, .86, b.wall)
        b.box(side*(w/2-.203), 0, base+.82, .394, .36, .1, "stone", bevel=.02)
    b.box(0, .2, base+.95, .9, .06, .9, "reveal")
    b.cut_glass(0, base+1.0, .8, .8, .232)
    b.box(0, .232, base+1.38, .8, .03, .04, "sash")
    b.box(0, .232, base+1.0, .04, .03, .8, "sash")


def side_lights(b, x, front, half, corner, z, h):
    """Glazing on a canted bay's two splayed faces (the chamfers of its box): a pane 8 mm proud of each, facing out and forward."""
    for s in (-1, 1):
        (x1, y1), (x2, y2) = (x+s*(half-corner), front), (x+s*half, front-corner)
        ends = [(x1+(x2-x1)*t + s*.0057, y1+(y2-y1)*t + .0057) for t in (.18, .82)]
        b.fronts.add(len(b.faces))
        b.add([(ends[0][0], ends[0][1], z), (ends[1][0], ends[1][1], z), (ends[1][0], ends[1][1], z+h), (ends[0][0], ends[0][1], z+h)],
              [(0, 1, 2, 3)], "glass")
        bar = [(ex + s*.0028, ey + .0028, z+h*.6) for ex, ey in ends]   # the transom, through the pane into the splay
        b.beam(bar[0], bar[1], .03, "sash", 4)


def oriel(b, z, h, accent):
    """A canted oriel on one floor across the bay's middle, corbelled out under its sill and capped by a cornice."""
    width, depth, y = b.width*.58, 1.0, .42
    b.rectangular(0, y, [(z-.25, width-.1, depth-.1), (z, width, depth), (z+h+.13, width, depth), (z+h+.3, width+.12, depth+.08)],
                  accent, bevel=.3)
    front = y + depth/2
    for x in (-.72, 0, .72):
        b.cut_glass(x, z+.075, .55, h-.063, front+.008)
        b.box(x, front+.015, z+h*.48, .53, .051, .056, "cream")
    for x in (-.36, .36):
        b.box(x, front+.012, z+.08, .07, .048, h-.063, "sash")
    side_lights(b, 0, front, width/2, .24, z+.075, h-.063)


def parade(wall, heads, top, display, accent="stone", oriels=0):
    """A shop under len(heads) storeys: heads per floor 'flat' (two sashes under stone lintels and keystones), 'triple' (three
    narrower) or 'arched' (two arched sashes in brick voussoirs); the first `oriels` floors a canted oriel instead. top: 'parapet',
    'gable' (Dutch) or 'mansard'."""
    w = PARADE_W
    zs = [4.55 + 3.05*k for k in range(len(heads))]
    hs = [2.0, 1.75, 1.5][:len(heads)]
    height = zs[-1] + hs[-1] + .68
    b = Bay(w, height, wall)
    b.rows = 1 + len(heads)
    b.shop(w-.5, 3.3, fabric=display in ("produce", "bakery"), display=display)
    b.band(3.98, .2, .24, accent)
    for k, (z, h, head) in enumerate(zip(zs, hs, heads)):
        if k < oriels:
            oriel(b, z, h, accent)
            continue
        b.band(z-.32, .095, .193, accent, inset=.025, back=.015)   # a stone sill course
        if head == "arched":
            for x in (-1.2, 1.2):
                b.arched_sash(x, z, 1.1, h*.8)
            for x0, x1 in ((-w/2+.006, -1.95), (-.45, .45), (1.95, w/2-.006)):   # stone imposts at the arches' springing
                b.box((x0+x1)/2, .1, z+h*.8-.06, x1-x0, .17, .16, accent)
        elif head == "triple":
            for x in (-1.55, 0, 1.55):
                b.sash(x, z, .85, h, rows=3)
        else:
            for x in (-1.2, 1.2):
                b.sash(x, z, 1.2, h, rows=3)
    b.cornice(height-.48)
    if top == "gable":
        dutch_gable(b, height-.04)
        b.roof("gable")
    else:
        b.roof(top, accent=accent, xs=(-1.2, 1.2))
    return b


# The Georgian house's storeys: floor level, window sill and window height (tall at the first floor, diminishing upward).
GEORGIAN = [(0, .75, 2.1), (3.4, 4.0, 2.3), (6.65, 7.1, 1.7), (9.6, 10.0, 1.25)]


def georgian(wall, floors, accent="stone", balcony=False):
    w = GEORGIAN_W
    door = 1.75
    sill, high = GEORGIAN[floors-1][1:]
    height = sill + high + .68
    b = Bay(w, height, wall)
    b.rows = floors
    if wall == "cream":   # a stucco front: the ground floor rusticated
        b.band(.23, 3.15, .10, "shadow", back=.015)
    # The fanlit door up two stone steps (west_house's).
    b.arch(1.25, 2.32, .43, door)
    b.box(door, .265, .22, 1.18, .047, 2.02, "paint")
    for side in (-1, 1):
        for z in (.43, 1.34):
            b.box(door + side*.262, .293, z, .39, .032, .7, "paint", bevel=.014)
    b.box(door, .301, 1.19, .36, .055, .088, "gold")
    b.box(door, .38, .03, 1.94, .79, .21, "stone", bevel=.05)
    b.box(door, .27, 3.18, 1.9, .5, .18, "cream", bevel=.03)   # the doorcase's hood on two consoles
    for side in (-1, 1):
        b.box(door+side*.85, .3, 2.5, .16, .4, .68, "cream")
    b.box(door, .7, 0, 2.14, .5, .12, "stone", bevel=.03)
    b.band(3.4, .18, .2, accent, back=.016)   # the first floor's band course
    for k, (_, z, h) in enumerate(GEORGIAN[:floors]):
        if k == 1 and balcony:
            b.balcony(z-.31, w*.84)
        for x in ((-1.75, 0) if k == 0 else (-1.75, 0, 1.75)):
            b.sash(x, z, 1.05, h, cols=3 if h > 1.5 else 2, rows=3 if h > 1.5 else 2)
    b.cornice(height-.48, dentils=wall == "cream")
    b.roof("parapet", accent=accent)
    return b


def villa(floors, roof, wall="stock", hand=1):
    """A villa a bay: a canted bay through the ground and first floors beside a pillared porch; roof 'gable' (a slate roof with a
    gable over the bay) or 'hipped' (a hipped slate roof, the bay capped by its own); a third storey sits under the roof."""
    w = VILLA_W
    h = 3.26 * floors
    b = Bay(w, h, wall)
    b.rows = floors
    door, x = 1.9*hand, -1.15*hand
    # The porch: a fanlit door behind two columns under an entablature and pediment.
    b.arch(1.2, 2.32, .43, door)
    b.box(door, .265, .22, 1.12, .047, 2.02, "paint")
    b.box(door, .301, 1.19, .34, .055, .088, "gold")
    b.box(door, .5, .03, 2.0, 1.1, .21, "stone", bevel=.04)
    for side in (-1, 1):
        b.lathe(door+side*.82, .9, [(.2, .11), (.42, .1), (2.9, .085), (3.0, .12)], "cream", 8)
    b.box(door, .55, 2.95, 1.95, 1.0, .3, "cream", bevel=.03)
    b.add([(door+u, y, z) for y in (.1, 1.07) for u, z in [(-1.0, 3.22), (1.0, 3.22), (0, 3.68)]],
          [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "cream")
    for i in range(floors):
        z = i * 3.26
        if i:
            b.sash(door, z+.72, 1.0, 1.82 if i == 1 else 1.5, rows=3)
        if i == 2:   # the top storey: two sashes over the bay
            for dx in (-.75, .75):
                b.sash(x+dx, z+.6, .9, 1.4)
            continue
        # The canted bay (west_house's, three lights between stone mullions), its sill band, head band and cap.
        b.box(x, .46, z+.18, 2.9, 1.01, 2.94, wall, bevel=.42)
        b.box(x, .49, z+.56, 2.96, 1.09, .15, "stone", bevel=.39)
        b.box(x, .47, z+2.74, 2.99, 1.12, .18, "cream", bevel=.4)
        for j in (-1, 0, 1):
            px = x + .74*j
            b.cut_glass(px, z+.71, .66, 2.03, .973)
            for dz in (.78, 1.65, 2.28, 2.68):
                b.box(px, 1.0, z+dz, .653, .076, .056, "sash")
        side_lights(b, x, .965, 1.45, .2424, z+.71, 2.03)
        for j in (-1.5, -.5, .5, 1.5):
            b.box(x+.74*j, 1.012, z+.70, .09, .10, 2.06, "cream")
        cap = i == 1 and (roof == "hipped" or floors == 3)
        b.box(x, .465, z+2.96, 3.04, 1.17, .20, "slate" if i else "cream", bevel=.44)
        if cap:   # a hipped slate cap on the bay
            b.rectangular(x, .465, [(z+3.14, 2.9, 1.08), (z+3.7, 1.3, .3)], "slate", bevel=.3)
    b.band(3.0, .2, .26, "cream", back=.016)   # the first floor's string course, over the porch
    b.band(h-.25, .23, .29, "cream")           # the eaves band
    for k in range(5):                         # eaves brackets
        b.box(-w/2+.5 + k*(w-1)/4, .3, h-.45, .14, .3, .22, "cream")
    top = h + 1.54
    b.roof_kind, b.top = roof, top
    if roof == "gable":
        section = [(.32, h-.01), (-1.96, top), (-2.27, top), (-2.27, h-.01)]
        b.add([(u, y, z) for u in (-w/2+.01, w/2-.01) for y, z in section],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "slate")
        cross = [(x+u, y, z) for y in (-1.98, .91) for u, z in [(-1.6, h-.15), (1.6, h-.15), (0, top+.02)]]
        b.add(cross, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1)], wall)          # the cross-gable's ends: brick
        b.add(cross, [(1, 4, 5, 2), (2, 5, 3, 0)], "slate")               # its two slopes: slate
        for sign in (-1, 1):
            b.beam((x+sign*1.71, .95, h-.2), (x, .95, top+.09), .102, "sash", 4)
        b.box(x, .9, h+.25, .5, .06, .6, "reveal")   # an attic vent in the gable
    else:   # hipped: the front slope rises to a ridge between the hips
        e, r = w/2-.01, w/2-1.9
        b.add([(-e, .32, h-.01), (e, .32, h-.01), (r, -2.27, top), (-r, -2.27, top), (-e, -2.27, h-.01), (e, -2.27, h-.01)],
              [(0, 1, 2, 3), (4, 3, 2, 5), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)], "slate")
    b.stack(2.74*hand, -1.32, h-.06, top+1.35)
    return b


MODELS = {
    "richmond-parade-two": lambda: parade("stock", ["flat"], "parapet", "bakery"),
    "richmond-parade-stock": lambda: parade("stock", ["triple", "triple"], "parapet", "books", accent="cream"),
    "richmond-parade-gable": lambda: parade("brick", ["arched", "flat"], "gable", "flowers", accent="sandstone"),
    "richmond-parade-oriel": lambda: parade("brick", ["flat", "flat"], "mansard", "fashion", oriels=2),
    "richmond-georgian-two": lambda: georgian("stock", 2),
    "richmond-georgian-brown": lambda: georgian("darkbrick", 3),
    "richmond-georgian-stucco": lambda: georgian("cream", 3, accent="stone", balcony=True),
    "richmond-georgian-four": lambda: georgian("stock", 4),
    "kew-villa-gable": lambda: villa(2, "gable"),
    "kew-villa-hipped": lambda: villa(2, "hipped"),
    "kew-villa-tall-gable": lambda: villa(3, "gable", wall="honeybrick"),
    "kew-villa-tall-hipped": lambda: villa(3, "hipped"),
}
# Richmond.Style pins each wall's elevation by its building's height (the kit's order: low, then the taller ones).
FAMILIES = {
    "RichmondParade": [("richmond-parade-two", 8), ("richmond-parade-stock", 40), ("richmond-parade-gable", 48),
                       ("richmond-parade-oriel", 32)],
    "RichmondGeorgian": [(name, 0) for name in list(MODELS)[4:8]],
    "KewRoadVilla": [(name, 0) for name in list(MODELS)[8:]],
}
OWN_ROOFS = {"RichmondParade", "RichmondGeorgian", "KewRoadVilla"}
