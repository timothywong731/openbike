"""Playable London junctions in British National Grid metres. Keep the survey profiles intact."""

import math

import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import substring


def connect(roads, turns):
    by = {r["id"]: r for r in roads}
    moved = {}

    def extend(street, point, host=None, end=False):
        road = by[street]
        line = road["line"]
        moved[tuple(line[-1 if end else 0])] = point
        road["line"] = line + [point] if end else [point] + line
        if host:
            road["join_to" if end else "join_from"] = host

    def on(host, e, n):
        line = LineString(by[host]["line"])
        return line.interpolate(line.project(Point(e, n))).coords[0]

    # A rideable incline replaces the grade separation under the viaduct.
    extend("farringdon-street", on("holborn-viaduct", 531574, 181517), "holborn-viaduct")
    by["farringdon-street"]["ramp_m"] = 160
    extend("shaftesbury-avenue-b", on("new-oxford-street", 530066, 181440), "new-oxford-street", end=True)
    extend("lombard-street", by["mansion-house-street"]["line"][-1])

    bridge = by["chelsea-bridge-road"]
    bridge["line"] = bridge["line"][:-2]
    north = bridge["line"][-1]
    extend("chelsea-bridge", north)
    extend("grosvenor-road", north)

    trail = by["the-tamsin-trail"]
    line = LineString(trail["line"])
    gate = (521240, 174225)
    trail["line"] = (list(substring(line, 0, line.project(Point(521095, 174151))).coords)
                     + [(521155, 174188), (521198, 174208), gate, (521247, 174182), (521252, 174132)]
                     + list(substring(line, line.project(Point(521270, 174078)), line.length).coords))
    extend("priory-lane", gate, "the-tamsin-trail")
    by["priory-lane"]["ramp_m"] = 85
    _trafalgar(by)
    # Keep the former termini available for saved out-and-back rides.
    turns[:] = [moved.get(tuple(p), p) for p in turns]


def _trafalgar(by):
    # Keep the three approaches at the square. Bring the Strand down to their circle.
    west, north, south = np.array([by["charing-cross"]["line"][0], by["charing-cross"]["line"][-1],
                                  (530057.5, 180363.5)])
    offsets = np.array([north - west, south - west])
    centre = west + np.linalg.solve(2 * offsets, np.sum(offsets**2, axis=1))
    radius = math.dist(centre, west)
    strand = by["strand"]
    direction = strand["line"][0] - centre
    east = centre + direction * radius / np.linalg.norm(direction)

    def clockwise(a, b):
        start = math.atan2(*(a - centre)[::-1])
        sweep = (start - math.atan2(*(b - centre)[::-1])) % math.tau
        angles = np.linspace(start, start - sweep, math.ceil(radius * sweep) + 1)
        return [tuple(centre + radius * np.array([math.cos(t), math.sin(t)])) for t in angles]

    by["charing-cross"].update(line=clockwise(west, north), ease_points=1)
    by["trafalgar-square"].update(line=clockwise(north, east), ease_points=1)
    by["trafalgar-south"].update(line=clockwise(south, west), ease_points=1)
    whitehall = by["whitehall"]
    approach = [p for p in whitehall["line"] if p[1] < south[1] - 6]
    whitehall.update(line=approach + clockwise(east, south)[::-1], ease_points=1, ramp_m=48)
    strand["line"] = [tuple(east)] + strand["line"]
