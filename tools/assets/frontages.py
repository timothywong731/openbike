"""Build the ride-distance London facade kits in Blender 5.3 (1 unit = 1 m).

The +Y side faces the street. X covers one repeating bay and Z=0 is pavement.
The game fits the bays to the mapped wall, preserving its original roof and depth.

Delivery plan F1: the elevations carry real relief (moulded window architraves under cornice hoods, pediments on the first floor,
keystones on brick, rusticated and banded ground floors, cornices) and a roofline above them: a slate mansard set back behind the
cornice with dormers and a party-wall chimney stack, a stone balustrade, or a coped brick parapet with its stack. Each family's four
elevations split by roofline (two parapets, then two mansards) so a building's bays share one (LondonFacades.Roof picks it from OSM and
the LiDAR); game/assets/manifest/frontages.json lists the families, their files, the height the game fits to the building (the top of
the roofline, chimneys aside) and their sign rows. The roofscape's lead-dome corner turret (Turret, lead-dome-turret.glb) crowns the
Edwardian corner blocks LondonFrontages.Turrets finds; the manifest's "turret" gives its file, height and reach. The bay compositions
predate M11; E8 re-measured them from open references (OSM footprints and storey counts, EA LiDAR eaves and ridge heights, Historic
England list entries and look-only Geograph photographs on Wikimedia Commons) and changed the townhouse (content/urban/SOURCES.md).
"""
import importlib
import json
import math
import struct
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from urban import KitMesh, linear

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "game/assets/models/frontages"
MANIFEST = ROOT / "game/assets/manifest/frontages.json"
SOURCE = ROOT / "content/urban/london-frontages.blend"
TRI_BUDGET = 4500   # art bible: a frontage module's LOD0

# The second UV layer stores a finish identifier for the opaque Godot shader.
FINISH = {
    "honeybrick": ("ac8154", .36), "glazed-green": ("4a6b55", .45), "glazed-oyster": ("d3be96", .46),
    "glazed-oxblood": ("873f41", .47), "tile-blue": ("3d6270", .48), "tile-inset": ("b6ac8a", .49),
    "timber": ("926348", 1), "wine": ("8a454f", 1), "bouquet": ("bd7387", .82), "ink": ("242631", 1), "gold": ("ae854c", 1),
    "room-pane": ("7d99a7", .72), "display-room": ("d7a375", .877), "menu": ("ebdbae", .934),
    "faience": ("7e998b", .58), "sandstone": ("cbad86", .52), "stock": ("aa885c", .28), "brick": ("ad6b52", .28), "darkbrick": ("925946", .28), "terra": ("b77451", .28),
    "stone": ("ded0b6", .52), "shadow": ("b9a58d", .52), "cream": ("eee4d0", .52),
    "concrete": ("b7b6ac", .52), "sash": ("eee5d3", 1), "bronze": ("735747", 1),
    "metal": ("717d82", 1), "steel": ("3d4952", 1), "slate": ("4e5e70", 1),
    "iron": ("262c36", 1), "reveal": ("273440", 1), "paint": ("3c5a58", .12),
    "sign": ("4b5048", .04), "awning": ("3c5a58", .16), "glass": ("7193a6", .68), "glasshi": ("a8c1c9", .68),
    "glasslo": ("526b7e", .68), "display": ("dca06a", .82),
    "displayhi": ("f6cb82", .82), "displaylo": ("a47463", .82),
    "cup": ("f9d99d", .82), "bag": ("ba674d", .82),
    "book": ("446e70", .82), "cloth": ("a84965", .82), "ochre": ("d79736", .82),
    "green": ("708935", .82), "lamp-shade": ("d8b27f", .82), "lamp-bulb": ("ffdb9a", .89),
    "shelf": ("856446", .82), "interior": ("d39a61", .848), "recess": ("92714d", .82),
    "roofslate": ("897f80", 1), "lead": ("b0aeb7", 1),   # the art bible's slate and lead
}
STONE_WALLS = {"stone", "cream", "sandstone", "faience", "glazed-oyster", "shadow"}
BRICK_WALLS = {"brick", "stock", "darkbrick", "honeybrick", "terra"}


