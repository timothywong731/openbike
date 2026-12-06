"""Build the ride-distance London facade kits in Blender 5.3 (1 unit = 1 m).

The +Y side faces the street. X covers one repeating bay and Z=0 is pavement.
The game fits the bays to the mapped wall, preserving its original roof and depth.
"""
import json
import math
import struct
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from urban import KitMesh, linear

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/frontages"
SOURCE = ROOT / "content/urban/london-frontages.blend"

# The second UV layer stores a finish identifier for the opaque Godot shader.
FINISH = {
    "brick": ("ad6b52", .28), "darkbrick": ("925946", .28), "terra": ("b77451", .28),
    "stone": ("ded0b6", .52), "shadow": ("b9a58d", .52), "cream": ("eee4d0", .52),
    "concrete": ("b7b6ac", .52), "sash": ("eee5d3", 1), "bronze": ("735747", 1),
    "metal": ("717d82", 1), "steel": ("3d4952", 1), "slate": ("4e5e70", 1),
    "iron": ("262c36", 1), "reveal": ("273440", 1), "paint": ("3c5a58", .12),
    "sign": ("4b5048", .04), "awning": ("3c5a58", .16), "glass": ("7193a6", .68), "glasshi": ("a8c1c9", .68),
    "glasslo": ("526b7e", .68), "display": ("dca06a", .82),
    "displayhi": ("f6cb82", .82), "displaylo": ("a47463", .82),
    "cup": ("f9d99d", .82), "bag": ("ba674d", .82),
}


