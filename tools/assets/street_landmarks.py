"""Individual London landmarks in Blender. Use build_assets.py street_landmarks.
Street-facing edge first (six chords for Oxford Circus), offsets east/north, ground OD and dimensions in metres.
The survey, art direction and source notes live beside this file and in content/landmarks.
"""
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import _city_streets
import photo_elevations
from _lettering import inscription
from city_landmarks import export, lathe, prism, rod, slab_y, solid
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
    if name in ("gloucester-road-station","west-kensington-station","barons-court-station","hammersmith-station","borough-station","holland-park-station","shadwell-station"):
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
    if name == "temple-church":
        # The round nave at the west end, with a windowed clerestory and lead cone.
        x, y = 16.02, 1.94
        lathe(m,x,y,[(t-.63,9.24),(t+1.01,9.24),(t+2.67,6.21),(t+6.78,6.21)],wall,32)
        lathe(m,x,y,[(t+6.61,6.55),(t+7.13,6.55),(t+13.81,.22)],"slate",32)
        for j in range(16):
            angle = j*math.pi/8
            i = len(m.verts)
            arch(m,0,-6.18,t+3.18,1.31,2.77,.28,"glass")
            m.box(0,-6.31,t+3.14,.109,.16,2.53,"cream")
            m.box(1.16,-6.06,t+2.46,.35,.57,4.27,"sand")
            rod(m,(0,-6.57,t+7.06),(0,-.17,t+13.81),.081,"lead")
            turn(m,i,x,y,math.cos(angle),math.sin(angle))
        rod(m,(x,y,t+13.61),(x,y,t+15.93),.107,"gold")
        rod(m,(x-.61,y,t+15.25),(x+.61,y,t+15.25),.09,"gold")
    elif name == "smith-square-hall":
        for sx in (-1,1):
            for sy in (-1,1):
                cx,cy = sx*11.06,sy*11.24
                m.box(cx,cy,t-.81,5.02,5.02,5.93,"limestone",.48)
                m.box(cx,cy,t+4.86,5.58,5.58,.65,"cream",.39)
                for j in range(4):
                    i = len(m.verts)
                    arch(m,0,-2.49,t+.68,1.83,3.54,.29,"iron")
                    for k in range(7):
                        m.box(0,-2.62,t+.93+k*.371,1.71,.385,.134,"lead")
                    turn(m,i,cx,cy,math.cos(j*math.pi/2),math.sin(j*math.pi/2))
                lathe(m,cx,cy,[(t+5.33,2.63),(t+6.2,2.13),(t+7.87,1.01),(t+8.23,1.33),
                                (t+8.73,1.33),(t+9.34,.53),(t+10.02,.37)],"limestone",12)
    elif name == "st-sophia":
        lathe(m,0,0,[(t-.64,7.44),(t+4.53,7.44)],wall,32)
        dome(m,0,0,t+4.47,7.89,8.39,"lead",32)
        for j in range(24):
            i = len(m.verts)
            arch(m,0,-7.41,t+.74,1.08,3.01,.31,"glass")
            m.box(.85,-7.38,t-.21,.19,.37,4.73,"cream")
            rod(m,(0,-7.41,t+6.76),(0,-4.99,t+10.73),.089,"silver")
            turn(m,i,0,0,math.cos(j*math.pi/12),math.sin(j*math.pi/12))
        for sx in (-1,1):
            for sy in (-1,1):
                dome(m,9.08*sx,4.96*sy,t,3.08,4.75,"lead",16)
        rod(m,(0,0,t+12.7),(0,0,t+15.5),.136,"gold")
        rod(m,(-.83,0,t+14.49),(.83,0,t+14.49),.116,"gold")
    elif name == "transport-museum":
        for side in (-1,1):
            for j in range(-7,8):
                cx = j*w*.061
                top = t-.41+(h+.41)*math.sqrt(1-(2*cx/w)**2)
                m.box(cx,side*d*.5,t-.48,.16,.28,top-t+.53,"jade")
        m.box(0,0,t+h-.56,4.91,d*.95,1.71,"sky")
        m.rectangular(0,0,[(t+h+1,5.32,d*.97),(t+h+2.18,.19,d*.97)],"jade")
        for j in range(-11,12):
            m.box(0,j*d*.041,t+h-.32,5.14,.134,1.51,"iron")
    elif name == "engine-rooms":
        for side in (-1,1):
            cx = side*6.79
            lathe(m,cx,2.92,[(t-.64,1.39),(t+1.83,1.39),(t+2.2,1.03),(t+8.17,.73)],"brick",12)
            for k in range(3):
                lathe(m,cx,2.92,[(t+7.26+k*.39,.89),(t+7.53+k*.39,.89)],"clay",12)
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
        b = peak-4 if s.get("detail") == "battlement" else t+(peak-t)*(.71 if form in ("bell","clock") else .49)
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
        if s.get("detail") == "steps":
            for j in range(9):
                size = r*(1.85-j*.17)
                z = t+(peak-t)*(.486+j*.054)
                m.box(0,0,z,size,size,(peak-t)*.058,"limestone")
                m.box(0,0,z-.073,size+.269,size+.269,.146,"sand")
        elif s.get("detail") == "battlement":
            z = b
            for i in (-1,1):
                for j in (-1,1):
                    a,cy = i*r*.91,j*r*.91
                    m.box(a,cy,t-.23,.65,.65,z-t+.72,"limestone")
                    lathe(m,a,cy,[(z+.33,.61),(z+.54,.67),(z+.67,.45),(z+3.71,.064)],"sand")
                    rod(m,(a,cy,z+3.51),(a,cy,z+4.37),.059,"gold")
            for i in range(4):
                mark = len(m.verts)
                m.box(0,-r,z-.21,r*1.802,.521,.694,"sand")
                for k in range(-2,3):
                    m.box(k*r*.325,-r,z+.293,r*.193,.463,.695,"limestone")
                turn(m,mark,0,0,math.cos(i*math.pi/2),math.sin(i*math.pi/2))
        elif form in ("clock","bell"):
            dome(m, 0, 0, b, r, peak-b, "lead" if form=="clock" else "copper")
        else:
            lathe(m, 0, 0, [(b-.24,r), (b+.57,r), (b+.67,r*.79), (peak-.4,.13)], "lead", 8)
            if form == "spire":
                for j in range(3):
                    rr = r*(.85-.19*j)
                    zz = b+(peak-b)*(.12+j*.22)
                    lathe(m, 0, 0, [(zz,rr), (zz+.22,rr*1.09), (zz+.43,rr*.94)], "cream")
        if s.get("detail") == "steps":
            lathe(m,0,0,[(peak-.51,.62),(peak+.71,.44),(peak+1.94,.64),(peak+2.19,.19)],"sand")
            lathe(m,0,0,[(peak+2.13,.21),(peak+2.53,.316),(peak+2.81,.146)],"limestone")
            rod(m,(0,0,peak+1.74),(.81,-.33,peak+1.11),.188,"sand",8)
        elif s.get("detail") != "battlement":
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


