"""Where everything stands. x east, y north, camera looks from the south. Sea level z = 0, city ground z = GROUND."""
import math
GROUND = .20; TRAY = (28.0, 17.0)
# Singapore's own outline, simplified; the south is stretched so the bay has room
COAST = [(-11.9, -1.6), (-12.3, .2), (-11.4, 1.7), (-11.6, 3.2), (-9.9, 4.6), (-8.4, 6.3), (-5.6, 6.9), (-3.2, 6.6), (-1.2, 7.0), (1.0, 6.5), (3.2, 6.8), (5.4, 6.0), (7.4, 6.3), (9.4, 5.6), (11.6, 5.2), (12.7, 3.7), (12.2, 1.9), (10.8, .5), (10.4, -1.2), (10.0, -3.2), (8.6, -4.8), (6.4, -5.3), (4.2, -5.25), (2.2, -5.1), (.2, -5.0), (-1.8, -5.1), (-3.6, -4.7), (-5.0, -4.2), (-6.6, -4.3), (-8.4, -3.7), (-10.2, -3.2)]
# Sentosa brings its own beaches (models/sentosa.py); these two banks only carry the skywalk and the SkyHelix beside it
SENTOSA = [(-7.6, -6.5), (-6.6, -5.75), (-5.0, -5.55), (-3.3, -5.7), (-2.0, -6.2), (-2.5, -7.1), (-4.0, -7.5), (-5.6, -7.45), (-7.0, -7.25)]
ISLETS = [((-7.65, -6.72), .72, .42), ((-2.35, -6.35), .52, .40), ((5.6, -7.0), .55, .32), ((-10.6, -6.3), .75, .45), ((10.9, -6.2), .8, .5)]
# Marina Bay: water cut into the land with a stone quay instead of a beach
BAY = [(1.0, -1.35), (2.2, -.95), (3.5, -1.15), (4.05, -1.9), (3.75, -2.75), (3.2, -3.45), (2.1, -3.75), (1.0, -3.5), (.55, -2.7), (.55, -1.9)]
RIVER = [(.75, -1.75), (-.1, -1.0), (-1.0, -.75), (-1.9, -.95), (-2.9, -.55), (-3.9, -.45)]          # Singapore River, widths taper
# the ring of tiles (closed): Changi, East Coast, across the barrage in front of the bay, harbour, west, botanic gardens, north, Kallang
TRACK = [(10.6, 2.6), (9.55, .55), (9.1, -1.6), (8.2, -3.55), (6.2, -4.35), (3.9, -4.4), (1.6, -4.35), (-.8, -4.2), (-3.0, -3.95), (-5.0, -3.35), (-7.2, -3.1), (-9.2, -2.2), (-10.3, -.4), (-10.0, 1.6), (-8.6, 3.2), (-6.4, 4.0), (-4.0, 3.9), (-1.6, 3.55), (.8, 3.45), (3.2, 3.5), (5.6, 3.55), (7.8, 4.1), (9.7, 4.15)]
TILES = 52
# id: (x, y, heading in degrees, scale). heading 0 = front faces south, positive = turns to face east
PLACE = {
    'merlion': (.42, -2.75, 62, 1.0), 'fullerton': (.05, -.45, 48, .85), 'cbd': (-1.62, -2.48, 24, .88), 'laupasat': (-3.06, -2.96, 0, .60), 'chinatown': (-4.30, -1.66, 12, .76), 'temple': (-6.30, -1.62, 14, .92),
    'mbs': (5.58, -2.18, -36, .92), 'artscience': (3.72, -3.06, -20, .46), 'helix': (4.12, -.72, -64, .75), 'esplanade': (2.15, -.05, 0, .85), 'flyer': (5.2, .95, -24, .86), 'gardens': (7.42, -1.28, -14, .64),
    'stadium': (7.75, 1.75, -16, .84), 'mosque': (3.0, 1.75, 0, .85), 'ion': (-4.75, 1.85, 18, .92), 'tangs': (-2.75, 2.05, -10, .92), 'orchard': (-3.6, .75, 4, .85), 'botanic': (-7.9, .95, 16, .95), 'hawker': (-2.59, 5.45, 11, .645), 'hdb': (-1.0, 5.1, 0, .95), 'hdb.2': (4.4, 5.0, -10, .85), 'hdb.3': (-6.2, 5.35, 14, .85),
    'port': (-10.95, -2.15, -46, .62), 'airport': (11.64, 4.02, -28, .60), 'mrt': (.35, 1.95, 0, .72), 'sentosa': (-4.95, -6.45, 0, 1.12), 'skywalk': (-7.75, -6.75, 24, .62), 'skyhelix': (-2.35, -6.35, 0, .70) }
BASE = {'sentosa': 0., 'skywalk': .185, 'skyhelix': .185, 'hawker': .55}      # height of the model's own zero where it is not the city ground
def spline(P, n, closed=True):
    out = []; m = len(P)
    for i in range(m if closed else m - 1):
        g = (lambda k: P[k % m]) if closed else (lambda k: P[min(max(k, 0), m - 1)]); a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(n): t = j / n; out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out if closed else out + [P[-1]]
def tiles(n=TILES):
    """evenly spaced (x, y, heading) along the ring"""
    P = spline(TRACK, 40); L = [0]
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; L.append(L[-1] + math.dist(a, b))
    out = []; k = 0
    for i in range(n):
        s = i / n * L[-1]
        while L[k + 1] < s: k += 1
        a, b = P[k % len(P)], P[(k + 1) % len(P)]; t = (s - L[k]) / (L[k + 1] - L[k]); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.atan2(b[1] - a[1], b[0] - a[0])))
    return out, L[-1] / n
