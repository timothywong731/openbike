"""The chelsea-bridge-palace route's landmarks (W5): Blender 5.3, metres, vertex heights OD.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/chelsea_bridge_palace_landmarks.py [-- <model> ...]

Every model lives in its own module, tools/assets/_chelsea_bridge_palace_<model>.py (build_assets.py runs none of them on its own), which defines
NAME (the model, a key of chelsea_bridge_palace_survey.json), INSCRIPTIONS (a list of (text, source) pairs; the builder letters only those),
optionally TOP (a (metres OD, reason) pair, when the model's top is meant to differ from the survey's LiDAR top) and optionally
PALETTE (extra colours, name: hex), and build(p) -> KitMesh, where p is chelsea_bridge_palace_survey.json[NAME]. A module imports bpy and the
builders inside build(), so the tests can read NAME, INSCRIPTIONS and TOP without Blender. A model is built in its survey frame (x
across, y along the bearing, +y toward the street; z metres OD; the outline about the site) and exported yawed by the bearing, so
the GLB's origin is the survey site at 0 m OD, +X east and +Y north. Sources: content/landmarks/SOURCES.md.

The picks (the survey's ways; Historic England list entries):

| model | OSM ways | grade, NHLE list entry | why a rider knows it |
|---|---|---|---|
| grosvenor-hotel | osm-140328710 | II*, 1357254 | the French-roofed hotel fronting Victoria station on Buckingham Palace Road |
| victoria-coach-station | osm-742341354 | II, 1418262 | the 1932 Art Deco coach station and its corner tower |
| st-barnabas-pimlico | osm-174444765 | I, 1265057 | Pimlico Road's Gothic Revival church and spire |
| national-audit-office | osm-111759951 | II, 1291075 | the former Imperial Airways Empire Terminal and its clock tower |
| royal-mews | osm-78961 | II, 1066364 | Nash's mews and its clock-tower gate on Buckingham Palace Road |
| the-orange | osm-147249462 | II, 1226938 | the stucco corner pub on Orange Square, Pimlico Road |
| swan-house | osm-902224518 | II*, 1294208 | Norman Shaw's Queen Anne house on Chelsea Embankment |
| cabmens-shelter-chelsea | osm-1182683505 | II, 1474999 | the green cabmen's shelter at the north end of Albert Bridge |

Buckingham Palace (PalaceSite, M10) is the route's headline and is already modelled. Westminster Cathedral stays more than 300 m
from the graph (Victoria Street is not ridden), so it still has no destination card; Victoria Station now has one (118 m from
Buckingham Palace Road).
"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "chelsea_bridge_palace_survey.json").read_text(encoding="utf-8"))


def _modules():
    found = {}
    for path in sorted(HERE.glob("_chelsea_bridge_palace_*.py")):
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
        raise SystemExit(f"no _chelsea_bridge_palace_*.py module builds {sorted(unknown)}; known: {sorted(MODELS)}")
    for name, module in MODELS.items():
        if not only or name in only:
            export(name, module.build(SURVEY[name]), 15000, SURVEY[name]["bearing"])


if __name__ == "__main__":
    main()
