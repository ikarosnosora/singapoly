"""The same morning in the carton and at sea. All time here is in 30 fps
frames, local to the little swim. Use opening(S, rise, LOW) around shot 6.
"""
import math
from math import radians as rad, sin, cos
import random
import numpy as np

import bpy
from mathutils import Vector, Euler
from kit import mat, lathe, light, link
from film import BEAT, clamp, mixv, curves
from models.duck import DRAFT

PRELUDE = 4
# The city need not linger, let it sweep past. Its six
# beats of growth run between these two film beats, quick off the mark, soft landing.
CITY = (3.45, 5.72)
def city_time(t):
    """beat of the film -> beat of the old six-beat ascent"""
    a,b = CITY
    if t<=a: return t-a
    if t>=b: return 6+t-b
    return 6*(1-(1-(t-a)/(b-a))**1.45)
def film_time(c):
    a,b = CITY
    if c<=0: return a+c
    if c>=6: return b+c-6
    return a+(b-a)*(1-(1-c/6)**(1/1.45))


def ease(a,b,t):
    u = clamp((t-a)/(b-a))
    return u*u*(3-2*u)


def pose(f, *keys):
    for (a,x), (b,y) in zip(keys,keys[1:]):
        if f < b: return x + (y-x)*ease(a,b,f)
    return keys[-1][1]


class Toy:
    def __init__(self, S, parent=None):
        self.root = S.bring('duck')
        self.root.parent = parent
        parts = {o['duck_part']:o for o in self.root.children_recursive if 'duck_part' in o}
        self.head, self.hull = parts['head'], parts['hull']
        S.track(self.root, self.head, self.hull)
        if S.cfg['n'] == 'J':
            # The return uses the broad daylight diffusers over the carton.
            boxes = [o for o in bpy.context.scene.objects if o.type == 'LIGHT'
                     and o.data.type == 'AREA' and o.location.y < 0]
            boxes.sort(key=lambda o:o.data.energy,reverse=True)
            self.water_lights(S,[(o,max(o.data.energy,1.)) for o in boxes[:2]])

    def water_lights(self, S, sources):
        # The opening hides the area lights from glossy rays on the sea.
        # Bind only the toy's optics to the real centres, sizes and fades.
        controls = []
        materials = {m for o in self.root.children_recursive if o.type=='MESH'
                     for m in o.data.materials if m and m.node_tree}
        for material in materials:
            nodes = material.node_tree.nodes
            for name,(lamp,peak) in zip(('duck_key','duck_rim'),sources):
                if name not in nodes: continue
                nodes[name].inputs[0].default_value = lamp.location
                if name+'_spread' in nodes:
                    nodes[name+'_spread'].outputs[0].default_value = 4./lamp.data.size**2
                controls.append((nodes[name+'_power'].outputs[0],lamp,peak))
        def light_at(t):
            for power,lamp,peak in controls:
                power.default_value = 0. if lamp.hide_render else lamp.data.energy/peak
        if controls: S.live(light_at)

    def act(self, position, scale, yaw, pitch, roll, turn, dip, cock, give=0., squash=1.):
        o = self.root
        o.location = position
        o.rotation_euler = (rad(roll),rad(pitch),yaw)
        o.scale = (scale/squash**.43, scale/squash**.43, scale*squash)
        self.head.rotation_euler = (rad(cock),rad(dip),rad(turn))
        self.hull.data.shape_keys.key_blocks['Give'].value = give


def course(f):
    # Constant slow drift, then arrest over the last four frames.
    t = min(f,27.) + 2*(1-(1-clamp((f-27.)/4))**2)
    return (29-t)*.025, (29-t)*.0055


def float_height(f):
    return .029*sin(.233*f-.72) * (1-ease(27,34,f)) + .164*ease(28,34,f)


def float_yaw(f):
    return 15.5 + 4.3*sin(min(f,32)*.124-.95)


