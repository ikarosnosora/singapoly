"""Quiet traffic and small movements for the board.

    from fx import life
    return life.add(S, play)                  # after the original shot is built

Wrap the OUTER edit of a shot (6 including the duck, 39 including its offset).
S.cfg['n'] chooses the set. Time is always in beats, including both handles.
"""
from bisect import bisect_right
from functools import wraps
from math import atan2, cos, dist, hypot, pi, sin, tau
from pathlib import Path
from time import perf_counter

import bpy
import numpy as np
from mathutils import Matrix
import kit
from kit import at, link, Vector, OUT, mat
from models import citylife as toys
import layout as L


def _smooth(x):
    x = max(0., min(1., x))
    return x*x*(3 - 2*x)


def _run(t, ramp):
    """Integral of smoothstep velocity. At either end acceleration is zero."""
    if t < 0: return 0.
    if t > ramp: return t - .5*ramp
    u = t/ramp
    return ramp*u**3*(1 - .5*u)


def _parts(name):
    root = bpy.data.objects.get(name)
    if not root or not root.instance_collection: return {}
    return {o.name.split('.')[0]: o for o in root.instance_collection.objects}


def _copy(src, name, parent=None):
    o = link(bpy.data.objects.new(name, src.data))
    o.parent = parent
    return o


def _socket(m, name):
    return m.node_tree.nodes['Principled BSDF'].inputs[name]


def _replace(o, tag, material):
    for slot in o.material_slots:
        if slot.material and slot.material.name.startswith(tag):
            slot.link = 'OBJECT'
            slot.material = material


def _livery():
    """Sea green, with two fine enamel bands between the decks. Blank blind."""
    m = mat('Orchard omnibus', '#389982', rough=.29, coat=.84, ao=.36, ao_dist=.035)
    if m.get('striped'): return m
    m['striped'] = True
    n, l = m.node_tree.nodes, m.node_tree.links
    z = n.new('ShaderNodeSeparateXYZ')
    l.new(n.new('ShaderNodeTexCoord').outputs['Generated'], z.inputs[0])
    mask = n.new('ShaderNodeValToRGB')
    r = mask.color_ramp
    r.interpolation = 'CONSTANT'
    r.elements[0].color = (0,0,0,1)
    r.elements[1].color = (0,0,0,1)
    for lo, hi in ((.556,.569),(.58,.63)):
        r.elements.new(lo).color = (1,1,1,1)
        r.elements.new(hi).color = (0,0,0,1)
    l.new(z.outputs[2], mask.inputs[0])
    base = _socket(m, 'Base Color')
    mix = n.new('ShaderNodeMixRGB')
    l.new(mask.outputs[0], mix.inputs[0])
    l.new(base.links[0].from_socket, mix.inputs[1])
    mix.inputs[2].default_value = (1,.77,.36,1)
    l.new(mix.outputs[0], base)
    return m


def _lights(S, arch):
    # Vary individual bulbs on a string, never the whole street together.
    # Keep the original Night input and the coloured meshes used by 31-mask.
    phases = []
    for m in arch.data.materials:
        if not m.name.startswith(('lamp-#FFC25C','lamp-#86BDFF')): continue
        n, l = m.node_tree.nodes, m.node_tree.links
        def op(kind, *args):
            q = n.new('ShaderNodeMath')
            q.operation = kind
            for i, v in enumerate(args):
                if hasattr(v, 'links'): l.new(v, q.inputs[i])
                else: q.inputs[i].default_value = v
            return q
        strength = _socket(m, 'Emission Strength')
        phase = op('MULTIPLY_ADD', n.new('ShaderNodeNewGeometry').outputs['Random Per Island'], tau, 0.)
        phases.append(phase.inputs[2])
        wave = op('SINE', phase.outputs[0])
        gain = op('MULTIPLY_ADD', wave.outputs[0], .29, 1.)
        l.new(op('MULTIPLY', strength.links[0].from_socket, gain.outputs[0]).outputs[0], strength)
    screen = _parts('ion').get('ion-screen')
    if screen:
        # The curved ION panel already has a hand-coloured abstract image.
        m = screen.data.materials[0]
        n, l = m.node_tree.nodes, m.node_tree.links
        hue = n.new('ShaderNodeHueSaturation')
        l.new(_socket(m, 'Base Color').links[0].from_socket, hue.inputs['Color'])
        for target in ('Base Color', 'Emission Color'):
            l.new(hue.outputs[0], _socket(m, target))
    def dim(t):
        for i, phase in enumerate(phases):
            phase.default_value = 2.8*t + 2.1*i
        if screen: hue.inputs['Hue'].default_value = .5 + .052*sin(1.87*t - .8)
    S.life_sockets = phases + ([hue.inputs['Hue']] if screen else [])
    S.live(dim)


def _points(me):
    p = np.empty((len(me.vertices), 3), 'f4')
    me.vertices.foreach_get('co', p.ravel())
    return p


def _key(S, o, name, points):
    S.track(o)
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    key = o.shape_key_add(name=name, from_mix=False)
    key.slider_min = -1
    key.data.foreach_set('co', np.asarray(points, dtype='f4').ravel())
    return key