def landing(m, fire):
    # Floating walkway, mooring piles, rescue launch and shore power cabinet.
    m.box(0,-2.16,-.54,32.61,4.87,1.18,"iron",.34)
    m.box(0,-2.24,.51,32.84,4.98,.33,"lead",.31)
    for i in range(-7,8):
        x = i*2.15
        rod(m,(x,-4.43,.56),(x,-4.43,1.87),.064,"cream",6)
        rod(m,(x,-4.52,.39),(x,-4.93,.39),.28,"black",10)
    for z in (1.29,1.82):
        rod(m,(-15.27,-4.43,z),(15.27,-4.43,z),.059,"cream")
    for x in (-15.3,15.3):
        lathe(m,x,-2.46,[(-.68,.37),(3.25,.37),(3.44,.47)],"soot",12)
        lathe(m,x,-2.46,[(3.39,.49),(3.78,.11)],"light",12)
    m.box(-10,-2.44,.81,2.77,1.31,1.43,"red",.12)
    for i in range(7):
        m.box(-10,-3.11,1.02+i*.15,2.46,.091,.068,"silver")
    for x in ([4] if fire else [-7,6]):
        j = len(m.verts)
        outline = [(-5.41,-1.65),(2.14,-1.83),(4.36,-1.14),(5.62,0),(4.36,1.14),(2.14,1.83),(-5.41,1.65)]
        solid(m,[[(a*k,b*k,z) for a,b in outline] for k,z in ((.85,-.54),(1,1.18))],"navy")
        prism(m,[(a*1.03,b*1.04) for a,b in outline],1.07,1.39,"red" if fire else "clay")
        m.box(-.33,0,1.27,4.54,2.68,1.67,"white" if fire else "clay",.29)
        m.rectangular(-.39,0,[(2.04,4.76,2.8),(2.89,4.39,2.74)],"glass",.28,True)
        m.box(-.44,0,2.86,4.98,3.04,.24,"red" if fire else "clay",.37)
        for side in (-1,1):
            for i in range(-2,3):
                m.box(i*.83-.39,side*1.373,1.97,.086,.176,.957,"cream")
            m.box(-5.54,side*.73,.27,.87,.82,1.41,"black",.13)
            lathe(m,-1.13,side*1.12,[(3.07,.23),(3.42,.19)],"blue",10)
        rod(m,(-.31,0,3.04),(-.31,0,5.51),.064,"silver")
        rod(m,(-.31,-.87,4.41),(-.31,.87,4.41),.072,"iron")
        if fire:
            lathe(m,3.43,0,[(1.36,.41),(1.72,.42),(1.97,.23),(2.65,.18)],"red",10)
            rod(m,(3.36,0,2.59),(4.68,0,3.06),.173,"red",8)
            rod(m,(4.56,0,3.03),(4.99,0,3.17),.132,"silver",8)
        turn(m,j,x,-6.59,1,0)


def baskets(m, w):
    for j in range(9):
        x = (j-4)*w*.106
        for z in (3.392,6.734):
            rod(m,(x,.08,z+.45),(x,-1.81,z+.45),.059,"iron")
            for side in (-1,1):
                rod(m,(x,-1.76,z+.45),(x+side*.39,-1.73,z-.38),.029,"iron")
            lathe(m,x,-1.76,[(z-.95,.28),(z-.46,.667),(z-.23,.59),(z-.12,.17)],"leaf",9)
            for k in range(13):
                angle = k*2.4+j
                height = z-.813+k*.041
                radius = .486-.088*math.cos(k*.47)
                cx,cy = x+radius*math.cos(angle),-1.76+radius*math.sin(angle)
                lathe(m,cx,cy,[(height,.123),(height+.16,.192),(height+.32,.105)],
                      ("red","gold","white","leaf","wine")[int(k+j)%5],5)


def street_fittings(m, name, s, w):
    if name == "lambeth-fire":
        landing(m, True)
    elif name == "tower-lifeboat":
        i = len(m.verts)
        landing(m, False)
        turn(m,i,0,11.76,-1,0)
    elif name == "churchill-arms":
        baskets(m,w)
    elif name == "docklands-museum":
        for side in (-1,1):
            cx = side*w*.308
            m.box(cx,-.19,.47,3.53,.61,12.41,"stock")
            pediment(m,cx,-.39,12.68,4.36,1.64,"brick")
            for j in range(3):
                z = 2.67+j*3.23
                m.box(cx,-.49,z,2.18,.46,2.68,"umber")
                for k in range(-3,4):
                    m.box(cx+k*.3,-.74,z+.03,.053,.08,2.61,"iron")
                rod(m,(cx-1,-.82,z+.13),(cx+1,-.82,z+2.55),.087,"black")
            rod(m,(cx,-.33,11.97),(cx,-3.91,11.97),.17,"iron")
            rod(m,(cx,-.46,13.16),(cx,-3.65,11.93),.119,"iron")
            rod(m,(cx,-3.62,12.06),(cx,-3.62,6.71),.05,"iron")
            rod(m,(cx-.24,-3.62,6.77),(cx+.24,-3.62,6.77),.32,"bronze",10)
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
    if i and s.get("sideBays"):
        bays = min(bays, s["sideBays"])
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
        m.box(0, 0, storey-.32, width-(.71 if s.get("detail") else .86), .7, .427, "soot")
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
            if name not in ("lambeth-fire", "acton-depot", "tower-lifeboat", "fenchurch-station", "shepherds-bush-rail"):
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


