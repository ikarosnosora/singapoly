"""Sentosa's southern shore: Palawan's islet and rope bridge, Siloso's pool bar, the luge. Seen from the cable car (an own photograph) and the pool (an own photograph).
What makes it Sentosa:
 1. pale sand in one long bay, an islet just offshore with boulders at both ends (0357)
 2. the Palawan bridge: sagging plank deck, rope nets, white chains that split into A shapes, cables hung from pairs of gnarled dead-tree pylons (refs/claude/sentosa/a01, a03, a07)
 3. two lookout towers on the islet, stacked hip roofs in brown thatch, balustraded decks, a footbridge between them (a07)
 4. the pool bar: one big thatch gable that sweeps out like a skirt, white bargeboards and louvres, louvred dormer, tan awning, green mosaic counter with stools, crazy paving, blue pool with a dark curved rim (04.jpg)
 5. tan parasols at the bar, pink and white striped ones on the beach, white tensile sail (0357)
 6. the luge: grey concrete S bends with white kerbs, yellow lines, a yellow and black banked wall, black carts with steel handlebars (refs/claude/sentosa/o01, o02)
z = 0 is the sea surface. The land dives under it, so any water plane at z = 0 gives a natural shoreline. PALMS lists good palm positions for the planting."""
from south_parts import *
import numpy as np

# ---------- the land
def closed(P, n=14): return [(p.x, p.y) for p in spline([(x, y, 0) for x, y in P], n, True)]
MAIN = closed([(-1.70, .30), (-1.45, .20), (-1.10, .17), (-.75, .16), (-.45, .15), (-.12, .06), (.18, -.13), (.45, -.38), (.80, -.52), (1.15, -.54), (1.48, -.45), (1.70, -.16), (1.76, .25), (1.70, .66), (1.42, .89), (.95, .95), (.40, .93), (-.10, .95), (-.60, .93), (-1.10, .95), (-1.48, .88), (-1.72, .62)])
ISLE = closed([(-1.70, -.62), (-1.50, -.79), (-1.10, -.86), (-.72, -.84), (-.40, -.74), (-.26, -.60), (-.42, -.50), (-.72, -.46), (-1.05, -.47), (-1.44, -.49)])
TER = closed([(.44, .04), (.44, .30), (.56, .56), (.80, .74), (1.12, .78), (1.44, .66), (1.58, .36), (1.59, .02), (1.47, -.25), (1.18, -.375), (.86, -.375), (.58, -.28), (.45, -.13)])
POOL = closed([(.53, .00), (.62, .115), (.80, .085), (1.00, .055), (1.20, .075), (1.37, .135), (1.48, .04), (1.41, -.115), (1.18, -.195), (.92, -.200), (.70, -.165), (.55, -.10)])
def sdist(P, X, Y):
    """signed distance to a closed outline, + inside"""
    d = np.full(X.shape, 1e9); ins = np.zeros(X.shape, bool); n = len(P)
    for i in range(n):
        (ax, ay), (bx, by) = P[i], P[(i + 1) % n]; ex, ey = bx - ax, by - ay; t = np.clip(((X - ax) * ex + (Y - ay) * ey) / (ex * ex + ey * ey + 1e-12), 0, 1); d = np.minimum(d, np.hypot(X - ax - t * ex, Y - ay - t * ey)); c = (ay > Y) != (by > Y)
        with np.errstate(divide='ignore', invalid='ignore'): ins ^= c & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-15) + ax)
    return np.where(ins, d, -d)
def inside(P, x, y): return float(sdist(P, np.array([x]), np.array([y]))[0])
def _noise(X, Y, f, s=0): return np.array([noise.noise(Vector((x * f + s, y * f - s, s * .37))) for x, y in zip(X.ravel(), Y.ravel())]).reshape(X.shape)
LUGE = [V3(p) for p in resample(spline([(-1.22, .815, .238), (-1.42, .775, .226), (-1.545, .63, .204), (-1.47, .475, .182), (-1.28, .455, .164), (-1.13, .56, .147), (-1.00, .69, .130), (-.82, .715, .112), (-.695, .61, .096), (-.72, .47, .083), (-.86, .375, .074), (-.98, .315, .070)], 14), .012)]
TW = .056                 # half width of the luge track
def _bank():
    F = frames(LUGE); n = len(LUGE); K = [math.atan2(F[max(0, i - 6)][1].cross(F[min(n - 1, i + 6)][1]).z, F[max(0, i - 6)][1].dot(F[min(n - 1, i + 6)][1])) for i in range(n)]; return F, [sum(K[max(0, i - 8):i + 9]) / len(K[max(0, i - 8):i + 9]) for i in range(n)]
LF, LK = _bank()
def lane(i, x, z=0.):
    """a point on the banked track: station i, x to the right, z above the surface"""
    p, s, u = LF[i]; return p + s * x + Vector((0, 0, z + x * LK[i] * .34))
HD = (LUGE[1] - LUGE[0]).normalized(); HUT = LUGE[0] - HD * .085; HUTA = math.atan2(LF[0][1].y, LF[0][1].x)      # start hut: centre of its floor, heading
def _shape(d): return np.where(d > 0, .060 * (1 - np.exp(-(np.maximum(d, 0) / .155) ** 1.65)), -.062 * (1 - np.exp(-(np.maximum(-d, 0) / .115) ** 1.65))) + .085 * np.clip(d, -.12, .05)      # one smooth curve through z = 0, so the waterline is a clean line
class Land:
    def __init__(s, dx=.0125):
        s.dx = dx; s.x = np.arange(-1.94, 1.96, dx); s.y = np.arange(-1.10, 1.20, dx); X, Y = np.meshgrid(s.x, s.y); wob = .022 * _noise(X, Y, 3.1, 2.) + .010 * _noise(X, Y, 8., 5.); dm = sdist(MAIN, X, Y) + wob; di = sdist(ISLE, X, Y) + wob; d = np.maximum(dm, di); s.d = d
        Z = _shape(d); inner = np.clip(d / .14, 0, 1); Z = Z + inner * (.0085 * _noise(X, Y, 4.2, 9.) + .0040 * _noise(X, Y, 11., 3.)); hill = .175 * np.exp(-(((X + 1.33) / .40) ** 2 + ((Y - .72) / .24) ** 2) ** 1.25) + .050 * np.exp(-(((X + .72) / .42) ** 2 + ((Y - .78) / .17) ** 2) ** 1.2) + .035 * np.exp(-(((X + 1.02) / .42) ** 2 + ((Y + .70) / .11) ** 2) ** 1.4); Z = Z + hill * np.clip(d / .12, 0, 1); S3 = lambda q: (lambda w: w * w * (3 - 2 * w))(np.clip(q, 0, 1))
        u, v = (X - HUT.x) * math.cos(HUTA) + (Y - HUT.y) * math.sin(HUTA), -(X - HUT.x) * math.sin(HUTA) + (Y - HUT.y) * math.cos(HUTA); w = (1 - S3((np.maximum(abs(u), abs(v)) - .115) / .13)) * S3((d - .02) / .10); Z = np.maximum(Z, Z * (1 - w) + (HUT.z - .020) * w)      # earth heaped up under the start hut
        best = np.full(X.shape, 1e9); under = np.zeros(X.shape)      # under the luge the ground copies the lean of the track and stays .015 below it, kerbs included
        for i, (p, sd_, _u) in enumerate(LF): q = np.hypot(X - p.x, Y - p.y); k = q < best; best = np.where(k, q, best); x = np.clip((X - p.x) * sd_.x + (Y - p.y) * sd_.y, -.070, .070); ahead = (X - p.x) * -sd_.y + (Y - p.y) * sd_.x if i == len(LF) - 1 else np.zeros(X.shape); under = np.where(k, p.z + x * LK[i] * .34 - (.015 - .012 * S3((ahead - .010) / .035)), under)      # the run-out ends flush with the sand
        w = S3((best - .090) / .11); Z = np.where(best < .3, under * (1 - w) + Z * w, Z); s.track = best; soft = (best > .089) & (best < .36) & (d > .03)
        for _ in range(70): N4 = Z.copy(); N4[1:-1, 1:-1] = (Z[:-2, 1:-1] + Z[2:, 1:-1] + Z[1:-1, :-2] + Z[1:-1, 2:]) / 4; Z = np.where(soft, N4, Z)      # banks between two loops relax into one smooth slope
        t = sdist(TER, X, Y); w = np.clip((t + .10) / .12, 0, 1); w = w * w * (3 - 2 * w); Z = Z * (1 - w) + .058 * w; s.Z = Z
        g = np.maximum(np.clip((hill - .010) / .075, 0, 1), np.clip((Y - .69 + .12 * _noise(X, Y, 2.6, 7.)) / .16, 0, 1) * (dm > .05)); g = np.maximum(g, np.clip((.115 - np.abs(Y + .70 + .05 * np.sin(X * 5))) / .09, 0, 1) * (di > .07) * np.clip((-X - .46) / .12, 0, 1)); g = np.where(t > -.02, 0, g); s.G = np.clip(g + .45 * _noise(X, Y, 14., 1.) * (g > .02) * (g < .98), 0, 1) * np.clip((d - .03) / .07, 0, 1); s.d = d
    def z(s, x, y):
        i = (x - s.x[0]) / s.dx; j = (y - s.y[0]) / s.dx; a, b = int(i), int(j); u, v = i - a, j - b; Z = s.Z; return float((Z[b, a] * (1 - u) + Z[b, a + 1] * u) * (1 - v) + (Z[b + 1, a] * (1 - u) + Z[b + 1, a + 1] * u) * v)
    def build(s):
        ny, nx = s.Z.shape; keep = s.Z > -.0585; V = np.dstack([*np.meshgrid(s.x, s.y), s.Z]).reshape(-1, 3); a = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1]; k = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]; f = a[k]; F = np.stack([f, f + 1, f + nx + 1, f + nx], 1); used = np.unique(F); mp = np.full(len(V), -1); mp[used] = np.arange(len(used))
        me = bpy.data.meshes.new('sentosa-land'); me.from_pydata([tuple(map(float, v)) for v in V[used]], [], [tuple(map(int, q)) for q in mp[F]]); me.update(); at_ = me.attributes.new('grass', 'FLOAT', 'POINT'); at_.data.foreach_set('value', s.G.ravel()[used].astype(np.float32)); me.materials.append(ground())
        for p in me.polygons: p.use_smooth = True
        return link(bpy.data.objects.new('sentosa-land', me))
