"""Individual London landmarks in Blender. Use build_assets.py street_landmarks.
Street-facing edge first, offsets east/north, ground OD and dimensions in metres.
The survey, art direction and source notes live beside this file and in content/landmarks.
"""
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from _lettering import inscription
from city_landmarks import export, lathe, prism, rod, slab_y
from district_landmarks import PALETTE, arch, clock, dome, pediment, seat_entrance
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

SURVEY = json.loads(Path(__file__).with_suffix(".json").read_bytes())


def turn(m, start, x, y, u, v):
    """Turn the new parts from their own masonry axes to the survey bearing."""
    m.verts[start:] = [(x + a*u - b*v, y + a*v + b*u, z) for a, b, z in m.verts[start:]]


def roofs(m, name, s):
    x, y, w, d = s["ridge"]
    a, b = s["outline"][:2]
    u, v = [(j-i)/math.dist(a, b) for i, j in zip(a, b)]
    t, h, wall, form = s["eaves"], s["rise"], s["wall"], s["crown"]
    start = len(m.verts)
    if form in ("hip", "mansard", "ridge", "gable", "lantern", "twins", "spire", "bell", "clock", "cupolas",
                "cupola", "tourelle", "fleche", "stack"):
        mansard = form in ("mansard", "cupolas", "tourelle")
        if form in ("bell", "spire", "clock", "fleche", "twins", "lantern"):
            h = min(h, min(w, d)*.28, 3.7)
        rw, rd = (w*.86, .38) if w >= d else (.38, d*.86)
        levels = [(t-.48, w, d)]
        if mansard:
            levels.append((t+h*.68, .88*w, .88*d))
        m.rectangular(0, 0, levels + [(t+h, rw, rd)], "slate")
        m.box(0, 0, t+h-.14, rw+.09, rd+.09, .24, "lead")
        if form in ("hip", "mansard", "ridge", "gable", "stack", "tourelle"):
            for side in (-1, 1):
                cx = side*w*.36
                m.box(cx, 0, t-.53, 1.52, .93, h+1.1, "brick" if wall=="cream" else wall)
                m.box(cx, 0, t+h+.49, 1.68, 1.09, .29, "sand")
                for j in (-1, 0, 1):
                    lathe(m, cx+j*.48, 0, [(t+h+.71, .17), (t+h+1.27, .15), (t+h+1.42, .2)], "clay")
        if mansard:
            n = max(1, min(9, int(w/3.25)))
            for i in range(n):
                cx = (i-(n-1)/2)*w*.8/n
                cy = -.46*d
                m.box(cx, cy+.39, t+.15, 1.47, 1.45, 1.42, "lead")
                m.box(cx, cy-.32, t+.27, 1.14, .15, 1.14, "glass", sheen=True)
                m.box(cx, cy-.39, t+.29, .081, .12, 1.09, "cream")
                pediment(m, cx, cy-.26, t+1.47, 1.78, .49)
        if form == "lantern":
            sy = min(2.9, d*.22)
            sx = min(4.4, w*.26)
            m.box(0, 0, t+h-.49, sx, sy, 1.52, "sky", sheen=True)
            m.rectangular(0, 0, [(t+h+.91, sx+.42, sy+.44), (t+h+1.98, sx*.8, .23)], "copper")
            for j in range(5):
                m.box((j-2)*sx*.235, -sy/2, t+h-.12, .12, .17, 1.11, "iron")
    elif form in ("plant", "deck", "steps", "fly"):
        # Recessed upper floors, scenery loft and the roof plant's louvred screens.
        fly = form == "fly"
        for j in range(3 if form == "steps" else 1):
            wh, dh = w*(.93-.22*j), d*(.89-.21*j)
            base = t-.49+j*h*.35
            height = .57+h*(.35 if form == "steps" else 1)
            m.box(0, 0, base, wh, dh, height, wall if fly else "glass", .22)
            m.box(0, 0, base+height-.23, wh+.3, dh+.3, .35, "lead", .18)
            for k in range(1, 10):
                m.box((k-5)*wh/10, -dh/2, base+.05, .15, .26, height-.21, "soot" if fly else "silver")
        if form == "plant":
            m.box(0, 0, t+h, w*.51, d*.45, 1.87, "iron")
            for j in range(5):
                m.box(0, 0, t+h+.18+j*.41, w*.51+.33, d*.45+.33, .13, "silver")
    elif form in ("saw", "vault"):
        count = max(1, round(w/5)) if form=="saw" else 1
        for j in range(count):
            span = w/count
            cx = (j-(count-1)/2)*span
            if form == "saw":
                profile = [(cx-.48*span, t-.43), (cx+.48*span, t-.43), (cx-.24*span, t+h)]
            else:
                profile = [(cx+span*.5*math.cos(i*math.pi/12), t-.41+(h+.41)*math.sin(i*math.pi/12)) for i in range(13)]
            slab_y(m, profile, -d/2-.013, d/2+.013, "blue")
            for k in range(6):
                yy = (k-2.5)*d/5
                for (x0,z0),(x1,z1) in zip(profile, profile[1:]):
                    rod(m, (x0,yy,z0), (x1,yy,z1), .1, "silver")
    if form == "fly":
        # Fly tower smoke vents, roof trusses, service gallery and rear strengthening piers.
        sx, sy = w*.33, d*.32
        for sign in (-1,1):
            cx = sign*w*.211
            m.box(cx,0,t+h-.13,sx,sy,.65,"lead")
            for k in range(9):
                m.box(cx,(k-4)*sy*.103,t+h+.451,sx*.93,sy*.062,.181,"silver")
            for k in range(6):
                m.box(sign*w*.452,(k-2.5)*d*.149,t-.406,.88,.521,h+.128,"soot")
        m.box(0,d*.441,t+h*.735,w*.94,1.64,.293,"iron")
        for k in range(15):
            m.box((k-7)*w*.064,d*.441+.69,t+h*.74,.071,.072,1.29,"silver")
        m.box(0,d*.441+.688,t+h*.74+1.194,w*.917,.109,.135,"iron")
        for k in range(9):
            m.box((k-4)*w*.1,d*.443,t-.334,.455,.562,h*.794,wall)
    if name in ("hammersmith-station","borough-station","holland-park-station","shadwell-station"):
        # Barrel-light over the booking hall with transverse steel ribs and a glazed end.
        crown = t+h*.866
        span, depth = min(w*.359,5.7), min(d*.349,8.1)
        arc = [(span*math.cos(j*math.pi/14),crown+span*.47*math.sin(j*math.pi/14)) for j in range(15)]
        slab_y(m,[(span,t-.293)]+arc+[(-span,t-.293)],-depth,depth,"blue")
        for j in range(6):
            yy = depth*(j*.4-1)
            for (a0,h0),(a1,h1) in zip(arc,arc[1:]):
                rod(m,(a0,yy,h0),(a1,yy,h1),.085,"silver",6)
        for sign in (-1,1):
            m.box(sign*span,0,t-.451,.243,depth*2+.318,crown-t+.569,"iron")
            for k in range(-4,5):
                m.box(k*span*.193,sign*depth,t-.064,.083,.157,crown-t+1.03+span*.161-abs(k)*.19,"silver")
    turn(m, start, x, y, u, v)
    if "tower" not in s:
        return
    x, y, r, peak = s["tower"]
    start = len(m.verts)
    if form == "drum":
        if name == "great-portland-street-station":
            x, y, r, peak = 0, 0, 7, t+2.6
        lathe(m, 0, 0, [(t-.6,r), (peak-3,r), (peak-2.8,r*1.08), (peak-2.45,r*1.08)], wall, 24)
        for j in range(16):
            angle = j*math.pi/8
            m.box(.89*r*math.sin(angle), .89*r*math.cos(angle), peak-2.53, .24, .24, 2.28, "cream")
        lathe(m, 0, 0, [(peak-.45,r*1.04), (peak-.24,r*1.04), (peak-.07,r*.96)], "gold", 24)
        for j in range(3):
            m.lathe(0, 0, [(peak-4-j*.59,r*1.025), (peak-3.78-j*.59,r*1.025)], "light", 24)
    elif form=="blade":
        for side in (-1,1):
            for j in range(3):
                base = peak-1.14-j*1.28
                m.box(side*(.734+j*.149)*r,0,t-.211+j*.028,r*.203,r*(.971-j*.034),base-t+.33,"soot")
                m.box(side*(.734+j*.149)*r,-r*(.486-j*.017),t+.17,.132,.172,base-t+.213,"sky")
            m.box(0,side*r*.298,peak-.081,r*1.56,.561,.564,"silver")
        m.box(0, 0, t-.74, r*1.49, r*1.03, peak-t+.74, wall)
        for j in range(5):
            m.box((j-2)*r*.29, -r*.51, t-.57, .18, .36, peak-t+.8-abs(j-2)*.49, "blue")
        for j, c in enumerate("ODEON"):
            m.box(0, -r*.57, peak-3.25-j*2.51, 2.32, .46, 2.42, "black")
            inscription(m, c, 1.95, -r*.57-.23, peak-2.04-j*2.51, "sky", font="sans", cap=1.85)
    elif form=="stack":
        lathe(m, 0, 0, [(t-.57,r*.55), (peak+3,r*.3), (peak+3.2,r*.4), (peak+3.8,r*.4)], "brick", 12)
    elif form in ("cupola","tourelle"):
        lathe(m, 0, 0, [(t-.47,r), (peak-3.45,r), (peak-3.03,r*1.09)], wall, 12)
        dome(m, 0, 0, peak-2.98, r, 3.6, "copper" if form=="cupola" else "slate")
        rod(m, (0,0,peak+.36), (0,0,peak+2.1), .12, "gold")
    elif form == "keep":
        for side in (-1,1):
            for i in range(4):
                m.box(side*r,.42*r,t-.46+i*.654,.531,.41,.574,"sand")
                m.box(.42*r,side*r,t-.46+i*.654,.423,.52,.544,"sand")
            m.box(side*r,-.35*r,t+.494,.158,r*.32,1.295,"iron")
            m.box(side*r,-.35*r,t+.394,.288,r*.403,.133,"cream")
        m.box(0, 0, t-.62, r*2, r*2, peak-t+.62, "flint")
        for j in range(3):
            m.box(0, 0, peak-.5-j*.34, 2*r+.54-.14*j, 2*r+.54-.14*j, .22, "sand")
        for j in (-1,1):
            m.box(.5*r*j, -r, t+.38, .27, .23, 1.47, "iron")
    else:
        # Belfry, louvres, clock and the stages of the steeple, on the LiDAR peak.
        b = t+(peak-t)*(.71 if form in ("bell","clock") else .49)
        r = min(r, (b-t)*.66)
        m.box(0, 0, t-.591, 2*r, 2*r, b-t+.651, wall, .13)
        for z in (t+.35,b-.65):
            m.box(0, 0, z, 2*r+.49, 2*r+.49, .38, "cream")
        for j in range(4):
            mark = len(m.verts)
            for side in (-1,1):
                arch(m, side*r*.4, -r, b-r*1.5, r*.55, r*1.12, .16, "iron")
                for k in range(4):
                    m.box(side*r*.4, -r-.15, b-r*(1.43-k*.18), r*.54, .11, .065, "soot")
            if form=="clock" or b-t>2*r:
                clock(m, 0, -r-.063, max(t+1.84,b-r*2.11), min(1.36, r*.54))
            turn(m, mark, 0, 0, math.cos(math.pi*j/2), math.sin(math.pi*j/2))
        if form in ("clock","bell"):
            dome(m, 0, 0, b, r, peak-b, "lead" if form=="clock" else "copper")
        else:
            lathe(m, 0, 0, [(b-.24,r), (b+.57,r), (b+.67,r*.79), (peak-.4,.13)], "lead", 8)
            if form == "spire":
                for j in range(3):
                    rr = r*(.85-.19*j)
                    zz = b+(peak-b)*(.12+j*.22)
                    lathe(m, 0, 0, [(zz,rr), (zz+.22,rr*1.09), (zz+.43,rr*.94)], "cream")
        rod(m, (0,0,peak-.56), (0,0,peak+1.72), .087, "gold")
        m.box(0, 0, peak+.91, 1.23, .16, .15, "gold")
    turn(m, start, x, y, u, v)


