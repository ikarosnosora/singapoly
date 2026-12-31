"""The large-scale interior for the dive through the Jewel. Distances in metres."""
from math import sin, cos, pi, tau
import math
import random
import numpy as np
import bpy
if __name__ == '__main__':
    import film  # set up the shot and model import paths
from kit import mat, link, at, lathe, tube, box, cyl, loft, mesh, light, lin, rgba, retire
from models.transit_parts import pane, arc_block
from fx.panorama import Graph


def luminous(m,g,alpha,tint,power):
    # A thin, lit veil transmits the background along the same ray. Add
    # just the scattered radiance instead of sampling a glossy interface
    # on every filament (a white, noisy average by the twelfth surface).
    light = g.node('Emission',tint,g.m('MULTIPLY',alpha,power))
    straight = g.node('BsdfTransparent',g.m('SUBTRACT',1.,alpha))
    tree = m.node_tree
    tree.links.new(g.node('AddShader',light,straight),tree.nodes['Material Output'].inputs['Surface'])
    m.cycles.emission_sampling = 'NONE'


def wave(m,g,height,amount,distance):
    bump = g.node('Bump',amount,distance)
    m.node_tree.links.new(height,bump.node.inputs['Height'])
    bs = m.node_tree.nodes['Principled BSDF'].inputs
    for socket in ('Normal','Coat Normal'):
        m.node_tree.links.new(bump,bs[socket])


def dye(m,g,colour,power):
    bs = m.node_tree.nodes['Principled BSDF'].inputs
    m.node_tree.links.new(colour,bs['Emission Color'])
    if hasattr(power,'links'): m.node_tree.links.new(power,bs['Emission Strength'])
    else: bs['Emission Strength'].default_value = power
    m.cycles.emission_sampling = 'NONE'


def rain(drive):
    # Model the *flight time* of the water. A texture element traverses
    # longer and longer distances each second, like water leaving a weir.
    m = mat('Vortex • silk','#244875',ao=0)
    g = Graph(m.node_tree)
    a,s,k = (lambda u,v:g.m('ADD',u,v)),(lambda u,v:g.m('SUBTRACT',u,v)),(lambda u,v:g.m('MULTIPLY',u,v))
    x,y,z = g.node('SeparateXYZ',g.node('TexCoord',out='Object')).node.outputs
    h = g.ramp(z,0.,40.)
    phi = g.m('ARCTAN2',y,x)
    delay = g.m('SQRT',s(41.,z))
    clock = g.node('Value')
    drive.append((clock,-1.035))
    time = a(delay,clock)
    # Independent smooth lanes meet without a texture seam at pi.
    def noise(freq,rate,phase):
        return g.node('TexNoise',g.node('CombineXYZ',k(freq,g.m('COSINE',phase)),
                      k(freq,g.m('SINE',phase)),k(time,rate)),1.,2.,.55)
    curl = noise(10.,1.95,phi)
    angle = a(phi,k(k(s(curl,.5),s(1.,h)),.063))
    tuft = noise(35.,3.1,angle)
    lace = noise(270.,6.8,angle)
    hair = noise(510.,15.,angle)
    lanes = a(k(lace,.59),a(k(hair,.19),k(tuft,.22)))
    rim = g.ramp(z,31.,40.)
    # Through two sides of the fall and the loose filaments, about
    # half the light of the train still reaches the lens. Rivulets
    # split around larger air pockets as the sheet stretches.
    loose = g.ramp(curl,.34,.58)
    clear = g.ramp(lanes,.37,.659)
    thickness = k(g.ramp(tuft,.32,.62),clear)
    bunch = k(thickness,a(.33,k(loose,.98)))
    facing = g.node('LayerWeight',out='Facing')
    edge = g.ramp(facing,.23,.88)
    optical = a(.015,a(k(bunch,.86),k(.23,rim)))
    alpha = k(g.m('MINIMUM',.87,optical),s(1.,k(.83,edge)))
    level = a(k(z,.024),k(x,.012))
    col = g.node('ValToRGB',level)
    ramp = col.node.color_ramp
    ramp.interpolation = 'B_SPLINE'
    ramp.elements.remove(ramp.elements[1])
    for i,(u,c) in enumerate(((0.,'#48F3FF'),(.19,'#55C4FF'),(.36,'#687EFF'),
               (.58,'#A373FF'),(.79,'#CD89FF'),(.92,'#FFB297'),(1.,'#FFD997'))):
        e = ramp.elements.new(u) if i else ramp.elements[0]
        e.color = rgba(c)
    # White highlights at the illuminated rims, over a translucent veil.
    sparkle = k(g.ramp(lanes,.54,.712),a(.48,k(edge,1.48)))
    bright = g.mix(k(sparkle,.44),col,(1.03,1.1,1.26,1.))
    power = a(.325,a(k(clear,.43),a(k(sparkle,2.68),k(rim,1.58))))
    luminous(m,g,alpha,bright,power)
    return m


