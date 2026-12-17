"""The levels kit of W4 (multi-level structures): the parts LevelsDressing tiles along London's raised walkways, stairs and sunken-square
rims, read from game/world_data/london_p1/levels.json.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/levels_kit.py
(or: python tools/assets/build_assets.py levels_kit, which also QA's them and renders their review sheets)

Writes to game/assets/models/urban/, each as <name>.glb (LOD0) and <name>-lod1.glb:
  parapet-glass     a steel-framed glass panel: a base shoe, the glass, a top channel and a round stainless handrail, a post at x 0
  parapet-steel     painted steel bars between a bottom rail and a handrail, a post on a base plate at x 0
  balustrade-stone  four Portland stone vase balusters on a plinth under a chamfered rail
  wall-coping       a saddleback granite coping, chamfered arrises, a dark joint at x 0
  deck-pier         a round painted steel pier on a concrete footing, flared under a square bearing plate
  stair-flight      four York stone steps (0.15 m risers, 0.25 m goings) with dark nosing strips and chamfered nosings on a waist that
                    slopes with the pitch, between concrete side strings with granite tops

The frame the game must use (glTF/Godot, +Y up; Blender +Z up, Blender +Y = glTF -Z):
- Every part but the pier is one 1 m unit of a run: x from 0 to 1, the origin at its start, centred across the run (z = 0 on the run's
  line). The game scales X to the run and puts unit k+1's origin at unit k's x = 1; every member that runs along X ends square at
  x 0 and x 1 with the same section, so units tile end to end. A post (the parapets') stands at x 0 only, so each unit adds one.
  Seams read well for an X scale of about 0.5 to 2.
- parapet-glass, parapet-steel, balustrade-stone: origin at the deck top (or wall top), y 0 to 1.1, z within +-0.17.
- wall-coping: origin at the wall top, y 0 to 0.35, 0.56 m across (z +-0.28): centre it on a wall up to 0.5 m thick.
- deck-pier (ruling R24, amending R5): centred in x and z, standing on its base at y 0 up to y 1 (the kit's feet-on-y-0 convention,
  which AssetLibrary.Load enforces); the bearing plate on top is 1 m square. The game stands it on the ground and scales Y to
  Top - DeckDepthM - ground, so the plate meets the soffit (the plate, flare and footing grow with it).
- stair-flight (rulings R23, R25): origin at the foot of the first riser on the flight's centreline (the first nosing above it at
  y 0.15); 1 m of run along +X rising 0.6 m (the treads from y 0 to 0.6), 3 m wide along Z, centred (z +-1.5; the strings are the outer
  0.13 m each side, so the treads are 2.74 m wide). Under the steps a waist slopes with the pitch, its soffit from (x 0, y -SOFFIT) to
  (x 1, y 0.6 - SOFFIT), and the strings follow it (4 mm up, clear of the block's edges), so the units tile exactly and a raised
  flight shows a smooth underside. The string tops stand 0.15 m over the nosing line. Placement (R23), for a stair of rise R and run L:
  n = max(1, round(R / 0.6)) units, X scale min(L / n, 4), Y scale R / (0.6 n) (0.5-1.5), Z scale width / 3; unit k+1 at unit k's
  (x 1, y 0.6) in the scaled frame, or where L / n > 4, the n units spread along the line on the terrain with landings between. The
  unit reads from X scale 1 to 4 and Y scale 0.5 to 1.5 (checked on composites): there are no handrails, as a rail's height cannot
  survive a Y scale of 0.5-1.5 (0.9 m would read 0.45-1.35 m). Since the soffit dips below y 0, AssetLibrary.Load (which lifts every
  mesh's lowest point to y 0) delivers the unit lifted by SOFFIT: place each unit's loaded origin SOFFIT x its Y scale below the foot
  of its first riser.
Original geometry in the art bible's style (docs/art/art-bible.md); no source file, no references beyond the generic forms
(content/urban/SOURCES.md). One mesh, London Finish (and London Glazing on the glass), flat shaded; vertex colour `Finish` (linear) =
the swatches below x occlusion: contact (KitMesh.finish's 0.45 m) on the parapets and balustrade, which stand on a deck; none on the
coping (it sits on a wall) or the stair (stacked units would band); 0.06 of the pier's unit (its footing, once scaled); cavity 0.88 under
the rails and the coping. Alpha 1. Budgets (W4 plan Task 6): parapets and coping LOD0 <= 400, pier <= 300, stair <= 900; each LOD1 at
most 60 % of its LOD0, with the LOD0 outline (art bible 5).
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urban  # noqa: E402  (KitMesh, the kit's materials and its GLB check)

OUT = urban.OUT
SWATCHES = {   # sRGB albedo; the art bible's section 2 where it has the material (Portland stone, York stone)
    "lv-paint": "45424a", "lv-stainless": "b4b2b6", "lv-glass": "6b8996", "lv-pier": "8f8b92", "lv-concrete": "bdb4a5",
    "lv-portland": "ebddc4", "lv-plinth": "dacbb1", "lv-granite": "a99e8e", "lv-joint": "6f675c",
    "lv-york": "e7c9ae", "lv-riser": "cfb49b", "lv-nosing": "4a4648",
}
CAVITY = .88
SOFFIT = .2   # how far the stair's waist hangs under the inner corners' line, vertically (0.17 m square to the pitch)
BUDGET = {"parapet-glass": 400, "parapet-steel": 400, "balustrade-stone": 400, "wall-coping": 400, "deck-pier": 300, "stair-flight": 900}
CONTACT = {"wall-coping": None, "stair-flight": None, "deck-pier": .06}   # contact height, else KitMesh.finish's 0.45 m
DROP = {"stair-flight": SOFFIT}   # built standing on z 0 for KitMesh.finish, then lowered: the stair's origin is its first riser's foot
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
urban.COLORS.update({k + "-in": tuple(c * CAVITY for c in urban.COLORS[k]) for k in SWATCHES})


def grow(sides, full=8):
    """Fewer sides keep a full-sided part's apothem: the LOD1 outline (art bible 5)."""
    return math.cos(math.pi / full) / math.cos(math.pi / sides)


