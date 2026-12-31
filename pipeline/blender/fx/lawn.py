"""The turf. film.make() calls lay(cams, shot, S) once, when everything stands: cams = [(camera matrix_world, lens)] along the shot, shot = its name ('22', '43-on' ...), S = film.Stage.

Four layers, one source. nature() says for every point of the island which green it has, how tall, how dense, how worn; all four layers ask it, so none of them ends in a line:
  maps     the material of 'ground', where it is grass: a scanned lawn (tex/turf-scan, turf-normal), hexagonal tiles turned at random, times the green of nature()
  relief   'lawn.sod': a finer skin over the ground where the cameras are close. Rolls, dips, sods, an edge that stands up at kerbs and sand and dips under them. The ground itself does not move
  blades   'lawn.blades': real blades in tufts, daisies, clover, as far out as a blade is a few pixels tall. Every blade belongs to a place on the island, not to a shot: two shots from the same spot show the same grass
  filter   Cycles does not filter textures. So the finest detail of the maps fades with the size of a pixel ON THE GROUND (distance and how flat one looks), and blades never get thinner than a pixel: farther out there are fewer and wider ones, covering the same
From above (HIGH) there are maps only: nothing is added to the scene, the land may rise and sink as it likes, and tiles hide exactly what they hid.
Nothing here depends on the frame. Numbers to turn: LOOK."""
import bpy, math, os, sys, time, numpy as np
import layout as L, island, fabric
from kit import lin, link
TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex')
HIGH = {'1', '1-still', '6', '43-on', '43-off', '43-mask', '53', '79'}                              # looks down from far up
LOOK = dict(cell=.036, blades=20, tall=.037, wide=.0046, near=3.4, sod=5.2, share=.44)               # tufts this far apart, blades in each, height, width; full density up to `near`, relief up to `sod`; share of the light that goes through a blade
GREEN = dict(deep='#4FA446', base='#79C057', lime='#A9D768', dry='#DDD690', clover='#52A652', soil='#8A6A42', tip='#D2EE9A')
MOWN = [((8.1, .5), 2.3, 62, .30), ((-8.9, 2.0), 1.5, 18, .26), ((.3, -3.7), 1.2, 80, .24)]            # lawns that somebody mows: middle, radius, direction of the stripes in degrees, width of one stripe
# ------------------------------------------------------------------ numbers that belong to a place
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def dice(i, j, k):
    """0..1 for a cell of the island and a purpose k; always the same"""
    with np.errstate(over='ignore'):
        h = np.asarray(i, 'i8').astype('u4') * np.uint32(374761393) + np.asarray(j, 'i8').astype('u4') * np.uint32(668265263) + np.uint32(k * 2654435761 & 0xffffffff)
        h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177); h = (h ^ (h >> np.uint32(16))) * np.uint32(2246822519); return ((h ^ (h >> np.uint32(13))) / 4294967296.).astype('f4')
def cloud(X, Y, size, seed, octaves=3):
    """soft noise, 0..1 around .5; size = one blotch in units"""
    s, w, f = 0., 0., 1 / size
    for o in range(octaves):
        a = .6 + seed * 1.7 + o * 2.4; u, v = (X * math.cos(a) + Y * math.sin(a)) * f + 31.7 * seed, (Y * math.cos(a) - X * math.sin(a)) * f + 17.3 * o; i, j = np.floor(u), np.floor(v); p, q = (u - i).astype('f4'), (v - j).astype('f4'); p, q = p * p * p * (p * (6 * p - 15) + 10), q * q * q * (q * (6 * q - 15) + 10); i, j = i.astype('i8'), j.astype('i8'); k = seed * 97 + o
        c = dice(i, j, k) * (1 - p) * (1 - q) + dice(i + 1, j, k) * p * (1 - q) + dice(i, j + 1, k) * (1 - p) * q + dice(i + 1, j + 1, k) * p * q; g = .55 ** o; s = s + c * g; w += g; f *= 2.03
    return s / w
class Grid:
    """fields on a regular grid, read between the points"""
    def __init__(s, x0, y0, dx, dy, nx, ny): s.x0, s.y0, s.dx, s.dy, s.nx, s.ny = x0, y0, dx, dy, nx, ny; s.f = {}
    def xy(s): return np.meshgrid(s.x0 + s.dx * np.arange(s.nx, dtype='f4'), s.y0 + s.dy * np.arange(s.ny, dtype='f4'))
    def __call__(s, name, X, Y):
        A = s.f[name]; u, v = np.clip((X - s.x0) / s.dx, 0, s.nx - 1.001), np.clip((Y - s.y0) / s.dy, 0, s.ny - 1.001); i, j = u.astype('i4'), v.astype('i4'); p, q = (u - i).astype('f4'), (v - j).astype('f4')
        return A[j, i] * (1 - p) * (1 - q) + A[j, i + 1] * p * (1 - q) + A[j + 1, i] * (1 - p) * q + A[j + 1, i + 1] * p * q
def land(g):
    """height, shore, quay, paving as the ground was built (models/island.py)"""
    me = g.data; n = len(me.vertices); co = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); m = n // 2; row = np.nonzero(np.abs(np.diff(co[m:, 1])) > 1e-6)[0]; nx = int(row[1] - row[0]); ny = n // nx; P = co.reshape(ny, nx, 3); i, j = nx // 2, ny // 2; dx, dy = float(P[j, i + 9, 0] - P[j, i, 0]) / 9, float(P[j + 9, i, 1] - P[j, i, 1]) / 9      # measured in the middle: some shots pull the rim of the sea bed out to the horizon
    G = Grid(float(P[j, i, 0]) - i * dx, float(P[j, i, 1]) - j * dy, dx, dy, nx, ny); G.f['z'] = P[:, :, 2].copy()
    for k in ('shore', 'quay', 'paved'): v = np.empty(n, 'f4'); me.attributes[k].data.foreach_get('value', v); G.f[k] = v.reshape(-1, nx)
    return G
def ways(roads):
    """distance to the edge of the track and of the streets, and to the middle of the track"""
    q = Grid(-13.5, -8.4, .05, .05, 541, 337)
    X, Y = q.xy()
    # The gardens only ask about the first unit. A segment need only
    # visit the small rectangle around it, even in views of the entire city.
    def stroke(lines, count, loop=False):
        field = np.full(X.shape, 2., 'f4')
        for route, width in lines:
            path = L.spline(route, count, closed=loop)
            if loop: path.append(path[0])
            for (x, y), (u, v) in zip(path, path[1:]):
                r = 1.15 + width
                i, j = X[0].searchsorted([min(x, u) - r, max(x, u) + r])
                k, l = Y[:, 0].searchsorted([min(y, v) - r, max(y, v) + r])
                a, b = X[k:l, i:j] - x, Y[k:l, i:j] - y
                dx, dy = u - x, v - y
                t = np.clip((a * dx + b * dy) / (dx*dx + dy*dy), 0, 1)
                d = field[k:l, i:j]
                np.minimum(d, np.hypot(a - t*dx, b - t*dy) - width, out=d)
        return field
    q.f['track'] = stroke([(L.TRACK, 0.)], 8, True)
    q.f['road'] = stroke(fabric.ROADS if roads else [], 6)
    return q