def wake(x,y,f):
    """x towards the tail, units of the unscaled model. A little displaced
    water at the bow, diverging crests off the shoulders, a low stern wave."""
    ab = np.abs(y)
    radius = np.hypot(x+.045, y*1.56)
    bow = .026*np.exp(-((radius-1.02)/.115)**2)
    wave = (radius-1.08) - .041*f
    bow += .012*np.cos(15*wave)*np.exp(-((radius-1.27)/.35)**2)
    bow *= np.clip(.45-x,0.,1.)
    delta = ab - (.643+.33*x+.037*np.sin(3*x-.07*f))
    v = .033*np.cos(17*delta)*np.exp(-((delta-.016)/.32)**2)
    v *= np.clip((x+.56)*2,0.,1.)*np.exp(-.43*np.maximum(x,0))
    trail = .014*np.cos(12*(x-.039*f-.3*y*y))*np.exp(-2*y*y-.7*(x-1)**2)
    contact = .030*np.exp(-((radius-.984)/.061)**2)
    return contact + (bow+v+trail)*(1-.83*ease(28,38,f))


def coords(o):
    v = np.empty((len(o.data.vertices),3),'f4')
    o.data.vertices.foreach_get('co',v.ravel())
    return v


def refine(o, centre, reach):
    # Only split the few inches seen in close-up. Preserve the closed water
    # volume, distant waves and point attributes, notably the shore foam.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    x,y = centre[:2]
    for v in bm.verts:
        v.tag = abs(v.co.x-x)<reach and abs(v.co.y-y)<reach and v.co.z>-.2
    edges = [e for e in bm.edges if e.verts[0].tag and e.verts[1].tag]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=2, use_grid_fill=True)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def runoff(ground, origin, sea, near, xy, x, radius):
    """Follow the real beach profile with the last shallow surge.
    Both the surface and the drying line are driven by distance inland."""
    import lawn
    field = lawn.land(ground)
    shore = field('shore',*xy)
    profile = np.maximum(0.,field('z',*xy)) + .006
    fringe = .024*np.sin(9.3*x) + .014*np.sin(19*x+1.7) + .042*np.cos(3*x)
    channel = shore + fringe
    coast = np.clip((.63-shore)*8.,0,1) * np.clip((shore+.14)*7.,0,1)
    coast *= np.clip((5.6-radius)*.85,0,1)
    coast *= np.clip((field('quay',*xy)-.05)*6,0,1)
    # Reuse the ocean's foam shader for the fine broken edge of the surge.
    # Its usual mask comes back with the rest of the coastline.
    me = sea.data
    me.attributes.new('backwash','FLOAT','POINT')
    mask = np.zeros(len(me.vertices),'f4')
    material = me.materials[0]
    wire = material.node_tree.links.new
    foam = next(n for n in material.node_tree.nodes if n.type=='MIX_SHADER'
                and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.type=='BSDF_PRINCIPLED')
    q = lawn.wire(material)
    spray = q('Attribute',attribute_name='backwash',out='Fac')
    bubbles = q('TexNoise',None,q('TexCoord',out='Object'))
    bubbles.node.inputs['Scale'].default_value = 62.
    breakup = q('MapRange',None,bubbles,.34,.66,.28,1.,interpolation_type='SMOOTHSTEP')
    weight = q('Math','MULTIPLY',spray,breakup)
    wire(q('Math','MAXIMUM',foam.inputs[0].links[0].from_socket,weight),foam.inputs[0])
    def retreat(f):
        return .333*(1-ease(43,54,f)) + .042*(1-ease(49,60,f))
    def wash(surface,f):
        if not 42 < f < 60: return surface
        rim = channel - retreat(f)
        depth = .006*np.cos(31*rim+f*.47) + .004*np.sin(9*x+f*.77)
        gathered = .019*np.exp(-((rim+.016)/.046)**2)
        film = profile + depth + gathered - .70*np.maximum(rim,0.)
        # Fill the trough between the outward splash and the receding lip.
        k = coast*ease(42,44,f)*(1-ease(52,60,f))
        k *= np.clip((2.1+.52*(f-44)-radius)*1.4,0,1)
        aerated = .075 + .46*np.exp(-((rim+.007)/.026)**2)
        mask[near] = k*aerated*np.clip((.51-shore)*4.,0,1)
        me.attributes['backwash'].data.foreach_set('value',mask)
        return surface + k*np.maximum(film-surface,0.)
    def stain():
        # Install downstream of the scanned sand, once lawn.lay has run.
        import sand
        F = sand.Finish(ground.data.materials[0], 1/1920)
        strength = F.q('Value')
        line = F.q('Value')
        split = F.q('VectorMath','DISTANCE',F.p,tuple(origin),out='Value')
        band = F.mul(F.range(split,1.3,3.3,1.,0.),F.range(F.attribute('quay'),.06,.19))
        d = F.attribute('shore')
        band = F.mul(band,F.range(d,-.06,.055))
        d = F.mad(F.noise(4.6,3.),.21,F.add(d,-.105))
        wet = F.mul(band,F.range(F.op('SUBTRACT',d,line),-.055,.043,1.,0.))
        wet = F.mul(wet,strength)
        bs = F.bs.inputs
        color = bs['Base Color'].links[0].from_socket
        rough = bs['Roughness'].links[0].from_socket
        F.link(F.tint(color,F.mad(wet,-.285,1.)),bs['Base Color'])
        F.link(F.mix(wet,rough,.24,'FLOAT'),bs['Roughness'])
        F.link(F.mul(wet,.23),bs['Coat Weight'])
        bs['Coat Roughness'].default_value = .17
        return strength,line
    inputs = None
    def live(f):
        nonlocal inputs
        if not 42 < f < 60 and mask.any():
            mask.fill(0)
            me.attributes['backwash'].data.foreach_set('value',mask)
            me.update()
        if inputs is None: inputs = stain()
        strength,line = inputs
        strength.default_value = ease(41,44,f)*(1-ease(57,76,f))
        line.default_value = min(.50,retreat(f-3)*.37+.212)
    return wash, live


