# Puts tools/assets on sys.path so tests can `import glb_inspect` from any cwd.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
