"""A stretch of Orchard Road in December, 3.6 x 1.3, running along x. No ION, no Tangs, no trees (TREES gives the empty tree pits).
What makes it Orchard Road (refs/web/xmas/00, refs/web/orchard/03, refs/claude/orchard):
1. Christmas lights slung right across the road: scrollwork arches with a star, curtains of bulbs, and lobed "petal" nets in yellow, pink and blue on wires
2. blue globes with a gold crown on top of the poles, as on the 2022-23 poles  3. broad paved walks in two greys with a yellow tactile strip
4. black and white kerb blocks, double yellow lines, striped crossing with zigzags and amber globe beacons
5. the flat white panelled bus shelter with its light box, stone benches and yellow-black chevron bollards  6. lime buses, blue and yellow taxis
Traffic keeps left: y > 0 runs toward +x, y < 0 toward -x. Road surface is z = ROAD, walks are z = WALK. Lanes at y = +-LANE[0], +-LANE[1].
Objects: orchard-ground, orchard-furniture, orchard-lamps, orchard-arch-0/1/2 (origin on the road, can drop in one by one), orchard-petals, orchard-glow-* (unseen sheets that light the road at night), then the vehicles as linked copies named car-*."""
from orkit import *
import vehicles as VH
ROAD, WALK, RW, HL, HW = .020, .036, .352, 1.80, .65
LANE = (.090, .256); ARCHES = (-1.22, .02, 1.26); CROSS = -.62
TREES = [(x, -.585) for x in (-1.60, -.98, -.28, .40, 1.00, 1.62)] + [(x, .585) for x in (-1.60, -.98, -.28, .40, 1.58)]      # eleven pits; the bus stop stands where a twelfth would be
def flat(name, polys, m, z, h=.0012):
    V, F = [], []
    for P in polys: v, f = tile(P, z - .001, z + h, .0004); b = len(V); V += v; F += [tuple(b + i for i in q) for q in f]
    return raw(name, V, F, m, 0)
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def garland(pts, r, m, n=260, seed=0, k=1.5):
    """fir garland along a curve"""
    q = random.Random(seed); f = along([tuple(p) for p in pts]); V, F = [], []
    for i in range(n):
        u = q.random(); p, t = Vector(f(u)), (Vector(f(min(1, u + .01))) - Vector(f(max(0, u - .01)))).normalized(); d = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))); d = (d - t * d.dot(t)).normalized(); R = (d + t * q.uniform(-.5, .5)).to_track_quat('Y', 'Z').to_matrix(); s = r * k; b = len(V); V += [p + d * r * .25 + R @ Vector(c) * s for c in ((-.12, 0, 0), (.12, 0, 0), (.07, .8, .03), (-.07, .8, .03))]; F.append((b, b + 1, b + 2, b + 3))
    return raw('garland', V, F, m, 0)
def spiral(c, R, a0, turns, n=34, end=.16): return [Vector((0, c[0] + (R * lerp(1, end, t ** .8)) * math.cos(a0 + turns * TAU * t), c[1] + (R * lerp(1, end, t ** .8)) * math.sin(a0 + turns * TAU * t))) for t in [i / (n - 1) for i in range(n)]]
def beads(path, step, r, L, dx=0.):
    f = along([tuple(p) for p in path]); n = max(2, int(f.length / step))
    for i in range(n + 1): p = f(i / n); L.append(((p[0] + dx, p[1], p[2]), r))
def star(R, r, n=8, squash=1.):
    P = []
    for i in range(2 * n): a = math.pi / 2 + i * math.pi / n; q = r if i % 2 else (R if i % 4 == 0 else R * .62); P.append((q * math.cos(a), q * math.sin(a)))
    return P