def ground():
    """sand that is pale and dry inland, darker and glossier where the sea has just been, with grass blending in by the 'grass' attribute"""
    m = clay('#EBD5AC', rough=.88, bump=.22, bump_scale=95, ao=.35, ao_dist=.10, var=0); m = m.copy(); m.name = 'sand-and-grass'; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
    def N(t, **k):
        q = n.new(t); [setattr(q, a, v) for a, v in k.items()]; return q
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sp.inputs[0]); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 4; l.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = N('ShaderNodeMath', operation='MULTIPLY_ADD'); ad.inputs[1].default_value = .010; l.new(nz.outputs[0], ad.inputs[0]); l.new(sp.outputs[2], ad.inputs[2]); wet = N('ShaderNodeMapRange'); wet.interpolation_type = 'SMOOTHSTEP'; wet.inputs[1].default_value = .006; wet.inputs[2].default_value = .021; wet.inputs[3].default_value = 1; wet.inputs[4].default_value = 0; l.new(ad.outputs[0], wet.inputs[0])
    def mix(fac, a, c, kind='MIX'):
        x = N('ShaderNodeMix', data_type='RGBA', blend_type=kind); q = [i for i in x.inputs if i.enabled]; l.new(fac, q[0]); l.new(a, q[1]); (l.new(c, q[2]) if hasattr(c, 'links') else setattr(q[2], 'default_value', rgba(c))); return [o for o in x.outputs if o.enabled][0]
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 2.3; l.new(tc.outputs['Object'], n2.inputs['Vector']); r2 = N('ShaderNodeMapRange'); r2.inputs[1].default_value = .42; r2.inputs[2].default_value = .72; r2.inputs[4].default_value = .55; l.new(n2.outputs[0], r2.inputs[0]); dry = mix(r2.outputs[0], src, '#F4E4C3'); sand = mix(wet.outputs[0], dry, '#B4906A')
    at_ = N('ShaderNodeAttribute', attribute_name='grass'); n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 30; n3.inputs['Detail'].default_value = 5; l.new(tc.outputs['Object'], n3.inputs['Vector']); r3 = N('ShaderNodeMapRange'); r3.inputs[1].default_value = .35; r3.inputs[2].default_value = .65; l.new(n3.outputs[0], r3.inputs[0]); gr = N('ShaderNodeMix', data_type='RGBA'); q = [i for i in gr.inputs if i.enabled]; l.new(r3.outputs[0], q[0]); q[1].default_value = rgba('#7C8A54'); q[2].default_value = rgba('#A6A56A')
    n4 = N('ShaderNodeTexNoise'); n4.inputs['Scale'].default_value = 62; n4.inputs['Detail'].default_value = 4; l.new(tc.outputs['Object'], n4.inputs['Vector']); th = N('ShaderNodeMath', operation='MULTIPLY_ADD'); th.inputs[1].default_value = 1.7; th.inputs[2].default_value = -.85; l.new(n4.outputs[0], th.inputs[0]); su = N('ShaderNodeMath', operation='ADD'); l.new(at_.outputs['Fac'], su.inputs[0]); l.new(th.outputs[0], su.inputs[1]); cut = N('ShaderNodeMapRange'); cut.inputs[1].default_value = .38; cut.inputs[2].default_value = .66; cut.inputs[4].default_value = .92; l.new(su.outputs[0], cut.inputs[0])      # turf breaks up into tufts and bare sand toward its edge
    l.new(mix(cut.outputs[0], sand, [o for o in gr.outputs if o.enabled][0]), b.inputs['Base Color'])
    ro = N('ShaderNodeMapRange'); ro.inputs[3].default_value = .88; ro.inputs[4].default_value = .22; l.new(wet.outputs[0], ro.inputs[0]); l.new(ro.outputs[0], b.inputs['Roughness']); return m

def tile_footing(tile, beach, seed, wider=(0., 0.)):
    """A low sea wall on a sand spit. The loose tile can spring down over
    the recessed cap. The cut stone below it follows the lookout's courses.
    wider = how much longer the tile is than the ones of the ring, to the left
    and to the right: the wall and the sand grow with it to the left. On the
    right the pool leaves no room, there the tile only reaches out further."""
    import layout
    width = .90*layout.tiles()[1]
    h = tile.location.z
    angle = (0., 0., tile.rotation_euler.z)
    more, out = wider      # to the left, to the right
    turn = Matrix.Rotation(angle[2],4,'Z')      # its +x is the left hand of the camera on the beach
    center = (*(tile.location - turn @ Vector(((more-out)*.5,0,0)))[:2], 0.)
    rng = random.Random(seed)

    # Continue the island's existing beach material and wet margin into
    # the lagoon. Sink the boundary through the shallow bed on every side.
    x,y = np.meshgrid(np.linspace(-.87,.87,100),np.linspace(-.79,.79,90))
    # Two offset lobes run into the old beach. Keep a lane of open
    # water and an irregular taper at each end, clear of the pool coping.
    u = x + .036*np.sin(8*y + seed)
    v = y + .032*np.cos(9*x - seed)
    d = .48*(1-np.hypot((u-.046)/.586,(v+.032)/.49))
    d = np.maximum(d, .29*(1-np.hypot((u+.25)/.296,(v-.11)/.35)))
    d += .072*_noise(x,y,4.1,seed)+.024*_noise(x,y,13.,seed)
    z = _shape(d) + .006*_noise(x,y,5.,seed+4)
    ny,nx = z.shape
    idx = np.arange(nx*ny).reshape(ny,nx)[:-1,:-1].ravel()
    q = np.clip((x+.10)/.55,0.,1.)
    x = x + max(0.,more-.09)*q*q*(3-2*q)
    pts = np.stack((x,y,z),-1).reshape(-1,3)
    faces = np.stack((idx,idx+1,idx+nx+1,idx+nx),-1)
    sand = next((o.data.materials[0] for o in beach.instance_collection.objects
                 if o.name.startswith('sentosa-land')),None) if beach else None
    bank = mesh('Palawan sand spit',pts,faces,sand or ground(),sm=0)
    bank.data.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    at(bank,center,angle)

    # A narrow step-back clears the little pool and the bollard on the
    # strand. Alternate the joints and ease the edges of the limestone.
    rock = [mat('Palawan limestone',c,rough=.74,spec=.26,ao=.52,ao_dist=.044,
                bump=.12,bump_scale=76) for c in ('#CDBDA5','#C2B29B','#D8C6AB','#BEAF99')]
    grout = mat('Palawan mortar','#AE9D84',rough=.84,ao=.57,ao_dist=.05)
    core = box((width+more-.165,.587,h+.073),(0,0,-.08),grout,r=.012)
    stones = [core]
    levels = (-.08, h*.46, h-.025)
    for row,(z0,z1) in enumerate(zip(levels,levels[1:])):
        w,b = width+more-.154+.012*(1-row), .598+.014*(1-row)
        for k in range(4):
            t = k*math.pi/2
            along,across = (w,b) if k%2==0 else (b,w)
            depth = .078
            left,right = -.5*along,.5*along-depth
            n = (round(7*(1+more/width)) if not k%2 else 6)-row
            breaks = [left]+[left+(right-left)*(j+rng.uniform(-.20,.20))/n
                             for j in range(1,n)]+[right]
            for a,c in zip(breaks,breaks[1:]):
                stone = box((c-a-.0012,depth,z1-z0-.0012),m=rng.choice(rock),
                            r=rng.uniform(.003,.006),seg=3,name='limestone')
                stone.matrix_world = Matrix.Rotation(t,4,'Z') @ Matrix.Translation(
                    ((a+c)*.5,(depth-across)*.5+rng.uniform(-.0014,.0014),z0))
                stones.append(stone)
    cap = box((width+more-.105,.634,.035),(0,0,h-.025),rock[0],r=.009)
    stones.append(cap)
    at(bake(stones,'Palawan footing'),(*(Vector(center)+turn @ Vector((more*.5,0,0)))[:2],0.),angle)


# ---------- the Palawan bridge
def _trunk(L, base, h, r, seed, lean=(0, 0)):
    """a dead-tree pylon: fluted, forked, with broken stubs"""
    rnd = random.Random(seed); m = mat('driftwood', '#B7AA98', rough=.85, bump=.75, bump_scale=30, var=.10, ao=.8, ao_dist=.05, spec=.2); B = V3(base)
    def limb(P, r0, r1, s, n=20, seg=28):
        F = frames(resample(spline(P, 6), sum((V3(b) - V3(a)).length for a, b in zip(P, P[1:])) / n), (1, 0, .01)); R = []
        for i, (p, a, u) in enumerate(F):
            t = i / (len(F) - 1); rr = lerp(r0, r1, t ** .8); R.append([p + (a * math.cos(q) + u * math.sin(q)) * rr * (1 + .13 * math.sin(q * 5 + s + t * 2.2) + .07 * math.sin(q * 9 + s * 2 - t * 3) + .16 * noise.noise(Vector((math.cos(q) * 1.4 + s, math.sin(q) * 1.4, t * 5)))) for q in [k / seg * TAU for k in range(seg)]])
        c = sum(R[-1], Vector()) / seg; d = F[-1][0] - F[-2][0]; R.append([c + (v - c) * .55 - d * .25 for v in R[-1]]); L.append(loft(R, m, True, True, 'limb', 70))
    top = B + Vector((lean[0], lean[1], h)); mid = B.lerp(top, .5) + Vector((rnd.uniform(-.008, .008), rnd.uniform(-.008, .008), 0)); limb([B - Vector((0, 0, .03)), B + Vector((0, 0, h * .18)), mid, top], r * 1.35, r * .78, seed)
    for k in range(5): a = k / 5 * TAU + seed; limb([B + Vector((r * 2.1 * math.cos(a), r * 2.1 * math.sin(a), -.018)), B + Vector((r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), .016)), B + Vector((r * .55 * math.cos(a), r * .55 * math.sin(a), h * .20))], r * .34, r * .52, seed + k, 8, 14)      # roots
    for k in range(5): a = k * 2.3 + seed; f = (.42, .60, .74, .88, .98)[k]; p = B.lerp(top, f); d = Vector((math.cos(a), math.sin(a), rnd.uniform(.5, 1.1))).normalized(); l = r * rnd.uniform(1.9, 2.9); limb([p, p + d * l * .55, p + d * l + Vector((0, 0, r * .45))], r * .66, r * .40, seed * 3 + k, 8, 18)
