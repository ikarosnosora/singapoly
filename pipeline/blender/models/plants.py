"""Tropical plants for the whole island. Every function returns ONE mesh object with its origin at the root, built from real
little leaves, meant to be duplicated with kit.copies(). All of them stay under 15k triangles, so they can be scattered by the hundred.
The only exception is raintree_near(v): the same tree as raintree(v), same outline, but every leaflet is modelled (about 280k triangles).
Use it for the one or two trees right in front of the lens. fabric.py scatters by the first part of the name, so it only ever picks raintree.

What makes each one recognisable (from refs/claude/plants, refs/web/raintree, an own photograph):
 rain tree      1 umbrella far wider than tall  2 short stout trunk that forks low  3 limbs fan out bare and visible under the crown
                4 crown is a shallow dome of separate leaf pads, feathery at the rim  5 ferns sitting on the limbs
 coconut        1 slim leaning trunk that curves back up  2 ring scars, swollen foot  3 long arching fronds, leaflets hang like a comb
                4 nuts tucked under the crown  5 one or two dry fronds
 travellers     1 all leaves in one flat plane like an open hand fan  2 long pale stalks interlocking at the base  3 torn paddle blades
 fan palm       1 round pleated blades cut into fingers  2 thin stalks in a ball-shaped crown
 royal palm     1 smooth pale column with a slight belly  2 glossy green crownshaft  3 bushy fronds
 bougainvillea  1 arching sprays  2 papery magenta bracts in threes with a tiny cream flower  3 colour sits on the outside, leaves inside
 frangipani     1 fat grey forked stubby branches  2 long leaves only at the tips, in whorls  3 white pinwheel flowers with yellow hearts

Colour: each vertex stores a shade 0..1 in the UV map (u) and the material turns it into a colour through a ramp, so a leaf is darker at
its foot and lighter at its tip, and the crown is darker inside and lighter on top. It survives kit.bake()."""
from kit import *
UP = Vector((0, 0, 1))
STOPS = dict(
    rain=['#26452E', '#416F3A', '#6A9447', '#98B45A', '#C4CD78'], palm=['#24452D', '#3C6B3A', '#5C8A42', '#86A24F', '#B9BE72'],
    broad=['#1F4431', '#2F6541', '#4D8650', '#7BA65C', '#AFC277'], fresh=['#2F5A35', '#4E7F40', '#76A04C', '#9DB95C', '#C6D183'],
    blue=['#23483F', '#3B6A5A', '#5F8C73', '#8DAF8B', '#BCCDA6'], croton=['#2C4A2D', '#53743A', '#B98A35', '#C9653F', '#E3B65A'],
    dry=['#5E4327', '#7F5E37', '#A5814C', '#BFA067', '#D3BC86'], turf=['#6B8E4E', '#84A55F', '#99B96E', '#AFCA80', '#C6DA99'],
    straw=['#3E5B32', '#64803F', '#8FA24F', '#B8B866', '#D8CC8C'],
    magenta=['#B23A88', '#D84C9F', '#EA69B2', '#F290C8', '#F9C2DF'], frangi=['#E9A93A', '#F2CB62', '#F8EBC4', '#FBF6E8', '#FFFDF6'],
    bark=['#463C34', '#665A4D', '#857767', '#A19383', '#BDB19E'], palmbark=['#5B4A3C', '#7F6C59', '#9F8C76', '#BBAA92', '#D2C5AE'],
    fan=['#C0702F', '#DE9A36', '#E9C04C', '#C6C75B', '#8FA84E'],
    royal=['#7C766B', '#A19B8D', '#BFB9AA', '#D3CEC1', '#E4E0D5'], nut=['#4F6B2E', '#7C8E3B', '#A9A64A', '#C98F3F', '#8A5A30'])
def ramped(name, kind='leaf', tag='', **k):
    """a kit material whose base colour is read from the shade stored in the UV map; leaves also let light through. tag = keeps a version with other settings apart (kit remembers the first one made under each name; fx/skin.py finds materials by name, so the name stays)"""
    if kind == 'leaf': m = mat(f'plant-{name}', STOPS[name][2] + tag, **{**dict(rough=.50, spec=.38, var=.20, ao=.62, ao_dist=.10), **k})
    elif kind == 'petal': m = mat(f'plant-{name}', STOPS[name][2] + tag, **{**dict(rough=.55, spec=.3, var=.16, ao=.35, ao_dist=.05), **k})
    else: m = mat(f'plant-{name}', STOPS[name][2] + tag, **{**dict(rough=.82, spec=.25, bump=.35, bump_scale=42, ao=.6, ao_dist=.10), **k})
    if m.get('ramped'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; src = [q for q in n if q.type == 'RGB'][0].outputs[0]; r = n.new('ShaderNodeValToRGB'); S = STOPS[name]
    while len(r.color_ramp.elements) < len(S): r.color_ramp.elements.new(.5)
    for i, c in enumerate(S): r.color_ramp.elements[i].position = i / (len(S) - 1)
    for i, c in enumerate(S): r.color_ramp.elements[i].color = rgba(c)
    u = n.new('ShaderNodeUVMap'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(u.outputs[0], sp.inputs[0]); l.new(sp.outputs[0], r.inputs[0])
    for s in [q.to_socket for q in src.links]: l.new(r.outputs[0], s)
    if kind != 'bark':       # Cycles turns the normal round on the back of a face, which would leave half of the leaves black. Turn it up again, but never past the edge of view
        def N(t, op, *a):
            q = n.new(t); q.operation = op
            for i, v in enumerate(a): (l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v))
            return q
        ge = n.new('ShaderNodeNewGeometry'); sz = n.new('ShaderNodeSeparateXYZ'); l.new(ge.outputs['Normal'], sz.inputs[0]); lt = N('ShaderNodeMath', 'LESS_THAN', sz.outputs[2], -.25); sg = N('ShaderNodeMath', 'MULTIPLY_ADD', lt.outputs[0], -2., 1.); fl = N('ShaderNodeVectorMath', 'SCALE', ge.outputs['Normal']); l.new(sg.outputs[0], fl.inputs['Scale'])
        dt = N('ShaderNodeVectorMath', 'DOT_PRODUCT', fl.outputs[0], ge.outputs['Incoming']); mn = N('ShaderNodeMath', 'MINIMUM', N('ShaderNodeMath', 'SUBTRACT', dt.outputs['Value'], .12).outputs[0], 0.); bk = N('ShaderNodeMath', 'MULTIPLY', mn.outputs[0], -1.); add = N('ShaderNodeVectorMath', 'SCALE', ge.outputs['Incoming']); l.new(bk.outputs[0], add.inputs['Scale'])
        up = N('ShaderNodeVectorMath', 'NORMALIZE', N('ShaderNodeVectorMath', 'ADD', fl.outputs[0], add.outputs[0]).outputs[0]); [l.new(up.outputs[0], q.inputs['Normal']) for q in n if q.type in ('BSDF_PRINCIPLED', 'AMBIENT_OCCLUSION')]
        b = [q for q in n if q.type == 'BSDF_PRINCIPLED'][0]; o = [q for q in n if q.type == 'OUTPUT_MATERIAL'][0]; t = n.new('ShaderNodeBsdfTranslucent'); x = n.new('ShaderNodeMixShader'); x.inputs[0].default_value = .30 if kind == 'leaf' else .38
        l.new(up.outputs[0], t.inputs['Normal']); l.new(b.inputs['Base Color'].links[0].from_socket, t.inputs[0]); l.new(b.outputs[0], x.inputs[1]); l.new(t.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0])
    m['ramped'] = 1; return m

# ---------- a plant being grown: vertices with a shade, faces with a material, optional soft normals
def unit(v): v = Vector(v); return v.normalized() if v.length > 1e-9 else Vector((0, 0, 1))
def polar(az, el): return Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
def spline(P, n):
    """n+1 points on a smooth curve through P"""
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []; m = len(P) - 1
    for i in range(n + 1):
        x = i / n * m; k = min(int(x), m - 1); t = x - k; a, b, c, d = Q[k:k + 4]; out.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * .5)
    return out