def arch(kind, M):
    """one arch in the y-z plane, feet on the walks"""
    y0 = .425; O, warm, cool, tiny = [], [], [], []; lo = lambda t: Vector((0, lerp(-y0, y0, t), .455 + .150 * math.sin(math.pi * t) ** .85)); hi = lambda t: Vector((0, lerp(-y0, y0, t), .520 + .225 * math.sin(math.pi * t) ** .90)); fr = M['frame']
    A, B = [lo(i / 60) for i in range(61)], [hi(i / 60) for i in range(61)]; O.append(bars([(A, .0062), (B, .0062)], fr, 8, 'chords')); chain = []; [beads(q, .0185, .0086, chain) for q in (A, B)]          # big bulbs threaded on the two chords, round from every side
    sc = []                                  # scrolls: pairs of volutes between the chords, larger toward the crown
    for s in (-1, 1):
        for i, t in enumerate((.075, .165, .270, .385)):
            c = (lo(t) + hi(t)) / 2; g = (hi(t) - lo(t)).length; R = g * .43; sl = math.atan2((lo(t + .02) - lo(t - .02)).z, (lo(t + .02) - lo(t - .02)).y); P = spiral((c.y * -s if False else c.y, c.z), R, sl + (math.pi if i % 2 else 0), 1.55 * (1 if i % 2 else -1)); P = P if s < 0 else [Vector((p.x, -p.y, p.z)) for p in P]; sc.append((P, [.0040, .0026])); f = along([tuple(p) for p in P]); k = max(2, int(f.length / .0135)); cool += [(f(i / k), lerp(.0064, .0046, i / k)) for i in range(k + 1)]
    O.append(bars(sc, fr, 7, 'scrolls')); cz = .682                     # the crown: a big star, two fir sprays, baubles
    P = star(.092, .030); st = prism([(x, z) for x, z in P], .012, M['star'], r=.0025); at(st, (.006, 0, cz), (math.pi / 2, 0, math.pi / 2)); O.append(at(st, (-.006, 0, cz), (math.pi / 2, 0, math.pi / 2))); rim = [Vector((0, x * .975, cz + z * .975)) for x, z in P]
    for a, b in zip(rim, rim[1:] + rim[:1]):     # a bulb on every point and in every notch, the rest evenly between, all on the edge of the star
        k = max(2, round((b - a).length / .0098)); [warm.append(((dx, *a.lerp(b, i / k)[1:]), .0029)) for i in range(k) for dx in (-.0068, .0068)]
    P2 = star(.050, .017); st = prism(P2, .018, M['gold'], r=.002); O.append(at(st, (-.009, 0, cz), (math.pi / 2, 0, math.pi / 2)))
    for s in (-1, 1): O.append(garland([hi(.5 + s * t) + Vector((0, 0, .004)) for t in [lerp(.10, .30, i / 12) for i in range(13)]], .0165, M['fir'], 260, 3 + s)); O.append(pearls([(hi(.5 + s * t) + Vector((dx, 0, .006)), .0090) for t, dx in ((.125, .010), (.165, -.011), (.205, .011), (.245, -.010), (.285, .008))], 0, M['red'], 'baubles', 4))
    # curtains of light under the lower chord, long-short rhythm, a drop at every end
    wire, drop = [], []
    for i in range(1, 28):
        t = i / 28; p = lo(t); n = (.052, .088, .064, .116)[i % 4] * (.75 + .45 * math.sin(math.pi * t)); wire.append(([p, p - Vector((0, 0, n))], .0008)); k = max(2, int(n / .0140))
        for j in range(1, k): (tiny if i % 2 else cool).append(((p.x, p.y, p.z - n * j / k), .0033))
        drop.append((p - Vector((0, 0, n + .006)), .0085 if i % 4 == 3 else .0060))
    O.append(bars(wire, fr, 5, 'wires')); O.append(pearls([d for i, d in enumerate(drop) if i % 2 == 0], 0, M['goldball'], 'drops', 4)); O.append(pearls([d for i, d in enumerate(drop) if i % 2], 0, M['pink' if kind % 2 else 'aqua'], 'drops', 4))
    # poles: white mast, fir and red ribbon wound round it, blue globe with a gold crown on top, box of presents at the foot
    for s in (-1, 1):
        y = s * y0; O.append(lathe([(0, WALK), (.022, WALK), (.022, WALK + .008), (.013, WALK + .014), (.0105, .20), (.0095, .578), (0, .578)], fr, 32, (0, y, 0))); O.append(lathe([(0, .546), (.0112, .546), (.0142, .5495), (.0142, .5525), (.0112, .5560), (.0118, .5610), (.0190, .5655), (.0262, .5735), (.0292, .5830), (.0280, .5850), (.0262, .5830), (.0180, .5740), (0, .5700)], M['gold'], 48, (0, y, 0))); hx = [Vector((.0165 * math.cos(a), y + .0165 * math.sin(a), lerp(WALK + .056, .462, i / 72))) for i, a in [(i, i / 72 * TAU * 4.5) for i in range(73)]]; O.append(garland(hx, .0120, M['fir'], 500, 11 + s)); hr = [Vector((.0135 * math.cos(a + math.pi), y + .0135 * math.sin(a + math.pi), lerp(WALK + .056, .462, i / 72))) for i, a in [(i, i / 72 * TAU * 4.5) for i in range(73)]]; O.append(bars([(hr, .0042)], M['red'], 7, 'ribbon')); cord = [Vector((p.x * 1.22, y + (p.y - y) * 1.22, p.z)) for p in hx]; beads(cord, .022, .0036, tiny); O.append(bars([(cord, .0011)], M['black'], 5, 'cord'))
        gz = .605; gr = .036; O.append(pearls([((0, y, gz), gr * .93)], 0, M['blue'], 'globe', 6)); net = []
        for k in range(12): a = k / 12 * math.pi; net.append(([(gr * math.cos(b) * math.cos(a), y + gr * math.cos(b) * math.sin(a), gz + gr * math.sin(b)) for b in [i / 26 * TAU for i in range(26)]], .0011, True))
        for v in (-.6, -.3, 0, .3, .6): net.append(([(gr * math.cos(v * 1.6) * math.cos(b), y + gr * math.cos(v * 1.6) * math.sin(b), gz + gr * math.sin(v * 1.6)) for b in [i / 26 * TAU for i in range(26)]], .0011, True))
        O.append(bars(net, M['bluewire'], 5, 'globe-net')); cr = []
        for k in range(7): a = k / 7 * TAU; d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-d.y, d.x, 0)); c = Vector((0, y, gz + gr * .86)); cr.append(([c + d * (.010 + .024 * math.sin(math.pi * t) * .8 + .020 * t) + w * .0125 * math.sin(TAU * t) + UP * (.040 * math.sin(math.pi * t) ** .8) for t in [i / 24 for i in range(25)]], .0024, True))
        O.append(bars(cr, M['crown'], 6, 'crown')); O.append(cyl(.012, .008, (0, y, gz + gr * .86), M['gold'], r=.002, seg=32)); O.append(box((.075, .075, .050), (0, y, WALK), M['white'], r=.006)); O.append(bars([([(a * .0385, y + b * .0385, WALK + z) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))], .0022, True) for z in (.010, .043)], M['gold'], 8)); O.append(garland([(.028 * math.cos(a), y + .028 * math.sin(a), WALK + .054) for a in [i / 24 * TAU for i in range(25)]], .017, M['fir'], 260, 21 + s)); O.append(pearls([((.030 * math.cos(a), y + .030 * math.sin(a), WALK + .062), .0062) for a in [k / 6 * TAU for k in range(6)]], 0, M['red'], 'berries', 3))
        for (gx, gy, w, h, c, rb) in ((-.062, -.004, .030, .026, 'red', 'gold'), (.058, .010, .024, .034, 'mint', 'red'), (.064, -.022, .020, .016, 'goldball', 'red')): g = WALK; O.append(box((w, w, h), (gx, y + gy * s, g), M[c], r=.0025, rot=(0, 0, .3 * s))); O += [box((w * 1.03, w * .20, h * 1.02), (gx, y + gy * s, g), M[rb], r=.001, seg=2, rot=(0, 0, .3 * s + q)) for q in (0, math.pi / 2)]; O.append(bars([([Vector((gx, y + gy * s, g + h)) + Vector((u * w * .32 * math.sin(math.pi * t) + u * .001, w * .16 * math.sin(TAU * t), w * .30 * math.sin(math.pi * t))) for t in [i / 12 for i in range(13)]], .0014) for u in (-1, 1)], M[rb], 6, 'bow'))
    O += [pearls(warm + chain, 0, M['warm'], 'bulbs-warm'), pearls(tiny, 0, M['warm'], 'bulbs-tiny', 2), pearls(cool, 0, M['cool' if kind % 2 == 0 else 'rose'], 'bulbs-cool')]; return bake(O, 'orchard-arch')
