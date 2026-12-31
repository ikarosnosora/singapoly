"""Two Singapore curry puffs on greaseproof paper. cm, ground at zero.
One whole, one pulled into two. The seam and pastry follow the same arc.
References in refs/claude/curry_puff, in particular Tip Top, AMK and Rolina.
"""
import numpy as np
from numpy import sin, cos, pi, exp
from fx import food as F, food_2 as G
from fx.food_2 import xyz, tint, smooth, fractal, mix, ramp, TAU
import kit as K


def wrapper(root, rng):
    m=G.paint(F.finish('Kraft • unbleached fibre','#B78250',.71,.03,.06,.21,31))
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    node=tree.nodes.new('ShaderNodeAttribute')
    node.attribute_name='Grease'
    for field,lo,hi in [('Alpha',1,.70),('Roughness',.74,.38),('Transmission Weight',.015,.26)]:
        v=tree.nodes.new('ShaderNodeMapRange')
        v.inputs[3].default_value=lo
        v.inputs[4].default_value=hi
        tree.links.new(node.outputs['Fac'],v.inputs[0])
        tree.links.new(v.outputs[0],bs.inputs[field])
    # A continuous folded sheet with a turned-up far corner and ragged borders.
    n,h=188,172
    x,y=np.meshgrid(np.linspace(-8.77,8.77,n),np.linspace(-8.7,8.7,h))
    x+=.039*fractal(x,y,0,10,849)*smooth(8.5,8.7,abs(x))
    y+=.07*fractal(x,y,0,11,513)*smooth(8.4,8.66,abs(y))
    wrinkle=fractal(x,y,0,1.17,965)
    edge=smooth(5.6,9,np.maximum(abs(x),abs(y)))
    z=.035+.013*wrinkle+.007*fractal(x,y,0,5,301)
    z+=edge*(.24+.20*wrinkle+.076*sin(x*3+.64*y))
    for a,b,c in [(1,-.18,7.18),(-.12,1,6.42),(.81,.64,-9.5),(-.6,.8,-8.8)]:
        k=a*x+b*y-c+.09*wrinkle
        z+=.12*np.exp(-abs(k/.22))+.29*np.maximum(k if c>0 else -k,0)**1.26
    z=np.maximum(.022,z)
    paper=xyz(x,y,z)
    # Grease wicks along the fibres. The same field darkens the paper and
    # opens it to light. Small satellite spots left by the broken crust.
    spots=[(-2.6,-3.13,3.14,3.68),(3.2,-2.51,3.23,3.41),(-.24,3.1,4.9,2.23)]
    for _ in range(41):
        r=.065+.47*rng.random()**3
        spots.append((rng.uniform(-6,6),rng.uniform(-6.98,5),r,r*rng.uniform(.62,1.4)))
    oil=np.zeros_like(x)
    for cx,cy,rx,ry in spots:
        oil=np.maximum(oil,1-np.hypot((x-cx)/rx,(y-cy)/ry))
    oil=smooth(-.128,.08,oil-0.15+.23*wrinkle+.163*fractal(x,y,0,6,218))*(oil>0)
    c=mix(tint('#C7965D'),tint('#9A6437'),oil)*(1+.079*wrinkle[...,None])
    a=np.arange(h*n).reshape(h,n)
    k=a[:-1,:-1].ravel()
    f=np.stack((k,k+1,k+1+n,k+n),-1)
    rim=np.r_[a[0,:-1],a[:-1,-1],a[-1,:0:-1],a[:0:-1,0]]
    q=np.roll(rim,-1)
    # Two continuous UV islands. A separate narrow strip for the paper edge.
    a,b=np.meshgrid(np.linspace(.015,.985,n),np.linspace(.01,.477,h))
    uv=np.stack([a,b],-1).reshape(-1,2)
    e=np.linspace(.019,.981,len(q)+1)
    strip=np.stack([np.c_[e[1:],0*rim+.489],np.c_[e[:-1],0*rim+.489],
                    np.c_[e[:-1],0*rim+.508],np.c_[e[1:],0*rim+.508]],1)
    atlas=np.vstack([uv[f],uv[f[:,::-1]]+[0,.51],strip])
    v=np.stack([paper,paper-[0,0,.018]])
    o=G.solid(root,'Paper • oil stains',v,[f,f[:,::-1]+n*h,np.c_[q,rim,rim+n*h,q+n*h]],
              m,np.stack([c,c]),uv=atlas)
    attr=o.data.attributes.new('Grease','FLOAT','POINT')
    attr.data.foreach_set('value',np.tile(oil.astype('f').ravel(),2))
    o.rotation_euler.z=-.125
    def surface(x,y):
        # Invert the turn and sample the wrapper height beneath each flake.
        u=(x*cos(.125)-y*sin(.125)+8.77)*(n-1)/17.54
        v=(y*cos(.125)+x*sin(.125)+8.7)*(h-1)/17.4
        i=np.clip(u.astype(int),0,n-2)
        j=np.clip(v.astype(int),0,h-2)
        a,b=u-i,v-j
        return ((1-b)*((1-a)*z[j,i]+a*z[j,i+1])+
                b*((1-a)*z[j+1,i]+a*z[j+1,i+1]))
    return surface