def border(G, X, Y, q, up=.105, native=None):
    """how far inside the turf a point lies (negative = outside), from what the layout knows: sand, quay, paving, track, streets. In the north the hill covers the streets and the grey bed of the ring: there the green may come closer to the tiles, by `up`"""
    def at(field):
        return G.f[field][native] if native is not None else G(field, X, Y)
    e = at('shore') - .53 - .10 * (cloud(X, Y, .9, 3, 2) - .5)
    e = np.minimum(e, at('quay') - .125)
    e = np.minimum(e, (.5 - at('paved')) * .32 + .02)
    h = ss(.240, .250, at('z'))
    return np.minimum(e, np.minimum(q('track', X, Y) - .465 + up * h, q('road', X, Y) - .076 + h))
def near(seed, h, reach):
    """distance to the next True cell, exact up to reach"""
    n = int(reach / h) + 1; big = np.float32((n + 1) ** 2); g = np.where(seed, np.float32(0), np.float32(n + 1)); a = g.copy()
    for k in range(1, n + 1): a[k:] = np.minimum(a[k:], g[:-k] + k); a[:-k] = np.minimum(a[:-k], g[k:] + k)
    a = np.minimum(a * a, big); d = a.copy()
    for k in range(1, n + 1): d[:, k:] = np.minimum(d[:, k:], a[:, :-k] + k * k); d[:, :-k] = np.minimum(d[:, :-k], a[:, k:] + k * k)
    return np.sqrt(d) * h

# ------------------------------------------------------------------ the one source
def mow(X, Y):
    """-1 .. 1 = the stripe that leans away or towards, times how much it is mown at all"""
    w = np.zeros(np.shape(X), 'f4'); s = np.zeros(np.shape(X), 'f4')
    # Noise can shift the stripe edge by at most a quarter of a unit.
    for (x, y), r, a, b in MOWN:
        dx, dy = X - x, Y - y
        j = (dx*dx + dy*dy) < (r+.25)**2
        if not j.any(): continue
        a = math.radians(a)
        u, v = dx[j], dy[j]
        k = 1 - ss(.72*r, r, np.hypot(u, v) + .5*(cloud(X[j], Y[j], 1.4, 5, 2) - .5))
        w[j] = np.maximum(w[j], k)
        t = u*math.cos(a) + v*math.sin(a) + .05*np.sin(1.1*Y[j] + X[j])
        s[j] += k * np.tanh(3.5 * np.sin(math.pi/b * t))
    return w, s
CAST = np.ones(3, 'f4')      # by orange light a yellow green turns to olive: at dawn all of it stands a little cooler (lay)
def nature(X, Y, edge):
    """-> colour (linear), height, density, clover, mown, stripe; everything 0..1 or about 1"""
    c = {k: np.array(lin(v), 'f4') for k, v in GREEN.items()}; one = lambda a: a[..., None]
    t = .5 + 1.9 * (cloud(X, Y, 1.5, 1, 4) - .5) + .55 * (cloud(X, Y, .30, 2, 2) - .5); w, s = mow(X, Y); t = np.clip(t * (1 - .55 * w) + .27 * w + .26 * s, 0, 1); C = one(1 - ss(.05, .5, t)) * c['deep'] + one(ss(.05, .5, t) * (1 - ss(.5, 1., t))) * c['base'] + one(ss(.5, 1., t)) * c['lime']
    wild = 1 - .8 * w; clover = ss(.60, .72, cloud(X, Y, .75, 7, 3)) * wild; dry = ss(.60, .80, cloud(X, Y, 1.0, 11, 4)) * wild; C = C + one(.55 * clover) * (c['clover'] - C) + one(.40 * dry) * (c['dry'] - C)
    worn = np.clip((1 - ss(0., .085, edge)) * (.35 + 1.1 * cloud(X, Y, .22, 13, 2)), 0, 1); C = C + one(.50 * worn) * (.6 * c['dry'] + .4 * c['soil'] - C)
    tall = (.66 + .72 * cloud(X, Y, .42, 17, 3)) * (1 - .34 * w) * (1 - .30 * worn) * (1 - .15 * dry); thick = np.clip(1 - .40 * worn - .20 * dry - .40 * clover, 0, 1); return C * CAST, tall, thick, clover, w, s

# ------------------------------------------------------------------ what the cameras see
class Eyes:
    """Blender AUTO fits the 36 mm gate to the longer edge. Distances are in
    units of the longest lens, so a zoom gets the right tuft density at both ends."""
    def __init__(s, cams, shot, res, travelling=False):
        s.travelling = travelling
        axis = max(res)
        s.wide, s.tall = (x / axis / 2 for x in res)
        s.q = []
        # Coalesce a locked camera. Keep enough of each pan to cover the arc
        # between poses even at the nearest edge, with a small overscan for DOF.
        for M, l in cams:
            R, C, f = np.array(M.to_3x3(), 'f4'), np.array(M.translation, 'f4'), l / 36.
            if s.q:
                A, B, k = s.q[-1]
                if np.linalg.norm(C - B) < .045 and np.max(np.abs(A - R)) * f < .008 and abs(k - f) < .01 * f:
                    continue
            s.q.append((R, C, f))
        s.f = max(l for _, l in cams) / 36.
        # Normalise distance to one fixed lens over a journey. A single
        # long zoom should never thin the grass for the rest of the lap.
        if travelling: s.f = 1.
        s.pixel = 1 / axis / s.f
        s.filter_pixel = 36. / axis / min(l for _, l in cams)

    def __call__(s, X, Y, Z, air=.095):
        """Nearest view of each point, or 99 outside the swept frustum.
        Test a ball in world units; multiplying air by the lens matters in a close-up."""
        if s.travelling:
            air += .16
        d = np.full(np.shape(X), 99., 'f4')
        for R, C, f in s.q:
            if s.travelling and C[2] > 1.5 + f * 6: continue
            x, y, z = X - C[0], Y - C[1], Z - C[2]
            a, b, c = [x * R[0, i] + y * R[1, i] + z * R[2, i] for i in range(3)]
            w = np.maximum(-c, 0)
            u, v = (s.wide + .020) / f, (s.tall + .020) / f
            ok = ((-c > .01 - air) & (np.abs(a) < u * w + air * math.hypot(1, u))
                  & (np.abs(b) < v * w + air * math.hypot(1, v)))
            np.minimum(d, np.maximum(.01, np.sqrt(x*x + y*y + z*z)) * (s.f / f), out=d, where=ok)
        return d