def petal(w, d, h, M, net, lampm, seed=0):
    """a lobed net like a flower petal floating on its wires, bulbs on the rim and little drops below"""
    rim = lambda a: 1 + .13 * math.cos(5 * a + seed) + .05 * math.cos(3 * a + 1.3 + seed); S = lambda u, v: Vector((w * v * rim(TAU * u) * math.cos(TAU * u), d * v * rim(TAU * u) * math.sin(TAU * u), h * (1 - v ** 2.2) - .010 * v ** 3 * math.cos(5 * TAU * u + seed))); it = [([S(i / 44, v) for i in range(44)], .0013 if v < 1 else .0032, True) for v in (.28, .52, .76, 1.)] + [([S(i / 20 + .06 * math.sin(math.pi * j / 8), lerp(.1, 1, j / 8)) for j in range(9)], .0010) for i in range(20)]; O = [bars(it, net, 5, 'net'), skin(S, 48, 6, M['veil-' + net.name.split('-')[-1].split('.')[0]], 'veil', closed=True)]
    B = [(S(i / 40, 1), .0040) for i in range(40)] + [(S((i + .5 * (j % 2)) / 14, (.28, .52, .76)[j]), .0032) for j in range(3) for i in range(14)]; W, D = [], []
    for i in range(11): p = S(i / 11, .90); n = .016 + .012 * ((i * 7) % 4) / 3; W.append(([p, p - UP * n], .0006)); D.append((p - UP * (n + .004), .0050))
    return bake(O + [pearls(B[:40], 0, lampm, 'bulbs', 3), pearls(B[40:], 0, lampm, 'bulbs', 2), bars(W, net, 4), pearls(D, 0, M['goldball'], 'drops', 3)], 'petal')