def tide(ground, sea, origin, right, forward, size):
    refine(sea,origin,2.2)
    p = coords(sea)
    px,py = p[:,0]-origin.x, p[:,1]-origin.y
    near = (np.hypot(px,py)<4) & (p[:,2]>-.5)
    x = (px[near]*right.x + py[near]*right.y)/size
    y = (px[near]*forward.x + py[near]*forward.y)/size
    z = p[near,2].copy()
    radius = np.hypot(x,y)
    feather = np.clip(1.55-radius*.24,0,1)
    wash, damp = runoff(ground,origin,sea,near,p[near,:2].T,x,radius)
    def live(f):
        damp(f)
        if f >= 62:
            p[near,2] = z
            sea.data.vertices.foreach_set('co',p.ravel())
            sea.data.update()
            return
        dx,dy = course(f)
        theta = rad(float_yaw(f))
        u,v = (x-dx)*cos(theta)+(y-dy)*sin(theta), (y-dy)*cos(theta)-(x-dx)*sin(theta)
        # Low cross seas, then rings travelling in against the little V.
        h = .011*np.sin(3*x+6*y-.096*f) + .005*np.sin(8.3*x-4.6*y+.15*f)
        h += wake(u,v,f) * (1-ease(42,46,f))
        q = radius + .018*np.sin(5*x+2*y)
        front = 2.36-.139*(f-28)
        h += .023*np.exp(-((q-front)/.67)**2)*np.cos(15*(q-front))*ease(27,29,f)*(1-ease(32,35,f))
        h += float_height(f)*np.exp(-.25*radius**3)*(1-ease(42,49,f))
        # The bulge breaks outwards around the first piece of shore.
        crest = .87+.30*max(0,f-43)
        curl = .94 + .19*np.sin(9*x+1.5*y)*np.cos(y*6.-.38*f)
        h += .35*curl*np.exp(-((q-crest)/.376)**2)*ease(41,44,f)*(1-ease(44,51,f))
        h += .027*np.cos(12*(q-crest))*np.exp(-((q-crest+.28)/.84)**2)*ease(42,46,f)
        p[near,2] = wash(z + size*feather*h*(1-ease(50,62,f)), f)
        sea.data.vertices.foreach_set('co',p.ravel())
        sea.data.update()
    return live


