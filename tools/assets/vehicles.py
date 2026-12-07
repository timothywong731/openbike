"""London's traffic: a generic red double-decker bus and a generic black cab (delivery plan G1), faceted, for the moving traffic.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/vehicles.py
(or: python tools/assets/build_assets.py vehicles, which also QA's them and renders their review sheets)

Writes game/assets/models/vehicles/{bus,bus-lod1,cab,cab-lod1}.glb. Original geometry after the concept "Oxford Street.png" (a red
double-decker and a black cab), at the published sizes of London's buses (11.2 m long, 2.55 m wide, 4.4 m tall; wheel radius 0.5 m)
and cabs (4.6 m long, 1.8 m wide, 1.8 m tall), built from boxes and extruded side profiles: no maker's shape. No brand marks: no
roundel, operator name or fleet livery on the bus, which shows a fictional destination ("88 PARKSIDE") on its dot-matrix blind; no
maker's badge or grille shape on the cab, whose roof sign reads TAXI. Number plates are blank.

Conventions (art bible): metres; Blender +Z up; the front faces +Y (glTF and Godot -Z); the pivot is the footprint's centre on the
ground (the tyres touch z = 0). LOD0's wheels are child nodes named wheel-<front|rear>-<left|right> (the vehicle's own left: -X),
centred on their axle with no rotation, so the game turns them about x (Traffic.cs); LOD1 (from 80 m, and the distant traffic) is one
mesh. Vertex colour Finish (linear): the swatches x contact occlusion (KitMesh's), alpha 1 (rigid). Two materials: London Finish, and
London Glazing on glass and lamps. Budgets: vehicle, LOD0 <= 2500 triangles, LOD1 <= 800 (art bible section 5).
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urban  # noqa: E402  (KitMesh, the kit's materials)

OUT = urban.ROOT / "game/assets/models/vehicles"
BUDGET = {0: 2500, 1: 800}
SWATCHES = {   # bus red and cab black after the concept, checked in game; glass dark, the blind's LEDs amber
    "bus-red": "b3171f", "bus-skirt": "2b2729", "well": "1a191b", "glass": "26303a", "cab-black": "1c1b20", "cab-glass": "2e3843",
    "tyre": "232225", "hub": "8f8b86", "lamp": "f1e6c4", "tail": "a31c1c", "blind": "141414", "led": "f2a72c", "plate": "e9e4d2",
    "plate-rear": "e8c33a", "grille": "2c2b30", "trim": "a9a59f", "sign": "f2b134",
}
urban.COLORS.update({k: tuple(urban.linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
# A 3 x 5 dot-matrix font for the bus blind and the cab's sign (only the letters they use).
FONT = {
    "8": ("###", "#.#", "###", "#.#", "###"), " ": ("...",) * 5, "P": ("##.", "#.#", "##.", "#..", "#.."),
    "A": (".#.", "#.#", "###", "#.#", "#.#"), "R": ("##.", "#.#", "##.", "#.#", "#.#"), "K": ("#.#", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."), "I": ("###", ".#.", ".#.", ".#.", "###"), "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "T": ("###", ".#.", ".#.", ".#.", ".#."), "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
}
BLIND, SIGN = "88 PARKSIDE", "TAXI"


def disc(m, x, y0, y1, z, r, color, sides=8, sheen=False):
    """A round lamp or hub facing +Y: a prism along Y from y0 to y1 (rings anticlockwise seen from +Y, as KitMesh.profile wants)."""
    rings = [[(x + r * math.cos(a * math.tau / sides), y, z + r * math.sin(a * math.tau / sides)) for a in range(sides)][::-1]
             for y in (y0, y1)]
    m.profile(rings, color, sheen)


def wheel(m, r, w, sides, hub=True):
    """A tyre along X centred on the origin (its axle), a hub standing proud of both faces."""
    m.beam((-w / 2, 0, 0), (w / 2, 0, 0), r, "tyre", sides)
    if hub:
        m.beam((-w / 2 - .015, 0, 0), (w / 2 + .015, 0, 0), r * .55, "hub", 8)


def text(m, s, y, z, px, color, flip=False):
    """Dot-matrix lettering on a plane facing +Y at y (or, flipped, facing -Y at -y), centred on x = 0, its bottom at z: each row's run
    of lit dots is one quad. Seen from the front, a word reads from +X to -X."""
    cols = len(s) * 4 - 1
    for i, ch in enumerate(s):
        for row, bits in enumerate(FONT[ch]):
            c = 0
            while c < 3:
                if bits[c] != "#":
                    c += 1
                    continue
                e = c
                while e + 1 < 3 and bits[e + 1] == "#":
                    e += 1
                left = (cols / 2 - (i * 4 + c)) * px   # the run's left edge seen from the front: larger x
                x0, x1, z0 = left - (e - c + 1) * px + px * .08, left - px * .08, z + (4 - row) * px + px * .08
                quad = [(x0, y, z0), (x1, y, z0), (x1, y, z0 + px * .84), (x0, y, z0 + px * .84)]
                if flip:
                    quad = [(-a, -b, h) for a, b, h in quad]
                m.add(quad, [(3, 2, 1, 0)], color)
                c = e + 1


def obj(m, name, budget, z0=0.0, parent=None, at=(0, 0, 0)):
    """A mesh object from a KitMesh, as KitMesh.finish (materials, Finish colours with contact occlusion) but for parts off the ground
    (the body; a wheel built round its axle and placed at `at`, its contact measured at world height z0 + z)."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(m.verts, [], m.faces)
    assert not mesh.validate(), (name, "invalid mesh")
    mesh.update()
    mesh.calc_loop_triangles()
    assert all(t.area > 1e-10 for t in mesh.loop_triangles), (name, "degenerate triangle")
    assert len(mesh.loop_triangles) <= budget, (name, len(mesh.loop_triangles), budget)
    mesh.materials.append(urban.MATERIALS[False])
    if any(sheen for _, sheen in m.finishes):
        mesh.materials.append(urban.MATERIALS[True])
    colors = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
    for face, (color, sheen) in zip(mesh.polygons, m.finishes):
        face.material_index = int(sheen)
        for li in face.loop_indices:
            z = z0 + mesh.vertices[mesh.loops[li].vertex_index].co.z
            contact = .82 + .18 * min(1, max(z, 0) / .45)
            colors.data[li].color = (*(c * contact for c in urban.COLORS[color]), 1)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    ob.parent = parent
    return ob


