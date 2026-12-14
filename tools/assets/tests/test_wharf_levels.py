"""Canary Wharf's sunken plazas and raised walkway (tools/assets/wharf_levels.json, written by _wharf_levels_survey.py)."""
import json
from pathlib import Path

import pytest
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
SITES = json.loads((HERE.parent / "wharf_levels.json").read_text(encoding="utf-8"))["sites"]


def test_survey_has_the_four_sites_at_plausible_levels():
    s = SITES
    assert set(s) == {"adams-plaza", "canada-square-link", "jubilee-place", "crossrail-place-edge"}
    assert s["adams-plaza"]["street"] - s["adams-plaza"]["floor"] >= 3.0          # sunken: a storey or more below the upper level
    # the open DTM shows Jubilee Plaza 2.4-2.5 m below the street, and the Jubilee Place mall is underground
    assert s["jubilee-place"]["street"] - s["jubilee-place"]["floor"] >= 2.0
    link = s["canada-square-link"]["deck"]
    assert len(link) >= 10 and all(p[2] - s["canada-square-link"]["floor"] >= 4.0 for p in link)   # raised: clear of the ground


def test_every_site_has_an_osm_outline_and_levels():
    for name, site in SITES.items():
        assert site["osm"] and len(site["outline"]) >= 4, name
        assert -5 < site["floor"] <= site["street"] < 30, name


def survey():
    return SITES


@pytest.mark.parametrize("name", ["adams-plaza", "jubilee-place"])
def test_sunken_piece_floor_sits_at_the_survey_floor(name, glb_bounds):
    s = survey()[name]
    lo, hi = glb_bounds(name)                     # _glb_helpers: world-space AABB in metres OD
    assert abs(lo.z - (s["floor"] - .3)) < .4     # floor slab 0.3 m thick, on the surveyed floor
    assert abs(hi.z - (s["street"] + 1.1)) < .3   # balustrade top 1.1 m over the upper level


def test_link_shell_follows_the_dsm_profile(glb_bounds):
    # The DSM samples are the top of Adams Plaza Bridge's covered shell (OSM covered=yes): its south end lands on Canada Square at
    # 9.6 m OD, 3 m under them, so the deck runs 3.1 m below the profile and the shell's ridge follows it.
    d = survey()["canada-square-link"]["deck"]
    lo, hi = glb_bounds("canada-square-link")
    assert hi.z == pytest.approx(max(p[2] for p in d), abs=.4)
    assert lo.z < survey()["canada-square-link"]["floor"] + 1      # piers reach the plaza


def test_link_profile_has_no_end_spikes():
    h = [p[2] for p in survey()["canada-square-link"]["deck"]]
    assert all(abs(a - b) < 1 for a, b in zip(h, h[1:]))
    assert max(h) < 15                                              # the 16.4 m end sample touched Crossrail Place's roof


@pytest.mark.parametrize("name", sorted(SITES))
def test_piece_is_sited_at_its_outline_centroid(name):
    site = next(a["site"] for a in json.loads((HERE.parents[2] / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))["assets"]
                if a["name"] == name)
    c = Polygon(survey()[name]["outline"]).centroid
    assert (site["e"], site["n"]) == pytest.approx((c.x, c.y), abs=.01)