class Bay(KitMesh):
    backed = True   # finish_object adds the opaque backing the elevation's surrounds and glazing sit on

    def __init__(self, width, height, wall):
        super().__init__()
        self.width = width
        self.height = height
        self.wall = wall
        # The opaque backing, recessed behind the surrounds and glazing, runs up to the foot of the roofline (finish_object adds it).
        self.foot = height
        self.top = height         # the roofline's top, chimneys aside: the height the game fits to the building
        self.roof_kind = "flat"
        # Window dressings: stone and stucco fronts get moulded architraves under cornice hoods, brick ones gauged arches and keystones.
        self.dress = "architrave" if wall in STONE_WALLS else "keystone" if wall in BRICK_WALLS else None
        self.dressed = []         # architrave footprints (x0, x1, z0, z1): a window crowding its neighbour's keeps a plain lintel
        self.fronts = set()       # the faces front() adds: lone planes, which finish_object keeps facing the street
        self.slots = []           # display props (start face, end face, code): shown()
        self.box(0, .073, -.17, width-.012, .12, .423, "shadow")

    def front(self, y, points, color, sheen=False):
        self.fronts.add(len(self.faces))
        super().front(y, points, color, sheen)

    stagger = 0   # M12's elevations (main sets it): stacked bands step back a millimetre in turn, so no two share an edge (the QA weld)

    def band(self, z, h, face, color, inset=.006, back=.012):
        if self.stagger:
            self.stagger += 1
            back += .001 * (self.stagger % 2)
        self.box(0, (face+back)/2, z, self.width-inset, face-back, h, color)

    def cut_glass(self, x, z, w, h, front, warm=False):
        a, b = x - w / 2, x + w / 2
        # Upper windows reflect the sky gently. Active shop displays are layered into the reveal.
        self.front(front, [(a,z), (b,z), (b,z+h*.36), (a,z+h*.26)],
                   "displaylo" if warm else "glasslo")
        self.front(front, [(a,z+h*.26), (b,z+h*.36), (b,z+h*.67), (a,z+h*.60)],
                   "display" if warm else "glass")
        self.front(front, [(a,z+h*.60), (b,z+h*.67), (b,z+h), (a,z+h)],
                   "displayhi" if warm else "glasshi")

    def sash(self, x, z, w, h, face=.18, frame="sash", cols=2, rows=2, sill=True, lintel=True):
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
            hood = w+.54
            footprint = (x-hood/2, x+hood/2, z-.05, z+h+.6)
            crowded = any(a < footprint[1] and footprint[0] < b and c < footprint[3] and footprint[2] < d for a, b, c, d in self.dressed)
            # Ground-floor windows sit in the rusticated base beside the door: plain lintels there.
            if lintel and self.dress == "architrave" and z >= 2.5 and not crowded:
                self.dressed.append(footprint)
                self.surround(x, z, w, h, face)
            elif lintel:
                self.box(x, face*.52, z+h+.045, w+.22, face*1.13, .125, "stone", bevel=.014)
                if self.dress == "keystone" and w > .7:
                    self.box(x, face*.62, z+h+.01, .19, face*1.2, .30, "stone", bevel=.012)

    def surround(self, x, z, w, h, face):
        """A moulded architrave round a window under a cornice hood; first-floor windows (the piano nobile) get a pediment."""
        j = .13
        for side in (-1, 1):
            self.box(x+side*(w/2+.06+j/2), face*.45, z-.05, j, face*.95, h+.07, "cream")
        self.box(x, face*.45+.004, z+h+.02, w+.12+2*j, face*.95, j, "cream")
        hood = w+.28+2*j   # w+.54, as sash() reserves
        top = z+h+.02+j
        self.box(x, face*.6-.005, top, hood, face*1.3, .13, "stone")   # its back stands clear of a neighbour's lintel
        if 4 <= z < 8 and w >= 1.0:
            y, base, half = face*1.25-.03, top+.13, hood/2-.05
            self.front(y, [(x-half, base), (x+half, base), (x, base+min(.46, hood*.2))], "stone")
            for a, c in (((x-half, y+.025, base), (x, y+.025, base+min(.46, hood*.2))),
                         ((x, y+.025, base+min(.46, hood*.2)), (x+half, y+.025, base))):
                self.beam(a, c, .042, "cream", 4)

    def stack(self, x, y, z0, z1):
        """A party-wall chimney stack from z0 to z1 with a stone cap and three pots."""
        brick = self.wall if self.wall in BRICK_WALLS else "stock"
        self.box(x, y, z0, .78, .62, z1-z0, brick)
        self.box(x, y, z1, .92, .76, .14, "stone", bevel=.02)
        for dx in (-.24, 0, .24):
            self.lathe(x+dx, y, [(z1+.14, .085), (z1+.42, .07), (z1+.48, .095)], "terra", 6)

    def roof(self, kind, foot=None, accent="stone", xs=None, rise=2.3):
        """The roofline above the elevation, from foot (default: the elevation's top): 'mansard' (slate, set back from the cornice
        at 70 degrees, a lead flat, dormers over xs and a party-wall stack), 'parapet' (a stone balustrade on stone and stucco fronts,
        a coped brick parapet and a party-wall stack on brick ones) or 'gable' (the model's own pediment). Sets self.top."""
        foot = self.height if foot is None else foot
        self.foot, self.roof_kind = foot, kind
        width = self.width-.01   # inset from the bay's edges, clear of the backing's and the cornice bands' side faces
        if kind == "mansard":
            d = rise*.36
            back = d+.55
            section = [(.03, foot-.02), (-d, foot+rise), (-back, foot+rise), (-back, foot-.02)]
            self.add([(u, y, z) for u in (-width/2, width/2) for y, z in section],
                     [(0,1,2,3), (7,6,5,4), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)],
                     ["lead", "lead", "roofslate", "lead", "roofslate", "roofslate"])
            if xs is None:
                xs = (-self.width*.245, self.width*.245)
            dw, dh = min(1.0, self.width*.21), min(1.5, rise-.6)
            for x in xs:
                z0 = foot+.28
                self.box(x, -.47, z0, dw, 1.0, dh, "lead")
                self.sash(x, z0+.2, dw-.36, dh-.5, face=.12, rows=2, sill=False, lintel=False)
                self.box(x, -.45, z0+dh, dw+.14, 1.08, .09, "lead", bevel=.02)
                if self.dress == "architrave":
                    base, half = z0+dh+.09, dw/2+.02
                    self.front(.07, [(x-half, base), (x+half, base), (x, base+.32)], accent)
                    for a, c in (((x-half, .095, base), (x, .095, base+.32)), ((x, .095, base+.32), (x+half, .095, base))):
                        self.beam(a, c, .035, "cream", 4)
            self.stack(self.width/2-.55, -back+.3, foot+rise-.6, foot+rise+1.1)
            self.top = foot+rise
        elif kind == "parapet" and self.wall in BRICK_WALLS:
            self.box(0, -.02, foot-.04, width, .30, .98, self.wall)
            self.box(0, -.02, foot+.94, width, .40, .12, "stone", bevel=.02)
            self.stack(self.width/2-.55, -.45, foot+.2, foot+2.3)
            self.top = foot+1.06
        elif kind == "parapet":
            stone = accent if accent in STONE_WALLS else "stone"
            self.box(0, .02, foot-.04, width, .36, .20, stone)
            for px in (-width/2+.2, width/2-.2):
                self.box(px, .02, foot+.16, .34, .38, .88, stone, bevel=.02)
            n = max(3, round((width-.9)/.32))
            for i in range(n):
                self.lathe(-(width/2-.45)+i*(width-.9)/(n-1), .02, [(foot+.16, .062), (foot+.32, .088), (foot+.86, .05)], stone, 4)
            self.box(0, .02, foot+.86, width, .40, .13, "stone", bevel=.02)
            self.top = foot+1.04
        else:
            assert kind in ("gable", "flat"), kind

    def arched_sash(self, x, z, w, h):
        self.sash(x, z, w, h, face=.208, rows=2, lintel=False)
        spring = z+h+.028
        radius = w/2
        self.dressed.append((x-radius-.2, x+radius+.2, z, spring+radius+.2))   # its voussoirs crowd a neighbour's architrave
        arc = [(x+radius*cos, spring+radius*sin) for cos,sin in
               [(math.cos(i*math.pi/12),math.sin(i*math.pi/12)) for i in range(13)]]
        self.front(.106, arc, "glass")
        for i in range(9):
            a=math.pi*i/9
            b=math.pi*(i+1)/9
            points=[(x+r*math.cos(t),spring+r*math.sin(t))
                    for r,t in ((radius-.012,a+.006),(radius+.175,a+.006),
                                (radius+.175,b-.006),(radius-.012,b-.006))]
            self.add([(xx,y,zz) for y in (.019,.139) for xx,zz in points],
                     [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],"terra")
        for a,b in zip(arc,arc[1:]):
            self.beam((a[0],.149,a[1]),(b[0],.149,b[1]),.033,"sash",4)
        self.box(x,.143,spring,.04,.055,radius-.019,"sash")

    def shop_window(self, x, bottom, w, h, display, alternate):
        left,right=x-w/2,x+w/2
        top=bottom+h
        self.front(.033, [(left,bottom),(right,bottom),(right,top),(left,top)], "interior")
        self.front(.047, [(left,top-h*.22),(right,top-h*.22),(right,top),(left,top)], "recess")
        self.box(x,.138,bottom-.012,w,.22,.072,"shelf")
        self.box(x,.133,top-.106,w,.214,.10,"recess")
        self.box(x,.125,top-.38,.025,.035,.28,"bronze")
        self.lathe(x,.125,[(top-.53,.129),(top-.40,.061)],"lamp-shade",8)
        self.lathe(x,.125,[(top-.557,.042),(top-.535,.059),(top-.519,.037)],"lamp-bulb",8)
        if display == "fashion":
            self.fashion(x, bottom+.05, w, top, 3*alternate)
        else:
            for row in range(2):
                rise=bottom+.20+row*h*.24
                self.box(x,.135,rise-.055,w*.93,.202,.065,"shelf")
                for j in range(1,4) if display in ("flowers","records","bakery") else range(5):
                    shade=("book","bag","ochre","cup","green")[(j+row+alternate)%5]
                    xx=x+(j-2)*w*.167
                    hh=.14+((j*3+row+alternate)%5)*.041
                    if display == "produce":
                        self.lathe(xx,.147,[(rise,.041),(rise+.05,.076),(rise+hh*.72,.055)],shade,6)
                    elif display == "flowers":
                        self.lathe(xx,.135,[(rise,.029),(rise+.13,.053)],"terra",6)
                        self.beam((xx,.135,rise+.12),(xx+.026,.14,rise+.31),.015,"green",4)
                        self.lathe(xx+.026,.14,[(rise+.28,.02),(rise+.32,.049),(rise+.36,.019)],shade,6)
                    elif display == "bakery":
                        self.lathe(xx,.135,[(rise,.04),(rise+.035,.072),(rise+.098,.062),(rise+.119,.027)],"ochre",6)
                    elif display == "records":
                        self.box(xx,.131,rise,w*.13,.035,.171,"book" if j%2==0 else shade,bevel=.007)
                        self.box(xx,.151,rise+.075,w*.078,.009,.038,shade)
                    else:
                        self.box(xx,.13,rise,w*.111,.102,hh,shade,bevel=.008)
            self.box(x,.20,bottom+.012,w*.78,.081,.075,"paint")

    @contextmanager
    def shown(self, slot, states):
        """The faces added inside show only in the given states (0-2) of display slot `slot` (0-6). frontages.gdshader rolls one state
        per slot per bay and folds the other states' faces away, so the bays of one elevation dress their windows differently."""
        assert 0 <= slot <= 6 and states and all(0 <= s <= 2 for s in states), (slot, states)   # slot 7 reaches UV2.y 0.25: every state shows
        start = len(self.faces)
        yield
        self.slots.append((start, len(self.faces), 1 + 8*slot + sum(1 << s for s in states)))

    def mannequin(self, x, z, tone, legs="sash", hem=.5):
        """A display figure at life size (1.74 m) whatever the window: legs, a dress or coat from hem up, a head."""
        self.rectangular(x, .12, [(z, .2, .1), (z+.82, .28, .13)], legs)
        self.rectangular(x, .12, [(z+hem, .44 if hem < .7 else .36, .16), (z+.98, .28, .13), (z+1.3, .34, .15), (z+1.46, .40, .13)], tone)
        self.box(x, .12, z+1.44, .16, .17, .3, "sash")

    def fashion(self, x, floor, w, top, slot):
        """A department store's window, after look-only Commons photographs of Selfridges' windows (content/urban/SOURCES.md): a few
        life-size figures and props in a scene, never the same in two windows. Three slots across the window (their spacing follows its
        width, the props do not), each with two alternatives or none, rolled per bay (shown): a figure or a plinth with a bag on the
        left, a figure on a low plinth or a tall plinth with a bag in the middle, a figure or discs hung on a line on the right."""
        tones = ("cloth", "book", "ochre", "wine", "ink")
        sunk = floor - .006   # the other state's props stand 6 mm deeper in the shelf: no coplanar bases where both are kept
        for k, u in enumerate((-.3, 0, .3)):
            cx, tone = x + u*w, tones[(k + slot) % 5]
            if k == 1:
                with self.shown(slot+k, (0, 2)):
                    self.box(cx, .12, floor, .56, .17, .14, "sash")
                    self.mannequin(cx, floor+.12, tone, hem=.75 if slot else .45)
                with self.shown(slot+k, (1,)):
                    self.box(cx, .12, sunk, .4, .13, .866, "sash")
                    self.box(cx+.02, .12, floor+.84, .3, .09, .28, tones[(k + slot + 2) % 5])
                continue
            with self.shown(slot+k, (0,)):
                self.mannequin(cx, floor, tone, legs="ink" if k == 0 else "sash", hem=.75 if k == 0 else .5)
            with self.shown(slot+k, (1,)):
                if k == 0:
                    self.box(cx, .12, sunk, .42, .16, .526, "sash")
                    self.box(cx-.03, .12, floor+.5, .28, .1, .24, "gold" if slot else "bag")
                else:   # discs on a line from the window's head
                    hang = top-.08
                    self.beam((cx, .12, floor+1.5), (cx, .12, hang), .006, "iron", 4)
                    for dz, r in ((1.62, .3), (2.25, .22)):
                        self.beam((cx, .095, floor+dz), (cx, .145, floor+dz), r, tones[(k + slot + 3) % 5], 6)

    def shop(self, w, h, fabric=None, framed=True, display="books"):
        self.box(0, .022, .27, w+.16, .019, h-.21, "reveal")
        panes = 3
        step = w/panes
        for i in range(panes):
            x = (i-1)*step
            door = i == 2
            bottom = .27 if door else .52
            if not door:
                self.shop_window(x,bottom,step-.108,h-bottom,display,i)
            else:
                self.cut_glass(x,bottom,step-.072,h-bottom,.163)
                self.box(x + step*.26, .197, 1.15, .12, .08, .045, "bronze", bevel=.015)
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
        # F3: every painted shopfront carries its awning (the shader winds a third of them in, unit by unit); a store's plate
        # glass has none.
        if fabric or framed:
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

    def arch(self, w, spring, r, x0=0):
        # Segmental stone surround. Radial blocks cast their own shadows over the black fanlight. x0: the door's centre.
        X = (lambda v: v + x0) if x0 else (lambda v: v)
        self.box(X(0),.067,.265,w,.13,spring-.265,"reveal")
        self.cut_glass(X(0),.46,w-.15,spring-.46,.137,warm=True)
        for x in (-w*.51,0,w*.51):
            self.box(X(x),.173,.255,.087,.16,spring-.225,"iron")
        self.box(X(0),.172,spring-.085,w-.04,.152,.118,"bronze")
        self.box(X(0),.188,2.52,w-.09,.147,.10,"iron")
        self.front(.141, [(X(-w/2),spring), (X(w/2),spring)] +
                   [(X(w/2*math.cos(i*math.pi/12)),spring+r*math.sin(i*math.pi/12))
                    for i in range(1,12)], "glasslo")
        for i in range(1, 8):
            angle = i*math.pi/8
            hub = .03 if self.stagger else 0   # M12: the glazing bars start clear of each other (no shared, welded cap)
            self.beam((X(hub*math.cos(angle)),.166,spring+hub*math.sin(angle)),
                      (X(w*.485*math.cos(angle)),.166,spring+r*.973*math.sin(angle)),.021,"iron",4)
        for i in range(9):
            a, b = math.pi*i/9+.008, math.pi*(i+1)/9-.008
            border = .30 if i != 4 else .41
            points = [(rx*math.cos(t),spring+rz*math.sin(t))
                      for t,rx,rz in ((a,w/2,r),(a,w/2+border,r+border),
                                      (b,w/2+border,r+border),(b,w/2,r))]
            # Wedges on the front plane, with short stone side faces.
            verts = [(X(x),y,z) for y in (.019,.235 if i != 4 else .29) for x,z in points]
            self.add(verts, [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                     "cream" if i%2 else "stone")
        for side in (-1,1):
            for i in range(7):
                self.box(X(side*(w/2+.155)),.116,.27+i*(spring-.27)/7,.31,.234,(spring-.27)/7-.014,
                         "stone",bevel=.012)

    def finish_object(self, name, material, weld=False):
        if self.backed:
            self.box(0, -.057, -1.65, self.width, .16, self.foot + 1.641, self.wall)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        assert not mesh.validate(), name
        origin = range(len(self.faces))   # each face's index in self.faces
        # Fix primitive winding once here. Each closed component has outward normals.
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        if weld:   # M12's elevations: parts that meet are joined first, so their windings agree where they touch (the QA gate welds)
            index = bm.faces.layers.int.new("finish")
            for i, f in enumerate(bm.faces):
                f[index] = i
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            origin = [f[index] for f in bm.faces]
            bm.faces.layers.int.remove(index)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        # A lone plane (a pane, a display, a fascia's lettering) faces the street. The recalculation turns about a third of them round
        # (a flat part has no outside), which had hidden the names on half the premises fronts (F3, fixed in M12) and, until wave G,
        # a third of the pre-M12 elevations' panes, whose back faces the game culls.
        bm.normal_update()
        for f, i in zip(bm.faces, origin, strict=True):
            if (i in self.fronts or self.finishes[i][0] == "sign") and f.normal.y < 0:
                f.normal_flip()
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(material)
        colors = mesh.color_attributes.new(name="Finish", type="FLOAT_COLOR", domain="CORNER")
        uv = mesh.uv_layers.new(name="UVMap")
        finish_uv = mesh.uv_layers.new(name="FinishMask")
        mesh.update()
        # A display prop's slot code (shown) rides in the finish UV's v as code/256, under 0.25: frontages.gdshader reads it there.
        code = [0] * len(self.faces)
        for start, end, c in self.slots:
            code[start:end] = [c] * (end - start)
        for face, i in zip(mesh.polygons, origin, strict=True):
            finish = self.finishes[i][0]
            rgb, mask = FINISH[finish]
            rgb = tuple(linear(int(rgb[i:i+2],16)/255) for i in (0,2,4))
            # UVs on all planes, in metres. Only fascia faces use normalized atlas coordinates.
            points = [mesh.vertices[v].co for v in face.vertices]
            use_local_uv = finish in ("sign","interior","room-pane","display-room","menu")
            if use_local_uv:
                left, right = min(v.x for v in points), max(v.x for v in points)
                low, high = min(v.z for v in points), max(v.z for v in points)
            # glTF stores v flipped (1 - v): a display prop's code reaches the GLB and Godot's UV2.y as code / 256
            phase = .5 + .47 * math.sin(left*71.1 + low*26.7) if finish == "room-pane" else 1 - code[i] / 256 if code[i] else .5
            for loop in face.loop_indices:
                p = mesh.vertices[mesh.loops[loop].vertex_index].co
                colors.data[loop].color = (*rgb,1)
                finish_uv.data[loop].uv = (mask,phase)
                axis = max(range(3),key=lambda i: abs(face.normal[i]))
                u, v = ((p.y,p.z),(p.x,p.z),(p.x,p.y))[axis]
                uv.data[loop].uv = ((right-p.x)/(right-left),(p.z-low)/(high-low)) if use_local_uv \
                    else (u,v)
        mesh.update()
        mesh.calc_loop_triangles()
        assert all(t.area > 1e-8 for t in mesh.loop_triangles)
        return bpy.data.objects.new(name,mesh)


class Turret(Bay):
    """F1's lead-dome corner turret for the Edwardian stone, red-brick and terracotta corner blocks of Oxford Street, the Strand,
    Knightsbridge, Piccadilly and Whitehall (LondonFrontages.Turrets places it): an octagonal Portland-stone drum on a moulded plinth,
    a column at each angle and a hooded window in each street face, a cornice and blocking course, then a ribbed lead ogee dome with a
    lantern and a gilt finial. The pivot is the drum's axis on the roofline the game fits to the building's top: the drum's foot
    stands DROP below it inside the corner, and +Y faces out along the corner's bisector. reach: how far it spreads at and below the
    roofline (plinth and columns), which LondonFrontages keeps behind both fronts."""
    SIDES, DRUM, DROP = 8, 2.2, 2.5

    def __init__(self):
        KitMesh.__init__(self)
        self.wall, self.backed, self.dress, self.dressed, self.fronts, self.slots = "stone", False, None, [], set(), []
        self.width = self.height = self.foot = 0
        self.roof_kind = "dome"
        r = self.DRUM
        n, phase = self.SIDES, math.pi / self.SIDES   # a face centred on +Y
        apothem = r * math.cos(phase)
        # Each band takes its lower level's finish: plinth, drum, cornice, blocking course, the dome's ogee, lantern, finial.
        levels = [(-self.DROP, r, "stone"), (-.25, r, "cream"), (-.25, r+.16, "cream"), (.2, r+.16, "cream"), (.2, r, "stone"),
                  (2.1, r, "cream"), (2.1, r+.08, "cream"), (2.25, r+.08, "cream"), (2.38, r+.3, "stone"), (2.55, r+.3, "stone"),
                  (2.55, r+.1, "stone"), (2.95, r+.1, "lead"), (2.95, 2.16, "lead"), (3.3, 2.14, "lead"), (3.75, 1.98, "lead"),
                  (4.2, 1.68, "lead"), (4.6, 1.26, "lead"), (4.9, .86, "lead"), (5.1, .6, "lead"), (5.25, .5, "cream"),
                  (5.25, .56, "cream"), (5.95, .56, "stone"), (5.95, .66, "stone"), (6.05, .66, "lead"), (6.05, .5, "lead"),
                  (6.35, .32, "lead"), (6.5, .14, "gold"), (6.58, .2, "gold"), (6.74, .2, "gold"), (6.82, .1, "gold"),
                  (7.3, .03, "gold")]
        rings = [[(rr*math.cos(phase+a*math.tau/n), rr*math.sin(phase+a*math.tau/n), z) for a in range(n)] for z, rr, _ in levels]
        self.profile(rings, [levels[0][2]] + [f for _, _, f in levels[:-1] for _ in range(n)] + [levels[-1][2]])
        for k in range(n):
            a = phase + k*math.tau/n   # an angle of the drum: a column, and a lead roll up the dome
            x, y = math.cos(a), math.sin(a)
            self.beam(((r+.02)*x, (r+.02)*y, .19), ((r+.02)*x, (r+.02)*y, 2.14), .15, "cream")
            for z0, z1 in ((.15, .32), (1.96, 2.12)):
                self.beam(((r+.02)*x, (r+.02)*y, z0), ((r+.02)*x, (r+.02)*y, z1), .21, "stone")
            dome = [(z, rr) for z, rr, f in levels[12:19]]
            for (z0, r0), (z1, r1) in zip(dome, dome[1:]):
                d = math.hypot(r1-r0, z1-z0)
                ext = .04 / d
                self.beam((r0*x, r0*y, z0), ((r1+(r1-r0)*ext)*x, (r1+(r1-r0)*ext)*y, z1+(z1-z0)*ext), .05, "metal", 4)
        for k in range(5):   # the street half: a hooded window in each face
            a = k*math.pi/4
            self.panel(a, 0, .62, .62, 1.16, apothem-.05, apothem+.015, "reveal")
            for side in (-1, 1):
                self.panel(a, side*(.31+.03), .58, .1, 1.21, apothem-.04, apothem+.08, "cream")
            self.panel(a, 0, 1.76, .82, .14, apothem-.06, apothem+.14, "stone")   # backs apart: no coplanar faces in the drum
            self.panel(a, 0, .44, .76, .11, apothem-.07, apothem+.12, "stone")
        lantern = .56 * math.cos(phase)
        for k in range(n):
            self.panel(phase + (k+.5)*math.tau/n, 0, 5.42, .22, .4, lantern-.03, lantern+.03, "reveal")
        self.top = levels[-1][0]
        self.reach = max(math.hypot(x, y) for x, y, z in self.verts if z <= 1)

    def panel(self, angle, s, z, w, h, r0, r1, finish):
        """A block on the drum's face at angle (radians from +X): centred s along the face, r0-r1 out from the axis, z to z+h."""
        nx, ny = math.cos(angle), math.sin(angle)
        corners = [(r0, s-w/2), (r1, s-w/2), (r1, s+w/2), (r0, s+w/2)]   # anticlockwise from above
        self.profile([[(u*nx - v*ny, u*ny + v*nx, zz) for u, v in corners] for zz in (z, z+h)], finish)


def baker_brick():
    b=Bay(4.5,15.2,"brick")
    b.shop(4.02,3.21,fabric=True,display="produce")
    b.band(4.06,.17,.24,"stone")
    for z in (4.72,7.84,10.96):
        for x in (-1.10,1.10):
            if z < 5:
                b.arched_sash(x,z,1.17,1.78)
            else:
                b.sash(x,z,1.22,1.96 if z < 10 else 1.67,rows=3)
    b.cornice(13.45,True)
    b.roof("mansard",foot=13.93,xs=(-1.10,1.10))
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
    b.roof("mansard",foot=15.75,accent="cream",xs=(-1.02,1.02))
    return b


def orchard_stone():
    b=Bay(6.6,22.0,"stone")
    b.shop(5.68,4.2,framed=False,display="fashion")
    b.cornice(5.09,True)
    b.pilasters(5.58,13.50,.36,"cream",.71)
    for z in (6.28,10.27,14.33):
        b.sash(0,z,4.26,2.71,face=.24,frame="bronze",cols=5,rows=2)
        b.box(0,.089,z-.56,4.18,.143,.40,"bronze")
    b.cornice(18.83,True)
    b.sash(0,19.71,3.92,1.50,frame="bronze",cols=5,rows=2,sill=False)
    b.band(21.79,.21,.23,"cream")
    b.roof("parapet",accent="cream")
    return b


def oxford_brick():
    b=Bay(5.25,22.2,"darkbrick")
    b.shop(4.53,4.68,framed=False,display="fashion")
    b.band(5.50,.31,.23,"cream")
    b.pilasters(.258,5.25,.25,"stone",.35)
    for z in (6.63,10.08,13.53,16.93):
        for x in (-1.27,1.27):
            b.sash(x,z,1.54,2.30,frame="sash",cols=3,rows=3)
    b.cornice(20.24)
    b.roof("mansard",foot=20.72,xs=(-1.27,1.27))
    return b


def oxford_glass():
    b=Bay(5.0,25.9,"concrete")
    b.shop(4.69,4.74,framed=False,display="fashion")
    for z in (5.98,9.15,12.32,15.49,18.66,21.83):
        b.sash(0,z,4.78,2.69,face=.17,frame="steel",cols=4,rows=2,sill=False)
        b.band(z-.29,.25,.205,"metal")
    b.band(24.77,.5,.24,"metal")
    b.band(25.28,.30,.30,"concrete")
    return b


# E8: a townhouse module is one house of the Portman estate's terraces: Gloucester Place's OSM plot frontages run 5.9/7.3/8.0 m
# (quartiles, 136 houses), and its list entries (1066787, 1066788, 1357050: c.1790-1820) give three windows wide, four storeys and
# basement, stock brick over stucco banded rustication, first-floor balconies. Three window bays, the door in the side one.
TOWNHOUSE_W, TOWNHOUSE_X = 7.2, 2.3
# M12: a narrow house (OSM walls under 4.7 m, 0.65 of the townhouse: two-bay houses at terrace ends and in the mews streets) is the
# pre-E8 module, two windows wide with the door beside the ground-floor window, in the townhouse's four elevations.
NARROW_W = 4.42


def marylebone(width=TOWNHOUSE_W):
    narrow = width < TOWNHOUSE_W
    b=Bay(width,13.3,"brick")
    b.band(.267,3.173,.095,"stone")
    for x in (-.93,) if narrow else (-TOWNHOUSE_X,0):
        b.sash(x,.84,1.34,1.75,rows=3)
    door=.98 if narrow else TOWNHOUSE_X
    b.box(door,.11,.26,1.27,.28,2.58,"cream",bevel=.025)
    b.box(door,.268,.30,1.02,.16,2.35,"paint",bevel=.025)
    b.box(door+.01,.31,.31,.93,.12,.17,"bronze",bevel=.016)
    b.box(door+.33,.378,1.39,.09,.07,.07,"bronze",bevel=.015)
    for i in range(1,5):
        b.band(2.9-i*.53,.018,.105,"shadow",inset=.016,back=.087)
    for z in (4.09,7.08,10.06):
        for x in (-1.1,1.1) if narrow else (-TOWNHOUSE_X,0,TOWNHOUSE_X):
            b.sash(x,z,1.26,1.92 if z < 10 else 1.47,rows=3)
    b.balcony(3.87,width-(.64 if narrow else .6))
    b.cornice(12.54,True)
    b.roof("parapet",foot=13.02)
    return b


def projecting_bay():
    b=Bay(4.90,15.65,"brick")
    b.shop(4.45,3.32,display="books")
    b.band(4.10,.14,.26,"stone")
    for z in (4.62,7.77,10.87):
        levels=[(z-.13,2.95,.58),(z-.03,2.85,.61),(z+2.32,2.85,.61),(z+2.45,2.98,.63)]
        b.rectangular(0,.224,levels,"stone",bevel=.18)
        for x in (-.87,0,.87):
            # The central oriel face is divided into tall recessed sash panels.
            b.box(x,.505,z+.191,.72,.07,1.869,"reveal",bevel=.025)
            b.cut_glass(x,z+.20,.638,1.80,.547)
            for u in (-.305,.305):
                b.box(x+u,.560,z+.188,.05,.058,1.845,"sash")
            for h in (.18,1.01,2.014):
                b.box(x,.566,z+h,.575,.051,.041,"sash")
        b.box(0,.26,z+.157,2.79,.511,.13,"cream",bevel=.07)
        b.box(0,.275,z+2.25,2.90,.529,.14,"shadow",bevel=.06)
    b.cornice(13.71,True)
    b.roof("mansard",foot=14.19)
    return b


def arcade_retail():
    b=Bay(6.10,21.8,"stone")
    b.shop(5.47,4.42,framed=False,display="fashion")
    b.cornice(5.13,True)
    b.pilasters(5.64,12.76,.49,"cream",.43)
    for z in (6.2,10.38,14.63):
        b.sash(-1.32,z,1.42,2.64,frame="bronze",cols=2,rows=3)
        b.sash(1.32,z,1.42,2.64,frame="bronze",cols=2,rows=3)
        b.sash(0,z+.05,.88,2.64,frame="bronze",cols=2,rows=3)
        if z < 13:
            b.balcony(z-.31,4.86)
            for x in (-1.35,1.35):
                y=.536
                a=(x-.19,y,z+.2)
                c=(x,y,z+.44)
                d=(x+.19,y,z+.2)
                e=(x,y,z-.015)
                for first,last in ((a,c),(c,d),(d,e),(e,a)):
                    b.beam(first,last,.019,"iron",4)
    b.cornice(18.47,True)
    for x in (-1.64,0,1.64):
        b.sash(x,19.40,1.19,1.53,frame="bronze",cols=2,rows=2,lintel=False)
    b.band(21.54,.21,.23,"cream")
    b.roof("parapet",foot=21.75,accent="cream")
    return b


def nash_terrace():
    b=Bay(4.65,15.7,"cream")
    b.band(.21,3.8,.115,"stone",inset=.014,back=.030)
    for step in (0.28,.65,1.02,1.39,1.76,2.13,2.50,2.87,3.24,3.61):
        b.band(step,.028,.125,"shadow",inset=.021,back=.106)
    b.arch(1.47,2.15,.735)
    b.sash(0,.82,1.27,1.39,face=.25,rows=3,sill=False,lintel=False)
    b.cornice(3.83)
    b.pilasters(4.37,7.23,.37,"cream",.38)
    b.sash(0,4.78,1.77,3.06,face=.21,rows=3)
    b.sash(0,8.74,1.56,2.37,rows=3)
    b.balcony(4.51,3.38)
    b.cornice(11.41,True)
    b.band(12.05,2.15,.075,"stone")
    b.sash(0,12.41,1.42,1.42,rows=2)
    b.cornice(14.20,True)
    b.band(14.79,.66,.14,"cream")
    b.band(15.47,.16,.212,"stone")
    b.roof("parapet",foot=15.63,accent="cream")
    return b


def park_mansion():
    b=Bay(5.3,19.4,"stone")
    b.band(.25,4.15,.13,"shadow",inset=.013,back=.025)
    for step in (0.52,1,1.48,1.96,2.44,2.92,3.40,3.867):
        b.band(step,.03,.135,"stone",inset=.024,back=.117)   # wave G: 6 mm behind the fanlight, now it faces the street
    b.arch(2.4,2.9,1.2)
    for x in (-.6,.6):
        b.sash(x,.9,.88,2.84,face=.24,frame="bronze",rows=3)
    b.cornice(4.46,True)
    b.pilasters(5,9.96,.28,"cream",.42)
    for story in (5.52,9.02,12.38):
        for x in (-1.13,1.13):
            b.sash(x,story,1.48,2.08,rows=3)
        if story < 12:
            b.balcony(story-.28,4.62)
    b.cornice(15.07,True)
    b.roof("mansard",foot=15.55,accent="cream",xs=(-1.13,1.13),rise=2.8)
    return b



def carlton_terrace(pavilion=False):
    b=Bay(5.25,22.3,"stone")
    b.band(.21,5.75,.093,"shadow",inset=.04,back=.009)
    for z in (.64,1.34,2.04,2.74,3.44,4.14,4.84,5.54):
        b.band(z,.046,.128,"stone",inset=.063,back=.080)
    b.arched_sash(0,1.77,2.19,2.47)
    for x in (-1.88,1.88):
        b.box(x,.237,.48,.52,.45,.47,"iron",bevel=.047)
        b.lathe(x,.27,[(.94,.26),(1.04,.21),(4.84,.17),(5.15,.28),(5.31,.27)],"iron",14)
    b.cornice(5.95,True)
    b.balcony(6.43,4.92)
    for x in (-2.03,2.03):
        b.box(x,.212,7.44,.72,.48,.41,"stone",bevel=.044)
        b.lathe(x,.246,[(7.86,.34),(8.05,.27),(16.89,.235),(17.16,.33),
                       (17.40,.41),(17.63,.40)],"cream",16)
        for corner in (-1,1):
            b.box(x+corner*.255,.299,17.29,.17,.24,.25,"cream",bevel=.021)
    b.sash(0,7.77,1.76,3.79,face=.25,rows=3)
    b.arched_sash(0,12.92,1.67,2.84)
    b.cornice(17.68,True)
    b.band(18.20,2.24,.088,"stone",inset=.02,back=.027)
    b.sash(0,18.64,1.21,1.64,rows=2)
    b.cornice(20.76)
    b.band(21.33,.75,.22,"cream",inset=.015,back=.019)
    if not pavilion:
        b.roof("parapet",foot=22.08,accent="cream")
    if pavilion:
        b.roof("gable")
        b.band(22.09,.61,.173,"stone",inset=.012,back=.018)
        b.band(22.71,.19,.28,"cream",inset=.014,back=.015)
        b.front(.075,[(-2.51,22.871),(2.51,22.871),(0,23.96)],"stone")
        for a,c in (((-2.51,.188,22.91),(0,.188,24.04)),((0,.188,24.04),(2.51,.188,22.91))):
            b.beam(a,c,.105,"cream",4)
        b.box(0,.068,23.04,.82,.22,.52,"shadow",bevel=.035)
    return b


def admiralty_office():
    b=Bay(6.0,20.2,"darkbrick")
    b.band(.23,4.41,.094,"shadow",inset=.021,back=.009)
    for z in (.55,1.32,2.11,2.91,3.71):
        b.band(z,.037,.119,"stone",inset=.033,back=.080)
    b.arched_sash(0,1.22,2.43,2.10)
    b.cornice(4.71,True)
    for x in (-2.47,2.47):
        b.box(x,.26,5.34,.38,.35,11.67,"terra")
        for z in (5.33,9.49,13.43,16.71):
            b.box(x,.28,z,.59,.41,.19,"shadow",bevel=.012)
    for z in (5.76,9.83,13.67):
        for x in (-1.14,1.14):
            b.sash(x,z,1.26,2.59-(.29 if z>12 else 0),rows=3)   # Bay.sash adds the keystones
        b.band(z-.29,.095,.15,"stone",inset=.018,back=.025)
    b.cornice(17.18,True)
    b.roof("mansard",foot=17.66,xs=(-1.14,1.14))
    return b


def london_mews():
    b=Bay(4.35,7.4,"stock")
    b.band(.22,.38,.118,"shadow",inset=.031,back=.027)
    b.arch(2.42,2.32,.53)
    for x in (-.658,.658):
        b.box(x,.211,.287,1.215,.107,1.924,"paint",bevel=.019)
        for dx in (-.47,-.28,-.09,.1,.29,.48):
            b.box(x+dx,.270,.36,.025,.02,1.80,"recess")
        b.box(x,.291,.91,1.08,.044,.121,"paint",bevel=.01)
    b.band(3.21,.16,.17,"stone",inset=.022,back=.044)
    b.sash(-.98,3.87,1.09,1.74,rows=3)
    b.sash(.98,3.87,1.09,1.74,rows=3)
    b.cornice(6.31,True)
    b.band(6.88,.35,.17,"stock",inset=.016,back=.019)
    return b


def tudor_court():
    b=Bay(4.6,13.25,"darkbrick")
    b.band(.23,.43,.117,"shadow",inset=.018,back=.026)
    b.band(3.82,.19,.175,"stone",inset=.027,back=.019)
    b.band(7.85,.13,.175,"stone",inset=.027,back=.019)
    for z,w,h in ((.9,2.1,2.36),(4.61,2.36,2.52),(8.64,2.44,2.37)):
        b.sash(0,z,w,h,face=.24,frame="stone",cols=4,rows=3,lintel=False)
        b.box(0,.154,z+h+.077,w+.36,.163,.107,"shadow",bevel=.015)
        for x in (-w/2-.14,w/2+.14):
            b.box(x,.158,z+h-.233,.102,.163,.363,"stone")
    b.cornice(11.71)
    b.band(12.24,.32,.133,"terra",inset=.035,back=.045)
    for x in (-1.71,0,1.71):
        b.box(x,.079,12.52,.62,.141,.56,"darkbrick")
        b.box(x,.086,13.08,.66,.2,.11,"stone")
    return b



def stock_grocer():
    b=Bay(5.15,16.9,"stock")
    b.shop(4.66,3.54,fabric=True,display="produce")
    b.cornice(4.3,True)
    b.pilasters(4.8,7.53,.145,"shadow",.27)
    for x in (-1.22,1.22):
        b.arched_sash(x,5.25,1.23,2.38)
        b.sash(x,9.12,1.23,2.17,rows=3)
    b.band(8.67,.14,.223,"sandstone",inset=.023,back=.018)
    b.cornice(11.948,True)
    b.roof("mansard",foot=12.43,xs=(-1.22,1.22),rise=2.9)
    return b


def edwardian_bay():
    b=Bay(5.32,15.85,"darkbrick")
    b.band(.21,3.52,.092,"shadow",inset=.014,back=.008)
    for z in (.72,1.25,1.78,2.31,2.84,3.37):
        b.band(z,.044,.114,"stone",inset=.033,back=.075)
    b.arch(1.6,2.9,.65)
    b.cornice(3.88)
    for z in (4.72,8.17):
        b.rectangular(0,.292,[(z-.13,3.82,.645),(z+.23,3.72,.651),
                              (z+2.53,3.72,.641),(z+2.69,3.92,.68)],"cream",bevel=.28)
        for x,w in ((-1.11,.85),(0,1.16),(1.11,.85)):
            b.box(x,.603,z+.24,w+.093,.073,2.10,"reveal",bevel=.011)
            b.cut_glass(x,z+.30,w,1.96,.647)
            for dx in (-w/2,0,w/2):
                b.box(x+dx,.662,z+.255,.051,.054,2.043,"sash")
            for h in (.28,.95,1.58,2.27):
                b.box(x,.670,z+h,w-.03,.042,.053,"sash")
        b.box(0,.39,z+.101,3.66,.594,.151,"stone",bevel=.074)
        b.box(0,.412,z+2.45,3.76,.576,.117,"shadow",bevel=.083)
    b.cornice(11.36,True)
    for x in (-1.18,1.18):
        b.sash(x,12.19,1.38,1.87,rows=3)
    b.cornice(14.55)
    b.band(15.09,.34,.19,"shadow",inset=.029,back=.017)
    b.roof("parapet",foot=15.43)
    return b


def terracotta_retail():
    b=Bay(6.48,22.26,"terra")
    b.shop(5.88,4.23,framed=False,display="books")
    b.cornice(5.02,True)
    for z in (5.66,9.12,12.58,16.04):
        b.rectangular(0,.151,[(z,6.451,.285),(z+.25,6.452,.383),
                             (z+2.62,6.456,.381),(z+2.78,6.451,.303)],"terra",bevel=.095)
        for j in range(5):
            x=(j-2)*1.038
            b.box(x,.316,z+.54,1.019,.090,1.76,"reveal")
            b.cut_glass(x,z+.63,.944,1.587,.374)
            b.box(x,.385,z+1.71,.935,.032,.052,"cream")
            for dx in (-.475,0,.475):
                b.box(x+dx,.386,z+.605,.043,.036,1.635,"cream")
        b.band(z+.22,.15,.358,"shadow",inset=.019,back=.22)
        b.band(z+2.59,.18,.373,"cream",inset=.018,back=.264)
    b.band(19.40,.43,.288,"stone",inset=.022,back=.015)
    for x in (-1.66,0,1.66):
        b.sash(x,20.23,1.11,1.20,frame="bronze",rows=2)
    b.band(21.83,.21,.23,"cream",inset=.019,back=.018)
    b.roof("parapet",foot=22.04)
    return b



def shopfront_variant(width, height, wall, ground, floors, roof, accent, bay_type=Bay):
    """Match the companion bay's footprint. Change the elevation and shop program."""
    b=bay_type(width,height,wall)
    b.rows=1+len(floors)
    kind, top, detail=ground
    house=width>=TOWNHOUSE_W   # one house a module (the townhouse): three window bays, the door in the side one
    if kind=="shop":
        b.shop(width*.89,top,fabric=detail in ("produce","flowers","bakery"),framed=detail!="fashion",display=detail)
        b.band(top+.74,.20,.25,accent,back=.018)
    elif kind=="premises":
        b.premises(top,*detail,accent)
    elif kind=="entry":
        b.band(.23,top-.24,.10,"shadow",back=.015)
        if house:
            b.arch(1.32,top-.91,.54,x0=TOWNHOUSE_X)
            for x in (-TOWNHOUSE_X,0):
                b.sash(x,.74,1.26,top*.50,rows=3)
        else:
            b.arch(width*.50,top-.91,.54)
            for side in (-1,1):
                b.sash(side*width*.343,.74,width*.121,top*.50,rows=3)
        b.band(top+.025,.25,.23,accent,back=.018)
    else:
        b.box(0,.104,.28,width*.74,.182,top-.38,"reveal",bevel=.024)
        for side in (-1,1):
            x=side*width*.183
            b.box(x,.217,.34,width*.347,.114,top-.74,"paint",bevel=.027)
            for u in (-.26,-.13,0,.13,.26):
                b.box(x+u,.279,.44,.025,.014,top-1.08,"iron")
            b.box(x,.29,top-1.22,width*.29,.034,.084,"iron",bevel=.009)
        b.band(top+.08,.16,.253,accent,back=.016)

    for z, pitch, form in floors:
        w=width
        h=pitch*.62
        if form=="oriel":
            b.rectangular(0,.235,[(z-.18,w*.66,.53),(z,w*.66,.63),
                                  (z+h+.13,w*.66,.63),(z+h+.30,w*.72,.70)],accent,bevel=.16)
            for x in (-w*.191,0,w*.191):
                b.cut_glass(x,z+.075,w*.154,h-.063,.570)
                b.box(x,.585,z+h*.48,w*.15,.051,.056,"cream")
                b.box(x,.582,z+.08,.046,.048,h-.063,"sash")
        elif form=="ribbon":
            b.sash(0,z,w*.855,h,face=.20,frame="steel",cols=6,rows=2,sill=False)
            b.band(z-.21,.11,.235,accent,back=.017)
        elif form=="venetian":
            b.arched_sash(0,z,w*.34,h*.83)
            for x in (-w*.307,w*.307):
                b.sash(x,z+.045,w*.177,h*.77,frame="bronze",rows=3)
        else:
            xs=(-TOWNHOUSE_X,0,TOWNHOUSE_X) if house else (-w*.245,w*.245) if form!="triplet" else (-w*.303,0,w*.303)
            for x in xs:
                if form=="arched":
                    b.arched_sash(x,z,1.26 if house else w*.252,h*.78)
                else:
                    b.sash(x,z,1.26 if house else w*(.195 if form=="triplet" else .28),h,frame="stone" if form=="triplet" else "sash",rows=3)
        if form=="balcony":
            b.balcony(z-.31,w*.84)
        if form in ("triplet","paired","arched"):
            b.band(z-.32,.095,.193,accent,inset=.025,back=.015)
    if roof in ("mansard","parapet"):
        b.cornice(height-.48)
        b.roof(roof,accent=accent)
        return b
    b.cornice(height-.65)
    if roof=="gable":
        peak=height+.86
        y=.108
        b.front(y,[(-width*.435,height-.18),(width*.435,height-.18),(0,peak)],accent)
        for side in (-1,1):
            b.beam((side*width*.435,y+.027,height-.19),(0,y+.027,peak),.046,"cream",4)
        b.box(0,.066,height-.33,width*.92,.17,.17,accent,bevel=.022)
        b.roof("gable")
    else:
        b.band(height-.15,.24,.161,accent,back=.015)
    return b


# M12: Selfridges, Oxford Street (Grade II*, Historic England list entry 1357436, read through the British Listed Buildings mirror):
# its Oxford Street front's 21 bays over OSM's 155 m. A podium of plate-glass display windows between stone piers; engaged Ionic
# columns three storeys high at the bays' edges (half a column each: neighbouring bays complete them) with three tiers of tripartite
# windows behind and bronze spandrel panels between; architrave, frieze and cornice; an attic of tripartite windows under a bracketed,
# dentilled cornice and a balustraded parapet. No fascia, lettering or figures.
IONIC_W = 7.381


class IonicBay(Bay):
    def half_column(self, edge, y, levels, color, sides=8):
        """Half an engaged column on the bay's edge (edge -1: left, +1: right), its round face into the bay."""
        a0 = math.pi/2 if edge > 0 else -math.pi/2
        x = edge*(self.width/2-.003)   # its flat side clear of the backing's end (the QA gate's 1 mm)
        self.profile([[(x+r*math.cos(a0+math.pi*i/sides), y+r*math.sin(a0+math.pi*i/sides), z) for i in range(sides+1)]
                      for z, r in levels], color)


def oxford_ionic_store():
    w = IONIC_W
    b = IonicBay(w, 24.1, "stone")
    # The podium: plate glass in bronze between the piers of the order.
    for edge in (-1, 1):
        b.box(edge*(w/2-.36), .13, .27, .72, .26, 5.33, "stone", bevel=.02)
    b.shop_window(0, .62, w-1.72, 4.06, "fashion", 1)
    b.box(0, .17, .44, w-1.5, .22, .2, "bronze")
    for x in (-(w-1.62)/2, (w-1.62)/2):
        b.box(x, .17, .5, .1, .22, 4.25, "bronze")
    b.box(0, .17, 4.68, w-1.5, .22, .15, "bronze")
    b.box(0, .12, 4.95, w-1.48, .2, .62, "bronze")   # the clerestory's bronze panel
    b.band(5.6, .52, .34, "stone")
    # The giant order: pedestals, half columns with a little entasis, Ionic capitals (an echinus, the volute on the bay's side, the abacus).
    for edge in (-1, 1):
        x = edge*w/2
        b.box(x-edge*.42, .24, 6.12, .84, .5, .62, "stone", bevel=.02)
        b.half_column(edge, .34, [(6.74, .74), (6.86, .74), (6.92, .66), (7.06, .6), (13.0, .59), (18.36, .52), (18.5, .58)], "stone")
        b.half_column(edge, .34, [(18.5, .6), (18.68, .66)], "cream")
        b.beam((x-edge*.56, .2, 18.62), (x-edge*.56, .98, 18.62), .19, "cream", 8)
        b.box(x-edge*.41, .36, 18.8, .82, 1.4, .16, "stone")
    # Three tiers of tripartite windows between the columns, bronze spandrels between the tiers.
    for z in (7.18, 11.0, 14.82):
        b.sash(0, z, 5.3, 2.9, face=.2, frame="bronze", cols=3, rows=2, sill=False, lintel=False)
        b.box(0, .09, z+2.94, 5.46, .16, .82, "bronze")
    # The entablature: architrave, frieze, a dentilled cornice.
    b.band(18.96, .42, .3, "stone")
    b.band(19.38, .76, .24, "cream")
    b.cornice(20.14, True)
    # The attic: short pilasters over the columns, tripartite windows, a cartouche, the main cornice and the balustrade.
    for edge in (-1, 1):
        b.box(edge*(w/2-.3), .14, 20.62, .6, .26, 3.0, "stone", bevel=.02)
    b.sash(0, 21.12, 4.6, 1.72, face=.18, frame="bronze", cols=3, rows=1, sill=False, lintel=False)
    b.box(0, .12, 23.0, 1.1, .2, .5, "cream", bevel=.06)
    b.cornice(23.62, True)
    b.roof("parapet", accent="stone")
    return b


# Wave G (0.17 review): three families for the heights the kit did not reach, so fewer fronts are stretched or squashed past a storey
# (LondonFrontages.Fits). Composed from open references, look-only: Historic England list entries, OSM storey counts, the EA LiDAR
# eaves and Geograph photographs on Wikimedia Commons (content/urban/SOURCES.md). Each has two parapet (or gable) and two mansard
# elevations of one height a roofline, as the other families.
#
# MansionHotel: the Portland-stone hotel and mansion block of 1900-1935 (The Cumberland at Marble Arch, 1933; the Knightsbridge,
# Bryanston Street and Northumberland Avenue blocks): six storeys over a podium storey, paired windows (architraves on the lower two),
# iron balconettes on the first and sixth, the main cornice, then an attic storey and a balustrade, or a slate mansard. The first of each
# roofline's pair has the shop podium (plate glass between stone piers, as the concept's Oxford Street stone block); the second a
# rusticated hotel or mansion entrance floor (LondonFrontages pins the one the building's shops call for).
HOTEL_W = 6.0
HOTEL_FLOORS = (5.95, 9.15, 12.35, 15.55, 18.75, 21.95)   # six upper storeys of 3.2 m; the main cornice at 25.0


def portland_hotel(shops, roof, giant=False):
    w = HOTEL_W
    b = Bay(w, 25.0, "stone")
    if shops:
        b.shop(w-1.3, 4.3, framed=False, display="records")
        for edge in (-1, 1):
            b.box(edge*(w/2-.31), .12, .25, .6, .24, 4.75, "stone", bevel=.02)   # the piers between the shopfronts
    else:
        b.band(.23, 4.55, .10, "shadow", inset=.016, back=.012)
        for z in (.7, 1.4, 2.1, 2.8, 3.5, 4.2):
            b.band(z, .04, .13, "stone", inset=.03, back=.09)
        b.box(0, .07, .26, 1.7, .14, 3.2, "reveal")
        b.box(0, .18, .3, 1.4, .12, 2.86, "paint", bevel=.02)
        b.box(0, .17, 3.46, 2.3, .26, .3, "cream", bevel=.03)
        for x in (-1.85, 1.85):
            b.sash(x, 1.05, 1.15, 2.4, face=.24, frame="bronze", rows=3, lintel=False)
    b.cornice(5.07, True)
    if giant:
        b.pilasters(8.85, 12.7, .26, "stone", .5)   # the giant order through the second to fifth storeys
    dress = b.dress
    for k, z in enumerate(HOTEL_FLOORS):
        b.dress = dress if k < 2 else None   # architraves on the first two storeys, plain stone lintels above
        for x in (-1.42, 1.42):
            b.sash(x, z, 1.34, 2.25 if k == 0 else 2.0, frame="sash", rows=2)
        if k in (0, 5):
            b.balcony(z-.31, w-.5)
        b.band(z-.39, .07, .17, "stone")   # clear of the podium cornice's top band (5.55)
    b.dress = dress
    b.cornice(25.0, True)
    if roof == "parapet":
        for x in (-1.42, 1.42):
            b.sash(x, 25.75, 1.2, 1.35, frame="sash", rows=1, lintel=False)
        b.band(27.4, .5, .2, "stone")   # under the balustrade's plinth (27.91)
        b.roof("parapet", foot=27.95, accent="cream")
        b.rows = 8
    else:
        b.roof("mansard", foot=25.48, accent="cream", xs=(-1.42, 1.42), rise=2.8)
        b.rows = 7
    return b


# MansionBlock: Marylebone's red-brick mansion flats of 1880-1910 (Portman Mansions, Bickenhall Mansions; the red-brick blocks of
# Gloucester Place, York Street and Glentworth Street): seven storeys of red brick with stone string courses at each floor, a column
# of stone-dressed oriels through the first four floors beside a column of single windows, a stone-faced ground floor with the
# entrance, and a coped parapet, a shaped Dutch gable over the oriel column or a slate mansard.
BLOCK_W = 6.4
BLOCK_FLOORS = (4.4, 7.6, 10.8, 14.0, 17.2, 20.4)


def mansion_block(roof, oriels=True, wall="brick"):
    w = BLOCK_W
    b = Bay(w, 24.94, wall)
    b.band(.22, 3.48, .10, "stone", inset=.016, back=.012)   # the stone-faced ground floor
    for z in (.9, 1.6, 2.3, 3.0):
        b.band(z, .04, .13, "shadow", inset=.03, back=.09)
    b.box(1.75, .08, .26, 1.4, .16, 2.9, "reveal")   # the entrance: a panelled door under a fanlight in a stone surround
    b.box(1.75, .2, .3, 1.1, .09, 2.2, "paint", bevel=.02)
    b.cut_glass(1.75, 2.6, 1.1, .45, .17)
    b.box(1.75, .17, 2.55, 1.1, .06, .06, "sash")   # the fanlight's transom, on which its glass stands
    b.box(1.75, .22, 3.16, 1.7, .3, .26, "cream", bevel=.03)
    b.sash(-1.25, .95, 1.7, 2.2, face=.24, rows=3, lintel=False)
    b.band(3.7, .22, .25, "cream")
    for k, z in enumerate(BLOCK_FLOORS):
        b.band(z-.32, .1, .19, "cream", inset=.024, back=.016)   # a stone string course at each floor's sill line
        b.sash(1.75, z, 1.25, 2.1 if k < 5 else 1.8, rows=3)
        if oriels and k < 4:
            levels = [(z-.18, 3.1, .5), (z-.06, 3.0, .56), (z+2.3, 3.0, .56), (z+2.44, 3.14, .52)]
            b.rectangular(-1.25, .2, levels, wall, bevel=.16)   # its front at y .48
            for x, lw in ((-2.25, .62), (-1.25, 1.06), (-.25, .62)):
                b.box(x, .49, z+.17, lw+.08, .04, 1.98, "reveal")
                b.cut_glass(x, z+.21, lw, 1.86, .513)
                for t in (-.5, .5):   # the sash's sides and transom cross the glass, which stands on them
                    b.box(x+lw*t, .5, z+.18, .05, .04, 1.96, "sash")
                b.box(x, .5, z+1.3, lw, .04, .05, "sash")
            b.box(-1.25, .26, z+.06, 3.1, .58, .1, "stone", bevel=.04)   # the transom band, proud of the oriel's sides
        elif oriels and k == 4:
            b.sash(-1.25, z, 1.6, 2.1, rows=3)
            b.box(-1.25, .28, z-.3, 3.1, .56, .16, "cream", bevel=.03)   # the oriel column's balcony slab
        else:
            for x in (-2.05, -.45):
                if not oriels and k == 0:
                    b.arched_sash(x, z, 1.0, 1.75)   # the first floor's arched windows
                else:
                    b.sash(x, z, 1.0, 2.1 if k < 5 else 1.8, rows=3 if oriels else 2)
    b.cornice(23.45)
    if roof == "parapet":
        b.roof("parapet", foot=23.88)
    elif roof == "gable":
        # A shaped Dutch gable over the oriel column, coped in stone, with a round window; the rest of the bay a coped parapet.
        b.box(1.6, .0, 23.84, 3.2-.012, .28, 1.0, wall)
        b.box(1.6, .0, 24.84, 3.2-.012, .36, .1, "stone", bevel=.02)
        x0, x1, base = -2.95, .45, 23.88
        shape = [(x0, base), (x1, base), (x1, base+1.3), (x1-.35, base+1.3), (x1-.35, base+2.3), (x1-.95, base+3.0),
                 (x0+.95, base+3.0), (x0+.35, base+2.3), (x0+.35, base+1.3), (x0, base+1.3)]
        n = len(shape)
        b.add([(x, y, z) for y in (-.06, .2) for x, z in shape],
              [tuple(range(n)), tuple(reversed(range(n, 2*n)))] + [(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)], wall)
        for (xa, za), (xb, zb) in zip(shape[2:-1], shape[3:]):
            b.beam((xa, .23, za+.04), (xb, .23, zb+.04), .06, "stone", 4)
        b.box(-1.25, .2, base+1.25, .9, .06, .9, "reveal")
        b.cut_glass(-1.25, base+1.3, .8, .8, .232)
        b.box(-1.25, .232, base+1.68, .8, .03, .04, "sash")
        b.box(-1.25, .232, base+1.3, .04, .03, .8, "sash")
        b.roof("gable")
        b.top = 24.94
    else:
        b.roof("mansard", foot=23.88, xs=(-1.25, 1.75))
    b.rows = 7
    return b


# LowShop: the two-storey shop of a Victorian or inter-war parade (8-11 m, where the four-storey shop squashed below 0.55): a shopfront
# with its fascia and awning, one storey of two windows over it, a cornice, and a coped or balustraded parapet or a slate mansard.
LOW_W = 5.0


def low_shop(wall, roof, display, accent="stone"):
    w = LOW_W
    b = Bay(w, 7.2, wall)
    b.shop(w-.5, 3.3, fabric=display in ("produce", "bakery"), display=display)
    b.band(3.98, .2, .24, accent)
    for x in (-1.2, 1.2):
        b.sash(x, 4.55, 1.2, 1.9, rows=3)
    b.cornice(6.75)
    b.roof(roof, foot=7.23, accent=accent, xs=(-1.2, 1.2))
    b.rows = 2
    return b


# Window rows below the roofline of the hand-built elevations (the VARIANTS count theirs).
ROWS = {"stock-grocer": 3, "edwardian-bay": 4, "terracotta-retail": 6, "carlton-terrace": 4, "carlton-pavilion": 4,
        "admiralty-office": 4, "london-mews": 2, "tudor-court": 3, "nash-terrace": 4, "park-mansion": 4, "baker-bay": 4,
        "oxford-arcade": 5, "baker-brick": 4, "baker-arch": 4, "orchard-stone": 5, "oxford-brick": 5, "oxford-glass": 7,
        "marylebone-terrace": 4, "marylebone-narrow-terrace": 4, "oxford-ionic-store": 5}


# Compatible pairs can be substituted on a building or mixed in adjacent units at ride distance.
VARIANTS = {
    "baker-cream-bakery": (4.5,15.2,"stock",("shop",3.21,"bakery"),
        [(4.72,3.10,"arched"),(7.84,3.08,"paired"),(10.96,2.88,"balcony")],"mansard","sandstone"),
    "marylebone-venetian": (5.2,17.4,"stone",("entry",4.94,""),
        [(5.66,3.48,"venetian"),(9.22,3.21,"paired"),(12.58,2.72,"venetian"),(15.85,1.21,"paired")],"parapet","cream"),
    "oxford-beaux-arts": (6.6,22.0,"cream",("shop",4.2,"books"),
        [(6.28,3.64,"venetian"),(10.27,3.64,"triplet"),(14.33,3.64,"balcony"),(19.45,2.06,"triplet")],"parapet","stone"),
    "oxford-polychrome-brick": (5.25,22.2,"brick",("shop",4.68,"records"),
        [(6.63,3.43,"arched"),(10.08,3.43,"paired"),(13.53,3.43,"triplet"),(16.93,3.04,"paired"),(20.64,1.32,"triplet")],"parapet","sandstone"),
    "oxford-smoked-glass": (5.0,25.9,"concrete",("shop",4.74,"fashion"),
        [(5.98,3.06,"ribbon"),(9.15,3.06,"ribbon"),(12.32,3.06,"ribbon"),(15.49,3.06,"ribbon"),
         (18.66,3.06,"ribbon"),(21.83,3.06,"ribbon")],"flat","steel"),
    "marylebone-stock-terrace": (TOWNHOUSE_W,13.3,"stock",("entry",3.57,""),
        [(4.09,2.89,"balcony"),(7.08,2.85,"paired"),(10.06,2.65,"paired")],"mansard","cream"),
    "baker-red-oriel": (4.90,15.65,"darkbrick",("shop",3.32,"flowers"),
        [(4.62,3.05,"oriel"),(7.77,3.05,"oriel"),(10.87,2.71,"arched")],"parapet","sandstone"),
    "oxford-iron-balconies": (6.10,21.8,"sandstone",("shop",4.42,"records"),
        [(6.20,3.85,"balcony"),(10.38,3.85,"venetian"),(14.63,3.17,"balcony"),(19.14,2.62,"triplet")],"parapet","cream"),
    "regents-stucco-pediment": (4.65,15.7,"cream",("entry",3.8,""),
        [(4.78,3.78,"venetian"),(8.74,2.83,"balcony"),(12.35,2.40,"paired")],"parapet","stone"),
    "park-lane-oriel": (5.3,19.4,"stone",("entry",4.48,""),
        [(5.52,3.28,"oriel"),(9.02,3.32,"oriel"),(12.38,2.67,"balcony"),(16.22,2.60,"paired")],"mansard","cream"),
    "carlton-ionic": (5.25,22.3,"cream",("entry",5.91,""),
        [(7.77,4.76,"venetian"),(12.92,4.32,"balcony"),(18.64,2.60,"paired")],"mansard","stone"),
    "carlton-ornate-gable": (5.25,22.3,"stone",("entry",5.91,""),
        [(7.77,4.56,"balcony"),(12.92,4.27,"venetian"),(18.64,2.18,"oriel")],"gable","cream"),
    "whitehall-red-civic": (6.0,20.2,"brick",("entry",4.56,""),
        [(5.76,3.80,"venetian"),(9.83,3.61,"triplet"),(13.67,3.05,"arched"),(17.55,1.76,"paired")],"parapet","cream"),
    "mews-coach-doors": (4.35,7.4,"darkbrick",("coach",3.14,""),
        [(3.88,2.75,"venetian")],"flat","sandstone"),
    "tudor-gabled-court": (4.6,13.25,"darkbrick",("entry",3.71,""),
        [(4.61,3.27,"triplet"),(8.64,3.56,"venetian")],"gable","stone"),
    "marylebone-florist": (5.15,16.9,"darkbrick",("shop",3.54,"flowers"),
        [(5.25,3.50,"balcony"),(9.12,3.21,"arched"),(13.21,2.55,"paired")],"mansard","cream"),
    "edwardian-double-bay": (5.32,15.85,"stock",("entry",3.81,""),
        [(4.72,3.12,"venetian"),(8.17,3.05,"oriel"),(12.19,3.03,"balcony")],"gable","sandstone"),
    "oxford-green-faience": (6.48,22.26,"faience",("shop",4.23,"bakery"),
        [(5.66,3.10,"ribbon"),(9.12,3.10,"venetian"),(12.58,3.10,"ribbon"),
         (16.04,3.10,"triplet"),(20.03,1.89,"paired")],"parapet","stone"),
}



class DetailedBay(Bay):
    def lathe(self, x, y, levels, color, sides=10, sheen=False):
        # The fitted-out shop interiors keep to six-sided turnings: the relief above them shares the 4500-triangle budget.
        super().lathe(x, y, levels, color, min(sides, 6), sheen)

    def cut_glass(self,x,z,w,h,front,warm=False):
        if warm:
            super().cut_glass(x,z,w,h,front,True)
            return
        self.front(front,[(x-w/2,z),(x+w/2,z),(x+w/2,z+h),(x-w/2,z+h)],"room-pane")

    def premises(self,top,trade,layout,finish):
        w=self.width*.91
        door=w*(.28 if layout=="panelled" else .23)
        if layout=="corner":
            openings=[(-w/2,-w/2+door,True),(-w/2+door,w/2,False)]
        else:
            openings=[(-w/2,-door/2,False),(-door/2,door/2,True),(door/2,w/2,False)]
        frame="bronze" if layout=="arcade" else "paint"
        reveal=.13 if layout=="folding" else .20
        self.box(0,.026,.26,w+.04,.032,top-.28,"ink")
        for a,b,entry in openings:
            x=(a+b)/2
            span=b-a
            seat=.48 if not entry else .11
            head=top-.49
            pane=span-.115
            if entry:
                self.box(x,.188,.18,pane,.117,.50 if layout=="panelled" else .17,frame,bevel=.014)
                self.cut_glass(x,.73 if layout=="panelled" else .39,pane,head-(.75 if layout=="panelled" else .42),.236)
                self.box(x+.17,.272,1.086,.034,.034,.245,"bronze",bevel=.006)
                if layout=="panelled":
                    self.box(x,.248,.265,pane*.76,.019,.287,"tile-inset",bevel=.013)
            else:
                self.box(x,.164,.19,span-.075,.32,seat-.19,finish,bevel=.017)
                self.front(.058,[(a+.048,seat),(b-.048,seat),(b-.048,head),(a+.048,head)],"display-room")
                self.display_fitout(x,seat,pane,head,trade)
                if layout in ("panelled","folding"):
                    for i in range(1,3):
                        self.box(a+span*i/3,.285,seat+.012,.039,.096,head-seat-.008,frame)
                if layout=="panelled":
                    self.box(x,.281,head-.275,pane-.012,.116,.040,frame)
                    for i in range(1,4):
                        u=a+span*i/4
                        self.front(.342,[(u-.10,head-.24),(u,head-.34),(u+.10,head-.24),(u,head-.14)],"gold")
                if layout=="arcade":
                    r=pane/2
                    for i in range(1,7):
                        phi=i*math.pi/7
                        self.beam((x,.274,head-.11),(x+r*.94*math.cos(phi),.274,head-.11+r*.43*math.sin(phi)),
                                  .014,"bronze",4)
            self.cut_glass(x,head+.095,pane,.318,reveal+.106)
            self.box(x,.264,head+.023,span-.064,.128,.071,frame,bevel=.009)
        for x in [openings[0][0],*(b for a,b,entry in openings)]:
            trimmed=layout in ("panelled","arcade")
            body=.134 if trimmed else .076
            self.box(x,.180,.21,body,.334,top+.036,finish if trimmed else frame,bevel=.012)
            self.box(x,.219,.23,body+.047,.31,.16,"iron",bevel=.013)
            self.box(x,.274,top-.106,body+.058,.255,.19,"gold" if trimmed else frame,bevel=.013)
        for face,material in ((.312,"paint"),(.348,"sign")):
            self.front(face,[(-w*.50,top+.13),(w*.50,top+.13),(w*.50,top+.50),(-w*.50,top+.50)],material)
        self.box(0,.192,top+.038,w+.20,.398,.081,finish,bevel=.013)
        self.box(0,.196,top+.521,w+.23,.430,.121,"gold" if layout=="panelled" else finish,bevel=.018)
        if layout in ("corner","folding") or trade!="pub":   # F3: a pub keeps its lanterns and baskets instead
            z=top+.017
            self.profile([
                [(-w*.47,.304,z-.49),(w*.47,.304,z-.49),(w*.47,.786,z-.49),(-w*.47,.786,z-.49)],
                [(-w*.47,.322,z-.013),(w*.47,.322,z-.013),(w*.47,.416,z-.013),(-w*.47,.416,z-.013)],
            ],"awning")
            self.box(0,.747,z-.586,w*.936,.067,.109,"awning")
        if trade in ("cafe","bistro","pub","tearoom") and layout!="folding":
            x=-w*.442
            self.box(x,.325,.92,.238,.075,.405,"iron",bevel=.022)
            self.front(.366,[(x-.097,.985),(x+.097,.985),(x+.097,1.279),(x-.097,1.279)],"menu")
        self.band(top+.728,.097,.238,finish,back=.018)

    def display_fitout(self,x,z,w,head,trade):
        if trade=="tailor":
            self.box(x,.169,head-.48,w*.91,.043,.041,"bronze")
            for j in range(3):
                u=x+(j-1)*w*.276
                shoulder=head-.67-.08*(j%2)
                hem=max(z+.28,shoulder-1.10)
                self.beam((u,.163,head-.476),(u,.166,shoulder+.07),.011,"iron",4)
                self.rectangular(u,.190,[(hem,w*.154,.076),(shoulder-.19,w*.187,.093),
                    (shoulder,w*.191,.087),(shoulder+.10,w*.084,.098)],
                    ("wine","book","ochre")[j],bevel=.032)
            return
        if trade in ("cafe","bistro","pub","tearoom"):
            # Recessed table, cups and banquette sit within the facade depth.
            warm=trade in ("bistro","pub")
            h=z+.23*(head-z)
            self.box(x,.087,z+.015,w*.86,.070,h-z+.18,"wine" if warm else "timber",bevel=.026)
            self.box(x,.125,h+.186,w*.88,.100,.071,"bronze",bevel=.012)
            self.box(x,.086,head-.95,w*.45,.041,.33,"reveal",bevel=.014)
            for i in range(3):
                self.box(x,.108,head-.865+i*.061,w*(.27-(i%2)*.07),.007,.014,"cup")
            for shift in (-.24,.24):
                u=x+w*shift
                self.box(u,.114,z+.06,w*.357,.107,.316,"wine" if warm else "tile-inset",bevel=.028)
                self.box(u,.195,z+.452,w*.326,.204,.043,"timber",bevel=.016)
                self.box(u,.187,z+.136,.039,.061,.32,"bronze")
                self.lathe(u,.172,[(head-.485,.074),(head-.446,.087),(head-.345,.038)],"lamp-shade",8)
                self.lathe(u,.172,[(head-.509,.035),(head-.481,.049)],"lamp-bulb",8)
                self.box(u,.171,head-.35,.015,.023,.34,"bronze")
        else:
            for j in range(2):
                h=z+.33+j*.577
                self.box(x,.164,h-.042,w*.89,.182,.056,"timber",bevel=.012)
                for k in (-1,0,1):
                    u=x+k*w*.253
                    if trade in ("florist","market"):
                        self.lathe(u,.179,[(h+.016,.047),(h+.103,.066),(h+.154,.043)],
                                   ("green","ochre","bag")[(k+j)%3],6)
                        if trade=="florist":
                            self.beam((u,.179,h+.145),(u+.035,.183,h+.268),.012,"green",4)
                            self.lathe(u+.035,.183,[(h+.254,.021),(h+.289,.048),(h+.306,.023)],"bouquet",6)
                    else:
                        self.box(u,.177,h+.017,w*.145,.111,.154+((k+j)%3)*.06,
                                 ("wine","book","ochre")[k+1],bevel=.009)


# Two additional elevations per compatible family. Keep the existing wall fit and route placement.
# name, wall finish, entrance/shop trade, storefront layout, trim, upper window sequence, roof
DETAILED_FRONTS = (
    ("baker-cream-bakery", (
        ("baker-tiled-public-house","brick","pub","panelled","glazed-green",("venetian","paired","arched"),"parapet"),
        ("baker-cafe-terrace","honeybrick","cafe","corner","tile-blue",("oriel","balcony","paired"),"parapet"))),
    ("marylebone-venetian", (
        ("marylebone-brasserie","cream","bistro","arcade","glazed-oyster",("triplet","balcony","arched","paired"),"parapet"),
        ("portman-restaurant","sandstone","bistro","folding","tile-blue",("venetian","oriel","triplet","ribbon"),"mansard"))),
    ("oxford-beaux-arts", (
        ("oxford-strand-dining","stone","bistro","arcade","glazed-oyster",("venetian","balcony","triplet","oriel"),"mansard"),
        ("oxford-silk-emporium","cream","tailor","panelled","glazed-oxblood",("triplet","venetian","balcony","ribbon"),"mansard"))),
    ("oxford-polychrome-brick", (
        ("oxford-terracotta-grill","terra","bistro","folding","tile-blue",("ribbon","venetian","triplet","arched","paired"),"parapet"),
        ("oxford-books-arcade","honeybrick","books","panelled","glazed-green",("balcony","arched","paired","oriel","paired"),"mansard"))),
    ("oxford-smoked-glass", (
        ("oxford-modern-plate-glass","concrete","cafe","folding","glazed-oyster",("ribbon","triplet","ribbon","ribbon","triplet","ribbon"),"flat"),
        ("oxford-modernes-fin","faience","tailor","corner","glazed-green",("triplet","ribbon","oriel","ribbon","triplet","ribbon"),"flat"))),
    ("marylebone-stock-terrace", (
        ("marylebone-terrace-fanlight","honeybrick","entry","","cream",("venetian","balcony","paired"),"mansard"),
        ("marylebone-home-oriel","darkbrick","entry","","sandstone",("oriel","oriel","triplet"),"parapet"))),
    ("baker-red-oriel", (
        ("baker-coffee-oriel","brick","cafe","corner","glazed-green",("oriel","venetian","oriel"),"mansard"),
        ("baker-florist-lantern","honeybrick","florist","arcade","glazed-oyster",("triplet","oriel","balcony"),"parapet"))),
    ("oxford-iron-balconies", (
        ("oxford-balcony-tea-room","cream","tearoom","panelled","tile-blue",("balcony","venetian","balcony","triplet"),"mansard"),
        ("oxford-stone-market","stone","market","folding","glazed-green",("oriel","triplet","venetian","paired"),"mansard"))),
    ("regents-stucco-pediment", (
        ("regents-paired-terrace","cream","entry","","cream",("paired","balcony","triplet"),"mansard"),
        ("regents-arched-terrace","stone","entry","","stone",("venetian","venetian","paired"),"mansard"))),
    ("park-lane-oriel", (
        ("park-lane-hotel-entry","sandstone","entry","","cream",("venetian","oriel","triplet","paired"),"parapet"),
        ("park-lane-terrace-flower","honeybrick","entry","","cream",("balcony","arched","balcony","venetian"),"parapet"))),
    ("carlton-ionic", (
        ("carlton-classical-arches","stone","entry","","cream",("venetian","venetian","paired"),"mansard"),
        ("carlton-parapet-balconies","cream","entry","","stone",("balcony","oriel","triplet"),"parapet"))),
    ("carlton-ornate-gable", (
        ("carlton-arched-pavilion","cream","entry","","cream",("oriel","venetian","paired"),"gable"),
        ("carlton-slate-pavilion","sandstone","entry","","cream",("venetian","balcony","oriel"),"mansard"))),
    ("whitehall-red-civic", (
        ("whitehall-terracotta-office","terra","entry","","cream",("triplet","venetian","oriel","paired"),"parapet"),
        ("whitehall-banded-office","honeybrick","entry","","stone",("paired","balcony","triplet","venetian"),"mansard"))),
    ("mews-coach-doors", (
        ("mews-studio-fanlight","honeybrick","coach","","stone",("arched",),"gable"),
        ("mews-brick-coach-house","brick","coach","","iron",("paired",),"mansard"))),
    ("tudor-gabled-court", (
        ("tudor-stone-mullions","honeybrick","entry","","stone",("venetian","triplet"),"parapet"),
        ("tudor-gabled-oriel","darkbrick","entry","","sandstone",("oriel","arched"),"gable"))),
    ("marylebone-florist", (
        ("marylebone-greengrocer","honeybrick","market","corner","glazed-green",("arched","oriel","paired"),"parapet"),
        ("marylebone-flower-rooms","brick","florist","panelled","tile-blue",("triplet","venetian","oriel"),"parapet"))),
    ("edwardian-double-bay", (
        ("edwardian-fanlight-terrace","honeybrick","entry","","stone",("arched","balcony","paired"),"mansard"),
        ("edwardian-stone-oriel","brick","entry","","sandstone",("oriel","triplet","venetian"),"mansard"))),
    ("oxford-green-faience", (
        ("oxford-cream-tile-tearoom","glazed-oyster","tearoom","arcade","glazed-green",("venetian","triplet","balcony","oriel","paired"),"mansard"),
        ("oxford-oxblood-tavern","brick","pub","panelled","glazed-oxblood",("oriel","venetian","ribbon","triplet","paired"),"mansard"))),
)


def detailed_front(companion,recipe,width=None):
    name, wall, trade, layout, accent, forms, roof=recipe
    w,height,_,ground,floors,_,_=VARIANTS[companion]
    width=width or w
    kind=trade if trade in ("entry","coach") else "premises"
    assert len(forms)==len(floors),name
    return shopfront_variant(width,height,wall,(kind,ground[1],(trade,layout)),
                             [(z,pitch,form) for (z,pitch,_),form in zip(floors,forms)],roof,accent,DetailedBay)

MODELS = {
    "stock-grocer": stock_grocer, "edwardian-bay": edwardian_bay, "terracotta-retail": terracotta_retail,
    "carlton-terrace": carlton_terrace, "carlton-pavilion": lambda: carlton_terrace(True),
    "admiralty-office": admiralty_office,
    "london-mews": london_mews, "tudor-court": tudor_court,
    "nash-terrace": nash_terrace, "park-mansion": park_mansion,
    "baker-bay": projecting_bay, "oxford-arcade": arcade_retail,
    "baker-brick": baker_brick, "baker-arch": baker_arch, "orchard-stone": orchard_stone,
    "oxford-brick": oxford_brick, "oxford-glass": oxford_glass, "marylebone-terrace": marylebone,
}
# M12: the narrow house's four elevations and Selfridges' bay (welded before their normals are set: no inconsistent winding).
_FANLIGHT, _HOME_ORIEL = DETAILED_FRONTS[5][1]
M12 = {
    "marylebone-narrow-terrace": lambda: marylebone(NARROW_W),
    "marylebone-narrow-home-oriel": lambda: detailed_front("marylebone-stock-terrace", _HOME_ORIEL, NARROW_W),
    "marylebone-narrow-stock-terrace": lambda: shopfront_variant(NARROW_W, *VARIANTS["marylebone-stock-terrace"][1:]),
    "marylebone-narrow-fanlight": lambda: detailed_front("marylebone-stock-terrace", _FANLIGHT, NARROW_W),
    "oxford-ionic-store": oxford_ionic_store,
}
# Wave G: the tall Portland-stone hotel, Marylebone's red-brick mansion block and the two-storey shop, welded as M12's.
WAVE_G = {
    "portland-hotel": lambda: portland_hotel(True, "parapet"),
    "portland-hotel-entrance": lambda: portland_hotel(False, "parapet", giant=True),
    "portland-hotel-mansard": lambda: portland_hotel(True, "mansard"),
    "portland-hotel-entrance-mansard": lambda: portland_hotel(False, "mansard", giant=True),
    "marylebone-mansion": lambda: mansion_block("parapet"),
    "marylebone-mansion-gable": lambda: mansion_block("gable"),
    "marylebone-mansion-mansard": lambda: mansion_block("mansard"),
    "marylebone-mansion-arched": lambda: mansion_block("mansard", oriels=False, wall="terra"),
    "low-shop-parade": lambda: low_shop("stock", "parapet", "bakery"),
    "low-shop-stucco": lambda: low_shop("cream", "parapet", "fashion", accent="stone"),
    "low-shop-mansard": lambda: low_shop("stock", "mansard", "produce", accent="cream"),
    "low-shop-red-mansard": lambda: low_shop("brick", "mansard", "books"),
}


# The game's bay families (LondonBay) and their four elevations with their sign-atlas rows (frontage_signs.py, eight names a row
# block): for the families with a roofline (LondonFacades.HasRoofline) the two parapets first, then the two mansards.
def west_house(wall, floors, hand=1):
    """One west London plot. Paired gables, deeper stock-brick villas and the stucco terrace."""
    w = 6.6
    h = 3.26 * floors
    b = Bay(w, h, wall)
    b.rows = floors
    door = 1.82 * hand
    b.arch(1.31, 2.32, .43, door)
    b.box(door, .265, .22, 1.24, .047, 2.02, "paint")
    for side in (-1, 1):
        for z in (.43, 1.34):
            b.box(door + side*.276, .293, z, .41, .032, .7, "paint", bevel=.014)
    b.box(door, .301, 1.19, .38, .055, .088, "gold")
    b.box(door, .38, .03, 1.94, .79, .21, "stone", bevel=.05)
    if floors == 4:
        b.sash(-1.17, .73, 1.78, 1.96, rows=3)
        b.pilasters(.25, 2.93, .28, "cream", .32)
        b.cornice(3.2)
        for i in range(1, 4):
            for x in (-1.83, 0, 1.83):
                b.sash(x, i*3.26+.65, 1.12, 2.04 if i == 1 else 1.78, rows=3)
        b.balcony(3.735, 6.47)
        b.cornice(12.58, True)
        b.roof("parapet")
        return b

    x = -1.14 * hand
    for i in range(floors):
        z = i * 3.26
        if i:
            b.sash(door, z+.72, 1.27, 1.82, rows=3)
        if i == 2:
            for dx in (-.85, .85):
                b.sash(x+dx, z+.72, 1.13, 1.82)
            continue
        # Chamfered bay, recessed tripartite lights, white transoms and a projecting cap.
        b.box(x, .46, z+.18, 3.51, 1.01, 2.94, "cream" if i else wall, bevel=.42)
        b.box(x, .49, z+.56, 3.57, 1.09, .15, "stone", bevel=.39)
        b.box(x, .47, z+2.74, 3.60, 1.12, .18, "cream", bevel=.4)
        for j in (-1, 0, 1):
            px = x + .86*j
            b.cut_glass(px, z+.71, .82, 2.03, .973)
            for dz in (.78, 1.65, 2.28, 2.68):
                b.box(px, 1.0, z+dz, .813, .076, .056, "sash")
        for j in (-1.5, -.5, .5, 1.5):
            b.box(x+.86*j, 1.012, z+.70, .084, .10, 2.06, "sash")
        b.box(x, .465, z+2.96, 3.65, 1.17, .20, "slate" if i else "cream", bevel=.44)
    if floors == 2:
        b.band(6.25, .23, .29, "cream")
        b.roof_kind = "gable"
        b.top = h + 1.54
        section = [(.32, 6.49), (-1.96, b.top), (-2.27, b.top), (-2.27, 6.49)]
        b.add([(u, y, z) for u in (-3.29, 3.29) for y, z in section],
              [(0,1,2,3), (7,6,5,4), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)], "slate")
        b.add([(x+u, y, z) for y in (-1.98, .91) for u, z in [(-1.86,6.37),(1.86,6.37),(0,7.92)]],
              [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)], wall)
        for sign in (-1, 1):
            b.beam((x+sign*1.97, .95, 6.32), (x, .95, 7.99), .102, "sash", 4)
        for j in range(-2, 3):
            b.box(x+.16*j, .935, 6.88, .065, .081, .31, "reveal")
        b.stack(2.74*hand, -1.32, 7.02, 8.89)
    else:
        b.cornice(9.34, True)
        b.roof("parapet")
    return b