# ---------------------------------------------------------------- the bus
BUS_L, BUS_W, BUS_H, BUS_R = 11.2, 2.55, 4.4, .5
BUS_AXLES = {"front": (3.2, .30), "rear": (-2.6, .42)}   # y of the axle, tyre width (the rear's twin tyres as one)
BUS_ARCH = .65   # half the wheel arch's opening along Y


def bus_body(m, lod):
    hy, hx, bevel = BUS_L / 2, BUS_W / 2, .22
    # The upper body, from the arches' tops to a slightly domed roof; under it, the lower body between the arches (a dark skirt
    # stepped in at its foot), and a dark well in each arch the wheel turns in.
    m.rectangular(0, 0, [(1.05, BUS_W, BUS_L), (4.18, BUS_W, BUS_L), (4.33, BUS_W - .12, BUS_L - .14), (BUS_H, BUS_W - .30, BUS_L - .30)],
                  "bus-red", bevel)
    (fy, _), (ry, _) = BUS_AXLES["front"], BUS_AXLES["rear"]
    for y0, y1 in ((fy + BUS_ARCH, hy), (ry + BUS_ARCH, fy - BUS_ARCH), (-hy, ry - BUS_ARCH)):
        # 8 corners a ring (bevelled): a bottom cap, two rings of skirt, a ring of red, a top cap 1 cm up into the upper body (its
        # corners would weld to the upper body's own at the ends)
        d = y1 - y0
        m.rectangular(0, (y0 + y1) / 2, [(.30, BUS_W - .04, d - .04), (.45, BUS_W - .04, d - .04), (.45, BUS_W, d), (1.06, BUS_W, d)],
                      ["bus-skirt"] * 17 + ["bus-red"] * 9, bevel if y1 == hy or y0 == -hy else .04)
    for y in (fy, ry):
        m.box(0, y, .55, 2.0, BUS_ARCH * 2, .51, "well")
    # Glass, a little proud of the body: the side windows of both decks, the doors on the kerb side (left, -X), the cab's window on the
    # right; the two front windscreens and the rear window; the destination blind between the decks.
    for side in (-1, 1):
        x = side * hx
        m.box(x, 0, 2.60, .04, BUS_L - .60, 1.22, "glass", sheen=True)                      # upper deck
        if side < 0:
            for y0, y1 in ((-5.0, -.62), (.62, 3.85)):                                       # lower deck, either side of the middle door
                m.box(x, (y0 + y1) / 2, 1.25, .04, y1 - y0, .92, "glass", sheen=True)
            for y0, y1 in ((fy + BUS_ARCH + .08, hy - .40), (-.55, .55)):                    # the front and middle doors
                m.box(x, (y0 + y1) / 2, .48, .04, y1 - y0, 1.70, "glass", sheen=True)
        else:
            m.box(x, .10, 1.25, .04, 10.2, .92, "glass", sheen=True)                         # lower deck and the driver's window
        if lod == 0:   # pillars between the panes, a little taller than the glass (no coplanar faces), and down the doors' middles
            for k in range(9):
                m.box(x, -4.70 + k * 1.22, 2.58, .07, .10, 1.26, "bus-red")
            for y in ((-4.2, -2.6, -1.4, 2.2) if side < 0 else (-4.2, -2.6, -1.0, .6, 2.2, 3.85)):
                m.box(x, y, 1.23, .07, .10, .96, "bus-red")
            if side < 0:
                for y in (0, (fy + BUS_ARCH + .08 + hy - .40) / 2):
                    m.box(x, y, .46, .07, .06, 1.74, "bus-red")
    m.box(0, hy, 1.10, 2.06, .04, .98, "glass", sheen=True)      # lower windscreen
    m.box(0, hy, 2.56, 2.06, .04, 1.40, "glass", sheen=True)     # upper windscreen
    m.box(0, -hy, 2.75, 1.80, .04, .95, "glass", sheen=True)     # rear window, upper deck
    m.box(0, hy, 2.12, 1.80, .05, .34, "blind" if lod == 0 else "led", sheen=lod > 0)
    if lod == 0:
        text(m, BLIND, hy + .0265, 2.18, .039, "led")   # 1.5 mm proud: clear of z-fighting (1 mm), touching for QA (2 mm)
    # Lamps and plates (plain), the rear's engine grille.
    for side in (-1, 1):
        if lod == 0:
            disc(m, side * .86, hy - .02, hy + .03, .74, .10, "lamp", 8, sheen=True)
        else:
            m.box(side * .86, hy, .64, .2, .05, .2, "lamp", sheen=True)
        m.box(side * 1.02, -hy, .62, .22, .05, .40, "tail", sheen=True)
    m.box(0, hy, .47, .52, .03, .12, "plate")
    m.box(0, -hy, .55, .52, .03, .12, "plate-rear")
    m.box(0, -hy, .72, 1.30, .04, .28, "grille")


