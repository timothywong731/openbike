"""The Mall's lamp standard: the art bible's reference asset (docs/art/art-bible.md, built to every section).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/mall_lamp.py
(or: python tools/assets/build_assets.py mall_lamp, which also QA's it and renders its review sheet)

Writes game/assets/models/urban/mall-crown-lamp.glb (LOD0) and mall-crown-lamp-lod1.glb (from 217 m; the name is the asset's id,
kept from when it carried the concept's crown). Original geometry after the concept "Buckingham Palace.png": a tall faceted
standard (cast bronze, painted black: Historic England 1239084), since wave G on the real standards' base (the listing and the
look-only Commons photographs): a square pedestal with hollowed corners on a plinth block, a cornice, a bulb of four dolphins at its
corners, a broad dish and a fluted stem; a capital, two bracketed lanterns hanging either side of the stem along the kerb. On top, since M12 (owner, 2026-12-07), the real finial of Aston Webb's 1911 standards in
place of the concept's urn and gilded crown: Historic England 1239084 gives "a nef over a cypher"; Commons photographs (look-only,
content/urban/SOURCES.md) give its form and size: a round medallion between the lanterns' tops (left blank here: no cypher, the
project's marks rule), a knop, and a small carrack painted black like the standard, its keel along the kerb in the arm's plane
as on the real standards (wave G, by realism: Historic England 1239084, Geograph 2823544): a deep hull with fore and stern castles, a mainmast with a fighting top and a spire,
bellied square sails on the fore and main, a lateen mizzen, a bowsprit and a stern lantern, 0.55 m long and 0.63 m from keel to
spire against the lanterns' 0.52 m glass.

Conventions (art bible): metres; Blender +Z up; origin at the centre of the pedestal's foot; the front (+Y, glTF -Z) faces the road and
the lanterns run along X, along the kerb, as on the real standards: the medallion's face and the nef's broadside to the carriageway,
edge-on and bow-on to a rider riding along it (the concept drew the head turned across the kerb; 0.12-0.17 built it so). One mesh, two materials: London Iron (fully
rough, no metal: black paint; the game sets its specular to 0.2, which glTF does not carry, or the golden sun's reflection turns it
brown) and Lamp Glass (faintly emissive: the concept's lanterns glow; KitMesh's sheen material, so the glass faces' index 1), flat
shaded. Vertex colour `Finish` (linear): the bible's albedo swatches x occlusion (contact from the kit's KitMesh, cavity by part),
alpha 1 (rigid). Budgets: medium prop, LOD0 <= 2500 triangles, LOD1 <= 40 % of it and <= 800.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urban  # noqa: E402  (KitMesh, the kit's materials and its GLB check)

OUT = urban.OUT
NAME = "mall-crown-lamp"
HEIGHT = 7.10   # to the ship's spire
BUDGET = {0: 2500, 1: 800}
SWATCHES = {   # art bible section 2 albedo, checked in game (its section 2 note): cast iron and the lantern glass
    "mall-iron": "1c1b20", "mall-glass": "d6c9a2",
}
LIT = True   # the lantern glass is KitMesh's sheen material: warm and faintly emissive (the concept's lanterns glow at golden hour; art
#              bible section 3)
GLOW = ("ffd9a0", .45)   # its emission colour and strength
IRON_SPECULAR = .2   # AssetLibrary.Specular sets the same in game (glTF has no specular level without an extension Godot reads)
CAVITY = .88   # under overhangs: lantern bottoms, the capital's underside, the ship's bilge
urban.COLORS.update({k: urban.COLORS.get(k) or tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4))
                     for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})
urban.COLORS["mall-glow"] = tuple(urban.linear(int(GLOW[0][i:i + 2], 16) / 255) for i in (0, 2, 4))
IRON, IRON_IN, GLASS = "mall-iron", "mall-iron-cavity", "mall-glass"
# The carrack's plan outlines (x along the keel, bow at -x, as fractions of the ring's length and beam), anticlockwise from above: a
# round bow and a flat transom; the far LOD's five points keep the same outline.
HULL = [(-.5, 0), (-.38, -.32), (-.15, -.5), (.25, -.5), (.5, -.35), (.5, .35), (.25, .5), (-.15, .5), (-.38, .32)]
HULL_FAR = [(-.5, 0), (-.1, -.5), (.5, -.35), (.5, .35), (-.1, .5)]


def grow(sides):
    """Fewer sides than LOD0's eight keep the same apothem (the outline seen across a flat) by growing the circumradius."""
    return math.cos(math.pi / 8) / math.cos(math.pi / sides)


