"""What grows on the turf. film.make() calls plant(cams, shot, S) once, when everything stands and before lawn.lay(): cams = [(camera matrix_world, lens)] along the shot, shot = its name ('22', '43-on' ...), S = film.Stage.

A garden is composed, not sprinkled. GARDENS says which garden belongs to which shot; a garden is a function that puts a few things in their places, in units of the island:
  hero      a portrait from out/raintrees.blend; the wide shots use its matching low-poly crown
  drift     a bed along a line: soil, low plants, taller ones in the middle, one flower colour
  steps     stepping stones along a line        trail   a gravel path with a stone edge that runs out in three stones
  hedge     a clipped hedge along a line        ferns   a ring round a trunk         rocks   three stones, big, middle, small
  pond      a small still pond with a stone rim
Players, tiles, roads, sand and doors stay free: free() refuses the place, and what fabric.greens() had put where a big tree now stands is taken away.

FOR lawn.py: after plant() these say where no blade may stand (stepping stones, paths, soil, rocks, water, trunks):
    meadow.bare(X, Y)  -> numpy bool array of the same shape, True = keep the grass out. Works in every shot, all False where nothing was planted
    Also: the northern street (fabric.ROADS[2]) runs UNDER the hill west of x = -1.4. Where the ground is higher than L.GROUND + .05 there is grass, whatever fabric.road_dist() says (see free())
Everything planted here is named 'meadow.*'."""
import bpy, math, os, sys, random, time, numpy as np
from bisect import bisect_left
from mathutils import Vector, Matrix, noise
import layout as L, fabric
import kit, plants
from kit import TAU, link, lin
from plants import Plant, ramped, species, polar, unit, UP, mound
OUT = kit.OUT; GOLD = 2.39996
plants.STOPS.update(ixora=['#B23A1C', '#D9552A', '#EE7440', '#F89A68', '#FCC7A4'], pink=['#D65E8E', '#EE86AC', '#F8A9C6', '#FCCBDC', '#FFEAF1'], lily=['#C9D0A0', '#ECEFD6', '#F9F9F0', '#FEFEFA', '#FFFFFF'])
SPOTS = []      # (x, y, radius) of everything that is not turf, filled by plant()
def bare(X, Y):
    X, Y = np.asarray(X), np.asarray(Y); B = np.zeros(X.shape, bool)
    # Lawn sends rows of the terrain in increasing Y order. A stepping
    # stone only affects a few of those rows. Also accept unordered points.
    rows = Y.ndim == 1 and np.all(Y[:-1] <= Y[1:])
    for x, y, r in SPOTS:
        i = slice(*Y.searchsorted((y-r, y+r))) if rows else ...
        B[i] |= (X[i] - x) ** 2 + (Y[i] - y) ** 2 < r * r
    return B

# ------------------------------------------------------------------ small things that plants.blend does not have
def star(P, c, n, r, m, shade=.6, petals=5, cup=.35, heart=None):
    """a little open flower: one face, the petals drawn by its outline"""
    n = unit(n); a = unit(n.orthogonal()); b = n.cross(a); t0 = P.r.uniform(0, 6); V = []
    for i in range(petals):
        for d, k, h in ((-.5, .34, .2), (-.27, .86, 1.), (.27, .86, 1.)): t = t0 + (i + d) / petals * TAU; V.append(P.v(c + (a * math.cos(t) + b * math.sin(t)) * r * k * 1.12 + n * r * cup * h, shade + (.12 if h == 1. else -.25), n))
    P.f(*V, m=m)
    if heart is not None: P.ball(c + n * r * .12, r * .17, .12, heart, 5, 3)
@species
def nestfern(v=0):
    """bird's nest fern: a shuttlecock of broad, shining, wavy leaves with a dark rib. .11 tall"""
    P = Plant(300 + v); r = P.r; lf = P.m(ramped('fresh')); n = (14, 17)[v]; T = (0, .12, .28, .46, .64, .80, .92, 1)
    for i in range(n):
        q = i / n; a = i * GOLD; d = polar(a, 1.28 - .82 * q + r.uniform(-.06, .06)); s = d.cross(UP).normalized(); l = r.uniform(.115, .150) * (.86 + .22 * math.sin(math.pi * q)); w0 = r.uniform(0, 6); k = l * r.uniform(.105, .13)
        P.blade([d * .008 + d * l * t - UP * l * (.08 + .42 * q) * t * t + s * l * .022 * math.sin(w0 + t * 9) for t in T], [k * x for x in (.30, .52, .84, 1., .96, .74, .40, 0)], UP - d * .3, .70 - .34 * q + r.uniform(-.05, .05), lf, fold=.34, tip=.14)
    return P
@species
def ladyfern(v=0):
    """a feathery fern, .09 tall and .22 wide: arching fronds, each with its two combs of leaflets"""
    P = Plant(310 + v); r = P.r; lf = P.m(ramped(('fresh', 'broad')[v])); n = 15
    for i in range(n):
        q = i / n; a = i * GOLD; d = polar(a, 1.25 - .80 * q); s = unit(d.cross(UP)); l = r.uniform(.115, .150); f = .30 + .50 * q; at = lambda t: d * .006 + d * l * t - UP * l * f * t * t; sh = .62 - .28 * q
        P.blade([at(t) for t in (0, .4, .75, 1)], [.0011, .0010, .0006, 0], UP, sh - .1, lf, fold=.3, tip=.05)
        for k in range(12):
            t = .14 + .82 * k / 11; g = unit(at(t + .03) - at(t - .03)); L_ = l * .30 * math.sin(math.pi * (.10 + .84 * t)) ** .8
            for x in (-1, 1): P.kite(at(t), s * x + g * .45 - UP * .12, UP - s * x * .15, L_, L_ * .34, sh + .16 * t + r.uniform(-.05, .05), lf)
    return P
@species
def rainlily(colour='pink', v=0):
    """rain lilies: a tuft of thin leaves and five open flowers, .075 tall. Meant to stand close together"""
    P = Plant(320 + v); r = P.r; lf = P.m(ramped('fresh')); fl = P.m(ramped(colour, 'petal')); eye = P.m(ramped('frangi', 'petal'))
    for i in range(24): q = math.sqrt((i + .5) / 24); a = i * GOLD; o = polar(a, 0) * q * .024; l = r.uniform(.042, .066); d = polar(a + r.uniform(-.5, .5), 1.45 - .65 * q); P.blade([o + d * l * t - UP * l * (.12 + .4 * q) * t * t for t in (0, .4, .75, 1)], [.0017, .0017, .0011, 0], polar(a + 1.57, .4), .46 + r.uniform(-.12, .12), lf, fold=.3, tip=.2)
    for i in range(5):
        a = i * GOLD + v; o = polar(a, 0) * (.006 + .019 * i / 5); h = r.uniform(.052, .076); d = unit(polar(a, 1.25) + UP * .3); C = [o + d * h * t + UP * h * .10 * t * t for t in (0, .5, 1)]; P.limb(C, [.0011, .0010, .0009], lf, 3, .5, cap=False); n = unit(d + polar(a, .3) * .45); u = unit(n.orthogonal()); w = n.cross(u); t0 = r.uniform(0, 1)
        for k in range(6): t = t0 + k / 6 * TAU; g = u * math.cos(t) + w * math.sin(t); P.broad(C[-1], g * .80 + n * .62, n - g * .5, .0205, .0118, .50 + .14 * (k % 2), fl, .28, .18, .22)
        P.ball(C[-1] + n * .006, .0026, .15, eye, 5, 3)
    return P
