"""The London frontage kit (tools/assets/frontages.py, delivery plan F1): every elevation the manifest lists, its width, budget and the
roofline the game fits to the building's height, and the roofscape's lead-dome corner turret.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_frontages.py
"""
import ast
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "game/assets/models/frontages"
KIT = json.loads((ROOT / "game/assets/manifest/frontages.json").read_text(encoding="utf-8"))
FILES = [(family, f) for family in KIT["families"] for f in family["files"]]
SLATE = np.array([int("897f80"[i:i + 2], 16) / 255 for i in (0, 2, 4)])   # frontages.FINISH["roofslate"]
SLATE = np.where(SLATE <= .04045, SLATE / 12.92, ((SLATE + .055) / 1.055) ** 2.4)
LEAD = np.array([int("b0aeb7"[i:i + 2], 16) / 255 for i in (0, 2, 4)])   # frontages.FINISH["lead"]
LEAD = np.where(LEAD <= .04045, LEAD / 12.92, ((LEAD + .055) / 1.055) ** 2.4)
TURRET = KIT["turret"]
SIGN = np.array([int("4b5048"[i:i + 2], 16) / 255 for i in (0, 2, 4)])   # frontages.FINISH["sign"]: a fascia's lettering
SIGN = np.where(SIGN <= .04045, SIGN / 12.92, ((SIGN + .055) / 1.055) ** 2.4)


def own_roofs():
    """The families with no roofline split (LondonFacades.HasRoofline): the OWN_ROOFS literals of frontages.py and every wave's
    _frontages_<wave>.py, read with ast (frontages imports bpy)."""
    own = set()
    for path in [ROOT / "tools/assets/frontages.py", *sorted((ROOT / "tools/assets").glob("_frontages_*.py"))]:
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
            if any(getattr(t, "id", None) == "OWN_ROOFS" for t in targets):
                own |= set() if isinstance(node.value, ast.Call) else ast.literal_eval(node.value)   # set() or a {...} literal
    return own


OWN = own_roofs()


def bay(name):
    gltf, binary = raw.read(MODELS / f"{name}.glb")
    positions, colours, tris = [], [], 0
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            positions.append(raw.accessor(gltf, binary, p["attributes"]["POSITION"]))
            colours.append(raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3])
            tris += len(raw.accessor(gltf, binary, p["indices"])) // 3
    return np.concatenate(positions), np.concatenate(colours), tris


def test_the_manifest_lists_every_frontage_once():
    assert sorted([f["file"] for _, f in FILES] + [TURRET["file"]]) == sorted(p.stem for p in MODELS.glob("*.glb"))
    assert all(len(family["files"]) in (1, 4) for family in KIT["families"]), "four elevations, or one for a single store"


@pytest.mark.parametrize("family,f", FILES, ids=[f["file"] for _, f in FILES])
def test_an_elevation_spans_its_bay_within_budget_and_tops_out_at_its_roofline(family, f):
    positions, colours, tris = bay(f["file"])
    assert tris <= 4500, "art bible: a frontage module's LOD0"
    width = family["width"]
    assert np.allclose([positions[:, 0].min(), positions[:, 0].max()], [-width / 2, width / 2], atol=.012)
    slate = (np.abs(colours / SLATE - 1) < .2).all(1) & (positions[:, 1] > 7)
    assert slate.any() == (f["roof"] == "mansard"), "only a mansard is slated"
    if f["roof"] in ("parapet", "mansard"):
        # A party-wall stack may stand at the bay's right end, above the roofline the game fits to the building's height.
        clear = positions[:, 0] < width / 2 - 1.1
        assert positions[clear, 1].max() == pytest.approx(f["height"], abs=.02)
    if f["roof"] == "mansard":
        assert positions[:, 1].max() > f["height"] + .8, "a mansard's chimney stack rises above it"


def test_each_family_with_a_roofline_has_two_parapets_then_two_mansards():
    for family in KIT["families"]:
        roofs = [f["roof"] for f in family["files"]]
        if family["bay"] not in OWN:
            assert roofs[2:] == ["mansard"] * 2 and "mansard" not in roofs[:2], family["bay"]


