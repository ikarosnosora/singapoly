"""Gardens by the Bay, 3.4 x 2.2. Supertree grove on the left, the two glasshouses on the right, a small lake in front of them.

What makes it recognisable (refs/claude/gardens, refs/web/gardens):
 1 supertrees of very different heights, trunk like a planted column, thin purple-red steel rods standing off the plants
 2 the crown is a trumpet of bare steel twigs that keep forking, nearly flat at the rim, with ragged tips; a pale membrane cup sits inside it
 3 the tallest one carries a round glass deck in its crown
 4 a thin golden skyway swings in one long curve between two trees and hangs from cables
 5 two shell shaped glasshouses: a long low one and a short steep one; white steel ribs stand OUTSIDE the glass and fan out like a scallop
 6 the glass is really clear: flower terraces and baobabs in the low one, a planted mountain with a waterfall and a walkway in the tall one"""
from kit import *
import plants
from plants import Plant, ramped, spline, polar, unit, species, UP

# ---------- materials of this place
def dome_glass():
    """thin architectural glass: see-through, with an even sheen of sky that grows toward the rim. No refraction and no mirror image of the studio lamps, so what is inside stays readable and no white spots break up over the panes"""
    m = mat('dome-glass', '#DCEBE8', rough=.28, metal=1, ao=0)
    if m.get('thin'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; b = [q for q in n if q.type == 'BSDF_PRINCIPLED'][0]; o = [q for q in n if q.type == 'OUTPUT_MATERIAL'][0]; t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.85, .95, .925, 1); w = n.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .22
    N = lambda x, **k: (lambda q: ([setattr(q, i, v) for i, v in k.items()], q)[1])(n.new(x)); L = l.new
    r = N('ShaderNodeMapRange'); [setattr(r.inputs[i], 'default_value', v) for i, v in ((1, 0), (2, 1), (3, .05), (4, .60))]; L(w.outputs['Fresnel'], r.inputs[0])
    tc = N('ShaderNodeTexCoord'); sz = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Reflection'], sz.inputs[0]); sky = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(sz.outputs[2], sky.inputs[0]); [setattr(sky.inputs[i], 'default_value', v) for i, v in ((1, -.35), (2, .95), (3, .42), (4, .80))]      # what a pane mirrors: ground below, open sky above
    g = N('ShaderNodeGroup'); g.node_tree = night_group(); day = N('ShaderNodeMapRange'); L(g.outputs[0], day.inputs[0]); [setattr(day.inputs[i], 'default_value', v) for i, v in ((1, 0), (2, 1), (3, 1), (4, .05))]; k = N('ShaderNodeMath', operation='MULTIPLY'); L(sky.outputs[0], k.inputs[0]); L(day.outputs[0], k.inputs[1])
    s = N('ShaderNodeEmission'); s.inputs[0].default_value = (*lin('#E4F1EE')[:3], 1); L(k.outputs[0], s.inputs[1]); x = N('ShaderNodeMixShader'); L(r.outputs[0], x.inputs[0]); L(t.outputs[0], x.inputs[1]); L(s.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'; m['thin'] = 1; return m
def uplight(): return mat('garden-light', '#FFE3B0', rough=.4, ao=0, glow='window_warm', glow_k=.25, night_glow=75)
plants.STOPS.update(rod=['#7C2A62', '#8F4377', '#A0648F', '#AD84A3', '#BA9AB2'])
def rods():
    """painted steel, deep purple-red on the trunk and paler and paler toward the tips of the twigs: one colour ramp along every branch"""
    return wash(ramped('rod', 'bark', rough=.40, spec=.5, bump=0, coat=.22, coat_rough=.2, ao=.32, ao_dist=.05), '#C04CFF', 1.15, .02, 1.45, .10)
def wash(m, color, k, z0, z1, floor=0., keep=.35):
    """a wall-washer after dark: coloured light from below, full at height z0 of the object, down to floor at z1. keep = how much of the own colour stays in it"""
    if m.get('wash'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; b = [q for q in n if q.type == 'BSDF_PRINCIPLED'][0]; src = b.inputs['Base Color'].links[0].from_socket; N = lambda x, **a: (lambda q: ([setattr(q, i, v) for i, v in a.items()], q)[1])(n.new(x))
    tc = N('ShaderNodeTexCoord'); sz = N('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sz.inputs[0]); r = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); l.new(sz.outputs[2], r.inputs[0]); [setattr(r.inputs[i], 'default_value', v) for i, v in ((1, z0), (2, z1), (3, 1.), (4, floor))]
    bw = N('ShaderNodeRGBToBW'); l.new(src, bw.inputs[0]); up = N('ShaderNodeMath', operation='MULTIPLY_ADD'); l.new(bw.outputs[0], up.inputs[0]); up.inputs[1].default_value = 1.6; up.inputs[2].default_value = .06; sc = N('ShaderNodeVectorMath', operation='SCALE'); sc.inputs[0].default_value = lin(color); l.new(up.outputs[0], sc.inputs['Scale']); x = N('ShaderNodeMix', data_type='RGBA'); s = [q for q in x.inputs if q.enabled]; s[0].default_value = keep; l.new(sc.outputs[0], s[1]); l.new(src, s[2]); l.new([q for q in x.outputs if q.enabled][0], b.inputs['Emission Color'])
    g = N('ShaderNodeGroup'); g.node_tree = night_group(); a = N('ShaderNodeMath', operation='MULTIPLY'); l.new(g.outputs[0], a.inputs[0]); l.new(r.outputs[0], a.inputs[1]); c = N('ShaderNodeMath', operation='MULTIPLY'); l.new(a.outputs[0], c.inputs[0]); c.inputs[1].default_value = k; l.new(c.outputs[0], b.inputs['Emission Strength']); m['wash'] = 1; return m
def ribs(): return wash(mat('garden-steel', '#F7F3EA', rough=.32, coat=.4, ao=.30, ao_dist=.06), '#FFDDAE', .34, .0, .62, .08, .3)      # the outer arches, lit from their feet
def veil_mat():
    """falling water: long pale streaks with clear gaps between them, thinner toward the edges and the foot. uv: u across, v from top to bottom"""
    m = mat('garden-fall', '#EAF6F8', rough=.18, spec=.6, ao=0, glow='#CFE9F2', glow_k=.10, night_glow=.55)
    if m.get('veil'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; b = [q for q in n if q.type == 'BSDF_PRINCIPLED'][0]; o = [q for q in n if q.type == 'OUTPUT_MATERIAL'][0]; uv = n.new('ShaderNodeUVMap'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0]); tc = n.new('ShaderNodeTexCoord')
    def M(op, *a):
        q = n.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate(a): (l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v))
        return q.outputs[0]
    def R(v, a, c, d, e): q = n.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; l.new(v, q.inputs[0]); [setattr(q.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, c, d, e))]; return q.outputs[0]
    u, v = sp.outputs[0], sp.outputs[1]; oi = n.new('ShaderNodeObjectInfo'); cb = n.new('ShaderNodeCombineXYZ'); l.new(M('MULTIPLY', u, 11.), cb.inputs[0]); l.new(M('MULTIPLY', v, 1.3), cb.inputs[1]); l.new(M('MULTIPLY', oi.outputs['Random'], 40.), cb.inputs[2]); t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1.; t.inputs['Detail'].default_value = 3.; l.new(cb.outputs[0], t.inputs['Vector'])
    edge = R(M('MINIMUM', u, M('SUBTRACT', 1., u)), .0, .20, 0., 1.); a = M('MULTIPLY', M('MULTIPLY', R(t.outputs[0], .34, .62, .10, .92), edge), R(v, .72, 1., 1., .45)); x = n.new('ShaderNodeMixShader'); tr = n.new('ShaderNodeBsdfTransparent'); l.new(a, x.inputs[0]); l.new(tr.outputs[0], x.inputs[1]); l.new(b.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0]); m['veil'] = 1; return m
def mist():
    """spray: soft puffs, dense in the middle and nothing at the outline"""
    m = mat('garden-mist', '#F4FBFC', rough=1, spec=0, ao=0, glow='#DDF0F5', glow_k=.18, night_glow=.35)
    if m.get('veil'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; b = [q for q in n if q.type == 'BSDF_PRINCIPLED'][0]; o = [q for q in n if q.type == 'OUTPUT_MATERIAL'][0]; w = n.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .5; r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; l.new(w.outputs['Facing'], r.inputs[0]); [setattr(r.inputs[i + 1], 'default_value', v) for i, v in enumerate((.05, .85, .30, 0.))]; x = n.new('ShaderNodeMixShader'); tr = n.new('ShaderNodeBsdfTransparent'); l.new(r.outputs[0], x.inputs[0]); l.new(tr.outputs[0], x.inputs[1]); l.new(b.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0]); m['veil'] = 1; return m
