"""Street-facing masonry in local wall coordinates. Heights in metres OD."""

from contextlib import contextmanager
import math

from city_landmarks import lathe, prism, slab_y, rod


@contextmanager
def wall(m, a, b):
    """Model along a surveyed edge, with negative Y towards the pavement."""
    start = len(m.verts)
    w = math.dist(a, b)
    c, s = (b[0] - a[0]) / w, (b[1] - a[1]) / w
    yield w
    m.verts[start:] = [
        ((a[0] + b[0]) / 2 + c * x - s * y, (a[1] + b[1]) / 2 + s * x + c * y, z)
        for x, y, z in m.verts[start:]
    ]


def edges(pts):
    return enumerate(zip(pts, pts[1:] + pts[:1]))


def opening(m, x, y, z, width, h, color="glass", arch=0, trim="flint", reveal=0.14):
    """Projected stone surround returning into the reveal, with a recessed glass face."""
    r = width / 2

    def course(d, depth):
        a = r - d
        top = z + h
        outline = [(x - a, z + d), (x + a, z + d)]
        if arch:
            outline += [
                (
                    x + a * math.cos(i * math.pi / arch),
                    top - r + a * math.sin(i * math.pi / arch),
                )
                for i in range(arch + 1)
            ]
        else:
            outline += [(x + a, top - d), (x - a, top - d)]
        return [(u, y - depth, v) for u, v in outline]

    rings = [course(0, -0.09), course(0, reveal), course(min(0.16, r * 0.19), 0.055)]
    n = len(rings[0])
    m.profile(rings, [trim] * (2 * n + 1) + [color])


def bars(m, x, y, z, w, h, color="white"):
    m.box(x, y - 0.085, z + 0.09, 0.074, 0.085, h - 0.18, color)
    m.box(x, y - 0.1, z + h * 0.59, w - 0.18, 0.081, 0.084, color)


def column(m, x, y, z, height, r):
    end = z + height
    levels = [
        (z, r * 1.35),
        (z + 0.39, r * 1.35),
        (z + 0.56, r),
        (end - 0.7, r * 0.81),
        (end - 0.41, r * 1.25),
        (end, r * 1.25),
    ]
    lathe(m, x, y, levels, "limestone", 10)


def cornice(m, width, z, y=0):
    m.box(0, y - 0.15, z - 0.55, width - 0.04, 0.74, 0.61, "limestone")
    m.box(0, y - 0.23, z - 0.84, width - 0.07, 0.67, 0.23, "flint")
    m.box(0, y - 0.27, z - 0.16, width - 0.02, 0.92, 0.24, "white")


def sash(m, x, y, z, w, h, detailed=True, color="glass"):
    if not detailed:
        m.box(x, y - 0.01, z, w, 0.15, h, color)
    else:
        opening(m, x, y, z, w, h, color)
        bars(m, x, y, z, w, h)
        m.box(x, y - 0.09, z - 0.14, w + 0.35, 0.49, 0.19, "limestone")


def gunnersbury(m, p):
    from district_landmarks import pediment

    pts = p["outline"]
    g, t = p["ground"], p["eaves"]
    for i, (a, b) in edges(pts):
        with wall(m, a, b) as w:
            long = i % 2 == 0
            cornice(m, w, t)
            m.box(0, -0.07, g - 0.58, w - 0.09, 0.34, 1.6, "limestone")
            m.box(0, -0.06, g + 5.92, w - 0.1, 0.32, 0.28, "white")
            n = 15 if long else 5
            for k in range(n):
                j = k - n // 2
                x = j * (w - 1.8) / n
                wing = long and abs(j) >= 5
                y = -1.38 if wing else 0
                if wing and abs(j) == 6:
                    span = 3 * (w - 1.8) / n
                    m.box(x, -0.59, g - 0.83, span, 1.58, t - g + 1.22, "cream")
                    m.box(x, -0.81, t - 0.37, span + 0.53, 1.99, 0.58, "white")
                    m.box(x, -0.8, g + 5.95, span + 0.12, 1.57, 0.31, "limestone")
                    m.rectangular(
                        x, -0.15, [(t + 0.18, span, 4), (t + 1.42, span - 3, 1)], "lead"
                    )
                if not j and long:
                    opening(m, 0, 0, g, 2.48, 4.62, "umber", 6)
                else:
                    sash(m, x, y, g + 1.24, 2.04, 3.84)
                sash(m, x, y, g + 6.59, 1.83, 2.75)
            if long:
                for k in range(3):
                    m.box(
                        0,
                        -1.86,
                        g - 0.33 + k * 0.23,
                        16.8 - k * 0.58,
                        4.5 - k * 0.37,
                        0.29,
                        "limestone",
                    )
                for x in (-6.6, -2.2, 2.2, 6.6):
                    column(m, x, -3.05, g + 0.32, 5.56, 0.4)
                m.box(0, -1.7, g + 5.78, 15.34, 4.04, 0.9, "cream")
                m.box(0, -1.78, g + 6.54, 15.64, 4.19, 0.27, "white")
                if i == 0:
                    pediment(m, 0, -3.54, g + 6.79, 15.37, 1.86)
                else:
                    m.box(0, -3.55, g + 7.7, 15.21, 0.18, 0.14, "white")
                    for j in range(-18, 19, 1):
                        m.box(j * 0.41, -3.55, g + 6.75, 0.15, 0.16, 1, "limestone")
    # Hip and chimneys use the long garden axis, not the grid axes.
    with wall(m, pts[2], pts[3]) as w:
        m.rectangular(
            0, 10, [(t - 0.27, w - 1, 18.5), (t + 2.85, w - 14, 3.65)], "slate"
        )
        for x in (-21, -10, 10, 21):
            for y in (6, 14):
                m.box(x, y, t - 0.41, 1.56, 1.08, 4.05, "cream")
                m.box(x, y, t + 3.43, 1.84, 1.36, 0.38, "limestone")
                for j in (-1, 0, 1):
                    lathe(
                        m,
                        x + j * 0.52,
                        y,
                        [(t + 3.76, 0.163), (t + 4.24, 0.15)],
                        "clay",
                        6,
                    )


