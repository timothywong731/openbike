"""Build the low-poly high-street furniture in Blender 5.3."""
from math import cos, sin, tau
from pathlib import Path
import sys
import math

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from urban import KitMesh, COLORS, MATERIALS, linear, make_material, inspect_glb, ico

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/urban"
SOURCE = ROOT / "content/urban/high-street.blend"

for key, rgb in {
    "slate-planter": "505456", "soil": "53433a", "silver": "a5aaab", "chrome": "6a767b",
    "rubber": "313438", "teal-bike": "267b69", "red-bike": "a64131", "cafe-green": "386450",
    "flowers": "daa95f", "sign-blue": "38536b",
    "garden-wall": "6f5845", "garden-brick": "806551", "garden-worn": "95806a",
}.items():
    COLORS[key] = tuple(linear(int(rgb[i:i+2],16)/255) for i in (0,2,4))


def ellipse(mesh, x, y, z, rx, ry, rz, color, shape):
    verts, faces = shape
    mesh.add([(x+a*rx,y+b*ry,z+c*rz) for a,b,c in verts],faces,color)


def bike(mesh,x,y,z,color):
    radius=.335
    for axle in (x-.52,x+.52):
        for major,tube,paint in ((radius,.023,"rubber"),(radius-.025,.011,"chrome")):
            rings=[
                [(axle+(major+tube*cos(j*tau/6))*cos(i*tau/16),y+tube*sin(j*tau/6),
                  z+radius+(major+tube*cos(j*tau/6))*sin(i*tau/16)) for j in range(6)]
                for i in range(16)]
            faces=[(i*6+j,i*6+(j+1)%6,((i+1)%16)*6+(j+1)%6,((i+1)%16)*6+j)
                   for i in range(16) for j in range(6)]
            mesh.add([p for ring in rings for p in ring],faces,paint)
        mesh.beam((axle,y-.045,z+radius),(axle,y+.045,z+radius),.041,"chrome",8)
        for i in range(8):
            a=i*tau/8
            inside=(axle+.031*cos(a),y,z+radius+.031*sin(a))
            outside=(axle+(radius-.030)*cos(a),y,z+radius+(radius-.030)*sin(a))
            mesh.beam(inside,outside,.007,"silver",4)
    rear=(x-.52,y,z+radius)
    front=(x+.52,y,z+radius)
    crank=(x-.04,y,z+.37)
    seat=(x-.23,y,z+.82)
    head=(x+.34,y,z+.78)
    for a,b in ((rear,crank),(rear,seat),(crank,seat),(crank,head),(seat,head)):
        mesh.beam(a,b,.026,color,6)
    mesh.beam(head,front,.028,"chrome")
    mesh.beam(seat,(seat[0]-.035,y,z+.94),.018,"chrome")
    mesh.box(seat[0]-.042,y,z+.925,.23,.145,.05,"rubber",bevel=.034)
    mesh.beam(head,(x+.39,y,z+.95),.022,"chrome")
    mesh.beam((x+.4,y-.213,z+.95),(x+.4,y+.213,z+.95),.023,"rubber")
    mesh.beam(crank,(crank[0],y+.13,crank[2]-.049),.019,"chrome")
    mesh.box(crank[0],y+.13,crank[2]-.06,.09,.16,.03,"rubber",bevel=.012)


def cycle_stands(mesh):
    for x in (-.95,0,.95):
        line=[(x,.47,.012),(x,.47,.628),(x,.42,.76),(x,.31,.81),(x,-.29,.81),(x,-.42,.76),(x,-.47,.63),(x,-.47,.012)]
        for a,b in zip(line,line[1:]):
            mesh.beam(a,b,.033,"chrome",8)
        for end in (-.47,.47):
            mesh.box(x,end,0,.125,.11,.027,"chrome",bevel=.018)
    # Frames sit beside the middle stands, leaving the raised loops themselves accessible.
    bike(mesh,.19,.34,.023,"teal-bike")
    bike(mesh,-.77,-.34,.023,"red-bike")


def planters(mesh, shape):
    mesh.rectangular(0,0,[(0,.86,.82),(.10,.86,.82),(.66,1.04,.99),(.73,1.05,1.0)],"slate-planter",.07)
    mesh.box(0,0,.717,.88,.85,.025,"soil",bevel=.05)
    for i,(x,y,z,s) in enumerate([(-.18,-.16,.9,.29),(.16,.16,.96,.29),(.05,-.2,1.05,.29),(-.20,.17,1.11,.26),(.17,.08,1.21,.23)]):
        ellipse(mesh,x,y,z,s,s*.85,s*.87,("leaf-shade","leaf-green","leaf-sun")[i%3],shape)
    for x,y,z in [(-.23,-.27,1.05),(.27,.20,1.09),(.204,-.289,1.115),(-.26,.15,1.22),(.14,.02,1.38)]:
        ellipse(mesh,x,y,z,.067,.060,.064,"flowers",shape)


