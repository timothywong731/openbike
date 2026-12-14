"""Canary Wharf's sunken plazas and raised walkway (tools/assets/wharf_levels.json, written by _wharf_levels_survey.py)."""
import json
from pathlib import Path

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