def curtain(drive):
    water = rain(drive)
    theta = np.arange(512)*tau/512
    def ring(z):
        u = (40.-z)/40.
        a = theta+.019*u*sin(5*u)
        r = 4.66 - .53*(1.-np.exp(-11*u))
        r += (1.-np.exp(-13*u))*(.127*np.sin(8*a)+.076*np.cos(21*a)+.072*np.sin(39*a))
        r += u*u*(.127*np.sin(9*a+3*u)+.082*np.sin(28*a-9*u))
        return np.stack((r*np.cos(theta),r*np.sin(theta),np.full_like(r,z)),axis=1)
    o = loft([ring(z) for z in np.linspace(.18,40.,65)],water,
             caps=False,sm=175,name='Rain veil')
    o.visible_shadow = o.visible_diffuse = False


def basin(drive):
    m = mat('Blue spring','#124751',metal=.13,coat=.75,rough=.107,coat_rough=.068,ao=0)
    g = Graph(m.node_tree)
    p = g.node('TexCoord',out='Object')
    d = g.node('VectorMath',p,operation='LENGTH',out='Value')
    flow = g.node('Value')
    drive.append((flow,-5.1))
    x = g.m('MULTIPLY_ADD',d,9.,flow)
    grain = g.node('TexNoise',g.v('ADD',p,g.node('CombineXYZ',0.,0.,g.m('MULTIPLY',flow,.14))),2.86,3.,.66)
    advected = g.v('ADD',p,g.node('CombineXYZ',0.,0.,g.m('MULTIPLY',flow,.083)))
    patch = g.node('TexNoise',advected,.59,3.,.62)
    surge = g.m('SINE',g.m('MULTIPLY_ADD',patch,13.,x))
    band = g.m('MULTIPLY_ADD',surge,.076,grain)
    wave(m,g,band,.44,.0023)
    # Submerged bubbles upwell unevenly all across the shallow core.
    impact = g.m('MULTIPLY_ADD',patch,3.77,g.m('ADD',d,grain))
    plume = g.ramp(impact,8.35,5.93)
    froth = g.ramp(g.m('MULTIPLY_ADD',grain,.58,patch),.435,1.09)
    wash = g.mix(froth,(.008,.104,.15,1.),(.40,.94,1.12,1.))
    col = g.mix(plume,(.005,.023,.052,1.),wash)
    dye(m,g,col,1.17)
    lathe([(0,.19),(7.36,.19),(7.36,.45),(6.,.405),(4.,.51),(3.,.43),(0,.33)],m,256,name='Aerated plunge')
    # Radial joints / staggered limestone squares outside the clear rail.
    stone = mat('Wet honed gabbro','#334044',rough=.24,coat=.79,coat_rough=.124,
                var=.23,bump=.006,bump_scale=5.5,ao=.54,ao_dist=.009)
    for r0,r1,z in [(7.41,11.145,.49),(11.61,15.63,.028)]:
        for row in range(4):
            lo = r0+row*(r1-r0)/4
            hi = lo+(r1-r0)/4-.026
            v,f = [],[]
            count = round(lo*4)
            for j in range(count):
                q = len(v)
                for i in range(4):
                    a = (j+.5*(row%2))*tau/count+(tau/count-.036/lo)*i/3
                    v.extend(((lo*cos(a),lo*sin(a),z),(hi*cos(a),hi*sin(a),z)))
                    if i: f.append((q+2*i-2,q+2*i-1,q+2*i+1,q+2*i))
            mesh('Cut pavers',v,f,stone,0)
    for r,z in [(7.33,.49),(7.45,.495),(11.18,.547)]:
        tube([(r*cos(a),r*sin(a),z) for a in np.arange(192)*tau/192],.032,
            mat('Wet nickel','#A5BEC3',rough=.18,metal=.76,coat=.66,ao=0),
            cyclic=True,smooth_path=False,name='Glazed coping')