def cafe(mesh):
    mesh.lathe(0,0,[(0,.24),(.08,.24),(.12,.10),(.72,.08),(.76,.38),(.80,.38)],"wood",10)
    mesh.box(0,0,.801,.22,.21,.023,"white",bevel=.027)
    mesh.lathe(.07,.08,[(.819,.051),(.936,.052),(.944,.046)],"ceremonial-blue",8)
    for x,side in [(-.58,-1),(.58,1)]:
        mesh.box(x,0,.43,.38,.38,.064,"wood",bevel=.023)
        for u in (-.14,.14):
            for y in (-.14,.14):
                mesh.box(x+u,y,0,.074,.074,.025,"iron",bevel=.014)
                mesh.beam((x+u,y,.009),(x+u*.88,y*.88,.45),.026,"iron")
        for y in (-.14,.14):
            mesh.beam((x+side*.15,y,.48),(x+side*.18,y,.94),.025,"iron")
        mesh.box(x+side*.175,0,.73,.057,.353,.20,"cafe-green",bevel=.02)


def cable(mesh):
    # Local X spans one metre. Kept very thin but visible against the sky.
    n=12
    rings=[]
    for i in range(n+1):
        x=i/n-.5
        z=.18*x*x*4
        rings.append([(x,.015*cos(j*tau/6),z+.015*sin(j*tau/6)) for j in range(6)])
    mesh.profile(rings,"iron")


def mall_garden_wall(mesh):
    mesh.box(0,0,0,4,.46,2.38,"garden-wall",bevel=.014)
    for i in range(9):
        z=.16+i*.24
        for sign in (-1,1):
            mesh.box(0,sign*.228,z,3.988,.026,.13,"garden-brick" if i%3 else "garden-worn")
    mesh.box(0,0,2.34,3.994,.57,.055,"stone-dark")
    mesh.box(0,0,2.395,3.991,.61,.104,"garden-worn",bevel=.034)
    mesh.box(-1.862,0,.09,.24,.53,2.23,"garden-wall",bevel=.014)


def meadow(mesh, flowering):
    rng = mesh.rng
    for _ in range(63):
        x,y = rng.uniform(-1.03,1.03),rng.uniform(-.74,.74)
        h = rng.uniform(.12,.34)
        for k in range(3):
            a = k * math.tau / 3 + rng.uniform(-.2,.2)
            dx,dy = math.cos(a),math.sin(a)
            ux,uy = -.024*dy,.024*dx
            bx,by = .04*dx,.04*dy
            lean = rng.uniform(.08,.15)
            tint = rng.choice(("leaf-shade","leaf-core","leaf-green","leaf-sun"))
            v = [(x-ux,y-uy,0),(x+ux,y+uy,0),(x+bx+ux*.69,y+by+uy*.69,h*.55),
                 (x+dx*lean,y+dy*lean,h),(x+bx-ux*.69,y+by-uy*.69,h*.55)]
            mesh.add(v,[(0,1,2,4),(2,3,4)],tint)
        if flowering and rng.random() < .38:
            height = h + rng.uniform(.09,.24)
            mesh.beam((x,y,.0),(x+.062,y+.014,height),.012,"leaf-core",4)
            for k in range(5):
                a = k*math.tau/5
                dx,dy = math.cos(a),math.sin(a)
                px,py = x+.062+dx*.043,y+.014+dy*.043
                mesh.add([(x+.062,y+.014,height),(px-dy*.02,py+dx*.02,height+.016),
                          (px+dx*.012,py+dy*.012,height+.027),(px+dy*.02,py-dx*.02,height+.016)],
                         [(3,2,1,0)],rng.choice(("white","tactile-light","yellow")))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.preferences.filepaths.save_version=0
    MATERIALS[False]=make_material("High street finish",.77,.07)
    MATERIALS[True]=make_material("High street glass",.3,.1)
    shape=ico(2)
    for i,(name,model) in enumerate((
        ("cycle-stands",cycle_stands),("street-planter",lambda m: planters(m,shape)),
        ("cafe-table",cafe),("flag-span",cable),
        ("park-meadow",lambda m: meadow(m,False)),("park-wildflowers",lambda m: meadow(m,True)),
        ("mall-garden-wall",mall_garden_wall),
    )):
        geometry=KitMesh()
        model(geometry)
        if name in ("flag-span","cycle-stands","park-wildflowers"):
            floor=min(p[2] for p in geometry.verts)
            geometry.verts=[(x,y,z-floor) for x,y,z in geometry.verts]
        ob=geometry.finish(name,3900)
        import bmesh
        mesh=ob.data
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv=mesh.uv_layers.new(name="FinishCoordinates")
        for face in mesh.polygons:
            axis=max(range(3),key=lambda i: abs(face.normal[i]))
            for loop in face.loop_indices:
                p=mesh.vertices[mesh.loops[loop].vertex_index].co
                uv.data[loop].uv=((p.y,p.z),(p.x,p.z),(p.x,p.y))[axis]
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active=ob
        ob.select_set(True)
        path=OUT/(name+".glb")
        bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_yup=True,export_animations=False)
        inspect_glb(path,ob)
        ob.select_set(False)
        ob.location.x=i*3.2
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.shading.color_type="VERTEX"
                area.spaces.active.region_3d.view_distance=14
                area.spaces.active.region_3d.view_location=(4.8,0,1.1)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)


if __name__=="__main__":
    main()
