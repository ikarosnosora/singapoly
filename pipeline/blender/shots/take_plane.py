"""P • Between the floating name and Changi, one camera through the airplane.
Run python shots/take_plane.py to print every camera step."""
import os, sys
if __name__=='__main__': sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from functools import lru_cache
import math
import numpy as np
from film import shot, BEAT, REG, Vector
import joints as J
from fx import plane
from models.airliner_cabin import Y


def spline(rows,slope):
    """Clamped C2 cubic in moving airplane space. Match both velocities at
    the join by transforming the incoming world velocity into this space."""
    table = np.array(rows,float)
    x, y = table[:,0], table[:,1:]
    h = np.diff(x)
    delta = np.diff(y,axis=0)/h[:,None]
    M = np.diag(2*(np.r_[0,h]+np.r_[h,0]))+np.diag(h,1)+np.diag(h,-1)
    d = np.linalg.solve(M,6*np.diff(np.vstack([slope,delta,delta[-1]]),axis=0))
    def sample(t):
        i = min(len(h)-1,max(0,np.searchsorted(x,t)-1))
        u = (t-x[i])/h[i]
        return (1-u)*y[i]+u*y[i+1]+h[i]**2/6*((1-u)*((1-u)**2-1)*d[i]+u*(u*u-1)*d[i+1])
    return sample


def joint(t):
    j = J.A2_P
    eye,target,lens = j['cam']
    return (Vector(eye)+t*Vector(j['speed']),Vector(target)+t*Vector(j.get('aim_speed',(0,0,0))),lens)


def opening_time(t):
    """Title and sea are on take_open's clock, with zero at the duck."""
    import take_open
    return take_open.A2_/BEAT+REG['A2']['beats']+min(t,1.8)


@lru_cache(None)
def path():
    def incoming(t):
        p,a,lens = joint(t)
        pos,rot = plane.flight(t)
        R = rot.to_matrix().transposed()
        return np.array([*(R@(p-pos)/plane.SCALE),*(R@(a-p).normalized()),lens,0.,22.,140.])
    start = incoming(0.)
    rows = [[0,*start]]
    # eye; a point the lens looks at; focal length, roll, focus, aperture.
    # Focus passes from the row of seals to the headrests and on to infinity.
    for t,x,y,z,tx,ty,tz,l,r,d,f in [
        (.50,-.205,.688,3.11,   .00,-.320,.068, 44,-3,19.,31),
        (1.0,-.835,.86,1.57,    .00,-.068,.014, 40,-7,11.,13),
        (1.5,-.70,.61,.528,     -.061,-.044,.023, 35,-9,6.04,20),
        (2.,-.423,.335,.204,    -.122,-.005,.035, 31,-7,2.78,29),
        (2.50,-.273,.042,.081,  -.145,-.103,.035, 30,-4,1.23,48),
        (2.91,-.22,-.097,.048,  -.146,-.161,.034, 31,-2,.631,64),
        (3.22,-.197,-.157,.039, -.146,-.182,.032, 32,-1,.375,81),
        (3.52,-.18,-.180,.033,  -.146,Y,.031, 31,0,.233,106),
        (3.77,-.165,-.186,.031, -.115,Y,.030, 25,1,.25,107),
        (4.,-.145,Y,.030,       .100,Y,.025, 19,2,.64,77),
        (4.33,-.100,Y-.004,.026,.120,Y+.006,.023, 16,3,.735,55),
        (4.85,-.010,Y-.009,.020,.132,Y+.002,.032, 15,2,.59,53),
        (5.32,.065,Y-.006,.025, .140,Y,.033, 19,0,.53,90),
        (5.65,.096,Y-.003,.030, .142,Y,.033, 24,-1,.55,174),
        (6.,.115,Y-.001,.032,   .144,Y,.033, 28,-1,1.38,192),
        (6.4,.133,Y,.033,       .31,Y,.033, 30,0,2.96,81),
        (6.82,.146,Y,.033,      .50,Y,.032, 31,0,3.4,21),
        # The last look leans forward and down, and goes on so in the cloud.
        (7.3,.167,Y-.001,.032,  .55,Y-.012,.007, 32,0,3.30,14),
        (8.,.200,Y-.005,.028,   .55,Y-.031,-.036, 32.5,0,3.1,14),
        (9.,.262,Y-.014,.018,   .55,Y-.048,-.054, 33,0,2.72,14),
        (10.4,.352,Y-.028,.000, .60,Y-.062,-.064, 33,0,2.16,14)]:
        v = Vector((tx-x,ty-y,tz-z)).normalized()
        rows.append([t,x,y,z,*v,l,r,d,f])
    return spline(rows,(start-incoming(-.01))/.01)


