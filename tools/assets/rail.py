"""Railway kit (release 1.4): the instanced track details, lineside equipment, overhead line, fencing, structures and station furniture
the game places along the railways of West and Central London. Rails, ballast and platform bodies are procedural in the game.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/rail.py
(or: python tools/assets/build_assets.py rail, which also QA's them and renders their review sheets)

Writes game/assets/models/rail/<id>.glb and, where the manifest (game/assets/manifest/rail-kit.json) marks lod1, <id>-lod1.glb.

The frame (Blender +Z up; glTF/Godot +Y up, Blender +Y = glTF -Z):
- Metres, real size, origin at the centre of the footprint at its base (the lowest vertex at 0).
- Track-aligned pieces run along Blender +Y (glTF -Z): a run's units end at y +-L/2 and tile end to end (unit k+1 at unit k's +L/2).
- One-sided pieces face the track at -X (platform edge nosing, cutting wall face, OLE cantilevers, platform furniture fronts); yaw them
  180 degrees for the other side. Signals and the buffer stop face +Y (the art bible's front, glTF -Z), toward a train coming
  along -Y.
- OLE (25 kV): z 0 is rail-head level; contact wire 4.7 m, catenary 6.1 m above it, short wire stubs (+-0.6 m along Y) for the game's
  procedural spans to meet.
Track gauge 1435 mm: rail centres at x +-0.7535.

Paint and state slots (art bible 3, tools/assets/_variation.py): painted faces are authored white x occlusion and tinted by the game:
slot 1 the ironwork or body colour (canopies, REB doors, shelter, bench, lamp, sign board, help point, footbridge, girders, shopfront),
slot 2 the Victorian valance. State slot 0 selects a signal's lit aspect (0 green / proceed, 1 yellow, 2 red; ground signal 0 stop,
1-2 proceed) and the mileage post's quarter bars; weathering decals use state slot 1 (soot, grime, rust: states 1-2) and 2 (moss,
plants: state 2). Original geometry from published dimensions (content/rail/SOURCES.md); no names, logos or operator marks anywhere.
One or two materials (London Finish; London Glazing on glass), flat shaded, vertex colour `Finish` (linear), alpha 1.
"""
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import road_structures as rs  # noqa: E402  (Mesh with paint/state tags)
import urban  # noqa: E402  (KitMesh, materials, GLB check)

OUT = urban.ROOT / "game/assets/models/rail"
CAVITY = .88
SOME, MORE = 0b110, 0b100
RAIL_X = .7535
CONTACT, CATENARY = 4.7, 6.1
SWATCHES = {   # sRGB albedo: brick, stone, slate, asphalt and iron from the art bible's section 2, the rest warm greys after its advice
    "rk-concrete": "c9c0ae", "rk-concrete-dark": "a39a8a", "rk-coping": "d8cfbd", "rk-paving": "a49a91",
    "rk-timber": "5b4a3c", "rk-timber-2": "4e4034", "rk-steel": "4a4749", "rk-pad": "2e2c2e", "rk-iron": "1c1b20",
    "rk-galv": "9c9a92", "rk-galv-dark": "7f7d77", "rk-ceramic": "7d4b33", "rk-copper": "6e5444",
    "rk-red": "b82424", "rk-white": "e5ded2", "rk-yellow": "e3bd2f", "rk-black": "1f1e22", "rk-lens": "2b2a2e",
    "rk-lit-red": "e85a3c", "rk-lit-yellow": "f2b632", "rk-lit-green": "6ad98a", "rk-lit-white": "f4efe2",
    "rk-stock": "eabe5e", "rk-stock-2": "dcab54", "rk-blue": "4b4a56", "rk-stone": "a99e8e", "rk-deck": "5d5650",
    "rk-soot": "6a5b4d", "rk-moss": "5b6a33", "rk-plant": "4d6a2a", "rk-rust": "8a4b2c", "rk-grime": "5d5650",
    "rk-glass": "4d6876", "rk-glass-dark": "3b515c", "rk-slate": "897f80", "rk-roof": "77716f", "rk-tactile": "d2a27a",
    "rk-tactile-2": "b98c66", "rk-reb": "b4b2a8", "rk-panel": "eee8da", "rk-plastic": "3a3c40", "rk-gate": "8f9195",
    "rk-paint": "ffffff",
}
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-in": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})


# ---- helpers ------------------------------------------------------------------------------------------------------------------------

@contextmanager
def paint(m, slot):
    keep, m.tag = m.tag, (slot, None)
    yield
    m.tag = keep


def box(m, x0, x1, y0, y1, z0, z1, c, sheen=False):
    m.box((x0 + x1) / 2, (y0 + y1) / 2, z0, x1 - x0, y1 - y0, z1 - z0, c, sheen=sheen)


def cyl(m, x, y, z0, z1, r, c, sides=8, r1=None):
    m.lathe(x, y, [(z0, r), (z1, r if r1 is None else r1)], c, sides)


def loft(m, rings, side, cap=None, sheen=False):
    """A closed solid through rings of 3D points (same count each), oriented so its faces point out whatever the rings' winding.
    side: a swatch, or side(i, band) for the face on edge i (rings[b][i] to rings[b][i+1]) between ring band and band + 1."""
    side = (lambda c: lambda i, b: c)(side) if isinstance(side, str) else side
    cap = cap or side(0, 0)
    pts = [Vector(p) for p in rings[0]]
    n = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), Vector())
    d = sum(map(Vector, rings[-1]), Vector()) - sum(pts, Vector())
    k = len(pts)
    flip = n.dot(d) < 0
    if flip:
        rings = [r[::-1] for r in rings]
    cols = [cap] + [side((k - 2 - j) % k if flip else j, b) for b in range(len(rings) - 1) for j in range(k)] + [cap]
    m.profile(rings, cols, sheen)


def ext(m, poly, axis, a0, a1, side, cap=None, sheen=False):
    """Extrude a 2D polygon (any winding) along axis 'x' (poly in y, z), 'y' (x, z) or 'z' (x, y) from a0 to a1."""
    put = {"x": lambda a, u, v: (a, u, v), "y": lambda a, u, v: (u, a, v), "z": lambda a, u, v: (u, v, a)}[axis]
    loft(m, [[put(a, u, v) for u, v in poly] for a in (a0, a1)], side, cap, sheen)


def decal(m, pts, normal, c, state=None, lift=1, sheen=False):
    """A flat face (abstract shape, no marks) lifted off its surface along normal, on state (slot, mask) or always shown."""
    p = [Vector(q) for q in pts]
    h = Vector(normal).normalized()
    newell = sum((p[j].cross(p[(j + 1) % len(p)]) for j in range(len(p))), Vector())
    if newell.dot(h) < 0:
        p.reverse()
    keep, m.tag = m.tag, (0, state)
    m.add([tuple(q + h * rs.STANDOFF * lift) for q in p], [tuple(range(len(p)))], c, sheen)
    m.tag = keep


def on_x(m, x, sign, y0, y1, z0, z1, c, state=None, lift=1, sheen=False):
    decal(m, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], (sign, 0, 0), c, state, lift, sheen)


def on_y(m, y, sign, x0, x1, z0, z1, c, state=None, lift=1, sheen=False):
    decal(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, sign, 0), c, state, lift, sheen)


def on_z(m, z, x0, x1, y0, y1, c, state=None, lift=1, sheen=False):
    decal(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, 1), c, state, lift, sheen)


def disc_y(m, x, y, z, r, sign, c, state=None, sides=8, lift=1):
    """A round lens face on the plane y, facing sign."""
    decal(m, [(x + r * math.cos(a * math.tau / sides), y, z + r * math.sin(a * math.tau / sides)) for a in range(sides)],
          (0, sign, 0), c, state, lift)


