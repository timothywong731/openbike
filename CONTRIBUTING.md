# Contributing to OpenBike

## Licences of contributions

By sending a contribution you agree it is licensed the same way as the rest of the repository (see README, section Licence):

- Code: MIT ([`LICENSE`](LICENSE)).
- Original art (models, textures, Blender sources, images): CC BY-SA 4.0 ([`LICENSE-ASSETS`](LICENSE-ASSETS)).

Only send work you made yourself or are allowed to license this way.

## Third-party material

- Third-party art must be CC0 1.0, CC BY 4.0 or CC BY-SA 4.0. Nothing NonCommercial (NC), NoDerivatives (ND) or "no AI". Record the file, author, licence and source URL in the nearest `SOURCES.md`.
- Third-party code must be under a permissive licence (MIT, BSD, Apache-2.0 or similar). Keep its copyright header, and record it in the nearest `SOURCES.md` or README.
- Don't copy or translate code from GPL or AGPL projects. Reading them for ideas is fine; write your own code.
- Build the world and landmarks from open data only: OpenStreetMap, Environment Agency LiDAR, Ordnance Survey OpenData, Historic England, and Wikimedia Commons images under a compatible licence. Google Maps and Street View terms forbid deriving models from their content.

## Checks

`dotnet test` and the Python tools' `pytest` suites must pass. CI also runs vulnerability, licence, static-analysis and secret scans on every pull request.