class Plant:
    def __init__(s, seed=0): s.V, s.S, s.N, s.F, s.M, s.mats, s.r = [], [], [], [], [], [], random.Random(seed)
    def m(s, x):
        if x not in s.mats: s.mats.append(x)
        return s.mats.index(x)
    def v(s, p, shade, n=None): s.V.append(tuple(p)); s.S.append(min(.995, max(.005, shade))); s.N.append(tuple(n) if n else (0, 0, 0)); return len(s.V) - 1
    def f(s, *q, m=0): s.F.append(q); s.M.append(m)
    def leaf(s, p, d, n, L, W, shade, m, bend=.18, fold=.35, soft=None, k=.6, wide=(.36, .72, 1., .72), tip=.14):
        """one folded blade. d = growing direction, n = which way it faces, soft = normal of the leaf mass it belongs to (k = how much of it is used)"""
        d = unit(d); a = unit(d.cross(n)); n = a.cross(d); q = lambda t, x, h: p + d * (L * t) + a * (x * W * .5) + n * (abs(x) * W * .5 * fold - bend * L * t * t + h); nn = unit(n * (1 - k) + soft * k) if soft else None
        i = [s.v(q(0, 0, 0), shade - .16, nn), s.v(q(wide[0], wide[2], 0), shade, nn), s.v(q(wide[1], wide[3], 0), shade + .04, nn), s.v(q(1, 0, 0), shade + tip, nn), s.v(q(wide[1], -wide[3], 0), shade + .04, nn), s.v(q(wide[0], -wide[2], 0), shade, nn)]
        s.f(i[0], i[1], i[2], i[3], m=m); s.f(i[0], i[3], i[4], i[5], m=m)
    def tiny(s, p, d, n, L, W, shade, m, soft=None, k=.6, fold=.35, blunt=.24):
        """the cheapest real leaf: one five-sided face, narrow foot, rounded end, slightly cupped. For crowns with thousands of them"""
        d = unit(d); a = unit(d.cross(n)); n = a.cross(d); nn = unit(n * (1 - k) + soft * k) if soft else None; c = p + d * L * .56 + n * W * .5 * fold; e = p + d * L
        s.f(s.v(p, shade - .12, nn), s.v(c + a * W * .5, shade, nn), s.v(e + a * W * blunt, shade + .08, nn), s.v(e - a * W * blunt, shade + .08, nn), s.v(c - a * W * .5, shade, nn), m=m)
    def oval(s, p, d, n, L, W, shade, m, soft=None, k=.6, cup=.22, tip=.08, sharp=False, bend=.10):
        """a leaflet with a round outline: one face, eight points. sharp = drawn out to a point like a laurel leaf; sharp = 2 = the same with six points, for bushes with thousands of them"""
        d = unit(d); a = unit(d.cross(n)); n = a.cross(d); nn = unit(n * (1 - k) + soft * k) if soft else None; Q = ((0, .06), (.34, .47), (.70, .36), (1, 0)) if sharp == 2 else ((0, .05), (.20, .36), (.50, .48), (.80, .27), (1, 0)) if sharp else ((.03, .19), (.30, .46), (.70, .47), (.97, .20))
        q = lambda x, w: s.v(p + d * (L * x) + a * (w * W) + n * (abs(w) * W * cup - bend * L * x * x), shade - .10 + (.10 + tip) * x, nn); s.f(*[q(x, w) for x, w in Q], *[q(x, -w) for x, w in reversed(Q) if w], m=m)
    def kite(s, p, d, n, L, W, shade, m, soft=None, k=.6):
        """one feather leaf from a middle distance: two triangles, folded a little along the middle"""
        d = unit(d); a = unit(d.cross(n)); n = a.cross(d); a = a * W * .5; nn = unit(n * (1 - k) + soft * k) if soft else None; s.f(s.v(p, shade - .08, nn), s.v(p + d * L * .44 + a - n * W * .12, shade, nn), s.v(p + d * L - n * L * .10, shade + .10, nn), s.v(p + d * L * .44 - a - n * W * .12, shade, nn), m=m)
    def sliver(s, p, d, n, L, W, shade, m, soft=None, k=.6):
        """the same for the inside of a crown, where nobody can see its shape: one triangle"""
        d = unit(d); a = unit(d.cross(n)) * W * s.r.choice((-1, 1)); nn = unit(n * (1 - k) + soft * k) if soft else None; s.f(s.v(p - a * .35, shade - .06, nn), s.v(p + d * L * .45 + a * .65, shade + .02, nn), s.v(p + d * L - a * .15, shade + .08, nn), m=m)
    def pinnate(s, p, d, n, L, l, W, shade, m, pairs=6, soft=None, k=.6, droop=.3):
        """a feather leaf seen from close by: pairs of small oval leaflets along a drooping rib, and one at the end"""
        r = s.r; d = unit(d); a = unit(d.cross(n)); n = a.cross(d); q = lambda t: p + d * L * t - UP * droop * L * t * t; h = L * .012; s.f(s.v(q(0) - a * h, shade - .10, soft), s.v(q(0) + a * h, shade - .10, soft), s.v(q(.5) + a * h * .7, shade, soft), s.v(q(.9), shade, soft), s.v(q(.5) - a * h * .7, shade, soft), m=m)
        s.oval(q(.86), d - UP * droop * 1.6, n, l * 1.05, W, shade + .08, m, soft, k)
        for i in range(pairs):
            t = .13 + .70 * i / (pairs - 1); z = l * (.80 + .28 * math.sin(math.pi * (.15 + .75 * t)))
            for x in (-1, 1): s.oval(q(t), d * (.42 + .55 * t) + a * x * r.uniform(.92, 1.08) - UP * droop * t, n + a * x * r.uniform(-.40, .05), z * r.uniform(.93, 1.07), W, shade + .07 * t + r.uniform(-.025, .025), m, soft, k)
    def fuse(s, limbs, m, voxel, faces, shade, smoothing=6, fine=None, polish=2, floor=None):
        """melt several limbs into one skin, so forks grow out of the trunk instead of poking into it. fine(p) = where the dense skin is kept as it is; faces = triangles left everywhere else after thinning out; everything below floor is cut away"""
        q = Plant(); [q.limb(P, R, 0, 14, foot=True) for P, R in limbs]; me = bpy.data.meshes.new('fuse'); me.from_pydata(q.V, [], q.F); o = link(bpy.data.objects.new('fuse', me)); a = o.modifiers.new('r', 'REMESH'); a.mode = 'VOXEL'; a.voxel_size = voxel; b = o.modifiers.new('s', 'SMOOTH'); b.factor = .5; b.iterations = smoothing; look = lambda x: (bpy.context.view_layer.update(), x.evaluated_get(bpy.context.evaluated_depsgraph_get()))[1]
        me = bpy.data.meshes.new_from_object(look(o)); retire(o); o = link(bpy.data.objects.new('fuse', me))
        if floor is not None: bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < floor], context='VERTS'); bm.to_mesh(me); bm.free()
        n = sum(len(f.vertices) - 2 for f in me.polygons); kept = sum(len(f.vertices) - 2 for f in me.polygons if fine and fine(f.center)); s.trunk = kept
        if faces < n - kept:
            g = o.vertex_groups.new(name='thin'); g.add([v.index for v in me.vertices if not (fine and fine(v.co))], 1., 'REPLACE'); c = o.modifiers.new('d', 'DECIMATE'); c.ratio = (kept + faces) / n; c.vertex_group = 'thin'; c.vertex_group_factor = 1.; w = o.modifiers.new('p', 'SMOOTH'); w.factor = .4; w.iterations = polish; w.vertex_group = 'thin'
        e = look(o).data; k = len(s.V)
        for v in e.vertices: s.v(v.co, shade(v.co, v.normal))
        for f in e.polygons: s.f(*[k + i for i in f.vertices], m=m)
        retire(o)
    def blade(s, P, W, n, shade, m, fold=0., tip=.12, soft=None):
        """a long blade along points P with half widths W (last one may be 0). fold>0 gives it a keel"""
        prev = None; N = len(P)
        for j, (p, w) in enumerate(zip(P, W)):
            d = unit(P[min(j + 1, N - 1)] - P[max(j - 1, 0)]); a = unit(d.cross(n)); q = a.cross(d); sh = shade + (j / (N - 1) - .5) * tip * 2
            if w < 1e-6: row = [s.v(p, sh, soft)] * 3
            elif fold: row = [s.v(p - a * w + q * w * fold, sh + .05, soft), s.v(p, sh - .10, soft), s.v(p + a * w + q * w * fold, sh + .05, soft)]
            else: row = [s.v(p - a * w, sh, soft), None, s.v(p + a * w, sh, soft)]
            if prev:
                for x, y in (((0, 1), (1, 2)) if fold else ((0, 2),)):
                    q4 = (prev[x], prev[y], row[y], row[x]); q4 = tuple(dict.fromkeys(q4))
                    if len(q4) > 2: s.f(*q4, m=m)
            prev = row
    def broad(s, p, d, n, L, W, shade, m, bend=.2, fold=.22, tip=.10, soft=None, fine=False):
        """a rounded leaf with a real outline and a middle rib, for plants whose single leaves you can see. fine = twice as many points along the edge"""
        d = unit(d); a = unit(d.cross(n)); n = a.cross(d); T, H = ((0, .06, .15, .27, .40, .54, .68, .80, .90, .965, 1), (.06, .13, .25, .37, .455, .490, .470, .385, .255, .125, 0)) if fine else ((0, .22, .46, .70, .90, 1), (.07, .30, .47, .46, .24, 0))
        s.blade([p + d * L * t - n * bend * L * t * t - UP * bend * .4 * L * t * t for t in T], [W * x for x in H], n, shade, m, fold=fold, tip=tip, soft=soft)
    def limb(s, P, R, m, seg=8, shade=.5, vary=.12, cap=True, ridge=None, foot=False):
        """tapered round branch along points; R = radius per point; ridge(i, a) scales the radius for flutes"""
        N = len(P); prev = None; ref = None
        for j, (p, r) in enumerate(zip(P, R)):
            d = unit(P[min(j + 1, N - 1)] - P[max(j - 1, 0)]); ref = unit(d.orthogonal() if ref is None else ref - d * ref.dot(d)); b = d.cross(ref); sh = shade(j / (N - 1)) if callable(shade) else shade + s.r.uniform(-vary, vary) * .5; row = []
            for i in range(seg): a = i / seg * TAU; g = r * (ridge(j / (N - 1), a) if ridge else 1); row.append(s.v(p + (ref * math.cos(a) + b * math.sin(a)) * g, sh))
            if prev:
                for i in range(seg): k = (i + 1) % seg; s.f(prev[i], prev[k], row[k], row[i], m=m)
            elif foot: s.f(*reversed(row), m=m)
            prev = row
        if cap: s.f(*prev, m=m)
    def bar(s, a, b, t, m, d=None, shade=.5, u=None, c=.28):
        """square stick from a to b with softened edges; t, u = half width and half height, d = which way it faces when it stands upright"""
        k = unit(b - a); x = unit(k.cross(UP if abs(k.z) < .9 else (d or Vector((1, 0, 0))))); y = x.cross(k); u = u or t; c *= min(t, u); S = [(t, -u + c, 1, 0), (t, u - c, 1, 0), (t - c, u, 0, 1), (-t + c, u, 0, 1), (-t, u - c, -1, 0), (-t, -u + c, -1, 0), (-t + c, -u, 0, -1), (t - c, -u, 0, -1)]
        r0, r1 = [[s.v(p + x * i + y * j, shade, x * e + y * f) for i, j, e, f in S] for p in (a, b)]; [s.f(r0[i], r1[i], r1[(i + 1) % 8], r0[(i + 1) % 8], m=m) for i in range(8)]; s.f(*[s.v(a + x * i + y * j, shade, k * -1) for i, j, _, _ in S], m=m); s.f(*[s.v(b + x * i + y * j, shade, k) for i, j, _, _ in reversed(S)], m=m)
    def core(s, c, rad, shade, m, sub=2, jitter=.12):
        """dark heart of a leaf mass, so crowns are never see-through"""
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); o = len(s.V); off = Vector((s.r.random() * 9,) * 3)
        for v in bm.verts: k = 1 + jitter * 2 * noise.noise(v.co * 1.8 + off); s.v(c + Vector((v.co.x * rad[0], v.co.y * rad[1], v.co.z * rad[2])) * k, shade + .10 * v.co.z)
        for f in bm.faces: s.f(*[o + v.index for v in f.verts], m=m)
        bm.free()
    def ball(s, c, r, shade, m, u=8, w=5, squash=1.):
        o = len(s.V); b = s.v(c - UP * r * squash, shade - .1)
        for j in range(1, w):
            e = -math.pi / 2 + math.pi * j / w
            for i in range(u): a = i / u * TAU; s.v(c + Vector((r * math.cos(a) * math.cos(e), r * math.sin(a) * math.cos(e), r * squash * math.sin(e))), shade + .08 * math.sin(e))
        t = s.v(c + UP * r * squash, shade + .1)
        for i in range(u):
            k = (i + 1) % u; s.f(b, o + 1 + k, o + 1 + i, m=m); s.f(t, t - u + i, t - u + k, m=m)
            for j in range(w - 2): x = o + 1 + j * u; s.f(x + i, x + k, x + u + k, x + u + i, m=m)
    def sprig(s, p, d, n, L, shade, m, pairs=2, W=.42, soft=None, droop=.25, k=.6):
        """a twig tip: one end leaf and pairs of side leaves"""
        r = s.r; d = unit(d); a = unit(d.cross(n)); n = a.cross(d); s.oval(p + d * L * .50 - UP * droop * L * .25, d - UP * droop, n, L * .54, L * W * .54, shade + .08, m, soft, k, sharp=2)
        for i in range(pairs):
            t = .06 + .40 * i / max(1, pairs - 1) if pairs > 1 else .2
            for x in (-1, 1): z = r.uniform(.8, 1.15); s.oval(p + d * L * t, d * (.62 + .25 * i) + a * x * z - UP * droop * .6, n + UP * .25, L * (.54 - .05 * i) * z, L * W * .52, shade + r.uniform(-.07, .07), m, soft, k, sharp=2)
    def done(s, name):
        for i, f in enumerate(s.F):      # faces must turn the same way as the normals written for them
            n = Vector(s.N[f[0]]) + Vector(s.N[f[2]])
            if n.length > .01:
                a, b, c = Vector(s.V[f[0]]), Vector(s.V[f[1]]), Vector(s.V[f[2]]); g = (b - a).cross(c - a); g = g + (c - a).cross(Vector(s.V[f[3]]) - a) if len(f) > 3 else g
                if g.dot(n) < 0: s.F[i] = tuple(reversed(f))
        me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F); me.polygons.foreach_set('material_index', s.M); me.polygons.foreach_set('use_smooth', [True] * len(s.F)); uv = me.uv_layers.new(name='UVMap'); li = [0] * len(me.loops); me.loops.foreach_get('vertex_index', li)
        uv.data.foreach_set('uv', [x for i in li for x in (s.S[i], .5)])
        for x in s.mats: me.materials.append(x)
        me.update()
        if any(n != (0, 0, 0) for n in s.N): me.normals_split_custom_set_from_vertices(s.N)
        return me
