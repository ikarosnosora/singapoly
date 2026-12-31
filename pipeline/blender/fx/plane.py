"""A2 and P share the same airplane. start_beat is first entry, not the seam."""
from math import radians, pi, cos
from mathutils import Euler, Vector, Matrix
import bpy
import joints as J
from kit import link, mesh
from film import clamp, BEAT, FPS
from models import airliner_cabin as cabin

P = J.P_PLANE
SCALE = P['scale']


def ease(a,b,t):
    u = clamp((t-a)/(b-a))
    return u*u*u*(10+u*(6*u-15))


def origin():
    eye, target, lens = J.A2_P['cam']
    f = (Vector(target)-Vector(eye)).normalized()
    r = f.cross(Vector((0,0,1))).normalized()
    x,y = P['screen']
    return Vector(eye)+(f+r*((x-.5)*20.25/lens)+r.cross(f)*((.5-y)*36/lens))*P['depth']


def flight(t):
    turn = ease(.28,3.46,t)
    angles = Euler(tuple(map(radians,(-P['pitch']+6*turn,P['bank']+9*turn,P['yaw']))))
    v = Euler(tuple(map(radians,(-P['pitch'],P['bank'],P['yaw'])))).to_matrix() @ Vector((0,-P['speed'],0))
    return origin()+v*t, angles


