"""1-6 Royal Crescent, Holland Park, W11: the east quadrant of the crescent (Grade II*, Historic England list entry 1226300; OSM
osm-790669284, with its two round-ended corner houses osm-790669283 and osm-790669282).

The list entry matches 7-44's (1265914): 1846, three storeys, attic and basement, stucco, houses two windows wide, a rusticated ground
floor, fluted Doric porches with a triglyph frieze, railings over the porches along a stone-based balcony, round towers at the ends.
Built by _ealing_royal_crescent.crescent (its docstring has the photographs, the LiDAR reading and the model) with this quadrant's
site facts: the street at 7.4 m OD, the cornice's front edge at 21.7-22.0, the roof behind at 23.5-24.0, the drums at 26.2 (DSM).
"""
NAME = "royal-crescent-east"
INSCRIPTIONS = []   # the list entry cites no inscription

EAST = {
    "front": 12,          # the outline's first 12 points are the front (west end to east end)
    "street": 7.4,
    "roof": 23.8,
    "drum": 26.2,
    "depth": 8.5,         # the outline's rear is never nearer than 8.8
    "pavilions": [
        # osm-790669283, the west corner house at the gap between the quadrants: its side wall, then its bow
        {"foot": [(51.59, -21.53), (49.92, -31.21), (49.53, -33.5), (47.94, -33.43), (47.96, -36.39), (51.27, -36.4),
                  (51.11, -34.74), (56.47, -34.95), (56.44, -27.52), (56.44, -25.9), (55.56, -25.71), (56.13, -24.95),
                  (56.39, -24.11), (56.62, -23.07), (56.35, -22.06), (55.86, -21.15), (55.05, -20.48), (54.02, -20.25),
                  (52.97, -20.35), (52.1, -20.68)], "arc": (11, 19), "side": "before", "extra": [(56.47, -34.95), (56.44, -27.52)]},
        # osm-790669282, the east corner house toward Holland Park Avenue: its straight front, its bow, then its south wall
        {"foot": [(-39.18, 59.26), (-38.88, 47.57), (-38.96, 46.18), (-28.94, 48.44), (-30.87, 55.71), (-30.03, 56.29),
                  (-29.51, 57.06), (-29.47, 58.31), (-29.84, 59.62), (-30.86, 60.69), (-32.16, 60.91), (-33.48, 60.73),
                  (-34.29, 60.31), (-34.88, 59.47)], "arc": (4, 13), "side": "after", "extra": [(-39.18, 59.26)]},
    ],
}


def build(p):
    from _ealing_royal_crescent import crescent
    return crescent(p, EAST)
