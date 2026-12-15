"""Graph edge lookup that survives road splits (pure stdlib: Blender's Python has no shapely)."""
import math
import re


def _seg_dist(e, n, a, b):
    dx, dn = b['e'] - a['e'], b['n'] - a['n']
    L = dx * dx + dn * dn
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((e - a['e']) * dx + (n - a['n']) * dn) / L))
    return math.hypot(e - (a['e'] + t * dx), n - (a['n'] + t * dn))


def polyline_dist(edge, e, n):
    p = edge['points']
    if len(p) == 1:
        return math.hypot(e - p[0]['e'], n - p[0]['n'])
    return min(_seg_dist(e, n, a, b) for a, b in zip(p, p[1:]))


def edge_near(graph, base, e, n):
    """The edge `base` or one of its split pieces `base-<digits>` nearest (e, n) in plan."""
    pat = re.compile(rf"^{re.escape(base)}(-\d+)?$")
    found = [x for x in graph['edges'] if pat.match(x['id'])]
    if not found:
        raise ValueError(f"no graph edge {base!r} (or numbered split piece)")
    return min(found, key=lambda x: polyline_dist(x, e, n))