def train(bridge,shuttle):
    # New pressure shell, raised gaskets, side doors, sprung bogies and
    # a warm saloon just behind the dark wraparound visor.
    pearl = mat('Train • eggshell','#DBE3EB',rough=.235,metal=.36,coat=.64,ao=0)
    dark = mat('Train • gasket','#172839',rough=.33,metal=.4,ao=0)
    steel = mat('Train • steel','#9AACBB',rough=.26,metal=.74,coat=.24,ao=0)
    belt = mat('Train • enamel stripe','#32838E',rough=.19,metal=.18,coat=.54,ao=0)
    rubber = mat('Train • rubber','#11151C',rough=.52,ao=0)
    glass = mat('Train • windshield','#142837',rough=.06,coat=.95,metal=.48,ao=0)
    lens = pane('Train • curved window',(.86,.934,.984),base=.19,rough=.089,body=.052,body_color='#447483')
    lamps = mat('Train • reading lights','#FEF2B8',glow='#FFDA90',glow_k=4.2,ao=0)
    tail = mat('Train • red signal','#F54C24',glow='#FF4215',glow_k=3.6,ao=0)
    inside = [mat('Train • amber '+str(i),'#887668',rough=.42,glow='#FFCB81',glow_k=l,ao=0)
              for i,l in enumerate((.39,.68,.86))]
    def part(parent,dim,xyz,m,bevel=.018):
        o = box(dim,xyz,m,bevel,seg=4,name=m.name)
        o.parent = parent
        return o
    # All three vehicles are linked copies, with one lighting variant at the cab.
    car = []
    def detail(dim,xyz,m,r=.018):
        car.append(part(shuttle,dim,xyz,m,r))
    detail((8.76,2.33,2.60),(0,0,.25),pearl,.45)
    detail((8.84,2.395,1.47),(0,0,1.04),glass,.34)
    detail((7.95,2.08,.31),(0,0,.045),dark,.12)
    detail((6.87,1.78,.179),(0,0,2.83),steel,.088)
    detail((9.01,1.66,1.84),(0,0,.57),rubber,.16)
    for x in (-2.86,2.86):
        detail((1.75,2.33,.32),(x,0,.012),rubber,.06)
        for i in range(5):
            detail((.13,1.44,.067),(x+.205*(i-2),0,2.98),dark,.019)
    for s in (-1,1):
        detail((7.98,.064,.091),(0,1.154*s,.84),belt)
        detail((7.88,.049,.042),(0,1.15*s,2.473),steel)
        detail((7.93,.03,.13),(0,1.126*s,.41),steel)
        for i in range(8):
            x = (i-3.5)*.949
            door = i in (1,2,5,6)
            if door:
                detail((.938,.13,2.08),(x,1.172*s,.39),dark,.048)
                detail((.885,.124,2.014),(x,1.184*s,.42),pearl,.046)
            y = 1.246 if door else 1.196
            w = .655 if door else .855
            z = 1.14 if door else 1.24
            detail((w+.067,.046,2.373-z),(x,y*s,z-.041),rubber,.022)
            detail((w,.058,2.30-z),(x,y*s,z),inside[(5*i)%3],.028)
            detail((w,.044,.093),(x,(y+.029)*s,2.14),lamps,.018)
            detail((w,.049,.19),(x,(y+.026)*s,z),dark)
            detail((.033,.049,.89),(x+.189,(y+.023)*s,z+.151),steel)
            detail((w-.009,.042,2.292-z),(x,(y+.088)*s,z+.008),lens,.018)
            if door:
                detail((.104,.042,.268),(x+.235,(y+.017)*s,.78),steel)
                detail((.754,.041,.049),(x,(y+.012)*s,.56),belt)
        for y in (-.79,.79):
            detail((.153,.454,.258),(s*4.34,y,.695),dark,.075)
            detail((.132,.33,.122),(s*4.386,y,.761),lamps if s<0 else tail,.045)
    # Group the small parts before instancing. Stay in car space.
    from models.transit_parts import merge
    parts = merge([(o,o.matrix_basis.copy()) for o in car],'Cabin')
    for o in car: retire(o)
    parts.parent = shuttle
    for side in (-1,1):
        o = link(parts.copy())
        o.location.x = side*9.05
    # Continuous steel nosing, inset stringers, recessed lighting, service rail.
    body = mat('Viaduct • pearl','#B8BFC4',rough=.31,metal=.22,coat=.29,ao=.67,ao_dist=.009)
    under = mat('Viaduct • soffit','#41535B',rough=.36,metal=.42,ao=0)
    part(bridge,(86,3.24,.82),(0,0,-.89),body,.157)
    part(bridge,(86,2.91,.57),(0,0,-1.35),under,.14)
    part(bridge,(86,2.39,.32),(0,0,-1.495),steel,.125)
    for y in (-1,1):
        for w,h,off,z,m in ((.19,.22,1.615,-.24,steel),(.085,.16,1.624,-.76,under),
                          (.042,.047,1.667,-.69,lamps),(.12,.115,1.67,.365,steel)):
            part(bridge,(86,w,h),(0,y*off,z),m,min(w,h)*.36)
        for i in range(-19,20):
            x = i*2.17
            part(bridge,(.066,.072,.54),(x,y*1.67,-.104),steel)
            part(bridge,(.031,.032,.53),(x,y*1.618,-.722),under,.006)
    for x in (-31,-13,13,31):
        for z,r,h,m in ((-13.,.81,.67,under),(-2.57,.879,.39,steel),(-2.21,1.04,.333,body)):
            o = cyl(r,h,(x,0,z),m,r=.084,seg=24,top=r+.115,name='Flared bearing')
            o.parent = bridge
        for i in range(14):
            a = i*tau/14
            o = tube([((.596+.146*f)*cos(a)+x,(.596+.146*f)*sin(a),-12.34+f*9.88)
                      for f in (0,1)],.026,steel,smooth_path=False,name='Pier flute')
            o.parent = bridge