@species
def spiderlily(v=0):
    """spider lily, .12 tall: long shining strap leaves, above them wheels of thin white petals"""
    P = Plant(330 + v); r = P.r; lf = P.m(ramped('broad')); fl = P.m(ramped('lily', 'petal'))
    for i in range(20): q = i / 20; a = i * GOLD; d = polar(a, 1.32 - .92 * q); l = r.uniform(.095, .130); P.blade([d * .006 + d * l * t - UP * l * (.12 + .50 * q) * t * t for t in (0, .25, .5, .75, .92, 1)], [.0038, .0066, .0076, .0066, .0036, 0], UP - d * .2, .66 - .30 * q + r.uniform(-.06, .06), lf, fold=.30, tip=.12)
    for i in range(3):
        a = i / 3 * TAU + .6 * v; d = unit(polar(a, 1.12)); h = (.112, .098, .088)[i]; P.limb([d * h * t for t in (0, .5, 1)], [.0022, .0019, .0017], lf, 5, .62, cap=False)
        for j in range(5):
            b = j / 5 * TAU + i; n = unit(polar(b, .45) + d * .35); c = d * h + n * .014; u = unit(n.orthogonal()); w = n.cross(u)
            for k in range(6): t = k / 6 * TAU + j; g = u * math.cos(t) + w * math.sin(t); P.blade([c + (g * s_ + n * z_) * .026 for s_, z_ in ((0, 0), (.42, .20), (.82, .10), (1.05, -.22))], [.0016, .0018, .0013, 0], n, .62, fl, tip=.12)
    return P
@species
def ixora(colour='ixora', v=0):
    """ixora, the clipped flower hedge of the city: a dense low cushion with round heads of tiny four-pointed flowers. .085 tall"""
    P = Plant(340 + v); r = P.r; lf = P.m(ramped('broad')); fl = P.m(ramped(colour, 'petal')); R_ = Vector((.070, .066, .050)); c0 = Vector((0, 0, .030)); mound(P, c0, R_, 120, .024, lf, .44, 2, .52, low=-.55, jag=.05, wild=.3)
    for i in range((13, 10)[v]):
        n = (13, 10)[v]; z = 1 - .92 * (i + .4) / n; h = math.sqrt(1 - z * z); a = i * GOLD + v; o = Vector((h * math.cos(a), h * math.sin(a), z)); p = c0 + Vector((o.x * R_.x, o.y * R_.y, o.z * R_.z)) * 1.06; ax = unit(o + UP * .35); u = unit(ax.orthogonal()); w = ax.cross(u); s = r.uniform(.0125, .0175)
        for k in range(17): zz = 1 - .80 * (k + .5) / 17; hh = math.sqrt(1 - zz * zz); b = k * GOLD; q = u * hh * math.cos(b) + w * hh * math.sin(b) + ax * zz; star(P, p + q * s, q, .0056, fl, .46 + .22 * zz + r.uniform(-.1, .1), 4, .1)
    return P
@species
def carpet(colour='lily', v=0):
    """ground cover: a flat cushion of small leaves with little flowers in it, .035 tall, .20 wide"""
    P = Plant(350 + v); r = P.r; lf = P.m(ramped('broad')); fl = P.m(ramped(colour, 'petal')); eye = P.m(ramped('frangi', 'petal')); n = 230
    for i in range(n):
        q = math.sqrt((i + .5) / n); a = i * GOLD; rr = .100 * q * (1 + .12 * math.sin(3 * a + v)); h = .026 * (1 - q ** 3) + r.uniform(.002, .010); p = Vector((rr * math.cos(a), rr * math.sin(a), h)); P.oval(p, polar(r.uniform(0, TAU), r.uniform(.1, .8)) + polar(a, .1) * .5, UP + polar(a, 0) * .3 * q, r.uniform(.016, .023), .0125, .40 + .22 * (h / .036) + r.uniform(-.12, .12), lf, unit(UP + polar(a, 0) * .5 * q), .5, sharp=2)
    for i in range(15): q = math.sqrt((i + .5) / 15); a = i * GOLD + 1 + v; rr = .088 * q; star(P, Vector((rr * math.cos(a), rr * math.sin(a), .030 * (1 - q ** 3) + .010)), UP + polar(a, 0) * .5 * q, r.uniform(.0085, .0115), fl, .60, 5, .25, eye)
    return P

# ------------------------------------------------------------------ stone, soil, water
def ground_mat(name, colour, **k):
    m = kit.mat(f'meadow-{name}', colour, **k); return m
def speckle(m, a, b, scale=30., amount=.5, moss=0.):
    """two tones of the same stone, and moss where it lies flat and old"""
    if m.get('speckle'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; src = next(q for q in n if q.type == 'RGB').outputs[0]; to = [k.to_socket for k in src.links]; tc = n.new('ShaderNodeTexCoord'); g = n.new('ShaderNodeNewGeometry')
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 5; l.new(g.outputs['Position'], t.inputs['Vector']); r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = .5 - .2 * amount, .5 + .2 * amount; e[0].color, e[1].color = kit.rgba(a), kit.rgba(b); l.new(t.outputs[0], r.inputs[0]); out = r.outputs[0]
    if moss:
        z = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], z.inputs[0]); t2 = n.new('ShaderNodeTexNoise'); t2.inputs['Scale'].default_value = 17; t2.inputs['Detail'].default_value = 4; l.new(g.outputs['Position'], t2.inputs['Vector']); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l.new(z.outputs[2], q.inputs[0]); l.new(t2.outputs[0], q.inputs[1]); f = n.new('ShaderNodeMapRange'); f.interpolation_type = 'SMOOTHSTEP'; f.inputs[1].default_value = .42; f.inputs[2].default_value = .56; f.inputs[4].default_value = moss; l.new(q.outputs[0], f.inputs[0])
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; s = [i for i in x.inputs if i.enabled]; l.new(f.outputs[0], s[0]); l.new(out, s[1]); s[2].default_value = kit.rgba('#6E9440'); out = [i for i in x.outputs if i.enabled][0]
    [l.new(out, s) for s in to]; m['speckle'] = 1; return m
def slab_mat(): return speckle(ground_mat('slab', '#CDC2AF', rough=.70, bump=.12, bump_scale=60, var=.10, ao=.45, ao_dist=.05, spec=.3), '#BDB19D', '#DDD3C1', 22, .8)
def rock_mat(): return speckle(ground_mat('rock', '#A79E92', rough=.82, bump=.45, bump_scale=34, var=.12, ao=.6, ao_dist=.07, spec=.25), '#857C72', '#C2B9AB', 14, .9, moss=.85)
def soil_mat(): return speckle(ground_mat('soil', '#5A4030', rough=.95, bump=.9, bump_scale=120, ao=.5, ao_dist=.04, spec=.12), '#3E2C20', '#7A5A42', 60, 1.)
def sand_mat(): return speckle(ground_mat('gravel', '#E3CDA8', rough=.92, bump=.35, bump_scale=160, ao=.3, ao_dist=.04, spec=.15), '#D2B78E', '#EEDCBC', 40, 1.)
_S = {}
def once(key, fn):
    try: _S[key].name
    except (KeyError, ReferenceError): _S[key] = fn()
    return _S[key]