def landfall(S, ground, centre, start_beat):
    """Lift a tongue of the real shore. Its weight comes out of Sunk, so
    every point is exactly home when the rest of the island catches up."""
    basis = coords(ground)
    sunk = ground.data.shape_keys.key_blocks['Sunk']
    low = np.empty_like(basis)
    sunk.data.foreach_get('co',low.ravel())
    d = np.hypot((basis[:,0]-centre.x)*.82, basis[:,1]-centre.y)
    keys = []
    d += .096*np.sin(4.1*basis[:,0]+.9*basis[:,1]) + .056*np.sin(7.2*basis[:,1])
    for i,r in enumerate((.72, 1.62, 3.5, 6.4)):
        w = np.clip(1-(d-r)/(1.45+r*.52),0,1)
        p = basis + (basis-low)*(w*w*(3-2*w))[:,None]
        k = ground.shape_key_add(name='Landfall %d'%i,from_mix=False)
        k.data.foreach_set('co',p.ravel())
        keys.append(k)
    # The pale paving belongs to the road that follows the beach.
    attr = ground.data.attributes['paved'].data
    streets = np.empty(len(attr),'f4')
    attr.foreach_get('value',streets)
    # lawn.lay is called after shot setup. Until the road lands, fill its
    # footprint using the same turf recipe, then restore the exact map.
    turf_maps = None
    last = None
    def reveal(t):
        nonlocal turf_maps, last
        k = ease(film_time(.64)*BEAT,film_time(1.07)*BEAT,(t-start_beat)*BEAT)
        if k == last: return
        attrs = ground.data.attributes
        if 'turf' in attrs:
            if turf_maps is None:
                import lawn
                final = np.empty((len(streets),4),'f4')
                attrs['turf'].data.foreach_get('color',final.ravel())
                fresh = final.copy()
                quay, shore = np.empty_like(streets), np.empty_like(streets)
                attrs['quay'].data.foreach_get('value',quay)
                attrs['shore'].data.foreach_get('value',shore)
                border = np.minimum(quay-.125,shore-.53)
                bare = (border>-.04) & (streets>.05)
                c = lawn.nature(basis[bare,0],basis[bare,1],border[bare])[0]
                fresh[bare,:3] = lawn.shade(c,np.zeros(len(c),'f4'),True)
                fresh[bare,3] = np.clip(.5+border[bare]/.09,0.,1.)
                turf_maps = fresh, final
            fresh, final = turf_maps
            values = final if k==1 else fresh if k==0 else fresh*(1-k)+final*k
            attrs['turf'].data.foreach_set('color',values.ravel())
        attrs['paved'].data.foreach_set('value',streets*k)
        ground.data.update()
        last = k
    S.live(reveal)
    def at(f):
        # It clears the sea at frame 43, and bears the full weight at 44.
        arrive = [ease(34,42,f)*.911+.089*ease(42,44,f),
                  ease(43,49,f),.85*ease(45,50,f)+.15*ease(50,58,f),
                  .82*ease(50,56,f)+.18*ease(56,65,f),0.]
        for k,a,b in zip(keys,arrive,arrive[1:]): k.value = (a-b)*sunk.value
    return at