def solids(name,m,boxes):
    # Pack all the mullions and slats sharing a finish into a single draw.
    v,f = [],[]
    for x,y,z,w,d,h,rot in boxes:
        u,c,s = len(v),cos(rot),sin(rot)
        for height in (z,z+h):
            v.extend((x+c*a-s*b,y+s*a+c*b,height) for a,b in
                     ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)))
        f.extend(tuple(i+u for i in q) for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),
                                              (1,2,6,5),(2,3,7,6),(3,0,4,7)))
    return mesh(name,v,f,m,0)


def terraces():
    granite = mat('Sandstone courses','#9A8574',rough=.34,coat=.31,coat_rough=.19,
                  bump=.006,bump_scale=3.4,ao=.95,ao_dist=.015)
    stone = mat('Pale ribs','#D4BE9E',rough=.39,coat=.24,coat_rough=.21,
                var=.26,bump=.006,bump_scale=4.,ao=.62,ao_dist=.008)
    earth = mat('Dark potting soil','#352421',rough=.81,bump=.018,bump_scale=5.,ao=0)
    oak = mat('Oiled oak','#87553C',rough=.29,coat=.27,ao=.71,ao_dist=.009)
    rail = mat('Anodised bronze','#C3A484',rough=.24,metal=.74,coat=.44,ao=0)
    band = mat('Stair light','#FFDBB1',glow='#FFD696',glow_k=2.48,ao=0)
    led = mat('Lantern bright','#FFF6D6',glow='#FFCB77',glow_k=6.7,ao=0)
    dark = mat('Bollard bronze','#4C3B36',rough=.29,metal=.67,ao=0)
    glazing = pane('Terrace glass',(.87,.97,.985),base=.084,rough=.056)
    front = pane('Boutique glass',(.94,.97,.99),base=.19,rough=.081)
    rng = random.Random(154)
    lamps,posts,caps,ribs,slabs,panels,partitions = [],[],[],[],[],[],[]
    def block(r,a,z,d,w,h): return (r*cos(a),r*sin(a),z,d,w,h,a)
    for j in range(6):
        # Mezzanines step back 5.1 m. Each path fits between two beds.
        r,z = 15.5+5.1*j,3.66+4.03*j
        lo,hi = -1.03+.021*j,pi+1.03-.021*j
        def arc(r0,r1,b,h,m,rounding):
            arc_block(r0,r1,lo,hi,h,m,z+b,r=rounding,n=164,name='Garden course')
        def curve(radius,height):
            return [(radius*cos(a),radius*sin(a),z+height) for a in np.linspace(lo,hi,206)]
        # Fluted face, reveal, soil on the inner lip and wet stone nosing.
        arc(r-.089,r+.1,-3.66 if not j else -4.0,3.99,granite,.026)
        arc(r-.78,r+.42,-1.19,.47,stone,.07)
        arc(r-.54,r+.17,-.71,.52,oak,.049)
        arc(r-.64,r+.31,-.225,.334,stone,.058)
        arc(r-.32,r+2.97,.0,.07,earth,.012)
        arc(r+.04,r+3.4,.07,.09,earth,.019)
        arc(r-.76,r-.54,-.82,.039,band,.012)
        arc(r-.53,r-.39,-1.32,.099,oak,.03)
        loft([curve(r-.532,b) for b in (.16,1.05)],glazing,caps=False,closed=False,name='Tempered screens')
        tube(curve(r-.525,1.082),.048,rail,smooth_path=False,name='Brass guard')
        tube(curve(r-.533,.169),.033,rail,smooth_path=False,name='Foot strip')
        for a in np.linspace(lo,hi,round((hi-lo)*r/.245)):
            ribs.append(block(r-.144,a,-3.50+z if j==0 else z-3.9,.152,.131,2.18 if not j else 2.58))
        for a in np.linspace(lo,hi,round((hi-lo)*r/1.62)):
            posts.append(block(r-.544,a,z+.039,.09,.067,1.08))
            panels.append(block(r-.79,a,z-1.17,.035,.026,.387))
        n = round((hi-lo)*(r+4.25)/1.23)
        for i in range(n):
            a = lo+(hi-lo)*(i+.5)/n
            slabs.append(block(r+4.19,a,z+.008,1.57,1.171,.089))
            if i%5: continue
            rr = r+3.41
            posts.append(block(rr,a,z+.045,.155,.155,.72))
            lamps.append(block(rr,a,z+.737,.177,.177,.244))
            caps.append(block(rr,a,z+.976,.254,.254,.051))
            # A second, sparser row peeks out from under the canopy.
            if i%10==0:
                aa = a+rng.uniform(-.043,.043)
                posts.append(block(r-.43,aa,z+.073,.089,.089,1.13))
                lamps.append(block(r-.43,aa,z+1.2,.234,.234,.259))
                caps.append(block(r-.43,aa,z+1.45,.313,.313,.065))
        loft([curve(47.4,b) for b in (.39*j-1.3,.39*j+2.33)],front,caps=False,
             closed=False,name='Shop glass')
        for a in np.linspace(.0,pi,129):
            partitions.append(block(47.27,a,j*5.4+.43,.25,.087,4.43))
    solids('Chiselled ribs',stone,ribs)
    solids('Mullions',rail,posts)
    solids('Glazed bulbs',led,lamps)
    solids('Eaves',dark,caps+panels)
    solids('Arcade',oak,partitions)
    solids('Footpaths',stone,slabs)