def survey(cams, shot, S, fn):
    """Walk the actual move once, including handles, before planting. Nothing
    is added, removed or rescaled when a frame is drawn. Share the survey
    and distances to streets with meadow. The high cameras need maps only."""
    if hasattr(S, 'garden_view'): return S.garden_view
    P = [o for o in S.tracked if o.name.startswith('Piece •') and not o.parent]
    out, path, limits, focuses = [], [], [], []
    def focus_limit():
        # The blur circle back-projected to the ground grows as
        # aperture diameter * (depth / focus - 1). When it exceeds a
        # tall blade, its shadow and tint are already in the base map.
        lens, dof = S.C.data.lens, S.C.data.dof
        focuses.append(dof.focus_distance)
        if not dof.use_dof or dof.focus_object: return (lens, 99.)
        stop = dof.aperture_fstop
        return lens, dof.focus_distance*(1 + .048*stop/(.001*lens))
    travelling = bool(S.cfg.get('sky'))
    if travelling:
        # The long shots already supply samples every 1.5 beats. Interleave
        # the actual turns and speed ramps, including both handles. Do not
        # run the entire shot a second time at full frame rate.
        path.extend(cams)
    if fn and not S.cfg['still'] and shot not in HIGH:
        from film import BEAT, HANDLE
        last = round(S.cfg['beats']*BEAT) + HANDLE
        stamps = range(-HANDLE-1,last+1)
        if travelling: stamps = [*stamps[::7],last]
        for frame in stamps:
            fn(frame/BEAT)
            path.append((S.C.matrix_basis.copy(), S.C.data.lens))
            limits.append(focus_limit())
            out.extend((round(o.location.x, 2), round(o.location.y, 2), round(.32 * o.scale.x, 2))
                       for o in P if L.GROUND - .02 < o.location.z < L.GROUND + .10)
        fn(0.)
        bpy.context.view_layer.update()
    roads = any(o.name.startswith('road') and not o.hide_render for o in bpy.data.objects)
    eyes = Eyes(path or cams, shot, S.cfg['res'],travelling)
    if travelling and focuses:
        eyes.focus_run = [(f/BEAT,d) for f,d in zip(stamps,focuses)]
    if not limits: limits = [focus_limit()] if S.cfg['still'] else [(36., 99.)]
    # Use the furthest focus in the whole shot, including the corners.
    diagonal = math.hypot(eyes.wide, eyes.tall)
    eyes.limit = max(d*math.hypot(1., diagonal*36/l)*eyes.f*36/l for l,d in limits)
    eyes.nearest_focus = min(focuses, default=S.C.data.dof.focus_distance)
    S.garden_view = eyes, ways(roads), sorted(set(out))
    return S.garden_view

def footprints(G,R,h,S):
    """A moving close-up only resolves the silhouette of a verge. Stamp
    oriented footprints, keeping holes out of the grass under bridges.
    The road, tile and shoreline masks already come from layout."""
    import cv2
    low = np.zeros((R.ny,R.nx),'u1')
    roof = np.zeros_like(low)
    moving = {ob.name for ob in S.tracked}
    x1,y1 = R.x0+h*R.nx,R.y0+h*R.ny
    footprints = []
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        ob = item.object
        if ob.type not in ('MESH','CURVE') or not item.show_self or ob.original.hide_render: continue
        if item.is_instance and item.parent and item.parent.original.hide_render: continue
        if ob.name.startswith(('ground','water','green.','meadow','lawn','tile','road','track')) or ob.name in moving: continue
        W = np.array(item.matrix_world,'f4')
        if W[2,3] > 6 or W[2,3] < -4: continue
        bounds = np.array([p[:] for p in ob.bound_box],'f4') @ W[:3,:3].T + W[:3,3]
        a,b = bounds.min(0),bounds.max(0)
        if a[2]>.9 or b[2]<L.GROUND or a[0]>x1 or a[1]>y1 or b[0]<R.x0 or b[1]<R.y0: continue
        if max(b[0]-a[0],b[1]-a[1])>3.5: continue
        footprints.append((bounds,(a+b)*.5,a[2],b[2]))
    if footprints:
        x,y,_ = np.array([c for _,c,_,_ in footprints]).T
        for (bounds,_,base,top),z in zip(footprints,G('z',x,y)):
            if top<=z+.001: continue
            poly = np.rint((bounds[:,:2]-(R.x0,R.y0))/h).astype('i4')
            hull = cv2.convexHull(poly)
            if base<z+.10: cv2.fillConvexPoly(low,hull,1)
            elif base<z+.36: cv2.fillConvexPoly(roof,hull,1)
    return low.astype(bool), roof.astype(bool)