def defence(m, p):
    g, t = p["ground"], p["eaves"]
    pts = p["outline"]
    for i, (a, b) in edges(pts):
        with wall(m, a, b) as w:
            cornice(m, w, t)
            for h in (g + 7.78, t - 6.6):
                m.box(0, -0.15, h, w - 0.09, 0.63, 0.38, "white")
            # The northern corner is off-centre. Project the paired wings from the
            # outside corners so both stop just short of the central pavilion.
            north = i in (3, 4)
            n = 8 if north else round((w - 6) / 4.13)
            for k in range(n):
                x = (k - (n - 1) / 2) * (w - 6) / n
                if north:
                    x = (1 if i == 3 else -1) * (4.18 + 3.69 * k - w / 2)
                    m.box(x, -0.16, g + 0.63, 2.31, 0.49, 0.26, "flint")
                    for u in (-0.42, 0.42):
                        m.box(x + u, -0.112, g + 1.27, 0.071, 0.124, 2.31, "silver")
                    m.box(x, -0.107, g + 1.16, 2.09, 0.41, 0.19, "cream")
                for j in range(7):
                    z = g + 1.25 + j * 3.95
                    m.box(
                        x,
                        -0.018,
                        z,
                        1.74,
                        0.18,
                        2.37,
                        "glass" if (k + j) % 5 else "blue",
                    )
                if north:
                    for j in range(7):
                        m.box(
                            x,
                            -0.116,
                            g + 2.54 + j * 3.95,
                            1.69,
                            0.09,
                            0.11,
                            "limestone",
                        )
                for h in (t - 5.87, t - 3.35):
                    m.box(x, -0.025, h, 1.91, 0.21, 1.98, "glass")
                if north:
                    m.box(x, -0.12, t - 3.7, 2.23, 0.43, 0.25, "cream")
                    m.box(x, -0.03, g + 1.09, 1.97, 0.15, 2.69, "soot")
                m.box(x - 1.48, -0.19, t - 6.31, 0.6, 0.67, 5.93, "limestone")
            for sign in (-1, 1):
                if (i == 3 and sign == 1) or (i == 4 and sign == -1):
                    continue
                x = sign * (w / 2 - 1.45)
                m.box(x, -0.41, g - 1.1, 2.82, 1.21, t - g + 1.75, "limestone")
                m.box(x, -0.51, t + 0.51, 3.1, 1.48, 0.49, "white")
                if north:
                    from district_landmarks import pediment

                    pediment(m, x, -0.87, t + 1, 3.36, 1.05)
                    for z in (g + 6.45, t - 7.43, t - 6.36):
                        m.box(x, -0.43, z, 3.13, 1.39, 0.36, "sand")
    # The ceremonial entrance looks north onto Horse Guards Avenue, across the two facets.
    with wall(m, pts[3], pts[0]) as w:
        m.box(0, -5, g - 1.27, 23, 9.8, t - g + 1.34, "limestone")
        m.box(0, -9.86, g + 0.19, 15.77, 0.46, 7.44, "glass")
        m.box(0, -10.74, g - 0.61, 23.36, 4.41, 1.24, "flint")
        m.box(0, -10.69, g + 7.36, 23.65, 4.35, 0.99, "cream")
        for x in (-4, 0, 4):
            opening(m, x, -10.09, g + 0.5, 3.32, 5.91, "bronze", 0, "flint", 0.29)
            for u in (-0.73, 0.73):
                m.box(x + u, -10.16, g + 1.02, 1.24, 0.09, 3.78, "navy")
            m.box(x, -10.21, g + 5.03, 3.11, 0.13, 1.03, "glass")
        for j in range(4):
            m.box(
                0,
                -13.0 - j * 0.28,
                g - 0.28 - j * 0.04,
                16.21 + j * 0.17,
                0.44,
                0.81 - j * 0.11,
                "limestone",
            )
        for x in (-6, -2, 2, 6):
            column(m, x, -11.56, g + 0.55, 6.98, 0.65)
        for x in (-9.45, 9.45):
            m.box(x, -10.7, g + 0.48, 3.46, 3.37, 8.69, "limestone")
            # Seated allegories, with angular drapery and two stepped stone plinths.
            side = 1 if x > 0 else -1
            m.box(x, -10.83, g + 9.1, 3.69, 3.47, 0.51, "cream")
            m.box(x, -10.6, g + 9.51, 3.12, 2.62, 0.45, "sand")
            m.rectangular(
                x,
                -10.97,
                [
                    (g + 9.89, 2.35, 2.46),
                    (g + 11.39, 2.01, 2.13),
                    (g + 11.64, 1.79, 1.77),
                ],
                "cream",
                0.33,
            )
            lathe(
                m,
                x,
                -10.55,
                [
                    (g + 11.34, 0.83),
                    (g + 12.07, 0.67),
                    (g + 13.21, 0.93),
                    (g + 13.46, 0.33),
                ],
                "limestone",
                8,
            )
            lathe(
                m,
                x,
                -10.61,
                [
                    (g + 13.26, 0.28),
                    (g + 13.68, 0.55),
                    (g + 14.05, 0.49),
                    (g + 14.34, 0.24),
                ],
                "cream",
                7,
            )
            for u in (-1, 1):
                rod(
                    m,
                    (x + u * 0.64, -10.59, g + 13.03),
                    (x + u * 1.01, -11.11, g + 12.07),
                    0.32,
                    "cream",
                    6,
                )
                rod(
                    m,
                    (x + u * 1.01, -11.11, g + 12.07),
                    (x + u * 0.52, -11.92, g + 11.43),
                    0.27,
                    "limestone",
                    6,
                )
                rod(
                    m,
                    (x + u * 0.52, -11.66, g + 11.37),
                    (x + u * 0.45 + side * 0.24, -12.17, g + 9.89),
                    0.49,
                    "limestone",
                    6,
                )
        for x in range(-8, 9, 4):
            for k in range(5):
                sash(m, x, -9.9, g + 8.95 + 3.4 * k, 1.72, 2.25)
            opening(m, x, -9.9, t - 5.89, 2.34, 4.59)
        m.box(0, -9.9, t - 0.24, 23.6, 0.99, 0.61, "white")
    for i, y in enumerate((-60, -19, 22, 57)):
        width = 57 + i * 5
        m.rectangular(
            0, y, [(t - 0.16, width, 14), (t + 2.67, width - 3, 11)], "copper"
        )
    for y in (-40, 1, 40):
        m.box(0, y, t - 0.12, 51, 20, 1.17, "lead")