def street_detail(m, s, w):
    motif, accent, t = s["detail"], s["accent"], s["eaves"]
    width = min(w*.78, 16)
    if s["entrance"] == "inn":
        base = min(3.72,t*.54)
        for j in range(s["bays"]):
            pitch = (w-.92)/s["bays"]
            x = (j+.5-s["bays"]*.5)*pitch
            for side in (-1,1):
                cx = x+side*pitch*.212
                m.box(cx,-.798,1.94,pitch*.396,.12,.068,"bronze")
                m.box(cx,-.796,.66,.051,.118,2.18,"gold")
                m.box(cx,-.669,base-.57,pitch*.362,.435,.196,"wine")
            m.box(x,-.611,.508,pitch*.878,.821,.186,"sand")
        return
    if motif == "toys":
        # A pair of red-coated wooden guards with epaulettes and tall black caps.
        for sign in (-1,1):
            x = sign*width*.429
            for side in (-1,1):
                m.box(x+side*.224,-1.06,.033,.356,.48,1.238,"navy")
                m.box(x+side*.221,-1.16,.041,.397,.69,.234,"black")
                m.box(x+side*.516,-1.04,1.25,.217,.41,1.349,"red")
                m.box(x+side*.515,-1.03,2.471,.322,.54,.18,"gold")
            m.box(x,-1.07,1.18,.869,.618,1.46,"red",.094)
            m.box(x,-1.081,1.373,.902,.671,.14,"white")
            lathe(m,x,-1.06,[(2.57,.321),(3.42,.395)],"sand",10)
            lathe(m,x,-1.06,[(3.25,.529),(4.317,.55),(4.54,.31)],"black",12)
            for k in range(4):
                rod(m,(x,-1.3,1.661+k*.256),(x,-1.46,1.661+k*.256),.056,"gold",8)
            for side in (-1,1):
                rod(m,(x+.135*side,-1.35,3.01),(x+.135*side,-1.469,3.01),.049,"iron",8)
    elif motif in ("awning","canopy","ribs"):
        # A bowed canopy with radial ribs, striped valance and suspended tie rods.
        span = min(width*.49, 5.76)
        h = min(4.793,t*.743)
        reach = 2.78
        count = 14
        for j in range(count):
            a,b = (2*k/count-1 for k in (j,j+1))
            x0,x1 = span*a,span*b
            z0,z1 = h+.89*(1-a*a),h+.89*(1-b*b)
            colour = ("cream" if j%2 else accent) if motif=="awning" else "sky"
            slab_y(m,[(x0+.012,z0-.143),(x1-.012,z1-.143),(x1-.012,z1),(x0+.012,z0)],-reach,-.947,colour)
            rod(m,(x0,.074,z0),(x0,-reach-.04,z0),.058,"bronze",6)
            rod(m,(x0-.022,-reach-.064,z0-.096),(x1+.022,-reach-.064,z1-.096),.087,accent,7)
            if motif == "awning":
                m.box((x0+x1)*.5,-reach,(z0+z1)*.5-.385,x1-x0-.015,.087,.36,colour)
        for side in (-1,1):
            rod(m,(side*span,-.112,h+1.63),(side*span,-reach,h-.017),.061,"iron",6)
            rod(m,(side*span,-.12,h-.029),(side*span,-reach-.123,h-.029),.102,accent,8)
            for j in range(3):
                x = side*span*(.18+j*.29)
                lathe(m,x,-2.243,[(h-.46,.094),(h-.26,.196),(h-.075,.164)],"light")
                rod(m,(x,-2.243,h-.23),(x,-2.243,h+.87),.044,"bronze")
    elif motif == "bay":
        for sign in (-1,1):
            x = w*.31*sign
            r = min(w*.125,1.94)
            for k in range(1,s["levels"]):
                dz = t/s["levels"]
                z = k*dz
                m.box(x,-.46,z+.09,2*r,1.81,dz-.156,"glass",.36,True)
                m.box(x,-.424,z-.044,2*r+.21,2.057,.35,"sand",.392)
                for side in (-1,1):
                    m.box(x+side*r*.39,-1.342,z+.24,.114,.159,dz-.21,"cream")
                    m.box(x+side*(r-.314),-1.302,z+.153,.159,.195,dz-.167,"cream")
                m.box(x,-1.334,z+dz*.64,r*2-.64,.165,.094,"cream")
            m.rectangular(x,-.544,[(t-.21,2*r+.26,2.24),(t+1.42,r*.41,.42)],"slate")
    elif motif == "crane":
        x = w*.287
        rod(m,(x,-.95,t-3.21),(x,-.95,t+1.49),.159,"iron",8)
        rod(m,(x,-.95,t-1.06),(x,-3.62,t+.94),.142,"bronze",6)
        rod(m,(x,-.94,t+1.42),(x,-3.62,t+.928),.058,"iron",6)
        rod(m,(x,-3.611,t+.896),(x,-3.611,t-1.681),.036,"black",6)
        rod(m,(x-.17,-3.61,t+.929),(x+.17,-3.61,t+.929),.25,"iron",12)
        for j in range(6):
            a,b = (k*math.pi/4 for k in (j,j+1))
            rod(m,(x,-3.831+.22*math.cos(a),t-1.69-.22*math.sin(a)),
                (x,-3.831+.22*math.cos(b),t-1.69-.22*math.sin(b)),.058,"bronze",6)
    elif motif == "fins":
        count = min(20,s["bays"]+2)
        for j in range(count):
            x = (j+.5-count*.5)*(w-.67)/count
            reach = .85+.33*math.cos(math.pi*2*j/count)
            m.box(x,-reach*.46,4.52,.149,reach,t-4.161,"silver")
            m.box(x,-reach,4.64,.155,.118,t-4.48,accent)
            if not j%3:
                rod(m,(x,-reach,4.593),(x,-.18,3.51),.091,"lead")
    elif motif == "scroll":
        for x in (-w*.33,0,w*.33):
            span = min(w*.28,6.1)
            for j in range(5):
                size = span*(1-j*.176)
                m.box(x,.087,t-.421+j*.639,size,.882,.696,s["wall"])
                m.box(x,.076,t+.11+j*.639,size+.183,1.069,.173,"cream")
            arch(m,x,-.421,t+.163,span*.256,1.85,.191,"glass")
            lathe(m,x,0,[(t+2.84,.228),(t+3.39,.222),(t+3.52,.312),(t+3.85,.063)],"sand")
    elif motif == "curve":
        # Curved concrete screen and projecting drum on the Gorilla House.
        r = min(5.65,w*.31)
        for j in range(20):
            a,b = (math.pi*k/20 for k in (j,j+1))
            mark = len(m.verts)
            h = (a+b)*.5
            m.box(0,0,.17,r*.164,.226,3.97,"white" if j<8 else "glass")
            m.box(0,-.11,.224,.073,.131,4.04,"iron")
            m.box(0,0,4.146+.012*(j%2),r*.179,.681,.318,"cream")
            turn(m,mark,r*math.cos(h),r*.52-r*math.sin(h),math.sin(h),math.cos(h))