def rail(m, x, y, z, width, reach, colour):
    m.box(x, y-reach*.47, z-.18, width, reach+.206, .24, "sand", .07)
    m.box(x, y-reach, z+.82, width, .14, .12, colour)
    n = max(2, math.ceil(width/.33))
    for j in range(n):
        m.box(x+width*((j+.5)/n-.5), y-reach, z, .064, .083, .91, colour)
    for sign in (-1, 1):
        m.box(x+sign*(width*.5-.08), y-reach*.5, z+.81, .11, reach+.04, .13, colour)


def window_detail(m, s, x, lo, hi, w, arch_head, trim, level):
    """Masonry joints, set-back glazing bars and leaded lights on the street elevation."""
    h = hi-lo
    if arch_head:
        r = w*.5
        spring = hi-r
        for j in range(9):
            a, b = (j+.035)*math.pi/9, (j+.965)*math.pi/9
            outer = r+(.34 if j==4 else .22)
            slab_y(m, [(x+rr*math.cos(theta), spring+rr*math.sin(theta))
                       for rr, theta in ((r,a),(outer,a),(outer,b),(r,b))],
                   -.382 if j==4 else -.334, -.08, "limestone" if j%2 else trim)
        m.box(x,-.301,spring-.094,w+.303,.13,.117,"bronze")
        if s["kind"] == "chapel" or s["entrance"] in ("tracery", "fan", "loggia"):
            for j in range(1, 8):
                theta = j*math.pi/8
                rod(m, (x,-.376,spring+.012), (x+r*math.cos(theta),-.369,spring+r*math.sin(theta)), .034, "gold")
                if j%2 and w>1.25:
                    cx = x+r*.61*math.cos(theta)
                    cz = spring+r*.61*math.sin(theta)
                    rod(m,(cx,-.225,cz),(cx,-.414,cz),.133*r,"wine" if j%4==1 else "jade",8)
            rod(m,(x,-.245,spring),(x,-.445,spring),.15*r,"gold",10)
        return
    if s["kind"] == "modern" or s["entrance"] in ("fins", "grid", "weave", "screen", "cantilever", "terraces"):
        for j in range(3):
            m.box(x,-.285,hi-.172-j*.149,w*.961,.337,.068,"silver" if j!=1 else "lead")
        for side in (-1,1):
            m.box(x+side*w*.389,-.219,lo+.059,.058,.269,h-.112,"iron")
    elif s["entrance"] == "castle":
        for j in range(4):
            for side in (-1,1):
                m.box(x+side*(w*.5+.105),-.179,lo+j*h*.25+.009,.23 if j%2 else .31,.335,h*.238,"flint" if j%2 else "sand")
        for j in range(3):
            m.box(x,-.306,lo+(.2+j*.25)*h,w+.073,.107,.063,"iron")
    else:
        for side in (-1,1):
            m.box(x+side*(w*.5+.045),-.203,lo-.054,.113,.244,h+.143,trim)
            m.box(x+side*w*.265,-.217,lo+.014,.045,.107,h*.972,"cream")
            if level:
                m.box(x+side*w*.38,-.199,lo-.369,.157,.395,.276,"sand",.043)
        m.box(x,-.198,hi+.067,w+.373,.397,.134,trim)
        m.box(x,-.263,lo+h*.31,w*.983,.087,.056,"cream")


