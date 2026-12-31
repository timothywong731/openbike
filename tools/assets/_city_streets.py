"""Six City street elevations. Survey in street_landmarks.json, evidence in content/landmarks."""
import math

from _lettering import inscription
from city_landmarks import lathe, prism, rod, slab_y, solid
from district_landmarks import arch


def sash(m, x, z, w, h, stone, frame, cols, rows, y=0):
    m.box(x, y-.045, z-.14, w+.31, .19, h+.27, stone)
    m.box(x, y-.14, z, w, .087, h, "glass", sheen=True)
    for i in range(1, cols):
        m.box(x+w*(i/cols-.5), y-.187, z-.018, .045, .052, h+.036, frame)
    for i in range(1, rows):
        m.box(x, y-.191, z+h*i/rows, w+.02, .063, .049, frame)
    m.box(x, y-.12, z-.19, w+.46, .33, .14, stone)


def ring(m, x, y, z, radius, width, colour, full=False):
    # Sweep a rectangular archivolt, closing the last section for oculi.
    section = [(radius, -.08), (radius+width, -.08), (radius+width, .19), (radius, .19)]
    rings = [[(x+r*math.cos(i*math.pi/16), y+d, z+r*math.sin(i*math.pi/16))
              for r, d in section] for i in range(32 if full else 17)]
    if not full:
        m.profile(rings, colour)
        return
    faces = [(i+j, i+(j+1)%4, (i+4+(j+1)%4)%128, (i+4+j)%128)
             for i in range(0, 128, 4) for j in range(4)]
    m.add([pt for part in rings for pt in part], faces, colour)


def gatehouse(m, p, face):
    # Both timber oriels project past the jettied storeys. The gate is shut
    # in the Fleet Street photograph, set well behind the face of the jetty.
    prism(m, p, 2.74, 10.18, "white")
    start = len(m.verts)
    m.box(0, 3.45, -1, 5.53, 5.86, 3.9, "soot")
    m.box(-1.57, .37, -.35, 2.74, .39, 2.99, "black")
    m.box(-1.15, .145, .32, 1.19, .12, 1.59, "glass", sheen=True)
    for x in (-2.54, -2.03):
        m.box(x, .174, .01, .085, .135, 2.39, "umber")
    for x in (-3.15, -.26, 2.89):
        m.box(x, .27, -.55, .51, .75, 3.35, "sand")
        for i in range(10):
            m.box(x, -.05, .26*i, .56, .23, .24, "cream")
    arch(m, 1.31, .58, -.12, 2.48, 2.56, .39, "black")
    ring(m, 1.31, -.08, 1.27, 1.17, .31, "sand")
    for x in (.75, 1.87):
        m.box(x, .174, -.23, 1.076, .13, 2.18, "iron")
        for z in (.28, 1.12):
            m.box(x, .107, z, .82, .067, .67, "black")
    for z, w, d in ((2.65, 7.04, .95), (2.81, 7.15, 1.03), (5.92, 6.97, .81),
                    (8.96, 7.14, 1.24), (9.14, 7.27, 1.39)):
        m.box(0, -.12, z, w, d, .135, "iron")
    for x in (-3.21, 0, 3.21):
        m.box(x, -.15, 2.713, .28, .51, 6.32, "iron")
        for z in (3.47, 5.73, 6.18, 8.66):
            m.box(x, -.24, z, .339, .431, .145, "slate")
    for i in range(13):
        m.box((i-6)*.514, -.153, 2.9, .119, .301, .82, "iron")
    for x in (-1.66, 1.66):
        bay = [(x-1.43, -.08), (x-1.06, -.84), (x+1.06, -.84), (x+1.43, -.08),
               (x+1.43, .22), (x-1.43, .22)]
        prism(m, bay, 3.61, 8.97, "iron")
        for j in range(3):
            mark = len(m.verts)
            width = math.dist(bay[j], bay[j+1])
            panes = 4 if j == 1 else 2
            for z, h in ((3.78, 1.87), (7.0, 1.76)):
                m.box(0, -.034, z, width-.08, .113, h, "glass", sheen=True)
                for i in range(1, panes*3):
                    m.box(width*(i/(panes*3)-.5), -.09, z-.043,
                          .069 if i%3 == 0 else .022, .079, h+.086, "lead")
                for i in range(1, 8):
                    m.box(0, -.095, z+h*i/8, width-.056, .048,
                          .079 if i == 4 else .023, "silver")
            for z in (3.62, 5.71, 5.89, 6.84, 8.8):
                m.box(0, -.044, z, width+.026, .195, .083, "slate")
            if j == 1:
                for k in range(4):
                    u = (k-1.5)*.514
                    m.box(u, -.027, 6.09, .462, .143, .67, "slate")
                    for z in (6.26, 6.57):
                        solid(m, [[(u+dx, y, z+dz) for dx, dz in
                                   ((-r, 0), (0, r), (r, 0), (0, -r))]
                                  for y, r in ((-.073, .157), (-.205, .014))], "iron")
            face(m, bay, j, mark)
        slab_y(m, [(x-1.67, 10.12), (x+1.67, 10.12), (x, 11.84)], -.13, 5.59, "white")
        for side in (-1, 1):
            rod(m, (x+side*1.72, -.11, 10.09), (x+side*.012, -.11, 11.88), .058, "flint")
        sash(m, x, 9.27, 1.43, .75, "white", "lead", 4, 2)
    for x in (-2.44, -.84, .84, 2.44):
        for z in (4.92, 5.36):
            ring(m, x, -.991, z, .121, .029, "bronze", True)
    for x in (-1.64, 1.64):
        for j in range(3):
            m.box(x+(j-1)*.53, -.944, 3.741, .068, .093, 1.977, "iron")
        m.box(x, -.928, 4.701, 2.18, .118, .097, "iron")
    for i in range(33):
        m.box((i-16)*.217, -.742, 9.17, .055, .065, .773, "iron")
    m.box(0, -.74, 9.88, 7.11, .12, .075, "iron")
    rod(m, (0, -.146, 9.68), (0, -.146, 13.52), .039, "bronze", 8)
    face(m, [p[0], p[2]], 0, start)