def polyline(m, points, r, colour):
    """Square-section beams along points. Each runs on past its joint by its radius, so neighbouring end rings never share
    vertices: welded (as the QA and the importer do), a shared pair would cross two caps' windings and z-fight."""
    for i, (p, q) in enumerate(zip(points, points[1:])):
        p, q = Vector(p), Vector(q)
        end = q + (q - p).normalized() * r if i < len(points) - 2 else q
        m.beam(tuple(p), tuple(end), r, colour, 4)


def lantern(m, x):
    """A hanging lantern centred on (x, 0), as the concept's: a pointed drop, a bottom cone, glass bulging out to two thirds of its
    height, a dark domed cap overhanging it, a hanger; glazing bars on the glass's corners stand just proud of it."""
    m.lathe(x, 0, [(5.02, .018), (5.12, .05), (5.28, .19)], IRON_IN, 8)
    m.lathe(x, 0, [(5.27, .205), (5.31, .215)], IRON, 8)
    glass = [(5.30, .19), (5.66, .262), (5.90, .25)]
    m.lathe(x, 0, glass, GLASS, 8, sheen=LIT)
    m.lathe(x, 0, [(5.89, .27), (5.93, .30), (5.97, .29), (6.04, .20), (6.08, .13)], IRON, 8)   # the cap's broad brim
    m.lathe(x, 0, [(6.07, .09), (6.10, .085), (6.14, .045)], IRON, 8)                           # and its top tier
    m.lathe(x, 0, [(6.13, .032), (6.21, .032)], IRON, 4)
    for i in range(8):
        c, s = math.cos(i * math.tau / 8), math.sin(i * math.tau / 8)
        polyline(m, [(x + c * (r + .005), s * (r + .005), z) for z, r in glass], .013, IRON)


def rings(m, plan, levels, colour, under=None):
    """A solid lofted through horizontal rings: plan (x, y fractions, anticlockwise from above) scaled at each level (z, x0, length,
    beam); the bottom cap in under (a cavity colour). Rings scale unevenly, so each side quad goes in as two triangles (flat: every
    face planar)."""
    n = len(plan)
    verts = [(x0 + u * length, v * beam, z) for z, x0, length, beam in levels for u, v in plan]
    sides = [f for k in range(0, n * (len(levels) - 1), n) for i in range(n)
             for f in ((k + i, k + (i + 1) % n, k + n + (i + 1) % n), (k + i, k + n + (i + 1) % n, k + n + i))]
    m.add(verts, [tuple(reversed(range(n)))] + sides + [tuple(range(len(verts) - n, len(verts)))],
          [under or colour] + [colour] * (len(sides) + 1))


def prism_y(m, points, y0, y1, colour):
    """A thin solid between y0 and y1 of an outline in the x-z plane (a sail: seen edge-on along x, face-on along y)."""
    area = sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1]))
    if area > 0:   # KitMesh.profile wants each ring anticlockwise seen from where it stacks to (+y): clockwise in x-z
        points = points[::-1]
    m.profile([[(x, y, z) for x, z in points] for y in (y0, y1)], colour)