def standing(G, R, h, S, seen):
    """-> (touches the ground here, something wide is above here), from the real geometry: every triangle near the ground is stamped into the grid, what hangs higher into one four times as coarse. seen = the part of the grid a camera looks at"""
    if S.cfg.get('sky'): return footprints(G,R,h,S)
    H = Grid(R.x0, R.y0, 4 * h, 4 * h, R.nx // 4 + 2, R.ny // 4 + 2); low = np.zeros((R.ny, R.nx), bool); roof = np.zeros((H.ny, H.nx), bool); dg = bpy.context.evaluated_depsgraph_get(); mine = {o.name for q in S.tracked for o in (q, *q.children_recursive)}; x1, y1 = R.x0 + h * (R.nx - 1), R.y0 + h * (R.ny - 1); M_ = {}
    look = np.zeros_like(roof); j, i = np.nonzero(seen); look[j // 4, i // 4] = True; look = near(look, 1., 3.) < 3.
    def cell(Q, X, Y): i, j = np.rint((X - Q.x0) / Q.dx).astype('i4'), np.rint((Y - Q.y0) / Q.dy).astype('i4'); return i, j, (i >= 0) & (i < Q.nx) & (j >= 0) & (j < Q.ny)
    def stamp(P, high):
        i, j, ok = cell(H if high else R, P[:, 0], P[:, 1])
        if high: roof[j[ok], i[ok]] = True; return
        P, i, j = P[ok], i[ok], j[ok]; z = P[:, 2] - G('z', P[:, 0], P[:, 1]); a = (z > .001) & (z < .10); low[j[a], i[a]] = True; a = z >= .10; roof[j[a] // 4, i[a] // 4] = True
    def fill(T, high):
        """points over every triangle, no farther apart than a cell: rows along its longest side"""
        w = 4 * h if high else h; e = np.stack([((T[:, (k + 1) % 3, :2] - T[:, k, :2]) ** 2).sum(-1) for k in range(3)], 1); k = e.argmax(1); n = np.arange(len(T)); A, B, C = T[n, k], T[n, (k + 1) % 3], T[n, (k + 2) % 3]; L_ = np.sqrt(e[n, k]); area = np.abs((B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])); step = lambda q: np.ceil(np.log2(np.clip(q / (w * .9), 1, 1024))).astype('i4'); nu, nv = step(L_), step(area / np.maximum(L_, 1e-6)); nv = np.maximum(nv, np.ceil(np.log2(np.clip(np.abs(C[:, 2] - A[:, 2]) / .08, 1, 8))).astype('i4') if not high else 0); stamp(T.reshape(-1, 3), high); K = nu * 16 + nv
        for q in np.unique(K):
            m = K == q; a, b = 2 ** int(q // 16), 2 ** int(q % 16); u, v = np.meshgrid((np.arange(a) + .5) / a, (np.arange(b) + .5) / b); u, v = u.ravel().astype('f4'), v.ravel().astype('f4'); W = [((1 - u) * (1 - v)), u * (1 - v), v]; I = np.nonzero(m)[0]
            for J in np.array_split(I, max(1, len(u) * len(I) // 1500000)): stamp((A[J][:, None] * W[0][None, :, None] + B[J][:, None] * W[1][None, :, None] + C[J][:, None] * W[2][None, :, None]).reshape(-1, 3), high)
    for q in dg.object_instances:
        o = q.object; n = o.name; host = q.parent
        if o.type not in ('MESH', 'CURVE') or not q.show_self or o.original.hide_render or (q.is_instance and host and host.original.hide_render) or n.startswith(('ground', 'water', 'green.', 'meadow', 'lawn')) or n in mine: continue
        W = np.array(q.matrix_world, 'f4'); B = np.array([c[:] for c in o.bound_box], 'f4') @ W[:3, :3].T + W[:3, 3]; a, b = B.min(0), B.max(0)
        if a[2] > .90 or b[2] < L.GROUND or a[0] > x1 or b[0] < R.x0 or a[1] > y1 or b[1] < R.y0 or b[0] - a[0] > 60: continue
        i, j, _ = cell(H, np.array([a[0], b[0]]), np.array([a[1], b[1]]))
        if not look[max(j[0], 0):j[1] + 1, max(i[0], 0):i[1] + 1].any(): continue
        k = o.original.data.name + o.type if not o.original.modifiers else o.original.name
        if k not in M_:
            me = o.data if o.type == 'MESH' else o.to_mesh()
            if me is None or not len(me.vertices): continue
            v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); M_[k] = (v.reshape(-1, 3), t.reshape(-1, 3))
            if o.type != 'MESH': o.to_mesh_clear()
        v, t = M_[k]; v = v @ W[:3, :3].T + W[:3, 3]; z = v[:, 2][t]; lo, hi = z.min(1), z.max(1); ok = (hi > L.GROUND) & (lo < 1.0); i, j, on = cell(H, v[:, 0], v[:, 1]); on[on] = look[j[on], i[on]]; T = v[t]; big = np.abs(T.max(1) - T.min(1))[:, :2].max(1) > 8 * h; ok &= on[t].any(1) | big; T, lo = T[ok], lo[ok]; up = lo > G('z', T[:, 0, 0], T[:, 0, 1]) + .10
        for m, high in ((~up, False), (up, True)):
            if m.any(): fill(T[m], high)
    M_.clear(); inside = near(~roof, 1., 3.) > 1.; wide = near(inside, 1., 3.) <= 1.5; H.f['r'] = (wide & roof).astype('f4'); X, Y = R.xy(); return low, H('r', X, Y) > .5      # thin things overhead (a wheel, a cable) do not stop the grass

# ------------------------------------------------------------------ surfaces
def wire(m):
    """shorthand for nodes: q('MATH', 'ADD', a, b) -> output socket; numbers, tuples and sockets may be mixed"""
    n, l = m.node_tree.nodes, m.node_tree.links
    def q(kind, op=None, *v, out=0, **k):
        x = n.new('ShaderNode' + kind)
        if op: x.operation = op
        for a, b in k.items(): setattr(x, a, b)
        for s, a in zip([s for s in x.inputs if s.enabled], v):
            if a is not None: l.new(a, s) if hasattr(a, 'links') else setattr(s, 'default_value', a)
        o = [s for s in x.outputs if s.enabled]; return o[out] if isinstance(out, int) else x.outputs[out]
    return q
def scan(name):
    import kit; i = kit.picture(os.path.join(TEX, name), (.5, .5, 1., 1.) if 'normal' in name else (.5, .5, .5, 1.)); i.colorspace_settings.name = 'Non-Color'; return i
def turf(m, pixel):
    """-> sockets: colour, roughness, normal, share of grass. Reads what nature() wrote on the points: 'turf' (green, share) and 'roll' (slope of the soft rolls)"""
    q = wire(m); M = lambda op, *v: q('Math', op, *v); V = lambda op, *v: q('VectorMath', op, *v); R = lambda x, a, b, c=0., d=1.: q('MapRange', None, x, a, b, c, d, interpolation_type='SMOOTHSTEP')
    at = q('Attribute', attribute_name='turf', out='Color'); share = q('Attribute', attribute_name='turf', out='Alpha'); roll = q('Attribute', attribute_name='roll', out='Vector'); P = q('TexCoord', out='Object'); geo = q('NewGeometry', out='Normal'); eye = q('NewGeometry', out='Incoming')
    # size of a film pixel on the ground: distance, and how flat one looks. A pixel is long and narrow there; many rays take care of its length, so it counts with the root only
    foot = M('MULTIPLY', q('CameraData', out='View Distance'), M('DIVIDE', pixel, M('SQRT', M('MAXIMUM', M('ABSOLUTE', q('VectorMath', 'DOT_PRODUCT', geo, eye, out='Value')), .04)))); fine = R(foot, .0012, .0056, 1., 0.); broad = R(foot, .006, .032, 1., 0.)
    # hexagons, each with its own piece of the scan, turned at random; three meet everywhere
    uv = V('MULTIPLY', P, (1 / 1.4, 1 / 1.4, 0)); s = q('SeparateXYZ', None, uv); x, y = s.node.outputs[0], s.node.outputs[1]; u, v = M('MULTIPLY', M('MULTIPLY_ADD', y, -.57735, x), 2.7), M('MULTIPLY', y, 3.1177); i, j, a, b = M('FLOOR', u), M('FLOOR', v), M('FRACT', u), M('FRACT', v); z = M('SUBTRACT', M('SUBTRACT', 1., a), b); f = M('LESS_THAN', z, 0.); g = M('SUBTRACT', 1., f); turn = M('MULTIPLY_ADD', f, -2., 1.)
    W = [M('POWER', w, 5.) for w in (M('ABSOLUTE', z), M('MULTIPLY_ADD', b, turn, f), M('MULTIPLY_ADD', a, turn, f))]; T = M('ADD', M('ADD', W[0], W[1]), W[2]); C = [(f, f), (f, g), (g, f)]; seen, tilt = None, None
    for w, (di, dj) in zip(W, C):
        r = q('TexWhiteNoise', None, q('CombineXYZ', None, M('ADD', i, di), M('ADD', j, dj), 0.), noise_dimensions='2D', out='Color'); e = M('MULTIPLY', q('SeparateXYZ', None, r, out=2), math.tau); w = M('DIVIDE', w, T); k = V('ADD', q('VectorRotate', None, uv, None, None, e, rotation_type='Z_AXIS'), V('SCALE', r, None, None)); k.node.inputs[1].links[0].from_node.inputs['Scale'].default_value = 7.
        def tap(im): t = q('TexImage', None, k, interpolation='Cubic'); t.node.image = im; return t
        def weigh(c): t = V('SCALE', c); m.node_tree.links.new(w, t.node.inputs['Scale']); return t
        c = weigh(tap(scan('turf-scan.jpg'))); h = weigh(q('VectorRotate', None, V('MULTIPLY_ADD', tap(scan('turf-normal.jpg')), (2, 2, 0), (-1, -1, 0)), None, None, M('MULTIPLY', e, -1.), rotation_type='Z_AXIS')); seen = V('ADD', seen, c) if seen else c; tilt = V('ADD', tilt, h) if tilt else h
    s = q('SeparateXYZ', None, seen).node.outputs; far = q('TexImage', None, V('ADD', q('VectorRotate', None, V('SCALE', uv), None, None, .9, rotation_type='Z_AXIS'), (.37, .11, 0)), interpolation='Cubic'); far.node.image = scan('turf-scan.jpg'); far.node.inputs[0].links[0].from_node.inputs[0].links[0].from_node.inputs[0].links[0].from_node.inputs['Scale'].default_value = .23; far = q('SeparateXYZ', None, far, out=0)
    k = M('MULTIPLY', M('MULTIPLY_ADD', M('MULTIPLY', M('SUBTRACT', s[0], .5), fine), 1.7, 1.), M('MULTIPLY_ADD', M('MULTIPLY', M('SUBTRACT', far, .5), broad), .46, 1.)); col = V('SCALE', at); m.node_tree.links.new(k, col.node.inputs['Scale'])
    straw = M('MULTIPLY', M('MULTIPLY', R(s[2], .55, .95), fine), .35); col = q('Mix', None, straw, col, (*lin(GREEN['dry']), 1), data_type='RGBA')
    rough = M('MULTIPLY_ADD', M('MULTIPLY', M('SUBTRACT', s[1], .5), fine), -.25, .80); bend = V('SCALE', tilt); m.node_tree.links.new(M('MULTIPLY', fine, .75), bend.node.inputs['Scale']); nor = V('NORMALIZE', V('ADD', V('ADD', geo, bend), roll)); return col, rough, nor, R(M('MULTIPLY_ADD', M('SUBTRACT', s[1], .5), M('MULTIPLY', .22, fine), share), .36, .64)
def over_ground(m, pixel):
    """the grass goes over whatever the ground already is (sand, paving, quay), by its share; the old flat green underneath turns to sand"""
    if m.get('turf'): return
    m['turf'] = 1; n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); I = b.inputs; q = wire(m); col, rough, nor, share = turf(m, pixel)
    for r in (x for x in n if x.type == 'VALTORGB' and len(x.color_ramp.elements) > 5):
        for e in r.color_ramp.elements:
            if e.position > .62: e.color = (*lin('#D9C193'), 1)
    for k, new, kind in (('Base Color', col, 'RGBA'), ('Roughness', rough, 'FLOAT'), ('Normal', nor, 'VECTOR')):
        s = I[k]; old = s.links[0].from_socket if s.links else q('NewGeometry', out='Normal') if k == 'Normal' else tuple(s.default_value) if kind == 'RGBA' else s.default_value; l.new(q('Mix', None, share, old, new, data_type=kind), s)
def surface(name, pixel):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); c, r, n, _ = turf(m, pixel); l = m.node_tree.links; l.new(c, b.inputs['Base Color']); l.new(r, b.inputs['Roughness']); l.new(n, b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value = .15; return m
def leaf(name):
    """a blade: colour from its points; lit half like a leaf, half like the lawn it belongs to (calm, no glitter); part of the light goes through and comes out yellower"""
    m = bpy.data.materials.new(name); m.use_nodes = True; q = wire(m); n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); o = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); c = q('Attribute', attribute_name='tint', out='Color'); g = q('NewGeometry', out='Normal'); l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .16
    l.new(q('VectorMath', 'NORMALIZE', q('VectorMath', 'MULTIPLY_ADD', g, (.62, .62, .62), (0, 0, .55))), b.inputs['Normal']); t = q('BsdfTranslucent', None, q('VectorMath', 'MINIMUM', q('VectorMath', 'MULTIPLY', c, (1.55, 1.70, .90)), (.90, .95, .9))); l.new(q('MixShader', None, LOOK['share'] * (1. if CAST[0] == 1 else .45), b.outputs[0], t), o.inputs[0]); return m

# ------------------------------------------------------------------ meshes
def build(name, V, faces, m, host):
    """V = points (n, 3); faces = [array (k, 3 or 4)]"""
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); n = np.concatenate([np.full(len(f), f.shape[1], 'i4') for f in faces]); me.loops.add(int(n.sum())); me.loops.foreach_set('vertex_index', np.concatenate([f.ravel() for f in faces]).astype('i4')); me.polygons.add(len(n)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(n)[:-1]]).astype('i4')); me.update(calc_edges=True); me.materials.append(m); o = link(bpy.data.objects.new(name, me)); o.is_holdout = host.is_holdout; return o
def write(me, name, kind, A): a = me.attributes.get(name) or me.attributes.new(name, kind, 'POINT'); a.data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'color', A.astype('f4').ravel())
class Heap:
    """many small things of the same build, piled into one mesh"""
    def __init__(s): s.v, s.c, s.q, s.t, s.n = [], [], [], [], 0
    def add(s, P, C, *faces):
        B, k = P.shape[:2]; s.v.append(P.reshape(-1, 3)); s.c.append(np.broadcast_to(C, P.shape).reshape(-1, 3)); at = s.n + k * np.arange(B)[:, None, None]
        for f in faces: f = np.array(f); (s.q if f.shape[1] == 4 else s.t).append((at + f[None]).reshape(-1, f.shape[1]))
        s.n += B * k
    def done(s, name, host):
        if not s.n: return None
        o = build(name, np.concatenate(s.v), [np.concatenate(x) for x in (s.q, s.t) if x], leaf('lawn-blade'), host); C = np.concatenate(s.c); a = o.data.color_attributes.new('tint', 'BYTE_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([np.clip(C, 0, 1), np.ones((len(C), 1), 'f4')], 1).astype('f4').ravel()); return o
def grass(R, eyes, far, track):
    """tufts on a jittered grid that covers the whole island; only those a camera can see are made"""
    H = Heap(); c = LOOK['cell']; i, j = np.meshgrid(np.arange(math.floor(R.x0 / c), math.ceil((R.x0 + R.dx * R.nx) / c)), np.arange(math.floor(R.y0 / c), math.ceil((R.y0 + R.dy * R.ny) / c))); i, j = i.ravel(), j.ravel(); x, y = (i + .5 + .9 * (dice(i, j, 1) - .5)) * c, (j + .5 + .9 * (dice(i, j, 2) - .5)) * c
    def keep(*A, ok): return [a[ok] for a in A]
    ok = (R('edge', x, y) > .004) & (R('roof', x, y) < .4) & (R('foot', x, y) > .06); i, j, x, y = keep(i, j, x, y, ok=ok); d = R('view', x, y); i, j, x, y, d = keep(i, j, x, y, d, ok=d < far); e = R('edge', x, y); C, tall, thick, clover, w, s = nature(x, y, e); foot = R('foot', x, y); press = ss(.05, 1, foot); road = .60 + .40 * ss(.47, 1.0, track(x, y))
    share = np.clip((LOOK['near'] / d) ** .8, .12, 1); size = LOOK['tall'] * tall * road * (.35 + .65 * press) * (1 - .8 * ss(.75 * far, far, d)); wide = LOOK['wide'] / np.sqrt(share)
    if eyes.travelling:
        # A continuous reduction from bent blades beside the lens to
        # scattered tufts over the scanned turf. Keep the same tuft seeds.
        share *= .12 + .88*(1-ss(1.1,3.7,d))
        expected = float(np.sum(share*thick))*LOOK['blades']
        if expected > 110000:
            # Protect close views preferentially when the lap sees most of
            # the island. The plants never change while the camera moves.
            weight = .22+.78*(1-ss(.75,2.75,d))
            share *= weight * min(1.,110000/(float(np.sum(share*thick*weight))*LOOK['blades']))
        wide = LOOK['wide'] / np.sqrt(np.maximum(share,.24))
    K = LOOK['blades']; k = np.arange(K); U = lambda n: np.stack([dice(i, j, 100 * n + a) for a in k], 1); p = U(1); t, b = np.nonzero((p < (share * thick)[:, None]) & (p >= (R('had', x, y) * thick)[:, None]) if 'had' in R.f else p < (share * thick)[:, None]); r = [U(n)[t, b] for n in range(2, 10)]      # one row per blade
    az = dice(i, j, 3)[t] * math.tau + b * 2.39996 + r[0]; wind = math.tau * .5 * cloud(x, y, 1.1, 19, 2)[t] + 1.2; m, n = math.radians(62), w[t]; off = .30 * c * np.sqrt((b + r[1]) / K)
    ox, oy = np.cos(az), np.sin(az); lx, ly = .55 * ox + .30 * np.cos(wind) + .45 * (r[2] - .5), .55 * oy + .30 * np.sin(wind) + .45 * (r[3] - .5); a = math.radians(1); mx, my = [f(np.radians(90 + 62.)) * s[t] * .8 for f in (np.cos, np.sin)]; lx, ly = lx + mx, ly + my; lean = np.hypot(lx, ly) + 1e-4; hx, hy = lx / lean, ly / lean; lean = np.clip(lean * 1.15, .12, 1.05)
    Lh = size[t] * (.62 + .72 * r[4]); W = np.maximum(wide[t] * (.75 + .5 * r[5]), 1.40 * eyes.pixel * d[t]); bow = .25 + .65 * r[6]; px, py = x[t] + ox * off, y[t] + oy * off; pz = R('z', px, py) - .003; tw = 1.5 * (r[7] - .5); sx, sy = -hy * np.cos(tw) - hx * np.sin(tw), hx * np.cos(tw) - hy * np.sin(tw)
    P = np.empty((len(t), 7, 3), 'f4'); col = np.empty_like(P); v = r[5]; dry = (r[7] > .90) * (.35 + .5 * r[6]) + .5 * (r[7] < .02); base = C[t] * (.80 + .42 * v)[:, None]; pal = {q: np.array(lin(GREEN[q]), 'f4') for q in GREEN}; base = base + (.30 * (v > .72))[:, None] * (pal['lime'] - base) + dry[:, None] * (pal['dry'] - base); up = np.sqrt(np.maximum(1 - .55 * lean ** 2, .2))
    for q, (f, half, light, tip) in enumerate(((0., .42, .48, 0.), (.38, .50, .78, 0.), (.74, .33, 1.0, .08), (1., 0., 1.16, .24))):
        g = lean * f + .55 * bow * f * f; z = up * f - .42 * bow * f * f; X, Y, Z = px + hx * g * Lh, py + hy * g * Lh, pz + np.maximum(z, .12 * f) * Lh; e = base * light; e = e + tip * (pal['tip'] - e)
        for a, k_ in ((2 * q, -1), (2 * q + 1, 1)) if q < 3 else ((6, 0),): P[:, a, 0], P[:, a, 1], P[:, a, 2] = X + sx * W * half * k_, Y + sy * W * half * k_, Z; col[:, a] = e
    H.add(P, col, [(0, 1, 3, 2), (2, 3, 5, 4)], [(4, 5, 6)]); small(H, R, eyes, track, pal, far); return H, len(t)
def small(H, R, eyes, track, pal, far):
    """daisies in loose families, clover where the grass is thin"""
    def seeds(c, k, reach, inset):
        i, j = np.meshgrid(np.arange(math.floor(R.x0 / c), math.ceil((R.x0 + R.dx * R.nx) / c)), np.arange(math.floor(R.y0 / c), math.ceil((R.y0 + R.dy * R.ny) / c))); i, j = i.ravel(), j.ravel(); x, y = (i + .5 + .95 * (dice(i, j, k) - .5)) * c, (j + .5 + .95 * (dice(i, j, k + 1) - .5)) * c; ok = (R('edge', x, y) > inset) & (R('roof', x, y) < .4) & (R('foot', x, y) > .9); i, j, x, y = i[ok], j[ok], x[ok], y[ok]; ok = R('view', x, y) < min(reach, far); ok &= R('had', x, y) <= 0 if 'had' in R.f else True; return i[ok], j[ok], x[ok], y[ok]
    def set_(T, x, y, z, size, az, tx, ty):      # template points, turned about z, tipped, scaled, placed
        ca, sa = np.cos(az)[:, None], np.sin(az)[:, None]; X, Y, Z = (T[:, 0] * ca - T[:, 1] * sa) * size[:, None], (T[:, 0] * sa + T[:, 1] * ca) * size[:, None], T[:, 2] * size[:, None]; return np.stack([X + Z * tx[:, None] + x[:, None], Y + Z * ty[:, None] + y[:, None], Z - X * tx[:, None] - Y * ty[:, None] + z[:, None]], -1).astype('f4')
    i, j, x, y = seeds(.062, 51, 26 * .021 / eyes.pixel / 100, .05); f = cloud(x, y, .55, 41, 2); ok = dice(i, j, 53) < .30 * ss(.56, .70, f) * (1 - .75 * mow(x, y)[0]) + .006; i, j, x, y = i[ok], j[ok], x[ok], y[ok]
    if len(x):
        N = 9; T, q = [], []
        for n in range(N): a, w = math.tau * n / N, .30; T += [(.30 * math.cos(a - w), .30 * math.sin(a - w), .02), (.30 * math.cos(a + w), .30 * math.sin(a + w), .02), (math.cos(a + w * .62), math.sin(a + w * .62), .16), (math.cos(a - w * .62), math.sin(a - w * .62), .16)]; q.append((4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3))
        k = len(T); T += [(.36 * math.cos(math.tau * n / 6), .36 * math.sin(math.tau * n / 6), .06) for n in range(6)] + [(0, 0, .24)]; t = [(k + n, k + (n + 1) % 6, k + 6) for n in range(6)]; T = np.array(T); K = np.array([lin('#F4EFE2') if n % 4 < 2 else lin('#FFFDF6') for n in range(k)] + [lin('#E8A21E')] * 6 + [lin('#FFCB3D')])
        r = [dice(i, j, 60 + n) for n in range(5)]; size = .0088 + .0040 * r[0]; road = .62 + .38 * ss(.47, 1., track(x, y)); high = (LOOK['tall'] * (.75 + .55 * r[1]) + .004) * road; z = R('z', x, y); tx, ty = .9 * (r[2] - .5), .9 * (r[3] - .5) - .12; hx, hy = x + tx * high * .6, y + ty * high * .6; H.add(set_(T, hx, hy, z + high, size, r[4] * math.tau, tx, ty), K, q, t)
        s = np.stack([np.stack([a + o, b, c_], -1) for a, b, c_, o in ((x, y, z, -.0011), (x, y, z, .0011), (hx, hy, z + high, .0009), (hx, hy, z + high, -.0009))], 1).astype('f4'); H.add(s, pal['deep'], [(0, 1, 2, 3)])
    i, j, x, y = seeds(.017, 71, .5 * .014 / eyes.pixel / 6, .02); f = ss(.60, .72, cloud(x, y, .75, 7, 3)) * (1 - .8 * mow(x, y)[0]); ok = dice(i, j, 73) < .85 * f; i, j, x, y, f = i[ok], j[ok], x[ok], y[ok], f[ok]
    if len(x):
        T, q = [], []
        for n in range(3):
            a = math.tau * n / 3; e = lambda r_, b, z: (r_ * math.cos(a + b), r_ * math.sin(a + b), z); k = 6 * n; T += [(0, 0, 0), e(.62, -.62, .10), e(1.06, -.34, .16), e(.94, 0, .10), e(1.06, .34, .16), e(.62, .62, .10)]; q += [(k, k + 1, k + 2, k + 3), (k, k + 3, k + 4, k + 5)]
        r = [dice(i, j, 80 + n) for n in range(6)]; size = .0078 + .0042 * r[0]; z = R('z', x, y) + .010 + .016 * r[1]; tone = np.array([.72, 1., 1.05, .92, 1.05, 1.] * 3)[None, :, None] * (pal['clover'] * (.85 + .55 * r[2][:, None]) + .10 * pal['lime'])[:, None, :]; H.add(set_(np.array(T), x, y, z, size, r[3] * math.tau, .8 * (r[4] - .5), .8 * (r[5] - .5)), tone.astype('f4'), q)
def sod(R, m, host, C, under):
    """the finer skin: only cells of turf close to a camera"""
    z, e, f = R.f['z'], R.f['edge'], R.f['sod']; a = (e > 0) & (f > 0); b = f > 0; box = lambda A, op: op.reduce([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]]); cell = box(a, np.logical_or) & box(b, np.logical_and)
    if not cell.any(): return None
    k = np.arange(z.size).reshape(z.shape); Q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1)[cell]; I, F = np.unique(Q, return_inverse=True); X, Y = R.xy(); o = build('lawn.sod', np.stack([X.ravel()[I], Y.ravel()[I], z.ravel()[I]], -1), [F.reshape(-1, 4)], m, host); write(o.data, 'turf', 'FLOAT_COLOR', np.concatenate([under.reshape(-1, 3)[I], np.ones((len(I), 1), 'f4')], 1)); write(o.data, 'roll', 'FLOAT_VECTOR', np.zeros((len(I), 3), 'f4')); return o