def test_the_corner_turret_is_a_lead_dome_on_a_drum_that_stands_in_the_roofline():
    """lead-dome-turret: the pivot on the drum's axis at the roofline, its foot buried below it, a lead dome and finial above, its
    street windows on the side that faces out (+Y in Blender, -Z in the GLB), its reach at and below the roofline as the manifest says."""
    positions, colours, tris = bay(TURRET["file"])
    assert tris <= 4500, "art bible: a frontage module's LOD0"
    assert positions[:, 1].max() == pytest.approx(TURRET["height"], abs=.01)
    assert positions[:, 1].min() < -2, "the drum's foot stands inside the corner, below the roofline"
    low = positions[:, 1] <= 1
    assert np.hypot(positions[low, 0], positions[low, 2]).max() == pytest.approx(TURRET["reach"], abs=.01)
    assert abs(positions[:, 0].min() + positions[:, 0].max()) < .1, "centred on its axis"
    lead = (np.abs(colours / LEAD - 1) < .1).all(1)
    assert lead.any() and positions[lead, 1].min() > 2.5, "the lead is the dome, above the cornice"
    assert 4 < positions[lead, 1].max() < TURRET["height"]
    # The windows (dark reveals) face the street: out along -Z, none on the back of the drum.
    dark = (colours.max(1) < .06) & (positions[:, 1] < 2.5)   # frontages.FINISH["reveal"]
    assert dark.any() and positions[dark, 2].max() < .5


@pytest.mark.parametrize("family,f", FILES, ids=[f["file"] for _, f in FILES])
def test_an_elevation_gives_its_storeys_and_eaves(family, f):
    """M12: LondonFrontages fits a family whose storeys match OSM's building:levels and the LiDAR eaves measured in them."""
    if family["bay"] == "Parade":
        assert f["storeys"] == 1 and 4 < f["height"] == f["eaves"] < 5
        return
    assert 2 <= f["storeys"] <= 8
    assert 6 < f["eaves"] <= f["height"]
    assert (f["roof"] == "mansard") == (f["height"] - f["eaves"] > 2), "a mansard's dormers stand above the eaves, a parapet's 1 m"


def test_the_narrow_house_is_the_townhouse_two_windows_wide():
    """M12: walls under 4.7 m (0.65 of the 7.2 m townhouse) take the pre-E8 4.42 m house in the townhouse's four elevations."""
    families = {family["bay"]: family for family in KIT["families"]}
    narrow, house = families["NarrowTownhouse"], families["Townhouse"]
    assert narrow["width"] == 4.42 and house["width"] == 7.2
    for a, b in zip(narrow["files"], house["files"]):
        assert (a["roof"], a["storeys"], a["sign_base"]) == (b["roof"], b["storeys"], b["sign_base"])
        assert a["height"] == pytest.approx(b["height"], abs=.3)


def test_selfridges_bay_keeps_its_listed_rhythm_and_no_lettering():
    """M12: Selfridges (NHLE 1357436) is 21 bays on Oxford Street (OSM's 155 m), 25 m to its balustrade, with no fascia sign."""
    store = next(family for family in KIT["families"] if family["bay"] == "IonicStore")
    f, = store["files"]
    assert store["width"] * 21 == pytest.approx(155, abs=.05)
    assert f["roof"] == "parapet" and f["storeys"] == 5 and 24 < f["height"] < 27
    _, colours, _ = bay(f["file"])
    assert not (np.abs(colours - SIGN) < .004).all(1).any(), "no lettering"