def sail(m, x, z0, z1, half, belly, colour=IRON):
    """A square sail on its yard, bellied toward the bow (-x) and hung just forward of the mast at x: seen broadside, a full crescent
    (1.2 cm thick at the yard and the foot, its back bellied a little over half as far as its front); its yard a spar 2 cm wider
    each side."""
    def arc(depth, back):
        return [(x - .015 + back - depth * math.sin(math.pi * t / 4), z1 - (z1 - z0) * t / 4) for t in range(5)]
    prism_y(m, arc(belly, 0) + arc(.55 * belly, .012)[::-1], -half, half, colour)
    m.beam((x - .015, -half - .02, z1 + .004), (x - .015, half + .02, z1 + .004), .007, colour, 4)


def ship(m):
    """The 1911 finial's carrack, 0.55 m from bowsprit to lateen yard, keel at 6.47 in the knop, spire at HEIGHT (near LOD): the hull
    in four rings, the castles, three masts with the main's top and spire, the fore and main courses, the lateen mizzen."""
    rings(m, HULL, [(6.47, 0, .12, .03), (6.52, 0, .30, .09), (6.58, 0, .42, .14), (6.65, 0, .48, .16)], IRON, IRON_IN)   # V keel
    # The castles rise above the waist and flare out over the hull's ends (a carrack's sheer, as the photographs' hull rises to both).
    rings(m, [(-.5, 0), (-.25, -.5), (.5, -.5), (.5, .5), (-.25, .5)], [(6.62, -.18, .12, .12), (6.75, -.195, .15, .16)], IRON)  # forecastle
    rings(m, [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], [(6.62, .175, .15, .13), (6.78, .18, .16, .155)], IRON)   # sterncastle
    rings(m, [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], [(6.775, .22, .09, .14), (6.83, .22, .09, .14)], IRON)    # the poop, over the transom
    m.beam((-.02, 0, 6.58), (-.02, 0, 6.96), .011, IRON, 4)                                    # mainmast
    m.lathe(-.02, 0, [(6.93, .018), (6.95, .038), (6.975, .036)], IRON, 6)                     # its fighting top
    m.lathe(-.02, 0, [(6.97, .014), (HEIGHT, .003)], IRON, 4)                                  # and spire
    m.beam((-.18, 0, 6.66), (-.18, 0, 6.88), .009, IRON, 4)                                    # foremast
    m.beam((.16, 0, 6.70), (.16, 0, 6.93), .008, IRON, 4)                                      # mizzen
    m.beam((-.20, 0, 6.68), (-.29, 0, 6.74), .007, IRON, 4)                                    # bowsprit
    sail(m, -.02, 6.68, 6.90, .115, .09)                                                         # main course
    sail(m, -.18, 6.73, 6.86, .085, .06)                                                         # fore course
    m.beam((.07, 0, 6.72), (.26, 0, 6.96), .006, IRON, 4)                                      # the lateen yard, raked aft
    prism_y(m, [(.085, 6.737), (.245, 6.935), (.215, 6.815)], -.004, .004, IRON)                  # and its sail
    m.beam((.24, 0, 6.82), (.24, 0, 6.92), .006, IRON, 4)                                      # the stern lantern's post
    m.lathe(.24, 0, [(6.915, .012), (6.93, .02), (6.96, .02), (6.975, .006)], IRON, 6)


def finial(m, sides=12):
    """The medallion between the lanterns' tops (0.4 m across, deep enough to take the stem and the bracket bar inside it), a raised
    boss for the cypher (left blank), and the knop the ship stands on."""
    m.beam((0, -.075, 6.22), (0, .075, 6.22), .20, IRON, sides)
    m.beam((0, -.09, 6.22), (0, .09, 6.22), .12, IRON, sides)
    m.lathe(0, 0, [(6.40, .04), (6.43, .065), (6.47, .065), (6.48, .05)], IRON, 8 if sides > 6 else 6)


def square(chamfer, notch):
    """A unit square's plan (half-width 1, anticlockwise from above) with its corners cut back by chamfer, each cut hollowed: its middle
    pulled in to notch of the chamfer (0.5: a straight cut). The pedestal's concave-cornered square (Historic England 1239084)."""
    one = [(1, 1 - chamfer), (1 - chamfer * notch, 1 - chamfer * notch), (1 - chamfer, 1)]
    return [(x * c - y * s, x * s + y * c) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)) for x, y in one]