def quadrant_bay(m, w, t, accent, central, shop, column):
    # Two upper storeys behind a giant Ionic order, with the fourth above the entablature.
    m.box(0,-.156,.02,w-.081,.55,5.27,accent)
    m.box(0,-.38,.31,w-.59,.31,4.19,"glass",sheen=True)
    for side in (-1,1):
        m.box(side*w*.233,-.541,.28,.079,.123,4.35,"bronze")
        m.box(side*(w*.5-.293),-.432,.106+.018*side,.286,.67,4.78,"iron")
    for side in (-1,1):
        m.box(side*.094,-.586,.264,.079,.14,3.341,"bronze")
        m.box(side*.239,-.605,1.097,.057,.232,.82,"gold")
        x = side*(w*.5-.538)
        m.box(x,-.422,.14,.445,.914,.425,"bronze")
        m.box(x,-.411,4.471,.47,.861,.193,"gold")
        lathe(m,x,-.894,[(3.58,.093),(3.698,.152),(4.135,.192)],"light",6)
        lathe(m,x,-.894,[(4.116,.201),(4.205,.216),(4.413,.057)],"iron",6)
    m.box(0,-.51,3.52,w-.284,.192,.116,"gold")
    m.box(0,-.38,4.61,w-.052,.607,.973,accent)
    if shop:
        inscription(m,shop,w*.865,-.693,5.079,"gold",font="sans",cap=.51)
    for z,h in ((5.61,.351),(10.018,.176),(14.102,.419),(14.684,.283),(t-1.314,.318)):
        m.box(0,-.134,z,w-.063,1.189,h,"cream")
    for j,z in enumerate((6.23,10.574,15.315)):
        h = 3.174 if j<2 else 2.614
        span = min(w*.548,2.52)
        m.box(0,-.113,z-.171,span+.419,.53,h+.423,"cream")
        m.box(0,-.296,z,span,.281,h,"glass" if j!=1 else "blue",sheen=True)
        for k in (-1,0,1):
            m.box(k*span*.248,-.438,z+.035,.046,.097,h-.047,"bronze")
        for k in range(1,4):
            m.box(0,-.473,z+k*h*.25,span-.046,.085,.067,"cream")
        m.box(0,-.334,z-.244,span+.54,.744,.229,"sand")
        if not j:
            rail(m,0,-.417,z-.071,span+.517,1.1,"bronze")
        if j==1 and central:
            pediment(m,0,-.61,z+h+.014,span+.418,.439)
    if column:
        x = -w*.5
        lathe(m,x,-.613,[(5.67,.617),(6.03,.645),(6.169,.533),(6.39,.464),
                         (9.031,.468),(13.11,.389),(13.25,.479),(13.421,.512)],"limestone",14)
        for j in range(7):
            a = j*math.pi/8+math.pi/8
            rod(m,(x+.445*math.cos(a),-.613-.445*math.sin(a),6.47),
                (x+.379*math.cos(a),-.613-.379*math.sin(a),13.151),.044,"cream",5)
        for side in (-1,1):
            cx = x+side*.419
            for r,cy,colour in ((.29,-1.138,"cream"),(.197,-1.161,"sand"),(.095,-1.194,"limestone")):
                rod(m,(cx,-.51-r,13.596),(cx,cy,13.596),r,colour,12)
        m.box(x,-.524,13.491,1.292,1.031,.713,"cream")
        m.box(x,-.501,14.014,1.41,1.276,.218,"sand")
    if central:
        m.box(0,.222,t-.626,2.703,2.014,3.65,"cream")
        m.box(0,-.713,t+.16,1.791,.369,2.312,"navy")
        for side in (-1,1):
            m.box(side*1.1,-.751,t+.082,.273,.662,2.644,"limestone")
            rod(m,(side*1.68,-.923,t+2.631),(side*.344,-.923,t+3.283),.162,"cream",6)
        m.box(0,-.928,t+.187,.103,.115,2.391,"cream")
        m.box(0,-.936,t+1.477,1.844,.128,.134,"cream")
        lathe(m,0,-.494,[(t+2.82,.208),(t+3.16,.212),(t+3.41,.381),(t+3.85,.182),(t+4.02,.235)],"sand",10)


def quadrant(m, s):
    # Each surveyed quadrant starts with six chords across the concave corner.
    p, t = s["outline"], s["eaves"]
    prism(m,p,-1.51,t,"limestone")
    solid(m,[[(x*f,y*f,t+z) for x,y in p] for z,f in ((-.47,1),(3.22,.94),(5.17,.79))],"slate")
    for i,(a,b) in enumerate(zip(p,p[1:]+p[:1])):
        w = math.dist(a,b)
        u,v = (b[0]-a[0])/w,(b[1]-a[1])/w
        mark = len(m.verts)
        if i<6:
            # Slightly stagger the courses where their returns meet on the inside curve.
            for z,d,h,colour in ((.103,.64,.369,"flint"),(5.423,1.46,.467,"sand"),
                                 (14.393,1.59,.446,"limestone"),(t-.491,1.932,.621,"cream")):
                m.box(0,-.224,z+i*.006,w+.48,d,h,colour)
        elif i in (6,len(p)-1):
            count = max(1,round(w/4.33))
            pitch = w/count
            for j in range(count):
                k = j if i==6 else count-1-j
                first = len(m.verts)
                if k<3:
                    quadrant_bay(m,pitch,t,s["accent"],k==1,"",k>0)
                else:
                    m.box(0,-.166,.17,pitch-.093,.55,5.374,s["accent"])
                    m.box(0,-.438,.41,pitch-.586,.233,3.93,"glass",sheen=True)
                    m.box(0,-.461,4.641,pitch-.147,.167,.139,"gold")
                    for side in (-1,1):
                        m.box(side*pitch*.168,-.566,.43,.094,.141,3.878,"bronze")
                        m.box(side*(pitch*.5-.178),-.334,.219,.303,.625,5.274,"iron")
                    for level,z in enumerate((6.23,10.574,15.315)):
                        h = 2.614 if level==2 else 3.174
                        m.box(0,-.117,z-.132,pitch*.721,.398,h+.327,"cream")
                        m.box(0,-.244,z,pitch*.608,.318,h,"blue" if j%3 else "glass",sheen=True)
                        m.box(0,-.391,z+.037,.122,.155,h-.067,"cream")
                        for fraction in (.37,.69):
                            m.box(0,-.422,z+fraction*h,pitch*.611,.098,.085,"limestone")
                        m.box(0,-.252,z-.263,pitch*.747,.674,.228,"sand")
                    for z in (5.603,14.136,t-.495):
                        m.box(0,-.226,z,pitch-.036,1.062,.382,"cream")
                    if k >= count-3:
                        m.box(-pitch*.5,-.337,5.74,.64,.81,8.65,"cream")
                        m.box(-pitch*.5,-.437,13.746,.942,.968,.482,"sand")
                        pediment(m,0,-.537,9.53,pitch*.74,.615)
                    if k%2 or k>=count-3:
                        m.box(0,1.142,t-.251,1.647,2.95,2.469,"lead")
                        m.box(0,-.287,t+.171,1.238,.273,1.767,"navy")
                        m.box(0,-.39,t+.193,.09,.166,1.721,"cream")
                        pediment(m,0,-.354,t+2.121,1.798,.513)
                turn(m,first,(j+.5)*pitch-w*.5,0,1,0)
            span = min(3,count)*pitch
            cx = (w-span)*(-.5 if i==6 else .5)
            m.rectangular(cx,3.44,[(t-.37,span,7.5),(t+4.672,span-.925,6.023),
                                   (t+6.031,span-2.241,4.313)],"slate")
            m.box(cx,3.44,t+5.954,span-1.891,4.456,.269,"lead")
            if count>=8:
                end = (w-span)*(.5 if i==6 else -.5)
                m.rectangular(end,4,[(t-.164,span,8.136),(t+4.35,span-1.8,6.27),
                                     (t+5.636,span-3.43,4.051)],"slate")
                for side in (-1,1):
                    x = end+side*span*.343
                    m.box(x,4,t+2.719,1.467,1.178,3.329,"limestone")
                    m.box(x,4,t+5.871,1.562,1.29,.317,"sand")
                    for n in (-1,0,1):
                        lathe(m,x+n*.434,4,[(t+6.12,.139),(t+6.752,.153),(t+6.875,.194)],"clay")
            for side in (-1,1):
                x = cx+side*span*.312
                m.box(x,.621,t+.35,1.673,1.88,2.206,"lead")
                m.box(x,-.298,t+.611,1.233,.177,1.681,"glass")
                m.box(x,-.394,t+.68,.081,.107,1.548,"cream")
                pediment(m,x,-.378,t+2.38,1.934,.45)
        elif w>3.2:
            for j in range(max(1,int(w/4.13))):
                x = (j+.5)*w/max(1,int(w/4.13))-w*.5
                for k in range(4):
                    m.box(x,-.061,k*4.63+.877,1.962,.266,3.092,"blue" if k else s["accent"])
                    m.box(x,-.178,k*4.63+.762,2.273,.425,.163,"cream")
        turn(m,mark,(a[0]+b[0])*.5,(a[1]+b[1])*.5,u,v)
    words = s["lettering"].split()
    for j in range(3):
        a,b = p[2*j],p[2*j+2]
        w = math.dist(a,b)
        mark = len(m.verts)
        text = words[j] if len(words)==3 else s["lettering"] if j==1 else ""
        quadrant_bay(m,w,t,s["accent"],j==1,text,True)
        if j==2:
            # A terminal column where the second return starts.
            lathe(m,w*.5,-.593,[(5.654,.629),(6.116,.614),(6.364,.453),(13.264,.411),
                                (13.491,.636),(14.124,.651)],"cream",12)
        turn(m,mark,(a[0]+b[0])*.5,(a[1]+b[1])*.5,(b[0]-a[0])/w,(b[1]-a[1])/w)


