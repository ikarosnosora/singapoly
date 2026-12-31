"""A tile happens. The piece lands, the tile itself jumps out of the board, spins, grows and stands there as a card with a moving picture on it; when it is over it goes back into its place and the game goes on.
Real footage is never full screen in this film: it always plays on one of these cards, inside the world.

    from fx import event
    ev = event.Card(S, 'sentosa/15', tile=19, at=5., hold=6., face=(3., -14.))  # at = the beat of the landing. Stands from at + UP to at + UP + hold, is back in the board at at + UP + hold + DOWN
    ev.swap('sentosa/16', 9.5)                                                 # a pack: the next card stands behind this one all the time. From 9.5 on the front card is flicked away over the upper right and is gone (CUT beats), the pack is thinner, the next one comes forward with a little spring. way= is accepted and means nothing any more (News 22:53)
    def act(t): ev.pose(t); S.cam(*ev.view(t, fill=.86), fstop=8)              # pose() on every frame. view() = camera that fills this much of the picture's width with the card
    S.put(shoe, 19, side=.12, lift=ev.give(t))                                 # give() = how far the tile is pressed down under the piece at this moment (at most .03)
    pop = event.Pop(S, 'race/44', tile=17, at=6.)                              # the run: a smaller card that folds up from the outer edge of its tile as the shoe steps on it, and stays

Weight (22:53): the piece lands and is still, the tile gives (WAIT beats), then the card jumps out, turns, grows, passes its size by 4 % and comes back. Shut: a tiny lift, then down into the tile without another turn.
aside= shifts the card along its width (+ = to the right as the camera sees it), so that the piece in front stands low at one side of the picture and not in the middle.
The card stands BEHIND the middle of its tile, seen from where it looks (behind=.30), so the pieces have the front of the tile and both neighbours. While it comes, goes or turns over it is in the air above their heads (clear = that height) and never sweeps through them.
face= is where the camera is. side + = towards the WATER, - = towards the city (as in Stage.put, whatever its comment says).
The picture itself is put in on the Mac (compose/events.py): nothing with people on it ever goes to the render machine. Here the face is black with the reflections of its coat for the camera, and shines in the mean colour of the clip (cards.json) for everything else. film.py writes how much of it each pixel sees (<frame>-matte.png) and where its corners are (cards.json)."""
import math, json, os
from film import *
from mathutils import Matrix, Vector, Euler
UP, DOWN, CUT = 1., .75, 1.      # beats: out of the board, back into it, one card of the pack flicked away
WAIT, PAST = .2, .045      # beats the piece stands before the card comes; how far the card passes its size
TURN = CUT
HERE_E = os.path.dirname(os.path.abspath(__file__)); BOOK = os.path.join(HERE_E, '..', '..', 'cards.json'); ALL = []
if not os.path.exists(BOOK): BOOK = os.path.join(HERE_E, 'cards.json')      # the copy r sends to the render machine
ENAMEL = ['#CF5F4B', '#2F7F6F', '#E3AE48', '#5B97B8', '#8E5C8A']      # models/island.tile_set: tile i has colour i % 5
TOP = L.GROUND + .132      # the face of a tile
smo = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(clamp((x - a) / (b - a)))
def spring(x, past=PAST):
    """a thing with weight that is let go at x = 0: 0 -> 1, there for the first time at .75, furthest (1 + past) at 1, at rest by 2"""
    if x <= 0: return 0.
    a = -math.log(past); w = math.pi; return 1 - math.exp(-a * x) * (math.cos(w * x) + a / w * math.sin(w * x))
def tint(clip):
    try: return json.load(open(BOOK))[clip]['mean']
    except Exception: return (.36, .40, .42)
