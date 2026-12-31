"""Pandan chiffon and two kuih seri muka, on one 24 cm kopitiam plate.

The gash in the ring and the piece on the plate use the same polar sections.
The exposed cells are cavities cut into the surface, with smaller pits and
torn threads on their walls. No image maps, external files or frame handlers.
"""
from math import pi, tau
import numpy as np
from numpy import sin, cos, exp
import kit as K
from fx import food as F
from models import jasmine as J
from models.nasi_lemak import mesh, varnish, unwrap, uv_map, part, slab, xyz, smooth, _ramp

REVIEW = dict(views=((-11,27),), night=False)
FOOT = .44*1.12
HEIGHT = 6.42
OPEN = .657
SLICE = (-3.19,-6.44,FOOT+.028)
KUIH = ((2.46,-6.61,.285),(5.84,-5.07,.39))


def skin_mesh(parent, name, mat, dims, field):
    """Six charts sharing edges, see field(u, v, w). No interior voxels."""
    patches, charts = [], []
    stride = np.array([1,dims[0],dims[0]*dims[1]])
    for k in range(3):
        i,j = (k+1)%3,(k+2)%3
        y,x = np.mgrid[:dims[j],:dims[i]]
        for s in range(2):
            ids = x*stride[i]+y*stride[j]+s*(dims[k]-1)*stride[k]
            q = np.stack([ids[:-1,:-1], ids[:-1,1:], ids[1:,1:], ids[1:,:-1]],-1).reshape(-1,4)
            patches.append(q if s else q[:,::-1])
            charts.append((i,j,len(q)))
    vals, remap = np.unique(np.vstack(patches),return_inverse=True)
    q = remap.reshape(-1,4)
    uvw = [(vals//st%n)/(n-1.) for st,n in zip(stride,dims)]
    verts,color = field(*uvw)
    o = mesh(parent,name,verts,[q],mat,color)
    starts = 0
    islands = []
    for c,(i,j,n) in enumerate(charts):
        idx = q[starts:starts+n].ravel()
        islands.append(np.c_[uvw[i][idx],uvw[j][idx],np.full(len(idx),c)])
        starts += n
    u,v,island = np.vstack(islands).T
    return unwrap(o,u,v,island,6)


def froth(rng, nu, nw, density=1.):
    """Stamp overlapping, differently oriented cavities in the cut plane.

    Distances are in grid increments. Nearby bubbles eat into one another
    occasionally. A small lip stays between most of them. The large cells
    grow taller in the rising batter, the little ones stay near spherical.
    """
    d = np.zeros(nu*nw,'f')
    for n,lo,hi in ((7,6.6,11.3),(138,3.15,5.75),(1570,1.34,3.1),(2680,.73,1.72)):
        count = int(n*density)
        b = int(hi*1.54)+1
        j,i = np.mgrid[-b:b+1,-b:b+1].reshape(2,-1)
        def rand(a,z):
            return rng.uniform(a,z,(count,1))
        x,y = rand(0,nu-1),rand(0,nw-1)
        a = rand(-1.41,1.41)
        X = i+x.astype(int)-x
        Y = j+y.astype(int)-y
        rx = rand(lo,hi)
        ry = rx*rand(.54,1.33)
        p,q = (X*cos(a)+Y*sin(a))/rx,(Y*cos(a)-X*sin(a))/ry
        r2 = p*p+q*q
        r2 *= 1+.22*sin(p*3.47+q*2.74+rand(-pi,pi))+.164*cos(5.61*q-2.32*p+rand(0,tau))
        I,Jj = i+x.astype(int),j+y.astype(int)
        ok = (I>=0)&(I<nu)&(Jj>=0)&(Jj<nw)&(r2<1.)
        depth = (np.maximum(0.,1-r2)**.39)*rand(.48,1.12)*rx
        np.maximum.at(d,(I+Jj*nu)[ok],depth[ok])
    return d*5.62/(nu-1)


def crumb_material():
    m = varnish('Chiffon • sponge and toasted skin','#B9DB78',.714,.008,.41,.63,41,
                scatter=.019,sss_tint=(.93,1.,.42),spec=.28)
    t = m.node_tree
    if t.nodes.get('Air cells'):
        return m
    N,L = t.nodes.new,t.links.new
    bs = t.nodes['Principled BSDF']
    tc = N('ShaderNodeTexCoord').outputs['Object']
    n = N('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 12.5
    n.inputs['Detail'].default_value = 4.
    n.inputs['Roughness'].default_value = .68
    L(tc,n.inputs[0])
    vec = N('ShaderNodeVectorMath')
    vec.operation = 'SCALE'
    vec.inputs['Scale'].default_value = .076
    L(n.outputs[1],vec.inputs[0])
    add = N('ShaderNodeVectorMath')
    add.operation = 'ADD'
    L(tc,add.inputs[0])
    L(vec.outputs[0],add.inputs[1])
    cell = N('ShaderNodeTexVoronoi')
    cell.name = 'Air cells'
    L(add.outputs[0],cell.inputs['Vector'])
    cell.inputs['Scale'].default_value = 13.7
    ramp = N('ShaderNodeValToRGB')
    L(cell.outputs[0],ramp.inputs[0])
    stops = ramp.color_ramp.elements
    stops[0].position,stops[0].color = .096,(.39,.335,.263,1.)
    stops[1].position = .512
    stops.new(.293).color = (.73,.716,.66,1)
    tint = N('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = .72
    L(t.nodes['Pigment'].outputs[0],tint.inputs[1])
    L(ramp.outputs[0],tint.inputs[2])
    L(tint.outputs[0],bs.inputs['Base Color'])
    bump = N('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .73
    bump.inputs['Distance'].default_value = .033
    L(ramp.outputs[0],bump.inputs['Height'])
    L(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    L(bump.outputs[0],bs.inputs['Normal'])
    # A little forward transmission through the fine webs between cells.
    thin = N('ShaderNodeBsdfTranslucent')
    L(tint.outputs[0],thin.inputs[0])
    mix = N('ShaderNodeMixShader')
    mix.inputs[0].default_value = .117
    L(bs.outputs[0],mix.inputs[1])
    L(thin.outputs[0],mix.inputs[2])
    L(mix.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    return m


def chiffon(parent, cut):
    rng = np.random.default_rng(7332 if cut else 613)
    start = pi+.226-OPEN if cut else -1.252
    arc = OPEN if cut else tau-OPEN
    nu,nv,nw = (265,98,279) if cut else (199,421,213)
    def surface(u,v,w):
        n = len(u)
        jitter = rng.normal(0,.0093,n)
        angle = start+arc*v
        radius = 1.746+5.71*u
        outer = smooth(.885,1.,u)
        inner = smooth(.13,0.,u)
        # The tube pan flares at the foot. The shoulders contract on cooling.
        rad = (radius+(.24-.51*w)*outer+(.144*w-.065)*inner+.074*sin(4*angle+.7*w)
               +.039*sin(9*angle+.7*w)+.048*sin(w*pi*4+1.4*angle)*outer
               -.095*outer*w**19+.065*inner*w**19-.088*outer*(1-w)**24)
        height = (HEIGHT+.14*sin(3*angle)+.062*cos(7*angle)-.14*inner-.092*outer
                  +.086*sin(6.2*u+angle)+.04*sin(19*u-3*angle))
        z = (height*w+.023*cos(angle*3.6+w*5.)+.056*(inner+outer)*(1-w)**24
             +.052*sin(3.6*angle+u*9)*w**8)
        # Turn the knife face into an open sponge, preserving its silhouette
        # where the cut meets the crust. Widen one tear beside the inner rim.
        pocket = np.zeros(n)
        cutface = (v==0)|(v==1)
        for side in (0,1):
            sel = v==side
            ix = np.rint((nw-1)*w[sel]).astype(int)*nu+np.rint((nu-1)*u[sel]).astype(int)
            d = froth(rng,nu,nw,1. if cut else .66)[ix]
            pocket[sel] = d
            border = np.minimum(np.minimum(u[sel],1-u[sel]),np.minimum(w[sel],1-w[sel]))
            du,dz = u[sel],z[sel]
            tooth = (.009*sin(dz*15.8+du*47)+.011*cos(dz*26.7-du*83)
                     +.014*sin(dz*3.7+du*21)+.008*sin(dz*46.6-du*58))
            lift = (d+tooth+jitter[sel])*smooth(0,.042,border)
            angle[sel] += (1-2*side)*lift/rad[sel]
        torn = inner*smooth(.79,1,v)*exp(-((w-.63)/.25)**2)
        rad += (.132*sin(4*w+.6)+.188*sin(26*w)**4)*torn
        rad += (inner-outer)*jitter*1.96+torn*jitter*3.25
        z += jitter*(.36+1.55*w**14)
        x,y = rad*cos(angle),rad*sin(angle)
        if cut:
            x += 4.56
        # A narrow skin continues onto the edge of the cut. Its height
        # breaks irregularly at the knife line instead of drawing an outline.
        s = (rng.random(n)-.5)
        variation = .48+.061*sin(2.37*z+x)*cos(3.46*y)+.131*s+.036*cos(7*x-3*y+12*z)
        shade = np.clip(variation-.424*(1-exp(-pocket*23)),0,1)
        green = _ramp(shade,(0,'#587E3B'),(.22,'#8DB565'),(.46,'#BCDE8E'),
                      (.73,'#D6E89F'),(1,'#E0EAA0'))
        toast = _ramp(variation+.132*w**9-.103*outer+.083*cos(z*3+angle*5+u*6)*cos(13*angle+u),
                      (.013,'#7E3714'),(.29,'#AC5929'),(.52,'#D58B43'),(.76,'#EDAF5C'),(1,'#FFD583'))
        roll = .011*sin(26*u+angle*32+w*38)+.015*s
        baked = np.maximum.reduce([smooth(.975,1,w+roll),smooth(.032,0,w-roll),
                                   smooth(.968,1,u+roll),smooth(.026,0,u+roll)])
        baked[~cutface] = 1.
        # A few golden crumbs stuck to the pan, exposing pale tufts here.
        torn_patch = smooth(.51,.81,.39*sin(13*angle+.51*z)+.19*cos(x*7+3*z)+.51*s+.118*cos(angle*24-z*3))
        toast += ((.87,.545,.151)-toast)*(torn_patch*.86*outer)[:,None]
        baked *= 1-.97*smooth(.08,.4,torn)
        col = green+(toast-green)*baked[:,None]
        return xyz(x,y,z),col
    name = 'Chiffon • lifted slice' if cut else 'Chiffon • tube cake'
    obj = skin_mesh(parent,name,crumb_material(),(nu,nv,nw),surface)
    if not cut:
        obj.location = (0.,2.92,FOOT+.014)
    return obj


def litter(root, slice_root, piece):
    """Light ribbons of crumb clinging to the knife cut and a few on the plate."""
    rng = np.random.default_rng(193)
    crumb = F.finish('Chiffon • torn filaments','#BCD970',.75,.012,.26,.54,21,
                     scatter=.012,var=.23,spec=.19)
    skin = F.finish('Chiffon • edge crumbs','#B86C26',.74,.013,.14,.65,15,spec=.28,var=.41)
    def fragments(name,owner,material,p,size):
        # Several little points stick out of each crumb. Nest their bases
        # together, then break up the round silhouettes of the tips.
        center = np.repeat(p,4,axis=0)
        s = np.repeat(size,4)
        offs = rng.normal(0,[.4,.34,.2],center.shape)
        offs[::4] = 0
        center += offs*s[:,None]
        dims = rng.uniform([.37,.38,.32],[.78,.70,.8],center.shape)
        dims[::4] = [.91,.68,.76]
        flecks = F.ellipses(name,owner,material,center,s[:,None]*dims,n=6,rings=4,power=.88)
        pts = np.empty((len(flecks.data.vertices),3),'f')
        flecks.data.vertices.foreach_get('co',pts.ravel())
        pts += rng.normal(0,.126,pts.shape)*np.repeat(s,20)[:,None]
        flecks.data.vertices.foreach_set('co',pts.ravel())
        flecks.data.update()
    # Root the little torn tips in the actual sponge, not a regular curve
    # around the edge. Keep the largest ones in two patches by the tear.
    points = np.empty((len(piece.data.vertices),3),'f')
    piece.data.vertices.foreach_get('co',points.ravel())
    x,y,z = points.T
    tufts = ((x>2.18)&(y<-.32)&((abs(z-2.98)<.15)|(abs(z-4.69)<.28)))
    p = points[rng.choice(np.flatnonzero(tufts),83)]
    fragments('Chiffon • torn crumb',slice_root,crumb,p,rng.uniform(.012,.047,len(p)))
    for m in (skin,crumb):
        x,y = rng.uniform([-7.34,-8.9],[.23,-5.91],(76,2)).T
        ok = (np.hypot(x,y)<9.32)&(y < -6.08-(1.1-x)*.23)
        x,y = x[ok],y[ok]
        s = .011+.061*rng.random(len(x))**3
        z = FOOT+.68*s
        fragments('Chiffon • crumbs on plate',root,m,xyz(x,y,z),s)


def leaf(root):
    u,v = np.meshgrid(np.linspace(-1,1,193),np.linspace(-1,1,58))
    p = 4.26*u+.047*cos(6*v)*u**8
    q = 2.18*v+.034*sin(11*u)
    x = 4.22+.902*p-.431*q
    y = -5.77+.431*p+.902*q
    ridges = (.5+.5*cos(14.8*p+.91*q+.64*cos(1.58*p)))**5
    z = (FOOT+.064+.019*ridges+.027*sin(6.15*p)+.08*u**8+.101*v**8
         +.35*smooth(10.35,11.55,np.hypot(x,y)))
    col = _ramp(.36+.105*cos(p*1.66)+.07*sin(5.3*p)+.28*ridges,
                (0,'#133A0B'),(.41,'#29671B'),(1,'#7F9D42'))
    m = varnish('Kuih • waxed banana leaf','#47732B',.322,.33,.18,.17,16,scatter=.018,coat_rough=.174)
    top = xyz(x,y,z)
    slab(root,'Kuih • snip of banana leaf',top,top-[0,0,.042],m,col)


def kuih(root,i):
    rng = np.random.default_rng(639+i)
    x,y,angle = KUIH[i]
    base = F.root('Kuih seri muka • diamond',root,(x,y,FOOT+.068+.006*i),angle)
    w,d,h = 1.54,1.404,1.23
    skew = .53
    def shape(u,v,t,top):
        a,b = u*2-1,v*2-1
        edge = a**14+b**14
        corner = a**16*b**16
        r = (.071*corner+.036*(2*t-1)**16+.017*sin(2.3*a+4*b+3*t)
             +.003*sin(27*a+14*b+38*t))
        z = t*(1.31 if top else h)
        if top:
            z += (.017*sin(2*a+b)+.008*cos(7*b+a)+.013*cos(3*a-2*b)
                  +.013*edge-.051*(t**19)*edge+.038*((1-t)**19)*edge)
        else:
            r += .013+.015*cos(17*a+11*b+t*20)
            z += .022*sin(13*a-17*b)
        return xyz((w-r)*a+skew*(d-r)*b,(d-r)*b,z),None
    floor = F.finish('Pulut • coconut cream','#FCF6DF',.23,.58,.58,.23,24,scatter=.054,trans=.184)
    skin_mesh(base,'Pulut • pressed centre',floor,(53,53,17),lambda *a:shape(*a,False))
    # Each row has its own longitudinal offset. Cut the grains protruding
    # from a four-sided press, keeping the cooked round ends at other depths.
    points, orient = [],[]
    for side in range(4):
        axis = np.array([[1,0,0],[skew,1,0],[-1,0,0],[-skew,-1,0]])[side]
        corners = np.array([[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]])
        for layer in range(6):
            for k in range(8):
                f = (k+.31+.4*(layer%2)+rng.uniform(-.22,.22))/8
                a,b = ((1-f)*corners[side]+f*corners[side+1])*[w-.098,d-.094]
                points.append([a+skew*b,b,.102+layer*.203+rng.uniform(-.042,.042)])
                orient.append(axis+rng.normal(0,[.39,.49,.49]))
    p = np.array(points)
    n = len(p)
    axis = np.array(orient)
    axis /= np.linalg.norm(axis,axis=1)[:,None]
    mat = F.finish('Pulut • pearly glutinous rice','#FFFEF9',.192,.68,.62,.193,18,
                   trans=.267,ior=1.37,scatter=.082,coat_rough=.123,var=.076,glow='#FFECC9',glow_k=.112)
    grain = J.kernels(base,mat,p,J.frames(axis,rng.uniform(0,tau,n)),
                      rng.uniform(.407,.58,n),rng.uniform(.11,.16,n),rng.random(n)<.19,rng)
    grain.name = 'Pulut • glutinous rice at the cut'
    data = np.empty(len(grain.data.vertices)*3,'f')
    grain.data.vertices.foreach_get('co',data)
    X,Y,Z = data.reshape(-1,3).T
    A = X-skew*Y
    # Squeeze rather than collapsing whole faces to the cutter plane.
    for value,lim in [(A,w),(Y,d)]:
        margin = np.maximum(abs(value)-lim,0.)
        value -= np.sign(value)*margin*.92
    X[:] = A+skew*Y
    Z -= .91*(np.minimum(Z,0)+np.maximum(Z-h,0))
    grain.data.vertices.foreach_set('co',data)
    grain.data.update()
    jelly = F.mottled(F.finish('Seri muka • pandan egg custard','#8AC035',.233,.38,.46,.237,22,
                              trans=.057,ior=1.383,scatter=.051,sss_tint=(.67,1.,.29),coat_rough=.214),
                      [(.21,'#66932D'),(.43,'#779F2C'),(.64,'#84B231'),(.83,'#93BD45')],
                      1.69,grain=(.116,.012),detail=3)
    o = skin_mesh(base,'Seri muka • custard',jelly,(62,62,34),lambda *a:shape(*a,True))
    o.location.z = h-.026
    part(o,'custard%d'%i)
    # Pin the first millimetre to the rice, let the top shear and recover.
    point = np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',point)
    X,Y,Z = point.reshape(-1,3).T
    f = smooth(.043,1.23,Z)
    o.shape_key_add(name='Rest')
    flex = o.shape_key_add(name='Wobble')
    flex.slider_min,flex.slider_max = -1.,1.
    flex.data.foreach_set('co',xyz(X+.123*f,Y-.037*f,Z+f*(.055*X-.041*Y)).astype('f').ravel())


def move(root,beat):
    """A short set-down. Contact on frame 7, recoil, then a much softer echo."""
    parts = {o.get('piece_part'):o for o in root.children_recursive}
    slice_root = parts['slice']
    f = beat*14
    drop = np.clip((f-.35)/6.65,0,1)
    dt = max(0,f-7)
    pulse = sin(.782*dt)*exp(-.238*dt)
    release = (1-drop**2)
    slice_root.location = (SLICE[0]-.32*release,SLICE[1]+.12*release,SLICE[2]+1.74*release)
    slice_root.scale = (1+.061*pulse,1+.049*pulse,1-.142*pulse)
    slice_root.rotation_euler = (.024*release,-.046*release-.012*pulse,.018*release)
    for i in range(2):
        t = max(0,f-7.7-i*.67)
        parts['custard%d'%i].data.shape_keys.key_blocks['Wobble'].value = sin(.91*t)*exp(-.174*t)


def build():
    band = F.finish('Chiffon • teal hairline','#216857',.27,.46)
    root = part(F.root('Pandan chiffon'),'pandan_cake')
    root.scale = (1/24,)*3
    ivory = F.finish('Bakery • warm melamine','#FFFAEA',.257,.39,.074,.016,15)
    profile = [(0,.185),(5.8,.185),(5.88,.05),(5.98,0),(6.11,0),(6.18,.042),(6.28,.185),
               (10.22,.19),(10.62,.246),(11.48,.54),(11.9,.72),(12,.81),(11.99,.92),
               (11.91,.963),(11.78,.959),(11.42,.82),(10.65,.542),(10.36,FOOT),(0,FOOT)]
    F.place(K.lathe(profile,ivory,172,name='Bakery • flat cake plate',sm=61),root)
    F.ring(root,'Bakery • painted line',11.78,.959,.035,band)
    F.ring(root,'Bakery • fine line',11.405,.817,.018,band)
    chiffon(root,False)
    piece = part(F.root('Chiffon • set-down',root,SLICE),'slice')
    edge = chiffon(piece,True)
    litter(root,piece,edge)
    leaf(root)
    for i in range(2):
        kuih(root,i)
    uv_map(root)
    return root

