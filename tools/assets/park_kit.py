"""The park and high-street kit of delivery plan D P2: what the Royal Parks and London's high streets stand along a ride.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/park_kit.py
(or: python tools/assets/build_assets.py park_kit, which also QA's them and renders their review sheets)

Writes to game/assets/models/urban/, each as <name>.glb (LOD0) and <name>-lod1.glb (from 217 m, its 250 m tile's switch):
  park-kiosk         a green timber refreshment kiosk: serving hatch under a propped awning, cream frieze, hipped slate roof
  park-pavilion      a refreshment pavilion: cream walls glazed to the front, a veranda of slender posts under a deep hipped roof,
                     a roof lantern
  park-hut           a timber park shed: boarded walls, a door and a window, a pitched roof
  cabmen-shelter     a green timber cabmen's shelter: panelled walls, a band of small-paned windows, end doors, a pitched roof and
                     its roof ventilator
  k2-kiosk           a domed red cast-iron telephone kiosk of the 1920s pattern: small panes in each door, a blank fascia, no crown
                     or any other mark
  shopfront-planter  a square charcoal planter with a clipped faceted ball (the concepts' Regent Street and Baker Street planters)
  hanging-baskets    a collar for a lamp column with two brackets along the kerb, each hung with a basket hidden in a lumpy mound of
                     green trailing plants dotted with small flower tufts (pink and purple petunias, a little white bacopa; LOD1:
                     flowering facets in hashed clusters), its underside draped in lobes of trailing growth down to 0.12 m below the bowl
  bandstand          an octagonal bandstand: a stone plinth with steps, eight slender iron columns, railings, a frieze and an ogee
                     lead roof with a gilt finial
  drinking-fountain  a cast-iron drinking fountain on a granite base: fluted column, bowl, spout and push button
  park-fountain      a small round stone basin with two tiered bowls on a pedestal
  pay-and-display    a pay-and-display machine: pedestal, body, hood, screen, keypad and ticket slot, a plain blue header
Original geometry in the art bible's style (docs/art/art-bible.md), shapes after look-only references named in
content/urban/SOURCES.md (Historic England list entries, Wikimedia Commons, Geograph): generic designs with invented names, no
signs, lettering, logos, cyphers or crowns. Conventions: metres, Blender +Z up, the front (the serving hatch, the shelter's long side,
the planter's best face) toward +Y (glTF -Z), the pivot the footprint's centre on the ground (hanging-baskets: its baskets' undersides,
lifted by HangingBaskets.MountM in game), lowest vertex at 0. One mesh, one material (London Finish), flat shaded; vertex colour
`Finish` (linear) = the swatches below x occlusion (contact from KitMesh.finish, cavity 0.88 under eaves, awnings and bowls), alpha 1.
Budgets (art bible 5): small props (planter, baskets, drinking fountain, pay-and-display) LOD0 <= 400, LOD1 <= 150; the rest are
medium props, LOD0 <= 2500, LOD1 <= 40 % of LOD0 and <= 800.
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urban  # noqa: E402  (KitMesh, the kit's materials and its GLB check)

OUT = urban.OUT
SWATCHES = {   # sRGB albedo; the art bible's section 2 where it has the material (stone, stucco, slate, lead, cast iron, gilt, foliage)
    "pk-green": "2b5236", "pk-green-dark": "1f3a28", "pk-green-light": "3c6b47",   # Royal Parks and cabmen's shelter green paint
    "pk-cream": "eadcc1", "pk-timber": "9e7856", "pk-timber-dark": "75553d",
    "pk-slate": "897f80", "pk-lead": "b0aeb7", "pk-iron": "1c1b20", "pk-gilt": "d9a52a",
    "pk-stone": "ebddc4", "pk-york": "e7c9ae", "pk-granite": "a99e8e",
    "pk-red": "b82424", "pk-red-edge": "d43e32", "pk-red-shadow": "7f2426",   # urban.py's K6 reds
    "pk-glass": "4d6876", "pk-glass-dark": "3b515c", "pk-water": "5f8ea0",
    "pk-leaf": "a5b721", "pk-leaf-under": "304f11",
    "pk-flower-red": "d8483a", "pk-flower-pink": "e47aa0", "pk-flower-white": "f2e8d8", "pk-flower-purple": "8a5fb0",
    "pk-flower-yellow": "eac536", "pk-basket-leaf": "4f8030", "pk-basket-under": "2f4f1a",   # trailing basket plants: concept-bright leaf, deep underside
    "pk-planter": "2f3236", "pk-blue": "2463a5", "pk-screen": "9aa7a6", "pk-galv": "94968c", "pk-ink": "22272d", "pk-brass": "a28b52",
}
CAVITY = .88
FLOWERS = ["pk-flower-red", "pk-flower-pink", "pk-flower-white", "pk-flower-purple", "pk-flower-yellow"]
SMALL = {"shopfront-planter", "hanging-baskets", "drinking-fountain", "pay-and-display"}
BUDGET = {False: (2500, 800), True: (400, 150)}   # small?: (LOD0, LOD1 cap)
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-in": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})


def grow(sides, full=8):
    """Fewer sides keep a full-sided part's apothem: the LOD1 outline (art bible 5)."""
    return math.cos(math.pi / full) / math.cos(math.pi / sides)


