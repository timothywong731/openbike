"""Canary Wharf's sunken plazas and raised walkway (tools/assets/wharf_levels.json, written by _wharf_levels_survey.py)."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely import STRtree, points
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
    # balustrade top 1.1 m over the upper level: the street, or the cover bands' top where the ground beside the outline rises over it
    # (R16: Adams Plaza's south corners meet Canada Square at 9.66-9.69 m OD, the street's median is 9.28)
    upper = max(s["street"], max(max(c) for c in s["cover"]) + .05)
    assert s["street"] + 1.1 - .3 < hi.z < upper + 1.1 + .05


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


# The sunken outlines' corners (BNG, as surveyed): edge i runs from corner i to corner i + 1. The cover bands and their openings (Adams
# Plaza's stair bay, edge 5; Jubilee Place's flights, edges 0 and 17) are built by edge number, so a re-ordered survey must fail here.
CORNERS = {
    "adams-plaza": [(537573.6, 180348.0), (537583.6, 180422.6), (537547.4, 180427.5), (537536.9, 180352.6), (537547.0, 180351.2),
                    (537547.7, 180356.4), (537566.0, 180353.9), (537565.3, 180349.0)],
    "jubilee-place": [(537539.6, 180131.2), (537548.1, 180190.2), (537553.0, 180189.5), (537558.9, 180229.9), (537514.9, 180236.4),
                      (537512.2, 180218.4), (537510.6, 180214.1), (537508.3, 180210.3), (537503.7, 180205.6), (537499.9, 180203.4),
                      (537493.6, 180201.4), (537489.0, 180201.2), (537517.4, 180197.0), (537515.5, 180183.6), (537524.6, 180179.7),
                      (537520.5, 180147.9), (537510.2, 180147.2), (537508.7, 180136.5)],
}


@pytest.mark.parametrize("name", sorted(CORNERS))
def test_sunken_outline_keeps_its_edges(name):
    ring = survey()[name]["outline"]
    assert len(ring) == len(CORNERS[name])
    for i, corner in enumerate(CORNERS[name]):
        assert tuple(ring[i]) == pytest.approx(corner, abs=.5), (name, i)


def highest(triangles, xy):
    """The highest surface of the triangles over each point (x, y); -inf where none is."""
    (x0, y0), (x1, y1), (x2, y2) = (triangles[:, k, :2].T for k in range(3))
    t = triangles[np.abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) > 1e-6]      # walls have no area from above
    top = np.full(len(xy), -np.inf)
    hit, k = STRtree([Polygon(c[:, :2]) for c in t]).query(points(xy), predicate="intersects")
    a, b, c = t[k, 0], t[k, 1], t[k, 2]
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    la = ((b[:, 1] - c[:, 1]) * (xy[hit, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (xy[hit, 1] - c[:, 1])) / d
    lb = ((c[:, 1] - a[:, 1]) * (xy[hit, 0] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (xy[hit, 1] - c[:, 1])) / d
    np.maximum.at(top, hit, la * a[:, 2] + lb * b[:, 2] + (1 - la - lb) * c[:, 2])
    return top


@pytest.mark.parametrize("name", sorted(CORNERS))
def test_cover_spans_every_sunken_edge(name, glb_triangles):
    # R16: Task 3 levels the ground inside the outline with a hard edge on the game's 2 m grid, so it slopes across the outline within a
    # cell's diagonal. Solid cover (a wall, paving, a flight, the stair bay) stands over the floor from 2.83 m inside every edge to 2.83 m
    # outside it. No apron is clipped for a road: the nearest, Adams Plaza's on Canada Square, stays 3.5 m from North Colonnade.
    s = survey()[name]
    ring = np.array(s["outline"])
    tri = glb_triangles(name)
    for i, (a, b) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
        length = np.hypot(*(b - a))
        u = (b - a) / length
        t, d = (g.ravel() for g in np.meshgrid(np.arange(.25, length - .1, .5), np.linspace(-2.83, 2.83, 9)))
        xy = a + np.outer(t, u) + np.outer(d, [u[1], -u[0]])           # (u[1], -u[0]): outward of a ccw outline
        bare = highest(tri, xy) < s["floor"] + .12                       # nothing but the floor slab
        assert not bare.any(), (name, i, list(zip(t[bare].round(1), d[bare].round(2)))[:5])