def information(m, p, face):
    # The two street folds meet at the ridge. One falls to the lawn, the other
    # kicks up at the end. The independent glazing line is inside the canopy.
    def mix(a, b, t):
        return tuple(x+(y-x)*t for x, y in zip(a, b))

    prism(m, p, -.88, .101, "limestone")
    # A paved apron meets the pedestrian path under the entrance canopy.
    prism(m, [p[3], (11.24, -1.08), (3.19, 6.91), (-1.35, 10.82), (-2.19, 8.7),
              (5.13, -.69)], -.33, .128, "pale-stone")
    tip, lawn, back, east = [(*xy, z) for xy, z in zip(p, (5, .07, 3.86, 3.44))]
    fold = (*mix(p[3], p[0], .56), 2.93)
    crease = (*mix(p[1], p[2], .66), 2.08)
    centre = (*mix(p[0], p[2], .5), 4.33)
    border = [east, fold, tip, lawn, crease, back]
    roof = [(x, y, z+dz) for dz in (0, -.19) for x, y, z in border+[centre]]
    faces, colours = [], []
    for i, a in enumerate(border):
        j = (i+1) % len(border)
        b = border[j]
        faces.extend([(i, j, 6), (7+j, 7+i, 13), (i, 7+i, 7+j, j)])
        colours.extend(["silver", "gold" if i < 3 else "silver", "silver"])
        rod(m, a, b, .033, "lead")
        for j in range(1, 10):
            u = mix(a, centre, j/10)
            v = mix(b, centre, j/10)
            rod(m, u, v, .014, "lead")
            if j < 9:
                rod(m, mix(u, v, .51), mix(mix(a, centre, (j+.97)/10),
                    mix(b, centre, (j+.97)/10), .51), .013, "lead")

    m.add(roof, faces, colours)

    # The broad folded fascia changes depth at the high point.
    lip = []
    for pt in border[:4]:
        x, y, z = pt
        h = .84 if pt == tip else .42
        lip.append([(x+.035, y+.035, z-.067), (x+.035, y+.035, z-h),
                    mix((x, y, z-h), centre, .074)])
    solid(m, lip, "silver")

    # Each facet of the glass curtain follows the slope of the metal above.
    for i, a in enumerate(border):
        b = border[(i+1) % len(border)]
        u, v = mix(a, centre, .235), mix(b, centre, .235)
        material = "sky" if i < 3 else "silver"
        dx, dy = (v[0]-u[0]), (v[1]-u[1])
        scale = .12 / math.hypot(dx, dy)
        solid(m, [[(x, y, -.08-i*.002), (x, y, z-.114-i*.002), (x-dy*scale, y+dx*scale, z-.107-i*.002),
                (x-dy*scale, y+dx*scale, -.09-i*.002)] for x, y, z in (u, v)], material, i < 3)
        count = math.ceil(math.dist(u, v)/1.06)
        for j in range(count):
            x, y, z = mix(u, v, j/count)
            m.box(x, y, -.033, .091, .094, z-.04, "iron" if i < 3 else "lead")
        if i == 2:
            x, y, _ = mix(u, v, .154)
            start = len(m.verts)
            m.box(0, -.04, .08, 2.18, .22, 2.3, "blue", sheen=True)
            for xx in (-.155, .155):
                m.box(xx, -.187, .89, .043, .101, .604, "silver")
            for zz in (.18, 1.08, 2.17):
                m.box(0, -.154, zz, 2.13, .074, .052, "lead")
            for xx in (-1.06, 0, 1.06):
                m.box(xx, -.147, .027, .065, .091, 2.41, "black")
            m.box(0, -.15, 2.34, 2.23, .12, .12, "black")
            face(m, [(x+(u[0]-v[0])/2, y+(u[1]-v[1])/2),
                     (x+(v[0]-u[0])/2, y+(v[1]-u[1])/2)], 0, start)