def steel(): return mat('garden-steel', 'white', rough=.32, coat=.4, ao=.30, ao_dist=.06)
def sweep(P, path, sec, m, shade=.5, cyc=False):
    """carry a flat section [(sideways, up)] along a path that stays level: decks, kerbs, beams"""
    N = len(path); first = prev = None; n = len(sec); area = sum(sec[i][0] * sec[(i + 1) % n][1] - sec[(i + 1) % n][0] * sec[i][1] for i in range(n)); eg = [Vector((sec[(i + 1) % n][1] - sec[i][1], sec[i][0] - sec[(i + 1) % n][0])) * (1 if area > 0 else -1) for i in range(n)]; nm = [(eg[i - 1] * eg[i - 1].length + eg[i] * eg[i].length).normalized() for i in range(n)]          # wide faces keep their own direction, only the narrow edge strips turn the light
    for j, p in enumerate(path):
        d = unit((path[(j + 1) % N] if cyc or j < N - 1 else p) - (path[j - 1] if cyc or j else p)); a = unit(d.cross(UP)); row = [P.v(p + a * x + UP * z, shade, a * q.x + UP * q.y) for (x, z), q in zip(sec, nm)]
        if prev: [P.f(prev[i], prev[(i + 1) % len(sec)], row[(i + 1) % len(sec)], row[i], m=m) for i in range(len(sec))]
        first = first or row; prev = row
    if cyc: [P.f(prev[i], prev[(i + 1) % len(sec)], first[(i + 1) % len(sec)], first[i], m=m) for i in range(len(sec))]
    else: P.f(*reversed(first), m=m); P.f(*prev, m=m)
def strip(P, path, sec, m, poly):
    """a garden path that runs out exactly along the edge of the lawn: whatever passes the outline is pulled back onto it, and the open end gets its own clean face"""
    path = [p for i, p in enumerate(path) if any(within(q.x, q.y, poly) for q in path[max(0, i - 3):i + 4])]; k = len(P.V); sweep(P, path, sec, m); E = [(Vector(a), Vector(b)) for a, b in zip(poly, poly[1:] + poly[:1])]
    for i in range(k, len(P.V)):
        x, y, z = P.V[i]
        if within(x, y, poly): continue
        c = Vector((x, y)); best = min((a + (b - a) * max(0, min(1, (c - a).dot(b - a) / max(1e-9, (b - a).length_squared))) for a, b in E), key=lambda q: (q - c).length); P.V[i] = (best.x, best.y, z)
    n = len(sec)
    for row, d in ((range(k, k + n), path[0] - path[1]), (range(len(P.V) - n, len(P.V)), path[-1] - path[-2])): P.f(*[P.v(P.V[i], .5, unit(Vector((d.x, d.y, 0)))) for i in row], m=m)
def bulb(k): return mat(f'bulb-{k}', 'window_warm', rough=.5, ao=0, glow='window_warm', glow_k=.2, night_glow=k)       # one material per brightness: kit keeps the first one made under each name
def turn(P, prof, m, seg=48, shade=.5, c=Vector((0, 0, 0))):
    """lathe into the plant mesh: prof = [(radius, z)]"""
    prev = first = None
    for i in range(seg):
        a = i / seg * TAU; row = [P.v(c + Vector((r * math.cos(a), r * math.sin(a), z)), shade) for r, z in prof]
        if prev: [P.f(prev[k], row[k], row[k + 1], prev[k + 1], m=m) for k in range(len(prof) - 1)]
        first = first or row; prev = row
    [P.f(prev[k], first[k], first[k + 1], prev[k + 1], m=m) for k in range(len(prof) - 1)]

# ---------- supertree
def trumpet(H, R):
    """the one line every rod follows: rad(z) = planted trunk; S(s, k) = (radius, height), s from 0 (where the rods begin to lean out, just under the top of the planting) to 1 (rim); at(z) = the s at a height"""
    r1 = .040 + .021 * H; h1 = H * .66; z0 = H * .59; rad = lambda z: r1 * (1.42 - .42 * min(1, z / h1) ** .55); r0 = rad(z0) + .012
    S = lambda s, k=1.: ((r0 + (R * 1.03 - r0) * max(0, s) ** 2.25) * k, z0 + (H - z0) * (1 - (1 - min(1, s)) ** 1.7) + max(0, s - 1) * .06); return r1, h1, z0, rad, S, lambda z: 1 - (1 - max(0, min(1, (z - z0) / (H - z0)))) ** (1 / 1.7)
