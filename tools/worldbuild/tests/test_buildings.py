from worldbuild.buildings import building_height, style_for


def test_height_priority():  # OSM height > building:levels*3.2 > DSM-DTM p90 > 10.0
    assert building_height({"height": "21"}, dsm_dtm_p=30) == 21.0
    assert building_height({"building:levels": "5"}, dsm_dtm_p=30) == 16.0
    assert building_height({}, dsm_dtm_p=12.4) == 12.4 and building_height({}, None) == 10.0


def test_style_override_by_name():
    ov = [{"osm_name": "Cumberland Terrace", "style": "nash_stucco"}]
    assert style_for({"name": "Cumberland Terrace", "building": "yes"}, ov) == "nash_stucco"
    assert style_for({"building": "office"}, []) == "modern" and style_for({"building": "yes"}, []) == "brick"
    assert style_for({"building": "church"}, []) == "civic"


def test_height_clamped_and_osm_trusted():
    assert building_height({}, dsm_dtm_p=124.0) == 60.0
    assert building_height({"height": "189"}, dsm_dtm_p=10) == 189.0
    assert building_height({}, dsm_dtm_p=1.0) == 10.0


def test_nash_zone_rule():
    assert style_for({"building": "apartments"}, [], nash_zone=True) == "nash_stucco"
    assert style_for({"building": "office"}, [], nash_zone=True) == "modern"
    assert style_for({"building": "hospital"}, [], nash_zone=True) == "brick"
    assert style_for({"building": "yes", "name": "X", "addr:street": "Chester Terrace"}, [], nash_zone=False) == "brick"
    assert style_for({"building": "yes", "name": "A"}, [{"osm_name": "A", "style": "civic"}], nash_zone=True) == "civic"


def test_match_addr_opt_in():
    ov = [{"osm_name": "Park Crescent", "style": "nash_stucco", "match_addr": True}, {"osm_name": "Sussex Place", "style": "nash_stucco"}]
    assert style_for({"building": "yes", "addr:street": "Park Crescent"}, ov) == "nash_stucco"
    assert style_for({"building": "yes", "addr:street": "Sussex Place"}, ov) == "brick"