def prof(m, rings, c, under=None):
    """KitMesh.profile with the bottom cap in its own colour (a cavity colour under an overhang)."""
    m.profile(rings, [under or c] + [c] * (len(rings[0]) * (len(rings) - 1)) + [c])


def lathe(m, x, y, levels, c, sides, phase=0.0, under=None):
    prof(m, [[(x + r * math.cos(phase + a * math.tau / sides), y + r * math.sin(phase + a * math.tau / sides), z) for a in range(sides)]
             for z, r in levels], c, under)


def rect(m, x, y, levels, c, under=None):
    """Rectangular rings (z, w, d) as KitMesh.rectangular without a bevel, with an under colour."""
    prof(m, [[(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z)]
             for z, w, d in levels], c, under)


def box(m, x, y, z, w, d, h, c, under=None):
    rect(m, x, y, [(z, w, d), (z + h, w, d)], c, under)


def prism_x(m, x0, x1, poly, c):
    """A closed prism from x0 to x1 of a polygon in (y, z), anticlockwise seen from +x."""
    n = len(poly)
    verts = [(x0, y, z) for y, z in poly] + [(x1, y, z) for y, z in poly]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    m.add(verts, faces, c)


def prism_y(m, y0, y1, poly, c):
    """A closed prism from y0 to y1 of a polygon in (x, z), anticlockwise seen from +y... built along x and turned a quarter."""
    start = len(m.verts)
    prism_x(m, y0, y1, [(-x, z) for x, z in reversed(poly)], c)
    m.verts[start:] = [(-v[1], v[0], v[2]) for v in m.verts[start:]]


def annulus(m, x, y, z0, z1, r_in, r_out, c, sides, under=None):
    """A closed ring (a basin's wall): outer and inner walls, top and bottom."""
    pts = [(math.cos(a * math.tau / sides), math.sin(a * math.tau / sides)) for a in range(sides)]
    verts = [(x + r * u, y + r * v, z) for r, z in ((r_out, z0), (r_out, z1), (r_in, z0), (r_in, z1)) for u, v in pts]
    ob, ot, ib, it = (k * sides for k in range(4))
    faces, colours = [], []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(ob + i, ob + j, ot + j, ot + i), (ib + j, ib + i, it + i, it + j), (ot + i, ot + j, it + j, it + i),
                  (ib + i, ib + j, ob + j, ob + i)]
        colours += [c, under or c, c, c]
    m.add(verts, faces, colours)


def ball(m, x, y, z, rx, rz, subdivisions, flowers=(), every=3, low=-.05, leaf="pk-leaf", under="pk-leaf-under"):
    """A faceted shrub or flower mound (urban.ico: 1 the icosahedron, 2 its 80 faces): faces looking up the sky-facing leaf, faces looking down or in the underside
    (art bible 3: by the face's up-component only), one face in every few above `low` a flower."""
    verts, faces = urban.ico(subdivisions)
    colours = []
    for k, f in enumerate(faces):
        up = sum(verts[i].z for i in f) / 3
        c = leaf if up > -.2 else under
        if flowers and up > low and k % every == 0:
            c = flowers[k % len(flowers)]
        colours.append(c)
    m.add([(x + v.x * rx, y + v.y * rx, z + v.z * rz) for v in verts], faces, colours)


def roof(half, eave, ridge, t=.07):
    """A pitched roof's section in (y, z), for prism_x: both slopes in one chevron (two slabs would share their ridge edge)."""
    return [(-half, eave), (0, ridge), (half, eave), (half, eave + t), (0, ridge + t), (-half, eave + t)]


def turn(m, start, angle):
    c, s = math.cos(angle), math.sin(angle)
    m.verts[start:] = [(x * c - y * s, x * s + y * c, z) for x, y, z in m.verts[start:]]


def hipped(m, z0, w, d, h, c, eave=.06, ridge=.4):
    """A hipped roof: an eave band, then the slopes up to a short ridge along x."""
    rect(m, 0, 0, [(z0, w, d), (z0 + eave, w, d), (z0 + h, max(.1, w - d + ridge), ridge * .5), (z0 + h + .02, max(.06, w - d + ridge - .1), ridge * .3)],
         c, c + "-in")


# ---- the kit ---------------------------------------------------------------------------------------------------------------------

