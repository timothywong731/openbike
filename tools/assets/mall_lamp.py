"""The Mall's crowned lamp standard: the art bible's reference asset (docs/art/art-bible.md, built to every section).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/mall_lamp.py
(or: python tools/assets/build_assets.py mall_lamp, which also QA's it and renders its review sheet)

Writes game/assets/models/urban/mall-crown-lamp.glb (LOD0) and mall-crown-lamp-lod1.glb (from 217 m). Original geometry after the
concept "Buckingham Palace.png": a tall faceted cast-iron standard on an octagonal pedestal, a capital, two bracketed lanterns hanging
either side of the stem across the kerb, an urn and a gilded crown. (The real Aston Webb standards of 1911, Historic England 1239084,
carry twin bracketed lamps and a fluted stem but a ship over a cypher on top; the concept and the owner's brief crown them.)

Conventions (art bible): metres; Blender +Z up; origin at the centre of the pedestal's foot; the front (+Y, glTF -Z) faces the road and
the lanterns run along Y, across the kerb: side by side to a rider, as in the concept. One mesh, three materials: London Iron (fully
rough, no metal: black paint; the game sets its specular to 0.2, which glTF does not carry, or the golden sun's reflection turns it
brown), the urban kit's London Glazing (the gilt's sheen), and Lamp Glass (faintly emissive: the concept's lanterns glow), flat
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
HEIGHT = 6.80
BUDGET = {0: 2500, 1: 800}
SWATCHES = {   # art bible section 2 albedo, checked in game (its section 2 note): cast iron, gilt and the lantern glass
    "mall-iron": "1c1b20", "mall-gilt": "d9a52a", "mall-glass": "d6c9a2",
}
LIT = 2   # material index of the lantern glass: a third material, warm and faintly emissive (the concept's lanterns glow at golden
#           hour; art bible section 3)
GLOW = ("ffd9a0", .45)   # its emission colour and strength
IRON_SPECULAR = .2   # AssetLibrary.Specular sets the same in game (glTF has no specular level without an extension Godot reads)
CAVITY = .88   # under overhangs: lantern bottoms, the capital's and the urn's undersides, the crown's dome inside its arches
urban.COLORS.update({k: urban.COLORS.get(k) or tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4))
                     for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-cavity": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})
urban.COLORS["mall-glow"] = tuple(urban.linear(int(GLOW[0][i:i + 2], 16) / 255) for i in (0, 2, 4))
IRON, IRON_IN, GILT, GILT_IN, GLASS = "mall-iron", "mall-iron-cavity", "mall-gilt", "mall-gilt-cavity", "mall-glass"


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


def crown(m):
    """The gilded crown sitting in the urn's cup (0.34 m across, 0.34 m tall, as the concept's): a deep band, eight chunky points
    round its rim (tall and short), a solid dome inside four arches, an orb and a cross."""
    m.lathe(0, 0, [(6.44, .14), (6.45, .165), (6.56, .175)], GILT, 8, sheen=True)
    m.lathe(0, 0, [(6.555, .15), (6.62, .125), (6.68, .075), (6.70, .035)], GILT_IN, 8, sheen=True)   # the dome under the arches
    for i in range(8):
        a = (i + .5) * math.tau / 8
        tall = i % 2 == 0
        m.lathe(math.cos(a) * .158, math.sin(a) * .158, [(6.55, .036), (6.61 if tall else 6.59, .028), (6.65 if tall else 6.615, .006)],
                GILT, 4, sheen=True)
    for i in range(4):
        c, s = math.cos(i * math.tau / 4), math.sin(i * math.tau / 4)
        arch = [(c * .165, s * .165, 6.56), (c * .16, s * .16, 6.63), (c * .10, s * .10, 6.70), (c * .03, s * .03, 6.725)]
        polyline(m, arch, .026, GILT)   # ends inside the orb, apart
    m.lathe(0, 0, [(6.69, .016), (6.725, .05), (6.765, .016)], GILT, 6, sheen=True)
    m.box(0, 0, 6.755, .018, .018, .045, GILT, sheen=True)
    m.box(0, 0, 6.776, .044, .012, .014, GILT, sheen=True)   # 3 mm inside the upright's faces: not coplanar


def near(m):
    """LOD0: octagonal sections (art bible: 8 sides below 0.25 m across, the pedestal's facets 0.2-0.3 m)."""
    # The pedestal: an octagonal foot, a tall tapering body, a flared collar (27 % of the height, as in the concept).
    m.lathe(0, 0, [(0, .36), (.07, .36), (.10, .32), (.16, .30), (1.62, .255), (1.66, .27), (1.74, .33), (1.80, .33), (1.84, .24)], IRON, 8)
    # The column: a ring above the pedestal, a collar near the bottom, a long taper, then the capital.
    m.lathe(0, 0, [(1.83, .17), (1.88, .19), (1.93, .17), (2.06, .155), (2.07, .178), (2.15, .178), (2.16, .15), (4.92, .108)], IRON, 8)
    m.lathe(0, 0, [(4.91, .10), (5.05, .17)], IRON_IN, 8)
    m.lathe(0, 0, [(5.04, .18), (5.12, .18), (5.16, .12)], IRON, 8)
    m.lathe(0, 0, [(5.15, .072), (6.24, .072)], IRON, 8)   # the stem between the lanterns, up to the urn
    # One bracket bar through the stem to both lanterns' hangers (two arms from the stem's centre would share their start caps), each
    # side braced from below.
    m.beam((-.38, 0, 6.21), (.38, 0, 6.21), .036, IRON, 4)
    for side in (-1, 1):
        x = side * .38
        m.lathe(x, 0, [(6.17, .045), (6.25, .045)], IRON, 4)   # the arm's end boss the hanger hangs from
        polyline(m, [(side * .05, 0, 5.72), (side * .17, 0, 5.92), (side * .27, 0, 6.08), (side * .31, 0, 6.20)], .022, IRON)
        lantern(m, x)
    # The urn: a cup under the crown, 0.43 m across at its lip.
    m.lathe(0, 0, [(6.21, .075), (6.26, .12)], IRON_IN, 8)
    m.lathe(0, 0, [(6.25, .125), (6.36, .19), (6.43, .215), (6.47, .205)], IRON, 8)   # a cup, widening up to the crown
    crown(m)


def far(m):
    """LOD1 (from 217 m, the switch of its 250 m tile batch: art bible 5): the same outline as merged hexagonal profiles, a colour per
    band; no bars, braces, arches or cross."""
    sides, g = 6, grow(6)

    def profile(x, levels, colours):
        bands = [c for c in colours for _ in range(sides)]
        m.lathe(x, 0, [(z, r * g) for z, r in levels], [colours[0]] + bands + [colours[-1]], sides)

    profile(0, [(0, .36), (.10, .32), (1.62, .255), (1.74, .33), (1.80, .33), (1.84, .24)], [IRON] * 5)
    profile(0, [(1.83, .18), (2.06, .155), (4.92, .108)], [IRON] * 2)
    profile(0, [(4.91, .10), (5.05, .17), (5.12, .18), (5.16, .12)], [IRON_IN, IRON, IRON])
    profile(0, [(5.15, .072), (6.24, .072)], [IRON])
    profile(0, [(6.21, .075), (6.26, .12), (6.43, .215), (6.47, .205)], [IRON_IN, IRON, IRON])
    profile(0, [(6.44, .14), (6.56, .175), (6.62, .125), (6.70, .035)], [GILT, GILT_IN, GILT_IN])
    m.beam((-.38, 0, 6.22), (.38, 0, 6.22), .04, IRON, 4)
    for side in (-1, 1):
        x = side * .38
        profile(x, [(5.02, .02), (5.28, .20)], [IRON_IN])
        m.lathe(x, 0, [(5.27, .20 * g), (5.66, .27 * g), (5.92, .295 * g)], GLASS, sides, sheen=LIT)
        profile(x, [(5.91, .30), (6.06, .16), (6.24, .03)], [IRON, IRON])
    for i in range(4):
        a = (i + .5) * math.tau / 4
        m.lathe(math.cos(a) * .158, math.sin(a) * .158, [(6.55, .038), (6.65, .006)], GILT, 4, sheen=True)
    m.lathe(0, 0, [(6.68, .02), (6.725, .05), (6.765, .016), (HEIGHT, .005)], GILT, 4, sheen=True)   # orb on the dome


def glass_material():
    material = urban.make_material("Lamp Glass", .33, 0)
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*urban.COLORS["mall-glow"], 1)
    bsdf.inputs["Emission Strength"].default_value = GLOW[1]
    return material


def build(lod, glass):
    m = urban.KitMesh()
    (far if lod else near)(m)
    # Built with the lanterns along x; turn them across the kerb (one over the road side, one behind), as the concept draws them: side by
    # side seen from the road. The octagonal stem, cup and crown map onto themselves.
    m.verts = [(-y, x, z) for x, y, z in m.verts]
    ob = m.finish(NAME + ("-lod1" if lod else ""), BUDGET[lod])
    ob.data.materials.append(glass)   # KitMesh.finish adds London Iron and London Glazing; the glass faces index the third
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = iron = urban.make_material("London Iron", 1, 0)
    iron.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = IRON_SPECULAR   # Blender's sheets only
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    glass = glass_material()
    OUT.mkdir(parents=True, exist_ok=True)
    tris = {}
    for lod in (0, 1):
        ob = build(lod, glass)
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
