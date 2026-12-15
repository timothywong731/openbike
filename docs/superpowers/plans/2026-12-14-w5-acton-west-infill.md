# W5 acton-west: unmapped frontage for worldbuild infill

The W3 audit of `acton-kew-bridge` and `acton-hammersmith` (2026-12-14, world data from the W2 routes build) finds standing
structure in the EA LiDAR (DSM minus DTM over 3 m) 6-40 m from the centreline where the game draws nothing. W5 models only
OSM footprints, so these rows can't be filled by landmarks or frontage families.

**Finding:** OSM has no footprints there. The chunk footprints equal the footprints in the OSM source the build read (the
Geofabrik extract `greater-london-261211.osm.pbf`, through the `_nine` and `_west` caches) in every box tested. The
richmond wave found the same gap on Gunnersbury Avenue and Chiswick High Road.

| Stretch | Box (BNG E, N) | Building cover in OSM | Audit rows (s3 / s2 / s1) |
|---|---|---|---|
| Chiswick High Road, Acton Lane to King Street | E 520424-521950, N 178450-178690 | about 10% of the box east of 521250 (14 653 of 154 000 m²) | 9 / 12 / 10, 14 245 m² |
| Gunnersbury Avenue, Uxbridge Road to the North Circular | E 518640-518850, N 179800-180400 | about 5% (5 910 of 126 000 m²) | 11 / 8 / 6 (whole avenue), 7 768 m² |
| Gunnersbury Lane | E 519437-519716, N 179690-180180 | about 14% (24 912 of 180 000 m², E 519450-519750, N 179650-180250) | 4 / 5 / 4, 4 465 m² |
| King Street | E 521938-523200, N 178526-178671 | about 35% (99 013 of 286 000 m²); likely rear ranges behind the mapped fronts | 3 / 7 / 6, 6 715 m² |
| Chiswick High Road west and Kew Bridge Road | E 519018-519349, N 178044-178379 | mixed: roadside trees by the flyover (richmond's look) | 3 / 3 / 2 |

The worst single rows:
- 5708 m on acton-hammersmith (E 520500, N 178525): 1 889 m² standing 36.8 m;
- 8441 m (E 523200, N 178609): 2 913 m² standing 32.4 m, behind the mall;
- 7391 m (E 522167, N 178667): 1 163 m² standing 31.3 m.

These tall clusters may be trees. Check each by eye before inferring a roof.

**Proposal:** extend `worldbuild.west_london.infill` with roof runs for the first two stretches, measured from the EA 1 m DSM
minus DTM as its `RUNS` are (street-facing eaves, depth, roof masses). Then rebuild the world (`./build.ps1 -World`). The
better fix is an OSM edit that maps the buildings, then a rebuild; the next extract picks it up. Re-run
`python -m worldbuild.audit_route <route>` after either.
