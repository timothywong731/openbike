"""The palace-tottenham-court-road wave's landmarks (Whitehall, the Strand, Covent Garden, Soho, Charing Cross Road, Tottenham Court Road, St Giles).
Run with build_assets.py palace_tottenham_court_road_landmarks. One private module per landmark, tools/assets/_palace_tottenham_court_road_<slug>.py, exposes
  MODELS: {model: builder(p) -> KitMesh}   p is the model's entry in palace_tottenham_court_road_survey.json (x across, y along p["bearing"], metres OD)
  INSCRIPTIONS: {model: [(text, source), ...]}   a pure literal: the tests read it with ast
  BUDGET: {model: triangles}   optional, default 15000, up to 22000 only with a written reason in the module
  GLASS: {model, ...}          optional, models that want the heritage window glass as MATERIALS[True]
  FINISH: {colour: "rrggbb"}   optional extra palette entries
  TOPS: {model: (metres OD, source)}   optional, a cited top where the DSM top is trees or a spire (read by the tests)
Lettering: an inscription is a cited historic carved/cast inscription or a generic trade word (owner direction 2026-12-14, e.g.
"BOOKS", "POLICE"); never a brand, operator or theatre name.
Pass `-- <model> ...` after the script to build only those. Survey notes in content/landmarks/SOURCES.md.

Picks (model, OSM ways, NHLE list entry, grade):
  centre-point                41117907/41117906             1113172     II
  charing-cross-road-books    96237045                      not listed  -
  dominion-theatre            183366864                     1379033     II
  dover-house                 1902531                       1066101     I
  flying-horse                425013598                     1357394     II*
  garrick-club                183362109                     1066808     II*
  gwydyr-house                31119923                      1066107     II*
  leicester-square-station    139810507                     not listed  -
  london-hippodrome           172645316 (+349340734 arm)    1066287     II
  outernet                    1083568906                    not listed  -
  phoenix-theatre             107056902                     1242926     II
  st-giles-in-the-fields      40463234                      1245864     I
  trafalgar-theatre           140469329                     1259399     II
  west-strand-pepperpots      109555                        1237040     II*
  wyndhams-theatre            139940240                     1292230     II*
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
    """Merge every _palace_tottenham_court_road_*.py module's tables: (models, budgets, glass names, finish colours)."""
    models, budget, glass, finish = {}, {}, set(), {}
    for path in sorted(HERE.glob("_palace_tottenham_court_road_*.py")):
        mod = importlib.import_module(path.stem)
        for name, make in mod.MODELS.items():
            if name in models:
                raise ValueError(f"{name}: declared by two _palace_tottenham_court_road_*.py modules (second: {path.name})")
            models[name] = make
        budget.update(getattr(mod, "BUDGET", {}))
        glass |= set(getattr(mod, "GLASS", ()))
        for key, value in getattr(mod, "FINISH", {}).items():
            if finish.setdefault(key, value) != value:
                raise ValueError(f"finish colour {key}: {finish[key]} and {value} (in {path.name})")
    return models, budget, glass, finish


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    survey = json.loads((HERE / "palace_tottenham_court_road_survey.json").read_text(encoding="utf-8"))
    models, budget, glass, finish = collect()
    MATERIALS[False] = make_material("London Finish", .79, .02)
    quay = make_material("Quay Glass", .28, .12)
    window = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name in only:
        if name not in models:
            raise KeyError(f"{name}: no _palace_tottenham_court_road_*.py module declares it")
    for name, make in models.items():
        if not only or name in only:
            p = survey[name]   # KeyError: a model with no survey entry
            MATERIALS[True] = window if name in glass else quay
            export(name, make(p), budget.get(name, DEFAULT_BUDGET), p["bearing"])
