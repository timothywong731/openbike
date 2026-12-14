# Puts tools/assets on sys.path so tests can `import glb_inspect` from any cwd.
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


ASSETS = Path(__file__).resolve().parents[1]
ROOT = ASSETS.parents[1]


@pytest.fixture
def blender_run(tmp_path):
    """run(code): the snippet in headless Blender with tools/assets on sys.path; returns stdout. Skips without Blender."""
    import build_assets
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
    (ROOT / "build/lettering" / f"{script.stem}.jsonl").unlink(missing_ok=True)   # a snippet that letters writes a log
