"""H, fourteen beats (the path, its clock and its shutter: flight.py). From inside the Merlion to the weir in Jewel.
The eye of the flower is a real optical opening into take I. The same
camera transform, spill, train and falling water continue across the join.
"""
import os, sys
if __name__ == '__main__':
    sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from film import *
from fx import jet
import numpy as np
import ride
import take_changi as changi_ride
from flight import LAST

UP = Vector((0, 0, 1))
AZ = 8.
AXIS = Vector(ride.direction(AZ, 0))
RIGHT = AXIS.cross(UP)
# On this stage the lion is large enough to look us in the eye at the
# top of the throw. The cast, including the enamel, is the approved one.
HERO = 1.78
FOOT = Vector((-.23, -2.94, L.GROUND+.01))
MOUTH = FOOT + HERO*(.362*AXIS + (2.-226*.00162)*UP)
EYE = Vector(ride.EYE)
BELOW = EYE - UP*(ride.THROAT*ride.M)
smoothstep = changi_ride.mj
# H counts beats t = 0..LAST, the rail u = t-LAST. `bay` is the time of the water,
# the drops and the wings: over the crest it runs at a quarter of ours.
throw = ride.RIDE.rail      # along the nozzle, sideways, above it
bay = ride.RIDE.clock

def eye(t):
    return ride.view(t-LAST, BELOW)

def wet_mouth(S):
    """Inside the glazed passage, looking into the dark. The lamp
    catches successive ridges from behind us as the mouth approaches."""
    from fx.panorama import Graph
    def point(s, x, z): return MOUTH + AXIS*s + RIGHT*x + UP*z
    def arc(s, r, h):
        return [point(s,r*math.cos(a),h*math.sin(a)) for a in np.arange(96)*math.tau/96]

    lion = next(o for o in S.objs if o.name == 'merlion')
    lion.location = FOOT
    lion.scale = (HERO,)*3
    lion.rotation_euler.z = math.radians(AZ+90)
    for obj in lion.instance_collection.objects[:]:
        if obj.name.startswith(('Merlion • nozzle','Merlion • mouth')):
            obj.hide_render = True

    glaze = mat('Wet porcelain','#13495C',rough=.18,coat=.94,coat_rough=.08,ao=0)
    tree = glaze.node_tree
    g = Graph(tree)
    tc = g.node('TexCoord', out='Object')
    coords = g.v('SUBTRACT',tc,tuple(MOUTH))
    dot = lambda v: g.node('VectorMath',coords,tuple(v),operation='DOT_PRODUCT',out='Value')
    flow = g.node('Value',name='Out to sea')
    xyz = g.node('CombineXYZ',g.m('MULTIPLY',dot(RIGHT),81.),g.m('MULTIPLY',dot(UP),81.),
                 g.m('MULTIPLY_ADD',dot(AXIS),16.,flow))
    n = g.node('TexNoise',xyz,1.,3.,.6)
    bump = g.node('Bump',.32,.003)
    tree.links.new(n,bump.node.inputs['Height'])
    bs = tree.nodes['Principled BSDF']
    tree.links.new(bump,bs.inputs['Normal'])
    tree.links.new(bump,bs.inputs['Coat Normal'])
    # A grazing reflection falls off with depth. The highlights on each
    # corrugation travel toward the dark centre as the camera backs out.
    station = g.node('Value', name='Backlight position')
    sunlight = g.node('Value', name='Scattered blue daylight')
    s = dot(AXIS)
    depth = g.m('SUBTRACT',station,s)
    reach = g.ramp(depth,.67,.047)
    ridges = g.m('SINE',g.m('MULTIPLY_ADD',s,48.,g.m('MULTIPLY',n,2.)))
    ridge = g.m('MULTIPLY',g.ramp(ridges,.49,1.),g.ramp(n,.31,.70))
    colour = g.mix(ridge,(.006,.081,.125,1.),(.24,.66,.92,1.))
    tree.links.new(colour,bs.inputs['Emission Color'])
    tree.links.new(g.m('MULTIPLY',reach,sunlight),bs.inputs['Emission Strength'])
    def section(s):
        q = smoothstep((s+1.15)/1.025)
        fluting = .009*math.cos(48*s)+.003*math.cos(96*s)
        return .158-.041*q+fluting, .145-.105*q+fluting*.61
    profile = [arc(s,*section(s)) for s in np.linspace(-1.83,-.135,318)]
    profile += [arc(-.103,.12,.040),arc(-.085,.128,.046)]
    wall = loft(profile,glaze,caps=False,sm=90,name='Glazed passage')
    black = mat('Recess','#010407',rough=.97,spec=0.,ao=0)
    def stop(s):
        return mesh('Dark throat',arc(s,*section(s)),[list(range(96))],black,0)
    back = stop(-1.81)
    end = stop(-.236)
    # Two soft lights just behind the lens. The glaze reflects the
    # strip, while the distant vanishing point remains unlit.
    lamps = []
    for d,col in [(-1,(.35,.73,1.)),(1,(1.,.76,.42))]:
        q=light('POINT',point(-.44,d*.071,0),k=.01,color=col)
        q.data.shadow_soft_size=.036
        lamps.append(q)
    # A skylight over one cheek and a cool return from the bay.
    # Neither sits on the line between the face and the camera.
    for d,h,k,size,c in [(1,1.50,11.,1.83,(1.,.89,.80)),(-1,-.52,4.8,1.68,(.43,.76,1.))]:
        lamp=light('AREA',point(-.10,d*1.45,h),point(-.19,0,.09),k=k,size=size,color=c)
        lamp.visible_camera=False

    a,b=np.meshgrid(np.linspace(-1.79,-.028,226),np.linspace(-.146,.146,48),indexing='ij')
    i=np.arange(a.size).reshape(a.shape)[:-1,:-1]
    faces=np.stack((i,i+1,i+49,i+48),-1).reshape(-1,4)
    base=np.array(MOUTH)+a[...,None]*np.array(AXIS)+b[...,None]*np.array(RIGHT)
    water=mat('Water on the tongue','#1C94B6',rough=.084,coat=.96,trans=.23,ior=1.333,ao=0)
    me=jet.mesh('On the tongue',base,faces,water)
    tongue=bpy.data.objects['On the tongue']
    def live(t):
        s=float(throw(t)[0])
        lion.hide_render = s<-.133 or t>5.36      # out of the picture, and too large to be seen from above
        end.hide_render = s<-.145
        for q in lamps:
            q.hide_render = s>.15
        wall.hide_render = back.hide_render = tongue.hide_render = t>5.13
        if t>5.13: return
        for d,q in zip((-1,1),lamps):
            q.location = point(s+.023,d*.066,.009)
            q.data.energy = (.057+.52*smoothstep(t/1.33))*(1.-smoothstep((t-1.24)/.18))
        station.default_value=s
        sunlight.default_value=(.22+.83*smoothstep(t/1.35))*(1.-smoothstep((t-1.21)/.22))
        flow.default_value=-11*t
        u=a-.43*t
        depth=np.clip(-a*.092+.012,.022,.091)
        z=-depth+np.minimum(depth*.23,.012)*(.68*np.sin(39*u+42*b)+.55*np.cos(88*u-93*b)+.35*np.sin(u*76+np.sin(b*59)))
        jet.write(me,base+z[...,None]*np.array(UP))
    S.live(live)