def park_kiosk(m, lod):
    """3.0 x 2.4 m, 3.4 m to the finial."""
    rect(m, 0, 0, [(0, 3.16, 2.56), (.16, 3.16, 2.56)], "pk-granite")
    box(m, 0, 0, .16, 3.0, 2.4, 2.2, "pk-green")
    box(m, 0, 0, 2.30, 3.12, 2.52, .24, "pk-cream", "pk-cream-in")                  # frieze
    rect(m, 0, 0, [(2.53, 3.12, 2.52), (2.60, 3.38, 2.78), (2.645, 3.38, 2.78)], "pk-green-dark", "pk-green-dark-in")   # cornice
    hipped(m, 2.635, 3.30, 2.70, .55, "pk-slate", eave=.03)
    box(m, 0, 1.19, 1.05, 1.9, .03, .95, "pk-glass-dark")                              # the hatch, open
    box(m, 0, 1.28, .98, 2.04, .20, .05, "pk-timber")                                 # its counter
    awning = [(-1.06, 1.17, 2.07), (1.06, 1.17, 2.07), (1.06, 1.78, 1.84), (-1.06, 1.78, 1.84)]
    m.profile([awning, [(x, y, z + .045) for x, y, z in awning]], ["pk-cream-in"] + ["pk-cream"] * 5)
    if lod:
        return
    box(m, 0, 1.78, 1.76, 2.14, .03, .10, "pk-green-light")                            # the awning's valance
    for side in (-1, 1):
        m.beam((side * .98, 1.21, 1.62), (side * .98, 1.75, 1.85), .018, "pk-iron", 4)   # stays
    box(m, 0, 0, .155, 3.04, 2.44, .22, "pk-green-dark")                               # skirting
    for x in (-1.46, 1.46):
        for y in (-1.16, 1.16):
            box(m, x, y, .158, .16, .16, 2.25, "pk-cream")                             # corner posts
    for side in (-1, 1):
        box(m, side * 1.49, 0, 1.1, .03, 1.3, .85, "pk-glass-dark")                     # side windows
        box(m, side * 1.505, 0, 1.06, .03, 1.4, .05, "pk-cream")                       # their sills
        for z in (.45, .80):
            box(m, side * 1.495, 0, z, .03, 1.6, .26, "pk-green-light")                 # panels below
    box(m, 0, -1.19, .2, .9, .03, 1.95, "pk-green-dark")                               # the back door
    for x in (-1.2, -.6, .6, 1.2):
        box(m, x, 1.195, .45, .42, .03, .45, "pk-green-light")                         # panels under the counter
    lathe(m, 0, 0, [(3.15, .06), (3.28, .05), (3.35, .09), (3.45, .02)], "pk-iron", 6)  # finial


def park_pavilion(m, lod):
    """10 x 8 m with its veranda, 6.4 m to the finial."""
    rect(m, 0, 0, [(0, 10.2, 8.2), (.25, 10.2, 8.2)], "pk-york")
    box(m, 0, -.4, .25, 8.4, 6.0, 3.0, "pk-cream")
    box(m, 0, 0, 3.15, 9.8, 7.8, .3, "pk-cream", "pk-cream-in")                       # the fascia round the veranda
    hipped(m, 3.44, 10.5, 8.5, 1.75, "pk-slate", eave=.10, ridge=1.2)
    box(m, 0, 0, 5.0, 1.8, 1.3, .62, "pk-cream")                                      # the roof lantern
    rect(m, 0, 0, [(5.6, 2.2, 1.7), (5.64, 2.2, 1.7), (6.05, .3, .2)], "pk-lead", "pk-lead-in")
    sides = 4 if lod else 6
    g = grow(sides, 6)
    for x in [-4.75 + 9.5 * k / 6 for k in range(7)]:
        lathe(m, x, 3.75, [(.247, .085 * g), (3.17, .07 * g)], "pk-green", sides)      # veranda posts, front
    for x in (-4.75, 4.75):
        for y in (-3.3, -1.0, 1.3):
            lathe(m, x, y, [(.247, .085 * g), (3.17, .07 * g)], "pk-green", sides)    # and the sides
    if lod:
        box(m, 0, 2.6, .55, 7.6, .03, 2.15, "pk-glass-dark")                           # the glazing as one band
        return
    for x in (-3.3, -1.65, 1.65, 3.3):
        box(m, x, 2.6, .6, 1.45, .03, 2.0, "pk-glass")                                 # front windows
        for dx in (-.3, .3):
            box(m, x + dx, 2.62, .56, .07, .04, 2.08, "pk-green")                       # mullions
        box(m, x, 2.627, 1.85, 1.5, .046, .07, "pk-green")                             # transoms (proud of the mullions)
    box(m, 0, 2.6, .252, 1.4, .05, 2.45, "pk-green-dark")                              # the doors
    box(m, 0, 2.63, 1.5, .04, .04, 1.1, "pk-green")
    for side in (-1, 1):
        for y in (-2.0, .6):
            box(m, side * 4.2, y, .6, .03, 1.6, 1.9, "pk-glass")                        # side windows
    for x in (-.55, .55):
        box(m, x, 0, 5.05, .3, 1.32, .45, "pk-green-light")                            # the lantern's louvres
    lathe(m, 0, 0, [(6.0, .06), (6.2, .05), (6.28, .10), (6.42, .02)], "pk-iron", 6)
    box(m, 3.2, -2.0, 4.6, .55, .55, 1.4, "pk-york")                                    # a chimney
    box(m, 3.2, -2.0, 5.96, .65, .65, .1, "pk-york")


