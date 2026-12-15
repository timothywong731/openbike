"""Traffic signal poles for the 1.4 furniture expansion (furniture plan section 3.2, WP-A): primary and secondary poles, the Puffin and
low-level cycle variants, the high-level secondary, mast arms and the large controller cabinet.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_signals.py
(or: python tools/assets/build_assets.py street_signals, which also QA's them and renders their review sheets)

Writes game/assets/models/street/<name>.glb and <name>-lod1.glb (not the cabinet). Original geometry to the art bible (see
street_lighting.py, whose build helpers this uses): metres, Blender +Z up, the pivot at the pole's centre on the ground, the heads
facing +Y (glTF -Z) toward the approaching traffic. A mast arm reaches -X: with the pole at the nearside (left) kerb and the heads
toward a driver coming down -Y, the carriageway lies to -X. A Puffin's nearside display and push button face -Y, toward the crossing
beyond the stop line.

Paint and state slots (art bible section 3, docs/art/street-furniture-names.md): the pole and arm are paint slot 1 (white x
occlusion; `signal` in street-palettes.json), a 0.3 m band at 2.0 m slot 2 (a banded pole when the palette gives one); heads,
backboards (black, white border), hoods and lenses are fixed. State slot 0 the sticker band on the pole, slot 1 the visors: every
head carries long tunnel hoods (state 0) and short cut-away hoods (state 1). The cabinet (`cabinet`) has the frozen cabinet slots:
graffiti tag on slot 0, stickers on slot 1, both shown in state 1, abstract scribbles and quads with no text.

Dimensions: 114 mm poles (the plan); a 300 x 900 mm three-aspect head with 200 mm lenses and a 50 mm white-bordered backboard;
heads with their backboard's lower edge at 2.45 m and above (the plan's 2.4-3.3 m and the lane rule's 2.4 m overhang, section 4.4),
a high-level secondary at 4.5 m, mast-arm heads at 5.2 m and above (the plan's 5.1 m); low-level cycle heads at 1.8-2.3 m on the pole.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _variation as var  # noqa: E402
import urban  # noqa: E402
from street_kit import disc, face, quad, strip, turned  # noqa: E402
from street_lighting import LAYER, build_all, sticker_band, tube  # noqa: E402

SWATCHES = {   # painted faces white (x occlusion); the rest fixed
    "paint": "ffffff", "paint2": "ffffff", "paint3": "ffffff",
    "sticker-a": "e4e0d4", "sticker-b": "d9b43c", "sticker-c": "3f73a8", "sticker-d": "b9473c",   # as street_lighting's
    "head": "1c1b20",          # signal housings and backboards: black (cast iron of the bible)
    "border": "e8e4d8",        # the backboard's white border
    "hood-long": "3a3940", "hood-short": "2a2930",   # the two visor sets, near black, told apart by the state slot
    "green": "59ca71", "amber-off": "584631", "red-off": "52302f",   # lenses: green lit (urban.py's)
    "ped-red": "dc4734", "ped-green-off": "2b4237",   # the Puffin's nearside red and green figures
    "button": "eac536", "button-face": "50555e", "cyc-white": "f4f0e6",
    "plinth": "9a948c",        # the cabinet's concrete plinth
    "galv": "a3a7a8",          # cabinet handles
    "tag-a": "c23c8a", "tag-b": "e09a5c",          # graffiti scribbles (cabinet slot 0)
    "label-a": "f2d0d8", "label-b": "8fc4e0",      # cabinet stickers (cabinet slot 1)
}
CAVITY = .88
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})
STICKERS = ("sticker-a", "sticker-b", "sticker-c", "sticker-d")
MASKS = var.NAMED | {s: (0, (0, 0b010)) for s in STICKERS} | {
    "hood-long": (0, (1, 0b001)), "hood-short": (0, (1, 0b010)),
    "tag-a": (0, (0, 0b010)), "tag-b": (0, (0, 0b010)), "label-a": (0, (1, 0b010)), "label-b": (0, (1, 0b010)),
}

R = .057           # the pole: 114 mm
W, D, H = .30, .20, .90   # a three-aspect head
LENS, PITCH = .1, .28
BOARD_Z = .1       # the backboard's margin below and above the head


def place(m, start, dx=0., dy=0., dz=0., turn=0.):
    """Turn the vertices from start about z (radians), then move them."""
    c, s = math.cos(turn), math.sin(turn)
    m.verts[start:] = [(c * x - s * y + dx, s * x + c * y + dy, z + dz) for x, y, z in m.verts[start:]]


def pole(m, h, lod, r=R, seed=0, band=True):
    """A painted pole h high on a root flange, straight (the sticker band at 1.45 m), with a paint slot 2 band at 2.0-2.3 m."""
    if lod:
        turned(m, [(0, r + .028), (.04, r + .01), (h, r + .008)], ["paint-cavity", "paint"], 6, phase=0)
        return
    levels = [(0, r + .028), (.03, r + .028), (.04, r), (2.0, r), (2.3, r), (h, r), (h + .02, r * .6)]
    turned(m, levels, ["paint-cavity", "paint-cavity", "paint", "paint2" if band else "paint", "paint", "paint"], 12)
    sticker_band(m, r, 12, 1.45, seed)


def hood(m, zc, r, y0, length, colour, back, ri, ro, spread=20):
    """A visor over a lens at height zc in the plane y0: a closed C-shaped shell (180 + 2 spread degrees over the top, radii r+ri to
    r+ro), from back m behind y0 (inside the head) to length in front."""
    k = 6
    arc = [math.radians(-spread + (180 + 2 * spread) * i / k) for i in range(k + 1)]
    pts = [((r + ro) * math.cos(a), (r + ro) * math.sin(a)) for a in arc] + \
          [((r + ri) * math.cos(a), (r + ri) * math.sin(a)) for a in reversed(arc)]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0:
        pts = pts[::-1]   # clockwise in (x, z): KitMesh.profile's sides then face outward along +Y
    m.profile([[(x, y, zc + z) for x, z in pts] for y in (y0 - back, y0 + length)], colour)


def head(m, lod, board=True, scale=1., cycle=False):
    """A three-aspect head at the origin: its back in the plane y = 0, facing +Y, its bottom at z = 0; red over amber over green, the
    green lit; both visor sets (LOD0); the backboard (black, white border) BOARD_Z beyond it all round."""
    w, d, h, lens, pitch = W * scale, D * scale, H * scale, LENS * scale, PITCH * scale
    m.box(0, d / 2, 0, w, d, h, "head", 0 if lod else .02 * scale)
    for i, colour in enumerate(("green", "amber-off", "red-off")):
        zc = h / 2 + (i - 1) * pitch
        disc(m, d + LAYER, 0, zc, lens, 6 if lod else 12, colour)
        if cycle and i == 0 and not lod:   # a cycle symbol on the lit lens: two wheels
            for x in (-.4, .4):
                disc(m, d + 2 * LAYER, x * lens, zc - .15 * lens, .28 * lens, 8, "cyc-white")
        if not lod:
            hood(m, zc, lens, d, .22 * scale, "hood-long", .005, .012, .025)   # the two sets never share a surface
            hood(m, zc, lens, d, .10 * scale, "hood-short", .008, .017, .032, 10)   # nor an end plane
    if board:
        b = BOARD_Z * scale
        if lod:
            m.box(0, -.005, -b, w + 2 * b, .022, h + 2 * b, "head")
        else:
            m.box(0, -.005, -b, w + 2 * b, .02, h + 2 * b, "border")                    # y -.015 .. .005
            m.box(0, -.005, -b + .04, w + 2 * b - .08, .024, h + 2 * b - .08, "head")   # 2 mm proud of the border on both faces


def front_head(m, lod, zb, board=True):
    """A head bracketed to the pole's front (+Y), its bottom at zb."""
    start = len(m.verts)
    head(m, lod, board)
    place(m, start, dy=.09, dz=zb)
    for z in (zb + .15, zb + H - .2):
        m.box(0, .065, z, .05, .07, .05, "head")   # from inside the pole into the head