def hmast(m, x, y, z0, z1, s=.26, t=.02, w=.014):
    """An H-section (universal column) mast, flanges parallel to Y."""
    a, b = s / 2, w / 2
    rs.prism(m, [(x + u, y + v) for u, v in [(-a, -a), (-a + t, -a), (-a + t, -b), (a - t, -b), (a - t, -a), (a, -a), (a, a),
                                             (a - t, a), (a - t, b), (-a + t, b), (-a + t, a), (-a, a)]], z0, z1, "rk-galv")
    box(m, x - a - .07, x + a + .07, y - a - .07, y + a + .07, 0, .03, "rk-galv-dark")   # base plate on the foundation


def facing_front(build):
    """A builder drawn facing -Y, mirrored to face +Y (the art bible's front: glTF -Z, which Basis.LookingAt turns to the viewer)."""
    def run(m, lod):
        build(m, lod)
        m.verts = [(x, -y, z) for x, y, z in m.verts]
        m.faces = [tuple(reversed(f)) for f in m.faces]
    return run


def segmental(half, spring, rise, n, grow=0.0):
    """(y, z) points of a segmental arch of span 2*half rising rise above spring, left springing to right; grow widens the radius."""
    r = (half * half + rise * rise) / (2 * rise)
    zc = spring + rise - r
    t = math.asin(half / r)
    return [((r + grow) * math.sin(a), zc + (r + grow) * math.cos(a)) for a in (-t + 2 * t * i / n for i in range(n + 1))], r, zc


# ---- track and lineside ---------------------------------------------------------------------------------------------------------

def clip(m, cx, side):
    """A rail fastening at the rail centred on cx, on the side sign side: a cast shoulder and a bent spring clip bearing on the foot."""
    sx = cx + side * .105
    box(m, sx - .025, sx + .025, -.04, .04, .19, .25, "rk-iron")
    for y in (-.028, .028):
        m.beam((sx, y, .245), (cx + side * .066, y, .222), .01, "rk-steel", 4)
    m.beam((sx + side * .02, -.03, .24), (sx + side * .02, .03, .24), .01, "rk-steel", 4)


def sleeper_concrete(m, lod):
    rows = [(-1.25, .2), (-.45, .2), (-.3, .17), (.3, .17), (.45, .2), (1.25, .2)] if not lod else [(-1.25, .2), (1.25, .2)]
    loft(m, [[(x, -.14, 0), (x, .14, 0), (x, .11, h), (x, -.11, h)] for x, h in rows],
         lambda i, b: "rk-concrete-in" if i == 0 else "rk-concrete")
    for cx in (-RAIL_X, RAIL_X):
        if lod:
            box(m, cx - .13, cx + .13, -.04, .04, .19, .25, "rk-iron")
            continue
        box(m, cx - .073, cx + .073, -.09, .09, .195, .21, "rk-pad")
        for side in (-1, 1):
            clip(m, cx, side)


def sleeper_timber(m, lod):
    box(m, -1.3, 1.3, -.125, .125, 0, .13, "rk-timber")
    if not lod:
        on_z(m, .13, -1.25, -.95, -.11, .11, "rk-timber-2")
        on_z(m, .13, .2, .55, -.11, .11, "rk-timber-2")
    for cx in (-RAIL_X, RAIL_X):
        box(m, cx - .17, cx + .17, -.095, .095, .125, .145, "rk-steel")
        if lod:
            continue
        for side in (-1, 1):
            box(m, cx + side * .088 - .012, cx + side * .088 + .012, -.09, .09, .14, .175, "rk-iron")     # shoulder ribs
            box(m, cx + side * .14 - .015, cx + side * .14 + .015, -.05 * side - .015, -.05 * side + .015, .14, .16, "rk-iron")
            m.beam((cx + side * .1, -.03, .17), (cx + side * .066, -.03, .152), .009, "rk-steel", 4)
            m.beam((cx + side * .1, .03, .17), (cx + side * .066, .03, .152), .009, "rk-steel", 4)


def insulator(m, lod):
    m.lathe(0, 0, [(0, .085), (.02, .085), (.03, .066), (.125, .06)], "rk-ceramic", 8)
    m.lathe(0, 0, [(.12, .072), (.15, .072)], "rk-galv-dark", 8)
    for x in (-.045, .045):
        box(m, x - .008, x + .008, -.05, .05, .145, .18, "rk-galv-dark")   # the cradle's cheeks either side of the rail's foot


def buffer_stop(m, lod):
    for side in (-1, 1):
        x = side * RAIL_X
        box(m, x - .07, x + .07, -1.0, 1.4, 0, .12, "rk-steel")                    # sill on the running rail
        box(m, x - .065, x + .065, -.99, -.85, .11, 1.25, "rk-steel")              # front post
        m.beam((x, 1.3, .1), (x, -.88, 1.12), .07, "rk-steel", 4)                    # raking strut
        if not lod:
            m.beam((x, .4, .1), (x, -.86, .7), .05, "rk-steel", 4)
        bx = side * .875
        cyl_y(m, bx, -1.36, -1.08, 1.05, .1, "rk-steel", 8 if not lod else 4)
        cyl_y(m, bx, -1.4, -1.355, 1.05, .19, "rk-galv-dark", 8 if not lod else 4)
    box(m, -1.25, 1.25, -1.1, -.84, .8, 1.3, "rk-red")                               # headstock
    if not lod:
        for k in range(-2, 3):
            on_y(m, -1.1, -1, k * .5 - .12, k * .5 + .12, .8, 1.3, "rk-white")
        m.beam((-RAIL_X, -.92, .6), (RAIL_X, -.92, .6), .04, "rk-steel", 4)
        m.beam((-RAIL_X, .6, .1), (RAIL_X, .6, .1), .04, "rk-steel", 4)
    box(m, -.1, .1, -1.0, -.86, 1.3, 1.5, "rk-black")                                 # lamp
    on_y(m, -1.0, -1, -.06, .06, 1.34, 1.46, "rk-lit-red")


def cyl_y(m, x, y0, y1, z, r, c, sides=8):
    m.beam((x, y0, z), (x, y1, z), r, c, sides)


def cable_trough(m, lod):
    ext(m, [(-.15, 0), (.15, 0), (.15, .2), (-.15, .2)], "y", -1, 1, lambda i, b: "rk-concrete-in" if i == 0 else "rk-concrete-dark")
    for y0, y1 in ((-.998, -.002), (.002, .998)):
        ext(m, [(-.145, .19), (.145, .19), (.145, .225), (.12, .24), (-.12, .24), (-.145, .225)], "y", y0, y1, "rk-concrete")


def location_case(m, lod):
    for y in (-.5, .5):
        box(m, -.28, .28, y - .04, y + .04, 0, .37, "rk-galv-dark")                # legs
    box(m, -.3, .3, -.6, .6, .35, 1.85, "rk-galv")
    ext(m, [(-.36, 1.84), (.36, 1.84), (.36, 1.9), (0, 1.97), (-.36, 1.9)], "y", -.66, .66, "rk-galv")   # pitched lid
    if lod:
        return
    for y0, y1 in ((-.57, -.015), (.015, .57)):
        box(m, -.305, -.3 + .002, y0, y1, .4, 1.8, "rk-galv-dark")                  # doors, 3 mm proud
        on_x(m, -.305, -1, y0 + .03, y1 - .03, 1.55, 1.7, "rk-black")               # louvre
    for y in (-.05, .05):
        box(m, -.33, -.305, y - .012, y + .012, 1.0, 1.15, "rk-black")              # handles


