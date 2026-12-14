# W1 Real lettering: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the 3x5 stroke font and Blender's built-in font with real OFL typefaces in every landmark that carries
lettering, and add an automated readability check.

**Architecture:** A shared Blender helper, `tools/assets/_lettering.py`, turns text set in an OFL font into extruded,
flat-faceted mesh. It has the same positional signature as the old `district_landmarks.inscription`, so callers change
only their import and font. Every inscription it builds is logged to `build/lettering/<script>.jsonl`. A pytest reads the
logs and checks glyphs, cap height and letter gaps at 10 m. A Blender sheet renders each inscription face-on at 10 m and
30 m for review by eye.

**Tech Stack:** headless Blender 5.3 (bpy text curves) through `tools/assets/build_assets.py`; pytest in the worldbuild
venv; Godot 4.7.2 only for the credits screen.

**Spec:** `docs/superpowers/specs/2026-12-14-london-recognisability-design.md` (W1), with its index
`docs/superpowers/plans/2026-12-14-recognisability-00-index.md` (shared contract 1).

## Global Constraints

- Fonts: OFL only. Font files go in `game/assets/fonts/` with an OFL licence file each, credited in SOURCES.md. No TfL
  Johnston or lookalikes of trademarked faces.
- **Contract 1, verbatim:**
  - `inscription(m, words, width, y, z, color, x=0, font="roman", cap=None)`;
  - `font` is `"roman"` (inscriptional serif) or `"sans"` (humanist signage); `cap` is the cap height in metres, None
    meaning fit to `width`;
  - `FONT_FILES: dict[str, Path]` points to files in `game/assets/fonts/`;
  - `district_landmarks.inscription` re-exports it.
- Art bible (`docs/art/art-bible.md`):
  - flat-shaded facets; bevels are single facets, never rounded;
  - vertex colour through `KitMesh` colours, no textures;
  - each script's triangle budget is still asserted by `KitMesh.finish`.
- QA gate: no new defects beyond `tools/assets/qa_allowlist.json`. Lower an entry when an asset improves; never raise one.
- Anti-goals: no badly spaced, misspelled or too-thin lettering, and no real shop or brand names (content/urban
  SOURCES.md: "No real shop, chain, hotel or bank name"). The reference app's name never appears.
- Use a worktree on branch `feat/w1-lettering` from `release-1.4`, under `.git/wt/w1-lettering`. Use the primary
  checkout's venv (`D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe`, below `$py`) and its `$env:GODOT`.

## Review Focus

1. **A character the font lacks** (e.g. `’` or `É` added later): the build must fail naming the text and character, not
   ship a gap. Task 1's `test_outline_rejects_unknown_characters` pins this.
2. **Long text in a narrow band** ("VICTORIA PALACE" on a small canopy): the text must shrink to fit the width, never
   overrun the fascia. Task 1's `test_fit_never_exceeds_width` pins this.
3. **Text facing the wrong way or mirrored:** it must face -Y (the street) and read left to right. Task 1's
   `test_inscription_faces_the_street` pins the helper. The DOWNING STREET plate's caller-side turn,
   `(x, y) -> (-y, x)`, is a proper rotation that keeps that, and Task 3 Step 6 checks it by eye.
4. **Triangle budgets:** `quadrant-north` (14,864 of 15,000) and `bank-of-england` (18,456 of 20,000) have little
   headroom; the build must not silently drop lettering. Task 3 measures it and raises only those budgets, by at most
   1,500.
5. **Admiralty Arch's floating islands:** its flat bronze letters are counted in its 242 floating parts. The new letters
   must not raise that. Task 4 embeds them and lowers the allowance.

## Font choice (decided here; Task 2's sheet may swap within the candidates)

