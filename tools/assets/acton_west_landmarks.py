"""The acton-west wave's landmarks: routes acton-kew-bridge (R4) and acton-hammersmith (R5), which share Gunnersbury Lane, Acton
High Street, Uxbridge Road and Gunnersbury Avenue, then run to Kew Bridge or along Chiswick High Road and King Street to Hammersmith.
Run with build_assets.py acton_west_landmarks. One private module per landmark, tools/assets/_acton_west_<slug>.py, exposes
  MODELS: {model: builder(p) -> KitMesh}   p is the model's entry in acton_west_survey.json (x across, y along p["bearing"], metres OD)
  INSCRIPTIONS: {model: [(text, source), ...]}   a pure literal: the tests read it with ast
  BUDGET: {model: triangles}   optional, default 15000, up to 22000 only with a written reason in the module
  GLASS: {model, ...}          optional, models that want the heritage window glass as MATERIALS[True]
  FINISH: {colour: "rrggbb"}   optional extra palette entries
  TOPS: {model: (metres OD, source)}   optional, a cited top where the DSM top is trees or a spire (read by the tests)
Pass `-- <model> ...` after the script to build only those. Survey notes in content/landmarks/SOURCES.md.

Picks, by local recognisability first (what a rider would say "I'm at the X" by), then grade, then prominence
(OSM way, NHLE list entry, grade; "-" where not listed). Other waves hold Acton High Street east of Gunnersbury Lane (ealing), Acton
Town station, the Old Pack Horse, Chiswick's old fire station and police station and Rivercourt Methodist Church (albert-hall), and
Hammersmith Broadway and Kew Bridge station (barnes, richmond).
  red-lion-and-pineapple      1580241909   -        -     the red brick corner pub at Gunnersbury Lane and Acton High Street (no pub name lettered)
  kew-bridge-court            23729672     -        -     the white curved-end nine-storey block over Kew Bridge Road (Kew)
  fountain-leisure-centre     23729643     -        -     the leisure centre's arched pool hall on Chiswick High Road (Kew)
  our-lady-of-grace-chiswick  840980021    1096073  II    John Kelly's 1886 red brick church and bell tower, Chiswick High Road
  king-street-turret          1002944307   -        -     the cream and red Victorian corner with its domed turret, King Street
  chiswick-tower              4576696      -        -     the seventeen-storey slab at Chiswick roundabout, the skyline marker
"""
import importlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "worldbuild")]
from city_landmarks import PALETTE, export
from urban import COLORS, MATERIALS, linear, make_material

DEFAULT_BUDGET = 15000


def collect():
    """Merge every _acton_west_*.py module's tables: (models, budgets, glass names, finish colours)."""
    models, budget, glass, finish = {}, {}, set(), {}
    for path in sorted(HERE.glob("_acton_west_*.py")):
        mod = importlib.import_module(path.stem)
        for name, make in mod.MODELS.items():
            if name in models:
                raise ValueError(f"{name}: declared by two _acton_west_*.py modules (second: {path.name})")
            models[name] = make
        budget.update(getattr(mod, "BUDGET", {}))
        glass |= set(getattr(mod, "GLASS", ()))
        for key, value in getattr(mod, "FINISH", {}).items():
            if finish.setdefault(key, value) != value:
                raise ValueError(f"finish colour {key}: {finish[key]} and {value} (in {path.name})")
    return models, budget, glass, finish


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    survey = json.loads((HERE / "acton_west_survey.json").read_text(encoding="utf-8"))
    models, budget, glass, finish = collect()
    MATERIALS[False] = make_material("London Finish", .79, .02)
    quay = make_material("Quay Glass", .28, .12)
    window = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name in only:
        if name not in models:
            raise KeyError(f"{name}: no _acton_west_*.py module declares it")
    for name, make in models.items():
        if not only or name in only:
            p = survey[name]   # KeyError: a model with no survey entry
            MATERIALS[True] = window if name in glass else quay
            export(name, make(p), budget.get(name, DEFAULT_BUDGET), p["bearing"])