def bridge(p0, p1, w=.088, H=.36, sag=.034, name='palawan-bridge'):
    """rope bridge between two ground points; one object, origin at (0, 0, 0) of the island"""
    p0, p1 = V3(p0), V3(p1); D = p1 - p0; Lh = D.length; d = D.normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); up = Vector((0, 0, 1)); L = []; wd = timber('#A57A52', var=.26); wd2 = timber('#7C5638', var=.1); rp = cloth('#A98B66', rough=.95); ch = mat('chain', '#F0EDE6', rough=.5); cb = rubber('#33343A', rough=.5)
    deck = lambda t: p0.lerp(p1, t) - up * sag * 4 * t * (1 - t) + up * .014; cab = lambda t, k: p0.lerp(p1, t) + s * k * (w / 2 + .004 + .010 * abs(2 * t - 1)) + up * (lerp(.066, H * .80, (2 * t - 1) ** 2) - sag * .6 * 4 * t * (1 - t) + .012)
    n = round(Lh / .0125)
    for i in range(n):
        t = (i + .5) / n; c = deck(t); o = box((w + random.Random(i).uniform(-.003, .003), .0098, .0050), (0, 0, 0), wd, r=.0012, seg=2, name='plank'); a = math.atan2(s.y, s.x); g = (deck(min(1, t + .01)) - deck(max(0, t - .01))).normalized(); o.matrix_world = Matrix.Translation(c) @ Matrix((s, g, s.cross(g))).transposed().to_4x4(); L.append(o)
    ts = [i / 60 for i in range(61)]
    for k in (-1, 1):
        L += [sweep([deck(t) + s * k * w * f - up * .003 for t in ts], rrect(.0055, .0060, .002), wd2) for f in (.32, .5)]; L.append(rope([cab(t, k) for t in ts], .0042, cb, .034, 5)); L.append(tube([deck(t) + s * k * (w / 2 + .004) + up * .040 for t in ts], .0021, rp, smooth_path=False, seg=8)); L.append(tube([deck(t) + s * k * (w / 2 + .001) + up * .004 for t in ts], .0018, rp, smooth_path=False, seg=8))
        m = round(Lh / .0115)       # diamond net between hand rope and deck
        for i in range(m + 1):
            for dt in (-1, 1):
                a, b = i / m, (i + 2.2 * dt) / m
                if 0 <= b <= 1: L.append(tube([deck(a) + s * k * (w / 2 + .002) + up * .004, deck((a + b) / 2) + s * k * (w / 2 + .0045) + up * .021, deck(b) + s * k * (w / 2 + .004) + up * .040], .00065, rp, smooth_path=False, seg=4, name='net'))
        for i in range(15): c = cab((i + .5) / 15, k) - up * .0075; L += [cyl(.0019, .0045, c + up * .0015, cb, r=.0005, seg=10), blob(.0036, lamp('window_warm', glow_k=.7, night_glow=85), sub=1, rough=0, loc=c)]
        for i in range(1, 15):      # white chain hangers that split into an A
            t = i / 15; top = cab(t, k); hd = deck(t) + s * k * (w / 2 + .004) + up * .040; gap = (top - hd).length; j = hd + (top - hd) * .28 if gap > .02 else top; J = [link_pt for link_pt in resample([top, j], .0062)]
            for q, (a, b) in enumerate(zip(J, J[1:])): c = (a + b) / 2; o = at(lathe([(.0021 + .0008 * math.cos(x), .0008 * math.sin(x)) for x in [y / 6 * TAU for y in range(6)]], ch, 12, name='chain'), c, (math.pi / 2, 0, math.atan2(s.y, s.x) + (q % 2) * math.pi / 2)); o.scale = (1, 1.9, 1); L.append(o)
            for dt in (-.018, .018): e = deck(max(0, min(1, t + dt / Lh * .9))) + s * k * (w / 2 + .003) + up * .002; L.append(tube([j, e], .0013, ch, smooth_path=False, seg=8))
            L.append(blob(.0042, metal('#9AA0A6'), sub=2, rough=0, loc=top))
    for e, (P, sg) in enumerate(((p0, -1), (p1, 1))):
        for k in (-1, 1): _trunk(L, P + s * k * (w / 2 + .030) + d * sg * .004 - up * .02, H, .0215, 3 + e * 7 + k, (-s.x * k * .010, -s.y * k * .010)); a = cab(0 if e == 0 else 1, k); g = P + d * sg * .235 + s * k * (w / 2 + .055) - up * .012; L.append(rope([a, a.lerp(g, .5) - up * .004, g], .0042, cb, .034, 5)); L.append(box((.034, .034, .020), g - up * .010, clay('concrete'), r=.005, rot=(0, 0, math.atan2(d.y, d.x))))
        for k in (-1, 1): q = P + s * k * (w / 2 + .008) + d * sg * -.010 + up * H * .50; L += [rod(q + up * .012, q + up * .030, .0007, cb, seg=6), at(lathe([(0, .014), (.0030, .013), (.0092, .0095), (.0092, .0080), (0, .0076)], wd2, 24), q), at(lathe([(0, -.0080), (.0082, -.0080), (.0082, -.0102), (0, -.0106)], wd2, 24), q), cyl(.0064, .0150, q - up * .0074, lamp('window_warm', glow_k=.5, night_glow=45), r=.001, seg=24)] + [rod(q + s * .0074 * math.cos(a) + d * .0074 * math.sin(a) - up * .0082, q + s * .0074 * math.cos(a) + d * .0074 * math.sin(a) + up * .0082, .0007, wd2, seg=6) for a in (0, math.pi / 2, math.pi, -math.pi / 2)]
        # crossbeam between the trunks, and a small landing
        c = P + d * sg * .004; L.append(rod(c - s * (w / 2 + .045) + up * H * .52, c + s * (w / 2 + .045) + up * H * .55, .0095, mat('driftwood', '#B7AA98'), seg=24, r=.003)); L.append(rod(c - s * (w / 2 + .040) + up * H * .86, c + s * (w / 2 + .044) + up * H * .84, .0082, mat('driftwood', '#B7AA98'), seg=24, r=.003))
        for i in range(8): q = P + d * sg * (.006 + i * .0125); L.append(at(box((w + .018, .0108, .008), m=wd, r=.0018, seg=2), q - up * .000 + up * .006 - up * i * .0012, (0, 0, math.atan2(s.y, s.x))))
    return bake(L, name)

# ---------- lookout towers
def lookout(h=.72, a=.080, name='lookout'):
    """two balustraded decks under stacked thatch hips; origin at the middle of its foot"""
    L = []; wd = timber('#6E3B2C', var=.10, rough=.55); wd2 = timber('#8A4F38', var=.16); st = straw('#9C8059', var=.30); sg_ = straw('#83766A', var=.26); sl = straw('#C0A97C', var=.22); un = straw('#6E5740', var=.1); rd = timber('#9C4A38', var=.08); z1, z2 = h * .20, h * .56; e1, e2 = h * .40, h * .80
    def deck(z, w): L.append(box((2 * w, 2 * w, .009), (0, 0, z - .009), wd, r=.002)); L.extend(box((2 * w - .004, .0105, .004), (0, -w + .0068 + .0122 * i, z), wd2, r=.001, seg=1) for i in range(int((2 * w - .002) / .0122)))
    def fence(z, w, hh=.040, gate=None):
        C = [(-w, -w), (w, -w), (w, w), (-w, w)]
        for i in range(4):
            p, q = V3((*C[i], z)), V3((*C[(i + 1) % 4], z)); u = Vector((0, 0, hh)); L.append(box((.0085, .0085, hh + .007), p, rd, r=.002)); L.append(bar(p + u, q + u, .006, .0055, rd, r=.0015)); L.append(bar(p + u * .22, q + u * .22, .004, .004, rd, r=.001))
            m = int((q - p).length / .0105); L.extend(rod(p.lerp(q, k / m) + u * .2, p.lerp(q, k / m) + u, .0013, rd, seg=8) for k in range(1, m))
    for z, w in ((z1, a * 1.34), (z2, a * 1.10)): deck(z, w); fence(z + .003, w - .005)
    for x in (-1, 1):
        for y in (-1, 1):
            p = lambda z, k=1.: Vector((x * a * k * lerp(1.18, .82, z / h), y * a * k * lerp(1.18, .82, z / h), z)); L.append(rod(p(-.03), p(e2 + .02), .0072, wd, seg=20, top=.0056)); L.append(cyl(.014, .012, p(0), clay('concrete'), r=.003, seg=32)); L += [bar(p(z), p(z) + Vector((dx, dy, .034)), .0045, .0045, wd, r=.001) for z in (z2 - .045, e2 - .040, z1 - .043) for dx, dy in ((-x * .032, 0), (0, -y * .032))]
    for z in (z2 - .012, e2 - .004, e1 - .004):
        k = a * lerp(1.18, .82, z / h); L += [bar((-k, s * k, z), (k, s * k, z), .006, .008, wd, r=.0015) for s in (-1, 1)] + [bar((s * k, -k, z), (s * k, k, z), .006, .008, wd, r=.0015) for s in (-1, 1)]
    for s in (-1, 1): k = a * 1.12; L += [rod((-k, s * k, .012), (k, s * k, z1 - .012), .0032, wd, seg=12), rod((k, s * k, .012), (-k, s * k, z1 - .012), .0032, wd, seg=12), rod((s * k, -k, .012), (s * k, k, z1 - .012), .0032, wd, seg=12)]
    for k in range(16): t = k / 15; L.append(box((.040, .0095, .0035), (lerp(-a * 1.9, -a * .9, t) if False else a * 1.34 + .024, lerp(-a * 1.5, a * .7, t), lerp(.008, z1 - .003, t)), wd2, r=.001, seg=1))      # outside stair to the first deck
    for q in (.004, .044): L.append(bar((a * 1.34 + q, -a * 1.5, .004), (a * 1.34 + q, a * .7, z1 - .006), .0045, .011, wd, r=.001)); L.append(bar((a * 1.34 + q, -a * 1.5, .040), (a * 1.34 + q, a * .7, z1 + .032), .004, .004, rd, r=.001)); L += [rod((a * 1.34 + q, lerp(-a * 1.5, a * .7, t), lerp(.004, z1 - .006, t)), (a * 1.34 + q, lerp(-a * 1.5, a * .7, t), lerp(.040, z1 + .032, t)), .0014, rd, seg=8) for t in (0, .2, .4, .6, .8, 1)]
    for i in range(9): t = i / 8; L.append(rod((-a * .55, -.014, lerp(z1 + .01, z2 - .01, t)), (-a * .55, .014, lerp(z1 + .01, z2 - .01, t)), .0015, wd2, seg=8))
    for y in (-.014, .014): L.append(rod((-a * .55, y, z1), (-a * .55, y, z2 + .03), .0022, wd, seg=10))
    # roofs: wide skirt, main hip, little cap on a louvred lantern. Straight slopes, thin pointed straw in three tones, a loose fringe at every eave
    h2 = .062
    for z0, w, top, hh, rows, per in ((e1, a * 2.26, a * .86, .054, 9, 420), (e2, a * 1.66, a * .44, h2, 9, 330), (e2 + h2 + .013, a * .72, .002, .034, 5, 150)):
        S = hip(0, 0, z0, w, hh, top, 1.07, tilt=.0032); L.append(shell(S, 64, 6, un, .011))
        for m_, share, k in ((st, .50, 0), (sg_, .27, 1), (sl, .23, 2)): L.append(thatch(S, rows, int(per * share), m_, seed=rows * 7 + int(h * 100) + k * 50, lift=.0052, width=.0046, hang=.60, tip=.18, jit=1.6 * share, base=.0052)); L.append(fringe(S, int(per * share * 1.15), m_, seed=k + rows, drop=.019 if rows > 5 else .012, width=.0026))
        for k in range(4): L.append(tube([V3(S((k / 4) % 1, v)) + Vector((0, 0, .0085)) for v in [j / 6 for j in range(7)]], .0040, st, smooth_path=False, seg=8, name='hiproll')); L.append(tube([V3(S((k / 4) % 1, 0)) + (V3(S((k / 4) % 1, 0)) - V3(S((k / 4) % 1, .1))).normalized() * d + Vector((0, 0, .0085)) for d in (0, .008)], .0033, wd, smooth_path=False, seg=8))
    zc = e2 + h2 - .008; k = a * .42; L += [box((2 * k, 2 * k, .026), (0, 0, zc), wd, r=.002)] + [box((2 * k + .002 if q else .002, .002 if q else 2 * k + .002, .0025), (0 if q else s * k, s * k if q else 0, zc + .006 + .005 * i), rd, r=0) for i in range(4) for s in (-1, 1) for q in (0, 1)]; zt = e2 + h2 + .013 + .034; L += [rod((0, 0, zt - .010), (0, 0, zt + .020), .0022, wd, seg=10), blob(.0050, wd2, sub=3, rough=0, loc=(0, 0, zt + .004))]
    for zz, w in ((z2, a * 1.10), (z1, a * 1.34)):      # small uplights on the corner posts, they wash the thatch from below
        for sx in (-1, 1):
            for sy in (-1, 1): p = Vector((sx * (w + .002), sy * (w + .002), zz + .030)); L += [bar((sx * (w - .006), sy * (w - .006), zz + .0335), (p.x, p.y, zz + .0335), .0040, .0045, rubber('#33343A'), r=.0008), cyl(.0058, .010, p, rubber('#33343A'), r=.0015, seg=20), cyl(.0046, .0012, p + Vector((0, 0, .0096)), lamp('window_warm', glow_k=.25, night_glow=720), r=.0004, seg=20)]
    for z in (e1 - .012, e2 - .012): L += [rod((0, 0, z + .012), (0, 0, z - .012), .0007, rubber(), seg=6), blob(.0085, lamp('window_warm', night_glow=260), sub=2, rough=0, loc=(0, 0, z - .017)), lathe([(.0020, .010), (.0150, .001), (.0144, .0), (.0018, .009)], wd, 32, (0, 0, z - .016))]
    return bake(L, name)

