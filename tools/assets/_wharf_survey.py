"""Measure the Canary Wharf plots from the built OSM chunks. Run in the worldbuild venv.
The survey is checked in so the Blender build needs neither the extract nor GIS libraries.
"""
import json
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

HERE = Path(__file__).resolve().parent
WORLD = HERE.parents[1] / "game/world_data/london_p1"


def survey():
    buildings = {}
    for path in sorted(WORLD.glob("chunks/107[3-6]_*/world.json")):
        for b in json.loads(path.read_bytes())["buildings"]:
            if b["id"].startswith("osm-") and b["id"][4:].isdigit():
                buildings[int(b["id"][4:])] = b
    graph = json.loads((WORLD / "graph.json").read_bytes())
    edges = {e["id"]: [(v["e"], v["n"], v["h"]) for v in e["points"]] for e in graph["edges"]}
    route = next(r for r in json.loads((WORLD / "routes.json").read_bytes()) if r["id"] == "canary-wharf")
    road = LineString([pt for s in route["segments"] for pt in edges[s["edge"]][::s["dir"]]])
    results = []
    for key in json.loads((HERE / "wharf_plots.json").read_bytes()):
        b = buildings[int(key)]
        outline = Polygon(b["footprint"])
        origin = outline.centroid
        # Most office plots follow the dock grid. Keep the other plots' own angles within it.
        poly = affinity.rotate(outline, 8.3, origin)
        poly = orient(affinity.translate(poly, -origin.x, -origin.y).simplify(1.05), 1)
        pts = [[round(x, 2), round(y, 2)] for x, y in list(poly.exterior.coords)[:-1]]
        q = road.interpolate(road.project(origin))
        near = affinity.rotate(q, 8.3, origin)
        rec = dict(site=[round(origin.x, 2), round(origin.y, 2)], base=b["base_h"], plan=pts,
                   street=[round(near.x-origin.x, 1), round(near.y-origin.y, 1), round(q.z, 1)],
                   distance=round(outline.distance(road), 1))
        results.append(f'  "{key}": ' + json.dumps(rec, separators=(",", ":")))
    (HERE / "wharf_survey.json").write_text("{\n" + ",\n".join(results) + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    survey()