def shelter(M):
    """flat roof of white panels on two square piers, light box, stone benches, route pole with blank plates"""
    O = []; z = WALK; w, d, h = .56, .185, .222
    O.append(box((w, d, .026), (0, 0, z + h), M['white'], r=.006, seg=4)); O.append(box((w - .03, d - .03, .006), (0, 0, z + h - .005), M['grey'], r=.002)); O += [box((.0022, d + .0015, .0268), (x, 0, z + h - .0003), M['joint'], r=.0005, seg=1) for x in [lerp(-w / 2, w / 2, i / 6) for i in range(1, 6)]]; O.append(box((w - .024, d - .024, .005), (0, 0, z + h + .024), M['roof'], r=.002)); O += [box((.0016, d - .03, .0058), (x, 0, z + h + .0238), M['joint'], r=.0003, seg=1) for x in [lerp(-w / 2, w / 2, i / 12) for i in range(1, 12)]]; O += [box((.060, .012, .0030), (x, .0, z + h - .0065), M['tube'], r=.0012) for x in (-.20, -.10, 0, .10, .20)]
    for x in (-.17, .17): O.append(box((.040, .040, h), (x, .040, z), M['steel'], r=.005)); O.append(box((.046, .046, .012), (x, .040, z), M['grey'], r=.003))
    O += [box((.105, .026, .150), (-.17, -.004, z + .018), M['grey'], r=.005), box((.088, .0285, .108), (-.17, -.004, z + .048), M['ad1'], r=.003), box((.090, .020, .125), (.075, .046, z + .055), M['grey'], r=.004), box((.076, .0225, .100), (.075, .046, z + .068), M['ad2'], r=.0025)]; O += [box((.0070, .0070, .055), (x, .046, z), M['steel'], r=.002) for x in (.045, .105)]
    O += [box((.075, .036, .040), (x, y, z), M['granite'], r=.006, seg=4) for x, y in ((-.075, .020), (.010, -.004), (.236, .020))]; O.append(box((w * .985, .010, .012), (0, -d / 2 - .001, z + h + .007), M['band'], r=.002))
    x = -.312; O += [cyl(.0050, .245, (x, -.040, z), M['steel'], r=.001, seg=24), cyl(.0095, .006, (x, -.040, z), M['steel'], r=.002, seg=24), box((.006, .046, .030), (x, -.040, z + .205), M['band'], r=.002)] + [box((.005, .042, .013), (x, -.040, z + .186 - i * .0155), M[c], r=.0012) for i, c in enumerate(('green', 'paper', 'paper', 'green', 'paper'))]; return O
def bollard(M):
    O = [cyl(.0095, .062, (0, 0, 0), M['steel'], r=.003, seg=24), cyl(.0102, .024, (0, 0, .028), M['yellow'], r=.0006, seg=24), cyl(.0125, .004, (0, 0, 0), M['grey'], r=.001, seg=24)]
    for k in range(2):
        z = .032 + k * .010; V, F = [], []
        for i in range(33): a = i / 32 * TAU; q = abs(((i / 8) % 1) - .5) * 2; V += [(.01045 * math.cos(a), .01045 * math.sin(a), z + q * .006), (.01045 * math.cos(a), .01045 * math.sin(a), z + q * .006 + .0045)]
        for i in range(32): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        O.append(raw('chevron', V, F, M['black'], 0))
    return bake(O, 'bollard')
def lamp_post(M):
    """tall silver twin-arm lamp: long arm over the road (-y side), short one over the walk, blank festive banner"""
    O = [lathe([(0, 0), (.017, 0), (.017, .006), (.0105, .012), (.0100, .05), (.0085, .055), (.0062, .40), (.0050, .66), (0, .662)], M['steel'], 32)]; arm = lambda s, L, z: [Vector((0, s * L * t, z + .045 * math.sin(t * math.pi / 2))) for t in [i / 12 for i in range(13)]]
    a, b = arm(-1, .150, .600), arm(1, .085, .470); O.append(bars([(a, [.0045, .0032]), (b, [.0040, .0030])], M['steel'], 12, 'arms'))
    for p, s, k in ((a[-1], -1, 1.), (b[-1], 1, .8)): q = blob(.017 * k, M['steel'], rough=0, sub=3, squash=(.62, 1.75, .36)); O.append(at(q, p + Vector((0, s * .018 * k, .001)))); q = blob(.0145 * k, M['street'], rough=0, sub=2, squash=(.60, 1.65, .30)); O.append(at(q, p + Vector((0, s * .018 * k, -.0025))))
    bn = [[Vector((.0 + .0035 * math.sin(k / 10 * math.pi * 1.5), .010 + .056 * j, .300 + .125 * k / 10)) for j in (0, .25, .5, .75, 1)] for k in range(11)]; f = loft(bn, M['banner'], closed=False, name='banner', sm=60); O.append(f); O.append(bars([([(0, .004, z), (0, .070, z)], .0016) for z in (.299, .426)], M['steel'], 8)); P = star(.017, .006); s = prism(P, .0036, M['gold'], r=.0006, seg=2); O.append(at(s, (-.0012, .038, .366), (math.pi / 2, 0, math.pi / 2))); fl = [Vector((.0030, .038 + .0150 * math.cos(a), .327 + .0150 * math.sin(a))) for a in [math.radians(30 + 60 * i) for i in range(6)]]; O.append(bars([([fl[i], fl[i + 3]], .0011) for i in range(3)], M['white'], 6, 'flake')); O.append(pearls([(p, .0024) for p in fl] + [(Vector((.0032, .038, .327)), .0034)], 0, M['white'], 'dots', 2)); return bake(O, 'lamp-post')
