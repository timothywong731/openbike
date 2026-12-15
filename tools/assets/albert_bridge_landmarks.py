"""The albert-bridge wave's landmarks (Putney, Albert Bridge, Knightsbridge, Piccadilly, Shaftesbury Avenue).
Run with build_assets.py albert_bridge_landmarks. One private module per landmark, tools/assets/_albert_bridge_<slug>.py, exposes
  MODELS: {model: builder(p) -> KitMesh}   p is the model's entry in albert_bridge_survey.json (x across, y along p["bearing"], metres OD)
  INSCRIPTIONS: {model: [(text, source), ...]}   a pure literal: the tests read it with ast
  BUDGET: {model: triangles}   optional, default 15000, up to 22000 only with a written reason in the module
  GLASS: {model, ...}          optional, models that want the heritage window glass as MATERIALS[True]
  FINISH: {colour: "rrggbb"}   optional extra palette entries
  TOPS: {model: (metres OD, source)}   optional, a cited top where the DSM top is trees or a spire (read by the tests)
Pass `-- <model> ...` after the script to build only those. Survey notes in content/landmarks/SOURCES.md.

Picks (OSM way, NHLE list entry, grade; the survey's grade and NHLE fields are superseded by this table):
  apollo-theatre            149173453   1236173     II
  brompton-oratory          851727368   1358123     II*
  brompton-road-station     231522322   not listed
  burlington-house          3848545     1389279     II*
  cambridge-house           237702955   1226748     I
  chelsea-old-town-hall     32427834    1224630     II
  fortnum-and-mason         211484721   not listed
  gielgud-theatre           149173466   1236174     II
  harrods                   25739565    1294346     II*
  lombard-wharf             535163549   not listed
  london-pavilion           369245408   1226674     II
  lyric-theatre             149173469   1264706     II
  palace-theatre            149173471   1066339     II*
  park-tower-knightsbridge  300351504   not listed
  royal-artillery-memorial  185084284   1231613     I
  simpsons-piccadilly       290321029   1226639     II*
  sondheim-theatre          149173477   1236175     II
  st-lukes-chelsea          38215816    1265622     I
  st-mary-putney            96128938    1065519     II*
  star-and-garter-putney    1011414093  not listed
  the-lanesborough          38318289    1277491     II*
  the-ritz                  26706806    1226499     II*
  v-and-a                   29795       1190187     I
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
    """Merge every _albert_bridge_*.py module's tables: (models, budgets, glass names, finish colours)."""
    models, budget, glass, finish = {}, {}, set(), {}
    for path in sorted(HERE.glob("_albert_bridge_*.py")):
        mod = importlib.import_module(path.stem)
        for name, make in mod.MODELS.items():
            if name in models:
                raise ValueError(f"{name}: declared by two _albert_bridge_*.py modules (second: {path.name})")
            models[name] = make
        budget.update(getattr(mod, "BUDGET", {}))
        glass |= set(getattr(mod, "GLASS", ()))
        for key, value in getattr(mod, "FINISH", {}).items():
            if finish.setdefault(key, value) != value:
                raise ValueError(f"finish colour {key}: {finish[key]} and {value} (in {path.name})")
    return models, budget, glass, finish


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    survey = json.loads((HERE / "albert_bridge_survey.json").read_text(encoding="utf-8"))
    models, budget, glass, finish = collect()
    MATERIALS[False] = make_material("London Finish", .79, .02)
    quay = make_material("Quay Glass", .28, .12)
    window = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name in only:
        if name not in models:
            raise KeyError(f"{name}: no _albert_bridge_*.py module declares it")
    for name, make in models.items():
        if not only or name in only:
            p = survey[name]   # KeyError: a model with no survey entry
            MATERIALS[True] = window if name in glass else quay
            export(name, make(p), budget.get(name, DEFAULT_BUDGET), p["bearing"])