def _arcade(S):
    import orchard
    people = []
    for i, (x,y,h,k) in enumerate(((.764,.464,1,.96), (.964,.490,1,1.07), (.864,.437,-1,.92))):
        o,limbs = toys.shopper(*[('coral','#965F47',True), ('white','#C28862',False),
                                 ('sky','#D7A583',True)][i])
        o.parent = bpy.data.objects['orchard']
        at(o, (x,y,orchard.WALK), (0,0,pi if h < 0 else 0), k)
        p = _points(o.data)
        q = p.copy()
        # The hem of the bag moves with the wrist, not the trouser leg.
        for a,b,pivot,end,step in limbs:
            q[a:b,0] += step*np.clip((pivot-p[a:b,2])/(pivot-end),0,1)
        people.append((o, _key(S,o,'Stride',q), x, h, k))
    def walk(t):
        for i,(o,key,x,h,k) in enumerate(people):
            a = 2.62*t + i*2.09
            o.location.x = x + h*k*.030*t
            key.value = sin(a)
    return walk


def _orchard(S, close):
    import orchard
    street = bpy.data.objects['orchard']
    cars = [o for o in street.instance_collection.objects if o.name.startswith('car-')]
    # A staggered stop at the zebra. Keep the bus slightly nearer the kerb
    # so that it leaves a sightline to the near blue cab's two tail lamps.
    # (mesh, lane, initial x, speed, optional end of braking)
    plans = [
        ('bus', 2,-1.193,.191,.76), ('hatch',2,.28,.183,None),
        ('blue',1,-1.144,.245,.84), ('suv',1,-.05,.204,None),
        ('sedan',1,1.03,.154,None), ('bike',2,1.19,.205,None),
        ('yellow',-1,-.18,.204,None), ('blue',-1,1.05,.235,None),
        ('sedan',-1,-1.07,.232,None), ('mpv',-2,.40,.152,None),
        ('yellow',-2,1.43,.161,None)]
    moving = []
    brakes = []
    livery = _livery()
    for kind, lane, x, speed, stop in plans:
        o = next(v for v in cars if v.name.split('.')[0] == 'car-'+kind)
        cars.remove(o)
        sign = 1 if lane > 0 else -1
        at(o, (x,sign*orchard.LANE[abs(lane)-1],orchard.ROAD), (0,0,0 if lane>0 else pi))
        if kind == 'bus':
            _replace(o,'v-bus-',livery)
            o.location.y += .011
        if close and stop:
            rear = mat(kind+' stop lenses','#BC1914', glow='#FF2411', glow_k=.32, ao=0, coat=1)
            _replace(o,'v-tail',rear)
            brakes.append((_socket(rear,'Emission Strength'),stop-.66,2.7 if kind=='bus' else 4.8))
        moving.append((S.track(o),x,sign*speed,stop))
    for o in cars: o.hide_render = True
    if close:
        _lights(S, _parts('orchard')['orchard-arch-0'])
        S.life_sockets.extend(k for k,_,_ in brakes)
        def brake(t):
            for socket,start,amount in brakes:
                socket.default_value = .32 + amount*_smooth((t-start)/.16)
        S.live(brake)
        walk = _arcade(S)
    def drive(t):
        for o,x,v,stop in moving:
            # The distant set also has a finite road. Keep within the kerbs.
            dt = t if close else .40*t
            if stop: dt = _run(stop,.64) - _run(stop-dt,.64)
            o.location.x = x + v*dt
        if close: walk(t)
    return drive


def _load(model, names):
    """Read just the requested objects. Match the source name even if Blender
    adds a suffix because another copy already stands in the scene."""
    with bpy.data.libraries.load(str(Path(OUT)/(model+'.blend'))) as (lib, data):
        # Some libraries retained Blender's numerical suffix on the first
        # surviving copy (the double-decker, for example).
        lookup = {k.split('.')[0]: k for k in sorted(lib.objects, reverse=True)}
        wanted = [lookup[k] for k in sorted(names)]
        data.objects = wanted[:]
    return {key.split('.')[0]:o for key,o in zip(wanted, data.objects)}


class _Lane:
    """Arc distance along the actual offset lane, not time per control point."""
    def __init__(self, index, side):
        from fabric import ROADS, ribbon
        controls, width = ROADS[index]
        path, normals = ribbon(controls)
        self.path = [(x-side*.48*width*dx, y-side*.48*width*dy)
                     for (x,y),(dx,dy) in zip(path,normals)]
        self.lengths = [0.]
        for a,b in zip(self.path, self.path[1:]):
            self.lengths.append(self.lengths[-1]+dist(a,b))
        self.side = side

    def xy(self, s):
        i = min(len(self.path)-2, max(0,bisect_right(self.lengths,s)-1))
        f = (s-self.lengths[i])/(self.lengths[i+1]-self.lengths[i])
        return tuple(x + f*(y-x) for x,y in zip(self.path[i], self.path[i+1]))

    def drive(self, o, s):
        a,b = self.xy(s-.078), self.xy(s+.078)
        o.location = (*self.xy(s), L.GROUND+.0365)
        # Keep yaw continuous through south and west for the motion blur.
        o.rotation_euler.z = atan2(b[1]-a[1],b[0]-a[0]) + (pi if self.side<0 else 0)


