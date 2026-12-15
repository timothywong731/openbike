"""Landmark and local-type coverage per route:  python -m worldbuild.coverage [--area london_p1] [--route ID] [--json]
(run from tools/worldbuild).  --route ID --candidates lists footprints within 30 m that carry a listing tag or hold a
point of Historic England's NHLE Listed Building points (Open Government Licence v3).  The default --nhle file is
tools/worldbuild/data/raw/nhle/listed_buildings_london_p1.geojson (gitignored), downloaded once from the ArcGIS
FeatureServer https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/arcgis/rest/services/National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer/0
queried by the london_p1 bbox (516000,170000,538500,184500; inSR/outSR 27700; f=geojson; outFields ListEntry,Name,Grade; paged 2000).
local_type reads build/coverage/<area>_local_walls.json (gitignored), the walls Core fits: regenerate it after a world, district or
kit change with  dotnet test tests/OpenBike.Core.Tests --filter Write_local_walls -e OPENBIKE_WRITE_LOCAL_WALLS=1"""
import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[3]
CHUNK = 500
# A footprint is stored in one chunk but can overhang its square (largest in london_p1: 168 m), so chunk selection pads
# the buffer by this much.  ponytail: fixed margin; raise it if a rebuilt world has a larger overhang.
OVERHANG = 200
NEARBY_RE = re.compile(r'((?:"osm-[\d-]+"(?:\s*or\s*)?)+)\s*=>\s*"([\w-]+)"')
DEFAULT_NHLE = "tools/worldbuild/data/raw/nhle/listed_buildings_london_p1.geojson"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


@dataclass
class District:
    name: str
    box: tuple[float, float, float, float]
    families: list[str]
    max_height_m: float


@dataclass
class Counts:
    total: int = 0
    named: int = 0
    local_type: int = 0
    generic: int = 0


@dataclass
class RouteCoverage:
    route: str
    length_m: float
    built_km: float
    near15: Counts
    near30: Counts
    named_models: int

    @property
    def share30(self) -> float:
        return (self.near30.named + self.near30.local_type) / max(self.near30.total, 1)

    @property
    def per_km(self) -> float:
        return self.named_models / self.built_km if self.built_km else 0.0


@dataclass
class Candidate:
    along_m: int
    id: str
    name: str
    grade: str | None
    nhle: str | None
    height_m: float
    named: bool


def named_ids(root: Path) -> dict[str, str]:
    """Footprint id -> model name, for models whose GLB exists under game/assets/models/."""
    glbs = {p.stem for p in (root / "game/assets/models").rglob("*.glb")}
    out: dict[str, str] = {}
    cs = root / "src/OpenBike.Core/World/NearbySite.cs"
    if cs.exists():
        for m in NEARBY_RE.finditer(cs.read_text(encoding="utf-8")):
            for i in re.findall(r"osm-[\d-]+", m.group(1)):
                out[i] = m.group(2)
    ps = root / "src/OpenBike.Core/World/PalaceSite.cs"
    # The Palace's `id is "osm-1" or "osm-2"` line: the memorial's footprint, the rest are the palace's. The game swaps all four only
    # when both GLBs exist; here each needs just its own (the same while both are committed).
    if ps.exists():
        m = re.search(r"\bid is ((?:\"osm-[\d-]+\"(?: or )?)+)", ps.read_text(encoding="utf-8"))
        for i in re.findall(r"osm-[\d-]+", m.group(1)) if m else []:
            out[i] = "victoria-memorial" if i == "osm-374945234" else "buckingham-palace"
    out = {k: v for k, v in out.items() if v in glbs}
    man = root / "game/assets/manifest/regents.json"
    if man.exists():
        for a in _load(man).get("assets", []):
            for i in a.get("replaces", []):
                out[i] = a["name"]
    return out


def load_local_types(root: Path) -> list[District]:
    p = root / "tools/worldbuild/local_types.json"
    return [District(d["name"], tuple(d["box"]), d["families"], d["max_height_m"])
            for d in _load(p)["districts"]] if p.exists() else []


