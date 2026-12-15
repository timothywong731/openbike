"""The sound effects and the music are part of the game and live in the repository as plain files (README, Licence; owner's decision
of 2026-12-11), so a fresh clone builds a game with all its sounds. Every sound effect is credited in game/assets/SOURCES.md."""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
AUDIO = (".wav", ".mp3", ".ogg")


def tracked(prefix):
    try:
        out = subprocess.run(["git", "ls-files", prefix], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return [f for f in out.splitlines() if f.lower().endswith(AUDIO)]


def test_the_sound_effects_and_music_are_tracked():
    assert len(tracked("game/assets/sfx")) >= 40
    assert len(tracked("game/assets/music")) >= 10


def test_every_sound_effect_is_credited():
    sources = (ROOT / "game" / "assets" / "SOURCES.md").read_text(encoding="utf-8")
    missing = [f for f in tracked("game/assets/sfx") if f"`{Path(f).stem}`" not in sources]
    assert missing == []


def test_area_music_folders_are_mapped_areas_with_prompts():
    import json, tomllib
    music = ROOT / "game" / "assets" / "music"
    areas = {a["id"] for a in json.loads((music / "areas.json").read_text(encoding="utf-8"))["areas"]}
    with open(ROOT / "tools" / "sfx" / "music.toml", "rb") as f:
        prompts = {(t["area"], t["title"]) for t in tomllib.load(f)["track"]}
    tracks = [f for f in tracked("game/assets/music") if f.count("/") == 4]
    assert tracks, "no area music tracked"
    for f in tracks:
        area, title = Path(f).parent.name, Path(f).stem
        assert area in areas and (area, title) in prompts, f
        assert f.endswith(".ogg"), f
