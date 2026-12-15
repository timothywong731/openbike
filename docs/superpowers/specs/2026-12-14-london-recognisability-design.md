# London recognisability programme: design

Date: 2026-12-14. Status: draft for the owner's approval (builder check done; owner answered: roam mode, Palace hub).

## Intent

A rider should know where they are in London. Each area should show its own character: Westminster's stone, Docklands'
towers and decks, Richmond's Georgian brick, Acton's high street. Today only 2.2% of the building footprints within 30 m of
a route are modelled landmarks: 142 of 6,408 (the measurement script is in "Measuring" below). Coverage is good round the
Royal Parks and Westminster and nearly absent on Richmond, Barnes, Albert Bridge, Albert Hall and the Ealing run (0.4-1.4%).
Elsewhere the world has empty stretches (Cable Street / CS3 near Shadwell), raised walkways and sunken plazas sitting on
the ground (Canary Wharf), and landmark lettering drawn in a 3x5 stroke font. The programme fixes all of these and adds
five routes and a destination picker at junctions.

## Goals

1. **Lettering.** Lettering on landmarks is set in real typefaces.
2. **Five new routes,** joined into the network graph.
3. **An audit per route** of empty stretches and level errors, against open data and a look-only check against Google.
4. **Multi-level structures where London has them:** raised walkways and decks, footbridges, sunken plazas and stairs.
5. **Landmark and character coverage (option C).** Named landmarks for recognition, plus local building types for the
   streets between them, the weakest routes first.
6. **Destination cards at junctions.** At each junction the prompt shows the best-known destinations each way, each on
   an illustrated card, and the rider can pick one.

## Non-goals

- New areas outside `london_p1`'s bbox (the five routes all fit inside it).
- Interiors.
- Riding on the raised walkways. They are scenery; the road graph stays at street level unless a route needs a bridge.
- Online features. The game stays offline.

## Anti-goals (a failure even if it works)

- Anything in the repo or build that is taken from Google: imagery, tiles, Places data, traced or measured shapes, or
  Google content fed into image generation.
- The reference app's name, trademarks, palette, font or icons. Its layout and flow are imitated; the look is OpenBike's
  own (Nunito, the HUD palette).
- Lettering that is badly spaced, misspelled or too thin to read at riding distance.
- Breaking the lane rule (`LaneCheck`), the asset QA gate or the 4 MB-per-statue and small-binary limits.
- Frame-rate regressions (my call on the bar):
  - **Baseline:** before W1, `--perf` runs every existing route at the default graphics preset on the owner's PC and
    records mean FPS and 1%-low frame time in `docs/perf/1.3.0-baseline.md`.
  - **Changed routes** must stay within 5% of both figures.
  - **New routes** must meet the worst existing route.

## Constraints

- **Google:** the owner authorises Street View, Places and Photorealistic 3D Tiles as a look-only reference, through
  `tools/worldbuild/worldbuild/london_live.py`, which keeps the key in `.env` and out of logs. They are used only to find
  and confirm problems ("a row of shops is missing here", "the walkway crosses about here").
  - Every committed shape, height and name comes from OSM (ODbL), EA LiDAR DSM/DTM (OGL v3), Historic England list
    entries, OS OpenData, or look-only CC photographs (Geograph, Wikimedia Commons, Mapillary).
  - SOURCES.md says "consulted for comparison only" where Google was looked at.
  - Nothing from Google is saved anywhere, including `data/raw/`.
- **Image generation:** Gemini or OpenAI, with `GEMINI_API_KEY` / `OPENAI_API_KEY` read from `.env` and never printed.
  - Inputs are only our own renders and our own prompts. No Google or third-party photos.
  - Outputs are recorded in `content/cameos/SOURCES.md` (model, date, prompt) and committed small: WebP at about 512 px,
    under 100 KB each.
- **Fonts:** OFL only. Font files go in `game/assets/fonts/` with their OFL.txt, credited in SOURCES.md.
- **Assets:** follow `docs/art/art-bible.md`: flat-shaded facets, vertex colour, one full-detail model per landmark.
- **Workflow:** each workstream ships on its own worktree branch into `release-1.4` (and later releases), as AGENTS.md
  describes.

