"""Thames carriageway crowns from EA 1 m DSM sections. Coordinates are BNG, heights OD.
Each profile runs along local +y (bearing clockwise from north). Ignore LiDAR returns on
vehicles, cables and towers. The same stations drive the western suspension bridge models.
"""
import math

import numpy as np

# origin E, N, bearing, (station in metres, height) knots
SPANS = {
    "hammersmith-bridge": (522974, 178095, 31.92, [(-116, 7), (-70, 7.9), (-10, 9), (0, 9), (60, 8), (116, 6.8)]),
    "albert-bridge": (527401, 177511, -18.6, [(-135, 6.2), (-100, 7.4), (-55, 9.5), (-26, 10.35),
                                             (5, 10.65), (36, 10.35), (67, 9.5), (103, 7.9), (128, 6.9)]),
    "tower-bridge": (533670.31, 180265.24, 20.7, [(-160, 10.05), (-100, 11.69), (-50, 12.95),
                                                  (0, 13.65), (50, 12.99), (110, 12.04), (165, 11.28)]),
    "westminster-bridge": (530464.65, 179663.1, 91.65, [(x, 10.57 - .000112 * x * x) for x in range(-150, 131, 10)]),
    "blackfriars-bridge": (531637, 180700, 0, [(-155, 9.1), (-50, 12), (-20, 12.65), (0, 12.8),
                                             (30, 12.5), (80, 11.3), (140, 9.4)]),
    "kew-bridge": (519002, 177845, -2.36, [(-90, 9.2), (-30, 10.8), (-10, 11.3), (0, 11.4), (20, 11.1), (120, 8.5)]),
    # median of the DSM across the deck (+-6 m) every 10 m along OSM's Chelsea Bridge centreline, from stations -111 to 109
    # (chelsea-bridge-knightsbridge crosses it; chelsea-bridge-palace and chelsea-bridge-westminster start at its feet)
    "chelsea-bridge": (528568.145, 177789.165, 171.59, list(zip(range(-111, 110, 10), [
        10.7, 10.93, 11.14, 11.36, 11.59, 11.82, 12, 12.13, 12.23, 12.28, 12.31, 12.31, 12.28, 12.3, 12.13, 11.98,
        11.79, 11.52, 11.31, 11.07, 10.85, 10.63, 10.39]))),
    # 1.6.2 south-bank-bank: Borough High Street's climb to London Bridge from Southwark Street (0) to Duke Street Hill (180), the DSM
    # across the road (+-4 m) every 10 m; under the railway bridge (80-130) the knots either side. It is ground, no bridge leg (GROUND):
    # the DTM, which drops under the approach viaduct, had raised it up to 2 m over the street. Before "london-bridge", which feathers
    # onto it.
    "borough-high-street": (532655.7, 180165.7, 35.27, [(0, 5.06), (10, 5.14), (20, 5.16), (30, 5.31), (40, 5.43), (50, 5.46),
                                                       (60, 5.74), (70, 5.93), (140, 8.29), (150, 8.59), (160, 8.98), (170, 9.38),
                                                       (180, 9.84)]),
    # 1.6.2 south-bank-bank: median of the DSM across the deck (+-6 m) every 10 m along OSM's London Bridge and King William Street
    # centreline, from the Duke Street Hill junction (-210) over Lower Thames Street to the north abutment (230), then the DTM up King
    # William Street to 330 (the deck's end otherwise ran on 1 m over the street). Without it the deck stood level at 13.2 m on its south
    # span, 1.9 m over the LiDAR.
    "london-bridge": (532806, 180521, 11.08, list(zip(range(-210, 331, 10), [
        10.04, 10.38, 10.69, 11.05, 11.43, 11.8, 12.2, 12.57, 12.95, 13.27, 13.59, 13.86, 14.13, 14.33, 14.54, 14.7, 14.85, 14.95,
        15.03, 15.08, 15.1, 15.12, 15.11, 15.07, 15.04, 15, 14.91, 14.8, 14.65, 14.45, 14.25, 14.02, 13.76, 13.48, 13.27, 13.1, 13,
        12.95, 12.95, 12.99, 13.01, 12.94, 12.79, 12.64, 12.44, 12.27, 12.28, 12.27, 12.34, 12.51, 12.84, 13.15, 13.47, 13.96, 14.24]))),
    "waterloo-bridge": (530837, 180428, 150.67, [(-300, 14.6), (-120, 14.9), (0, 14.8), (90, 14.4), (240, 10), (280, 8.7)]),
}
GROUND = {"borough-high-street"}   # SPANS on a ridden road with no bridge leg: fitted whatever the lap's decks


def fit_decks(pts, deck, heights):
    """Fit only crossings on this lap. Feather onto their approaches along the track (2 m samples)
    so a path under the same bridge, or a turn onto the embankment, keeps its own elevation.
    """
    for key, (e, n, bearing, knots) in SPANS.items():
        b = math.radians(bearing)
        dx, dy = pts[:, 0] - e, pts[:, 1] - n
        along = dx * math.sin(b) + dy * math.cos(b)
        across = dx * math.cos(b) - dy * math.sin(b)
        inside = (abs(across) < 12) & (along >= knots[0][0]) & (along <= knots[-1][0])
        indices = np.flatnonzero(inside)
        for run in np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1):
            if not len(run) or not (deck[run].any() or key in GROUND) or np.ptp(along[run]) < 100:
                continue
            a, z = run[0], run[-1]
            y, h = zip(*knots)
            heights[run] = np.interp(along[run], y, h)
            for i, j in [(a, max(0, a - 20)), (z, min(len(pts) - 1, z + 20))]:
                start, end = sorted((i, j))
                heights[start:end+1] = np.linspace(heights[start], heights[end], end - start + 1)