def torn_sheet(S, where, right, forward, size, water):
    """A little crescent of water caught under the breast. Perforations
    open through the film, then the scalloped rim comes off in beads."""
    me = bpy.data.meshes.new('Wash | curtain')
    o = link(bpy.data.objects.new(me.name,me))
    o.visible_shadow = False
    me.materials.append(water)
    relax = o.modifiers.new('Surface tension','SMOOTH')
    relax.factor = .72
    relax.iterations = 5
    shell = o.modifiers.new('Water skin','SOLIDIFY')
    shell.thickness = .003
    shell.offset = 0.
    # u follows the hull. v runs from the beach to the free edge.
    u,v = np.meshgrid(np.linspace(-1,1,145),np.linspace(0,1,65))
    ids = np.arange(u.size).reshape(u.shape)
    faces = np.stack((ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]),-1)
    ridge = .53 + .09*np.sin(13*u+.3) + .062*np.sin(29*u) - .24*u
    ridge += .41*np.exp(-((u+.49)/.13)**2) + .29*np.exp(-((u-.36)/.09)**2)
    ridge *= np.sqrt(np.maximum(0,1-u**6))
    holes = [(-.77,.49,.12,.37),(-.46,.68,.078,.19),(-.14,.53,.20,.45),
             (.24,.78,.14,.28),(.61,.52,.18,.40),(.91,.79,.115,.41),
             (-.49,.23,.095,.14),(.24,.22,.13,.155)]
    def live(t):
        frame = t*BEAT
        o.hide_render = not 44 <= frame <= 47
        if o.hide_render: return
        f = frame-44
        x = (.85+.028*f)*u*(1-.28*np.sin(v*math.pi*.85)) + v*v*.19
        x += .022*np.sin(16*u+7*v)
        y = -.83+.43*u**2 + v*(.24+.28*f) + .065*np.sin(9*u-6*v+.74*f)
        y += .12*np.cos(v*5+u*13) * (v-.52)
        h = (.24,.91,1.11,.87)[round(f)]
        z = .18 - .092*(1-v)**4 + size*(v*ridge*h + .034*np.sin(16*u+4*v))
        vertices = (np.array(where) + size*x[...,None]*np.array(right)
                    + size*y[...,None]*np.array(forward))
        vertices[:,:,2] += z
        alive = np.ones_like(v, dtype=bool)
        for a,b,dx,dy in holes:
            r = ((u-a+.022*np.sin(9*v))/dx)**2 + ((v-b)/dy)**2
            alive &= r > (.15,.84,1.36,2.11)[round(f)]**2
        # The highest scallops split first, leaving a shorter ragged skirt.
        alive &= v < 1.06-.18*max(f-1,0)+.07*np.cos(15*u)
        use = faces[np.all(alive.ravel()[faces],axis=-1)].reshape(-1,4)
        me.clear_geometry()
        if len(use):
            me.from_pydata(vertices.reshape(-1,3).tolist(),[],use.tolist())
            me.polygons.foreach_set('use_smooth',np.ones(len(use),bool))
            me.update()
        else: o.hide_render = True
    S.live(live)


def spray(S, where, right, forward, size):
    rng = random.Random(2912)
    water = mat('Salt spray', '#F3FCFF', trans=.96, ior=1.334, rough=.046, ao=0)
    torn_sheet(S,where,right,forward,size,water)
    seed = lathe([(cos(i*math.pi/12),sin(i*math.pi/12)) for i in range(-6,7)],
                 water, 12, name='Salt spray', sm=180)
    parts = []
    for i in range(112):
        o = seed if not i else link(seed.copy())
        o.visible_shadow = False
        if i < 78:
            a = rng.uniform(0,math.tau)
            way = right*cos(a) + forward*sin(a)
            start = rng.uniform(43.2,45.5)
            p = way*rng.uniform(.57,.84)
            v = way*rng.uniform(.07,.28)
            up = rng.uniform(.16,.51)
        else:
            # Flung from the torn lip in small families, with a few higher
            # drops following the underside of the departing toy.
            x = rng.choice((-.53,-.36,.08,.31,.49)) + rng.uniform(-.085,.085)
            p = right*x-forward*(.72-.34*x*x)
            start = rng.uniform(44.,44.55)
            v = right*rng.uniform(-.13,.17)+forward*rng.uniform(.12,.42)
            up = rng.uniform(.50,.95)-.2*x
        radius = .006 + .019*rng.random()**2
        parts.append((S.track(o),p,v,start,up,radius))
    def at(f):
        for o,p,v,start,up,r in parts:
            t = max(0.,f-start)
            z = .165 + size*(up*t-.084*t*t)
            o.location = where + size*(p+t*v) + Vector((0,0,z))
            velocity = v+Vector((0,0,up-.168*t))
            o.rotation_euler = velocity.to_track_quat('Z','Y').to_euler()
            w = r*size*ease(start-.5,start+.5,f)*(1-ease(50,55,f))
            stretch = 1.04 + .98*velocity.length + .65*(1-ease(0,2,t))
            o.scale = (w,w,w*stretch)
            o.hide_render = z < -.03 or f<start or f>=55
    return at