@pytest.mark.parametrize("family,f", FILES, ids=[f["file"] for _, f in FILES])
def test_a_fascias_lettering_faces_the_street(family, f):
    """M12: every sign face winds towards the street (-Z in the GLB), so the shader's names show (half the premises fronts' had
    turned to the wall)."""
    gltf, binary = raw.read(MODELS / f"{f['file']}.glb")
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            pos = raw.accessor(gltf, binary, p["attributes"]["POSITION"])
            col = raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3]
            tri = raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)
            sign = tri[(np.abs(col[tri[:, 0]] - SIGN) < .004).all(1)]
            normal = np.cross(pos[sign[:, 1]] - pos[sign[:, 0]], pos[sign[:, 2]] - pos[sign[:, 0]])
            assert (normal[:, 2] < 0).all(), f"{(normal[:, 2] >= 0).sum()} sign triangles face the wall"


PUB_FRONTS = {"baker-tiled-public-house", "oxford-oxblood-tavern"}   # LondonFacades.PubFront


def test_only_a_pub_front_reads_the_pub_names():
    """Wave G: in a family whose fronts carry lettering, only the pub fronts take the sign atlas's pub block (0); the others read
    their trade's block (StoneArch's marylebone-venetian and baker-arch read the fashion block, 32), so no untraded or plain-shop
    unit reads a pub's name."""
    for family in KIT["families"]:
        lettered = [f for f in family["files"] if (np.abs(bay(f["file"])[1] - SIGN) < .004).all(1).any()]
        if lettered:
            assert [f["file"] for f in family["files"] if f["sign_base"] == 0 and f["file"] not in PUB_FRONTS] == [], family["bay"]


# frontages.FINISH's glazing and window-dressing finishes: Bay.front() faces only, each a lone plane the street must see.
GLAZING = {name: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) for name, c in (
    (name, np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])) for name, h in (
        ("glass", "7193a6"), ("glasshi", "a8c1c9"), ("glasslo", "526b7e"), ("room-pane", "7d99a7"), ("display", "dca06a"),
        ("displayhi", "f6cb82"), ("displaylo", "a47463"), ("display-room", "d7a375"), ("interior", "d39a61"), ("menu", "ebdbae")))}


@pytest.mark.parametrize("family,f", FILES, ids=[f["file"] for _, f in FILES])
def test_glazing_faces_the_street(family, f):
    """wave G: every pane, display and interior plane winds towards the street (-Z in the GLB). The pre-M12 elevations' lone panes
    had let the normal recalculation turn about a third of them to the wall, where back-face culling hid them from the street."""
    gltf, binary = raw.read(MODELS / f"{f['file']}.glb")
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            pos = raw.accessor(gltf, binary, p["attributes"]["POSITION"])
            col = raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3]
            tri = raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)
            for name, rgb in GLAZING.items():
                pane = tri[(np.abs(col[tri[:, 0]] - rgb) < .004).all(1)]
                normal = np.cross(pos[pane[:, 1]] - pos[pane[:, 0]], pos[pane[:, 2]] - pos[pane[:, 0]])
                assert (normal[:, 2] < 0).all(), f"{(normal[:, 2] >= 0).sum()} {name} triangles face the wall"


# The elevations whose shop windows hold a department store's display (frontages.py Bay.fashion).
FASHION = ["orchard-stone", "oxford-brick", "oxford-glass", "oxford-arcade", "oxford-smoked-glass", "oxford-ionic-store"]


def display_props(name):
    """{slot code: the GLB positions of its triangles' corners} of an elevation's display props: TEXCOORD_1.y = code / 256 (under
    0.25, off the room panes' 0.72 finish), code = 1 + 8 * slot + the mask of the states it shows in (frontages.gdshader)."""
    gltf, binary = raw.read(MODELS / f"{name}.glb")
    found = {}
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            pos = raw.accessor(gltf, binary, p["attributes"]["POSITION"])
            uv = raw.accessor(gltf, binary, p["attributes"]["TEXCOORD_1"])
            tri = raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)
            prop = (uv[tri[:, 0], 1] < .25) & (np.abs(uv[tri[:, 0], 0] - .72) > .01)
            for t in tri[prop]:
                found.setdefault(int(round(uv[t[0], 1] * 256)), []).extend(pos[t])
    return {code: np.array(points) for code, points in found.items()}