def along_x(m, poly, c, xs=(0, 1), slope=0.0, joint=None, sheen=False):
    """A member along +X through square-cut rings at xs: poly a section in (y, z), anticlockwise seen from +x; c one colour or one per
    edge; z climbs by slope a metre (the stair's rails), so the ends stay square for the next unit; joint colours the first band."""
    edges = [c] * len(poly) if isinstance(c, str) else c
    bands = [[joint] * len(poly) if joint and i == 0 else edges for i in range(len(xs) - 1)]
    m.profile([[(x, y, z + slope * x) for y, z in poly] for x in xs], [edges[0]] + [e for b in bands for e in b] + [edges[0]], sheen)


def along_y(m, poly, y0, y1, c, caps=None):
    """A prism across the run from y0 to y1: poly a section in (x, z), anticlockwise seen from -y (the usual elevation); c as along_x.
    caps: the section's triangles (indices into poly, anticlockwise), else a fan from poly[1], which must then see every vertex."""
    n, edges = len(poly), [c] * len(poly) if isinstance(c, str) else c
    caps = caps or [(1, j, (j + 1) % n) for j in range(2, n)]
    sides = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    faces = sides + caps + [(n + a, n + c_, n + b) for a, b, c_ in caps]
    m.add([(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly], faces, edges + [edges[0]] * 2 * len(caps))


def rect(y, z0, z1):
    """A rectangle in (y, z) of half-width y, anticlockwise seen from +x."""
    return [(-y, z0), (y, z0), (y, z1), (-y, z1)]


def octagon(cy, cz, apothem):
    """A rail's section, flat on top at cz + apothem."""
    r = apothem / math.cos(math.pi / 8)
    return [(cy + r * math.cos(math.pi / 8 + k * math.pi / 4), cz + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


# ---- the kit ---------------------------------------------------------------------------------------------------------------------

def parapet_glass(m, lod):
    along_x(m, rect(.05, 0, .1), "lv-paint")                                            # base shoe
    along_x(m, rect(.012, .1, 1.03 if lod else 1.0), "lv-glass", sheen=True)            # the glass, on the shoe
    if lod:
        along_x(m, rect(.035, 1.03, 1.1), ["lv-stainless-in"] + ["lv-stainless"] * 3)
        return
    along_x(m, rect(.03, 1.0, 1.03), "lv-paint")                                        # top channel, under the rail
    along_x(m, octagon(0, 1.065, .035), "lv-stainless")                                 # handrail
    m.box(.034, 0, .02, .06, .08, 1.02, "lv-paint")                                    # the post (x .004: clear of the ends' faces)


def parapet_steel(m, lod):
    along_x(m, rect(.025, .08, .12), "lv-paint")                                        # bottom rail
    bars, w = (2, .035) if lod else (4, .025)   # 4 bars a metre: kilometres of deck tile this (Task 7 review)
    for k in range(bars):
        m.box(.064 + .936 * (k + 1) / (bars + 1), 0, .1, w, w, .9, "lv-paint")
    if lod:
        along_x(m, rect(.035, .98, 1.1), ["lv-paint-in"] + ["lv-paint"] * 3)
        m.box(.034, 0, 0, .06, .06, 1.0, "lv-paint")
        return
    along_x(m, rect(.03, .98, 1.03), ["lv-paint-in"] + ["lv-paint"] * 3)               # top bar, under the rail
    along_x(m, octagon(0, 1.065, .035), "lv-paint")                                     # handrail
    m.box(.034, 0, 0, .064, .12, .012, "lv-paint")                                     # base plate (x .002: inside the unit)
    m.box(.034, 0, .006, .06, .06, 1.0, "lv-paint")                                    # the post


def balustrade_stone(m, lod):
    along_x(m, rect(.17, 0, .18), "lv-plinth")
    if lod:
        along_x(m, rect(.15, .82, 1.1), ["lv-portland-in"] + ["lv-portland"] * 3)
    else:
        along_x(m, [(-.15, .82), (.15, .82), (.15, 1.02), (.12, 1.1), (-.12, 1.1), (-.15, 1.02)], ["lv-portland-in"] + ["lv-portland"] * 5)
    vase = [(.17, .05), (.24, .072), (.37, .09), (.51, .062), (.66, .037), (.83, .058)]   # belly low, the neck drawn in, a flared top
    for k in range(4):
        if lod:
            m.lathe(.125 + .25 * k, 0, [(z, r * grow(4)) for z, r in vase[::2] + vase[-1:]], "lv-portland", 4)
        else:
            m.lathe(.125 + .25 * k, 0, vase, "lv-portland", 8)


def wall_coping(m, lod):
    if lod:
        along_x(m, [(-.28, 0), (.28, 0), (.28, .22), (.06, .35), (-.06, .35), (-.28, .22)], ["lv-granite-in"] + ["lv-granite"] * 5)
        return
    along_x(m, [(-.28, 0), (.28, 0), (.28, .21), (.25, .24), (.06, .35), (-.06, .35), (-.25, .24), (-.28, .21)],
            ["lv-granite-in"] + ["lv-granite"] * 7, xs=(0, .012, 1), joint="lv-joint")


def deck_pier(m, lod):
    m.box(0, 0, .95, 1.0, 1.0, .05, "lv-paint")                                        # bearing plate under the soffit
    if lod:
        g = grow(6, 12)
        m.lathe(0, 0, [(0, .27 * g), (.86, .27 * g), (.955, .36 * g)], "lv-pier", 6)
        return
    m.box(0, 0, 0, .7, .7, .03, "lv-concrete")                                         # footing
    m.lathe(0, 0, [(.02, .27), (.86, .27), (.93, .36), (.955, .36)], "lv-pier", 12)


def stair_flight(m, lod):
    """Built SOFFIT higher than its frame (main() lowers it). The section's caps are triangulated by hand: the inner corners lie on one
    line, so an n-gon's own triangulation (or any one fan) can leave a zero-area triangle or a triangle outside the sawtooth. A band
    fans from the soffit's foot over the inner corners; each step fans from its own inner corner."""
    t = SOFFIT
    c, s = (0, 0) if lod else (.01, .03)   # nosing chamfer, nosing strip: 0.01-0.04 and 0.03-0.12 m over X scale 1-4
    poly, edges = [(0, -t), (1, .6 - t), (1, .6)], ["lv-concrete-in", "lv-concrete"]   # the soffit, the end of the waist
    corners, caps = [2], []
    for i in (3, 2, 1, 0):   # down the flight from the top tread: tread, nosing strip, chamfer, riser
        x, z = .25 * i, .15 * (i + 1)
        right = len(poly) - 1   # this step's tread meets the next riser's foot
        poly += [(x, z), (x, z - .15)] if lod else [(x + s, z), (x + c, z), (x, z - c), (x, z - .15)]
        edges += ["lv-york", "lv-riser"] if lod else ["lv-york", "lv-nosing", "lv-nosing", "lv-riser"]
        foot = len(poly) - 1
        chain = [right] + list(range(right + 1, foot))
        caps += [(foot, a, b) for a, b in zip(chain, chain[1:])]
        corners.append(foot)
    edges.append("lv-concrete")   # the waist's start, from the first riser's foot down to the soffit
    caps += [(0, 1, 2)] + [(0, a, b) for a, b in zip(corners, corners[1:])]
    if lod:   # the strings' 0.15 m upstand is under LOD1's detail: one block across the whole width
        along_y(m, [(x, z + t) for x, z in poly], -1.5, 1.5, edges, caps)
        return
    along_y(m, [(x, z + t) for x, z in poly], -1.37, 1.37, edges, caps)
    for side in (-1, 1):
        y0, y1 = sorted((side * 1.37, side * 1.5))
        along_y(m, [(0, .004), (1, .604), (1, .9 + t), (0, .3 + t)], y0, y1,
                ["lv-concrete-in", "lv-concrete", "lv-granite", "lv-concrete"])   # string, along the soffit


KIT = [("parapet-glass", parapet_glass), ("parapet-steel", parapet_steel), ("balustrade-stone", balustrade_stone),
       ("wall-coping", wall_coping), ("deck-pier", deck_pier), ("stair-flight", stair_flight)]


def recolour(ob, m, height):
    """KitMesh.finish's colours with this contact height (None: no contact)."""
    mesh = ob.data
    colours = mesh.color_attributes["Finish"]
    for face, (c, _) in zip(mesh.polygons, m.finishes):
        for li in face.loop_indices:
            z = mesh.vertices[mesh.loops[li].vertex_index].co.z
            k = 1 if height is None else .82 + .18 * min(1, z / height)
            colours.data[li].color = (*(v * k for v in urban.COLORS[c]), 1)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, build in KIT:
        tris = {}
        for lod in (0, 1):
            m = urban.KitMesh()
            build(m, lod)
            ob = m.finish(name + ("-lod1" if lod else ""), BUDGET[name])
            if name in CONTACT:
                recolour(ob, m, CONTACT[name])
            if name in DROP:
                ob.data.transform(Matrix.Translation((0, 0, -DROP[name])))
            bpy.context.scene.collection.objects.link(ob)
            for other in bpy.context.scene.objects:
                other.select_set(other == ob)
            path = OUT / f"{ob.name}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                                      export_vertex_color="NAME", export_vertex_color_name="Finish")
            if name not in DROP:   # inspect_glb wants the base on y 0
                urban.inspect_glb(path, ob)
            tris[lod] = len(ob.data.loop_triangles)
        print(f"{name:18} LOD0 {tris[0]:4}  LOD1 {tris[1]:4}")
        assert tris[1] <= .6 * tris[0], (name, tris)


if __name__ == "__main__":
    main()