def lobed(n, dip):
    """A round plan of n points bulging toward the four corners (45 degrees): the dolphins' bodies round the base's top."""
    return [(math.cos(a) * r, math.sin(a) * r) for a, r in
            ((i * math.tau / n, 1 - dip * (1 - math.cos(4 * (i * math.tau / n - math.pi / 4))) / 2) for i in range(n))]


def fluted(n, depth):
    """A round plan of n flat-bottomed flutes, depth deep, between n arrises (the stem's fluting)."""
    return [(math.cos(a) * r, math.sin(a) * r) for i in range(n) for a, r in
            ((i * math.tau / n, 1), ((i + .3) * math.tau / n, 1 - depth), ((i + .7) * math.tau / n, 1 - depth))]


def loft(m, plan, levels, colour):
    """A plan scaled about the axis to each (z, half-width): every side face a planar trapezium."""
    m.profile([[(r * u, r * v, z) for u, v in plan] for z, r in levels], colour)


def near(m):
    """LOD0: octagonal sections above the stem (art bible: 8 sides below 0.25 m across); the pedestal and stem as the real standards'
    (Historic England 1239084 and the look-only Commons photographs, content/urban/SOURCES.md), its facets 0.1-0.3 m."""
    # The pedestal: a square plinth block, the body's square with hollowed corners flaring out to its foot, its cornice; on it, the
    # dolphins: a bulb swelling to the four corners, a head at each corner's foot nosing down onto the cornice.
    loft(m, square(.24, .5), [(0, .37), (.24, .37)], IRON_IN)
    loft(m, square(.30, .68), [(.23, .345), (.29, .345), (.34, .31), (.44, .28), (1.22, .265), (1.28, .28), (1.30, .315), (1.38, .315),
                               (1.40, .27)], IRON)
    loft(m, lobed(16, .26), [(1.39, .22), (1.46, .29), (1.58, .33), (1.72, .30), (1.86, .22), (1.92, .17)], IRON)
    for k in range(4):
        c, s = math.cos(math.pi / 4 + k * math.tau / 4), math.sin(math.pi / 4 + k * math.tau / 4)
        m.beam((.27 * c, .27 * s, 1.56), (.36 * c, .36 * s, 1.43), .045, IRON, 4, tip=.022)
    # The column: a broad dish over the dolphins, two rings, the fluted stem tapering to the capital.
    m.lathe(0, 0, [(1.91, .19), (1.95, .27), (1.99, .27), (2.03, .17), (2.08, .17), (2.10, .19), (2.15, .19), (2.17, .16)], IRON, 8)
    loft(m, fluted(8, .07), [(2.16, .158), (4.92, .11)], IRON)
    m.lathe(0, 0, [(4.91, .10), (5.05, .17)], IRON_IN, 8)
    m.lathe(0, 0, [(5.04, .18), (5.12, .18), (5.16, .12)], IRON, 8)
    m.lathe(0, 0, [(5.15, .072), (6.24, .072)], IRON, 8)   # the stem between the lanterns, up to the knop
    # One bracket bar through the stem to both lanterns' hangers (two arms from the stem's centre would share their start caps), each
    # side braced from below.
    m.beam((-.38, 0, 6.21), (.38, 0, 6.21), .036, IRON, 4)
    for side in (-1, 1):
        x = side * .38
        m.lathe(x, 0, [(6.17, .045), (6.25, .045)], IRON, 4)   # the arm's end boss the hanger hangs from
        polyline(m, [(side * .05, 0, 5.72), (side * .17, 0, 5.92), (side * .27, 0, 6.08), (side * .31, 0, 6.20)], .022, IRON)
        lantern(m, x)
    finial(m)
    ship(m)


