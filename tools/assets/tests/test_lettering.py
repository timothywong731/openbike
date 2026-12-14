"""Landmark lettering (tools/assets/_lettering.py): OFL fonts, the inscription helper, and the sizes every build logs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_lettering.py
The Blender tests skip without Blender; the log tests skip until a build has written build/lettering/*.jsonl.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

import _lettering
import build_assets

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "tools/assets"
LOGS = ROOT / "build/lettering"

# 'ACTON' through inscription, finished as a KitMesh (with a small base, as finish() needs one at z = 0): the normal of the
# largest polygon in the front plane (y - .04), then the centre x of the 'A' island and of the 'N' island.
FACING_SNIPPET = """\
import _lettering as L, urban
from urban import KitMesh
urban.COLORS["white"] = (1, 1, 1)
urban.MATERIALS[False] = urban.make_material("Test", .5, 0)
m = KitMesh()
L.inscription(m, "ACTON", 3.0, 0, 1, "white")
islands = L._islands(m.verts, m.faces)
m.box(0, 0, 0, .01, .01, .01, "white")
mesh = m.finish("acton", 100000).data
front = max((p for p in mesh.polygons if p.center.y < -.039), key=lambda p: p.area)
print("@@", *front.normal, sum(islands[0]) / 2, sum(islands[-1]) / 2)
"""


@pytest.fixture
def logged():
    records = [json.loads(line) for path in sorted(LOGS.glob("*.jsonl"))
               for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records:
        pytest.skip("no lettering logs: build a landmark script first (build/lettering/*.jsonl)")
    return records


@pytest.fixture
def blender_run(tmp_path):
    exe = os.environ.get("BLENDER", build_assets.BLENDER)
    if not Path(exe).exists():
        pytest.skip(f"Blender not found at {exe}")
    script = tmp_path / "lettering_snippet.py"

    def run(code):
        script.write_text(f"import sys\nsys.path.insert(0, {str(ASSETS)!r})\n{code}\n", encoding="utf-8")
        done = subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)],
                              cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace")
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout

    yield run
    (LOGS / f"{script.stem}.jsonl").unlink(missing_ok=True)


def test_fonts_are_present_and_ofl():
    for key in ("roman", "sans"):
        assert _lettering.FONT_FILES[key].read_bytes()[:4] == b"\x00\x01\x00\x00"
        assert "SIL Open Font License" in _lettering.LICENCES[key].read_text(encoding="utf-8")


def test_stroke_font_is_gone():
    src = (ASSETS / "district_landmarks.py").read_text(encoding="utf-8")
    civic = (ASSETS / "civic.py").read_text(encoding="utf-8")
    assert "LETTERS = {" not in src and "from _lettering import inscription" in src   # the re-export
    assert "from _lettering import inscription" in civic
    assert not re.search(r"from district_landmarks import [^\n]*\binscription\b", civic)


def test_logged_inscriptions_read_at_10m(logged):
    for r in logged:
        assert r["font"] in _lettering.FONT_FILES and set(r["text"]) <= _lettering.CHARSET, r
        assert r["cap"] * _lettering.PX_PER_M(10) >= 10, r          # cap height at least 10 px at 10 m
        assert r["min_gap"] * _lettering.PX_PER_M(10) >= 1, r       # letters never merge at 10 m


EXPECTED = {"ACTON TOWN HALL", "10", "NEW SCOTLAND YARD", "DOWNING STREET", "EMPIRE", "RICHMOND", "VICTORIA PALACE",
            "CORONET", "OLYMPIC", "APOLLO", "EALING COMMON", "BUSH MARKET", "BARKERS", "OXFORD STREET", "VICTORIA",
            "BANK OF ENGLAND", "SPORTSWEAR", "PERFUMERS", "TAILORS", "FRAGRANCE", "SPORTS", "LEATHER GOODS",
            "TEA MERCHANTS"}


def test_every_landmark_inscription_is_set(logged):
    assert EXPECTED <= {r["text"] for r in logged}


def test_outline_rejects_unknown_characters(blender_run):
    out = blender_run("import _lettering as L\ntry:\n L.outline('CAFÉ','sans',.3,.05)\nexcept ValueError as e: print('@@',e)")
    assert "@@" in out and "É" in out


def test_fit_never_exceeds_width(blender_run):
    out = blender_run("import _lettering as L, bpy\n"
                      "from urban import KitMesh\nm=KitMesh()\n"
                      "L.inscription(m,'VICTORIA PALACE',2.0,0,1,'white',font='sans')\n"
                      "xs=[v[0] for v in m.verts]\nprint('@@',max(xs)-min(xs))")
    assert float(out.split("@@")[1].split()[0]) <= 2.0 + 1e-6


def test_inscription_faces_the_street(blender_run):
    nx, ny, nz, xa, xn = map(float, blender_run(FACING_SNIPPET).split("@@")[1].splitlines()[0].split())
    assert ny < -.99 and xa < xn


def test_empty_text_has_no_glyphs():
    for text in ("", "  "):
        with pytest.raises(ValueError, match="no glyphs"):
            _lettering.outline(text, "sans", .3, .07)
    with pytest.raises(ValueError, match="no glyphs"):
        _lettering.inscription(None, "", 3.0, 0, 1, "white")


def test_diagonal_pairs_gap_is_measured_level(blender_run):
    # AV's nearest points sit at different heights: its whole-extent gap read 5.4 mm (0.74 px at 10 m) though it reads fine.
    # Squeezed until the glyphs meet, the letters still raise or report no gap.
    out = blender_run("import _lettering as L\n"
                      "for t in ('AV', 'WAVE'): print('@@', L.outline(t, 'sans', .3, .07, log=False)[3])\n"
                      "L.TRACKING['sans'] = .5\n"
                      "try: print('@@', L.outline('AV', 'sans', .3, .07, log=False)[3])\n"
                      "except ValueError as e: print('@@', -1, e)")
    av, wave, squeezed = (float(line.split()[0]) for line in out.split("@@")[1:])
    assert av * _lettering.PX_PER_M(10) >= 1 and wave * _lettering.PX_PER_M(10) >= 1, (av, wave)
    assert squeezed <= 0