# Road index, distance on that road, signed board units per beat, mesh.
# Short stretches between junctions. The playing track always stays clear.
_CARS = [(0,7.38,.171,'hatch'), (0,9.14,-.158,'blue'), (0,10.0,-.142,'sedan'),
         (0,12.04,.146,'suv'), (1,.25,.171,'yellow'), (1,2.16,-.145,'sedan'),
         (2,9.58,.158,'blue'), (2,10.52,.163,'bus'),
         (2,11.68,-.154,'hatch'), (2,10.62,-.123,'sedan'), (2,12.49,.136,'yellow'),
         (3,2.51,-.16,'hatch'), (5,1.27,.125,'sedan'), (7,.18,.139,'blue')]


def _cars(S, shot=None, night=False):
    if shot == '24':
        plans = [(0,.64,-.135,'bus')]
    elif shot in ('11','84'):
        plans = [(2,15.11,-.112,'bus')]
    else:
        plans = _CARS
    if shot:
        sources = _load('vehicles', {'bus'})
    else:
        sources = {k[4:]:o for k,o in _parts('orchard').items() if k.startswith('car-')}
    livery = _livery()
    fleet = []
    skin = bpy.data.objects.get('skin rig')
    light = None
    for road, start, speed, kind in plans:
        lane = _Lane(road, 1 if speed>0 else -1)
        o = _copy(sources[kind], 'traffic '+kind, skin)
        if kind == 'bus': _replace(o,'v-bus-',livery)
        k = .72 if kind!='bus' else .70
        o.scale = (k,)*3
        if night:
            light = _copy(light,'Headlight spill') if light else toys.lamplight()
            light.parent = o
            light.visible_shadow = False
            light.location.x = max(p[0] for p in sources[kind].bound_box)
        fleet.append((S.track(o), lane, start, speed))
    def roll(t):
        for o,lane,start,speed in fleet:
            lane.drive(o, start+speed*t)
            if skin: o.hide_render = skin.location.z < -.29
    return roll


def _train(S, start=.29):
    track = toys.viaduct()
    cab = toys.coach(True)
    train = [cab, toys.coach(False), _copy(cab,'MRT rear cab')]
    for o in train: o.parent = track
    S.track(*train)
    def ride(t):
        # Follow the grade on two bogies, not a rotation around the nose.
        # Ease the approach to the covered portion without stopping there.
        lead = start + .484*t - .082*_run(t-2.5,.65)
        for j,o in enumerate(train):
            x = lead - toys.PITCH*j
            a,b = (Vector(toys.grade(x+v)) for v in (-.131,.131))
            axis = b-a
            if j == 2: axis.negate()
            o.location = (a+b)*.5
            o.rotation_euler = (0,-atan2(axis.z,hypot(axis.x,axis.y)),atan2(axis.y,axis.x))
    return track, ride


def _line(S):
    """Two lanes. The clamp follows the tangent while the cabin hangs plumb."""
    from kit import tube, metal
    from cablecar import G
    assets = _load('cablecar', {'cablecar-tower-steel','cabin-yellow','cabin-yellow-grip',
                                 'cabin-blue','cabin-blue-grip'})
    root = link(bpy.data.objects.new('Harbour crossing',None))
    x,y = L.PLACE['sentosa'][:2]
    a,b = Vector((x-.81,-3.91,.175)),Vector((x-.19,y+.708,.075))
    d = b-a
    length = hypot(d.x,d.y)
    theta = atan2(d.y,d.x)
    k, sag = .26,.073
    for p in (a,b):
        at(_copy(assets['cablecar-tower-steel'],'Harbour pylon',root),p,(0,0,theta),k)
    def point(u,sign):
        lane = k*G/2*sign
        return a.lerp(b,u) + Vector((-sin(theta)*lane,cos(theta)*lane,1.51*k-4*sag*u*(1-u)))
    cars = []
    for side,col,u0 in ((1,'yellow',.66),(-1,'blue',.20)):
        rope = tube([point(j/48,side) for j in range(49)],.004,metal('slate'),
                    smooth_path=False,seg=6,name='Haul rope')
        rope.parent = root
        body = _copy(assets['cabin-'+col],'Harbour '+col,root)
        grip = _copy(assets['cabin-'+col+'-grip'],'Haul grip',body)
        body.scale = (k,)*3
        S.track(body,grip)
        cars.append((side,u0,body,grip))
    def ride(t):
        for side,u0,body,grip in cars:
            u = u0 - side*.058*t
            slope = atan2(d.z-4*sag*(1-2*u),length)
            sway = .012*sin(t*2.2+side)
            body.location = point(u,side)
            body.rotation_euler = (sway,0,theta+(pi if side>0 else 0))
            grip.rotation_euler = (-sway,side*slope,0)
    return root, ride