@pytest.mark.parametrize("name", FASHION)
def test_a_department_store_window_dresses_its_bays_differently(name):
    """wave G (fix-selfridges-fascias): the windows held the same three boards, stretched to the window, in every bay. Now each of
    a window's three slots shows a different prop (or none) in at least two of the three states the shader rolls per bay."""
    props = display_props(name)
    assert props, "no display props"
    slots = {}
    for code in props:
        slot, mask = divmod(code - 1, 8)
        assert 1 <= mask <= 7, code
        slots.setdefault(slot, []).append(mask)
    assert len(slots) >= 3
    for slot, masks in slots.items():
        shown = [frozenset(m for m in masks if m >> state & 1) for state in range(3)]
        assert len(set(shown)) >= 2, f"slot {slot} looks the same in every bay"
        assert all(len(s) <= 1 for s in shown), f"slot {slot} shows two props at once"


@pytest.mark.parametrize("name", FASHION)
def test_display_figures_stand_life_size_whatever_the_window(name):
    """wave G: a figure (a side slot's first state) is 1.74 m from its feet to its head in every window, tall or wide."""
    figures = [points for code, points in display_props(name).items() if (code - 1) % 8 == 1 and (code - 1) // 8 % 3 != 1]
    assert figures
    for points in figures:
        assert np.ptp(points[:, 1]) == pytest.approx(1.74, abs=.02)
        assert np.ptp(points[:, 0]) < .5, "one figure, not stretched along the window"


WAVE = '''
MODELS = {"zz-a": lambda: west_house("brick", 2), "zz-b": lambda: west_house("terra", 2), "zz-c": lambda: west_house("stock", 3),
          "zz-d": lambda: west_house("cream", 4)}
FAMILIES = {"ZzHouse": [(n, 8) for n in MODELS]}
OWN_ROOFS = {"ZzHouse"}
'''


def test_wave_modules_merge(blender_run, tmp_path):
    """collect() adds each _frontages_<wave>.py; a repeated model or family name raises. (Blender: frontages imports bpy.)"""
    (tmp_path / "_frontages_zz.py").write_text("from frontages import west_house\n" + WAVE, encoding="utf-8")
    (tmp_path / "_frontages_zzz.py").write_text("from frontages import west_house\n" + WAVE.replace('"zz-a"', '"acton-gable"')
                                                .replace("ZzHouse", "Zzz"), encoding="utf-8")
    out = blender_run(f'''
import frontages
from pathlib import Path
base, fams, own = frontages.collect(Path({str(tmp_path / "base")!r}))
assert not any(n.startswith("zz-") for n in base) and "ZzHouse" not in fams
(Path({str(tmp_path)!r}) / "_frontages_zzz.py").rename(Path({str(tmp_path)!r}) / "zzz.txt")
models, fams, own = frontages.collect(Path({str(tmp_path)!r}))
assert {{"zz-a", "zz-b", "zz-c", "zz-d"}} <= models.keys() and len(fams["ZzHouse"]) == 4 and "ZzHouse" in own
assert "WestHouse" in fams and "ZzHouse" not in frontages.FAMILIES
(Path({str(tmp_path)!r}) / "zzz.txt").rename(Path({str(tmp_path)!r}) / "_frontages_zzz.py")
try:
    frontages.collect(Path({str(tmp_path)!r}))
    raise SystemExit("no ValueError")
except ValueError as e:
    assert "acton-gable" in str(e), e
print("@@ok")
''')
    assert "@@ok" in out


def test_a_wave_module_repeating_a_family_raises(blender_run, tmp_path):
    (tmp_path / "_frontages_zz.py").write_text("from frontages import west_house\n" + WAVE.replace("ZzHouse", "WestHouse"), encoding="utf-8")
    assert "duplicate frontage family 'WestHouse'" in blender_run(f"import frontages\nfrom pathlib import Path\ntry:\n    frontages.collect(Path({str(tmp_path)!r}))\nexcept ValueError as e:\n    print(e)")
