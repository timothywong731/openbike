"""Render a turntable sheet of a landmark with its statues in headless Blender 5.3 (art bible section 8, landmark sign-off).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/turntable.py -- <out.png> <glb> [<glb>@x,y,z,yaw,scale ...]

The first GLB is the landmark (a landmark GLB keeps its terrain-datum heights; the ground plane is put under its lowest point).
Each further GLB is placed with its base centre at x, y (metres east and north of the landmark's origin), z (absolute height),
turned yaw degrees about the vertical (0: the statue's front faces south, -90: west) and scaled. Eight 45-degree perspective views
at 22 degrees elevation, the first from the south-west, as a 4 x 2 sheet of 480 px tiles, under review_sheet.py's light and with its
1.8 m figure at the landmark's south-west corner.
"""
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_sheet as rs  # noqa: E402

RES = 480


def place(spec):
    path, _, at = spec.partition("@")
    obs = rs.import_asset(os.path.abspath(path))
    if at:
        x, y, z, yaw, scale = (float(v) for v in at.split(","))
        root = bpy.data.objects.new("Placed", None)
        bpy.context.scene.collection.objects.link(root)
        for ob in obs:
            if ob.parent is None:
                ob.parent = root
        root.location, root.rotation_euler, root.scale = (x, y, z), (0, 0, math.radians(yaw)), (scale,) * 3
    return obs


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(args[0])
    rs.RES = RES
    rs.stage()
    bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = RES
    landmark = place(args[1])
    lo, hi = rs.bounds([o for o in landmark if o.type == "MESH"])   # not the importer's empties (a unit box at the origin)
    ground = bpy.data.objects["Ground"]
    ground.location.z = lo.z + .3       # landmark GLBs reach 0.3-0.5 m below the pavement
    ground.scale = (20, 20, 1)          # past every view's horizon: a landmark is far larger than review_sheet's props
    for spec in args[2:]:
        place(spec)
    people = rs.figure(lo.x - 1, lo.y - 1)
    for p in people:
        p.location.z += lo.z + .3
    sun = bpy.data.objects["Sun"]
    lo, hi = rs.bounds([o for o in bpy.data.objects if o.type == "MESH" and o.name != "Ground"])
    centre, size = (lo + hi) / 2, hi - lo
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.data.lens = 35
    fov = 2 * math.atan(cam.data.sensor_width / (2 * cam.data.lens))
    dist = (size.length / 2) / math.sin(fov / 2) * 1.05
    cam.data.clip_start, cam.data.clip_end = .1, dist * 4
    tiles = []
    for i in range(8):
        az = math.radians(225 - 45 * i)   # from the south-west, going round clockwise seen from above
        d = Vector((math.cos(az) * math.cos(math.radians(22)), math.sin(az) * math.cos(math.radians(22)), math.sin(math.radians(22))))
        # Frame each view on the bounding box as it projects there (a long screen is small end-on, filling the frame side-on).
        right = d.cross(Vector((0, 0, 1))).normalized()
        up = right.cross(d)
        corners = [Vector((x, y, z)) - centre for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        half = max(max(abs(c.dot(right)), abs(c.dot(up))) for c in corners)
        near = max(c.dot(d) for c in corners)
        cam.location = centre + d * min(dist, near + half / math.tan(fov / 2) * 1.08)
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sun.rotation_euler = (d + Vector((0, 0, .6))).normalized().to_track_quat("Z", "Y").to_euler()  # keep the lit side toward the camera
        shot = os.path.join(tempfile.gettempdir(), f"turntable-{os.getpid()}-{i}.png")
        bpy.context.scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(shot, check_existing=False)
        a = np.empty(RES * RES * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(RES, RES, 4))
        bpy.data.images.remove(im)
        os.remove(shot)
    grid = np.empty((2 * RES, 4 * RES, 4), dtype=np.float32)
    for i, a in enumerate(tiles):         # pixel rows run bottom-up: views 1-4 on the top row
        r, c = 1 - i // 4, i % 4
        grid[r * RES:(r + 1) * RES, c * RES:(c + 1) * RES] = a
    im = bpy.data.images.new("Sheet", 4 * RES, 2 * RES, alpha=True)
    im.pixels.foreach_set(grid.ravel())
    im.filepath_raw = out
    im.file_format = "PNG"
    im.save()
    print(f"[turntable] {out}", flush=True)


if __name__ == "__main__":
    main()