def park_hut(m, lod):
    """3.6 x 2.6 m, 2.9 m to the ridge."""
    box(m, 0, 0, 0, 3.7, 2.7, .12, "pk-timber-dark")                                   # skids
    prism_x(m, -1.8, 1.8, [(-1.3, .1), (1.3, .1), (1.3, 2.05), (0, 2.80), (-1.3, 2.05)], "pk-timber")
    prism_x(m, -1.95, 1.95, roof(1.5, 1.90, 2.78), "pk-slate")
    box(m, -.6, 1.3, .14, .9, .04, 1.85, "pk-timber-dark")                             # the door
    box(m, .8, 1.3, 1.0, .8, .04, .6, "pk-glass-dark")                                 # a window
    if lod:
        return
    box(m, .8, 1.33, .95, .9, .04, .06, "pk-cream")                                    # its sill
    box(m, .8, 1.335, 1.0, .04, .04, .6, "pk-cream")                                   # and glazing bar
    for x in [-1.65 + .3 * k for k in range(12)]:
        if not -1.1 < x < -.1 and not .35 < x < 1.25:
            box(m, x, 1.3, .14, .035, .02, 1.88, "pk-timber-dark")                      # boards, front
        box(m, x, -1.3, .14, .035, .02, 1.88, "pk-timber-dark")                         # and back
    box(m, -.25, 1.33, .95, .04, .04, .07, "pk-brass")                                 # the door's latch
    box(m, 0, 0, 2.83, 3.95, .14, .06, "pk-slate")                                     # ridge capping


def cabmen_shelter(m, lod):
    """5.0 x 2.2 m, 3.5 m to the ventilator's top."""
    box(m, 0, 0, 0, 5.1, 2.3, .18, "pk-iron")
    box(m, 0, 0, .16, 5.0, 2.2, 1.1, "pk-green")
    box(m, 0, 0, 1.26, 4.96, 2.16, .8, "pk-cream")                                     # the window band
    box(m, 0, 0, 2.04, 5.04, 2.24, .3, "pk-green", "pk-green-in")                      # frieze
    prism_x(m, -2.5, 2.5, [(-1.1, 2.30), (1.1, 2.30), (1.1, 2.36), (0, 2.98), (-1.1, 2.36)], "pk-green")
    prism_x(m, -2.68, 2.68, roof(1.32, 2.21, 2.96), "pk-slate")
    box(m, 0, 0, 2.95, .9, .6, .42, "pk-green")                                        # the ventilator
    prism_x(m, -.55, .55, [(-.42, 3.33), (.42, 3.33), (0, 3.52)], "pk-slate")
    for side in (-1, 1):
        box(m, 0, side * 1.08, 1.32, 4.6, .03, .66, "pk-glass-dark")                   # window panes...
    if lod:
        return
    for side in (-1, 1):
        for x in [-2.3 + 4.6 * k / 7 for k in range(8)]:
            box(m, x, side * 1.10, 1.30, .05, .03, .70, "pk-cream")                    # ...between glazing bars
        for x in [-2.0 + .8 * k for k in range(6)]:
            box(m, x, side * 1.105, .32, .62, .03, .78, "pk-green-light")              # raised panels
        box(m, side * 2.505, 0, .18, .03, .9, 1.85, "pk-green-dark")                   # end doors
        box(m, side * 2.53, .3, 1.0, .03, .05, .12, "pk-brass")                        # their handles
        box(m, 0, side * 1.11, 1.22, 5.06, .04, .07, "pk-green-dark")                  # the dado rail
        for x in (-.3, 0, .3):
            box(m, x, side * .30, 3.0, .12, .04, .3, "pk-green-dark")                  # ventilator louvres
    box(m, 0, 0, 3.01, 5.5, .12, .05, "pk-slate")                                      # ridge capping
    lathe(m, 0, 0, [(3.50, .04), (3.62, .035), (3.66, .06), (3.72, .015)], "pk-iron", 6)