def solid(name, V, F, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.polygons.foreach_set('use_smooth', [smooth] * len(F)); [me.materials.append(x) for x in (m if isinstance(m, (list, tuple)) else [m])]; me.update(); return me
def slab(v):
    """a stepping stone: a flat, worn, not quite round slab about .15 across, its top .016 above the turf"""
    def make():
        r = random.Random(60 + v); n = 40; a, b = [(r.uniform(.05, .09), r.uniform(0, 6)), (r.uniform(.02, .055), r.uniform(0, 6))], r.uniform(.78, .95); ph = r.uniform(0, 6); w = lambda t: .076 * (1 + a[0][0] * math.sin(2 * t + a[0][1]) + a[1][0] * math.sin(3 * t + a[1][1]) + .035 * math.sin(5 * t + ph)); V, F = [], []; R_ = ((1.02, -.03), (1.02, .006), (1.012, .0115), (.992, .0150), (.955, .0166), (.60, .0170), (.25, .0168))
        for k, z in R_: V += [(w(i / n * TAU) * k * math.cos(i / n * TAU), w(i / n * TAU) * k * b * math.sin(i / n * TAU), z + (.0014 * noise.noise(Vector((k * math.cos(i / n * TAU) * 3, k * math.sin(i / n * TAU) * 3, v))) if z > .012 else 0)) for i in range(n)]
        V.append((0, 0, .0172)); c = len(V) - 1; m = len(R_)
        F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [((m - 1) * n + i, (m - 1) * n + (i + 1) % n, c) for i in range(n)]; return solid(f'slab-{v}', V, F, slab_mat())
    return once(('slab', v), make)
def rock(v):
    """a boulder about .16 across: broad worn planes with soft edges"""
    def make():
        import bmesh
        r = random.Random(80 + v); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); cut = [(unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.25, .8))), r.uniform(.62, .90)) for _ in range(11)]; off = Vector((v * 3.7, 1.3 * v, .7))
        for q in bm.verts:
            p = q.co.normalized() * 1.0
            for n, d in cut:
                k = p.dot(n) - d
                if k > 0: p = p - n * k * .93
            p = p * (1 + .10 * noise.noise(p * 1.3 + off) + .035 * noise.noise(p * 4.1 + off)); q.co = Vector((p.x * .098, p.y * .078, p.z * .066))
        me = bpy.data.meshes.new(f'rock-{v}'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(rock_mat()); return me
    return once(('rock', v), make)

# ------------------------------------------------------------------ one garden
def curve(P, n=10): return [Vector((x, y, 0)) for x, y in L.spline([tuple(p[:2]) for p in P], n, closed=False)] if len(P) > 2 else [Vector((*P[0][:2], 0)).lerp(Vector((*P[1][:2], 0)), i / n) for i in range(n + 1)]
def walk(P, step, n=24):
    """evenly spaced points along a line, with its direction and how far along it is, 0..1"""
    C = curve(P, n); D = [0.]
    for a, b in zip(C, C[1:]): D.append(D[-1] + (b - a).length)
    m = max(1, round(D[-1] / step)); out = []; k = 0
    for i in range(m + 1):
        s = D[-1] * i / m
        while k < len(C) - 2 and D[k + 1] < s: k += 1
        t = (s - D[k]) / max(1e-9, D[k + 1] - D[k]); g = C[k + 1] - C[k]; out.append((C[k].lerp(C[k + 1], t), math.atan2(g.y, g.x), i / m))
    return out
class Garden:
    def __init__(s, shot, S, seed=1):
        s.shot, s.S, s.r, s.O, s.mid, s.n = shot, S, random.Random(seed), [], {}, 0; g = bpy.data.objects['ground']; me = g.data; n = len(me.vertices); co = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); nx = int(np.argmax(np.abs(np.diff(co[:, 1])) > 1e-6)) + 1; s.gx, s.gy = co[:nx, 0].astype('f8'), co[::nx, 1].astype('f8'); s.f = {'z': co[:, 2].reshape(-1, nx)}
        for k in ('shore', 'quay', 'paved'): v = np.empty(n, 'f4'); me.attributes[k].data.foreach_get('value', v); s.f[k] = v.reshape(-1, nx)
        # Ground lookups during planting are scalar. Keep the axes as
        # Python floats and bisect them, also on the extended sea rim.
        s.gx, s.gy = s.gx.tolist(), s.gy.tolist()
        s.eyes, ways, _ = S.garden_view; s.t = [ways.f['track'], ways.f['road']]
        # At the top of the hill the lens can sit just above the grass.
        # Keep the plants in front of it low enough to see down the street.
        s.low_lenses = [(float(C[0]), float(C[1])) for R,C,f in s.eyes.q
                        if C[2] < s.z(C[0], C[1]) + .31]
        if shot.split('-')[0] == '31':
            import paving
            paving.roadbed(me, co, s.f['paved'])
            # The backs of the infill shops can come between the lens
            # and the garden at the crest. Clear only this sliver of the
            # foreground, in the beauty, the holdout and the piece pass.
            for _, (x,y,z), _ in s.eyes.q:
                if z > s.z(x,y) + .90: continue
                S.clear(x-1., x+1., y-1.1, y+.5, what=('fab.',))
        O = bpy.data.objects; up = [k for k in L.PLACE if O.get(k) and not O[k].hide_render]; s.marks = [(*L.PLACE[k][:2], .88 * fabric.KEEP.get(k.split('.')[0], 1.) * L.PLACE[k][3]) for k in up]; s.houses = [(o.location.x, o.location.y, o.rotation_euler.z, o.dimensions.x / 2, o.dimensions.y / 2) for o in O if o.name.startswith('fab.') and not o.hide_render]
        s.greens = [o for o in bpy.data.objects if o.name.startswith('green.') and not o.hide_render]; s.roads = any(o.name.startswith('road') and not o.hide_render for o in bpy.data.objects); s.holdout = shot.endswith(('-mask', '-piece')); s.masters = {}
    # what the place is like
    def at(s, k, x, y):
        i = min(max(bisect_left(s.gx, x) - 1, 0), len(s.gx) - 2)
        j = min(max(bisect_left(s.gy, y) - 1, 0), len(s.gy) - 2)
        u = (x - s.gx[i]) / (s.gx[i + 1] - s.gx[i])
        v = (y - s.gy[j]) / (s.gy[j + 1] - s.gy[j])
        A = s.f[k]
        return float(A[j, i]) * (1-u)*(1-v) + float(A[j, i+1])*u*(1-v) + float(A[j+1, i])*(1-u)*v + float(A[j+1, i+1])*u*v
    def z(s, x, y): return s.at('z', x, y)
    def near(s, k, x, y): u, v = min(max((x + 13.5) / .05, 0), 538.9), min(max((y + 8.4) / .05, 0), 334.9); i, j = int(u), int(v); u, v, A = u - i, v - j, s.t[k]; return float(A[j, i] * (1 - u) * (1 - v) + A[j, i + 1] * u * (1 - v) + A[j + 1, i] * (1 - u) * v + A[j + 1, i + 1] * u * v)
    def free(s, x, y, r=.03, sand=False):
        """is there turf for something of this radius?"""
        if any((x-a)**2 + (y-b)**2 < (.52+r)**2 for a,b in s.low_lenses): return False
        if s.at('shore', x, y) < (.30 if sand else .60) or s.at('quay', x, y) < .20 + r or s.at('paved', x, y) > .35 or s.near(0, x, y) < .475 + r: return False
        if any(math.hypot(x - a, y - b) < c + r for a, b, c in s.marks): return False
        for a, b, t, w, d in s.houses:
            u, v = x - a, y - b
            if abs(u * math.cos(t) + v * math.sin(t)) < w + r and abs(v * math.cos(t) - u * math.sin(t)) < d + r: return False
        return not (s.roads and s.z(x, y) < L.GROUND + .05 and s.near(1, x, y) < .085 + r)
    # what is put there
    def place(s, me, x, y, k=1., turn=None, sink=.004, tilt=0., dz=0.):
        o = bpy.data.objects.new(f'meadow.{s.n:04d}', me); s.n += 1; link(o); t = s.r.uniform(0, TAU) if turn is None else turn; o.location = (x, y, s.z(x, y) - sink + dz); o.rotation_euler = (tilt * math.cos(t * 3), tilt * math.sin(t * 3), t); o.scale = (k,) * 3 if not hasattr(k, '__len__') else k; s.O.append(o); return o
    def sheet(s, name, V, F, m):
        """something that lies on the ground as one piece: a bed, a path, water"""
        o = bpy.data.objects.new(f'meadow.{s.n:04d}', solid(name, V, F, m)); s.n += 1; link(o); s.O.append(o); q = V[len(V) // 2]; s.mid[o.name] = (q[0], q[1]); return o
    def old(s, *names):
        """a finished plant out of plants.blend"""
        n = names[s.r.randrange(len(names))]; o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH':
            if n not in s.masters:
                with bpy.data.libraries.load(os.path.join(OUT, 'plants.blend')) as (a, b): b.objects = [n]
                s.masters[n] = b.objects[0]
            o = s.masters[n]
        return o.data
    def new(s, fn, *a):
        key = (fn.__name__, a)
        if key not in s.masters: o = fn(*a); s.masters[key] = o.data; bpy.data.objects.remove(o)
        return s.masters[key]
    def mesh(s, what):
        """'nestfern' 'ixora:pink' 'shrub-0' ...: a kind by name, any of its variants"""
        n, _, c = what.partition(':'); v = s.r.randrange(2)
        if n in ('nestfern', 'ladyfern', 'spiderlily'): return s.new(globals()[n], v)
        if n in ('ixora', 'carpet', 'rainlily'): return s.new(globals()[n], *((c or {'ixora': 'ixora', 'carpet': 'lily', 'rainlily': 'pink'}[n]), v))
        if n in ('slab', 'rock'): return globals()[n](s.r.randrange(5))
        return s.old(n)
    def drift(s, P, W, kinds, gap=.075, soil=True, tall=None, lift=.35, sand=False):
        """a bed along the line P, W wide in the middle and running out at both ends. kinds = [(kind, share, scale)]; tall = the same for a few higher ones along the middle"""
        C = walk(P, .05); w = lambda t: W * .5 * (math.sin(math.pi * min(1, max(0, .06 + .88 * t))) ** .55); N = [Vector((-math.sin(a), math.cos(a), 0)) for _, a, _ in C]; wob = [.80 + .40 * (noise.noise(Vector((p.x * 3.1, p.y * 3.1, 5.))) + .5) for p, _, _ in C]
        ok = [i for i, (p, _, t) in enumerate(C) if s.free(p.x, p.y, w(t) * .6, sand)]
        if len(ok) < 3: return []
        C, N, wob = [q[ok[0]:ok[-1] + 1] for q in (C, N, wob)]; m = len(C) - 1; C = [(p, a, i / m) for i, (p, a, _) in enumerate(C)]
        def edge(p, n, d):      # the soil stops where the turf stops
            for f in (1., .85, .7, .55, .4, .2):
                if s.free(*(p + n * d * f)[:2], .0, sand): return d * f
            return d * .1
        if soil:
            K = (-1., -.86, -.5, 0, .5, .86, 1.); H = (-.012, .008, .020, .025, .020, .008, -.012); V = [(q.x, q.y, s.z(q.x, q.y) + h * min(1, 9 * min(t, 1 - t) + .15) - .001) for (p, _, t), n, b in zip(C, N, wob) for e in [(edge(p, n, -w(t) * b * 1.10), edge(p, n, w(t) * b * 1.10))] for k, h in zip(K, H) for q in [p + n * abs(k) * e[k > 0]]]; m = len(K); F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(C) - 1) for j in range(m - 1)]; bed = s.sheet('soil', V, F, soil_mat())
            first = len(SPOTS)
            SPOTS.extend((p.x + n.x * k * w(t) * b, p.y + n.y * k * w(t) * b, max(.03, w(t) * b * .42)) for (p, _, t), n, b in zip(C, N, wob) for k in (-.55, 0, .55))
        # Index accepted centres once. No candidate needs to search the
        # full length of the bed, even for the island-wide views.
        put, nearby = [], {}
        cell = gap * (2.4 if tall else 1.)
        for kind_list, g, inner in ((tall or [], gap * 2.4, .35), (kinds, gap, 1.)):
            for _ in range(int(30 * len(C) * max(1, W / gap))):
                if not kind_list: break
                i = s.r.randrange(len(C)); p, _, t = C[i]; k = s.r.uniform(-1, 1) * inner; q = p + N[i] * k * w(t) * wob[i]; gg = g * (.85 if abs(k) > .7 else 1.)
                ix, iy = math.floor(q.x / cell), math.floor(q.y / cell)
                if any((q.x-a)**2 + (q.y-b)**2 < ((gg+c)/2)**2 for a,b,c in nearby.get((ix, iy), ())): continue
                if not s.free(q.x, q.y, .03, sand): continue
                for ii in (ix-1, ix, ix+1):
                    for jj in (iy-1, iy, iy+1):
                        nearby.setdefault((ii,jj), []).append((q.x,q.y,gg))
                u = s.r.random() * sum(c[1] for c in kind_list)
                for c in kind_list:
                    u -= c[1]
                    if u <= 0: break
                size = c[2] * (1 - .30 * abs(k) ** 2) * (1 - .25 * (abs(2 * t - 1) ** 3)) * s.r.uniform(.88, 1.12); put.append((q.x, q.y, gg)); s.place(s.mesh(c[0]), q.x, q.y, size, dz=.016 * (1 - k * k) if soil else 0.)
        if soil and (len(put) < 5 or len(C) < 8):      # nothing found room to grow: no bare patch either, the turf goes on
            print('EMPTY BED', round(C[0][0].x, 2), round(C[0][0].y, 2), len(put), flush=True); SPOTS[first:first + 3 * len(C)] = []
            s.O.remove(bed); s.mid.pop(bed.name, None); bpy.data.objects.remove(bed)
        return put
    def ferns(s, x, y, r0, r1, kinds, gap=.10, gaps=.35):
        """a ring round a trunk: it closes nearly everywhere, runs out where the grass comes in"""
        put = []
        for _ in range(1600):
            a = s.r.uniform(0, TAU); d = math.sqrt(s.r.uniform(r0 * r0, r1 * r1)); q = (x + d * math.cos(a), y + d * math.sin(a))
            if noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, x))) + .5 < gaps * (d / r1) or any(math.hypot(q[0] - b, q[1] - c) < gap for b, c in put) or not s.free(*q): continue
            k = kinds[s.r.randrange(len(kinds))]; put.append(q); s.place(s.mesh(k[0]), *q, k[1] * s.r.uniform(.82, 1.15) * (1.08 - .3 * (d - r0) / max(.01, r1 - r0)))
        SPOTS.append((x, y, r0 + .03)); return put
    def steps(s, P, step=.165, size=1., jump=()):
        for i, (p, a, t) in enumerate(walk(P, step)):
            if i in jump or not s.free(p.x, p.y, .06 * size): continue
            q = p + Vector((-math.sin(a), math.cos(a), 0)) * s.r.uniform(-.014, .014); k = size * s.r.uniform(.88, 1.08); s.place(slab(s.r.randrange(5)), q.x, q.y, (k, k, 1.), a + math.pi / 2 + s.r.uniform(-.25, .25), 0., .02); SPOTS.append((q.x, q.y, .074 * k))
    def trail(s, P, w=.10, joins=False):      # joins: the far end meets a road, level with it, and needs no stones
        C = [(p, a) for p, a, _ in walk(P, .04)]; e = w * .5; K = ((-e - .016, -.02), (-e - .015, .010), (-e - .002, .012), (-e, .005), (0, .009), (e, .005), (e + .002, .012), (e + .015, .010), (e + .016, -.02)); M_ = (1, 1, 1, 0, 0, 1, 1, 1); m = len(K); V = []
        for i, (p, a) in enumerate(C):
            for k, h in K: q = p + Vector((-math.sin(a), math.cos(a), 0)) * k; V.append((q.x, q.y, s.z(q.x, q.y) + h - (.024 if i == 0 or i == len(C) - 1 and not joins else 0)))
        F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(C) - 1) for j in range(m - 1)]; s.sheet('trail', V, F, [sand_mat(), slab_mat()]).data.polygons.foreach_set('material_index', [M_[j] for _ in range(len(C) - 1) for j in range(m - 1)]); SPOTS.extend((p.x, p.y, e + .03) for p, _ in C)
        for (p, a), z in ((C[0], -1), (C[-1], 1))[:1 if joins else 2]:      # a path is never cut off: it runs out in three stones
            for d, k in ((.10, .78), (.225, .64), (.335, .48)):
                q = p + Vector((math.cos(a), math.sin(a), 0)) * d * z * w / .12 + Vector((-math.sin(a), math.cos(a), 0)) * s.r.uniform(-.02, .02)
                if s.free(q.x, q.y, .04): s.place(slab(s.r.randrange(5)), q.x, q.y, (k, k, 1.), a + math.pi / 2 + s.r.uniform(-.3, .3), 0., .018); SPOTS.append((q.x, q.y, .074 * k))
    def hedge(s, P, h=.075, w=.07, piece=.20):
        me = s.new(plants.hedge, piece * 1.04, w, h, .62); C = walk(P, piece)
        for (a, _, _), (b, _, _) in zip(C, C[1:]):
            c = (a + b) / 2; g = b - a
            if s.free(c.x, c.y, .04): s.place(me, c.x, c.y, (g.length / piece, 1, s.r.uniform(.97, 1.03)), math.atan2(g.y, g.x) + (math.pi if s.r.random() < .5 else 0), .008); SPOTS.append((c.x, c.y, .05)); SPOTS.append((a.x, a.y, .05))
    def rocks(s, x, y, k=1., turn=0.):
        """big, middle, small: never in a row, never the same distance"""
        for d, a, z in ((0, 0, 1.), (.135, .5, .62), (.120, 2.3, .40)):
            p = (x + d * k * math.cos(turn + a), y + d * k * math.sin(turn + a))
            if s.free(*p, .04, True): s.place(rock(s.r.randrange(5)), *p, k * z, turn + a * 2.1 + s.r.uniform(0, 1), -.012 * k * z); SPOTS.append((*p, .07 * k * z))
    def pond(s, x, y, a, b, turn=0., reeds=2.2):
        """still dark water that mirrors the sky, a rim of flat stones, lily pads, one flower open"""
        q = lambda t, k: (x + a * k * math.cos(t) * math.cos(turn) - b * k * math.sin(t) * math.sin(turn) * (1 + .18 * math.cos(t + 1)), y + a * k * math.cos(t) * math.sin(turn) + b * k * math.sin(t) * math.cos(turn) * (1 + .18 * math.cos(t + 1))); top = max(s.z(*q(i / 24 * TAU, k)) for i in range(24) for k in (0, .5, 1.)) + .006; n = 64
        W = once('pond', lambda: kit.mat('meadow-pond', '#16443F', rough=.03, ao=0, spec=.6, coat=0.)); V = [(x, y, top)] + [(*q(i / n * TAU, 1.03), top) for i in range(n)]; s.sheet('pond', V, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], W); t = 0.
        while t < TAU - .12:
            k = s.r.uniform(.52, .86); w = .155 * k; p = q(t + w * .5 / a, 1.06); d = math.atan2(p[1] - y, p[0] - x); s.place(rock(s.r.randrange(5)), *p, (k, k * .82, k * .55), d + math.pi / 2 + s.r.uniform(-.2, .2), .0); s.O[-1].location.z = top + s.r.uniform(-.006, .004); t += w / math.hypot(a * math.sin(t), b * math.cos(t)) * .86
        pad = once('pad', lambda: solid('pad', [(0, 0, 0)] + [(.030 * math.cos(u), .030 * math.sin(u), .0015) for u in [.22 + i / 20 * (TAU - .44) for i in range(21)]], [(0, i + 1, i + 2) for i in range(20)], kit.leafy('leaf', bump=0)))
        for u, k, z in ((.4, .55, 1.), (.75, .72, .8), (.2, .30, .7), (3.5, .62, 1.), (3.9, .42, .75), (4.2, .74, .85)): p = q(u, k); s.place(pad, *p, z, None, 0); s.O[-1].location.z = top + .002
        fl = s.new(bloom); p = q(.52, .62); s.place(fl, *p, 1., 0., 0); s.O[-1].location.z = top + .003; SPOTS.extend((*q(i / 8 * TAU, .55), min(a, b) * .62) for i in range(8)); SPOTS.append((x, y, min(a, b)))
        for d in (-.5, -.15, .2, .55): p = q(reeds + d, 1.30); s.free(*p, .02) and s.place(s.old('grass-1'), *p, s.r.uniform(.5, .66))
    def scatter(s, kind, x, y, r, n, k, flat=False):
        for _ in range(n): a, d = s.r.uniform(0, TAU), r * math.sqrt(s.r.random()); p = (x + d * math.cos(a), y + d * math.sin(a)); s.free(*p) and s.place(s.mesh(kind), *p, k * s.r.uniform(.8, 1.2))
    def tree(s, kind, x, y, k=1., turn=None, sink=.01): o = s.place(s.old(kind), x, y, k, turn, sink); SPOTS.append((x, y, .05 * (k if not hasattr(k, '__len__') else k[0]))); return o
    def clear(s, x, y, r):
        """takes away what fabric.greens() had put there"""
        n = 0
        for o in s.greens:
            p = o.matrix_world.translation
            if math.hypot(p.x - x, p.y - y) < r and p.z > -5: o.hide_render = True; o.location.z -= 40; n += 1      # shot 6 switches hide_render back on by itself, so they also go down
        return n
    def hero(s, kind, x, y, k=1., turn=0., away=None, far=False):
        from raintrees import TREES
        tree = TREES[kind]
        width = tree['wide'] * k
        m = 'raintree-' + kind + ('-far' if far else '')
        if m not in s.masters:
            with bpy.data.libraries.load(os.path.join(OUT, 'raintrees.blend')) as (a, b):
                names = [n for n in a.objects if n.endswith('-far')] if far else [m]
                b.objects = names.copy()
            s.masters.update({n: o.data for n, o in zip(names, b.objects)})
        o = s.place(s.masters[m], x, y, k, turn, .007)
        o.name = 'meadow.' + m
        s.clear(x, y, width * .32 if away is None else away)
        SPOTS.append((x, y, 1.8 * tree['trunk'] * k))
        return o

    def trim(s):
        """Cull after planting so removing an off-screen plant never changes
        the seed of its neighbours. Keep trees and their cast shadows."""
        low = [o for o in s.O if o.name not in s.mid and not o.data.name.startswith('raintree-')]
        if not low: return
        x, y, z = np.array([tuple(o.location) for o in low], 'f4').T
        d = s.eyes(x, y, z + .085, air=.29)
        limit = 1e9 if s.shot == 'P' else 6. if s.eyes.travelling else 99      # P opens on the whole island from above, with the flowers of the shot before
        gone = {o for o, a in zip(low, d) if a >= limit and not o.data.name.startswith('frangipani')}
        s.O = [o for o in s.O if o not in gone]
        if gone and s.eyes.travelling: bpy.data.batch_remove(ids=list(gone))
        else:
            for o in gone: bpy.data.objects.remove(o, do_unlink=True)

