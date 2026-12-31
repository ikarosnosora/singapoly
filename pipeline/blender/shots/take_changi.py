"""Two long takes at Changi: A3 (morning: the shoe and bag jump out of their photographs, the durian drops in, the die is thrown) and I (195–226, dusk: the Rain Vortex, an album, the departing plane and the cloud).
world(S) is the ground both stand on; take C calls it too, right after S.city().   python shots/take_changi.py   prints speed and turning speed of both cameras, frame by frame, and what they come close to."""
import os, sys
if __name__ == '__main__': sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from film import *
import random, film, changi as C, joints as J
from fx import event, impact
import numpy as np
from changi import K, act, lands, gaze, add, D, Rd
TOP = L.GROUND + .130; UPZ = Vector((0, 0, 1))
# ---------- smooth things
def mj(u): u = clamp(u); return u * u * u * (10 + u * (6 * u - 15))      # a step without a corner: place, speed and acceleration all begin and end at nothing
def way(t, v, *steps):
    """v, then steps (from, to, new value); they may overlap, the sum stays smooth"""
    x = v if not hasattr(v, '__len__') else np.array(v, float); last = x
    for a, b, w in steps: w = w if not hasattr(w, '__len__') else np.array(w, float); x = x + (w - last) * mj((t - a) / (b - a)); last = w
    return x
def run_in(t, a, b):
    """distance covered at a speed that grows from 0 at a to 1 at b and stays 1"""
    u = (t - a) / (b - a)
    return 0. if u <= 0 else (b - a) * (u ** 4 * (u * u - 3 * u + 2.5)) if u < 1 else (b - a) * .5 + (t - b)
def orbit(T, dist, az, el):
    """camera place from what it looks at: distance, compass of the side it stands on (degrees, 0 = east, -90 = south), height angle"""
    a, e = Rd(az), Rd(el); return (T[0] + dist * math.cos(e) * math.cos(a), T[1] + dist * math.cos(e) * math.sin(a), T[2] + dist * math.sin(e))
def polar(p, T): v = Vector(p) - Vector(T); return v.length, D(math.atan2(v.y, v.x)), D(math.asin(v.z / v.length))
def spot(tile, side=0., z=TOP): x, y, h = ring(tile); return Vector((x - math.sin(h) * side, y + math.cos(h) * side, z))      # side + = towards the sea
def hd(v): return math.atan2(v[0], -v[1])      # heading for Stage.set: nose along v
def show(r, on):
    for o in (r, *r.children_recursive):
        if o.get('kept_hidden') is None: o['kept_hidden'] = bool(o.hide_render)
        o.hide_render = not on or bool(o['kept_hidden'])
def part(r, name): return next(o for o in r.children_recursive if o.get('piece_part') == name)
def on_card(ev, u, v, out_=0.):
    """a point of the picture (0..1 from the left, from the top), that far in front of it, when the card stands"""
    q = Vector(((u - .5) * ev.w * .90, -.025 - out_, ev.w * .05 + ev.ph * (1 - v))); return Vector((*ev.p, TOP + ev.lift)) + Matrix.Rotation(ev.yaw, 3, 'Z') @ q
# ---------- the ground of A3, C and I
PORT = dict(k=.80, yaw=190., at=(7.95, 2.72))      # the airport: inside the ring, where the stadium stands otherwise
def jewel_at():
    from airport import JX, JY; k = PORT['k']; a = Rd(PORT['yaw']); return Vector((PORT['at'][0] + k * (JX * math.cos(a) - JY * math.sin(a)), PORT['at'][1] + k * (JX * math.sin(a) + JY * math.cos(a)), L.GROUND + .008))
def world(S, dusk=False):
    """moves the airport behind tiles 0..2 (as in shot 11), hides the stadium, clears what grew there. Call it once, right after S.city(...)"""
    port = next((o for o in S.objs if o.name == 'airport'), None)
    for o in S.objs:
        if o.name == 'stadium': o.hide_render = True
    if port:
        at(port, (*PORT['at'], L.GROUND + .008), (0, 0, Rd(PORT['yaw'])), PORT['k']); j = next(o for o in port.instance_collection.objects if o.name.split('.')[0] == 'jewel')
        if not j.get('turned'): j.rotation_euler.z = Rd(39 - PORT['yaw']); j.scale.z = 1.25; j['turned'] = 1
        if S.cfg['n'] in ('A3','C'):
            from models import jewel_exterior
            jewel_exterior.daylight(port)
    C.mow(S, 10.05, 14, -2.2, 1.6); C.mow(S, 10.55, 14, 1.5, 4.2); C.mow(S, 6.2, 10.0, .9, 4.0); S.clear(6.3, 9.8, .9, 3.9); C.joints(S, -4, -3, -2, -1, 0, 1, 2, 3)
    k = PORT['k']; R = Matrix.Rotation(-Rd(PORT['yaw']), 3, 'Z'); c = Vector((*PORT['at'], 0)); done = []
    def free(t):      # film.make plants the meadow after us: nothing roots in the apron
        if done: return
        done.append(1)
        for o in bpy.context.scene.objects:
            if o.name.startswith(('meadow.raintree', 'fab.', 'green.')):
                p = R @ (o.location - c)
                if abs(p.x) < 1.66 * k and abs(p.y) < 1.12 * k: o.hide_render = True
    S.live(free); return port
def die_rest():
    """where the first throw lies at the end of A3: (place, rotation), scale .5. Flat on the lawn in front of the shoe and the durian"""
    # The five stays on top. Put the corner between three and six towards
    # the camera and leave the toe clear through the turn into C.
    return Vector((11.36, 2.03, L.GROUND + .028 + .25)), (0, 0, Rd(-10.))