def street_fittings(m, name, s, w):
    style, t, wall = s["entrance"], s["eaves"], s["wall"]
    accent, bays = s["accent"], s["bays"]
    bright = "limestone" if wall == "cream" else "cream"
    width = min(w*.91, 21)
    z = min(3.72, t*.54)
    # Service pipes with hopper heads and collar joints, or alternating dressed quoins.
    if style not in ("fins", "screen", "grid", "weave", "cantilever", "terraces"):
        for side in (-1,1):
            x = side*(w*.5-.411)
            if style in ("castle","portico","gate","fan","balcony","boxes","french","oriel"):
                count = min(43, max(6, round(t/.48)))
                for k in range(count):
                    m.box(x,-.156,k*t/count+.026,.61 if k%2 else .391,.564,t/count-.035,
                          bright if style!="castle" else ("flint","sand","limestone")[k%3],.039)
            else:
                rod(m,(x,-.224,.175),(x,-.224,t-.655),.104,"iron",8)
                for j in range(s["levels"]):
                    m.box(x,-.179,(j+.19)*t/s["levels"],.261,.416,.12,"bronze")
                lathe(m,x,-.212,[(t-1.153,.105),(t-.81,.253),(t-.67,.264)],"lead")
    if style == "portico":
        lyceum = name=="lyceum-theatre"
        span = min(w*.8, 28 if lyceum else 19)
        base, reach = min(t*.77,12.9), 3.85 if lyceum else 1.52
        for j in range(-10,11):
            m.box(j*span*.047,-reach-1.04,base+.49,.23,.26,.209,"sand")
        for side in (-1,1):
            rod(m,(side*.033,-reach-1.153,base+.84+span*.167),
                (side*(span*.5+.96),-reach-1.153,base+.84),.116,bright)
            for j in range(1,7):
                cx = side*span*(.058+j*.043)
                rod(m,(cx,-reach-1.139,base+1.15),(cx+side*.31,-reach-1.264,base+1.26+span*(7-j)*.011),
                    .091,"bronze",6)
        for r,depth,col in ((.058,1.274,"cream"),(.046,1.361,"bronze"),(.029,1.44,"gold")):
            cz = base+.87+span*.062
            rod(m,(0,-reach-1+.3*r,cz),(0,-reach-depth,cz),r*span,col,16)
        return
    if s["kind"] in ("stage","station"):
        station = s["kind"]=="station"
        reach = 1.46 if station else 2.18
        n = max(4,round(width/1.43))
        for j in range(n):
            x = ((j+.5)/n-.5)*width
            m.box(x,-reach*.593,z-.341,width/n*.82,reach*.714,.088,"sky" if station else "light")
            m.box(x,-reach*.617,z-.387,.081,reach*.864,.119,"iron")
            if not station:
                rod(m,(x,-reach*.777,z-.278),(x,-reach*.777,z-.472),.114,"gold",8)
        for side in (-1,1):
            x = side*width*.396
            rod(m,(x,-.073,z-1.355),(x,-reach*.971,z-.175),.078,"bronze",6)
            rod(m,(x,-.089,z-.796),(x,-reach*.831,z-.298),.05,"gold",6)
            if station:
                # Tiled portal jambs and a projecting clock at the entrance.
                for j in range(7):
                    m.box(x,-.252,.087+j*.415,.68,.539,.397,accent if j%3 else "cream")
                m.box(x,-.248,z+1.984,.159,1.16,.184,"iron")
                clock(m,x,-.762,z+1.977,.681)
            else:
                # Framed programme cases. Relief artwork represents stage curtains and footlights.
                m.box(x,-.272,.471,1.29,.415,2.03,"bronze",.073)
                m.box(x,-.482,.565,1.103,.115,1.835,"navy")
                for sign in (-1,1):
                    slab_y(m,[(x+sign*.51,2.346),(x+sign*.039,2.346),(x+sign*.435,1.02)],-.609,-.491,accent)
                rod(m,(x,-.475,1.457),(x,-.643,1.457),.236,"gold",12)
                for j in range(3):
                    m.box(x,-.557,.684+j*.109,.84-.159*(j%2),.081,.05,"light")
        if not station and style in ("lights","blade","fins"):
            # A stepped illuminated parapet and flanking fins above the auditorium.
            for j in range(-4,5):
                x = j*width*.101
                h = (.98 if name=="odeon-luxe-leicester-square" else .62)*(5-abs(j))
                m.box(x,.137,t-.683,width*.088,1.54,h+.675,wall,.071)
                m.box(x,-.618,t-.254,.127,.228,h+.307,"light")
                m.box(x,.114,t+h-.04,width*.094,1.73,.193,"bronze")
        return
    if style == "castle":
        # Rubble bands, arrow loops, moulded parapet corbels and a studded oak gate.
        for j in range(round(w/1.1)):
            x = (j+.5-round(w/1.1)*.5)*1.06
            m.rectangular(x,-.194,[(t-1.41,.19,.45),(t-.84,.49,.91),(t-.66,.51,.95)],"sand")
        for j in range(-3,4):
            m.box(.206*j,-.763,.07,.182,.086,2.08,"umber")
            for h in (.526,1.172,1.932):
                rod(m,(.206*j,-.783,h),(.206*j,-.867,h),.038,"bronze",6)
        for k in range(1,s["levels"]):
            m.box(0,-.119,k*t/s["levels"]+.193,w-.49,.641,.148,"sand")
        return
    if style in ("fins","grid","weave","terraces","cantilever","screen"):
        # Folded metal brise-soleil with return blades and a glazed lobby.
        n = max(4,min(23,bays*2))
        for j in range(n):
            x = ((j+.5)/n-.5)*width
            y = -.517-.211*math.cos(2*math.pi*(j+.5)/n)
            m.box(x,-.282,.216,.062,.758,z-.524,"silver")
            m.box(x,y,z-.846,.149,.215,.544,accent)
        for h in (.28,z-.675):
            m.box(0,-.322,h,width-.28,.417,.119,"lead")
        return
    if style in ("timber","hoist","engines"):
        for j in range(bays):
            x = (j+.5-bays*.5)*(w-1.19)/bays
            dx = (w-1.19)/bays*.421
            for side in (-1,1):
                rod(m,(x,-.411,z+.14),(x+side*dx,-.397,z+1.633),.086,"soot",4)
                m.box(x+side*dx,-.151,z+.049,.11,.579,1.83,"wood-dark")
            m.box(x,-.308,z+1.774,dx*2+.26,.458,.16,"soot")
    # Paired bracketed gas lamps with fluted caps and separate glass panes.
    for side in (-1,1):
        x = side*width*.353
        rod(m,(x,.051,1.959),(x,-.812,2.353),.059,"iron",6)
        rod(m,(x,.063,2.331),(x,-.978,2.331),.07,"bronze",6)
        lathe(m,x,-.851,[(2.298,.142),(2.408,.203),(2.89,.291)],"light",6)
        lathe(m,x,-.851,[(2.841,.331),(2.933,.353),(3.134,.109),(3.263,.064)],"iron",6)
        for j in range(6):
            a = math.pi*(j+.5)/3
            rod(m,(x+.158*math.cos(a),-.851+.158*math.sin(a),2.333),
                (x+.281*math.cos(a),-.851+.281*math.sin(a),2.901),.029,"bronze")


