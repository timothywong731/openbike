"""OSM layers read from a Geofabrik extract (.osm.pbf) with pyosmium (BSD-2-Clause), in the shape of an Overpass `out geom` reply,
so every pass reads them as it reads an Overpass cache. Used where Overpass is not: the nine-routes corridor of london_p1.

A selector is the Overpass subset the passes use: `node`, `way`, `relation` or `nwr`, then one or more `["key"]`, `["key"="value"]`
or `["key"~"regex"]` filters (a regex searches the value, as Overpass's does). An element is kept as Overpass keeps one in a box:
a node inside the region, a way with any point inside (its segments sampled every SAMPLE_M), a relation with any member inside.
Ways and relation members carry their whole geometry; elements are sorted nodes, ways, relations, by id."""
import re
from collections import defaultdict

import numpy as np

from .geo import wgs84_to_bng

_SEL = re.compile(r'^(node|way|relation|nwr)(\[.+\])$')   # the filters are checked by _COND (a regex value may hold brackets)
_COND = re.compile(r'\["([^"]+)"(?:([=~])"([^"]*)")?\]')
SAMPLE_M = 50.0   # a long segment is tested for the region every this far along it, not only at its ends
KINDS = {"node": "n", "way": "w", "relation": "r"}


def parse(selectors):
    """[(kinds, [(key, op, value)])] for Overpass selectors; op None (has key), "=" or "~" (a compiled regex)."""
    out = []
    for s in selectors:
        m = _SEL.match(s.strip())
        if not m:
            raise ValueError(f"unsupported Overpass selector {s!r}")
        conds = _COND.findall(m.group(2))
        if "".join(f'["{k}"' + (f'{op}"{v}"' if op else "") + "]" for k, op, v in conds) != m.group(2):
            raise ValueError(f"unsupported Overpass filter in {s!r}")
        kinds = {"n", "w", "r"} if m.group(1) == "nwr" else {m.group(1)[0]}
        out.append((kinds, [(k, op or None, re.compile(v) if op == "~" else v) for k, op, v in conds]))
    return out


def matches(kind, tags, parsed):
    def ok(key, op, value):
        if key not in tags:
            return False
        return op is None or (tags[key] == value if op == "=" else value.search(tags[key]) is not None)
    return any(kind in kinds and all(ok(*c) for c in conds) for kinds, conds in parsed)


class Region:
    """Where elements are kept: a BNG box (e0, n0, e1, n1), or a set of 500 m tiles [(cx, cz)] (BNG e // size, n // size)."""

    def __init__(self, bbox=None, tiles=None, size=500):
        self.bbox, self.size = bbox, size
        self.tiles = None if tiles is None else {tuple(t) for t in tiles}
        if self.tiles is not None:
            cx, cz = np.array(sorted(self.tiles)).T
            self.c0, self.z0 = cx.min(), cz.min()
            self.grid = np.zeros((cx.max() - self.c0 + 1, cz.max() - self.z0 + 1), bool)
            self.grid[cx - self.c0, cz - self.z0] = True
            bbox = (self.c0 * size, self.z0 * size, (cx.max() + 1) * size, (cz.max() + 1) * size)
        self.box = bbox

    def inside(self, e, n):
        e, n = np.asarray(e, float), np.asarray(n, float)
        if self.tiles is None:
            e0, n0, e1, n1 = self.bbox
            return (e >= e0) & (e <= e1) & (n >= n0) & (n <= n1)
        cx, cz = np.floor(e / self.size).astype(int) - self.c0, np.floor(n / self.size).astype(int) - self.z0
        ok = (cx >= 0) & (cx < self.grid.shape[0]) & (cz >= 0) & (cz < self.grid.shape[1])
        out = np.zeros(e.shape, bool)
        out[ok] = self.grid[cx[ok], cz[ok]]
        return out

    def lonlat_box(self, margin=0.01):
        from .geo import bng_to_wgs84
        e0, n0, e1, n1 = self.box
        lat, lon = bng_to_wgs84(np.array([e0, e0, e1, e1]), np.array([n0, n1, n0, n1]))
        return lon.min() - margin, lat.min() - margin, lon.max() + margin, lat.max() + margin