def reb(m, lod):
    box(m, -1.5, 1.5, -3.1, 3.1, 0, .3, "rk-concrete-dark")                           # plinth
    box(m, -1.4, 1.4, -3.0, 3.0, .29, 3.0, "rk-reb")
    ext(m, [(-1.55, 2.98), (1.55, 2.98), (1.55, 3.12), (-1.55, 3.12)], "y", -3.15, 3.15, "rk-reb")
    with paint(m, 1):
        for y in (-1.9, 1.1):                                                        # double doors on the track side
            box(m, -1.42, -1.4 + .003, y - .7, y + .7, .32, 2.45, "rk-paint")
    box(m, -1.42, -1.4 + .003, -.35, .35, 2.1, 2.5, "rk-black")                      # louvre between the doors
    for y in (-1.9, 1.1):
        box(m, -2.0, -1.5, y - .8, y + .8, 0, .3, "rk-galv-dark")                     # steel steps
    if lod:
        box(m, -.95, .95, 3.0 - .003, 3.45, 1.0, 1.9, "rk-galv")
        return
    for y in (-1.9, 1.1):
        on_x(m, -1.42, -1, y - .006, y + .006, .35, 2.4, "rk-black")                  # the meeting stiles
    for x in (-.55, .55):                                                            # condensers on the +Y end
        box(m, x - .4, x + .4, 3.0 - .003, 3.45, 1.0, 1.9, "rk-galv")
        on_y(m, 3.45, 1, x - .3, x + .3, 1.1, 1.8, "rk-black")
    for k, y in enumerate((-2.95, -1.1, 1.95)):                                      # grime run off the roof (state slot 1)
        decal(m, [(-1.4, y, 2.95), (-1.4, y + .4, 2.95), (-1.4, y + .3, 1.6 + .3 * k), (-1.4, y + .05, 1.9)], (-1, 0, 0), "rk-grime",
              (1, SOME))
    on_x(m, 1.4, 1, -2.9, 2.9, .3, .55, "rk-rust", (1, SOME))


def signal_head(m, x, y, z, lod, board=True):
    """A three-aspect LED head facing -Y, its lens centres at z + .2, .45, .7 (red, yellow, green); back board 0.8 x 1.25."""
    if board:
        box(m, x - .4, x + .4, y, y + .03, z - .2, z + 1.05, "rk-white")
        on_y(m, y, -1, x - .34, x + .34, z - .14, z + .99, "rk-black")
    box(m, x - .17, x + .17, y - .25, y + .005, z, z + .9, "rk-black")
    for k, (lit, mask) in enumerate((("rk-lit-red", 0b100), ("rk-lit-yellow", 0b010), ("rk-lit-green", 0b001))):
        lz = z + .2 + .25 * k
        disc_y(m, x, y - .25, lz, .09, -1, "rk-lens", sides=8 if not lod else 6)
        disc_y(m, x, y - .25, lz, .075, -1, lit, (0, mask), sides=8 if not lod else 6, lift=2)
        box(m, x - .13, x + .13, y - .42, y - .245, lz + .1, lz + .12, "rk-black")       # hood (both LODs: it sets the outline)


def signal_led(m, lod):
    box(m, -.2, .2, -.2, .2, 0, .03, "rk-galv-dark")
    cyl(m, 0, 0, .02, 4.6, .09, "rk-galv", 8 if not lod else 6)
    signal_head(m, 0, -.1, 3.45, lod)
    box(m, -.12, .12, .06, .2, 1.2, 1.55, "rk-galv-dark")                            # signal post telephone
    box(m, -.1, .1, -.1, -.07, 2.6, 2.85, "rk-white")                                # blank identity plate
    if lod:
        return
    for x in (-.17, .17):                                                            # ladder up the back
        box(m, x - .015, x + .015, .2, .23, .35, 3.4, "rk-galv")
    for k in range(10):
        m.beam((-.17, .215, .5 + .3 * k), (.17, .215, .5 + .3 * k), .012, "rk-galv", 4)
    for x in (-.15, .15):
        for z in (1.0, 3.2):
            m.beam((x / 3, 0, z), (x, .215, z), .015, "rk-galv", 4)                       # ladder stand-offs


def signal_ground(m, lod):
    box(m, -.18, .18, -.18, .18, 0, .05, "rk-concrete-dark")
    box(m, -.05, .05, -.05, .05, .04, .3, "rk-galv")
    box(m, -.19, .19, -.1, .1, .28, .62, "rk-black")
    sides = 8 if not lod else 6
    for x, z, lit, mask in ((-.09, .37, "rk-lit-red", 0b001), (.09, .37, "rk-lit-white", 0b111), (-.09, .53, "rk-lit-white", 0b110)):
        disc_y(m, x, -.1, z, .055, -1, "rk-lens", sides=sides)
        disc_y(m, x, -.1, z, .045, -1, lit, None if mask == 0b111 else (0, mask), sides=sides, lift=2)
        if not lod:
            box(m, x - .07, x + .07, -.2, -.098, z + .06, z + .075, "rk-black")


def gantry(m, lod):
    for x in (-4.6, 4.6):
        box(m, x - .25, x + .25, -.3, .3, 0, .03, "rk-galv-dark")
        box(m, x - .15, x + .15, -.15, .15, .02, 6.84, "rk-galv")
    if lod:
        box(m, -4.85, 4.85, -.45, .45, 6.1, 6.85, "rk-galv")
    else:
        for y in (-.42, .42):
            box(m, -4.85, 4.85, y - .05, y + .05, 6.1, 6.2, "rk-galv")
            box(m, -4.85, 4.85, y - .05, y + .05, 6.75, 6.85, "rk-galv")
            for k in range(10):
                x0 = -4.5 + .9 * k
                m.beam((x0, y, 6.15 if k % 2 else 6.8), (x0 + .9, y, 6.8 if k % 2 else 6.15), .035, "rk-galv", 4)
        for k in range(11):
            m.beam((-4.5 + .9 * k, -.42, 6.15), (-4.5 + .9 * k, .42, 6.15), .03, "rk-galv", 4)
    box(m, -4.85, 4.85, -.5, .5, 6.85, 6.9, "rk-galv-dark")                          # walkway grating
    for y in (-.48, .48):
        box(m, -4.85, 4.85, y - .025, y + .025, 7.85, 7.9, "rk-yellow")             # handrails
        if not lod:
            box(m, -4.85, 4.85, y - .015, y + .015, 7.35, 7.38, "rk-yellow")
        for k in range(9 if not lod else 3):
            x = -4.8 + 9.6 * k / (8 if not lod else 2)
            box(m, x - .02, x + .02, y - .02, y + .02, 6.89, 7.86, "rk-yellow")
    for x in (-1.7, 1.7):
        box(m, x - .05, x + .05, -.42, -.32, 5.6, 6.15, "rk-galv")                   # hanger into the bottom chord
        signal_head(m, x, -.32, 4.65, lod)


def mileage_post(m, lod):
    box(m, -.04, .04, -.04, .04, 0, 1.25, "rk-concrete")
    box(m, -.06, -.035, -.2, .2, .9, 1.2, "rk-white")
    if lod:
        return
    on_x(m, -.06, -1, -.17, .17, .92, 1.18, "rk-black")
    on_x(m, -.06, -1, -.15, .15, .94, 1.16, "rk-white", lift=2)
    for k in range(3):   # quarter bars: one, two or three by state
        on_x(m, -.06, -1, -.1, .1, 1.0 + .05 * k, 1.03 + .05 * k, "rk-black", (0, (0b111, 0b110, 0b100)[k]), lift=3)


# ---- overhead line equipment ----------------------------------------------------------------------------------------------------

def insulator_rod(m, a, b, lod):
    a, b = Vector(a), Vector(b)
    m.beam(tuple(a), tuple(b), .035, "rk-ceramic", 6)
    if lod:
        return
    for t in (.25, .5, .75):
        c, d = a.lerp(b, t - .02), a.lerp(b, t + .02)
        m.beam(tuple(c), tuple(d), .075, "rk-ceramic", 6)


