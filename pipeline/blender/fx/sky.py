"""Real sky around the miniature city.

    import assemble as A; from fx import sky
    A.sun(kind); A.table(kind)          # as before
    sky.apply(kind)                     # backdrop='paper': the camera still sees the flat paper, everything shiny sees a real sky
    sky.apply(kind, 'sky')              # the camera sees the sky too, in the colours of the film
    sky.track(first, last)              # only for 'sky' and a moving camera, after the camera has its keys: keeps the sky's horizon on the far edge of the sea

For the portrait film, daylight() and portrait() use the environments below
for fill and reflections. The camera sees the volumes in fx/skies.py.

One Poly Haven sky per light (hdri/README.md). It is read once, its own sun disc is taken out (the soft SUN lamp is the sun), it is turned and
bent until its bright side is where the lamp stands, and then it is split by ray type:
    light   small, blurred, lower half = warm bounce     -> soft light without noise
    mirror  full 2K, the photograph's clouds, the film's blue between them   -> glass, sea, glaze, enamel
    screen  flat paper, or the film-coloured sky          -> camera (and through clear glass)
Calling apply() again is safe; it starts from the lamps' original strength every time."""
import bpy, math, os, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HDRI = os.path.join(os.path.dirname(HERE), 'hdri')
PAPER = {'day': '#FFC21A', 'dawn': '#FF7E5A', 'night': '#0B1557'}
LUMA = np.array([.2126, .7152, .0722], 'f4')
"""clip   = brightest value kept (takes the sun out)      light/mirror = strength for diffuse / shiny rays      sat = colour of (light, mirror)
   fill   = what is left of assemble.sun()'s three soft boxes (they no longer show up as white rectangles in glass)      key = strength of the SUN lamp
   bounce = colour and strength of the light coming up from below
   again  = how often the sky repeats around the mirror picture. A wall of the model only reflects a few degrees of sky; with small clouds (the same size as in the painted sky) it catches whole ones, and the copies put a lit cloud bank behind the bay. The copies away from the sun lose their glare
   park   = slides the clouds opposite the sun sideways (part of a full turn) so the merlion's bay catches some; the sun side stays put
   cloud  = extra brightness of the clouds in reflections      cap = brightest value of the clouds away from the sun
   lift   = least strength of the film's sky colours in reflections. The photograph's own blue is so deep that water reflecting it turns into a dark hole; None = keep the photograph's
   open   = elevations where clouds fade in and out again, in reflections. Far clouds near the horizon are tiny, and a swell repeats them as rows of pale patches; clouds straight overhead turn the sea grey for a camera that looks down      soft = blur of the cloud edges, pixels
   shine  = extra light in the clouds high above the city. White glaze only mirrors 4 % of what it sees, so an ordinary cloud is invisible in it; these give the merlion and the domes a broad soft sheen.
   cast   = tint of the soft light only
   film   = (how far reflections lean to the film's own sky colours, how much light and dark is kept; below 1 = no black clouds in the water, above 1 = more modelling in the clouds); hues = other colours for that
   swing  = degrees the bright side is moved off the lamp towards the north, so the blue-hour glow lies behind the city and on the sea (its spread still covers the moon)"""
