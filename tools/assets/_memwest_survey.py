"""Survey the 1.6.4 memwest memorials OSM maps only as a node or a non-building area (no chunk footprint to replace).

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_memwest_survey.py memwest_<name> ...

Runs _landmark_survey.survey_site over the outline each builder declares (OUTLINE_BNG, British National Grid; pure Python at the
builder's import) instead of a chunk footprint, and merges the entry into lm164_memwest_survey.json with ways [] (it replaces no
building: the game draws none there) and osm, the node or way the outline was taken from.
"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _landmark_survey as ls   # noqa: E402
from _city_survey import Lidar   # noqa: E402


def main(modules):
    path = HERE / "lm164_memwest_survey.json"
    out = json.loads(path.read_text(encoding="utf-8"))
    lidar = Lidar()
    for name in modules:
        m = importlib.import_module(name)
        ring = [list(q) for q in m.OUTLINE_BNG]
        ls._footprints = lambda world, ids, ring=ring: {"osm-0": ring + ring[:1]}   # ponytail: the one seam survey_site reads
        s = ls.survey_site(m.NAME, ["osm-0"], ls.AREA, lidar, wall=m.WALL)
        s.update(ways=[], osm=m.OSM)
        out[m.NAME] = s
        print(f"{m.NAME}: ground {s['ground']} (min {s['ground_min']}), top {s['top']}, site {s['site']}")
    path.write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
