"""The extra London sites share a single world frame with the ride and their distant meshes."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/assets"))
import glb_inspect
import _glb_helpers

ASSETS = ROOT / "game/assets"
SITES = {m["name"]: m for m in json.loads((ASSETS / "manifest/heritage.json").read_text())["assets"]}

# Origin on the mapped footprint or bridge axis, highest point in m OD.
SURVEY = {
    "one-canada-square": (537550, 180303.7, 244.5),
    "eight-canada-square": (537693.1, 180363.3, 210.5),
    "newfoundland": (537165.7, 180216.3, 226),
    "one-park-drive": (537868.1, 180017, 212),
    "royal-albert-hall": (526604.2, 179583, 64.8),
    "great-pagoda": (518469.9, 176077.3, 57.15),
    "palm-house": (518655.6, 176948.2, 25.28),
    "richmond-gate-lodge": (518490.6, 173703.9, 51.45),
    "hammersmith-bridge": (522974, 178095, 24.79),
    "albert-bridge": (527401, 177511, 33.59),
    "adams-plaza": (537560, 180376, 20.16),
    "station-clocks": (537538, 180156, 11.2),
    "bank-street-quay": (537335, 180152, 12.1),
    "churchill-quay": (537852, 180222, 11.94),
    "cabot-fountain": (537313, 180339, 17.61),
}


WHARF = json.loads((ROOT / "tools/assets/wharf_survey.json").read_bytes())
PLOTS = json.loads((ROOT / "tools/assets/wharf_plots.json").read_bytes())
GLAZED_ROOFS = {name for name, _, kind, *_ in PLOTS.values() if kind in ("vault", "shell", "arcade", "lattice")}
SURVEY.update({name: (*WHARF[key]["site"], roof) for key, (name, roof, *_) in PLOTS.items()})


DISTRICTS = json.loads((ROOT / "tools/assets/districts.json").read_bytes())


@pytest.mark.parametrize("name", [*SURVEY, *DISTRICTS])
def test_footprint_height_finish_and_lods(name):
    plot = DISTRICTS.get(name)
    if plot:
        e, n = plot["site"]
    else:
        e, n, h = SURVEY[name]
    assert SITES[name]["site"] == {"e": e, "n": n}
    assert SITES[name]["kit_only"] and SITES[name]["lod1"]
    extents = []
    counts = []
    for suffix, budget in [("", 15000), ("-lod1", 4000)]:
        path = ASSETS / "models/landmarks" / (name + suffix + ".glb")
        gltf, _ = _glb_helpers.read(path)
        assert all("COLOR_0" in p["attributes"] for m in gltf["meshes"] for p in m["primitives"])
        mesh = glb_inspect.combine(glb_inspect.load(path))
        counts.append(len(mesh.faces))
        assert counts[-1] <= budget
        v = mesh.vertices
        assert np.isfinite(v).all()
        # The roof datum is the surface of the glass. The ribs above it have up to .34 m radius.
        if plot:
            assert min(v[:, 1]) <= plot["ground"]
            assert max(v[:, 1]) >= plot["eaves"] - .3
            # Ground plan may have projecting porches, steps or a marquee.
            for east, north in plot["outline"]:
                assert np.min(np.hypot(v[:, 0] - east, v[:, 2] + north)) < .03
        else:
            assert max(v[:, 1]) == pytest.approx(h, abs=.35 if name in GLAZED_ROOFS else .1)
        extents.append(np.stack([v.min(axis=0), v.max(axis=0)]))
    assert counts[1] < counts[0]
    np.testing.assert_allclose(*extents, atol=.55)