_C = {}
def species(fn):
    """grow once, reuse the mesh: every later call with the same arguments returns a linked duplicate"""
    def g(*a, **k):
        key = (fn.__name__, a, tuple(sorted(k.items())))
        try: _C[key].name
        except (KeyError, ReferenceError): _C[key] = fn(*a, **k).done('-'.join([fn.__name__] + [str(x) for x in a]))
        return link(bpy.data.objects.new(_C[key].name, _C[key]))
    g.__name__ = fn.__name__; g.__doc__ = fn.__doc__; return g

# ---------- trees
def fern(P, p, n, L, m, k=9):
    for i in range(k):
        a = i / k * TAU + P.r.uniform(-.2, .2); d = polar(a, P.r.uniform(.35, .85)) + n * .3; l = L * P.r.uniform(.75, 1.1); P.blade([p + d * l * t - UP * l * .55 * t * t for t in (0, .35, .7, 1)], [l * .05, l * .13, l * .10, 0], UP, .62, m, fold=.35, tip=.16)
def furrow(p, n, k=1.): return .46 + .34 * noise.noise(Vector((p.x * 46, p.y * 46, p.z * 9)) * k) + .16 * noise.noise(p * 14) + .10 * n.z
def heart(): return mat('leaf-heart', '#13251A', rough=1, sss=0, spec=0, ao=0)      # the shade inside a bush: nearly black, so it is never read as a surface
def rain(P, v, near):
    """the rain tree itself. Skeleton and leaf pads come from their own dice, so the near and the far version have the same outline"""
    r = random.Random(40 + v); g = P.r; bark = P.m(ramped('bark', 'bark')); lf = P.m(ramped('rain', tag='crown', var=.07, ao=.75, ao_dist=.085)); fn = P.m(ramped('fresh')); R, top, fork, n = ((.62, .690, .150, 27), (.56, .705, .185, 24), (.58, .680, .130, 25))[v]; lean = Vector([(.02, .01, 0), (-.03, .02, 0), (.06, -.02, 0)][v]); drop = (.178, .205, .172)[v]
    # leaf pads: separate clouds in three storeys, big in the middle, small at the rim, with dark air between them
    pads = []
    for i in range(n):
        q = math.sqrt((i + .45) / n); a = i * 2.39996 + v; rr = R * q * r.uniform(.95, 1.04) * (1 + (.20 * math.cos(a - .5) if v == 2 else .05 * math.sin(a * 2 + v))); s = R * .184 * (1.14 - .20 * q) * r.uniform(.84, 1.22); h = top - .066 - drop * q ** 2.3 + (.036, -.038 * min(1, max(0, q * 2.6 - .75)), .002)[i % 3] * (1.15 - .75 * q) + r.uniform(-.008, .008); pads.append((Vector((rr * math.cos(a), rr * math.sin(a), h)) + lean * 1.4, s, q, (.06, -.08, .0)[i % 3] + r.uniform(-.04, .04)))
    F = lean * .7 + UP * fork; B = (7, 6, 6)[v]; L = []; skin = [(spline([(0, 0, -.03), lean * .25 + UP * .05, lean * .5 + UP * fork * .62, F + UP * .02], 9), [.076, .071, .065, .060, .057, .055, .054, .053, .050, .040])]; k = (8, 7, 8)[v]
    for i in range(k):         # buttress roots: they swell out of the trunk, run out and dive into the ground with a round back
        a = i / k * TAU + v + r.uniform(-.22, .22); d = polar(a, 0); far = r.uniform(.105, .150); skin.append((spline([d * .030 + UP * .120, d * .052 + UP * .062, d * .078 + UP * .024, d * (.078 + far) * .5 + UP * .008, d * far * .97 - UP * .010, d * (far * .97 + .004) - UP * .040], 12), [.012, .018, .023, .0265, .028, .0278, .0268, .0255, .0240, .0228, .0215, .020, .018]))
    for i in range(B):         # main limbs leave the trunk almost upright, then fan out like umbrella ribs and fork. The first stretch is melted into the trunk (in the near version almost all of it, forks too, up into the leaves), the rest is a clean tube that slides out of it
        a = i / B * TAU + v * .5 + r.uniform(-.2, .2); d = polar(a, 0); reach = R * r.uniform(.56, .70); y = top - fork - .150; hi = r.uniform(.84, 1.); C = spline([F - UP * .06 + d * .016, F + d * .040 + UP * .025, F + d * reach * .40 + UP * y * .54 * hi, F + d * reach * .74 + UP * y * .86 * hi, F + d * reach + UP * y * .97], 24); w = r.uniform(.027, .032); L.append(C[::2]); W = [w * (1.06 - .70 * j / 24) for j in range(25)]; e_ = 19 if near else 11; skin.append((C[:e_ + 1], [x * k + .0022 * near for x, k in zip(W, [1.] * (e_ - 3) + [.97, .90, .78, .55])]))
        J = list(range(14, 25)) if near else [6, 7, 8, 9, 10, 14, 18, 22, 24]; q0 = len(P.V); P.limb([C[j] for j in J], [W[j] * (.55, .80, .92, 1.)[min(3, j - J[0])] * ({24: .22, 23: .62, 22: .86}.get(j, 1.) if near else 1.) for j in J], bark, 14 if near else 6, lambda t: .46 + .10 * math.sin(t * 9 + a), cap=near)
        if near: P.S[q0:] = [min(.995, max(.005, furrow(p, unit(p - C[J[i // 14]])))) for i, p in enumerate(map(Vector, P.V[q0:]))]
        for x in (-1, 1):
            o = C[8 + 2 * (x > 0)]; t = d.cross(UP) * x; D = spline([C[7 + 2 * (x > 0)], o + (C[12] - o) * .6 + t * .03, F + d * reach * .78 + t * reach * .36 + UP * y * .95], 8); L.append([D[0]] * 4 + D); D = D if near else D[::2]; m_ = len(D) - 1; X = [w * (.64 - .38 * j / m_) for j in range(m_ + 1)]; near and skin.append((D[:6], [y * k + .0022 for y, k in zip(X, (1., 1., .97, .90, .78, .55))])); k = 2 * near; q0 = len(P.V); P.limb(D[k:], [y * z for y, z in zip(X[k:], (.55, .80, .92, 1., .92, .70, .25) if near else [1.] * 9)], bark, 10 if near else 4, .47, cap=near)
            if near: P.S[q0:] = [min(.995, max(.005, furrow(p, unit(p - D[k + i // 10])))) for i, p in enumerate(map(Vector, P.V[q0:]))]
    low = fork + .012; P.fuse(skin, bark, .0052 if near else .0088, 10 ** 7 if near else 1100, furrow, 12, lambda p: p.z < low, floor=-.012, polish=1)
    for i in range(0, B, 2): k = 4 + i // 2 % 2; w = .022; (near or i < 2) and fern(P, L[i * 3][k] + UP * w, UP, .058, fn, 8 if near else 5)
    for c, s, q, tone in pads:       # a branch from the nearest limb up into each pad
        C = min(L, key=lambda C: min((C[j] - c).length for j in (5, 8, 11))); j = min(range(4, 12), key=lambda j: (C[j] - c + UP * .09).length); e = c - UP * s * .16; b = C[j]; md = b.lerp(e, .55) + UP * -.016 + Vector((r.uniform(-.02, .02), r.uniform(-.02, .02), 0)); T = spline([b, md, e], 5 if near else 2); P.limb(T, [.0100 * (1 - .62 * x / (len(T) - 1)) for x in range(len(T))], bark, 7 if near else 3, .46, cap=False)
        out = (c - lean * 1.4) * Vector((1, 1, 0)).length * .30; K = round((20 if near else 164) * (s / (R * .184)) ** 1.8); shade = lambda z: .13 + .66 * max(0, (z + .30) / 1.30) ** 1.25 + tone; wide = .84 if near else 1.0
        for i in range(K):     # near: sprays of feather leaves, each on its own twig. far: single feather leaves laid like shingles
            z = 1 - 1.36 * ((i + .5) / K) ** 1.05; a = i * 2.39996 + tone * 50; h = math.sqrt(max(0, 1 - z * z)); o = Vector((h * math.cos(a), h * math.sin(a), z)); lump = 1 + (.20 if near else .34) * noise.noise(o * 1.9 + c * 9) + (g.uniform(-.08, .16) if z < .45 else 0); p = c + Vector((o.x * s * wide, o.y * s * wide, z * s * (.74 if z > 0 else .34))) * g.uniform(.90, 1.02) * lump; rim = h if z < .35 else 0; soft = unit(Vector((o.x, o.y, max(-.35, z) * 1.25 + .30)) + out); flat = Vector((o.x, o.y, 0)); ax = unit(flat * (.25 + .9 * h) + UP * (.75 - .55 * rim))
            if near:
                P.limb([e.lerp(c, .3), e.lerp(p, .55) - UP * .004, p], [.0034, .0024, .0012], bark, 3, .46, cap=False); a0 = g.uniform(0, TAU); x1 = unit(ax.orthogonal()); x2 = ax.cross(x1)
                for w in range(6): t = a0 + w / 6 * TAU + g.uniform(-.25, .25); d = (x1 * math.cos(t) + x2 * math.sin(t)) + ax * .22 + flat * .5; P.pinnate(p, d, ax + UP * .5, g.uniform(.046, .060), .0126, .0060, shade(z) + g.uniform(-.03, .03), lf, 5, soft, .74, .22 + .30 * rim)
            else:
                if z < .05 and i % 15 == 1: P.limb([e, p], [.0034, .0012], bark, 3, .42, cap=False)
                d = unit(flat * (.25 + .9 * h) + polar(g.uniform(0, TAU), 0) * .8 + UP * (.12 - .45 * rim)); k = g.uniform(.80, 1.20); fc = ax + UP * .4 + polar(g.uniform(0, TAU), 0) * .30
                if i % 2: P.kite(p - d * .014, d, fc, .0385 * k, .0180 * k, shade(z) + g.uniform(-.05, .05), lf, soft, .74)
                else: P.sliver(c.lerp(p, g.uniform(.55, .95)) - UP * .006, d, fc, .0400 * k, .0230 * k, shade(z) - .12 + g.uniform(-.05, .05), lf, soft, .74)
        if near:
            for i in range(130): q_ = math.sqrt((i + .5) / 130) * 1.06; a = i * 2.39996; u = c + Vector((math.cos(a) * s * q_, math.sin(a) * s * q_, s * (.30 - .52 * q_ * q_) + g.uniform(-.010, .010))); P.oval(u, polar(a + g.uniform(-1.2, 1.2), -.35 * q_ + g.uniform(-.2, .2)), UP + polar(a, 0) * q_ * .6, g.uniform(.030, .040), .0185, .13 + g.uniform(-.06, .08), lf, sharp=2)      # shaded leaves in the heart of the pad, right out to its rim: depth, and no hole to look through
        m_ = 13 if near else 9; k0 = .56; top_ = .10; hub = P.v(c + UP * s * top_, .04 if near else .14 + tone * .5, UP); rg = [P.v(c + polar(k / m_ * TAU + q * 9, 0) * s * k0 * g.uniform(.84, 1.16) - UP * s * g.uniform(.04, .20), (.03 if near else .09) + g.uniform(-.02, .05), unit(polar(k / m_ * TAU + q * 9, .6))) for k in range(m_)]; [P.f(hub, rg[k], rg[(k + 1) % m_], m=lf) for k in range(m_)]      # and one crumpled dark sheet inside, wholly covered
    for i in range(900 if near else 330):       # and shaded leaves under the seams, only where two pads meet over them, so a gap shows shade instead of ground and nothing hangs in the open
        q = .9 * math.sqrt((i + .5) / (900 if near else 330)); a = i * 2.39996; c = Vector((R * q * math.cos(a) * (1 + (.18 * math.cos(a - .5) if v == 2 else 0)), R * q * math.sin(a), 0)) + lean * 1.4; over = [(p, s) for p, s, _, _ in pads if math.hypot(p.x - c.x, p.y - c.y) < s * 1.32]
        if len(over) < 2: continue
        c.z = min(p.z - s * .28 for p, s in over) + g.uniform(-.006, .016); w = .04 + g.uniform(-.03, .05)
        if near: P.oval(c, polar(g.uniform(0, TAU), g.uniform(-.3, .3)), UP, .040, .019, w, lf, sharp=2)
        else: P.sliver(c, polar(g.uniform(0, TAU), g.uniform(-.3, .3)), UP, .066, .040, w + .04, lf)
    return P
@species
def raintree(v=0):
    """rain tree, .75 tall, about 1.4 wide, under 15k triangles: the one to scatter over the island. v = 0, 1 (rounder), 2 (lopsided, as if grown beside a road)"""
    return rain(Plant(40 + v), v, False)
@species
def raintree_near(v=0):
    """the same three trees, same outline, for the few that stand right in front of the lens: every leaflet is a separate oval leaf"""
    return rain(Plant(40 + v), v, True)
def frond(P, p, az, el, L, droop, m, stalk, n=24, leaflet=.30, width=.030, hang=.55, shade=.5, bushy=0., bare=.14, seg=9, twist=0., keel=.42):
    """feather leaf: an arching rib with n pairs of separate leaflets. el = start angle, droop = how far it bends (radians)"""
    r = P.r; C = [Vector(p)]; T = []; H = polar(az, 0); A = Vector((-math.sin(az), math.cos(az), 0)); A = unit(A + UP * twist)
    for j in range(40): t = j / 40; e = el - droop * t ** 1.25; d = H * math.cos(e) + UP * math.sin(e); T.append(d); C.append(C[-1] + d * L / 40)
    T.append(T[-1]); at_ = lambda t: (C[min(40, int(t * 40))].lerp(C[min(40, int(t * 40) + 1)], t * 40 % 1), T[min(40, int(t * 40))])
    P.limb([C[round(40 * j / seg)] for j in range(seg + 1)], [L * (.021 * (1 - j / seg) ** 1.0 + .0035) for j in range(seg + 1)], stalk, 5, .80, cap=False)
    for i in range(n):
        t = bare + (1 - bare) * (i / (n - 1)) ** .95; c, d = at_(min(t, .999)); u = unit(A.cross(d) * -1); u = u if u.z > -.3 else -u; l = L * leaflet * max(.22, math.sin(math.pi * min(1, .20 + .74 * t))) ** .8; f = .35 + 1.0 * t ** 1.5
        for x in (-1, 1):
            z = r.uniform(.90, 1.08); lift = (.34 - .25 * t) + r.uniform(-.09, .09) + bushy * r.uniform(-1.1, 1.1); q = unit(A * x + d * f + u * lift); g = -UP * l * hang * r.uniform(.75, 1.2) * (1.05 - .3 * t); w = L * width * (1.1 - .55 * t)
            P.blade([c + q * l * z * s + g * s * s for s in (0, .38, .74, 1)], [w * .42, w * .62, w * .42, 0], u + A * x * .25, shade + r.uniform(-.10, .10) + .06 * t, m, fold=keel, tip=.13)
@species
def coconut(v=0):
    """coconut palm, .85 tall. v = 0 gentle bow, 1 strong beach lean, 2 nearly straight and younger"""
    P = Plant(70 + v); r = P.r; b = P.m(ramped('palmbark', 'bark', bump=.2)); lf = P.m(ramped('palm')); st = P.m(ramped('straw', 'bark', bump=0, rough=.5)); dry = P.m(ramped('dry')); nut = P.m(ramped('nut', 'bark', bump=.05, rough=.42)); H = (.60, .56, .50)[v]; X = (.13, .30, .05)[v]
    C = spline([(0, 0, -.01), (X * .42, .01, H * .30), (X * .82, .015, H * .66), (X, .01, H)], 60); R = []; S = []
    for j in range(61): t = j / 60; base = .0215 * (1 - .32 * t) + .024 * math.exp(-t * 17); k = j % 3; R.append(base * (1.10 if k == 0 else .97 if k == 1 else 1.0)); S.append(.34 if k == 1 else .62)
    P.limb(C, R, b, 12, lambda t: S[round(t * 60)] - .14 * math.exp(-t * 9)); T = C[-1]; ax = unit(C[-1] - C[-4])
    P.limb([T, T + ax * .02, T + ax * .05, T + ax * .07], [.016, .023, .018, .006], st, 9, .42)
    N = (17, 16, 14)[v]        # the crown: young fronds stand up, old ones hang
    for i in range(N):
        q = (i + .5) / N; a = i * 2.39996 + v; e = 1.28 - 1.20 * q + r.uniform(-.08, .08); L = (.24 + .13 * math.sin(math.pi * min(1, .25 + q * .7))) * r.uniform(.94, 1.06); frond(P, T + ax * (.052 - .03 * q), a, e, L, 1.0 + .22 * q, lf, st, 22, .33, .040, .40 + .30 * q, .66 - .22 * q, bare=.20, twist=r.uniform(-.18, .18))
    P.limb(spline([T + ax * .045, T + ax * .095 + Vector((.003, 0, 0)), T + ax * .135 + Vector((.010, .004, 0)), T + ax * .165 + Vector((.022, .009, 0))], 9), [.0038, .0050, .0056, .0057, .0053, .0046, .0037, .0027, .0017, .0006], lf, 7, lambda t: .62 + .22 * t)
    for a in ((2.2, 5.3)[:1 if v == 2 else 2]): frond(P, T + ax * .01, a + v, -.70, .25, .55, dry, dry, 15, .20, .030, .9, .45)
    for i in range((10, 9, 6)[v]):      # a full bunch hanging clear of the fronds
        a = i * 2.39996 + 1; c = T - ax * (.030 + .026 * (i % 3)) + polar(a, 0) * (.060 - .009 * (i % 3)); P.limb([T + ax * .012, (T + c) * .5 + polar(a, .4) * .016, c + UP * .02], [.004, .003, .0025], st, 5, .4, cap=False); P.ball(c, r.uniform(.0235, .0275), (.30, .55, .16, .72)[i % 4], nut, 14, 9, 1.14)
    return P
@species
def royalpalm(v=0):
    """royal palm, .95 tall: pale column, green crownshaft, bushy fronds. v = 0, 1"""
    P = Plant(90 + v); r = P.r; b = P.m(ramped('royal', 'bark', bump=.06, rough=.7)); lf = P.m(ramped('palm')); sh = P.m(ramped('fresh', 'bark', bump=0, rough=.32)); H = (.60, .54)[v]; n = 36
    P.limb([Vector((.006 * math.sin(j / n * 4 + v), 0, H * j / n - .01 * (j == 0))) for j in range(n + 1)], [(.024 + .0055 * math.sin(math.pi * min(1, j / n * 1.15)) - .009 * (j / n) ** 2 + .012 * math.exp(-j / n * 22)) * (1.035 if j % 3 == 0 else 1) for j in range(n + 1)], b, 16, lambda t: .66 - .22 * math.exp(-t * 12) - (.16 if round(t * n) % 3 == 0 else 0))
    T = Vector((.006 * math.sin(4 + v), 0, H)); P.limb([T + UP * z for z in (-.004, .004, .03, .06, .10, .135)], [.0205, .0235, .0235, .020, .0145, .008], sh, 16, lambda t: .52 + .2 * t)
    for i in range(16):
        q = (i + .5) / 16; frond(P, T + UP * (.132 - .02 * q), i * 2.39996 + v, 1.22 - 1.30 * q + r.uniform(-.06, .06), .275 * r.uniform(.93, 1.05), 1.15 + .45 * q, lf, sh, 23, .30, .034, .34, .60 - .18 * q, bushy=.42, twist=r.uniform(-.1, .1))
    P.limb(spline([T + UP * .125, T + UP * .160 + Vector((.002, 0, 0)), T + UP * .192 + Vector((.010, .003, 0)), T + UP * .214 + Vector((.024, .008, 0))], 9), [.0040, .0050, .0054, .0054, .0050, .0043, .0034, .0025, .0015, .0006], lf, 7, lambda t: .60 + .22 * t); return P
def strap(P, C, side, A, B, m, shade, seg=10):
    """a flattened stalk: half width A along side, half thickness B across it; lighter along its back, so stalks that overlap stay readable"""
    prev = None; N = len(C)
    for k, (p, a, b) in enumerate(zip(C, A, B)):
        d = unit(C[min(N - 1, k + 1)] - C[max(0, k - 1)]); x = unit(side - d * side.dot(d)); y = d.cross(x); row = [P.v(p + x * a * math.cos(q) + y * b * math.sin(q), shade(k / (N - 1)) - .16 * abs(math.cos(q)) ** 3) for q in [i / seg * TAU for i in range(seg)]]
        if prev: [P.f(prev[i], prev[(i + 1) % seg], row[(i + 1) % seg], row[i], m=m) for i in range(seg)]
        prev = row
    P.f(*prev, m=m)
@species
def travellers(v=0):
    """traveller's palm, .62 tall: a flat fan of torn paddle leaves facing -y. The stalks widen into sheaths that clasp each other left, right, left, right and close into a solid yellow-orange heart"""
    P = Plant(110); r = P.r; b = P.m(ramped('palmbark', 'bark')); lf = P.m(ramped('broad')); st = P.m(ramped('fan', 'bark', bump=0, rough=.42)); dr = P.m(ramped('dry', 'bark', tag='bark', bump=.15, rough=.75)); H = .125; n = 24; Y = Vector((0, 1, 0))
    P.limb([Vector((0, 0, H * j / 12 - .01 * (j == 0))) for j in range(13)], [.030 * (1.05 if j % 2 else .97) + .004 * math.exp(-j * .8) for j in range(13)], b, 18, lambda t: .4 + .15 * (round(t * 12) % 2)); c0 = Vector((0, 0, H + .012)); fan = lambda a: (Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a))))
    for k in range(14):        # old dry sheaths, a brown boat under the heart: broad, thin, each one clasping the next, split at the end
        e = k // 2; a = (1.40 + .060 * e + r.uniform(-.012, .012)) * (-1) ** k; D, sd = fan(a); l = .098 - .0095 * e + r.uniform(-.004, .004); o = Vector((-math.copysign(.004, a), 0, H - .002 - .0045 * e)); strap(P, [o, o + D * l * .35, o + D * l * .75, o + D * l], sd, [.017, .0135, .0085, .0022], [.0190 + .0006 * k, .0150 + .0006 * k, .0080, .0014], dr, lambda t, e=e: .20 + .07 * (e % 3) + .30 * t, 14)
    for i in range(n):
        x = (i - (n - 1) / 2) / ((n - 1) / 2); q = abs(x); D, sd = fan(x * 1.40); rank = 2 * abs(i - (n - 1) / 2) + (x > 0); o = Vector((-math.copysign(.0045 - .003 * q, x), 0, H + .040 * (1 - q) - .008)); e = c0 + D * .238 * r.uniform(.985, 1.015); th = .0062 + .0125 * rank / n
        W = [(0, .0120), (.18, .0108), (.36, .0084), (.50, .0064), (.64, .0048), (.82, .0037), (1, .0032)]; C = [o.lerp(e, u) for u, _ in W]; strap(P, C, sd, [w for _, w in W], [th + (.0030 - th) * min(1, u * 1.5) ** .8 for u, _ in W], st, lambda t: .10 + .16 * (1 - q) + .74 * t ** .8, 12)
        l = .232 * r.uniform(.95, 1.05) * (1 - .06 * q); tilt = .50 + r.uniform(-.06, .06); face = -Y * math.cos(tilt) + sd * math.sin(tilt); ac = sd * math.cos(tilt) + Y * math.sin(tilt); sag = .03 + .24 * q ** 1.5; rib = lambda t: e + D * l * t - UP * l * sag * t * t + Y * .05 * l * t * t; K = 12
        P.limb([rib(t) + face * .0012 for t in (0, .25, .5, .75, 1)], [.0040, .0034, .0027, .0018, .0008], st, 6, lambda t: .80 + .1 * t, cap=False); g = lambda t: .046 * math.sin(math.pi * min(1, .09 + t * .88)) ** .5; tone = r.uniform(-.02, .08); rag = r.uniform(.05, .60)
        for side in (-1, 1):   # the blade is torn between its veins: every strip has a soft end and hangs a little differently
            for k in range(K):
                torn = r.random() < rag; gap = r.uniform(.24, .46) if torn else 0; off = r.uniform(-.0055, .0055) if torn else 0; nod = .003 + (.004 + r.uniform(.0, .010)) * torn; s0 = .50 + tone + r.uniform(-.045, .045); G = []
                for j in range(3):
                    row = []
                    for u in (0, .40, .75, 1):
                        t = (k + .5 + (j / 2 - .5) * (1 - gap * u)) / K; w = g(t) * u * (1 + ((.07 if torn else .015) if j == 1 else 0) * (u == 1)); p = rib(t) + (ac * side + D * .30) * w + face * (w * .34 - (.30 * w + nod) * u * u + off * u); row.append(P.v(p, s0 + .16 * (1 - u) ** 2 - .05 * u + .05 * (j == 1), unit(face - ac * side * (.34 - .75 * u) + UP * .30 + D * (j - 1) * .12)))
                    G.append(row)
                [P.f(G[j][m_], G[j + 1][m_], G[j + 1][m_ + 1], G[j][m_ + 1], m=lf) for j in (0, 1) for m_ in range(3)]
    return P
@species
def fanpalm(v=0):
    """fan palm (Licuala / Livistona), .50 tall: ball of round pleated fans"""
    P = Plant(130 + v); r = P.r; b = P.m(ramped('bark', 'bark')); lf = P.m(ramped('broad')); st = P.m(ramped('straw', 'bark', bump=0, rough=.45)); H = (.24, .13)[v % 2]
    P.limb([Vector((.01 * math.sin(j * .3), 0, H * j / 20 - .01 * (j == 0))) for j in range(21)], [.024 * (1.12 if j % 2 else .94) + .010 * math.exp(-j * .6) for j in range(21)], b, 11, lambda t: .42 + .18 * (round(t * 20) % 2)); T = Vector((.01 * math.sin(6), 0, H)); n = 19
    for i in range(n):
        q = (i + .5) / n; a = i * 2.39996 + v; e = 1.38 - 1.62 * q; L = r.uniform(.13, .16); d = polar(a, e); C = [T + d * L * t - UP * .035 * t * t for t in (0, .33, .66, 1)]; P.limb(C, [.0052, .004, .0032, .0026], st, 5, .7, cap=False)
        o = C[-1]; D = unit(d - UP * .45); face = unit(UP * .9 + d * -.35 + polar(r.uniform(0, TAU), 0) * .15); A = unit(D.cross(face)); face = A.cross(D); K = 17; Rr = r.uniform(.098, .118); sh = .62 - .30 * q
        for k in range(K):     # one finger: two pleat faces joined at the heart, tips free and drooping
            th = (k - (K - 1) / 2) / K * 4.9; w = 4.9 / K * .5; u = lambda x, ra, h: o + (D * math.cos(x) + A * math.sin(x)) * ra + face * h - UP * .30 * ra * ra / Rr; R_ = lambda x: Rr * (1 - .16 * abs(x) / 2.4); l = R_(th) * r.uniform(.95, 1.05); s = sh + r.uniform(-.06, .06); c = P.v(o, s - .2); prev = None
            for q_, e, h in ((.60, 1.05, .006), (.74, .82, .004), (.87, .48, .001), (1, 0, -.004)):
                ra = lambda x: R_(x) * q_ if e > 1 else l * q_; row = [P.v(u(th - w * e, ra(th - w), h * .3 - .002), s - .08 + .10 * q_), P.v(u(th, ra(th), h), s + .10 + .06 * q_), P.v(u(th + w * e, ra(th + w), h * .3 - .002), s - .08 + .10 * q_)] if e else [P.v(u(th, l, h), s + .16)] * 3
                if prev: [P.f(*dict.fromkeys(z), m=lf) for z in ((prev[0], prev[1], row[1], row[0]), (prev[1], prev[2], row[2], row[1]))]
                else: P.f(c, row[1], row[0], m=lf); P.f(c, row[2], row[1], m=lf)
                prev = row
    return P
def bloom(P, p, n, r_, m):
    """five overlapping rounded petals set like a pinwheel; the shade runs from the yellow heart to the white tips"""
    n = unit(n); a = unit(n.orthogonal()); b = n.cross(a); s = P.r.uniform(0, 6); prof = ((0, .10, .02), (.28, .30, .30), (.62, .46, .72), (.88, .36, .92), (1, .14, .97))
    for i in range(5):
        t = i / 5 * TAU + s; d = a * math.cos(t) + b * math.sin(t); c = n.cross(d); prev = None
        for x, w, sh in prof:
            m0 = p + d * r_ * x + n * r_ * (.30 * x - .22 * x * x); row = (P.v(m0 - c * r_ * w * .62 + n * r_ * w * .16, sh), P.v(m0 + c * r_ * w * .62 - n * r_ * w * .16, sh))
            if prev: P.f(prev[0], prev[1], row[1], row[0], m=m)
            prev = row
@species
def frangipani(v=0):
    """frangipani tree, .42 tall: fat forked grey branches, whorls of long leaves and white-yellow pinwheels at the tips"""
    P = Plant(150 + v); r = P.r; b = P.m(ramped('palmbark', 'bark', bump=.12)); lf = P.m(ramped('broad')); fl = P.m(ramped('frangi', 'petal')); tips = []; skin = []
    def fork(p, d, L, w, lv):
        d = unit(d); q = p + d * L; skin.append((spline([p, p + d * L * .5 + UP * -.004, q + UP * .004], 5), [w * (1.04 - .055 * j) for j in range(6)]))
        if lv == 3 or (lv == 2 and r.random() < .15): tips.append((q, d)); return
        k = 3 if lv < 2 else 2; s = r.uniform(0, TAU); a = d.orthogonal().normalized(); c = d.cross(a)
        for i in range(k): t = s + i / k * TAU + r.uniform(-.3, .3); fork(q - d * w * .3, d * .72 + (a * math.cos(t) + c * math.sin(t)) * .78 + UP * .28, L * r.uniform(.70, .90), w * .74, lv + 1)
    fork(Vector((0, 0, -.01)), (.10, .04, 1), .112, .0225, 0); skin.append((spline([(0, 0, -.030), (.0004, 0, .004), (.004, .002, .036), (.0085, .003, .085)], 9), [.0350, .0342, .0325, .0300, .0278, .0262, .0250, .0238, .0228, .0215])); P.fuse(skin, b, .0046, 2500, lambda p, n: .50 + .22 * noise.noise(p * 60) + .12 * n.z - .14 * math.exp(-max(0, p.z) * 50), 4, lambda p: p.z < .125)
    for q, d in tips:
        k = r.randint(8, 10); f = r.random() < .72
        for i in range(k): a = i * 2.39996; o = polar(a, .50 - .85 * i / k) + d * .40; l = r.uniform(.060, .082); P.broad(q - d * .010 * (i / k), o, UP + d, l, l * .36, .60 - .26 * i / k + r.uniform(-.08, .08), lf, .24, .24, fine=True)
        if f:                    # a loose head of flowers standing above the leaves
            for i in range(r.randint(4, 6)): o = unit(d * .5 + polar(i * 2.39996, .15 + .9 * (i == 0)) * .8 + UP * .55); P.limb([q, q + o * .026, q + o * .040 + UP * .004], [.0024, .0018, .0012], b, 5, .8, cap=False); bloom(P, q + o * .041 + UP * .004, o + UP * .25, .0185, fl)
    return P

# ---------- low planting
def mound(P, c, rad, K, L, m, shade=.45, pairs=2, W=.5, dark=.10, low=-.25, jag=.10, wild=.4, lift=.35):
    """leafy lump: dark heart covered with sprigs"""
    r = P.r; P.core(c, tuple(x * .40 for x in rad), dark, P.m(heart()), 1, .14)
    for i in range(int(K * .45)): o = unit(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))); p = c + Vector((o.x * rad[0], o.y * rad[1], o.z * rad[2])) * r.uniform(.38, .70); p.z = max(p.z, .008); P.oval(p, polar(r.uniform(0, TAU), r.uniform(-.5, .5)) + o * .2, o + UP * .3, L * 1.05, L * .60, .10 + r.uniform(-.06, .08), m, sharp=2)
    for i in range(K):
        z = 1 - (1 - low) * (i + .5) / K; h = math.sqrt(max(0, 1 - z * z)); a = i * 2.39996; o = Vector((h * math.cos(a), h * math.sin(a), z)); p = c + Vector((o.x * rad[0], o.y * rad[1], o.z * rad[2])) * r.uniform(.86 - jag * .5, .98 + jag); p.z = max(p.z, .010); d = o + polar(r.uniform(0, TAU), r.uniform(-.4, .6)) * wild * 1.6 + UP * lift; P.sprig(p, d, o + UP * .6, L * r.uniform(.8, 1.2), shade + .22 * z + r.uniform(-.12, .12), m, pairs, W, unit(o + UP * .3), droop=.12, k=.5)
@species
def shrub(kind=0):
    """0 = dense round bush, 1 = croton with yellow and red leaves, 2 = rosette of long arching blades. About .15 tall"""
    P = Plant(170 + kind); r = P.r
    if kind == 0:
        lf = P.m(ramped('broad'))
        for c, s, k in (((0, 0, .070), .078, 150), ((.062, .026, .050), .056, 90), ((-.052, .040, .052), .058, 90), ((.004, -.060, .046), .052, 84)): mound(P, Vector(c), (s, s, s * .92), k, .034, lf, .50, 2, .55, low=-.62)
    elif kind == 1:
        lf = P.m(ramped('croton', var=.14)); b = P.m(ramped('bark', 'bark'))
        for i in range(15):
            a = i * 2.39996; d = unit(polar(a, 1.45 - .85 * (i / 15) ** .8)); L = r.uniform(.085, .125) * (1 - .15 * i / 15); q = d * L; P.limb([Vector((d.x * .006, d.y * .006, -.005)), q * .55, q], [.0042, .0034, .0024], b, 5, .5, cap=False)
            for k in range(13): t = k / 13; p = q * (.42 + .58 * t); o = polar(k * 2.39996, .25 + 1.0 * t) + d * .3; l = r.uniform(.040, .054); s = (.10 + .24 * t + r.uniform(0, .16)) if r.random() < .60 else r.uniform(.45, .95); P.broad(p, o, UP + d * .4, l, l * .34, s, lf, .32, .30, .16)
    else:
        lf = P.m(ramped('fresh')); P.core(Vector((0, 0, .012)), (.022, .022, .018), .2, lf, 2)
        for i in range(44):
            q = i / 44; a = i * 2.39996; e = 1.40 - 1.02 * q + r.uniform(-.08, .08); L = r.uniform(.15, .185) * (1 - .12 * q); d = polar(a, e); P.blade([d * .010 + d * L * t - UP * L * (.20 + .42 * q) * t * t + UP * .006 for t in (0, .22, .45, .66, .85, 1)], [.0042, .0088, .0105, .0090, .0052, 0], UP + d * -.2, .72 - .34 * q + r.uniform(-.06, .06), lf, fold=.42, tip=.10)
    return P
def bracts(P, p, n, s, m, c):
    """three papery heart-shaped bracts round one tiny cream flower: soft outline, a vein down the middle, an edge that is never quite flat"""
    r = P.r; n = unit(n); a = unit(n.orthogonal()); b = n.cross(a); t0 = r.uniform(0, 6)
    for i in range(3):
        t = t0 + (i + r.uniform(-.10, .10)) / 3 * TAU; d = a * math.cos(t) + b * math.sin(t); f = r.uniform(.45, .80); D = unit(d + n * f); x = unit(D.cross(n - d * .5)); N = x.cross(D); N = N if N.dot(n) > 0 else -N; l = s * r.uniform(.90, 1.10); o = p + n * s * .05 * i; w0 = r.uniform(0, 6); sh = .64 + r.uniform(-.13, .13); at_ = lambda u, w=0., lift=0.: o + D * (l * u) + x * (l * w) + N * l * (.16 * u - .22 * u * u + .15 * w * w + lift); rib = [P.v(at_(u), sh + e) for u, e in ((0, -.15), (.52, -.05), (1, .06))]
        for z in (-1, 1): e = [P.v(at_(u, z * w, .045 * math.sin(w0 + u * 9 + z)), sh + h) for u, w, h in ((.02, .19, -.10), (.14, .38, -.02), (.33, .485, .02), (.55, .475, .04), (.76, .360, .06), (.92, .180, .07))]; P.f(rib[0], *e, rib[2], rib[1], m=m)
    P.tiny(p, n, a, s * .52, s * .20, .80, c, blunt=.45)
@species
def bougainvillea(v=0):
    """bougainvillea, .20 tall and about .36 wide: arching sprays loaded with magenta bracts. v = 0 mound, 1 long and trailing (for planters, walls, bridges), 2 small"""
    P = Plant(190 + v); r = P.r; lf = P.m(ramped('fresh')); fl = P.m(ramped('magenta', 'petal')); cr = P.m(ramped('frangi', 'petal')); b = P.m(ramped('bark', 'bark')); K = (31, 30, 20)[v]; W = ((.10, .08), (.30, .055), (.055, .055))[v]; H = (.10, .075, .07)[v]
    for i in range((3, 6, 1)[v]): x = ((i - 1) * .062, (i - 2.5) * .092, 0)[v]; mound(P, Vector((x, r.uniform(-.012, .012), H * .46)), (H * .66, H * .62, H * .54), (44, 24, 60)[v], .036, lf, .42, 2, .56, low=-.80)
    for i in range(K):
        a = i * 2.39996; q = ((i + .5) / K) ** .9; o = Vector((W[0] * q * math.cos(a) * .85, W[1] * q * math.sin(a) * .7, H * .55)); d = polar(a, 1.30 - .95 * q); L = r.uniform(.085, .13) * (1 if v != 2 else .75); fall = r.uniform(.45, .80); C = [o + d * L * t - UP * L * fall * t * t for t in (0, .25, .5, .75, 1)]; P.limb(C, [.0022, .002, .0017, .0013, .001], b, 3, .45, cap=False)
        for k in range(8):
            t = .20 + .80 * k / 7; j = min(3, int(t * 4)); c = C[j].lerp(C[j + 1], t * 4 - j); s = polar(r.uniform(0, TAU), r.uniform(-.1, 1.1)) + UP * .25
            if t < .28: P.oval(c, s, UP + s * .3, .034, .018, .50 + r.uniform(-.1, .15), lf, sharp=2)
            else:
                bracts(P, c + s * .008, s + UP * .35, r.uniform(.0125, .0165), fl, cr)
                if k % 2: P.oval(c, -s + UP * .6, UP, .028, .015, .50, lf, sharp=2)
    return P
@species
def hedge(length=.4, w=.075, h=.085, leaf=1.):
    """clipped hedge along x, centred. Tile it end to end. leaf = leaf size, use about .6 for low borders"""
    P = Plant(210); r = P.r; lf = P.m(ramped('broad')); e = min(.024 * leaf + .004, w * .34); X, Y = length / 2, w / 2; dk = P.m(heart()); o = len(P.V)
    q = [(-X + e, -Y + e, 0), (X - e, -Y + e, 0), (X - e, Y - e, 0), (-X + e, Y - e, 0)]; [P.v(p, .05) for p in q]; [P.v((p[0], p[1], h - e), .15) for p in q]; P.f(o + 4, o + 5, o + 6, o + 7, m=dk); [P.f(o + i, o + (i + 1) % 4, o + 4 + (i + 1) % 4, o + 4 + i, m=dk) for i in range(4)]
    S = [((length, w), lambda a, b: (Vector((a * length - X, b * w - Y, h)), UP)), ((length, h), lambda a, b: (Vector((a * length - X, -Y, b * h)), Vector((0, -1, 0)))), ((length, h), lambda a, b: (Vector((a * length - X, Y, b * h)), Vector((0, 1, 0)))), ((w, h), lambda a, b: (Vector((-X, a * w - Y, b * h)), Vector((-1, 0, 0)))), ((w, h), lambda a, b: (Vector((X, a * w - Y, b * h)), Vector((1, 0, 0))))]
    for (a, b), g in S:
        n = int(a * b * 4700 / leaf ** 1.7 * (1.15 if g(0, 0)[1].z else 1))
        for i in range(int(a * b * 2400 / leaf ** 1.7)):     # shaded leaves behind the outer ones, lying flat against the heart
            p, m = g(r.random(), r.random()); p = p - m * r.uniform(.013, .019) * leaf; p.z = max(p.z, .006); d = m * .25 + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))); P.oval(p, d - m * d.dot(m), m, .026 * leaf, .015 * leaf, .13 + r.uniform(-.06, .08), lf, sharp=2)
        for i in range(n):
            p, m = g((i + .5) / n, (i * .61803) % 1); p = p - m * r.uniform(.002, .012) * leaf; d = m * r.uniform(.5, 1.) + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.3, 1.))) * .75; p.z = max(p.z, .010); d.z = max(d.z, .1 if p.z < .02 else -1); P.sprig(p, d, m + UP * .5, r.uniform(.024, .033) * leaf, .34 + .26 * (p.z / h) + (.12 if m.z else 0) + r.uniform(-.12, .12), lf, 2, .58, m, .08, .5)
    return P
@species
def grass(v=0):
    """grass tuft. v = 0 soft lawn edge, .07 tall; 1 tall feathery clump with seed heads, .17 tall"""
    P = Plant(230 + v); r = P.r; lf = P.m(ramped('fresh' if v == 0 else 'straw'))
    for i in range((70, 90)[v]):
        q = math.sqrt((i + .5) / (70, 90)[v]); a = i * 2.39996; o = Vector((math.cos(a), math.sin(a), 0)) * q * (.030, .022)[v]; L = r.uniform(.045, .078) if v == 0 else r.uniform(.11, .185); d = polar(a + r.uniform(-.5, .5), 1.45 - .75 * q); w = (.0030, .0032)[v]; P.blade([o + d * L * t - UP * L * (.16 + .30 * q) * t * t for t in (0, .35, .7, 1)], [w, w * .95, w * .6, 0], polar(a + 1.57 + r.uniform(-.6, .6), .5), .45 + r.uniform(-.14, .14), lf, fold=.4, tip=.26)
    if v == 1:
        for i in range(12):
            a = i * 2.39996; d = polar(a, 1.25 - .02 * i); L = r.uniform(.17, .205); C = [d * L * t - UP * .03 * t * t for t in (0, .4, .7, 1)]; P.limb(C, [.0012, .001, .0009, .0006], lf, 4, .75, cap=False)
            for k in range(9): c = C[2].lerp(C[3], k / 8); P.leaf(c, polar(k * 2.4, .7) + d, UP, .017, .005, .95, lf)
    return P

ALL = [(raintree_near, (0,)), (raintree_near, (1,)), (raintree_near, (2,)), (raintree, (0,)), (raintree, (1,)), (raintree, (2,)), (coconut, (0,)), (coconut, (1,)), (coconut, (2,)), (royalpalm, (0,)), (royalpalm, (1,)), (travellers, (0,)), (fanpalm, (0,)), (fanpalm, (1,)), (frangipani, (0,)), (shrub, (0,)), (shrub, (1,)), (shrub, (2,)), (bougainvillea, (0,)), (bougainvillea, (1,)), (bougainvillea, (2,)), (hedge, ()), (grass, (0,)), (grass, (1,))]
SPOT = [(-1.42, .30), (.02, .42), (1.46, .30), (-1.42, 2.35), (.02, 2.45), (1.46, 2.35), (-1.75, 1.35), (-1.20, 1.42), (-.62, 1.35), (.45, 1.42), (.95, 1.38), (1.78, -.86), (-1.70, -.62), (-1.12, -.60), (-.52, -.58), (-.02, -.62), (.36, -.60), (.72, -.62), (1.20, -.60), (-1.42, -1.14), (-.86, -1.14), (-.26, -1.14), (.24, -1.14), (.58, -1.12)]
def build():
    O = []
    for (f, a), (x, y) in zip(ALL, SPOT): o = at(f(*a), (x, y, 0)); O.append(o); print(o.name, 'faces', len(o.data.polygons), 'triangles', sum(len(p.vertices) - 2 for p in o.data.polygons), 'size', [round(v, 2) for v in o.dimensions])
    return O
REVIEW = dict(views=((0, 30), (32, 28), (180, 24), (0, 62)), close=[(-8, 9, .24, (.80, .395, .42)), (4, 21, .22, (.20, .635, .62)), (-6, 10, .21, (.86, .113, .28)), (0, 20, .175, (.36, .156, .14)), (-4, 24, .148, (.60, .099, .06)), (0, 22, .148, (.24, .064, .05)), (25, 10, .13, (.488, .390, .15)), (172, 12, .34, (.487, .862, .42)), (-6, 16, .095, (.285, .037, .07))])