def column(m, x, y, z, h, r, colour):
    lathe(m, x, y, [(z, r*1.33), (z+.23*r, r*1.33), (z+.45*r, r),
                    (z+h-.8*r, r*.85), (z+h-.32*r, r*1.2),
                    (z+h-.24*r, r*1.36), (z+h, r*1.36)], colour, 12)


def vintners(m, p, face):
    # East office range and blind west hall flank the recessed carriage arch.
    prism(m, [p[0], p[1], p[2], (2.01, 5.12), (1.13, -14.68), p[7], p[8]], -1.4, 12.72, "limestone")
    prism(m, [p[4], p[5], p[6], (-2.64, -14.13), p[3]], -1.43, 12.62, "limestone")
    prism(m, [(-4, 3.8), (4, 2.58), (1.34, -14.67), (-2.76, -14.19)], -1.46, 10.35, "flint")
    for index in (0, 4):
        start = len(m.verts)
        w = math.dist(p[index], p[index+1])
        solid(m, [[(x*w, y, z) for x, y in [(-s, d), (s, d), (s, 12), (-s, 12)]]
                  for s, d, z in ((.51, -.27, 12.49), (.34, 3, 16.28))], "slate")
        for x in (-w*.44, w*.44):
            m.box(x, -.049, -.28, .89, .45, 12.82, "limestone")
            for j in range(24):
                m.box(x, -.211, .52*j, .953, .192, .475, "pale-stone")
        for j in range(1, 11):
            m.box(0, -.083, .495*j, w-.24, .204, .035, "flint")
        for z, h, d in ((.14, .29, .36), (4.98, .23, .48), (5.31, .31, .58),
                        (5.76, .14, .53), (12.05, .16, .42), (12.38, .32, .67)):
            m.box(0, -.14, z, w+.043, d, h, "limestone")
        for j in range(26):
            m.box((j-12.5)*w/26, -.173, 12.21, .156, .435, .21, "cream")
        if index == 0:
            for x in (-3.03, -1.01, 1.01, 3.03):
                sash(m, x, 1.1, 1.02, 2.83, "limestone", "iron", 3, 6, -.12)
                sash(m, x, 6.54, 1.09, 4.21, "limestone", "lead", 3, 5)
            for x in (-2.02, 0, 2.02):
                column(m, x, -.52, 5.436, 6.74, .293, "cream")
        else:
            for x in (-2.49, 2.49):
                ring(m, x, -.098, 10.31, .63, .092, "cream", True)
                rod(m, (x, -.252, 3.62), (x, -.034, 3.62), .496, "limestone", 20)
                ring(m, x, -.23, 3.62, .407, .117, "sand", True)
                for j in range(10):
                    point = lambda k: (x+(k-5)*.229, -.149, 11.81-.57*math.sin(k*math.pi/10))
                    rod(m, point(j), point(j+1), .097, "flint", 6)
            for z in (3.32, 10.86):
                m.box(0, -.133, z-.57, 2.72, .38, 1.21, "cream")
                m.box(0, -.31, z-.457, 2.52, .102, .99, "limestone")
            m.box(.77, 3.67, 15, 1.25, 1.15, 3.73, "limestone")
            m.box(.77, 3.67, 18.67, 1.45, 1.38, .24, "cream")
        for x in (-1.7, 1.7):
            arch(m, x, .43, 12.22, 1.37, 2.01, .76, "limestone")
            for j in range(8):
                point = lambda k: (x*(1-k/4), -.344, 13.91-.91*math.sin(k*math.pi/8))
                if x > 0:
                    rod(m, point(j), point(j+1), .113, "flint", 8)
        m.box(0, .205, 12.41, 3.53, .78, .802, "cream")
        face(m, p, index, start)
    start = len(m.verts)
    # The west flank turns into the alley. Continue the visible bands.
    length = math.dist(p[5], p[6])
    for z, h, depth in ((.14, .29, .36), (4.98, .23, .48), (5.31, .31, .58),
                        (5.76, .14, .53), (12.05, .16, .42), (12.38, .32, .67)):
        m.box(.15, -.104, z+.012, length-.43, depth, h-.027, "limestone")
    for j in range(1, 11):
        m.box(0, -.036, .495*j+.004, length-.39, .145, .032, "flint")
    face(m, p, 5, start)
    start = len(m.verts)
    m.box(0, 2.26, -.49, 3.56, 8.26, .555, "flint")
    for x in (-1.652, 1.652):
        m.box(x, .28, -.26, .52, 3.54, 5.6, "limestone")
    arc = [(1.43*math.cos(i*math.pi/16), 3.04+1.43*math.sin(i*math.pi/16)) for i in range(17)]
    slab_y(m, arc+[(-1.8, 5.61), (1.8, 5.61)], -1.37, 1.5, "limestone")
    ring(m, 0, -1.424, 3.04, 1.42, .29, "cream")
    for i in range(-10, 11):
        x = i*.136
        m.box(x, .64, .024, .051, .061, 3.04+math.sqrt(1.43**2-x*x), "iron")
    for z in (.32, 2.81, 3.01):
        m.box(0, .634, z, 2.98, .092, .082, "black")
    for x in (-1.42, -.49, .49, 1.42):
        column(m, x, -.39, 5.55, 5.21, .198, "cream")
    m.box(0, -.16, 10.67, 3.85, 1.18, .58, "limestone")
    face(m, p, 2, start)


