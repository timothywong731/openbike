# Street lighting, signals and signs (1.4)

Original OpenBike meshes built in headless Blender 5.3 by `tools/assets/street_lighting.py`, `street_signals.py` and
`street_signs.py` (furniture plan section 3.1-3.3, work package A). The exports are in `game/assets/models/street/`, listed by
`game/assets/manifest/street-lighting.json`, `street-signals.json` and `street-signs.json`. No third-party model, texture or font is
used: every face, letter and pictogram is geometry drawn by the scripts. The assets are licensed under CC BY-SA 4.0
(`LICENSE-ASSETS`) and the scripts under MIT (`LICENSE`).

```powershell
$py = 'D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe'
& $py tools/assets/build_assets.py street_lighting street_signals street_signs
```

## Sources

- **Columns and outreaches** (`lamp-column-5/-8/-10/-12` and variants): heights and outreaches from the furniture plan's table
  (5 m with 0.5 m, 8 m with 1.0 m, 10 m with 1.5 m, 12 m with 1.8 m), after the column classes of BS 5489-1 and BS EN 40; the flat LED
  lantern 0.6 x 0.3 x 0.1 m on an 8 m column. Generic forms: no maker's lantern is copied.
- **Heritage columns** (`heritage-bishops-crook*`, `heritage-windsor*`): the common London cast-iron forms (fluted base, crook with a
  scroll, hanging square lantern; Windsor post-top lantern), after the Historic England list entries for London's cast-iron lamp
  standards. Original geometry.
- **Embankment dolphin standard** (`embankment-dolphin-lamp`): after Historic England list entry 1237712 (Embankment river wall,
  stairs and lamp standards: the "dolphin" standards designed by Timothy Butler, mostly dated 1870) and the published description of
  the standard (two dolphins writhing round the foot of a fluted column, a white globe under a metal crown). Drawn from those
  descriptions only; no photograph was traced or measured.
- **Wall lanterns** (`wall-lantern`, `wall-bracket-led`): generic swan-neck and LED wall brackets at 5-5.5 m.
- **Signals** (`signal-*`): original geometry. Dimensions from the furniture plan section 3.2 (114 mm poles, 300 x 900 mm
  three-aspect heads with 200 mm lenses, heads at 2.4-3.3 m, mast-arm heads at 5.1 m or higher, a controller about 1.4 x 0.9 x
  0.5 m), after typical UK practice in the Traffic Signs Manual Chapter 6 (Department for Transport; Crown copyright, Open Government
  Licence v3.0). No operator marks.
- **Signs** (`sign-*`, `ads-sign*`, `street-name-plate*`, `cycle-finger-post-*`): the Traffic Signs Regulations and General
  Directions 2016 (SI 2016/362, Crown copyright, Open Government Licence v3.0) for diagram shapes, colours and proportions. Letters
  and pictograms are drawn as original stroke geometry, not taken from the Transport typeface. Direction signs carry generic
  placenames and road numbers only.
- **Stickers, graffiti, banners**: abstract coloured quads and scribble polylines; no text, letters or logos.

Painted faces are white x occlusion on the `Mask` UV map's paint slots and take their colour from `street-palettes.json` in game (art
bible section 3); the same section lists the optional faces' state slots, frozen in `docs/art/street-furniture-names.md`.

Look-only references (Google Street View, authorised by the owner for checking the look) were not stored, traced, measured or
used to generate anything.
