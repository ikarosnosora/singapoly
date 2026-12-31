"""Soft vinyl bath duck. -X is forward, sole z=0. Build on the pod with ./go models/duck_new.

The lower tool is shared with the original FLIP collider. All new relief is
in the upper tool. The head, including its ink and water, turns on one pivot.
"""
from math import cos, sin, pi, tau, exp
import numpy as np
from kit import bpy, Vector, link, mat, loft, lathe, alive, review, rgba

DRAFT = .325
PIVOT = (-.337, 0., 1.145)
REVIEW = dict(views=((-27, 12), (6, 4), (-82, 13), (129, 25), (-29, 58), (61, 7)),
              close=[(-37, 12, .47, (.26, .48, .74)), (18, 11, .51, (.635, .36, .352)),
                     (-65, 30, .35, (.19, .49, .713))],
              samples=48, night=False)


def ramp(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def field(o, name, values):
    attr = o.data.attributes.get(name) or o.data.attributes.new(name, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.asarray(values, 'f').ravel())


def coords(o):
    p = np.empty((len(o.data.vertices), 3), 'f')
    o.data.vertices.foreach_get('co', p.ravel())
    return p


class Finish:
    """Paint and reflected light on the small parts of the toy."""
    def __init__(self, m):
        self.m = m
        t = m.node_tree
        self.bs = t.nodes['Principled BSDF'].inputs
        self.wire = t.links.new
        self.node = t.nodes.new

    def op(self, kind, *args, out=0, **settings):
        n = self.node('ShaderNode'+kind)
        for name, value in settings.items():
            setattr(n, name, value)
        for i, v in enumerate(args):
            if hasattr(v, 'links'):
                self.wire(v, n.inputs[i])
            elif v is not None:
                n.inputs[i].default_value = v
        return n.outputs[out]

    def attr(self, name):
        return self.op('Attribute', attribute_name=name, out='Fac')

    def mad(self, x, k, b):
        return self.op('Math', x, k, b, operation='MULTIPLY_ADD')

    def smooth(self, x, a, b, lo=0., hi=1.):
        return self.op('MapRange', x, a, b, lo, hi, interpolation_type='SMOOTHSTEP')

    def dot(self, v, w):
        return self.op('VectorMath',v,w,operation='DOT_PRODUCT',out='Value')

    def scaled(self, v, k):
        return self.op('VectorMath',v,None,None,k,operation='SCALE')

    def lamp(self, name, point):
        # The scene binds its real emitters in fx.duck.interlude.
        # Without that rig, Cycles alone provides the light.
        energy = self.op('Value',name=name+'_power')
        energy.default_value = 0.
        delta = self.op('VectorMath',None,point,operation='SUBTRACT',name=name)
        return self.op('VectorMath',delta,operation='NORMALIZE'),energy,self.dot(delta,delta)

    def caustic(self, g):
        # The cut has refractive caustics switched off. Approximate only
        # their irradiance, *on the vinyl*, in the water footprint. The ray
        # through the cap still refracts at the true glass interface.
        q = self.op('Attribute',attribute_name='drop_foot',out='Vector')
        radius2 = self.dot(q,q)
        q_world = self.op('VectorTransform',q,vector_type='VECTOR',
                          convert_from='OBJECT',convert_to='WORLD')
        q_world = self.op('VectorMath',q_world,operation='NORMALIZE')
        q_world = self.scaled(q_world,self.op('Math',radius2,operation='SQRT'))
        N = g['Normal']
        energy = 0.
        for name,power in [('duck_key',1.03),('duck_rim',.62)]:
            L,on,_ = self.lamp(name,g['Position'])
            cosine = self.dot(N,L)
            lateral = self.op('VectorMath',L,self.scaled(N,cosine),operation='SUBTRACT')
            # The projected key shifts the caustic to the far, low edge.
            focus = self.op('VectorMath',q_world,self.scaled(lateral,.93),operation='ADD')
            spot = self.smooth(self.dot(focus,focus),.345,.022,0.,power)
            edge = self.smooth(radius2,.065,.54,.12,1.)
            spot = self.mad(spot,edge,0.)
            strength = self.mad(on,self.smooth(cosine,-.19,.42),0.)
            energy = self.mad(spot,strength,energy)
        boundary = self.smooth(radius2,1.21,.77)
        through = self.op('LightPath',out='Is Transmission Ray')
        return self.mad(through,self.mad(boundary,self.mad(energy,1.,.145),0.),0.)

    def water(self):
        # The sea rig disables glossy visibility on its area lights. Return
        # just those two lights at the specular angle of the cap. Ordinary
        # environment reflections and all transmission stay with Cycles.
        g = self.node('ShaderNodeNewGeometry').outputs
        N = g['Normal']
        R = self.op('VectorMath',self.scaled(g['Incoming'],-1.),N,operation='REFLECT')
        normal = self.op('Attribute',attribute_name='drop_seat',out='Vector')
        normal = self.op('VectorTransform',normal,vector_type='NORMAL',
                         convert_from='OBJECT',convert_to='WORLD')
        total = 0.
        for name,gain in [('duck_key',4.55),('duck_rim',3.6)]:
            L,on,dist2 = self.lamp(name,g['Position'])
            # Width subtended by each source at this fragment, with soft
            # edges for motion and a hotter centre in the diffuser.
            spread = self.op('Value',name=name+'_spread')
            spread.default_value = 1.
            d = self.mad(self.dot(R,L),-2.,2.)
            d = self.mad(d,self.mad(dist2,spread,0.),0.)
            hot = self.smooth(d,.85,.088,0.,gain)
            face = self.smooth(self.dot(normal,L),-.38,.3)
            weight = self.mad(on,self.mad(face,self.smooth(self.dot(N,L),.03,.33),0.),0.)
            total = self.mad(hot,weight,total)
        # A faint return from the bright sky in world space. The lower
        # hemisphere stays clear, even when the lens looks straight down.
        zenith = self.op('SeparateXYZ',R,out='Z')
        sky = self.smooth(zenith,.24,.98,0.,.105)
        total = self.mad(sky,self.smooth(self.dot(N,g['Incoming']),1.,.25,.50,1.6),total)
        self.bs['Emission Color'].default_value = (1.,.955,.854,1.)
        self.wire(self.mad(total,self.op('LightPath',out='Is Camera Ray'),0.),
                  self.bs['Emission Strength'])
        self.m.cycles.emission_sampling = 'NONE'

    def cards(self, kind, wet=0., lip=None):
        # The sea rig excludes every lamp from glossy rays to keep the
        # sunrise clean. Put the diffusers in the toy's reflection only.
        # Sample the *reflected ray* so the window travels round the eye.
        g = self.node('ShaderNodeNewGeometry').outputs
        v = self.op('VectorMath', g['Incoming'], (0.,0.,0.), None, -1., operation='SCALE')
        R = self.op('VectorMath', v, g['Normal'], operation='REFLECT')
        R = self.op('VectorTransform', R, vector_type='VECTOR',
                    convert_from='WORLD', convert_to='CAMERA')
        def card(axis, spread, height, hot):
            n = Vector(axis).normalized()
            u = Vector((n.z,0.,-n.x)).normalized()
            v = n.cross(u)
            def dot(a):
                return self.op('VectorMath', R, tuple(a), operation='DOT_PRODUCT',out='Value')
            def sq(x,k):
                t = self.mad(x,1/k,0.)
                return self.mad(t,t,0.)
            s = self.op('Math',sq(dot(u),spread),sq(dot(v),height),operation='ADD')
            face = self.smooth(dot(n),.10,.44)
            return self.mad(
                self.smooth(s, 1.02, .38 if hot else -.46), face, 0.)
        sharp = kind == 'eye'
        k = {'eye':2.45,'bill':.32,'body':.21}[kind]
        axis = (-.49,.70,-.57) if sharp else (-.71,.72,.005)
        main = card(axis, .32 if sharp else .57, .24 if sharp else .34,sharp)
        rim = card((.82,.53,.51), .19 if sharp else .41, .38 if sharp else .75,sharp)
        gain = self.mad(main,k,self.mad(rim,k*(.15 if sharp else .64),0.))
        if kind == 'body':
            gain = self.mad(gain, self.mad(wet,1.45,1.), 0.)
        if kind == 'eye':
            # A small second return from the side of the tank, visible on
            # the upward look when the key is grazing the top of the eye.
            gain = self.mad(card((.52,.28,-.81),.162,.122,True),.85,gain)
            high = self.smooth(self.op('SeparateXYZ',g['Incoming'],out='Z'),.28,.67,0.,1.82)
            gain = self.mad(card((-.32,-.49,-.82),.31,.18,True),high,gain)
        if sharp:
            y = self.op('SeparateXYZ', R, out='Y')
            gain = self.mad(1.,gain,self.smooth(y,-.42,.42,0.,.028))
        colour = (1.,.944,.843)
        if sharp:
            self.bs['Emission Color'].default_value = (*colour,1.)
            energy = gain
        else:
            # Broad warm return from the vinyl under the paint.
            fill = (.091,.043,.0008) if kind=='body' else (.089,.011,.0001)
            # Narrow rim of light transmitted through the thin vinyl.
            fresnel = self.op('LayerWeight',.48,out='Facing')
            rim = self.smooth(fresnel,.46,.96,0.,.14 if kind=='body' else .30)
            glow = self.op('VectorMath',(1.,.355,.041),None,None,rim,operation='SCALE')
            fill = self.op('VectorMath',glow,fill,operation='ADD')
            if lip is not None:
                # Glitter on the coat at the edge of the last wash.
                # The precise meniscus is projected from this hull by Shoal.
                spec = self.smooth(lip,.03,.249,0.,.022)
                gain = self.mad(spec, self.smooth(self.op('SeparateXYZ',R,out='X'),
                                                    .30,-.67,.13,1.), gain)
            if kind == 'body':
                # A glancing return from the film left by each slipping drop.
                trace = self.attr('runoff')
                gain = self.mad(trace, .031, gain)
            radiance = self.op('VectorMath',colour,None,None,gain,operation='SCALE')
            self.wire(self.op('VectorMath',radiance,fill,operation='ADD'),self.bs['Emission Color'])
            energy = 1.
        emitted = self.mad(energy,self.op('LightPath',out='Is Camera Ray'),0.)
        if kind == 'body':
            focus = self.scaled((1.,.60,.075),self.caustic(g))
            base = self.bs['Emission Color'].links[0].from_socket
            self.wire(self.op('VectorMath',self.scaled(base,emitted),focus,operation='ADD'),
                      self.bs['Emission Color'])
            self.bs['Emission Strength'].default_value = 1.
        else:
            self.wire(emitted,self.bs['Emission Strength'])
        self.m.cycles.emission_sampling = 'NONE'


def vinyl(label, color, bill=False, hull=False):
    m = mat(label, color, rough=.33 if bill else .395, spec=.40, coat=.19,
            coat_rough=.21, sss=.42 if bill else .32, bump=.059, bump_scale=166,
            ao=.30, ao_dist=.068)
    f = Finish(m)
    bs = f.bs
    bs['Subsurface Scale'].default_value = .083 if bill else .098
    bs['Subsurface Radius'].default_value = (1., .49, .14)
    grain = bs['Roughness'].links[0].from_socket
    wet = f.attr('runoff')
    lip = None
    if hull:
        z = f.op('SeparateXYZ',f.op('TexCoord',out='Object'),out='Z')
        old = f.op('TexNoise', f.op('TexCoord',out='Object'), None, 14.)
        wet = f.op('Math',wet,f.smooth(f.mad(old,.031,z),.436,.392),operation='MAXIMUM')
        # sea.Film adds the moving coat under this glistening edge.
        tide = f.attr('wet_hull')
        lip = f.mad(tide, -1., 1.)
        lip = f.mad(tide,lip,0.)
        wet = f.mad(lip,1.7,wet)
    f.wire(f.mad(wet,-.13,grain),bs['Roughness'])
    f.wire(f.mad(wet,.42,.21 if bill else .145),bs['Coat Weight'])
    f.wire(f.mad(wet,-.103,.203),bs['Coat Roughness'])
    bs['Coat IOR'].default_value = 1.38
    base = bs['Base Color'].links[0].from_socket
    shade = f.op('MixRGB',f.attr('fold'),base,rgba('#962108' if bill else '#F58C07'))
    f.wire(shade,bs['Base Color'])
    f.cards('bill' if bill else 'body',wet,lip)
    return m


def sections(profile, n=7):
    """The very same cardinal interpolant used for the collider."""
    p = np.asarray([profile[0], *profile, profile[-1]], float)
    for a,b,c,d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            t = i/n
            yield b + .5*t*(c-a + t*((2*a-5*b+4*c-d) + t*(3*(b-c)-a+d)))
    yield p[-2]


def soft_max(a,b,r):
    return np.maximum(a,b) + np.maximum(r-np.abs(a-b),0.)**2/(4*r)


def wing(x,z):
    """A convex shoulder into three overlapping, swept primaries. Heights
    and their blends are in the die, never separate shells at the root."""
    q = (x-.068)/.535
    h = z - (.566+.042*q+.112*np.maximum(q,0.)**2)
    def cushion(u,v):
        # Flatten the very last bit of the return into the surrounding skin.
        d = 1-u*u-v*v
        return np.sqrt(np.maximum(0.,d)+.036)*ramp(-.12,.135,d)
    root = .112*cushion(q,(h-.018)/(.236-.043*q))
    a = .132*cushion((x-.237)/.525, (h-.121+.042*q)/.103)
    b = .125*cushion((x-.192)/.480, (h+.024+.028*q)/.104)
    c = .108*cushion((x-.137)/.436, (h+.141+.019*q)/.095)
    fan = soft_max(a,soft_max(b,c,.018),.016)
    k = ramp(-.07,.335,x)
    raised = (1-k)*root+k*soft_max(fan,root*.52,.021)
    gap = np.where(a>c,np.abs(a-b),np.abs(b-c))
    colour = .44*np.exp(-(gap/.031)**2)*ramp(.042,.092,fan)*k
    colour += .32*np.exp(-((raised-.036)/.027)**2)*ramp(.008,.028,raised)
    return raised,colour


def hull():
    # x, half beam, keel and deck of the locked water mesh.
    stations = [(-1.021,.015,.445,.463), (-1.013,.085,.355,.538),
                (-.966,.221,.221,.665), (-.842,.382,.102,.806),
                (-.638,.518,.033,.912), (-.395,.607,.004,.972),
                (-.112,.653,.003,.965), (.165,.636,.003,.918),
                (.393,.575,.007,.870), (.598,.490,.028,.881),
                (.777,.381,.082,1.014), (.886,.301,.152,1.126),
                (.95,.244,.230,1.14), (1.008,.177,.348,1.064),
                (1.049,.091,.485,.910), (1.067,.02,.645,.715)]
    x,w,base,deck = np.array(list(sections(stations,20))).T[:,:,None]
    a = np.arange(384)[None,:]*tau/384
    u,v = np.sin(a),np.cos(a)
    z = base + (deck-base)*(.5+.5*v)**1.19
    q = (x-.135)/.57
    t = (z-.481-.078*q-.141*np.maximum(q,0)**3)/(.255-.049*q)
    r = np.hypot(q,t)
    old = .076*np.maximum(0.,1-r*r)**.62 - .007*np.exp(-((r-1.028)/.065)**2)
    y = w*u+old*u**3
    z += .0035*v*np.exp(-(y/.009)**2)
    upper = ramp(.409,.543,z)
    # Roll the breast forward and hollow the saddle just behind the neck.
    front = np.exp(-((x+.788)/.25)**2)
    tail = ramp(.56,.97,x)
    wing_y,fold = wing(x,z)
    chest = .023*front + .032*tail
    proud = wing_y * np.abs(u)**.65
    side = w*np.abs(u) + chest*np.abs(u) + proud
    side = -soft_max(-side,-.724,.050)
    y += upper*(np.sign(u)*side-y)
    saddle = .041*np.exp(-((x-.305)/.30)**2)
    z += upper*(.033*front-saddle+.024*tail + .009*np.exp(-((x+.5)/.20)**2))*np.maximum(v,0.)**1.4
    # Roll the top of the chest up to the swivel, including both sides.
    z += .033*np.exp(-((x+.366)/.365)**2-(y/.415)**2)*ramp(.65,.90,z)
    z += upper*proud*(.135+.30*np.maximum(v,0))
    z -= upper*.0021*v*np.exp(-(y/.009)**2)
    X = x + upper*(.025*tail*ramp(.875,1.15,z)-.017*front)
    X -= .019*ramp(.94,1.086,X)*ramp(.81,1.06,z)
    # Flush recess under the foot. The dark end sits inside the collar.
    rho = np.hypot(X+.025,y)
    z += .014*ramp(.055,.021,rho)*ramp(.08,.015,z)
    # Roll out tool chatter at the ends of the feathers without touching
    # the old waterline or flattening the thin parting bead on the back.
    die = np.stack((X,y,z),axis=2)
    mask = (ramp(.409,.49,z)*ramp(1.,.965,v)*ramp(-1.02,-.66,x)*ramp(.95,.8,x))[...,None]
    for _ in range(7):
        mean = sum(np.roll(die,d,k) for k in (0,1) for d in (-1,1))*.25
        die += .78*mask*(mean-die)
    o = loft(die,vinyl('Ducky | sunflower vinyl','#FFCE10',hull=True),
             sm=180,name='Duck | one-piece hull')
    o['duck_part'] = 'hull'
    field(o,'fold', fold*upper + .14*np.exp(-((z-.41)/.09)**2))
    o.shape_key_add(name='Rest')
    key = o.shape_key_add(name='Give')
    key.slider_min = -1.
    p = coords(o)
    k = np.maximum(0,(p[:,0]-.46)/.61)**2 * p[:,2]
    p[:,2] -= .133*k
    p[:,0] += .058*k
    key.data.foreach_set('co',p.ravel())
    return o


def squeaker():
    lip = mat('Ducky | valve', '#FCAA22',rough=.4,sss=.16,ao=.32)
    bore = mat('Ducky | vent recess', '#6B320E',rough=.64,ao=.48)
    lathe([(.019,.013),(.019,.007),(.022,.003),(.026,.0004),(.040,.0004),
           (.046,.0025),(.049,.008),(.049,.014)], lip,64,(-.025,0.,0.),'Duck | valve',sm=180)
    lathe([(0,.012),(.020,.012),(.020,.018),(0,.018)],bore,64,(-.025,0.,0.),'Duck | vent')


def cheek(a, b, extra=0.):
    """a from the bridge of the bill, b above the equator of the mould."""
    s,c = sin(b),cos(b)
    ca,sa = cos(a),sin(a)
    fullness = exp(-((s+.395)/.43)**2)
    dimple = exp(-((ca-.655)/.14)**2-((s-.16)/.162)**2)
    x = -.346 + .034*s - (.512-.008*s+.029*fullness)*ca*c
    y = (.502-.024*s+.048*fullness)*sa*c
    z = 1.373+.488*sin(b)
    # A small belly below the eye and a shallow seat under the pad print.
    r = extra - .006*dimple + .018*fullness*(sa*ca*2)**2 + .00135*exp(-(y/.009)**2)
    return Vector((x-r*ca*c,y+r*sa*c,z+r*s))


def eye(side, ink):
    # The rim sits down into the vinyl and the lenticular lacquer stands
    # just proud of it. Polar coordinates keep both edges perfectly round.
    n = 96
    rings = []
    shade = []
    for r, depth in [(0.001,.032), *[(sin(i*pi/60),.032*(cos(i*pi/60)**1.18))
                                       for i in range(1,28)],(.997,.0024),(1.012,.001),
                     (1.022,-.002),(1.006,-.007),(.78,-.010)]:
        rings.append([cheek(side*(.817+.128*r*cos(a)),.129+.134*r*sin(a),depth)
                      for a in (i*tau/n for i in range(n))])
        shade.extend([float(ramp(.892,.997,r))]*n)
    o = loft(rings,ink,sm=180,name='Duck | ink')
    field(o,'perimeter',shade)


def face():
    yellow = vinyl('Ducky | egg yolk','#FFD21B')
    rings = []
    n = 224
    angles = [i*tau/n for i in range(n)]
    # Lap joint. This socket stays below the deck even at maximum head turn.
    for z,centre,w,h in sections([(.756,-.354,.135,.157),(.86,-.365,.230,.231),
            (.918,-.370,.286,.278),(.952,-.375,.296,.291),
            (.979,-.378,.303,.299),(.998,-.380,.315,.312),
            (1.018,-.380,.340,.339),(1.040,-.375,.372,.375)],5):
        rings.append([(centre-w*cos(a),h*sin(a),z) for a in angles])
    for b in np.linspace(-.73, pi/2-.006, 137):
        rings.append([cheek(a,b) for a in angles])
    # Blend the two profile descriptions across the turn under the cheek.
    rings = np.asarray(rings)
    for _ in range(13):
        rings[12:57] = .25*(rings[11:56]+rings[13:58])+.50*rings[12:57]
    head = loft(rings,yellow,name='Duck | head',sm=180)
    p = coords(head)
    field(head,'fold',.21*ramp(1.10,.943,p[:,2]))
    ink = mat('Ducky | tampo black','#170E12',rough=.195,spec=.46,
              coat=.52,coat_rough=.09,ao=0.)
    f = Finish(ink)
    f.wire(f.op('MixRGB', f.attr('perimeter'), rgba('#180F13'), rgba('#683414')),
           f.bs['Base Color'])
    f.cards('eye')
    for side in (-1,1):
        eye(side, ink)
    return head


def bill():
    """Two moulded, painted lips. The smile is the space *between* them.
    Broadest at the cheek, the upper lip curls over a shorter lower one.
    The nostrils have a raised return, a scooped centre and warm depth."""
    for upper in (True,False):
        a = np.arange(224)[None,:]*tau/224
        t = np.linspace(.006, pi-.006, 87)[:,None]
        r = np.sin(t)
        c = np.cos(t)
        u,v = r*np.cos(a), r*np.sin(a)
        x = -.825 - (.323 if upper else .273)*u + .063*v*v
        y = (.342 if upper else .324)*v
        # The root of the beak is wide in plan. Carry the line of the mouth
        # back into the cheek so the corner never looks glued on.
        corner = ramp(-.93,-.71,x)
        smile = 1.173+.071*((x+.923)/.232)**2+.032*corner - .004*v*v
        edge = .060 if upper else .049
        depth = (.043 if upper else .034) - .011*corner
        dome = (.067-.026*u if upper else .032-.012*u)
        crown = np.maximum(0,c)
        thickness = depth+edge*c + dome*crown**1.47
        # Bring the two lobes together before they disappear into the
        # cheek. The rolled outer edge keeps a smile of orange in the fold.
        thickness -= .023*ramp(-.955,-.764,x)*ramp(.36,.99,abs(v))
        if upper:
            z = smile+thickness + .032*(1-v*v)*ramp(-1.02,-1.148,x)
            z -= .005*(1-ramp(.82,.995,r))*(1-ramp(-.6,.1,c))
            # Elliptical pits rolled into the top, with a very fine rim.
            d = np.hypot((x+.955+.28*(abs(y)-.123))/.034,(abs(y)-.123)/.019)
            hole = np.exp(-1.25*d*d)*ramp(.15,.51,c)
            z += .005*np.exp(-((d-1.19)/.42)**2)*ramp(.15,.51,c) - .025*hole
            shade = .94*hole + .94*ramp(.03,-.49,c)
        else:
            z = smile-thickness - .010*u*u
            z += .005*(1-ramp(.83,.995,r))*(1-ramp(-.6,.1,c))
            shade = .98*ramp(-.01,-.46,c)
        paint = vinyl('Ducky | tangerine' if upper else 'Ducky | lower bill',
                      '#FF7312' if upper else '#F75D0C',bill=True)
        obj = loft(np.stack((x,y,z),axis=2),paint,sm=180,
                   name='Duck | upper bill' if upper else 'Duck | lower bill')
        field(obj,'fold',np.broadcast_to(shade,x.shape))
        # A soft, rolled paint boundary instead of a razor-cut edge.
        f = Finish(paint)
        pigment = f.bs['Base Color'].links[0].from_socket
        f.wire(f.op('MixRGB', f.smooth(f.op('SeparateXYZ',f.op('TexCoord',out='Object'),
                       out='X'),-.785,-.690,0.,.42),pigment,rgba('#FFB420')),f.bs['Base Color'])


def drop_material():
    m = mat('Ducky | beads','#FFFFFF',ior=1.333, trans=1.,rough=.027,ao=0)
    Finish(m).water()
    return m


def vector_field(o, name, values):
    a = o.data.attributes.new(name,'FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',np.asarray(values,'f').ravel())


def drops(target, glass, beads):
    """Spherical caps whose contact patches follow the vinyl. The moving
    contact angle changes round a sliding drop. Two overlapping footprints
    share one smooth surface just before they draw together."""
    points = coords(target)
    wet = np.zeros(len(points))
    offsets = np.full_like(points,3.)
    nearest = np.full(len(points),9.)
    bpy.context.view_layer.update()
    for x,z,r,angle,trail,merge,side in beads:
        ok,p,n,_ = target.ray_cast((x,side*2.,z),(0.,-side,0.))
        if not ok:
            raise ValueError(('missed drop',target.name,x,z))
        along = n.cross(Vector((0,0,1.))).normalized()
        up = along.cross(n).normalized()
        slope = up.z
        U,V,W = ((points-np.array(p))@np.array(a) for a in (along,up,n))
        stretch = (.08 + .22*(trail>0))*slope
        lean = .16*sin(37*x+12*z)
        def footprint(u,v):
            v = v/(1.+stretch)
            return (u-lean*v+.095*v*v*(trail>0))/(1.-.16*slope*v),v
        u,v = footprint(U/r,V/r)
        # Closest footprint in the tangent plane, in contact radii.
        def mark(a,b):
            d = a*a+b*b+(W/r)**2
            keep = d < nearest
            offsets[keep] = (a[keep,None]*np.array(along)+b[keep,None]*np.array(up))
            nearest[keep] = d[keep]
        mark(u,v)
        if merge:
            mark((u-merge)/.51,(v-.78)/.51)
        width = r*(1.-.72*ramp(.05,.84,V/max(.001,trail)))
        d = np.hypot((U-lean*V+.006*np.sin(61*V)*ramp(.03,.07,V))/width,
                     (V-np.clip(V,0,trail))/r)
        wet = np.maximum(wet,ramp(1.16,.82,d)*ramp(.040,.014,abs(W)))
        # Sphere radius r/sin(angle). Extend an extra skirt into the
        # substrate so the edge cannot lift or flash at grazing incidence.
        theta = angle*pi/180
        cot = cos(theta)/sin(theta)
        def cap(q2):
            return (1-q2)/(np.sqrt(np.maximum(.03,1.+cot*cot-q2))+cot)
        def height(a,b):
            h = cap(a*a+b*b)
            if merge:
                child = .51*cap(((a-merge)**2+(b-.78)**2)/.51**2)
                h = soft_max(h,child,.14)
            return h
        seg = 52 if r>.019 else 32
        A = np.arange(seg)*tau/seg
        C,S = np.cos(A),np.sin(A)
        lo,hi = np.zeros(seg),np.full(seg,1.78)
        for _ in range(13):
            mid = .5*(lo+hi)
            inside = height(mid*C,mid*S)>0.
            lo,hi = np.where(inside,mid,lo),np.where(inside,hi,mid)
        rings = []
        for t in np.r_[np.linspace(.002,.96,22),.987,1.,1.026]:
            row = []
            a,b = t*lo*C,t*lo*S
            h = height(a,b)*(1.-.18*slope*b*(trail>0))
            w = a*(1.-.16*slope*b)+lean*b-.095*b*b*(trail>0)
            for i in range(seg):
                foot = p+along*(r*w[i])+up*(r*b[i]*(1.+stretch))
                ok,base,_,_ = target.ray_cast(foot+n*.064,-n)
                if not ok:
                    raise ValueError(('drop edge',target.name,x,z))
                row.append(base + n*(r*h[i]))
            rings.append(row)
        rings.append([p+(q-p)*.91-n*(r*.16) for q in rings[-1]])
        o = loft(rings,glass,name='Duck | bead',sm=180)
        o.visible_shadow = False
        vector_field(o,'drop_seat',np.tile(np.array(n),(len(o.data.vertices),1)))
    field(target,'runoff',wet)
    vector_field(target,'drop_foot',offsets)


def build():
    body = hull()
    squeaker()
    glass = drop_material()
    # x, z, wet radius, contact angle, run length, coalescing lobe, side
    drops(body,glass,[(-.707,.612,.042,54,.100,0,-1),
                      (-.667,.754,.010,63,0,0,-1),
                      (.054,.544,.033,63,0,-.75,-1),
                      (.356,.747,.021,58,0,0,-1),
                      (-.750,.665,.029,61,0,0,1),
                      (-.332,.514,.019,58,0,0,1),
                      (.21,.665,.034,55,.094,0,1)])
    old = set(alive())
    head = face()
    bill()
    drops(head,glass,[(-.317,1.35,.036,64,0,0,-1),
                      (-.086,1.524,.018,59,0,0,-1),
                      (-.117,1.571,.008,64,0,0,-1),
                      (-.518,1.728,.021,60,0,0,1),
                      (-.350,1.349,.032,54,.087,0,1),
                      (-.237,1.603,.015,66,0,0,1)])
    joint = link(bpy.data.objects.new('Duck | swivel',None))
    joint.location = PIVOT
    joint['duck_part'] = 'head'
    for o in set(alive()) - old - {joint}:
        o.parent = joint
        o.location -= Vector(PIVOT)
    return alive()


if __name__ == '__main__':
    from pathlib import Path
    review(Path(__file__).stem,build,**REVIEW)