def far(m):
    """LOD1 (from 217 m, the switch of its 250 m tile batch: art bible 5): the same outline as merged hexagonal profiles, a colour per
    band; the pedestal's square with straight cut corners, the dolphins' bulb in eight points, the stem unfluted; no braces; the ship as
    its hull, mainmast and spire, main course and lateen sail."""
    sides, g = 6, grow(6)

    def profile(x, levels, colours):
        bands = [c for c in colours for _ in range(sides)]
        m.lathe(x, 0, [(z, r * g) for z, r in levels], [colours[0]] + bands + [colours[-1]], sides)

    loft(m, square(.30, .5), [(0, .37), (.29, .36), (.44, .28), (1.22, .265), (1.30, .315), (1.38, .315), (1.40, .27)], IRON)
    loft(m, lobed(8, .26), [(1.39, .22), (1.58, .33), (1.92, .17)], IRON)   # the dolphins as the bulb's corners
    profile(0, [(1.91, .19), (1.95, .27), (1.99, .27), (2.03, .17), (2.16, .158), (4.92, .11)], [IRON] * 5)
    profile(0, [(4.91, .10), (5.05, .17), (5.12, .18), (5.16, .12)], [IRON_IN, IRON, IRON])
    profile(0, [(5.15, .072), (6.24, .072)], [IRON])
    m.beam((-.38, 0, 6.22), (.38, 0, 6.22), .04, IRON, 4)
    for side in (-1, 1):
        x = side * .38
        profile(x, [(5.02, .02), (5.28, .20)], [IRON_IN])
        m.lathe(x, 0, [(5.27, .20 * g), (5.66, .27 * g), (5.92, .295 * g)], GLASS, sides, sheen=LIT)
        profile(x, [(5.91, .30), (6.06, .16), (6.24, .03)], [IRON, IRON])
    finial(m, 6)
    rings(m, HULL_FAR, [(6.47, 0, .14, .04), (6.56, 0, .40, .13), (6.65, 0, .50, .16)], IRON, IRON_IN)
    rings(m, [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], [(6.62, .18, .16, .14), (6.82, .18, .16, .15)], IRON)   # stern castle
    m.lathe(-.02, 0, [(6.58, .016), (HEIGHT, .004)], IRON, 4)                                   # mainmast and spire
    prism_y(m, [(-.023, 6.90), (-.125, 6.79), (-.023, 6.68)], -.12, .12, IRON)                   # the main course, a full wedge
    prism_y(m, [(.085, 6.737), (.255, 6.945), (.215, 6.815)], -.006, .006, IRON)


def glass_material():
    material = urban.make_material("Lamp Glass", .33, 0)
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*urban.COLORS["mall-glow"], 1)
    bsdf.inputs["Emission Strength"].default_value = GLOW[1]
    return material


def build(lod):
    m = urban.KitMesh()
    (far if lod else near)(m)   # the arm, lanterns and keel along x (the kerb), the medallion facing +y (the road)
    return m.finish(NAME + ("-lod1" if lod else ""), BUDGET[lod])   # London Iron, and the glass as its sheen material


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = iron = urban.make_material("London Iron", 1, 0)
    iron.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = IRON_SPECULAR   # Blender's sheets only
    urban.MATERIALS[True] = glass_material()
    OUT.mkdir(parents=True, exist_ok=True)
    tris = {}
    for lod in (0, 1):
        ob = build(lod)
        bpy.context.scene.collection.objects.link(ob)
        for other in bpy.context.scene.objects:
            other.select_set(other == ob)
        path = OUT / f"{ob.name}.glb"
        bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                                  export_vertex_color="NAME", export_vertex_color_name="Finish")
        bounds = urban.inspect_glb(path, ob)
        assert abs(bounds[1][1] - HEIGHT) < .01, (ob.name, bounds)
        tris[lod] = len(ob.data.loop_triangles)
        ob.location.x = lod * 2.5
    assert tris[1] <= .4 * tris[0], tris


if __name__ == "__main__":
    main()