class Sky:
    """One event face, no board or stock. Its world-space transform is keyed
    separately, so Path can read it just like a freestanding card. The plate
    sits over three cabin radii beyond the glass."""
    at, pop, T, pw, ph = 3.64, True, 0., .5328, .9472
    z0 = -ph/2
    clips = [(at,'open/wing-flight')]

    def __init__(self,S):
        from fx import event
        self.root = S.track(link(bpy.data.objects.new('P • distance',None)))
        w,h = self.pw/2, self.ph/2
        m = event.screen().copy()
        m.name = 'P • morning'
        m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.
        self.face = S.track(mesh('P • real wing',[(-w,-.012,-h),(w,-.012,-h),(w,-.012,h),(-w,-.012,h)],[(0,1,2,3)],m,0))
        self.face.parent = self.root
        self.face['tint'] = 1
        self.face.visible_shadow = self.face.visible_glossy = False
        self.faces = [self.face]
        event.ALL.append(self)
        self.cloud(m,S)

    def cloud(self,m,S):
        """Soft layers that come towards us and past us, all in the material
        of the one face: a sheet in front of it would cut its matte. The same
        field covers the picture, takes its share out of the matte and gives
        the cloud its light and shade. It closes warm, stands white with a
        breath of shape in it for the line laid in on the Mac, and ends as
        the flat white A3 opens with (Cloud's plate there)."""
        import numpy as np
        from fx.sky import negative
        screen = lambda *c: Vector(map(float,negative(np.array([c],'f4'))[0]))
        full = screen(*J.WHITE)
        tones = ((101.,screen(.83,.70,.62),screen(.97,.88,.79)),
                 (115.,screen(.85,.795,.76),full),
                 (131.,screen(.90,.868,.84),full),
                 (139.2,full,full))
        n,k = m.node_tree.nodes, m.node_tree.links
        aov = next(q for q in n if q.type=='OUTPUT_AOV')
        def new(kind,**kv):
            q = n.new('ShaderNode'+kind)
            for key,v in kv.items(): setattr(q,key,v)
            return q
        def math(op,*args):
            q = new('Math',operation=op)
            for i,v in enumerate(args):
                if isinstance(v,(int,float)): q.inputs[i].default_value = v
                else: k.new(v,q.inputs[i])
            return q
        def step(v,lo,hi):
            q = new('MapRange',interpolation_type='SMOOTHERSTEP')
            k.new(v,q.inputs[0])
            q.inputs[1].default_value,q.inputs[2].default_value = lo,hi
            return q.outputs[0]
        where = new('TexCoord').outputs['Object']
        field,layers = .5,[]
        for i in range(3):
            mp = new('Mapping')
            k.new(where,mp.inputs[0])
            noise = new('TexNoise')
            noise.inputs['Scale'].default_value = 1.
            noise.inputs['Detail'].default_value = 4.
            noise.inputs['Roughness'].default_value = .47
            k.new(mp.outputs[0],noise.inputs[0])
            part = math('MULTIPLY',math('SUBTRACT',noise.outputs[0],.5).outputs[0],0.)
            field = math('ADD',part.outputs[0],field).outputs[0]
            layers.append((mp,part.inputs[1]))
        add = math('ADD',field,0.)
        veil = step(add.outputs[0],0.,1.1)
        cov = new('VectorMath',operation='SCALE')
        k.new(aov.inputs[0].links[0].from_socket,cov.inputs[0])
        k.new(math('SUBTRACT',1.,veil).outputs[0],cov.inputs['Scale'])
        k.new(cov.outputs[0],aov.inputs[0])
        tone = new('Mix',data_type='RGBA')
        dark,light = [q for q in tone.inputs if q.type=='RGBA']
        k.new(step(field,.15,1.),tone.inputs[0])
        white = new('Emission')
        k.new(next(q for q in tone.outputs if q.type=='RGBA'),white.inputs[0])
        white.inputs[1].default_value = 1.
        mix = new('MixShader')
        k.new(veil,mix.inputs[0])
        k.new(n['Principled BSDF'].outputs[0],mix.inputs[1])
        k.new(white.outputs[0],mix.inputs[2])
        k.new(mix.outputs[0],n['Material Output'].inputs[0])
        def mist(t):
            f = t*BEAT
            add.inputs[1].default_value = -1.+2.1*clamp((f-100.5)/14.)
            for i,(mp,gain) in enumerate(layers):
                turn = (f-99.)/40.+i/3
                u = turn%1.
                # From one unit away to just before the lens.
                size = 9.*(1.-.86*u)
                seed = 3.7*i+7.3*(turn//1.)
                mp.inputs['Scale'].default_value = (size,)*3
                mp.inputs['Location'].default_value = (seed-.03*size,seed*.6,seed*.4+.075*size)
                gain.default_value = 2.1*(1.-cos(2*pi*u))/2
            i = max(0,sum(f>=q[0] for q in tones[:-1])-1)
            u = ease(tones[i][0],tones[i+1][0],f)
            dark.default_value = (*tones[i][1].lerp(tones[i+1][1],u),1.)
            light.default_value = (*tones[i][2].lerp(tones[i+1][2],u),1.)
        S.live(mist)

    def picture(self,t):
        return [(0,self.clips[0][1],max(0.,(t-self.at)*BEAT/FPS),1.)]

    def pose(self,t,pos,rot):
        M = rot.to_matrix()
        self.root.location = pos + M @ (Vector((.712,cabin.Y,cabin.Z-.021))*SCALE)
        self.root.rotation_euler = (M @ Matrix.Rotation(-pi/2,3,'Z')).to_euler()
        self.root.scale = (SCALE,)*3
        self.root.hide_render = self.face.hide_render = t<3.1
        # Its linear mean, printed by compose/wing.py: light for the cabin.
        self.face.color = (.148,.129,.112,1.)


def add(S,act,start_beat):
    root,fans,rim = cabin.build(S)
    sky = Sky(S) if S.cfg['n']=='P' else None
    # film.make keys the focus distance, but the switch and the shutter
    # belong to the exposure itself. Match both over the four handles.
    join = start_beat + P['lead']
    S.live(lambda t: setattr(S.C.data.dof,'use_dof',t>join))
    if S.cfg['n']=='A2':
        lamps = [o for o in root.children if o.type=='LIGHT']
        def exposure(t):
            u = ease(start_beat,join-4/BEAT,t)
            bpy.context.scene.render.motion_blur_shutter = (1-u)*S.cfg['blur'] + u*.25
            for lamp in lamps: lamp.hide_render = t<start_beat-.3
        S.live(exposure)
    def play(t):
        act(t)
        t = t - start_beat - P['lead']
        # A2's four trailing handles follow the incoming flight as well.
        if t>0 and S.cfg['n']=='A2':
            from take_plane import put_camera
            put_camera(S,t)
        pos,rot = flight(max(-2.2,t))
        root.location,root.rotation_euler = pos,rot
        root.scale = (SCALE if t>=-1.8 else .00001,)*3
        for q in fans: q.rotation_euler.y = t*18.
        rim.data.energy = (.86+2.6*ease(4.2,6.6,t)) if t>=-1.8 else 0.
        if sky: sky.pose(t,pos,rot)
    return play
