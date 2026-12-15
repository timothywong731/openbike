# London recognisability: programme index

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement each workstream plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Make London recognisable, per area. Real lettering, five new routes through a Palace hub, a gap and level
audit, multi-level structures, named landmarks plus local building types, and a roam mode with destination cards at
junctions.

**Spec:** `docs/superpowers/specs/2026-12-14-london-recognisability-design.md`. Read it before any plan.

## Plans

| Plan | Workstream | Branch | Base |
|---|---|---|---|
| `2026-12-14-recognisability-w1-lettering.md` | W1 real lettering | `feat/w1-lettering` | `release-1.4` |
| `2026-12-14-recognisability-w2-routes.md` | W2 Palace hub and five routes | `feat/w2-palace-hub`, `feat/w2-routes` | `release-1.4` |
| `2026-12-14-recognisability-w3-audit.md` | W3 gap and level audit | `feat/w3-audit` | `release-1.4` |
| `2026-12-14-recognisability-w4-levels.md` | W4 multi-level structures | `feat/w4-levels` | `release-1.4` (1.5 if late) |
| `2026-12-14-recognisability-w5-landmarks.md` | W5 landmarks and local types | `feat/w5-coverage`, then `feat/w5-wave-<route>` | `release-1.4` / `1.5` |
| `2026-12-14-recognisability-w6-roam.md` | W6 roam mode and destination cards | `feat/w6-roam`, `feat/w6-cameos` | `release-1.5` |

`release-1.4` is cut from `main` (0f060dd, v1.3.0) before Wave A starts. Each branch gets its own worktree under
`.git/wt/<branch-tail>`, as AGENTS.md describes.

## Task 0: performance baseline (before any other merge)

- [ ] Run `& $env:GODOT --path game -- --ride <route> --perf --perf-lap --settings-path $env:TEMP/ob-perf/settings.json
  --rides-dir $env:TEMP/ob-perf/rides` once per existing route, at the default graphics preset. That is 15 routes.
- [ ] Record mean FPS and 1%-low frame time per route in `docs/perf/1.3.0-baseline.md`, with the machine and GPU.
  Commit to `release-1.4`.
- [ ] **The bar every later plan uses** (superseded for 1.4 by the owner's graphics-first bar, `docs/perf/1.4.0-check.md`):
  every route, on the default preset for the machine's class (Ultra on a discrete GPU), no frame over 100 ms and a 1% low of at least 30 FPS.
  The 1.3.0 figures stay as a record; the old "within 5% of 1.3.0" bar no longer gates a release.

## Shared contracts (fixed here: plans consume them, never redefine them)

1. **Lettering (W1 produces; W5 and any landmark script consume).** `tools/assets/_lettering.py`:
   - `inscription(m, words, width, y, z, color, x=0, font="roman", cap=None)` has the same positional signature as today's
     `district_landmarks.inscription`, so callers change only their import.
   - `font` is `"roman"` (inscriptional serif) or `"sans"` (humanist signage). `cap` is the cap height in metres; None
     means fit to `width`.
   - `FONT_FILES: dict[str, Path]` points to files in `game/assets/fonts/` (OFL, with an OFL licence file each).
   - `district_landmarks.inscription` re-exports it, so the old import path keeps working.
2. **Audit output (W3 produces; W4 and W5 consume).**
   - `build/audit/<route-id>.csv` columns: `route,along_m,e,n,kind,severity,detail,live_url`.
   - `kind` is `empty_frontage`, `deck` or `sunken`; `severity` is 1-3, 3 the worst.
   - `build/audit/<route-id>.md` is the human summary. The CLI is
     `python -m worldbuild.audit_route <route-id> [--area london_p1]`.
3. **Levels layer (W4 produces).** `game/world_data/london_p1/levels.json`:
   `{"attribution":[...],"decks":[...],"stairs":[...],"sunken":[...]}`, all in BNG. Optional to the game; required by
   `build.ps1`. Core reader: `OpenBike.Core.World.LevelsData`.
4. **Coverage (W5 produces).** The CLI is `python -m worldbuild.coverage [--route <id>] [--json]`. Per route it reports
   footprints within 15 m and 30 m, split into `named`, `local_type` and `generic`, plus named landmarks per km. Its rules
   are the spec's.
5. **Destinations (W6 creates; W5 appends one entry per new named landmark).** `game/assets/manifest/destinations.json`:
   - shape: `{"destinations":[{"id","name","e","n","importance":1|2|3,"cameo":"res://assets/cameos/<id>.webp"|null}]}`.
   - The Core reader is `OpenBike.Core.World.Destinations`.
   - W6 seeds it from the existing heritage landmarks and area centres.
6. **Google is look-only.** Always open it through `tools/worldbuild/worldbuild/london_live.py`. Never save Google output;
   SOURCES.md says "consulted for comparison only".
7. **Rides.** New routes are `[[rides]]` with `pins` in `tools/worldbuild/areas/london_p1.toml`. The Palace hub branch
   removes the Spur Road, Queen's Gardens and Horse Guards Road `avoid` entries.

## Waves (dispatch every plan in a wave in parallel, each in its own worktree)

- **Wave A** (no dependencies):
  - Task 0;
  - W1 all;
  - W2 Palace hub, plus routes R4 and R5 (west, independent of the Palace);
  - W3 all;
  - W6 core: destinations, the graph ranking and roam mode with text-only cards.
- **Wave B:**
  - W2 routes R1-R3, after the Palace hub merges;
  - W4, after W3 merges (Canary Wharf first);
  - W5 coverage tool and the first waves (Albert Bridge, Barnes, Richmond), after W1 merges.
- **Wave C:**
  - the remaining W5 waves (Albert Hall, Ealing run, R1-R5), after W2 routes and W3;
  - W6 cameo cards, after W5's first waves have added destinations.
- **Release:** `release-1.4` takes Task 0, W1, W2, W3, W6 core and as many W4/W5 parts as are ready. The rest go to 1.5.
  Each release follows AGENTS.md: a lane check without `-NoLaneCheck`, the MSI and the tag.

## Known merge seams

- `src/OpenBike.Core/World/NearbySite.cs`: the W2 Palace hub edits `MallWidth`/`MallLaneMarks`; W5 waves add `ReplacedBy`
  arms. Merge W2 first.
- `tools/worldbuild/areas/london_p1.toml`: W2 (rides, avoids) and W4 (the levels layer switch, if any). Separate hunks.
- `build.ps1`: W4 adds `levels.json` to the required layers. Nothing else touches it.
- `tools/assets/district_landmarks.py`: W1 replaces `LETTERS`/`inscription`. W5 waves start after W1 merges.