| Family | Default (committed) | Candidate | Source (raw GitHub, `google/fonts` main) |
|---|---|---|---|
| `roman` | Cinzel (variable, default instance wght 400) → `game/assets/fonts/Cinzel.ttf` | Cormorant SC SemiBold | `ofl/cinzel/Cinzel%5Bwght%5D.ttf`, `ofl/cinzel/OFL.txt`; `ofl/cormorantsc/CormorantSC-SemiBold.ttf`, `ofl/cormorantsc/OFL.txt` |
| `sans` | Fira Sans SemiBold → `game/assets/fonts/FiraSans-SemiBold.ttf` | Source Sans 3 (variable) | `ofl/firasans/FiraSans-SemiBold.ttf`, `ofl/firasans/OFL.txt`; `ofl/sourcesans3/SourceSans3%5Bwght%5D.ttf`, `ofl/sourcesans3/OFL.txt` |

- **URLs:** every one was checked live on 2026-12-14 (HTTP 200). Prefix each with
  `https://raw.githubusercontent.com/google/fonts/main/`.
- **Rejected:**
  - EB Garamond SC: its small capitals need the OpenType `smcp` feature, which Blender text ignores.
  - Nunito, already in the repo: its rounded terminals read as game UI, not architecture.
  - Cabin: drawn after Johnston and Gill, a lookalike risk.

## Font per inscription (decided here)

| Text (call site) | font | Note |
|---|---|---|
| `ACTON TOWN HALL` (district_landmarks.py:230) | roman | |
| `"10"` (district_landmarks.py:264) | roman | |
| `BANK OF ENGLAND` (civic.py:550) | roman | |
| Admiralty Arch dedication (admiralty.py:483-497) | roman | through `outline`, Task 4 |
| Theatre canopies via `THEATRES` (district_landmarks.py:104, :210) | sans | |
| `EALING COMMON`, `BUSH MARKET`, `BARKERS`, `OXFORD STREET` (canopy calls :214, :240, :248) | sans | |
| `NEW SCOTLAND YARD` (:300) | sans | |
| `DOWNING STREET` (:419) | sans | |
| `VICTORIA` (civic.py:843) | sans | |
| `QUADRANT_SIGNS` (civic.py:617-623) | sans | replaced with trade names, see Task 3 |

**Out of scope:** `street_kit.py` `GLYPHS` (TSRGD speed-limit figures drawn to the diagram), `vehicles.py` (the bus
blind's dot matrix is authentic), `urban.py` `lettering` (the K6 kiosk's "TELEPHONE" is 3 cm tall on a medium prop with
a 2,500-triangle budget), and `frontage_signs.py` (already Nunito, a texture).

---

## Parallelism

- Task 1 comes first.
- Then **Tasks 2, 3 and 4 run in parallel**, each in its own worktree branched from Task 1's commit. They touch disjoint
  files, except `qa_allowlist.json` (Task 4 only) and `build_assets.py` (Task 2 only).
- Task 5 runs after all three merge into `feat/w1-lettering`.

### Task 1: Fonts and the lettering helper

**Files:**
- Create: `tools/assets/_lettering.py`, `tools/assets/tests/test_lettering.py`
- Create: `game/assets/fonts/Cinzel.ttf`, `game/assets/fonts/Cinzel-OFL.txt`, `game/assets/fonts/FiraSans-SemiBold.ttf`,
  `game/assets/fonts/FiraSans-OFL.txt`
- Create (gitignored, for Task 2): `build/fonts-candidates/CormorantSC-SemiBold.ttf`,
  `build/fonts-candidates/SourceSans3.ttf`

