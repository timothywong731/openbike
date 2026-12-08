"""ElevenLabs' Sound Effects terms forbid making the takes available as isolated audio files, so git keeps every sound effect only
inside the encrypted content/sfx.7z (tools/sfx/README.md, "Masters"; build.ps1 -PackSfx). No plain audio file may be tracked again."""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
AUDIO = (".wav", ".mp3", ".ogg", ".flac", ".opus", ".m4a", ".aif", ".aiff")


def test_no_audio_file_is_tracked_in_plain():
    try:
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [f for f in files if f.lower().endswith(AUDIO)] == []


def test_the_sounds_are_in_the_encrypted_archive():
    assert (ROOT / "content" / "sfx.7z").stat().st_size > 1_000_000
