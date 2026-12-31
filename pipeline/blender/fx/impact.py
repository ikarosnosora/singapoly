"""Secondary motion for the board and the MRT. Units are 30 fps frames.

Wrap the shot's at(t) once, after building the players. All motion is baked by
film.make. A spray has one mesh and a short sequence of sparse deformation
keys, so the renderer can sample across a shutter and seek in any order.
"""
import math
from random import Random
from time import perf_counter

import bpy
import numpy as np
from mathutils import Vector, Matrix
from kit import mat, mesh, box, prism

BEAT = 14
TAU = math.tau


def _wave(f, period, decay):
    return math.sin(TAU*f/period) * math.exp(-f/decay) if f > 0 else 0.


def _xyz(o):
    v = np.empty((len(o.data.vertices), 3), np.float32)
    o.data.vertices.foreach_get('co', v.ravel())
    return v


def _shape(o, label, v):
    if not o.data.shape_keys:
        o.shape_key_add(name='Basis')
    key = o.shape_key_add(name=label, from_mix=False)
    key.slider_min = -2.
    key.slider_max = 2.
    key.data.foreach_set('co', np.asarray(v, np.float32).ravel())
    return key


def _key(key, f, value):
    key.value = value
    key.keyframe_insert('value', frame=f+100)


def _flight(f, duration, restitution):
    """Height and travel in units of the first arc. Two little bounces,
    then kinetic friction takes the last horizontal velocity to zero."""
    t = max(0., f/duration)
    x = 0.
    speed = span = 1.
    for _ in range(3):
        if t < span:
            return 4*t*(span-t), x + speed*t
        x += span*speed
        t -= span
        span *= restitution
        speed *= .57
    t = min(t, .46)
    return 0., x + speed*t*(1-t/.92)


def _grains(parent, seed, frame, grains, materials, settled=False, halves=False):
    """Each grain is an irregular four-sided flake. Inputs in the receiving
    surface's coordinates: launch point, first flight vector, time, radius,
    aspect, material index, delay, restitution and a 'keep' flag. A fourth
    number in the flight vector is the ground's own rise to the landing.
    halves: a pose on every picture of the 60 fps film, plain motion blur."""
    rng = Random(seed)
    V, F, colors, particles = [], [], [], []
    for start, travel, span, radius, aspect, color, delay, bounce, keep in grains:
        k = len(V)
        r = rng.uniform
        a, w = r(-3, 3), r(-5, 5)
        pts = [(x*r(.7, 1.2)*radius, y*r(.6, 1)*aspect*radius, z*radius)
               for x,y,z in [(-1,-1,0),(.7,-1,0),(1,.38,0),(-.32,1,0),(.1,.06,r(.48,1.15))]]
        V.extend(pts)
        F.extend(tuple(k+i for i in face) for face in ((3,2,1,0),(0,1,4),(1,2,4),(2,3,4),(3,0,4)))
        colors.extend([color]*5)
        particles.append((start,travel,span,delay,bounce,keep,a,w))
    if not V:
        return
    P = np.asarray(V).reshape(-1,5,3)
    def pose(f):
        v = np.empty_like(P)
        for i,(start,travel,span,delay,bounce,keep,a,w) in enumerate(particles):
            t = f-delay
            h,d = _flight(t, span, bounce)
            fac = 0 if t < 0 else 1 if keep else max(0.,min(1.,(1.55-t/span)*2))
            yaw = a+w*d
            bank = w*math.sqrt(h)
            c,s = math.cos(yaw),math.sin(yaw)
            b,u = math.cos(bank),math.sin(bank)
            v[i] = P[i] @ ((c,s,0),(-s*b,c*b,u),(s*u,-c*u,b)) * fac
            x,y,z = start
            dx,dy,dz,*rise = travel
            v[i] += (x+dx*d, y+dy*d, z+dz*h+sum(rise)*min(d,1.)-v[i,:,2].min())
        return v.reshape(-1,3)
    # Topology stays intact even when the specks have no visible area.
    o = mesh('Porcelain flakes' if parent else 'Loose grains', V, F, sm=0)
    o.parent = parent
    for m in materials:
        o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index', np.asarray(colors, np.int32))
    tail = math.ceil(max(t*(1+b+b*b+.46)+d for _,_,t,d,b,*_ in particles))
    if settled:
        o.data.vertices.foreach_set('co', pose(tail).astype('f').ravel())
    else:
        o.data.vertices.foreach_set('co', pose(-1).astype('f').ravel())
        for f in range(2*tail+1) if halves else ():
            k = _shape(o, f'Flight {f/2}', pose(f/2))
            _key(k,frame+f/2-.5,0.)
            _key(k,frame+f/2,1.)
            if f < 2*tail:
                _key(k,frame+f/2+.5,0.)
        for f in range(0 if halves else tail+1):
            k = _shape(o, f'Flight {f}', pose(f))
            # The shutter otherwise averages a grain over 20-50 pixels
            # against a near-white plate. Compress its travel during the
            # exposure, preserving the trajectory at every sampled frame.
            for d,weight in ((-1,0.),(-.66,.095),(-.34,.905),(0,1.)):
                _key(k,frame+f+d,weight)
            if f < tail:
                for d,weight in ((.34,.905),(.66,.095),(1,0.)):
                    _key(k,frame+f+d,weight)
    o.data.update()
    return o