**Interfaces:**
- Produces, in `tools/assets/_lettering.py` (bpy imported inside functions, so pytest can import the constants):
  - `FONT_FILES: dict[str, Path]`: `{"roman": .../Cinzel.ttf, "sans": .../FiraSans-SemiBold.ttf}`
  - `LICENCES: dict[str, Path]`: `{"roman": .../Cinzel-OFL.txt, "sans": .../FiraSans-OFL.txt}`
  - `CHARSET: frozenset[str]` = A-Z, 0-9, space, `& . , ' -`
  - `TRACKING: dict[str, float]` = `{"roman": 1.12, "sans": 1.04}` (Blender `space_character`)
  - `PX_PER_M(d: float) -> float` = `1920 / (2 * d * tan(radians(35)))` (a 1920-px, 70-degree view; 137.1 at 10 m)
  - `font_data(font: str) -> bpy.types.VectorFont`: loads `FONT_FILES[font]` once per process.
  - `outline(text: str, font: str, cap: float, depth: float, log: bool = True) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]], float, float]`
    returns `(verts, faces, width, min_gap)`. Local frame: x is the reading direction, centred on 0; y is up, with the
    cap height centred on 0; z runs from -depth/2 (back) to +depth/2 (front); depth 0 gives a flat outline. `width` is
    the set line's width and `min_gap` the smallest gap between neighbouring glyphs' x-extents, both in metres.
    - It raises `ValueError(f"{text!r}: {ch!r} ...")` for a character outside `CHARSET`, or one whose glyph gives no
      geometry.
    - Curve settings: `resolution_u = 2`, no bevel, `space_character = TRACKING[font]`. The font size is scaled so the
      evaluated "H" is `cap` tall.
    - When `log` is true, it appends `{"script", "text", "font", "cap", "width", "min_gap"}` as one JSON line to
      `build/lettering/<main script stem>.jsonl`. The file is truncated on the first logged call in each process. Fitting
      loops call it with `log=False` and log only the final setting.
  - `inscription(m, words, width, y, z, color, x=0, font="roman", cap=None) -> None` (contract 1):
    - Adds the text to KitMesh `m` with `m.add(verts, faces, color)`.
    - The front face is at `y - .04` (facing -Y, toward the street) and the back at `y + .03`, embedded in the fascia as
      the stroke slabs were. The text is centred on `x` and its cap height on `z`.
    - `cap=None` keeps the old fascia sizes: `cap = 4 * min(width / (3.7 * len(words)), .24)`. Then, in every case, `cap`
      shrinks until the set width is at most `width`: one `log=False` measure, then scale by `width / measured`. The
      final call logs.

- [ ] **Step 1: Fetch the fonts.** `curl -fL -o` each URL in the font table:
  - the two defaults and their OFL.txt into `game/assets/fonts/` under the names above;
  - the two candidates into `build/fonts-candidates/`.

  Check that each `.ttf` starts with bytes `00 01 00 00` and each licence file contains "SIL Open Font License".

- [ ] **Step 2: Write the failing tests** in `tools/assets/tests/test_lettering.py`. The first two are pure Python; the
  rest read the jsonl logs and skip when `build/lettering/` is empty.

```python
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

def test_logged_inscriptions_read_at_10m(logged):          # logged: every jsonl record; skip if none
    for r in logged:
        assert r["font"] in _lettering.FONT_FILES and set(r["text"]) <= _lettering.CHARSET, r
        assert r["cap"] * _lettering.PX_PER_M(10) >= 10, r          # cap height at least 10 px at 10 m
        assert r["min_gap"] * _lettering.PX_PER_M(10) >= 1, r       # letters never merge at 10 m

def test_outline_rejects_unknown_characters(blender_run):  # runs a 5-line bpy snippet in headless Blender
    out = blender_run("import _lettering as L\ntry:\n L.outline('CAFÉ','sans',.3,.05)\nexcept ValueError as e: print('@@',e)")
    assert "@@" in out and "É" in out

def test_fit_never_exceeds_width(blender_run):
    out = blender_run("import _lettering as L, bpy\n"
                      "from urban import KitMesh\nm=KitMesh()\n"
                      "L.inscription(m,'VICTORIA PALACE',2.0,0,1,'white',font='sans')\n"
                      "xs=[v[0] for v in m.verts]\nprint('@@',max(xs)-min(xs))")
    assert float(out.split("@@")[1].split()[0]) <= 2.0 + 1e-6

def test_inscription_faces_the_street(blender_run):
    # FACING_SNIPPET builds 'ACTON' with inscription into a KitMesh, finishes it, and prints the normal of the
    # largest-area polygon (the letters' front must be (0, -1, 0)), then the centre x of the 'A' island and the 'N' island
    # (they must rise left to right as read from -Y).
    nx, ny, nz, xa, xn = map(float, blender_run(FACING_SNIPPET).split("@@")[1].split())
    assert ny < -.99 and xa < xn
```

  - `blender_run(code) -> str` is a fixture in the same file. It writes the code to a temp `.py` with
    `sys.path.insert(0, "tools/assets")` prepended, runs
    `blender -b --factory-startup --python-exit-code 1 --python <it>` (path from `$BLENDER` or `build_assets.BLENDER`),
    and returns stdout. It skips when Blender is missing.
  - Snippets set `urban.COLORS["white"]` and `urban.MATERIALS[False]` (`make_material`) before using `KitMesh`. A
    snippet logs to `build/lettering/<temp stem>.jsonl`; the fixture deletes that file afterwards.