def throw_water(S):
    """The jet itself is the simulation in fx/jet. Its spray goes with us:
    drops hang in the air all along the path. They keep their own place
    and their own fall, so they stream past in the turn, float over the
    crest in the slow time of the bay and turn into streaks in the dive."""
    jet.pressure(S,MOUTH,AXIS,RIGHT,UP,throw)
    from fx import spray
    spray.along(S,eye,bay,2.2,LAST-1.9,(RIGHT,AXIS,UP))

def opening(S):
    """Translate primary rays at the museum aperture to the top of the
    spill. The lens crosses after all four corners are inside. A constant
    parent translation per exposure also preserves the entire shutter
    interval, including the frames immediately either side of the lip."""
    shift = changi_ride.pool() - BELOW
    m = bpy.data.materials.new('Into the Jewel')
    m.use_nodes = True
    tree = m.node_tree
    nodes, links = tree.nodes, tree.links
    gate = nodes.new('ShaderNodeBsdfRayPortal')
    geo = nodes.new('ShaderNodeNewGeometry')
    offset = nodes.new('ShaderNodeVectorMath')
    offset.operation = 'ADD'
    offset.inputs[1].default_value = shift
    links.new(geo.outputs['Position'],offset.inputs[0])
    links.new(offset.outputs[0],gate.inputs['Position'])
    forward = nodes.new('ShaderNodeVectorMath')
    forward.operation = 'SCALE'
    forward.inputs['Scale'].default_value = -1.
    links.new(geo.outputs['Incoming'],forward.inputs[0])
    links.new(forward.outputs[0],gate.inputs['Direction'])
    links.new(gate.outputs[0],nodes['Material Output'].inputs['Surface'])
    circle = [EYE+Vector((.111*math.cos(a),.111*math.sin(a),0)) for a in np.arange(128)*math.tau/128]
    aperture = mesh('Eye of the museum',circle,[list(range(128))],m,0)
    aperture.visible_shadow = aperture.visible_diffuse = False
    rig = link(bpy.data.objects.new('The other side of the eye',None))
    def jump(t):
        rig.location = shift if t>=LAST-1.36 else (0,0,0)
    S.live(jump)
    return rig