def exhibition_front(m, name, w, t):
    """Local frames facing Exhibition Road, with the entrance at x = 0."""
    if name == "imperial-entrance":
        # Blue fritted curtain wall in front of the atrium, steel spider fittings, cable stays.
        pitch = (w-.6)/12
        for i in range(12):
            x = (i-5.5)*pitch
            for j in range(7):
                z = 5.35+j*2.23
                tone = ("blue", "sky", "navy", "blue", "glass")[(i*7+j*3+i*j)%5]
                m.box(x,-.945,z,pitch-.048,.092,2.188,tone,sheen=True)
                for side in (-1, 1):
                    rod(m,(x+side*(pitch/2-.091),-.86,z+.12),(x+side*(pitch/2-.091),-1.06,z+.12),.046,"silver",6)
            m.box(x,-.41,5.04,.078,1.37,t-5.15,"silver")
        for i in (-4,-2,0,2,4):
            rod(m,(i*pitch,-.99,9.22),(i*pitch,-3.36,4.46),.04,"silver")
            m.box(i*pitch,-1.52,4.087,.118,3.92,.29,"silver")
        m.box(0,-1.56,4.28,w*.84,3.67,.115,"sky",sheen=True)
    elif name == "city-guilds":
        # Projecting bands and deep return fins to the long teaching block.
        for i in range(1,6):
            m.box(0,-.34,i*t/5-.686,w-.22,1.98,.302,"limestone")
        for i in range(20):
            x = (i-9.5)*w/20
            m.box(x,-.54,4.1,.17,1.74,t-4.58,"white")
            m.box(x+.122,-1.13,4.19,.063,.463,t-4.77,"bronze")
    elif name == "goethe":
        for side in (-1,1):
            x = side*w*.387
            rod(m,(x,.1,9.2),(x,-2.21,9.2),.052,"iron",8)
            m.box(x,-1.26,5.44,.095,1.61,3.77,"leaf")
            for i in range(3):
                m.box(x,-1.187,6.12+i*.294,.118,1.09,.163,"white")


def ark(m, outline):
    """The Ark, Talgarth Road. Stepped hull on brick piers, with a glazed bridge above the roof."""
    def ring(z, scale):
        return [(x*scale, y*scale, z) for x,y in outline]

    prism(m, outline, -1.47, .34, "flint")
    solid(m, [ring(.22,.742),ring(6.7,.77)], "glass", True)
    for a,b in zip(outline, outline[1:]+outline[:1]):
        count = max(1,round(math.dist(a,b)/8))
        for j in range(count):
            x,y = [(.5+j)/count*(q-p)+p for p,q in zip(a,b)]
            m.rectangular(x*.773,y*.773,[(.18,2.01,2.01),(5.64,2.32,2.32),(6.29,3.1,3.1)],"brick",.24)
            m.box(x*.773,y*.773,5.51,2.81,2.81,.47,"sand",.13)
    for floor in range(7):
        base = 5.93+floor*3.38
        scale = .81+.194*math.sin((floor+1)*math.pi/16)
        solid(m,[ring(base-.13,scale-.02),ring(base+3.36,scale)],"glass",True)
        solid(m,[ring(base-.21,scale-.045),ring(base+.46,scale+.018),ring(base+.88,scale+.018)],"clay")
        for h in (.41,.89,2.93):
            solid(m,[ring(base+h-.06,scale+.021),ring(base+h+.043,scale+.021)],"bronze")
        for a,b in zip(outline,outline[1:]+outline[:1]):
            count = max(2,round(math.dist(a,b)/1.72))
            for j in range(count):
                x,y = [p+(q-p)*j/count for p,q in zip(a,b)]
                rod(m,(x*(scale-.016),y*(scale-.016),base+.72),
                    (x*scale,y*scale,base+3.18),.083,"bronze",6)
    solid(m,[ring(29.26,1.01),ring(29.89,.99),ring(30.47,.88)],"clay")
    m.rectangular(-4,1,[(30.14,28,15),(31.46,25,14),(32.22,26,14)],"iron",1.2)
    m.rectangular(-4,1,[(32.09,26,14),(35.04,30,16)],"blue",1,True)
    m.box(-4,1,34.89,31,17,.56,"cream",1.12)
    for i in range(15):
        for sign in (-1,1):
            rod(m,(-4+(i-7)*1.77,1+sign*7,32.16),(-4+(i-7)*2.04,1+sign*8,35.16),.092,"silver")
    for x in (-14,6):
        lathe(m,x,1,[(35.27,.23),(39.4,.121),(40.6,.065)],"iron")
        rod(m,(x-1.7,1,38.24),(x+1.7,1,38.24),.08,"white")
        for j in (-1,1):
            rod(m,(x+.043*j,1,39.33),(x+j*4,1,35.31),.044,"silver")
    m.box(-6,20,3.7,16,6,.54,"bronze",.22)
    m.box(-6,22.7,3.8,13,1,1.53,"iron")
    mark = len(m.verts)
    inscription(m,"THE ARK",9.4,-23.2,4.56,"white",cap=1.12)
    turn(m,mark,-6,0,-1,0)


def studios(m, w):
    # Eight artists' houses. Each north-light window has a fan of glazing bars
    # and a pair of opening sashes above the lower-ground entrance.
    pitch = w/8
    for j in range(8):
        x = (j-3.5)*pitch
        m.box(x,-.12,.05,pitch-.07,.51,10.48,"brick")
        arch(m,x,-.28,3.85,5.99,6.37,.29,"sand")
        arch(m,x,-.53,4.09,5.61,5.87,.24,"blue")
        for k in range(-3,4):
            m.box(x+k*.789,-.78,4.06,.071,.111,3.14,"iron")
        for k in range(3):
            m.box(x,-.812,4.813+k*1.13,5.63,.13,.081,"cream")
        for k in range(1,10):
            a = math.pi*k/10
            rod(m,(x+.063*math.cos(a),-.811,7.16+.063*math.sin(a)),(x+2.84*math.cos(a),-.811,7.16+2.84*math.sin(a)),.046,"iron")
        m.box(x,-.467,3.72,6.18,.97,.26,"cream")
        m.box(x,-.481,10.22,6.6,.991,.24,"sand")
        arch(m,x-2.16,-.36,.03,1.46,3.42,.28,"cream")
        arch(m,x-2.16,-.59,.07,1.18,3.21,.18,"jade")
        for k in range(3):
            dx = x-.65+1.42*k
            m.box(dx,-.357,.77,1.3,.24,2.47,"cream")
            m.box(dx,-.473,.91,1.16,.16,2.18,"glass")
            m.box(dx,-.57,2.28,1.18,.086,.078,"white")
        m.box(x+pitch*.5-.2,-.14,.27,.59,1.01,11.01,"brick")
        m.box(x+pitch*.5-.2,-.16,11.1,.792,1.23,.29,"sand")