def _barges(S, n):
    """The Merlion shot has only a narrow slot of water beyond the jet.
    The lens for 38 and 39 moves during the scrape. Use one continuous take."""
    from math import radians
    # x, y, course (degrees), speed, scale. All paths are behind the ring.
    if n=='75':
        runs = [(.98,-1.635,-78,.079,.236)]
    elif n in ('36','38','39'):
        runs = [(1.13,-1.97,11,.094,.37)]
    else:
        runs = [(-2.89,-.56,-20,.084,.275),(1.21,-1.82,-27,.085,.36)]
    hull = _load('boats', {'bumboat-green'})['bumboat-green']
    group = link(bpy.data.objects.new('Water taxis',None))
    foam = toys.wake()
    boats = []
    for i,(x,y,h,v,k) in enumerate(runs):
        boat = _copy(hull,'River launch',group)
        boat.visible_shadow = False
        boat.scale = (k,)*3
        plume = foam if i==0 else _copy(foam,'River foam')
        plume.visible_shadow = False
        plume.parent = boat
        boats.append((S.track(boat),x,y,radians(h),v,i))
    def sail(t):
        for o,x,y,h,v,i in boats:
            u = t+(3 if n=='39' else 0)
            o.location = (x+v*u*cos(h),y+v*u*sin(h),-.0008+.00077*sin(3.5*u+i))
            o.rotation_euler = (.007*sin(3.2*u+i),.003*cos(3.5*u+i),h)
    return group,sail


def _ships(S, rising):
    # changi.ships() already sails the ships in 6. The matching high plates
    # of 43 and 53 park them at beat 5. Leave their deck-light rig intact.
    ships = [o for o in S.tracked if o.name.startswith('ship at sea')]
    carriers = {o.parent:o for o in bpy.data.objects if o.name.startswith('container-ship')}
    foam = None
    wakes = []
    for ship in ships:
        if ship not in carriers: continue
        o = _copy(foam,'Ship foam') if foam else toys.wake(True)
        foam = o
        o.visible_shadow = False
        o.parent = ship
        # Changi sets the existing hull origins .03 below sea level.
        wakes.append((S.track(o),ship))
    if rising:
        def visible(t):
            for o,ship in wakes: o.hide_render = carriers[ship].hide_render
        S.live(visible)
    fleet = [(o,o.location.copy(),o.rotation_euler.z) for o in ships]
    def sail(t):
        for o,ship in wakes:
            o.location.z = (.002-ship.location.z)/max(.01,ship.scale.x)
        if rising: return
        for o,p,h in fleet:
            o.location = p + Vector((cos(h),sin(h),0))*(.035*t)
    return sail


def _skypark(S, close=False):
    from mbs import Z, axis
    swimmers = []
    for i,(x,y,cap) in enumerate(((-.49,-.295,'ink'),(-.414,-.29,'coral'),(.153,-.201,'navy'))):
        o = toys.swimmer(cap)
        o.parent = bpy.data.objects['mbs']
        o.scale = (.43 if close else .69,)*3
        swimmers.append((S.track(o),x,y,i))
    def swim(t):
        for o,x,y,i in swimmers:
            u = x + (.019*t if i==2 else .0018*sin(2*t+i))
            o.location = (u, y+axis(u), Z+.043+.00064*sin(3*t+i))
            o.rotation_euler.z = -.7*pi if i==2 else .18*sin(t+2*i)
    return swim


def _port(S):
    parts = _parts('port')
    trolley = parts['crane-yellow-trolley']
    spreader = parts['crane-yellow-spreader']
    yard = parts['yard-gantry']
    S.track(trolley,spreader,yard)
    y, x = trolley.location.y, yard.location.x
    # Move the suspended container, all four ropes and the cab together.
    def haul(t):
        trolley.location.y = spreader.location.y = y + .24*_smooth(t/6.9)
        yard.location.x = x - .026*_run(t,.65)
    return haul


def _flight(S):
    """A high, distant aircraft over the far strait. Borrow the Changi
    model and leave the original on the apron. The gear stays retracted."""
    parts = _parts('airport')
    air = link(bpy.data.objects.new('Outer approach',None))
    for name in ('plane-body','plane-fan-L','plane-fan-R'):
        if name not in parts: continue
        p = parts[name]
        o = _copy(p,name+' far',air)
        o.matrix_basis = p.matrix_basis
        o.visible_shadow = False
    def fly(t):
        at(air,(-12.95+.19*t,4.64-.58*t,1.05+.083*t),(-.132,.041,.317),.195)
    return air,fly


def _vertices(o, prefixes):
    """Parts of a baked mesh that carry the specified materials."""
    me = o.data
    idx = np.empty(len(me.polygons),'i4')
    me.polygons.foreach_get('material_index',idx)
    counts = np.empty_like(idx)
    me.polygons.foreach_get('loop_total',counts)
    vs = np.empty(len(me.loops),'i4')
    me.loops.foreach_get('vertex_index',vs)
    keep = np.array([bool(m and m.name.startswith(prefixes)) for m in me.materials])
    return np.unique(vs[np.repeat(keep[idx], counts)])


def _flags(S):
    # The stadium banners are six two-row strips on the entrance plaza.
    from stadium import BZ
    flags = _parts('stadium')['stadium-ground']
    p = _points(flags.data)
    q,r = p.copy(),p.copy()
    for side in (-1,1):
        for j,(x,y) in enumerate(((.40,-1.415),(.52,-1.375),(.64,-1.32))):
            u = (p[:,0]-side*x)/.062
            keep = ((abs(p[:,1]-y)<.009) & (p[:,2]>BZ+.154) & (u>.055) & (u<1.01))
            a = u[keep]
            phase = a*5+j+side
            q[keep,1] += .012*a*np.cos(phase)
            r[keep,1] += .012*a*np.sin(phase)
            r[keep,2] += .004*a*np.cos(phase)
    k1 = _key(S,flags,'Sea breeze',q)
    k2 = _key(S,flags,'Sea breeze return',r)
    def fly(t):
        k1.value = sin(t*3.14)
        k2.value = cos(t*3.14)
    return fly


