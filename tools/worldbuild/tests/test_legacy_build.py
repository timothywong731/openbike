"""The M1 single-loop area must build byte-for-byte as before the network pipeline (the M1-M4 ride path reads it)."""
import hashlib
from pathlib import Path

import pytest

from worldbuild import build_area

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
# The pins also follow chunks.MIN_PIECE_M and tools/assets/regents_survey.json (read by pads.py for the terraces' pads): change either,
# re-pin, and say why on the line.
PINNED = {  # sha256 of the regents_park build at 8fc8cc9, before the network pipeline; changed on purpose since (each says why)
    "world.json": "112b7058a9da725375c84cb8e24607c356e7ce38186eba45f3538459975230a6",   # M12: trees off drawn roads and walls; side streets (edges too) under the loop; terrain pads (heights by the terraces), padded at the second-pass survey (Doric Villa, 21-22 York Terrace East); wave G: real OSM trees step out at any depth, building=no and low buildings, garden railings seen from the loop; highway areas are no streets; side streets ease to the network's height near where one meets it and the terrain beds them; pads blend by slope, one-sided at the fronts, never up a non-terrace wall (bases, railings, trees)
    "footpaths.json": "23a203b79d263f33eec88bb610f5e3f53d3299bff789ec0ee9828fde076ee833",   # M12 terrain pads: paths on the levelled aprons (second-pass survey); wave G: the pads' new blend
    "lanes.json": "4e85cc24b1c749b4b06d16de0766999b235547b4ab57e8a2a9b8aefb0cde92fe",   # M12 terrain pads: Marylebone Road by Park Crescent; wave G: the pad mound at Marylebone Road's kerb by Park Crescent is gone (3 ambient points, up to 0.39 m lower)
    "poi.json": "282abcc42fbb7af453efceae640f75bc7e8a98817389abcc1a3f168f24d3c7f4",   # M12: the trees moved (tree clusters); terrain pads; wave G: the stepped trees (tree clusters); tree clusters off the changed side streets; pads
    "terrain.r32": "94f231981f18062d5ad19ceb3c1bd70d3dd6959a2c75210782cc20e55bf4ef09",   # M12: terrain pads level the terraces' basement areas (second-pass survey); wave G: pads' slope blend and wall guard; the terrain beds the side streets (their ribbons' height, never raised on a pad nor within 2 m of a building)
    "landcover.u8": "3cf6bd078c8aeec4d44827b2aa18fa929e7fce19257f72e37945b8f87b71905d",   # M12: paved highway areas are never grass; wave G: a tunnel paints no road; grass islands of 4 cells or fewer ringed by road are road; a highway area's outline is no road ring
}


@pytest.mark.skipif(not (RAW / "osm_regents_park.json").exists() or not list((RAW / "lidar" / "dtm").glob("*.tif")),
                    reason="regents_park inputs not cached")
def test_regents_park_builds_exactly_as_before(tmp_path):
    build_area.build("regents_park", tmp_path)
    got = {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in PINNED}
    assert got == PINNED