# ------------------------------------------------------------------ all of it
def lay(cams, shot, S):
    global CAST
    g = bpy.data.objects.get('ground')
    if not g or shot == '43-mask' or any(k not in g.data.attributes for k in ('shore', 'quay', 'paved')) or not any(m and m.name.startswith('ground') for m in g.data.materials): return
    t0 = time.time(); call = sys._getframe(1); fn = call.f_locals.get('fn'); glow = call.f_globals.get('GLOW', {}).get(shot, ('',))[0] or S.cfg['light']; CAST = np.array((.76, .98, 1.15) if glow == 'dawn' else (1, 1, 1), 'f4'); eyes, q, feet = survey(cams, shot, S, fn); G = land(g); X, Y = G.xy(); far = min(LOOK['tall'] / (4.5 * eyes.pixel), 13., max(3.4, eyes.limit))
    if eyes.travelling: far = min(far,4.7)
    edge = np.full(X.shape, -1., 'f4'); on = G.f['shore'] > .35
    if shot == '6': q.f['track'][:] = q.f['road'][:] = 9.      # the land comes up green and whole; the ring and the streets arrive later and cover their own ground
    edge[on] = border(G, X[on], Y[on], q, native=on); track = lambda x, y: q('track', x, y); cover = np.zeros(X.shape, 'f4'); R = None; n = 0
    try: import meadow; bare = meadow.bare
    except Exception: bare = lambda x, y: np.zeros(np.shape(x), bool)
    if shot not in HIGH:
        # Project once on the actual terrain lattice. Its diagonal is
        # smaller than the margin around each tuft. Reuse this distance
        # through relief, grass, flowers and clover, even on long dollies.
        view = G.f['view'] = np.full(X.shape, 99., 'f4')
        zone = edge > -.11
        view[zone] = eyes(X[zone], Y[zone], G.f['z'][zone], .16)
        zone = (edge > -.05) & (view < far + .10)
        if zone.any():
            x0, x1, y0, y1 = X[zone].min() - .08, X[zone].max() + .08, Y[zone].min() - .08, Y[zone].max() + .08; h = max(.0110, math.sqrt((x1 - x0) * (y1 - y0) / (6.e5 if eyes.travelling else 1.3e6))); R = Grid(x0, y0, h, h, int((x1 - x0) / h) + 1, int((y1 - y0) / h) + 1); x, y = R.xy(); z0 = G('z', x, y); e = border(G, x, y, q, .035)
            d = R.f['view'] = G('view', x, y)
            low, roof = standing(G, R, h, S, d < far)
            i = (d < far) & (e > -.05); no = np.zeros(x.shape, bool); no[i] = bare(x[i], y[i])
            e = np.minimum(e, near(low | no, h, .34) - .7 * h); e = island.soften(e.astype('f8'), 1).astype('f4'); f = np.ones(x.shape, 'f4')
            for a, b, r in feet:
                lo, hi = x[0].searchsorted((a-1.4*r, a+1.4*r))
                bottom, top = y[:,0].searchsorted((b-1.4*r,b+1.4*r))
                sl = np.s_[bottom:top,lo:hi]
                f[sl] = np.minimum(f[sl], ss(.98*r, 1.40*r, np.hypot(x[sl]-a,y[sl]-b)))
            sod_reach = min(far, 3.55 if eyes.travelling else LOOK['sod'])
            close = 1 - ss(.62*sod_reach, sod_reach, d)
            i = (e > 0) & (close > 0)
            rise = np.zeros_like(d)
            roll = .007 + .036*(cloud(x[i], y[i], .62, 23, 2) - .5) + .018*(cloud(x[i], y[i], .19, 29, 2) - .5)
            rise[i] = np.clip(.011*ss(0, .03, e[i]) + ss(0, .22, e[i])*roll, .003, .030)*f[i]
            R.f.update(edge=e, foot=f, roof=roof.astype('f4'), sod=close, z=np.where(e > 0, z0 + rise * close - .010 * (1 - close), z0 - .016).astype('f4'))
            use = (d < far) & (e > -.05); C = np.zeros((*x.shape, 3), 'f4'); cov = np.zeros(x.shape, 'f4'); c, _, thick, clover, _, _ = nature(x[use], y[use], e[use]); C[use] = c; cov[use] = np.clip(thick + .6 * clover, 0, 1) * ss(0, .03, e[use]) * ss(0, .6, f[use]) * (1 - ss(.7 * far, far, d[use])) * ~roof[use]; R.f['cover'] = cov
            sod(R, surface('lawn-sod', eyes.filter_pixel), g, C, shade(C, cov)); R.f['z'] = np.where(close > .02, R.f['z'], z0).astype('f4'); H, n = grass(R, eyes, far, track); H.done('lawn.blades', g)
            i = (X > x0) & (X < x1 - h) & (Y > y0) & (Y < y1 - h) & on; cover[i] = R('cover', X[i], Y[i]); edge[i] = np.where(view[i] < 99, np.maximum(R('edge', X[i], Y[i]), np.minimum(edge[i], .03)), edge[i])
    i = edge > -.08; C = np.zeros((*X.shape, 4), 'f4'); c = nature(X[i], Y[i], edge[i])[0]; b = bare(X[i], Y[i]); c[b & (shot not in ('6', 'P'))] = np.array(lin(GREEN['soil']), 'f4') * .8; C[i, :3] = shade(c, cover[i], shot in HIGH); C[..., 3] = np.clip(.5 + edge / .09, 0, 1); roll = np.zeros((*X.shape, 3), 'f4'); r = np.zeros(X.shape, 'f4'); r[i] = ss(0, .2, edge[i]) * (.10 * cloud(X[i], Y[i], .8, 23, 2) + .035 * cloud(X[i], Y[i], .24, 29, 2)); roll[:, 1:-1, 0] = -(r[:, 2:] - r[:, :-2]) / (2 * G.dx); roll[1:-1, :, 1] = -(r[2:] - r[:-2]) / (2 * G.dy)
    import sand, paving
    for m in g.data.materials:
        if m and m.name.startswith('ground') and not m.get('turf'):
            finish = sand.Finish(m, eyes.filter_pixel)
            sand.surface(finish, shot not in HIGH, shot)
            paving.surface(finish)
    write(g.data, 'turf', 'FLOAT_COLOR', C); write(g.data, 'roll', 'FLOAT_VECTOR', roll); [over_ground(m, eyes.filter_pixel) for m in g.data.materials if m and m.name.startswith('ground')]
    if shot not in HIGH:
        if eyes.travelling:
            from mathutils import Matrix
            corners = [(Matrix.Translation((x*340,y*340,0)),35.) for x,y in [(-1,-1),(1,1)]]
            island.extend_sea([*cams,*corners])
        else:
            island.extend_sea(cams)
        paving.district(shot, G, eyes, g)
        sand.wrack(G, eyes, q, g)

    print(f'LAWN {shot}: {n} blades, far {far:.1f}, {time.time() - t0:.1f}s', flush=True)
