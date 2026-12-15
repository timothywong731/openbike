# Street barriers, fences and walls (1.4 WP-B)

Original OpenBike meshes, built in headless Blender 5.3 by `tools/assets/street_barriers.py` (28 ids, 45 GLBs with far LODs: guard rail, Heras panels and
feet, jersey barriers, anti-ram and planter blocks, HVM, rising, timber, concrete and Doric bollards, lift gates, a cycle chicane,
island noses, orcas and wands) and `tools/assets/street_boundaries.py` (26 ids, 52 GLBs: close-board, palisade, chain-link, weldmesh and
bow-top fences, privet and laurel hedges, dwarf walls, piers, railings on dwarf walls, a tall brick wall and stone parapets). They
export to `game/assets/models/street/`, listed in `game/assets/manifest/street-barriers.json` and `street-boundaries.json`.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/street_barriers.py
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/street_boundaries.py
```

No third-party model, texture or photograph is used, and no Google Street View, 3D Tiles or Places content was viewed, traced or
measured for these meshes. Sizes come from published standards and general knowledge of UK street furniture:

- Pedestrian guard rail: 1.0-1.1 m high, 2 m panels between posts (the common highway-authority type, BS 7818 sizes).
- Heras temporary fencing: 3.5 m x 2.0 m mesh panels with couplers on rubber or concrete feet.
- Jersey barriers: the 810 mm concrete New Jersey profile, 3 m long; water-filled plastic sections 1.5 m.
- Bollards: 1.0 m HVM sleeves of 270 mm diameter (PAS 68 / IWA 14 sizes), rising bollards to 0.73 m, Doric cast-iron forms.
- Fences: BS 1722 sizes (1.8 m close-board on timber or concrete posts, 2.4 m palisade and weldmesh, 1.8 m chain-link with barbed
  wire arms, 1.2 m bow-top).
- Walls: one-brick (215 mm) dwarf walls of 600 and 900 mm with brick-on-edge, saddleback or flat stone copings; piers 440 mm.

`island-nose-bollards` reuses the urban kit's own `keep-left` bollard (`tools/assets/urban.py`). Stickers and graffiti are abstract
coloured quads and scribbles, with no lettering, logos or tags. The meshes are licensed CC BY-SA 4.0 (`LICENSE-ASSETS`) and the
scripts MIT (`LICENSE`).
