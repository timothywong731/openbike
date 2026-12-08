import warnings

import numpy as np
import rasterio
import shapely
from numpy.lib.stride_tricks import sliding_window_view
from rasterio.merge import merge

_mosaics = {}
_levelled = set()   # mosaic keys level() has levelled in place


def _mosaic(paths):
    key = tuple(map(str, paths))
    if key not in _mosaics:
        srcs = [rasterio.open(p) for p in key]
        try:
            arr, tf = merge(srcs, nodata=np.nan, dtype="float32")
        finally:
            for s in srcs:
                s.close()
        arr = arr[0]
        arr[arr < -1e30] = np.nan  # EA nodata is -3.4028e38
        _mosaics[key] = (arr, tf)
    return _mosaics[key]


def _bilinear(arr, tf, e, n):
    """Bilinear at (e, n); NaN neighbours are skipped (weights renormalised). Out-of-extent clamps to the edge."""
    h, w = arr.shape
    c = np.clip((e - tf.c) / tf.a - 0.5, 0, w - 1.000001)
    r = np.clip((tf.f - n) / -tf.e - 0.5, 0, h - 1.000001)
    c0, r0 = c.astype(int), r.astype(int)
    fc, fr = c - c0, r - r0
    num = np.zeros(e.shape)
    den = np.zeros(e.shape)
    for dr, dc, wt in ((0, 0, (1 - fr) * (1 - fc)), (0, 1, (1 - fr) * fc), (1, 0, fr * (1 - fc)), (1, 1, fr * fc)):
        v = arr[r0 + dr, c0 + dc]
        ok = ~np.isnan(v)
        num += np.where(ok, v * wt, 0)
        den += np.where(ok, wt, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan)


def sample(raster_paths, pts) -> np.ndarray:
    arr, tf = _mosaic(raster_paths)
    p = np.asarray(pts, dtype=float).reshape(-1, 2)
    return _bilinear(arr, tf, p[:, 0], p[:, 1])


def profile(dtm, pts, closed, smooth_window=15.0, step=2.0, fill_m=0.0) -> np.ndarray:
    """Smoothed DTM heights along a road's points; gaps in the LiDAR are interpolated along the road. fill_m > 0 first
    closes (max then min over fill_m) pits narrower than fill_m: bridges, whose deck the DTM removes, and ramp cuts beside
    the road. Humps are untouched, but a valley floor rises (about 0.4 m for -2 % to +2 % over 200 m at 120 m) and a real
    underpass would be filled, so roads opt in."""
    h = sample(dtm, pts)
    bad = np.isnan(h)
    if bad.all():
        raise RuntimeError("no DTM coverage under road")
    if bad.any():
        h[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), h[~bad])
    if fill_m:
        k = max(3, int(round(fill_m / step)) | 1)
        h = np.pad(h, k - 1, mode="wrap" if closed else "edge")   # padded once, so the second pass sees true dilations
        for op in (np.max, np.min):
            h = op(sliding_window_view(h, k), axis=1)
    return smooth(h, step, smooth_window, closed=closed)


def smooth(h, step_m, window_m=15.0, closed=True) -> np.ndarray:
    """Median (kills spikes) then moving average over window_m."""
    h = np.asarray(h, dtype=float)
    k = max(3, int(round(window_m / step_m)) | 1)
    pad = k // 2
    mode = "wrap" if closed else "edge"
    med = np.median(sliding_window_view(np.pad(h, pad, mode=mode), k), axis=1)
    return sliding_window_view(np.pad(med, pad, mode=mode), k).mean(axis=1)