def top_head(m, lod, zb, board=True, turn=0., dy=-D / 2, w=1.):
    """A head on the pole top: centred on the axis (its back at dy), bottom at zb."""
    start = len(m.verts)
    head(m, lod, board, scale=w)
    place(m, start, dy=dy, dz=zb)
    if turn:
        place(m, start, turn=turn)


# ---------------------------------------------------------------- the poles -------------------------------------------------------

def primary(m, lod, board=True, seed=0):
    pole(m, 3.6, lod, seed=seed)
    front_head(m, lod, 2.55, board)


def puffin(m, lod):
    """A primary with the Puffin's nearside display (red figure over the green, off) and the push button, both facing -Y."""
    primary(m, lod, seed=1)
    m.box(0, -.125, 1.8, .2, .16, .32, "head")                           # display: y -.205 .. -.045, 1 cm into the pole
    m.box(0, -.105, .95, .13, .12, .22, "button", 0 if lod else .01)     # push button box: y -.165 .. -.045
    if lod:
        return
    y = -.205 - LAYER
    for zc, colour in ((2.03, "ped-red"), (1.88, "ped-green-off")):
        disc(m, y, 0, zc + .045, .018, 8, colour, facing=-1)
        face(m, y, [(-.025, zc - .05), (.025, zc - .05), (.025, zc + .022), (-.025, zc + .022)], colour, facing=-1)
    face(m, -.165 - LAYER, [(-.045, 1.02), (.045, 1.02), (.045, 1.11), (-.045, 1.11)], "button-face", facing=-1)


def cycle_pole(m, lod):
    """A primary with a low-level cycle head (1.8-2.3 m) on the pole's front, under the main head."""
    primary(m, lod, seed=2)
    start = len(m.verts)
    head(m, lod, board=False, scale=.53, cycle=True)   # 159 x 477 mm, 53 mm lenses
    place(m, start, dy=.045, dz=1.8)