def elevation(m, s, width, i):
    wall, accent, style = s["wall"], s["accent"], s["entrance"]
    t, floors = s["eaves"], s["levels"]
    tall = floors >= 10
    modern = s["kind"] == "modern" or style in ("screen", "grid", "cantilever", "fins", "weave")
    chapel = s["kind"] == "chapel"
    trim = "silver" if modern else "sand" if wall in ("white","limestone","cream") else "cream"
    bays = s["bays"] if not i else min(22, max(1, round(width/(4.7 if chapel else 3.9))))
    pitch, storey = (width-1.19)/bays, t/floors
    relief = .012*(i%11)
    m.box(0, -.062, -.5+relief, width-.58, .52, .94, "flint")
    m.box(0, -.075, t-.514-relief, width-.67, .78, .52, trim)
    m.box(0, -.08, t-.17-relief, width-.54, .94, .34, "lead" if modern else trim)
    if style == "castle":
        count = round(width/1.35)
        for j in range(count):
            m.box(((j+.5)/count-.5)*(width-.55), 0, t-.34, .74, .83, 1.09, wall)
    if style == "timber":
        m.box(0, 0, storey-.32, width-.86, .7, .427, "soot")
        for j in range(bays):
            mid = (j+.5-bays/2)*pitch
            slab_y(m, [(mid-pitch*.44,t-.27), (mid+pitch*.44,t-.27), (mid,t+2.2)], -.35, .49, "cream")
            for sign in (-1,1):
                rod(m, (mid+sign*pitch*.47,-.4,t-.19), (mid+sign*.073,-.4,t+2.35), .17, "soot")
                rod(m, (mid+sign*pitch*.44,-.25,storey+.21), (mid+sign*.062,-.25,t-.49), .12, "soot")
    for level in range(1, floors):
        z = level*storey
        if (modern and (not i or not tall)) or level == 1 or level == floors-1:
            m.box(0, -.085, z-.15+relief, width-.61, .49, .24, "lead" if modern else trim)
        if style=="terraces" and not i:
            rail(m, 0, 0, z+.11, width-.86, 1.03, "silver")
    rich = i == 0 or (not tall and i <= 3 and width>5)
    if tall and i:
        for k in range(floors):
            m.box(0, -.05, (k+.13)*storey, width-.73, .27, storey*.73, ("blue","glass","sky","glass")[k%4], sheen=True)
    for j in range(bays+1):
        x = (j-bays*.5)*pitch
        if modern or chapel or style in ("boxes","french","timber","arcade","castle","hoist","loggia","portico"):
            colour = "soot" if style=="timber" else accent if modern and style=="fins" else trim
            col = min(.36, pitch*.139)
            m.box(x, -.115, .19+relief, col, .52, t-.53, colour)
            if not modern:
                m.box(x, -.14, t-1.1-relief, col+.17, .61, .52, trim)
                m.box(x, -.126, .23+relief, col+.16, .58, .55, trim)
            if chapel and j and j<bays:
                m.box(x, -.35, .42, col+.07, .83, t*.61, wall)
                m.box(x, -.38, t*.61+.25, col+.18, .94, .39, "sand")
                lathe(m, x, -.12, [(t-.32,.27), (t+.45,.28), (t+1.4,.06)], trim)
        if j == bays or tall and i:
            continue
        x += pitch/2
        for k in range(floors):
            if not i and k==0 and style=="engines":
                continue
            door = i==0 and k==0 and (j == bays//2 or s["kind"] in ("stage","station") and abs(j-bays*.5+.5)<1.55)
            lo = k*storey+(.06 if door else storey*(.12 if modern else .19))
            hi = (k+.81)*storey
            w = pitch*(.87 if modern else .32 if style=="castle" else .68 if not k else .56)
            pane = "iron" if door else ("glass","blue","glass","sky","glass")[(k//2+j+i)%5]
            round_head = (chapel or style in ("arcade","gate","inn","fan","tracery","loggia","boxes") and (not k or k==1 and not i))
            if round_head and hi-lo>w*.63:
                arch(m, x, .02, lo-.09, w+.24, hi-lo+.3, .23, trim)
                arch(m, x, .01, lo, w, hi-lo, .29, pane)
                m.box(x, -.251, hi-.073, min(w*.27,.38), .22, .428, "sand")
                cy = -.297
            else:
                if rich and not modern:
                    m.box(x, -.037, lo-.08, w+.27, .29, hi-lo+.21, trim)
                m.box(x, -.05, lo, w, .36, hi-lo, pane, sheen=True)
                cy = -.24
            if rich or chapel or door:
                frame = "bronze" if door else "iron" if modern else trim
                m.box(x, cy, lo+.035, .083, .11, (hi-lo)*.957, frame)
                m.box(x, cy-.035, lo+(hi-lo)*.64, w*.96, .15, .094, frame)
                if not modern:
                    m.box(x, cy+.14, lo-.135, w+.31, .55, .165, trim)
                if chapel and hi-lo > 3:
                    for sign in (-1,1):
                        m.box(x+sign*w*.22, cy-.018, lo+.04, .071, .13, (hi-lo)*.79, "gold")
                if door:
                    for sign in (-1,1):
                        m.box(x+sign*.18, cy-.042, lo+.89, .059, .184, .46, "gold")
            if not i and k < 5 and w > .53 and hi-lo > .91:
                window_detail(m, s, x, lo, hi, w, round_head and hi-lo>w*.63, trim, k)
            if i or modern:
                continue
            if k==1 and style in ("balcony","boxes","fan","inn","loggia"):
                if not j%2:
                    pediment(m, x, -.16, hi+.14, w+.51, min(.64, storey*.16))
                else:
                    m.box(x, -.2, hi+.07, w+.51, .51, .24, trim)
                rail(m, x, 0, lo-.09, w+.72, .83, "iron")
            if k and (style=="oriel" or style=="bow" and j in (0,bays-1)):
                m.box(x, -.41, lo-.19, w+.41, 1.12, hi-lo+.47, trim, .33)
                m.box(x, -.69, lo+.05, w+.11, .78, hi-lo-.08, pane, .26, True)
                for sign in (-1,1):
                    m.box(x+.25*sign*w, -1.07, lo+.08, .085, .15, hi-lo-.14, trim)
    if i:
        if width > 8 and not tall and t > 5:
            # Continue the course round the returns and break up long secondary elevations.
            m.box(0,-.146,storey-.34+relief,width-1.27,.479,.123,"lead" if modern else "sand")
            if not (modern or chapel) and s["kind"] in ("station","stage","brick"):
                for j in range(1,bays,2):
                    x = (j-bays*.5)*pitch
                    m.box(x,-.093,.094+relief,.352,.523,t-1.081,wall)
                    m.box(x,-.174,t-1.236+relief,.561,.562,.358,trim)
        return
    if style=="weave":
        for j in range(bays):
            for level in range(1, floors):
                x = (j+.5-bays/2)*pitch
                slope = (-1)**(level+j)*pitch*.47
                rod(m, (x-slope,-.32,level*storey), (x+slope,-.32,(level+1)*storey), .15, "silver")
    if not modern and not tall:
        n = bays * max(2,round(pitch/.75))
        for j in range(n):
            m.box(((j+.5)/n-.5)*(width-1.19), -.514, t-.702, .183, .313, .327, trim)
        if style in ("balcony", "loggia", "fan", "boxes"):
            for j in range(1, 7):
                m.box(0, -.034, storey*j/7, width-.91, .23, .069, "flint")
    if style in ("screen","cantilever"):
        m.box(0, -.41, t*.49, width*.86, 1.42, t*.41, accent, .21)
        m.box(-width*.08, -.68, t*.55, width*.66, 1.24, t*.23, "glass", sheen=True)
        for j in range(10):
            m.box((j-5.5)*width*.06, -1.29, t*.53, .18, .21, t*.29, "silver")


def entrance(m, name, s, w):
    style, t, bays = s["entrance"], s["eaves"], s["bays"]
    accent, wall, title = s["accent"], s["wall"], s["lettering"]
    width = min(w*.91, 21)
    z = min(3.72, t*.54)
    stage, station = s["kind"]=="stage", s["kind"]=="station"
    if style == "portico":
        lyceum = name=="lyceum-theatre"
        span = min(w*.8, 28 if lyceum else 19)
        z = min(t*.77, 12.9)
        reach = 3.85 if lyceum else 1.52
        m.box(0, -reach/2, -.25, span+1.39, reach+1.62, .59, "sand")
        m.box(0, -reach/2, z-.44, span+1.61, reach+1.93, 1.18, "cream")
        m.box(0, -reach/2, z+.57, span+1.99, reach+2.19, .36, "white")
        pediment(m, 0, -reach-.87, z+.78, span+1.98, span*.167)
        for a in ([-.5,-.44,-.26,-.089,.089,.26,.44,.5] if lyceum else [-.5,-.17,.17,.5]):
            r = min(.64,span*.043)
            x = a*span
            m.box(x,-reach,.18,2.43*r,2.43*r,.63,"limestone")
            lathe(m, x, -reach, [(.74,1.16*r), (.98,1.16*r), (1.14,r), (z-1.49,.86*r),
                                  (z-1.28,1.18*r), (z-.74,1.33*r), (z-.64,1.15*r)], "cream", 12)
            m.box(x, -reach, z-.82, 2.89*r, 2.89*r, .45, "white")
            for side in (-1,1):
                rod(m, (x+side*r,-reach,z-.96), (x+side*r,-reach-r*1.21,z-.96), r*.32, "sand", 10)
        inscription(m, title, span*.87, -reach-.965, z+.06, "bronze", cap=.64)
        if lyceum:
            for sign in (-1,1):
                m.box(sign*span*.35, -1.24, 2.73, 3.57, .32, 7.35, "wine")
                for height in (2.88,9.78):
                    m.box(sign*span*.35, -1.36, height, 3.61, .17, .2, "gold")
                rod(m, (sign*span*.35,-1.04,9.92), (sign*span*.35,.11,9.92), .15, "bronze")
        return
    if style=="castle":
        arch(m, 0, -.23, -.1, 2.19, 3.1, .43, "sand")
        arch(m, 0, -.28, -.04, 1.69, 2.78, .49, "wood-dark")
        for j in (1,2):
            m.box(0, -.76, .32+j*.78, 1.63, .16, .14, "iron")
        return
    if style in ("french","rose","tracery","gate"):
        gable = w*(.58 if style=="french" else .72)
        pediment(m, 0, -.42, t-.47, gable, gable*.38, wall)
        for sign in (-1,1):
            cx = w*.364*sign
            r = min(1.5,w*.106)
            m.box(cx, r*.56, t-1.261, 2.039*r, 2*r, 2.04, wall, .21)
            m.rectangular(cx, r*.56, [(t+.61,2.3*r,2.3*r), (t+3.59,.14,.14)], "slate")
            lathe(m, cx, r*.56, [(t+3.36,.11), (t+4.25,.09)], "gold")
        if style=="french":
            m.box(0, -.12, 3.44, w*.27, 1.77, t-3.31, "sand", .62)
            for i in range(3):
                m.box(0, -.44, 4+i*2.98, w*.208, 1.43, 1.93, "glass", .42, True)
                for j in (-1,1):
                    m.box(j*.054*w, -1.14, 4.02+i*2.98, .15, .17, 1.9, "cream")
            dome(m, 0, 3.4, t+1.23, 1.26, 3.8)
            m.box(0, 3.4, t-.33, 1.88, 1.88, 1.71, "clay")
        if style=="rose":
            r = min(w*.16,t*.21)
            for radius,depth,col in [(r,.81,"cream"),(r*.85,.92,"navy"),(r*.21,1.07,"gold")]:
                rod(m, (0,.04+depth*.19,t*.68), (0,-depth,t*.68), radius, col, 24)
            for j in range(12):
                a = j*math.pi/6
                rod(m, (0,-.95,t*.68), (.85*r*math.cos(a),-.94,t*.68+.85*r*math.sin(a)), .086, "sand")
        if style=="gate":
            arch(m, 0, -.1, -.3, 4.5, 6.11, .56, "cream")
            arch(m, 0, -.27, -.2, 3.75, 5.68, .52, "iron")
            z = 6.24
    if style == "engines":
        for j in range(bays):
            pitch = (w-.74)/bays
            x = (j+.5-bays/2)*pitch
            m.box(x,-.09,.05,pitch*.91,.39,z-.15,accent)
            for k in range(4):
                m.box(x+(k-1.5)*pitch*.211, -.24, z*.53, pitch*.17, .24, z*.28, "glass", sheen=True)
                m.box(x+(k-1.5)*pitch*.212, -.27, .18, pitch*.166, .09, z*.32, "wine")
            m.box(x,-.32,.24,.085,.15,z-.43,"cream")
    if style=="hoist":
        span = min(w*.42, 3.57)
        for level in range(s["levels"]):
            storey = t/s["levels"]
            m.box(0,-.21,level*storey+.15,span,.72,storey*.84,"wood-dark")
            for sign in (-1,1):
                rod(m, (sign*span*.46,-.59,level*storey+.34), (0,-.58,(level+.78)*storey), .085, "iron")
        m.box(0,-.89,t-.56,.42,3.52,.46,"iron")
        rod(m,(0,-.56,t-2.4),(0,-2.36,t-.36),.13,"iron")
        rod(m,(-.22,-2.4,t-.72),(.22,-2.4,t-.72),.31,"bronze",12)
        rod(m,(0,-2.4,t-.71),(0,-2.4,t-2.6),.041,"iron")
    if style=="inn":
        m.box(0, -.21, -.34, w-.76, .86, z+.59, accent)
        for j in range(bays):
            cx = (j+.5-bays*.5)*(w-.92)/bays
            m.box(cx, -.48, .59 if j!=bays//2 else -.11, (w-.95)/bays*.82, .63, z-.74, "glass", sheen=True)
            m.box(cx, -.79, .66, .093, .16, z-.89, "gold")
            m.box(cx, -.82, z-.83, (w-.95)/bays*.83, .12, .11, "cream")
        x = w*.39
        m.box(x, -1.24, z+1.1, .13, 2.55, .17, "iron")
        m.box(x, -1.88, z-.39, .19, 1.02, 1.56, "gold")
        m.box(x, -1.88, z-.31, .25, .86, 1.31, accent)
        rod(m,(x-.16,-1.88,z+.41),(x+.16,-1.88,z+.41),.32,"gold",8)
    if style in ("veranda","loggia"):
        for j in range(bays+1):
            cx = (j/bays-.5)*(width-.31)
            lathe(m, cx, -1.25, [(-.24,.18), (.35,.18), (.45,.11), (z-.49,.11), (z+.12,.26)], "iron")
        rail(m, 0, 0, z+.227, width+.13, 1.51, "iron")
    if style in ("lantern","lights","banner"):
        for sign in (-1,1):
            cx = sign*w*.37
            m.box(cx, -.32, 1, .11, .87, 1.95, "iron")
            lathe(m,cx,-.71,[(2.73,.14),(3.21,.32),(3.39,.18),(3.43,.06)],"light",8)
            if style=="banner":
                m.box(cx, -.42, z+2, w*.14, .91, t-z-2.62, accent)
                m.box(cx, -.78, z+2.24, w*.13, .23, .33, "gold")
    if s["crown"] in ("twins","cupolas","gable"):
        if s["crown"]=="gable":
            pediment(m,0,-.32,t-.31,min(w*.87,14),2.72,wall)
        else:
            for sign in (-1,1):
                x, r = w*.368*sign, min(2.5,w*.12)
                m.box(x, r*.77, t-.94, 2*r, 2*r, 3.18, wall,.3)
                for j in (-1,0,1):
                    arch(m, x+.53*r*j, -r*.23, t+.25, r*.36, 1.69, .19, "iron")
                if style=="rose":
                    m.rectangular(x,r*.77,[(t+2,2.26*r,2.26*r),(t+6,.21,.21)],"slate")
                else:
                    dome(m,x,r*.77,t+2.17,r*1.17,4.11,"copper")
    if s["crown"]=="mast":
        rod(m,(0,.67,t-.34),(0,.67,t+6.2),.093,"cream")
        m.box(1.42,.67,t+4.26,2.93,.1,1.67,accent)
        m.box(1.41,.67,t+4.92,2.81,.13,.19,"white")
    if stage or station:
        depth = 1.46 if station else 2.18
        m.box(0, -depth*.45, z-.312, width, depth*1.26, .448, "bronze", .13)
        m.box(0, -depth, z-.24, width+.04, .61, 1.26, "navy" if station else accent, .09)
        m.box(0, -depth, z+.93, width+.24, .71, .23, "silver" if station else "gold")
        inscription(m, title, width*.92, -depth-.305, z+.42, "white" if accent!="gold" else "ink", font="sans", cap=.76)
        for sign in (-1,1):
            rod(m,(sign*width*.414,.09,z+2.72),(sign*width*.414,-depth,z+.56),.069,"iron")
        if station:
            for radius,depth2,colour in [(1.14,.69,"red"),(.79,.81,"white")]:
                rod(m,(0,.1+depth2*.22,z+2.19),(0,-depth2,z+2.19),radius,colour,24)
            m.box(0,-.79,z+1.99,2.77,.28,.45,"navy")
            for j in range(3):
                m.box(0,-.21,.054+j*.22,width*.887,.556,.072,"jade")
        else:
            count = round(width*2)
            for j in range(count):
                m.box(((j+.5)/count-.5)*(width-.25),-depth-.29,z-.123,.17,.14,.11,"light")
            if style in ("fins","blade","lights"):
                for j in (-2,-1,0,1,2):
                    cx = j*width*.149
                    m.box(cx,-.37,z+1.14,.47,1.11,t-z+1.12-abs(j)*.96,accent)
                    m.box(cx,-.89,z+1.23,.14,.21,t-z+.93-abs(j)*.97,"light")
            if style=="blade":
                m.box(0,.46,t-.71,width*.9,3.22,2.36,"black")
                inscription(m,title,width*.84,-1.152,t+.39,"light",font="sans")
    elif title:
        width = min(width, max(5,len(title)*.94))
        reach = 1.61 if style in ("veranda","loggia","cantilever") else 1.07
        m.box(0,-reach*.45,z-.31,width,reach*1.22,1.04,accent,.08)
        m.box(0,-reach*.47,z+.62,width+.25,reach*1.33,.21,"bronze")
        inscription(m,title,width*.93,-reach*1.06,z+.17,"black" if accent in ("white","cream","gold","silver") else "white",
                    font="sans" if style in ("fins","grid","engines","screen") else "roman", cap=.58)


def model(name, s):
    m = KitMesh()
    outline = s["outline"]
    prism(m, outline, -1.47, s["eaves"], s["wall"])
    roofs(m, name, s)
    for i, (a,b) in enumerate(zip(outline, outline[1:]+outline[:1])):
        w = math.dist(a,b)
        if w < 2.7:
            continue
        start = len(m.verts)
        elevation(m, s, w, i)
        if not i:
            first = len(m.verts)
            entrance(m, name, s, w)
            street_fittings(m, name, s, w)
            if name == "the-cumberland-hotel":
                # Leave the inset Marble Arch station entrance clear.
                turn(m, first, 15.65, 0, 1, 0)
        turn(m, start, (a[0]+b[0])/2, (a[1]+b[1])/2, (b[0]-a[0])/w, (b[1]-a[1])/w)
    if "entranceRise" in s:
        seat_entrance(m, {"ground": 0, "eaves": s["eaves"]}, s["entranceRise"])
    m.verts = [(x, y, z+s["ground"]) for x,y,z in m.verts]
    return m


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("District Stone", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for name, value in PALETTE.items():
        COLORS[name] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0,2,4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name, site in SURVEY.items():
        if not only or name in only:
            export(name, model(name, site), 36000, 0)