def parade(wall, display):
    b = Bay(5.1, 4.32, wall)
    b.rows = 1
    b.shop(4.55, 3.03, display=display)
    b.band(3.75, .19, .245, "cream")
    b.band(4.18, .14, .31, "stone")
    return b


WEST = {
    "acton-gable": lambda: west_house("brick", 2),
    "acton-pair": lambda: west_house("terra", 2, -1),
    "ealing-villa": lambda: west_house("stock", 3),
    "holland-stucco": lambda: west_house("cream", 4),
    "bush-parade": lambda: parade("stock", "produce"),
    "vale-parade": lambda: parade("brick", "bakery"),
    "holland-parade": lambda: parade("cream", "books"),
    "gate-parade": lambda: parade("concrete", "fashion"),
}


FAMILIES = {
    "WestHouse": [(name, 8) for name in list(WEST)[:4]],
    "Parade": list(zip(list(WEST)[4:], (8, 16, 48, 32))),
    "BrickShop": [("baker-tiled-public-house", 0), ("baker-cafe-terrace", 8), ("baker-brick", 56), ("baker-cream-bakery", 8)],
    "StoneArch": [("marylebone-venetian", 32), ("marylebone-brasserie", 16), ("baker-arch", 32), ("portman-restaurant", 16)],
    "DepartmentStore": [("orchard-stone", 32), ("oxford-beaux-arts", 40), ("oxford-strand-dining", 16), ("oxford-silk-emporium", 32)],
    "BrickRetail": [("oxford-polychrome-brick", 40), ("oxford-terracotta-grill", 16), ("oxford-brick", 32), ("oxford-books-arcade", 40)],
    "CurtainWall": [("oxford-glass", 32), ("oxford-smoked-glass", 32), ("oxford-modern-plate-glass", 8), ("oxford-modernes-fin", 32)],
    "Townhouse": [("marylebone-terrace", 0), ("marylebone-home-oriel", 0), ("marylebone-stock-terrace", 0),
                  ("marylebone-terrace-fanlight", 0)],
    "NarrowTownhouse": [("marylebone-narrow-terrace", 0), ("marylebone-narrow-home-oriel", 0), ("marylebone-narrow-stock-terrace", 0),
                        ("marylebone-narrow-fanlight", 0)],
    "IonicStore": [("oxford-ionic-store", 32)],
    "OrielTerrace": [("baker-red-oriel", 48), ("baker-florist-lantern", 48), ("baker-bay", 40), ("baker-coffee-oriel", 8)],
    "BalconyRetail": [("oxford-arcade", 32), ("oxford-iron-balconies", 40), ("oxford-balcony-tea-room", 24), ("oxford-stone-market", 56)],
    "NashTerrace": [("nash-terrace", 0), ("regents-stucco-pediment", 0), ("regents-paired-terrace", 0), ("regents-arched-terrace", 0)],
    "ParkMansion": [("park-lane-hotel-entry", 0), ("park-lane-terrace-flower", 0), ("park-mansion", 0), ("park-lane-oriel", 0)],
    "CarltonTerrace": [("carlton-terrace", 0), ("carlton-parapet-balconies", 0), ("carlton-ionic", 0), ("carlton-classical-arches", 0)],
    "CarltonPavilion": [("carlton-pavilion", 0), ("carlton-ornate-gable", 0), ("carlton-arched-pavilion", 0), ("carlton-slate-pavilion", 0)],
    "AdmiraltyOffice": [("whitehall-red-civic", 0), ("whitehall-terracotta-office", 0), ("admiralty-office", 0),
                        ("whitehall-banded-office", 0)],
    "Mews": [("london-mews", 0), ("mews-coach-doors", 0), ("mews-studio-fanlight", 0), ("mews-brick-coach-house", 0)],
    "TudorCourt": [("tudor-court", 0), ("tudor-gabled-court", 0), ("tudor-stone-mullions", 0), ("tudor-gabled-oriel", 0)],
    "StockGrocer": [("marylebone-greengrocer", 56), ("marylebone-flower-rooms", 48), ("stock-grocer", 56), ("marylebone-florist", 48)],
    "EdwardianBay": [("edwardian-bay", 0), ("edwardian-double-bay", 0), ("edwardian-fanlight-terrace", 0), ("edwardian-stone-oriel", 0)],
    "TerracottaRetail": [("terracotta-retail", 40), ("oxford-green-faience", 8), ("oxford-cream-tile-tearoom", 24),
                         ("oxford-oxblood-tavern", 0)],
    "MansionHotel": [("portland-hotel", 32), ("portland-hotel-entrance", 32), ("portland-hotel-mansard", 32),
                     ("portland-hotel-entrance-mansard", 32)],
    "MansionBlock": [("marylebone-mansion", 0), ("marylebone-mansion-gable", 0), ("marylebone-mansion-mansard", 0),
                     ("marylebone-mansion-arched", 0)],
    "LowShop": [("low-shop-parade", 8), ("low-shop-stucco", 32), ("low-shop-mansard", 56), ("low-shop-red-mansard", 40)],
}
OWN_ROOFS = {"WestHouse", "Parade", "CurtainWall", "Mews", "TudorCourt", "CarltonPavilion", "IonicStore"}   # no roofline split (LondonFacades.HasRoofline)
TURRET = "lead-dome-turret"