def wire_stubs(m, tx, lod):
    """Catenary and contact wire stubs over the track at tx, with a dropper (both LODs: a few triangles, and they hold the stubs on)."""
    m.beam((tx, -.6, CATENARY), (tx, .6, CATENARY), .008, "rk-copper", 4)
    m.beam((tx, -.6, CONTACT), (tx, .6, CONTACT), .007, "rk-copper", 4)
    m.beam((tx, .35, CONTACT), (tx, .35, CATENARY), .004, "rk-copper", 4)


def cantilever(m, mx, tx, lod):
    """A twin-tube cantilever from a support face at mx out to the track at tx: insulated top tube carrying the catenary, insulated
    diagonal tube, a registration arm down to the contact wire."""
    s = 1 if tx > mx else -1
    top, low = CATENARY - .05, CONTACT + .45
    insulator_rod(m, (mx, 0, top), (mx + s * .55, 0, top), lod)
    m.beam((mx + s * .5, 0, top), (tx + s * .35, 0, top), .03, "rk-galv", 6 if not lod else 4)
    box(m, tx - .04, tx + .04, -.04, .04, top - .02, CATENARY + .01, "rk-galv-dark")     # catenary saddle
    end = (tx + s * .15, 0, top - .02)
    d = (Vector(end) - Vector((mx, 0, low))).normalized()
    insulator_rod(m, (mx, 0, low), tuple(Vector((mx, 0, low)) + d * .55), lod)
    m.beam(tuple(Vector((mx, 0, low)) + d * .5), end, .03, "rk-galv", 6 if not lod else 4)
    reg = Vector((mx, 0, low)).lerp(Vector(end), .85)
    m.beam(tuple(reg), (reg.x, 0, low - .1), .02, "rk-galv", 4)                       # registration tube drop
    m.beam((reg.x, 0, low - .1), (tx, 0, CONTACT + .005), .015, "rk-galv", 4)         # registration arm
    wire_stubs(m, tx, lod)


def ole_mast(m, lod):
    hmast(m, 0, 0, .02, 7.6)
    box(m, -.16, .16, -.16, .16, 7.6, 7.64, "rk-galv-dark")                           # cap
    cantilever(m, -.13, -3.0, lod)
    if not lod:
        on_x(m, -.13, -1, -.08, .08, 2.4, 2.7, "rk-white")                          # blank structure plate


def portal(m, tracks, half, lod):
    for x in (-half, half):
        hmast(m, x, 0, .02, 7.45)
    lattice = half > 6
    if lattice and not lod:
        for y in (-.25, .25):
            for z0 in (7.2, 7.8):
                box(m, -half - .2, half + .2, y - .05, y + .05, z0, z0 + .1, "rk-galv")
            n = int(2 * half / .8)
            for k in range(n):
                x0 = -half + 2 * half * k / n
                x1 = -half + 2 * half * (k + 1) / n
                m.beam((x0, y, 7.25 if k % 2 else 7.85), (x1, y, 7.85 if k % 2 else 7.25), .03, "rk-galv", 4)
        for x in (-half - .1, half + .1):
            box(m, x - .05, x + .05, -.32, .32, 7.19, 7.91, "rk-galv")
        for x in [s * (half - 1.1) for s in (-1, 1)] + [tx + (.8 if tx > 0 else -.8) for tx in tracks]:
            box(m, x - .06, x + .06, -.28, .28, 7.21, 7.29, "rk-galv")                # cross members for the braces and drops
        boom_bottom = 7.2
    else:
        box(m, -half - .2, half + .2, -.15 if not lattice else -.3, .15 if not lattice else .3, 7.3 if not lattice else 7.2, 7.9 if
            lattice else 7.6, "rk-galv")
        boom_bottom = 7.3 if not lattice else 7.2
    for s in (-1, 1):
        m.beam((s * (half - .14), 0, 6.4), (s * (half - 1.1), 0, boom_bottom + .02), .045, "rk-galv", 4)   # knee braces
    for tx in tracks:
        dx = tx + (.8 if tx > 0 else -.8)
        m.beam((dx, 0, boom_bottom + .02), (dx, 0, CONTACT + .3), .045, "rk-galv", 6 if not lod else 4)      # drop tube
        cantilever(m, dx, tx, lod)


