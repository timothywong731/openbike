"""The M1 single-loop area must build byte-for-byte as before the network pipeline (the M1-M4 ride path reads it)."""
import hashlib
from pathlib import Path

import pytest

from worldbuild import build_area

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
# The pins also follow chunks.MIN_PIECE_M and tools/assets/regents_survey.json (read by pads.py for the terraces' pads): change either,
# re-pin, and say why on the line.
PINNED = {  # sha256 of the regents_park build at 8fc8cc9, before the network pipeline; changed on purpose since (each says why)
    "world.json": "379d8520fb1b378558ab496b1d4dd565d14827f9603a5fe1fa4330a5f875871e",   # M12: trees off drawn roads and walls; side streets (edges too) under the loop; terrain pads (heights by the terraces), padded at the second-pass survey (Doric Villa, 21-22 York Terrace East); wave G: real OSM trees step out at any depth, building=no and low buildings, garden railings seen from the loop; highway areas are no streets; side streets ease to the network's height near where one meets it and the terrain beds them; pads blend by slope, one-sided at the fronts, never up a non-terrace wall (bases, railings, trees)
    "footpaths.json": "38facde65976cbd3a034e6bfe8e5358002ac2f737e9b6ecebf882c21435ec277",   # M12 terrain pads: paths on the levelled aprons (second-pass survey); wave G: the pads' new blend; 0.18 fix: no underground footway (1631 -> 1597 paths)
    "lanes.json": "4e85cc24b1c749b4b06d16de0766999b235547b4ab57e8a2a9b8aefb0cde92fe",   # M12 terrain pads: Marylebone Road by Park Crescent; wave G: the pad mound at Marylebone Road's kerb by Park Crescent is gone (3 ambient points, up to 0.39 m lower)
    "poi.json": "d9bbc40621586cd3606983de293e6df2dbad11baa373dc3eed59e1e69e32ab74",   # M12: the trees moved (tree clusters); terrain pads; wave G: the stepped trees (tree clusters); tree clusters off the changed side streets; pads
    "terrain.r32": "7c112fa815bc37a010fc1685ad029a2fd2516c1d8a2fdda4ab8ef355f32bb2f2",   # M12: terrain pads level the terraces' basement areas (second-pass survey); wave G: pads' slope blend and wall guard; the terrain beds the side streets (their ribbons' height, never raised on a pad nor within 2 m of a building); 0.18 fix: the bed raises only under a ribbon to 0.3 m past its kerb (43 040 cells lowered back, none raised)
    "landcover.u8": "d135a9e22b8664eb57588fd9d05720f088574a2da432a154e7d8c131c31b3188",   # M12: paved highway areas are never grass; wave G: a tunnel paints no road; grass islands of 4 cells or fewer ringed by road are road; a highway area's outline is no road ring
}


@pytest.mark.skipif(not (RAW / "osm_regents_park.json").exists() or not list((RAW / "lidar" / "dtm").glob("*.tif")),
                    reason="regents_park inputs not cached")
def test_regents_park_builds_exactly_as_before(tmp_path):
    build_area.build("regents_park", tmp_path)
    got = {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in PINNED}
    assert got == PINNED