def local_walls(root: Path, area: str) -> dict[str, list[str]] | None:
    """{building id: its walls' bays} from Core's LocalDistrictsTests.Write_local_walls (LondonFrontages.Walls on the real world
    and kit), or None when it has not been written."""
    p = root / "build/coverage" / f"{area}_local_walls.json"
    return _load(p) if p.exists() else None


def district_at(e: float, n: float, districts: list[District]) -> District | None:
    """LocalDistricts.At: the first box holding the point, west edge inclusive, the others exclusive."""
    return next((d for d in districts if d.box[0] <= e < d.box[2] and d.box[1] < n < d.box[3]), None)


def classify(building: dict, facade: dict | None, named: dict[str, str], districts: list[District],
             walls: dict[str, list[str]] | None = None) -> str:
    """local_type: a wall of the building gets one of its district's families (walls: local_walls()). Without walls, the
    box rule: its district (by its first vertex, as LondonFrontages.Walls) styles it, it fronts a street and is no taller than
    the district's max_height_m."""
    if building["id"] in named:
        return "named"
    ring = building["footprint"]
    d = district_at(ring[0][0], ring[0][1], districts) if ring else None
    if d is None:
        return "generic"
    if walls is not None:
        return "local_type" if set(walls.get(building["id"], ())) & set(d.families) else "generic"
    if facade and facade.get("street") and building.get("height_m", 0) <= d.max_height_m:
        return "local_type"
    return "generic"


class _World:
    """Lazy chunk loader: only chunks a buffer touches are parsed; footprints dedupe by id."""

    def __init__(self, world: Path, root: Path):
        self.dir, self.root = world, root
        g = _load(world / "graph.json")
        self.edges = {e["id"]: [(p["e"], p["n"]) for p in e["points"]] for e in g["edges"]}
        self.routes = {r["id"]: r for r in _load(world / "routes.json")}
        f = world / "facades.json"
        self.facades = _load(f).get("buildings", {}) if f.exists() else {}
        self.named = named_ids(root)
        self.districts = load_local_types(root)
        self.walls = local_walls(root, world.name)
        if self.walls is None and self.districts:
            print(f"warning: build/coverage/{world.name}_local_walls.json is missing, so local_type falls back to the district "
                  "box rule; write it with: dotnet test tests/OpenBike.Core.Tests --filter Write_local_walls "
                  "-e OPENBIKE_WRITE_LOCAL_WALLS=1", file=sys.stderr)
        self._chunks: dict[tuple, list] = {}
        self.polys: dict[str, Polygon] = {}
        self.bld: dict[str, dict] = {}

    def line(self, route_id: str) -> LineString:
        pts: list = []
        for s in self.routes[route_id]["segments"]:
            c = self.edges[s["edge"]]
            pts += c if s["dir"] >= 0 else c[::-1]
        return LineString(pts)

    def swept(self, route_id: str):
        return unary_union([LineString(self.edges[s["edge"]]) for s in self.routes[route_id]["segments"]])

    def near(self, geom, dist: float) -> dict[str, Polygon]:
        """Footprints within `dist` m of geom (exact distance: a buffered polygon rounds its corners and drops
        footprints at 29.98 m)."""
        x0, y0, x1, y1 = geom.bounds
        pad = dist + OVERHANG
        for i in range(math.floor((x0 - pad) / CHUNK), math.floor((x1 + pad) / CHUNK) + 1):
            for j in range(math.floor((y0 - pad) / CHUNK), math.floor((y1 + pad) / CHUNK) + 1):
                if (i, j) not in self._chunks:
                    if geom.distance(box(i * CHUNK, j * CHUNK, (i + 1) * CHUNK, (j + 1) * CHUNK)) > pad:
                        continue  # in the route's bounds but not near its line
                    p = self.dir / "chunks" / f"{i}_{j}" / "world.json"
                    self._chunks[(i, j)] = _load(p).get("buildings", []) if p.exists() else []
                    for b in self._chunks[(i, j)]:
                        if len(b["footprint"]) >= 3 and b["id"] not in self.bld:
                            self.bld[b["id"]] = b
                            self.polys[b["id"]] = Polygon(b["footprint"])
        ids = list(self.polys)
        tree = STRtree([self.polys[i] for i in ids])
        return {ids[k]: self.polys[ids[k]] for k in tree.query(geom, predicate="dwithin", distance=dist)}

    def kind(self, bid: str) -> str:
        return classify(self.bld[bid], self.facades.get(bid), self.named, self.districts, self.walls)


