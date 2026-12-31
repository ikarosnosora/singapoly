"""H / I share one rail, one roof and one clock. Time zero is the splice.
The vertical part is laid out in metres, from the floor of the Jewel up
through the water to the eye of the museum. No Euler pole at the nadir.
"""
import math
import numpy as np
import flight                # the path since 2026-12-30: one curve through H and the first three beats of I, without a corner
from flight import M, YAW, EYE, THROAT, ROOF

class Rail:
    """Monotone cubic, softened in time. End holds and runs of constant
    speed survive the filter. Each column is in its own physical units."""
    def __init__(self, knots, width=.12):
        knots = np.asarray(knots, float)
        t, y = knots[:, 0], knots[:, 1:]
        h = np.diff(t)[:, None]
        v = np.diff(y, axis=0) / h
        m = np.zeros_like(y)
        a, b = 2*h[1:] + h[:-1], h[1:] + 2*h[:-1]
        with np.errstate(divide='ignore', invalid='ignore'):
            m[1:-1] = np.where(v[:-1]*v[1:] > 0, (a+b)/(a/v[:-1]+b/v[1:]), 0)
        self.start, self.rate = t[0], 140
        n = round(4*width*self.rate)
        x = np.arange(round((t[-1]-t[0])*self.rate)+1)/self.rate + t[0]
        i = np.clip(t.searchsorted(x, 'right')-1, 0, len(t)-2)
        u = ((x-t[i])/(t[i+1]-t[i]))[:, None]
        z = (y[i] + u*u*(3-2*u)*(y[i+1]-y[i])
             + h[i]*u*(1-u)*((1-u)*m[i]-u*m[i+1]))
        g = np.exp(-.5*(np.arange(-n, n+1)/(width*self.rate))**2)
        self.data = np.stack([np.convolve(np.pad(col, n, 'edge'), g/g.sum(), 'valid') for col in z.T], axis=1)

    def __call__(self, t):
        p = max(0., min((t-self.start)*self.rate, len(self.data)-1.00001))
        i = int(p)
        return self.data[i] + (p-i)*(self.data[i+1]-self.data[i])

# Only the part from beat 3 of I is still flown (the glass, the board). Before it: flight.py
# The distance to the flower collapses by factors as we change scale.
# From the well onwards carry the same 29 m/beat across both handles.
#    I beat    radius   angle      z       pitch     bank    lens
fall = Rail([
    (-5.00,     0,    100,   THROAT+3.14/M, -90,     0,    19.6),
    (-4.05,     0,    100,   THROAT+3.11/M, -90,     0,    19.6),
    (-3.50,     0,    100,   THROAT+2.98/M, -90,     0,    19.6),
    (-3.00,     0,    100,   THROAT+2.55/M, -90,     0,    19.5),
    (-2.50,     0,    100,   THROAT+1.76/M, -90,     0,    19.5),
    (-2.00,     0,    100,   THROAT+.81/M,  -90,     0,    18.5),
    (-1.68,     0,    100,   THROAT+.32/M,  -90,     0,    18.5),
    (-1.46,     0,    100,   THROAT+.108/M, -90,     0,    19.0),
    (-1.25,     0,    100,   THROAT,        -90,     0,    19.0),
    (-.85,      0,    100,   65.2,          -90,    -5,    18.0),
    (-.45,       .1,  100,   55.05,         -90,    -7,    17.5),
    ( .00,      1.45, 100,   42.,           -88,    -3,    17.5),
    ( .29,      5.65,  97,   33.59,         -78,     0,    17.0),
    ( .65,      8.65,  77,   22.1,          -62,   -10,    16.5),
    (1.00,      9.65,  45,   11.7,          -37,   -24,    16.0),
    (1.32,      10.90,  11,    7.1,           -7,   -31,    16.0),
    (1.67,     12.30, -25,    8.6,           12,   -27,    16.5),
    (2.04,     15.20, -61,   12.6,           10,   -16,    17.0),
    (2.40,     21.80, -84,   15.5,            6,    -6,    18.5),
    (2.76,     29.80, -92,   17.5,            3.8,   0,    20.0),
    (3.03,     35.80, -92,   21.3,           -2,     1,    20.0),
    (3.35,     50.00, -92,   36.7,          -17,     0,    19.5),
    (3.62,     78.00, -92,   59.5,          -23,     0,    18.5),
    (3.83,    128.00, -91,   88.5,          -23,     0,    18.5),
    (4.05,    240.00, -89,  136.0,          -23,     0,    20.0),
    (4.38,    512.00, -86,  182.0,          -20,     0,    27.5),
    (4.78,    654.00, -85,  183.0,          -14,     0,    35.0),
    (5.32,    654.00, -85,  183.0,          -14,     0,    35.0),
], .095)