@species
def bloom():
    """a pink water lily, open"""
    P = Plant(360); fl = P.m(ramped('pink', 'petal')); eye = P.m(ramped('frangi', 'petal'))
    for n, e, l, sh in ((9, .35, .024, .55), (8, .75, .021, .70), (6, 1.1, .016, .85)):
        for i in range(n): d = polar(i / n * TAU + e, e); P.broad(d * .003, d, UP - d * .4, l, l * .42, sh, fl, -.12, .3, .10)
    P.ball(UP * .008, .0045, .15, eye, 7, 4); return P

# ------------------------------------------------------------------ the gardens, one by one
PINK = [('rainlily:pink', 7, 1.18), ('ladyfern', 1, .60)]
def west(g):
    """22, 24, 26 and the board: the big lawn inside the ring by the Botanic Gardens. A stone path swings in from the corner of the picture to the kerb where the three are, pink lilies go on along the kerb behind it; nothing is higher than a hand"""
    g.steps([(-8.42, 1.22), (-8.78, .86), (-9.16, .52), (-9.10, .10), (-9.22, -.26), (-9.62, -.46)], .185, 1.05)
    g.drift([(-9.50, -.88), (-9.25, -1.28), (-8.90, -1.70), (-8.42, -2.06)], .30, PINK, .054, tall=[('nestfern', 2, .85), ('shrub-0', 1, .50)])
    g.rocks(-8.62, .18, 1.1, .7); g.drift([(-8.36, .55), (-8.50, .22), (-8.52, -.10), (-8.40, -.38)], .30, [('ladyfern', 3, .75), ('nestfern', 2, .75), ('spiderlily', 1, .85)], .095)
    g.drift([(-8.30, -1.02), (-8.05, -1.30), (-7.95, -1.72)], .34, [('ixora:ixora', 3, .95), ('shrub-0', 1, .55)], .105)