LOOK = {
    'day':   dict(file='kloofendal_48d_partly_cloudy_puresky_2k.hdr', sun=(.5947, 47.9), clip=5., light=1.25, mirror=1.65, sat=(.85, 1.45), cast=(1.07, 1.01, .90), tint=(.88, 1.07, 1.0), fill=.6, key=.95, again=3, park=.066, cloud=.25, cap=1.45, shine=1.5, skip=9, film=(.85, 1.1), lift=1.4, open=(15, 32, 64, 78), soft=6, hues=[(0, '#BFEFF2'), (10, '#7FD8F0'), (24, '#4CC3EA'), (48, '#1C97DE'), (90, '#1172C8')], bounce=((1., .86, .66), .75)),
    'dawn':  dict(file='belfast_sunset_puresky_2k.hdr', sun=(.6045, 5.3), clip=6., light=.36, mirror=.46, sat=(1.1, 1.1), cast=(.82, .93, 1.2), tint=(1., .96, 1.05), fill=.5, key=1.15, film=(.7, .6), lift=1.8, hues=[(0, '#FFC79A'), (9, '#FFB3A6'), (20, '#C6ABE4'), (36, '#8FB0F0'), (90, '#6F9BE8')], bounce=((1., .66, .46), .5)),
    'night': dict(file='syferfontein_0d_clear_puresky_2k.hdr', sun=(.6069, 3.2), clip=3., light=.15, mirror=.36, sat=(1.15, 1.2), tint=(.86, .98, 1.06), fill=1., key=1., film=(.6, .7), hues=[(0, '#4A6EB8'), (8, '#30559F'), (24, '#1B3B7E'), (50, '#0E235C'), (90, '#081540')], swing=-40, bounce=((.16, .10, .34), .18)),
}
def lin(h): v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return np.array([c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v])
def unview(c):
    """scene colour that the 'Khronos PBR Neutral' view turns into c, so the paper on screen is the real paper colour. Colours the view cannot reach get a hair darker instead of paler"""
    c0 = np.asarray(c, float); s = .76; d = 1 - s
    for top in np.arange(.955, .70, -.005):
        c = c0 * min(1, top / c0.max()); p = c.max()
        if p > s: q = d * d / (1 - p) - d + s; f = .15 * (q - p) + 1; c = (c + (1 / f - 1) * p) * f * q / p
        m = c.min(); c = c + (.04 if m >= .04 else (lambda x: x - 6.25 * x * x)(math.sqrt(max(m, 0) / 6.25)))
        if m >= 0: break
    return np.clip(c, 0, None)

# ---------- reading and grading
_raw = {}
def read(name):
    """HDR file -> (height, width, 3), top row = zenith"""
    if name not in _raw:
        i = bpy.data.images.load(os.path.join(HDRI, name)); w, h = i.size; a = np.empty(w * h * 4, 'f4'); i.pixels.foreach_get(a); bpy.data.images.remove(i); _raw[name] = a.reshape(h, w, 4)[::-1, :, :3].copy()
    return _raw[name]
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def sat(a, k, tint=(1, 1, 1)): l = (a @ LUMA)[..., None]; return np.clip(l + (a - l) * k, 0, None) * np.asarray(tint, 'f4')
def blur(a, r):
    """box blur three times; wraps around left and right, stops at the poles"""
    for _ in range(3):
        for ax, md in ((1, 'wrap'), (0, 'edge')): p = np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in range(3)], mode=md); c = np.cumsum(p, ax, dtype='f8'); n = 2 * r + 1; a = ((np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) / n).astype('f4')
    return a
def puffs(up):
    """0 = blue sky, 1 = cloud (or the glare around the sun)"""
    return step(.36, .80, up[..., 0] / np.maximum(up[..., 2], 1e-4))[..., None]