RIDE = flight.Ride(fall)

def view(t, origin):
    """t = beats of I (negative in H). origin = centre of the reflecting pool, in whichever set is active."""
    if t < flight.DOOR:
        p, a, pitch, bank, lens = RIDE.pose(t)
        return tuple(float(x-b+o) for x,b,o in zip(p, flight.BELOW, origin)), a, pitch, bank, lens
    r, a, z, pitch, bank, lens = fall(t)
    phi = math.radians(a+YAW)
    p = (origin[0] + M*r*math.cos(phi), origin[1] + M*r*math.sin(phi), origin[2] + M*z)
    return p, a+YAW-180, pitch, bank, lens

def orient(cam, heading, pitch, bank):
    # Stage.cam uses a look-at quaternion. Give it the continuous frame
    # as well, including the compass when the lens points straight down.
    # Decompose Rz(heading-90) Rx(90+pitch) Rz(bank) on the branch
    # nearest the unwrapped compass. rotate_axis can pick the other
    # branch for one frame at west and sweep 180 degrees in the shutter.
    x, z, b = map(math.radians,(90+pitch,heading-90,bank))
    sx,cx,sb,cb = math.sin(x),math.cos(x),math.sin(b),math.cos(b)
    cam.rotation_euler = (math.atan2(sx*cb,cx), -math.asin(sx*sb),
                          z+math.atan2(cx*sb,cb))
    cam.data.clip_start = .0008
    cam.data.clip_end = 5000.

def direction(heading, pitch):
    a, e = math.radians(heading), math.radians(pitch)
    return (math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))

def spill(S, room, clock):
    """A fluted sheet of water joins the two openings. Its footprint at
    the bottom is the actual weir. The roof and the garden can be seen
    straight through it from the museum. Nothing is painted over the lens."""
    from kit import mat, loft, tube, link, bpy
    from fx import jet
    from fx.panorama import Graph
    m = mat('Inside the spill', '#302358', metal=.26, coat=.83, rough=.22, ao=0)
    m.cycles.emission_sampling = 'NONE'
    tree = m.node_tree
    g = Graph(tree)
    bs = tree.nodes['Principled BSDF']
    xyz = g.node('TexCoord', out='Object')
    x, y, z = g.node('SeparateXYZ', xyz).node.outputs
    phi = g.m('ADD', g.m('ARCTAN2', y, x), g.m('MULTIPLY', z, .033))
    flow = g.node('Value', name='Downstream')
    coord = g.node('CombineXYZ', g.m('COSINE', phi), g.m('SINE', phi),
                   g.m('MULTIPLY_ADD', z, .008, flow))
    n = g.node('TexNoise', coord, 26., 3., .58)
    edge = g.ramp(n, .50, .75)
    sky = g.mix(g.ramp(z, 40, 76), (.34,.065,.94,1), (.05,.31,.81,1))
    body = g.mix(g.ramp(n,.30,.68), (.025,.006,.088,1), sky)
    water = g.mix(edge, body, (.59,.86,1.23,1))
    tree.links.new(water, bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = .75
    bump = g.node('Bump', .22, .0018)
    tree.links.new(n, bump.node.inputs['Height'])
    tree.links.new(bump, bs.inputs['Normal'])

    def width(u): return 4.66 + 7.98*u**1.56
    def ring(u):
        a = np.arange(256)*math.tau/256
        b = a + (THROAT-ROOF)*u*.033
        r = width(u) + np.sin(math.pi*u)*(.085*np.sin(19*b)+.038*np.sin(43*b)+.13*np.sin(4*b+3*u))
        return np.stack((r*np.cos(a), r*np.sin(a), np.full_like(a, ROOF+u*(THROAT-ROOF))), axis=1)
    shell = loft([ring(u) for u in np.linspace(0,1.013,99)],m,caps=False,name='Water throat')
    rim = jet.liquid('spill lip', .54, .082, .32)
    rim.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.32,.67,1.,1.)
    edge = tube(ring(.018), .155, rim, cyclic=True, smooth_path=False, name='Water over the lip')
    rng = np.random.default_rng(741)
    a, start, step, size, depth = rng.random((5,640))
    bead = jet.liquid('clear pearls', .63, .06, .30, .08)
    me = jet.mesh('Overflow', np.zeros((len(a)*12,3)), (jet.ICO[None]+12*np.arange(len(a))[:,None,None]).reshape(-1,3), bead)
    objects = (shell, edge, bpy.data.objects['Overflow'])
    for obj in objects:
        obj.parent = room
        obj.visible_shadow = False
        obj.visible_diffuse = False
    def live(t):
        v = clock(t)
        for obj in objects: obj.hide_render = v > .38
        if v > .38: return
        flow.default_value = .146*v
        u = (start - v*(.53+.33*step)) % 1
        phi = a*math.tau - (THROAT-ROOF)*u*.033
        r = width(u)*(.93-.31*depth**1.8)
        q = (.012 + .071*size**2)*np.minimum(1,np.minimum(u,1-u)*24)
        speed = .15*step
        vel = np.stack((r*np.cos(phi),r*np.sin(phi),ROOF+u*(THROAT-ROOF),
                       -speed*np.sin(phi),speed*np.cos(phi),-.08-speed,q),axis=1)
        jet.write(me, jet.particles(vel.astype('f')))
    S.live(live)