def _counts(w: _World, ids) -> Counts:
    c = Counts()
    for i in ids:
        c.total += 1
        setattr(c, w.kind(i), getattr(c, w.kind(i)) + 1)
    return c


def _built_km(swept, polys, step: float = 1000.0) -> float:
    """Km of the route's own streets (each edge once, so an out-and-back counts once) in 1 km steps along each part of the
    merged edges, counting a step when a footprint lies within 30 m of it (exact distance)."""
    merged = linemerge(list(getattr(swept, "geoms", [swept])))
    built = 0.0
    for part in getattr(merged, "geoms", [merged]):
        for s in range(max(math.ceil(part.length / step), 1)):
            a, b = s * step, min((s + 1) * step, part.length)
            seg = substring(part, a, b)
            if any(p.dwithin(seg, 30) for p in polys):
                built += (b - a) / 1000
    return built


def _scan(world: Path, root: Path, route_ids):
    w = _World(world, root)
    ids = route_ids or list(w.routes)
    rows, all15, all30 = [], set(), set()
    for rid in ids:
        sw = w.swept(rid)
        n30 = w.near(sw, 30)
        n15 = {k for k, p in n30.items() if p.dwithin(sw, 15)}
        all15 |= n15
        all30 |= set(n30)
        models = {w.named[i] for i in n30 if i in w.named}
        length = w.routes[rid].get("lengthM") or w.line(rid).length
        rows.append(RouteCoverage(rid, length, round(_built_km(sw, n30.values()), 2), _counts(w, n15), _counts(w, n30),
                                  len(models)))
    return w, rows, _counts(w, all15), _counts(w, all30), {w.named[i] for i in all30 if i in w.named}


def route_coverage(world: Path, root: Path, route_ids: list[str] | None = None) -> list[RouteCoverage]:
    return _scan(world, root, route_ids)[1]


FRONT_STEP_M, FRONT_M = 10.0, 30.0