def interlude(S, start_beat, low):
    origin_eye,aim,lens = low
    direction = Vector(aim)-Vector(origin_eye)
    forward = direction.xy.to_3d().normalized()
    right = Vector((forward.y,-forward.x,0.))
    heading = math.atan2(right.y,right.x)
    # Approach the near beach along the sightline of shot 5.
    # Find the first stretch of lawn behind the beach, not an islet.
    # This keeps the launch under the toy through restagings of the crane.
    ground = bpy.data.objects['ground']
    v = coords(ground)
    shore = np.empty(len(v),'f4')
    ground.data.attributes['shore'].data.foreach_get('value',shore)
    rel = v[:,:2] - np.asarray(origin_eye[:2],'f4')
    lateral = rel[:,0]*right.x + rel[:,1]*right.y
    along = rel[:,0]*forward.x + rel[:,1]*forward.y
    beach = (abs(lateral)<.035) & (along>0) & (shore>.71) & (v[:,2]>.19)
    origin = Vector(origin_eye).xy.to_3d() + forward*float(along[beach].min())
    size = .54
    distance = size*2.22*lens/(36*.5625*.503)
    # Keep the waterline at about 72% to clear the ships during the hold.
    slope = direction.z / direction.xy.length
    h = (.216*36/lens - slope)/(1+.216*36/lens*slope)
    near_eye = origin-forward*distance + Vector((0,0,distance*h))
    toy = Toy(S)
    shore = landfall(S,ground,origin,start_beat)
    from fx import sea
    waves = sea.Breakthrough(ground, bpy.data.objects['water'],
                             toy, origin, right, city_time=city_time)
    # A low card warms the cheek and a kicker catches the crown.
    bounce = light('AREA',origin-right*2.7-forward*1.8+Vector((0,0,1.76)),
                   origin+Vector((0,0,.45)), k=12, size=2.6, color=(1.,.72,.48))
    edge = light('AREA',origin+right*.94+forward*1.4+Vector((0,0,1.95)),
                 origin+Vector((0,0,.51)), k=18, size=1.6, color=(1.,.70,.40))
    edge.visible_glossy = False
    S.track(bounce,edge)
    toy.water_lights(S,[(bounce,74.),(edge,24.)])
    # The city's coastal shadow pass can see the duck at a different
    # position on a single-frame test. Keep the toy self-shadowing.
    shadows = [o for o in toy.root.children_recursive if o.visible_shadow]
    def live(t):
        for o in shadows: o.visible_shadow = True
        f = (t-start_beat)*BEAT
        waves(f)
        # On the push the toy covers a quarter of a frame per exposure.
        # A short shutter keeps the bill legible. Normal by the city cue.
        shutter = S.cfg['blur'] or .5
        action = ease(40,43,f)*(1-ease(47,54,f))
        bpy.context.scene.render.motion_blur_shutter = shutter*(1-.93*action)
    S.live(live)
    def at(t):
        f = (t-start_beat)*BEAT
        shore(f)
        # No tilt or change of lens at the join. Only the eye moves back.
        if f < 56:
            eye = Vector(mixv(near_eye,origin_eye,ease(43,56,f)))
            S.cam(eye, eye+direction, lens)
            S.C.data.clip_end = 5000
        bounce.data.energy = 74*(1-ease(45,58,f))
        edge.data.energy = 24*(1-ease(45,56,f))
        dx,dy = course(f)
        x,y = dx*size,dy*size
        z = size*(float_height(f)-DRAFT) + waves.heave(f)
        z += (.22-z)*ease(41,44,f)
        free = max(0.,min(f,58)-44)
        # Keep rising clear of the lens as it pulls back. A brief push
        # through the first airborne exposure precedes the ballistic arc.
        z += 1.475*free-.018*free**2-.902*ease(0,1,free)
        x += .136*free
        y += .205*free
        yaw = float_yaw(f) - 10*free
        pitch = 2.2*sin(min(f,29)*.235-.3) + pose(f,(28,0),(34,-3),(42,-3),(44,4)) + 25*free
        bank = 2.7*cos(.163*min(f,34)) + 9*free
        look = pose(f,(-3,1),(14,17),(27,-5),(29,-5),(34,24),(42,24),(46,0))
        dip = pose(f,(0,-1),(16,3),(27,0),(29,0),(34,-23),(42,-23),(45,5),(49,1))
        slope = pose(f,(0,1),(14,-2),(28,0),(34,11),(42,11),(46,0))
        give = pose(f,(28,0),(31,.27),(34,0),(42,0),(44,.88),(46,-.65),(49,0))
        squeeze = pose(f,(41,1),(43,.81),(44,.77),(45,1.115),(47,.965),(49,1))
        p = origin + right*x + forward*y + Vector((0,0,z))
        # Tumble around the centre of the toy, not the contact point.
        pivot = Vector((-.08,0.,.74))*size
        turn = Euler((rad(bank),rad(pitch),heading+rad(yaw)))
        p += (pivot-turn.to_matrix()@pivot)*ease(0,1,free)
        toy.act(p,size,heading+rad(yaw),pitch,bank,look,dip,slope,give,squeeze)
        if f>=56: toy.root.scale = (0.,0.,0.)
    return at