class Bay(KitMesh):
    def __init__(self, width, height, wall):
        super().__init__()
        self.width = width
        self.height = height
        # The opaque backing is recessed behind the surrounds and glazing.
        self.box(0, -.057, -1.65, width, .16, height + 1.641, wall)
        self.box(0, .073, -.17, width-.012, .12, .423, "shadow")

    def band(self, z, h, face, color, inset=.006, back=.012):
        self.box(0, (face+back)/2, z, self.width-inset, face-back, h, color)

    def cut_glass(self, x, z, w, h, front, warm=False):
        a, b = x - w / 2, x + w / 2
        # Broad angular studio reflections. They stay readable without noisy microdetail.
        self.front(front, [(a,z), (b,z), (b,z+h*.41), (a,z+h*.18)],
                   "displaylo" if warm else "glasslo")
        self.front(front, [(a,z+h*.18), (b,z+h*.41), (b,z+h*.72), (a,z+h*.57)],
                   "display" if warm else "glass")
        self.front(front, [(a,z+h*.57), (b,z+h*.72), (b,z+h), (a,z+h)],
                   "displayhi" if warm else "glasshi")

    def sash(self, x, z, w, h, face=.18, frame="sash", cols=2, rows=2, sill=True):
        self.box(x, .05, z-.035, w+.12, .105, h+.07, "reveal")
        self.cut_glass(x, z, w, h, .112)
        for t in (0, 1):
            self.box(x + w * (t - .5), face-.055, z-.045, .057, .11, h+.09, frame)
            self.box(x, face-.058, z + h*t-.026, w-.04, .09, .052, frame)
        for i in range(1, cols):
            self.box(x+w*(i/cols-.5), .139, z+.028, .039, .05, h-.056, frame)
        for i in range(1, rows):
            self.box(x, .15, z+h*i/rows-.019, w-.06, .048, .038, frame)
        if sill:
            self.box(x, face*.56, z-.14, w+.28, face*1.35, .105, "cream", bevel=.018)
            self.box(x, face*.52, z+h+.045, w+.22, face*1.13, .125, "stone", bevel=.014)

    def shop(self, w, h, fabric=None, framed=True):
        self.box(0, .078, .27, w+.16, .155, h-.21, "reveal")
        panes = 3
        step = w/panes
        for i in range(panes):
            x = (i-1)*step
            door = i == 2
            bottom = .27 if door else .52
            self.cut_glass(x, bottom, step-.072, h-bottom, .163, warm=not door)
            if not door:
                # Shallow display silhouettes catch colour through the reflective panels.
                self.box(x, .184, .72, step*.72, .045, .14, "displaylo")
                for j, shade in enumerate(("cup", "bag", "displayhi")):
                    self.box(x+(j-1)*step*.21, .182, .865, step*.14, .06,
                             (.34, .48, .24)[j], shade, bevel=.021)
            else:
                self.box(x + step*.26, .204, 1.15, .12, .08, .045, "bronze", bevel=.015)
        for i in range(panes+1):
            self.box(w*(i/panes-.5), .21, .26, .087 if i in (0,panes) else .055, .155, h-.21,
                     "paint" if framed else "iron")
        self.box(0, .207, h*.76, w-.048, .133, .085, "paint" if framed else "iron")
        self.box(0, .23, .28, w-.05, .13, .13, "paint" if framed else "iron")
        left, right = -(w+.11)/2, (w+.11)/2
        lower, upper = h-.015, h+.525
        fascia = [(left, lower), (right, lower), (right, upper), (left, upper)]
        self.add([(x,y,z) for y in (.065,.395) for x,z in fascia],
                 [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                 ["paint", "sign", "paint", "paint", "paint", "paint"])
        self.box(0, .22, h+.54, w+.19, .40, .125, "stone", bevel=.023)
        if fabric:
            self.profile([
                [(-w*.48,.18,h-.52), (w*.48,.18,h-.52), (w*.48,.81,h-.52), (-w*.48,.81,h-.52)],
                [(-w*.48,.19,h-.032), (w*.48,.19,h-.032), (w*.48,.36,h-.032), (-w*.48,.36,h-.032)],
            ], "awning")
            self.box(0, .786, h-.61, w*.952, .047, .113, "awning")

    def balcony(self, z, width):
        self.box(0, .285, z, width, .55, .145, "cream", bevel=.025)
        self.box(0, .52, z+.79, width-.054, .05, .059, "iron")
        self.box(0, .52, z+.24, width-.07, .034, .04, "iron")
        for i in range(9):
            x = width * .44 * (i/4 - 1)
            self.box(x, .522, z+.136, .029, .028, .655, "iron")

    def pilasters(self, z, h, face, color, size):
        for x in (-self.width / 2 + size*.60, self.width / 2 - size*.60):
            self.box(x,.13,z,size,face,h,color,bevel=.025)
            self.box(x,.15,z+.03,size*1.08,face+.08,.28,"shadow",bevel=.018)
            self.box(x,.17,z+h-.32,size*1.13,face+.11,.23,"cream",bevel=.024)

    def cornice(self, z, dentils=False):
        self.band(z, .09, .21, "shadow")
        self.band(z+.09, .14, .32, "stone")
        self.band(z+.23, .11, .39, "cream")
        self.band(z+.36, .12, .24, "stone")
        if dentils:
            for i in range(7):
                x = self.width * ((i+.5)/7-.5)
                self.box(x,.162,z-.093,.124,.092,.13,"cream",bevel=.014)

    def arch(self, w, spring, r):
        # Segmental stone surround. Radial blocks cast their own shadows over the black fanlight.
        self.box(0,.067,.265,w,.13,spring-.265,"reveal")
        self.cut_glass(0,.46,w-.15,spring-.46,.137,warm=True)
        for x in (-w*.51,0,w*.51):
            self.box(x,.173,.255,.087,.16,spring-.225,"iron")
        self.box(0,.172,spring-.085,w-.04,.152,.118,"bronze")
        self.box(0,.174,2.52,w-.09,.147,.10,"iron")
        self.front(.141, [(-w/2,spring), (w/2,spring)] +
                   [(w/2*math.cos(i*math.pi/12),spring+r*math.sin(i*math.pi/12))
                    for i in range(1,12)], "glasslo")
        for i in range(1, 8):
            angle = i*math.pi/8
            self.beam((0,.166,spring),(w*.485*math.cos(angle),.166,spring+r*.973*math.sin(angle)),
                      .021,"iron",4)
        for i in range(9):
            a, b = math.pi*i/9+.008, math.pi*(i+1)/9-.008
            border = .30 if i != 4 else .41
            points = [(rx*math.cos(t),spring+rz*math.sin(t))
                      for t,rx,rz in ((a,w/2,r),(a,w/2+border,r+border),
                                      (b,w/2+border,r+border),(b,w/2,r))]
            # Wedges on the front plane, with short stone side faces.
            verts = [(x,y,z) for y in (.019,.235 if i != 4 else .29) for x,z in points]
            self.add(verts, [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                     "cream" if i%2 else "stone")
        for side in (-1,1):
            for i in range(7):
                self.box(side*(w/2+.155),.116,.27+i*(spring-.27)/7,.31,.234,(spring-.27)/7-.014,
                         "stone",bevel=.012)

    def finish_object(self, name, material):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        assert not mesh.validate(), name
        # Fix primitive winding once here. Each closed component has outward normals.
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(material)
        colors = mesh.color_attributes.new(name="Finish", type="FLOAT_COLOR", domain="CORNER")
        uv = mesh.uv_layers.new(name="UVMap")
        finish_uv = mesh.uv_layers.new(name="FinishMask")
        mesh.update()
        for face, (finish, _) in zip(mesh.polygons, self.finishes, strict=True):
            rgb, mask = FINISH[finish]
            rgb = tuple(linear(int(rgb[i:i+2],16)/255) for i in (0,2,4))
            # UVs on all planes, in metres. Only fascia faces use normalized atlas coordinates.
            points = [mesh.vertices[v].co for v in face.vertices]
            if finish == "sign":
                left, right = min(v.x for v in points), max(v.x for v in points)
                low, high = min(v.z for v in points), max(v.z for v in points)
            for loop in face.loop_indices:
                p = mesh.vertices[mesh.loops[loop].vertex_index].co
                colors.data[loop].color = (*rgb,1)
                finish_uv.data[loop].uv = (mask,.5)
                axis = max(range(3),key=lambda i: abs(face.normal[i]))
                u, v = ((p.y,p.z),(p.x,p.z),(p.x,p.y))[axis]
                uv.data[loop].uv = ((right-p.x)/(right-left),(p.z-low)/(high-low)) if finish == "sign" \
                    else (u,v)
        mesh.update()
        mesh.calc_loop_triangles()
        assert all(t.area > 1e-8 for t in mesh.loop_triangles)
        assert len(mesh.loop_triangles) <= 2700, (name,len(mesh.loop_triangles))
        return bpy.data.objects.new(name,mesh)


def baker_brick():
    b=Bay(4.5,15.2,"brick")
    b.shop(4.02,3.21,fabric=True)
    b.band(4.06,.17,.24,"stone")
    for z in (4.72,7.84,10.96):
        for x in (-1.10,1.10):
            b.sash(x,z,1.22,1.96 if z < 10 else 1.67,rows=3)
    b.cornice(13.45,True)
    b.band(13.97,1.23,.045,"slate")
    for x in (-1.09,1.09):
        b.sash(x,14.18,.87,.75,frame="sash",cols=2,rows=1,sill=False)
        b.box(x,.13,14.93,1.18,.30,.15,"slate",bevel=.035)
    return b


def baker_arch():
    b=Bay(5.2,17.4,"stone")
    b.arch(3.21,3.05,1.38)
    b.band(4.97,.23,.23,"cream")
    b.pilasters(5.14,9.78,.26,"stone",.41)
    for z in (5.66,9.22,12.58):
        for x in (-1.02,1.02):
            b.sash(x,z,1.49,2.48 if z < 12 else 1.88,frame="bronze",cols=3,rows=3)
    b.balcony(5.41,3.85)
    b.cornice(15.27,True)
    for x in (-1.05,1.05):
        b.sash(x,16.0,1.32,.93,frame="bronze",cols=3,rows=1,sill=False)
    b.band(17.24,.16,.20,"cream")
    return b


def orchard_stone():
    b=Bay(6.6,22.0,"stone")
    b.shop(5.68,4.2,framed=False)
    b.cornice(5.09,True)
    b.pilasters(5.58,13.50,.36,"cream",.71)
    for z in (6.28,10.27,14.33):
        b.sash(0,z,4.26,2.71,face=.24,frame="bronze",cols=5,rows=2)
        b.box(0,.089,z-.56,4.18,.143,.40,"bronze")
    b.cornice(18.83,True)
    b.sash(0,19.71,3.92,1.50,frame="bronze",cols=5,rows=2,sill=False)
    b.band(21.79,.21,.23,"cream")
    return b


def oxford_brick():
    b=Bay(5.25,22.2,"darkbrick")
    b.shop(4.53,4.68,framed=False)
    b.band(5.50,.31,.23,"cream")
    b.pilasters(.258,5.25,.25,"stone",.35)
    for z in (6.63,10.08,13.53,16.93):
        for x in (-1.27,1.27):
            b.sash(x,z,1.54,2.30,frame="sash",cols=3,rows=3)
    b.cornice(20.24)
    b.band(20.82,1.38,.043,"terra")
    for x in (-1.28,1.28):
        b.sash(x,21.13,1.38,.78,frame="bronze",cols=3,rows=1,sill=False)
    return b


def oxford_glass():
    b=Bay(5.0,25.9,"concrete")
    b.shop(4.69,4.74,framed=False)
    for z in (5.98,9.15,12.32,15.49,18.66,21.83):
        b.sash(0,z,4.78,2.69,face=.17,frame="steel",cols=4,rows=2,sill=False)
        b.band(z-.29,.25,.205,"metal")
    b.band(24.77,.5,.24,"metal")
    b.band(25.28,.30,.30,"concrete")
    return b


def marylebone():
    b=Bay(4.42,13.3,"brick")
    b.band(.267,3.173,.095,"stone")
    b.sash(-.93,.84,1.34,1.75,rows=3)
    b.box(.98,.11,.26,1.27,.28,2.58,"cream",bevel=.025)
    b.box(.98,.268,.30,1.02,.16,2.35,"paint",bevel=.025)
    b.box(.99,.31,.31,.93,.12,.17,"bronze",bevel=.016)
    b.box(1.31,.378,1.39,.09,.07,.07,"bronze",bevel=.015)
    for i in range(1,5):
        b.band(2.9-i*.53,.018,.105,"shadow",inset=.016,back=.087)
    for z in (4.09,7.08,10.06):
        for x in (-1.1,1.10):
            b.sash(x,z,1.26,1.92 if z < 10 else 1.47,rows=3)
    b.balcony(3.87,3.78)
    b.cornice(12.54,True)
    return b


MODELS = {
    "baker-brick": baker_brick, "baker-arch": baker_arch, "orchard-stone": orchard_stone,
    "oxford-brick": oxford_brick, "oxford-glass": oxford_glass, "marylebone-terrace": marylebone,
}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.preferences.filepaths.save_version = 0
    material = bpy.data.materials.new("London facade finishes")
    material.diffuse_color = (.55,.46,.39,1)
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    finish = material.node_tree.nodes.new("ShaderNodeVertexColor")
    finish.layer_name = "Finish"
    material.node_tree.links.new(finish.outputs["Color"],bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = .79
    OUT.mkdir(parents=True,exist_ok=True)
    for i,(name,model) in enumerate(MODELS.items()):
        bay = model()
        ob = bay.finish_object(name, material)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        path = OUT / (name + ".glb")
        bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_yup=True,export_animations=False)
        data = path.read_bytes()
        length, = struct.unpack_from("<I",data,12)
        gltf = json.loads(data[20:20+length])
        primitive, = gltf["meshes"][0]["primitives"]
        assert {"COLOR_0","POSITION","TEXCOORD_0","TEXCOORD_1"} <= primitive["attributes"].keys()
        tris = gltf["accessors"][primitive["indices"]]["count"]//3
        assert tris == len(ob.data.loop_triangles)
        print(f"{name}: {tris} tris, {path.stat().st_size} bytes, {bay.width} m x {bay.height} m above pavement")
        ob.select_set(False)
        ob.location.x = i * 8
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "VERTEX"
                area.spaces.active.region_3d.view_distance = 51
                area.spaces.active.region_3d.view_location = (20,0,9)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)


if __name__ == "__main__":
    main()