def dome(old):
    # Each pane is cut from the same shell. The real planarity tolerances
    # affect the normal, leaving the openings and the camera clearance intact.
    o = link(old.copy())
    o.data = old.data.copy()
    o.name = 'Glazier'
    rng = np.random.default_rng(62)
    for i in range(len(o.data.materials)):
        o.data.materials[i] = pane('Sputtered pane '+str(i),(.915+.018*i,.949,.99),
                                  base=.083+.034*i,rough=.023+.017*i,body=.014*i,
                                  body_color='#A4A3C6')
    normals = []
    for f in o.data.polygons:
        v = np.array(f.normal)+rng.normal(0,.015,3)
        f.use_smooth = True
        normals.extend([v/np.linalg.norm(v)]*len(f.vertices))
    o.data.normals_split_custom_set(normals)
    # Node bosses projecting down from the triangular truss. The exit
    # pane is left clear along the original route.
    hubs = []
    for v in o.data.vertices:
        x,y,z = v.co
        r = math.hypot(x,y)
        if y < -43 and abs(x)<6: continue
        h = .029+.0012*r
        hubs.append((x,y,z-1.26*h,1.44*h,1.44*h,1.71*h,math.atan2(y,x)))
    solids('Steel hubs',mat('Cast knuckles','#E2E9E2',rough=.32,metal=.14,ao=0),hubs)


def lamps():
    def area(a,b,k,w,h,c):
        o = light('AREA',a,b,k=k*(.56/65)**2,size=w,size_y=h,color=lin(c))
        o.name = 'Atrium bounce'
        o.visible_camera = o.visible_glossy = False
    # A large blue return from the river, a warm patch on the path
    # behind it and smaller pools of lamplight punching up through palms.
    area((-.8,-4.9,10),(0,-22,12),2180,7,17,'#62B3FF')
    area((2,5,14),(0,21,13),2560,7,19,'#818FFF')
    area((0,0,4.76),(0,0,0),448,4.05,4.05,'#59ECFF')
    for side in (-1,1):
        area((side*5.8,1,7),(side*17,7,6),1280,6,9,'#76CFFF')
        area((side*22,30,23),(side*10,17,19),3400,8,11,'#FFD5A2')
    for r,z,a in ((13.2,1,.49),(14,1.7,2.6),(18.,4.,1.73),(23.,8.,1.14),
                  (28.,13.,2.11),(17,5.,3.29),(22.,8.,.54),(25.,8.,2.64)):
        area((r*cos(a),r*sin(a),z),((r+4)*cos(a),(r+4)*sin(a),z+5),
             308,1.25,1.7,'#FFB661')