def headspan(m, lod):
    half = 8.5
    for x in (-half, half):
        hmast(m, x, 0, .02, 11.5, s=.36, t=.025, w=.018)
        box(m, x - .21, x + .21, -.21, .21, 11.5, 11.54, "rk-galv-dark")
    sag = lambda x: 9.0 + 2.2 * (x / (half - .2)) ** 2
    n = 12 if not lod else 6
    pts = [(-(half - .2) + 2 * (half - .2) * k / n, 0, 0) for k in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        m.beam((a[0], 0, sag(a[0])), (b[0], 0, sag(b[0])), .012, "rk-steel", 4 if not lod else 3)
    m.beam((-(half - .1), 0, 11.2), (-(half - .2), 0, sag(-(half - .2))), .012, "rk-steel", 4)
    m.beam((half - .1, 0, 11.2), (half - .2, 0, sag(half - .2)), .012, "rk-steel", 4)
    tracks = (-5.1, -1.7, 1.7, 5.1)
    for z in (CATENARY + .012, CONTACT + .3):                                         # upper and lower cross-spans
        insulator_rod(m, (-(half - .14), 0, z), (-(half - .7), 0, z), lod)
        insulator_rod(m, (half - .14, 0, z), (half - .7, 0, z), lod)
        m.beam((-(half - .65), 0, z), (half - .65, 0, z), .01, "rk-steel", 4 if not lod else 3)
    for tx in tracks:
        m.beam((tx, 0, CATENARY + .012), (tx, 0, sag(tx) + .01), .006, "rk-steel", 4)  # headspan dropper
        m.beam((tx + .4, 0, CONTACT + .3), (tx, 0, CONTACT + .005), .012, "rk-galv", 4)   # registration arm
        wire_stubs(m, tx, lod)


# ---- fencing ---------------------------------------------------------------------------------------------------------------------

def palisade(m, lod):
    box(m, .038, .14, -1.497, -1.397, 0, 2.3, "rk-galv-dark")                         # I-section post behind the rails
    for z in (.3, 2.05):
        box(m, -.01, .04, -1.5, 1.5, z, z + .05, "rk-galv")                          # angle rails
    w = .065
    top = [(-w / 2, 2.4), (-w / 4, 2.33), (0, 2.4), (w / 4, 2.33), (w / 2, 2.4)] if not lod else [(-w / 2, 2.34), (0, 2.4), (w / 2, 2.34)]
    for k in range(20):
        y = -1.425 + .15 * k
        ext(m, [(y - w / 2, .05), (y + w / 2, .05)] + [(y + u, z) for u, z in reversed(top)], "x", -.04, -.008, "rk-galv")


def mesh_fence(m, lod):
    box(m, .008, .088, -1.497, -1.417, 0, 2.4, "rk-galv-dark")                       # 80 mm square post
    pitch, n = (.1, 30) if not lod else (.2, 15)
    for k in range(n):
        y = -1.45 + pitch * k if not lod else -1.4 + pitch * k
        box(m, -.004, .004, y - .004, y + .004, .05, 2.39, "rk-galv")
    hz, nz = (.2, 12) if not lod else (.4, 6)
    for k in range(nz):
        z = .1 + hz * k if not lod else .1 + hz * k + (.2 if k == nz - 1 else 0)
        box(m, .002, .010, -1.5, 1.5, z, z + .008, "rk-galv")


def fence_post_concrete(m, lod):
    lo, hi, h = .06, .04, 1.5
    m.rectangular(0, 0, [(0, 2 * lo, 2 * lo), (h, 2 * hi, 2 * hi), (h + .06, .02, .02)],
                  ["rk-concrete-in"] + ["rk-concrete"] * 8 + ["rk-concrete"])   # tapered, weathered pyramid top
    if lod:
        return
    for k in range(5):   # the wire holes on the face across the fence line
        z = .25 + .28 * k
        y = -(lo - (lo - hi) * z / h)
        decal(m, [(-.008, y, z - .008), (.008, y, z - .008), (.008, y, z + .008), (-.008, y, z + .008)], (0, -h, lo - hi), "rk-black")


# ---- structures ------------------------------------------------------------------------------------------------------------------

VIA_HALF, VIA_DECK, VIA_W = 5.0, 7.0, 4.5
ARCH_HALF, SPRING, RISE = 4.0, 3.0, 2.6


def viaduct(m, lod, infill=False):
    n = 14 if not lod else 7
    arc, r, zc = segmental(ARCH_HALF, SPRING, RISE, n)
    body = [(-VIA_HALF, 0), (-ARCH_HALF, 0)] + arc + [(ARCH_HALF, 0), (VIA_HALF, 0), (VIA_HALF, VIA_DECK), (-VIA_HALF, VIA_DECK)]
    k = len(body)
    soffit = {i for i in range(1, len(arc) + 2)}   # the jambs and the intrados

    def col(i, b):
        if i in soffit:
            return "rk-stock-in"
        if i == k - 2:
            return "rk-deck"
        return "rk-blue-in" if i in (0, len(arc) + 2) else "rk-stock"
    ext(m, body, "x", -VIA_W, VIA_W, col, cap="rk-stock")
    ring, *_ = segmental(ARCH_HALF, SPRING, RISE, n, grow=.45)
    inner, *_ = segmental(ARCH_HALF, SPRING, RISE, n, grow=.005)   # 5 mm off the intrados: no vertex shared with the body
    for s in (-1, 1):
        x0, x1 = (VIA_W, VIA_W + .05) if s > 0 else (-VIA_W - .05, -VIA_W)
        ext(m, inner + ring[::-1], "x", x0, x1, "rk-blue")                              # three header rings, proud
        box(m, *sorted((s * VIA_W, s * (VIA_W + .25))), -VIA_HALF, VIA_HALF, 6.6, 6.9, "rk-stone")   # string course
        par = [(4.05, VIA_DECK), (4.52, VIA_DECK), (4.52, 7.95), (4.57, 7.95), (4.57, 8.1), (4.0, 8.1), (4.0, 7.95), (4.05, 7.95)]
        ext(m, [(s * x, z) for x, z in par], "y", -VIA_HALF, VIA_HALF, lambda i, b: "rk-stock" if i in (1, 7) else "rk-stone",
            cap="rk-stock")                                                           # parapet and its stone coping, one solid
        if not lod:
            for y0, y1 in ((-4.999, -4.45), (4.45, 4.999)):                           # pilasters at the piers, half each end
                xa, xb = sorted((s * VIA_W, s * (VIA_W + .2)))
                m.rectangular((xa + xb) / 2, (y0 + y1) / 2, [(0, xb - xa, y1 - y0), (.6, xb - xa, y1 - y0), (6.6, xb - xa, y1 - y0)],
                              ["rk-blue-in"] + ["rk-blue"] * 4 + ["rk-stock"] * 4 + ["rk-stock"])
            for y0, y1 in ((-4.45, -ARCH_HALF), (ARCH_HALF, 4.45)):
                on_x(m, s * VIA_W, s, y0, y1, 0, .6, "rk-blue")                       # engineering-brick plinth
                on_x(m, s * VIA_W, s, y0, y1, .62, .95, "rk-moss", (2, MORE))
            soot = [(-4.4, 6.55), (-1.2, 6.55), (-1.3, 6.0), (-2.2, 5.7), (-3.0, 5.9), (-3.6, 5.2), (-4.4, 5.0)]
            decal(m, [(s * VIA_W, y, z) for y, z in soot], (s, 0, 0), "rk-soot", (1, SOME))
            decal(m, [(s * VIA_W, -y, z) for y, z in soot[:3]] + [(s * VIA_W, 2.0, 6.2), (s * VIA_W, 4.4, 6.0)], (s, 0, 0), "rk-soot",
                  (1, MORE))
            plant = [(3.0, 7.0), (3.4, 6.92), (3.9, 7.0), (4.2, 7.6), (3.6, 7.9), (3.1, 7.6)]
            decal(m, [(s * VIA_W, y, z) for y, z in plant], (s, 0, 0), "rk-plant", (2, MORE))   # buddleia in the parapet
    if infill:
        shop_front(m, arc, r, zc, lod)


def shop_front(m, arc, r, zc, lod):
    """The arch bricked up 0.2 m behind each face: a blank shopfront on +X, a door and vents in the brickwork on -X."""
    opening = [(-ARCH_HALF, 0), (ARCH_HALF, 0)] + arc[::-1]
    ext(m, opening, "x", 4.1, 4.3, "rk-stock-2")
    ext(m, opening, "x", -4.3, -4.1, "rk-stock-2")
    with paint(m, 1):
        box(m, 4.3, 4.36, -3.6, .9, 0, .6, "rk-paint")                                  # stall riser
        box(m, 4.3, 4.42, -3.7, 3.0, 2.75, 3.3, "rk-paint")                               # blank fascia
        box(m, 4.3, 4.33, 1.2, 2.4, 0, 2.4, "rk-paint")                                    # door
        box(m, -4.33, -4.3, -.6, .6, 0, 2.2, "rk-paint")                                   # back door
        if not lod:
            for y0, y1 in ((-3.595, -3.5), (-2.13, -2.07), (-.68, -.62), (.8, .895)):   # inset: no vertex shared with riser or transom
                box(m, 4.3, 4.34, y0, y1, .6, 2.6, "rk-paint")                             # jambs and mullions
            box(m, 4.3, 4.34, -3.6, .9, 2.6, 2.68, "rk-paint")                             # transom
            for y in (-1.6, 0, 1.6):                                                      # fanlight bars up into the arch
                top = zc + math.sqrt(r * r - y * y) + .05
                box(m, 4.3, 4.34, y - .03, y + .03, 3.3, top, "rk-paint")
    on_x(m, 4.3, 1, -3.6, .9, .6, 2.6, "rk-glass", sheen=True)                             # shop window
    if not lod:
        on_x(m, 4.33, 1, 1.35, 2.25, 1.3, 2.2, "rk-glass-dark", sheen=True)                # door light
    lo, rr = 3.42, r - .12
    t = math.acos((lo - zc) / rr)
    fan = [(rr * math.sin(a), zc + rr * math.cos(a)) for a in (-t + 2 * t * i / 10 for i in range(11))]
    decal(m, [(4.3, y, z) for y, z in fan], (1, 0, 0), "rk-glass", sheen=True)
    for y in (-2.5, 2.5):
        on_x(m, -4.3, -1, y - .3, y + .3, 2.2, 2.5, "rk-black")                           # vents


def concrete_pier(m, lod):
    m.rectangular(0, 0, [(0, 1.6, 1.2), (5.1, 1.4, 1.05)], "rk-concrete", .15 if not lod else 0)
    m.rectangular(0, 0, [(5.0, 1.7, 1.3), (5.4, 4.4, 1.5), (5.9, 4.4, 1.5)], "rk-concrete", .05 if not lod else 0)
    for x in (-1.5, 1.5):
        box(m, x - .3, x + .3, -.3, .3, 5.88, 6.02, "rk-pad")                              # bearings
    deck = [(-2.0, 6.0), (2.0, 6.0), (2.6, 7.25), (4.2, 7.35), (4.2, 8.6), (3.95, 8.6), (3.95, 7.6), (-3.95, 7.6), (-3.95, 8.6),
            (-4.2, 8.6), (-4.2, 7.35), (-2.6, 7.25)]
    ext(m, deck, "y", -12.5, 12.5, lambda i, b: "rk-concrete-in" if i in (0, 1, 11) else "rk-deck" if i == 6 else "rk-concrete",
        cap="rk-concrete")
    if lod:
        return
    m.beam((.82, .3, .1), (.72, .3, 5.0), .06, "rk-galv-dark", 6)                         # drain pipe down the pier
    for s in (-1, 1):
        on_x(m, s * 4.2, s, -12.4, 12.4, 7.38, 7.48, "rk-concrete-dark")                  # drip groove
        on_x(m, s * 4.2, s, -12.4, 12.4, 7.5, 8.5, "rk-grime", (1, SOME))
    for s in (-1, 1):   # stains down the pier from the crosshead, on its sloping faces
        fx = lambda z: s * (.8 - .1 * z / 5.1)
        decal(m, [(fx(4.9), -.4, 4.9), (fx(4.9), -.05, 4.9), (fx(2.8), -.15, 2.8), (fx(3.4), -.35, 3.4)], (s * 5.1, 0, .1), "rk-grime",
              (1, SOME))


def girder(m, lod):
    xg = 4.3

    def isec(x, z0, d, fb, ft, web=.03, tf=.05):
        return [(x - fb / 2, z0), (x + fb / 2, z0), (x + fb / 2, z0 + tf), (x + web / 2, z0 + tf), (x + web / 2, z0 + d - tf),
                (x + ft / 2, z0 + d - tf), (x + ft / 2, z0 + d), (x - ft / 2, z0 + d), (x - ft / 2, z0 + d - tf), (x - web / 2, z0 + d - tf),
                (x - web / 2, z0 + tf), (x - fb / 2, z0 + tf)]
    with paint(m, 1):
        for s in (-1, 1):
            ext(m, isec(s * xg, .12, 1.8, .6, .5), "y", -7.5, 7.5, "rk-paint")
            if not lod:
                for k in range(11):                                                   # web stiffeners, both faces
                    y = -7.25 + 1.45 * k
                    for f in (-1, 1):
                        xa, xb = sorted((s * xg + f * .014, s * xg + f * .16))
                        box(m, xa, xb, y - .008, y + .008, .17, 1.87, "rk-paint")
        if not lod:
            for k in range(10):
                y = -6.75 + 1.5 * k
                box(m, -xg + .01, xg - .01, y - .12, y + .12, .2, .65, "rk-paint")        # cross girders
    box(m, -xg, xg, -7.45, 7.45, .65 if not lod else .3, .7, "rk-deck")                  # deck plate, its edges in the webs
    for s in (-1, 1):
        for y in (-7.2, 7.2):
            box(m, s * xg - .28, s * xg + .28, y - .2, y + .2, 0, .125, "rk-galv-dark")  # bearings
        if not lod:
            xf = s * (xg + .015)
            for k, y in enumerate((-5.5, -.8, 3.6)):
                decal(m, [(xf, y, 1.85), (xf, y + .4, 1.85), (xf, y + .3, .9 + .2 * k), (xf, y + .1, .6)], (s, 0, 0), "rk-rust",
                      (1, SOME if k < 2 else MORE))


def cutting_wall(m, lod):
    face = [(-.45, 0), (.45, 0), (.45, 4.0), (-.38, 4.0), (-.38, 3.85), (-.3, 3.85)]
    ext(m, face, "y", -5, 5, lambda i, b: {0: "rk-blue-in", 2: "rk-stone", 3: "rk-stone", 4: "rk-stone-in"}.get(i, "rk-stock"),
        cap="rk-stock")
    n = Vector((-3.85, 0, .15)).normalized()

    def at(y, z):
        return (-.45 + .15 * z / 3.85, y, z)
    for y in (-2.5, 2.5):                                                               # piers
        sec = [(-.7, 0), (-.45, 0), (at(0, 3.6)[0], 3.6), (-.56, 3.6)]
        ext(m, sec, "y", y - .3, y + .3, "rk-stock")
        if not lod:
            ext(m, [(-.74, 3.6), (at(0, 3.6)[0] - .01, 3.6), (at(0, 3.6)[0] - .01, 3.66), (-.6, 3.72)], "y", y - .33, y + .33, "rk-stone")
    for y0, y1 in ((-4.95, -2.8), (-2.2, 2.2), (2.8, 4.95)):
        decal(m, [at(y0, 0), at(y1, 0), at(y1, .45), at(y0, .45)], n, "rk-blue")          # engineering-brick plinth
        if lod:
            continue
        for y in [y0 + .5 + 1.2 * j for j in range(int((y1 - y0 - .4) / 1.2) + 1) if y0 + .5 + 1.2 * j < y1 - .2]:
            decal(m, [at(y - .04, .6), at(y + .04, .6), at(y + .04, .68), at(y - .04, .68)], n, "rk-black")   # weep holes
    if lod:
        return
    for k, (y0, y1) in enumerate(((-4.6, -3.5), (-1.6, -.2), (.9, 2.0), (3.3, 4.4))):     # run-off stains from the coping
        decal(m, [at(y0, 3.82), at(y1, 3.82), at(y1 - .2, 2.4 + .3 * k), at(y0 + .3, 1.6 + .4 * k)], n, "rk-soot",
              (1, SOME if k % 2 else MORE))
    for y0, y1 in ((-4.9, -3.2), (-1.0, .8), (3.0, 4.9)):
        decal(m, [at(y0, .75), at(y1, .75), at(y1 - .2, 1.1), at((y0 + y1) / 2, 1.45), at(y0 + .2, 1.0)], n, "rk-moss", (2, MORE))


def footbridge_span(m, lod):
    box(m, -6, 6, -1.25, 1.25, 0, .3, "rk-concrete-dark")                               # deck
    with paint(m, 1):
        for y in (-1.2, 1.2):
            box(m, -6, 6, y - .075, y + .075, .3, .45, "rk-paint")                       # bottom chord on the deck
            box(m, -6, 6, y - .06, y + .06, 1.65, 1.78, "rk-paint")                      # top chord
            for x in (-5.9, 5.9):
                box(m, x - .08, x + .08, y - .06, y + .06, .44, 1.66, "rk-paint")         # end posts
            bays = 10
            for k in range(bays):
                x0, x1 = -5.84 + 11.68 * k / bays, -5.84 + 11.68 * (k + 1) / bays
                m.beam((x0, y, .44), (x1, y, 1.66), .035, "rk-paint", 4)
                if not lod:
                    m.beam((x1, y, .44), (x0, y, 1.66), .03, "rk-paint", 4)                  # lattice: the crossing diagonals
            if not lod:
                box(m, -5.9, 5.9, y - .04, y + .04, 1.0, 1.06, "rk-paint")               # mid rail


STAIR_Y0 = -8.1


def footbridge_stair(m, lod):
    """Two flights of 20 risers (150 x 300) with a half landing; LOD0 a tread block per step on the flights' sloped slab (one sawtooth
    cap would triangulate across its collinear step corners)."""
    y0, land, top = STAIR_Y0, -.6, 5.1
    if lod:
        upper = [(y0, 0), (y0 + 5.7, 3.0), (land, 3.0), (top, 6.0), (-y0, 6.0)]
    else:
        upper = [(y0, 0), (y0 + 5.7, 2.85), (y0 + 5.7, 3.0), (land, 3.0), (top, 5.85), (top, 6.0), (-y0, 6.0)]
        for fy, fz in ((y0, 0), (land, 3.0)):
            for k in range(19):
                tread = fz + .15 * (k + 1)
                box(m, -.89, .89, fy + .3 * k, fy + .3 * (k + 1), tread - .3 if tread > .4 else .01 * (k + 1), tread, "rk-concrete")
    lower = [(-y0, 5.7), (5.4, 5.7), (-.6, 2.7), (-2.1, 2.7), (-7.5, 0)]
    ext(m, upper + lower, "x", -.9, .9, lambda i, b: "rk-concrete-in" if i >= len(upper) - 1 else "rk-concrete", cap="rk-concrete-dark")
    rail = [(y0 - .05, 1.1), (y0 + 5.7, 4.1), (land, 4.1), (top, 7.1)]
    soffit = [(-2.1, 2.65), (-.6, 2.65)]   # the panels hang 50 mm below the soffit, so they share no vertex with the stair
    with paint(m, 1):
        # balustrade panels: the -X side the whole way; the +X side stops at the top landing, which opens on +X for the span
        ext(m, [(y0 - .05, 0), (-7.4, 0)] + soffit + [(5.4, 5.65), (-y0, 5.65), (-y0, 7.1)] + rail[::-1], "x", -.95, -.9, "rk-paint")
        ext(m, [(y0 - .05, 0), (-7.4, 0)] + soffit + [(top, 5.5), (top, 7.1)] + rail[-2::-1], "x", .9, .95, "rk-paint")
        box(m, -.93, .93, -y0, -y0 + .05, 5.65, 7.1, "rk-paint")                          # landing end panel
        for x in (-.75, .75):
            for y, z in ((-1.5, 2.75), (5.6, 5.75), (7.9, 5.75)):
                box(m, x - .1, x + .1, y - .1, y + .1, 0, z, "rk-paint")                  # columns


def platform_edge(m, lod):
    sec = [(-.75, 0), (.75, 0), (.75, .12), (-.15, .12), (-.72, .12), (-.75, .09)]
    ext(m, sec, "y", -5, 5, lambda i, b: {0: "rk-concrete-in", 2: "rk-paving", 3: "rk-coping", 4: "rk-coping"}.get(i, "rk-coping"),
        cap="rk-coping")
    box(m, -.15, .25, -4.998, 4.998, .115, .125, "rk-tactile")                                  # blister strip
    on_z(m, .12, -.45, -.35, -4.99, 4.99, "rk-yellow")                                  # yellow line
    for k in range(1, 11):
        y = -5 + 10 * k / 11
        for x0, x1 in ((-.72, -.45), (-.35, -.17)):                                    # coping joints, either side of the line
            on_z(m, .12, x0, x1, y - .004, y + .004, "rk-concrete-dark")
    for k in range(1, 25):
        y = -5 + .4 * k
        on_z(m, .125, -.15, .25, y - .004, y + .004, "rk-tactile-2")


def canopy_victorian(m, lod):
    with paint(m, 1):
        m.lathe(0, 0, [(0, .17), (.12, .17), (.2, .12), (.3, .09), (3.05, .075), (3.15, .1), (3.3, .14)] if not lod else
                [(0, .17), (.2, .12), (3.1, .08), (3.3, .14)], "rk-paint", 10 if not lod else 6)
        box(m, -.16, .16, -.16, .16, 3.29, 3.4, "rk-paint")                               # abacus
        box(m, -3.5, 3.5, -.06, .06, 3.4, 3.75, "rk-paint")                              # cross girder
        box(m, -.05, .05, -3, 3, 3.41, 3.7, "rk-paint")                                   # longitudinal tie
        for s in (-1, 1):
            box(m, *sorted((s * 3.4, s * 3.55)), -3, 3, 3.55, 3.72, "rk-paint")          # eaves beams
        box(m, -.06, .06, -3, 3, 4.3, 4.57, "rk-paint")                                   # ridge beam
        box(m, -.05, .05, -.05, .05, 3.74, 4.31, "rk-paint")                              # king post
        if not lod:
            arc = [(1.0 - .92 * math.sin(t), 2.5 + .9 * math.cos(t)) for t in (math.pi / 2 * i / 6 for i in range(7))]
            plate = arc[::-1] + [(1.0, 3.42), (.07, 3.42)]
            for s in (-1, 1):
                ext(m, [(s * u, z) for u, z in plate], "y", -.015, .015, "rk-paint")      # spandrel brackets
                ext(m, [(s * u, z) for u, z in plate], "x", -.015, .015, "rk-paint")
    roof = [(-3.6, 3.72), (-1.2, 4.27), (0, 4.55), (1.2, 4.27), (3.6, 3.72), (3.6, 3.78), (1.2, 4.33), (0, 4.61), (-1.2, 4.33), (-3.6, 3.78)]
    ext(m, roof, "y", -3, 3, lambda i, b: "rk-slate-in" if i < 4 else "rk-slate", cap="rk-slate")
    zu = lambda x: 4.61 - .28 / 1.2 * abs(x)
    for s in (-1, 1):   # glazed strip each side of the ridge
        a, b = s * .15, s * 1.05
        decal(m, [(a, -2.95, zu(a)), (b, -2.95, zu(b)), (b, 2.95, zu(b)), (a, 2.95, zu(a))], (s * .28, 0, 1.2), "rk-glass", sheen=True)
    with paint(m, 2):
        for s in (-1, 1):
            if lod:
                xa, xb = sorted((s * 3.6, s * 3.625))
                box(m, xa, xb, -3, 3, 3.08, 3.8, "rk-paint")
                continue
            val = []
            for k in range(40):
                y = -3 + .15 * k
                val += [(y, 3.15), (y + .075, 3.0)]
            val += [(3, 3.15), (3, 3.8), (-3, 3.8)]
            ext(m, val, "x", *sorted((s * 3.6, s * 3.625)), "rk-paint")                  # dagger valance


def canopy_modern(m, lod):
    with paint(m, 1):
        box(m, -.2, .2, -.2, .2, 0, .02, "rk-paint")
        box(m, -.1, .1, -.1, .1, .015, 3.75, "rk-paint")                                  # column
        ext(m, [(-3.2, 3.5), (1.2, 3.8), (1.2, 4.0), (-3.2, 3.75)], "y", -.08, .08, "rk-paint")   # tapered roof beam
        box(m, -3.35, -3.2, -3, 3, 3.38, 3.82, "rk-paint")                                # fascia
    deck = [(-3.2, 3.75), (1.25, 4.0), (1.25, 4.06), (-3.2, 3.81)]
    ext(m, deck, "y", -3, 3, lambda i, b: "rk-roof-in" if i == 0 else "rk-roof")
    if lod:
        return
    zt = lambda x: 3.81 + .25 * (x + 3.2) / 4.45
    decal(m, [(-2.4, -2.9, zt(-2.4)), (.4, -2.9, zt(.4)), (.4, 2.9, zt(.4)), (-2.4, 2.9, zt(-2.4))], (-.25, 0, 4.45), "rk-glass",
          sheen=True)   # rooflight


def shelter(m, lod):
    with paint(m, 1):
        for x in (-.66, .66):
            for y in (-1.46, 1.46):
                box(m, x - .04, x + .04, y - .04, y + .04, 0, 2.42, "rk-paint")
        box(m, .63, .69, -1.46, 1.46, 2.3, 2.4, "rk-paint")
        box(m, .63, .69, -1.46, 1.46, .1, .15, "rk-paint")
        for y in (-1.46, 1.46):
            box(m, -.66, .66, y - .03, y + .03, 2.31, 2.39, "rk-paint")
    box(m, -.8, .8, -1.6, 1.6, 2.4, 2.5, "rk-roof")
    box(m, .655, .667, -1.42, 1.42, .14, 2.31, "rk-glass", sheen=True)                      # back glass
    for y in (-1.46, 1.46):
        box(m, -.62, .62, y - .006, y + .006, .14, 2.31, "rk-glass", sheen=True)            # end glass
    if lod:
        return
    box(m, .25, .66, -1.2, 1.2, .5, .56, "rk-galv")                                       # perch seat
    for y in (-1.0, 1.0):
        box(m, .4, .66, y - .02, y + .02, .3, .5, "rk-galv")


def platform_lamp(m, lod):
    with paint(m, 1):
        m.lathe(0, 0, [(0, .1), (.5, .1), (.56, .07), (4.6, .05), (4.7, .05)], "rk-paint", 8 if not lod else 6)
        m.beam((0, 0, 4.62), (-.55, 0, 4.62), .035, "rk-paint", 6 if not lod else 4)
        box(m, -.95, -.5, -.14, .14, 4.55, 4.68, "rk-paint")                                # luminaire
    decal(m, [(-.92, -.11, 4.55), (-.53, -.11, 4.55), (-.53, .11, 4.55), (-.92, .11, 4.55)], (0, 0, -1), "rk-lit-white", sheen=True)


def platform_bench(m, lod):
    with paint(m, 1):
        for y in (-.75, .75):
            box(m, -.25, .2, y - .03, y + .03, 0, .03, "rk-paint")                         # feet
            m.beam((-.2, y, .02), (-.18, y, .43), .025, "rk-paint", 4)
            m.beam((.15, y, .02), (.13, y, .43), .025, "rk-paint", 4)
            m.beam((.15, y, .42), (.22, y, .85), .025, "rk-paint", 4)
        ext(m, [(-.25, .42), (.18, .44), (.18, .47), (-.25, .45)], "y", -.9, .9, "rk-paint")    # seat
        ext(m, [(.16, .5), (.2, .5), (.27, .86), (.23, .86)], "y", -.9, .9, "rk-paint")         # back
    if lod:
        return
    zs = lambda x: .45 + .02 * (x + .25) / .43
    for y in (-.6, -.3, 0, .3, .6):                                                       # perforation rows (dark bands)
        decal(m, [(-.22, y - .08, zs(-.22)), (.15, y - .08, zs(.15)), (.15, y + .08, zs(.15)), (-.22, y + .08, zs(-.22))],
              (-.02, 0, .43), "rk-plastic")


def sign_blank(m, lod):
    with paint(m, 1):
        for y in (-1.72, 1.72):
            box(m, -.05, .05, y - .05, y + .05, 0, 2.85, "rk-paint")
        box(m, -.03, .03, -1.8, 1.8, 2.2, 2.8, "rk-paint")                                 # board
    for s in (-1, 1):
        on_x(m, s * .03, s, -1.65, 1.65, 2.27, 2.73, "rk-panel")                            # blank name panel


def help_point(m, lod):
    with paint(m, 1):
        ext(m, [(-.125, 0), (.125, 0), (.125, 1.6), (-.125, 1.7)], "y", -.175, .175, "rk-paint")
    on_x(m, -.125, -1, -.14, .14, .9, 1.55, "rk-black")
    if lod:
        return
    on_x(m, -.125, -1, -.11, .11, 1.3, 1.5, "rk-panel", lift=2)                             # blank information panel
    for k in range(4):
        on_x(m, -.125, -1, -.08, .08, .98 + .03 * k, .99 + .03 * k, "rk-plastic", lift=2)    # speaker slots
    for z, c in ((1.2, "rk-yellow"), (1.2, "rk-red")):
        y = -.05 if c == "rk-yellow" else .05
        m.beam((-.125 + .01, y, z), (-.16, y, z), .03, c, 8)


def ticket_gates(m, lod):
    xs = (-1.425, -.475, .475, 1.425)
    for i, x in enumerate(xs):
        m.rectangular(x, 0, [(0, .35, 1.5), (.95, .35, 1.5), (1.0, .32, 1.47)], "rk-gate", .05)
        on_z(m, 1.0, x - .12, x + .12, -.7, -.35, "rk-plastic")                            # reader
        on_z(m, 1.0, x - .12, x + .12, .35, .7, "rk-plastic")
        if not lod:
            on_z(m, 1.0, x - .06, x + .06, -.6, -.45, "rk-yellow", lift=2)
            for y, s in ((-.75, -1), (.75, 1)):
                on_y(m, y, s, x - .06, x + .06, .78, .9, "rk-lit-green" if s < 0 else "rk-lit-red")
        for side in (-1, 1):                                                               # paddles into the aisles
            if (i == 0 and side < 0) or (i == len(xs) - 1 and side > 0):
                continue
            xa, xb = sorted((x + side * .17, x + side * .47))
            box(m, xa, xb, -.008, .008, .35, .95, "rk-glass-dark", sheen=True)


# ---- build ----------------------------------------------------------------------------------------------------------------------

GROUND, SMALL, MEDIUM, FENCE, STRUCT = (300, 100), (400, 150), (2500, 800), (1350, 375), (4500, 1500)
KIT = [   # id, builder, LOD1, (LOD0 budget, LOD1 budget)
    ("rail-sleeper-concrete", sleeper_concrete, True, GROUND),
    ("rail-sleeper-timber", sleeper_timber, True, GROUND),
    ("rail-conductor-rail-insulator", insulator, False, GROUND),
    ("rail-buffer-stop", facing_front(buffer_stop), True, MEDIUM),
    ("rail-cable-trough-2m", cable_trough, False, GROUND),
    ("rail-location-case", location_case, True, SMALL),
    ("rail-reb", reb, True, MEDIUM),
    ("rail-signal-led-3", facing_front(signal_led), True, MEDIUM),
    ("rail-signal-ground", facing_front(signal_ground), True, SMALL),
    ("rail-signal-gantry-2track", facing_front(gantry), True, MEDIUM),
    ("rail-mileage-post", mileage_post, True, SMALL),
    ("rail-ole-mast", ole_mast, True, MEDIUM),
    ("rail-ole-portal-2", lambda m, lod: portal(m, (-1.7, 1.7), 4.6, lod), True, MEDIUM),
    ("rail-ole-portal-4", lambda m, lod: portal(m, (-5.1, -1.7, 1.7, 5.1), 8.0, lod), True, MEDIUM),
    ("rail-ole-headspan", headspan, True, MEDIUM),
    ("rail-fence-palisade-3m", palisade, True, FENCE),
    ("rail-fence-mesh-3m", mesh_fence, True, FENCE),
    ("rail-fence-post-concrete", fence_post_concrete, True, SMALL),
    ("rail-viaduct-bay-brick", lambda m, lod: viaduct(m, lod), True, STRUCT),
    ("rail-viaduct-bay-brick-infill", lambda m, lod: viaduct(m, lod, infill=True), True, STRUCT),
    ("rail-viaduct-pier-concrete", concrete_pier, True, STRUCT),
    ("rail-girder-span-15m", girder, True, STRUCT),
    ("rail-cutting-wall-10m", cutting_wall, True, STRUCT),
    ("rail-footbridge-span", footbridge_span, True, MEDIUM),
    ("rail-footbridge-stair", footbridge_stair, True, MEDIUM),
    ("rail-platform-edge-10m", platform_edge, False, GROUND),
    ("rail-platform-canopy-bay", canopy_victorian, True, MEDIUM),
    ("rail-platform-canopy-modern", canopy_modern, True, MEDIUM),
    ("rail-platform-shelter", shelter, True, MEDIUM),
    ("rail-platform-lamp", platform_lamp, True, MEDIUM),
    ("rail-platform-bench", platform_bench, True, MEDIUM),
    ("rail-platform-sign-blank", sign_blank, False, SMALL),
    ("rail-help-point", help_point, True, SMALL),
    ("rail-ticket-gate-line", ticket_gates, True, MEDIUM),
]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    OUT.mkdir(parents=True, exist_ok=True)
    rs.OUT = OUT
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    for name, build, lod1, budgets in KIT:
        if only and name not in only:
            continue
        tris = []
        for lod in ((0, 1) if lod1 else (0,)):
            m = rs.Mesh()
            build(m, lod)
            tris.append(rs.export(m, name + ("-lod1" if lod else ""), budgets[lod]))
        print(f"@@TRIS {name:32} LOD0 {tris[0]:5}" + (f"  LOD1 {tris[1]:5}" if lod1 else ""))
        assert len(tris) == 1 or tris[1] < tris[0], (name, tris)


if __name__ == "__main__":
    main()
