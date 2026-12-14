"""Author original London route landmarks from heritage elevations, in BNG metres."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _edges import edge_near
from park_landmarks import GRAPH, Landmark, bvh, check_ribbon, cornice, write
from wellington import prepare_mesh

# Stone, pale trim, shade, plinth, glass, bronze, light bronze, brick, dark brick,
# slate, sod, water, clay, warm glass.
PALETTE = ("c8b59b ede0c7 9e8d77 aea392 405053 424c41 817a51 "
           "ad6249 814d42 484a52 5e704a 458482 a87b61 80908d")


def site(name, e, n, angle=0):
    m = Landmark(name, (e,n), angle, f"{int(e)//500}_{int(n)//500}", PALETTE)
    for part in ("Brick", "Slate", "Paving", "Water", "Fountain spray"):
        m.parts[part] = ([], [], [])
    return m, m.grade(0,0)


def sash(m, x, y, z, w, h, glass=4, arch=False, bars=2):
    # The projecting trim and separate interior pane leave a shadow line at riding distance.
    m.box(x-w/2-.14,x+w/2+.14,y-.192,y+.275,z-.15,z+h+.16,2)
    m.add([(x-w/2,y-.212,z),(x+w/2,y-.212,z),(x+w/2,y-.212,z+h),(x-w/2,y-.212,z+h)],
          [(0,1,2,3)],glass,"Lantern glass")
    for pos in (-w/2, 0, w/2):
        m.box(x+pos-.034,x+pos+.034,y-.26,y-.17,z,z+h,1)
    for i in range(1,bars+1):
        cross = z+h*i/(bars+1)
        m.box(x-w/2,x+w/2,y-.268,y-.176,cross-.03,cross+.03,1)
    m.box(x-w/2-.24,x+w/2+.24,y-.39,y+.27,z-.16,z-.055,1)
    if arch:
        for i in range(10):
            a,b = i*math.pi/10+.018,(i+1)*math.pi/10-.018
            def arc(r, t):
                return x+r*math.cos(t),z+h+r*.46*math.sin(t)
            m.profile([arc(w/2-.13,a),arc(w/2-.13,b),arc(w/2+.24,b),arc(w/2+.24,a)],
                      y-.26,y+.277,1)
    else:
        m.box(x-w/2-.2,x+w/2+.2,y-.32,y+.269,z+h+.005,z+h+.13,1)


def order(m, x, y, z, top, r, tone=1, part="Stone", sides=16):
    m.rings(x,y,[(z,r*1.35,r*1.35),(z+.18,r*1.35,r*1.35),(z+.34,r,r)],sides,tone,part)
    m.rings(x,y,[(z+.34,r,r),(z+.52,r,r),(top-.56,r*.86,r*.86)],sides,tone,part,True)
    m.rings(x,y,[(top-.57,r*.88,r*.88),(top-.42,r*1.01,r*1.01),
                 (top-.12,r*1.36,r*1.36),(top,r*1.36,r*1.36)],sides,tone,part)


def rail(m, x0, x1, y, z0, z1):
    for up in (.20,.95):
        m.beam((x0,y,z0+up),(x1,y,z1+up),.055,5,"Iron")
    count = math.ceil((x1-x0)/.24)
    for i in range(count+1):
        t = i/count
        x,z = x0+t*(x1-x0),z0+t*(z1-z0)
        m.box(x-.023,x+.023,y-.022,y+.022,z+.12,z+1.06,5,"Iron")
        m.rings(x,y,[(z+1.04,.048,.048),(z+1.16,.007,.007)],4,5,"Iron")


def hip(m,x,y,z,w,d,rise,tone=9):
    a,b=w/2,d/2
    m.add([(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),
           (x-max(.1,a-b*.68),y,z+rise),(x+max(.1,a-b*.68),y,z+rise)],
          [(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)],tone,"Slate")


def apsley():
    # M10 fit to OSM way 120316250 (front bearing 21.05 deg; front and portico centred 0.65 m west of the old origin) and the EA DSM.
    m,_ = site("apsley-house",528380.25,179901.14,21)
    z = m.grade(0,-19.5)   # the front pavement, not the DTM interpolated under the house (1.2 m lower)
    m.box(-15.1,15.1,-13.1,11.8,z-1.6,z+14.9,0)
    for x0,x1 in ((-15.0,-5.0),(8.1,14.4)):   # the rear wings either side of the north court (OSM, and open to the sky in the DSM)
        m.box(x0,x1,11.79,15.7,z-1.2,z+14.5,0)    # DSM: as high as the main block
    for i in range(6):
        h=z+.57+i*.58
        m.box(-15.26,15.26,-13.28,12,h,h+.47,0)
    for story,h,w in ((1.2,2.1,1.3),(5.15,3.8,1.74),(10.67,2.92,1.5)):
        for i in range(-3,4):
            sash(m,i*4.05,-13.34,z+story,w,h,4 if i%3 else 13,story==5.15,bars=2)
        for side in (-1,1):
            # East and west sash bays sit against the return walls.
            for j in range(5 if side < 0 else 2):   # east: the wing covers the rear three bays
                x=side*15.18
                y=-10.4+j*4.7
                m.box(x-.15,x+.15,y-w*.62,y+w*.62,z+story-.13,z+story+h+.16,2)
                xf=x+side*.17
                m.add([(xf,y-w/2,z+story),(xf,y+w/2,z+story),
                       (xf,y+w/2,z+story+h),(xf,y-w/2,z+story+h)],
                      [(0,1,2,3) if side > 0 else (3,2,1,0)],4,"Lantern glass")
                for dy in (-w/2,0,w/2):
                    m.box(xf-.04,xf+.04,y+dy-.04,y+dy+.04,z+story,z+story+h,1)
                for k in (.33,.67):
                    zz=z+story+h*k
                    m.box(xf-.042,xf+.042,y-w/2,y+w/2,zz-.025,zz+.025,1)
    for height, scale in ((.42,.37),(4.38,.42),(9.89,.36),(14.47,1.08)):
        cornice(m,-15.25,15.25,-13.27,11.93,z+height,scale)
    for x0,x1 in ((-15.1,-4.9),(8.0,14.5)):
        cornice(m,x0,x1,11.8,15.72,z+14.35,.65)
    m.box(-15.24,15.24,-13.22,11.95,z+15.2,z+15.72,1)
    hip(m,0,-.8,z+15.39,29,23,2.05)
    for x in (-11.6,-7.3,7.3,11.6):
        m.box(x-.62,x+.62,2.1,3.26,z+15.8,z+17.5,0)      # the stacks' caps level with the DSM's highest returns (37.1-37.6 m)
        m.box(x-.76,x+.76,1.97,3.4,z+17.5,z+17.69,1)
    for x in (-5.85,-2,2,5.85):
        order(m,x,-16,z+.68,z+10.42,.48)
    m.box(-6.86,6.86,-17.15,-12.97,z+10.38,z+11.16,0)
    cornice(m,-6.95,6.95,-17.12,-12.99,z+11.12,.91)
    for x in range(-13,14):
        xx=x*.49
        m.box(xx-.12,xx+.12,-17.18,-16.9,z+11.18,z+11.45,1)
    m.profile([(-7.3,z+11.69),(7.3,z+11.69),(0,z+13.96)],-17.08,-12.96,1)
    m.profile([(-6.16,z+11.87),(6.16,z+11.87),(0,z+13.61)],-17.15,-17.046,0)
    for j in range(5):
        h=z-.6+j*.255
        m.box(-6.68,6.68,-19.05+j*.35,-12.96,h,h+.259,3)
    # The east wing (Wyatt, 1828-9) on OSM's footprint, its parapet a little under the main block's (DSM 17-18 m against 18-20 m).
    m.box(14.3,20.1,-.9,14.7,z-1.4,z+14.6,0)
    cornice(m,14.2,20.25,-1.05,14.85,z+14.15,.6)
    for story,h,w in ((1.2,2.1,1.3),(5.15,3.8,1.74),(10.67,2.92,1.5)):
        sash(m,17.6,-1.14,z+story,w,h,4,story==5.15,bars=2)
        for y in (2.1,6.8,11.5):
            m.box(20.1-.15,20.1+.15,y-w*.62,y+w*.62,z+story-.13,z+story+h+.16,2)
            xf=20.27
            m.add([(xf,y-w/2,z+story),(xf,y+w/2,z+story),(xf,y+w/2,z+story+h),(xf,y-w/2,z+story+h)],[(0,1,2,3)],4,"Lantern glass")
            for dy in (-w/2,0,w/2):
                m.box(xf-.04,xf+.04,y+dy-.04,y+dy+.04,z+story,z+story+h,1)
    # Measured heights: the DSM puts the parapet 18.4 m over the front pavement, where the elevations above stop at 15.7 m, and OSM
    # makes the front 30.9 m, not 30.2: the house scales to both about the pavement (the forecourt railings below keep their size).
    for verts,_,_ in m.parts.values():
        for i,(wx,wy,wz) in enumerate(verts):
            lx,ly = (wx*m.c+wy*m.s)*1.023, -wx*m.s+wy*m.c
            verts[i] = (lx*m.c-ly*m.s, lx*m.s+ly*m.c, z+(wz-z)*1.17)
    for x0,x1 in ((-15.5,-8.5),(8.5,15.5)):
        y=-20.05
        rail(m,x0,x1,y,m.grade(x0,y),m.grade(x1,y))
        for x in (x0,x1):
            base=m.grade(x,y)-.12
            m.box(x-.34,x+.34,y-.35,y+.35,base,base+1.33,0)
            m.box(x-.43,x+.43,y-.44,y+.44,base+1.33,base+1.5,1)
    return m


def serpentine(south):
    m,z = site("serpentine-south" if south else "serpentine-north",
               526761 if south else 527008.5,179994 if south else 180269,-22 if south else -25)
    w,d,h,wall = (12.2,14.9,5.25,7) if south else (12.9,15.1,5.75,0)
    part = "Brick"
    m.box(-w,w,-d,d,z-1.2,z+h,wall,part)
    for x in (-w+.35,w-.35):
        m.box(x-.32,x+.32,-d-.13,-d+.07,z+.21,z+h-.042,8 if south else 2,part)
    for x in (-w+2.35,-w+6.6,0,w-6.6,w-2.35):
        sash(m,x,-d-.055,z+(.44 if abs(x)<.1 else 1.08),2.17,3.48 if abs(x)<.1 else 2.67,13,True)
    for side in (-1,1):
        for j in range(6):
            yy=-d+2.4+j*(d-2.4)/2.5
            m.box(side*w-.08,side*w+.08,yy-.94,yy+.94,z+1.03,z+3.91,2)
            xx=side*(w+.10)
            m.box(xx-.018,xx+.018,yy-.81,yy+.81,z+1.19,z+3.73,4,"Lantern glass")
            for dy in (-.81,0,.81):
                m.box(xx-.04,xx+.04,yy+dy-.035,yy+dy+.035,z+1.13,z+3.8,1)
            for hi in (1.21,2.41,3.71):
                m.box(xx-.06,xx+.06,yy-.87,yy+.87,z+hi,z+hi+.057,1)
    cornice(m,-w,w,-d,d,z+h-.29,.46)
    hip(m,0,0,z+h,2*w+.8,2*d+.85,3.6 if south else 2.1)
    for x in (-w+2.25,w-2.25):
        m.box(x-.57,x+.57,3.32,4.52,z+h-.4,z+h+3.95,wall,part)
        m.box(x-.69,x+.69,3.2,4.64,z+h+3.95,z+h+4.12,1)
    if south:
        m.rings(0,0,[(z+7.86,1.42,1.42),(z+9.36,1.42,1.42),(z+9.5,1.19,1.19)],8,1)
        m.rings(0,0,[(z+9.44,.95,.95),(z+11.45,.95,.95)],12,4,"Lantern glass")
        for i in range(8):
            a=i*math.tau/8
            order(m,1.02*math.cos(a),1.02*math.sin(a),z+9.42,z+11.56,.105)
        m.rings(0,0,[(z+11.54,1.34,1.34),(z+11.81,1.35,1.35),
                     (z+12.08,1.19,1.19),(z+12.61,.62,.62),(z+12.86,.13,.13)],16,9,"Slate")
        m.oval(0,0,z+13.04,.19,.19,.28,6,"Iron")
        for x in (-7.8,7.8):
            hip(m,x,-d+1.75,z+h-.86,7,5.8,1.73)
        for x in (-1.88,1.88):
            order(m,x,-d-1.35,z-.13,z+4.48,.16)
        m.profile([(-2.39,z+4.41),(2.39,z+4.41),(0,z+5.73)],-d-1.57,-d+.56,1)
        for i in range(3):
            m.box(-2.56,2.56,-d-2+i*.23,-d+.23,z-.43+i*.24,z-.22+i*.24,3,"Paving")
    else:
        # The lightweight extension is distinct from the Magazine's pitched slate roof.
        x0,y0=-21.8,1.55
        m.rings(x0,y0,[(z-1.1,10.6,12.9),(z+.17,10.6,12.9)],28,3,"Paving")
        m.rings(x0,y0,[(z+.15,9.95,12.4),(z+3.72,9.95,12.4)],28,13,"Lantern glass")
        for i in range(28):
            a=i*math.tau/28
            x,y=x0+9.97*math.cos(a),y0+12.42*math.sin(a)
            m.beam((x,y,z+.17),(x,y,z+3.71),.079,5,"Iron")
        rings=[]
        faces=[]
        count=48
        for step in range(1,9):
            r=step/8
            for i in range(count):
                a=i*math.tau/count
                shape=1+.1*math.cos(3*a+.8)
                top=z+4.1+(1-r)*.94+2.95*r**2*(.5+.5*math.cos(3*a+.8))
                rings.append((x0+11.45*r*shape*math.cos(a),y0+13.65*r*shape*math.sin(a),top))
        for start in range(0,7*count,count):
            for i in range(count):
                j=(i+1)%count
                faces.append((start+i,start+count+i,start+count+j,start+j))
        # Join the apex with a fan to avoid collapsed quads at the origin.
        apex=len(rings)
        rings.append((x0,y0,z+5.04))
        faces.extend((apex,i,(i+1)%count) for i in range(count))
        m.add(rings,faces,1)
        for i in range(0,count,4):
            x,y,top=rings[7*count+i]
            m.beam((x0+(x-x0)*.77,y0+(y-y0)*.78,z+.17),(x,y,top),.095,1,"Iron")
    return m


# Serpentine Bridge (M11 rebuild, hyde-west; M12 relaid on its banks). Plan: OSM's five parallel bridge ways (161783490
# carriageway at the model's y 0, 174625711 footway +3.9, 574792157 cycleway -4.8, 419720394 bridleway -8.3, 161783987 footway
# -11.4) and the EA 1 m DSM: the deck 17.5 m between its faces (west +5.6, east -11.9). Along the deck (x, metres from the origin
# to the north-north-east): the LiDAR and OSM's lake put the banks at -45.4 and +39.5, OSM's tunnel footways (186647531,
# 161784850), the bank paths through the footway arches, cross at -49.1 and +44.85, and its bridge ways end at -56 and +50.
# Elevation: Historic England 1217600 (five segmental arches, "2 semicircular footways, separated from others by projecting
# pilaster-buttresses", semicircular cutwaters, a console cornice and a balustrade with dies). The five equal arches span the lake bank
# to bank (rise/span 0.2, as the look-only Commons photographs show), their outer springings 2 m inside the water's edge so the game
# terrain's rise to the road beyond the water stays inside the abutments; the footway arches stand on the banks, symmetric about the
# lake's centre (-3 +/- 47.85) as Rennie's bridge is, each between two pilaster-buttresses 0.9 m off its opening (wave G; before, the
# inner one stood at the river arch's springing). They spring at 16.45 m (wave G; 16.1 before), so with the ground under the deck at
# the LiDAR DTM (15.4-16.5 m OD) the crown keeps 2-2.5 m of headroom over the bank paths. Decision (realism): OSM's hand-traced
# tunnels are within 2 m of them (the north one on its axis, the south one crossing the centreline at -49.12, on the south arch's
# jamb, 1.7 m off its axis), and no walker uses the under-deck path because FootpathNet cuts it at the ridden road, so the arches stay
# symmetric.
# The deck stays at the game road's datum (19.26 m; the DSM reads 20.3) so the ridden road meets it; the lake is the world's water.
BRIDGE_FACES = (-11.9, 5.6)
BRIDGE_PITCH = 16.58                                # 14.68 m spans on 1.9 m piers
BRIDGE_ARCHES = tuple(round(-3.0+k*BRIDGE_PITCH, 2) for k in range(-2, 3))   # centred 3 m south of the origin, on the lake
BRIDGE_DRY = (-50.85, 44.85)                        # the footway arches' axes, on the banks (OSM's south tunnel 1.7 m off -50.85)
BRIDGE_ENDS = (-56.05, 50.05)                       # 5.2 m past each footway arch, where OSM's bridge ways end


def segment(cx, half, spring, rise, steps):
    """A segmental arch's intrados from left to right, and its radius, centre height and half angle."""
    radius = (half*half+rise*rise)/(2*rise)
    centre = spring+rise-radius
    phi = math.asin(half/radius)
    return [(cx+radius*math.sin(-phi+2*phi*i/steps), centre+radius*math.cos(-phi+2*phi*i/steps)) for i in range(steps+1)],         radius, centre, phi