def threads(drive):
    """Finer filaments detach from the outer folds. The curve parameter
    amounts to time since release. Falls accelerate, thinning as sqrt(1/v).
    The moving highlights use the same arrival time as the main sheets."""
    count,steps = 1182,43
    rng = np.random.default_rng(472)
    phase,width,spread,wind,twist = rng.random((5,count,1,1))
    a = np.arange(count)[:,None,None]*tau/count
    u = np.linspace(0.,1.,steps)[None,:,None]
    fall = u*(5.36*u+2.)/7.36
    r = 4.66-.53*(1.-np.exp(-11*fall))
    offset = (spread**2-.18)*(.137+1.17*fall**1.26)
    r = r + (1-np.exp(-13*fall))*(offset+.13*np.sin(8*a)+.104*np.cos(21*a))
    r += .063*fall*np.sin(18*u+phase*tau)
    angle = a + u*(twist-.5)*.079 + (.008*u)*np.sin(tau*phase+9*u)
    angle = angle + (wind-.5)*.006
    w = (.0025+width**3*.018)*np.sqrt(1./(1.+5.36*u))
    # A folded ribbon catches the spotlight on alternating shoulders.
    az = angle + w*np.array([-1.,0.,1.])/r
    radius = r+w*np.array([0.,.6,0.])
    points = np.stack((radius*np.cos(az),radius*np.sin(az),np.broadcast_to(40.-39.69*fall,az.shape)),axis=-1)
    i = np.arange(az.size).reshape(az.shape)[:,:-1,:-1,None]
    faces = (i+np.array([0,3,4,1])).reshape(-1,4)
    m = mat('Bright filaments','#82A8DE',rough=.126,coat=.17,ao=0)
    g = Graph(m.node_tree)
    p = g.node('TexCoord',out='Object')
    z = g.node('SeparateXYZ',p,out='Z')
    flow = g.node('Value')
    drive.append((flow,-1.035))
    t = g.m('ADD',flow,g.m('SQRT',g.m('SUBTRACT',41.,z)))
    seed = g.node('NewGeometry',out='Random Per Island')
    spark = g.node('TexNoise',g.node('CombineXYZ',t,g.m('MULTIPLY',seed,256.),0.),6.5,2.,.52)
    fade = g.ramp(spark,.16,.63)
    power = g.m('MULTIPLY_ADD',g.ramp(spark,.438,.69),3.36,.17)
    tint = g.mix(g.ramp(z,3.,22.),(.23,.77,1.,1.),(.62,.38,1.,1.))
    tint = g.mix(g.ramp(z,23.,40.),tint,(1.,.75,.51,1.))
    luminous(m,g,g.m('MULTIPLY',fade,.36),tint,power)
    me = bpy.data.meshes.new('Free filaments')
    me.from_pydata(points.reshape(-1,3).tolist(),[],faces.tolist())
    me.materials.append(m)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    me.update()
    o = link(bpy.data.objects.new(me.name,me))
    o.visible_shadow = o.visible_diffuse = o.visible_transmission = False


def haze(drive):
    """Single scattering in a soft ellipsoid. The length through a unit
    sphere is twice the dot of the surface normal with the incoming ray.
    Cubing the half chord integrates a parabolic falloff to the rim. This
    keeps shafts soft with no step shimmer in a 26-sample exposure."""
    from mathutils import Vector
    def cloud(name,a,b,radius,tint,strength,wind):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.cycles.emission_sampling = 'NONE'
        g = Graph(m.node_tree)
        p = g.node('TexCoord',out='Object')
        ray = g.node('NewGeometry',out='Incoming')
        incoming = g.node('VectorTransform',ray,vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT')
        chord = g.node('VectorMath',g.v('NORMALIZE',p),g.v('NORMALIZE',incoming),
                       operation='DOT_PRODUCT',out='Value')
        # Only the near side contributes. RGB is the scattered light.
        thick = g.m('POWER',g.m('MAXIMUM',chord,0.),3.)
        if wind:
            flow = g.node('Value')
            drive.append((flow,wind))
            sample = g.node('TexNoise',g.v('ADD',p,g.node('CombineXYZ',flow,0.,0.)),4.4,2.,.55)
            thick = g.m('MULTIPLY',thick,g.m('MULTIPLY_ADD',sample,1.65,.19))
        density = g.m('MULTIPLY',thick,strength)
        scatter = g.node('Emission',rgba(tint),density)
        view = g.node('BsdfTransparent',g.m('MULTIPLY_ADD',density,-.51,1.))
        m.node_tree.links.new(g.node('AddShader',scatter,view),
                              m.node_tree.nodes['Material Output'].inputs['Surface'])
        t = np.arange(72)*tau/72
        rings = [np.stack((cos(f)*np.cos(t),cos(f)*np.sin(t),np.full_like(t,sin(f))),axis=1)
                 for f in np.linspace(-1.5707,1.5707,37)]
        o = loft(rings,m,caps=False,name=name)
        axis = Vector(b)-Vector(a)
        o.location = .5*(Vector(a)+Vector(b))
        o.scale = (*radius,axis.length*.5)
        o.rotation_euler = axis.to_track_quat('Z','Y').to_euler()
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    cloud('Fine rain',(0.,0.,-.14),(.48,.12,5.71),(9.6,9.9),'#9DEBFF',.31,-.085)
    cloud('Lifted spray',(-.24,-1.,-1.),(-.19,0.,13.8),(7.05,6.3),'#86CEFF',.065,-.107)
    for i,(x,y,r,k) in enumerate(((-24.,10.,4.65,.094),(-20.,11.,2.34,.073),(1.,21.,4.4,.065))):
        cloud('Skylight '+str(i),(x,y,47.),(x+16.7,y+4.,9.),(r,r),'#FFE1B6',k,0.)


def spray():
    """Fine, velocity-aligned water detaches from the fall. On impact
    short ballistic arcs spread around the foot, each with a different
    height, eccentricity and lifetime. Use a fixed topology between draws."""
    rng = np.random.default_rng(975)
    n = 12600
    first = 6600
    phase,spread,turn,drop,speed,weight = rng.random((6,n))
    a = tau*turn
    ca,sa = np.cos(a),np.sin(a)
    root = 4.11+.28*np.cos(8*a)+.16*np.sin(21*a)+.27*(speed-.5)
    flight = np.sqrt(.04+weight**3*.91)
    v = np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,-1],[0,0,1]],'f')
    cell = np.array([(i,(i+1)%4,5) for i in range(4)]+[((i+1)%4,i,4) for i in range(4)])
    faces = (cell+np.arange(n)[:,None,None]*6).reshape(-1,3)
    m = mat('Wind-blown drops','#9CE0FF',ao=0)
    g = Graph(m.node_tree)
    z = g.node('SeparateXYZ',g.node('TexCoord',out='Object'),out='Z')
    c = g.mix(g.ramp(z,1.,21.),(.35,.85,1.,1.),(.66,.52,1.,1.))
    luminous(m,g,.52,c,2.57)
    me = bpy.data.meshes.new('Atomised spray')
    me.from_pydata(np.zeros((n*6,3),'f').tolist(),[],faces.tolist())
    me.materials.append(m)
    me.update()
    o = link(bpy.data.objects.new(me.name,me))
    o.visible_shadow = o.visible_glossy = o.visible_diffuse = False
    def live(t):
        u = (phase+t*(.16+.046*speed))%1.
        z = .46+39.45*(1.-.31*u-.69*u*u)
        r = root+u*(.24+1.31*spread**2)
        w = (.004+.015*drop**2)*np.minimum(1.,(1.-u)*33.)
        axis = np.stack((.014*ca,.014*sa,-(.065+.085*u)*speed),axis=-1)
        # Jets of white water, chiefly at the thicker folds.
        j = slice(first,None)
        f = ((phase+t*.465/flight)%1.)[j]
        reach = (.1+2.14*spread[j])*(.47+.55*flight[j])
        height = flight[j]**2*(1.42+.84*np.sin(8*a[j])**2)
        z[j] = .395+height*4*f*(1.-f)
        r[j] = root[j]+reach*f
        w[j] = (.006+.03*drop[j]**2)*np.minimum(1.,(1.-f)*12)
        axis[j] = np.stack((ca[j]*reach,sa[j]*reach,4*height*(1.-2.*f)),axis=1)*.014/flight[j,None]
        p = np.stack((r*ca,r*sa,z),axis=1)
        u = p[:,None,:]+w[:,None,None]*v[None,:,:]
        u[:,4] -= axis
        u[:,5] += axis
        me.vertices.foreach_set('co',u.astype('f').ravel())
        me.update()
    return live