def build():
    s = lambda n, c, **k: mat(f'or-{n}', c, **k); lampk = dict(rough=.35, coat=.5, ao=0)
    M = dict(frame=s('frame', '#ECE7DC', rough=.30, metal=.35, coat=.5, ao=.35), gold=metal('gold', rough=.22), goldball=metal('#E3B34E', rough=.10), red=paint('#B8241F', rough=.18, coat=1.), pink=s('pinkball', '#E0709C', rough=.14, coat=1, metal=.3), aqua=s('aquaball', '#5FB9CF', rough=.14, coat=1, metal=.3), star=s('star', '#FFE2A0', glow='#FFC04E', glow_k=.35, night_glow=2.2, **lampk), blue=s('globe-blue', '#2F62B8', glow='#2470FF', glow_k=.10, night_glow=1.5, **lampk), bluewire=s('blue-wire', '#8CC3F2', glow='#7CC0FF', glow_k=.25, night_glow=2.4, **lampk), crown=s('crown', '#F0BE4A', glow='#FFB92E', glow_k=.25, night_glow=2.6, **lampk), warm=lamp('#FFC25C', glow_k=.24, night_glow=3.5, rough=.22, coat=.8, coat_rough=.06), cool=lamp('#86BDFF', glow_k=.24, night_glow=3.1, rough=.22, coat=.8, coat_rough=.06), rose=lamp('#FF86BC', glow_k=.18, night_glow=3.0, rough=.22, coat=.8, coat_rough=.06), fir=leafy('#2F6B45', var=.25), white=mat('or-white', 'white', rough=.34, coat=.5, ao=.45), mint=paint('mint', coat=.6), roof=mat('or-roof', '#E4DFD4', rough=.5, coat=.2), grey=mat('or-grey', '#8B9094', rough=.45, metal=.3), steel=metal('#B9BFC4', rough=.30), joint=mat('or-joint', '#9A9A94', rough=.6), tube=lamp('#FFF6E4', glow_k=.8, night_glow=8), granite=clay('#8C8884', var=.10, bump_scale=140), band=mat('or-band', '#1F6A74', rough=.35, coat=.4), green=paint('jade'), paper=mat('or-paper', '#F4F1E8', rough=.5, glow='#FFF4DC', night_glow=.6), yellow=paint('#F0BC2B', rough=.35, coat=.5), black=mat('or-black', '#24262B', rough=.45, coat=.2), street=lamp('#FFE7BE', glow_k=.5, night_glow=14), banner=mat('or-banner', '#A8302B', rough=.8, sheen=.4, night_glow=.25, glow='#A8302B'),
             ad1=s('ad1', '#F3C9B8', glow='#FFD3BE', glow_k=.30, night_glow=1.6, **lampk), ad2=s('ad2', '#BCD9DE', glow='#CDEFF5', glow_k=.30, night_glow=1.6, **lampk))
    for n, c, g in (('yellow', '#E9B52E', '#FFC22E'), ('pink', '#E2659A', '#FF4F9A'), ('blue', '#4E97DB', '#3E9BFF')): M['net-' + n] = mat(f'or-net-{n}', c, rough=.4, coat=.4, ao=0, glow=g, glow_k=.18, night_glow=2.6); M['veil-' + n] = mat(f'or-veil-{n}', c, rough=.5, alpha=.32, ao=0, glow=g, glow_k=.08, night_glow=.55)
    G, Fn, rnd = [], [], random.Random(12)
    # ------------------------------------------------- ground: base, asphalt, kerb blocks, paving
    edge = fillet(rect(-HL, -HW, HL, HW), .05, 10); G.append(prism(edge, ROAD - .004, clay('stone'), r=.005)); asp = mat('or-asphalt', '#5F6167', rough=.86, bump=.35, bump_scale=240, var=0, ao=.4, spec=.3); G.append(prism(rect(-HL + .004, -RW, HL - .004, RW), .012, asp, (0, 0, ROAD - .012), r=.002)); ln = mat('or-line', '#F1EEE4', rough=.6, spec=.3); yl = mat('or-yellow-line', '#E5B12F', rough=.6); W, Y = [], []
    for s in (-1, 1): G.append(prism(fillet(rect(-HL, *sorted((s * (RW + .016), s * HW))[:1], HL, sorted((s * (RW + .016), s * HW))[1]), .045, 10), WALK - .006 - .010, clay('#A59C8F'), (0, 0, .010), r=.004))
    n = 60; kb = [mat('or-kerb-white', '#F0ECE2', rough=.55, coat=.15), mat('or-kerb-black', '#2E3035', rough=.55, coat=.15)]
    for c in (0, 1):
        L = [box((2 * HL / n - .0022, .0170, WALK - .004), (lerp(-HL, HL, (i + .5) / n), sgn * (RW + .0085), .006), kb[c], r=.0036, seg=2) for sgn in (-1, 1) for i in range(n) if (i + (sgn > 0)) % 2 == c and not abs(lerp(-HL, HL, (i + .5) / n) - CROSS) < .105]; G.append(bake(L, 'kerb'))
    for sgn in (-1, 1): G.append(box((.232, .0165, .0105), (CROSS, sgn * (RW + .0085), .0135), kb[0], r=.003))
    T = []; nx, ny = 72, 8; y0, y1 = RW + .019, HW - .004; ms = [clay('#CFC8BC', var=.07, bump=.06), clay('#A8A49D', var=.07, bump=.06), clay('#87858A', var=.07, bump=.06), clay('#D9A84B', var=.05), clay('#B98E77', var=.08)]
    for sgn in (-1, 1):
        for j in range(ny):
            for i in range(-1, nx):
                o = .5 * (j % 2); xa, xb = lerp(-HL + .004, HL - .004, max(0, (i + o) / nx)), lerp(-HL + .004, HL - .004, min(1, (i + 1 + o) / nx))
                if xb - xa < .006: continue
                ya, yb = lerp(y0, y1, j / ny), lerp(y0, y1, (j + 1) / ny); xm, ym = (xa + xb) / 2, sgn * (ya + yb) / 2; ramp = abs(xm - CROSS) < .115 and j == 0
                if any(abs(xm - tx) < .048 and abs(ym - ty) < .048 for tx, ty in TREES) or (abs(xm) > HL - .03 and j > ny - 2): continue
                k = 3 if abs(xm - CROSS) < .115 and j < 2 else 4 if j == ny - 1 else 2 if j in (2,) else 1 if (int((xm + 9) / .30) + j // 3) % 3 == 0 else 0; q = rect(xa + .0009, sgn * ya + sgn * .0009, xb - .0009, sgn * yb - sgn * .0009); q = q if sgn > 0 else q[::-1]; T.append((q, WALK - .010, WALK - (.004 if ramp else 0), k))
    G.append(tiles(T, ms)); G.append(balls([((CROSS + lerp(-.105, .105, i / 14), sg * lerp(y0 + .008, y0 + .060, j / 4), WALK - (.004 if j < 3 else 0)), .0030) for sg in (-1, 1) for i in range(15) for j in range(5)], 0, ms[3], 'tactile', 1))
    for x, y in TREES:                       # iron grates round the empty tree pits
        G.append(box((.090, .090, .004), (x, y, WALK - .010), clay('#6B4B36'), r=.001)); g = [([(x + a * .043, y + b * .043, WALK - .001) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))], .0028, True)] + [([(x + r * math.cos(t), y + r * math.sin(t), WALK - .0015) for t in [i / 32 * TAU for i in range(32)]], .0014, True) for r in (.016, .024, .032, .040)] + [([(x + .016 * math.cos(t), y + .016 * math.sin(t), WALK - .0015), (x + .041 * math.cos(t), y + .041 * math.sin(t), WALK - .0015)], .0012) for t in [k / 12 * TAU for k in range(12)]]; G.append(bars(g, M['black'], 5, 'grate'))
    # ------------------------------------------------- markings
    zc = lambda x: abs(x - CROSS) < .40
    W += [rect(CROSS - .078, y, CROSS + .078, y + .0385) for y in [-RW + .014 + i * .0695 for i in range(10)]]                                                                   # stripes run with the traffic
    W += [rect(x, y - .0032, x + .062, y + .0032) for y in (-.173, .173) for x in [-HL + .03 + i * .118 for i in range(31)] if not zc(x + .03) and x + .062 <= HL - .02]; W += [rect(*sorted((CROSS + s * .125, CROSS + s * .117))[:1], -.340 if s > 0 else .006, sorted((CROSS + s * .125, CROSS + s * .117))[1], -.006 if s > 0 else .340) for s in (-1, 1)]
    for s in (-1, 1): W += [rect(xa, s * .0075 - .0024, xb, s * .0075 + .0024) for xa, xb in ((-HL + .02, CROSS - .125), (CROSS + .125, HL - .02))]; Y += [rect(xa, s * y - .0022, xb, s * y + .0022) for y in (.330, .340) for xa, xb in ((-HL + .02, CROSS - .125), (CROSS + .125, HL - .02))]
    for s in (-1, 1):                        # zigzag before and after the crossing
        for y in (.173,):
            for side in (-1, 1):
                P = [(CROSS + side * (.150 + k * .030), s * y + (.020 if k % 2 else -.020)) for k in range(8)]
                for a, b in zip(P, P[1:]): d = Vector((b[0] - a[0], b[1] - a[1])).normalized() * .0030; a, b = (a[0] - d.x * .8, a[1] - d.y * .8), (b[0] + d.x * .8, b[1] + d.y * .8); q = [(a[0] + d.y, a[1] - d.x), (b[0] + d.y, b[1] - d.x), (b[0] - d.y, b[1] + d.x), (a[0] - d.y, a[1] + d.x)]; W.append(q)
    for x, y, d in ((-1.32, .256, 1), (-1.32, .090, 1), (.62, -.256, -1), (.62, -.090, -1), (.75, .090, 1), (-1.30, -.090, -1)): W += [[(x + d * a, y + b * d) for a, b in ((-.055, -.0045), (.018, -.0045), (.018, .0045), (-.055, .0045))], [(x + d * a, y + b * d) for a, b in ((.018, -.0145), (.058, 0), (.018, .0145))]]
    W = [q if sum(q[i - 1][0] * q[i][1] - q[i][0] * q[i - 1][1] for i in range(len(q))) > 0 else q[::-1] for q in W]; BX = [rect(x, .292 + a, x + .05, .296 + a) for x in [.62 + .075 * i for i in range(9)] for a in (0,)]; Y += [[(x0, .180), (x0 + .004, .180), (x0 + .004, .322), (x0, .322)] for x0 in (.585, 1.325)] + BX; G += [flat('white-lines', W, ln, ROAD), flat('yellow-lines', Y, yl, ROAD)]
    for x, y, r in ((-.18, -.09, .020), (1.48, .09, .020), (-1.5, .26, .018)): G.append(cyl(r, .0016, (x, y, ROAD - .0002), mat('or-iron', '#4C4E53', rough=.6, metal=.4), r=.0005, seg=48)); G.append(bars([([(x + q * r * math.cos(t), y + q * r * math.sin(t), ROAD + .0015) for t in [i / 32 * TAU for i in range(32)]], .0007, True) for q in (.45, .8)], M['black'], 5))
    for sg in (-1, 1): G += [box((.046, .012, .0012), (x, sg * (RW - .009), ROAD - .0002), M['black'], r=.0003, seg=1) for x in (-1.45, -.35, .45, 1.5)]
    # ------------------------------------------------- street furniture
    sh = shelter(M); bs = bake(sh, 'shelter'); at(bs, (.875, .525, 0), (0, 0, 0)); Fn.append(bs)
    bo = bollard(M); Fn += copies(bo, [((x, s * (RW + .046), WALK), .4 * i, 1) for s in (-1, 1) for i, x in enumerate([CROSS - .215, CROSS - .150, CROSS + .150, CROSS + .215])] + [((x, RW + .046, WALK), 0., 1) for x in (.62, .73, .84, 1.04)]); retire(bo)
    for sg, dx in ((-1, .135), (1, -.135)):   # beacons of the crossing: striped pole, amber globe
        x, y = CROSS + dx, sg * (RW + .040); Fn += [cyl(.0062, .031, (x, y, WALK + k * .031), (kb[1], M['white'])[k % 2], r=.0008, seg=22) for k in range(7)] + [cyl(.010, .006, (x, y, WALK), M['grey'], r=.002, seg=28), cyl(.0085, .006, (x, y, WALK + .216), M['grey'], r=.002, seg=28), pearls([((x, y, WALK + .240), .0205)], 0, lamp('#FFA62B', glow_k=.7, night_glow=6), 'beacon', 9)]
    pl, hs = [], [shrub(.030, leafy(c), i + 4, 42, .58) for i, c in enumerate(('leaf', 'leaf_dark', 'sage'))]; bg = [shrub(.030, leafy(c, var=.2), i + 9, 48, .49) for i, c in enumerate(('#C94F86', '#E07A9E'))]
    for x, y, L in ((-1.29, -.575, .40), (.06, -.575, .46), (.70, -.575, .36), (-1.29, .600, .40), (.06, .600, .46), (-.63, .600, .36), (-.63, -.600, .36), (1.31, -.575, .36)):         # long planters with clipped hedge and bougainvillea
        Fn.append(box((L, .062, .034), (x, y, WALK), M['granite'], r=.007, seg=4)); Fn.append(box((L - .016, .046, .002), (x, y, WALK + .0335), clay('#5B4030'), r=.0008, seg=1)); k = int(L / .030)
        for i in range(k):
            for j in (-1, 1): pl.append((rnd.randrange(3) if rnd.random() < .72 else 3 + rnd.randrange(2), (x + lerp(-L / 2 + .02, L / 2 - .02, (i + .5) / k), y + j * .011, WALK + .036), rnd.uniform(0, 6), rnd.uniform(.55, .85)))
    pl += [(2 if i % 3 else 0, (x + .024 * math.cos(i / 7 * TAU) * (i > 0), y + .024 * math.sin(i / 7 * TAU) * (i > 0), WALK - .006), i * 1.3, .42 + .08 * (i % 2)) for x, y in TREES for i in range(8)]; Fn.append(scatter(hs + bg, pl))
    for x, y, a in ((-1.29, -.505, 0), (.10, -.505, 0), (-.30 + .36, .528, math.pi), (1.31, -.505, 0)):       # benches: timber slats on cast ends
        sl = [box((.150, .0072, .0042), (0, -.012 + k * .0088, .030), mat('or-slat', 'wood', rough=.5, coat=.25, var=.12), r=.0012, seg=2) for k in range(4)] + [box((.150, .0036, .0080), (0, .0225 + k * .0016, .040 + k * .0105), mat('or-slat', 'wood'), r=.0012, seg=2) for k in range(2)] + [bars([([(x1, -.014, 0), (x1, -.014, .028), (x1, .018, .028), (x1, .026, .060)], .0024), ([(x1, .018, .028), (x1, .022, 0)], .0024)], M['black'], 8) for x1 in (-.058, .058)]; b = bake(sl, 'bench'); Fn.append(at(b, (x, y, WALK), (0, 0, a + math.pi)))
    for i, (c, x) in enumerate((('yellow', 0), ('red', .034), ('bluebin', .068))): bx = -.03 + x; m = M.get(c) or paint('#2E63B0', rough=.4, coat=.4); Fn += [prism(fillet(rect(-.0140, -.0125, .0140, .0125), .004), .046, m, (bx + .36, -.490, WALK + .003), r=.003), box((.0310, .0275, .007), (bx + .36, -.490, WALK + .048), m, r=.003), cyl(.0052, .0012, (bx + .36, -.5025, WALK + .036), M['black'], r=.0002, seg=24)]; at(Fn[-1], (bx + .36, -.5020, WALK + .036), (math.pi / 2, 0, 0))
    Fn.append(box((.112, .040, .005), (.364, -.490, WALK + .058), M['white'], r=.002, rot=(.12, 0, 0))); Fn += [box((.004, .034, .060), (.364 + q * .053, -.490, WALK), paint('jade'), r=.001) for q in (-1, 1)]
    hy = Vector((-.44, -.49, WALK)); Fn += [at(o, hy) for o in (lathe([(0, 0), (.012, 0), (.012, .004), (.0085, .006), (.0080, .030), (.0100, .032), (.0092, .038), (.005, .044), (0, .045)], M['red'], 32),)] + [at(cyl(.0046, .026, (0, 0, 0), M['red'], r=.001, seg=20), hy + Vector((-.013, 0, .021)), (0, math.pi / 2, 0))]
    lp = lamp_post(M); LP = []
    for sg in (-1, 1): LP += copies(lp, [((x, sg * (RW + .060), WALK), math.pi if sg < 0 else 0., 1) for x in (-1.68, -.34, .42, 1.70)])
    retire(lp)
    # ------------------------------------------------- lights over the road
    ar = [arch(0, M), arch(1, M)]; AR = [ar[0], ar[1], copies(ar[0], [((0, 0, 0), 0, 1)])[0]]
    for i, (o, x) in enumerate(zip(AR, ARCHES)): o.location = (x, 0, 0); o.name = f'orchard-arch-{i}'
    ps = [petal(.128, .078, .040, M, M['net-yellow'], M['warm'], 0), petal(.102, .066, .034, M, M['net-pink'], M['rose'], 1.2), petal(.106, .064, .034, M, M['net-blue'], M['cool'], 2.1)]; PP, wr = [], []
    for k, (x, own) in enumerate(((-.86, 1), (-.34, 0), (.42, 0), (.84, 1))):
        z0 = .575; cab = lambda t, x=x, z0=z0: Vector((x + .05 * math.sin(math.pi * t) * (-1) ** k, lerp(-.412, .412, t), z0 - .060 * math.sin(math.pi * t))); wr.append(([cab(i / 20) for i in range(21)], .0013))
        for j, t in enumerate((.20, .50, .80)): p = cab(t); w = ((0, 1, 0), (2, 0, 1), (0, 2, 0), (1, 0, 2))[k][j]; PP.append(copies(ps[w], [((p.x, p.y, p.z - .058), .35 * math.sin(k * 2.1 + j * 1.7), .94 + .10 * math.sin(k + j * 2))])[0]); wr += [([p, Vector((p.x + dx, p.y + dy, p.z - .026))], .0007) for dx, dy in ((-.05, 0), (.05, 0))]
        for s in ((-1, 1) if own else ()): LP.append(bars([([(x, s * .412, WALK), (x, s * .412, z0 + .012)], [.0070, .0046])], M['steel'], 18, 'mast')); LP += [pearls([((x, s * .412, z0 + .020), .0100)], 0, M['crown'], 'knob', 4), cyl(.012, .008, (x, s * .412, WALK), M['steel'], r=.002, seg=28)]
    PP.append(bars(wr, M['steel'], 5, 'cables')); [retire(o) for o in ps]
    hx = [(x, s * (RW + .060 - .150 - .018)) for x in (-1.68, -.34, .42, 1.70) for s in (-1, 1)]; GL = [pool('orchard-glow-street', [((x, y, WALK + .632), (.050, .050)) for x, y in hx], '#FFE2B4', 95), pool('orchard-glow-arch', [((x, y, .47), (.10, .26)) for x in ARCHES for y in (-.17, .17)], '#FFC27C', 6.5), pool('orchard-glow-petals', [((x, y, .47), (.16, .30)) for x in (-.86, -.34, .42, .84) for y in (-.18, .18)], '#FFB6A0', 2.2)]
    # ------------------------------------------------- traffic
    S = dict(bus=VH.bus(), blue=VH.taxi('blue'), yellow=VH.taxi('yellow'), sedan=VH.sedan(), suv=VH.suv(), mpv=VH.mpv(), hatch=VH.hatch(), bike=VH.motorbike()); CARS = []
    for k, x, y, a in (('bus', .93, LANE[1] + .012, 0), ('blue', -1.10, LANE[0], 0), ('suv', -.02, LANE[0], 0), ('hatch', .36, LANE[1], 0), ('sedan', 1.42, LANE[0], 0), ('bike', -.92, LANE[1] - .01, 0), ('yellow', -.24, -LANE[0], math.pi), ('bus', -1.22, -LANE[1], math.pi), ('mpv', .30, -LANE[1], math.pi), ('blue', .92, -LANE[0], math.pi), ('yellow', 1.42, -LANE[1], math.pi), ('sedan', -1.55, -LANE[0], math.pi)): c = copies(S[k], [((x, y, ROAD), a, 1)])[0]; c.name = f'car-{k}'; CARS.append(c)
    [retire(o) for o in S.values()]
    return [bake(G, 'orchard-ground'), bake(Fn, 'orchard-furniture'), bake(LP, 'orchard-lamps')] + AR + [bake(PP, 'orchard-petals')] + GL + CARS
REVIEW = tune(dict(views=((-26, 20), (24, 32), (152, 24), (0, 62)), res=(1200, 700), close=[(-52, 12, .30, (.38, .5, .55)), (62, 12, .24, (.82, .70, .24)), (18, 20, .24, (.32, .4, .22)), (-58, 6, .20, (.51, .5, .80))]))