def basin(room):
    """The tabletop airport has a solid plinth under the open pool.
    Catch the fall just above it, in a shallow bowl of lit foam."""
    from kit import mat, lathe
    from fx.panorama import Graph
    m = mat('Aerated water', '#235465', rough=.25, coat=.49, ao=0, bump=.28, bump_scale=4.)
    m.cycles.emission_sampling = 'NONE'
    tree = m.node_tree
    g = Graph(tree)
    xyz = g.node('TexCoord', out='Object')
    radius = g.node('VectorMath',xyz,operation='LENGTH',out='Value')
    ripple = g.node('TexNoise',xyz,2.8,3.,.63)
    lip = g.m('MULTIPLY_ADD',ripple,1.3,radius)
    foam = g.ramp(lip,6.2,3.2)
    shade = g.mix(g.ramp(ripple,.27,.75), (.05,.49,.76,1), (.53,1.1,1.15,1))
    col = g.mix(foam,(.012,.085,.115,1),shade)
    b = tree.nodes['Principled BSDF']
    tree.links.new(col,b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = .92
    water = lathe([(0,.02),(7.4,.02),(7.4,.44),(4.,.36),(3.3,.42),(2.8,.30),(0,.24)], m,
                  128, name='White water below')
    water.parent = room

def sunset(S, opened, closed, lamp):
    """Let evening come to the fixed screen. The sky used in the
    reflections and the one above the card are the same panorama."""
    import bpy
    from fx.panorama import Graph
    def prepare():
        # One clock for the shop panes and city windows, each island
        # with its own delay. Leave the tile lamps and card stock alone.
        group = bpy.data.node_groups.new('At sundown','ShaderNodeTree')
        group.interface.new_socket(name='Window light',in_out='OUTPUT',socket_type='NodeSocketFloat')
        g = Graph(group)
        evening = g.node('Value',name='Shop hours')
        exterior = g.node('Value',name='Outside the glass')
        building = g.node('ObjectInfo',out='Random')
        pane = g.node('NewGeometry',out='Random Per Island')
        delay = g.m('FRACT',g.m('ADD',building,pane))
        onset = g.ramp(g.m('SUBTRACT',evening,delay),0.,.026)
        # Keep about a quarter of the rooms lit as we come out through
        # the glass. Fade the rest up individually over half a beat.
        level = g.m('MULTIPLY_ADD',exterior,g.m('MULTIPLY_ADD',onset,1.37,-.895),1.)
        group.links.new(level,group.nodes.new('NodeGroupOutput').inputs[0])
        for m in bpy.data.materials:
            if not m.node_tree or m.library: continue
            if not (m.name.startswith(('shop light ', 'glass-', 'Gallery light','shopfront'))
                    or 'rooms' in m.node_tree.nodes): continue
            bs = next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if not bs: continue
            socket = bs.inputs['Emission Strength']
            src = socket.links[0].from_socket if socket.links else socket.default_value
            g = Graph(m.node_tree)
            level = g.node('Group',node_tree=group)
            m.node_tree.links.new(g.m('MULTIPLY',src,level),socket)

        # Both the foliage and the world are built after the take.
        # Read them just once, when the first live pose is requested.
        plants = []
        for o in bpy.context.scene.objects:
            if o.type!='MESH' or not o.name.startswith('meadow.') or o.hide_render: continue
            x,y,z = o.location
            if 8.4<x<11.8 and 1.25<y<3.85 and any(
                m and m.name.startswith('plant-') for m in o.data.materials):
                plants.append((o,tuple(o.rotation_euler),2.97*x+1.22*y))
        sky = next((t for t in bpy.data.node_groups if 'Trade wind' in t.nodes),None)
        drift = warmth = None
        if sky:
            g = Graph(sky)
            wind = sky.nodes['Trade wind'].outputs[0]
            receivers = [x.to_socket for x in wind.links]
            drift = g.node('Value',name='Evening breeze')
            combined = g.m('ADD',wind,drift)
            for socket in receivers: sky.links.new(combined,socket)
            out = next(n for n in sky.nodes if n.type=='GROUP_OUTPUT').inputs[0]
            warmth = g.node('Value',name='Late sun')
            tint = g.mix(warmth,(1.,1.,1.,1.),(1.32,1.025,.79,1.))
            sky.links.new(g.v('MULTIPLY',out.links[0].from_socket,tint),out)
        return evening,exterior,plants,drift,warmth

    state = None
    def light(t):
        nonlocal state
        if state is None: state = prepare()
        evening,exterior,plants,drift,warmth = state
        u = min(1.,max(0.,(t-opened)/(closed-opened)))
        v = u*u*(3-2*u)
        evening.default_value = .24+.80*u
        outside = min(1.,max(0.,(t-3.48)/.83))
        exterior.default_value = outside*outside*(3-2*outside)
        if drift is not None:
            drift.default_value = .007*v
            warmth.default_value = v
        lamp.data.color = (1.,.80-.18*v,.64-.25*v)
        for o,base,phase in plants:
            breeze = .071*math.sin(1.17*t+phase)+.032*math.sin(2.55*t+phase*3.)
            o.rotation_euler.x = base[0]+breeze
            o.rotation_euler.y = base[1]+.047*math.cos(.93*t+phase)
    S.live(light)

if __name__ == '__main__':
    # One build for the small motion samples and the film-size timings.
    # On the render machine: python -m shots.ride I 0,1,... 35,91,...
    # Arguments are frame numbers at 30 fps, local to the shot.
    import sys, time, json
    from pathlib import Path
    if sys.platform != 'linux':
        raise SystemExit('Use python -m shots.ride on the render host.')
    import film
    _, take, small, large = sys.argv
    assert take in ('H','I')
    d = Path(film.FILM)/'ride-review'/take
    d.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    stage, cfg, frames = film.make(take)
    print('Build %.1fs' % (time.monotonic()-start), flush=True)
    if stage.cards:
        (d/'cards.json').write_text(json.dumps(stage.cards))
    pictures = {}
    with film.gpu():
        for batch, res, samples in [(small,(324,576),14),(large,cfg['res'],cfg['samples'])]:
            film.setup(cfg,res,samples)
            print('Tests', res, samples, flush=True)
            for f in map(int,batch.split(',')):
                pictures[f] = str(d / f'test-{f/film.BEAT:.2f}.png')
                film.draw(stage,f,pictures[f])
    film.sheet([pictures[f] for f in sorted(pictures)],str(d/'contact.jpg'),5,288)