def west_gate(g):
    """21: the same lawn a little further north, under the die"""
    g.steps([(-8.72, 1.98), (-9.02, 1.62), (-9.34, 1.52), (-9.60, 1.30)], .175, .95); g.drift([(-9.42, .62), (-9.44, .88), (-9.30, 1.14)], .20, PINK, .050); g.drift([(-9.22, 1.86), (-9.02, 2.10), (-8.78, 2.34)], .18, [('ladyfern', 2, .65), ('nestfern', 1, .6)], .085)
def dunes(g):
    """the strip outside the ring there, towards the beach"""
    g.drift([(-10.98, 1.20), (-10.84, 1.55), (-10.70, 1.82)], .135, PINK, .054, sand=True)
    g.rocks(-11.02, .74, .9, 2.4); g.drift([(-10.98, .52), (-11.08, .22), (-11.10, -.12)], .22, [('spiderlily', 3, .80), ('ladyfern', 1, .6)], .09)
    for x, y, k in ((-11.16, .95, .62), (-11.30, .72, .5), (-10.93, .96, .5), (-11.35, .30, .55), (-11.0, -.62, .5), (-11.16, -.55, .6)): g.free(x, y, .02, True) and g.place(g.old('grass-1'), x, y, k)
def roof22(g):
    g.hero('elder', -7.72, -.76, 1.21, .47)
    canopy(g, -1)