def camera(t):
    if t<0:
        import take_open
        p,a,l = take_open.look(opening_time(t)*BEAT)
        return Vector(p),Vector(a),l,0.,22.,140.
    if t==0: return (*joint(t),0.,22.,140.)
    pos,rot = plane.flight(t)
    q = path()(t)
    M = rot.to_matrix()
    p = pos+M@(Vector(q[:3])*plane.SCALE)
    direction = M@Vector(q[3:6]).normalized()
    return p,p+direction*10,*q[6:]


def put_camera(S,t):
    p,a,l,r,d,f = camera(t)
    c = S.cam(p,a,l,roll=r,focus=max(.09,d),fstop=max(6,f))
    c.data.clip_start = .001
    c.data.clip_end = 5000


def sunrise(S):
    # A2 ends with city_rise's lamps, at a higher sun angle than the
    # panorama. Keep that angle and its warm fill over the name, then
    # follow the lower reflection as we bank towards the horizon.
    from kit import bpy, set_night
    from fx import sky
    blend = None
    def light(t):
        nonlocal blend
        if blend is None:
            w = bpy.context.scene.world.node_tree
            n,l = w.nodes,w.links
            out = next(q for q in n if q.type=='OUTPUT_WORLD' and q.is_active_output)
            ray = n.new('ShaderNodeTexCoord')
            split = n.new('ShaderNodeSeparateXYZ')
            l.new(ray.outputs['Generated'],split.inputs[0])
            ramp = n.new('ShaderNodeValToRGB')
            lo,hi = ramp.color_ramp.elements
            lo.position,lo.color = 0.,(1.,.66,.46,1.)
            hi.position,hi.color = .44,(.42,.52,.88,1.)
            l.new(split.outputs[2],ramp.inputs[0])
            bg=n.new('ShaderNodeBackground')
            l.new(ramp.outputs[0],bg.inputs[0])
            bg.inputs[1].default_value=.55*1.12
            mx=n.new('ShaderNodeMixShader')
            l.new(bg.outputs[0],mx.inputs[1])
            l.new(out.inputs[0].links[0].from_socket,mx.inputs[2])
            l.new(mx.outputs[0],out.inputs[0])
            blend=mx.inputs[0]
        u=plane.ease(.16,1.52,t)
        blend.default_value=u
        sun,boxes=sky.lamps()
        az=math.atan2(-5.,13.)*(1-u)+u*math.radians(-17)
        el=math.atan2(7.,math.hypot(13,5))*(1-u)+u*math.radians(6)
        sun.rotation_euler=(math.pi/2-el,0,az+math.pi/2)
        sun.data.energy=6.9-3.9*u
        sun.data.color=(1.,.77-.15*u,.52-.14*u)
        sun.visible_glossy=True
        if boxes: min(boxes,key=lambda o:o.location.x).data.energy=1885-845*u
        set_night(0.)
    S.live(light)