@species
def supertree(H=1.4, R=.36, seed=0, deck=False):
    """one supertree, origin at its foot. Planted trunk, standing rods, forking crown, night lights on the twig joints"""
    P = Plant(300 + seed); r = P.r; r1, h1, z0, rad, S, sat = trumpet(H, R); sc = sat(h1)
    core = P.m(ramped('broad', 'leaf')); rod = P.m(rods()); cup = P.m(mat('supertree-cup', '#E3EAD6', rough=.5, sss=.1, ao=.4, glow='#7FC8F0', night_glow=.6)); rib = P.m(paint('sage')); L1, L2 = [P.m(mat(f'treelight-{c}', '#D8C6D4', rough=.35, ao=0, glow=c, glow_k=.04, night_glow=k)) for c, k in (('#FF4F98', 15), ('#7FCBFF', 12))]
    turn(P, [(rad(z) * .86, z) for z in [h1 * j / 12 for j in range(13)]], core, 24, .12)
    # membrane cup inside the crown, with its ribs
    s1 = .60; C = [S(sc * .4 + (s1 - sc * .4) * j / 14, .855) for j in range(15)]; turn(P, [(a, b + .012) for a, b in C] + [(C[-1][0] * .97, C[-1][1] + .012)] + [(a * .955, b + .018) for a, b in reversed(C[4:])], cup, 48)
    for i in range(20): a = i / 20 * TAU; P.limb([Vector((x * 1.02 * math.cos(a), x * 1.02 * math.sin(a), z + .010)) for x, z in C[::2]], [.0042, .0040, .0038, .0034, .0030, .0026, .0022, .0018], rib, 5, .5, cap=False)
    q, z = S(.40 if deck else .46, .84); turn(P, [(0, z), (q, z)], core, 32, .15)
    for i in range(0 if deck else int(24 + 30 * H)): a = i * 2.39996; e = math.sqrt((i + .5) / (24 + 30 * H)) * q * .92; plants.fern(P, Vector((e * math.cos(a), e * math.sin(a), z)), UP, r.uniform(.048, .070), P.m(ramped(('fresh', 'broad', 'rain')[i % 3])), 5)
    if deck:     # round glass deck resting in the crown
        z = S(.66)[1]; q = S(.60)[0]; dk = P.m(glass('window')); wh = P.m(steel()); turn(P, [(0, z), (q * .92, z), (q * 1.02, z + .012), (q * 1.02, z + .020), (q * .9, z + .022)], wh, 64); turn(P, [(q * .90, z + .02), (q * .95, z + .078)], dk, 64); turn(P, [(q * .6, z + .078), (q * 1.05, z + .078), (q * 1.08, z + .086), (q * 1.05, z + .096), (q * .55, z + .104), (0, z + .106)], wh, 64)
        for i in range(32): a = i / 32 * TAU; P.limb([Vector((q * .91 * math.cos(a), q * .91 * math.sin(a), z + .02)), Vector((q * .96 * math.cos(a), q * .96 * math.sin(a), z + .078))], [.0022, .0022], wh, 4, .5, cap=False)
        pv = P.m(mat('solar-panel', '#2C3E5E', rough=.18, coat=.8, coat_rough=.05, ao=.2)); top = lambda k: z + .106 - .010 * max(0, k - .55) / .5 - .002 * k / .55 * (k < .55)
        for i in range(24):      # solar panels on the deck roof, three to a wedge
            for k0, k1 in ((.34, .52), (.55, .73), (.76, .94)):
                g = .035 / k1; a0, a1 = (i + .5) / 24 * TAU + g * .5, (i + 1.5) / 24 * TAU - g * .5; c = [(a0, k0), (a1, k0), (a1, k1), (a0, k1)]; lo = [P.v(Vector((q * k * math.cos(a), q * k * math.sin(a), top(k) - .003)), .5) for a, k in c]; hi = [P.v(Vector((q * k * math.cos(a), q * k * math.sin(a), top(k) + .0035)), .5) for a, k in c]; P.f(*hi, m=pv); [P.f(lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4], hi[j], m=wh) for j in range(4)]
        P.ball(Vector((0, 0, z + .106)), q * .22, .5, dk, 32, 10, .35)
    # living wall: patches of different plants, drier and redder higher up. It ends in a ragged edge, and a few creepers climb on over the foot of the cup
    wl = lambda x, kind='leaf': wash(ramped(x, kind, tag='wall'), '#B24DFF', .95, .02, 1.30, .14, .45); M = [P.m(wl(x)) for x in ('broad', 'fresh', 'rain', 'blue', 'croton')] + [P.m(wl('magenta', 'petal'))]; N = int(560 * H + 160); wall = lambda z: rad(z) * .87 if z < h1 * .97 else max(rad(h1) * .87, S(sat(z), .862)[0])
    ragged = lambda a: h1 * (1.035 + .11 * noise.noise(Vector((math.cos(a) * 2.3, math.sin(a) * 2.3, seed * 5.))) + .05 * noise.noise(Vector((math.cos(a) * 7, math.sin(a) * 7, seed * 2.))))
    def tuft(p, o, sd, l, q, m, k=5, tw=.25):
        up = r.uniform(-.2, .5)
        for j in range(k): t = j / k * TAU + r.uniform(-.3, .3); d = o * .62 + (sd * math.cos(t) + UP * math.sin(t)) * .85 + UP * (up - tw); P.oval(p, d, o + UP * .6 + d * -.2, l * (.72 if q == 5 else 1), l * (.32 if q == 1 else .44), .46 + .18 * math.sin(t) + r.uniform(-.14, .16), m, unit(o + UP * .35), .55, sharp=2)
    for i in range(N):
        a = i * 2.39996 + r.uniform(-.2, .2); z = ragged(a) * ((i + .5) / N) ** .98; o = polar(a, 0); sd = Vector((-math.sin(a), math.cos(a), 0)); p = o * wall(z) + UP * z; g = noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, z * 5.5 + seed * 3))) + r.uniform(-.10, .10); q = 1 if g < -.24 else 0 if g < 0 else 2 if g < .20 else 3 if g < .32 else 4 if r.random() < .45 else 5; tuft(p, o, sd, r.uniform(.022, .034) * (.8 + .2 * H), q, M[q])
        if i % 9 == 4:       # a fern or bromeliad reaching out between the rods
            for j in range(5): d = o * .9 + sd * (j - 2) * .34 + UP * r.uniform(.2, .8); k = r.uniform(.034, .052); P.blade([p + d * k * t - UP * k * .8 * t * t for t in (0, .4, .75, 1)], [.0028, .0050, .0036, 0], UP + o * .3, .60 + r.uniform(-.1, .1), M[1] if g < .15 else M[4], fold=.35, tip=.14)
    for i in range(int(9 + 4 * H)):       # creepers
        a = i / int(9 + 4 * H) * TAU + r.uniform(-.2, .2); e = r.uniform(.20, .46); V = []; w = r.uniform(0, 6)
        for j in range(13): s = sat(h1 * .97) + (e - sat(h1 * .97)) * j / 12; b = a + .16 * math.sin(w + j * .55); x, z = S(s, .868); V.append((Vector((x * math.cos(b), x * math.sin(b), z)), polar(b, 0), Vector((-math.sin(b), math.cos(b), 0))))
        P.limb([v[0] for v in V], [.0026 * (1 - .06 * j) for j in range(13)], M[0], 4, .22, cap=False)
        for j, (p, o, sd) in enumerate(V): [tuft(p + sd * r.uniform(-.007, .007) * (1.5 - j / 12) + UP * r.uniform(-.008, .008), o, sd, r.uniform(.018, .025) * (1.15 - .045 * j), 0, M[(0, 2, 1)[i % 3]], 4) for _ in range(3 if j < 5 else 2 if j < 9 else 1)]
    # rods: up the trunk, out over the trumpet in one line, then forking again and again. A fork leaves its parent along the same direction and swings out
    pt = lambda a, s, k=1.: Vector((S(s, k)[0] * math.cos(a), S(s, k)[0] * math.sin(a), S(s, k)[1])); lamps = []; hue = lambda s: .06 + .88 * max(0, min(1, (s - .08) / .80)); ease = lambda u: u * u * (3 - 2 * u)
    def grow(a, s, i, w, k, spread, LV):
        if i >= len(LV) - 1: return
        last = i == len(LV) - 2; s1 = LV[i + 1] + r.uniform(-.035, .035); fork = i != 2 or r.random() < .35; n = (6, 4, 3, 2, 2)[i]
        for x in ((-1, 1) if fork else (r.uniform(-.4, .4),)):
            a1 = a + x * spread[i] * r.uniform(.75, 1.2); s2 = s1 + r.uniform(-.10, .05) if last else s1; w1 = w * (.74 if fork else .88); Q = [pt(a + (a1 - a) * ease(u), s + (s2 - s) * u, k) for u in [j / n for j in range(n + 1)]]
            if last: Q[-1].z += r.uniform(0, .02)
            P.limb(Q, [w + (w1 - w) * j / n for j in range(n + 1)], rod, (6, 5, 4, 4, 3)[i], lambda t, s=s, s2=s2: hue(s + (s2 - s) * t), cap=last)
            if i >= 2 and r.random() < .55: lamps.append(Q[-1])
            grow(a1, s2, i + 1, w1, k, spread, LV)
    n = 15 + int(H * 4); w = .0033 + .0009 * H
    for i in range(n):
        a = i / n * TAU; Z = [z0 * j / 7 for j in range(8)]; P.limb([Vector(((rad(z) + .012) * math.cos(a), (rad(z) + .012) * math.sin(a), z)) for z in Z] + [pt(a, s) for s in (.05, .10)], [w * 1.1] * 8 + [w * 1.05, w], rod, 6, .06, cap=False); g = TAU / n; grow(a, .10, 0, w, 1., [g * .26, g * .25, g * .22, g * .20, g * .16], [.10, .36, .58, .76, .90, 1.02])
    for i in range(n // 2):       # crossing braces on the trunk
        a = i / (n // 2) * TAU + .1; b = a + TAU / n * r.choice((-1, 1)); zb = h1 * r.uniform(.1, .7); q = lambda a, z: Vector(((rad(z) + .012) * math.cos(a), (rad(z) + .012) * math.sin(a), z)); P.limb([q(a, zb), q((a + b) / 2, zb + .06), q(b, zb + .12)], [w * .7] * 3, rod, 5, .06, cap=False)
    for i in range(n // 3): g = TAU / (n // 3); grow(i * g + .1 + g * .5, .42, 1, w * .7, .95, [0, g * .25, g * .22, g * .18, g * .15], [0, .42, .60, .76, .90, .98])      # a second, thinner layer of twigs inside
    for z in (h1 * .33, h1 * .66, z0 * .985): q = rad(z) + .012; P.limb([Vector((q * math.cos(a), q * math.sin(a), z)) for a in [j / 36 * TAU for j in range(37)]], [w * .8] * 37, rod, 5, .06, cap=False)
    flood = P.m(mat('treelight-flood', '#D8C6D4', rough=.4, ao=0, glow='#B07CFF', glow_k=.05, night_glow=170)); [P.ball(polar(i / 9 * TAU + .3, 0) * (rad(0) + .050) + UP * .034, .0085, .5, flood, 8, 5) for i in range(9)]          # floodlights at the foot, washing the plants after dark
    for j, p in enumerate(lamps): P.ball(p + UP * .002, .0039, .5, L1 if j % 3 else L2, 5, 3)
    return P

# ---------- glasshouse: every arch stands on two feet, and the arches fan open like the ribs of a scallop
def shell(L, W, H, skew, front, back, nr, bars, name, py=.88, pz=.80):
    """L x W footprint, H high. skew pushes the crest along the length; front/back = how steeply each end comes down"""
    st = ribs(); G = dome_glass()
    def arch(th, u, k=1.):     # th -90..90 degrees = which arch, u 0..pi = along the arch
        c, s = math.cos(th), math.sin(th); xf = L * .40 * s + skew * .25 * c; xt = L * .50 * s + skew * c; yf = W / 2 * max(.02, c) ** .55; zt = H * max(0, c) ** (front if s < 0 else back); q = math.sin(u); y = yf * math.copysign(abs(math.cos(u)) ** py, math.cos(u)); return Vector(((xf + (xt - xf) * q ** 1.3) * k, y * k, zt * q ** pz * k))
    TH = lambda t: math.radians(-88 + 176 * t); n1, n2 = 72, 40; g = loft([[arch(TH(i / n1), math.pi * j / n2) for j in range(n2 + 1)] for i in range(n1 + 1)], G, closed=False, name=f'{name}-glass', sm=80); P = Plant(5); w = P.m(st); 
    def off(th, u, h):
        a, b = arch(th, min(math.pi, u + .02)) - arch(th, max(0, u - .02)), arch(th + .02, u) - arch(th - .02, u); n = a.cross(b); p = arch(th, u); n = unit(n); n = n if n.dot(p - Vector((skew * .3, 0, 0))) > 0 else -n; return p + n * h
    stand = lambda u: .022 + (.012 + .030 * H) * math.sin(u) ** 1.5          # the ribs keep further from the glass toward the crest
    for i in range(nr):          # main ribs, clear of the glass, tied back with short struts
        th = math.radians(-80 + 160 * i / (nr - 1)); big = .0105 * (.72 + .28 * math.cos(th)); A = [off(th, math.pi * (.004 + .992 * j / 44), stand(math.pi * (.004 + .992 * j / 44))) for j in range(45)]; A[0].z = A[-1].z = -.0; P.limb(A, [big] * 45, w, 10, .5)
        for j in range(2, bars * 2 - 1): u = math.pi * j / (bars * 2); P.limb([off(th, u, .0), off(th, u, stand(u))], [.0036, .0036], w, 5, .5, cap=False)
    lp = P.m(uplight())
    for i in range(nr):          # the lamps that light the ribs after dark
        for u in (0, math.pi): p = off(math.radians(-80 + 160 * i / (nr - 1)), max(.02, min(math.pi - .02, u)), .040); P.ball(Vector((p.x, p.y, .010)), .0062, .5, lp, 8, 5)
    fine = (nr - 1) * 3
    for i in range(1, fine):     # glazing bars: thin arches between the ribs, long bars across them
        if i % 3: th = math.radians(-80 + 160 * i / fine); P.limb([off(th, math.pi * j / 32, .002) for j in range(33)], [.0019] * 33, w, 4, .5, cap=False)
    for j in range(1, bars * 2): u = math.pi * j / (bars * 2); P.limb([off(math.radians(-86 + 172 * i / 48), u, .002) for i in range(49)], [.0025 if j % 2 else .0032] * 49, w, 5, .5, cap=False)
    foot = [arch(TH(i / 60), 0) for i in range(61)] + [arch(TH(i / 60), math.pi) for i in range(60, -1, -1)]; foot = [Vector((p.x, p.y, 0)) for p in foot]; foot = [p for i, p in enumerate(foot) if (p - foot[i - 1]).length > .004]; sweep(P, foot, [(-.024, -.01), (.022, -.01), (.022, .030), (.016, .036), (-.018, .036), (-.024, .030)], w, .5, True)
    o = link(bpy.data.objects.new(f'{name}-frame', P.done(f'{name}-frame'))); return [g, o], arch
def inside(arch, x, y, pad=.04):
    """is a point on the floor under this shell"""
    best = min((abs((arch(math.radians(t), 0)).x - x), arch(math.radians(t), 0).y) for t in range(-86, 87, 2)); return best[0] < .03 and abs(y) < abs(best[1]) - pad
def beds(P, spots, seed=0):
    """drifts of small flowers: spots = [(x, y, z, rx, ry, turn, colour)]"""
    r = random.Random(seed); g = P.m(ramped('fresh'))
    for x, y, z, rx, ry, rot, c in spots:
        m = P.m(ramped(c, 'petal')); n = int(rx * ry * 26000)
        for i in range(n):
            q = math.sqrt((i + .5) / n); a = i * 2.39996; u, v = rx * q * math.cos(a), ry * q * math.sin(a); p = Vector((x + u * math.cos(rot) - v * math.sin(rot), y + u * math.sin(rot) + v * math.cos(rot), z + .012 * (1 - q * q) + r.uniform(0, .005))); [P.tiny(p, polar(r.uniform(0, TAU), .5), UP, .017, .008, .42 + r.uniform(-.15, .15), g) for _ in range(2)]; o = p + UP * .010; s = r.uniform(0, 6)
            for k in range(4): P.tiny(o, polar(s + k * TAU / 4, .55), UP, .0085, .0075, .55 + r.uniform(-.2, .25), m)
def flower_dome(O):
    A, arch = shell(1.42, .84, .43, -.13, .86, .62, 17, 7, 'flowerdome'); P = Plant(61); floor = P.m(clay('sand')); wall = P.m(clay('ivory')); r = P.r
    F = [arch(math.radians(-87 + 174 * i / 60), 0) for i in range(61)]; F = [Vector((p.x * .985, p.y * .97, .012)) for p in F] + [Vector((p.x * .985, -p.y * .97, .012)) for p in reversed(F)]; P.f(*[P.v(p, .5) for p in F], m=floor)
    # terraces step up toward the back, each with a pale retaining wall and a drift of one colour
    T = [(-.36, .14, .075, .20, .13, 'magenta'), (-.05, .19, .105, .22, .12, 'frangi'), (.27, .15, .070, .18, .11, 'croton'), (-.42, -.12, .030, .13, .10, 'croton'), (-.15, -.17, .026, .16, .085, 'magenta'), (.16, -.17, .026, .15, .085, 'frangi'), (.43, -.08, .030, .12, .10, 'magenta')]
    for x, y, h, rx, ry, c in T: turn(P, [(0, 0), (1, 0), (1, h), (.95, h + .004), (.92, h - .002), (0, h - .002)], wall, 40, .5); k = 40 * 6; P.V[-k:] = [(x + a * rx, y + b * ry, z) for a, b, z in P.V[-k:]]; beds(P, [(x, y, h - .002, rx * .90, ry * .90, 0, c)], int(x * 99))
    glowm = P.m(uplight())       # garden lights between the terraces, so the glass glows after dark
    for i in range(16): t = math.radians(-66 + 132 * (i % 8) / 7); e = arch(t, 0 if i < 8 else math.pi); P.ball(Vector((e.x * .90, e.y * .84, .020)), .0075, .5, glowm, 10, 6)
    b = P.m(ramped('royal', 'bark')); lf = P.m(ramped('rain'))
    for x, y, z, k in ((-.10, .20, .10, 1.15), (.30, .16, .068, .9), (-.40, .17, .072, .85), (.05, -.02, .012, .75)):     # bottle-shaped baobabs with a small flat crown
        q = Vector((x, y, z)); P.limb([q + UP * h * k for h in (-.005, .03, .07, .10, .12)], [.026 * k, .031 * k, .026 * k, .013 * k, .010 * k], b, 14, .6)
        for i in range(6):
            a = i * 1.05; e = q + UP * .155 * k + polar(a, 0) * .050 * k; P.limb([q + UP * .112 * k, e - UP * .012 * k, e], [.007 * k, .004 * k, .002 * k], b, 5, .6)
            for j in range(26): d = polar(j * 2.39996, .1 + .8 * (j % 5) / 5); P.tiny(e + d * r.uniform(.004, .022) * k, d + UP * .2, UP + d * .3, .021 * k, .012 * k, .45 + .3 * d.z + r.uniform(-.1, .1), lf, unit(d + UP), .5)
    o = link(bpy.data.objects.new('flowerdome-garden', P.done('flowerdome-garden'))); palms = [at(plants.fanpalm(1), (.50, .06, .02), (0, 0, 1), .34), at(plants.royalpalm(1), (.18, .06, .012), (0, 0, 2), .32), at(plants.travellers(0), (-.54, .02, .012), (0, 0, .5), .28), at(plants.royalpalm(0), (-.24, .02, .012), (0, 0, .5), .33)]; O += A + [o] + palms; return arch
def cloud_forest(O):
    A, arch = shell(1.06, .80, .90, -.13, .80, 1.05, 14, 10, 'cloudforest', .94, 1.0); P = Plant(62); r = P.r; floor = P.m(clay('stone')); w = P.m(steel()); wl = lambda x, kind='leaf': wash(ramped(x, kind, tag='hill'), '#BFFFD2', 1.15, .02, .95, .30, .45); lf = [P.m(wl(x)) for x in ('broad', 'rain', 'fresh', 'blue')]; fl = [P.m(wl(x, 'petal')) for x in ('magenta', 'frangi')]; cr = P.m(wl('croton')); rock = P.m(ramped('bark', 'bark'))
    F = [arch(math.radians(-87 + 174 * i / 60), 0) for i in range(61)]; F = [Vector((p.x * .985, p.y * .97, .012)) for p in F] + [Vector((p.x * .985, -p.y * .97, .012)) for p in reversed(F)]; P.f(*[P.v(p, .5) for p in F], m=floor); c = Vector((-.09, .05, 0))
    top = .65; R = lambda z, a: (.225 - .105 * (z / top) ** .8) * (1 + .13 * math.sin(a * 3 + z * 9) + .07 * math.sin(a * 5 - z * 14) + .05 * math.sin(z * 34)) * (1 if z < top * .93 else max(.05, 1 - ((z / top - .93) / .07) ** 2 * .6)); fall = lambda a: max(0, 1 - abs((a + math.pi / 2 + math.pi) % TAU - math.pi) / .46)
    prev = None; ns = 40          # the mountain
    for j in range(23):
        z = top * j / 22; row = [P.v(c + polar(i / ns * TAU, 0) * R(z, i / ns * TAU) * (1 - .20 * min(1, fall(i / ns * TAU - TAU * (i > ns * .5)) * 2)) + UP * z, .30 + r.uniform(-.1, .1)) for i in range(ns)]
        if prev: [P.f(prev[i], prev[(i + 1) % ns], row[(i + 1) % ns], row[i], m=rock) for i in range(ns)]
        prev = row
    P.f(*prev, m=rock)
    for i in range(1900):        # planted all over except where the water falls
        z = top * (.02 + .98 * (i + .5) / 1900); a = i * 2.39996; f = fall(a % TAU - TAU * ((a % TAU) > math.pi))
        if f > .25 and z < top * .96: continue
        o = polar(a, 0); hi = z / top; q = R(z, a) * (1 if hi < .93 else math.sqrt(r.random())); p = c + o * q * .97 + UP * z; g = noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 9))) + r.uniform(-.1, .1); m = lf[0] if g < -.2 else lf[1] if g < .02 else lf[2] if g < .2 else lf[3] if g < .36 else cr; l = r.uniform(.026, .042)
        if r.random() < .10: m = fl[r.random() < .4]; l *= .75
        for k in range(5): t = k / 5 * TAU + r.uniform(-.3, .3); d = o * .7 + (Vector((-math.sin(a), math.cos(a), 0)) * math.cos(t) + UP * math.sin(t)) * .8 + UP * (.05 + .5 * (hi > .93)); P.tiny(p, d, o + UP * .7, l, l * .42, .46 + .16 * math.sin(t) + r.uniform(-.15, .15), m, unit(o + UP * .4), .5, blunt=.12)
        if i % 7 == 3:            # ferns spilling off the ledges
            for j in range(6): d = o * .9 + Vector((-math.sin(a), math.cos(a), 0)) * (j - 2.5) * .36 + UP * r.uniform(.2, .8); k = r.uniform(.045, .070); P.blade([p + d * k * t - UP * k * .8 * t * t for t in (0, .4, .75, 1)], [.0032, .0062, .0044, 0], UP + o * .3, .60 + r.uniform(-.12, .1), lf[2], fold=.35, tip=.14)
    pool = P.m(mat('garden-pool', '#4E9C9B', rough=.05, coat=1, coat_rough=.02, spec=.7, ao=0)); falls = []
    def veil(a, w0, w1, y0, out, seed, foot=.030):      # a thin sheet of water: full at the lip, wider and torn at the foot, bowing away from the rock
        o, sd = polar(a, 0), Vector((-math.sin(a), math.cos(a), 0)); rr = R(y0, a) * .72; V = []; nt, nu = 30, 18
        for j in range(nt + 1):
            t = j / nt; z = y0 * (1 - t) + foot * t + .014 * math.sin(math.pi * min(1, t * 9)) * (t < .12); rr = max(rr, R(z, a) * (.80 + .02 * min(1, t * 8)) + .006 + out * math.sqrt(t)); h = w0 + (w1 - w0) * t ** 1.6; V.append([c + o * (rr - .010 * x * x) + sd * h * (x + .10 * noise.noise(Vector((seed * 3. + (x > 0) * 9, t * 5, 0))) * abs(x)) + UP * z for x in [-1 + 2 * i / nu for i in range(nu + 1)]])
        falls.append(loft(V, veil_mat(), closed=False, name='cloudforest-fall', sm=80, uv=True))
    for w0, w1, y0, out, sd_ in ((.058, .072, top * .975, .010, 1), (.044, .060, top * .970, .024, 2), (.030, .050, top * .965, .038, 3)): veil(-math.pi / 2, w0, w1, y0, out, sd_)
    veil(-math.pi / 2 - .52, .014, .024, top * .80, .020, 5)      # one narrow side fall, from its ledge all the way into the pool
    q = c + Vector((0, -.262, 0)); turn(P, [(0, .022), (.115, .022), (.118, .030), (.130, .030), (.132, .014)], pool, 40, .5, q); mt = P.m(mist())
    for x, y, h, s in ((0, .070, .020, .050), (-.045, .060, .014, .040), (.048, .062, .016, .042), (.015, .045, .008, .055), (-.02, .078, .045, .034), (-.098, .058, .012, .026)): P.ball(q + Vector((x, y, .022 + h)), s, .5, mt, 24, 14, .62)
    sweep(P, [q + polar(i / 40 * TAU, 0) * .128 for i in range(40)], [(-.008, .010), (.008, .010), (.008, .036), (-.008, .036)], w, .5, True)
    gl = P.m(uplight())
    # cloud walk: a white ribbon that leaves the mountain and swings round it, on thin arms
    for z, a0, a1, far in ((.37, -.55, 3.9, .085), (.19, 1.9, 5.6, .095)):
        n = 54; W = [c + polar(a0 + (a1 - a0) * i / n, 0) * (R(z, 0) * .95 + far * math.sin(math.pi * i / n) ** .6) + UP * (z + .015 * math.sin(i / n * 5)) for i in range(n + 1)]; sweep(P, W, [(-.015, 0), (.015, 0), (.017, .004), (.015, .008), (-.015, .008), (-.017, .004)], w)
        for s in (-1, 1):
            side = [W[i] + unit((W[min(n, i + 1)] - W[max(0, i - 1)]).cross(UP)) * .0145 * s for i in range(n + 1)]; P.limb([p + UP * .030 for p in side], [.0016] * (n + 1), w, 5, .5); [P.limb([p + UP * .006, p + UP * .030], [.0010] * 2, w, 4, .5, cap=False) for p in side[::3]]
        [P.ball(p - UP * .004, .0046, .5, gl, 8, 5) for p in W[3:-2:5]]; [P.limb([c + unit(Vector((p.x - c.x, p.y - c.y, 0))) * R(z, 0) * .8 + UP * (z - .05), p], [.0036, .0026], w, 5, .5, cap=False) for p in W[4:-3:6]]
    [P.ball(c + polar(-math.pi / 2 + (i - 5.5) * .47, 0) * .262 + UP * .022, .0075, .5, gl, 10, 6) for i in range(12)]; hl = P.m(mat('garden-hill-light', '#E6FFF0', rough=.4, ao=0, glow='#CFFFE2', glow_k=.1, night_glow=150)); [P.ball(c + polar(a, 0) * q_ + UP * z, .0095, .5, hl, 10, 6) for a, q_, z in ((-2.35, .285, .026), (-.80, .285, .026), (.9, .30, .026), (2.5, .29, .026))]
    for i in range(150):         # fern floor
        x, y = r.uniform(-.45, .42), r.uniform(-.34, .34); p = Vector((x, y, .012))
        if inside(arch, x, y, .05) and (p - c).length > .23 and (p - q).length > .15: plants.fern(P, p, UP, r.uniform(.045, .075), r.choice(lf), 7)
    o = link(bpy.data.objects.new('cloudforest-mountain', P.done('cloudforest-mountain'))); palms = [at(plants.fanpalm(0), (.27, -.10, .01), (0, 0, 1), .36), at(plants.royalpalm(0), (.22, .16, .01), (0, 0, 1), .36), at(plants.fanpalm(1), (-.30, -.17, .01), (0, 0, 2), .34)]; O += A + falls + [o] + palms; return arch