def _laundry(S):
    # Animate the cloth already threaded on bamboo. Fix the fold to its
    # support, with a few millimetres of flex left at the free end of a pole.
    tower = _parts('hdb')['hdb-pink']
    p = _points(tower.data)
    q = p.copy()
    for tag in ('cloth','bamboo'):
        indices = _vertices(tower, tag)
        x,y,z = p[indices].T
        col = np.clip(np.floor((x+.37)/.062),0,2).astype(int)
        depth = np.clip((np.take([-.075,-.1,-.125],col)-y)/.108,0,1)
        floor = np.round((z-.115-.02-.022*depth)/.0752)
        drop = np.clip((.115+floor*.0752+.021+.022*depth-z)/.036,0,1)
        if tag=='bamboo': drop *= 0
        move = ((x<-.14)&(x>-.37)&(y<-.075)&(z>.65))*depth
        q[indices,0] += move*(.0035+.014*drop)*np.sin(1.31*floor+.2)
        q[indices,2] += move*(.0017+.003*drop)
    laundry = _key(S,tower,'Kitchen laundry',q)
    curtain = toys.curtains()
    # Stand them inside the same instance, also for the other two blocks.
    bpy.context.scene.collection.objects.unlink(curtain)
    bpy.data.objects['hdb'].instance_collection.objects.link(curtain)
    curtain.parent = tower
    p = _points(curtain.data)
    hem = np.clip((.060 - (p[:,2]-.115)%.0752)/.032,0,1)
    p[:,1] -= .005*hem**2
    p[:,0] += .003*hem*np.sin(p[:,2]*30)
    voile = _key(S,curtain,'Window draught',p)
    def breeze(t):
        laundry.value = .83*sin(2.33*t+.34)
        voile.value = .5+.42*sin(2.18*t-.39)
    return breeze


def _jewel(S):
    """Only the glass cars move. Steel struts, guideway, portals stay put."""
    train = _parts('airport')['skytrain']
    p = _points(train.data)
    v = _vertices(train, ('car','glass-window'))
    p[v,0] += .24
    k = _key(S,train,'Valley shuttle',p)
    def shuttle(t):
        k.value = .95*sin(.44*(t-2.6))
    return shuttle


def _island(S, n):
    import changi
    rising = n=='6'
    if rising: from fx.duck import film_time
    tasks = []
    def register(id, move, rig=None):
        # In 6, inherit each set's real lift. Start the machinery only when
        # the corresponding batch has landed, with a short smooth pull-away.
        beat = next((b for b,names in changi.BATCH.items() if id in names),1.2)
        beat += changi.LEAD.get(id,0.)
        # Only the landmark assembly is time-compressed. Convert its
        # landing to film time so the vehicles never race with the camera.
        if rising: beat = film_time(beat)
        anchor = bpy.data.objects.get(id)
        if rig is not None and rising:
            S.track(rig)
            # Hiding an empty does not hide its children. Never interpolate
            # the whole viaduct from zero scale around the board's origin.
            meshes = [o for o in (rig,*rig.children_recursive) if o.type=='MESH']
            def visible(t):
                hide = anchor.hide_render or rig.location.z < -.61
                for o in meshes: o.hide_render = hide
            S.live(visible)
        def play(t):
            if rising:
                if rig is not None:
                    z = L.BASE.get(id,L.GROUND+.01)
                    # New parts have world-space origins unlike collection
                    # children. Carry them with the landmark they belong to.
                    dz = anchor.location.z-z
                    # The launches meet the waterline without bouncing
                    # into the air with the Fullerton's overshoot.
                    rig.location.z = min(dz,0.) if id=='fullerton' else dz
                t = _run(t-beat-.10,.32)
            move(t)
        tasks.append(play)

    if _parts('orchard'):
        register('orchard', _orchard(S,False))
        register('road', _cars(S,night=n in ('43','43-on')))
    if _parts('flyer'):
        wheel = S.track(_parts('flyer')['wheel'])
        # The baked capsule drivers keep the floors horizontal.
        register('flyer', lambda t: setattr(wheel.rotation_euler,'y',.018*t))
    if _parts('mrt'):
        viaduct, ride = _train(S,1.23 if rising else .29)
        register('mrt',ride,viaduct)
    if _parts('port'): register('port', _port(S))
    if _parts('sentosa'):
        crossing, haul = _line(S)
        register('sentosa',haul,crossing)
    if _parts('stadium'): register('stadium',_flags(S))
    if _parts('mbs'):
        start = len(S.tracked)
        register('mbs',_skypark(S))
        if rising:
            hotel = bpy.data.objects['mbs']
            bathers = S.tracked[start:]
            def pool(t):
                for o in bathers: o.hide_render = hotel.hide_render
            S.live(pool)
    if _parts('airport'):
        register('airport', _jewel(S))
        air, fly = _flight(S)
        S.track(air)
        def approach(t):
            fly(t)
            # Enter off the edge of the moving field of view, never through
            # the horizon in the duck's low camera.
            if rising:
                w = _smooth(t/.42)
                air.scale = (.195*w,)*3
        register('airport',approach)
    if not rising or bpy.data.objects.get('fullerton'):
        quay, sail = _barges(S,n)
        register('fullerton',sail,quay)
    ships = _ships(S,rising)
    def move(t):
        if n=='53': t += 1.55
        for job in tasks: job(t)
        ships(t)
    return move