# ---------- cloud: soft white shapes the camera really flies through, and a plate before the lens for the frames in which everything is white
class Cloud:
    def __init__(s, S, puffs, glow=(1., .985, .96), k=None):
        """puffs = [(place, size, facing vector, seed)]. s.plate(alpha per t) = set by s.veil"""
        import sky; s.S = S; s.puffs = []; s.air = []      # k = None: the plate is exactly joints.WHITE on the screen, as in take_open
        for i, (p, size, face, seed) in enumerate(puffs):
            m = bpy.data.materials.new(f'cloud puff {i}'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); N = lambda q, **kv: (lambda o: ([setattr(o, a, b) for a, b in kv.items()], o)[1])(n.new(q))
            tc = N('ShaderNodeTexCoord'); no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.3; no.inputs['Detail'].default_value = 7; no.inputs['Roughness'].default_value = .58; mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed * 3.7, seed * 1.3, seed); l.new(tc.outputs['Generated'], mp.inputs[0]); l.new(mp.outputs[0], no.inputs['Vector'])
            di = N('ShaderNodeVectorMath', operation='DISTANCE'); di.inputs[1].default_value = (.5, .5, .5); l.new(tc.outputs['Generated'], di.inputs[0]); ed = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); l.new(di.outputs['Value'], ed.inputs[0]); [setattr(ed.inputs[j], 'default_value', v) for j, v in ((1, .12), (2, .50), (3, 1.), (4, 0.))]
            wi = N('ShaderNodeMath', operation='MULTIPLY_ADD'); l.new(no.outputs[0], wi.inputs[0]); wi.inputs[1].default_value = 2.6; wi.inputs[2].default_value = -.80; ad = N('ShaderNodeMath', operation='ADD'); l.new(wi.outputs[0], ad.inputs[0]); l.new(ed.outputs[0], ad.inputs[1]); rim = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); l.new(di.outputs['Value'], rim.inputs[0]); [setattr(rim.inputs[j], 'default_value', v) for j, v in ((1, .26), (2, .50), (3, 1.), (4, 0.))]; sh = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); l.new(ad.outputs[0], sh.inputs[0]); [setattr(sh.inputs[j], 'default_value', v) for j, v in ((1, .92), (2, 1.42), (3, 0.), (4, .94))]
            cd = N('ShaderNodeCameraData'); nr = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); l.new(cd.outputs['View Distance'], nr.inputs[0]); [setattr(nr.inputs[j], 'default_value', v) for j, v in ((1, .05), (2, .55 * size), (3, 0.), (4, 1.))]
            sr = N('ShaderNodeMath', operation='MULTIPLY'); l.new(sh.outputs[0], sr.inputs[0]); l.new(rim.outputs[0], sr.inputs[1]); a0 = N('ShaderNodeMath', operation='MULTIPLY'); l.new(sr.outputs[0], a0.inputs[0]); l.new(nr.outputs[0], a0.inputs[1]); al = N('ShaderNodeMath', operation='MULTIPLY'); l.new(a0.outputs[0], al.inputs[0]); al.inputs[1].default_value = 1.; s.air.append(al.inputs[1])
            em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*glow, 1); ws = N('ShaderNodeMapRange'); l.new(ad.outputs[0], ws.inputs[0]); [setattr(ws.inputs[j], 'default_value', v) for j, v in ((1, .9), (2, 1.6), (3, .62), (4, 1.7))]; l.new(ws.outputs[0], em.inputs[1])
            tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); l.new(al.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], N('ShaderNodeOutputMaterial').inputs['Surface'])
            o = s.sheet(f'cloud puff {i}', m); o.location = p; o.scale = (size, size, 1); o.rotation_euler = Vector(face).to_track_quat('Z', 'Y').to_euler(); s.puffs.append(S.track(o))
        m = bpy.data.materials.new('cloud plate'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = (*(sky.negative(np.array([J.WHITE], 'f4'))[0].tolist() if k is None else glow), 1); em.inputs[1].default_value = k or 1.; mx = n.new('ShaderNodeMixShader'); l.new(n.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n.new('ShaderNodeOutputMaterial').inputs['Surface']); s.mix, s.em = mx.inputs[0], em; s.p = s.sheet('cloud plate', m); S.track(s.p)
    def sheet(s, name, m):
        me = bpy.data.meshes.new(name); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = link(bpy.data.objects.new(name, me)); o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = o.visible_volume_scatter = False; return o
    def veil(s, fn): s.S.live(lambda t: setattr(s.mix, 'default_value', clamp(fn(t))))
    def grow(s, fn): s.S.live(lambda t: [setattr(q, 'default_value', clamp(fn(t))) for q in s.air])      # the shapes come out of clear air
    def ride(s, cam_, on=True):
        """keeps the plate before the lens"""
        p, T, lens = cam_; f = (Vector(T) - Vector(p)).normalized(); s.p.location = Vector(p) + f * .10; s.p.rotation_euler = (-f).to_track_quat('Z', 'Y').to_euler(); s.p.scale = (.10 * 60 / lens,) * 3; s.p.hide_render = not on; [setattr(o, 'hide_render', not on) for o in s.puffs]
# ---------- A3
TRIO = J.A3_C['pieces']
CARD1 = dict(tile=.88, side=-.60, width=2.0, behind=0.); CARD2 = dict(tile=-1.12, side=-.72, width=2.0, behind=0.)
def base_of(q): return spot(q['tile'], q['side'], 0.)
AZ1, AZ2 = -62., -32.4; c1, c2 = base_of(CARD1), base_of(CARD2); n1, n2 = (Vector((math.cos(Rd(a)), math.sin(Rd(a)), 0)) for a in (AZ1, AZ2))
MID = 1.66      # height the camera looks at while a card stands
JC = J.A3_C; JD, JA, JE = polar(JC['cam'][0], JC['cam'][1])
JF = (Vector(JC['focus']) - Vector(JC['cam'][0])).dot((Vector(JC['cam'][1]) - Vector(JC['cam'][0])).normalized())
BENCH = 5.5 + event.DOWN
BAG_LIFT, BAG_LAND = 113 / BEAT, 121 / BEAT
SHUT = BAG_LAND + 3 / BEAT
CLEAR = SHUT + event.DOWN
DROP = 148 / BEAT
READ = 200 / BEAT      # only the backpack moves, after 18 still frames
def camA(t):
    """-> place, target, lens, fstop, focus distance"""
    v = np.array(JC['speed']); g = -.85 * (1 - mj((t - BENCH) / 1.01)) + (t - 15.) * mj((t - 13.93) / 1.07)
    # Turn round the bench. The high clouds slide above the still card,
    # then the camera holds from the bag's takeoff until the card is down.
    T = way(t, (9.95, 1.3, .8), (-1.5, 2.9, (c1.x - .05, c1.y - .03, MID)), (2.9, 5.6, (c1.x - .04, c1.y - .01, MID + .01)),
            (BENCH, 7.26, (c2.x + .028, c2.y + .069, MID)),
            (CLEAR, 10.31, (10.67, 2.38, 1.06)), (11.65, 12.94, (10.84, 2.17, .69)), (13.83, 15., np.array(JC['cam'][1]))) + v * g
    ld = way(t, math.log(21.), (-1.9, 3.0, math.log(4.32)), (3.0, 5.7, math.log(4.18)), (5.2, 6.0, math.log(4.5)),
             (BENCH, 7.28, math.log(4.03)), (CLEAR, 10.30, math.log(4.94)), (11.68, 12.92, math.log(3.54)), (13.83, 15., math.log(JD)))
    az = way(t, -84., (-1., 3.3, AZ1 - 1), (3., 5.7, AZ1 + 2.5), (BENCH, 7.30, -22.2), (7.14, BAG_LIFT, -20.4),
             (CLEAR, 10.3, -37.), (11.66, 12.92, -43.), (13.83, 15., JA))
    el = way(t, 52., (-.7, 3.2, 0.), (2.9, 5.7, .6), (BENCH, 7.28, 0.),
             (CLEAR, 10.30, 14.), (11.66, 12.92, 41.), (13.87, 15., JE))
    lens = way(t, 30., (0., 3., 35.), (BENCH, 7.26, 35.65), (CLEAR, 10.30, 35.))
    # Give the tower room on the way down, then ease out with the shoe.
    lead = mj((t - .22) / .68) - mj((t - .90) / 1.68)
    room = mj((t - 2.64) / 2.48) - mj((t - BENCH) / 1.01)
    T -= np.array(UPZ.cross(n1)) * (.55 * lead + .214 * room)
    az -= 7.6 * room
    el += room
    lens *= 1 - .06 * lead - .28 * room
    f = math.exp(way(t, math.log(60.), (.5, 3., math.log(9.)), (CLEAR, 10.26, math.log(18.)), (11.05, 11.64, math.log(25.)), (13.85, 15., math.log(16.)))) + 10 * lead + 12 * room
    P = orbit(T, math.exp(ld), az, el)
    foc = math.exp(ld) + way(t, 6., (.5, 2.8, 0.), (2., 3., -.14), (CLEAR, 10.3, -.06), (11.07, 11.63, -.87), (11.65, 12.9, -.40), (13.85, 15., JF - JD))
    return P, tuple(T), lens, f, foc
def leap(t, a, b, p, q, h):
    """through the air from p to q between two beats, h above the straight line; before a on p, after b on q"""
    u = clamp((t - a) / (b - a)); w = u; return Vector(p).lerp(Vector(q), w) + UPZ * 4 * h * u * (1 - u)

# A3 only. Distances along the runway are measured from main-wheel contact.
TOUCH = 73 / BEAT
COVERED = 122 / BEAT      # bench card covers even the west end of the runway
CONTACT = Vector((5.83, 5.17, .415))
INBOUND = Vector((-1., -.32, 0.)).normalized()
AIR_SCALE = .78

def runway(parts):
    """The far strip on the narrow strand behind Jewel. Same enamel as the apron."""
    from transit_parts import rrect, join
    tar = parts['runway'].data.materials[0]
    paint = parts['markings'].data.materials[0]
    stone = parts['plinth'].data.materials[0]
    bulb = mat('inset lights', '#FFF5DC', glow='#FFEBC7', glow_k=2.8, ao=0)
    bits = [prism(rrect(3.60, .97, .13), .26, stone, (.04, 0, -.275), r=.018),
            prism(rrect(3.50, .88, .10), .024, tar, (.04, 0, -.024), r=.006)]
    def stripe(x, y, w, h):
        bits.append(box((w, h, .003), (x, y, .0002), paint, r=.001))
    for side in (-1, 1):
        stripe(.04, side * .38, 3.29, .018)
        for j in range(4):
            stripe(-1.46, side * (.063 + j * .078), .27, .046)
        stripe(-.86, side * .21, .21, .065)
        for j in range(9):
            bits.append(blob(.014, bulb, rough=0, sub=2, loc=(-1.56 + .4*j, side * .413, .009)))
    for j in range(8):
        stripe(-1.10 + j * .38, 0, .20, .03)
    return at(join(bits, 'Changi • far runway'), CONTACT, (0, 0, math.atan2(INBOUND.y, INBOUND.x)))

def arrival(S, port):
    """Animate the one aeroplane already in airport.blend, pivot under the main gear."""
    parts = {o.name.split('.')[0]: o for o in port.instance_collection.objects}
    plane = S.track(parts['plane'])
    tower = S.track(parts['control-tower'])
    parked = plane.matrix_basis.copy()
    tower_scale = tower.scale.copy()
    local = port.matrix_basis.inverted()
    fans = [S.track(parts['plane-fan-' + side]) for side in ('L', 'R')]
    strip = S.track(runway(parts))
    white = mat('landing light', 'white', glow='#FFF4DA', glow_k=8., ao=0)
    lights = [blob(.021, white, rough=0, sub=2, loc=(s * .365, .012, .202)) for s in (-1, 1)]
    lights.append(blob(.017, white, rough=0, sub=2, loc=(0., -.518, .082)))
    for o in lights:
        bpy.context.scene.collection.objects.unlink(o)
        port.instance_collection.objects.link(o)
        o.parent = plane
        S.track(o)

    # Two low, soft wisps left at the contact patch. They drift off the
    # centre line, never follow the aircraft down the strip.
    smoke = mat('rubber haze', '#ECEBE6', rough=1, ao=0, spec=0)
    n, links = smoke.node_tree.nodes, smoke.node_tree.links
    fade = n.new('ShaderNodeMath')
    fade.operation = 'MULTIPLY'
    links.new(n.new('ShaderNodeObjectInfo').outputs['Alpha'], fade.inputs[0])
    rim = n.new('ShaderNodeMath')
    rim.operation = 'SUBTRACT'
    rim.inputs[0].default_value = 1.
    links.new(n.new('ShaderNodeLayerWeight').outputs['Facing'], rim.inputs[1])
    links.new(rim.outputs[0], fade.inputs[1])
    links.new(fade.outputs[0], n['Principled BSDF'].inputs['Alpha'])
    wisps = [S.track(blob(1., smoke, seed=j, rough=.16, sub=3, name='tyre smoke')) for j in range(2)]
    for o in wisps:
        o['tint'] = 1
        o.visible_shadow = o.visible_glossy = False

    # Clear only the strip. Restore the continuous coast under cover of
    # the bench card, including the exact parked pose seen in take C.
    coast = []
    def apron(t):
        if not coast:
            for o in bpy.context.scene.objects:
                if o.hide_render or not o.name.startswith(('fab.', 'green.', 'meadow.raintree', 'hdb.2')): continue
                v = o.location - CONTACT
                if abs(v.dot(INBOUND)) < 2.15 and abs(v.dot(UPZ.cross(INBOUND))) < .83:
                    coast.append(o)
        for o in coast: o.hide_render = t < COVERED
    S.live(apron)

    def move(t):
        a = t - TOUCH
        # A constant descent, then round off over the last half-beat.
        # Integrate the braking curve so speed falls smoothly to zero.
        travel = 1.07 * (a - run_in(a, 0., 2.14))
        height = .20 * run_in(-a, 0., .56) + .042 * max(0., -a)
        pitch = way(a, 2.5, (-.64, -.04, 6.5), (0., .61, 0.))
        # The rear tyres are .029 aft of the pivot (airport.plane).
        p = CONTACT + INBOUND * travel + UPZ * (height + AIR_SCALE * .029 * math.sin(Rd(pitch)))
        # Lift the cab clear of the flight path. The tower leaves the frame
        # during the turn and returns at the shared scale for the die.
        tower.scale = (.95, .95, 1.18) if t < COVERED else tower_scale
        strip.hide_render = t >= COVERED
        if t < COVERED:
            at(plane, local @ p, (-Rd(pitch), 0, hd(INBOUND) - port.rotation_euler.z), AIR_SCALE / port.scale.x)
        else:
            plane.matrix_basis = parked
        for fan in fans: fan.rotation_euler.y = 9 * travel if t < COVERED else 0.
        for o in lights: o.hide_render = t >= 7.
        for i, o in enumerate(wisps):
            u = clamp((a - i * .035) / .58)
            o.hide_render = not 0 < u < 1
            o.location = CONTACT + Vector((.25 * u - .04 * i, .07 - .15 * i, .025 + .105 * u))
            o.scale = (.07 + .22 * u, .05 + .10 * u, .031 + .086 * u)
            o.color = (1, 1, 1, .74 * mj(u * 6) * (1 - mj(u)))
    return move

# A3, local 30 fps frames. Backsolve the tumbling orientations from the
# edge that must meet the board on the last bounce.
HIT, SKIP, EDGE, FLAT, ROCK, STILL = 163, 169, 173, 178, 180, 182
def first_throw(die):
    rest, angles = die_rest()
    # The two strikes are on sand. The rim rolls up onto the lawn.
    yaw = Matrix.Rotation(angles[2], 3, 'Z')
    die.scale = (.5,) * 3
    # Use the actual casting, including the rounding of the corners.
    verts = np.empty(len(die.data.vertices) * 3, 'f')
    die.data.vertices.foreach_get('co', verts)
    verts = verts.reshape(-1, 3) * .5
    def support(R):
        return -float(np.einsum('ij,j->i', verts, np.asarray(R[2], 'f')).min())

    # Integrate the radius to the tangent plane. The instantaneous point
    # of contact is at rest as the die tips over the rim and rocks back.
    tip = 61
    radius = np.array([support(Matrix.Rotation(Rd(a), 3, 'X')) for a in range(tip + 1)])
    arc = np.r_[0., np.cumsum(radius[1:] + radius[:-1]) * Rd(.5)]
    def roll(a):
        R = yaw @ Matrix.Rotation(Rd(a), 3, 'X')
        shift = math.copysign(np.interp(abs(a), range(tip + 1), arc), a)
        return rest + yaw @ Vector((0, -shift, support(R) - .25 - .0055 * mj(a / 15.))), R

    # Gravity is the same on each flight. The impact impulses change the
    # velocity of the centre and the spin axis separately at each bounce.
    gravity = .074
    def spin(axis, speed, dt):
        return Matrix.Rotation(Rd(speed * dt), 3, Vector(axis).normalized())
    p3, r3 = roll(tip)
    def first(dt): return spin((-1., .74, .66), 42., dt)
    def second(dt): return spin((-1., -.44, .36), 24., dt)
    def third(dt): return spin((-1., .15, -.24), 14., dt)
    r2 = third(SKIP - EDGE) @ r3
    r1 = second(HIT - SKIP) @ r2
    p2 = Vector((11.38, 1.67, L.GROUND + .003 + support(r2)))
    p1 = Vector((11.59, 1.53, L.GROUND + .001 + support(r1)))
    def arc_pose(f, a, b, p, q, turn, end):
        u = (f - a) / (b - a)
        return p.lerp(q, u) + UPZ * (.5 * gravity * (f - a) * (b - f)), turn(f - b) @ end

    def pose(f):
        if f < HIT:
            d = f - HIT
            return p1 + Vector((-.157 * d, .19 * d, -.65 * d - .5 * gravity * d * d)), first(d) @ r1
        if f < SKIP: return arc_pose(f, HIT, SKIP, p1, p2, second, r2)
        if f < EDGE: return arc_pose(f, SKIP, EDGE, p2, p3, third, r3)
        if f < FLAT:
            u = (f - EDGE) / (FLAT - EDGE)
            return roll(tip * (1 - u * (.76 + .24 * u)))
        if f < ROCK: return roll(-5.2 * C.hop_arc((f - FLAT) / (ROCK - FLAT)))
        if f < STILL: return roll(1.65 * C.hop_arc((f - ROCK) / (STILL - ROCK)))
        return rest, yaw
    def toss(t):
        f = t * BEAT
        show(die, f >= 152)
        p, R = pose(max(152, f))
        die.location, die.rotation_euler = p, R.to_euler()
    # What the ground feels, for fx/impact.throw: the lowest part of the casting at each strike, and where it is going.
    def mark(f, q):
        p, R = pose(f)
        v = verts @ np.asarray(R, 'f').T
        low = v[v[:, 2] < v[:, 2].min() + .004].mean(0)
        return p + Vector(low.tolist()), f, math.atan2((q - p).y, (q - p).x)
    toss.hits = [mark(HIT, p2), mark(SKIP, p3), mark(EDGE, rest)]
    toss.flat = rest, angles[2], .25, FLAT
    return toss

@shot(203, beats=15, light='day', name='A3', sky=[(0, 'morning')])
def morning(S):
    from coast import leaps, S_
    C.city(S, skip=('sentosa', 'skywalk', 'skyhelix', 'port')); land = arrival(S, world(S)); import dice
    shoe, bag = S.piece('shoe'), S.piece('backpack'); fruit = C.Fruit(S); die = S.track(dice.die(5)); toss = first_throw(die); dust = impact.throw(S, toss.hits, toss.flat)
    e1 = event.Card(S, 'open/bench', at=1.5, hold=3., face=tuple((c1 + n1 * 5)[:2]), **CARD1); e2 = event.Card(S, 'open/9', at=BENCH, hold=SHUT - BENCH - event.UP, face=tuple((c2 + n2 * 5)[:2]), **CARD2)
    fly = [camA(t) for t in (.35, .62, .9, 1.2, 1.5)]; cl = []
    for i, (p, T, *_ ) in enumerate(fly): f = (Vector(T) - Vector(p)).normalized(); r = f.cross(UPZ).normalized(); u = r.cross(f); s_ = (-1) ** i; cl += [(Vector(p) + f * 1.6 + r * s_ * (.55 + .25 * i) + u * (.2 - .22 * i), 3.4 - .2 * i, -f, i + 1)]
    cloud = Cloud(S, cl); cloud.veil(lambda t: 1 - mj(t / .45)); base = {r.name: part(r, 'base') for r in (shoe, bag)}
    s1, b1, d1 = (spot(*TRIO[k][:2]) for k in ('shoe', 'backpack', 'durian')); hs, hb, hf = (ring(TRIO[k][0])[2] + math.pi / 2 + Rd(TRIO[k][2]) for k in ('shoe', 'backpack', 'durian'))
    def birth(r, ev, t, uv, t0, t1, t2, small, place, head0, head1, h, tilt):
        """out of the photograph: from t0 it swells out of the picture where it is seen there, from t1 it is in the air, on t2 it stands on its tile. -> True while it is not yet on its own feet"""
        show(r, t >= t0); b = base[r.name]; b.scale = (max(.02, mj((t - t1 - .12) / (t2 - t1 - .2))),) * 3
        if t >= t2: return False
        w = mj((t - t0) / (t1 - t0)); dip = math.sin(math.pi * clamp((t - t1 + .22) / .22)) if t < t1 else 0.; p0 = on_card(ev, *uv, -.10 + .40 * w); k = mj((t - t1 + .05) / (t2 - t1)); sc = (small + (.66 - small) * w) * (1 - k) + .86 * k
        if r is shoe: u = clamp((t - t0) / .30); sc *= max(.02, 1 - (1 - u) ** 3 * math.cos(u * 4.2))      # nothing stood there before: it pops up on the seat
        p = leap(t, t1, t2, p0, place, h); hh = head0 + math.remainder(head1 - head0, math.tau) * mj((t - t1) / (t2 - t1)); sq = 1 - .13 * dip; S.set(r, p - UPZ * (.05 * dip), hh, scale=(sc / sq ** .5, sc / sq ** .5, sc * sq), pitch=0); q = mj((t - t1) / .25); e = 1 - k
        act(r, fore=tilt * e, lean=0, swing=.8 * math.sin(math.pi * k), stretch=1 + .10 * math.sin(math.pi * k)); return True
    def go(t):
        e1.pose(t); e2.pose(t); cam = camA(t); land(t)
        v = t - DROP
        # shoe: off the bench in the picture, onto the tile; looks up at the card; later at the bag, at the thing that falls between them, then holds for the throw
        if not birth(shoe, e1, t, (.654, .765), 3.5, 4.2, 4.857, .40, s1, hd(n1) + Rd(28), hd(n1) + Rd(-62), .20, 24.):
            look = K(t, (5.05, 0.), (5.45, 16., 'out'), (BENCH, 16.), (6.65, 3.), (7.2, 9.), (BAG_LAND, 9.), (10.18, 0.), (DROP, 0.), (DROP + .12, 9., 'out'), (11.05, 0.))
            h = K(t, (5.0, -62.), (5.45, -128.), (BENCH, -128.), (6.85, -205., 2.4), (CLEAR, -205.), (10.25, D(math.remainder(hs - hd(n1), math.tau))))
            st = K(v, (0., 0.), (.10, 1., 'out'), (.48, 0.)); q = lands(shoe, t, 4.857, .0); away = (s1 - d1).normalized(); up = gaze(shoe, s1 + away * .10 * st, hd(n1) + Rd(h), look, 15); act(shoe, **add(q, dict(fore=up, lean=5 * st, stretch=1 + .04 * st, swing=.5 * st)))
        # bag: out of the photograph
        if not birth(bag, e2, t, (.83, .675), 7.57, BAG_LIFT, BAG_LAND, .60, b1, hd(n2) + Rd(12), hd(n2) + Rd(30), .16, -6.):
            look = K(t, (BAG_LAND, 0.), (9., 6.), (CLEAR, 6.), (10.3, 2.), (DROP, 2.), (DROP + .12, 9., 'out'), (11.05, 0.), (READ, 0.), (14.54, -14.), (14.82, 1.), (15., 0.))
            h = K(t, (BAG_LAND, 30.), (CLEAR, 30.), (10.25, D(hb - hd(n2)))) - TRIO['backpack'][2] * S_(-.2, .2, t - 15.)
            st = K(v, (0., 0.), (.12, 1., 'out'), (.48, 0.)); q = lands(bag, t, BAG_LAND, .0); away = (b1 - d1).normalized(); up = gaze(bag, b1 + away * .10 * st, hd(n2) + Rd(h), look, 11)
            # Match the first crouch and turn of the backpack in C.
            _, _, tall, fore, _ = leaps(t - 15., [(.12, 1., 0, 1, 1.24)], .26, .17)
            act(bag, **add(q, dict(fore=up + .6 * fore, lean=-5 * st, stretch=tall + .05 * st, swing=.5 * st)))
        # durian: nobody asked it
        u = -v; fall = 0. if u <= 0 else 9.5 * u + 3. * u * u; w = 7 * (1 - clamp(v / .49)) ** 1.5 * (v > 0); psi = math.tau * 2.4 * clamp(v / .49) ** .8; show(fruit.p, u < 1.1)
        fruit.put(d1, 0., 0., hf + Rd(K(v, (0., 27.), (.25, -4., 'out'), (.48, 0.))),
                  (w * math.cos(psi), w * math.sin(psi)),
                  (K(v, (0., -14.), (.12, 16., 'out'), (.3, -7.), (.5, 0.)), K(v, (0., 0.), (.12, 10., 'out'), (.33, -4.), (.5, 0.))),
                  K(v, (-.1, 1.08), (0., 1.06), (.07, .84, 'out'), (.25, 1.07), (.4, .985), (.5, 1.)), fall)
        toss(t); dust(t * BEAT)
        S.cam(*cam[:3], fstop=cam[3], focus=cam[4]); C.far(S); S.C.data.clip_start = .02; cloud.ride(cam[:3], t < 2.4)
    return go
# ---------- I  ·  from the mouth of the waterfall to the two tiles
import ride
AZI = -55.
CARDB = dict(tile=.5, side=0., width=2., behind=.68, lift=.52, ratio=(3,4))
nb = Vector((math.cos(Rd(AZI)), math.sin(Rd(AZI)), 0))
seat = spot(.5)
cb = seat - nb*CARDB['behind']
across = UPZ.cross(nb)
IN = ride.M
LAMP = 1.
OPEN, SHUT_I = 6.5, 26.5
# The album is eight beats longer than the take was built for.
# Everything keeps its times; only while all is quiet around the album the world runs slower: 15 beats of it in 23.
MORE, Q0, Q1 = 8., 9., 24.
def quiet(t):
    if t <= Q0: return t
    if t >= Q1+MORE: return t-MORE
    a, b = Q1-Q0+MORE, Q1-Q0; u = (t-Q0)/a; m = a/b
    return Q0 + b*(m*(u**3-2*u*u+u) + (3-2*u)*u*u + m*(u**3-u*u))
BOARD = SHUT_I + event.DOWN
# The green stock has 42 px of border on each side of its 1260 px die.
WINDOW = CARDB['width'] * (1-84/1260)
DIST = WINDOW * 35 / (20.25*.81)
FACE = CARDB['width']*.0125/2
MID_I = event.TOP + CARDB['lift'] + CARDB['width']/30 + WINDOW*2/3 - .10*DIST*36/35

class Album(event.Card):
    """The regular gold-and-green frame on a rigid, flat 3:4 display."""
    def __init__(self, S):
        super().__init__(S, 'home/album', at=OPEN-event.UP, hold=SHUT_I+MORE-OPEN,
                         face=tuple((seat+nb*5)[:2]), **CARDB)
        old = self.ph
        self.ph = self.pw*4/3
        self.h = self.ph + 2*self.z0
        for obj in self.parts + self.faces + self.backs:
            me = obj.data
            for v in me.vertices:
                x, y, z = v.co
                # Undo the paper's bow. Preserve the foil and the raised lip.
                v.co.y -= self.w*.0045*((2*x/self.w)**2-.33)
                v.co.z += (self.ph-old)*clamp((z-self.z0)/old)
            me.update()
        # Keep the varnish only on the printed border. Bounce light from
        # the display and the matte still come from the stock shader.
        tree = self.faces[0].data.materials[0].node_tree
        p = tree.nodes['Principled BSDF'].inputs['Coat Weight']
        alpha = next(n.outputs['Alpha'] for n in tree.nodes if n.type == 'TEX_IMAGE'
                     and n.outputs['Alpha'].is_linked)
        mask = tree.nodes.new('ShaderNodeMath')
        mask.operation = 'MULTIPLY'
        tree.links.new(p.links[0].from_socket,mask.inputs[0])
        tree.links.new(alpha,mask.inputs[1])
        tree.links.new(mask.outputs[0],p)

    def where(self,t):
        o = super().where(t)
        # Stop the pose one exposure early. No spring, glint or sway in
        # the whole 280-frame projection, even at the ends of the hold.
        if o['on']:
            k = mj((t-(OPEN-.28))/.20)
            o['tilt'] = o['roll'] = o['yaw'] = 0.
            if t <= SHUT_I+MORE:
                o['size'] += (1.-o['size'])*k
                o['z'] *= 1-k
                o['away'] *= 1-k
                o['glow'] += (.38-o['glow'])*k
        return o

    def picture(self,t):
        # compose/album.py includes one beat of head and a tail. Keep
        # the four-decimal timestamps on the intended side of floor().
        seconds = ((t-self.at)*BEAT + .002)/FPS
        return [(side,name,seconds,opacity)
                for side,name,_,opacity in super().picture(t)]

    def give(self,t):
        return super().give(t) * (1.-mj((t-OPEN+.38)/.3)+mj((t-SHUT_I-MORE)/.36))

def pool():
    o = jewel_at()
    o.z += .075 * PORT['k'] + .002
    return o

def camI(t):
    """Metres inside and board units outside. Keep the axis of the fall
    in sight through the glass, then pick up the tiles below our feet."""
    place, az, tilt, bank, lens = ride.view(t, pool())
    p = Vector(place)
    d = max(.09, math.hypot(p.x-pool().x,p.y-pool().y))
    f = Vector(ride.direction(az, tilt))
    dist = max(.078, d / max(.28, math.cos(Rd(tilt))))
    # At first the lens rides among drops. The long focus includes the
    # crossing beyond the water when the radius of the curve opens up.
    focus = dist * (1 + .10*mj((t-1.55)/.8))
    target = p + f*dist
    k = mj((t-3.53)/1.24)
    pair = Vector((10.38, 2.12, 1.0))
    # Follow the flight over the tile without ever aiming back under us.
    target = target.lerp(pair, k)
    focus += ((p-pair).length-focus)*k
    aperture = math.exp(way(t, math.log(1000.), (2.65,4.72,math.log(16.)),
                            (5.,6.35,math.log(112.)), (BOARD,BOARD+.85,math.log(36.))))
    if t > 4.52:
        # A horizontal axis square to the display, then a gentle tilt skyward.
        settle = mj((t-4.52)/1.84)
        lift = mj((t-5.12)/1.10)
        depart = mj((t-BOARD)/1.48)
        screen = Vector((cb.x,cb.y,MID_I))
        screen += Vector((.02,-.31,.42))*depart
        target = target.lerp(screen,lift)
        new = Vector(orbit(screen, DIST+FACE+.82*depart, AZI+39*depart, -7.*depart))
        p = p.lerp(new,settle)
        focus += ((p-target).length-FACE-focus)*settle
        focus += 4.8*mj((t-BOARD)/2.75)
    return tuple(p), tuple(target), lens, aperture, focus

def garden(S, clock=lambda t: t):
    """the inside of the Jewel (models/jewel_inside, one unit = 1 m) in its place under the glass of the airport, with its own lamps and the falling water. The hull of the toy is left out: this one has a real inside"""
    from fx import jewel; import kit
    port = next(o for o in S.objs if o.name == 'airport')
    # A.bring links a flat cast. Hiding a member invalidates Blender’s
    # recursive iterator, so keep a snapshot of the direct links.
    for o in port.instance_collection.objects[:]:
        if o.name.split('.')[0] in ('jewel', 'jewel-panels', 'jewel-grid', 'jewel-glass', 'jewel-base', 'veil', 'terraces', 'spray', 'skytrain', 'rain-vortex', 'mist', 'forest'): o.hide_render = True
    room = S.bring('jewel-inside',pool(),(0,0,Rd(ride.YAW)),IN)
    inside = list(room.children_recursive)
    ride.spill(S,room,clock)
    ride.basin(room)
    for q in inside:
        if q.name.startswith(('Fern', 'Bird nest')) and q.location.y < -24: q.scale.z *= .56
        # Keep the outside of the banked turn clear of the lowest crowns.
        u,v,h = q.location
        if q.name.startswith('tree') and 6<u<17 and -17<v<-5 and h<5:
            if h<1: q.scale.z *= .54
            elif u<13.5: q.scale *= .61
    jewel._playback(S, True); live = S.lives.pop()      # the baked water runs from -4 to 45; after that nobody is near enough to see it repeat
    cache = [None]
    evening_light = []
    leaves = [(o,tuple(o.rotation_euler)) for o in inside if o.name.startswith(('Fern','Bird nest'))][:32]
    def fall(t):
        # Same clock as the dive. From the seats we catch only a sliver
        # of Jewel in soft focus, at the very left of the picture.
        v = clock(t)
        f = film.tick(clamp(v,-4./BEAT,45./BEAT)) if v < 5.8 else round(clamp((v-6)*2,-4.,45.))
        warm = (.38 if S.cfg['n']=='I' else 1.) * mj((v-OPEN)/20.)
        for e, violet, gold in evening_light:
            e.color = violet.lerp(gold,warm)
        for i,(leaf,base) in enumerate(leaves):
            leaf.rotation_euler.x = base[0] + .042*mj((v-5.)/1.5)*math.sin(.91*v+i)
        if f != cache[0]:
            live(f/BEAT)
            cache[0] = f
    S.live(fall)
    bpy.context.view_layer.update(); M_ = Matrix.LocRotScale(room.location, room.rotation_euler, room.scale)
    def area(a, b, k, size, color): q = light('AREA', M_ @ Vector(a), M_ @ Vector(b), k=k * LAMP * IN * IN, size=size * IN, color=kit.lin(color)); q.visible_camera = q.visible_glossy = False; q.name = 'garden lamp'
    for x in (-18, 18): area((x, 11, 5), (x, 19, 27), 3000, 7, '#4695EE' if x < 0 else '#36EBBB'); area((x, -11, 12), (x, 0, 23), 1800, 6, '#5CA6FA')
    area((1, 7, 8), (0, 0, 31), 2900, 8, '#966DFC'); area((4, 6, 38), (0, 0, 16), 500, 9, '#5D92FF'); area((0, 1, 1.8), (0, 4, 0), 700, 5, '#53FDFF'); area((-3, -20, 12), (0, -17, 5), 1200, 6, '#FFCB98'); area((-26, -26, 20), (-30, 0, 14), 2600, 9, '#FFC58A'); area((26, -26, 20), (30, 0, 14), 2600, 9, '#FFC58A')
    for x in (-13,13):
        area((.52*x,-3,20),(x,14,13),3600,8,'#FFD7A4')
    for key in jewel.FALL.values():      # the colours thrown on the water are measured in its own metres, not in the board's
        t = bpy.data.objects[key].data.materials[0].node_tree
        for n in list(t.nodes):
            if n.type == 'NEW_GEOMETRY':
                for l in [l for l in t.links if l.from_socket == n.outputs['Position']]: q = t.nodes.new('ShaderNodeTexCoord'); t.links.new(q.outputs['Object'], l.to_socket)
        # The water at roof level catches violet light, not white sky.
        ramp = next(n for n in t.nodes if n.type == 'VALTORGB' and len(n.color_ramp.elements)==6)
        start = ('#38D9EF','#458BFF','#9065FD','#BC73FF','#FF9AD7','#FFD09B')
        end = ('#F69B61','#FFB35E','#FFBF6A','#FFD786','#FFDE94','#FFE7C0')
        for e,h,gold in zip(ramp.color_ramp.elements,start,end):
            evening_light.append((e,Vector(kit.rgba(h)),Vector(kit.rgba(gold))))
    q = random.Random(4); V, F = [], [[] for _ in range(4)]      # what one sees through the glass from outside: six floors of shops, lit
    for fl in range(6):
        for i in range(96):
            a0, a1 = (Rd(i * 3.75 + d_) for d_ in (.25, 3.5)); z0, z1 = fl * 5.4 + .9, fl * 5.4 + 4.5; b_ = len(V); V += [(49.3 * math.cos(a), 49.3 * math.sin(a), z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]; F[min(3, int(q.random() ** 1.5 * 4))].append((b_, b_ + 1, b_ + 2, b_ + 3))
    for i, k_ in enumerate((.22, .55, 1.0, 1.7)):
        m = bpy.data.materials.new(f'shop light {i}'); m.use_nodes = True; e = m.node_tree.nodes['Principled BSDF'].inputs; e['Base Color'].default_value = (.1, .06, .04, 1); e['Emission Color'].default_value = (1., .60, .27, 1); e['Emission Strength'].default_value = k_; m.cycles.emission_sampling = 'NONE'
        me = bpy.data.meshes.new(m.name); me.from_pydata(V, [], F[i]); me.materials.append(m); o_ = link(bpy.data.objects.new(m.name, me)); o_.parent = room
    shuttle = S.track(next(o for o in inside if o.name == 'Valley shuttle'))
    import jewel_room
    jewel_room.install(S,room,inside,clock)
    if S.cfg['n']=='I':
        from models import jewel_exterior
        jewel_exterior.evening(S,port,room,inside,clock)
    def pass_by(t):
        shuttle.location.x = -10.3 * clamp(clock(t)-2.52,-2.7,2.7)
    return pass_by

def seats():
    """Let the pieces interrupt the lamplight in the enamel. The same
    occlusion also colours the reflection under the turned brass feet."""
    from fx.panorama import Graph
    for name in ('tile.00','tile.01'):
        tile = bpy.data.objects.get(name)
        if not tile: continue
        for slot in tile.material_slots:
            m = slot.material
            if not m or not m.name.startswith('enamel-ivory'): continue
            slot.link = 'OBJECT'
            slot.material = m = m.copy()
            g = Graph(m.node_tree)
            bs = m.node_tree.nodes['Principled BSDF'].inputs
            occ = g.node('AmbientOcclusion',out='AO')
            occ.node.inputs['Distance'].default_value = .16
            # Damp the ambient glow only. The album lights the same enamel
            # through its other inlet and already has short-range occlusion.
            lamp = m.node_tree.nodes.get('Tile light')
            light_out = lamp.inputs[0] if lamp else bs['Emission Strength']
            # Broaden the reflection of the nearby rectangular rim lamp.
            coat = bs['Coat Roughness']
            if coat.links:
                m.node_tree.links.new(g.m('MAXIMUM',coat.links[0].from_socket,.086),coat)
            level = light_out.links[0].from_socket if light_out.links else light_out.default_value
            m.node_tree.links.new(g.m('MULTIPLY',level,g.m('MULTIPLY',occ,.33)),light_out)
            paint = bs['Base Color']
            gain = g.m('MULTIPLY_ADD',occ,.68,.32)
            m.node_tree.links.new(g.v('SCALE',paint.links[0].from_socket,gain),paint)
    rim = light('AREA',seat-across*1.16-nb*.51+UPZ*.74,seat+UPZ*.17,
                k=9.8,size=.74,size_y=.46,color=(1.,.45,.18))
    rim.visible_camera = False

@shot(204, beats=39, light='dawn', name='I', sky=[(0, 'dusk')], blur=.31)
def evening(S):
    import kit
    C.city(S, skip=('sentosa', 'skywalk', 'skyhelix', 'port'))
    world(S)
    train = garden(S)
    S.cfg['shutter'] = ride.RIDE.shutter
    kit.set_night(.72)
    shoe, bag, plane = S.piece('shoe'), S.piece('backpack'), C.Plane(S)
    # Present the outer, yellow quarter of the right shoe to the camera.
    part(shoe, 'shoe').scale.x = -1.
    # At this distance the original twill repeats in just over a pixel.
    # Match its pitch to the visible mesh of the shoe, on this bag only.
    cloth = next(o for o in bag.children_recursive if o.name.startswith('Bag • gussets'))
    weave = cloth.data.materials[0].node_tree.nodes['Weft']
    weave.inputs['Vector'].links[0].from_node.inputs['Scale'].default_value = 1.05
    card = Album(S)
    # Seat both turned bases on the enamel clear of the bevels.
    s = (seat-across*.228).lerp(spot(1.),.14)
    b = (seat+across*.228).lerp(spot(0.),.14)
    hc = hd(nb)
    # Soft reflected light on the backs of the two spectators.
    lamp = S.track(light('AREA',cb+UPZ*1.06,seat+UPZ*.29,k=0.,size=1.5,color=(1.,.78,.56)))
    lamp.visible_camera = lamp.visible_glossy = False
    seats()
    ride.sunset(S, OPEN, SHUT_I+MORE, lamp)
    # Three depths, all entering from the right. The nearer bank grows
    # into the final shared white with no second glimpse of the island.
    cloud = Cloud(S, [(Vector(), size, Vector((0,0,1)), i+11)
                      for i,size in enumerate((4.6, 3.7, 3.))], glow=(1.,.91,.83))
    cloud.grow(lambda t: .91*mj((quiet(t)-29.58)/.75))
    cloud.veil(lambda t: mj((quiet(t)-29.81)/1.04))

    def flight(t):
        # Enter across a clear patch of sky, bank into depth and recede.
        # The rig's origin is at the wheels, 26 cm below the fuselage.
        u = (t-BOARD-.09)/3.02
        p,T,lens,*_ = camI(t)
        f = (Vector(T)-Vector(p)).normalized()
        r = f.cross(UPZ).normalized()
        up = r.cross(f)
        x = .26 + 1.02*math.exp(-10.*(u-.015)) + .26*math.exp(-1.39*(u-.015))
        y = .363 - .114*mj((u+.04)/.82) + .032*mj((u-.65)/.4)
        d = 3.68*math.exp(1.67*(u-.14))
        return Vector(p) + d*(f + r*((x-.5)*20.25/lens) + up*((.5-y)*36/lens)) - UPZ*.26*plane.k

    def go(t):
        train(t)
        card.pose(t); give = card.give(t); t = quiet(t)
        lamp.data.energy = 3.1*mj((t-OPEN+.48)/.46)*(1-mj((t-SHUT_I)/.55))
        # They sit on the two inside edges of the tiles. One quiet lean
        # at the twelfth beat of the album, held until the plane takes off.
        lean = mj((t-OPEN-11.1)/1.72)
        for i, (piece,pos,turn,tilt,flex) in enumerate(((shoe,s,134.,14.,15.),(bag,b,-169.,10.,11.))):
            t0 = BOARD+.09*i
            listen = mj((t-t0)/.68)
            follow = mj((t-t0-.46)/1.78)
            turn += (1-2*i)*12*listen + 35*follow
            height = tilt + 12*listen - 8*follow
            pos = pos+UPZ*(give if i else 0.)
            up = gaze(piece,pos,hc+Rd(turn),height,flex)
            piece.location = pos+(piece.location-pos)*(.62/.86)
            piece.scale = (.62,)*3
            act(piece,fore=up,lean=2.*i*lean,stretch=1+.010*math.sin(2.25*t+1.5*i))
        if t >= BOARD-.21:
            a, b_ = flight(t), flight(t+.015)
            plane.fly(a,b_,0., 8.+4*mj((t-BOARD)/1.1), -13+17*mj((t-BOARD)/1.6), t)
        else:
            plane.fly((0,0,-30),(1,0,-30),0.)
        cam = camI(t)
        S.cam(*cam[:3], fstop=cam[3], focus=cam[4])
        if t < 3.53:
            _, a, e, bank, _ = ride.view(t, pool())
            ride.orient(S.C,a,e,bank)
        C.far(S)
        S.C.data.clip_start = .0008
        cloud.ride(cam[:3], t>29.56)
        if t>29.56:
            rot = S.C.rotation_euler.to_matrix()
            for i,o in enumerate(cloud.puffs):
                u = mj((t-29.52-.08*i)/1.38)
                o.location = Vector(cam[0])+rot@Vector((2.51-.28*i-2.92*u, .74-.64*i, -2.9+.53*i+.32*u))
                o.rotation_euler = S.C.rotation_euler
    return go
if __name__ == '__main__':
    def check(name, fn, n, beats):
        Q = [fn(i / BEAT) for i in range(-1, n + 2)]; f = [(Vector(q[1]) - Vector(q[0])).normalized() for q in Q]; v = [(Vector(b[0]) - Vector(a[0])).length * BEAT for a, b in zip(Q, Q[1:])]; w = [D(a.angle(b)) * BEAT for a, b in zip(f, f[1:])]
        print(name, 'frame beat  x y z   speed/beat  turn deg/beat'); [print(f'{i:4d} {i / BEAT:5.2f}  {Q[i + 1][0][0]:6.2f} {Q[i + 1][0][1]:6.2f} {Q[i + 1][0][2]:5.2f}  {v[i]:6.2f} {w[i]:6.1f}  lens {Q[i + 1][2]:.0f} f {Q[i + 1][3]:.0f}') for i in range(0, n + 1, 7)]
        dv = max(range(1, len(v)), key=lambda i: abs(v[i] - v[i - 1])); dw = max(range(1, len(w)), key=lambda i: abs(w[i] - w[i - 1])); print('largest change of speed', round(abs(v[dv] - v[dv - 1]), 2), 'at', dv / BEAT, ' of turning', round(abs(w[dw] - w[dw - 1]), 1), 'at', dw / BEAT)
    check('A3', camA, 15 * BEAT, 15); q = camA(15.); print('join', [round(x, 3) for x in (*q[0], *q[1])], JC['cam']); d = Vector(camA(15.02)[0]) - Vector(camA(14.98)[0]); print('speed at the join', [round(x / .04, 3) for x in d])
    check('I', camI, 31 * BEAT, 31); print('jewel', tuple(round(x, 2) for x in jewel_at()), 'cards', c1, c2, 'die', die_rest())