## Approaches considered

- **A. Named landmarks only.** Best for recognition, but even 100 more models only lift the share to about 4%, and the
  streets between them stay generic.
- **B. Local building types only.** New frontage families and footprint-level kit models lift the share fast and give
  each district its character. On their own they make places feel right without making them recognisable.
- **C. Both (chosen by the owner).** Named landmarks first on the weakest routes for recognition; local types fill the
  streets between them.

The order and the destination picker were proposed and accepted. The alternatives to a junction picker were a free map
pick and the status quo of road-name arrows; the picker builds on the existing junction prompt.

## Workstreams, in order

### W1. Real lettering (first: small, and every later landmark depends on it)

- **Remove the stroke font.** Replace `LETTERS` / `inscription()` in `tools/assets/district_landmarks.py` with a shared
  helper (e.g. `tools/assets/_lettering.py`). It builds Blender text objects from an OFL font, converts them to mesh,
  extrudes them 2-4 cm, and bevels them only where the art bible's facet style allows.
- **Proportional layout:** kerning, tracking set for classical inscriptions (wide capitals), fit to a band width, and
  centring.
- **Two families to start:**
  - an inscriptional Roman serif for carved stone (candidates: Cinzel, Cormorant SC, EB Garamond SC);
  - a humanist sans for 20th-century signage. No TfL Johnston or lookalikes of trademarked faces.