# ---------- the pool bar with the sweeping thatch gable
def pool_bar():
    """gable faces -y; origin at the middle of its floor. About .56 x .52 x .47"""
    L = []; W, D = .315, .205; ze, zr = .158, .435; wh = paint('white', rough=.42); st = straw('#C6A79A', var=.26); un = straw('#8A6F62', var=.1); dk = paint('#4A3A34', rough=.5); wd = timber('#A9795A', var=.14); blk = paint('#23252B', rough=.12, coat=1.); tan = cloth('#C89A72'); steel_ = steel()
    prof = lambda q: ze + (zr - ze) * (1 - q) ** 1.75 + .010 * q ** 6; ridge = lambda y: .018 * ss(.05, -1, y / D) + .006 * ss(.3, 1, y / D); reach = lambda y, q: y * (1 + .13 * (1 - q))      # the ridge juts out over the gable and tips up
    for sd in (-1, 1):
        S = lambda u, v, sd=sd: (sd * W * (1 - v), reach(lerp(-D, D, u if sd > 0 else 1 - u), 1 - v), prof(1 - v) + ridge(lerp(-D, D, u if sd > 0 else 1 - u)) * v); L.append(shell(S, 24, 26, un, .012)); L.append(thatch(S, 22, 290, st, seed=5 + sd, lift=.0052, width=.0058, hang=.55, base=.0064))
    L.append(sweep([(0, reach(y, 0), zr + ridge(y) + .006) for y in [lerp(-D, D, k / 16) for k in range(17)]], rrect(.030, .014, .006), st, name='ridge'))
    for y0 in (-D, D):      # white bargeboards that follow the sweep
        for sd in (-1, 1): L.append(sweep([(sd * W * q * 1.012, reach(y0, q) + math.copysign(.006, y0), prof(q) + ridge(y0) * (1 - q) - .006) for q in [k / 30 for k in range(31)]], rrect(.010, .030, .003), wh, up=(0, 0, 1), name='bargeboard'))
        L.append(at(prism([(-.012, -.020), (.012, -.020), (.007, .040), (0, .052), (-.007, .040)], .010, wh, r=.003), (0, reach(y0, 0) + math.copysign(.011, y0) + .005, zr + ridge(y0) - .010), (math.pi / 2, 0, 0)))
        yg = y0 * .93; hw = lambda z: W * (1 - max(0, min(1, (z - ze) / (zr - ze))) ** (1 / 1.75)); zs0 = ze + .034; n = 17
        for i in range(n):      # louvred gable in two halves
            z = zs0 + i * .0118; w = hw(z + .006) - .016
            if w > .012: L += [box((w - .006, .010, .0024), (sd * (w / 2 + .003), yg, z), wh, r=.0007, seg=1, rot=(math.copysign(.65, -y0), 0, 0)) for sd in (-1, 1)]
        L += [box((.0085, .009, zr - zs0 - .030), (0, yg - math.copysign(.002, -y0), zs0 - .004), wh, r=.002), box((2 * hw(zs0) - .024, .014, .013), (0, yg, zs0 - .014), wh, r=.003), mesh('gableback', [(-hw(zs0) + .02, yg - math.copysign(.008, y0), zs0), (hw(zs0) - .02, yg - math.copysign(.008, y0), zs0), (0, yg - math.copysign(.008, y0), zr - .012)], [(0, 1, 2)], dk)]
        for sd in (-1, 1): L.append(sweep([(sd * (hw(z) - .008), yg, z) for z in [lerp(zs0 - .01, zr - .020, k / 16) for k in range(17)]], rrect(.008, .010, .002), wh, up=(0, 1, 0)))
    # louvred dormer on the left slope: its sill sits on the thatch and its own small gable runs back until the big roof swallows it
    yd, hd, hd2 = -.030, .082, .048; over_ = lambda x: prof(abs(x) / W) + ridge(yd) * (1 - abs(x) / W) + .0105; xf = -W * .56; zb = over_(xf); lead = paint('#CFC7BA', rough=.5)
    def back(z):       # x where the big roof reaches height z
        lo, hi = xf, 0.
        for _ in range(40): mid = (lo + hi) / 2; lo, hi = (mid, hi) if over_(mid) < z else (lo, mid)
        return lo
    L.append(prism([(-hd2, -.034), (hd2, -.034), (hd2, 0), (0, hd), (-hd2, 0)], .008, dk, r=0)); L[-1].matrix_world = Matrix(((0, 0, 1, xf), (1, 0, 0, yd), (0, 1, 0, zb), (0, 0, 0, 1)))
    for i in range(8): z = .0055 + i * .0088; w = hd2 * (1 - z / hd) - .006; L.append(box((.0036, 2 * w, .0022), (xf - .0030, yd, zb + z), wh, r=.0006, seg=1, rot=(0, .6, 0)))
    L += [bar((xf - .004, yd + sd * (hd2 + .004), zb - .007), (xf - .004, yd, zb + hd + .003), .008, .0085, wh, r=.0018, up=(1, 0, 0)) for sd in (-1, 1)] + [box((.014, 2 * hd2 + .020, .0075), (xf - .006, yd, zb - .0055), wh, r=.002), box((.004, .005, hd - .012), (xf - .0045, yd, zb), wh, r=.001)]
    ap = loft([[(x, yd + y, over_(x) + .0080 + dz) for y in (-hd2 - .011, 0, hd2 + .011)] for x, dz in ((xf + .010, .001), (xf - .012, .001), (xf - .024, .000), (xf - .030, -.006))], lead, False, False, 'apron'); so = ap.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0024; L.append(ap)
    for sd in (-1, 1):
        def ST(u, v, sd=sd): z = zb + hd * v + .003; x0, x1 = xf - .015, back(z) + .016; return (lerp(x0, x1, u if sd < 0 else 1 - u), yd + sd * (hd2 + .010) * (1 - v) + sd * .002, z)
        L.append(shell(ST, 10, 8, un, .005)); L.append(thatch(ST, 8, 40, st, seed=31 + sd, lift=.0034, width=.0050, hang=.35, base=.0022)); L.append(sweep([(back(zb + hd * v + .003) + .003, yd + sd * (hd2 + .010) * (1 - v), zb + hd * v + .006) for v in [k / 12 for k in range(13)]], rrect(.007, .003, .001, 2), lead, name='valley'))
    L.append(bar((xf - .017, yd, zb + hd + .0075), (back(zb + hd) + .012, yd, zb + hd + .0075), .016, .0070, st, r=.0028))
    # posts and wall plate
    for sd in (-1, 1):
        for y in (-D * .84, 0, D * .84): L.append(box((.015, .015, ze + .012), (sd * .205, y, 0), dk, r=.003)); L += [bar((sd * .205, y, ze - .030), (sd * (.205 + dx), y + dy, ze + .010), .006, .006, dk, r=.001) for dx, dy in ((-.035, 0), (0, .035), (0, -.035))]
        L.append(bar((sd * .205, -D * .9, ze + .014), (sd * .205, D * .9, ze + .014), .010, .012, dk, r=.002))
    for y in (-D * .84, D * .84): L.append(bar((-.205, y, ze + .014), (.205, y, ze + .014), .010, .012, dk, r=.002))
    # tan awning swinging out under the gable
    aw = [[(x * lerp(.205, .245, v), -D * .80 - .120 * v, min(ze + .046, prof(abs(x) * lerp(.205, .245, 0) / W) - .020) * (1 - v) + (ze - .006) * v - .020 * (1 - x * x) * math.sin(math.pi * v) * .55) for x in [k / 14 - 1 for k in range(29)]] for v in [j / 12 for j in range(13)]]; o = loft(aw, tan, False, False, 'awning'); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0022; L.append(o); L.append(sweep(aw[-1], rrect(.0045, .0045, .002), tan)); L += [rod((s * .243, -D * .80 - .119, ze - .005), (s * .243, -D * .80 - .119, 0), .0042, wh, seg=16) for s in (-1, 1)]
    # curved counter: green mosaic front, thick black top, foot rail
    path = spline([(-.185, .10, 0), (-.185, -.06, 0), (-.150, -.135, 0), (-.06, -.158, 0), (.06, -.158, 0), (.150, -.135, 0), (.185, -.06, 0), (.185, .10, 0)], 10); f = frames(path); ln = sum((b - a).length for a, b in zip(path, path[1:])); mos = mat('mosaic', '#4E8F6B', rough=.18, coat=.7, var=0, ao=.4, panel=(round(ln / .0085), 9, .0011 * 8.5)); nn = len(path); hc = .013; arc = lambda c, s, d: [c + (s * math.cos(t) + d * math.sin(t)) * hc for t in [k / 10 * math.pi for k in range(1, 10)]]; loop_ = [p for p, s, u in f] + arc(f[-1][0] - f[-1][1] * hc, f[-1][1], (path[-1] - path[-2]).normalized()) + [p - s * 2 * hc for p, s, u in f][::-1] + arc(f[0][0] - f[0][1] * hc, -f[0][1], (path[0] - path[1]).normalized())       # the counter is a solid with round ends
    N_ = len(loop_); acc = [0]
    for p, q in zip(loop_, loop_[1:] + loop_[:1]): acc.append(acc[-1] + (q - p).length)
    o = loft([[p + Vector((0, 0, z)) for p in loop_] for z in (0, .076)], mos, True, False, 'counter', 40); uv = o.data.uv_layers.new(name='UVMap')
    for pl in o.data.polygons:
        ks = [o.data.loops[i].vertex_index % N_ for i in pl.loop_indices]; wrap = max(ks) - min(ks) > 2
        for i, k in zip(pl.loop_indices, ks): uv.data[i].uv = ((acc[-1] if wrap and k == 0 else acc[k]) / ln, o.data.loops[i].vertex_index // N_)
    L.append(o); L += [cyl(.023, .009, f[k][0] - f[k][1] * .012 + Vector((0, 0, .0755)), blk, r=.0040, seg=64) for k in (0, -1)]; tl = [paint(c, rough=.2, coat=.7) for c in ('#3F7F5D', '#5FA37C', '#7DB892')]; rnd = random.Random(2)
    for i in range(170): k = rnd.randrange(1, nn - 1); p, s, u = f[k]; q = p.lerp(f[k + 1][0], rnd.random()) + s * (.0006); r = rnd.randrange(9); L.append(at(box((.0066, .0018, .0066), m=tl[i % 3], r=.0006, seg=1), q + Vector((0, 0, .0010 + r * .00844)), (0, 0, math.atan2(-s.x, s.y) + math.pi)))
    L.append(sweep([p + s * -.012 + Vector((0, 0, .080)) for p, s, u in f], rrect(.046, .009, .0040), blk, name='bartop')); L.append(tube([p + s * .013 + Vector((0, 0, .016)) for p, s, u in f], .0022, metal('gold'), smooth_path=False)); L += [rod(p + Vector((0, 0, .016)), p + s * .013 + Vector((0, 0, .016)), .0014, metal('gold'), seg=8) for p, s, u in f[4::9]]
    # stools, glasses, bottles, back shelf, lights, fan
    for i in range(4, nn - 4, 7): p, s, u = f[i]; c = p + s * .046; L += [cyl(.0135, .0065, c + Vector((0, 0, .052)), cloth('#6B4A3A'), r=.003, seg=32), rod(c, c + Vector((0, 0, .052)), .0022, steel_, seg=12), cyl(.0115, .0025, c, steel_, r=.001, seg=32), tube([c + Vector((.008 * math.cos(a), .008 * math.sin(a), .020)) for a in [k / 16 * TAU for k in range(16)]], .0010, steel_, cyclic=True, seg=8)]
    gls = pane('#F2FAFA', .97, 2.2, 'tumbler')
    for i in range(46): p, s, u = f[rnd.randrange(12, nn - 12)]; c = p - s * rnd.uniform(.012, .028) + Vector((0, 0, .0845)); L.append(lathe([(.0030, 0), (.0042, .011), (.0038, .011), (.0027, .001)], gls, 16, c))
    L += [box((.250, .030, .125), (0, .085, 0), wd, r=.003), box((.240, .004, .110), (0, .0685, .010), dk, r=.001)]; bc = [mat('bottle-' + c, c, rough=.12, coat=.8, sss=.1, var=.1) for c in ('leaf', 'mustard', 'coral', 'sky', 'magenta', 'white')]
    for r in range(3): L.append(box((.240, .022, .0030), (0, .060, .030 + r * .032), wd, r=.0008, seg=1)); L += [lathe([(0, 0), (.0040, 0), (.0042, .0118), (.0016, .0160), (.0016, .0205), (0, .0205)], rnd.choice(bc), 16, (-.110 + .0116 * i + rnd.uniform(-.001, .001), .058, .033 + r * .032)) for i in range(20)]
    # the side the guests never see: boarded wall, green door, louvred hatch, crates of empties, a lamp
    bd = timber('#B08A66', var=.20); L += [box((.0196, .0045, .1215), (-.1152 + .02095 * i, .1015, .001), bd, r=.0012, seg=2) for i in range(12)] + [box((.256, .0075, .008), (0, .103, z), dk, r=.0015) for z in (0, .118)]
    gd = paint('#3F7F5D', rough=.35, coat=.4); dx, wx = .066, -.058; L += [box((.062, .010, .110), (dx, .104, 0), wh, r=.002), box((.050, .010, .103), (dx, .1065, .001), gd, r=.0015), blob(.0030, steel_, sub=2, rough=0, loc=(dx - .019, .1135, .050)), box((.070, .024, .006), (dx, .119, 0), clay('stone'), r=.002)] + [box((.036, .003, h_), (dx, .1105, z), gd, r=.0012) for z, h_ in ((.010, .036), (.056, .040))] + [cyl(.0016, .010, (dx + .0245, .1115, z), steel_, r=.0004, seg=12) for z in (.018, .080)]
    L += [box((.078, .009, .052), (wx, .104, .050), wh, r=.002), box((.066, .009, .041), (wx, .1050, .0555), dk, r=.001), box((.086, .016, .005), (wx, .108, .0465), wh, r=.0015)] + [box((.064, .0065, .0020), (wx, .1100, .0580 + .0066 * k), wh, r=.0005, seg=1, rot=(-.6, 0, 0)) for k in range(6)]
    def crate(x, y, z, r, c):
        q = [box((.044, .0022, .0060), (0, sy * .0155, .0015 + .0078 * k), c, r=.0006, seg=1) for sy in (-1, 1) for k in range(3)] + [box((.0022, .031, .0060), (sx * .0215, 0, .0015 + .0078 * k), c, r=.0006, seg=1) for sx in (-1, 1) for k in range(3)] + [box((.0040, .0040, .0245), (sx * .0195, sy * .0135, 0), c, r=.0006, seg=1) for sx in (-1, 1) for sy in (-1, 1)] + [box((.043, .031, .002), (0, 0, .0015), dk, r=0)] + [lathe([(0, .003), (.0040, .003), (.0040, .0170), (.0016, .0215), (.0016, .0270), (0, .0270)], bc[(i + j) % len(bc)], 12, (-.0130 + .0087 * i, -.0060 + .0120 * j, 0)) for i in range(4) for j in range(2)]; return moved(q, (x, y, z), r)
    for x, y, z, r, c in ((-.110, .137, 0, .08, wd), (-.058, .134, 0, -.05, bd), (-.084, .136, .0247, .16, wd), (.118, .134, 0, .12, bd)): L += crate(x, y, z, r, c)
    L += [bar((dx, .103, .126), (dx, .116, .126), .004, .004, dk, r=.001), lathe([(.0025, .010), (.0110, 0), (.0104, 0), (.0020, .009)], dk, 32, (dx, .118, .115)), blob(.0052, lamp('window_warm', night_glow=60), sub=2, rough=0, loc=(dx, .118, .1155))]
    L.append(box((.235, .003, .004), (0, .066, .118), lamp('window_warm', glow_k=1.2, night_glow=14), r=.001))
    for x in (-.13, -.045, .045, .13): c = Vector((x, -.115, ze - .012)); L += [rod(c, c + Vector((0, 0, .050)), .0008, dk, seg=6), lathe([(.0025, .010), (.0110, 0), (.0104, 0), (.0020, .009)], dk, 32, c), blob(.0058, lamp('window_warm', night_glow=60), sub=3, rough=0, loc=c - Vector((0, 0, .0005)))]
    # leaf-shaped board on the corner: a green leaf with a plain yellow heart, no letters
    lf = [(.052 * math.cos(a), .030 * math.sin(a) * abs(math.cos(a / 2)) ** .5 * (1.0 if math.sin(a) > 0 else .9)) for a in [k / 40 * TAU for k in range(40)]]; c = Vector((-.225, -D * .98 - .016, ze - .010)); rt = (math.pi / 2, 0, 0); L += [at(prism(lf, .006, paint('#3D9170'), r=.002), c, rt), at(prism([(x * .84, y * .82) for x, y in lf], .008, paint('#2F7D6B'), r=.002), c, rt)] + [at(cyl(.0105 * s, .0095, m=paint(k), r=.002, seg=40), c + Vector((x, 0, z)), rt) for x, z, s, k in ((-.018, 0, 1, 'mustard'), (.004, 0, 1.0, 'mustard'), (.025, 0, .72, 'white'))]; L += [rod(c + Vector((x, 0, .018)), c + Vector((x, .012, .038)), .0011, steel_, seg=8) for x in (-.02, .02)]
    return bake([o for o in L if o], 'pool-bar')

# ---------- terrace and pool
def paving(P, holes, z, h, m, n=360, seed=4, gap=.0042):
    """crazy paving: Voronoi stones clipped out of a random point field"""
    rnd = random.Random(seed); xs = [p[0] for p in P]; ys = [p[1] for p in P]; pts = []; r0 = math.sqrt((max(xs) - min(xs)) * (max(ys) - min(ys)) / n) * .62; tries = 0
    while tries < 24000:
        tries += 1; q = (rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys)))
        if all((q[0] - a) ** 2 + (q[1] - b) ** 2 > (r0 * 1.02) ** 2 for a, b in pts): pts.append(q)
    L = []
    for i, (x, y) in enumerate(pts):
        poly = [(x - .1, y - .1), (x + .1, y - .1), (x + .1, y + .1), (x - .1, y + .1)]
        for j, (a, b) in enumerate(pts):
            if i == j or abs(a - x) + abs(b - y) > .32: continue
            dx, dy = a - x, b - y; dd = math.hypot(dx, dy); lim = dd / 2 - gap / 2; out = []
            for k in range(len(poly)):
                p, q = poly[k], poly[(k + 1) % len(poly)]; sp_, sq = ((p[0] - x) * dx + (p[1] - y) * dy) / dd - lim, ((q[0] - x) * dx + (q[1] - y) * dy) / dd - lim
                if sp_ <= 0: out.append(p)
                if sp_ * sq < 0: t = sp_ / (sp_ - sq); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            poly = out
            if len(poly) < 3: break
        if len(poly) < 3: continue
        A_ = np.array(poly); d = sdist(P, A_[:, 0], A_[:, 1])
        for H in holes: d = np.minimum(d, -sdist(H, A_[:, 0], A_[:, 1]))
        if d.min() <= .010:      # stones on the border are cut along it
            for O, sg in [(P, 1)] + [(H, -1) for H in holes]:
                cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly); i0 = min(range(len(O)), key=lambda q: (O[q][0] - cx) ** 2 + (O[q][1] - cy) ** 2); (ax, ay), (bx, by) = O[i0 - 1], O[(i0 + 1) % len(O)]; l = math.hypot(bx - ax, by - ay); nx, ny = -(by - ay) / l * sg, (bx - ax) / l * sg; ox, oy = O[i0]; f = lambda p: (p[0] - ox) * nx + (p[1] - oy) * ny - .013; out = []
                for k in range(len(poly)):
                    p, q = poly[k], poly[(k + 1) % len(poly)]; u, v = f(p), f(q)
                    if u >= 0: out.append(p)
                    if u * v < 0: t = u / (u - v); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
                poly = out
                if len(poly) < 3: break
            if len(poly) < 3: continue
            area = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2; A_ = np.array(poly); d = sdist(P, A_[:, 0], A_[:, 1])
            for H in holes: d = np.minimum(d, -sdist(H, A_[:, 0], A_[:, 1]))
            if area < .00035 or min(math.dist(p, q) for p, q in zip(poly, poly[1:] + poly[:1])) < .0045: continue
        if d.min() > .004: L.append(prism(poly, h, m[rnd.randrange(len(m))], (0, 0, z), r=.0022, seg=2, name='stone'))
    return L
