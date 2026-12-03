# worldbuild

Build-time pipeline: OpenStreetMap + Environment Agency 1 m LiDAR -> `game/world_data/<area>/` (`world.json`, `terrain.r32`, `landcover.u8`), the contract read by `OpenBike.Core.World`. Outputs and downloaded data are gitignored.

## Run

```
py -3.13 -m venv tools/worldbuild/.venv
tools/worldbuild/.venv/Scripts/pip install -r tools/worldbuild/requirements.txt
cd tools/worldbuild
.venv/Scripts/python -m worldbuild.build_area regents_park --out ../../game/world_data/regents_park
cd ../.. && tools/worldbuild/.venv/Scripts/python -m pytest tools/worldbuild/tests -q
```

Inputs are downloaded on first run and cached under `tools/worldbuild/data/raw/` (delete a file to refetch). `test_output_regents_park.py` skips if the output has not been built.

## Inputs (fetched 2026-12-03)

- **OSM** via Overpass `https://overpass-api.de/api/interpreter` (`out geom`; highways, water/wood/scrub, parks/gardens/grass; ways and relations in the area bbox), cached as `data/raw/osm_<area>.json`. Licence: ODbL, (c) OpenStreetMap contributors.
- **LiDAR** via EA WCS 2.0.1 `GetCoverage`, EPSG:27700, float32 GeoTIFF, 500 m tiles (`worldbuild/lidar.py`, cached in `data/raw/lidar/{dtm,dsm}/`). Nodata is -3.4028e38 and is treated as missing. The EA server answers 429 under load, so the fetcher paces and retries. Licence: Open Government Licence v3, contains Environment Agency information (c) Environment Agency and database right.
  - DTM: `https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wcs`, CoverageId `13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m`
  - DSM (first return): `https://environment.data.gov.uk/spatialdata/lidar-composite-digital-surface-model-first-return-dsm-1m/wcs`, CoverageId `df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb__Lidar_Composite_Elevation_FZ_DSM_1m`
  - Example: `...&service=WCS&version=2.0.1&request=GetCoverage&CoverageId=<id>&subset=E(528000,528100)&subset=N(183000,183100)&format=image/tiff`

## Notes

- The loop is the largest face enclosed by the OSM ways named `osm_name` (+ `also_osm_names`), so junction slip roads are ignored. The Regent's Park south-east stretch is tagged `Ulster Terrace` in OSM, hence `also_osm_names`.
- Heights: DTM bilinear, median + 15 m moving average. The terrain grid is sampled at nodes `e0 + i*cell_m` and the road is burned in (half width + 2 m).
- Non-rideable roads are every other OSM highway except footways/paths/steps, resampled every 4 m.
- World life (`life.py`): `footpaths.json`, `lanes.json`, `poi.json` beside `world.json` (BNG e,n,z; lateral offsets positive to the left of travel, so the oncoming lane is -2.5 m; parked bays are left kerb only, +2.6 m, since a right-hand bay would overlap the oncoming lane). Read as optional files by `OpenBike.Core.World.LifeData`.
