# Asset sources

No third-party assets are bundled in M1.

- Trees, railings, barriers, mosque, aviary, BT Tower: generated in code from primitives (`game/scripts/world/SceneryBuilder.cs`). No licence obligations.
  The Kenney Nature Kit (CC0, https://kenney.nl/assets/nature-kit) was not used.
- Snowdon Aviary position: no OSM feature in the extract; fixed fallback at BNG 527930, 183700.
- HUD font: Nunito (variable, wght axis), SIL Open Font License 1.1, (c) The Nunito Project Authors, https://github.com/googlefonts/nunito (file from github.com/google/fonts ofl/nunito). `game/assets/fonts/Nunito.ttf`, licence `game/assets/fonts/OFL.txt`. Digits are tabular by default (all 600 units wide). It has no triangle/dot glyphs, so the HUD draws those as shapes.
