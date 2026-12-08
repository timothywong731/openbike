# Wave G: the frontage kit's existing families (track g-frontkit)

Base: main at e09ebd2 (0.17.0). Worktree .git/wt/g-frontkit, branch feat/g-frontkit. Scope: geometry and material fixes to the existing
frontage families in tools/assets/frontages.py (g-facades adds new families there, so edits stay in the existing builders and the
shared helpers), the shaders that draw them, and the smallest change in another track's file where a defect's root cause sits there.
Evidence: D:/Repositories/openbike-research/evidence/wave-g/g-frontkit/{before,after}.

Open on main (checked first): all four items. The glazing test below fails on 72 of the 77 elevations, the department-store windows
hold the same three boards in every bay, the side wall at rhp 8.4 km and the Northumberland Street panels show in the before captures.
The Marylebone item is a capture artefact (task 5): nothing to fix.

## Task 1: the unwelded pre-M12 elevations' glass faces the street
- Test first: test_frontages.test_glazing_faces_the_street (every elevation): every triangle in a glazing or window-dressing finish
  (glass, glasshi, glasslo, room-pane, display, displayhi, displaylo, display-room, interior, menu) winds towards the street (-Z in the
  GLB). Red on main: 72 elevations.
- Cause: Bay.front() adds lone planes; bmesh.recalc_face_normals gives a lone plane no outside, so it turns about a third of them to the
  wall, where the game's back-face culling hides them (M12 fixed the same for the fascia lettering only).
- Fix: Bay records the faces front() adds; finish_object turns each of them (as it did the lettering) to face +Y after the
  recalculation, welded or not. park-mansion's rustication grooves step back 5 mm so they no longer share a plane with its fanlight.
- Proof: the test, build_assets.py frontages (QA no new defects, the allow-list untouched), review sheets, before/after captures in
  GoldenHour, Midday and Overcast (g-facade-baker-55-left).

## Task 2: a shell building's side wall seen along a street reads flat and bright (0.16 B1.4)
- Which wall: Montrose Court (osm-111491435), its long west face along Exhibition Road, seen edge-on from rhp 8.4 km. Close to, it has
  windows (palace view from Exhibition Road); far off or edge-on it is bare, sunlit wall.
- Cause: building_london.gdshader faded every window to bare wall once either axis had too many bays to the pixel (distance_fade on
  max(fwidth)), then darkened the wall 5 %: a wall seen edge-on lost its windows whole.
- Fix: the window masks (reveal, jamb, pane, sill, bars) blur per axis to their mean cover of the cell: an edge-on wall keeps its
  storeys' window rows, and a far wall its windows' mean tone, as near. No new draw.
- Proof: c-rhp-08400 and rhp-look-190 before/after; draw calls unchanged.

## Task 3: department-store windows dress each bay differently
- Test first: test_frontages.test_a_department_store_window_dresses_its_bays_differently and
  test_display_figures_stand_life_size_whatever_the_window over the six elevations with fashion windows (orchard-stone, oxford-brick,
  oxford-glass, oxford-arcade, oxford-smoked-glass, oxford-ionic-store): props carry a slot code in TEXCOORD_1.y; at least three slots,
  each showing a different prop (or none) in at least two of three states; figures 1.74 m tall whatever the window.
- Fix: Bay.fashion: three slots a window (a figure or a plinth and bag; a figure on a low plinth or a tall plinth and bag; a figure or
  discs hung on a line), life size, after look-only Commons photographs of Selfridges' windows and NHLE 1357436. Bay.shown writes the
  slot code into the finish UV; frontages.gdshader rolls one state per slot per bay (building seed and display byte) and folds the
  other states' faces to a point, as the awnings already do: no new draw, no new mesh.
- Proof: the tests, QA (allow-list untouched: the alternatives sit 5-6 mm apart, so no coplanar pair), budget (oxford-arcade 4,484 of
  4,500), fix-selfridges-fascias and selfridges-oxford before/after.

## Task 4: Northumberland Street's large flat blue window panels
- Which: Grand Buildings' ground floor (trafalgar_buildings.grand_buildings, g-heroes' file: the smallest change): one 3 by 4 m pane of
  "Glass Dark" a bay.
- Test first: test_trafalgar_buildings.test_grand_buildings_shopfronts_are_framed: every display light on the street has a painted
  stallriser and fascia and two glazing bars and a transom in front of it. Red on main.
- Fix: a shopfront a bay: stallriser and blank fascia ("Door"), display lights onto the lit shop ("Shop Window") with the sky caught
  slantwise in their upper glass ("Glass Sky", as the frontage kit's cut_glass), two glazing bars and a transom ("Bronze"), dark transom
  lights. Two new London Finish tones in _square_kit, so still two draws. 43,432 triangles (the test's ceiling is 45,000).
- Proof: the test, QA 0 errors, traf-nb-street-eye and traf-nb-close before/after.

## Task 5: floating window-frame pieces on the Marylebone frontage (S-step-marylebone-w)
- Finding: the capture's camera (528022, 182125, 29.3 m) stands inside Cornwall Terrace's footprint (osm-438285386, regents.py's closed
  shell), looking out through the terrace's own back faces at its window frames. From outside (S-step-marylebone-e on the Outer Circle,
  Cornwall Terrace Mews behind) nothing floats. No change; recorded.

## Gates
- dotnet build (0 warnings), dotnet test (Core, Ble), tools/assets pytest, --e2e in network mode and with --legacy-world.
- Perf gate on regents-hyde-park, hyde-park-corner-charing-cross, regents-park-outer-circle with fresh rides dirs: draw calls within +10
  of e09ebd2 (877, 932-933, 829). No placement or world-data change, so no lane check.
