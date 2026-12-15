"""The abstract poster atlas (tools/assets/poster_atlas.py): its size, and that its generator holds no words to draw.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_poster_atlas.py
"""
import ast
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "tools/assets/poster_atlas.py"
ATLAS = ROOT / "game/assets/textures/street/poster-atlas.png"


def test_atlas_is_a_power_of_two_png():
    data = ATLAS.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
    w, h = struct.unpack(">II", data[16:24])
    assert w == h == 2048
    assert len(data) < 1_000_000, "keep committed binaries small"


def test_the_generator_has_no_word_list():
    """No font, no text drawing, and no string literal but colours, the output path and layout keys: nothing that could be a word
    on a poster (brief: no text, letters or logos)."""
    src = SOURCE.read_text(encoding="utf-8")
    assert "ImageFont" not in src and ".text(" not in src and "import string" not in src
    tree = ast.parse(src)
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    printed = {id(v) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for v in n.values}   # the f-string it prints
    strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and id(n) not in docs | printed}
    other = {s for s in strings if not re.fullmatch(r"#[0-9a-f]{6}", s)} - {
        "RGB", "__main__", "origin", "cell", "grid", "game/assets/textures/street/poster-atlas.png"}
    assert not other, other