def k2_kiosk(m, lod):
    """1.22 m across the plinth, 2.74 m tall."""
    rect(m, 0, 0, [(0, 1.22, 1.22), (.10, 1.22, 1.22), (.13, 1.16, 1.16)], "pk-red-shadow")
    box(m, 0, 0, .12, 1.06, 1.06, 2.22, "pk-red-shadow")
    for x in (-.5, .5):
        for y in (-.5, .5):
            box(m, x, y, .125, .12, .12, 2.23, "pk-red")                              # corner posts
    rect(m, 0, 0, [(2.33, 1.16, 1.16), (2.43, 1.16, 1.16), (2.47, 1.12, 1.12), (2.58, 1.0, 1.0), (2.68, .78, .78), (2.74, .42, .42)],
         "pk-red", "pk-red-in")                                                        # cornice and dome
    for angle in range(4):
        start = len(m.verts)
        box(m, 0, .525, .45, .76, .03, 1.62, "pk-glass-dark" if lod else "pk-glass")   # the door's glass
        if not lod:
            box(m, 0, .528, .14, .82, .03, .30, "pk-red")                              # its bottom panel
            for x in (-.127, .127):
                box(m, x, .54, .44, .03, .02, 1.64, "pk-red")                          # glazing bars
            for z in [.45 + .27 * k for k in range(7)]:
                box(m, 0, .5425, z - .015, .78, .021, .03, "pk-red")
            box(m, 0, .528, 2.14, .78, .03, .16, "pk-cream")                           # the fascia, blank
            box(m, 0, .543, 2.205, .44, .01, .03, "pk-ink")                            # a dark line on it
            box(m, -.34, .55, 1.05, .04, .04, .12, "pk-brass")                         # handle
            prism_y(m, .45, .60, [(-.42, 2.34), (.42, 2.34), (.3, 2.45), (0, 2.52), (-.3, 2.45)], "pk-red")   # the arched head
        else:
            prism_y(m, .45, .60, [(-.42, 2.34), (.42, 2.34), (0, 2.52)], "pk-red")
        urban_turn = angle * math.pi / 2
        turn(m, start, urban_turn)


def shopfront_planter(m, lod):
    """0.66 m square, 1.15 m to the top of its ball."""
    if lod:
        rect(m, 0, 0, [(0, .62, .62), (.07, .62, .62)], "pk-planter")
        rect(m, 0, 0, [(.06, .56, .56), (.52, .62, .62)], "pk-planter")
        ball(m, 0, 0, .82, .42, .33, 1)
        return
    rect(m, 0, 0, [(0, .62, .62), (.05, .62, .62), (.07, .58, .58)], "pk-planter")
    rect(m, 0, 0, [(.06, .56, .56), (.50, .60, .60)], "pk-planter")
    rect(m, 0, 0, [(.49, .66, .66), (.55, .66, .66)], "pk-planter")                   # the rim
    ball(m, 0, 0, .84, .40, .31, 2)   # wider than tall, as the concepts clip them


def rnd(*keys):
    """A hash of integers in [0, 1): the same basket every build, the two baskets of a pair unlike."""
    h = 2166136261
    for k in keys:
        h = ((h ^ (k & 0xffffffff)) * 16777619) & 0xffffffff
    h ^= h >> 15
    h = (h * 2246822519) & 0xffffffff
    return (h ^ h >> 13) / 2 ** 32


BLOOM = ["pk-flower-pink", "pk-flower-purple", "pk-flower-white", "pk-flower-pink", "pk-flower-purple", "pk-flower-pink",
         "pk-flower-purple"]   # petunias, a little bacopa (white single facets: in clusters they read as grey blocks); white third,
                               # so LOD1 (two or three clusters a basket) still carries it


def mound(m, x, side, subdivisions, rx, rz, z, seeds, low=-.5, bottom=None, blooms=0):
    """A basket's planting: a faceted mound (urban.ico) lumped by a hashed radius per vertex, faces looking up the leaf, down the
    underside; flower clusters of one to three faces sharing edges (white one face), seeded on a hashed `seeds` share of the faces above
    `low`, in BLOOM's colours in turn (-0.5: none on the drape's stretched lower faces, so the underside reads as trailing green, not
    flat flower panels, and both LODs alike). With `bottom`, the trailing growth drapes the underside: the round bottom hangs lower, whole,
    the lowest point exactly at `bottom`, and the lower flank between spills out and down in hashed lobes (no point, no stems). With
    `blooms`, that many flowers stand out of the leaf as small closed tufts (tuft) at hashed corners above the drape, instead of whole
    facets: a flower smaller than a facet, as the concept's dotted baskets."""
    verts, faces = urban.ico(subdivisions)
    pts = [(x + v.x * rx * j, v.y * rx * j, z + v.z * rz * j) for i, v in enumerate(verts) for j in (1 + .26 * (rnd(side, i, 1) - .5),)]
    if bottom is not None:
        sag = z - rz - bottom   # the bottom of the mound to `bottom`
        pole = min(range(len(verts)), key=lambda i: verts[i].z)
        for i, v in enumerate(verts):
            t = min(1.0, max(0.0, (-v.z - .15) / .65))   # 0 at the middle, 1 over the bottom
            flank = 4 * t * (1 - t)   # the lobes: most on the flank, none on the bottom, which moves whole
            share, out = t ** 1.2 * (1 - .45 * flank * rnd(side, i, 10)), 1 + .12 * flank * rnd(side, i, 11)
            px, py, pz = pts[i]
            pts[i] = (x + (px - x) * out, py * out, bottom if i == pole else max(bottom + .01, pz - sag * share))
    up = [sum(verts[i].z for i in f) / 3 for f in faces]
    colours = ["pk-basket-leaf" if u > -.2 else "pk-basket-under" for u in up]
    edges = {}
    for k, f in enumerate(faces):
        for e in zip(f, f[1:] + f[:1]):
            edges.setdefault(frozenset(e), []).append(k)
    near = [[o for e in zip(f, f[1:] + f[:1]) for o in edges[frozenset(e)] if o != k] for k, f in enumerate(faces)]
    n = 0
    for k in sorted(range(len(faces)), key=lambda k: rnd(side, k, 2)):
        if up[k] < low or colours[k] in BLOOM or rnd(side, k, 3) > seeds:
            continue
        colour = BLOOM[(n + side) % len(BLOOM)]
        cluster, size = [k], 1 if colour == "pk-flower-white" else 1 + int(rnd(side, k, 4) * 3)
        for f in cluster:   # grows as it goes: neighbours of neighbours
            cluster += [o for o in near[f] if o not in cluster and up[o] >= low and colours[o] not in BLOOM][:size - len(cluster)]
        for f in cluster:
            colours[f] = colour
        n += 1
    m.add(pts, faces, colours)
    corners = sorted((i for i, v in enumerate(verts) if v.z > -.3 and rnd(side, i, 1) > .3), key=lambda i: rnd(side, i, 20))[:blooms]
    assert len(corners) == blooms, (len(corners), blooms)   # on the lumps, not in the dents, where the leaf round would hide them
    for n, i in enumerate(corners):
        tuft(m, (x, 0, z), pts[i], .055 + .025 * rnd(side, i, 21), BLOOM[(n + side) % len(BLOOM)], rnd(side, i, 22))