def lotus_light(museum):
    from fx import lotus
    lotus.finish(museum)
    # A broad raking source on the sun side, low enough for the long
    # fingers to throw shadows onto their neighbours. Cool sky under the rim.
    sun = light('AREA',EYE+Vector((.28,-2.28,1.09)),EYE,k=13.,size=1.17,
                size_y=.73,color=(1.,.90,.74))
    blue = light('AREA',EYE+Vector((-.58,.84,-.282)),EYE+UP*.25,
                 k=1.72,size=1.,color=(.22,.68,1.))
    for o in (sun,blue):
        o.visible_camera = o.visible_glossy = o.visible_transmission = False      # the blue one dips into the bay: its edge showed as a bright line through the water

@shot(211, beats=14, light='day', name='H', sky=[(0,'day'), (LAST-1.40,'day'), (LAST-.62,'dusk')], blur=.31)
def merlion_ride(S):
    S.city(skip=('sentosa','skywalk','skyhelix','port','cbd','laupasat','stadium','orchard',
                 'temple','chinatown','hawker','ion','hdb','tangs','botanic','mrt'))
    changi_ride.world(S)
    # Float the museum just clear of the bank for the overhead. Its own
    # stone skirt meets the water. The island and all public models stay put.
    museum = next(o for o in S.objs if o.name == 'artscience')
    museum.location.xy = EYE.xy
    # Point the longest fingers along the bay. Allow for the parallax
    # between their tips and the low quay on the straight-down approach.
    museum.rotation_euler.z = -math.pi/2
    museum.scale.x *= .92
    museum.scale.y *= .92
    x,y = EYE.xy
    lathe([(0,-.37),(.755,-.37),(.765,.186),(.754,.21),(0,.21)],clay('stone'),128,
          loc=(x,y,0),name='Lotus island')
    lotus_light(museum)
    S.clock = bay
    S.cfg['shutter'] = lambda t: ride.RIDE.shutter(t-LAST)
    from fx import lotus
    lotus.pool(S,EYE,bay,LAST-1.35)
    train = changi_ride.garden(S, lambda t:t-LAST)
    wet_mouth(S)
    throw_water(S)
    stage = opening(S)
    base = bpy.context.scene.view_settings.exposure
    birds = []
    def light_in(t):
        v = bpy.context.scene.view_settings
        # Match G's last two black frames. Daylight stays blue all the
        # way to the ceramic rim. Only inside does the hour change.
        v.exposure = base - 32. if t<.09 else base-3.65*(1-smoothstep((t-.065)/.29))
        if not birds:
            birds.extend(o for o in bpy.context.scene.objects if o.get('pigeon') and not o.parent)
        for o in birds: o.scale = (.00001,)*3
    S.live(light_in)
    def go(t):
        train(t)
        p, a, e, bank, lens = eye(t)
        target = Vector(p)+Vector(ride.direction(a,e))
        if t < 3.65:
            focus = max(.105, math.dist(p,MOUTH)+.10+.06*smoothstep((t-1.65)/.52)) if t>=1.30 else .118
        else:
            face = math.dist(p,MOUTH)+.16
            focus = face+(max(.09,p[2]-EYE.z+.06)-face)*smoothstep((t-3.65)/2.4)
        # Stopped down over the crest: the drops hang close to the lens.
        fstop = math.exp(changi_ride.way(t,math.log(700.),(1.18,1.45,math.log(420.)),
                            (1.45,2.25,math.log(42.)),(3.0,5.4,math.log(340.)),(LAST-2.55,LAST-1.02,math.log(1000.))))
        if t>LAST-1.:
            focus += (changi_ride.camI(t-LAST)[4]-focus)*smoothstep((t-LAST+1.)/.58)
        S.cam(p,tuple(target),lens,fstop=fstop,focus=focus)
        S.C.parent = stage
        ride.orient(S.C,a,e,bank)
    return go

if __name__ == '__main__':
    # Read geometry and the rail only. No scene build, no rendering.
    for i in range(-4,round(LAST*BEAT)+5,2):
        t = i/BEAT
        p,a,e,b,l = eye(t)
        v = math.dist(p,eye(t+1/BEAT)[0])*BEAT
        print(f'{i:3} {t:5.2f}  {p[0]:.3f} {p[1]:.3f} {p[2]:.3f}  speed {v:.3f}  yaw {a:.2f} tilt {e:.1f} bank {b:.1f} lens {l:.1f} bay {bay(t):.2f}')