def roof24(g):
    g.hero('twin', -8.55, 1.93, 1.18, 2.03)
    canopy(g, 1)
def stadium(g):
    """60: stones lead from the ring to the open gate; lilies on the near side run up to the bag; the dome gets a skirt of ferns and ixora; a clipped hedge keeps the road out"""
    g.steps([(8.72, .06), (8.36, .16), (8.02, -.04), (7.72, .10), (7.52, .46)], .185, 1.05)
    g.drift([(8.42, -.98), (7.98, -.74), (7.55, -.72), (7.14, -.52)], .27, PINK, .054, tall=[('nestfern', 1, .75)])
    A = lambda a, r: (7.75 + r * math.cos(math.radians(a)), 1.75 + r * math.sin(math.radians(a))); g.drift([A(a, 1.40) for a in range(-88, -6, 11)], .20, [('ixora:ixora', 3, .85), ('ladyfern', 2, .7), ('shrub-0', 1, .5)], .088)
    g.hedge([(6.88, -1.20), (6.90, -.80), (6.89, -.40)], .070, .075); g.hedge([(6.82, .34), (6.74, .56), (6.64, .78)], .070, .075, .16); g.rocks(8.30, -.42, 1.0, 2.6); g.drift([(8.52, -.20), (8.44, -.44), (8.40, -.70)], .22, [('ladyfern', 3, .7), ('nestfern', 1, .7)], .09)
    g.drift([(9.98, .62), (9.93, .22), (9.90, -.15)], .16, [('spiderlily', 2, .75), ('ladyfern', 1, .6)], .085, sand=True)
def roof60(g):
    g.hero('avenue', 6.10, .60, .72, .83)
def changi(g):
    """11, 84: a white and pink border runs from the right corner along the kerb to the three; stones and beach grass where the lawn meets the sand. The way the durian rolls in stays open"""
    g.drift([(11.42, 3.46), (11.32, 2.98), (11.18, 2.52), (10.98, 2.10)], .26, [('rainlily:pink', 4, .95), ('carpet:lily', 2, .8)], .055, tall=[('spiderlily', 1, .72)])
    g.rocks(11.18, 1.62, .95, .4); g.drift([(11.42, 2.02), (11.24, 1.80), (11.00, 1.62)], .18, [('ladyfern', 2, .65), ('spiderlily', 1, .7)], .09, sand=True)
    for x, y, k in ((10.86, 1.40, .55), (10.96, 1.32, .42), (11.52, 1.92, .5), (11.62, 2.06, .6), (10.56, 1.18, .42)): g.free(x, y, .02, True) and g.place(g.old('grass-1'), x, y, k)
    A = lambda a, r: (7.75 + r * math.cos(math.radians(a)), 1.75 + r * math.sin(math.radians(a))); g.drift([A(a, 1.40) for a in range(-34, 26, 10)], .20, [('ixora:ixora', 3, .85), ('ladyfern', 2, .7)], .09)
    g.drift([(9.78, 3.42), (9.62, 3.02), (9.66, 2.74)], .20, [('rainlily:pink', 4, .9), ('ladyfern', 1, .55)], .055); g.hedge([(10.98, 3.75), (11.16, 3.42), (11.36, 3.16)], .065, .07, .16)
def roof11(g):
    # Two opposing arches on the approach. The folded leaves keep the
    # same rhythm of trunks against the evening sky.
    dusk = g.shot == '84'
    # The incoming fruit passes to the east of both rows in 11 and 84.
    g.trail([(8.78, 3.67), (8.82, 3.38), (8.98, 2.96), (9.24, 2.41), (9.18, 1.77)], .145)
    for x, y, turn in ((8.66, 2.94, .28), (9.28, 2.90, 3.30),
                       (8.51, 3.49, -.24), (9.07, 3.43, 2.91)):
        g.hero('dusk' if dusk else 'avenue', x, y, .39 if dusk else .325, turn, away=.29)
def coast_trees(g):
    # Both are behind the track. The leaning tree points down the coast,
    # away from the lanterns. Keep the shophouses open between them.
    g.hero('wind', -5.19, -2.71, .40, .18)
    g.hero('dusk', -2.82, -3.28, .47, -.26)
def breezy(g):
    g.hero('wind', 1.19, -3.78, .425, .11, away=.21)
    g.hero('wind', 5.15, -3.66, .48, .18, away=.22)

def meadow_north(g):
    """31, 33 and the board: the long green between the ring and the flats. A gravel path wanders through it, beds left and right of it, frangipani on the open lawn"""
    # When the camera is just above the crest, take the path round its
    # back. Its near edge would otherwise read as a dark stripe across
    # the entire lower edge of the picture.
    crest = max([4.95] + [y+.23 for x,y in g.low_lenses if abs(x+4.1) < .45 and abs(y-5.) < .9])
    g.trail([(-7.3, 4.72), (-6.5, 4.98), (-5.7, 4.70), (-4.9, 4.72), (-4.1, crest), (-3.3, 4.62), (-2.6, 4.62), (-1.9, 4.88), (-1.62, 4.62), (-1.60, 4.22), (-1.59, 3.98)], .12, joins=True)      # down to the kerb of the ring: it ended in the middle of the lawn
    g.drift([(-3.35, 4.36), (-2.90, 4.30), (-2.45, 4.38), (-2.02, 4.30)], .22, PINK, .052, tall=[('nestfern', 1, .60)])
    g.drift([(-5.95, 4.52), (-5.50, 4.50), (-5.05, 4.54)], .20, PINK, .052)
    g.drift([(-4.55, 5.10), (-4.10, 5.16), (-3.62, 4.92)], .26, [('ixora:ixora', 3, .95), ('shrub-0', 1, .55)], .10)
    g.drift([(-6.40, 4.72), (-6.05, 4.60)], .20, [('spiderlily', 2, .85), ('ladyfern', 1, .7)], .09)
    for x, y, k, t in ((-1.88, 4.52, .74, .3), (-2.12, 4.82, .62, 2.), (-5.42, 4.92, .8, 4.), (-5.72, 5.06, .62, 1.)): g.tree('frangipani-0', x, y, k, t)
    g.scatter('carpet:lily', -1.98, 4.60, .16, 4, .6)