- [ ] **Step 3: Run them to see them fail.** Run `& $py -m pytest tools/assets/tests/test_lettering.py -q`. Expected:
  FAIL with `ModuleNotFoundError: _lettering` (and test_stroke_font_is_gone fails).

- [ ] **Step 4: Implement `tools/assets/_lettering.py`** to the Interfaces above. Build the geometry from a FONT curve:
  set `extrude = depth / 2`, then `bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))`, then free the object,
  mesh and curve. `min_gap` is taken from the mesh's connected islands (a glyph with a counter is one island), sorted by
  min x: the smallest `next.min_x - this.max_x`. Overlapping glyphs give a negative gap, which the 10 m test fails.
  Mapping into `inscription`:
  `(lx, ly, lz) -> (x + lx, y - .005 - lz, z + ly)` with `depth = .07`. This is a proper rotation, so the front faces
  -Y with winding unchanged.

- [ ] **Step 5: Leave test_stroke_font_is_gone failing** for now; Task 3 makes it pass. Run
  `& $py -m pytest tools/assets/tests/test_lettering.py -q -k "not stroke_font"`. Expected: PASS, with the log tests
  skipped.

- [ ] **Step 6: Commit.**

```bash
git add tools/assets/_lettering.py tools/assets/tests/test_lettering.py game/assets/fonts/Cinzel.ttf game/assets/fonts/Cinzel-OFL.txt game/assets/fonts/FiraSans-SemiBold.ttf game/assets/fonts/FiraSans-OFL.txt
git commit -m "feat(assets): set landmark lettering in OFL fonts through one helper"
```

### Task 2: Lettering review sheet and the font comparison (parallel with 3 and 4)

**Files:**
- Create: `tools/assets/lettering_sheet.py`
- Modify: `tools/assets/build_assets.py` (`HELPERS` gains `"lettering_sheet"`; the sheets step also runs the lettering
  sheet)
- Modify: `tools/assets/tests/test_build_assets.py`

**Interfaces:**
- Consumes: `_lettering.outline` (with `log=False`), `PX_PER_M`, `FONT_FILES`, `font_data`.
- Produces:
  - **CLI:** `blender -b --factory-startup --python-exit-code 1 --python tools/assets/lettering_sheet.py -- <out dir> <jsonl> [...]`
    writes `<out dir>/lettering--<script>.png` per jsonl.
  - **Comparison mode:** `-- <out dir> --compare <ttf> [...]` writes `<out dir>/lettering--compare.png`. It sets a fixed
    sample in each font, roman or sans by the file name's table row: "ANNO DECIMO EDWARDI SEPTIMI REGIS",
    "ACTON TOWN HALL", "BANK OF ENGLAND", "VICTORIA PALACE", "OXFORD STREET", "10".