def solid(name, rgb, rough=.35, coat=0., metal_=0., shine=0.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (*rgb, 1); p['Roughness'].default_value = rough; p['Coat Weight'].default_value = coat; p['Coat Roughness'].default_value = .06; p['Metallic'].default_value = metal_; p['Emission Color'].default_value = (*rgb, 1); p['Emission Strength'].default_value = shine; return m
def screen():
    """the picture. Object colour = mean colour of the clip; its alpha = 0 the ivory face of a tile, 1 the picture; pass index = channel of the matte"""
    m = bpy.data.materials.get('card • picture')
    if m: return m
    m = bpy.data.materials.new('card • picture'); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; p = N['Principled BSDF'].inputs; i = N.new('ShaderNodeObjectInfo'); a = i.outputs['Alpha']
    def math_(op, x, y): q = N.new('ShaderNodeMath'); q.operation = op; [K.new(v, q.inputs[k]) if hasattr(v, 'links') else setattr(q.inputs[k], 'default_value', v) for k, v in enumerate((x, y))]; return q.outputs[0]
    b = N.new('ShaderNodeMixRGB'); K.new(a, b.inputs[0]); b.inputs[1].default_value = (*lin('#FBF6EA'), 1); b.inputs[2].default_value = (0, 0, 0, 1); K.new(b.outputs[0], p['Base Color'])
    K.new(math_('MULTIPLY', math_('SUBTRACT', 1., a), .5), p['Specular IOR Level']); p['Roughness'].default_value = .2; p['Coat Weight'].default_value = .55; p['Coat IOR'].default_value = 1.38; p['Coat Roughness'].default_value = .05
    ray = N.new('ShaderNodeLightPath'); K.new(i.outputs['Color'], p['Emission Color']); K.new(math_('MULTIPLY', math_('MULTIPLY', math_('SUBTRACT', 1., ray.outputs['Is Camera Ray']), a), 1.5), p['Emission Strength'])
    c = N.new('ShaderNodeCombineXYZ'); [K.new(math_('MULTIPLY', math_('COMPARE', i.outputs['Object Index'], float(k + 1)), a), c.inputs[k]) for k in range(3)]
    v = N.new('ShaderNodeOutputAOV'); v.aov_name = 'cards'; K.new(c.outputs[0], v.inputs['Color']); return m
def well(S, tile):
    """Keep the keyed envelope. Project no second surface over the gold and coloured band."""
    control = S.track(link(bpy.data.objects.new('card light', None)))
    control['tint'] = 1
    if tile:
        # Resolve after frame_set, including holds and custom fades such as D.
        # More than one card can use the same tile in a take.
        if not hasattr(S, 'wells'): S.wells = {}
        if tile not in S.wells:
            controls = S.wells[tile] = []
            def light(t):
                v = max((o.color[3] for o in controls if not o.hide_render),default=0.)
                if tile.get('card_light') != v:
                    tile['card_light'] = v
                    tile.update_tag(refresh={'OBJECT'})
            S.live(light)
        S.wells[tile].append(control)
    return control
def print_(back):
    """a printed card back with its foil: 'wild' (two peacocks) or 'race' (the winged shoe)"""
    n = f'card • back {back}'; m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; p = N['Principled BSDF'].inputs; d = os.path.join(HERE_, 'tex', 'cards')
    a, f = (N.new('ShaderNodeTexImage') for _ in 'ab'); a.image = bpy.data.images.load(f'{d}/back-{back}.png', check_existing=True); f.image = bpy.data.images.load(f'{d}/back-{back}-foil.png', check_existing=True); f.image.colorspace_settings.name = 'Non-Color'
    K.new(a.outputs[0], p['Base Color']); K.new(f.outputs[0], p['Metallic']); p['Roughness'].default_value = .30; p['Coat Weight'].default_value = .5; p['Coat Roughness'].default_value = .08; return m
def outline(x0, x1, z0, z1, r, n=9):
    """corners r = (bottom left, bottom right, top right, top left)"""
    r = (r,) * 4 if not hasattr(r, '__len__') else r; P = []
    for (cx, cz, q), a0 in zip(((x1 - r[2], z1 - r[2], r[2]), (x0 + r[3], z1 - r[3], r[3]), (x0 + r[0], z0 + r[0], r[0]), (x1 - r[1], z0 + r[1], r[1])), (0, 1, 2, 3)): P += [(cx + q * math.cos((a0 + k / n) * math.pi / 2), cz + q * math.sin((a0 + k / n) * math.pi / 2)) for k in range(n + 1)] if q > 0 else [(cx, cz)]
    return P
def sheet_(poly, y, th, m, other=False, bevel=0., name='card', uv=None):
    """an upright plate, its face at distance y in front of the middle of the card (behind it if other)"""
    o = prism(poly, th, m, (0, 0, 0), r=bevel, seg=3, name=name); o.data.transform(Matrix.Translation((0, -y + th, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    if uv: l = o.data.uv_layers.new(name='UVMap'); w, h = uv; [setattr(l.data[q.index], 'uv', (o.data.vertices[q.vertex_index].co.x / w + .5, (o.data.vertices[q.vertex_index].co.z - (s0 := min(c[1] for c in poly))) / h)) for q in o.data.loops]
    if other: o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
    return o
class Card:
    def __init__(s, S, clip, tile, at, hold, face=None, yaw=None, side=0., width=2.7, ratio=(3, 4), lift=.03, band=None, behind=.30, clear=1.0, back=None, light=1., place=None, style=None, aside=0., arc=.95):
        """tile may be fractional; side + = towards the water. face = the point (x, y) it looks at, usually where the camera is; or yaw in degrees (0 = looks south).
        style = 'race' for race/ clips, 'wild' otherwise. The back follows style unless specified. ratio selects portrait or landscape stock. band remains accepted for older takes.
        behind = how far behind the middle of the tile it stands (0 = in the middle); clear = how high it hops over the pieces, arc = how far behind its place it swings on the way (less where a house stands behind); back = 'wild' or 'race', the print on the other side.
        place = (x, y, z, heading in degrees): a tile that lies somewhere else, on a beach for instance; it is put there (z = what it lies on, heading as the ring: the coloured strip is to the right of it), tile then only says which colour"""
        x, y, h = ring(tile) if not place else (place[0], place[1], math.radians(place[3])); s.S, s.at, s.hold, s.clips = S, at, hold, [(at, clip)]; w = s.w = width; s.lift, s.clear, s.arc = lift, clear, arc; s.pw = w * .90; s.ph = s.pw * ratio[1] / ratio[0]; s.h = s.ph + w * .21; s.z0 = w * .05
        q = (x - math.sin(h) * side, y + math.cos(h) * side); s.yaw = math.radians(yaw) if yaw is not None else math.atan2(face[1] - q[1], face[0] - q[0]) + math.pi / 2 if face else h; s.heading = h
        s.n = (math.sin(s.yaw), -math.cos(s.yaw)); s.p = (q[0] - s.n[0] * behind + math.cos(s.yaw) * aside, q[1] - s.n[1] * behind + math.sin(s.yaw) * aside)
        T_, step = L.tiles(); i = round(tile) % len(T_); s.home = T_[i] if not place else (x, y, h); s.t0 = TOP if not place else place[2] + .097; s.tw, s.td = step * .90 - .115, .74 - .115; s.tile = bpy.data.objects.get(f'tile.{i:02d}')
        if place and s.tile: s.tile = s.tile.copy(); link(s.tile); s.tile.name = f'loose tile {clip}'; s.tile.location = place[:3]; s.tile.rotation_euler = (0, 0, h); s.tile.hide_render = False
        s.i = i; s.light = light
        a = s.home[2]; s.top = (math.sin(a), -math.cos(a)); s.turns = .9 + ((s.yaw - (a + math.pi) + .1 * math.tau) % math.tau) / math.tau      # the coloured strip of a tile is on its city side: so lies the head of the card
        s.root = S.track(link(bpy.data.objects.new(f'event.{clip}', None))); s.pivot = s.lift; s.pack, s.cuts, s.make = [], [], (style, back, ratio)
        if type(s).pose is not Card.pose and light == 0. and style is None:
            # The stadium screen in F supplies its own pose and housing. Preserve its aperture.
            s.T = .064 * (w / 2.7) ** .5; s.parts, s.faces, s.backs = [], [], []
            for o in (False, True):
                f = sheet_(outline(-s.pw / 2, s.pw / 2, s.z0, s.z0 + s.ph, (w * .026, w * .026, 0, 0)), s.T / 2 + .012, .02, screen(), o, name=f'card picture {clip}')
                f['tint'] = 1; s.faces.append(f)
        else:
            from fx import event_press
            event_press.build(s, clip, style, back, ratio, solid)
        for o in s.parts + s.faces + s.backs: o.parent = s.root; S.track(o)
        s.glow = well(S, s.tile)
        if s.tile: S.track(s.tile); s.z_tile = s.tile.location.z
        s.pop = None; ALL.append(s)
    def swap(s, clip, at, way=None):
        """the back of a card is a back: no picture there. Another picture = another card: the front one is flicked away, the next one was behind it all the time"""
        s.cuts.append((at, 'out')); s.pack.append(Under(s, clip, at)); return s
    def gone(s, t, m=0):
        """card m of the pack has been drawn and is out of the picture"""
        return len(s.cuts) > m and t >= s.cuts[m][0] + .82 * CUT
    def order(s, t):
        """for every card of the pack: how deep it stands (0 = in front), how far it has flown (0..1), how much bigger it is while it comes forward"""
        n = len(s.pack) + 1; d, out_, big = [float(i) for i in range(n)], [0.] * n, [0.] * n
        for m, (a, w) in enumerate(s.cuts):
            x = (t - a) / CUT
            if x <= 0: break
            out_[m] = clamp((x - .10) / .72) ** 2.1 - .010 * math.sin(math.pi * clamp(x / .20)); k = spring((x - .24) / .40, .16)      # a hair back against the hand, then away
            for j in range(m + 1, n): d[j] -= k
            z = (x - .24) * CUT * BEAT / FPS
            if z > 0: big[m + 1] = .036 * math.exp(-7.5 * z) * math.sin(13. * z)
        return d, out_, big
    def cut(s, t):
        """puts the cards of the pack where they belong, starting from where the one card would be"""
        r = s.root; R_ = r.rotation_euler.to_matrix(); L0, E0, S0 = Vector(r.location), Euler(r.rotation_euler), Vector(r.scale); on = not r.hide_render
        fan = smo(.95, 1.6, (t - s.at) / UP) * (1 - smo(-.4, .06, (t - s.shut) / DOWN)); mid = s.h / 2; d, out_, big = s.order(t)
        for j, c in enumerate([s] + s.pack):
            q = c.root; c.show(t) if j else None; q.hide_render = not on
            if not on: q.location, q.scale = L0, S0; continue
            if s.gone(t, j):      # it does not come back
                q.hide_render = True; q.location, q.scale = L0, S0
                for o in (*c.parts, *c.faces, *c.backs): o.hide_render = True
                continue
            g = d[j]; o = out_[j]; k = 1 + big[j]; roll = math.radians(1.25 * g * fan * (1 if j % 2 else -1) + 24. * o); x, z = .010 * s.w * g * fan + 1.75 * s.w * o, .012 * s.h * g * fan + 1.25 * s.h * max(0., o) * (.72 + .28 * o)      # over the upper right, in a small arc
            x -= math.sin(roll) * mid; z += (1 - math.cos(roll)) * mid - (k - 1) * mid      # it turns and swells round its middle, not round its foot
            q.location = L0 + R_ @ Vector((x * S0[0], g * (s.T + .030) * S0[1] - .42 * max(0., o) - .9 * big[j], z * S0[2])); q.rotation_euler = (E0[0] + math.radians(10.) * o, E0[1] + roll, E0[2] + math.radians(20.) * o); q.scale = S0 * k
    # ---- the action, everything a pure function of t in beats
    @property
    def opened(s): return s.at + UP
    @property
    def shut(s): return s.at + UP + s.hold
    def give(s, t):
        """how far the tile is down: pressed by the landing, pushed off by the card, and once more when it claps back"""
        d = lambda u, k: -k * math.exp(-u * 3.4) * math.sin(u * 9.) if u > 0 else 0.
        return d(t - s.at, .042) + d(t - s.shut - DOWN, .030)
    def state(s, t):
        """-> open 0..1, height above its place, turns still to go, size (kept from the first version)"""
        q = s.where(t); return q['open'], q['z'], q['turns'], q['size']
    def where(s, t):
        u, v = (t - s.at) / UP, (t - s.shut) / DOWN; o = dict(open=0., z=0., turns=0., size=0., flat=1., away=0., home=1., tilt=0., roll=0., side=0, other=None, shown=0., lie=0., yaw=0., glow=0., on=False)
        if u <= 0 or v >= 1:
            o['glow'] = s.light * (math.exp(-(v - 1) * 4) * .7 if v >= 1 else 0.); return o
        o['on'] = True; breath = (1.0 * math.sin((t - s.at) * .85), .28 * math.sin((t - s.at) * .61 + 1.), .35 * math.sin((t - s.at) * .73 + 2.))
        if v <= 0:
            # the piece has landed and is still, the tile gives (give()); then the card slides out from under the foot, flips up behind the pieces, turns above their heads while it grows, passes its size and comes back
            q = max(0., (u - WAIT) / (1 - WAIT)); o['on'] = q > 0
            if q <= 0: return o
            p = smo(.02, .84, q) ** .85; o.update(open=clamp(u), flat=1 - smo(.02, .38, q), turns=(1 - p) * s.turns, home=1 - smo(0, .28, q), size=spring(q / .94), shown=smo(.62, .36, (1 - p) * s.turns), lie=1 - smo(.0, .09, q), glow=s.light * (smo(0, .12, q) * (1 - .62 * smo(.5, 1.4, q))))
            o['away'] = s.arc * smo(.0, .20, q) * (1 - smo(.50, .94, q)); o['z'] = s.clear * smo(.06, .44, q) * (1 - smo(.48, .94, q)); w = (q - .86) * (1 - WAIT) * UP * BEAT / FPS      # w: seconds since its foot is down
            if w > 0: o['tilt'] = 3.4 * math.exp(-6.5 * w) * math.sin(17 * w); o['yaw'] = 2.6 * math.exp(-6 * w) * math.sin(14 * w)
            br = smo(.6, 2.2, t - s.at - UP); o['yaw'] += br * breath[0]; o['roll'] = br * breath[1]; o['tilt'] += br * breath[2]
            for a, _ in s.cuts:      # the pack rocks a little when the front card is torn off
                w = (t - a - CUT * .22) * BEAT / FPS
                if w > 0: o['tilt'] -= 1.4 * math.exp(-8 * w) * math.sin(19 * w)
            return o
        # shut: a tiny lift, then down: smaller and smaller towards its foot, still upright so that it does not fall into the houses behind, on its back only at the end, under the foot and in. No turn that is not needed
        k = smo(.20, .90, v); br = 1 - smo(0, .3, v)
        o.update(open=1 - v, turns=-k * s.turn_in(), size=1 - inn(clamp((v - .15) / .62), 1.35), flat=smo(.44, .86, v), home=smo(.60, .97, v), away=.50 * s.arc * smo(.22, .55, v) * (1 - smo(.62, .97, v)), z=.045 * s.h * smo(0, .17, v) * (1 - smo(.20, .62, v)) + .22 * s.clear * smo(.24, .48, v) * (1 - smo(.55, .95, v)), shown=1 - smo(.52, .72, v), lie=smo(.86, .98, v), side=0, swing=0., glow=s.light * (.38 + .5 * smo(.4, .95, v)), yaw=br * breath[0], roll=br * breath[1], tilt=br * breath[2])
        return o
    def turn_in(s): a = s.home[2]; return ((a + math.pi - s.yaw) / math.tau + .5) % 1. - .5      # the shortest way back into the tile
    def turns_out(s): a = s.home[2]; return .9 + ((a + math.pi - s.yaw + .1 * math.tau) % math.tau) / math.tau
    def picture(s, t):
        """-> [(side, clip, seconds inside the clip, how much of it shows)]"""
        o = s.where(t); return [(0, s.clips[0][1], max(0., (t - s.at - .40 * UP) * BEAT / FPS), o['shown'])] if o['on'] and not s.gone(t) else []
    def pose(s, t):
        o = s.where(t); r = s.root; on = o['on']; r.hide_render = not on
        if s.tile: s.tile.location.z = s.z_tile + s.give(t)
        s.glow.hide_render = o['glow'] < .004; s.glow.color = (1., .58, .17, max(0., o['glow'])); s.glow.location = (s.home[0], s.home[1], s.t0 - .0015 + s.give(t)); s.glow.rotation_euler = (0, 0, s.home[2])
        pics = {k: (c, m) for k, c, _, m in s.picture(t)}
        for k in (0, 1):
            f, b = s.faces[k], s.backs[k]; c, m = pics.get(k, (None, 0.)); f.color = (*tint(c or s.clips[-1][1]), m); f['lie'] = o.get('lie', 0.); f.update_tag(refresh={'OBJECT'}); b.hide_render = not on or k == o['side'] or k in pics; f.hide_render = not on or not b.hide_render
        for q in s.parts: q.hide_render = not on
        if not on:
            r.scale = (.001,) * 3; r.location = (s.home[0], s.home[1], s.t0 - .2)
            if s.pack: s.cut(t)
            return
        z = clamp(o['size'], 0, 2); w0, h0 = s.tw / s.w, s.td / s.h; sx, sz = w0 + (1 - w0) * z, h0 + (1 - h0) * z ** 1.1 if z <= 1 else z; f = o['flat']; k = o['home']; e = 1 if o['side'] == 0 else -1
        up = ((s.home[0] - s.top[0] * s.td / 2, s.home[1] - s.top[1] * s.td / 2)); x, y = (a * k + b * (1 - k) - n * o['away'] for a, b, n in zip(up, s.p, s.n)); lie = s.t0 + .012 * (1 - k) + s.T * .22 * .5 - .006 * k
        r.location = (x, y, lie * k + (s.t0 + s.lift) * (1 - k) + o['z']); r.rotation_euler = (math.radians(-90 * f + o['tilt'] * 1.) * e, math.radians(o['roll']) * e, s.yaw - o['turns'] * math.tau + o.get('swing', 0.) * math.tau + math.radians(o['yaw'])); r.scale = (sx, .22 + .78 * min(1, z), sz)
        if s.pack: s.cut(t)
    def foot(s, k=0., out=.42, up=0.):
        """a place at the foot of the card: k = along its width, -1 left edge .. 1 right edge as the camera sees it, out = how far in front of it -> (x, y, z), heading for S.set (nose towards the camera)"""
        r = (math.cos(s.yaw), math.sin(s.yaw)); return (s.p[0] + r[0] * k * s.w / 2 + s.n[0] * out, s.p[1] + r[1] * k * s.w / 2 + s.n[1] * out, s.t0 - .002 + up), s.yaw
    # ---- for the camera
    def middle(s): return (*s.p, s.t0 + s.lift + s.h * .5)
    def view(s, t=0., fill=.86, lens=40, up=.0, aside=0.):
        """camera in front of the card: (place, target, lens). up = higher than its middle, aside = along its width"""
        d = s.w / fill * lens / (36 * 9 / 16); m = s.middle(); a = s.yaw - math.pi / 2; return (m[0] + math.cos(a) * d - math.sin(a) * aside, m[1] + math.sin(a) * d + math.cos(a) * aside, m[2] + up), m, lens
class Under(Card):
    """one more card of a pack. It has no life of its own: Card.cut() puts it where it belongs"""
    def __init__(s, top, clip, at):
        s.__dict__.update(top.__dict__); s.top_card = top; s.clips = [(at, clip)]; s.pack = []; s.cuts = []; s.tile = None; s.glow = None; s.pop = None
        s.root = top.S.track(link(bpy.data.objects.new(f'event.{clip}', None))); from fx import event_press; event_press.build(s, clip, *top.make, solid)
        for o in s.parts + s.faces + s.backs: o.parent = s.root; top.S.track(o)
        ALL.append(s)
    def where(s, t): return s.top_card.where(t)
    def picture(s, t): o = s.where(t); return [(0, s.clips[0][1], max(0., (t - s.clips[0][0]) * BEAT / FPS), o['shown'])] if o['on'] and not s.top_card.gone(t, s.top_card.pack.index(s) + 1) else []
    def show(s, t):
        o = s.where(t); on = o['on']; f = s.faces; f[0].color = (*tint(s.clips[0][1]), o['shown']); f[0]['lie'] = o.get('lie', 0.); f[0].hide_render = not on; f[1].hide_render = True; s.backs[0].hide_render = True; s.backs[1].hide_render = not on
        for q in s.parts: q.hide_render = not on
    def pose(s, t): pass
class Pop(Card):
    def __init__(s, S, clip, tile, at, until=1e9, side=.40, width=1.25, ratio=(3, 4), yaw=None, face=None, light=.6, back=None, style=None, place=None, aside=0., wait=0.):
        """folds up from the edge of its tile, hinge below, in half a beat with a firm stop, and stays (until = beat at which it folds down again). side + = towards the water. wait = beats the piece stands before it comes"""
        Card.__init__(s, S, clip, tile, at, 1e9, face=face, yaw=yaw, side=side, width=width, ratio=ratio, lift=0., behind=0., light=light, back=back, style=style, place=place, aside=aside); s.until = until; s.wait = wait; s.c = s; s.pop = 1
    def sway(s, u): return .8 * smo(1, 3, u) * math.sin(u * .8)      # degrees it turns by itself while it stands, u = beats since `at`
    def give(s, t): u = t - s.at; return -.030 * math.exp(-u * 3.4) * math.sin(u * 9.) if u > 0 else 0.
    def where(s, t):
        u = (t - s.at - s.wait) * BEAT / FPS; v = clamp((t - s.until) / .5); k = min(1., u / .20); rise = 1 - (1 - k) ** 2.4; over = 7.5 * math.exp(-11 * max(0, u - .20)) * math.sin(30 * max(0, u - .20)); on = u > 0 and v < 1; b = rise * (1 - io(v, 2.2))
        return dict(on=on, open=b, z=0., turns=0., size=smo(0, .85, b), flat=1 - b, away=0., home=0., tilt=over * (v <= 0), roll=0., side=0, other=None, shown=smo(0, .10, b), yaw=s.sway(t - s.at), glow=s.light * (smo(0, .1, u) * (1 - .8 * smo(.2, 1.1, u))) * (v < 1), swing=0.)
    def picture(s, t): o = s.where(t); return [(0, s.clips[0][1], max(0., (t - s.at - .2) * BEAT / FPS), o['shown'])] if o['on'] else []
# ------------------------------------------------------------------ for film.py: the matte and the corners
def passes(S):
    """once, after the scene is built: an extra output with the coverage of the pictures"""
    s = bpy.context.scene; v = bpy.context.view_layer
    if not ALL or 'cards' in [a.name for a in v.aovs]: return
    a = v.aovs.add(); a.name = 'cards'; a.type = 'COLOR'; g = bpy.data.node_groups.new('cards', 'CompositorNodeTree'); s.compositing_node_group = g; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N, K = g.nodes, g.links
    r, o, f, d = (N.new(k) for k in ('CompositorNodeRLayers', 'NodeGroupOutput', 'CompositorNodeOutputFile', 'CompositorNodeDenoise')); K.new(r.outputs['Image'], o.inputs[0]); K.new(r.outputs['cards'], d.inputs[0]); d.inputs['HDR'].default_value = False
    f.name = 'cards file'; f.directory = FILM; f.file_name = 'm-'; f.file_output_items.new('RGBA', 'cards'); q = f.format; q.media_type = 'IMAGE'; q.file_format = 'PNG'; q.color_mode = 'RGB'; q.color_depth = '8'; q.compression = 15; q.color_management = 'OVERRIDE'; q.view_settings.view_transform = 'Raw'; K.new(d.outputs[0], f.inputs[0]); s.render.use_compositing = True
def aim_file(path):
    """the next frame writes its matte next to `path`"""
    f = bpy.context.scene.compositing_node_group.nodes['cards file']; f.directory = os.path.dirname(path) + '/'; f.file_name = os.path.basename(path)[:-4] + '-m-'; return path[:-4] + '-m-cards.png', path[:-4] + '-matte.png'
SUBS = 5
class Path:
    """where the pictures are on the screen, in every frame and between two frames, exactly as the renderer moves things"""
    def __init__(s, S, cfg, F): s.S, s.cfg, s.F, s.k = S, cfg, F, {}
    def note(s, f):
        c = s.S.C; d = c.data; q = lambda o: (*o.location, *o.rotation_euler, *o.scale); s.k[f] = dict(cam=(*q(c), d.lens, d.dof.focus_distance if d.dof.use_dof else 0., d.dof.aperture_fstop), card=[None if e.root.hide_render else q(e.root) for e in ALL], pic=[e.picture(getattr(e, 'clock', float)(f / BEAT)) for e in ALL])      # clock: a card in a take that was drawn out later (film.shot longer=)
    def between(s, f, u):
        a, b = s.k.get(f), s.k.get(f + (1 if u >= 0 else -1)); w = abs(u); m = lambda p, q: p if q is None or w == 0 else [x + (y - x) * w for x, y in zip(p, q)]; return m(a['cam'], b and b['cam']), [None if p is None else m(p, b and b['card'][i]) for i, p in enumerate(a['card'])]
    def corners(s, e, k, cam, card):
        W, H = s.cfg['res']; M = lambda q: Matrix.LocRotScale(Vector(q[:3]), Euler(q[3:6]), Vector(q[6:9])); C = Matrix.LocRotScale(Vector(cam[:3]), Euler(cam[3:6]), None).inverted(); R = C @ M(card); y = -getattr(e, 'face_depth', e.T / 2 + .012); x = e.pw / 2; g = -1 if k else 1; P = []
        fx = cam[9] / 36 * (max(W, H) / W); fy = cam[9] / 36 * (max(W, H) / H)
        for a, z in ((-x, e.z0 + e.ph), (x, e.z0 + e.ph), (x, e.z0), (-x, e.z0)):
            v = R @ Vector((a * g, y * g, z))
            if v.z > -.02: return None, 0, 0
            P.append((.5 + v.x / -v.z * fx, .5 - v.y / -v.z * fy))
        n = (R.to_3x3().inverted().transposed() @ Vector((0, -g, 0))); m = R @ Vector((0, y * g, e.z0 + e.ph / 2)); d = -m.z; F_ = cam[10]; blur = 0. if not F_ else cam[9] / 1000 / cam[11] * abs(d - F_) / d / (F_ * 36 / cam[9])      # disc, as a part of the height
        return P, n.dot(-m) > 0, blur
    def book(s):
        """channels, then the table events.py reads"""
        box = {}
        for i, e in enumerate(ALL):
            for f in s.F:
                cam, cards = s.between(f, 0)
                if cards[i] is None: continue
                for k, *_ in s.k[f]['pic'][i]:
                    P, front, bl = s.corners(e, k, cam, cards[i])
                    if P and front:
                        X, Y = [p[0] for p in P], [p[1] for p in P]; B = (min(X) - .06, min(Y) - .04, max(X) + .06, max(Y) + .04)
                        if B[0] < 1 and B[2] > 0 and B[1] < 1 and B[3] > 0: box.setdefault(i, {})[f] = B
        ch = {}
        for i in sorted(box, key=lambda i: min(box[i])):      # a channel is shared by cards that never touch on the screen
            bad = {c: 0 for c in range(3)}
            for j, c in ch.items(): bad[c] += sum(1 for f in box[i] if f in box[j] and (lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])(box[i][f], box[j][f]))
            ch[i] = min(bad, key=lambda c: (bad[c], c)); bad[ch[i]] and print(f'CARDS {ALL[i].clips[0][1]} shares a channel in {bad[ch[i]]} frames', flush=True)
        for i, e in enumerate(ALL):
            for o in e.faces: o.pass_index = ch.get(i, 0) + 1
        sh = (s.cfg['blur'] or 0.) / 2; U = [sh * (2 * j / (SUBS - 1) - 1) for j in range(SUBS)]; out_ = {}
        for f in s.F:
            row = []; sub = [s.between(f, u) for u in U]
            for i, e in enumerate(ALL):
                if i not in ch or s.k[f]['card'][i] is None: continue
                for k, clip, sec, shown in s.k[f]['pic'][i]:
                    Q = []; bl = 0.
                    for cam, cards in sub: P, front, b = s.corners(e, k, cam, cards[i]) if cards[i] else (None, 0, 0); Q.append([[round(v, 6) for v in p] for p in P] if P and front else None); bl = max(bl, b)
                    if any(Q): row.append(dict(card=i, clip=clip, time=round(sec, 4), channel=ch[i], shown=round(shown, 3), blur=round(bl, 6), quads=Q))
                    if any(Q) and hasattr(s.S, 'card_water'): s.S.card_water(row[-1], e, f)
            if row: out_[str(f)] = row
        return dict(take=s.cfg['n'], beats=s.cfg['beats'], beat=BEAT, fps=FPS, handle=HANDLE, shutter=s.cfg['blur'], res=s.cfg['res'], ratio=[[e.pw, e.ph] for e in ALL], cards=[dict(clips=[[a, c] for a, c in e.clips], at=e.at, up=UP, opened=e.at + UP, shut=None if e.pop else e.shut) for e in ALL], frames=out_)
