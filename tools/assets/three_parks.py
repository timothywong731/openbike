"""Original architecture for Langham Place and Piccadilly Circus. Blender 5.3, metres.
+X east, +Y north after rotation. The heritage kit uses vertex heights above OD.
Run with blender -b --factory-startup --python-exit-code 1 --python tools/assets/three_parks.py
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).parent))
from urban import COLORS, MATERIALS, KitMesh, make_material, linear

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/landmarks"


def colonnade(m, number, radius, z, top, width):
    for i in range(number):
        a = math.tau * i / number
        x, y = radius * math.cos(a), radius * math.sin(a)
        m.lathe(x, y, [(z, width*1.39), (z+.27, width*1.39), (z+.33, width*1.16),
                       (z+.51, width*1.16), (z+.61, width), (top-.56, width*.83),
                       (top-.47, width*1.26), (top-.24, width*1.26),
                       (top-.18, width*1.51), (top, width*1.51)], "ashlar", 12)


def all_souls():
    m = KitMesh()
    # The nave extends north-east from the circular entrance.
    m.box(0, 17.4, .13, 26.8, 23.6, 13.89, "sand")
    m.box(0, 17.45, 13.81, 27.4, 24.04, .58, "ashlar")
    m.box(0, 17.39, 14.36, 26.93, 23.72, .54, "sand")
    m.rectangular(0, 17.42, [(14.88, 26.48, 23.47), (17.27, 20.1, 16.2)], "lead")
    for sign in (-1, 1):
        for i in range(6):
            y = 7.88+3.8*i
            m.box(sign*13.46, y, 3.74, .16, 2.12, 7.75, "ashlar")
            m.box(sign*13.52, y, 4.12, .15, 1.76, 7, "window-dark")
            m.box(sign*13.61, y, 4.13, .08, .085, 6.98, "stone-light")
            for z in (5.9, 7.61, 9.27):
                m.box(sign*13.62, y, z, .09, 1.73, .08, "stone-light")
            m.box(sign*13.48, y, 11.57, .47, 2.53, .33, "ashlar")
            m.box(sign*13.44, y-1.72, 1.15, .51, .83, 12.6, "ashlar")
        m.box(sign*10.31, 5.58, 3.4, 2.52, .21, 7.84, "window")
        m.box(sign*10.31, 5.42, 7.3, 2.47, .19, .14, "ashlar")
        m.box(sign*10.31, 5.44, 3.44, .13, .22, 7.71, "ashlar")
    # Stepped apron, inner drum, deep open portico and the two rings of columns.
    m.lathe(0, 0, [(0, 8.96), (.55, 8.96), (.55, 8.64), (.75, 8.64),
                   (.75, 8.31), (.96, 8.31), (.96, 8), (1.18, 8)], "stone-light", 48)
    m.lathe(0, 0, [(1.16, 5.49), (1.6, 5.49), (1.76, 5.27), (10.67, 5.27)], "sand", 40)
    m.box(0, -5.22, 1.17, 3.06, .41, 5.99, "wood-dark")
    for x in (-.68, .68):
        for z in (1.63, 4.02):
            m.box(x, -5.41, z, 1.18, .16, 2.04, "wood")
    m.box(0, -5.18, 7.03, 3.97, 1.06, .48, "ashlar")
    colonnade(m, 14, 6.91, 1.15, 10.4, .48)
    m.lathe(0, 0, [(10.35, 7.75), (10.7, 7.75), (10.8, 7.45), (11.92, 7.45),
                   (12.13, 7.92), (12.46, 7.92), (12.51, 7.32), (13.5, 7.32),
                   (13.6, 7.47), (13.83, 7.47)], "ashlar", 48)
    m.lathe(0, 0, [(10.92, 7.51), (11.21, 7.51)], "stone-dark", 48)
    m.lathe(0, 0, [(13.8, 3.84), (14.22, 3.84), (14.48, 3.45), (16.84, 3.45),
                   (16.97, 3.8), (17.25, 3.8)], "sand", 32)
    m.lathe(0, 0, [(17.21, 2.14), (22.62, 2.14)], "window-dark", 24)
    colonnade(m, 12, 3.18, 17.18, 22.62, .31)
    m.lathe(0, 0, [(22.59, 3.82), (22.92, 3.82), (23.12, 3.65), (23.9, 3.65),
                   (24.12, 4.02), (24.34, 4.02), (24.43, 3.57), (24.82, 3.57)], "ashlar", 36)
    m.lathe(0, 0, [(24.8, 2.9), (25.3, 2.9), (41.62, .093)], "sand", 16)
    for i in range(16):
        a = i*math.tau/16
        m.beam((2.88*math.cos(a), 2.88*math.sin(a), 25.28),
               (.14*math.cos(a), .14*math.sin(a), 41.27), .067, "ashlar", 5, tip=.018)
    m.lathe(0, 0, [(41.52, .12), (42, .12), (42.86, .028)], "antique", 8)
    return m


def shaftesbury():
    m = KitMesh()
    levels = [(0, 4.24)]
    for i in range(6):
        h = .49+i*.185
        levels += [(h, 4.24-i*.39), (h, 3.85-i*.39)]
    levels += [(1.6, 1.9)]
    m.lathe(0, 0, levels, "stone", 20)
    m.lathe(0, 0, [(1.57, 1.98), (1.84, 1.98), (1.94, 1.42), (2.64, 1.1),
                   (3.23, 2.34), (3.37, 2.34), (3.44, 2.22), (3.44, .96),
                   (3.7, .76), (5, .56), (5.54, 1.38), (5.71, 1.38), (5.72, .37),
                   (6.62, .26), (6.84, .42)], "bronze", 24)
    for i in range(8):
        a = i*math.pi/4
        m.lathe(.78*math.cos(a), .78*math.sin(a),
                [(3.4, .22), (3.67, .29), (4.42, .16), (4.65, .22), (4.91, .04)], "verdigris", 7)
    # A small winged silhouette in the fountain's original metal palette.
    m.beam((0, 0, 6.82), (.22, .05, 7.62), .09, "iron", 7, tip=.16)
    m.beam((.21, .05, 7.6), (-.62, .22, 7.89), .14, "iron", 7, tip=.075)
    m.beam((.2, .05, 7.57), (.67, -.19, 8.32), .17, "iron", 8, tip=.25)
    m.lathe(.74, -.23, [(8.24, .14), (8.48, .23), (8.65, .16), (8.7, .06)], "iron", 8)
    for s in (-1, 1):
        m.beam((.56, -.16, 8.18), (.91, s*.85, 8.13), .09, "iron")
        for i in range(6):
            m.beam((.45, -.12, 8.04+.024*i), (-.22-i*.17, s*(1.16-i*.12), 8.69+i*.11),
                   .136-i*.007, "verdigris", 6, tip=.031)
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    MATERIALS[False] = make_material("London Finish", .79, .02)
    for name, value in dict(ashlar="f6e7ce", sand="d9bd92", lead="596272",
                            bronze="414747", verdigris="537368").items():
        COLORS[name] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    for name, make, height, yaw in [("all-souls", all_souls, 27.17, -.486),
                                     ("shaftesbury-fountain", shaftesbury, 19.74, -1.28)]:
        ob = make().finish(name, 12500)
        ob.data.transform(Matrix.Translation((0, 0, height)) @ Matrix.Rotation(yaw, 4, "Z"))
        bpy.context.scene.collection.objects.link(ob)
        ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(OUT / (name+".glb")), use_selection=True,
                                  export_yup=True, export_animations=False)
        ob.select_set(False)
        if name == "shaftesbury-fountain":
            ob.location.x = -18
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"content/urban/three-parks.blend"), compress=True)


if __name__ == "__main__":
    main()
