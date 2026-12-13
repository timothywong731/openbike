import pytest

from worldbuild import pbf
from worldbuild.geo import bng_to_wgs84

OSM = """<?xml version='1.0' encoding='UTF-8'?>
<osm version="0.6" generator="test">
  <node id="1" version="1" lat="{a[0]}" lon="{a[1]}"/>
  <node id="2" version="1" lat="{b[0]}" lon="{b[1]}"/>
  <node id="3" version="1" lat="{c[0]}" lon="{c[1]}"><tag k="natural" v="tree"/></node>
  <node id="4" version="1" lat="{d[0]}" lon="{d[1]}"/>
  <way id="10" version="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="primary"/><tag k="name" v="Strand"/></way>
  <way id="11" version="1"><nd ref="2"/><nd ref="4"/><tag k="highway" v="footway"/></way>
  <way id="12" version="1"><nd ref="1"/><nd ref="2"/><nd ref="4"/><nd ref="1"/></way>
  <relation id="20" version="1"><member type="way" ref="12" role="outer"/><tag k="natural" v="water"/><tag k="type" v="multipolygon"/></relation>
</osm>
"""


def ll(e, n):
    lat, lon = bng_to_wgs84(e, n)
    return round(float(lat), 7), round(float(lon), 7)


def test_parse_reads_the_overpass_selectors_the_passes_use():
    (kinds, conds), = pbf.parse(['way["highway"]["name"~"^Str"]'])
    assert kinds == {"w"} and conds[0] == ("highway", None, "") and conds[1][0] == "name"
    assert pbf.matches("w", {"highway": "primary", "name": "Strand"}, pbf.parse(['way["highway"]["name"~"^Str"]']))
    assert not pbf.matches("n", {"highway": "primary", "name": "Strand"}, pbf.parse(['way["highway"]']))
    assert pbf.matches("r", {"natural": "water"}, pbf.parse(['nwr["natural"="water"]']))
    assert pbf.matches("n", {"name": "Cabmen's Shelter"}, pbf.parse(['nwr["name"~"[Cc]abmen"]']))
    with pytest.raises(ValueError):
        pbf.parse(['way["highway"](around:10)'])


def test_a_tile_region_keeps_points_in_its_tiles_only():
    r = pbf.Region(tiles=[(1056, 366), (1057, 366)])
    assert list(r.inside([528100, 528600, 529100], [183100, 183100, 183100])) == [True, True, False]


def test_extract_returns_overpass_shaped_elements_in_the_region(tmp_path):
    f = tmp_path / "t.osm"
    f.write_text(OSM.format(a=ll(528100, 183100), b=ll(528300, 183100), c=ll(528200, 183200), d=ll(529600, 183100)))
    out = pbf.extract(f, ['way["highway"]', 'node["natural"="tree"]', 'relation["natural"="water"]'],
                      pbf.Region(bbox=(528000, 183000, 528500, 183500)))["elements"]
    assert [(el["type"], el["id"]) for el in out] == [("node", 3), ("way", 10), ("way", 11), ("relation", 20)]
    strand = out[1]
    assert strand["tags"] == {"highway": "primary", "name": "Strand"} and strand["nodes"] == [1, 2]
    assert [(g["lat"], g["lon"]) for g in strand["geometry"]] == [ll(528100, 183100), ll(528300, 183100)]
    assert [len(m["geometry"]) for m in out[3]["members"]] == [4]