def flats(g):
    """33: a green hem below the hawker centre, ferns under whatever street trees stand here, low things along the near side of the ring"""
    g.drift([(-3.30, 4.96), (-2.75, 4.90), (-2.20, 4.92)], .22, [('ixora:ixora', 3, .95), ('ladyfern', 2, .75), ('shrub-0', 1, .5)], .095)
    for o in g.greens:
        if -3.6 < o.location.x < -1.6 and 4.5 < o.location.y < 5.1 and 'raintree' in o.data.name: g.ferns(o.location.x, o.location.y, .06, .19, [('ladyfern', .62), ('nestfern', .6)], .085, .5)
    g.hedge([(-1.86, 4.90), (-1.60, 4.86)], .07, .07); g.drift([(-.10, 2.98), (-.55, 3.0), (-.95, 2.98)], .14, [('ladyfern', 2, .6), ('rainlily:pink', 2, .9)], .07); g.drift([(-2.45, 3.12), (-2.10, 3.06), (-1.75, 3.02)], .14, [('ladyfern', 2, .6), ('spiderlily', 1, .7)], .08)
def roof33(g): g.hero('elder', .46, 4.79, .78, .4)
def bay(g):
    """36 to 39, 37, 79: the strip of lawn between the ring and the water. Seen from the sea it is a line of hedge and flowers behind the tiles, from above a corner of pink beside the die"""
    g.drift([(3.72, -3.70), (4.02, -3.78), (4.42, -3.80)], .17, PINK, .050); g.steps([(3.42, -3.86), (3.62, -3.68), (3.66, -3.50)], .16, .85)
    g.hedge([(5.10, -3.62), (5.70, -3.60), (6.30, -3.50), (6.85, -3.32)], .075, .075); g.drift([(5.25, -3.36), (5.85, -3.34), (6.50, -3.18)], .22, [('ixora:ixora', 3, .95), ('shrub-0', 1, .6)], .10); g.drift([(6.75, -2.95), (7.10, -2.80), (7.42, -2.95)], .24, [('spiderlily', 1, .9), ('ladyfern', 1, .75)], .095)
def merlion_lawn(g):
    """79 and the board: the wedge of grass beside the Merlion"""
    g.drift([(.30, -3.74), (.72, -3.80), (1.10, -3.86)], .22, PINK, .052)
def board(g):
    """6, 43, 53: old trees where the island has them (Botanic Gardens, the flats, Fort Canning, the stadium, the road from Changi), paths and beds one can read from above. No crown reaches over a tile"""
    for kind, x, y, k, t in (
            ('elder', -8.42, -.72, .44, .3), ('twin', -8.86, 1.24, .40, 2.),
            ('twin', -5.62, 4.94, .47, 1.), ('elder', -4.02, 4.80, .375, 4.),
            ('twin', -1.22, .62, .37, 3.), ('elder', 1.06, 4.75, .37, .4),
            ('avenue', 2.89, 4.95, .37, -1.7), ('avenue', 8.28, -.05, .38, 2.8),
            ('avenue', 9.22, 2.62, .42, 2.6), ('avenue', 10.15, 4.90, .40, 3.),
            ('elder', 7.42, -2.60, .30, 1.6)):
        g.hero(kind, x, y, k, t, far=True)
    g.trail([(-9.10, -.98), (-8.72, -1.52), (-8.15, -1.90), (-7.55, -2.05), (-7.02, -2.40)], .12); g.drift([(-8.02, -2.22), (-7.55, -2.40), (-7.10, -2.62)], .24, [('ixora:ixora', 3, .95), ('shrub-0', 1, .5)], .10)
    g.trail([(8.92, 3.66), (9.36, 3.40), (9.62, 2.92), (9.55, 2.30), (9.22, 1.72), (8.98, 1.20), (8.72, .62), (8.60, .02), (8.62, -.62)], .12); g.drift([(9.66, 2.42), (9.42, 1.92), (9.18, 1.46)], .20, [('spiderlily', 2, .8), ('ladyfern', 1, .6)], .09)
    g.drift([(6.95, -3.66), (7.40, -3.52), (7.78, -3.28)], .28, PINK, .052); g.drift([(7.30, 4.50), (7.95, 4.70), (8.60, 4.74)], .26, [('ixora:ixora', 3, .95), ('shrub-0', 1, .5)], .10); g.drift([(-10.60, -1.50), (-10.40, -1.95), (-10.00, -2.36)], .30, PINK, .052)
GARDENS = {'29': (coast_trees,), '22': (west, dunes, roof22), '26': (west, dunes, roof22), '24': (west, west_gate, dunes, roof24), '21': (west_gate, dunes), '12': (stadium,), '60': (stadium, changi, roof60), '11': (changi, roof11), '84': (changi, roof11), '31': (meadow_north,), '31-mask': (meadow_north,), '31-piece': (meadow_north,)}
for _n in ('33', '33-mask', '33-piece'): GARDENS[_n] = (meadow_north, flats, roof33)
for _n in ('6', '53', '43-on', '43-off', '43-mask'): GARDENS[_n] = (west, west_gate, dunes, stadium, changi, bay, merlion_lawn, meadow_north, board)
for _n in ('36', '37', '38', '39', '79'): GARDENS[_n] = (bay, breezy) if _n != '79' else (bay, merlion_lawn)
def plant(cams, shot, S):
    t0 = time.time(); SPOTS.clear(); todo = GARDENS.get(shot, ())
    if S.cfg.get('sky'):
        # Plant the same ground at a join, irrespective of shot number.
        # Trees are the board's low-poly set. The close-up branches once
        # hung in front of a particular camera cannot follow a moving one.
        todo = GARDENS['53']
    if not todo or os.environ.get('MEADOW') == '0': return print('MEADOW nothing for', shot, flush=True)
    import lawn
    lawn.survey(cams, shot, S, sys._getframe(1).f_locals.get('fn'))
    g = Garden(shot, S)
    for fn in todo: g.r.seed(fn.__name__); fn(g)
    if near := getattr(S, 'near', None): portrait(g, **near)
    if shot not in lawn.HIGH: g.trim()
    light_up()
    for o in g.O: o.is_holdout = g.holdout
    if shot == '6': rise(g)
    bpy.context.view_layer.update(); print(f'MEADOW {len(g.O)} things, {sum(len(m.polygons) for m in {o.data for o in g.O})} faces in {len({o.data for o in g.O})} meshes, {time.time() - t0:.1f}s', flush=True)
def rise(g):
    """6: the land comes out of the sea first, empty. The garden belongs to the batch of the groves (shots/changi.py): the same moment, the same small overshoot, piece by piece from the bay outwards. Until then it is not there"""
    import film as F; cell = {}; H = 1.
    for o in g.O: x, y = g.mid.get(o.name, o.location[:2]); cell.setdefault((round(x / 2.1), round(y / 1.9)), []).append(o)
    def up(t, beat):
        u = (t - beat) / .42; return -H if u < -1 else -H + (H + .07) * F.io((u + 1) / .78, 2.) if u < -.22 else .07 * (1 - ((u + .22) / .22) ** 2) if u < 0 else 0.
    B = []
    for (i, j), O in cell.items():
        e = link(bpy.data.objects.new('meadow.grove', None)); b = 1.62 + .055 * math.hypot(i * 2.1, j * 1.9 + 4); B.append((b, O))
        for o in O: o.parent = e
        for f in range(-6, round(6 * F.BEAT) + 7):
            z = up(f / F.BEAT, b); e.location.z = z
            if f == -6 or -1.2 < (f / F.BEAT - b) / .42 < .2: e.keyframe_insert('location', index=2, frame=f + 100)
    g.S.live(lambda t: [setattr(o, 'hide_render', t < b - .42) for b, O in B for o in O if o.hide_render != (t < b - .42)])
def light_up():
    """the leaves that came later get the light of the others (fx/skin), but only where the film's light is on"""
    if not any(m.get('skin') for m in bpy.data.materials): return
    import skin
    if not any('ixora' in p for p, _, _ in skin.RULES): k = next(k for p, _, k in skin.RULES if 'magenta' in p); skin.RULES.insert(0, (r'plant-(ixora|pink|lily)$', 'blade', {**k, 'tint': (1.12, 1.05, 1.0)}))
    skin.enrich()