def planting():
    from models import jewel_plants as nursery
    rng = random.Random(1601)
    masters = {}
    def plant(family,v,lod,x,y,z,height,yaw=None):
        key = family,v,lod
        if key not in masters:
            masters[key] = getattr(nursery,family)(v,lod)
        if yaw is None: yaw = rng.random()*tau
        at(link(masters[key].copy()),(x,y,z),(0.,0.,yaw),height)
    for j in range(6):
        # Keep the crossing clear across its full diagonal, including the
        # near edge of the crowns above the guideway.
        r,z = 15.5+5.1*j,3.66+4.03*j
        lo,hi = -1.03+.021*j,pi+1.03-.021*j
        lod = 0 if j<2 else 1 if j<5 else 2
        def place(family,v,radius,angle,height,base,level,yaw=None):
            x,y = radius*cos(angle),radius*sin(angle)
            if abs(y-12+x*math.tan(.17)) < (2.34+height*.33) and base<16.5 and base+height>11.34:
                return
            if x>7 and y<-4 and x<17 and y>-15 and base<7:
                height = min(height,4.)
            plant(family,v,level,x,y,base,height,yaw)
        for a in np.linspace(lo+.047,hi-.047,round((hi-lo)*r/4.57)):
            species = rng.choice((0,0,1,1,2,2,3,4,5))
            if j>=2 and species==4: species = 1
            h = rng.uniform(6.2,10.86)+j*.64
            if species==2: h+=2.64
            place('tree',species,r+rng.uniform(1.57,2.73),a+rng.uniform(-.041,.041),h,z+.14,min(lod,1))
        for a in np.linspace(lo+.021,hi-.021,round((hi-lo)*r/1.49)):
            place('shrub',rng.randrange(6),r+rng.uniform(.29,1.89),
                  a+rng.uniform(-.024,.024),rng.uniform(1.16,2.85),z+.14,lod)
            place('fern',rng.randrange(6),r+rng.uniform(-.24,.25),a,rng.uniform(.49,1.47),z+.1,lod)
            if rng.random()<.74:
                place('hanging',rng.randrange(6),r-.625,a,rng.uniform(.72,2.41),z+.099,
                      min(2,lod+int(j>0)),a-pi/2)
    for side in (-1,1):
        for i in range(36):
            plant(rng.choice(('fern','shrub')),rng.randrange(6),0,
                side*rng.uniform(6.2,9.75),rng.uniform(-26.8,-17.),5.37,rng.uniform(.65,2.81))
        for i in range(9):
            x = rng.uniform(11.4,16.9)
            y = rng.uniform(-21.,-9.)
            h = rng.uniform(8.5,17.85)
            if side>0 and y>-17.6: h = rng.uniform(4.4,6.25)
            plant('tree',2 if i%2 else rng.choice((0,3,4,5)),0,x*side,y,.014,h)
        for i in range(25):
            plant('shrub',rng.randrange(6),1,side*rng.uniform(10.6,14.25),
                  rng.uniform(-21.8,-13.),.014,rng.uniform(2.98,5.26))
    for o in masters.values(): retire(o)