def bus(lod):
    m = urban.KitMesh()
    bus_body(m, lod)
    if lod == 1:   # the far LOD's wheels are part of its one mesh
        for (y, w) in BUS_AXLES.values():
            for side in (-1, 1):
                w0 = urban.KitMesh()
                wheel(w0, BUS_R, w, 6, hub=False)
                off = (side * (BUS_W / 2 - .03 - w / 2), y, BUS_R)
                m.add([(a + off[0], b + off[1], c + off[2]) for a, b, c in w0.verts], [tuple(f) for f in w0.faces], [c for c, _ in w0.finishes])
        return obj(m, "bus-lod1", BUDGET[1])
    body = obj(m, "bus", BUDGET[0] - 4 * 120)
    for end, (y, w) in BUS_AXLES.items():
        for side, name in ((-1, "left"), (1, "right")):
            w0 = urban.KitMesh()
            wheel(w0, BUS_R, w, 10)
            obj(w0, f"wheel-{end}-{name}", 120, BUS_R, body, (side * (BUS_W / 2 - .03 - w / 2), y, BUS_R))
    return body


# ---------------------------------------------------------------- the cab
CAB_L, CAB_W, CAB_H, CAB_R, CAB_AXLE, CAB_TYRE = 4.6, 1.80, 1.82, .34, 1.45, .22


def arch(yc):
    return [(yc - .42, .30), (yc - .38, .55), (yc - .20, .72), (yc + .20, .72), (yc + .38, .55), (yc + .42, .30)]


# Side profiles (y, z), anticlockwise seen from +X: the body to the waist, with its wheel arches, the bonnet and the boot; the cabin above.
CAB_BODY = [(-2.30, .30), *arch(-CAB_AXLE), *arch(CAB_AXLE), (2.30, .30), (2.33, .56), (2.27, .84), (1.20, .99), (-2.12, .99),
            (-2.31, .90), (-2.33, .56)]
CAB_CABIN = [(-2.12, .96), (1.18, .96), (.48, 1.67), (.28, CAB_H - .04), (-1.90, CAB_H), (-2.10, 1.66)]
CABIN_COLOURS = ["cab-black", "cab-glass", "cab-black", "cab-black", "cab-black", "cab-glass"]   # per profile edge: windscreen, rear window


def extrude(m, profile, stations, edges, caps):
    """A side profile swept across X: one ring per (x, inset) station, the inset scaling the ring toward the profile's centre (a chamfer
    round the sides). edges: a colour per profile edge (or one for all); caps: the two outer side faces' colour."""
    cy, cz = sum(p[0] for p in profile) / len(profile), sum(p[1] for p in profile) / len(profile)
    edges = [edges] * len(profile) if isinstance(edges, str) else edges
    m.profile([[(x, y + (cy - y) * k, z + (cz - z) * k) for y, z in profile] for x, k in stations],
              [caps] + edges * (len(stations) - 1) + [caps])


