"""build_assets.py's QA gate and script discovery (no Blender needed)."""
import json

import build_assets as ba


def test_gate_allows_none_for_a_new_asset_and_the_listed_counts_for_old_ones():
    clean = {"floating": 0, "inside_out": 0, "zfighting": 0, "error_count": 0}
    results = {
        "game/assets/models/urban/new.glb": dict(clean, floating=1, error_count=1),
        "game/assets/models/urban/winding.glb": dict(clean, error_count=1),
        "game/assets/models/landmarks/old.glb": dict(clean, floating=3, zfighting=2, error_count=2),
        "game/assets/models/landmarks/worse.glb": dict(clean, inside_out=2, error_count=1),
        "game/assets/models/urban/fine.glb": clean,
        "game/assets/models/urban/broken.glb": {"pass": False, "error": "RuntimeError: no mesh"},
    }
    allow = {"game/assets/models/landmarks/old.glb": {"floating": 3, "zfighting": 2, "error_count": 2},
             "game/assets/models/landmarks/worse.glb": {"inside_out": 1, "error_count": 1}}
    failures = ba.gate(results, allow)
    assert failures == [
        "game/assets/models/landmarks/worse.glb: 2 inside out (allowed 1)",
        "game/assets/models/urban/broken.glb: QA could not run (RuntimeError: no mesh)",
        "game/assets/models/urban/new.glb: 1 floating (allowed 0)",
        "game/assets/models/urban/new.glb: 1 error count (allowed 0)",
        "game/assets/models/urban/winding.glb: 1 error count (allowed 0)",
    ]


def test_scripts_are_the_asset_builds_only():
    names = ba.scripts()
    assert {"urban", "trees", "palace", "mall_lamp"} <= set(names)
    assert not set(names) & (ba.HELPERS | set(ba.EXTERNAL)), "helpers and external-input scripts are not built by default"
    assert all(not n.startswith("_") for n in names)


def test_only_the_bpy_scripts_run_in_blender():
    """Blender's Python has no Pillow, so a plain-Python script (frontage_signs) must not run in it; a script that reaches bpy only
    through a tools/assets module it imports (route_landmarks via park_landmarks) still must."""
    plain = {n for n in ba.scripts() if not ba.uses_blender(n)}
    assert plain == {"frontage_signs", "poster_atlas", "rich_textures", "road_markings", "surface_detail"}
    assert ba.uses_blender("route_landmarks") and ba.uses_blender("mall_lamp")


def test_the_allow_list_is_sorted_and_names_shipped_glbs():
    doc = json.loads(ba.ALLOWLIST.read_text(encoding="utf-8"))
    glbs = doc["glbs"]
    assert list(glbs) == sorted(glbs)
    for glb, counts in glbs.items():
        assert (ba.ROOT / glb).exists(), f"{glb} is allowed counts but no longer exists: drop it"
        assert counts and set(counts) <= set(ba.METRICS) and all(v > 0 for v in counts.values()), glb


def test_lettering_sheet_is_a_helper_not_an_asset():
    assert "lettering_sheet" in ba.HELPERS and "lettering_sheet" not in ba.scripts()