def empty_frontage(world: Path, root: Path, route_ids: list[str] | None = None) -> dict[str, float]:
    """{route: share of its frontage with no footprint within 30 m}: each edge once, sampled every 10 m, each side a 10 m x 30 m box
    off the centreline. A park side counts as empty too, so compare a route with itself (before and after), not with another."""
    w = _World(world, root)
    out = {}
    for rid in route_ids or list(w.routes):
        sw = w.swept(rid)
        polys = list(w.near(sw, FRONT_M).values())
        tree = STRtree(polys)
        boxes = []
        merged = linemerge(list(getattr(sw, "geoms", [sw])))   # the union is noded every 2 m
        for line in getattr(merged, "geoms", [merged]):
            for k in range(max(int(line.length // FRONT_STEP_M), 1)):
                a, b = line.interpolate(k * FRONT_STEP_M), line.interpolate(min((k + 1) * FRONT_STEP_M, line.length))
                dx, dy = b.x - a.x, b.y - a.y
                d = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / d * FRONT_M, dx / d * FRONT_M
                for s in (1, -1):
                    boxes.append(Polygon([(a.x, a.y), (b.x, b.y), (b.x + s * nx, b.y + s * ny), (a.x + s * nx, a.y + s * ny)]))
        hit = sum(1 for bx in boxes if len(tree.query(bx, predicate="intersects")))
        out[rid] = round(1 - hit / max(len(boxes), 1), 4)
    return out


def candidates(world: Path, route_id: str, nhle: Path | None) -> list[Candidate]:
    w = _World(world, world.parents[2])  # world = <root>/game/world_data/<area>
    line = w.line(route_id)
    near = w.near(w.swept(route_id), 30)
    pts = []
    if nhle and Path(nhle).exists():
        for f in _load(Path(nhle))["features"]:
            pr = f["properties"]
            for e, n, *_ in f["geometry"]["coordinates"]:
                pts.append((Point(e, n), pr))
    out = []
    for bid, poly in near.items():
        b, fac = w.bld[bid], w.facades.get(bid, {})
        hit = next((pr for pt, pr in pts if poly.contains(pt)), None)
        grade = fac.get("grade") or (hit or {}).get("Grade")
        ref = fac.get("nhle") or (str(hit["ListEntry"]) if hit else None)
        if not (fac.get("grade") or fac.get("nhle") or hit):
            continue
        out.append(Candidate(round(line.project(poly.centroid)), bid, b.get("name") or (hit or {}).get("Name") or "",
                             grade, ref, b.get("height_m", 0.0), bid in w.named))
    return sorted(out, key=lambda c: (c.along_m, c.id))


def _row(label, length, built, a, b, models, per_km):
    f = lambda c: f"{c.total:5d} {c.named:4d} {c.local_type:5d} {c.generic:5d}"
    share = (b.named + b.local_type) / max(b.total, 1)
    return f"{label:<30}{length / 1000:6.1f}{built:6.1f} | {f(a)} | {f(b)} | {models:4d} {per_km:6.2f} {100 * share:5.1f}%"


def main(argv=None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--area", default="london_p1")
    ap.add_argument("--route")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--candidates", action="store_true", help="list listed-building candidates (needs --route)")
    ap.add_argument("--frontage", action="store_true", help="share of each route's frontage with no footprint within 30 m")
    ap.add_argument("--nhle", type=Path, default=root / DEFAULT_NHLE,
                    help="NHLE Listed Building points GeoJSON, EPSG:27700 (Historic England, OGL v3); see module docstring")
    a = ap.parse_args(argv)
    world = root / "game/world_data" / a.area
    if a.candidates:
        for c in candidates(world, a.route, a.nhle if a.nhle.exists() else None):
            print(f"{c.along_m:6d} {c.id:<22} {c.grade or '-':<4} {c.nhle or '-':<9} {c.height_m:5.1f} "
                  f"{'NAMED' if c.named else '     '} {c.name}")
        return 0
    if a.frontage:
        got = empty_frontage(world, root, [a.route] if a.route else None)
        print(json.dumps(got) if a.json else "\n".join(f"{k:<40}{100 * v:5.1f}% empty" for k, v in got.items()))
        return 0
    _, rows, t15, t30, models = _scan(world, root, [a.route] if a.route else None)
    if a.json:
        out = list(rows)
        if not a.route:
            out.append(RouteCoverage("ALL", sum(r.length_m for r in rows), sum(r.built_km for r in rows), t15, t30,
                                     len(models)))
        print(json.dumps([{**asdict(r), "share30": r.share30, "per_km": r.per_km} for r in out]))
        return 0
    print("columns: route, length km, built km (1 km steps along its streets, each once, with a footprint within 30 m) | "
          "within 15 m: total named local generic | within 30 m: same | named models, models per built km, named+local share "
          "at 30 m")
    for r in rows:
        print(_row(r.route, r.length_m, r.built_km, r.near15, r.near30, r.named_models, r.per_km))
    if not a.route:
        print(_row("ALL (unique footprints)", sum(r.length_m for r in rows), sum(r.built_km for r in rows),
                   t15, t30, len(models), len(models) / max(sum(r.built_km for r in rows), 1e-9)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