def serpentine_bridge():
    m,_ = site("serpentine-bridge",526919.5,180172.8,64.9)
    deck = 19.26
    bed, spring, rise, half = 13.95, 15.4, 2.9, 7.34
    dry_r, dry_spring, dry_ring = 1.7, 16.45, .37   # crown 18.15: 2-2.5 m over the DTM under the deck; the ring under the consoles
    east, west = BRIDGE_FACES
    x0, x1 = BRIDGE_ENDS
    # One elevation for the whole body (no internal faces): along the top, then back along the bed through every opening.
    outline = [(x0, deck+.07), (x1, deck+.07), (x1, bed)]
    openings = [("dry", BRIDGE_DRY[0])]+[("river", x) for x in BRIDGE_ARCHES]+[("dry", BRIDGE_DRY[1])]
    for kind, cx in reversed(openings):
        if kind == "river":
            arc = segment(cx, half, spring, rise, 20)[0]
        else:
            arc = [(cx+dry_r*math.cos(math.pi*i/12), dry_spring+dry_r*math.sin(math.pi*i/12)) for i in range(13)]
            arc = arc[::-1]
        outline += [(arc[-1][0], bed)]+arc[::-1]+[(arc[0][0], bed)]
    outline.append((x0, bed))
    m.profile(outline, east, west, 0)
    # pilaster buttresses: HE 1217600's footways 'separated from others by projecting pilaster-buttresses', one either side of each
    # footway arch at the same distance (0.15-0.17 had the inner one at the river arch's springing, 4.3 m off, the outer 0.9 m)
    buttresses = [(cx+side*(dry_r+.9), cx+side*(dry_r+2.15))[::side] for cx in BRIDGE_DRY for side in (-1, 1)]
    for face, side in ((east, -1), (west, 1)):
        def proud(depth, back=.02):
            return sorted((face-side*back, face+side*depth))
        # voussoirs, let 2 cm into the face, with true joints between them, their soffits 3 cm under the vault's
        for kind, cx in openings:
            if kind == "river":
                _, radius, centre, phi = segment(cx, half, spring, rise, 20)
                ring = [(-phi+2*phi*i/17, -phi+2*phi*(i+1)/17) for i in range(17)]
                for i, (a, b) in enumerate(ring):
                    a, b = a+.002, b-.002
                    pts = [(cx+r*math.sin(t), centre+r*math.cos(t)) for r, t in ((radius-.03, a), (radius-.03, b), (radius+.5, b), (radius+.5, a))]
                    m.profile(pts, *proud(.05 if i % 2 else .07), 1 if i == 8 else 0)
                crown = spring+rise
                y0, y1 = proud(.16, .025)
                m.profile([(cx-.2, crown-.02), (cx+.2, crown-.02), (cx+.34, deck-.39), (cx-.34, deck-.39)], y0, y1, 1)   # keystone
            else:
                for i in range(9):
                    a, b = math.pi*i/9+.003, math.pi*(i+1)/9-.003
                    pts = [(cx+r*math.cos(t), dry_spring+r*math.sin(t)) for r, t in ((dry_r-.03, a), (dry_r-.03, b), (dry_r+dry_ring, b), (dry_r+dry_ring, a))]
                    m.profile(pts, *proud(.09 if i % 2 else .05), 1)
        # rounded cutwaters on the piers, capped at the springing
        for cx in BRIDGE_ARCHES[:-1]:
            px = cx+BRIDGE_PITCH/2
            m.rings(px, face, [(bed-.05, .92, .92), (spring+.15, .92, .92), (spring+.85, .06, .06)], 12, 0, phase=math.pi/12)
        for a, b in buttresses:
            m.box(a, b, *proud(.32, .03), bed, deck-.43, 3)
        # console cornice and its fascia
        m.box(x0-.15, x1+.15, *proud(.30, .03), deck-.40, deck-.10, 1)
        m.box(x0-.12, x1+.12, *proud(.14, .03), deck-.10, deck+.06, 0)
        for i in range(math.ceil(x0/1.1), math.floor(x1/1.1)+1):
            x = i*1.1
            if (min(abs(x-c) for c in BRIDGE_ARCHES) < .9 or any(a-.5 < x < b+.5 for a, b in buttresses)
                    or not x0+.4 < x < x1-.4):
                continue   # the keystones, the buttresses and the ends
            m.box(x-.08, x+.08, *proud(.22, .04), deck-.72, deck-.39, 2)
        # balustrade: a plinth, dies over the arches' crowns, the piers, the buttresses and the ends, turned balusters and a rail
        line = face-side*.32
        m.box(x0+.02, x1-.02, line-.30, line+.30, deck+.05, deck+.25, 3)
        m.box(x0+.02, x1-.02, line-.25, line+.25, deck+1.00, deck+1.16, 1)
        dies = sorted({BRIDGE_ARCHES[2], *(cx+BRIDGE_PITCH/2 for cx in BRIDGE_ARCHES[:-1]), *((a+b)/2 for a, b in buttresses),
                       x0+.4, x1-.4})
        for x in dies:
            m.box(x-.29, x+.29, line-.31, line+.31, deck+.24, deck+1.22, 0)
        for a, b in zip(dies, dies[1:]):
            count = max(1, round((b-a-.58)/.55))
            for k in range(count):
                x = a+.29+(b-a-.58)*(k+.5)/count
                m.rings(x, line, [(deck+.24, .12, .12), (deck+.36, .13, .13), (deck+.55, .08, .08), (deck+.72, .125, .125),
                                  (deck+.88, .075, .075), (deck+1.01, .12, .12)], 5, 1)   # pentagonal: 106 m of them in budget
    # the deck's surfaces (all asphalt, OSM): footways raised, the cycleway and bridleway with a kerb between; the carriageway
    # between +/-3.5 is the game's road ribbon
    # (their ends stop short of the plinths' and of each other's, so no two end faces share a plane)
    m.box(x0+.04, x1-.04, 3.79, west-.6, deck+.065, deck+.158, 9, "Slate")
    m.box(x0+.05, x1-.05, -6.82, -3.79, deck+.06, deck+.09, 9, "Slate")
    m.box(x0+.06, x1-.06, -6.92, -6.78, deck+.062, deck+.16, 1)
    m.box(x0+.07, x1-.07, -9.92, -6.86, deck+.055, deck+.088, 9, "Slate")
    m.box(x0+.04, x1-.04, east+.6, -9.88, deck+.067, deck+.158, 9, "Slate")
    # The approaches: the DTM is bare earth, so past each abutment the game's grade can fall under the deck where the side paths
    # (OSM) run on to the banks. Stone wing walls carry them out until the grade meets the deck, under a coped parapet; the
    # carriageway between them stays the game's road (the walls start under its edge, below its ribbon).
    for end, xe in ((-1, x0), (1, x1)):
        for face, side in ((east, -1), (west, 1)):
            inner, outer = side*3.4, face
            ys = [inner+(outer-inner)*k/6 for k in range(7)]
            length = next((k for k in range(1, 21) if min(m.grade(xe+end*k, y) for y in ys) > deck-.4), 20)
            a0, a1 = sorted((xe, xe+end*length))
            low = min(m.grade(a0+(a1-a0)*i/8, y) for i in range(9) for y in ys)-.4
            m.box(a0, a1, *sorted((inner, outer)), low, deck+.07, 0)
            a, b = a0+(.02 if end > 0 else .01), a1-(.01 if end > 0 else .02)   # a joint at the abutment; no shared end planes
            line = face-side*.32
            m.box(a, b, line-.25, line+.25, deck+.07, deck+1.0, 3)
            m.box(a-.03 if end < 0 else a, b+.03 if end > 0 else b, line-.3, line+.3, deck+1.0, deck+1.16, 1)
            if side > 0:                                                         # the deck's surfaces, carried on
                m.box(a, b, 3.79, line-.25, deck+.065, deck+.158, 9, "Slate")
            else:
                m.box(a, b, -6.82, -3.79, deck+.06, deck+.09, 9, "Slate")
                m.box(a+.01, b-.01, -6.92, -6.78, deck+.062, deck+.16, 1)
                m.box(a+.02, b-.02, -9.92, -6.86, deck+.055, deck+.088, 9, "Slate")
                m.box(a+.03, b-.03, line+.25, -9.88, deck+.067, deck+.158, 9, "Slate")
    return m


