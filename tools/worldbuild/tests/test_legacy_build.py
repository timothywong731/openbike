"""The M1 single-loop area must build byte-for-byte as before the network pipeline (the M1-M4 ride path reads it)."""
import hashlib
from pathlib import Path

import pytest

from worldbuild import build_area

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
# The pins also follow chunks.MIN_PIECE_M and tools/assets/regents_survey.json (read by pads.py for the terraces' pads): change either,
# re-pin, and say why on the line.
PINNED = {  # sha256 of the regents_park build at 8fc8cc9, before the network pipeline; changed on purpose since (each says why)
    "world.json": "227ac7814a3fb1e8a2db203fb0636fb2b561b3906f0ff3f4339b5e8aa6a62d36",   # M12: trees off drawn roads and walls; side streets (edges too) under the loop; terrain pads (heights by the terraces), padded at the second-pass survey (Doric Villa, 21-22 York Terrace East)
    "footpaths.json": "d0149f9e7f37d9d41cd6906f22c2472ccf1afdf1347391cf9bedbac1b646eb6c",   # M12 terrain pads: paths on the levelled aprons (second-pass survey)
    "lanes.json": "a06790366b97a3946007604b50ec34cf4bd416663b1051d9dd2327f7de9ce965",   # M12 terrain pads: Marylebone Road by Park Crescent
    "poi.json": "fd9c3b466adca0ab9155f06378218470485b5ad438f9e419b2a4c8d857c9a715",   # M12: the trees moved (tree clusters); terrain pads
    "terrain.r32": "d445d258fb7f4179e074aa237bf1914bd8d9fb124e6119c4a5d768dbc34c6b41",   # M12: terrain pads level the terraces' basement areas (second-pass survey)
    "landcover.u8": "4a8d3e1ab7d1aa884552913b3ab8b75551affda1c826f197d946a31a00a9f918",   # M12: paved highway areas are never grass
}


@pytest.mark.skipif(not (RAW / "osm_regents_park.json").exists() or not list((RAW / "lidar" / "dtm").glob("*.tif")),
                    reason="regents_park inputs not cached")
def test_regents_park_builds_exactly_as_before(tmp_path):
    build_area.build("regents_park", tmp_path)
    got = {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in PINNED}
    assert got == PINNED
