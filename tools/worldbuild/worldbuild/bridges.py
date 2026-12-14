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
    # (no ride crosses the bridge yet: chelsea-bridge-palace starts at its south foot)
    "chelsea-bridge": (528568.145, 177789.165, 171.59, list(zip(range(-111, 110, 10), [
        10.7, 10.93, 11.14, 11.36, 11.59, 11.82, 12, 12.13, 12.23, 12.28, 12.31, 12.31, 12.28, 12.3, 12.13, 11.98,
        11.79, 11.52, 11.31, 11.07, 10.85, 10.63, 10.39]))),
    "waterloo-bridge": (530837, 180428, 150.67, [(-300, 14.6), (-120, 14.9), (0, 14.8), (90, 14.4), (240, 10), (280, 8.7)]),
}


def fit_decks(pts, deck, heights):
    """Fit only crossings on this lap. Feather onto their approaches along the track (2 m samples)
    so a path under the same bridge, or a turn onto the embankment, keeps its own elevation.
    """
    for e, n, bearing, knots in SPANS.values():
        b = math.radians(bearing)
        dx, dy = pts[:, 0] - e, pts[:, 1] - n
        along = dx * math.sin(b) + dy * math.cos(b)
        across = dx * math.cos(b) - dy * math.sin(b)
        inside = (abs(across) < 12) & (along >= knots[0][0]) & (along <= knots[-1][0])
        indices = np.flatnonzero(inside)
        for run in np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1):
            if not deck[run].any() or np.ptp(along[run]) < 100:
                continue
            a, z = run[0], run[-1]
            y, h = zip(*knots)
            heights[run] = np.interp(along[run], y, h)
            for i, j in [(a, max(0, a - 20)), (z, min(len(pts) - 1, z + 20))]:
                start, end = sorted((i, j))
                heights[start:end+1] = np.linspace(heights[start], heights[end], end - start + 1)
