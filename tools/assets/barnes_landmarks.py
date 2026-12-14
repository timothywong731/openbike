"""The barnes route's landmarks (W5): Blender 5.3, metres, vertex heights OD.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/barnes_landmarks.py [-- <model> ...]

Every model lives in its own module, tools/assets/_barnes_<model>.py (build_assets.py runs none of them on its own), which defines
NAME (the model, a key of barnes_survey.json), INSCRIPTIONS (a list of (text, source) pairs; the builder letters only those),
optionally TOP (a (metres OD, reason) pair, when the model's top is meant to differ from the survey's LiDAR top) and optionally
PALETTE (extra colours, name: hex), and build(p) -> KitMesh, where p is barnes_survey.json[NAME]. A module imports bpy and the
builders inside build(), so the tests can read NAME, INSCRIPTIONS and TOP without Blender. A model is built in its survey frame (x
across, y along the bearing, +y toward the street; z metres OD; the outline about the site) and exported yawed by the bearing, so
the GLB's origin is the survey site at 0 m OD, +X east and +Y north. Sources: content/landmarks/SOURCES.md.

The picks (the survey's ways; Historic England list entries):

| model | OSM ways | grade, NHLE list entry |
|---|---|---|
| st-mary-barnes | osm-462981981 | II*, 1358083 |
| old-fire-station-hammersmith | osm-13132325, osm-13132325-1 | II, 1079777 |
| hammersmith-police-station | osm-976661502 | II, 1362076 |
| the-grampians | osm-223327756 | II, 1390753 |
| shepherds-bush-pavilion | osm-14397528 | II, 1286354 (former Pavilion cinema, 1923) |
| the-george-hammersmith | osm-972442641 | II, 1358573 |
| the-swan-hammersmith | osm-1002485821 | II, 1192058 |
| sun-inn-barnes | osm-574526415 | II, 1261429 |
"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "barnes_survey.json").read_text(encoding="utf-8"))


def _modules():
    found = {}
    for path in sorted(HERE.glob("_barnes_*.py")):
        module = importlib.import_module(path.stem)
        if module.NAME in found:
            raise ValueError(f"{path.name} and {found[module.NAME].__file__} both build {module.NAME}")
        found[module.NAME] = module
    return found


MODELS = _modules()
INSCRIPTIONS: dict[str, list[tuple[str, str]]] = {name: list(module.INSCRIPTIONS) for name, module in MODELS.items()}


def main():
    import bpy
    from city_landmarks import PALETTE as CITY, export
    from district_landmarks import PALETTE as DISTRICT
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("City Glass", .3, .1)
    palette = {**CITY, **DISTRICT}
    for module in MODELS.values():   # a module adds colours, never changes one another model uses
        for name, value in getattr(module, "PALETTE", {}).items():
            if palette.setdefault(name, value) != value:
                raise ValueError(f"{module.__name__}: colour {name} is already {palette[name]}")
    for name, value in palette.items():
        COLORS[name] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    unknown = set(only) - MODELS.keys()
    if unknown:
        raise SystemExit(f"no _barnes_*.py module builds {sorted(unknown)}; known: {sorted(MODELS)}")
    for name, module in MODELS.items():
        if not only or name in only:
            export(name, module.build(SURVEY[name]), 15000, SURVEY[name]["bearing"])


if __name__ == "__main__":
    main()