def pastry_material():
    m=G.paint(F.finish('Puff • fried flour','#DC8634',.462,.12,.122,.47,24,
                       coat_rough=.255,scatter=.027,spec=.32))
    # A second population, smaller than the baked bubbles. A Voronoi
    # centre is the blister, not a cell edge. Caramel forms around its lip.
    tree=m.node_tree
    if not tree.nodes.get('Frying blisters'):
        bs=tree.nodes['Principled BSDF']
        N,L=tree.nodes.new,tree.links.new
        tc=N('ShaderNodeTexCoord')
        v=N('ShaderNodeTexVoronoi')
        v.name='Frying blisters'
        v.inputs['Scale'].default_value=6.8
        L(tc.outputs['Object'],v.inputs['Vector'])
        lip=N('ShaderNodeValToRGB')
        e=lip.color_ramp.elements
        e[0].position=.08
        e[0].color=(.92,.92,.92,1)
        e[1].position=.345
        e[1].color=(.20,.20,.20,1)
        e.new(.294).color=(.028,.028,.028,1)
        lip.color_ramp.interpolation='EASE'
        L(v.outputs['Distance'],lip.inputs[0])
        bump=N('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.013
        bump.inputs['Strength'].default_value=.59
        L(lip.outputs[0],bump.inputs['Height'])
        L(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        L(bump.outputs[0],bs.inputs['Normal'])
        L(bump.outputs[0],bs.inputs['Coat Normal'])
        spots=N('ShaderNodeMixRGB')
        spots.inputs[2].default_value=K.rgba('#FFCD76')
        L(lip.outputs[0],spots.inputs[0])
        L(bs.inputs['Base Color'].links[0].from_socket,spots.inputs[1])
        L(spots.outputs[0],bs.inputs['Base Color'])
    return m


def crust(root,rng,cut,seed):
    # The back is a single folded edge. The other side thins at the join.
    a=np.arange(154)*TAU/154
    t=np.linspace(0 if cut else -1.556,1.556,129 if cut else 230)[:,None]
    w=cos(t)
    x=5.46*sin(t)
    y=2.26-2.19*w+2.47*w*cos(a)
    z=1.81*(w**.89)*sin(a)*(.98+.154*cos(a))-.13*(1-w)+.081*cos(a)
    d=fractal(x,y,z,1.39,seed)
    g=fractal(x,y,z,6.9,seed+93)
    # Small steam pockets inflate under the very same skin. Vary the
    # diameter and bake a little ring of darker pastry at the foot.
    swell=np.zeros_like(y)
    scorch=np.zeros_like(y)
    for _ in range(298 if cut else 510):
        i=rng.integers(3,len(t)-4)
        j=rng.integers(len(a))
        r=.043+.145*rng.random()**2.65
        k=np.arange(max(0,i-6),min(len(t),i+7))[:,None]
        l=np.arange(j-6,j+7)%len(a)
        p=(x[k,0]-x[i,0])**2+(y[k,l]-y[i,j])**2+(z[k,l]-z[i,j])**2
        bump=exp(-p/(r*r))
        swell[k,l]+=r*rng.uniform(.25,.94)*bump
        scorch[k,l]+=bump*(1.9*bump-.96)
    tear=(.12*sin(5*a+seed)+.081*cos(12*a)+.19*fractal(y[0],z[0],0,4,seed+35))
    x=x+(.03*d if not cut else tear*exp(-x*2)+.03*d)
    s=(.093*d+.052*g+1.24*swell)*w**.43
    y+=s*cos(a)
    z+=s*sin(a)
    # The soft underside settles on the wrapper before the shell sets.
    # Clip along the true tabletop normal, including the overturned half.
    rx,ry,_=root.rotation_euler
    scale=cos(rx)*cos(ry)
    h=root.location.z-x*sin(ry)+cos(ry)*sin(rx)*y+scale*z
    z+=np.maximum(0,.045-h)/scale
    c=ramp(.55+.21*d+.217*g+.34*scorch-.19*abs(sin(t)),
           (0,'#863210'),(.21,'#AB4A13'),(.41,'#CB6417'),(.57,'#E39133'),
           (.76,'#F6B555'),(1,'#FFDA86'))
    v=xyz(x,y,z)
    if cut:
        # Laminae curl to slightly different lengths across the fracture.
        u=np.linspace(.777,.993,23)[:,None]
        lip=v[0]*xyz(1,u,u)
        k=np.arange(len(u))[:,None]
        tearoff=fractal(lip[...,1],lip[...,2],u*8,4.8,seed+21)
        lines=cos(1.38*k+1.54*sin(a*8)+.72*cos(a*21)+2.3*tearoff)
        noise=fractal(lip[...,1],lip[...,2],u*4,13,seed+77)
        lip[...,0]+=.053*lines+.128*noise+.19*tearoff+.12*(1-u)
        crumb=ramp(.57-.22*lines+.29*noise,(0,'#964720'),(.33,'#D68A3A'),
                   (.59,'#FFD68F'),(.88,'#FFE8B9'))
        v=np.concatenate([lip,v])
        c=np.concatenate([crumb,c])
        n=647
        j=rng.integers(0,len(a),n)
        i=rng.integers(1,len(u)-1,n)
        r=rng.uniform(.017,.12,n)
        G.shavings(root,'Puff • torn crumb',lip[i,j],xyz(r*1.19,r*.84,r*.37),
                   pastry_material(),rng,crumb[i,j])
    G.tube(root,'Puff • bubbled crust',v,pastry_material(),c)
    if cut:
        return lip[-3,[33,48,43]]


def braid(root,rng,cut,seed):
    # Lay thumb presses along the arc at unequal intervals. On each one
    # the outside rolls forward and the tip curls back under the next.
    n=10 if cut else 19
    knots=np.r_[0,np.cumsum(rng.uniform(.78,1.28,n))]
    knots=knots/knots[-1]*(pi/2 if cut else pi)
    t=np.linspace(0,knots[-1],n*28+1)[:,None]
    a=np.arange(48)*TAU/48
    ph=np.interp(t,knots,np.arange(n+1))*TAU
    u=ph-2.18*sin(a-.19)+.44*cos(2*a+ph*.12)
    groove=exp(-((1-cos(u))/.16))
    roll=sin(u-.52)*.041-.159*groove
    end=.14+.86*smooth(0,.12,t)
    if cut:
        end*=.76+.24*smooth(0,.08,pi/2-t)
    else:
        end=end*(.14+.86*smooth(pi,pi-.14,t))
    r=(.51+roll+.062*cos(ph*.35)+.05*sin(t*4))*end
    r+=.027*fractal(t*6,sin(a),cos(a),5,seed)
    x=(5.34+r*cos(a))*cos(t)
    y=2.37-(5.03+r*cos(a))*sin(t)
    z=-.12+.114*sin(4*t)+.073*cos(7*t+seed)+r*sin(a)*.87
    g=fractal(x,y,z,7,seed)
    c=ramp(.53+.23*g+.143*sin(u)-.251*groove+.13*sin(ph*.38),
           (.02,'#72300C'),(.23,'#984010'),(.48,'#C7631F'),(.74,'#E99A3C'),(.93,'#FFC56B'))
    G.tube(root,'Puff • thumb folds',xyz(x,y,z),pastry_material(),c)


def egg(parent):
    """A tapering slice of hard-cooked egg. White cut clean, yolk friable."""
    group=F.root('Filling • wedge',parent,(-.23,.64,.32))
    group.rotation_euler=(.28,.094,.04)
    white=F.mottled(F.finish('Egg • set white','#FFF4CE',.33,.21,.36,.053,9,scatter=.085),
                    [(.21,'#F1BD66'),(.39,'#FFF0CB'),(.72,'#FFFAE7')],2.2)
    yolk=F.mottled(F.finish('Egg • set yolk','#FFC829',.6,.046,.28,.53,16),
                   [(.21,'#DA7A03'),(.52,'#FFB212'),(.78,'#FEDA50')],6,grain=(.38,.031))
    for m,ry,rz,x,z in [(white,1.145,.65,0,0),(yolk,.67,.462,-.057,-.125)]:
        a=np.arange(76)*TAU/76
        t=np.array([0,.018,.075,.42,.81,.97])[:,None]
        s=np.array([.89,.967,1,.95,.61,.19])[:,None]
        y=ry*s*cos(a)
        h=z+rz*s*sin(a)
        h=np.maximum(h,z-.277+.042*y)
        X=x+t*.9+.009*fractal(y,h,t,8,52)
        G.tube(group,'Egg • slice',xyz(X,y,h),m)


def filling(parent,rng,seed,has_egg):
    curry=G.paint(F.finish('Filling • rempah','#BB5A0C',.258,.47,.19,.59,18,coat_rough=.112))
    potato=G.paint(F.finish('Filling • potato','#F2B331',.298,.35,.23,.55,19,scatter=.038))
    chicken=G.paint(F.finish('Filling • chicken','#D08B3F',.307,.29,.19,.56,21))
    leaf=F.mottled(F.finish('Filling • curry leaf','#414814',.31,.37,.12,.21,16),
                   [(.29,'#202708'),(.52,'#495511'),(.78,'#768031')],5)
    a=np.arange(110)*TAU/110
    t=np.linspace(.006,1,57)[:,None]
    y=2.067*cos(a)*t+.1
    z=1.45*sin(a)*t+.15*t*cos(a)
    d=fractal(y,z,0,6,seed,5)
    g=fractal(y,z,0,21,seed+19)
    p=xyz(-.107+.21*d+.161*g+.076*t*t,y,z)
    color=ramp(.47+.33*d+.28*g,(.08,'#71300B'),(.41,'#A74C06'),(.58,'#CB7406'),(.82,'#EEA626'))
    G.tube(parent,'Filling • potato masala',p,curry,color)
    bits=598
    ix=rng.integers(6,len(t)-2,bits)
    jx=rng.integers(0,len(a),bits)
    r=.012+.097*rng.random(bits)**1.64
    G.shavings(parent,'Filling • crushed potato',p[ix,jx],xyz(r,r*1.18,r*.77),
               curry,rng,color[ix,jx],.44)
    if has_egg:
        egg(parent)
    # Rounded but crushed corners. Pull a few chicken fibres out of the sauce.
    for i in range(217):
        y,z=rng.uniform([-1.73,-1.2],[1.86,1.24])
        if ((y-.08)/1.79)**2+(z/1.24)**2>1:
            continue
        if has_egg and ((y-.61)/1.17)**2+((z-.4)/.635)**2<1:
            continue
        r=rng.uniform(.094,.397) if i<56 else rng.uniform(.021,.163)
        meat=rng.random()<.32
        a=np.arange(14)*TAU/14
        b=np.linspace(-1.53,1.53,11)[:,None]
        q=xyz(sin(b),cos(b)*cos(a),cos(b)*sin(a))
        q=np.sign(q)*abs(q)**(.69 if meat else .43)
        q*=1+rng.normal(0,.097,q.shape)
        q*=np.array([.91,1.42 if meat else 1.06,.63 if meat else .89])*r
        v=q@G.matrix([rng.uniform(-1,1,3)])[0]+[rng.uniform(-.28,.064),y,z]
        d=rng.uniform(.23,.72)+rng.normal(0,.092,v.shape[:2])
        c=ramp(d,(.12,'#803006'),(.34,'#AF5305'),(.57,'#DE9517'),(.84,'#FFCF47'))
        if meat:
            c=mix(c,tint('#FDD590'),.23+.18*sin(q[...,2]*98+i))
        G.tube(parent,'Filling • braised chicken' if meat else 'Filling • curried potato',
               v,chicken if meat else potato,c)
    for k,(y,z,turn) in enumerate([(-.93,.49,-.62),(.38,-.69,.45),(-.51,-.29,1.19)]):
        t=np.linspace(-.99,.99,24)[:,None]
        a=np.arange(12)*TAU/12
        s=cos(a)*(.14-.117*t*t)
        v=xyz(.016*sin(a)+.029*cos(a*2)+.118*t*t,.48*t,s+.067*sin(5*t))
        o=G.tube(parent,'Filling • curry leaf',v,leaf)
        o.rotation_euler.x=turn+seed*.03
        o.location=(-.374,y,z)


def build():
    root=G.root('Curry puff • two on paper')
    rng=np.random.default_rng(5381)
    ground=wrapper(root,rng)
    for i,(x,y,z,turn,roll) in enumerate([(-.38,4.00,1.78,.257,.046),
                                           (-2.64,-5.48,1.94,2.21,pi-.12),
                                           (2.52,-4.02,1.91,1.16,.067)]):
        part=F.root('Puff • broken' if i else 'Puff • whole',root,(x,y,z))
        part.rotation_euler=(roll,.128 if i else -.012,turn)
        seed=23+7*i
        ledge=crust(part,rng,i,seed)
        braid(part,rng,i,seed)
        if i:
            filling(part,rng,seed,i==2)
    n=147
    u=rng.uniform(-5.44,5.71,n)
    v=np.maximum(-7.4,rng.normal(-5.46,1.24,n))
    r=.022+.113*rng.random(n)**3
    c=ramp(rng.random(n),(0,'#A54710'),(.53,'#D17C1D'),(1,'#FDC768'))
    flakes=G.shavings(root,'Puff • flakes on paper',xyz(u,v,.044+.49*r),xyz(1.39*r,.8*r,.4*r),
               pastry_material(),rng,c)
    coords=np.empty((n,7,3),'f')
    flakes.data.vertices.foreach_get('co',coords.ravel())
    gap=coords[...,2]-ground(coords[...,0],coords[...,1])
    coords[...,2]-=gap.min(1)[:,None]
    flakes.data.vertices.foreach_set('co',coords.ravel())
    flakes.data.update()
    from mathutils import Vector
    for i,p in enumerate(ledge):
        o=G.moving(F.place(K.blob(m=F.finish('Puff • falling crumbs','#E39743',.49,.09),
                                  rough=.24,sub=2,squash=(.096,.069,.041),seed=i,
                                  name='Puff • loose flake'),root),'flake'+str(i))
        o['ledge']=list(part.location+part.rotation_euler.to_matrix()@Vector(p))
    move(root,0)
    return G.finish(root)


def move(root,t):
    """Shed three chips of the outermost lamina, one small rebound each."""
    for i in range(3):
        p=F.part(root,'flake'+str(i))
        x,y,z=p['ledge']
        dt=max(0,t*14-3-i*3)
        ground=.041
        impact=np.sqrt((z-ground-.067)/.0545)
        bounce=max(0,dt-impact)
        f=min(impact+3.8,dt)
        p.rotation_euler=(1.2+.43*f,i+.315*f,1.47*i+.26*f)
        rot=p.rotation_euler.to_matrix()
        foot=min((rot@v.co).z for v in p.data.vertices)
        h=max(0,z-.0545*dt*dt-ground+foot,.17*bounce-.0545*bounce**2)
        p.location=(x-(.063+.009*i)*f,y-(.103+.018*i)*f,ground-foot+h)