@shot(205,beats=10,light='dawn',name='P',sky='dawn',blur=.25)
def crossing(S):
    import take_open, bpy
    from fx import title, duck, sea, life
    # The same high map as the end of A2, including the little container
    # ship to the right of the title. Use A2's clock for the sailing too.
    changi = take_open.west()
    changi.city(S)
    changi.quiet_tiles()
    toy = duck.Toy(S)
    # Same high-water grid as A2. A frozen final simulation frame is the
    # substrate on which title.Water writes the reflected light each exposure.
    cache = take_open.TANK
    if not os.path.exists(os.path.join(cache,'layout.npz')):
        cache = str(sea.CACHES/'cityA')
    with np.load(os.path.join(cache,'layout.npz')) as meta:
        origin,right = meta['origin'],meta['right']
    waves = sea.Breakthrough(bpy.data.objects['ground'],bpy.data.objects['water'],toy,origin,right,cache=cache)
    S.live(lambda t: waves(waves.last))
    first = len(S.lives)
    sail = changi.ships(S,changi.ROADS)
    wakes = life._island(S,'6') if take_open.DRESS else None      # everything that moves on the island goes on from A2, not only the ships
    def fleet(t):
        sail(duck.city_time(t))
        if wakes: wakes(t)
    rafts = title.add(S,fleet)
    S.lives[first:] = [lambda t,fn=fn: fn(opening_time(t)) for fn in S.lives[first:]]
    take_open.fountain(S,lambda t: opening_time(t)*BEAT)
    def act(t):
        rafts(opening_time(t))
        put_camera(S,t)
    sunrise(S)
    return plane.add(S,act,-J.P_PLANE['lead'])


if __name__=='__main__':
    old = None
    rows = []
    from mathutils import Matrix
    for frame in range(-5,144):
        t = frame/BEAT
        p,a,l,r,d,f = camera(t)
        q = (a-p).to_track_quat('-Z','Y')
        q = (q.to_matrix() @ Matrix.Rotation(math.radians(r),3,'Z')).to_quaternion()
        if old:
            dp = (p-old[0]).length
            # atan2 stays accurate even during the slow turn in the cloud.
            delta = old[1].rotation_difference(q)
            angle = math.degrees(2*math.atan2(Vector(delta[1:]).length,abs(delta.w)))
            rows.append((dp,angle))
            print('%4d  %5.2f  %7.4f  %6.2f°  %5.1fmm  focus %5.2f  f %5.1f'%(frame,t,dp,min(angle,360-angle),l,d,f))
        old = p,q

    samples = np.array(rows)
    print('Peak speed and turn per frame',np.max(samples,axis=0))
    print('Largest frame-to-frame change',np.max(abs(np.diff(samples,axis=0)),axis=0))
    assert len(samples)==148 and np.isfinite(samples).all()

    # The visual anchors, half a beat apart. Read them against the strip:
    # cockpit -> fuselage -> dark seals -> lit shade -> far window -> lamp.
    from models.airliner_cabin import surface, A, Z, PITCH
    window = lambda i: surface(Y+i*PITCH,A,-1)
    far = surface(Y,A,1)
    lamp = (.700,Y+(.5-.386)*plane.Sky.pw,Z-.021+(.5-.415)*plane.Sky.ph)
    marks = [('cockpit',(0,-.605,.05)),('nose',(0,-.43,.11)),
             ('shoulder',(0,-.13,.147)),('row',window(4)),
             ('row',window(3)),('last dark seal',window(1)),
             ('lit shade',(-.134,Y,Z+.0074)),('open seal',window(0)),
             *[('far window',far)]*3,*[('wing lamp',lamp)]*3,*[('cloud',None)]*6]
    last = None
    for j,(label,mark) in enumerate(marks):
        t = j*.5
        if mark is None:
            xy = (.5,.5)
        else:
            p,a,l,r,*_ = camera(t)
            pos,rot = plane.flight(t)
            m = (a-p).to_track_quat('-Z','Y').to_matrix() @ Matrix.Rotation(math.radians(r),3,'Z')
            x,y,z = m.transposed() @ (pos+rot.to_matrix() @ (Vector(mark)*plane.SCALE)-p)
            xy = (.5-x*l/(z*20.25),.5+y*l/(z*36))
        shift = math.dist(xy,last) if last else 0.
        print('%4.1f  %-15s  %.3f  %.3f  step %.3f'%(t,label,*xy,shift))
        assert shift <= .25 and all(0 < v < 1 for v in xy)
        last = xy
