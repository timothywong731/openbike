from worldbuild.buildings import building_height, style_for


def test_height_priority():  # OSM height > building:levels*3.2 > DSM-DTM p90 > 10.0
    assert building_height({"height": "21"}, dsm_dtm_p90=30) == 21.0
    assert building_height({"building:levels": "5"}, dsm_dtm_p90=30) == 16.0
    assert building_height({}, dsm_dtm_p90=12.4) == 12.4 and building_height({}, None) == 10.0


def test_style_override_by_name():
    ov = [{"osm_name": "Cumberland Terrace", "style": "nash_stucco"}]
    assert style_for({"name": "Cumberland Terrace", "building": "yes"}, ov) == "nash_stucco"
    assert style_for({"building": "office"}, []) == "modern" and style_for({"building": "yes"}, []) == "brick"
    assert style_for({"building": "church"}, []) == "civic"