def portrait(g, trees, cam, seen):
    """For a long take: one of the five rain trees from close by (trees = (kind, x, y, scale, turn), ...) and a leafy bough over the lens, but only
    in the frames seen = (first, last). Both edges lie where nothing of them is in the picture, so nothing ever appears or goes, and no frame outside
    them changes. What fabric and the board garden had put at the same place steps aside for just as long. cam = (place, target, lens) of the moment at which the camera rests"""
    n = len(SPOTS); new = [g.hero(*q, away=0) for q in trees]; del SPOTS[n:]      # the turf stays as it was: the roots lie on it
    new.append(bough(g, *cam)); old = [o for o in (*g.greens, *g.O) if o not in new and not o.hide_render and o.location.z > -5 and any(math.hypot(o.location.x - x, o.location.y - y) < (.62 if o.dimensions.z > .28 else .16) * k for _, x, y, k, _ in trees)]
    a, b = seen
    for o in (*new, *old):
        for f, x in ((a - 1, False), (a, True), (b, True), (b + 1, False)): o.hide_render = x == (o in old); o.keyframe_insert('hide_render', frame=f + 100)
    print('MEADOW near', [o.name for o in new], 'instead of', [(o.name, o.data.name if o.data else '', round(o.location.x, 2), round(o.location.y, 2)) for o in old], 'in', seen, flush=True)
def bough(g, place, target, lens, depth=1.9):
    """the leafy end of a branch at the top right of the picture, hung up once in the world: the camera swings in below it, rests, and leaves it behind on the right. The wood goes on far outside
    and above the picture, so that no bare wood lies across the sky. It sways a little about that far end"""
    C = Vector(place); front = unit(Vector(target) - C); right = unit(front.cross(UP)); up = right.cross(front); w, h = 20.25 / lens, 36. / lens
    def point(u, v, z=0.): d = depth + z; return C + front * d + right * ((u - .5) * w * d) + up * ((.5 - v) * h * d)
    P = Plant(641); bark, leaf = P.m(ramped('bark', 'bark')), P.m(ramped('rain'))
    line = plants.spline([point(*q) for q in ((1.42, -1.00, .30), (1.26, -.62, .20), (1.14, -.33, .10), (1.05, -.15, .02), (.955, -.050, -.03), (.85, -.008, -.03), (.775, .006, .0))], 34); n = len(line) - 1
    P.limb(line, [.0035 + .026 * (1 - i / n) ** 1.3 for i in range(n + 1)], bark, 10); r = P.r
    for u, v, s in ((1.20, -.22, 12.), (.985, -.16, 11.), (1.15, -.09, 9.), (.94, -.085, 8.2), (1.06, -.03, 7.), (.985, .004, 5.6), (.92, .012, 4.2), (.875, .000, 3.), (.835, .022, 2.), (.79, .008, 1.), (.755, .016, 0.)):
        a = line[max(1, round(n - s * n / 24))]; b = point(u, v, r.uniform(-.12, .12)); twig = plants.spline([a, a.lerp(b, .5) + up * .02, b], 6); P.limb(twig, [.0042 * (1 - i / 7) for i in range(len(twig))], bark, 6)
        for i in (len(twig) // 2, len(twig) - 2, len(twig) - 1):
            d = unit(-right * r.uniform(-.1, 1.) + up * r.uniform(-.9, .5) + front * r.uniform(-.8, .7)); nn = unit(UP - front * r.uniform(.15, .95)); across = unit(d.cross(nn)); L_ = r.uniform(.075, .125); rib = [twig[i] + d * (t * L_) - UP * (.022 * t * t) for t in (0., .27, .55, .79, 1.)]
            P.limb(rib, [.0017, .0014, .0012, .0009, .0005], bark, 5); tone = r.uniform(.35, .76)
            for k in range(1, 5):
                for q in (-1, 1): P.pinnate(rib[k], unit(d * (.15 + .16 * k) + across * q - UP * r.uniform(.08, .41)), nn, .058 if k < 4 else .046, .0175, .0095, tone, leaf, pairs=4, droop=.17)
    o = link(bpy.data.objects.new('meadow.bough', P.done('rain-bough-near'))); far = line[0].copy(); o.data.transform(Matrix.Translation(-far)); o.location = far; o.visible_shadow = False; g.mid[o.name] = tuple(C[:2]); g.O.append(o); axis = tuple(front)
    for f in range(100, 212):      # a slow breath of wind, never the same twice
        t = f / 30; a = math.radians(.55 * math.sin(t * 2.1) + .35 * math.sin(t * 3.4 + 1.)); o.rotation_euler = Matrix.Rotation(a, 3, axis).to_euler(); o.keyframe_insert('rotation_euler', frame=f + 100)
    return o


def canopy(g, side):
    """The near end of an overhanging rain-tree bough. Locate it ONCE in the
    air using the middle camera. The camera then moves freely underneath.
    Compound leaves have a drooping rachis and opposing pairs of pinnae."""
    views = g.eyes
    R, C, f = views.q[len(views.q)//2]
    right, up, front = Vector(R[:, 0]), Vector(R[:, 1]), -Vector(R[:, 2])
    # Keep even the nearest focus pull behind the branch.
    depth = max((1.45 if g.shot == '22' else 1.04)*f, min(2.18*f, .67*views.nearest_focus))
    width, height = 2 * views.wide * depth/f, 2 * views.tall * depth/f
    c = Vector(C) + front * depth + up * height * .518
    def point(u, v, z=0.): return c + right * (side * width * (.5-u)) - up * (height*v) + front*z
    P = Plant(596 + side)
    bark, leaf = P.m(ramped('bark', 'bark')), P.m(ramped('rain'))
    nodes = [point(-.55, -.045, .21), point(-.16, .026, .05), point(.03, .034),
             point(.20, .017, -.03), point(.32, .023, -.02), point(.53, -.026, .028)]
    path = plants.spline(nodes, 28)
    P.limb(path, [.002+.021*(1-i/28)**1.36 for i in range(29)], bark, 9)
    for j, (u, v) in enumerate(((.02, .092), (.18, .097), (.29, .068), (.35, -.003),
                                (.41, .053), (.54, .032), (.58, -.010), (.67, .011))):
        a = path[7+j*2]
        b = point(u, v, P.r.uniform(-.12, .12))
        twig = plants.spline([a, a.lerp(b, .5)+up*.018, b], 6)
        P.limb(twig, [.004*(1-i/7) for i in range(7)], bark, 6)
        for i in (3, 5, 6):
            d = unit(-right * side * P.r.uniform(.1, 1.) + up * P.r.uniform(-.8, .9) + front * P.r.uniform(-.8, .7))
            n = unit(UP - front * P.r.uniform(.15, .95))
            cross = unit(d.cross(n))
            length = P.r.uniform(.078, .14)
            rib = [twig[i] + d * (t*length) - UP * (.023*t*t) for t in (0., .27, .55, .79, 1.)]
            P.limb(rib, [.0014, .0012, .001, .0008, .0004], bark, 5)
            tone = P.r.uniform(.35, .76)
            for k in range(1, 5):
                for s in (-1, 1):
                    h = unit(d * (.15+.16*k) + cross * s - UP * P.r.uniform(.08, .41))
                    P.pinnate(rib[k], h, n, .064 if k < 4 else .05, .019, .010, tone, leaf,
                              pairs=4, droop=.17)
    o = link(bpy.data.objects.new('meadow.bough', P.done('rain-bough')))
    if g.shot == '22':
        # Turn the bough up towards the middle, keeping foliage in the
        # corner and the tips clear of the laces at the apex of the jump.
        pivot = Vector(C) + front*depth - right*(width*.5) + up*(height*.50)
        turn = Matrix.Rotation(.29, 4, -front)
        o.data.transform(Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot))
        verts = np.empty((len(o.data.vertices),3), 'f4')
        o.data.vertices.foreach_get('co',verts.ravel())
        camera = (verts-C) @ R
        rise = np.max(-camera[:,2] * (.71*views.tall/f) - camera[:,1])
        o.location = up * max(0., float(rise))
    o.visible_shadow = False
    g.mid[o.name] = tuple(c[:2])
    g.O.append(o)