def install(S,room,inside,clock):
    # Build only when the shot actually uses the close model. An album-only
    # job doesn't even load the leaves. Remove all close props and lamps
    # together when we are back on the original distant miniature.
    replace = {'Annular curtain','Scattered drops','Flying spray','White water below','Pool',
               'Viaduct','Underside','Service lamps','Joint','Skytrain car',
               'Guard','Baluster','Balcony','Underlight','Planter rim','Doubly curved glazing',
               'tree','bush','Palm stem','Bird nest','Fern'}
    old = [o for o in room.children_recursive if not o.hide_render and o.name.split('.')[0] in replace]
    refs = {o.name:o for o in inside}
    drive = []
    droplets = []
    # Replace the old coloured uplights, whose cutoffs intersect the
    # pool and fluted stone. The small model keeps all its original lights.
    old.extend(o for o in bpy.context.scene.objects if o.name.startswith("garden lamp")
               and round(o.data.energy/(.56/65)**2) in (3000,700))
    cycles = bpy.context.scene.cycles
    previous = (cycles.diffuse_bounces,cycles.glossy_bounces,cycles.transmission_bounces)
    limits = tuple(min(v,k) for v,k in zip(previous,(2,2,4)))
    close = []
    def build():
        before = set(bpy.data.objects)
        curtain(drive)
        threads(drive)
        haze(drive)
        droplets.append(spray())
        basin(drive)
        terraces()
        dome(refs['Doubly curved glazing'])
        train(refs['Skytrain crossing'],refs['Valley shuttle'])
        lamps()
        planting()
        for o in set(bpy.data.objects)-before:
            if o.get('retired'): continue
            if o.parent is None: o.parent = room
            close.append(o)
        print('Forest Valley',len(close),'details',len(old),'distant objects',flush=True)
    active = False
    def live(t):
        nonlocal active
        v = clock(t)
        near = -30<=round(14*v)<=62
        if near != active:
            if not close: build()
            for o in old: o.hide_render = near
            for o in close: o.hide_render = not near
            cycles.diffuse_bounces,cycles.glossy_bounces,cycles.transmission_bounces = limits if near else previous
            active = near
        if near:
            droplets[0](v)
            for socket,speed in drive: socket.default_value = speed*v
    S.live(live)


if __name__ == '__main__':
    # Samples only. Isolate the album metadata from the director's work.
    import sys, time
    from pathlib import Path
    if sys.platform != 'linux':
        raise SystemExit('Use python -m shots.jewel_room on the render host.')
    import film
    _,name,tag,full,small = sys.argv
    p = Path(film.FILM)/'jewel-review'/tag
    p.mkdir(parents=True,exist_ok=True)
    film.FILM = str(p)
    start = time.monotonic()
    S,cfg,_ = film.make(name)
    print(f'Built {name} in {time.monotonic()-start:.1f}s',flush=True)
    def frames(spec):
        for group in spec.split(','):
            if group=='_': continue
            l,_,r = group.partition(':')
            yield from range(int(l),int(r or l)+1)
    with film.gpu():
        if tag.startswith('Compare'):
            # Pair the exposures on the same machine with the same queue.
            j = next(i for i,f in enumerate(S.lives) if f.__module__=='jewel_room')
            close = S.lives[j]
            S.lives[j] = lambda t: close(7.)
            film.setup(cfg,cfg['res'],cfg['samples'])
            print('Before',flush=True)
            for i in (1,10,19,38):
                film.draw(S,i,str(p/f'previous-{i:03}.png'))
            S.lives[j] = close
            print('After',flush=True)
        for seq,width,samples in [(full,1080,cfg['samples']), (small,540,10)]:
            if width==540:
                # There is no picture matte anywhere in the ride.
                S.cards = None
                bpy.context.scene.render.use_compositing = False
            film.setup(cfg,(width,width*16//9),samples)
            for i in frames(seq):
                film.draw(S,i,str(p/f'{name}-{width}-{i:03}.png'))