def booking_hall(m, width):
    # Gloucester Road, east return. The District hall's light masonry meets
    # the oxblood tiled arches of the Piccadilly entrance.
    for j in range(5):
        x = (j-2)*width/5
        colour = "wine" if j<2 else "cream"
        m.box(x,-.38,.05,width/5-.04,.926,9.4,colour)
        for k in range(3):
            m.box(x,-.83,3.87+k*.215,width/5-.016,.17,.115,"sand" if j>1 else "clay")
        arch(m,x,-.81,4.71,4.71,4.11,.18,"sand")
        arch(m,x,-.95,4.89,4.35,3.74,.162,"glass")
        for k in range(-2,3):
            m.box(x+k*.78,-1.098,4.87,.09,.124,3.79-.334*k*k,"cream")
        m.box(x,-.849,.02,4.33,.383,3.76,"iron")
        for k in (-1,0,1):
            m.box(x+k*1.4,-1.06,.11,1.29,.137,3.45,"blue")
            m.box(x+k*1.4,-1.151,1.37,1.25,.098,.119,"bronze")
        m.box(x,-.613,9.24,width/5-.031,1.21,.37,"sand")
    m.box(0,-1.12,3.64,17,1.21,1.03,"navy")
    inscription(m,"GLOUCESTER ROAD",15,-1.725,4.146,"white",font="sans")



def street_face(m, outline, i, start):
    a, b = outline[i], outline[(i+1) % len(outline)]
    w = math.dist(a,b)
    turn(m,start,(a[0]+b[0])/2,(a[1]+b[1])/2,(b[0]-a[0])/w,(b[1]-a[1])/w)


def soane(m, outline):
    # Gunnersbury Lane. The screen continues above the classroom block.
    prism(m,outline,-1.47,9.02,"limestone")
    start = len(m.verts)
    m.box(0,-.12,.03,17.72,.39,8.85,"glass",sheen=True)
    for j in range(19):
        x = (j-9)*.968
        m.box(x,-.32,.04,.073,.148,8.96,"iron")
        if j < 18:
            m.box(x+.481,-.31,.18,.85,.08,2.6,"sky" if j in (10,11,12,13) else "blue",sheen=True)
    for z in (2.9,3.34,6.66,8.83):
        m.box(0,-.348,z,17.67,.18,.123,"iron")
    for j in range(13):
        m.box(0,-.49,6.78+j*.156,17.61,.265,.075,"black")
    for j in range(29):
        x = (j-14)*.624
        m.box(x,-.71,3.07,.109,.63,8.47,"iron")
        m.box(x,-1.038,3.09,.065,.052,8.42,"black")
    for z in (3.05,11.46):
        m.box(0,-.764,z,17.66,.57,.117,"black")
    for x in (-.99,.99):
        m.box(x,-.45,.09,1.9,.18,2.75,"glass",sheen=True)
        m.box(x*.17,-.55,1.02,.054,.14,.83,"silver")
    # Low pale entrance wall, open at the gates.
    for x,w in ((-5.67,6.43),(6.44,4.87)):
        m.box(x,-2.78,-.3,w,.39,1.77,"limestone")
        m.box(x,-2.78,1.44,w+.08,.48,.081,"white")
        for j in range(14):
            m.box(x,-2.97,.045+j*.1,w-.026,.026,.01,"silver")
    inscription(m,"ARK SOANE ACADEMY",4.79,-2.99,1.126,"iron",x=-5.67,font="sans",cap=.304)
    m.box(0,-1.4,-.29,17.81,3.13,.34,"flint")
    street_face(m,outline,0,start)


def oldham_terrace(m, outline):
    # The minaret and the main dome stand separately on the Oldham Terrace side.
    prism(m,outline,-1.47,8.97,"buff")
    prism(m,[(x*1.005,y*1.005) for x,y in outline],8.92,9.18,"lead")
    start = len(m.verts)
    for i in (0,1,2):
        x = (i-1)*1.87
        arch(m,x,-.05,4.9,1.65,3.21,.135,"umber")
        arch(m,x,-.15,5.04,1.43,2.94,.092,"glass")
        for j in range(3):
            m.box(x,-.246,5.53+j*.66,1.446,.082,.081,"umber")
        m.box(x,-.121,4.84,1.81,.41,.115,"cream")
    for x in (-1.88,1.88):
        arch(m,x,-.09,.19,3.29,3.73,.142,"umber")
        arch(m,x,-.18,.32,3.014,3.45,.104,"glass")
        for j in range(5):
            m.box(x+(j-2)*.532,-.29,.362,.055,.083,2.107,"umber")
        m.box(x,-.28,2.415,3.04,.135,.109,"umber")
    for x in (-5.61,5.61):
        rod(m,(x,-.187,.02),(x,-.187,8.98),.115,"silver",8)
    m.box(0,-.11,8.73,11.84,.42,.276,"limestone")
    lathe(m,-.93,6.02,[(8.68,4.02),(9.55,4.26),(9.82,4.21)],"cream",32)
    lathe(m,-.93,6.02,[(9.72+3.67*math.sin(i*.15),4.23*math.cos(i*.15)) for i in range(11)],"dome-green",32)
    lathe(m,-.93,6.02,[(13.29,.12),(13.76,.071),(13.84,.15),(14.04,.061),(14.41,.036)],"silver")
    x,y = 5.48,4.62
    lathe(m,x,y,[(8.52,.96),(16.6,.91),(16.93,1.167)],"buff")
    lathe(m,x,y,[(11.1,.88),(11.55,1.35),(11.72,1.48),(12.97,1.48),(13.08,1.55)],"limestone")
    lathe(m,x,y,[(16.83,1.04),(17.29,1.32),(17.41,1.34)],"cream")
    lathe(m,x,y,[(17.33,.84),(18.65,.85)],"jade")
    for j in range(8):
        theta=(j+.5)*math.pi/4
        lathe(m,x+.99*math.cos(theta),y+.99*math.sin(theta),[(17.3,.104),(18.74,.101)],"white")
    lathe(m,x,y,[(18.61,1.27),(18.77,1.39),(18.9,.91)],"cream")
    dome(m,x,y,18.84,.891,1.18,"dome-green",16)
    lathe(m,x,y,[(19.93,.08),(20.53,.032)],"silver")
    street_face(m,outline,0,start)
    for i in (1,9,len(outline)-1):
        start = len(m.verts)
        w = math.dist(outline[i],outline[(i+1)%len(outline)])
        m.box(0,-.083,8.78,w,.34,.221,"limestone")
        for x in (-w*.26,w*.26):
            for z in (1.19,5.77):
                arch(m,x,-.041,z,1.063,1.83,.121,"umber")
                arch(m,x,-.131,z+.08,.892,1.65,.094,"glass")
                m.box(x,-.151,z-.042,1.24,.354,.096,"cream")
        street_face(m,outline,i,start)