# ---------------------------------------------------------------- the long takes
# The film became a few long takes on 2026-12-29. All of them share one traffic on the film's own beat
# (first beats in fx/strait), so what is seen over a join simply goes on. Every take gets only what its
# lens meets: fx/life_sight.py measures that, fx/life_roads.py where a street really lies open.
# Whatever comes or goes does so while nobody sees it.

# take, its beat, vehicle, street, lane, place on the street at that beat, units per beat, seen from, to (beats of that take)
# lane 1 runs with the street, -1 against it. They keep left. The ring of tiles stays clear, so does every card.
_DRIVES = [
    # Chinatown: one taxi leaves between the market hall and the shophouses. Seen from the end of C into D
    ('C', 33., 'blue', 7, -1, 3.22, -.135, 32.2, 35.3),
    # the first lamps of the evening behind the gardens, while the die is in the air
    ('E', 2., 'sedan', 0, -1, .72, -.14, .6, 3.4), ('E', 2., 'yellow', 0, -1, 1.55, -.14, .6, 3.4),
    # F, the island from above by night
    ('F', 3., 'hatch', 8, 1, .5, .16, .8, 5.), ('F', 3., 'blue', 8, 1, 2.35, .15, .8, 5.),
    ('F', 3., 'suv', 8, -1, 1.55, -.15, .8, 5.), ('F', 3., 'sedan', 8, -1, 2.95, -.14, .8, 5.),
    ('F', 3., 'yellow', 10, 1, .72, .12, .8, 5.), ('F', 3., 'mpv', 0, -1, 14.3, -.15, .8, 5.),
    ('F', 3., 'hatch', 0, 1, 12.5, .16, .8, 5.), ('F', 3., 'blue', 0, -1, 9.6, -.15, .8, 5.),
    ('F', 3., 'sedan', 0, 1, 7.7, .15, .8, 5.), ('F', 3., 'suv', 1, 1, 1.05, .14, .8, 5.),
    ('F', 3., 'yellow', 5, -1, .85, -.11, .8, 5.), ('F', 3., 'hatch', 7, 1, .75, .12, .8, 5.),
    ('F', 3., 'bus', 2, -1, 12.2, -.13, .8, 5.), ('F', 3., 'blue', 2, 1, 10.5, .15, .8, 5.),
    # F, morning: the avenue beside the track. The shoe runs, they do not
    ('F', 25.5, 'blue', 2, 1, 12.55, .12, 24.35, 28.2), ('F', 25.5, 'hatch', 2, -1, 13.75, -.13, 24.35, 28.2),
    ('F', 25.5, 'suv', 0, 1, 14.75, .12, 24.35, 28.2), ('F', 25.5, 'sedan', 8, 1, 1.22, .13, 24.35, 28.2),
    ('F', 33.5, 'mpv', 2, -1, 13.95, -.11, 29.6, 36.6),
    # H, from above the bay: the street behind the hotel
    ('H', 8.5, 'yellow', 8, -1, 2.55, -.12, 6.4, 10.9), ('H', 8.5, 'sedan', 8, 1, 2.05, .12, 6.4, 10.9),
    # I, dusk: out of the Jewel, and again when the album has gone
    ('I', 5., 'hatch', 2, -1, 12.4, -.13, 3.7, 6.6), ('I', 5., 'blue', 2, 1, 10.9, .14, 3.7, 6.6),
    ('I', 37.2, 'blue', 2, 1, 10.35, .19, 34.6, 39.4), ('I', 37.2, 'suv', 2, 1, 12.15, .18, 34.6, 39.4),
    ('I', 37.2, 'hatch', 2, -1, 11.2, -.18, 34.6, 39.4), ('I', 37.2, 'sedan', 2, -1, 13.2, -.19, 34.6, 39.4),
    ('I', 37.2, 'yellow', 8, -1, .95, -.12, 34.6, 39.4), ('I', 37.2, 'mpv', 8, 1, .5, .12, 34.6, 39.4),
]

# take, from, to: when the train stands on its viaduct, and how it goes (beat -> place of its nose).
# F and E pass over this very spot in the foreground: there it is away.
_RAIL = {'D': (1., 8.2, lambda t: .04 + .44*_run(t-2.4,1.3)),
         'F': (.8, 4.6, lambda t: .15 + .46*(t-1.)),
         'I': (34.6, 39.4, lambda t: .20 + .47*(t-35.6))}

# The one join over which a vehicle is seen: it belongs to both takes
_JOIN = {'C': 'CD', 'D': 'CD'}