def tuft(m, centre, at, size, colour, turn):
    """One flower: a low, closed three-sided tuft round the planting's corner `at`, its base ring `size` in radius sunk 0.15 size into
    the leaf and its tip 0.45 size out along the way from the mound's centre (four triangles): a dot of colour, not a spike."""
    out = [a - c for a, c in zip(at, centre)]
    k = math.hypot(*out)
    out = [o / k for o in out]
    u = [-out[1], out[0], 0] if abs(out[2]) < .9 else [1, 0, 0]
    k = math.hypot(*u)
    u = [c / k for c in u]
    w = [out[1] * u[2] - out[2] * u[1], out[2] * u[0] - out[0] * u[2], out[0] * u[1] - out[1] * u[0]]
    foot = [a - o * size * .15 for a, o in zip(at, out)]
    ring = [tuple(f + size * (math.cos(t) * a + math.sin(t) * b) for f, a, b in zip(foot, u, w))
            for t in (turn * math.tau + j * math.tau / 3 for j in range(3))]
    tip = tuple(a + o * size * .45 for a, o in zip(at, out))
    pts, mid = ring + [tip], [sum(c) / 4 for c in zip(*ring, tip)]
    faces = []
    for f in ((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)):   # outward by construction, checked against the centroid
        a, b, c = (pts[i] for i in f)
        n = [(b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
             (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])]
        faces.append(f if sum(n_ * (q - c_) for n_, q, c_ in zip(n, a, mid)) > 0 else f[::-1])
    m.add(pts, faces, colour)


DRAPE = .12   # the planting's lowest point below the bowl's underside, m (the asset's lowest vertex: HangingBaskets.MountM)


def hanging_baskets(m, lod):
    """1.6 m along the kerb; the planting's lowest point at 0, the bowls' undersides DRAPE (0.12 m) up (HangingBaskets.MountM lifts it
    so the bowls hang at 2.75 m). Each basket, as a London street's in summer seen from below (M12, by realism: council summer baskets
    are trailing petunias and bacopa hanging below the bowl): a lumpy mass of green trailing plants, dotted near (wave G) with 17 small
    flower tufts in petunia pink and purple and bacopa white, far with flowers in hashed clusters of one to three facets (bacopa single
    facets), its underside draped in lobes of trailing growth that hide the bowl, down to DRAPE below it. The drape replaced 0.16's skirt of long pointed stems, which read as tentacles from
    the saddle (both LODs drape alike, so the swap keeps the bottom)."""
    lathe(m, 0, 0, [(.56, .06), (.68, .06)], "pk-iron", 6)                            # the collar round the column
    m.beam((-.62, 0, .64), (.62, 0, .64), .02, "pk-iron", 3)                           # one bar through it, both brackets
    for side in (-1, 1):
        x = side * .55
        if not lod:
            m.beam((side * .05, 0, .57), (side * .40, 0, .635), .014, "pk-iron", 3)    # brace
            m.beam((x, 0, .64), (x, 0, .45), .01, "pk-iron", 3)                         # hanger
            lathe(m, x, 0, [(.06, .07), (.17, .13)], "pk-iron", 6, under="pk-iron-in")   # the bowl's base: the rest is in the planting
            mound(m, x, side, 2, .30, .21, .32, 0, bottom=.06 - DRAPE, blooms=17)
        else:
            m.beam((x, 0, .64), (x, 0, .45), .014, "pk-iron", 3)
            lathe(m, x, 0, [(.06, .08), (.17, .14)], "pk-iron", 3)   # hidden in the drape: kept as the bowl (MountM's reference)
            mound(m, x, side, 1, .31, .22, .32, .34, bottom=.06 - DRAPE)


