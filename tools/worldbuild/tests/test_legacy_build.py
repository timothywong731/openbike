"""The M1 single-loop area must build byte-for-byte as before the network pipeline (the M1-M4 ride path reads it)."""
import hashlib
from pathlib import Path

import pytest

from worldbuild import build_area

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
# The pins also follow chunks.MIN_PIECE_M and tools/assets/regents_survey.json (read by pads.py for the terraces' pads): change either,
# re-pin, and say why on the line.
PINNED = {  # sha256 of the regents_park build at 8fc8cc9, before the network pipeline; changed on purpose since (each says why)
    "world.json": "7d50c341415f3cd2414ec04f563b1a5a627d1c13dfc12e9397439b81db984368",   # M12: trees off drawn roads and walls; side streets (edges too) under the loop; terrain pads (heights by the terraces), padded at the second-pass survey (Doric Villa, 21-22 York Terrace East); wave G: real OSM trees step out at any depth, building=no and low buildings, garden railings seen from the loop
    "footpaths.json": "d0149f9e7f37d9d41cd6906f22c2472ccf1afdf1347391cf9bedbac1b646eb6c",   # M12 terrain pads: paths on the levelled aprons (second-pass survey)
    "lanes.json": "a06790366b97a3946007604b50ec34cf4bd416663b1051d9dd2327f7de9ce965",   # M12 terrain pads: Marylebone Road by Park Crescent
    "poi.json": "d9bbc40621586cd3606983de293e6df2dbad11baa373dc3eed59e1e69e32ab74",   # M12: the trees moved (tree clusters); terrain pads; wave G: the stepped trees (tree clusters)
    "terrain.r32": "d445d258fb7f4179e074aa237bf1914bd8d9fb124e6119c4a5d768dbc34c6b41",   # M12: terrain pads level the terraces' basement areas (second-pass survey)
    "landcover.u8": "92c2ca4e37a96724daab7e4bd52e170552ed899b941574ea6dcfe989ed01ad10",   # M12: paved highway areas are never grass; wave G: a tunnel paints no road
}


@pytest.mark.skipif(not (RAW / "osm_regents_park.json").exists() or not list((RAW / "lidar" / "dtm").glob("*.tif")),
                    reason="regents_park inputs not cached")
def test_regents_park_builds_exactly_as_before(tmp_path):
    build_area.build("regents_park", tmp_path)
    got = {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in PINNED}
    assert got == PINNED
