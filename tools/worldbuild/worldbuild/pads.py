"""Terrain pads (M12): where a landmark's plinth stands on ground the DTM and the 2 m terrain grid do not hold level, the DTM is
levelled under it before anything samples it (elevation.level), so the terrain, trees, footpaths, railings and side streets agree.
A pad never reaches a ridden carriageway's burn or water (build_area's keep_out), so the routes' heights do not change.

- The Regent's Park terraces (tools/assets/regents_survey.json from _regents_survey.py: OSM footprints, ODbL; EA LiDAR, OGL v3). In
  front of each dressed front the DTM holds the basement area (Nash's sunken light well, 2-3 m deep) as a trench 4-6 m wide, which
  the 2 m grid rolls 1-3 m against the plinth. The game does not model the area, so the apron APRON_M out from the front is levelled
  to the pavement just past it: the highest DTM straight out over PAVEMENT_M (an area or a stair well can reach past APRON_M),
  smoothed along the front (a long front keeps the street's fall rather than standing on a platform), never above the survey's
  ground (the raised ground floor and its plinth always stand clear).
- The Serpentine Lido (tools/assets/hyde_west.py lido()): its gravel terrace is level on the plane slab(flat=True) fitted to the
  0.15 terrain, 0.3 m over it, and the DTM climbs 1-2.4 m over that plane at the cafe front and on the east terrace. The terrace is
  levelled to the plane, so the terrain meets the slab's edge and the cafe's doors.
- The sunken squares: Canary Wharf's (wharf_pads, the survey's floors) and every other one levels.py finds (levels.sunken_pads, the
  same rule as levels.json's sunken[]), each dropped to its floor inside its outline with a hard edge.
"""
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from . import elevation, levels

SURVEY = Path(__file__).resolve().parents[2] / "assets" / "regents_survey.json"
WHARF = Path(__file__).resolve().parents[2] / "assets" / "wharf_levels.json"
WHARF_SUNKEN = ("adams-plaza", "jubilee-place")   # the sunken plazas: the terrain drops to each one's floor
APRON_M = 7.0     # the area's trench reaches 4-6 m out in the DTM (Park Square East's 6-7 m): the apron is levelled to here
PAVEMENT_M = (7.0, 8.0, 9.0, 10.0)   # and the pavement read here (Cumberland's areas and stair wells reach 8-9 m in places)
INSIDE_M = 1.5    # and behind the front, the wall's base (the loggia, arcade and colonnade floors stand on it)
BLEND_M = 2.0
SMOOTH_M = 7.0    # the pavement's level along a front: a median, then a mean, over this

# hyde_west.py's lido frame (LIDO_P0, LIDO_U, LIDO_N: s along the lake front from the OSM north-west corner, t north) and the plane
# slab(flat=True) fitted under the gravel (z = a + b s + c t, the gravel 0.3 m over it), as built into serpentine-lido.glb on the 0.15
# terrain (its 1629 gravel-top vertices lie on it within 1e-5 m).
LIDO_P0 = (527118.6, 180010.3)
LIDO_U = (0.98864, -0.15027)
LIDO_N = (0.15027, 0.98864)
LIDO_PLANE = (15.68920, 0.00192611, -0.02743903)
# The gravel slab (s -12..56, t -12.5..7) and a 2 m grid cell round it, so the slab's own grade reads the plane; north to t -14.5
# only under the pavilion and the wings (the cafe front stands at t -10.9), not on the bank east of the cafe.
LIDO_SLAB = [(-14.0, -14.5), (52.0, -14.5), (52.0, -12.5), (58.0, -12.5), (58.0, 9.0), (-14.0, 9.0)]
LIDO_BLEND_M = 4.0


def runs(edges):
    """Consecutive front edges [(a, b)] joined into polylines."""
    out = []
    for a, b in edges:
        a, b = tuple(a), tuple(b)
        if out and out[-1][-1] == a:
            out[-1].append(b)
        else:
            out.append([a, b])
    return [LineString(r) for r in out]