def offset(P, d):
    n = len(P); out = []
    for i in range(n): (ax, ay), (bx, by) = P[i - 1], P[(i + 1) % n]; l = math.hypot(bx - ax, by - ay) or 1; out.append((P[i][0] + (by - ay) / l * d, P[i][1] - (bx - ax) / l * d))
    return out
def ccw(P): return P if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0 else P[::-1]
def terrace(z=.082):
    """paved terrace with the pool let into it: [terrace, water]"""
    T, Q = ccw(TER), ccw(POOL); L = []; st = clay('#CDB08A', var=.0); dk = paint('#3A3633', rough=.35, coat=.3); wh = paint('white', rough=.3, coat=.5); n = len(T); ring = lambda P, zz: [Vector((x, y, zz)) for x, y in P]
    m = len(Q); V = ring(T, z - .010) + ring(Q, z - .010); bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; E = [bm.edges.new((vs[i], vs[(i + 1) % n])) for i in range(n)] + [bm.edges.new((vs[n + i], vs[n + (i + 1) % m])) for i in range(m)]; bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=E); me = bpy.data.meshes.new('mortar'); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new('mortar', me)); me.materials.append(st); L.append(o)
    L.append(loft([ring(offset(T, d), zz) for d, zz in ((.006, -.02), (.006, z - .012), (.004, z - .004), (-.002, z + .001), (-.012, z + .001), (-.014, z - .010))], clay('#B99C78'), True, False, 'kerb', 40))
    L += paving(T, [offset(Q, .020)], z - .0105, .0105, [clay(c, var=.10, bump=.2, bump_scale=70) for c in ('#E3C295', '#D9B07E', '#E9CFA6', '#CFA272')])
    L.append(loft([ring(offset(Q, d), zz) for d, zz in ((.022, z - .010), (.022, z + .003), (.019, z + .006), (.004, z + .006), (.001, z + .003), (.001, z - .020))], dk, True, False, 'rim', 40)); L.append(loft([ring(offset(Q, d), zz) for d, zz in ((.0015, z - .001), (.0015, z - .005), (-.004, z - .005), (-.004, z - .012), (.0015, z - .030))], wh, True, False, 'overflow', 30)); water = mat('pool-water', '#35B2C6', rough=.04, coat=1, coat_rough=.02, spec=.7, ao=0, bump=.10, bump_scale=26, glow='#38C6DA', night_glow=.9)
    w = prism(offset(Q, .001), .02, water, (0, 0, z - .0275), r=0, name='pool-water'); w.data.materials[0] = water
    # ladder, float ring, ball
    st_ = steel(); i = min(range(m), key=lambda k: abs(Q[k][0] - 1.40) + abs(Q[k][1] - .125)); px, py = Q[i]
    for d in (-.012, .012): L.append(tube([(px + d + .012, py + .030, z + .002), (px + d + .010, py + .026, z + .034), (px + d + .004, py + .006, z + .042), (px + d - .002, py - .014, z + .030), (px + d - .004, py - .018, z - .015)], .0020, st_, seg=12))
    fl = [lathe([(.026 + .0085 * math.cos(a), .0085 * math.sin(a)) for a in [k / 16 * TAU for k in range(16)]], paint(c, rough=.3, coat=.5), 64, loc) for c, loc in (('coral', (.86, -.055, z - .003)), ('butter', (1.24, -.045, z - .003)))]; dots = [at(blob(.0036, wh, sub=2, rough=0), (.86 + .026 * math.cos(a), -.055 + .026 * math.sin(a), z + .0050), (0, 0, 0), (1, 1, .4)) for a in [k / 10 * TAU for k in range(10)]]
    return [bake(L + fl + dots, 'pool-terrace'), w]