def ismaili(m, outline):
    # The arcade turns the corner at Exhibition Road. Above it are two setbacks.
    prism(m,outline,-1.47,12.06,"pale-stone")
    def layer(z, scale):
        return [(x*scale,y*scale,z) for x,y in outline]

    solid(m,[layer(11.9,1.009),layer(13.55,.921)],"limestone")
    solid(m,[layer(13.38,.904),layer(15.57,.904)],"pale-stone")
    solid(m,[layer(15.49,.923),layer(16.26,.841)],"limestone")
    m.rectangular(0,1,[(16.05,17,10),(18.87,17,10)],"pale-stone",.32)
    m.box(0,1,18.81,17.15,10.12,.139,"lead",.23)
    for i,count in enumerate((9,6,9,4)):
        start = len(m.verts)
        w = math.dist(outline[i],outline[(i+1)%4])
        pitch = (w-1.8)/count
        m.box(0,-.035,-.23,w-.19,.28,1.18,"flint")
        for j in range(count):
            x = (j-(count-1)*.5)*pitch
            r = pitch*.401
            # Clipped corners to the deep, bronze-framed lower windows.
            slab_y(m,[(x-r,.94),(x+r,.94),(x+r,6.42),(x+r-.42,6.86),
                      (x-r+.42,6.86),(x-r,6.42)],-.23,.07,"soot")
            m.box(x,-.218,1.12,r*1.86,.094,5.19,"glass",sheen=True)
            for k in range(5):
                m.box(x+(k-2)*r*.371,-.288,1.09,.054,.119,5.42,"bronze")
            for z in (1.27,1.49,1.71,1.93,2.15,2.37,4.68,6.17):
                m.box(x,-.287,z,1.903*r,.131,.062,"bronze")
            m.box(x,-.311,.883,2*r+.07,.324,.168,"limestone")
            for k in range(-1,2) if i==0 and j%3==1 else (0,):
                u=x+k*.62
                m.box(u,-.046,8.37,.42,.184,2.16,"soot")
                m.box(u,-.131,8.48,.24,.065,1.99,"glass")
                m.box(u,-.168,8.51,.039,.048,1.897,"silver")
            if i==0:
                m.box(x*.9,1.331,13.58,pitch-.63,.41,1.75,"iron")
                for k in range(7):
                    m.box(x*.9+(k-3)*pitch*.114,1.152,13.57,.086,.147,1.79,"silver")
        for j in range(count+1):
            m.box((j-count*.5)*pitch,-.035,.12,.043,.116,11.81,"silver")
        street_face(m,outline,i,start)



def sash(m, x, z, w, height):
    m.box(x,-.06,z,w+.182,.21,height+.17,"cream")
    m.box(x,-.159,z+.076,w,.092,height,"glass",sheen=True)
    for h in range(1,6):
        m.box(x,-.21,z+.076+height*h/6,w+.023,.047,.06 if h==3 else .028,"white")
    for j in (-1,1):
        m.box(x+j*w/6,-.204,z+.061,.035,.056,height+.02,"cream")
    m.box(x,-.107,z-.062,w+.29,.375,.146,"limestone")


def charity_house(m, outline):
    # No 1 Greek Street has five bays and a four-bay return to Soho Square.
    prism(m,outline,-1.47,10.94,"soot")
    for i,bays in ((0,5),(len(outline)-1,4)):
        start = len(m.verts)
        w = math.dist(outline[i],outline[(i+1)%len(outline)])
        m.box(0,1.57,10.72+i*.007,w-.16,3.41,2.35,"slate",.16)
        for z in (3.43,10.48,10.85):
            m.box(0,-.023,z,w-.03,.46,.154,"limestone")
        m.box(0,-.043,6.93,w-.175,.264,.637,"wine")
        inscription(m,"HOUSE OF CHARITY",w*.883,-.194,7.24,"gold",cap=.39)
        pitch=(w-.86)/bays
        for j in range(bays):
            x=(j-(bays-1)*.5)*pitch
            if not i and j==3:
                m.box(x,-.084,.06,1.68,.427,2.86,"iron")
                for sign in (-1,1):
                    m.box(x+sign*.936,-.113,.05,.247,.527,2.96,"cream")
                m.box(x,-.077,2.947,2.41,.793,.249,"cream")
            else:
                sash(m,x,.563,1.29,2.21)
            sash(m,x,3.976,1.31,2.43)
            sash(m,x,7.974,1.16,1.994)
            if j%2==1:
                m.box(x,-.12,11.18,1.27,.572,1.56,"lead")
                m.box(x,-.423,11.32,.94,.08,1.28,"glass")
                m.box(x,-.236,12.65,1.38,.72,.164,"cream")
        street_face(m,outline,i,start)


def school(m, outline):
    prism(m,outline,-1.47,8.95,"umber")
    for i in range(4):
        start = len(m.verts)
        w=math.dist(outline[i],outline[(i+1)%4])
        for x in (-w*.46,-w*.147,w*.147,w*.46):
            m.box(x,-.036,.08,.413,.34,8.76,"brick")
        for z in (.155,8.139,8.77):
            m.box(0,-.056,z,w+.01,.591,.157,"cream")
        for j in (-1,0,1):
            x=j*w*.302
            if i or j:
                sash(m,x,1.17,1.49,2.59)
                sash(m,x,5.24,1.48,1.83)
                for z in (3.914,7.197):
                    m.box(x,-.042,z,1.809,.29,.24,"brick")
                    m.box(x,-.161,z-.05,.211,.146,.34,"sand")
        if not i:
            m.box(0,-.194,.07,1.79,.494,3.29,"iron")
            for sign in (-1,1):
                x=sign*1.045
                m.box(x,-.254,.043,.357,.579,3.502,"limestone")
                for k in range(-2,3):
                    rod(m,(x+.058*k,-.54,.373),(x+.058*k,-.54,3.3),.026,"sand",6)
                m.box(x,-.212,3.27,.564,.792,.297,"cream")
            for j in range(3):
                m.box(0,-.241,3.545+j*.121,2.84+j*.218,1.032+j*.13,.154,"limestone")
            arch(m,0,-.124,5.17,1.71,2.28,.327,"brick")
            arch(m,0,-.32,5.29,1.363,2.023,.211,"soot")
            m.box(0,-.44,5.21,1.216,.91,.163,"cream")
            # The Blue Coat scholar in the niche above the porch.
            for x in (-.108,.108):
                rod(m,(x,-.68,5.383),(x,-.68,5.89),.071,"gold",8)
                m.box(x,-.716,5.36,.158,.245,.096,"iron")
            lathe(m,0,-.648,[(5.645,.286),(6.096,.159),(6.467,.234),(6.546,.114)],"navy",12)
            for sign in (-1,1):
                rod(m,(sign*.146,-.671,6.423),(sign*.241,-.81,6.041),.071,"navy",8)
            lathe(m,0,-.648,[(6.49,.091),(6.623,.149),(6.788,.152),(6.86,.071)],"sand",12)
            lathe(m,0,-.645,[(6.759,.17),(6.91,.108)],"umber",12)
            clock(m,0,-.192,8.134,.473)
        street_face(m,outline,i,start)