def bandstand(m, lod):
    """10.8 m across the plinth's flats... (an octagon, a flat side to the front and its steps), 7.3 m to the finial."""
    sides = 8
    ph = math.pi / 8   # a flat side toward +y
    g = 1 / math.cos(ph)   # circumradius over apothem
    lathe(m, 0, 0, [(0, 5.4 * g), (.85, 5.4 * g), (.95, 5.2 * g)], "pk-stone", sides, ph)
    for k in range(3):   # the steps up the front flat
        depth = (3 - k) * .33 + .25
        box(m, 0, 5.2 - .25 + depth / 2 - .002 * k, .003 + k * .3, 2.10 - .04 * k, depth, .31 if k < 2 else .32, "pk-stone")
    col = 4.95 * g
    cs = 4 if lod else 6
    for i in range(sides):
        a = ph + i * math.tau / sides
        x, y = col * math.cos(a), col * math.sin(a)
        if lod:
            lathe(m, x, y, [(.945, .11 * grow(4, 6)), (3.86, .08 * grow(4, 6))], "pk-green", 4)
        else:
            lathe(m, x, y, [(.945, .12), (1.15, .10), (1.25, .065), (3.55, .055), (3.70, .10), (3.86, .12)], "pk-green", cs)
    lathe(m, 0, 0, [(3.82, 5.25 * g), (4.25, 5.25 * g)], "pk-cream", sides, ph, under="pk-cream-in")             # frieze
    roof = [(4.22, 5.75 * g), (4.32, 5.75 * g), (4.42, 5.0 * g), (4.62, 4.0 * g), (4.92, 3.0 * g), (5.38, 2.0 * g), (5.92, 1.1 * g), (6.42, .2 * g)]   # ogee: flared eaves
    if lod:
        roof = [roof[0], roof[1], roof[3], roof[5], roof[7]]
    lathe(m, 0, 0, roof, "pk-lead", sides, ph, under="pk-lead-in")
    lathe(m, 0, 0, [(6.40, .10), (6.62, .08), (6.78, .17), (6.98, .05), (7.3, .02)], "pk-gilt", 6 if not lod else 4)
    # Railings round seven sides (the front, over the steps, stays open): a top and a bottom rail between each pair of columns.
    for i in range(sides):
        a0, a1 = ph + i * math.tau / sides, ph + (i + 1) * math.tau / sides
        mid = (a0 + a1) / 2
        if abs(math.sin(mid) - 1) < 1e-6:
            continue
        p0, p1 = (col * math.cos(a0), col * math.sin(a0)), (col * math.cos(a1), col * math.sin(a1))
        if lod:
            start = len(m.verts)
            length = math.dist(p0, p1)   # into the columns at both ends
            box(m, 0, 0, 1.0, length, .04, .9, "pk-green-dark")                          # one panel
            turn(m, start, mid + math.pi / 2)
            m.verts[start:] = [(x + col * math.cos(math.pi / 8) * math.cos(mid), y + col * math.cos(math.pi / 8) * math.sin(mid), z)
                               for x, y, z in m.verts[start:]]
            continue
        for z in (1.12, 1.85):
            m.beam((p0[0], p0[1], z), (p1[0], p1[1], z), .03, "pk-green", 4)
        for t in (.2, .4, .6, .8):
            bx, by = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            m.beam((bx, by, .949), (bx, by, 1.86), .018, "pk-green-dark", 4)              # balusters
    if not lod:
        for i in range(sides):   # brackets from each column up under the frieze
            a = ph + i * math.tau / sides
            for da in (-.09, .09):
                b = a + da * 1.6
                m.beam((col * math.cos(a), col * math.sin(a), 3.3), (col * .99 * math.cos(b), col * .99 * math.sin(b), 3.84), .025,
                       "pk-green-dark", 4)


def drinking_fountain(m, lod):
    """0.62 m square base, 1.15 m to the spout's tip."""
    rect(m, 0, 0, [(0, .62, .62), (.12, .62, .62), (.16, .50, .50)], "pk-granite")
    if lod:
        lathe(m, 0, 0, [(.15, .17 * grow(6)), (.86, .12 * grow(6)), (.98, .27 * grow(6)), (1.0, .25 * grow(6))], "pk-green-dark", 6)
        lathe(m, 0, 0, [(.99, .04), (1.15, .015)], "pk-brass", 4)
        return
    lathe(m, 0, 0, [(.15, .17), (.25, .15), (.30, .12), (.80, .10), (.86, .14)], "pk-green-dark", 8)
    lathe(m, 0, 0, [(.85, .12), (.92, .24), (.98, .27), (1.0, .25)], "pk-green-dark", 8, under="pk-green-dark-in")   # the bowl
    lathe(m, 0, 0, [(.99, .04), (1.08, .035), (1.11, .05), (1.15, .012)], "pk-brass", 6)
    box(m, 0, .135, .86, .06, .06, .05, "pk-brass")                                    # the push button
    lathe(m, 0, 0, [(.30, .125), (.33, .13), (.36, .123)], "pk-green-light", 8)        # a moulding on the column