def height(h): return (np.arange(h)[::-1] + .5) / h * 90      # elevation of every row, top row = zenith
def shrink(a, k): h, w, _ = a.shape; return a.reshape(h // k, k, w // k, k, 3).mean((1, 3))
def bend(up, src, dst, skip=0):
    """slides elevations so that src degrees lands on dst degrees; the zenith stays, the lowest 'skip' degrees (a crowded strip of far clouds) are left out"""
    o = skip / 90; s, x = (src / 90 - o) / (1 - o), dst / 90; k = min(max(s * (1 - x) / (x * (1 - s)), .5), 2.8); h = len(up); e = (np.arange(h)[::-1] + .5) / h; q = o + (1 - o) * k * e / (1 + (k - 1) * e); row = (1 - q) * h - .5; i = np.clip(np.floor(row).astype(int), 0, h - 2); f = np.clip(row - i, 0, 1)[:, None, None].astype('f4'); return up[i] * (1 - f) + up[i + 1] * f
def again(up, q):
    n = q.get('again', 1); b = q.get('cloud', 0)
    if b: up = up * (1 + b * puffs(up))
    if n == 1: return up
    w = up.shape[1]; k = w // n; x = (np.arange(k) + .5) * w / k - .5; i = np.floor(x).astype(int); f = (x - i)[None, :, None].astype('f4'); up = (np.roll(up, 1, 1) + up * 2 + np.roll(up, -1, 1)) / 4; c = up[:, i % w] * (1 - f) + up[:, (i + 1) % w] * f      # one small copy; its bright side sits in column at * k
    out = np.roll(np.concatenate([c] + [np.minimum(c, q.get('cap', 1.9))] * (n - 1), 1), int(q['at'] * n * k) - int(q['at'] * k), 1); W = n * k; x = np.arange(W); far = np.abs((x / W - q['at'] + .5) % 1 - .5)      # far = turns away from the sun
    x = x - q.get('park', 0) * W * step(.10, .30, far); i = np.floor(x).astype(int); f = (x - i)[None, :, None].astype('f4'); return out[:, i % W] * (1 - f) + out[:, (i + 1) % W] * f
def image(name, a):
    """numpy (top row first) -> float image. Always a new datablock when the pixels differ: Cycles keeps the old picture on the GPU if one is overwritten (kit renders with persistent data)"""
    a = a.astype('f4'); h, w, _ = a.shape; name = f'{name}-{hashlib.md5(a.tobytes()).hexdigest()[:8]}'; i = bpy.data.images.get(name)
    if not i: i = bpy.data.images.new(name, w, h, float_buffer=True); i.pixels.foreach_set(np.dstack([a, np.ones((h, w), 'f4')])[::-1].ravel()); i.update()
    return i

# ---------- scene
def lamps():
    """(the SUN lamp, the big soft boxes of assemble.sun). Small lamps that travel with a piece are left alone"""
    L = [o for o in bpy.context.scene.objects if o.type == 'LIGHT' and not o.get('retired')]; return next((o for o in L if o.data.type == 'SUN'), None), [o for o in L if o.data.type == 'AREA' and o.data.size > 8]
def toward(o):
    """compass direction and elevation (degrees) of the place a lamp shines from"""
    from mathutils import Vector; d = o.rotation_euler.to_matrix() @ Vector((0, 0, 1)); return math.degrees(math.atan2(d.y, d.x)), math.degrees(math.asin(max(-1, min(1, d.z))))
def paper_sheet(c):
    """assemble.table() if it is there, with the paper colour corrected; shiny things look past it into the sky"""
    o = next((o for o in bpy.context.scene.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('table') and not o.get('retired')), None)
    if o:
        for n in o.data.materials[0].node_tree.nodes:
            if n.type == 'EMISSION': n.inputs[0].default_value = (*c, 1)
        o.visible_glossy = False
    return o
def apply(kind, backdrop='paper', **change):
    """change = any value of LOOK[kind] for this call only"""
    q = {**LOOK[kind], **change}; s = bpy.context.scene; key, boxes = lamps(); az, el = toward(key) if key else (-144., 27.)
    for o, k in [(key, q['key'])] * bool(key) + [(o, q['fill']) for o in boxes]:
        if 'full' not in o: o['full'] = o.data.energy
        o.data.energy = o['full'] * k; o.visible_glossy = o == key
    h, w, _ = read(q['file']).shape; full = read(q['file'])[:h // 2]; up = np.minimum(full, q['clip']); su, se = q['sun']
    # Blender finds compass direction az at u = 1/2 - az / 360: turn the picture until its bright side stands behind the lamp
    q['at'] = (.5 - (az + q.get('swing', 0)) / 360) % 1; up = np.roll(up, int(round((q['at'] - su) * w)), 1); warped = bend(up, se, el if kind != 'night' else se, q.get('skip', 0)); m = float((warped @ LUMA).mean())
    glass = again(warped, q); e = height(h // 2)[:, None, None]; cl = None
    if q.get('open'): a, b, c, d = q['open']; cl = blur(puffs(glass) * step(a, b, e) * (1 - step(c, d, e)), q.get('soft', 4)); glass = glass * (1 + q.get('shine', 0) * step(42, 58, e) * cl)
    mirror = filmed(sat(glass, q['sat'][1], q['tint']), q.get('hues') or SCREEN[kind]['field'], *q.get('film', (0, 1)), q.get('lift'), cl) * q['mirror']; mirror = np.concatenate([mirror, blur(mirror[::-1], 5) * .85]); g, gk = q['bounce']
    small = blur(shrink(sat(warped, q['sat'][0], q['tint']), 8), 3) * (q['light'] / m * .6); low = np.broadcast_to(np.asarray(g, 'f4') * gk * .6, small.shape); light = blur(np.concatenate([small * np.asarray(q.get('cast', (1, 1, 1)), 'f4'), low]), 2)
    c = unview(lin(PAPER.get(kind, '#FFFFFF'))); sheet = paper_sheet(c)
    if sheet: sheet.hide_render = backdrop == 'sky'
    wd = bpy.data.worlds.new('sky'); s.world = wd; wd.use_nodes = True; t = wd.node_tree; N, K = t.nodes, t.links; N.clear(); new = lambda kind, name=None: (lambda n: (setattr(n, 'name', name) if name else None, n)[1])(N.new('ShaderNode' + kind))
    out = new('OutputWorld'); lp = new('LightPath')
    def bg(col, name): b = new('Background', name); K.new(col, b.inputs[0]) if hasattr(col, 'links') else setattr(b.inputs[0], 'default_value', col); return b.outputs[0]
    def env(a, name): e = new('TexEnvironment', name); e.image = image(f'sky-{name}', a); return e.outputs[0]
    def pick(f, a, b): m = new('MixShader'); K.new(f, m.inputs[0]); K.new(a, m.inputs[1]); K.new(b, m.inputs[2]); return m.outputs[0]
    q['level'] = float((mirror[:h // 2] @ LUMA).mean()); wd['mirror level'] = q['level']; wd['light level'] = float((small @ LUMA).mean())
    x = pick(lp.outputs['Is Glossy Ray'], bg(env(light, 'light'), 'light'), bg(env(mirror, 'mirror'), 'mirror')); seen = new('Math'); seen.operation = 'MAXIMUM'; K.new(lp.outputs['Is Camera Ray'], seen.inputs[0]); K.new(lp.outputs['Is Transmission Ray'], seen.inputs[1])
    res = bg((*c, 1), 'paper') if backdrop == 'paper' else bg(screen(t, full, q, kind), 'screen'); K.new(pick(seen.outputs[0], x, res), out.inputs[0]); wd.cycles.sampling_method = 'NONE'      # nothing small and bright left in it: no need to aim rays at it
    if backdrop == 'sky' and s.camera: aim()
    return wd

# ---------- the sky the camera sees: the photograph gives the shapes, the film gives the colours
def ramp(e, stops):
    """colour by elevation, eased between the stops so no line shows"""
    c = lin(stops[0][1])[None, :] * np.ones((len(e), 3))
    for (a, _), (b, h) in zip(stops, stops[1:]): c = c + (lin(h) - c) * step(a, b, e)[:, None]
    return c[:, None].astype('f4')
SCREEN = {      # field = sky by elevation, puff = (shaded, lit) cloud, open = elevations where clouds fade in (clear light above the sea), low = what lies below the horizon
    'day':   dict(field=[(0, '#A6E8EC'), (12, '#4CC3EA'), (34, '#1C97DE'), (90, '#1172C8')], puff=('#F7DDCB', '#FFFBF2'), open=(1, 11), low='#1FA3B8', wide=3, turn=.62),
    'gold':  dict(field=[(0, '#FFC21A'), (90, '#FFC21A')], puff=('#FFD98A', '#FFF6E0'), low='#FFC21A', wide=3, turn=.62),
    'dawn':  dict(field=[(0, '#FFB45A'), (6, '#FF8E55'), (15, '#FF7E5A'), (34, '#F0708A'), (62, '#9A6FD0'), (90, '#5B62C8')], shade='#D4568C', glow='#FFE9B4', low='#E0705A', wide=2, turn=.50),
    'night': dict(field=[(0, '#3345A0'), (6, '#1E2F8A'), (20, '#111F6E'), (46, '#0B1557'), (90, '#070D3C')], glow='#F08A72', low='#0B1557', wide=2, turn=.52) }
def filmed(a, stops, k, soft, lift=None, m=None):
    """pulls reflections towards the painted sky of the film: k = how much, soft = contrast. The average hardly changes, and that matters: rough surfaces (leaves, roofs) only see the average, and if it is too bright they turn milky.
    With lift no part of the sky is darker than the film's own colours at that strength, so water never reflects a dark hole. m = cloud mask: the clouds stay the photograph's, the clear sky between them gets the film's blue"""
    if not k and soft == 1: return a
    h = len(a); l = np.maximum(a @ LUMA, 1e-3)[..., None]; mid = float(l.mean()); f = ramp((np.arange(h)[::-1] + .5) / h * 90, stops); v = mid * (l / mid) ** soft; own = a * (v / l)
    if m is None: own = own * (1 - k) + f / np.maximum(f @ LUMA, .02)[..., None] * v * k; return ((own ** 3 + (f * lift) ** 3) ** (1 / 3) if lift else own).astype('f4')
    return (own * m + (own * (1 - k) + f * lift * k) * (1 - m)).astype('f4')
def painted(up, kind):
    """top row = zenith, bottom row = 30 degrees under the horizon"""
    P = SCREEN[kind]; h, w, _ = up.shape; e = (np.arange(h)[::-1] + .5) / h * 90; l = up @ LUMA; f = ramp(e, P['field'])
    if 'puff' in P:      # tops white, bases softly shaded: the photograph's own light, its local contrast, and 'is there more cloud above or below me'
        m = puffs(up); m = m * step(*P.get('open', (0, 1)), e)[:, None, None]; d = h // 26; b = blur(m, h // 42); rim = np.concatenate([b[d:], b[-1:].repeat(d, 0)]) - np.concatenate([b[:1].repeat(d, 0), b[:-d]]); loc = l[..., None] / np.maximum(blur(l[..., None], h // 13), .05)
        sh = np.clip(.42 + .30 * step(.35, 1.5, l)[..., None] + 1.1 * (loc - 1) + .75 * rim, 0, 1); a, b = (unview(lin(c)) for c in P['puff']); c = f * (1 - m) + (a * (1 - sh) + b * sh) * m
    elif kind == 'dawn': loc = l / np.maximum(blur(l[..., None], 40)[..., 0], .05); g = step(2, 26, l)[..., None]; gc = lin('#FFB060') * (1 - g) + lin(P['glow']) * g; g = step(1.5, 6, l)[..., None]; d = 1 - step(.72, 1.12, loc)[..., None]; c = (f * (1 - .55 * d) * (1 + .12 * step(1.05, 1.4, loc)[..., None]) + lin(P['shade']) * .5 * d) * (1 - g) + gc * 1.1 * g
    else: g = (np.clip(l - .5, 0, None) / 13.)[..., None] ** .8 * np.exp(-e / 9)[:, None, None]; g = np.clip(g, 0, 1) * .48; c = f * (1 - g) + lin(P['glow']) * g
    n = h // 3; k = step(0, 1, np.linspace(0, 1, n))[:, None, None] ** .7; edge = blur(np.repeat(c[-6:].mean(0, keepdims=True), 8, 0), 60 if w > 400 else 4)[:1]; return np.concatenate([c, edge * (1 - k) + lin(P['low']) * k]).astype('f4')
def screen(t, up, q, kind):
    """wide must be a whole number (the picture closes on itself in the south). A painted sky on a stage behind a table-top model: 'wide' shows more of it than a real lens would (smaller clouds, sharper picture), and its horizon can be lowered to the far edge of the tray"""
    kind = q.get('paint') or kind; P = SCREEN[kind]; a = painted(up, kind); N, K = t.nodes, t.links; h = up.shape[0]
    def M(op, *v):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate(v): K.new(x, n.inputs[i]) if hasattr(x, 'links') else setattr(n.inputs[i], 'default_value', x)
        return n.outputs[0]
    def value(name, x): n = N.new('ShaderNodeValue'); n.name = name; n.outputs[0].default_value = x; return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); K.new(tc.outputs['Generated'], sp.inputs[0]); x, y, z = sp.outputs
    u = M('ADD', M('MULTIPLY', M('ARCTAN2', x, y), P['wide'] / math.tau), value('drift', q.get('turn', P['turn']))); e = M('MULTIPLY', M('SUBTRACT', M('ARCSINE', z), value('horizon', 0.)), P['wide'] / (math.pi / 2)); v = M('DIVIDE', M('ADD', e, 1 / 3), 4 / 3)      # u = 0 is due north, what most cameras face
    i = N.new('ShaderNodeTexImage'); i.image = image(f'sky-screen-{kind}', a); i.interpolation = 'Cubic'; i.extension = 'REPEAT'; c = N.new('ShaderNodeCombineXYZ'); K.new(u, c.inputs[0]); K.new(M('MINIMUM', M('MAXIMUM', v, .003), .997), c.inputs[1]); K.new(c.outputs[0], i.inputs[0]); return i.outputs[0]
def track(first, last, step=3):
    """moving camera with the sky in view: call once after the camera has its keys. Leaves the scene on the frame it was on"""
    s = bpy.context.scene; now = s.frame_current
    for f in [*range(first, last, step), last]: s.frame_set(f); aim(f)
    s.frame_set(now)
def aim(frame=None, far=(14., 8.5), down=.3):
    """puts the painted horizon where the sea ends for the current camera. With a frame number it also sets a key"""
    s = bpy.context.scene; n = s.world.node_tree.nodes.get('horizon')
    if not n: return
    m = s.camera.matrix_world if s.camera.parent else s.camera.matrix_basis; p = m.translation; d = -m.col[2].xyz; k = min(((far[i] * (1 if d[i] > 0 else -1) - p[i]) / d[i] for i in (0, 1) if abs(d[i]) > 1e-6), default=30.); k = max(k * math.hypot(d.x, d.y), 6.)
    n.outputs[0].default_value = -math.atan2(max(p.z, 0), k) - math.radians(down)
    if frame is not None: n.outputs[0].keyframe_insert('default_value', frame=frame)

# ---------- Film. The cloud integrator runs once per frame. Window rays
# sample its floating-point result *inside* Cycles, through the same shutter
# and aperture samples as the foreground. No cutout, key or second matte.
def negative(rgb):
    """Vector inverse of the film's Khronos PBR Neutral view. A gentle
    shoulder before inversion protects cloud detail through bright edges."""
    a = np.where(rgb < .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
    peak = a.max(-1, keepdims=True)
    p = np.where(peak < .89, peak, .89+.08*(1-np.exp(np.minimum(0., (.89-peak)/.08))))
    a *= p/np.maximum(peak,1e-6)
    q = np.where(p > .76, .52+.0576/(1-p), p)
    a = np.maximum((a+(a-p)*(.15*(q-p)))*q/np.maximum(p,1e-6),0)
    m = a.min(-1,keepdims=True)
    return a + np.where(m >= .04,.04,np.sqrt(m/6.25)-m)

def backcloth(cam,focus_scale):
    """Project each aperture sample onto a virtual sky just behind focus.
    At miniature scale the true infinity blur can be 60 pixels wide. This
    keeps ~2 pixels of it, without changing a single ray through the city.
    The real interception plane must be behind the whole set."""
    from kit import link
    d = min(cam.data.clip_end*.76,400.)
    mesh = bpy.data.meshes.new('sky plane')
    mesh.from_pydata([(-2*d,-2*d,0),(2*d,-2*d,0),(2*d,2*d,0),(-2*d,2*d,0)],[],[(0,1,2,3)])
    card = link(bpy.data.objects.new('sky plane',mesh))
    card.parent = cam
    card.location.z = -d
    card.visible_shadow = card.visible_diffuse = card.visible_glossy = False
    card.visible_transmission = card.visible_volume_scatter = False
    m = bpy.data.materials.new('sky plane')
    mesh.materials.append(m)
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    nodes,links=m.node_tree.nodes,m.node_tree.links
    nodes.clear()
    def vec(op,a,b=None):
        n=nodes.new('ShaderNodeVectorMath')
        n.operation=op
        links.new(a,n.inputs[0])
        if b is not None: links.new(b,n.inputs[1])
        return n
    to_cam = nodes.new('ShaderNodeVectorTransform')
    to_cam.vector_type='VECTOR'
    to_cam.convert_from='WORLD'
    to_cam.convert_to='OBJECT'
    links.new(nodes.new('ShaderNodeNewGeometry').outputs['Incoming'],to_cam.inputs[0])
    ray = to_cam.outputs[0]
    xyz = nodes.new('ShaderNodeSeparateXYZ')
    links.new(ray,xyz.inputs[0])
    delta = vec('DIVIDE',ray,xyz.outputs[2])
    depth = vec('MULTIPLY',delta.outputs[0])
    coord = vec('ADD',nodes.new('ShaderNodeTexCoord').outputs['Object'],depth.outputs[0])
    fit = vec('MULTIPLY',coord.outputs[0])
    uv = vec('ADD',fit.outputs[0])
    uv.inputs[1].default_value=(.5,.5,0)
    tx = nodes.new('ShaderNodeTexImage')
    tx.extension='EXTEND'
    links.new(uv.outputs[0],tx.inputs[0])
    em = nodes.new('ShaderNodeEmission')
    links.new(tx.outputs[0],em.inputs[0])
    links.new(em.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs[0])
    def aim(image,aspect):
        # Rewind this sample's ray from the plane to the plane of focus.
        f = cam.data.dof.focus_distance * focus_scale
        depth.inputs[1].default_value=(d-f,d-f,0)
        k = cam.data.lens/(36*f)
        fit.inputs[1].default_value=(k/aspect,k,0)
        tx.image = image
    return aim

def dawn_water(world,cam,res):
    """Give the sea the same rising sun twice. The farthest water dissolves
    into the haze across the true horizon. Closer waves reflect the banks
    in world space and keep their specular breakup as the camera lifts."""
    import skies
    water = bpy.data.objects['water'].data.materials[0].node_tree
    out = next(q for q in water.nodes if q.type=='OUTPUT_MATERIAL' and q.is_active_output)
    blend = out.inputs[0].links[0].from_node
    # Morning.over in the shot owns this last surface mix.
    if blend.type != 'MIX_SHADER' or not blend.inputs[2].is_linked: return
    em = blend.inputs[2].links[0].from_node
    if em.type!='EMISSION': return
    factor = blend.inputs[0].links[0].from_node
    falloff = factor.inputs[0].links[0].from_node
    if falloff.type=='MAP_RANGE': falloff.inputs[2].default_value=.225
    wt = water.nodes.new('ShaderNodeTexImage')
    wt.extension = 'EXTEND'
    water.links.new(water.nodes.new('ShaderNodeTexCoord').outputs['Window'],wt.inputs[0])
    water.links.new(wt.outputs[0],em.inputs[0])

    # The shot already masks glossy rays towards the opening camera.
    # Reuse its angle and gain keys. Replace only its old projection.
    nodes,links=world.node_tree.nodes,world.node_tree.links
    mirror=next((q for q in nodes if q.type=='TEX_IMAGE' and q.image and
                 q.image.name.startswith('morning')),None)
    if mirror:
        direction=nodes.new('ShaderNodeTexCoord').outputs['Generated']
        def dot(axis):
            q=nodes.new('ShaderNodeVectorMath')
            q.operation='DOT_PRODUCT'
            links.new(direction,q.inputs[0])
            q.inputs[1].default_value=axis
            return q.outputs['Value']
        def op(code,*args):
            q=nodes.new('ShaderNodeMath')
            q.operation=code
            for i,v in enumerate(args):
                if hasattr(v,'links'): links.new(v,q.inputs[i])
                else: q.inputs[i].default_value=v
            return q.outputs[0]
        fwd=op('MAXIMUM',dot(-cam.matrix_world.col[2].xyz),.05)
        uv=nodes.new('ShaderNodeCombineXYZ')
        k=cam.data.lens/36
        for i,scale in enumerate((k*res[1]/res[0],k)):
            v=op('DIVIDE',dot(cam.matrix_world.col[i].xyz),fwd)
            links.new(op('MULTIPLY_ADD',v,scale,.5),uv.inputs[i])
        mirror.extension='EXTEND'
        links.new(uv.outputs[0],mirror.inputs[0])
        # The old alpha carried a second painted orange line.
        for link in list(mirror.outputs[1].links):
            link.to_socket.default_value=0.
            links.remove(link)
    def reflect(frame,t,w,h):
        wt.image=frame
        if not mirror: return
        previous=mirror.image
        # Reflections keep the initial field of view through the crane move.
        # Waves and surface roughness only require a small environment.
        sky=skies.render('6',w//3,h//3,t)
        mirror.image=image('dawn-mirror',negative(sky)*[.88,1.19,1.47])
        if previous.name.startswith('dawn-mirror') and not previous.users:
            bpy.data.images.remove(previous)
    return reflect

def portrait(stage):
    import time, skies
    s = bpy.context.scene
    n = stage.cfg['n']
    design = skies.SHOTS[n]
    cam = s.camera
    forward = -cam.matrix_world.col[2].xyz
    first_lens = cam.data.lens
    project = backcloth(cam,1.104 if n == '45' else 1.055) if cam.data.dof.use_dof else None
    world = s.world
    tree = world.node_tree
    nodes, links = tree.nodes, tree.links
    # Keep the station's existing lamps, bounce and sign reflections.
    sheet = next((o for o in s.objects if o.type == 'MESH' and o.data.materials
                  and o.data.materials[0] and o.data.materials[0].name.split('.')[0] == 'table'),None)
    if sheet: sheet.visible_camera = False
    output = next(o for o in nodes if o.type == 'OUTPUT_WORLD' and o.is_active_output)
    tx = nodes.new('ShaderNodeTexImage')
    tx.name = 'Tropical sky'
    tx.extension = 'EXTEND'
    links.new(nodes.new('ShaderNodeTexCoord').outputs['Window'], tx.inputs[0])
    bg = nodes.new('ShaderNodeBackground')
    links.new(tx.outputs[0],bg.inputs['Color'])
    switch = nodes.new('ShaderNodeMixShader')
    links.new(nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],switch.inputs[0])
    links.new(bg.outputs[0],switch.inputs[2])
    sea = dawn_water(world,cam,stage.cfg['res']) if n=='6' else None
    def drift(beat):
        if s.world != world: return  # the town's optional black air pass
        start = time.monotonic()
        # A few shots install their own glossy / night nodes on first draw.
        previous = output.inputs[0].links[0]
        if previous.from_node != switch:
            links.new(previous.from_socket,switch.inputs[1])
            links.new(switch.outputs[0],output.inputs[0])
        lens = cam.data.lens
        aim = cam.matrix_world.to_quaternion().inverted() @ forward
        r = s.render
        w,h = r.resolution_x,r.resolution_y
        dx = math.atan2(aim.x,-aim.z)*lens/36*h/w
        dy = -math.atan2(aim.y,math.hypot(aim.x,aim.z))*lens/36
        if n == '6':
            # As the camera cranes up, the horizon leaves at the top.
            fwd = -cam.matrix_world.col[2].xyz
            dy = .5+math.tan(math.asin(max(-.99,min(.99,fwd.z))))*lens/36 - (.5+(design['horizon']-.5)*lens/first_lens)
            dy = max(-.68,dy)
        t = (beat*14+(42 if n=='39' else 0))/s.render.fps
        rgb = skies.render(n,w,h,t,dx,dy,lens/first_lens)
        old = tx.image
        tx.image = image('cloudlight',negative(rgb))
        if sea: sea(tx.image,t,w,h)
        if project: project(tx.image,w/h)
        if old and not old.users: bpy.data.images.remove(old)
        print(f'SKY {n} {t:.3f}s {time.monotonic()-start:.3f}s',flush=True)
    stage.live(drift)

def daylight(stage, kind, settings):
    """Aim the large source from the same side as the sun in the clouds.
    Shots with keyed light retain their own angles and energy curves."""
    import skies
    n = stage.cfg['n']
    hour = skies.SHOTS[n]['hour']
    if hour in ('late','station') or n == '6':
        portrait(stage)
        return
    key, _ = lamps()
    if key and hour in ('day','morning','dusk') and n != '84':
        cam = stage.C.matrix_world
        side = 1 if skies.SHOTS[n]['sun'][0] > .5 else -1
        d = cam.col[0].xyz*side+cam.col[2].xyz*(.28 if hour=='dusk' else .66)
        d.z = 0
        d.normalize()
        d.z = {'day':.87, 'morning':.59, 'dusk':.30}[hour]
        key.rotation_euler = (-d).to_track_quat('-Z','Y').to_euler()
        key.data.angle = math.radians(13 if hour != 'dusk' else 8)
    if hour=='morning':
        settings.update(light=1.25, mirror=1.00, key=.93, cast=(1.06,1.02,.98),
                        hues=[(0,'#FFEDCA'), (11,'#AAEBED'), (34,'#54C9EC'), (90,'#2385D4')])
        if key: key.data.color = (1,.84,.64)
    if hour=='dusk':
        settings.update(light=.75, fill=1.08, mirror=.59, cast=(.96,.94,1.22), key=1.05,
                        hues=[(0,'#FFCB82'), (10,'#FF9E79'), (23,'#D77C9E'), (52,'#8166B1'), (90,'#6269B8')])
        if key: key.data.angle = math.radians(8)
        # Soft peach sky reflected from the apron. It catches the unlit
        # side of the fruit and denim when the shoe blocks the low sun.
        if n=='84':
            from kit import light
            cam = stage.C
            at = cam.matrix_world.translation-cam.matrix_world.col[2].xyz*cam.data.dof.focus_distance
            lamp = light('AREA', at+cam.matrix_world.col[2].xyz*3+cam.matrix_world.col[1].xyz,
                         at, k=25, size=4., color=(1.,.78,.67))
            lamp.visible_glossy = False
    if hour=='night': settings.update(light=.20, mirror=.24, key=1.05)
    wd = apply(kind,'paper',**settings)
    # Transmitted rays through the glazing must also miss the paper.
    nodes = wd.node_tree.nodes
    wd.node_tree.links.new(nodes['mirror'].outputs[0],nodes['paper'].inputs['Color'])
    portrait(stage)