- **Audit** every landmark script for lettering: `district_landmarks.py`, `admiralty.py` (Blender's built-in font),
  `civic.py`, `trafalgar.py`, `achilles_pedestal.py` and others found by grep. Rebuild the affected GLBs.
- **QA:** add a check to the asset QA review sheet that renders each inscription face-on at 10 m and 30 m equivalent.
  - The text must read, and its letters must not merge.
  - A test asserts every inscription string uses only glyphs the font has.

### W2. Five new routes

Waypoints from the owner's cycling directions, converted to BNG. The road choice is the builder's; it should follow those
directions and the existing roads. The names are working names.

| # | Working name | Waypoints (BNG E,N) | Character |
|---|---|---|---|
| R1 | Palace to Limehouse (CS3) | 529190,179763 → 530294,179675 → 533750,180701 → 536327,180799 | Westminster, Embankment, Tower Hill, Cable Street, Shadwell |
| R2 | Palace to Tottenham Court Road | 529191,179754 → 529903,179700 → 529976,180807 → 529822,181384 | Birdcage Walk, Parliament Sq, Whitehall, Trafalgar, Charing Cross Road |
| R3 | Battersea bridges to the Palace | 528588,177672 → 527496,177212 → 528538,178482 → 528795,178977 → 528925,179277 → 529195,179744 | Chelsea Bridge, Battersea Park, Albert Bridge, Pimlico, Victoria |
| R4 | Acton to Kew Bridge | 519163,179424 → 519739,180242 → 519203,178246 → 519014,177642 | Gunnersbury, Acton High Street, Chiswick, Kew Bridge |
| R5 | Acton to Hammersmith | 519163,179424 → 519739,180242 → 519607,178427 → 523311,178604 | Acton, Chiswick High Road, King Street, Hammersmith |

- **Build:** add `[[rides]]` entries with the waypoints as `pins`, routed automatically like `canary-wharf` (builder's
  check). Hand-chained `[[routes]]` are only for spots the router gets wrong. Rebuild with `./build.ps1 -World`.
- **Loops:** each route is a loop or an out-and-back, like the existing ones (out-and-back unless a natural loop exists
  within about 10% of the length).
- **Palace hub (owner's decision, 2a):** rework the authored Palace scene so Birdcage Walk, Spur Road, Buckingham Gate
  and Constitution Hill meet The Mall properly at the Queen Victoria Memorial.
  - Rework `palace.py`'s kerbs and forecourt paving, `NearbySite.MallWidth` / `MallLaneMarks` and `PalaceSite`'s kept
    ground.
  - Then remove the `avoid` entries for Spur Road, Queen's Gardens and Horse Guards Road from `london_p1.toml`.
  - The lane check must pass on every route through the Palace, the existing ones included.
  - This lands before the R1-R3 routes.
- **Joins:** R1/R2/R3 share the Palace node with each other and with `hyde-park-corner-charing-cross`. R4/R5 join the
  Ealing route at Acton.
- **Checks:** a lane check and a `--perf` run on each, and a junction-prompt check at every new node.

### W3. Gap and level audit (feeds W4 and W5)

`tools/worldbuild/audit_route.py <route>` writes `build/audit/<route>.md` and a CSV. Both are gitignored, working files
only. For every 25 m of a route it reports:

- **Empty frontage:** the DSM minus the DTM shows standing structure over 3 m within 40 m of the centreline where the game
  places no building, kit model or landmark (read from the chunk buildings and the manifests).
- **Level errors:** the DSM shows a deck or walkway, with ground clear under it, where the game has ground. The DTM shows
  ground metres below the street with stairs or ramps in OSM (`layer<0`, `highway=steps`, `man_made=bridge`,
  `bridge=yes` on footways, `indoor`/`level` tags), where the game has flat ground. Candidates are confirmed against OSM.
- **Look-only check:** the report lists the worst 20 locations, each with a `london_live.py` URL so a person can compare
  the scene in Street View or 3D Tiles. Nothing from that view is saved.
- **Sample locations the audit must catch:** Cable Street near Shadwell, the walkway between One and Five Canada Square,
  and Adams Plaza down to the Crossrail Place / Elizabeth line level.

### W4. Multi-level structures

- **Data:** `worldbuild` extracts the structure layers: OSM footways and areas with `bridge=yes`, `layer>0`,
  `highway=steps`, `man_made=bridge`, `layer<0` plazas, and building passages. The DSM gives deck heights, and the DTM the
  sunken floors. Output: `game/world_data/london_p1/levels.json`, an optional layer the game tolerates missing and
  `build.ps1` requires.
- **Game:** a `LevelsDressing` builds the elements.
  - Decks with parapets on piers, sized for clearance; stairs and escalator boxes; sunken plaza floors with retaining
    walls and balustrades.
  - Terrain cut-outs where a plaza sits below the street. Chunk terrain gets a hole mask or a lowered patch; the builder
    chooses, keeping heightmap seams clean.
- **Lane rule:** structures over a rideable road (footbridges) must clear the 2.3 m envelope with real clearance; the
  lane rule already allows anything above 2.3 m.
- **Order:** Canary Wharf first (the Canada Square walkways, Adams Plaza, Jubilee Place, the Crossrail Place roof garden
  edge), then the rest of the audit's list by severity.

### W5. Landmarks and local character (option C)

- **Waves by route,** weakest first: Albert Bridge, Barnes, Richmond, Albert Hall, Ealing run, then the new R1-R5.
- **Each wave picks:**
  - **Named landmarks,** 8-15 per route. Choose by Historic England grade I/II\* list entries within 30 m, then by
    prominence: what a local would name as "I'm at X". Places is used only to sanity-check that ranking by eye; no Places
    data is stored. Each uses the existing pattern: a per-area script, a `districts.json`-style entry, a `NearbySite`
    `ReplacedBy` mapping, SOURCES.md, a test against the OSM/DSM figures, and W1 lettering.
  - **Local types,** 2-4 per area: frontage families in `frontages.json` and footprint-level kit models for repeated
    building types. Examples: Chelsea red-brick mansion blocks, Richmond Georgian terraces, Barnes village shops,
    Kensington stucco, Docklands glass and steel towers, Cable Street Victorian terraces and railway viaduct arches. They
    are matched by area polygon plus OSM tags and LiDAR eaves.
  - **W3's empty-frontage findings** on that route, filled from OSM and LiDAR.
- **Targets per route:**
  - at least 10% of the footprints within 30 m covered by a named landmark or a local type;
  - at least one named landmark per km;
  - no empty-frontage finding left in the audit (or a written reason for it, e.g. the ground really is empty).
- **What counts as a local type (my call):**
  - A footprint drawn by a footprint-level kit model counts.
  - So does one styled by a district-specific frontage family, existing ones included (`acton-gable`, `holland-stucco`,
    …).
  - Generic families and style overrides such as plain brick do not.
  - `coverage.py` reports the three classes separately: named, local type and generic.
- **Measuring:** the coverage script (counting local-type matches as well) becomes `tools/worldbuild/coverage.py`, and its
  table goes in each release's notes.

### W6. Destination cards at junctions

- **Destinations:** the W5 named landmarks plus area centres (Trafalgar Square, Canary Wharf, Richmond Hill, …), listed in
  `game/assets/manifest/destinations.json` with name, BNG site, importance (1-3) and cameo file.
- **Graph:**
  - For each junction approach (node plus incoming edge), for each outgoing edge, find the destinations reachable through
    that edge. Use the shortest path in the road graph, keeping the destination where the path through this edge is the
    best or within 15% of it.
  - Rank by importance, then distance. Keep the top 1-2 per way, distinct across ways.
  - Precompute in `OpenBike.Core.World` at world load (the graph is small), cached per world-data hash, with unit tests on
    a fixture graph.
- **Roam mode (owner's decision, 1a):** a new ride type next to the route rides. In the start screen you pick a start
  node (any named destination), then ride with no fixed length.
  - At each junction the prompt shows one card per way: an image, the destination name and its distance. The rider picks
    with the existing turn input; the default is straight ahead.
  - Picking a destination sets a goal. The cursor then defaults each later turn along the shortest path to it until
    arrival, when a new set of choices appears. With no goal it keeps straight ahead.
  - The HUD shows distance and time only: no progress or elevation-to-go bar, no laps, no ghosts or bots. Saved rides and
    the FIT export work as today.
  - Off-route and "rejoin" don't apply in roam.
  - `NetworkCursor` gains a goal-driven mode beside its route-driven one. `RideSession` and the saved-ride format record
    the ride type.
- **Route rides:** the same cards show what lies along each way, display only. Turns, defaults and off-route behave as
  today. Races keep "Turns locked".
- **Cards:**
  - An in-game render of the destination from a scripted viewpoint (a `--cameo-shot` dev flag, like `--hud-shot`).
  - Then image-to-image with Gemini or OpenAI into one consistent painted style, with a fixed prompt and seed policy
    stored in `tools/cameos/`.
  - A person reviews each card; failures are regenerated or fall back to the plain render.
- **Look:** layout and flow follow the reference app's junction prompt (cards in a row above the arrows, the countdown
  bar). Palette, type and frame are OpenBike's.

## Measuring

The 2026-12-14 baseline script is in the session scratchpad. W5 commits it as `tools/worldbuild/coverage.py`. Its rules:

- **Landmark:** a footprint replaced by `NearbySite.ReplacedBy` (with its GLB present) or by `regents.json` `replaces`.
- **Unit:** OSM footprints within 15 m and 30 m of each route's edges.

## Checks by eye (my call)

- **Agents:** an agent may view Street View and 3D Tiles through `london_live.py` in its own context, to compare. Viewing
  is not saving; screenshots of Google content are never written to disk or committed.
- **Asset sheets:** agents review lettering and card sheets against the art bible as they go.
- **The owner:** checks everything, lettering, cards, levels and new landmarks, in the one consolidated final test, as
  the standing preference says. A tracked list is kept as for previous milestones.

## Left to the builder

- The exact road sequence for each new route, and whether each is a loop or out-and-back.
- Font choices within the OFL candidates, after a review sheet comparison.
- Terrain approach for sunken plazas (hole mask or lowered patch).
- Which named landmarks and local types each wave builds, within the targets.
- Cameo render viewpoints and the painted-style prompt, reviewed against the art bible.
- Splitting workstreams across releases (W1-W3 fit 1.4; W4-W6 likely 1.5 and later).