def _spines(root):
    """Use the two existing durian keys to find the anchored end of every
    spine. Flex just the tips, in bands across the rind."""
    thorns = next(o for o in root.children_recursive if o.get('piece_part') == 'thorns')
    keys = thorns.data.shape_keys.key_blocks
    v = _xyz(thorns)
    p,q = np.empty_like(v),np.empty_like(v)
    keys['Girth'].data.foreach_get('co', p.ravel())
    keys['Length'].data.foreach_get('co', q.ravel())
    reach = np.clip((np.linalg.norm(3*v-p-q, axis=1)-.014)/.047, 0, 1)**2
    offset = np.stack((.009*np.cos(v[:,2]*23), .006*np.sin(v[:,0]*34),
                       .010*np.cos(v[:,1]*31)),axis=1)
    return _shape(thorns, 'Tip recoil', v+offset*reach[:,None])


def _plate(o):
    """Dent the folded lower lip. The two flexural modes have a common
    node at the floor, leaving the photographic match at the centre."""
    v = _xyz(o)
    x,y,z = v.T
    dent = v.copy()
    local = np.exp(-((x-.017)/.069)**2 - (z/.038)**2)
    dent[:,2] += .006*local
    dent[:,1] -= .008*local*np.cos(x*47)
    flex = v.copy()
    flex[:,1] += (.085*x*x - .045*(z-.48)**2)*np.clip(z*8,0,1)
    flex[:,0] += .005*z*(z-.42)
    return _shape(o, 'Folded rim', dent), _shape(o, 'Enamel flex', flex)