def fanlight(m, x, z, w, h, y=0):
    arch(m, x, y, z, w, h, .172, "glass")
    r = w/2
    spring = z+h-r
    ring(m, x, y-.229, spring, r-.034, .163, "cream")
    for j in range(-3, 4):
        u = j*r/4
        m.box(x+u, y-.191, z-.025, .061, .083, h-r+math.sqrt(r*r-u*u), "iron")
    for j in range(1, 7):
        m.box(x, y-.181, z+j*(h-r)/6, w-.091, .113, .063, "iron")
    for side in (-1, 1):
        m.box(x+side*r, y-.17, z-.037, .145, .21, h-r+.128, "limestone")


def princes(m, p, face):
    prism(m, p, -1.15, 26.1, "limestone")
    # Stair-stepped attic and service roof set behind the continuous cornice.
    for s, a, b in ((.82, 25.92, 32.8), (.55, 32.64, 34.81)):
        prism(m, [(x*s, y*s) for x, y in p], a, b, "pale-stone")
    for i in (0, 4):
        start = len(m.verts)
        w = math.dist(p[i], p[i+1])
        for j in range(1, 17):
            m.box(0, -.024, j*.535, w-.03, .132, .048, "flint")
        for z, h, d in ((.34, .42, .39), (8.67, .41, .46), (9.11, .19, .88),
                        (12.86, .22, .72), (22.57, .29, .96), (23.41, .27, 1.34),
                        (25.93, .23, .54)):
            m.box(0, -.211, z, w+.17, d, h, "cream")
        # The Poultry elevation has three round arches and two outer windows.
        for j in range(-2, 3):
            x = j*w*.184
            if abs(j) == 2:
                sash(m, x, 1.57, 1.72, 5.05, "limestone", "iron", 4, 9, -.102)
            else:
                fanlight(m, x, 1.39, 3.37, 6.32, -.115)
                if i == 0 and j == -1:
                    m.box(x, -.311, -.244, 3.02, .304, 5.45, "flint")
                    m.box(x, -.474, -.153, 2.45, .091, 4.86, "black")
                    m.box(x, -.391, 4.81, 3.38, .554, .27, "cream")
                    for k in range(3):
                        m.box(x, -.58-k*.246, -.51, 3.06, .245, .81-.137*k, "flint")
        count = 7
        spacing = w/(count+.55)
        for j in range(count):
            x = spacing*(j-count//2)
            for z, h in ((9.62, 2.57), (13.33, 2.63), (16.47, 2.74), (19.91, 1.99), (23.96, 1.66)):
                sash(m, x, z, 1.47, h, "limestone", "iron", 4, 6)
            m.box(x, -.129, 16.02, 1.91, .43, .177, "cream")
        for j in range(6):
            x = (j-2.5)*spacing
            column(m, x, -.63, 12.95, 9.73, .604, "cream")
            for k in range(-2, 3):
                rod(m, (x+.24*k, -1.24, 22.38), (x+.24*k, -.82, 22.38),
                    .109, "limestone", 8)
        for j in range(32):
            m.box((j-15.5)*w/32, -.168, 22.87, .31, .46, .362, "sand")
        face(m, p, i, start)
    # Gillick's pair on the splayed corner. Low relief at riding distance.
    start = len(m.verts)
    fanlight(m, 0, 1.87, 3.85, 6.39, -.129)
    for z in (.89, 8.78, 12.81, 22.72, 23.39, 25.91):
        m.box(0, -.125, z, 13.43, .61, .253, "limestone")
    for j in (-1, 0, 1):
        sash(m, j*4.08, 9.58, 1.49, 2.43, "limestone", "iron", 4, 5)
    for z in (13.46, 16.6, 19.89):
        sash(m, 0, z, 1.49, 1.72 if z > 19 else 2.43, "limestone", "iron", 4, 5)
    for side in (-1, 1):
        column(m, side*2.08, -.621, 12.85, 9.99, .59, "cream")
        for j in range(15):
            m.box(side*4.65, -.039, 13.13+.609*j, 3.74, .16, .033, "flint")
    # High group read in silhouette from Threadneedle Street. Keep the
    # five figures as reliefs against the attic, with the central figure tallest.
    m.box(0, -.228, 23.54, 6.54, .603, .378, "limestone")
    for j in range(-2, 3):
        x = j*1.17
        z = 25.19+(2-abs(j))*.472
        lathe(m, x, -.38, [(23.87, .552), (24.33, .435), (z-.47, .327),
                          (z-.32, .413), (z-.09, .133), (z+.13, .233),
                          (z+.31, .182), (z+.37, .073)], "flint", 9)
        for s in (-1, 1):
            rod(m, (x+s*.3, -.592, z-.31), (x+s*.59, -.746, z-.63+s*j*.123),
                .115, "limestone", 7)
            rod(m, (x+s*.17, -.712, 24.53), (x+s*.319, -.89, 23.95), .169, "limestone", 8)
    for sign in (-1, 1):
        x = sign*4.08
        m.box(x, -.151, 1.65, 2.06, .323, 4.62, "flint")
        m.box(x, -.308, 1.63, 1.79, .78, .31, "cream")
        lathe(m, x, -.417, [(1.88, .47), (2.19, .58), (3.83, .39),
                            (4.63, .582), (4.9, .37), (4.98, .17),
                            (5.21, .286), (5.46, .207), (5.52, .081)], "limestone", 10)
        for side in (-1, 1):
            elbow = (x+side*.57, -.663, 3.96)
            rod(m, (x+side*.41, -.51, 4.65), elbow, .174, "cream", 8)
            rod(m, elbow, (x+side*.09, -.945, 4.22+side*sign*.24), .141, "cream", 8)
        for j in range(-2, 3):
            rod(m, (x+.168*j, -.816, 2.07), (x+.135*j, -.71, 3.91), .074, "cream", 6)
    face(m, [p[1], p[4]], 0, start)


def walbrook(m, p, face):
    # The curved sunscreen continues in scallops along both streets. Make
    # each louvre a single wrap following the survey, including the returns.
    def inset(scale):
        return [(x*scale, y*scale) for x, y in p]

    prism(m, inset(.918), -1.8, 8.36, "glass", True)
    profile = [(8.12, 1), (26.8, 1), (31, .965), (35.2, .87), (39.42, .736)]
    solid(m, [[(x, y, z) for x, y in inset(scale)] for z, scale in profile], "navy", True)
    prism(m, inset(.682), 39.27, 40.17, "lead")
    for j in range(34):
        z = 8.13+.919*j
        for (low, a), (high, b) in zip(profile, profile[1:]):
            if z <= high:
                scale = a+(b-a)*(z-low)/(high-low)
                break
        # A thin continuous fin with an open centre, no internal roof plates.
        section = [(scale-.025, z-.083), (scale+.014, z-.077),
                   (scale+.014, z+.069), (scale-.025, z+.067)]
        verts = [(x*s, y*s, h) for x, y in p for s, h in section]
        faces = [(i+k, i+(k+1)%4, (i+4+(k+1)%4)%len(verts), (i+4+k)%len(verts))
                 for i in range(0, len(verts), 4) for k in range(4)]
        m.add(verts, [f[::-1] for f in faces], "silver" if j >= 19 else "lead")
    for j, (x, y) in enumerate(p):
        if j%2 == 0:
            rod(m, (x*.995, y*.995, 8.04), (x*.995, y*.995, 26.83), .093, "silver", 6)
        if j%3 == 0:
            rod(m, (x*.982, y*.982, -1.44), (x*.982, y*.982, 8.27), .319, "limestone", 12)
        rod(m, (x*.919, y*.919, -1.28), (x*.919, y*.919, 8.29), .102, "iron", 6)
    for j in (4, 12, 18, 80, 87):
        x, y = p[j]
        u, v = p[j+1]
        rod(m, (x*.978, y*.978, -.94), (u*.98, v*.98, 8.24), .24, "silver", 10)
    for z in (3.93, 7.62):
        prism(m, inset(.926), z, z+.25, "iron")


def counting(m, p, face):
    # The banking hall steps down behind the taller Cornhill range.
    prism(m, p, -1.23, 10.58, "limestone")
    prism(m, [p[0], p[1], p[2], p[3], (-6.86, -.66), (5.44, .25), p[-1]], 10.34, 19.91, "umber")
    prism(m, [(-7.24, 12.48), (3.61, 13.34), (4.74, .36), (-5.92, -.51)], 19.76, 22.38, "slate")
    start = len(m.verts)
    w = math.dist(p[0], p[1])
    m.box(0, -.034, -.55, w-.19, .207, 9.44, "limestone")
    for i in range(4):
        x = (i-1.5)*w/4
        if i < 3:
            fanlight(m, x, 1.64, 2.957, 6.25, -.113)
            m.box(x, -.289, 5.72, 2.93, .106, .157, "black")
            m.box(x, -.32, 7.64, .319, .398, .58, "cream")
            if i > 0:
                m.box(x, -.17, .18, 2.87, .31, 1.33, "jade")
                m.box(x, -.37, 1.57, 2.81, .623, .29, "iron")
                for j in range(13):
                    m.box(x+.191*(j-6), -.51, 1.77, .199, .362, .28+.08*(j%3), "leaf")
        else:
            rod(m, (x, -.356, 6.49), (x, -.041, 6.49), 1.231, "glass", 24)
            ring(m, x, -.367, 6.49, 1.206, .213, "cream", True)
            for j in range(2):
                a = j*math.pi/2
                rod(m, (x-1.24*math.cos(a), -.374, 6.49-1.24*math.sin(a)), (x+1.24*math.cos(a), -.374, 6.49+1.24*math.sin(a)),
                    .057, "iron")
            slab_y(m, [(x-1.53, 4.61), (x+1.53, 4.61), (x, 5.69)], -.73, .14, "cream")
            slab_y(m, [(x-1.14, 4.74), (x+1.14, 4.74), (x, 5.49)], -.77, -.667, "sand")
            inscription(m, "50", .664, -.788, 5.011, "cream", x=x, cap=.376)
            for side in (-1, 1):
                lathe(m, x+side*1.315, -.454, [(4.6, .123), (4.84, .191),
                      (5.02, .107), (5.16, .2), (5.32, .055)], "cream")
        if i in (0, 3):
            m.box(x, -.18, -.4, 2.38, .35, 4.65, "black")
            for side in (-1, 1):
                m.box(x+side*1.175, -.31, -.34, .286, .682, 4.72, "cream")
            m.box(x, -.38, 4.14, 2.79, .81, .512, "cream")
            for j in range(3):
                m.box(x, -.46-.278*j, -.53, 2.19, .277, .86-.13*j, "flint")
        for z, h in ((9.51, 3.43), (13.97, 2.51), (17.31, 1.87)):
            sash(m, x, z, 1.877, h, "cream", "white", 4, 6)
            m.box(x, -.143, z+h+.146, 2.29, .461, .139, "cream")
            m.box(x, -.161, z+h+.292, 2.43, .533, .066, "limestone")
        m.box(x, -.358, 13.49, 2.391, .925, .26, "flint")
        m.box(x, -.681, 14.43, 2.36, .292, .15, "cream")
        for j in range(7):
            lathe(m, x+(j-3)*.351, -.676, [(13.69, .113), (13.85, .084), (14.08, .131),
                  (14.23, .075), (14.48, .122)], "limestone", 8)
        for side in (-1, 1):
            m.box(x+side*.894, -.308, 13.211, .297, .628, .384, "limestone")
    for x in (-w/4, 0):
        column(m, x, -.327, 1.552, 4.956, .182, "flint")
    for z, h, depth in ((8.21, .62, .38), (8.83, .211, .63), (16.91, .171, .43),
                        (19.38, .23, .56), (19.73, .28, .962)):
        m.box(0, -.156, z, w-.048, depth, h, "cream")
    inscription(m, "THE COUNTING HOUSE", 10.69, -.363, 8.532, "bronze", cap=.472)
    # The hanging lantern sits to the right of the lettering over the pub door.
    rod(m, (5.12, -.04, 8.58), (5.12, -1.42, 8.58), .055, "iron", 8)
    rod(m, (5.12, -.163, 8.19), (5.12, -1.19, 8.59), .044, "iron", 6)
    lathe(m, 5.12, -1.31, [(7.11, .071), (7.26, .207), (7.95, .328),
                          (8.03, .37), (8.34, .119), (8.61, .055)], "iron", 6)
    lathe(m, 5.12, -1.31, [(7.31, .239), (7.91, .354)], "light", 6)
    for i in range(49):
        m.box((i-24)*.268, -.329, 19.54, .129, .431, .216, "limestone")
    face(m, p, 0, start)
    # Pale tiled return on St Michael's Alley.
    start = len(m.verts)
    for x in (-1, 1):
        for z in (3.45, 6.12, 8.7):
            sash(m, x, z, 1.53, 1.54, "white", "white", 2, 3)
    m.box(0, -.081, -.23, 3.76, .374, 3.34, "umber")
    m.box(0, -.28, 2.88, 4.51, .723, .46, "cream")
    face(m, p, 9, start)


BUILDERS = {
    "prince-henrys-room": gatehouse,
    "city-information-centre": information,
    "vintners-hall": vintners,
    "bank-one-princes-street": princes,
    "walbrook-building": walbrook,
    "counting-house-cornhill": counting,
}
