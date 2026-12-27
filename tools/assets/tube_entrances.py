"""London street stairs. The manifest also locates each opening in the terrain shader."""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _lettering import inscription
from city_landmarks import export, lathe, rod
from district_landmarks import PALETTE
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

SITES = json.loads((HERE.parents[1]/"game/assets/manifest/heritage.json").read_bytes())["assets"]


def globe(m, x, y, z):
    lathe(m, x, y, [(z-.08,.085),(z,.123),(z+.07,.088),(z+.12,.12)], "iron", 10)
    lathe(m, x, y, [(z+.099,.074),(z+.165,.147),(z+.31,.169),(z+.415,.116),(z+.44,.062)], "white", 12)
    lathe(m, x, y, [(z+.411,.113),(z+.451,.12),(z+.505,.042),(z+.56,.017)], "bronze", 10)


def stairs(site):
    m = KitMesh()
    oxford = site["station"] == "OXFORD CIRCUS"
    iron = "navy" if oxford else "iron"
    # The 2.46 x 4.36 pavement cut is hidden inside the masonry, including on sloping streets.
    for side in (-1, 1):
        x = 1.343*side
        m.box(x, 0, -2.64, .419, 4.82, 3.067, "sand")
        m.box(x, 0, .39, .468, 4.86, .085, "limestone")
        for j in range(8):
            m.box(side*1.127, 0, -2.3+.315*j, .038, 4.41, .306, "white" if j != 5 else iron)
        for j in range(5):
            y = -2.17+j*1.09
            lathe(m, x, y, [(.433,.066),(.578,.061),(.601,.041),(1.34,.037),(1.38,.061),(1.431,.016)], iron)
        for j in range(24):
            if j%6:
                m.box(x, -2.17+4.36*j/24, .524, .027, .031, .773, iron)
        for z in (.527, 1.285):
            m.box(x, .01, z, .074, 4.46, .059, iron)
        m.box(x, -2.194, -.343, .509, .513, 1.238, "limestone")
        m.box(x, -2.194, .873, .553, .57, .147, "sand")
        lathe(m,x,-2.194,[(.999,.135),(1.086,.14),(1.147,.092),(2.771,.079),
                         (2.84,.117),(2.946,.081),(3.525,.081),(3.611,.124)], iron,12)
        globe(m,x,-2.194,3.62)
        rod(m,(side*1.019,-2.06,.874),(side*1.019,1.936,-1.305),.042,"bronze",8)
        for j in (0,1,2):
            y,z = -2.06+j*1.92,.874-j*1.047
            rod(m,(side*1.019,y,z),(side*1.355,y,z-.22),.035,"iron",6)
    m.box(0,2.268,-2.71,2.46,.311,3.098,"black")
    m.box(0,2.268,.362,2.54,.391,.097,"limestone")
    for i in range(15):
        m.box((i-7)*.173,2.275,.422,.038,.04,.89,iron)
    for z in (.534,1.283):
        m.box(0,2.275,z,2.716,.065,.06,iron)
    m.box(0,-2.27,-.47,2.55,.47,.512,"flint")
    for j in range(14):
        y,z = -1.916+j*.302, -.153-j*.166
        m.box(0,y,z-.242,2.295,.327,.234,"flint" if j<8 else "iron")
        m.box(0,y-.128,z-.044,2.283,.075,.052,"cream" if j<5 else "soot")
    m.box(0,-2.194,2.896,2.738,.185,.615,iron)
    for side in (-1,1):
        m.box(0,-2.194+side*.099,2.958,2.56,.046,.495,"blue" if oxford else "navy")
    inscription(m,site["station"]+" STATION",2.465,-2.317,3.194,"white",font="sans",cap=.225)
    if oxford:
        globe(m,0,-2.194,3.512)
    # Enamel station badge at the far end, readable from either approach.
    for x in (-.255,.255):
        lathe(m,x,2.275,[(.417,.044),(1.32,.037),(2.491,.028)],iron)
    for j in range(24):
        angles = [j*math.tau/24,(j+1)*math.tau/24]
        rod(m,*[(.486*math.cos(a),2.275,2.375+.486*math.sin(a)) for a in angles],.089,"red",8)
    m.box(0,2.275,2.243,1.298,.198,.268,"navy")
    inscription(m,"UNDERGROUND",1.207,2.175,2.375,"white",font="sans",cap=.144)
    start = len(m.verts)
    inscription(m,"UNDERGROUND",1.207,-2.375,2.375,"white",font="sans",cap=.144)
    m.verts[start:] = [(-x,-y,z) for x,y,z in m.verts[start:]]
    m.verts = [(x,y,z+site["ground"]) for x,y,z in m.verts]
    return m


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("Station Stone", .72, .04)
    MATERIALS[True] = make_material("Station Glass", .32, .04)
    for key, value in PALETTE.items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0,2,4))
    for entry in SITES:
        site = entry["site"]
        if "stair_bearing" in site:
            export(entry["name"], stairs(site), 14000, site["stair_bearing"])