def delay_gardens(S):
    """meadow.rise bakes its own six-beat tree keys *after* shot setup,
    then registers their visibility. Offset both on this stage only."""
    register = S.live
    def install(fn):
        if (getattr(fn,'__module__','').split('.')[-1] == 'meadow'
                and getattr(fn,'__qualname__','').startswith('rise.')):
            for ob in bpy.context.scene.objects:
                if not ob.name.startswith('meadow.grove') or not ob.animation_data: continue
                for fc in curves(ob.animation_data.action):
                    for key in fc.keyframe_points:
                        key.co.x = 100+film_time((key.co.x-100)/BEAT)*BEAT
                    fc.update()
            register(lambda t: fn(city_time(t)))
            S.live = register
        else:
            register(fn)
    S.live = install


def opening(S, rise, low):
    """Prepend four beats to the existing ascent. The stage installs sky,
    lawn and birds later; only the callbacks created by rise use city time."""
    first = len(S.lives)
    ascent = rise(S)
    live = S.lives[first:]
    S.lives[first:] = [lambda t, fn=fn: fn(city_time(t)) for fn in live]
    swim = interlude(S,0,low)
    delay_gardens(S)
    def at(t):
        ascent(city_time(t))
        swim(t)
    return at


def in_box(S, box_shot):
    """The lid reveals a printed board and one dry, stationary token."""
    import carton
    from models.folding_board import board
    lid = box_shot(S)
    insert = S.track(board(bpy.data.objects['carton-base']))
    toy = Toy(S,insert)
    for part in toy.root.children_recursive:
        if part.name.startswith('Duck | bead'): part.hide_render = True
    # Same bearing relative to the lens as on the first swimming exposure.
    size = 1.18
    sole = coords(toy.hull)
    sole = sole[sole[:,2]<.10]
    def at(t):
        lid(t)
        f = t*BEAT
        # The liner comes up with the kick underneath the still covered toy.
        # At rest the two leaves and the crown clear both faces of the box.
        insert.location.z = .37 + (carton.H-.22-.37)*ease(27,28,f)
        heading = S.C.rotation_euler.z + rad(float_yaw(0))
        rock = pose(f,(28,0),(30,-2.4),(34,.78),(39,0))
        z = -size * np.min(sole[:,2]*cos(rad(rock)) - sole[:,0]*sin(rad(rock)))
        toy.act((3.38,-2.14,float(z)),size,heading,rock,0,1,-1,1)
    return at