def cab(lod):
    m = urban.KitMesh()
    hw, hy = CAB_W / 2, CAB_L / 2
    chamfer = [(-hw, .03), (-hw + .05, 0), (hw - .05, 0), (hw, .03)] if lod == 0 else [(-hw, 0), (hw, 0)]
    extrude(m, CAB_BODY, chamfer, "cab-black", "cab-black")
    cabin = [(-.80, .04), (-.75, 0), (.75, 0), (.80, .04)] if lod == 0 else [(-.80, 0), (.80, 0)]
    extrude(m, CAB_CABIN, cabin, CABIN_COLOURS, "cab-glass")
    for yc in (-CAB_AXLE, CAB_AXLE):
        m.box(0, yc, .45, 1.44, .80, .36, "cab-black")    # the arch's well, under the body's waist
    if lod == 0:   # door pillars on the side glass
        for side in (-1, 1):
            for y in (-.15, -1.25):
                m.box(side * .79, y, .97, .04, .09, .72, "cab-black")
    # The front: a plain grille in a trim surround, round lamps, a bumper and a blank plate; the rear: lamps, bumper, plate.
    m.box(0, hy + .02, .28, CAB_W - .06, .10, .18, "grille")    # bumpers, their feet below the body's (no coplanar faces)
    m.box(0, -hy - .02, .28, CAB_W - .06, .10, .18, "grille")
    m.box(0, hy + .04, .50, .66, .04, .30, "trim", sheen=True)
    m.box(0, hy + .065, .53, .56, .02, .24, "grille")
    for side in (-1, 1):
        if lod == 0:
            disc(m, side * .62, hy - .06, hy + .02, .68, .11, "lamp", 8, sheen=True)
        else:
            m.box(side * .62, hy - .02, .58, .2, .06, .2, "lamp", sheen=True)
        m.box(side * .70, -hy - .03, .62, .18, .04, .22, "tail", sheen=True)
    m.box(0, hy + .075, .33, .50, .02, .11, "plate")
    m.box(0, -hy - .075, .33, .50, .02, .11, "plate-rear")
    # The roof sign: an amber box, TAXI in dark dots front and back.
    m.box(0, .10, CAB_H - .06, .42, .14, .18, "sign", sheen=True)
    if lod == 0:
        text(m, SIGN, .17 + .0015, CAB_H - .015, .021, "ink")              # the sign's faces are at y .17 and .03
        text(m, SIGN, -(.03 - .0015), CAB_H - .015, .021, "ink", flip=True)
    if lod == 1:
        for y in (-CAB_AXLE, CAB_AXLE):
            for side in (-1, 1):
                w0 = urban.KitMesh()
                wheel(w0, CAB_R, CAB_TYRE, 6, hub=False)
                off = (side * (hw - .03 - CAB_TYRE / 2), y, CAB_R)
                m.add([(a + off[0], b + off[1], c + off[2]) for a, b, c in w0.verts], [tuple(f) for f in w0.faces], [c for c, _ in w0.finishes])
        return obj(m, "cab-lod1", BUDGET[1])
    body = obj(m, "cab", BUDGET[0] - 4 * 120)
    for end, y in (("front", CAB_AXLE), ("rear", -CAB_AXLE)):
        for side, name in ((-1, "left"), (1, "right")):
            w0 = urban.KitMesh()
            wheel(w0, CAB_R, CAB_TYRE, 10)
            obj(w0, f"wheel-{end}-{name}", 120, CAB_R, body, (side * (hw - .03 - CAB_TYRE / 2), y, CAB_R))
    return body


def export(root, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [root, *root.children]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_yup=True, export_animations=False,
                              export_vertex_color="NAME", export_vertex_color_name="Finish")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    urban.MATERIALS[False] = urban.make_material("London Finish", .81, .06)
    urban.MATERIALS[True] = urban.make_material("London Glazing", .33, .08)
    OUT.mkdir(parents=True, exist_ok=True)
    for build in (bus, cab):
        for lod in (0, 1):
            for ob in list(bpy.context.scene.objects):
                bpy.data.objects.remove(ob)
            for mesh in list(bpy.data.meshes):   # free the names: each GLB's meshes are named as its nodes
                bpy.data.meshes.remove(mesh)
            root = build(lod)
            bpy.context.view_layer.update()
            tris = sum(len(o.data.loop_triangles) for o in [root, *root.children])
            assert tris <= BUDGET[lod], (root.name, tris, BUDGET[lod])
            low = min((o.matrix_world @ v.co).z for o in [root, *root.children] for v in o.data.vertices)
            assert abs(low) < 1e-6, (root.name, "the tyres must touch the ground", low)
            export(root, OUT / f"{root.name}.glb")
            print(f"{root.name:10} {tris:5} triangles, {len(root.children)} wheels")


if __name__ == "__main__":
    main()