def collect(directory=HERE):
    """(models, families, own_roofs) of the whole kit: this module's own, then every `_frontages_<wave>.py` of `directory` in sorted
    order (each exposes MODELS {name: builder}, FAMILIES {bay: [(file, sign_base)]} and OWN_ROOFS {bay}, and imports its builders from
    `frontages`). A model or family name used twice raises ValueError. Wave models are built like WEST's: stagger 1 and welded
    (new district families), unlike the turret and the pre-M12 elevations (`legacy` in main)."""
    sys.modules.setdefault("frontages", sys.modules[__name__])   # run as a script, the waves' `from frontages import ...` finds this module
    models = [*MODELS.items(), *((name, lambda args=args: shopfront_variant(*args)) for name,args in VARIANTS.items())]
    models.extend((recipe[0], lambda ref=ref, recipe=recipe: detailed_front(ref, recipe))
                  for ref, pair in DETAILED_FRONTS for recipe in pair)
    models.extend(M12.items())
    models.extend(WAVE_G.items())
    models.extend(WEST.items())
    models.append((TURRET, Turret))
    families, own_roofs = dict(FAMILIES), set(OWN_ROOFS)
    sys.path.insert(0, str(directory))
    try:
        for path in sorted(directory.glob("_frontages_*.py")):
            wave = importlib.import_module(path.stem)
            models.extend(wave.MODELS.items())
            for family, files in wave.FAMILIES.items():
                if family in families:
                    raise ValueError(f"{path.name}: duplicate frontage family {family!r}")
                families[family] = files
            own_roofs |= wave.OWN_ROOFS
    finally:
        sys.path.remove(str(directory))
    names = [name for name, _ in models]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise ValueError(f"duplicate frontage models: {dup}")
    return dict(models), families, own_roofs