def boathouse(m, outline):
    prism(m,outline,-1.47,7.87,"stock")
    start=len(m.verts)
    w=math.dist(*outline[:2])
    for i in range(10):
        x=(i-4.5)*(w-.45)/10
        arch(m,x,-.012,3.51,1.66,3.27,.171,"brick")
        arch(m,x,-.113,3.552,1.295,3.019,.143,"cream")
        arch(m,x,-.209,3.64,1.11,2.822,.097,"glass")
        m.box(x,-.309,5.824,1.334,.099,.11,"cream")
        m.box(x,-.298,3.62,.054,.087,2.22,"white")
    for i in range(5):
        x=(i-2)*(w-.17)/5
        m.box(x,-.103,-.16,3.46,.36,3.391,"iron")
        for j in range(7):
            m.box(x+(j-3)*.451,-.298,.065,.036,.056,3.021,"soot")
    for h in (3.19,7.141,7.718):
        m.box(0,-.117,h,w-.05,.521,.172,"brick")
    for x in (-w*.457,.1,w*.453):
        m.box(x,.381,7.339,.794,.926,2.106,"stock")
        m.box(x,.381,9.361,.876,1.02,.153,"brick")
    for z,y in ((3.36,-1.673),(7.85,-.18)):
        m.box(0,y/2,z-.117,w-.18,abs(y)+.32,.199,"iron")
        m.box(0,y,z+.914,w-.16,.094,.096,"silver")
        for j in range(41):
            x=(j-20)*(w-.33)/40
            m.box(x,y,z-.023,.039,.05,.992,"iron")
            if j<40:
                rod(m,(x,y,.09+z),(x+(w-.33)/40,y,.926+z),.025,"silver")
    m.box(0,-1.723,2.987,6.82,.15,.463,"navy")
    inscription(m,"LONDON ROWING CLUB",6.34,-1.814,3.216,"white",font="sans",cap=.255)
    street_face(m,outline,0,start)


def poppy_works(m, outline):
    # Petersham Road is downhill. The entrance is on the low side of the site.
    prism(m,outline,-2.48,11.36,"soot")
    for i,a in enumerate(outline):
        w=math.dist(a,outline[(i+1)%len(outline)])
        if w<5: continue
        start=len(m.verts)
        for floor in range(3):
            z=floor*3.73
            m.box(0,-.062,z+3.067,w-.04,.382,.562,"limestone")
            bays=round(w/1.48)
            for j in range(bays):
                x=(j-(bays-1)*.5)*(w-.47)/bays
                m.box(x,-.087,z+.978,(w-.51)/bays-.045,.253,2.014,"glass",sheen=True)
                m.box(x,-.184,z+2.497,(w-.51)/bays,.106,.063,"silver")
        if not i:
            m.box(0,-.18,.044,3.612,.451,2.963,"glass",sheen=True)
            for x in (-1.79,0,1.79):
                m.box(x,-.413,.061,.121,.09,2.951,"white")
            for sign in (-1,1):
                x=sign*3.4
                m.box(x,-1.81,-.43,.22,3.91,.803,"soot")
                m.box(x,-3.62,.185,.163,.178,3.374,"white")
                rod(m,(x,-3.62,3.529),(0,-3.62,5.066),.131,"limestone")
                rod(m,(x,-3.62,3.548),(x,.02,3.548),.113,"white")
            slab_y(m,[(-3.4,2.661),(3.4,2.661),(3.4,3.52),(0,5.067),(-3.4,3.52)],-3.7,-3.537,"sky")
            m.box(0,-3.641,2.57,6.934,.224,.18,"white")
            m.box(0,-1.716,-.388,6.89,3.89,.493,"flint")
            for x,z in ((-1.95,3.428),(-1.641,3.743)):
                rod(m,(x,-3.636+x*.037,z),(x,-3.811+x*.021,z),.516,"red",20)
            rod(m,(-1.807,-3.764,3.612),(-1.807,-3.875,3.612),.238,"iron",16)
            inscription(m,"THE ROYAL BRITISH LEGION",3.178,-3.719,3.494,"iron",x=.843,font="sans",cap=.201)
            inscription(m,"POPPY FACTORY",2.41,-3.719,3.062,"iron",x=.474,font="sans",cap=.263)
        street_face(m,outline,i,start)




def model(name, s):
    m = KitMesh()
    if name in _city_streets.BUILDERS:
        _city_streets.BUILDERS[name](m, s["outline"], street_face)
    elif name in photo_elevations.FRONTS:
        photo_elevations.build(m,name,s,street_face)
    elif name == "blewcoat":
        school(m,s["outline"])
    elif name == "barnabas-soho":
        charity_house(m,s["outline"])
    elif name == "london-rowing":
        boathouse(m,s["outline"])
    elif name == "poppy-factory":
        poppy_works(m,s["outline"])
    elif name == "ark-soane-academy":
        soane(m,s["outline"])
    elif name == "acton-mosque":
        oldham_terrace(m,s["outline"])
    elif name == "ismaili-centre":
        ismaili(m,s["outline"])
    elif name == "the-ark":
        ark(m,s["outline"])
    elif s["kind"] == "quadrant":
        quadrant(m,s)
    else:
        outline = s["outline"]
        prism(m, outline, -1.47, s["eaves"], s["wall"])
        roofs(m, name, s)
        for i, (a,b) in enumerate(zip(outline, outline[1:]+outline[:1])):
            w = math.dist(a,b)
            if w < 2.7:
                continue
            start = len(m.verts)
            if name == "st-pauls-studios" and not i:
                studios(m,w)
            elif name == "gloucester-road-station" and i==8:
                booking_hall(m,w)
            else:
                elevation(m, s, w, i)
            if not i and name != "st-pauls-studios":
                first = len(m.verts)
                entrance(m, name, s, w)
                street_fittings(m, name, s, w)
                if "detail" in s:
                    street_detail(m, s, w)
                exhibition_front(m, name, w, s["eaves"])
                if name == "the-cumberland-hotel":
                    # Leave the inset Marble Arch station entrance clear.
                    turn(m, first, 15.65, 0, 1, 0)
            turn(m, start, (a[0]+b[0])/2, (a[1]+b[1])/2, (b[0]-a[0])/w, (b[1]-a[1])/w)
    if "entranceRise" in s and name not in photo_elevations.RAISED_FRONTS:
        seat_entrance(m, {"ground": 0, "eaves": s["eaves"]}, s["entranceRise"])
    m.verts = [(x, y, z+s["ground"]) for x,y,z in m.verts]
    return m


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("District Stone", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for name, value in (PALETTE | {"pale-stone":"deddd6", "buff":"c4a376", "dome-green":"258861","rail-purple":"51348a"}).items():
        COLORS[name] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0,2,4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name, site in SURVEY.items():
        if not only or name in only:
            export(name, model(name, site), 36000, 0)