def cafe_set(x, y, z, seed, c='#C89A72'):
    """tan parasol, round table, wicker chairs"""
    rnd = random.Random(seed); u = umbrella(c, c, .098, .150, 8, valance=.006); st = steel('#6F767E', rough=.45); wk = timber('#4F3A30', var=.1); L = [u, cyl(.030, .004, (0, 0, .044), paint('#6D5A4E', rough=.3, coat=.5), r=.0015, seg=48), cyl(.0025, .044, (0, 0, 0), st, r=.0005, seg=12), cyl(.005, .011, (.012, .008, .048), pane('#F2FAFA', .97, 2.2, 'tumbler'), r=.001, seg=20), cyl(.0045, .009, (-.012, -.006, .048), mat('juice', '#E8963A', rough=.2, coat=.6), r=.001, seg=20)]
    for k in range(4):
        a = k / 4 * TAU + rnd.uniform(-.2, .2) + .6; M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.046, 0, 0)); C = [box((.024, .025, .005), (0, 0, .024), wk, r=.002), sweep([(.012 * math.cos(t) * 1.05, .0135 * math.sin(t), .044 + .006 * math.cos(t)) for t in [lerp(-1.9, 1.9, j / 14) for j in range(15)]], rrect(.0035, .018, .0015), wk)] + [rod((sx * .010, sy * .011, 0), (sx * .010, sy * .011, .026), .0014, st, seg=8) for sx in (-1, 1) for sy in (-1, 1)]
        bpy.context.view_layer.update()
        for o in C: o.matrix_world = M @ o.matrix_world
        L += C
    b = bake(L, 'cafe-set'); b.location = (x, y, z); return b

