"""One headless entry point for the game's assets: build, QA, review sheets and tests (art bible section 8).

Run from the repository root with the worldbuild venv's Python (it has pytest and numpy):

  python tools/assets/build_assets.py                       every asset script, then QA, review sheets and the asset tests
  python tools/assets/build_assets.py urban mall_lamp       a named subset (script names, without .py)
  python tools/assets/build_assets.py --no-build --glb game/assets/models/urban/park-bench.glb    QA and a sheet for given GLBs
  python tools/assets/build_assets.py --no-build --all-glbs --no-sheets                           QA every shipped GLB

Options: --no-build, --no-qa, --no-sheets, --no-tests; --glb PATH ... (check these GLBs as well); --all-glbs (QA every GLB under
game/assets/models, not only the ones just built); --update-allowlist (record the checked GLBs' QA counts as their allowance);
--review-dir DIR (default build/asset-review); --blender EXE; --python EXE (default: the `python` on PATH).

Each script that uses bpy (itself or through a tools/assets module it imports) runs in its own `blender -b --factory-startup
--python-exit-code 1`; the others (frontage_signs, surface_detail: textures, no bpy) run in --python, which must have Pillow, as
Blender's own Python has none. Logs in build/asset-logs/<script>.log; the GLBs a script wrote are the ones under game/assets/models
modified since it started. QA runs the vendored qa_check on every GLB in one Blender
(qa_batch.py) and gates floating parts, inside-out parts, z-fighting pairs and qa_check's error count against
tools/assets/qa_allowlist.json: a GLB missing from the list is allowed none, so every new asset must pass qa_check outright; the list
records the known counts of older assets, and a count above its allowance fails. Review sheets: review_sheet.py, and
lettering_sheet.py for the inscriptions logged in build/lettering/*.jsonl. Exit 1 when a script, the QA gate, the sheets or the
tests fail.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "tools/assets"
MODELS = ROOT / "game/assets/models"
ALLOWLIST = HERE / "qa_allowlist.json"
BLENDER = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
# Not asset builds: helpers, the QA and review tools, this file.
HELPERS = {"build_assets", "glb_inspect", "qa_check", "qa_import", "qa_batch", "review_sheet", "lettering_sheet", "turntable",
           "civic", "london_landmarks"}   # london_landmarks: only the facade helpers horse_guards.py imports since M11
# Asset scripts that need inputs outside the repository: run by hand (see each script's docstring).
EXTERNAL = {"people": "needs Kenney's Animated Characters pack unzipped (CC0): run it by hand, see its docstring"}
METRICS = ("floating", "inside_out", "zfighting", "error_count")   # error_count: every qa_check error (winding, degenerate faces...)


def scripts():
    """Every asset script, by name: tools/assets/*.py that is not a helper, a private module or external."""
    return sorted(p.stem for p in HERE.glob("*.py") if p.stem not in HELPERS and p.stem not in EXTERNAL and not p.stem.startswith("_"))


def uses_blender(name, seen=None):
    """Does tools/assets/<name>.py need Blender: does it import bpy, bmesh or mathutils, itself or through a module of tools/assets?"""
    seen = seen if seen is not None else set()
    seen.add(name)
    imports = re.findall(r"^\s*(?:from|import)\s+(\w+)", (HERE / f"{name}.py").read_text(encoding="utf-8"), re.M)
    return any(m in ("bpy", "bmesh", "mathutils") or m not in seen and (HERE / f"{m}.py").exists() and uses_blender(m, seen)
               for m in imports)


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def blender(exe, script, *args, log=None):
    cmd = [exe, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)] + (["--", *args] if args else [])
    with open(log, "w", encoding="utf-8") if log else open(os.devnull, "w") as out:
        return subprocess.run(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT).returncode


def build(exe, python, name, logs):
    """Run one asset script, in Blender if it needs it, else in python; (ok, the GLBs it wrote, seconds)."""
    start = time.time()
    if uses_blender(name):
        code = blender(exe, HERE / f"{name}.py", log=logs / f"{name}.log")
    else:
        with open(logs / f"{name}.log", "w", encoding="utf-8") as out:
            code = subprocess.run([python, str(HERE / f"{name}.py")], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT).returncode
    built = sorted(rel(p) for p in MODELS.rglob("*.glb") if p.stat().st_mtime >= start - 1)
    return code == 0, built, time.time() - start


def gate(results, allow):
    """The QA failures: a GLB that could not be checked, or whose floating / inside-out / z-fighting / error count is above its
    allowance (none for a GLB the allow-list does not name)."""
    failures = []
    for glb, r in sorted(results.items()):
        if "error" in r:
            failures.append(f"{glb}: QA could not run ({r['error']})")
            continue
        limit = allow.get(glb, {})
        for metric in METRICS:
            if r[metric] > limit.get(metric, 0):
                failures.append(f"{glb}: {r[metric]} {metric.replace('_', ' ')} (allowed {limit.get(metric, 0)})")
    return failures


def qa(exe, glbs, logs):
    with tempfile.TemporaryDirectory() as tmp:
        listing, out = Path(tmp, "glbs.json"), Path(tmp, "qa.json")
        listing.write_text(json.dumps(glbs), encoding="utf-8")
        blender(exe, HERE / "qa_batch.py", str(listing), str(out), log=logs / "qa.log")
        found = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    return {glb: found.get(glb, {"pass": False, "error": "no result (see build/asset-logs/qa.log)"}) for glb in glbs}


def load_allowlist():
    return json.loads(ALLOWLIST.read_text(encoding="utf-8"))["glbs"] if ALLOWLIST.exists() else {}


def save_allowlist(allow):
    note = ("Known QA counts of assets made before the asset pipeline v2 (build_assets.py --update-allowlist). A new asset is allowed "
            "none; lower a count when an asset is fixed, never raise one to let a regression through.")
    rows = ",\n".join(f"  {json.dumps(k)}: {json.dumps(allow[k])}" for k in sorted(allow))   # one GLB a line: reviewable diffs
    ALLOWLIST.write_text(f'{{\n "note": {json.dumps(note)},\n "glbs": {{\n{rows}\n }}\n}}\n', encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("scripts", nargs="*", help="asset scripts to build (default: all)")
    for flag in ("build", "qa", "sheets", "tests"):
        p.add_argument(f"--no-{flag}", dest=flag, action="store_false")
    p.add_argument("--glb", nargs="*", default=[])
    p.add_argument("--all-glbs", action="store_true")
    p.add_argument("--update-allowlist", action="store_true")
    p.add_argument("--review-dir", default=str(ROOT / "build/asset-review"))
    p.add_argument("--blender", default=os.environ.get("BLENDER", BLENDER))
    p.add_argument("--python", default=shutil.which("python") or sys.executable, help="for the scripts without bpy (needs Pillow)")
    a = p.parse_args(argv)
    logs = ROOT / "build/asset-logs"
    logs.mkdir(parents=True, exist_ok=True)
    unknown = [s for s in a.scripts if s not in scripts() and s not in EXTERNAL]
    if unknown:
        sys.exit(f"unknown asset script(s): {unknown}; known: {scripts()}")
    failed, glbs = [], [rel(g) for g in a.glb]
    if a.build:
        for name in a.scripts or scripts():
            if name in EXTERNAL:
                print(f"[build] {name}: skipped, {EXTERNAL[name]}")
                continue
            ok, built, secs = build(a.blender, a.python, name, logs)
            print(f"[build] {name}: {'ok' if ok else 'FAILED'} in {secs:.0f} s, {len(built)} GLB(s) (log build/asset-logs/{name}.log)")
            if not ok:
                failed.append(f"{name}.py failed")
            glbs += built
    checked = sorted(rel(g) for g in MODELS.rglob("*.glb")) if a.all_glbs else sorted(set(glbs))
    if a.qa and checked:
        results = qa(a.blender, checked, logs)
        for glb, r in results.items():
            print(f"[qa] {glb}: " + (r.get("error") or f"{r['tris']} tris, floating {r['floating']}, inside-out {r['inside_out']}, "
                                                         f"z-fighting {r['zfighting']}, errors {r['error_count']} {r['errors'][:2]}"))
        allow = load_allowlist()
        if a.update_allowlist:
            for glb, r in results.items():
                if "error" not in r:
                    counts = {m: r[m] for m in METRICS if r[m]}
                    allow.pop(glb, None)
                    if counts:
                        allow[glb] = counts
            save_allowlist(allow)
            print(f"[qa] allow-list updated: {len(allow)} GLB(s) with known counts")
        problems = gate(results, allow)
        for f in problems:
            print("[qa] FAIL " + f)
        failed += problems
    sheets = sorted(set(glbs)) if not a.all_glbs else checked
    if a.sheets and sheets:
        Path(a.review_dir).mkdir(parents=True, exist_ok=True)
        code = blender(a.blender, HERE / "review_sheet.py", a.review_dir, *sheets, log=logs / "review.log")
        print(f"[review] {len(sheets)} sheet(s) in {a.review_dir}" + ("" if code == 0 else " FAILED (build/asset-logs/review.log)"))
        if code:
            failed.append("review sheets failed")
    lettering = sorted(str(p) for p in (ROOT / "build/lettering").glob("*.jsonl"))
    if a.sheets and lettering:
        Path(a.review_dir).mkdir(parents=True, exist_ok=True)
        code = blender(a.blender, HERE / "lettering_sheet.py", a.review_dir, *lettering, log=logs / "lettering.log")
        print(f"[lettering] {len(lettering)} sheet(s) in {a.review_dir}"
              + ("" if code == 0 else " FAILED (build/asset-logs/lettering.log)"))
        if code:
            failed.append("lettering sheet failed")
    if a.tests:
        code = subprocess.run([sys.executable, "-m", "pytest", "tools/assets/tests", "-q"], cwd=ROOT).returncode
        if code:
            failed.append("asset tests failed")
    print("[done] " + ("OK" if not failed else f"{len(failed)} failure(s)"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
