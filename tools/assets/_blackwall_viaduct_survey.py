"""Survey the London and Blackwall railway viaducts beside Royal Mint Street and Cable Street into palace_limehouse_survey.json.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_blackwall_viaduct_survey.py <osm.json>

<osm.json> is a list of OSM ways {id, tags, pts: [[e, n], ...] in BNG} with every railway and highway way that has a node in
E 533750-535150, N 180750-181080, read from the Geofabrik greater-london pbf with pyosmium (KeyFilter "highway", "railway";
pyproj EPSG:4326 -> 27700). Merges one entry per model into tools/assets/palace_limehouse_survey.json (keys sorted, indent 1), with
the keys _landmark_survey writes (ways, site, bearing, ground, ground_min, eaves, top, levels, outline, grade, nhle, wall) plus:
  rails     each OSM rail way on the viaduct: {id, railway, pts: [[x, y, deck m OD], ...]} every 5 m in the survey frame
  sections  cross-sections every 5 m along the spine, west to east: [xs, ys, xk, yk, xn, yn, gS, gN, zB, zP, zD, zT, zR] with s the
            south (route-side) edge, k the line between the DLR's concrete viaduct (south) and the 1840 brick viaduct (north), n the
            north edge, gS/gN the DTM at s and n, zB the brick viaduct's rail level, zP its parapet top, zD the DLR deck, zT the
            top of the DLR's south noise screen, zR the DLR deck along its south edge: the Bank branch's deck where it climbs from
            its tunnel beside Royal Mint Street (RAMP), else zD (zD, zT, zR null where no DLR track crosses the section)
  spans     the streets that pass under: {name, highway, ways, soffit (m OD), from, to} (section indices; the segments between
            from and to are open)

How it is measured (nothing invented):
- Plan from OSM: the spine is the London, Tilbury and Southend up line (ways in SPINE), smoothed over +-15 m. At each station a
  cross-section square to it is cut 45 m either way and the deck is the run of 1 m DSM cells standing over 3 m above the DTM
  (EA LiDAR composite DSM/DTM, OGL v3) that contains the rails, capped 3.5 m beyond the outermost OSM rail crossing the section
  (so a building that abuts the viaduct does not widen it) and at least 1 m beyond it. The half widths either side of the rails
  (s and n) are a 5-station running median of that run. The edge nearest the route is held 2.6 m from every graph.json edge's
  centreline (the 1.9 m lane rule plus margin; Royal Mint Street's north kerb).
- k, the joint between the DLR's 1987 concrete viaduct (Survey of London: "a separate concrete viaduct on tall white columns on
  the north side of Cable Street and Royal Mint Street") and the brick viaduct: midway between the northmost DLR (light_rail) track
  and the nearest LTS (rail) track north of it.
- Heights from the DSM: zB the median over the brick part of the section, zD the median over the DLR part, zR where the Bank branch
  (RAMP) crosses the section the median of the 3 x 3 cells about the crossing (its eastbound track: the westbound one's
  single-track beam is narrower than the 1 m cells, which read the ground beside it, as do the DLR's south tracks along Cable
  Street), zT the highest cell within 1.5 m of the south edge (the noise screen), zP the highest cell within
  1.5 m of the north edge (parapet), each clamped to 1.0-1.6 m (screen 1.0-2.0 m) above its deck: the 1 m cells at an edge
  mostly miss a 0.3 m wall and read the ground beside it, so the floor is the walk's 1 m parapet and screen (walk-notes.md,
  "Viaduct"; a DSM cell reads 20.7 m over a 19.6 m deck at E 534336); then a 5-station running median. A rail's deck height is the median of the 3 x 3
  DSM cells about each point. The DSM does not see a soffit: the clearance under each street is its OSM maxheight + 0.3 m (signs
  understate it), or 5.0 m where untagged, over the lowest DTM on the street within 15 m of the spine.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union

from _city_survey import Frame, Lidar, grid
from _landmark_survey import AREA, HERE, nearest_on_route

ROUTE = "palace-limehouse"
SPINE = [485031957, 162274907, 140372163, 140372167, 4241008]     # the LTS up line, Mansell Street to Shadwell (OSM, ODbL)
MODELS = {"blackwall-viaduct-royal-mint": (533830.0, 534215.0),     # BNG eastings: Mansell Street bridge to east of Leman Street
          "blackwall-viaduct-cable-street": (534215.0, 534700.0)}   # to past the Cannon Street Road bridge (route along ~6420-6900)
STEP, DECK, OVERHANG, CLEAR = 5.0, 3.0, 3.5, 2.6
RAMP = 10331564                                         # the DLR Bank branch's eastbound track up from its tunnel portal (OSM)
WIDTH = {"trunk": 14, "primary": 14, "secondary": 12, "tertiary": 12, "unclassified": 9.1, "residential": 9.1, "service": 6,
         "footway": 4, "cycleway": 4, "path": 4}   # the opening for each street (9.1 m: one of the 1840 viaduct's 30 ft arches)


def run_median(a, k=5):
    a = np.asarray(a, float)
    h = k // 2
    return np.array([np.nanmedian(a[max(0, i - h):i + h + 1]) for i in range(len(a))])


def run_mean(a, k=5):
    h = k // 2
    return np.array([np.mean(a[max(0, i - h):i + h + 1]) for i in range(len(a))])


def spine_line(ways):
    pts = []
    for i in SPINE:
        p = ways[i]["pts"]
        pts += p if p[0][0] < p[-1][0] else p[::-1]
    raw = LineString(pts)
    raw = LineString([raw.interpolate(raw.project(Point(533760, 180860))).coords[0]] + [p for p in pts if p[0] > 533760])
    dense = np.array([raw.interpolate(d).coords[0] for d in np.arange(0, raw.length, 1.0)])
    k = 15
    smooth = np.array([dense[max(0, i - k):i + k + 1].mean(axis=0) for i in range(len(dense))])
    return LineString(smooth)


def chainage_at(spine, e):
    hit = spine.intersection(LineString([(e, 180000), (e, 182000)]))
    return spine.project(hit if hit.geom_type == "Point" else list(hit.geoms)[0])


def streets(ways, spine):
    """{name: (highway, [way ids], merged line, maxheight)} for the streets that cross the spine at over 35 degrees and run on
    10 m or more either side of it (they pass under the viaduct)."""
    groups = {}
    for w in ways.values():
        t = w["tags"]
        hw = t.get("highway")
        if hw not in WIDTH or t.get("tunnel") or len(w["pts"]) < 2:
            continue
        if hw in ("footway", "cycleway", "path") and not (t.get("name") or t.get("covered") == "yes"):
            continue
        groups.setdefault(t.get("name") or str(w["id"]), []).append(w)
    out = {}
    for name, ws in groups.items():
        line = linemerge([LineString(w["pts"]) for w in ws])
        lines = list(getattr(line, "geoms", [line]))
        crossing = [ln for ln in lines if ln.intersects(spine)]
        if not crossing:
            continue
        ln = max(crossing, key=lambda g: g.length)
        x = ln.intersection(spine)
        x = x if x.geom_type == "Point" else list(x.geoms)[0]
        c = spine.project(x)
        t = np.subtract(spine.interpolate(c + 1).coords[0], spine.interpolate(c - 1).coords[0])
        u = np.subtract(ln.interpolate(ln.project(x) + 1).coords[0], ln.interpolate(ln.project(x) - 1).coords[0])
        angle = math.degrees(math.acos(min(1, abs(np.dot(t, u)) / np.linalg.norm(t) / np.linalg.norm(u))))
        side = [t[0] * (p[1] - x.y) - t[1] * (p[0] - x.x) for p in ln.coords]
        if angle < 35 or max(side) < 10 * np.linalg.norm(t) or min(side) > -10 * np.linalg.norm(t):
            continue
        ranks = list(WIDTH)
        hw = min((w["tags"]["highway"] for w in ws), key=ranks.index)
        mh = next((w["tags"]["maxheight"] for w in ws if w["tags"].get("maxheight", "").replace(".", "").isdigit()), None)
        near = sorted(w["id"] for w in ws if LineString(w["pts"]).distance(x) < 25)   # the ways at the crossing
        out[name] = (hw, near, ln, float(mh) if mh else None)
    return out


def measure(spine, c, lid, rails):
    p = np.array(spine.interpolate(c).coords[0])
    t = np.subtract(spine.interpolate(c + 1).coords[0], spine.interpolate(c - 1).coords[0])
    t /= np.linalg.norm(t)
    nrm = np.array([t[1], -t[0]])                       # right of eastward: south, toward the route
    offs = np.arange(-45, 45.01, .5)
    P = p + offs[:, None] * nrm
    dsm, dtm = lid.at("dsm", P), lid.at("dtm", P)
    # deck: over 3 m above the DTM and under 3.5 m above the rails' level at the spine (a building that abuts it stops the run)
    deck = ((dsm - dtm) > DECK) & (dsm < np.nanmedian(dsm[abs(offs) <= 3]) + 3.5)
    cut = LineString([P[0], P[-1]])
    hits = []
    ramp = np.nan
    for kind, ln, i in rails:
        x = cut.intersection(ln)
        for g in getattr(x, "geoms", [x]):
            if g.geom_type == "Point":
                hits.append((float(np.dot(np.subtract(g.coords[0], p), nrm)), kind))
                if i == RAMP:
                    ramp = float(np.nanmedian(lid.at("dsm", [(g.x + a, g.y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)])))
    i0 = int(np.argmin(abs(offs)))

    def reach(step):
        i, last, gap = i0, i0, 0
        while 0 <= i + step < len(offs):
            i += step
            if deck[i]:
                last, gap = i, 0
            else:
                gap += 1
                if gap > 3:
                    break
        return offs[last]
    s_run, n_run = reach(1), reach(-1)
    on = [(o, k) for o, k in hits if n_run - 2 <= o <= s_run + 2]
    lo, hi = min(o for o, _ in on), max(o for o, _ in on)
    s = float(np.clip(s_run + .25, hi + 1, hi + OVERHANG))
    n = float(np.clip(n_run - .25, lo - OVERHANG, lo - 1))
    dl = [o for o, k in on if k == "light_rail"]
    k = s
    if dl:
        north = [o for o, kk in on if kk == "rail" and o < min(dl)]
        k = (min(dl) + max(north)) / 2 if north else min(dl) - 2.0
    return dict(p=p, nrm=nrm, offs=offs, dsm=dsm, dtm=dtm, s=s, n=n, k=k, dlr=bool(dl), ramp=ramp)


def band(m, lo, hi, fn):
    sel = (m["offs"] >= lo) & (m["offs"] <= hi)
    v = m["dsm"][sel]
    return float(fn(v)) if sel.any() and np.isfinite(v).any() else float("nan")


def survey(name, e0, e1, ways, spine, lid, roads, rails, streets_):
    c0, c1 = sorted((chainage_at(spine, e0), chainage_at(spine, e1)))
    # the streets' openings along the spine and the stations at their edges
    opens = []
    for sname, (hw, ids, ln, mh) in streets_.items():
        hole = ln.buffer(WIDTH[hw] / 2, cap_style=2)
        x = spine.intersection(hole)
        parts = [g for g in getattr(x, "geoms", [x]) if g.length > 0]
        if not parts:
            continue
        a = min(spine.project(Point(q)) for g in parts for q in g.coords)
        b = max(spine.project(Point(q)) for g in parts for q in g.coords)
        if b < c0 or a > c1:
            continue
        near = [ln.interpolate(d) for d in np.arange(0, ln.length, 1.0) if spine.distance(ln.interpolate(d)) < 15]
        floor = float(np.nanmin(lid.at("dtm", [q.coords[0] for q in near])))
        opens.append(dict(name=sname, highway=hw, ways=ids, soffit=round(floor + (mh + .3 if mh else 5.0), 2), a=a, b=b))
    edges = [o[k] for o in opens for k in "ab" if c0 < o[k] < c1]
    grid_cs = [c for c in np.r_[np.arange(c0, c1, STEP), c1] if c in (c0, c1) or all(abs(c - e) > 1.5 for e in edges)]
    cs = sorted(set(np.round(np.r_[grid_cs, edges], 2)))    # a 5 m station within 1.5 m of a street's edge gives way to it
    ms = [measure(spine, c, lid, rails) for c in cs]
    # a running median, then a 5-station mean: the edges bend smoothly (flat arch panels stand clear of a polyline's kinks)
    s, n, k = (run_mean(run_median([m[key] for m in ms])) for key in "snk")
    k = np.minimum(k, s)
    dlr = np.array([m["dlr"] for m in ms])
    for i, m in enumerate(ms):                          # hold the route-side edge off the graph's lanes
        while min(r.distance(Point(m["p"] + s[i] * m["nrm"])) for r in roads) < CLEAR and s[i] > n[i] + 2:
            s[i] -= .1
        k[i] = min(k[i], s[i])
    zB = run_median([band(m, n[i] + 1, k[i] - .5, np.nanmedian) for i, m in enumerate(ms)])
    zP = run_median([np.clip(band(m, n[i], n[i] + 1.5, np.nanmax), zB[i] + 1.0, zB[i] + 1.6) for i, m in enumerate(ms)])
    zD = run_median([band(m, k[i] + .5, s[i] - .5, np.nanmedian) if dlr[i] else np.nan for i, m in enumerate(ms)])
    zT = run_median([np.clip(band(m, s[i] - 1.5, s[i], np.nanmax), zD[i] + 1.0, zD[i] + 2.0) if dlr[i] else np.nan
                     for i, m in enumerate(ms)])
    zR = run_median([min(m["ramp"], zD[i]) if np.isfinite(m["ramp"]) else zD[i] for i, m in enumerate(ms)])
    S = [m["p"] + s[i] * m["nrm"] for i, m in enumerate(ms)]
    K = [m["p"] + k[i] * m["nrm"] for i, m in enumerate(ms)]
    N = [m["p"] + n[i] * m["nrm"] for i, m in enumerate(ms)]
    gS, gN = lid.at("dtm", S), lid.at("dtm", N)
    is_open = [any(o["a"] <= (cs[i] + cs[i + 1]) / 2 <= o["b"] for o in opens) for i in range(len(cs) - 1)]
    inner = {i for i in range(1, len(cs) - 1) if is_open[i - 1] and is_open[i]}   # no ground under these edge points
    keep = [i for i in range(len(cs)) if i not in inner]
    plan = Polygon([tuple(S[i]) for i in keep] + [tuple(N[i]) for i in keep[::-1]])
    assert plan.is_valid, name
    site = (round(plan.centroid.x, 1), round(plan.centroid.y, 1))
    toward = nearest_on_route(AREA, ROUTE, site)
    bearing = round(math.degrees(math.atan2(toward[0] - site[0], toward[1] - site[1])) % 360, 3)
    f = Frame(site, bearing)
    cells = grid(plan)
    ring = np.array(plan.exterior.coords)
    dtm = lid.at("dtm", np.vstack([cells, ring]))
    on = [(i, LineString(w["pts"]).intersection(plan.buffer(.5))) for i, w in ways.items()
          if w["tags"].get("railway") in ("rail", "light_rail") and w["tags"].get("bridge") and len(w["pts"]) > 1]
    on = [(i, g) for i, g in on if g.length > 2]
    rail_out = []
    for i, g in sorted(on):
        for ln in getattr(g, "geoms", [g]):
            if ln.geom_type != "LineString" or ln.length < 2:
                continue
            pts = [ln.interpolate(d).coords[0] for d in np.r_[np.arange(0, ln.length, 5.0), ln.length]]
            z = [np.nanmedian(lid.at("dsm", [(e + a, nn + b) for a in (-1, 0, 1) for b in (-1, 0, 1)])) for e, nn in pts]
            rail_out.append(dict(id=i, railway=ways[i]["tags"]["railway"], pts=[[*f.local(q), round(float(zz), 2)] for q, zz in zip(pts, z)]))
    r2 = lambda v: None if not np.isfinite(v) else round(float(v), 2)
    sections = [[*f.local(S[i]), *f.local(K[i]), *f.local(N[i]), r2(gS[i]), r2(gN[i]), r2(zB[i]), r2(zP[i]),
                 r2(zD[i]) if dlr[i] else None, r2(zT[i]) if dlr[i] else None, r2(zR[i]) if dlr[i] else None] for i in range(len(cs))]
    # overhead line and signal gantries: DSM cells over the plan 5-12 m above the rails (trains reach 3.8 m), grouped where they lie
    # within 2 m of each other along the spine; a group over 5 m across is a portal (a, b its ends), a smaller one a mast (a == b)
    inner_cells = grid(plan.buffer(-1.5))   # top too: the 1.5 m edge is the walls of blocks that abut it (Royal Mint Street)
    hz = lid.at("dsm", inner_cells)
    ch = np.array([spine.project(Point(q)) for q in inner_cells])
    rail = np.interp(ch, cs, zB)
    high = (hz > rail + 5) & (hz < rail + 12)
    masts = []
    order = np.argsort(ch[high])
    hc, hp, hh = ch[high][order], inner_cells[high][order], hz[high][order]
    for grp in np.split(np.arange(len(hc)), np.where(np.diff(hc) > 2)[0] + 1) if len(hc) else []:
        if len(grp) < 4:                                # a lone cell: a lamp, a tree's crown or a neighbour's wall top
            continue
        c = float(np.mean(hc[grp]))
        p = np.array(spine.interpolate(c).coords[0])
        t = np.subtract(spine.interpolate(c + 1).coords[0], spine.interpolate(c - 1).coords[0])
        nrm = np.array([t[1], -t[0]]) / np.linalg.norm(t)
        o = (hp[grp] - p) @ nrm
        a, b = (p + o.min() * nrm, p + o.max() * nrm) if np.ptp(o) > 5 else (p + o.mean() * nrm,) * 2
        masts.append(dict(a=list(f.local(a)), b=list(f.local(b)), top=round(float(hh[grp].max()), 2), cells=int(len(grp))))
    spans = []
    for o in opens:
        idx = [i for i in range(len(cs)) if o["a"] - .01 <= cs[i] <= o["b"] + .01]
        if len(idx) >= 2:
            spans.append(dict(name=o["name"], highway=o["highway"], ways=o["ways"], soffit=o["soffit"], **{"from": idx[0], "to": idx[-1]}))
    return dict(ways=sorted({i for i, _ in on}), site=list(site), bearing=bearing, ground=round(float(np.nanmedian(dtm)), 2),
                ground_min=round(float(np.nanmin(dtm)), 2), eaves=round(float(np.nanmedian(zB)), 2),
                top=round(float(np.nanmax(hz)), 2), levels=1, outline=f.outline(list(plan.exterior.coords)),
                grade=None, nhle=None, wall="brick", rails=rail_out, sections=sections, spans=spans, masts=masts)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    ways = {w["id"]: w for w in json.loads(Path(argv[0]).read_text(encoding="utf-8"))}
    lid = Lidar()
    spine = spine_line(ways)
    rails = [(w["tags"]["railway"], LineString(w["pts"]), w["id"]) for w in ways.values()
             if w["tags"].get("railway") in ("rail", "light_rail") and w["tags"].get("bridge") and len(w["pts"]) > 1]
    graph = json.loads((AREA / "graph.json").read_text(encoding="utf-8"))
    roads = [LineString([(p["e"], p["n"]) for p in e["points"]]) for e in graph["edges"]]
    roads = [r for r in roads if r.distance(spine) < 100]
    st = streets(ways, spine)
    out_path = HERE / "palace_limehouse_survey.json"
    out = json.loads(out_path.read_text(encoding="utf-8"))
    for name, (e0, e1) in MODELS.items():
        out[name] = s = survey(name, e0, e1, ways, spine, lid, roads, rails, st)
        print(f"{name}: {len(s['sections'])} sections, spans {[x['name'] for x in s['spans']]}, deck {s['eaves']}, top {s['top']}, "
              f"ground {s['ground_min']}-{s['ground']}, bearing {s['bearing']}")
    out_path.write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