# ---------- luge
def luge_track():
    """grey concrete ribbon with kerbs, banked in the bends"""
    L = []; W = TW; cc = clay('#A9A6A0', rough=.8, bump=.18, bump_scale=60, ao=.3); wh = paint('#EDEAE2', rough=.6, coat=0); yl = paint('mustard', rough=.55); bk = paint('#2B2C30', rough=.6); P = LUGE; n = len(P); F, K = LF, LK; pt = lane
    sec = lambda i: [pt(i, x, z) for x, z in ((-W - .012, -.045), (-W - .012, 0), (-W, .001), (-W * .5, 0), (0, 0), (W * .5, 0), (W, .001), (W + .012, 0), (W + .012, -.045))]; o = loft([sec(i) for i in range(n)], cc, True, True, 'track', 30); L.append(o)
    for sd in (-1, 1): L.append(sweep([pt(i, sd * (W + .004), .0065) for i in range(n)], rrect(.011, .020, .0038), wh, name='kerb'))
    L.append(sweep([pt(i, .0, .004) for i in range(int(n * .30), int(n * .62))], rrect(.0085, .013, .0035), wh, name='divider'))
    for i in range(6, n - 4, 9): L.append(loft([[pt(i + k, x, .0016) for x in [lerp(-W * .86, W * .86, j / 8) for j in range(9)]] for k in (0, 1)], bk if (i // 9) % 3 == 0 else yl, False, False, 'line')) if (i // 9) % 3 != 1 else None
    for i0 in (int(n * .17), int(n * .74)):      # striped wall on the outside of the two big bends
        sd = 1 if K[i0 + 14] > 0 else -1
        for k in range(16):
            a, b = i0 + k * 2, i0 + k * 2 + 2; q = [pt(a, sd * (W + .017), .010), pt(b, sd * (W + .017), .010), pt(b + 2, sd * (W + .017), .046), pt(a + 2, sd * (W + .017), .046)]; e = F[a][1] * sd * .005; L.append(mesh('stripe', q + [v + e for v in q], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], yl if k % 2 else bk, 30))
        L.append(sweep([pt(i, sd * (W + .0195), .048) for i in range(i0, i0 + 35)], rrect(.008, .006, .0025), bk)); L += [box((.006, .006, .055), pt(i, sd * (W + .025), -.006), steel('#6F767E'), r=.001) for i in range(i0 + 1, i0 + 35, 8)]
    pm = steel('#5E666E', rough=.4); lp = lamp('window_warm', glow_k=.7, night_glow=130)      # gooseneck lamps on the outside of the ribbon, heads over the track
    for f in (.13, .29, .44, .60, .76, .91):
        i = int(n * f); sd = 1 if K[i] > 0 else -1; b0 = pt(i, sd * (W + .040), 0); b0.z = F[i][0].z - .030; near = min((V3((b0.x, b0.y, 0)) - V3((q.x, q.y, 0))).length for j, q in enumerate(P) if abs(j - i) > n * .08)
        if near < W + .022: continue
        w = -F[i][1] * sd; w.z = 0; w.normalize(); up = Vector((0, 0, 1)); h = b0 + up * .150 + w * .034; L += [cyl(.0062, .010, b0 + up * .012, pm, r=.0015, seg=24), tube([b0, b0 + up * .080, b0 + up * .138, b0 + up * .158 + w * .012, b0 + up * .160 + w * .026, h + up * .006], .0024, pm, seg=12), at(lathe([(.0030, .009), (.0050, .0075), (.0135, -.002), (.0140, -.0040), (.0128, -.0036), (.0040, .0050)], pm, 32), h), blob(.0070, lp, sub=3, rough=0, loc=h - up * .0030)]
    # start hut: little terracotta hip roof on four posts
    hut = []; tr = paint('#B9674C', rough=.55, coat=.1, var=.12); S = hip(0, 0, .112, .105, .052, .0, 1.10, tilt=.005); hut.append(shell(S, 48, 8, timber('wood_dark'), .006))
    for r in range(8):
        for i in range(4 * (13 - r)): q = (i + .5) / (4 * (13 - r)); v = r / 8; P0, P1 = V3(S(q, v)), V3(S(q, min(1, v + .16))); hut.append(bar(P0 + Vector((0, 0, .0045)), P1 + Vector((0, 0, .0030)), .0150 * (1 - .15 * v), .0045, tr, r=.0018, seg=2, name='tile'))
    hut += [box((.009, .009, .118), (sx * .074, sy * .074, 0), timber('wood_dark'), r=.002) for sx in (-1, 1) for sy in (-1, 1)] + [box((.21, .21, .012), (0, 0, -.012), clay('stone'), r=.004), blob(.007, tr, sub=3, rough=0, loc=(0, 0, .167)), blob(.0085, lamp('window_warm', night_glow=110), sub=2, rough=0, loc=(0, 0, .095))]
    rnd = random.Random(5); rk = [clay(c, var=.14, bump=.25, bump_scale=60) for c in ('#BBAA90', '#A89880', '#CBBCA3')]; hut.append(box((.186, .186, .235), (0, 0, -.247), clay('#8E8270'), r=.004)); rows = 8; rh = .0285      # the floor stands on a dry-stone base that goes down into the slope
    for r in range(rows):
        q = .0915 + .0016 * r; z = -.0125 - rh * (r + 1)
        for k in range(4):
            x = -q - .004
            while x < q - .006: w = min(rnd.uniform(.026, .052), q + .004 - x); w = q + .004 - x if q + .004 - x - w < .016 else w; o = box((w - .0022, .016, rh - .0022), (0, 0, 0), rk[rnd.randrange(3)], r=.0042, seg=2, name='stone'); o.matrix_world = Matrix.Rotation(k * math.pi / 2, 4, 'Z') @ Matrix.Translation((x + w / 2, -q + rnd.uniform(-.0015, .0015), z)); hut.append(o); x += w
    hut += railing([(-.030, -.097, 0), (.097, -.097, 0), (.097, .070, 0)], .046, timber('wood_dark'), .042, .0026, 2); M = Matrix.Translation(HUT - Vector((0, 0, .001))) @ Matrix.Rotation(HUTA, 4, 'Z'); bpy.context.view_layer.update()
    for o in hut: o.matrix_world = M @ o.matrix_world
    return bake([o for o in L + hut if o], 'luge-track')
def luge_cart(c='coral'):
    """sledge .072 long, heading +x, origin on the track"""
    L = []; bk = paint('#23252A', rough=.32, coat=.5); cl = paint(c, rough=.3, coat=.6); st = steel('#D2D6D9', rough=.22); rb = rubber(); R = []
    for i in range(29):
        t = i / 28; x = lerp(-.036, .038, t); w = .0195 * (1 - .10 * (1 - t) ** 3) * (1 - .55 * max(0, (t - .78) / .22) ** 2.2); z0 = .0050 + .008 * max(0, (t - .72) / .28) ** 2; h = .0115 + .0085 * max(0, (.30 - t) / .30) ** 1.4 + .0045 * math.sin(math.pi * max(0, (t - .55) / .45)); R.append([(x, w * a, z0 + h * b) for a, b in ((-.72, 0), (-.96, .22), (-1., .70), (-.90, 1.), (-.72, .93), (-.52, .52), (0, .44), (.52, .52), (.72, .93), (.90, 1.), (1., .70), (.96, .22), (.72, 0))])
    o = loft(R, bk, True, True, 'tub', 60); subsurf(o, 1); L.append(o); L += [box((.026, .023, .004), (-.012, 0, .0112), cl, r=.0018, seg=3), box((.004, .026, .015), (-.0335, 0, .0140), cl, r=.0018, seg=3, rot=(0, -.35, 0))]
    L += [at(cyl(.0062, .0050, m=rb, r=.0014, seg=32), (x, y + .0025, .0062), (math.pi / 2, 0, 0)) for x in (-.024, .022) for y in (-.0185, .0185)]; L += [tube([(.030, 0, .014), (.020, 0, .034), (.012, 0, .041)], .0017, st, seg=12), tube([(.0155, -.017, .0405), (.0125, -.0145, .0425), (.0125, -.006, .0395), (.0125, .006, .0395), (.0125, .0145, .0425), (.0155, .017, .0405)], .0015, st, seg=12)] + [rod((.0165, s * .0175, .0402), (.0105, s * .0145, .0432), .0021, rb, seg=12) for s in (-1, 1)]; return bake(L, f'luge-cart-{c}')
def ride_luge(cart, s, side=.028):
    """s = 0 at the hut .. 1 at the beach, side = distance right of the middle (the divider runs there); keyframe-friendly"""
    x = max(0, min(1, s)) * (len(LUGE) - 2); i = int(x); d = (LUGE[i + 1] - LUGE[i]); cart.location = lane(i, side).lerp(lane(i + 1, side), x - i) + Vector((0, 0, .0022)); cart.rotation_euler = (-math.atan(lerp(LK[i], LK[i + 1], x - i) * .34), -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x)); return cart

# ---------- beach life
def boulders(G):
    rnd = random.Random(12); m = [mat(f'rock-{c}', c, rough=.88, bump=.5, bump_scale=26, ao=.7, ao_dist=.05, spec=.2) for c in ('#B99A78', '#A58A70', '#C9AE8C')]; L = []
    for cx, cy, n, sx, sy in ((-1.675, -.63, 20, .042, .085), (-1.47, .935, 13, .13, .018), (-1.69, .74, 6, .022, .06), (-.27, -.61, 26, .085, .075), (1.800, .10, 15, .022, .16), (-1.74, .42, 14, .04, .13)):
        for i in range(n): x, y = cx + rnd.gauss(0, sx), cy + rnd.gauss(0, sy); r = rnd.uniform(.016, .042) * (1.15 if i < 6 else .85); L.append(at(blob(r, m[i % 3], seed=i * 1.7 + cx, sub=3 if r > .027 else 2, rough=.30, freq=1.2, squash=(1, rnd.uniform(.7, 1), rnd.uniform(.55, .8))), (x, y, max(-.02, G.z(x, y)) + r * .22), (rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(0, 6))))
    return bake(L, 'boulders')
def sail_tent():
    """white tensile canopy of the beach club"""
    wh = cloth('#F6F2E8', rough=.7, sss=.25); st = paint('white'); C = [(-.15, -.09, .085), (.15, -.09, .085), (.15, .09, .085), (-.15, .09, .085)]; pk = [(-.075, 0, .150), (.075, 0, .150)]; G_ = []
    for j in range(25):
        y = lerp(-.09, .09, j / 24); row = []
        for i in range(49):
            x = lerp(-.15, .15, i / 48); v = abs(y) / .09; ed = 1 - .16 * math.sin(math.pi * i / 48) ; hh = .085 + sum(.062 * math.exp(-((math.hypot(x - a, y * .9)) / .040) ** 1.1) for a in (-.075, .075)) - .012 * math.sin(math.pi * i / 48) * v; row.append((x * (1 - .10 * math.sin(math.pi * j / 24)), y * ed, hh))
        G_.append(row)
    o = loft(G_, wh, False, False, 'sail', 80); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0018; L = [o]; edge = G_[0] + [r[-1] for r in G_[1:]] + G_[-1][::-1][1:] + [r[0] for r in G_[::-1][1:-1]]; L.append(tube(edge, .0022, st, cyclic=True, smooth_path=False, seg=8)); L += [rod((a, 0, 0), (a, 0, .168), .0035, st, seg=16) for a in (-.075, .075)] + [cyl(.012, .006, (a, 0, .150), st, r=.002, seg=32) for a in (-.075, .075)]
    for x, y, z in C: L += [rod((x * 1.04, y * 1.06, 0), (x, y, z), .0030, st, seg=14), rod((x * 1.30, y * 1.45, 0), (x, y, z), .0008, st, seg=6)]
    return bake(L, 'beach-sail')
def volleyball(G, x0, y0, rz):
    """court at (x0, y0), turned by rz; the blue tape lies on the sand"""
    c_, s_ = math.cos(rz), math.sin(rz); zz = lambda x, y: G.z(x0 + x * c_ - y * s_, y0 + x * s_ + y * c_) - G.z(x0, y0); L = []; st = paint('mustard'); nt = cloth('#F4F1E8'); L += [rod((0, s * .115, -.01), (0, s * .115, .088), .0032, st, seg=16) for s in (-1, 1)] + [tube([(0, y, z - .0035 * (1 - (y / .115) ** 2)) for y in [lerp(-.115, .115, k / 12) for k in range(13)]], .0014, nt, smooth_path=False, seg=8) for z in (.084, .052)]
    L += [rod((0, y, .052 - .0035 * (1 - (y / .115) ** 2)), (0, y, .084 - .0035 * (1 - (y / .115) ** 2)), .0004, nt, seg=5) for y in [lerp(-.115, .115, k / 30) for k in range(1, 30)]] + [tube([(0, y, z - .0035 * (1 - (y / .115) ** 2)) for y in [lerp(-.115, .115, k / 12) for k in range(13)]], .0004, nt, smooth_path=False, seg=5) for z in (.058, .064, .070, .076)]; bl = paint('#5DA7D0'); q = [(.17, -.13), (-.17, -.13), (-.17, .13), (.17, .13)]
    tp = resample([(x, y, 0) for x, y in q], .010, True); L.append(sweep([(p.x, p.y, max(zz(p.x + a, p.y + b) for a, b in ((0, 0), (.004, 0), (-.004, 0), (0, .004), (0, -.004))) + .0012) for p in tp], rrect(.0050, .0014, .0005, 1), bl, closed=True, name='tape')); bz = zz(.06, -.05) + .0100; L += [cyl(.0030, .006, (x, y, zz(x, y) - .002), bl, r=.001, seg=16) for x, y in q]; L.append(blob(.0105, paint('white'), sub=3, rough=0, loc=(.06, -.05, bz))); L += [at(lathe([(.0104 + .0005 * math.cos(a), .0005 * math.sin(a)) for a in [k / 6 * TAU for k in range(6)]], bl, 40), (.06, -.05, bz), r) for r in ((0, 0, 0), (1.2, 0, 0), (1.2, 0, 2.1))]; b = bake(L, 'volleyball'); b.location = (x0, y0, G.z(x0, y0)); b.rotation_euler.z = rz; return b
def guard_chair():
    wh = paint('white', rough=.45); rd = paint('red', rough=.4); L = [bar((sx * .030, sy * .030, 0), (sx * .019, sy * .019, .105), .0055, .0055, wh, r=.0015) for sx in (-1, 1) for sy in (-1, 1)]; L += [box((.046, .046, .005), (0, 0, .070), wh, r=.0015), box((.034, .004, .030), (0, .020, .074), rd, r=.0015), box((.034, .026, .004), (0, .006, .086), rd, r=.0012)] + [bar((-.027 + .0002 * k, -.028 + .0016 * k, .012 * (k + 1)), (.027 - .0002 * k, -.028 + .0016 * k, .012 * (k + 1)), .004, .004, wh, r=.001) for k in range(5)]
    for sd in (-1, 1): L.append(prism([(0, 0), (.056, 0), (.056, .003), (0, .003)], .062, rd if sd < 0 else wh, r=.001)); L[-1].matrix_world = Matrix.Translation((0, .031, .122)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ (Matrix.Rotation(-.36, 4, 'Z') if sd > 0 else Matrix.Rotation(math.pi + .36, 4, 'Z'))
    L.append(bar((0, -.031, .124), (0, .031, .124), .005, .005, wh, r=.001)); return bake(L, 'guard-chair')
def buoys(P, n=46):
    """swim line, floats at z = 0"""
    Q = resample(spline(P, 12), .035); L = [tube(Q, .0012, cloth('#D8C8A0'), smooth_path=False, seg=6)]; b = paint('#3E77B0', rough=.35); y = paint('butter', rough=.35)
    for i, p in enumerate(Q[1:-1]): L.append(at(blob(.0072 if i % 8 else .0125, b if i % 8 else y, sub=3, rough=0), p + Vector((0, 0, .001)), (0, 0, 0), (1.25, .8, .8) if i % 8 else (1, 1, 1)))
    return bake(L, 'swim-buoys')

def festoon(runs, h=.205, z=.082):
    """string lights. A run is a list of points: (x, y) = a thin pole on the terrace, (x, y, z) = a hook on something that is already there"""
    L = []; wd = timber('#7C5638', var=.08); wr = rubber(); bl = lamp('window_warm', glow_k=.9, night_glow=30)
    for P in runs:
        for q in P:
            if len(q) == 2: x, y = q; L += [rod((x, y, z), (x, y, z + h), .0034, wd, seg=16), cyl(.009, .008, (x, y, z), clay('concrete'), r=.002, seg=32), blob(.0048, wd, sub=2, rough=0, loc=(x, y, z + h))]
        T = [V3((*q, z + h - .004)) if len(q) == 2 else V3(q) for q in P]
        for a, b in zip(T, T[1:]):
            Q = resample(span_(a, b, .105 * (b - a).length), .026); L.append(tube(Q, .0009, wr, smooth_path=False, seg=6)); L += [q for p in Q[1:-1] for q in (cyl(.0020, .0045, p - Vector((0, 0, .0050)), wr, r=.0005, seg=12), at(blob(.0042, bl, sub=2, rough=0), p - Vector((0, 0, .0088)), (0, 0, 0), (1, 1, 1.2)))]
    return bake(L, 'string-lights')
def path_lights(G, P):
    """low bollards: timber post, warm band, hat"""
    L = []; wd = timber('#6E5138', var=.14); hat = paint('#3B3E45', rough=.4); bl = lamp('window_warm', glow_k=.45, night_glow=450)
    for x, y in P:
        z = G.z(x, y)
        if z < .010: continue
        L += [lathe([(0, 0), (.0050, 0), (.0046, .0225), (0, .0225)], wd, 20, (x, y, z - .004)), lathe([(0, .0220), (.0040, .0220), (.0040, .0285), (0, .0285)], bl, 20, (x, y, z - .004)), lathe([(0, .0278), (.0074, .0278), (.0078, .0290), (.0060, .0312), (.0018, .0330), (0, .0332)], hat, 24, (x, y, z - .004))]
    return bake(L, 'path-lights')
def span_(a, b, sag, n=30): a, b = V3(a), V3(b); return [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
def grass_tufts(G, n=1500):
    """loose blades where the grass mask is on: thick in the turf, thinning out into single tufts on the sand"""
    rnd = random.Random(17); Ps = [[], [], []]; ms = [leafy('#87965A', var=.20), leafy('#A3A263', var=.20), leafy('#6F8450', var=.20)]; tries = 0
    while n and tries < 60000:
        tries += 1; i, j = rnd.randrange(8, G.Z.shape[1] - 8), rnd.randrange(8, G.Z.shape[0] - 8); g = G.G[j, i]
        if g < .06 or rnd.random() > .10 + .90 * g or G.track[j, i] < .086: continue
        x, y = float(G.x[i]) + rnd.uniform(-.006, .006), float(G.y[j]) + rnd.uniform(-.006, .006); v = Vector((x - HUT.x, y - HUT.y, 0)); v.rotate(Euler((0, 0, -HUTA)))
        if max(abs(v.x), abs(v.y)) < .112: continue
        n -= 1; z = G.z(x, y) - .001; big = rnd.uniform(.75, 1.2) * (.8 + .3 * g); P = Ps[rnd.choices((0, 1, 2), (5, 4, 3))[0]]
        for k in range(rnd.randint(4, 7) if g > .4 else rnd.randint(3, 5)): a = rnd.uniform(0, TAU); l = rnd.uniform(.009, .019) * big; d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); b = Vector((x, y, z)) + d * rnd.uniform(0, .005); P.append([(b + d * l * .55 * t * t + Vector((0, 0, l * t * (1 - .25 * t))) - s * .0013 * (1 - t * .85), b + d * l * .55 * t * t + Vector((0, 0, l * t * (1 - .25 * t))) + s * .0013 * (1 - t * .85)) for t in (0, .5, 1)])
    return bake([strips(P, m, 'grass') for P, m in zip(Ps, ms)], 'grass-tufts')
PALMS = [(-1.64, -.66, .9), (-1.255, -.53, 1.1), (-.84, -.76, 1.), (-.60, -.70, 1.15), (-.48, -.62, .85), (-1.62, .33, 1.), (-1.05, .27, .85), (-.10, .30, 1.1), (.02, .36, 1.25), (.26, .14, 1.), (.32, .62, 1.2), (.46, .74, 1.), (.72, .84, 1.25), (1.02, .86, 1.05), (1.36, .80, 1.2), (1.62, .52, 1.), (1.66, .36, 1.15), (.34, -.12, .95), (1.615, -.215, 1.), (-.32, .72, 1.1), (-.05, .80, .95)]      # (x, y, relative size); z from Land().z(x, y)
PART = os.environ.get('PART', '')
def build():
    G = Land(); O = [G.build()]; on = lambda o, x, y, dz=0.: (setattr(o, 'location', (x, y, G.z(x, y) + dz)), o)[1]
    p0, p1 = (-.745, -.565), (-.545, .285); O.append(bridge((*p0, G.z(*p0) + .010), (*p1, G.z(*p1) + .010)))
    HA, HB, aA, aB, TA, TB = .72, .62, .080, .075, (-1.462, -.650), (-1.052, -.678); a = lookout(HA, aA, 'lookout-tall'); b = lookout(HB, aB, 'lookout-short'); on(a, *TA); on(b, *TB); a.rotation_euler.z = .06; b.rotation_euler.z = -.05; O += [a, b]
    # footbridge between the two upper decks
    A_, B_ = Vector((TA[0] + aA * 1.10, TA[1] + .008, a.location.z + HA * .56)), Vector((TB[0] - aB * 1.10, TB[1] + .002, b.location.z + HB * .56)); d = (B_ - A_); s = d.cross(Vector((0, 0, 1))).normalized(); wd = timber('#8A4F38', var=.16); rd = timber('#9C4A38', var=.08); n = int(d.length / .0095); L = [at(box((.0082, .046, .004), m=wd, r=.001, seg=1), A_.lerp(B_, i / n), (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x))) for i in range(n + 1)]
    for k in (-1, 1): L.append(bar(A_ + s * k * .022, B_ + s * k * .022, .005, .009, rd, r=.0015)); L.append(bar(A_ + s * k * .022 + Vector((0, 0, .036)), B_ + s * k * .022 + Vector((0, 0, .036)), .004, .004, rd, r=.001)); L += [rod(A_.lerp(B_, t) + s * k * .022, A_.lerp(B_, t) + s * k * .022 + Vector((0, 0, .036)), .0013, rd, seg=8) for t in [i / 7 for i in range(8)]]
    O.append(bake(L, 'lookout-link'))
    zt = .082; O += terrace(zt); bar_ = pool_bar(); bar_.location = (1.04, .460, zt); bar_.rotation_euler.z = -.32; O.append(bar_); O += [cafe_set(1.455, .235, zt, 1), cafe_set(1.470, .432, zt, 2), cafe_set(.560, .275, zt, 3)]
    bpy.context.view_layer.update(); hook = lambda x, y: tuple(bar_.matrix_world @ Vector((x, y, .148))); hk = [hook(-.340, .10), hook(.340, .19)]; O.append(festoon([[(.488, -.11), (.500, .03), (.480, .355), hk[0]], [hk[1], (1.500, .552), (1.560, .335), (1.535, .02), (1.455, -.205)]]))
    st_ = steel('#6F767E', rough=.45); O.append(bake([q for sd, y, p in ((-1, .10, hk[0]), (1, .19, hk[1])) for q in (rod(bar_.matrix_world @ Vector((sd * .285, y, .150)), p, .0014, st_, seg=8), blob(.0024, st_, sub=2, rough=0, loc=p))], 'light-hooks'))
    ln = lounger('teal'); l2 = lounger('coral'); u1 = umbrella('#E59A95', 'white', .090, .155, 8, light=75); u2 = umbrella('#C89A72', '#C89A72', .086, .150, 8)
    # poolside loungers along the front, striped parasols and loungers down the beach
    for i, x in enumerate((.70, .80, .97, 1.07, 1.24, 1.34)): c = ln.copy(); link(c); y = -.302 + (.022, .004, 0, 0, .006, .026)[i]; c.location = (x, y, zt); c.rotation_euler = (0, 0, math.pi + (.0, .0, 0, 0, .1, .16)[i]); O.append(c) if inside(TER, x, y) > .02 else retire(c)
    spots = [(-.02, .175, .25), (.17, .055, -.2), (.325, -.10, -.55), (-.27, .245, .1), (-1.30, .266, .15)]
    for i, (x, y, r) in enumerate(spots): c = u1.copy(); link(c); c.location = (x, y, G.z(x, y) - .003); c.rotation_euler = (.06 * (-1) ** i, .05, r); O.append(c); off = [Vector((math.cos(r) * k, math.sin(r) * k, 0)) for k in (-.050, .050)]; O += [(link(q := (ln if (i + j) % 2 else l2).copy()), setattr(q, 'location', (x + v.x, y + v.y - .005, G.z(x + v.x, y + v.y - .005) - .002)), setattr(q, 'rotation_euler', (0, 0, r)), q)[3] for j, v in enumerate(off)]
    # at the narrow end two loungers lie head to head along the shore, one parasol between them
    for src, x, y, r in ((u1, 1.680, .072, .4), (l2, 1.668, -.058, -.06), (ln, 1.688, .205, math.pi - .05)): c = src.copy(); link(c); c.location = (x, y, G.z(x, y) - .002); c.rotation_euler = (0, 0, r); O.append(c)
    for q in (ln, l2, u1, u2): retire(q)
    O.append(on(sail_tent(), .20, .52)); O[-1].rotation_euler.z = -.25; O.append(volleyball(G, -.165, .538, .5)); O.append(on(guard_chair(), -1.120, .226, -.003)); O.append(luge_track())
    for c, s in (('coral', .22), ('butter', .47), ('sky', .81)): O.append(ride_luge(luge_cart(c), s))
    O.append(path_lights(G, [(-.400, .300), (-.345, .345), (-.13, .320), (.05, .245), (.20, .185), (.33, .070), (.40, -.055), (-1.00, .222), (-.86, .236), (-.70, .245), (-1.46, .335), (.62, -.355), (.80, -.430), (1.02, -.445), (1.24, -.435), (1.44, -.345), (1.665, .335), (-.78, .865), (-.32, .845), (.10, .805), (.42, .86), (-1.215, -.535), (-.95, -.520), (-.50, -.545), (-1.20, -.805), (-.80, -.800), (-.55, -.745), (-.385, -.640)]))
    O.append(grass_tufts(G)); O.append(boulders(G)); rnd = random.Random(6); src = [shrub(.050, c, i) for i, c in enumerate(('leaf', 'leaf_lime', 'sage'))]; sh = []
    for x, y, k in [(-.850, -.545, 5), (-.61, -.62, 5), (-1.60, -.71, 4), (-1.255, -.755, 6), (-.86, -.76, 6), (-.46, -.66, 5), (-1.20, -.60, 4), (-.44, .36, 4), (-.66, .30, 3), (-.90, .84, 5), (-.50, .82, 5), (-1.66, .55, 3), (.36, .40, 4), (.60, .72, 4), (1.10, .86, 5), (1.52, .70, 4), (1.67, .30, 3), (.38, .16, 3), (.05, .82, 4), (-1.24, .62, 4), (-1.30, .60, 2), (-1.40, .895, 4), (-1.60, .80, 3)]:
        for j in range(k):
            px, py = x + rnd.gauss(0, .032), y + rnd.gauss(0, .020); clear = float(G.track[int((py - G.y[0]) / G.dx), int((px - G.x[0]) / G.dx)]); c = rnd.choice(src).copy(); link(c)
            if clear < .128 or (V3((px, py, 0)) - V3((HUT.x, HUT.y, 0))).length < .165: retire(c); continue      # nothing grows through the track
            c.location = (px, py, G.z(px, py) + .006); c.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); c.scale = (rnd.uniform(.55, 1.05),) * 3; sh.append(c)
    [retire(q) for q in src]; O += sh; O.append(buoys([(-.30, -.52, 0), (.05, -.46, 0), (.35, -.55, 0), (.62, -.68, 0)])); return O
REVIEW = dict(views=((0, 24), (38, 28), (-40, 26), (160, 30), (0, 72)), close=[(-22, 11, .20, (.33, .33, .28)), (-16, 11, .22, (.755, .64, .27)), (30, 16, .20, (.13, .25, .55)), (-18, 26, .24, (.22, .80, .40)), (24, 16, .20, (.52, .55, .15))])
if PART == 'draft': REVIEW = dict(REVIEW, views=((0, 24), (0, 72)), res=(800, 600), samples=20, night=False)