def manifest(bays, turret, kit=FAMILIES, own_roofs=OWN_ROOFS):
    """frontages.json from the built bays {name: Bay} and the corner turret: per family its width and, per elevation, the file, the
    height the game fits to the building, the sign row block, the roofline, its storeys (window rows, a mansard's dormers one) and
    its eaves (the roofline's foot: LondonFrontages measures the LiDAR eaves in its storeys); the turret's file, its height above the
    roofline and its reach (LondonFrontages.Turrets keeps it behind both fronts)."""
    families = []
    for family, files in kit.items():
        width = bays[files[0][0]].width
        assert all(bays[f].width == width for f, _ in files), family
        roofs = [bays[f].roof_kind for f, _ in files]
        if family not in own_roofs:
            assert roofs[0] in ("parapet", "gable") and roofs[1] in ("parapet", "gable") and roofs[2:] == ["mansard"] * 2, (family, roofs)
        families.append({"bay": family, "width": width, "files": [
            {"file": f, "height": round(bays[f].top, 3), "sign_base": sign, "roof": bays[f].roof_kind,
             "storeys": bays[f].rows + (bays[f].roof_kind == "mansard"), "eaves": round(bays[f].foot, 3)} for f, sign in files]})
    assert sorted(f for fam in kit.values() for f, _ in fam) == sorted(bays)
    return {"dir": "res://assets/models/frontages/", "families": families,
            "turret": {"file": TURRET, "height": round(turret.top, 3), "reach": round(turret.reach, 3)}}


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
    assert len(MODELS) == len(VARIANTS) == 18 and not set(MODELS) & set(VARIANTS) and set(MODELS) < set(ROWS)
    models, families, own_roofs = collect()
    legacy = {TURRET, *MODELS, *VARIANTS, *(r[0] for _, pair in DETAILED_FRONTS for r in pair)}   # built before M12: no stagger, no weld
    models = models.items()
    bays = {}
    for i,(name,model) in enumerate(models):
        Bay.stagger = weld = int(name not in legacy)
        bay = bays[name] = model()
        bay.rows = getattr(bay, "rows", None) or ROWS.get(name)
        ob = bay.finish_object(name, material, weld=bool(weld))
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
        print(f"{name}: {tris} tris, {path.stat().st_size} bytes, {bay.width} m x {bay.top:.2f} m above pavement ({bay.roof_kind})")
        ob.select_set(False)
        ob.location = (i % 12 * 8, i // 12 * -8, 0)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "VERTEX"
                area.spaces.active.region_3d.view_distance = 51
                area.spaces.active.region_3d.view_location = (20,0,9)
    heavy = {name: len(bpy.data.objects[name].data.loop_triangles) for name in bays
             if len(bpy.data.objects[name].data.loop_triangles) > TRI_BUDGET}
    assert not heavy, f"over the {TRI_BUDGET}-triangle budget: {heavy}"
    turret = bays.pop(TURRET)
    MANIFEST.write_text(json.dumps(manifest(bays, turret, families, own_roofs), indent=1) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)


if __name__ == "__main__":
    main()