def secondary(m, lod, high=False):
    if high:   # the high-level secondary: on the pole's front at 4.5 m
        pole(m, 5.6, lod, seed=3)
        front_head(m, lod, 4.5)
        return
    pole(m, 2.55, lod, seed=4)
    top_head(m, lod, 2.52)


def back_to_back(m, lod):
    """Two top-mounted heads back to back, no backboards: the -Y one 1 cm narrower so no two faces share a plane."""
    pole(m, 2.55, lod, seed=5)
    top_head(m, lod, 2.52, board=False, dy=-.01)
    start = len(m.verts)
    head(m, lod, board=False, scale=.97)   # 291 x 194 x 873 mm
    place(m, start, dy=.01, dz=2.52 + .013, turn=math.pi)   # its back 1 cm inside the first head


def mast_arm(m, lod, heads):
    """A 6.5 m pole (180 mm) with a 4.5 m arm reaching -X at 6.1 m, a strut under it, and heads hung from the arm (bottoms 5.3 m)."""
    pole(m, 6.5, lod, r=.09, seed=6)
    tube(m, [(0, 0, 6.1), (-4.5, 0, 6.25)], .065, "paint", 4 if lod else 8, tip=.04)
    tube(m, [(0, 0, 5.3), (-1.4, 0, 6.135)], .025, "paint", 4 if lod else 6)
    for x in heads:
        zt = 6.1 + .15 * -x / 4.5 - .05   # under the arm's axis, inside the arm
        start = len(m.verts)
        head(m, lod)
        place(m, start, dx=x, dy=-D / 2, dz=zt - H - .02)
        m.box(x, 0, zt - .05, .05, .05, .12, "head")   # the hanger: from inside the head into the arm


# ---------------------------------------------------------------- the cabinet -----------------------------------------------------

def cabinet_large(m, lod):
    """A signal controller, 0.9 x 0.5 x 1.42 m on a concrete plinth: twin doors to +Y, a drip roof, graffiti and stickers."""
    m.box(0, 0, 0, .96, .56, .08, "plinth")
    m.box(0, 0, .06, .9, .5, 1.3, "paint")
    m.rectangular(0, 0, [(1.34, .96, .56), (1.38, .96, .56), (1.42, .9, .5)], ["paint-cavity"] + ["paint"] * 9)
    m.box(0, .25, .15, .012, .006, 1.1, "paint-cavity")                  # the doors' seam, 3 mm proud
    for x in (-.06, .06):
        m.box(x, .255, .75, .02, .02, .12, "galv")
    y = .25 + LAYER
    strip(m, y, [(-.4, .32), (-.34, .46), (-.3, .38), (-.22, .55), (-.17, .3), (-.1, .44), (-.06, .4)], .012, "tag-a")   # a squiggle, no letter
    quad(m, [(.2, y, 1.05), (.3, y, 1.05), (.3, y, 1.13), (.2, y, 1.13)], (0, 1, 0), "label-a")
    quad(m, [(.32, y, .98), (.38, y, .98), (.38, y, 1.1), (.32, y, 1.1)], (0, 1, 0), "label-b")
    x = -.45 - LAYER   # the -X side: a sticker and a second tag
    quad(m, [(x, -.1, .9), (x, .05, .9), (x, .05, 1.0), (x, -.1, 1.0)], (-1, 0, 0), "label-b")
    start = len(m.verts)
    strip(m, 0, [(-.16, .4), (-.1, .55), (-.04, .42), (.03, .6), (.08, .38), (.15, .5)], .014, "tag-b")
    place(m, start, dx=.45 + LAYER, turn=-math.pi / 2)   # turned to face +X on the +X side


# ---------------------------------------------------------------- build -------------------------------------------------------------

POLE, MAST = (1200, 450), (1800, 700)
ASSETS = [   # name, builder(m, lod), (LOD0, LOD1 budget), mount
    ("signal-pole-primary", lambda m, lod: primary(m, lod), POLE, "ground"),
    ("signal-pole-primary-plain", lambda m, lod: primary(m, lod, board=False, seed=7), POLE, "ground"),
    ("signal-pole-primary-puffin", puffin, POLE, "ground"),
    ("signal-pole-cycle", cycle_pole, POLE, "ground"),
    ("signal-pole-secondary", lambda m, lod: secondary(m, lod), POLE, "ground"),
    ("signal-pole-secondary-b2b", back_to_back, POLE, "ground"),
    ("signal-pole-secondary-high", lambda m, lod: secondary(m, lod, high=True), POLE, "ground"),
    ("signal-mast-arm", lambda m, lod: mast_arm(m, lod, (-3.8,)), MAST, "ground"),
    ("signal-mast-arm-twin", lambda m, lod: mast_arm(m, lod, (-2.3, -4.0)), MAST, "ground"),
    ("signal-cabinet-large", cabinet_large, (300, None), "ground"),
]


def main():
    build_all(ASSETS, masks=MASKS)


if __name__ == "__main__":
    main()
