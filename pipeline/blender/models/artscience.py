"""ArtScience Museum. Ten fingers grow from one ring; six long ones rise at the back, four short ones open toward the bay.
Each finger is a hull: concave white inside, rounded shell outside, flat cheeks, and a skylight cut across its tip."""
from kit import *
FLAT = .74
def finger(az, end, reach, wide, thick, inner, outer, seam):
    """az = direction, end = how far it curls up (degrees), reach = radius of the arc, wide = half width at the belly, thick = depth at the tip"""
    N, K = 30, 9; R0 = .34; rings = []; ca, sa = math.cos(az), math.sin(az)
    for i in range(N + 1):
        t = i / N; p = math.radians(end) * t; e = p + .02
        cx, cz = R0 + reach * math.sin(e), .60 + reach * FLAT * (1 - math.cos(e)); q0 = math.hypot(math.cos(e), FLAT * math.sin(e)); nx, nz = -FLAT * math.sin(e) / q0, math.cos(e) / q0      # centre line of the inner face, normal points inside the bowl
        w = min(cx * .318, wide) * (1 - .30 * max(0, t - .42) ** 1.4 / .466); w = w if t > .02 else R0 * .33
        d = .10 + (thick - .10) * math.sin(min(1, t * 1.25) * math.pi / 2) ** 1.2; low = .72 - .12 * t; q = min(.045, w * .3); ring = []
        P = [(-w + q * .3, .0)] + [(-w + q + (2 * w - 2 * q) * k / K, -.055 * math.sin(math.pi * k / K) * min(1, w / .4)) for k in range(K + 1)] + [(w - q * .3, 0), (w, q * .75)]                                          # inner face, slightly dished
        P += [(w * low + .02, d * .80)] + [(w * low * math.cos(a), d * (.86 + .22 * math.sin(a))) for a in [math.pi * (.06 + .88 * k / K) for k in range(K + 1)]] + [(-w * low - .02, d * .80), (-w, q * .75)]
        for y, dep in P: x = cx - nx * dep; z = cz - nz * dep; ring.append((x * ca - y * sa, x * sa + y * ca, z))
        rings.append(ring)
    body = loft(rings, outer, caps=True, name='finger', sm=38, uv=True); body.data.materials.append(inner)
    n = len(rings[0])
    for f in body.data.polygons:      # the dished inner face is white resin, the rest is pearl shell
        ks = [v % n for v in f.vertices]
        if len(f.vertices) == 4 and max(ks) <= K + 2: f.material_index = 1
    bm = bmesh.new(); bm.from_mesh(body.data); tip = {tuple(round(x, 4) for x in v) for v in rings[-1]}; bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4 and all(tuple(round(x, 4) for x in v.co) in tip for v in f.verts)], context='FACES_ONLY'); bm.to_mesh(body.data); bm.free()      # open tip: the skylight goes in here
    rounded(body, .016, 3, 34)
    # skylight: a proud white frame, then dark glass set back
    R = [Vector(v) for v in rings[-1]]; c = sum(R, Vector()) / n; out = (c - sum((Vector(v) for v in rings[-2]), Vector()) / n).normalized(); s = lambda k, h: [c + (v - c) * k + out * h for v in R]
    fr = loft([s(.985, -.02), s(1.03, .0), s(1.03, .035), s(.90, .035), s(.86, .0), s(.86, -.05)], inner, caps=False, name='skyframe', sm=30); rounded(fr, .008, 2, 30)
    g = loft([s(.87, -.035), s(.5, -.032)], mat('skylight', '#1E2B33', rough=.16, coat=.35, coat_rough=.05, spec=.4, ao=0, glow='window_warm', night_glow=2.4), caps=True, name='skyglass'); return [body, fr, g]
def lily(r, m):
    a = [math.radians(18 + 324 * i / 40) for i in range(41)]; o = prism([(0, 0)] + [(r * math.cos(x), r * math.sin(x)) for x in a], .012, m, r=.004, seg=2, name='pad'); return o
def lotus(m, mc):
    L = []
    for ring, (n, tilt, s) in enumerate([(8, 1.05, 1.), (6, .62, .86), (4, .25, .7)]):
        for i in range(n):
            a = i / n * TAU + ring * .4; pts = []
            for k in range(7): t = k / 6; w = .020 * s * math.sin(math.pi * (t * .86 + .10)) + .001; h = .075 * s * t; b = tilt * (1 - .45 * t); rr = .004 + h * math.sin(b); z = h * math.cos(b) + .004; pts.append([((rr + abs(u) * .3) * math.cos(a) - u * math.sin(a), (rr + abs(u) * .3) * math.sin(a) + u * math.cos(a), z + abs(u) * .35) for u in (-w, -w * .5, 0, w * .5, w)])
            o = loft(pts, m, closed=False, name='petal'); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .003; subsurf(o, 1); L.append(o)
    L.append(cyl(.010, .022, (0, 0, .008), mc, r=.004, seg=20)); return L