def front_pad(footprint, front, ground, sample):
    """(region, level(e, n), blend_m, wide) for one block (elevation.level_array). footprint: its BNG outline; front: its dressed
    edges [(a, b)] in the counter-clockwise ring's order (outside on the right); ground: the survey's ground, m OD;
    sample(points) -> DTM heights."""
    lines, profiles = runs(front), []
    for line in lines:
        s = np.r_[np.arange(0, line.length, 1.0), line.length]
        at = lambda d: shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(d, 0, line.length)))
        t = at(s + .5) - at(s - .5)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        out = np.column_stack([t[:, 1], -t[:, 0]])
        h = np.column_stack([np.asarray(sample(at(s) + out * d), float) for d in PAVEMENT_M])
        h = np.where(np.isnan(h), -np.inf, h).max(axis=1)
        h = np.where(np.isinf(h), ground, h)                                                  # no LiDAR there: the ground
        profiles.append((line, s, np.minimum(elevation.smooth(h, 1.0, SMOOTH_M, closed=False), ground)))
    out_band = unary_union([line.buffer(-APRON_M, single_sided=True) for line in lines])   # right of the ring's order: outward
    strip = unary_union([line.buffer(INSIDE_M) for line in lines])
    region = out_band.difference(footprint).union(strip.intersection(footprint))   # never behind a shallow block or round a corner

    def level(e, n):   # the profile of the nearest front, straight across from it
        p = shapely.points(e, n)
        out, best = np.zeros(len(p)), np.full(len(p), np.inf)
        for line, s, h in profiles:
            d = shapely.distance(line, p)
            v = np.interp(shapely.line_locate_point(line, p), s, h)
            take = d < best
            out[take], best[take] = v[take], d[take]
        return out
    wide = unary_union([line.buffer(-(APRON_M + elevation.BLEND_MAX_M), single_sided=True) for line in lines]).difference(footprint)
    return region, level, BLEND_M, wide   # the blend widens only out in front, never round the ends or behind the block


def regents_pads(survey, sample, bbox):
    """A front pad for every terrace part with a dressed front whose apron meets bbox."""
    area, out = box(*bbox), []
    for t in survey["terraces"].values():
        o = t["origin"]
        for p in t["parts"]:
            fp = Polygon([(x + o[0], y + o[1]) for x, y in p["footprint"]])
            if p["front"] and fp.buffer(APRON_M).intersects(area):
                front = [((a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1])) for a, b in p["front"]]
                out.append(front_pad(fp, front, p["ground"], sample))
    return out


def lido_bng(s, t):
    return LIDO_P0[0] + s * LIDO_U[0] + t * LIDO_N[0], LIDO_P0[1] + s * LIDO_U[1] + t * LIDO_N[1]


def lido_pad():
    def level(e, n):
        s = (e - LIDO_P0[0]) * LIDO_U[0] + (n - LIDO_P0[1]) * LIDO_U[1]
        t = (e - LIDO_P0[0]) * LIDO_N[0] + (n - LIDO_P0[1]) * LIDO_N[1]
        return LIDO_PLANE[0] + LIDO_PLANE[1] * s + LIDO_PLANE[2] * t
    return Polygon([lido_bng(s, t) for s, t in LIDO_SLAB]), level, LIDO_BLEND_M


def wharf_pads():
    """Canary Wharf's sunken plazas (tools/assets/wharf_levels.json): the DTM levelled to each floor inside its outline, a hard edge
    (the Blender retaining walls hide the grid's step), so terrain, trees and footpaths agree with the plaza."""
    sites = json.loads(WHARF.read_text(encoding="utf-8"))["sites"]
    return [(Polygon(sites[k]["outline"]), (lambda f: lambda e, n: np.full(len(e), f))(sites[k]["floor"]), 0.0) for k in WHARF_SUNKEN]


def others(buildings, survey, own):
    """The buildings (BNG polygons) that are not a pad's own, as one geometry: less than half of one lies in a surveyed terrace
    part or in own (the lido's slab)."""
    mine = unary_union([Polygon([(x + t["origin"][0], y + t["origin"][1]) for x, y in p["footprint"]])
                        for t in survey["terraces"].values() for p in t["parts"]] + list(own))
    return unary_union([b for b in buildings if b.intersection(mine).area < 0.5 * b.area])


def area_pads(bbox, sample, buildings=(), osm=None, roads=()):
    """(every pad meeting the area's bbox, the buildings near them that are not a pad's own). sample: the area's raw DTM (read
    before any pad levels it); buildings: the area's OSM building outlines (BNG polygons); osm: the area's OSM, whose sunken
    squares (levels.sunken_pads, the Wharf heroes' own left out) are dropped to their floors; roads: the ridden centrelines
    [(e, n[, h])] (levels drops a sunken area near one)."""
    survey = json.loads(SURVEY.read_text(encoding="utf-8"))
    out, lido = regents_pads(survey, sample, bbox), lido_pad()
    out += [lido] if lido[0].intersects(box(*bbox)) else []
    wharf = [w for w in wharf_pads() if w[0].intersects(box(*bbox))]
    out += wharf
    generic = levels.sunken_pads(osm, sample, levels.wharf_outlines(), roads) if osm is not None else []
    out += generic
    reach = unary_union([r[0] for r in out]).buffer(elevation.BLEND_MAX_M + elevation.OTHERS_M) if out else Polygon()
    return out, others([b for b in buildings if b.intersects(reach)], survey, [lido[0]] + [w[0] for w in wharf + generic])