- **Sheet layout:** each inscription is set at its logged `cap` and `font` (with `log=False`), flat light cream on
  dark slate (the PALETTE's `white`/`slate`). It is rendered face-on with an orthographic camera at `PX_PER_M(10)` and
  `PX_PER_M(30)` pixels per metre, the two strips side by side, labelled with text, font, cap and min_gap. Rows are
  stacked; the canvas is at most 2048 px wide (rows wider than that scale down, and the label says so).

- [ ] **Step 1: Write the failing test** in `test_build_assets.py`:

```python
def test_lettering_sheet_is_a_helper_not_an_asset():
    assert "lettering_sheet" in ba.HELPERS and "lettering_sheet" not in ba.scripts()
```

- [ ] **Step 2: Run** `& $py -m pytest tools/assets/tests/test_build_assets.py -q -k lettering`. Expected: FAIL.

- [ ] **Step 3: Implement** `lettering_sheet.py` (EEVEE, the same `linear`/`material` approach as `review_sheet.py`).
  In `build_assets.main`, after the review sheets, when `a.sheets` and `build/lettering/*.jsonl` exist, run it with
  `log=logs / "lettering.log"`. A failure appends `"lettering sheet failed"`.

- [ ] **Step 4: Run** `& $py -m pytest tools/assets/tests/test_build_assets.py -q`. Expected: PASS.

- [ ] **Step 5: Compare the fonts.** Run the comparison over the four fonts (the two defaults in `game/assets/fonts/`
  and the two candidates in `build/fonts-candidates/`). Look at `build/asset-review/lettering--compare.png`.
  - **Keep the default** unless a candidate is clearly more legible at 30 m and closer to London's carved and cast
    lettering.
  - **To swap:** replace the file and its OFL text in `game/assets/fonts/`, then change `FONT_FILES`/`LICENCES` and
    the fixed name in the font table of this plan's Task 5 SOURCES text.
  - Record the choice and one line on why in the commit message.

- [ ] **Step 6: Commit.**

```bash
git add tools/assets/lettering_sheet.py tools/assets/build_assets.py tools/assets/tests/test_build_assets.py
git commit -m "feat(assets): render every inscription at 10 m and 30 m for review"
```

### Task 3: District and civic landmarks (parallel with 2 and 4)

**Files:**
- Modify: `tools/assets/district_landmarks.py` (delete `LETTERS` and `inscription` at :30-58; add
  `from _lettering import inscription`; pass `font="sans"` at the sans call sites in the font table; `canopy` gains a
  `font="sans"` passthrough)
- Modify: `tools/assets/civic.py` (the three `from district_landmarks import ... inscription` lines at :480, :628 and
  :758 import `inscription` from `_lettering`; `font="sans"` for `VICTORIA` and the quadrant signs; `QUADRANT_SIGNS`
  values)
- Modify: `tools/assets/city_landmarks.py` (`bank-of-england`'s budget only if Step 5 needs it)
- Modify: `tools/assets/tests/test_lettering.py` (add the expected-inscriptions test)
- Rebuild: `game/assets/models/landmarks/*.glb` written by `district_landmarks` and `city_landmarks`

**Interfaces:**
- Consumes: `_lettering.inscription` (Task 1).
- Produces: rebuilt GLBs, and the logs `build/lettering/district_landmarks.jsonl` and
  `build/lettering/city_landmarks.jsonl`.

- [ ] **Step 1: Write the failing test.** In `test_lettering.py`, add:

```python
EXPECTED = {"ACTON TOWN HALL", "10", "NEW SCOTLAND YARD", "DOWNING STREET", "EMPIRE", "RICHMOND", "VICTORIA PALACE",
            "CORONET", "OLYMPIC", "APOLLO", "EALING COMMON", "BUSH MARKET", "BARKERS", "OXFORD STREET", "VICTORIA",
            "BANK OF ENGLAND", "SPORTSWEAR", "PERFUMERS", "TAILORS", "FRAGRANCE", "SPORTS", "LEATHER GOODS",
            "TEA MERCHANTS"}

def test_every_landmark_inscription_is_set(logged):
    assert EXPECTED <= {r["text"] for r in logged}
```

- [ ] **Step 2: Replace the quadrant signs** with trade names, not real brands:
  - `quadrant-air` `(0,1)`: `"SPORTSWEAR"`
  - `quadrant-victory` `(0,1)`: `"PERFUMERS"`, `(2,3)`: `"TAILORS"`
  - `quadrant-north` `(5,1)`: `"FRAGRANCE"`
  - `quadrant-piccadilly` `(3,1)`: `"SPORTS"`
  - `quadrant-return` `(1,1)`: `"LEATHER GOODS"`, `(1,4)`: `"TEA MERCHANTS"`

- [ ] **Step 3: Switch the imports and fonts** as listed in Files.

- [ ] **Step 4: Rebuild.** Run `& $py tools/assets/build_assets.py district_landmarks city_landmarks`. Expected:
  `[build] ... ok`, the QA gate passes, and `[done] OK`.

- [ ] **Step 5: Fix any budget overrun.** If an `AssertionError` from `KitMesh.finish` names a model over budget, raise
  only that model's budget by the overrun rounded up to 500, at most +1,500:
  - in district_landmarks' `__main__`, the `budget = ...` line, as a per-name entry like the
    `foreign-office`/`defence-main` one;
  - in `city_landmarks.main`, a per-name budget for `bank-of-england`.

  If the overrun is more than 1,500, lower `outline`'s `resolution_u` to 1 for that call (an extra
  `resolution: int = 2` keyword on `outline` and `inscription`) instead.

- [ ] **Step 6: Check by eye.** Open `build/asset-review/landmarks--acton-town-hall.png`, `...--bank-of-england.png`
  and `...--victoria-palace.png`, and `lettering--district_landmarks.png` (once Task 2 has merged). The text should be
  spelled right, spaced evenly and sit within its fascia.

- [ ] **Step 7: Run the tests.** Run `& $py -m pytest tools/assets/tests -q`. Expected: PASS, including
  `test_stroke_font_is_gone`, `test_every_landmark_inscription_is_set`,
  `test_nine_landmarks.py` and `test_city_landmarks.py`.

- [ ] **Step 8: Commit.**

```bash
git add tools/assets/district_landmarks.py tools/assets/civic.py tools/assets/city_landmarks.py tools/assets/tests/test_lettering.py game/assets/models/landmarks/
git commit -m "feat(assets): letter the district and civic landmarks in Cinzel and Fira Sans"
```

### Task 4: Admiralty Arch dedication (parallel with 2 and 3)

**Files:**
- Modify: `tools/assets/admiralty.py:483-497` (the `attic` dedication loop)
- Modify: `tools/assets/qa_allowlist.json` (the `admiralty-arch.glb` entry, lowered only)
- Modify: `tools/assets/tests/test_admiralty.py`
- Rebuild: `game/assets/models/landmarks/admiralty-arch.glb`

**Interfaces:**
- Consumes: `_lettering.outline(text, "roman", cap, depth)` (Task 1).

- [ ] **Step 1: Record the old span.** Before changing anything, record the x-span of each old line by adding a
  temporary print of `min`/`max` of `11.9 + v.co.x * 1.43` per line. Run
  `blender -b --factory-startup --python-exit-code 1 --python tools/assets/admiralty.py` and note the two spans in the
  test. Remove the print.

- [ ] **Step 2: Write the failing test** in `test_admiralty.py`:

```python
def test_dedication_is_set_in_the_roman_face_within_the_old_span(logged_admiralty):   # reads build/lettering/admiralty.jsonl
    lines = {r["text"]: r for r in logged_admiralty}
    assert set(lines) == {"ANNO DECIMO EDWARDI SEPTIMI REGIS", "VICTORIAE REGINAE CIVES GRATISSIMI MDCCCCX"}
    for text, span in OLD_SPANS.items():          # the two spans measured in Step 1
        assert lines[text]["font"] == "roman" and lines[text]["width"] <= span + 1e-6
```

- [ ] **Step 3: Replace the curve block** with `verts, faces, width, _ = outline(line, "roman", cap, .035)`:
  - `cap` starts at 0.48 m. Measure with `log=False`, scale by `min(1, OLD_SPAN[line] / width)`, then make the final
    logged call. Never stretch x alone.
  - Mapping: `(*face(11.9 + lx, 1, ATTIC_FACE - .02 + (lz + .0175)), z + ly)`. The back sits 2 cm inside the attic and
    the front stands 1.5 cm proud, so the letters are no longer floating islands.
  - Keep `tuple(reversed(p))` for each face if the winding test in `test_admiralty.py` and the QA gate's inside-out
    count say so.

- [ ] **Step 4: Rebuild.** Run `& $py tools/assets/build_assets.py admiralty`. Expected: `verify()` passes (18,000 to
  50,000 triangles) and the QA gate passes. If floating, z-fighting or error counts fell, run
  `& $py tools/assets/build_assets.py --no-build --glb game/assets/models/landmarks/admiralty-arch.glb --update-allowlist`
  and check that the diff only lowers numbers.

- [ ] **Step 5: Run** `& $py -m pytest tools/assets/tests/test_admiralty.py -q`. Expected: PASS.

- [ ] **Step 6: Commit.**

```bash
git add tools/assets/admiralty.py tools/assets/qa_allowlist.json tools/assets/tests/test_admiralty.py game/assets/models/landmarks/admiralty-arch.glb
git commit -m "feat(assets): cut Admiralty Arch's dedication in Cinzel"
```

### Task 5: Credits, sources and an in-game check (after 2-4 merge)

**Files:**
- Modify: `game/scripts/Main.cs:548` (credits)
- Modify: `game/assets/SOURCES.md` (font entries), `content/landmarks/SOURCES.md` (a lettering paragraph), `README.md`
  (third-party row)
- Create: the Godot `.import` files for the two new TTFs (from `--import`)

- [ ] **Step 1: Update the credits text in `Main.cs`.** Replace the Nunito font line with
  `"\n\nFONTS: Nunito (HUD), Cinzel and Fira Sans (landmark lettering), SIL Open Font License 1.1\n"`, followed by each of
  `res://assets/fonts/OFL.txt`, `Cinzel-OFL.txt` and `FiraSans-OFL.txt` read with `Godot.FileAccess.GetFileAsString`.

- [ ] **Step 2: Update the docs.**
  - In `game/assets/SOURCES.md`, add one bullet per font after the HUD font: name, licence, copyright line from its
    OFL.txt, and source URL. Add: "used as glyph outlines converted to mesh in the landmark GLBs; the font files ship
    for the licence".
  - In `content/landmarks/SOURCES.md`, add a short paragraph: lettering set by `tools/assets/_lettering.py` in Cinzel
    (carved and cast inscriptions) and Fira Sans SemiBold (signage); the quadrant fascias read trade names, not real
    shops.
  - In `README.md`, the third-party row "and the Nunito font" becomes "and the Nunito, Cinzel and Fira Sans fonts".

- [ ] **Step 3: Build.** Run `& $env:GODOT --headless --path game --import`, then `dotnet build OpenBike.sln`.
  Expected: 0 warnings and 0 errors.

- [ ] **Step 4: Rebuild all assets.** Run the full `& $py tools/assets/build_assets.py`. Expected: `[done] OK`, with the
  lettering sheets in `build/asset-review/`.

- [ ] **Step 5: Check in game.** Use the ride harness flags in `RideScene.cs`'s header (`--route <id> --sim
  --shots-at-m <m> --shots-dir $env:TEMP/ob-w1 --rides-dir $env:TEMP/ob-rides --settings-path
  $env:TEMP/ob-w1/settings.json`).
  - Take captures 40 m before Acton Town Hall on `ealing-broadway-trafalgar-square` and before Admiralty Arch on
    `hyde-park-corner-charing-cross`.
  - The distance for each is the route's along-distance nearest the landmark's site (`districts.json` and
    `heritage.json`), minus 40.
  - Check the lettering reads from the saddle. Add both captures to the owner's final-test list.

- [ ] **Step 6: Commit.**

```bash
git add game/scripts/Main.cs game/assets/SOURCES.md content/landmarks/SOURCES.md README.md game/assets/fonts/*.import
git commit -m "docs(assets): credit the landmark lettering fonts"
```