def build():
    white = mat('resin-white', 'white', rough=.30, coat=.5, coat_rough=.10, sss=.10, ao=.40, ao_dist=.35)
    shell = mat('pearl-shell', '#E6E2DA', rough=.30, metal=.25, coat=.55, coat_rough=.14, ao=.5, ao_dist=.3, panel=(0, 11, .0016)); stone = clay('stone'); O = []
    # clockwise from the bay side: four short, six long. The long ones are never the same height.
    F = [(-90, 57, 1.16, .40, .42), (-54, 61, 1.14, .39, .42), (-18, 70, 1.36, .44, .45), (18, 80, 1.56, .50, .48), (54, 90, 1.62, .54, .50), (90, 101, 1.60, .56, .52), (126, 95, 1.66, .55, .52), (162, 84, 1.58, .51, .50), (198, 73, 1.38, .45, .46), (234, 61, 1.18, .40, .42)]
    for a, e, r, w, d in F: O += finger(math.radians(a), e, r, w, d, white, shell, None)
    # the ring they grow from, with the open eye in the middle
    O.append(lathe([(.30, .665), (.40, .655), (.44, .672), (.43, .70), (.33, .712), (.25, .70), (.235, .67), (.24, .60), (.30, .60)], white, 96, name='eye')); O.append(cyl(.24, .01, (0, 0, .60), glass('window'), r=.002))
    O.append(lathe([(.12, .30), (.42, .34), (.70, .46), (.80, .58), (.62, .60), (.30, .56), (.12, .5)], shell, 96, name='belly'))
    # basket of crossing columns and the round glass lobby under the flower
    st = mat('steel-white', 'white', rough=.35, coat=.4, ao=.4)
    for i in range(20):
        for s in (-1, 1): a = i / 20 * TAU; O.append(tube([(.52 * math.cos(a), .52 * math.sin(a), .085), (.60 * math.cos(a + s * .20), .60 * math.sin(a + s * .20), .46)], .013, st, smooth_path=False, name='basket'))
    O.append(cyl(.43, .40, (0, 0, .08), glass('window'), r=.01)); O += [cyl(.50, .035, (0, 0, z), white, r=.012) for z in (.075, .235)]
    for i in range(24): a = i / 24 * TAU; O.append(box((.010, .02, .36), (.437 * math.cos(a), .437 * math.sin(a), .10), st, r=.003, seg=2, rot=(0, 0, a), name='mullion'))
    # lotus pond: stone rim, dark clear water, pads and flowers
    O.append(lathe([(0, 0), (1.72, 0), (1.76, .02), (1.76, .085), (1.73, .105), (1.60, .105), (1.575, .085), (1.57, .05), (0, .05)], stone, 128, name='rim')); O.append(lathe([(1.44, .105), (1.60, .112), (1.61, .12), (1.44, .12)], clay('sand'), 128, name='walk'))
    pond = mat('pond', '#2C7C78', rough=.05, coat=1, coat_rough=.02, spec=.7, ao=0, bump=.06, bump_scale=9); O.append(cyl(1.565, .078, (0, 0, .004), pond, r=.002, seg=128))
    rnd = random.Random(4); pads = [lily(r, leafy(c, var=.12)) for r, c in ((.085, 'leaf'), (.062, 'sage'), (.10, 'leaf_dark'))]; fl = [lotus(mat('lotus-pink', '#F0A6B8', rough=.5, sss=.4), mat('lotus-core', 'butter', rough=.6))]; pos = []
    while len(pos) < 46:
        a, r = rnd.uniform(0, TAU), rnd.uniform(.72, 1.46)
        if all(math.hypot(r * math.cos(a) - x, r * math.sin(a) - y) > .15 for x, y in pos): pos.append((r * math.cos(a), r * math.sin(a)))
    for i, (x, y) in enumerate(pos):
        p = pads[i % 3].copy(); link(p); O.append(at(p, (x, y, .083), (0, 0, rnd.uniform(0, TAU)), rnd.uniform(.75, 1.15)))
        if i % 4 == 0:
            for q in fl[0]: c = q.copy(); link(c); c.location = Vector((x + .05, y + .03, .088)) + (c.location if q.location.length else Vector()); c.scale = (1.25,) * 3; O.append(c)
    for q in pads + fl[0]: retire(q)
    # planting along the promenade
    def shrub(r, m, seed):
        q = random.Random(seed); L = [blob(r * .86, m, seed=seed, sub=3, rough=.08)]; lf = prism([(0, -.5), (.26, -.12), (.22, .2), (0, .5), (-.22, .2), (-.26, -.12)], .05, m, r=0, name='leaf')
        for i in range(150):
            z = q.uniform(-.25, 1); a = q.uniform(0, TAU); s0 = math.sqrt(1 - z * z); n = Vector((s0 * math.cos(a), s0 * math.sin(a), z)); c = lf.copy(); link(c); c.location = n * r * .88; c.rotation_euler = (n + Vector((q.uniform(-.6, .6), q.uniform(-.6, .6), q.uniform(0, .7)))).to_track_quat('Y', 'Z').to_euler(); c.scale = (r * .42,) * 3; L.append(c)
        retire(lf); return bake(L, 'shrub')
    sh = [shrub(.075, leafy(c), i) for i, c in enumerate(['leaf', 'sage', 'leaf_dark'])]
    for i in range(26):
        a = i / 26 * TAU + .1
        if math.sin(a) < -.75: continue
        c = rnd.choice(sh).copy(); link(c); O.append(at(c, (1.66 * math.cos(a), 1.66 * math.sin(a), .135), (0, 0, rnd.uniform(0, TAU)), rnd.uniform(.8, 1.15)))
    for o in sh: retire(o)
    bl = [o for o in O if o.name.split('.')[0] in ('petal', 'pad', 'cyl', 'basket', 'mullion') or o.type == 'CURVE']; O = [o for o in O if o not in bl]; O.append(bake(bl, 'artscience-small')); return O
REVIEW = dict(views=((-18, 14), (40, 24), (170, 20), (0, 70)), close=[(-8, 10, .45, (.5, .18, .42)), (30, 30, .40, (.72, .22, .1))])
