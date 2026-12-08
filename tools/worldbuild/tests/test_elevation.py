import numpy as np
import rasterio
from rasterio.transform import from_origin

from worldbuild.elevation import burn_road, grid, sample, smooth


def _tif(path, e0, n1, arr):  # top-left (e0, n1), 1 m cells
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                       dtype="float32", crs="EPSG:27700", transform=from_origin(e0, n1, 1, 1), nodata=-3.4028e38) as d:
        d.write(arr.astype("float32"), 1)


def test_smooth_removes_spike_keeps_trend():
    h = np.linspace(0, 10, 500)
    h[250] += 5
    s = smooth(h, 2.0, 15.0, closed=False)
    assert abs(s[250] - h[249]) < 0.5 and abs(s[100] - h[100]) < 0.1


def test_smooth_closed_wraps():
    h = np.r_[np.zeros(50), np.full(50, 4.0)]
    s = smooth(h, 2.0, 15.0, closed=True)
    assert 0 < s[0] < 4 and 0 < s[99] < 4 and abs(s[25]) < 1e-9  # edge at index 0/99 blends across the wrap


def test_sample_and_grid_across_tiles_with_nodata(tmp_path):
    # two 10x10 tiles side by side; h = e - 100 (so linear in easting), one nodata cell
    for name, e0 in (("a", 100), ("b", 110)):
        arr = np.tile(np.arange(e0, e0 + 10, dtype="float32") + 0.5 - 100, (10, 1))
        if name == "a":
            arr[0, 0] = -3.4028e38
        _tif(tmp_path / f"{name}.tif", e0, 210, arr)
    paths = [str(tmp_path / "a.tif"), str(tmp_path / "b.tif")]
    h = sample(paths, [(105.0, 205.0), (112.0, 203.0)])
    assert np.allclose(h, [5.0, 12.0], atol=1e-4)
    g = grid(paths, (102, 202, 116, 208), cell_m=2.0)
    assert g.dtype == np.float32 and g.shape == (4, 8)  # rows (n), cols (e): 202..208 / 102..116
    assert np.allclose(g[0], np.arange(102, 118, 2) - 100, atol=1e-4)


def test_burn_road_sets_terrain_to_road_height():
    info = dict(e0=0.0, n0=0.0, cell_m=2.0, cols=51, rows=51)
    g = np.full((51, 51), 50.0, dtype=np.float32)
    road = [(x, 50.0, 10.0 + 0.02 * x) for x in np.arange(10, 91, 2.0)]
    burn_road(g, info, road, 3.5)
    for r in range(51):
        for c in range(51):
            e, n = c * 2.0, r * 2.0
            if 14 <= e <= 86 and abs(n - 50) <= 5.5:
                assert abs(g[r, c] - (10.0 + 0.02 * e)) <= 0.05
            if abs(n - 50) > 12:
                assert g[r, c] == 50.0


def test_grid_warns_on_small_gap_and_raises_on_large(tmp_path):
    import pytest
    arr = np.tile(np.arange(100, dtype="float32"), (100, 1))
    arr[:3, :3] = -3.4028e38
    _tif(tmp_path / "a.tif", 0, 100, arr)
    with pytest.warns(UserWarning, match="no LiDAR"):
        grid([str(tmp_path / "a.tif")], (0, 0, 99, 99), 1.0)  # corner nodes see only nodata
    arr[:, :50] = -3.4028e38
    _tif(tmp_path / "b.tif", 0, 100, arr)
    with pytest.raises(RuntimeError, match="no LiDAR"):
        grid([str(tmp_path / "b.tif")], (0, 0, 99, 99), 1.0)


def test_profile_fill_bridges_pits_narrower_than_the_window(monkeypatch):
    """A bridge (DTM has the deck removed) or a ramp cut beside the road reads as a pit; fill_m closes it, humps stay."""
    import worldbuild.elevation as el
    x = np.arange(0, 600, 2.0)
    raw = 20 + 0.01 * x                                   # 1 % climb
    raw[(x > 250) & (x < 350)] = 15.0                     # 100 m bridge: DTM drops to the water
    raw[(x > 450) & (x < 470)] += 3.0                     # 20 m hump
    monkeypatch.setattr(el, "sample", lambda dtm, pts: raw[np.asarray(pts)[:, 0].astype(int) // 2].copy())
    pts = np.column_stack([x, np.zeros_like(x)])
    plain = el.profile("dtm", pts, False)
    filled = el.profile("dtm", pts, False, fill_m=120)
    mid = np.abs(x - 300) < 30
    assert plain[mid].min() < 16 and np.all(np.abs(filled[mid] - 23) < 0.7)   # deck spans the banks (~22.5-23.5)
    assert filled[(x > 455) & (x < 465)].max() > 26                        # the hump is kept
    assert np.allclose(filled[x < 200], plain[x < 200], atol=0.01)         # elsewhere unchanged


def test_level_refuses_a_second_pass_on_the_same_mosaic(tmp_path):
    """level() levels the cached mosaic in place: a second pass would level the levelled DTM again (the pads read the pavement
    from it), so it is refused and the heights stay as the first pass left them."""
    import pytest
    from shapely.geometry import box
    from worldbuild.elevation import level
    _tif(tmp_path / "flat.tif", 0, 10, np.full((10, 10), 5.0))
    paths = [str(tmp_path / "flat.tif")]
    pad = [(box(2, 2, 8, 8), lambda e, n: np.full(len(e), 6.0), 0.0)]
    level(paths, pad)
    assert np.isclose(sample(paths, [(5.0, 5.0)])[0], 6.0)
    with pytest.raises(RuntimeError, match="already levelled"):
        level(paths, [(box(2, 2, 8, 8), lambda e, n: np.full(len(e), 9.0), 0.0)])
    assert np.isclose(sample(paths, [(5.0, 5.0)])[0], 6.0)


def test_burn_road_leaves_the_cells_under_a_deck():
    """Under a bridge deck the ground stays the LiDAR's (the Serpentine Bridge's footway arches stand on the banks below it)."""
    from shapely.geometry import box
    info = dict(e0=0.0, n0=0.0, cell_m=2.0, cols=51, rows=51)
    g = np.full((51, 51), 15.0, dtype=np.float32)
    road = [(x, 50.0, 19.3) for x in np.arange(0, 101, 2.0)]
    burn_road(g, info, road, 3.5, keep=box(30, 30, 70, 70))
    at = lambda e, n: g[int(n / 2), int(e / 2)]
    assert at(20, 50) == at(80, 50) == at(28, 54) == np.float32(19.3)   # the approaches, to the deck's ends
    assert at(32, 50) == at(50, 50) == at(50, 54) == at(68, 46) == 15.0  # under the deck: untouched


def test_burn_road_lower_only_ever_lowers():
    info = {"e0": 0.0, "n0": 0.0, "cell_m": 2.0, "rows": 11, "cols": 11}
    g = np.full((11, 11), 15.0)
    g[:, 6:] = 14.0
    burn_road(g, info, [(0.0, 10.0, 14.5), (20.0, 10.0, 14.5)], 1.0, lower=True)
    assert g[5, 2] == 14.5 and g[5, 8] == 14.0 and g[0, 2] == 15.0
    g = np.full((11, 11), 30.0)                                      # a street climbing 1 m in 20 m, every 4 m (Gloucester Gate Mews)
    burn_road(g, info, [(x, 10.0, 10.0 + x / 20) for x in range(0, 21, 4)], 3.0, lower=True)
    assert np.allclose(g[5, :10], 10.0 + np.arange(10) * 2.0 / 20)    # its height at the nearest segment, no stairs from the one before