def _shade(parent, name, strength, center):
    """Soft contact occlusion. The falloff reaches zero inside the quad.
    Camera only, so the shadow never turns up a second time in the glaze."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    tex = nodes.new('ShaderNodeTexCoord')
    dist = nodes.new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (0.,0.,0.)
    links.new(tex.outputs['Object'], dist.inputs[0])
    ramp = nodes.new('ShaderNodeMapRange')
    ramp.interpolation_type = 'SMOOTHERSTEP'
    ramp.inputs[2].default_value = .99
    ramp.inputs[3].default_value = 1-strength
    links.new(dist.outputs['Value'], ramp.inputs[0])
    clear = nodes.new('ShaderNodeBsdfTransparent')
    links.new(ramp.outputs[0], clear.inputs[0])
    links.new(clear.outputs[0], nodes.new('ShaderNodeOutputMaterial').inputs[0])
    o = mesh(name, [(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)], [(0,1,2,3)],m,0)
    o.parent = parent
    o.location = center
    o.visible_glossy = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    return o


def _fracture(S, st, x, y, z, moving):
    """Three slabs with true separated edges. Replace only the tile islands
    directly around the nearest grout joint. The original deck stays under
    them. Each polygon is listed from the corner struck by the steel."""
    floor = st.o['platform']
    if floor.data.users > 1:   # The extensions of the platform stay intact.
        floor.data = floor.data.copy()
    verts = _xyz(floor)
    me = floor.data
    face_m = np.empty(len(me.polygons), np.int32)
    index = np.empty(len(me.loops), np.int32)
    counts = np.empty(len(me.polygons),np.int32)
    me.polygons.foreach_get('material_index',face_m)
    me.polygons.foreach_get('loop_total',counts)
    me.loops.foreach_get('vertex_index',index)
    colors = np.zeros(len(verts),int)
    colors[index] = np.repeat(face_m,counts)
    tile = np.isin(colors,[i for i,m in enumerate(me.materials) if m.name.startswith('tile-')])
    whole,shards = [],[]
    rng = Random(257)
    X,Y = round(x,1), round(y,1)
    side = 1 if x < X else -1
    for j,(sx,sy) in enumerate(((-side,1),(-side,-1),(side,-1))):
        cx,cy = X+sx*.05,Y+sy*.05
        group = tile & (abs(verts[:,0]-cx)<.05) & (abs(verts[:,1]-cy)<.05)
        if not group.any():
            continue
        enamel = me.materials[colors[group][0]]
        verts[group,2] -= .012
        if moving:
            block = box((.0975,.0975,.010),(cx,cy,z-.010),enamel,r=.0018,seg=2,name='Whole tile')
            block.parent = st.root
            whole.append(S.track(block))
        # A splinter near the corner, an uneven diagonal, a branch. Different
        # paths on the two neighbouring plates, terminating at the grout.
        u = rng.uniform
        cut = [(.0,u(.07,.28)),(.19,.24),(.245,.32),(.34,.35),(.43,.49),
               (.54,.55),(.58,.64),(.72,.73),(u(.72,.96),1)]
        if j == 0:
            cut = [(b,a*.78) for a,b in cut]
        if j == 2:
            cut = [(a*.59,b) for a,b in cut]
        branch = [cut[3],(.54,.245),(.59,.26),(.70,.17),(.77,.18),(.93,0)]
        if j == 0:
            polygons = [[*cut,(1,0)], [*cut,(1,1),(0,1),(0,0)]]
        elif j == 1:
            polygons = [[*cut,(0,1)], [*cut[:4],*branch[1:],(0,0)],
                        [*cut[3:],(1,1),(1,0),*branch[:0:-1]]]
        else:
            polygons = [[*cut,(0,1)], [*cut,(1,1),(1,0),(0,0)]]
        for i,poly in enumerate(polygons):
            p = np.array(poly)
            center = p.mean(axis=0)
            anchor = np.array((X,Y)) + (center*.0975+.00125)*(sx,sy)
            rel = (p-center)*(.0959 if j!=2 else .0963)*(sx,sy)
            o = prism(rel,.010,enamel,r=.00060,seg=2,name='Chipped stone')
            o.parent = st.root
            if moving:
                S.track(o)
            height = u(.003,.010) * (1 if j else .54)
            rest = u(-.0015,.0007)
            shards.append((o,anchor,rest,height,u(2.5,4.1),u(-.13,.13),u(-.14,.14)))
    me.vertices.foreach_set('co', verts.ravel())
    me.update()
    def drive(q):
        for o in whole:
            o.hide_render = q >= 0
        for o,(a,b),rest,h,span,rx,ry in shards:
            o.hide_render = q < 0
            k,_ = _flight(q+.20,span,.28)
            o.location = (a,b,z-.010+rest+k*h)
            o.rotation_euler = (rx*k,ry*k,0.)
    return drive


def _shingle(st, x, y, z, moving):
    rng = Random(4096)
    u = rng.uniform
    grains = []
    for i in range(154):
        a = u(-3.25,.35) if i < 75 else u(0,TAU)
        c,s = math.cos(a),math.sin(a)
        chip = i < 13
        r = u(.0027,.0057) if chip else u(.00065,.0020)
        length = u(.055,.155) if chip else u(.047,.19)
        speed = u(3.,6.) if chip else u(1.9,4.5)
        height = u(.019,.055) if chip else u(.005,.034)
        start = (x+u(-.033,.03),y+u(-.013,.004),z+.0003)
        grains.append((start,(c*length,s*length*.87,height),speed,r,u(.48,1.1),
                       rng.choice((0,0,0,1,2)),u(-.81,.38),.39 if chip else .20,chip or i%6==2))
    materials = [mat('Broken glaze','#DBD7C9',rough=.32,coat=.25,ao=0),
                 mat('Concrete grit','#787671',rough=.78,ao=0),
                 mat('Tile biscuit','#AB9E88',rough=.71,ao=0)]
    _grains(st.root,176,14,grains,materials,not moving)


def _station_response(S,st,x):
    # The train is a single baked mesh. Select only its moulded triangular
    # handles and their straps, left joined at the overhead rail.
    train = st.o['train']
    v = _xyz(train)
    a,b,h = v.T
    use = (abs(abs(b-.345)-.105)<.016) & (h>=.607) & (h<.707)
    # Keep entire disconnected islands. This rejects poles, rails and panels
    # which merely go through the same box.
    edges = np.empty((len(train.data.edges),2),np.int32)
    train.data.edges.foreach_get('vertices',edges.ravel())
    while True:
        crossing = edges[use[edges[:,0]] != use[edges[:,1]]]
        if not len(crossing):
            break
        use[crossing.ravel()] = False
    bent = v.copy()
    bent[use,0] += (.706-h[use])*(.27+.08*np.sin(31*a[use]))
    bent[use,2] += (.706-h[use])*.032
    grips = _shape(train,'Swinging handholds',bent)
    psd = st.o['psd']
    v = _xyz(psd)
    a,b,h = v.T
    use = (b < .001) & (h > .724) & (h < .78)
    bent = v.copy()
    bent[use,2] += .05*((a[use]+.36)%.96 - np.round((a[use]+.36)%.96/.96)*.96)
    bent[use,0] += .0025
    header = _shape(psd,'Route plates',bent)
    S.track(train,psd)
    lamps = [(o,o.location.copy()) for o in st.shell if o.name.startswith('hall-lamp')]
    doors = [(o,o.location.copy()) for o in st.doors if o.name.startswith('door-psd')]
    for o,_ in lamps:
        S.track(o)
    # A single dip of the circuit, only above the struck bay. No exposure
    # adjustment, no added light. Keep the faces lit by the existing key.
    for o,c in lamps:
        p = float(_xyz(o)[:,0].mean())
        gain = math.exp(-((p-x)/.33)**4)
        m = o.data.materials[0]
        light = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        socket = light.inputs['Emission Strength']
        e = socket.default_value
        for f,k in ((13,0.),(14,.994),(15,.82),(16,0.)):
            socket.default_value = e*(1-k*gain)
            socket.keyframe_insert('default_value',frame=100+f)
    lights = [(S.track(o),o.data.energy) for o in bpy.context.scene.objects if
              o.type=='LIGHT' and o.data.type=='AREA' and abs(o.location.x/st.root.scale.x-x)<.37]
    def drive(q):
        grips.value = _wave(q-.7,11.3,12)
        header.value = _wave(q-.3,6.,6.3)
        for i,(o,c) in enumerate(lamps):
            o.location.x = c.x + .0027*_wave(q-.4,5.3+.18*(i%3),5.5)
        for i,(o,c) in enumerate(doors):
            o.location.y = c.y+.002*_wave(q-.3,2.8,4.2)
            o.rotation_euler.y = (.009 if i%2 else -.009)*_wave(q-.2,3.15,4.6)
        for o,e in lights:
            o.data.energy = e*(1-.8*max(0.,1-abs(q)/1.7))
    return drive


def station(S, play, st, dur, shot):
    """70's f14 is the slam. 71 lasts one beat. 72 starts 42 frames after
    the slam, with a last trace of vibration in the silver rim."""
    start = perf_counter()
    moving = shot == 70
    scale = st.root.scale.x
    x,y,z = st.sign.location/scale
    y -= .032*st.sign.scale.x/scale
    tiles = _fracture(S,st,x,y,z,moving)
    _shingle(st,x,y,z,moving)
    plate = next(o for o in st.sign.children if o.type == 'MESH')
    dent,flex = _plate(plate)
    S.track(plate)
    shade = S.track(_shade(st.root,'Sign contact',.53,(x,y,z+.0012)))
    if moving:
        spine = _spines(dur)
        hall = _station_response(S,st,x)
    def at(t):
        play(t)
        q = t*BEAT + {70:-14,72:42,73:70,82:320}[shot]
        if moving:
            # Drag gradually brings the rim to its terminal velocity. Keep
            # the sharp pre-shutter landing key that belongs to the shot.
            if -6 < q < 0:
                h = -.234*q - .008*q*q
                st.sign.location.z = (z+h)*scale
                st.sign.rotation_euler.x = .015*q
                st.sign.rotation_euler.z = -.010*q
            spine.value = 1.35*_wave(q,3.3,4.2) + .79*_wave(q-7,3.8,3.8)
            hall(q)
        approach = max(.001,min(1.,(q+4.3)/4.3))
        shade.scale = (.190*approach,.091*approach,1.)
        shade.hide_render = q <= -4.3
        tiles(q)
        dent.value = float(q>=0)
        flex.value = 1.36*_wave(q,2.62,18)*max(0.,min(1.,(62-q)/14))
        st.sign.rotation_euler.z += .046*_wave(q,3.2,10)
    S.impact_time = perf_counter()-start
    print(f'IMPACT {shot} built in {S.impact_time:.3f}s',flush=True)
    return at


# The board --------------------------------------------------------------

def _support(rot, diameter):
    """Dual norm of the exponent-9.2 rounded cube in models/dice. Include
    the raised pips near a flat, so a rocking edge never buries its face."""
    n = rot[2]
    q = 9.2/8.2
    shell = .5*sum(abs(x)**q for x in n)**(1/q)
    return diameter*max(shell, .506*max(map(abs,n)))


def _tap(q, size, period=3.8):
    if q < -.3 or q >= 10:
        return 0.
    return -size*math.cos(TAU*(q-.38)/period)*math.exp(-max(q-.38,0.)/1.82)


def _local(o, point):
    return o.rotation_euler.to_matrix().transposed() @ (Vector(point)-o.location)


class _Floor:
    """Group impacts by actual tile, so two feet can load the same plate.
    Depress a pair when a token straddles a joint. No scale on the gold."""
    def __init__(self,S):
        self.S = S
        self.tiles = [o for o in S.objs if o.name.startswith('tile.') and not o.hide_render]
        self.load = {}
        self.top = max(v.co.z for v in self.tiles[0].data.vertices)

    def nearest(self,p):
        return min(self.tiles,key=lambda o: (o.location.x-p[0])**2+(o.location.y-p[1])**2)

    def press(self,p,frame,travel,objects=(),pair=False,shade=0.,cover=0.):
        tile = self.nearest(p)
        near = [tile]
        if pair:
            near.extend(o for o in self.tiles if o!=tile and abs(_local(o,p).x)<.64
                        and abs(_local(o,p).y)<.40)
        for o in near:
            if o not in self.load:
                self.load[o] = (o.location.z,[])
                self.S.track(o)
            self.load[o][1].append((frame,travel,objects if o==tile else ()))
        if shade:
            c = _local(tile,p)
            c.z = self.top+cover+.001
            c.x = min(.29,max(-.29,c.x))
            c.y = min(.22,max(-.22,c.y))
            shadow = self.S.track(_shade(tile,'Landing shadow',.32,c))
            def darken(f):
                q = f-frame
                s = max(.0001,1-abs(q)/3.4)
                shadow.scale = (shade*s,shade*.88*s,1)
                shadow.hide_render = abs(q)>3
            return darken

    def update(self,f):
        for o,(height,events) in self.load.items():
            o.location.z = height
            for at,depth,bodies in events:
                dz = _tap(f-at,depth)
                o.location.z += dz
                for r in bodies:
                    r.location.z += dz


def _sand(center, frame, gel=None):
    """An oblique sheet below the pouch seam, a much shorter scatter
    around the die point. The air clears in under half a second."""
    rng = Random(616 if gel else 516)
    u = rng.uniform
    grains = []
    x,y,z = center
    if gel:
        U = gel.rotation_euler.to_matrix().col[0]
        N = Vector((U.y,-U.x,0.))
    for i in range(385 if gel else 89):
        if gel:
            # Slightly denser at the crimped corners than the middle.
            edge = (-1 if i%3 else 1)*u(.02,.335)**.68*.63
            start = Vector(center)+U*edge+N*u(.02,.08)
            v = N*u(.085,.42)+U*(u(.65,1.38)*edge+u(-.1,.1))
            v.z = u(.030,.110) + (.062 if i%13==0 else 0.)
            r,span = u(.0026,.0088),u(3.1,6.1)
        else:
            a = u(-3.4,1.5)
            c,s = math.cos(a),math.sin(a)
            start = (x+c*.055,y+s*.055,z)
            v = (c*u(.11,.36),s*u(.11,.35),u(.02,.106))
            r,span = u(.0027,.0085),u(2.9,5.6)
        grains.append((start,v,span,r,u(.48,.98),rng.choice((0,0,1,1,2,3)),
                       u(-.75,.55),.22,False))
    colors = ['#DDA65C','#F1C989','#B67D41','#895531']
    _grains(None,456,frame,grains,[mat('Sand fleck',c,rough=.67,ao=0) for c in colors])


def _foil(gel):
    """Both sides and both halves share this displacement field, including
    the welded band. The lower gusset creases first. The sealed lip follows."""
    v = _xyz(gel)
    x,y,z = v.T
    t = z/v[:,2].max()
    crease = v.copy()
    at_base = np.exp(-((t-.105)/.168)**2)*np.minimum(t*46,1)
    pleat = 24*z+4*np.sin(6*x+.7)+6*x
    crease[:,1] += at_base*(.024*np.sin(pleat)+.009*np.cos(2.1*pleat))
    crease[:,0] += at_base*.008*np.sin(7*x+17*z)
    crease[:,2] += .013*at_base*np.sin(16*x-5*z)
    ripple = v.copy()
    ripple[:,1] += .044*t*t*np.sin(6*x+5*t)+.012*t*np.cos(18*z+7*x)
    ripple[:,2] += .025*t*t*np.sin(7*x+.8)
    lower = _shape(gel,'Crimp folds',crease)
    upper = _shape(gel,'Foil flutter',ripple)
    def shake(q):
        lower.value = 1.52*_wave(q+.14,3.8,3.4) if q>=0 else 0.
        upper.value = 1.04*_wave(q-.54,4.45,4.1)
    return shake


def _coin(root,parts,amount):
    """Rigid circle on edge. Move the pivot up with the rim, not through
    the rim. Local banking adds to the authored pose."""
    base,body = parts['base'],parts['action']
    old = math.hypot(*base.rotation_euler[:2])
    base.rotation_euler.y += amount
    angle = math.hypot(*base.rotation_euler[:2])
    rise = .31*(math.sin(angle)-math.sin(old))
    base.location.z += rise
    body.location.z += rise
    body.rotation_euler.y += amount*.83


def _loose(parts,q,force):
    if 'bow' in parts:
        parts['bow'].rotation_euler.x += force*.25*_wave(q-.38,4.8,3.9)
        parts['tongue'].rotation_euler.x -= force*.035*_wave(q,5.3,2.7)
    if 'flap' in parts:
        k = force*_wave(q-.65,6.9,4.35)
        parts['flap'].rotation_euler.x -= .074*max(k,0.)
        for side in (-1,1):
            key = parts[f'strap{side}'].data.shape_keys.key_blocks['Swing']
            key.value = min(1.,max(-.65,key.value+(.31+.08*side)*k))


def _die_spin(S,play,floor,dice,players):
    """The existing spin keeps its contact point and its 42 reveal. Pass a
    transverse impulse through the corner and follow it with two precession
    cycles. Unwrap Euler angles to prevent reverse spins inside the shutter."""
    play(4/BEAT)
    die = dice[0]
    p = die.location.copy()
    p.z -= _support(die.rotation_euler.to_matrix(),die.scale.x)
    _sand(p,4)
    blades = _leaves(S,floor.nearest(p),p,4,26,4)
    shade = floor.press(p,4,.021,dice,shade=.18)
    floor.press(p,9,.008,dice)
    floor.press(p,11,.003,dice)
    angles = {}
    previous = None
    for frame in range(-6,round(S.cfg['beats']*BEAT)+6):
        play(frame/BEAT)
        m = die.rotation_euler.to_matrix()
        q = frame-4
        angle = .24*_wave(q,5.5,3.8)
        if -5 < q <= 0:
            angle += -.32*math.sin(-q*.62)
        rot = Matrix.Rotation(angle,3,Vector((.82,.57,0))) @ m
        z = _support(rot,die.scale.x)-_support(m,die.scale.x)
        previous = rot.to_euler('XYZ',previous) if previous else rot.to_euler()
        angles[frame] = previous,z
    def spin(f):
        e,dz = angles[round(f)]
        for d in dice:
            d.rotation_euler = e
            d.location.z += dz
        shade(f)
        blades(f)
        for name,(r,parts) in players.items():
            gain,delay = {'shoe':(-.071,.42),'backpack':(.054,1.1),'durian':(.035,.62)}[name]
            q = f-4-delay
            _coin(r,parts,gain*_wave(q,4.1,3.5))
            _loose(parts,q,.54)
    return spin


def _pouch(S,play,floor,dice,players,frame):
    play(frame/BEAT)
    g = next(o for o in S.tracked if o.name.startswith('Gel •'))
    p = g.location.copy()
    shake = _foil(g)
    _sand(p,frame,g)
    shade = floor.press(p,frame,.024,[g],shade=.35)
    # The shoe has its own larger jump in the source. Its reaction reaches
    # the bag and the die, then the fruit settles on the last dull tap.
    land = [('shoe',8,.012),('backpack',5.5,.007),('durian',7.5,.013)]
    for name,at,depth in land:
        r = players[name][0]
        floor.press(r.location,frame+at,depth,[r],pair=True)
    floor.press(dice[0].location,frame+4,.006,dice)
    spine = _spines(players['durian'][0])
    def thump(f):
        q = f-frame
        shake(q)
        shade(f)
        spine.value = .8*_wave(q-1.,3.5,3.) + .65*_wave(q-7.5,3.5,2.)
        for name,at,depth in land:
            r,parts = players[name]
            _coin(r,parts,.054*_wave(q-at,3.75,2.5))
            _loose(parts,q-at,.68)
    return thump


def add(S,play,shot):
    """Board shots. Pass the ordinary returned function, in beats. Do not
    call inside at(t): fragment generation and rig binding run once."""
    start = perf_counter()
    cast = {o['piece']:(o,{p['piece_part']:p for p in o.children_recursive if 'piece_part' in p})
            for o in S.tracked if 'piece' in o}
    dice = [o for o in S.tracked if o.name.startswith('die-')]
    floor = _Floor(S)
    if shot in (38,39):
        drive = _pouch(S,play,floor,dice,cast,42 if shot==38 else 0)
    elif shot in (12,21):
        drive = _close(S,play,floor,dice[0],shot)
    elif shot in _STEPS:
        drive = _steps(S,play,shot,floor,cast)
    elif shot == 36:
        drive = _die_spin(S,play,floor,dice,cast)
    else:
        raise ValueError(shot)
    def at(t):
        play(t)
        f = t*BEAT
        drive(f)
        floor.update(f)
    S.impact_time = perf_counter()-start
    print(f'IMPACT {shot} built in {S.impact_time:.3f}s',flush=True)
    return at


def _scrap(r,w,flower,tone):
    """A curled blade or petal, 2r long, w to either side of its midrib."""
    verts = []
    for j in range(7):
        t = j/6
        d = w*(.05+math.sin(math.pi*t)**(.56 if flower else .88))
        for s in (-1,0,1):
            verts.append((r*(t*2-1), d*s+r*.25*t*t, r*(.18*t*t+.14*s*s)))
    faces = [(k,k+3,k+4,k+1) for k in range(18) if k%3 != 2]
    return mesh('Petal' if flower else 'Grass tip',verts,faces,
                mat('Litter',tone,rough=.47,sss=.12,ao=0),sm=0)


def _leaves(S,tile,point,frame,seed,count=3,petal=False):
    """A curled scrap caught at the tile edge, blown down the bank. Lift
    and pitch decay separately. Each tip follows its own curved midrib."""
    rng = Random(seed)
    u = rng.uniform
    bits = []
    eye = _local(tile,S.C.location)
    p = _local(tile,point)
    side = -1 if eye.y<0 else 1
    for i in range(count):
        flower = petal and i == 0
        r = u(.019,.033)
        w = .012 if flower else u(.0031,.0058)
        tone = '#F29897' if flower else rng.choice(('#8AAB41','#A6B94B','#72943B'))
        o = _scrap(r,w,flower,tone)
        o.parent = tile
        x = max(-.3,min(.3,p.x+u(-.26,.27)))
        start = Vector((x,side*u(.277,.315),.098))
        drift = Vector((u(-.25,.25),side*u(.29,.51),0))
        bits.append((S.track(o),start,drift,u(4.6,7.8),u(.054,.139),u(-3,3),u(-4.,4.)))
    def lift(f):
        for i,(o,start,drift,span,high,turn,spin) in enumerate(bits):
            t = min(1.2,max(0.,(f-frame-i*.11)/span))
            d = 1-(1-min(1,t))**1.52
            o.location = start+drift*d
            o.location.z += 4*high*t*(1-t)-.147*t*t
            o.rotation_euler = (math.sin(9*t),spin*t,turn+5*d)
            o.hide_render = t>=1
    return lift


def _rock(q):
    """Successive rim-to-rim contacts. Under gravity the half-period
    shortens with the square root of the remaining angular excursion."""
    if q<0:
        return 0.
    span,amplitude = 2.17,.061
    for _ in range(3):
        if q < span:
            t = q/span
            return amplitude*4*t*(1-t)
        q -= span
        span *= .56
        amplitude *= -.31
    return 0.


def _close(S,play,floor,die,shot):
    mover = die.parent or die
    end = 14 if shot == 12 else 13
    hits = (0,8,14) if shot == 12 else (0,13)
    play(end/BEAT)
    origin = mover.location.copy()
    flat = die.rotation_euler.to_matrix()
    size = die.scale.x
    tile = floor.nearest(origin)
    # The long side of the roll is in the parent space in 12, world in 21.
    play(0)
    along = origin-mover.location
    along.z = 0.
    along.normalize()
    axis = Vector((0.,1.,0.)) if die.parent else Vector((-along.y,along.x,0.))
    top = tile.location.z+floor.top
    foil = next(m for m in tile.data.materials if m.name.startswith('enamel-ivory'))
    b = next(n for n in foil.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Coat Weight'].default_value = 1.
    b.inputs['Coat IOR'].default_value = 1.62
    b.inputs['Coat Roughness'].default_value = .045
    b.inputs['Roughness'].default_value = .13
    # First knock of 21 is on the verge. Its plate is hit only on 26/60.
    callbacks = []
    for j,h in enumerate(hits):
        play(h/BEAT)
        if shot==12 or h:
            p = mover.location.copy()
            p.z = top
            callbacks.append(floor.press(p,h,.011 if j==0 else .007,
                                         [mover],shade=.23))
    play(0)
    callbacks.append(_leaves(S,tile,origin,8 if shot==12 else 0,shot,2,True))
    data = {}
    previous = None
    for f in range(-6,round(S.cfg['beats']*BEAT)+6):
        play(f/BEAT)
        M = die.rotation_euler.to_matrix()
        center = mover.location.copy()
        if f>=end:
            angle = _rock(f-end)
            M = Matrix.Rotation(angle,3,axis) @ flat
            # Tilt on the lower edge, not around the centre of the cube.
            center = origin + along*(.42*size*math.sin(angle))
            center.z = top+_support(M,size)
        else:
            # Retain the animator's arcs, including the grass-to-porcelain
            # change of level. Replace only the former square-corner offset.
            if shot==12:
                a = die.rotation_euler.y
                old = size*.5*(1+.84*(abs(math.cos(a))+abs(math.sin(a))-1))
            else:
                old = size*(.47*sum(map(abs,M[2]))+.03)
            center.z -= old
            # A glancing impact changes spin across the short second flight.
            roll = -.138*_wave(f,6.9,4.8)
            if shot==12:
                roll += .111*_wave(f-8,5.6,2.8)
            M = Matrix.Rotation(roll,3,'X') @ M
            if f in hits and shot==12:
                center.z = top
            center.z += _support(M,size)
        # Choose the continuous Euler branch while keeping the original
        # animation's ZYX order on the child of the Changi die rig.
        order = die.rotation_mode
        e = M.to_euler(order,previous) if previous else M.to_euler(order)
        previous = e
        data[f] = (center,e)
    def roll(f):
        mover.location,die.rotation_euler = data[round(f)]
        for fn in callbacks:
            fn(f)
    return roll


# Contacts from the 60 fps cue sheet, in shot-local time (including pre-roll).
# The last number is the relative load. The bag lands on grass in 60.
_STEPS = {
    11: (('shoe',-4,1.),('backpack',0,.89),('durian',63,1.16),
         ('shoe',108,.64),('backpack',112,.58)),
    22: (('shoe',-4,.9),('backpack',0,.8),('shoe',24,1.),('backpack',28,.88)),
    24: (('shoe',0,1.1),('backpack',22,.71),('durian',27,1.15),('backpack',37,.87)),
    60: (('shoe',0,.67),('shoe',28,1.14),('backpack',28,.72)),
    84: (('shoe',14,.64),('backpack',20,.68),('durian',28,1.22)),
}


def _steps(S,play,shot,floor,cast):
    events = []
    callbacks = []
    spine = _spines(cast['durian'][0]) if 'durian' in cast else None
    carpet = bpy.data.objects.get('Kallang • marathon carpet and railings') if shot==60 else None
    for i,(who,cue,load) in enumerate(_STEPS[shot]):
        f = cue/2
        play(f/BEAT)
        root,parts = cast[who]
        anchor = root.parent or root
        p = anchor.location.copy()
        tile = floor.nearest(p)
        events.append((who,f,load))
        if shot==60 and who=='backpack':
            # The bag is on the verge. Dislodge the cut tips at its own
            # height without disturbing the nearest plate.
            rng = Random(440)
            grain = []
            for _ in range(7):
                a = rng.uniform(-2.8,-.02)
                c,s = math.cos(a),math.sin(a)
                grain.append(((p.x+.22*c,p.y+.22*s,p.z),
                              (.16*c,.16*s,rng.uniform(.05,.125)),4.6,.012,.25,0,0.,.1,False))
            _grains(None,460,f,grain,[mat('Cut grass','#86A13D',rough=.7,ao=0)])
            continue
        strength = {'durian':.014,'shoe':.010,'backpack':.008}[who]
        if carpet:
            # The stadium artist laid a continuous felt runner over these
            # plates. Carry the depression through it, leaving the barriers
            # rigid. Its own take-off already throws petals and grit.
            v = _xyz(carpet)
            z = v[:,2]
            radius = np.linalg.norm(v[:,:2]-p[:2],axis=1)
            edge = np.clip((.384-radius)/.108,0.,1.)
            weight = edge*edge*(3-2*edge)*(abs(z-p.z)<.008)
            bent = v.copy()
            bent[:,2] += .010*weight
            key = _shape(S.track(carpet), 'Felt compression', bent)
            cover = p.z-tile.location.z-floor.top
            depth = .0056*load
            callbacks.append(lambda t,k=key,h=f,d=depth: setattr(k,'value',_tap(t-h,d)/.010))
            callbacks.append(floor.press(p,f,depth,[anchor],pair=True,shade=.26,cover=cover))
            continue
        callbacks.append(floor.press(p,f,strength*load,[anchor],pair=True,shade=.3))
        if who != 'backpack' or shot==22:
            callbacks.append(_leaves(S,tile,p,f,423*shot+i,2 if who=='durian' else 3,
                                     petal=who=='shoe' and i<2 and shot!=60))
    if shot==24:
        play(9/BEAT)
        forward = floor.nearest(cast['shoe'][0].location).rotation_euler.to_matrix().col[0].copy()

    def drive(f):
        for fn in callbacks:
            fn(f)
        if spine:
            spine.value = 0.
        for who,h,load in events:
            q = f-h
            if q<0 or q>11:
                continue
            r,p = cast[who]
            if who=='durian':
                spine.value += load*.96*_wave(q,3.48,2.39)
                _coin(r,p,.036*load*_wave(q,4.21,1.72))
            else:
                _coin(r,p,(.057 if who=='shoe' else -.043)*load*_wave(q,3.36,2.8))
                _loose(p,q,load*.86)
        if shot==24:
            # First the bag's mass runs into the heel, then the fruit drives
            # it back into the shoe. Equal and opposite impulses divided by
            # relative masses. A soft pack takes longer to return to shape.
            shoe,a = cast['shoe']
            bag,b = cast['backpack']
            dur,c = cast['durian']
            j = .042*_wave(f-9,5.8,2.5)
            k = .065*_wave(f-13.5,5.,2.36)
            shoe.location += forward*(j+.26*k)
            bag.location += forward*(k-j)*.82
            dur.location -= forward*(k*.55)
            b['action'].scale.y *= 1.-.085*_wave(f-9.,5.4,2.7)-.047*_wave(f-13.5,4.9,2.)
            _loose(b,f-9,1.27)
            _loose(b,f-13.5,-.96)
            _loose(a,f-9.35,1.3)
            _loose(a,f-14.22,.52)
        if shot==84:
            spine.value += .77*_wave(f-7,3.55,2.15)-.91*_wave(f-10,3.4,2.7)
    return drive


# The first throw, on the open beach ------------------------------------

def _level():
    """Height of the bare ground under a place, without what grows on it."""
    ground = bpy.data.objects['ground']
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    back = ground.matrix_world.inverted()
    def at(x,y):
        ok,p,*_ = ground.ray_cast(back @ Vector((x,y,3.)),back.to_3x3() @ Vector((0,0,-1)),depsgraph=deps)
        return (ground.matrix_world @ p).z if ok else 0.
    return at


def _crown(level, point, frame, seed, count, reach, high, spread, toward, rim=None):
    """Sand pushed aside by a rounded corner: a ring that opens in uneven
    fingers, dry on top, darker from underneath. Most of it stays low and
    lands beside the mark. One gravity for all, softer than the die's, a
    grain is light and the air holds it. rim: along a whole edge."""
    rng = Random(seed)
    u = rng.uniform
    fingers = [(toward+spread*(2*(i+u(.2,.8))/19-1),u(.55,1.),u(.65,1.)) for i in range(19)]
    grains = []
    for i in range(count):
        a,strong,far = fingers[i%19]
        a += rng.gauss(0.,.15)
        c,s = math.cos(a),math.sin(a)
        k = u(.16,1.)
        h = high*strong*k*u(.8,1.1)
        d = reach*far*(.35+.65*k)*u(.75,1.1)
        r = .0032+.0058*u(0,1)**2.3
        start = point+rim*u(-1,1) if rim else point
        x,y = start.x+c*u(.040,.085),start.y+s*u(.040,.085)
        z = level(x,y)
        grains.append(((x,y,z),(c*d,s*d,h,level(x+c*d,y+s*d)-z),math.sqrt(8*h/.031),r,
                       u(.6,1.),rng.choice((0,0,1,1,2,2,2,3)),u(-.25,.6),.16,False))
    tones = ('#F3DDB2','#F9E8C8','#DDBB86','#B58D5C')
    return _grains(None,seed,frame,grains,[mat('Beach sand',c,rough=.75,ao=0) for c in tones],halves=True)


def throw(S, hits, flat):
    """hits = [(point on the ground, frame, heading of the travel)] of the two
    strikes on sand and the rim at the edge of the lawn. flat = (centre, yaw,
    half width, frame) of the face that comes down on the grass. The scraps
    ride down slowly and are lost between the blades of the lawn."""
    level = _level()
    (a,fa,way),(b,fb,way2),(c,fc,_) = hits
    sand = [(_crown(level,a,fa,811,900,.30,.27,math.pi,way),fa),
            (_crown(level,b,fb,812,430,.22,.16,math.pi,way2),fb)]
    centre,yaw,half,down = flat
    # The face closes on the inland side of the rim. Sand leaves the front.
    turned = Matrix.Rotation(yaw,3,'Z')
    sand.append((_crown(level,c,fc,813,240,.15,.085,1.1,yaw-math.pi/2,turned.col[0]*half*.9),fc))
    # Out of the scene except while it flies: fx/lawn leaves the ground
    # bare around anything loose that it finds there, for the whole take.
    def show(f):
        for o,start in sand:
            o.hide_render = not -1 <= f-start <= 16
    S.live(lambda t: show(t*BEAT))
    rng = Random(63)
    u = rng.uniform
    turf = .030
    bits = []
    def scrap(x,y,frame,heading,far,flower=None):
        rise,sink,air = (u(.070,.080),.0110,3.) if flower else (u(.075,.112),.0140,2.4)
        o = _scrap(*(u(.0155,.0175),.0100) if flower else (u(.017,.026),u(.0032,.0048)),bool(flower),
                   flower or rng.choice(('#9DBB4A','#B9C95A','#86A840')))
        soil = min(level(x,y),level(x+far*math.cos(heading),y+far*math.sin(heading)))-.012
        bits.append((S.track(o),x,y,level(x,y)+turf*.6,soil,frame,heading,far,rise,sink,air,u(-3,3),u(-.34,.34),u(0,TAU)))
    side = lambda x,y: centre+turned @ Vector((x*half,y*half,0.))
    # Out from under the closing face, along the turf on either hand.
    for x,y,turn,late in ((1.07,-.30,1.15,.0),(1.08,.12,.75,.2),(1.07,.62,1.05,-.2),(1.06,.95,1.4,.3),
                          (-1.08,-.62,2.95,-.1),(-1.06,-.95,3.3,.2)):
        p = side(x,y)
        scrap(p.x,p.y,down+late,yaw+turn+u(-.15,.15),u(.09,.16))
    # A petal of the small bed between the stones, brushed by the second
    # hop, and one that lets go of the pink bed as the weight comes down.
    scrap(11.165,1.80,fb+1.2,2.75,.15,'#F7F1EA')
    scrap(11.40,2.66,fc+1.,-.20,.15,'#F3A3AE')
    def drive(f):
        show(f)
        for o,x,y,z,soil,frame,heading,far,rise,sink,air,turn,bank,own in bits:
            t = f-frame
            gone = 1-math.exp(-max(t,0.)/air)
            d = far*(1-math.exp(-max(t,0.)/(2.2*air)))
            # The swing of a falling leaf, stronger as it loses its speed.
            swing = min(1.,max(t,0.)/9.)*math.sin(.52*t+own)
            px = x+math.cos(heading)*d-math.sin(heading)*.016*swing
            py = y+math.sin(heading)*d+math.cos(heading)*.016*swing
            o.location = (px,py,z+(rise+sink)*air*gone-sink*max(t,0.))
            o.rotation_euler = (bank+.75*swing,2.2*math.exp(-max(t,0.)/4.)*math.sin(.8*t+own),turn+.9*gone+.05*t)
            o.hide_render = t < 0 or o.location.z < soil
    return drive