def park_fountain(m, lod):
    """4.16 m across the coping, 2.75 m to the top jet."""
    if lod:
        g = grow(6, 12)
        annulus(m, 0, 0, 0, .48, 1.68 * g, 2.04 * g, "pk-stone", 6, under="pk-stone-in")
        lathe(m, 0, 0, [(.25, 1.75 * g), (.33, 1.75 * g)], "pk-water", 6)
        lathe(m, 0, 0, [(.30, .35), (1.1, .16), (1.30, .70 * g), (1.45, .78 * g), (1.6, .12), (2.0, .09), (2.15, .38), (2.25, .40), (2.75, .02)],
              "pk-stone", 6)
        return
    sides = 12
    annulus(m, 0, 0, 0, .46, 1.70, 2.0, "pk-stone", sides, under="pk-stone-in")
    annulus(m, 0, 0, .44, .50, 1.62, 2.08, "pk-york", sides)                           # coping
    lathe(m, 0, 0, [(.25, 1.75), (.33, 1.75)], "pk-water", sides)                     # the water
    s = 8
    lathe(m, 0, 0, [(.30, .35), (.55, .22), (1.1, .16), (1.2, .25)], "pk-stone", s)    # pedestal
    lathe(m, 0, 0, [(1.15, .18), (1.30, .70), (1.40, .80), (1.45, .78)], "pk-stone", sides, under="pk-stone-in")
    lathe(m, 0, 0, [(1.43, .74), (1.47, .74)], "pk-water", sides)
    lathe(m, 0, 0, [(1.44, .12), (2.0, .09), (2.05, .16)], "pk-stone", s)
    lathe(m, 0, 0, [(2.02, .10), (2.15, .38), (2.22, .42), (2.25, .40)], "pk-stone", 10, under="pk-stone-in")
    lathe(m, 0, 0, [(2.23, .36), (2.27, .36)], "pk-water", 10)
    lathe(m, 0, 0, [(2.24, .06), (2.5, .05), (2.62, .09), (2.75, .02)], "pk-stone", 6)


def pay_and_display(m, lod):
    """0.48 x 0.34 m, 1.52 m tall; its screen and slot to the front."""
    if lod:
        box(m, 0, 0, 0, .30, .20, .50, "pk-planter")
        rect(m, 0, 0, [(.48, .44, .30), (1.40, .44, .30)], "pk-planter")
        rect(m, 0, 0, [(1.39, .48, .34), (1.52, .42, .30)], "pk-ink", "pk-ink-in")
        return
    box(m, 0, 0, 0, .36, .24, .06, "pk-iron")
    box(m, 0, 0, .05, .24, .16, .45, "pk-planter")
    rect(m, 0, 0, [(.48, .44, .30), (1.40, .44, .30)], "pk-planter")
    rect(m, 0, 0, [(1.39, .48, .34), (1.46, .48, .34), (1.52, .40, .28)], "pk-ink", "pk-ink-in")   # the hood
    box(m, 0, .15, 1.22, .38, .02, .14, "pk-blue")                                     # header, plain
    box(m, 0, .15, .98, .20, .02, .12, "pk-screen")
    box(m, 0, .155, .80, .16, .02, .10, "pk-galv")                                     # keypad
    box(m, 0, .16, .60, .20, .04, .06, "pk-ink")                                       # the ticket slot
    box(m, .15, .155, .86, .05, .02, .14, "pk-galv")                                   # card reader


KIT = [   # name, builder, kit view row (game/assets/manifest/park-kit.json)
    ("shopfront-planter", shopfront_planter), ("hanging-baskets", hanging_baskets), ("drinking-fountain", drinking_fountain),
    ("pay-and-display", pay_and_display), ("k2-kiosk", k2_kiosk),
    ("park-kiosk", park_kiosk), ("park-hut", park_hut), ("cabmen-shelter", cabmen_shelter), ("park-fountain", park_fountain),
    ("park-pavilion", park_pavilion), ("bandstand", bandstand),
]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, build) in enumerate(KIT):
        tris = {}
        for lod in (0, 1):
            m = urban.KitMesh()
            build(m, lod)
            low = min(v[2] for v in m.verts)
            m.verts = [(x, y, z - low) for x, y, z in m.verts]   # the lowest vertex at exactly 0 (the baskets hang from theirs)
            near, far = BUDGET[name in SMALL]
            ob = m.finish(name + ("-lod1" if lod else ""), far if lod else near)
            assert len(ob.data.materials) == 1, (name, "one material")
            bpy.context.scene.collection.objects.link(ob)
            for other in bpy.context.scene.objects:
                other.select_set(other == ob)
            path = OUT / f"{ob.name}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                                      export_vertex_color="NAME", export_vertex_color_name="Finish")
            urban.inspect_glb(path, ob)
            tris[lod] = len(ob.data.loop_triangles)
            ob.location = (i * 12.0, lod * 12.0, 0)
        assert tris[1] <= .4 * tris[0], (name, tris)


if __name__ == "__main__":
    main()