def shade(C, cover, high=False):
    """under the blades it is dark and earthy; where there are none, the ground itself has the tone of a lawn seen from outside: lit tips, dark gaps"""
    k = cover[..., None]; return (C * .50 + .010 if high else C * .60) * (1 - k) + (C * .36 + .04 * np.array(lin(GREEN['soil']), 'f4')) * k

def more(S, cams, box, block=None, like=2.9):
    """The same turf once more, for a piece of the island the survey did not know, inside `box` (x, x, y, y): the finer skin, and the tufts of the same grid that are missing there, so that nothing stands twice and nothing that stands changes. like = as thick as the big lawn at that distance. block = a house that is away as long as this is seen. Returns the new objects; they are to be shown only while the lens looks there"""
    t0 = time.time(); g = bpy.data.objects['ground']; eyes, q, _ = S.garden_view; G = land(g); X, Y = G.xy(); two = Eyes(cams, S.cfg['n'], S.cfg['res'], True); far = min(LOOK['tall'] / (4.5 * eyes.pixel), max(3.4, eyes.limit), 4.7); on = (X > box[0] - .1) & (X < box[1] + .1) & (Y > box[2] - .1) & (Y < box[3] + .1)
    for k, v in (('old', eyes), ('new', two)): d = G.f[k] = np.full(X.shape, 99., 'f4'); d[on] = v(X[on], Y[on], G.f['z'][on], .16)
    h = .0110; R = Grid(box[0], box[2], h, h, int((box[1] - box[0]) / h) + 1, int((box[3] - box[2]) / h) + 1); x, y = R.xy(); z0 = G('z', x, y); old, new = G('old', x, y), G('new', x, y); base = border(G, x, y, q, .035)
    import meadow; no = meadow.bare(x.ravel(), y.ravel()).reshape(x.shape); fit = lambda low: island.soften(np.minimum(base, near(low | no, h, .34) - .7 * h).astype('f8'), 1).astype('f4')
    if block: was = block.hide_render; block.hide_render = False; bpy.context.view_layer.update()
    low, roof = standing(G, R, h, S, None); before = fit(low)
    if block: block.hide_render = True; bpy.context.view_layer.update(); low, roof = standing(G, R, h, S, None); block.hide_render = was; bpy.context.view_layer.update()
    e = fit(low)
    show = np.maximum(ss(3.0, 3.3, old), island.soften(((before <= .004) & (e > .004)).astype('f8'), 2).astype('f4')) * (new < far) * ~roof; reach = 3.55; first = 1 - ss(.62 * reach, reach, old); close = np.maximum(first, show); rise = np.zeros(x.shape, 'f4'); i = (e > 0) & (close > 0)
    roll = .007 + .036 * (cloud(x[i], y[i], .62, 23, 2) - .5) + .018 * (cloud(x[i], y[i], .19, 29, 2) - .5); rise[i] = np.clip(.011 * ss(0, .03, e[i]) + ss(0, .22, e[i]) * roll, .003, .030)
    R.f.update(edge=e, foot=np.ones(x.shape, 'f4'), roof=roof.astype('f4'), sod=(show > 0).astype('f4'), z=np.where(e > 0, z0 + rise * close - .010 * (1 - close) + .0006, z0 - .016).astype('f4'))
    share = np.clip((LOOK['near'] / old) ** .8, .12, 1) * (.12 + .88 * (1 - ss(1.1, 3.7, old))); R.f['had'] = np.where((old < far) & (before > .004), share, 0.).astype('f4'); R.f['view'] = np.where(show > .5, like, 99.).astype('f4')
    c, _, thick, clover, _, _ = nature(x, y, e); cov = np.clip(thick + .6 * clover, 0, 1) * ss(0, .03, e) * ~roof; skin = sod(R, bpy.data.materials['lawn-sod'], g, c, shade(c, cov))
    H, n = grass(R, eyes, far, lambda a, b: q('track', a, b)); O = [o for o in (skin, H.done('lawn.more', g)) if o]; print(f'LAWN more: {n} blades, {int((show > .5).sum()) * h * h:.2f} square units, {time.time() - t0:.1f}s', flush=True); return O