def _dense(lat, lon):
    """lat, lon with points added every SAMPLE_M (about) along long segments, for the region test."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    if len(lat) < 2:
        return lat, lon
    d = np.hypot(np.diff(lat) * 111_200, np.diff(lon) * 69_400)
    k = np.maximum(1, np.ceil(d / SAMPLE_M)).astype(int)
    if (k == 1).all():
        return lat, lon
    t = np.concatenate([np.arange(j) / j for j in k])
    i = np.repeat(np.arange(len(k)), k)
    return (np.append(lat[i] + (lat[i + 1] - lat[i]) * t, lat[-1]), np.append(lon[i] + (lon[i + 1] - lon[i]) * t, lon[-1]))


def _bounds(lat, lon):
    return {"minlat": float(min(lat)), "minlon": float(min(lon)), "maxlat": float(max(lat)), "maxlon": float(max(lon))}


def _geom(lat, lon):
    return [{"lat": a, "lon": o} for a, o in zip(lat, lon)]


def extract(pbf, selectors, region):
    """{"elements": [...]} as Overpass `out geom` returns them for selectors within region (a Region)."""
    import osmium
    parsed = parse(selectors)
    lo0, la0, lo1, la1 = region.lonlat_box()
    rels, member_ways, member_nodes = {}, set(), set()
    if any("r" in k for k, _ in parsed):
        for r in osmium.FileProcessor(str(pbf), osmium.osm.RELATION):
            tags = dict(r.tags)
            if matches("r", tags, parsed):
                members = [(m.type, m.ref, m.role) for m in r.members]
                rels[r.id] = (tags, members)
                member_ways.update(ref for t, ref, _ in members if t == "w")
                member_nodes.update(ref for t, ref, _ in members if t == "n")
    nodes, ways, geom, loc = [], [], {}, {}
    for o in osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY).with_locations():
        if o.is_node():
            if o.id in member_nodes:
                loc[o.id] = (round(o.location.lat, 7), round(o.location.lon, 7))
            if len(o.tags) and lo0 < o.location.lon < lo1 and la0 < o.location.lat < la1:
                tags = dict(o.tags)
                if matches("n", tags, parsed):
                    nodes.append((o.id, round(o.location.lat, 7), round(o.location.lon, 7), tags))
            continue
        mine = len(o.tags) and matches("w", dict(o.tags), parsed)
        if not mine and o.id not in member_ways:
            continue
        try:
            refs = [(n.ref, round(n.location.lat, 7), round(n.location.lon, 7)) for n in o.nodes]
        except osmium.InvalidLocationError:
            continue   # a way leaving the extract: Geofabrik's extracts keep whole ways, so none in practice
        if len(refs) < 2:
            continue
        ids, lat, lon = zip(*refs)
        if o.id in member_ways:
            geom[o.id] = (lat, lon)
        if mine and max(lon) > lo0 and min(lon) < lo1 and max(lat) > la0 and min(lat) < la1:
            ways.append((o.id, dict(o.tags), list(ids), lat, lon))

    def keep(parts):
        """[(lat, lon)] -> one bool per part: any sampled point inside the region (one projection for them all)."""
        dense = [_dense(la, lo) for la, lo in parts]
        if not dense:
            return []
        n = np.cumsum([0] + [len(a) for a, _ in dense])
        e, nn = wgs84_to_bng(np.concatenate([a for a, _ in dense]), np.concatenate([o for _, o in dense]))
        hit = region.inside(e, nn)
        return [bool(hit[a:b].any()) for a, b in zip(n, n[1:])]

    out = []
    for (i, la, lo, tags), ok in zip(nodes, keep([((la,), (lo,)) for _, la, lo, _ in nodes])):
        if ok:
            out.append({"type": "node", "id": i, "lat": la, "lon": lo, "tags": tags})
    for (i, tags, ids, lat, lon), ok in zip(ways, keep([(la, lo) for _, _, _, la, lo in ways])):
        if ok:
            out.append({"type": "way", "id": i, "bounds": _bounds(lat, lon), "nodes": ids, "geometry": _geom(lat, lon), "tags": tags})
    parts, owner = [], defaultdict(list)
    for i, (tags, members) in rels.items():
        for t, ref, _ in members:
            g = geom.get(ref) if t == "w" else ((loc[ref][0],), (loc[ref][1],)) if t == "n" and ref in loc else None
            if g:
                owner[i].append(len(parts))
                parts.append(g)
    hits = keep(parts)
    for i in sorted(rels):
        if not any(hits[k] for k in owner[i]):
            continue
        tags, members = rels[i]
        ms = []
        for t, ref, role in members:
            m = {"type": {"n": "node", "w": "way", "r": "relation"}[t], "ref": ref, "role": role}
            if t == "w" and ref in geom:
                m["geometry"] = _geom(*geom[ref])
            elif t == "n" and ref in loc:
                m["lat"], m["lon"] = loc[ref]
            ms.append(m)
        lat = [a for k in owner[i] for a in parts[k][0]]
        lon = [o for k in owner[i] for o in parts[k][1]]
        out.append({"type": "relation", "id": i, "bounds": _bounds(lat, lon), "members": ms, "tags": tags})
    order = {"node": 0, "way": 1, "relation": 2}
    out.sort(key=lambda el: (order[el["type"]], el["id"]))
    return {"elements": out}