# ---------- skyway: a golden ribbon hung from the tallest tree
def skyway(path, tree, H, R, others=()):
    """tree = foot of the tallest supertree; others = [(foot, H, R)] whose crowns the cables have to stay clear of"""
    P = Plant(77); gold = P.m(paint('mustard', rough=.34, coat=.4)); dk = P.m(clay('concrete')); st = P.m(steel()); lt = P.m(bulb(9)); W = .031; sweep(P, path, [(-W, 0), (W, 0), (W, .007), (-W, .007)], dk); n = len(path); fr = [(p, unit((path[min(n - 1, i + 1)] - path[max(0, i - 1)]).cross(UP))) for i, p in enumerate(path)]
    for s in (-1, 1):
        e = [p + a * s * (W + .003) for p, a in fr]; sweep(P, e, [(-.005, -.009), (.005, -.009), (.006, .004), (.004, .013), (-.004, .013), (-.006, .004)], gold); sweep(P, [p - UP * .010 for p in e], [(-.0022, -.003), (.0022, -.003), (.0022, .001), (-.0022, .001)], lt)
        P.limb([p + UP * .046 for p in e], [.0026] * n, gold, 6, .5); P.limb([p + UP * .029 for p in e], [.0011] * n, st, 4, .5); [P.limb([p + UP * .01, p + UP * .046], [.0015] * 2, st, 5, .5, cap=False) for p in e[::2]]
    P.limb([p - UP * .026 for p, a in fr], [.0052] * n, gold, 8, .5)          # keel tube and its arms
    for i, (p, a) in enumerate(fr):
        if i % 3 == 0: [P.limb([p - UP * .026, p + a * s * W], [.0024, .0018], gold, 5, .5, cap=False) for s in (-1, 1)]
    # cables: from the edge of the deck up to a steel hoop that sits on the rods of the tall crown. One that would touch another tree is left out
    S = trumpet(H, R)[4]; q, z = S(.50); hoop = tree + UP * z; rod = P.m(rods()); P.limb([hoop + polar(i / 72 * TAU, 0) * (q + .003) for i in range(73)], [.0048] * 73, rod, 7, .10, cap=False); shapes = [(f, h, trumpet(h, r)) for f, h, r in others]; ang = lambda p: math.atan2(p.y - tree.y, p.x - tree.x); mid = ang(path[n // 2]); used = 0
    def free(a, b):
        for k in range(41):
            p = a.lerp(b, k / 40)
            for f, h, (_, _, z0, rad, F, sat) in shapes:
                z = p.z - f.z; d = math.hypot(p.x - f.x, p.y - f.y)
                if z < h + .05 and d < (rad(z) + .040 if z < z0 else F(min(1, sat(z) + .06))[0] + .035): return False
        return True
    for i, (p, a) in enumerate(fr):
        if i % 6 != 2: continue
        for s in (-1, 1):
            foot = p + a * s * (W + .003) + UP * .012; g = mid + (ang(p) - mid) * .92 + s * .035; top = hoop + polar(g, 0) * (q + .0085)
            if not free(foot, top): continue
            P.limb([foot, top], [.0021, .0021], st, 6, .5, cap=False); P.ball(top, .0074, .5, st, 10, 7); P.ball(foot, .0052, .5, gold, 8, 6); used += 1
    print('skyway cables', used, flush=True)
    return link(bpy.data.objects.new('skyway', P.done('skyway')))
def collar(c, r0, z):
    """ring landing where the skyway wraps a trunk"""
    P = Plant(78); gold = P.m(paint('mustard', rough=.34, coat=.4)); dk = P.m(clay('concrete')); st = P.m(steel()); ring = lambda q, h: [c + polar(i / 56 * TAU, 0) * q + UP * (z + h) for i in range(56)]; W = .029; q = r0 + W; sweep(P, ring(q, 0), [(-W, 0), (W, 0), (W, .007), (-W, .007)], dk, .5, True); sweep(P, ring(q + W, 0), [(-.005, -.009), (.005, -.009), (.006, .004), (.004, .013), (-.004, .013), (-.006, .004)], gold, .5, True); a = ring(q + W, .046); P.limb(a + a[:1], [.0026] * 57, gold, 6, .5); [P.limb([p - UP * .036, p], [.0015] * 2, st, 5, .5, cap=False) for p in a[::2]]
    for i in range(10): d = polar(i / 10 * TAU, 0); P.limb([c + d * (r0 - .005) + UP * (z - .055), c + d * (q + W * .8) + UP * (z - .002)], [.004, .003], gold, 6, .5, cap=False)
    return link(bpy.data.objects.new('skyway-landing', P.done('skyway-landing')))

def porch(p, n, w=.125, name='porch'):
    """glazed entrance of a glasshouse: two steps, a white frame under a shallow vault, double doors. p = point on the foot of the shell, n = the way out"""
    P = Plant(8); st = P.m(ribs()); gl = P.m(dome_glass()); dr = P.m(glass('window', var=0)); sn = P.m(clay('ivory')); gd = P.m(metal('gold')); lt = P.m(uplight()); n = unit(Vector((n[0], n[1], 0))); x = unit(UP.cross(n)); o = lambda a, b, z: Vector((p[0], p[1], p[2])) + x * a + n * b + UP * z; h = w / 2; D = .088; f = .034; H = .118
    def slab(a0, a1, b0, b1, z0, z1, m, c=.0022): P.bar(o(a0, (b0 + b1) / 2, (z0 + z1) / 2), o(a1, (b0 + b1) / 2, (z0 + z1) / 2), abs(b1 - b0) / 2, m, d=n, u=(z1 - z0) / 2)
    slab(-h - .012, h + .012, -.05, D + .012, 0, f, sn); slab(-h - .004, h + .004, D + .010, D + .030, 0, f * .66, sn); slab(-h + .002, h - .002, D + .028, D + .048, 0, f * .33, sn)
    arc = lambda t, k=1.: (h * math.cos(t) * k, H + .030 * math.sin(t) * k); post = lambda a, b, t=.0048, z1=H: P.bar(o(a, b, f), o(a, b, z1), t, st, d=n)
    for s in (-1, 1): post(s * h, D); post(s * h, .012); P.bar(o(s * h, .0, H), o(s * h, D, H), .0045, st); P.bar(o(s * h, .0, f + .030), o(s * h, D, f + .030), .0026, st); post(s * h, D * .5, .0026); P.f(*[P.v(o(s * h, b, z), .5) for b, z in ((0, f), (D, f), (D, H), (0, H))], m=gl)
    T = [math.pi * i / 20 for i in range(21)]
    for b in (D, .012): P.limb([o(arc(t)[0], b, arc(t)[1]) for t in T], [.0050] * 21, st, 7, .5)          # arched front and the vault behind it
    P.bar(o(-h, D, H), o(h, D, H), .0042, st); P.f(*[P.v(o(arc(t)[0], D, arc(t)[1]), .5) for t in T], m=gl)
    for t in (.25, .5, .75): a, z = arc(math.pi * t); P.limb([o(a, .0, z), o(a, D, z)], [.0026] * 2, st, 5, .5, cap=False); P.limb([o(0, D, H), o(a, D, z)], [.0018] * 2, st, 5, .5, cap=False)
    prev = None
    for t in T:
        a, z = arc(t); row = [P.v(o(a, b, z), .5) for b in (0, D)]
        if prev: P.f(prev[0], prev[1], row[1], row[0], m=gl)
        prev = row
    for s in (-1, 1):        # two door leaves, each with its own white frame, a middle rail and a brass handle
        a0, a1 = s * .0030, s * (h - .0085); P.f(*[P.v(o(a, D - .002, z), .5, n) for a, z in ((a0, f), (a1, f), (a1, H - .004), (a0, H - .004))], m=dr)
        for a in (a0 + s * .0022, a1): P.bar(o(a, D, f), o(a, D, H - .004), .0026, st, d=n)
        for z in (f + .0035, f + .036, H - .007): P.bar(o(a0, D, z), o(a1, D, z), .0024, st)
        P.limb([o(s * .0085, D + .0065, f + .034), o(s * .0085, D + .0065, f + .058)], [.0014] * 2, gd, 6, .6)
        P.ball(o(s * (h + .003), D + .010, H - .010), .0052, .5, lt, 10, 6)
    P.ball(o(0, D * .5, H + .012), .0065, .5, lt, 10, 6); return link(bpy.data.objects.new(name, P.done(name)))
def threshold(arch, th, side, c, ang, z):
    """a point on the foot of a shell and the way out from there, in the coordinates of the site"""
    u = 0 if side > 0 else math.pi; q = lambda t: arch(math.radians(t), u); p, d = q(th), q(th + 2) - q(th - 2); n = Vector((d.y, -d.x, 0)); n = n if n.dot(Vector((p.x, p.y, 0))) > 0 else -n; m = Matrix.Rotation(math.radians(ang), 3, 'Z'); return m @ Vector((p.x, p.y, 0)) + Vector((*c, z)), unit(m @ n)

# ---------- the whole site
def lantern():
    P = Plant(6); ir = P.m(paint('ink', rough=.45)); lp = P.m(bulb(42)); turn(P, [(0, 0), (.009, 0), (.009, .006), (.005, .012), (.0028, .020), (.0024, .120), (.006, .124), (.009, .130), (0, .130)], ir, 14); turn(P, [(.007, .130), (.0105, .152), (0, .152)], lp, 14); turn(P, [(.0125, .152), (.0125, .155), (.004, .164), (0, .170)], ir, 14); return link(bpy.data.objects.new('lantern', P.done('lantern')))
TREES = [((-.70, .16), 1.80, .47, 0, True), ((-1.22, -.30), 1.42, .37, 1, False), ((-.10, -.34), 1.30, .34, 2, False), ((-1.32, .62), 1.12, .30, 3, False), ((-.16, .74), .92, .26, 4, False)]
def smoothloop(P, n=160):
    """closed soft outline through 2D points, counter-clockwise"""
    m = len(P); out = []
    for i in range(n):
        x = i / n * m; k = int(x); t = x - k; a, b, c, d = [Vector((*P[(k + j) % m], 0)) for j in (-1, 0, 1, 2)]; q = ((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * .5; out.append((q.x, q.y))
    return out
LAKE = [(-.66, -.86), (-.42, -.80), (-.10, -.76), (.10, -.64), (.23, -.72), (.22, -.90), (-.02, -.985), (-.38, -.985), (-.60, -.96)]
WALKS = [([(-1.82, -.57), (-1.30, -.70), (-.98, -.72), (-.62, -.66), (-.24, -.60), (.06, -.46), (.19, -.10), (.17, .30), (.10, .62), (.32, 1.15)], .050), ([(-1.82, .13), (-1.30, .16), (-1.02, .42), (-.70, .60), (-.36, .50), (-.02, .16), (.18, .06)], .036), ([(-.66, -.64), (-.66, -.46), (-.68, -.12)], .040), ([(.18, .10), (.33, .07), (.47, .02)], .036), ([(.47, .02), (.445, -.05), (.432, -.13)], .034), ([(.47, .02), (.52, .11), (.566, .185)], .034)]
def paving(c='#D2C4AC'):
    """path surface: warm grey stone with a fine grain and very faint irregular joints"""
    m = mat('clay-path', c, rough=.80, sss=.05, spec=.3, bump=.12, bump_scale=140, ao=.5)
    if m.get('joints'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; src = [q for q in n if q.type == 'RGB'][0].outputs[0]; to = [q.to_socket for q in src.links]; tc = n.new('ShaderNodeTexCoord'); v = n.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 21; l.new(tc.outputs['Object'], v.inputs['Vector']); r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; [setattr(r.inputs[i + 1], 'default_value', x) for i, x in enumerate((.010, .050, .87, 1.))]; l.new(v.outputs[0], r.inputs[0])
    g = n.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 190; l.new(tc.outputs['Object'], g.inputs['Vector']); g2 = n.new('ShaderNodeMapRange'); [setattr(g2.inputs[i + 1], 'default_value', x) for i, x in enumerate((.3, .7, .93, 1.05))]; l.new(g.outputs[0], g2.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l.new(r.outputs[0], q.inputs[0]); l.new(g2.outputs[0], q.inputs[1]); h = n.new('ShaderNodeHueSaturation'); l.new(src, h.inputs['Color']); l.new(q.outputs[0], h.inputs['Value'])
    for s in to: l.new(h.outputs[0], s)
    m['joints'] = 1; return m
def edged(P, path, w, poly, others=(), top=.007):
    """a garden path: paved, with a narrow raised stone on both sides. others = [(centre line, half width)] of the paths and terraces it runs into: the edging stops there and leaves the junction open"""
    pv, ks = P.m(paving()), P.m(clay('stone')); strip(P, path, [(-w, -.02), (w, -.02), (w, top), (-w, top)], pv, poly); e = .0045; n = len(path)
    for s in (-1, 1):
        run = []; sec = sorted([(s * w - e, -.02), (s * w + e, -.02)]) + [(s * w + e, top + .0025), (s * w + e * .5, top + .0045), (s * w - e * .5, top + .0045), (s * w - e, top + .0025)]
        for i, p in enumerate(path + [None]):
            q = p and p + unit((path[min(n - 1, i + 1)] - path[max(0, i - 1)]).cross(UP)) * s * w
            if p and not any(math.hypot(q.x - a.x, q.y - a.y) < h + .003 for L, h in others for a in L): run.append(p); continue
            if len(run) > 3: strip(P, run, sec, ks, poly)
            run = []
LAWN = '#7D9A5A'
def lawn():
    """mown grass as model makers flock it: a fine nap of light and dark green under the real blades, and slow changes across the field"""
    m = mat('lawn', LAWN, rough=.92, spec=.12, sheen=.25, bump=.55, bump_scale=150, ao=.6, ao_dist=.12)
    if m.get('flock'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; src = [q for q in n if q.type == 'RGB'][0].outputs[0]; to = [q.to_socket for q in src.links]; tc = n.new('ShaderNodeTexCoord'); N = []
    for scale, detail in ((120, 2), (4.5, 1)): t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; l.new(tc.outputs['Object'], t.inputs['Vector']); N.append(t.outputs[0])
    x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY_ADD'; x.inputs[1].default_value = .72; l.new(N[0], x.inputs[0]); y = n.new('ShaderNodeMath'); y.operation = 'MULTIPLY'; y.inputs[1].default_value = .28; l.new(N[1], y.inputs[0]); l.new(y.outputs[0], x.inputs[2]); r = n.new('ShaderNodeValToRGB'); l.new(x.outputs[0], r.inputs[0])
    for e, p, c in zip(r.color_ramp.elements, (.36, .64), ('#5F8145', '#9BB46F')): e.position = p; e.color = rgba(c)
    for q in to: l.new(r.outputs[0], q)
    m['flock'] = 1; return m
def scatter_turf(P, box, keep, height, n, seed=5):
    """thousands of one-face grass blades, so a lawn has a nap instead of looking like painted board"""
    r = random.Random(seed); m = P.m(ramped('turf', ao=.25, ao_dist=.02, var=.10))
    for i in range(n):
        x, y = r.uniform(box[0], box[2]), r.uniform(box[1], box[3])
        if keep(x, y): P.tiny(Vector((x, y, height(x, y) - .001)), polar(r.uniform(0, TAU), 1.0), polar(r.uniform(0, TAU), .3), r.uniform(.010, .018), .0036, .66 + .34 * noise.noise(Vector((x * 3, y * 3, 0))) + r.uniform(-.14, .14), m, UP, .95, blunt=.10)
def within(x, y, poly):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        (a, b), (d, e) = poly[i], poly[j]
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a: c = not c
        j = i
    return c
def build():
    O = []; G = .055; r = random.Random(12); edge = smoothloop([(-1.66, -.55), (-1.45, -.92), (-.95, -1.03), (-.35, -1.05), (.25, -1.06), (.95, -1.06), (1.50, -.92), (1.68, -.45), (1.66, .20), (1.62, .75), (1.30, 1.03), (.65, 1.08), (-.10, 1.05), (-.85, 1.06), (-1.45, .98), (-1.68, .50), (-1.70, -.05)]); inn = [(x * .985, y * .982) for x, y in edge]; lake = smoothloop(LAKE, 110); pave = paving()
    O.append(prism(edge, .042, clay('stone'), r=.012, name='site')); O.append(prism(inn, G, lawn(), r=.008, name='lawn')); T = [Vector((*t[0], 0)) for t in TREES]; D = [((.93, -.47), 5, .77, .475), ((.98, .50), -8, .59, .455)]; lines = [spline([(x, y, 0) for x, y in q], 150 if i == 0 else 90) for i, (q, w) in enumerate(WALKS)]
    for i, (C, (q, w)) in enumerate(zip(lines, WALKS)):
        P = Plant(1); z = UP * (G - .0012 * (i > 0) - .0008 * (i > 1) - .0005 * (i > 3)); edged(P, [p + z for p in C], w, [(x * .998, y * .998) for x, y in inn], [(L, h) for L, (_, h) in zip(lines, WALKS) if L is not C] + [([Vector((.47, .02, 0))], .074), ([T[0]], .300)]); O.append(link(bpy.data.objects.new('path', P.done('path'))))
    O.append(lathe([(0, G - .01), (.074, G - .01), (.074, G + .0045), (.070, G + .0075), (0, G + .0075)], pave, 64, (.47, .02, 0), name='forecourt')); O.append(lathe([(0, G - .01), (.300, G - .01), (.300, G + .003), (.294, G + .0065), (0, G + .0065)], pave, 96, T[0], name='plaza')); O.append(lathe([(.225, G + .004), (.262, G + .004), (.262, G + .0082), (.225, G + .0082)], clay('terracotta'), 96, T[0], name='plaza-band'))
    P = Plant(2); sweep(P, [Vector((x, y, G)) for x, y in lake], [(-.012, -.01), (.014, -.01), (.014, .007), (.010, .011), (-.008, .011), (-.012, .007)], P.m(clay('stone')), .5, True); O.append(link(bpy.data.objects.new('kerb', P.done('kerb')))); O.append(prism(lake, .003, mat('garden-lake', '#3F8E8A', rough=.045, coat=1, coat_rough=.02, spec=.7, ao=0, bump=.05, bump_scale=14), (0, 0, G), r=0, name='water'))
    for (x, y), H, R, sd, d in TREES:
        q = .040 + .021 * H; O.append(at(supertree(H, R, sd, d), (x, y, G))); O.append(lathe([(q, G - .01), (q * 1.42 + .062, G - .01), (q * 1.42 + .062, G + .020), (q * 1.42 + .056, G + .026), (q * 1.42 + .046, G + .026), (q * 1.42 + .044, G + .020), (q, G + .020)], clay('ivory'), 72, (x, y, 0), name='planter')); n = 9 + int(3 * H); ring = []
        for i in range(n): a = i / n * TAU + sd; e = q * 1.42 + .026; ring.append(at(plants.grass(0) if (i + sd) % 4 == 3 else plants.shrub(1 if (i + sd) % 8 == 1 else 2), (x + e * math.cos(a), y + e * math.sin(a), G + .016), (0, 0, i * 1.7), r.uniform(.30, .38)))
        O.append(bake(ring, 'planter-shrubs'))
    # skyway: from the left tree, out in front of the tallest, to the right tree
    a, b, t = T[1], T[2], T[0]; z = .80; ra, rb = [(.040 + .021 * TREES[i][1]) * 1.05 + .022 for i in (1, 2)]; O += [collar(a, ra, z), collar(b, rb, z)]; pts = [a + polar(-.75, 0) * (ra + .055), (-.98, -.56, 0), (-.68, -.68, 0), (-.38, -.60, 0), b + polar(-2.55, 0) * (rb + .055)]; O.append(skyway([p + UP * z for p in spline(pts, 64)], t + UP * G, TREES[0][1], TREES[0][2], [(p + UP * G, q[1], q[2]) for p, q in list(zip(T, TREES))[1:]]))
    fd, cf = [], []; A1 = flower_dome(fd); A2 = cloud_forest(cf); O += [porch(*threshold(a, th, sd, c, an, G), w, n) for a, th, sd, (c, an, _, _), w, n in ((A1, -50, 1, D[0], .125, 'flowerdome-porch'), (A2, -46, -1, D[1], .125, 'cloudforest-porch'))]; [group(q, n, (*c, G), (0, 0, math.radians(a))) for q, n, (c, a, _, _) in zip((fd, cf), ('FlowerDome', 'CloudForest'), D)]; O += fd + cf
    # planting: palms and flowering shrubs in drifts, everything kept off paths, water and glass
    def free(x, y, pad):
        if not within(x / (1 - pad * .7), y / (1 - pad * .7), inn) or within(x, y, lake): return False
        if min(math.hypot(x - p[0], y - p[1]) for p in lake[::4]) < pad * .8: return False
        if any(min(math.hypot(x - p.x, y - p.y) for p in C[::2]) < w + pad * .7 for C, (q, w) in zip(lines, WALKS)): return False
        if any(math.hypot(x - p.x, y - p.y) < (.30 if i == 0 else .19) + pad * .7 for i, p in enumerate(T)): return False
        for (cx, cy), an, l, w in D:
            u, v = x - cx, y - cy; c, sn = math.cos(math.radians(an)), math.sin(math.radians(an)); u, v = (u * c + v * sn) / (l + pad), (-u * sn + v * c) / (w + pad)
            if u * u + v * v < 1: return False
        return True
    for f, x, y, k, a in ((plants.royalpalm(0), -1.52, .30, .62, 0), (plants.royalpalm(1), -1.50, -.12, .58, 1), (plants.coconut(0), -1.42, -.86, .56, 2), (plants.coconut(2), -.86, -.92, .54, 3.6), (plants.travellers(0), -.88, .90, .62, 0), (plants.raintree(1), -.60, .93, .34, 1), (plants.fanpalm(0), -1.02, .86, .5, 0), (plants.royalpalm(0), .30, .74, .60, 2), (plants.royalpalm(1), .42, .90, .56, 0), (plants.fanpalm(1), .265, -.235, .24, 1), (plants.fanpalm(0), -.36, .98, .46, 1), (plants.travellers(0), -1.58, .72, .46, .7), (plants.fanpalm(1), -1.18, .10, .42, 3), (plants.fanpalm(0), .02, .30, .40, 2), (plants.frangipani(0), -.40, .22, .50, 0), (plants.frangipani(0), -1.10, -.92, .46, 2), (plants.fanpalm(1), -1.56, -.40, .46, 2), (plants.royalpalm(0), 1.58, .10, .5, 1), (plants.fanpalm(0), 1.48, .06, .42, 1), (plants.travellers(0), 1.52, .92, .5, -.6)): O.append(at(f, (x, y, G - .002), (0, 0, a), k))
    put = []; kinds = [lambda: plants.shrub(0), lambda: plants.shrub(1), lambda: plants.shrub(2), lambda: plants.bougainvillea(0), lambda: plants.bougainvillea(2), lambda: plants.grass(1)]
    for i in range(2600):
        x, y = r.uniform(-1.62, 1.62), r.uniform(-1.0, 1.0); g = noise.noise(Vector((x * 1.9, y * 1.9, 3)))
        if g < -.22 or not free(x, y, .045) or any(math.hypot(x - p[0], y - p[1]) < .092 for p in put) or len(put) > 53: continue
        put.append((x, y)); O.append(at(kinds[int((g + r.random() * .5) * 9) % 6](), (x, y, G - .002), (0, 0, r.uniform(0, TAU)), r.uniform(.46, .66)))
    l = lantern(); O.append(at(l, (-1.28, -.62, G))); O += copies(l, [((x, y, G), 0, 1.) for x, y in ((-.44, -.72), (-.04, -.44), (.27, .20), (.02, .84), (-1.02, .32), (-.38, .58), (-1.56, .22), (.34, .14))])
    P = Plant(41); scatter_turf(P, (-1.66, -1.04, 1.66, 1.05), lambda x, y: free(x, y, .004), lambda x, y: G, 19500); O.append(link(bpy.data.objects.new('turf', P.done('turf')))); return O
REVIEW = dict(views=((-14, 16), (35, 24), (160, 20), (0, 62)), close=[(-10, 8, .34, (.25, .3, .62)), (6, 16, .34, (.80, .3, .16)), (-20, 10, .30, (.30, .35, .30)), (-40, 34, .17, (.635, .50, .08)), (0, 14, .22, (.78, .70, .22))])