# Orchard Road is short: every time it is seen its cars start afresh (take, from, to)
_PARADE = [('C',32.2,35.4), ('D',7.,9.4), ('D',13.6,23.2), ('E',11.2,14.2), ('F',.6,5.)]

_TAKES = {'C': 'streets launch', 'D': 'streets orchard port train', 'E': 'streets orchard',
          'F': 'streets orchard wheel train flags', 'H': 'streets pool launch', 'I': 'jewel streets wheel train'}

# On purpose without: they are indoors, at sea or cut-outs, or bring the island's life themselves (A2 and P).
# A3: only the ring road of the Jewel is in view, a car on it would be five pixels long. The plane that lands is the life there.
_QUIET = set('A0 A1 A2 A3 P G J sink 88-towel 1 1-still 8 10 12 13 21 22 26 29 30 35 37 40 41 45 68 70 72 73 82 88 '
             '31-mask 31-piece 33-mask 33-piece 43-mask'.split())


def _garage():
    parts = {k[4:]:o for k,o in _parts('orchard').items() if k.startswith('car-')}
    if parts: return parts
    names = dict(blue='taxi-blue', yellow='taxi-yellow', **{k:k for k in ('sedan','suv','mpv','hatch','bus')})
    lib = _load('vehicles', set(names.values()))
    return {k:lib[v] for k,v in names.items()}


def _beam():
    """The light on the road ahead goes with the night of the take (kit.set_night). Seen from above it is
    all one sees of a car by night, so it is longer than in toys.lamplight, and fades to the front."""
    o = toys.lamplight()
    o.data.transform(Matrix.Diagonal((1.9,1.25,1.,1.)))
    o.data.transform(Matrix.Translation((-min(v.co.x for v in o.data.vertices)-.012,0.,0.)))
    m = o.data.materials[0]
    n, l = m.node_tree.nodes, m.node_tree.links
    alpha = _socket(m, 'Alpha')
    dark = n.new('ShaderNodeGroup')
    dark.node_tree = kit.night_group()
    gain = n.new('ShaderNodeMath')
    gain.operation = 'MULTIPLY'
    shine = n.new('ShaderNodeMath')
    shine.operation = 'MULTIPLY'
    shine.inputs[1].default_value = 2.9
    l.new(alpha.links[0].from_socket, shine.inputs[0])
    l.new(shine.outputs[0], gain.inputs[0])
    l.new(dark.outputs[0], gain.inputs[1])
    l.new(gain.outputs[0], alpha)
    return o


def _streets(S, n, start, first, last):
    plans = []
    for take,at,kind,road,side,s,v,a,b in _DRIVES:
        o = start[take]
        if take in _JOIN.get(n,n) and o+a < last and o+b > first: plans.append((o+at,kind,road,side,s,v,o+a,o+b))
    if not plans: return None
    source, livery, fleet, beam = _garage(), _livery(), [], None
    for at_,kind,road,side,s,v,a,b in plans:
        o = _copy(source[kind], 'traffic '+kind)
        if kind=='bus': _replace(o,'v-bus-',livery)
        o.scale = (.70 if kind=='bus' else .72,)*3
        beam = _copy(beam,'Headlight spill') if beam else _beam()
        beam.parent = o
        beam.visible_shadow = False
        beam.location.x = max(p[0] for p in source[kind].bound_box)
        S.track(beam)
        fleet.append((S.track(o),beam,_Lane(road,side),at_,s,v,a,b))
    def roll(B):
        for o,beam,lane,at_,s,v,a,b in fleet:
            o.hide_render = beam.hide_render = not a <= B <= b
            t = min(max(B,a-.3),b+.3) - at_
            lane.drive(o, min(max(s+v*t,.09),lane.lengths[-1]-.09))
    return roll


def _parade(S, start):
    """Orchard Road, slowly, and never past its two ends."""
    drive = _orchard(S, False)
    spans = [(start[k]+a,start[k]+b) for k,a,b in _PARADE]
    def go(B):
        a,b = min(spans, key=lambda q: max(q[0]-B,B-q[1]))
        drive(.70*(min(max(B,a),b)-.5*(a+b)))
    return go


def _rail(S, start, first, last):
    track, cars = toys.viaduct(), []
    cab = toys.coach(True)
    for o in (cab,toys.coach(False),_copy(cab,'MRT rear cab')):
        o.parent = track
        cars.append(S.track(o))
    spans = [(start[k]+a,start[k]+b,start[k],nose) for k,(a,b,nose) in _RAIL.items()]
    def ride(B):
        a,b,o,nose = min(spans, key=lambda q: max(q[0]-B,B-q[1]))
        for x in (track,*cars): x.hide_render = not a <= B <= b
        _place(cars, nose(min(max(B,a),b)-o))
    S.track(track)
    return ride


def _place(train, lead):
    # Two bogies follow the grade, as in _train
    for j,o in enumerate(train):
        x = lead - toys.PITCH*j
        a,b = (Vector(toys.grade(x+v)) for v in (-.131,.131))
        axis = b-a
        if j == 2: axis.negate()
        o.location = (a+b)*.5
        o.rotation_euler = (0,-atan2(axis.z,hypot(axis.x,axis.y)),atan2(axis.y,axis.x))