def foreign(m, p):
    g, t = p["ground"], p["eaves"]
    for i, (a, b) in edges(p["outline"]):
        with wall(m, a, b) as w:
            if w < 7:
                continue
            cornice(m, w, t)
            front = i == 0
            n = 19 if front else max(1, round(w / 6.25))
            pitch = (w - 0.88) / n
            for h in (g + 1.55, g + 8.23, g + 15.72):
                m.box(0, -0.14, h, w - 0.08, 0.55, 0.54, "sand")
                m.box(0, -0.21, h + 0.44, w - 0.09, 0.77, 0.23, "white")
            if front:
                # Banded rustication behind the arches of the Whitehall ground floor.
                for u in range(14):
                    m.box(
                        0,
                        0.037,
                        g + 0.42 + u * 0.55,
                        w - 0.21,
                        0.131,
                        0.47,
                        "limestone",
                    )
            for k in range(n):
                x = (k - (n - 1) / 2) * pitch
                wing = front and (k < 3 or k >= n - 3 or abs(x) < pitch * 1.4)
                y = -0.96 if wing else 0
                if wing and k in (1, n - 2, n // 2):
                    m.box(x, -0.39, g - 1.22, pitch * 3, 1.14, t - g + 2.14, "cream")
                    for h in (g + 8.1, g + 15.64, t - 0.75, t + 0.62):
                        m.box(x, -0.73, h, 3 * pitch + 0.22, 1.1, 0.55, "limestone")
                    m.rectangular(
                        x,
                        4,
                        [(t + 0.76, 3 * pitch, 10.6), (t + 3.07, 2 * pitch, 4.1)],
                        "slate",
                    )
                for j, z in enumerate((g + 2.48, g + 9.41, g + 16.99)):
                    door = j == 0 and front and k in (1, n - 2, n // 2)
                    if door:
                        z = g - 0.1
                    if not front:
                        m.box(
                            x,
                            y - 0.04,
                            z,
                            2.49,
                            0.23,
                            4.87 if not door else 7.6,
                            "glass" if j < 2 else "lead",
                        )
                        if i in (1, 6) and j == 1:
                            m.box(x, y - 0.125, z + 4.73, 3.04, 0.44, 0.31, "limestone")
                    else:
                        h = 7.61 if door else 5.01
                        opening(
                            m,
                            x,
                            y,
                            z,
                            2.95,
                            h,
                            "umber" if door else "glass",
                            6,
                            "sand",
                            0.29,
                        )
                        bars(m, x, y, z, 2.9, h, "bronze")
                        m.box(x, y - 0.17, z + h - 0.22, 0.5, 0.59, 0.74, "white")
                        m.box(x, y - 0.16, z - 0.24, 3.12, 0.61, 0.35, "limestone")
                        for s in (-1, 1):
                            lathe(
                                m,
                                x + s * 1.79,
                                y - 0.29,
                                [(z - 0.19, 0.28), (z + h - 1.35, 0.26)],
                                "limestone",
                                6,
                            )
                if front:
                    if wing:
                        for u in range(12):
                            for side in (-1, 1):
                                m.box(
                                    x + side * 2.11,
                                    y - 0.147,
                                    g + 0.83 + u * 0.59,
                                    0.82,
                                    0.44,
                                    0.49,
                                    "limestone",
                                )
                    # Stone balcony with paired brackets, middle-storey balusters and keystones.
                    m.box(x, y - 0.36, g + 9.01, 3.56, 1.02, 0.39, "cream")
                    m.box(x, y - 0.83, g + 10.14, 3.53, 0.29, 0.19, "white")
                    for u in (-1, 1):
                        m.box(
                            x + u * 1.11,
                            y - 0.36,
                            g + 8.52,
                            0.29,
                            0.76,
                            0.58,
                            "limestone",
                        )
                    for u in range(-4, 5):
                        m.box(
                            x + u * 0.39,
                            y - 0.811,
                            g + 9.33,
                            0.16,
                            0.2,
                            0.87,
                            "limestone",
                        )
                    if not wing:
                        from district_landmarks import pediment

                        pediment(m, x, y - 0.26, g + 14.72, 3.41, 0.88)
                    if k in (1, n - 2, n // 2):
                        for u in (-1, 1):
                            m.box(
                                x + u * 0.61,
                                y - 0.074,
                                g + 0.3,
                                1.11,
                                0.112,
                                4.24,
                                "soot",
                            )
                            m.box(
                                x + u * 0.22,
                                y - 0.143,
                                g + 1.24,
                                0.12,
                                0.17,
                                0.72,
                                "bronze",
                            )
                    m.box(x, y - 0.05, t - 0.27, pitch - 0.04, 0.42, 1.36, "sand")
                    m.box(x, y - 0.09, t + 1.02, pitch - 0.02, 0.53, 0.23, "white")
                    for u in range(-2, 3):
                        m.box(
                            x + u * 0.84,
                            y - 0.259,
                            t + 0.04,
                            0.46,
                            0.074,
                            0.78,
                            "flint",
                        )
            if front:
                for x in (-w * 0.39, 0, w * 0.39):
                    rod(m, (x, 2, t - 0.1), (x, 2, t + 7.9), 0.086, "bronze")
    m.box(-3, 6, t - 0.17, 121, 44, 1.41, "lead")


def bank(m, survey):
    from _lettering import inscription
    from district_landmarks import pediment
    from city_landmarks import scaled

    ring, core = survey["outline"], survey["core"]
    t, roof = survey["wall_top"], survey["core_top"]
    base = min(survey["ground"]) - 0.6
    prism(m, ring, base, t - 0.62, "portland")
    prism(m, survey["cornice"], t - 0.93, t, "portland-shade")
    # Baker's upper storeys step in behind Soane's screen.
    prism(m, core, t - 0.36, roof - 4.5, "portland")
    prism(m, scaled(core, 1.012), roof - 5.17, roof - 4.41, "caen")
    prism(m, scaled(core, 0.972), roof - 4.63, roof - 3.9, "portland-shade")
    m.profile(
        [
            [(x, y, roof - 4.02) for x, y in scaled(core, 0.966)],
            [(x, y, roof) for x, y in scaled(core, 0.856)],
        ],
        "slate",
    )
    for i, (a, b) in edges(core):
        with wall(m, a, b) as w:
            n = round(w / 4.1)
            for j in range(n):
                x = (j + 0.5 - n / 2) * (w - 1) / n
                for level in range(4):
                    z = t + 1.17 + level * 4.7
                    sash(m, x, 0, z, 1.83, 2.86, i in (1, 2) and level < 3)
                if j % 2 and abs(x) < w / 2 - 9:
                    m.box(x, 1.84, roof - 4.34, 2.24, 4.4, 2.57, "limestone")
                    opening(m, x, -0.36, roof - 4.08, 1.52, 1.93)
            m.box(0, -0.09, t + 10.08, w - 0.17, 0.53, 0.38, "limestone")
    for i, (a, b) in edges(ring):
        if math.dist(a, b) < 14 or 18 <= i <= 22:
            continue
        with wall(m, a, b) as w:
            n = round(w / 6.13)
            m.box(0, -0.13, base + 0.06, w - 0.12, 0.59, 4.19, "granite")
            for j in range(n):
                x = (j + 0.5 - n / 2) * w / n
                opening(m, x, 0, t - 7.63, 2.66, 5.44, "sand", 6, "caen", 0.26)
                m.box(x - 2.06, -0.13, t - 7.79, 0.73, 0.59, 6.99, "portland-shade")
            m.box(0, -0.19, t - 1.72, w - 0.24, 0.67, 0.28, "caen")
    for a in ring[7:12]:
        column(m, *a, base + 0.03, t - base - 1.11, 0.58)
    with wall(m, ring[18], ring[23]) as w:
        m.box(0, 0.87, base + 0.16, w - 1.77, 2.33, t - base - 1.06, "portland")
        # Threadneedle Street. Slightly proud gatehouse, five recessed doors.
        m.box(0, -0.37, base + 0.11, 23.92, 2.18, t - base - 0.76, "portland")
        m.box(0, -0.68, t - 0.89, 25.14, 3.02, 1.14, "caen")
        for k in range(-2, 3):
            opening(
                m,
                k * 4.09,
                -1.46,
                14.17,
                3.05,
                6.65 if k == 0 else 5.13,
                "black",
                6,
                "granite",
                0.28,
            )
            for side in (-1, 1):
                m.box(k * 4.09 + side * 0.64, -1.53, 14.28, 1.18, 0.119, 3.28, "soot")
                for h in (14.67, 15.84, 16.97):
                    m.box(k * 4.09 + side * 0.64, -1.59, h, 0.88, 0.09, 0.41, "bronze")
            if k:
                opening(m, k * 4.09, -1.46, 20.22, 1.9, 1.72)
        for k in (-5, -3, -1, 1, 3, 5):
            column(m, k * 2.045, -1.81, 13.52, 9.36, 0.56)
        inscription(m, "BANK OF ENGLAND", 14.8, -2.2, t - 0.28, "bronze")
        for j in range(-18, 19):
            m.box(j * 0.641, -1.63, t + 0.12, 0.28, 0.42, 0.78, "portland")
        m.box(0, -1.67, t + 0.84, 23.87, 0.52, 0.25, "caen")
        for sign in (-1, 1):
            for k in range(8):
                x = sign * (14.84 + k * 4.86)
                opening(m, x, -0.295, t - 7.9, 2.62, 5.31, "sand", 6, "limestone", 0.28)
                m.box(x, -0.33, t - 2.49, 2.89, 0.56, 0.36, "caen")
                m.box(x, -0.388, t - 8.08, 3.31, 0.63, 0.36, "caen")
                m.box(x, -0.404, t - 2.86, 0.51, 0.67, 0.71, "caen")
                if k % 2 == 0:
                    column(m, x - sign * 2.13, -0.38, 13.73, 8.98, 0.48)
        # Central portico in front of the mansard, with a pediment and relief tympanum.
        m.box(0, 8.36, t - 0.29, 27, 8.4, 19.4, "cream")
        m.box(0, 3.44, t - 0.23, 28, 5.16, 1.64, "limestone")
        for k in range(-2, 3):
            opening(m, 4.1 * k, 4.16, t + 1.35, 2.72, 4.36, "glass", 6)
            opening(m, 4.1 * k, 4.16, t + 7.39, 2.51, 7.91, "glass", 6)
            bars(m, 4.1 * k, 4.16, t + 7.39, 2.51, 7.91, "bronze")
        for k in (-5, -3, -1, 1, 3, 5):
            column(m, k * 2.06, 2.09, t + 1.26, 16.47, 0.83)
        m.box(0, 4.66, t + 17.61, 26.99, 8.46, 1.83, "limestone")
        pediment(m, 0, 0.67, t + 19.34, 27.5, 4.47)
        lathe(m, 0, 6, [(t + 18, 0.26), (roof, 0.17)], "gold", 6)
        for j in range(-16, 17):
            m.box(j * 0.78, 0.37, t + 18.83, 0.36, 0.46, 0.49, "white")
        for sign in (-1, 1):
            rod(
                m,
                (0, 0.364, t + 23.78),
                (sign * 13.81, 0.364, t + 19.31),
                0.17,
                "white",
                6,
            )
            for j in range(4):
                x = sign * (2.29 + 1.73 * j)
                slab_y(
                    m,
                    [
                        (x - 0.83, t + 20.34),
                        (x + 0.83, t + 20.34),
                        (x - sign * 0.66, t + 21.91 - 0.38 * j),
                    ],
                    0.16,
                    0.67,
                    "limestone",
                )
        m.rectangular(
            0,
            0.35,
            [(t + 20.21, 0.31, 0.32), (t + 21.34, 2.16, 0.52), (t + 22.36, 2.11, 0.56)],
            "cream",
            0.12,
        )
        lathe(
            m,
            0,
            0.21,
            [(t + 22.22, 0.13), (t + 22.63, 0.48), (t + 22.91, 0.11)],
            "limestone",
            8,
        )


# Generic trade names, not real shops, at the curved street edges, keyed by elevation and bay.
QUADRANT_SIGNS = {
    "quadrant-air": {(0, 1): "SPORTSWEAR"},
    "quadrant-victory": {(0, 1): "PERFUMERS", (2, 3): "TAILORS"},
    "quadrant-north": {(5, 1): "FRAGRANCE"},
    "quadrant-piccadilly": {(3, 1): "SPORTS"},
    "quadrant-return": {(1, 1): "LEATHER GOODS", (1, 4): "TEA MERCHANTS"},
}


def quadrant(m, p, name):
    """Portland shop podium, repeated sash bays, eaves and slate dormers along the Quadrant."""
    from _lettering import inscription
    from district_landmarks import dome, pediment

    g, t, ring = p["ground"], p["eaves"], p["outline"]
    hotel = 290406000 in p["ways"]
    air = 290461919 in p["ways"]

    def course(z, scale):
        return [(x * scale, y * scale, z) for x, y in ring]

    m.profile([course(t - 0.33, 0.99), course(t + 4.28, 0.83)], "slate")
    for i, (a, b) in edges(ring):
        with wall(m, a, b) as w:
            if i >= p["front"] or w < 3.5:
                if w > 8:
                    n = round(w / 5)
                    for j in range(n):
                        x = (j + 0.5 - n / 2) * (w - 2) / n
                        for k in range(1, 5, 2):
                            sash(m, x, 0, g + 4.55 * k, 2.01, 2.74, False)
                continue
            cut = w - 0.48
            cornice(m, cut, t)
            for z in (g + 5.01, g + 8.36, t - 5.09):
                m.box(0, -0.18, z, cut, 0.59, 0.35, "cream")
                m.box(0, -0.23, z + 0.29, cut + 0.11, 0.72, 0.18, "white")
            n = max(1, round(w / 5.04))
            dx = (w - 0.18) / n
            for j in range(n):
                x = (j + 0.5 - n / 2) * dx
                c = ("navy", "jade", "wine", "black", "umber")[(i + j // 2) % 5]
                # Bronze frames, deep pilasters and changing window displays.
                m.box(
                    x,
                    -0.03,
                    g - 0.68,
                    dx - 0.29,
                    0.33,
                    5.52,
                    "glass" if (i + j) % 3 else "blue",
                )
                m.box(x, -0.11, g + 4.05, dx - 0.31, 0.54, 0.88, c)
                label = QUADRANT_SIGNS.get(name, {}).get((i, j))
                if label:
                    inscription(
                        m,
                        label,
                        min(dx - 1.47, len(label) * 0.49),
                        -0.401,
                        g + 4.49,
                        "white",
                        x + 0.21,
                        font="sans",
                        cap=0.30,   # one size along Regent Street, shrunk only where a bay is too narrow
                    )
                m.box(x, -0.18, g + 5.53, dx - 0.63, 0.42, 2.53, "glass")
                m.box(x, -0.199, g + 0.19, dx - 0.56, 0.17, 0.39, c)
                if j % 2 == 0:
                    m.box(x, -0.215, g + 0.48, dx * 0.36, 0.14, 1.15, "bronze")
                    m.box(x, -0.234, g + 1.55, dx * 0.41, 0.15, 0.14, "light")
                for k in range(3):
                    z = g + 9.48 + k * 4.39
                    sash(
                        m,
                        x,
                        0,
                        z,
                        2.14,
                        3.14 if k < 2 else 2.57,
                        color="glass" if j % 3 else "blue",
                    )
                pier = x - dx / 2 + 0.27
                m.box(pier, -0.18, g - 1.18, 0.66, 0.58, 9.45, "sand")
                for u in range(9):
                    m.box(
                        pier, -0.29, g + 0.12 + u * 0.9, 0.79, 0.53, 0.82, "limestone"
                    )
                for u in (-1, 1):
                    m.box(
                        x + u * dx * 0.232, -0.2, g - 0.06, 0.103, 0.14, 4.17, "bronze"
                    )
                m.box(x, -0.17, g + 3.19, dx - 0.61, 0.25, 0.115, "gold")
                m.box(x, -0.25, g + 6.58, dx - 1.08, 0.41, 0.096, "white")
                for u in (-1, 0, 1):
                    m.box(
                        x + u * dx * 0.21, -0.28, g + 5.45, 0.094, 0.28, 2.71, "white"
                    )
                if hotel or air:
                    m.box(pier, -0.11, g + 8.64, 0.61, 0.86, 13.82, "cream")
                    m.box(pier, -0.25, t - 2, 0.98, 0.91, 0.56, "white")
                if (
                    i == 0
                    and name in ("quadrant-south", "quadrant-return")
                    and j == n - 1
                ) or (hotel and i == 5):
                    continue
                # Dormers bridge the pitched roof, with alternate triangular caps.
                m.box(x, 1.31, t - 0.41, 2.61, 2.89, 3.33, "cream")
                opening(m, x, -0.135, t + 0.39, 1.65, 2.15, "glass", 0, "limestone")
                m.box(x, 1.11, t + 2.79, 2.93, 2.93, 0.32, "white")
                if (i + j) % 2 == 0 and dx > 3.9:
                    pediment(m, x, -0.18, t + 3.05, 2.8, 0.64)
            count = round(cut / 1.09)
            for k in range(count):
                m.box(
                    (k + 0.5 - count / 2) * cut / count,
                    -0.34,
                    t - 1.24,
                    0.41,
                    0.72,
                    0.56,
                    "white",
                )
    # A projecting, arched stone pavilion and a copper cap at Piccadilly Circus.
    if hotel:
        x, y = 32, 5
        lathe(m, x, y, [(t - 0.7, 5.5), (t + 4.35, 5.5), (t + 4.54, 5.86)], "cream", 16)
        dome(m, x, y, t + 4.48, 5.72, 4.6, "copper", 16)
        lathe(m, x, y, [(t + 8.96, 0.34), (t + 10.4, 0.12)], "gold", 8)
    if air:
        with wall(m, ring[1], ring[2]) as w:
            m.box(0, -0.35, g - 0.87, 14.79, 0.87, 22.81, "cream")
            opening(m, 0, -0.785, g - 0.83, 7.71, 9.07, "black", 8, "flint", 0.41)
            for u in (-1, 0, 1):
                opening(m, u * 3.41, -0.785, g + 9.07, 2.61, 8.76, "glass", 6)
            for u in (-5.98, -4.54, 4.54, 5.98):
                column(m, u, -1.03, g + 8.33, 13.11, 0.48)
            m.box(0, -0.53, t - 2.34, 15.06, 2.56, 1.16, "limestone")
            pediment(m, 0, -1.6, t - 1.25, 15.67, 2.48)


def victoria(m, p):
    """Victoria Place elevation, projecting train shed gables and glazed cab canopy."""
    from _lettering import inscription
    from district_landmarks import clock, pediment

    g, t = p["ground"], p["eaves"]
    for i, (a, b) in edges(p["outline"]):
        with wall(m, a, b) as w:
            cornice(m, w - 0.28, t)
            if i:
                n = round(w / 5.6)
                for j in range(n):
                    x = (j + 0.5 - n / 2) * (w - 1.2) / n
                    opening(m, x, 0, g + 2.4, 3.2, 6.47, "glass", 5, "sand")
                    m.box(x, -0.13, g + 2.7, 0.11, 0.14, 5.88, "cream")
                    m.box(x, -0.114, g + 6.98, 3.02, 0.13, 0.16, "cream")
                m.box(0, -0.1, g + 9.5, w - 0.53, 0.47, 0.39, "sand")
                continue
            m.box(0, -0.12, g - 0.96, w - 0.1, 0.42, t - g + 0.48, "limestone")
            m.box(0, -0.29, g + 6.47, w - 0.36, 0.56, 0.45, "cream")
            m.box(0, -0.33, g + 11.72, w - 0.29, 0.78, 0.55, "white")
            for j in range(-12, 13):
                x = j * 4.48
                if j in (-10, -5, 0, 5, 10):
                    m.box(x, -0.46, g - 0.87, 5.32, 1.44, t - g + 1.78, "cream")
                    opening(m, x, -1.18, g - 0.49, 3.19, 9.81, "blue", 9, "sand", 0.3)
                    for sign in (-1, 1):
                        column(m, x + sign * 2.19, -1.44, g + 0.29, 12.53, 0.39)
                    m.box(x, -0.97, t - 0.42, 6.49, 2.87, 1.16, "limestone")
                    pediment(m, x, -2.22, t + 0.68, 6.62, 1.93)
                    if j == 0:
                        clock(m, x, -1.33, g + 11.42, 1.65)
                    else:
                        opening(m, x, -1.19, g + 9.94, 1.84, 2.31, "glass", 6)
                    continue
                opening(m, x, -0.33, g - 0.87, 3.55, 6.89, "navy", 8)
                sash(m, x, -0.33, g + 7.46, 2.23, 3.79)
                m.box(x, -0.4, t - 1.28, 1.19, 0.36, 0.57, "glass")
            for j in range(-2, 3):
                x = j * 22.4
                slab_y(
                    m,
                    [
                        (x - 11.18, t - 0.21),
                        (x + 11.18, t - 0.21),
                        (x + 11.18, t + 0.31),
                        (x + 3.37, t + 3.91),
                        (x - 3.37, t + 3.91),
                        (x - 11.18, t + 0.31),
                    ],
                    3.5,
                    103.5,
                    "lead",
                )
                m.box(x, 54, t + 3.87, 6.81, 99.35, 0.41, "sky")
                for k in range(14):
                    y = 4.12 + k * 7.58
                    for sign in (-1, 1):
                        rod(
                            m,
                            (x + sign * 11.13, y, t + 0.33),
                            (x + sign * 3.31, y, t + 4.11),
                            0.16,
                            "silver",
                        )
            m.box(0, -3.2, g + 4.51, 87.36, 6.57, 0.27, "sky")
            m.box(0, -6.53, g + 4.13, 87.39, 0.37, 0.84, "iron")
            m.box(0, -6.59, g + 4.89, 87.48, 0.45, 0.15, "gold")
            for j in range(-9, 10):
                x = j * 4.72
                m.box(x, -3.18, g + 4.71, 0.17, 6.79, 0.17, "cream")
                m.box(x, -5.94, g + 4.06, 0.72, 0.47, 0.52, "light")
                if j % 2:
                    lathe(
                        m,
                        x,
                        -5.81,
                        [
                            (g - 0.93, 0.23),
                            (g + 0.6, 0.23),
                            (g + 0.74, 0.13),
                            (g + 3.73, 0.13),
                            (g + 4.49, 0.51),
                        ],
                        "iron",
                        8,
                    )
            m.box(0, -6.37, g + 4.96, 13.28, 0.77, 1.82, "navy")
            inscription(m, "VICTORIA", 9.89, -6.78, g + 5.85, "white", font="sans")


def nova(m, p):
    """Nova South, folded red crown and silver blades over the double-height lobby."""
    g, t = p["ground"], p["eaves"]
    ring = p["outline"]
    crown = (1.4, 7.1, 2.84, 5.9)
    m.profile(
        [
            [(x * 0.994, y * 0.994, t - 0.28) for x, y in ring],
            [(x * 0.98, y * 0.98, t + h) for (x, y), h in zip(ring, crown)],
        ],
        "red",
    )
    for i, (a, b) in edges(ring):
        with wall(m, a, b) as w:
            n = round(w / 2.15)
            pitch = (w - 0.62) / n
            for j in range(n):
                x = (j + 0.5 - n / 2) * pitch
                c = ("blue", "sky", "blue", "glass", "blue", "sky", "sky")[
                    (j + 3 * i) % 7
                ]
                m.box(
                    x, -0.02, g + 8.21, pitch - 0.065, 0.25, t - g - 8.46, c, sheen=True
                )
                m.box(x, -0.073, g - 0.84, pitch - 0.11, 0.24, 8.94, "navy", sheen=True)
                m.box(
                    x - pitch / 2,
                    -0.21,
                    g - 0.61,
                    0.154,
                    0.72,
                    t - g + 0.65,
                    "silver" if j % 3 else "limestone",
                )
                h = crown[i] + (crown[(i + 1) % 4] - crown[i]) * (j + 0.5) / n
                m.box(
                    x,
                    -0.046,
                    t - 0.14,
                    pitch - 0.12,
                    0.22,
                    h + 0.11,
                    "red" if j % 4 else "wine",
                )
            for k in range(16):
                m.box(0, -0.142, g + 8.13 + 4.06 * k, w - 0.26, 0.22, 0.23, "glass")
            for j in range(6):
                x = (j - 2.5) * (w - 1) / 6
                for sign in (-1, 1):
                    rod(
                        m,
                        (x + sign * (w - 2) / 12, -0.42, g - 0.68),
                        (x + sign * 0.09, -0.42, g + 8.23),
                        0.2,
                        "silver",
                    )
            m.box(0, -0.17, t - 0.61, w - 0.36, 0.68, 0.43, "white")
            m.box(
                w / 2 - 0.55,
                -0.32,
                g - 0.47,
                1.11,
                0.94,
                t - g + crown[(i + 1) % 4] + 0.39,
                "red",
            )