def grid_info(bbox, cell_m=2.0, file="terrain.r32") -> dict:
    e0, n0, e1, n1 = bbox
    return dict(file=file, e0=e0, n0=n0, cell_m=cell_m,
                cols=int((e1 - e0) // cell_m) + 1, rows=int((n1 - n0) // cell_m) + 1)


def grid(raster_paths, bbox, cell_m=2.0) -> np.ndarray:
    """float32 [rows, cols]; row 0 = south (n0), col 0 = west (e0); samples at nodes e0 + i*cell_m."""
    info = grid_info(bbox, cell_m)
    e = info["e0"] + np.arange(info["cols"]) * cell_m
    n = info["n0"] + np.arange(info["rows"]) * cell_m
    ee, nn = np.meshgrid(e, n)
    g = sample(raster_paths, np.column_stack([ee.ravel(), nn.ravel()])).reshape(ee.shape)
    bad = np.isnan(g)
    if bad.any():
        pct = 100 * bad.mean()
        if pct > 5:
            raise RuntimeError(f"{pct:.1f}% of terrain cells have no LiDAR data")
        warnings.warn(f"{bad.sum()} terrain cells ({pct:.2f}%) have no LiDAR data; filled with the median height")
        g[bad] = np.nanmedian(g)
    return g.astype(np.float32)


def level(paths, pads, keep_out=None):
    """Levels the cached DTM mosaic of `paths` in place under each pad (level_array), so everything sampled from it afterwards (the
    terrain grid, trees, footpaths, railings, side streets, building bases) stands on the same levelled ground. Once per mosaic: a
    second pass would level the levelled DTM again (the pads read their pavement from it), so it is refused."""
    key = tuple(map(str, paths))
    if key in _levelled:
        raise RuntimeError("this DTM mosaic is already levelled: one build per process")
    arr, tf = _mosaic(paths)
    level_array(arr, tf, pads, keep_out)
    _levelled.add(key)


def level_array(arr, tf, pads, keep_out=None):
    """pads: [(region polygon, level(e, n) -> heights, blend_m)]. Each cell centre inside a region takes the level; within blend_m
    outside it eases back to the DTM (smoothstep); a cell in keep_out (the ridden carriageways' burn reach) is never touched."""
    for region, z, blend in pads:
        x0, y0, x1, y1 = region.buffer(blend).bounds
        c0, c1 = max(0, int((x0 - tf.c) / tf.a)), min(arr.shape[1], int(np.ceil((x1 - tf.c) / tf.a)) + 1)
        r0, r1 = max(0, int((tf.f - y1) / -tf.e)), min(arr.shape[0], int(np.ceil((tf.f - y0) / -tf.e)) + 1)
        if c0 >= c1 or r0 >= r1:
            continue
        ee, nn = np.meshgrid(tf.c + (np.arange(c0, c1) + .5) * tf.a, tf.f + (np.arange(r0, r1) + .5) * tf.e)
        u = np.clip(shapely.distance(region, shapely.points(ee, nn)) / blend, 0, 1) if blend else \
            np.where(shapely.contains_xy(region, ee, nn), 0.0, 1.0)
        w = 1 - u * u * (3 - 2 * u)
        if keep_out is not None:
            w[shapely.contains_xy(keep_out, ee, nn)] = 0
        m = w > 0
        if not m.any():
            continue
        sub = arr[r0:r1, c0:c1]
        old, new = sub[m], z(ee[m], nn[m])
        sub[m] = np.where(np.isnan(old), new, old + (new - old) * w[m])


def burn_road(grid, info, road_pts_h, half_width_m, keep=None):
    """Set cells within half_width_m+2 of the polyline to the height interpolated along it (nearest segment wins). Cells in keep
    (the bridge decks the road rides, landcover.decks) stay the LiDAR's: the ground under a deck is the bank, not the road."""
    reach = half_width_m + 2.0
    c, e0, n0 = info["cell_m"], info["e0"], info["n0"]
    best = np.full(grid.shape, np.inf)
    p = np.asarray(road_pts_h, dtype=float)
    for a, b in zip(p[:-1], p[1:]):
        c_lo = max(0, int(np.floor((min(a[0], b[0]) - reach - e0) / c)))
        c_hi = min(grid.shape[1] - 1, int(np.ceil((max(a[0], b[0]) + reach - e0) / c)))
        r_lo = max(0, int(np.floor((min(a[1], b[1]) - reach - n0) / c)))
        r_hi = min(grid.shape[0] - 1, int(np.ceil((max(a[1], b[1]) + reach - n0) / c)))
        if c_lo > c_hi or r_lo > r_hi:
            continue
        ee, nn = np.meshgrid(e0 + np.arange(c_lo, c_hi + 1) * c, n0 + np.arange(r_lo, r_hi + 1) * c)
        d = b[:2] - a[:2]
        t = np.clip(((ee - a[0]) * d[0] + (nn - a[1]) * d[1]) / max(d @ d, 1e-12), 0, 1)
        dist = np.hypot(ee - (a[0] + t * d[0]), nn - (a[1] + t * d[1]))
        win = (slice(r_lo, r_hi + 1), slice(c_lo, c_hi + 1))
        hit = (dist <= reach) & (dist < best[win])
        if keep is not None:
            hit &= ~shapely.contains_xy(keep, ee, nn)
        grid[win] = np.where(hit, a[2] + t * (b[2] - a[2]), grid[win])
        best[win] = np.where(hit, dist, best[win])