def _jewel_drive(S, n, start):
    """Small cars go round the glass garden at Changi while the album stands behind it. The kerbs of that
    road draw in at one place (models/jewel_exterior.court). Before the doors have opened none is there."""
    root = next((o for o in bpy.data.objects if o.name.split('.')[0]=='Forecourt'), None)
    if not root: return None
    middle, lane, k = .877,.026,.26
    source, cars = _garage(), []
    # Vehicle, outside lane or inside, angle at beat 6: one of them is always coming round
    # the front (2.1 to 4.3 lie before the glass), and never three at once.
    for kind,side,a in (('blue',1,4.),('hatch',1,7.3),('mpv',-1,.89)):
        o = _copy(source[kind],'forecourt '+kind,root)
        o.scale = (k,)*3
        cars.append((S.track(o),side,a))
    def turn(B):
        for o,side,a in cars:
            a -= side*.11*(B-start[n]-6.)      # outside clockwise: they keep left
            r = middle + side*lane - .044*max(0.,cos(a-.65))**62
            o.location = (r*cos(a),r*sin(a),.0027)
            o.rotation_euler.z = a - side*pi/2
            o.hide_render = B-start[n] < 3.5
    return turn


def _launch(S, n):
    from math import radians
    runs = {'C': (1.13,-1.97,11,.094,.37,3.5), 'H': (.86,-2.36,-66,.085,.26,10.)}      # x, y, course, speed, scale, beat of the take at which it is there
    x,y,h,v,k,at_ = runs[n]
    boat = _copy(_load('boats', {'bumboat-green'})['bumboat-green'],'River launch')
    boat.visible_shadow = False
    boat.scale = (k,)*3
    plume = toys.wake()
    plume.visible_shadow = False
    plume.parent = boat
    S.track(boat)
    h = radians(h)
    def sail(t):
        u = t-at_
        boat.location = (x+v*u*cos(h),y+v*u*sin(h),-.0008+.00077*sin(3.5*u))
        boat.rotation_euler = (.007*sin(3.2*u),.003*cos(3.5*u),h)
    return sail


def _quay(S):
    """The crane carries its box out and back. Out and back again takes four bars."""
    parts = _parts('port')
    trolley, spreader, yard = (parts[k] for k in ('crane-yellow-trolley','crane-yellow-spreader','yard-gantry'))
    S.track(trolley,spreader,yard)
    y, x = trolley.location.y, yard.location.x
    def haul(B):
        u = .5 - .5*cos(tau*(B-94.)/16)
        trolley.location.y = spreader.location.y = y + .24*u
        yard.location.x = x - .10*u
    return haul


def _long_take(S, n):
    from fx.strait import START as start
    first, last = start[n]-.4, start[n]+S.cfg['beats']+.4
    jobs = []
    for what in _TAKES[n].split():
        if what=='streets': job = _streets(S,n,start,first,last)
        elif what=='orchard' and _parts('orchard'): job = _parade(S,start)
        elif what=='wheel' and _parts('flyer'):
            wheel = S.track(_parts('flyer')['wheel'])      # the cabins keep level by themselves
            job = lambda B, w=wheel: setattr(w.rotation_euler,'y',.018*B)
        elif what=='train': job = _rail(S,start,first,last)
        elif what=='port' and _parts('port'): job = _quay(S)
        elif what=='flags' and _parts('stadium'): job = lambda B, f=_flags(S): f(.62*B)
        elif what=='jewel': job = _jewel_drive(S,n,start)
        elif what=='launch': job = lambda B, f=_launch(S,n): f(B-start[n])
        elif what=='pool' and _parts('mbs'): job = lambda B, f=_skypark(S): f(B-start[n])
        else: job = None
        if job: jobs.append(job)
        else: print('LIFE Error:', n, 'has no', what, flush=True)
    def move(t):
        B = start[n]+t
        for job in jobs: job(B)
    return move


def add(S, play, shot=None):
    """Keep the shot's acting, lighting, camera and time base."""
    if getattr(play,'_city_life',False): return play
    n = str(shot or S.cfg['n'])
    start = perf_counter()
    if n in _TAKES: move = _long_take(S,n)
    elif n == '31': move = _orchard(S,True)
    elif n in ('6','43','43-on','43-off','53'): move = _island(S,n)
    elif n in ('75','36','38','39'): _,move = _barges(S,n)
    elif n in ('79','77'): move = _skypark(S,close=n=='79')
    elif n in ('11','84','24'): move = _cars(S,n)
    elif n == '60': move = _flags(S)
    elif n == '33': move = _laundry(S)
    else:
        # 29 already has its own silk and wind, 37 is a deliberate freeze.
        # Never modify the cut-outs or the plate used to find the tiles.
        if n not in _QUIET:      # this went unnoticed once and cost the film its traffic. ./r shows every line with Error in it
            print(f"LIFE Error: fx/life does not know '{n}'. Nothing in the city moves there: no car, no train, no wheel. Put it into _TAKES, or into _QUIET if that is meant", flush=True)
        return play
    print('LIFE', n, 'build %.3fs' % (perf_counter()-start), flush=True)
    @wraps(play)
    def perform(t):
        play(t)
        move(t)
    perform._city_life = True
    return perform