def memorial():
    m,z = site("memorial-gates",528565,179795)
    # The piers on OSM ways 1185531228-31, but the north pair stands 0.6 m south of its mapped place: there the plinths would reach
    # 0.2 m into Constitution Hill's riding corridor (1.9 m either side of the centreline, game --lane-check); now they clear it by 0.3 m.
    for x,y in ((-6.3,9.01),(7.2,8.62),(-6.9,-9.9),(6.6,-10.55)):
        g=m.grade(x,y)
        m.box(x-1.48,x+1.48,y-1.42,y+1.42,g-.55,g+.19,3,"Paving")
        m.box(x-1.29,x+1.29,y-1.27,y+1.27,g+.19,g+.52,1)
        # Square shafts with their faces to the road, as OSM's outlines and the concept (they were diamonds), 2 m across at the foot.
        sq = dict(phase=math.pi/4)
        m.rings(x,y,[(g+.52,1.41,1.41),(g+1.4,1.37,1.37),(g+6.67,1.04,1.04)],4,0,**sq)
        for h in (1.5,5.98):
            m.rings(x,y,[(g+h,1.19,1.19),(g+h+.105,1.19,1.19)],4,1,**sq)
        m.rings(x,y,[(g+6.64,1.13,1.13),(g+6.96,1.16,1.16),(g+7.12,.96,.96)],4,1,**sq)
        m.rings(x,y,[(g+7.13,.53,.53),(g+7.26,.62,.62),(g+7.44,.52,.52),
                     (g+7.84,.85,.85),(g+8.07,.84,.84),(g+8.17,.73,.73)],16,5,"Iron")
        for i in range(8):
            a=i*math.tau/8
            m.oval(x+.78*math.cos(a),y+.78*math.sin(a),g+7.87,.13,.13,.23,6,"Iron")
    x,y=1.5,23
    g=m.grade(x,y)
    m.rings(x,y,[(g-.51,3.63,3.63),(g+.22,3.63,3.63),
                 (g+.27,3.42,3.42),(g+.4,3.42,3.42)],12,3,"Paving")
    for i in range(6):
        a=(i+.5)*math.tau/6
        order(m,x+2.51*math.cos(a),y+2.51*math.sin(a),g+.38,g+3.66,.26)
    m.rings(x,y,[(g+3.65,3.05,3.05),(g+3.91,3.13,3.13),
                 (g+4.03,3.15,3.15),(g+4.18,2.83,2.83)],24,1)
    m.rings(x,y,[(g+4.11,2.77,2.77),(g+4.51,2.58,2.58),(g+4.97,2.08,2.08),
                 (g+5.39,1.18,1.18),(g+5.55,.18,.18)],24,0)
    m.oval(x,y,g+5.63,.19,.19,.27,6,"Iron")
    return m


if __name__ == "__main__":
    for asset in (apsley(),serpentine(True),serpentine(False),serpentine_bridge(),memorial()):   # Nelson's Column and the square: trafalgar.py
        mesh, _, tris = bvh(asset)
        assert 750 <= tris <= 27000, (asset.name, tris)
        if asset.name in ('serpentine-bridge','memorial-gates'):
            bridge = asset.name == 'serpentine-bridge'
            road = edge_near(GRAPH, 'west-carriage-drive' if bridge else 'constitution-hill', *asset.origin)
            points = [(p['e'],p['n'],p['h']) for p in road['points']]
            check_ribbon(asset,mesh,points,road['widthM'],4.5,(-5,5,-80,74) if bridge else (-3,25,-14,14))
        print(f'{asset.name}: {tris} triangles')
        write(asset, prepare_mesh)
