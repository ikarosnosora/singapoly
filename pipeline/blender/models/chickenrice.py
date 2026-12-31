"""Hainanese chicken rice. Dish, tray and hawker centre table in cm, top at zero."""
from math import sin, cos, pi, tau
import numpy as np
from mathutils import Euler
import kit as K
from fx.food import (root,tag,place,finish,mottled,plate,ellipses,grid)

REVIEW = dict(views=((-30,28),), close=((5,49,.18,(.5,.5,.92)),), night=False)
RICE = (-2.86,3.14,1.04)
CHICKEN = (1.26,-2.26,1.54)
TURN = -.907
SOUP = (7.88,15.05,.38)
WHITE = '#FFFAEF'


def table():
    # Reuse the hall's front row, including the fixed red seats and iron bracing.
    import hawker as H
    s=H.Soup(17)
    M=H.mats()
    H.table(s,M,0,0,M['red'],4,.6)
    scale=48/H.RT_
    ob=s.done('Hawker • jade table and fixed stools')
    K.at(ob,(0,0,-H.T_*scale),scale=scale)
    # The miniature top has a slight crown. Move the tray a hair off the surface.
    tray=finish('Tray • persimmon','#BC4731',.32,.26,bump=.08,freq=14)
    traymat=finish('Tray • satin red','#9C351F',.45,.1,bump=.12,freq=8)
    t=root('Hawker • tray',xyz=(.85,4.,0))
    def outline(w,d,r,z):
        return [(sx*(w-r)+r*cos(a),sy*(d-r)+r*sin(a),z)
                for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
                for a in np.linspace(j*pi/2,(j+1)*pi/2,17)]
    rims=[outline(16.65+r,18.72+r,1.25+r,z) for r,z in ((0,.01),(.3,.07),(.51,.29),(.91,1.22),
          (1.12,1.32),(1.26,1.36),(1.28,1.56),(1.19,1.61),(.82,1.61),(.65,1.55),(.23,.56),(0,.39))]
    grid('Tray • rolled lip',t,rims,tray,True)
    place(K.box((32.85,36.84,.04),(0,0,.36),traymat,.02,name='Tray • stippled well'),t)
    mint=finish('Melamine • celadon','#B7DCCA',.23,.56,.095,.019,25)
    return plate(root('Chicken rice • plate',xyz=(0,0,.4)),'Chicken rice • celadon melamine',11.85,mint,1.46)+.4


def fragrant_rice():
    from models import jasmine
    return jasmine.make(RICE,CHICKEN,TURN)


def dew(name,tint):
    # A ray refracted through a drop on another translucent surface can
    # hit the bounce limit. At this scale keep the specular response and
    # pass the underlying colour through without distorting the slice.
    m=finish(name,tint,.083,.48,.11,ior=1.35,coat_rough=.059)
    tree=m.node_tree
    if tree.nodes.get('Wet surface'):
        return m
    N,L=tree.nodes.new,tree.links.new
    glass=N('ShaderNodeBsdfTransparent')
    glass.inputs[0].default_value=K.rgba(tint)
    layer=N('ShaderNodeMixShader')
    layer.name='Wet surface'
    reflection=N('ShaderNodeBsdfGlossy')
    reflection.inputs['Roughness'].default_value=.086
    f=N('ShaderNodeFresnel')
    f.inputs[0].default_value=1.43
    L(f.outputs[0],layer.inputs[0])
    L(glass.outputs[0],layer.inputs[1])
    L(reflection.outputs[0],layer.inputs[2])
    L(layer.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    return m


def cucumber(parent):
    peel=mottled(finish('Cucumber • skin','#265720',.27,.38,.19,.26,11),
                 [(.28,'#103D1F'),(.48,'#296523'),(.62,'#53882B'),(.76,'#AABF55')],6.2,(1,1,.16))
    flesh=mottled(finish('Cucumber • cool flesh','#E3F3C0',.216,.56,.61,.14,19,scatter=.073,
                         trans=.19,ior=1.36,coat_rough=.096,sss_tint=(.62,1.,.56)),
                  [(.25,'#A2D071'),(.46,'#D2EFB0'),(.69,'#F1F9D6')],3.3,grain=(.13,.013))
    gel=mottled(finish('Cucumber • seed jelly','#BBDF99',.159,.66,.33,.155,9,trans=.265,
                       ior=1.35,coat_rough=.087,scatter=.071),
                [(.27,'#99C65B'),(.49,'#D0EAA2'),(.72,'#E0F3AA')],4.93,grain=(.19,.011))
    seeds=finish('Cucumber • pips','#F7FBCC',.174,.48,.35,.13,15,trans=.085,var=.092)
    water=dew('Cucumber • condensation','#FAFFEE')
    rng=np.random.default_rng(931)
    a=np.arange(112)*tau/112
    for i in range(6):
        u=(i-2.5)/2.5
        c=root('Cucumber • bias cut',parent,(3.34-.26*u*u+.124*sin(4*i),u*4.74,.24+.015*i),
               .15*u+.061*cos(5*i))
        c.rotation_euler.x=.164+.012*cos(i)
        c.rotation_euler.y=.034*sin(i*5)
        c.scale=(1.23+.035*cos(i),.94,1.)
        r=1.+.015*np.cos(3*a+.36*i)+.008*np.sin(7*a+i*.1)+.005*np.cos(19*a)
        def row(radius,z):
            return np.c_[radius*r*np.cos(a),radius*r*np.sin(a),z+.005*np.cos(6*a+i)]
        grid('Cucumber • peel',c,[row(R,z) for R,z in
             ((1.396,.005),(1.49,0),(1.516,.022),(1.52,.315),(1.512,.339),(1.49,.35),(1.408,.346))],peel)
        grid('Cucumber • knife face',c,[row(R,z) for R,z in
             ((1.411,.008),(1.447,.021),(1.453,.339),(1.443,.352),(1.373,.356),
              (1.18,.355),(.87,.343),(.5,.337),(.06,.327))],flesh,True)
        P,A,D=[],[],[]
        # The three chambers meet at the core. Their scalloped sides contain
        # spokes of small tapered pips at different depths under the juice.
        for j in range(3):
            b=j*tau/3+.31*i+.4
            width=.373+.056*sin(j*5+i)
            rads=1+.07*np.sin(4*a+i+j)+.052*np.sin(8*a+j)-.096*np.cos(3*a)
            def chamber(r,z):
                x=.51+.654*r*rads*np.cos(a)
                y=width*r*rads*np.sin(a)*(1+.31*np.cos(a))
                return np.c_[x*cos(b)-y*sin(b),y*cos(b)+x*sin(b),z+.008*np.sin(5*a+r*4)]
            grid('Cucumber • jelly',c,[chamber(r,z) for r,z in
                 ((.94,.305),(1.,.341),(.92,.361),(.62,.375),(.26,.374),(.01,.366))],gel,True)
            for k in range(7):
                angle=b+(k-3)*.194+rng.uniform(-.081,.081)
                d=rng.uniform(.54,.855)-.041*abs(k-3)
                P.append((d*cos(angle),d*sin(angle),rng.uniform(.348,.369)))
                A.append(Euler((0,rng.uniform(-.085,.123),angle+rng.uniform(-.3,.3))).to_matrix())
                D.append(rng.uniform([.115,.036,.014],[.206,.058,.023]))
        ellipses('Cucumber • pale seeds',c,seeds,P,D,A,n=10,rings=5,bend=.25)
        a0=rng.uniform(-pi,pi,37)
        d=np.sqrt(rng.uniform(0,1.38**2,len(a0)))
        s=.014+.082*rng.random(len(a0))**4
        ellipses('Cucumber • water drops',c,water,np.c_[d*np.cos(a0),d*np.sin(a0),.356+0*d],
                 np.c_[s,s*1.08,s*.64],n=12,rings=6)


def section(i):
    """Origin, yaw, half span, crown and blade spacing for each of seven cuts."""
    k=(i-3)/3
    return (-.09-.54*k*k+.229*sin(i*5), (i-3)*1.44, .036+.058*sin(i*1.86)+.066*k,
            .081*k+.048*sin(i*2.3), 3.44-.94*k*k+.256*sin(i*4),
            2.28-.58*k*k+.115*cos(i*4.77), .626+.036*sin(i*3.8))


def lean(i):
    return .57+.054*cos(i*1.64)


def contour(i,x,u):
    """Drape over the breast. The two cleaver planes lean together. Both
    the skin and the animated dressing are sampled on this same surface."""
    _,_,_,_,W,H,D=section(i)
    arch=1.-.41*x*x-.195*x**4-.099*x+.043*np.cos(5*x+i)
    high=H*arch-.025*u*u+.042*np.sin(6*x+i*2+.71*u)+.014*np.cos(x*19+u*1.73)
    high+=.016*np.sin(4*u+6*x+i)+.008*np.sin(41*x+.57*i+u)*np.sin(5*u+x)
    high+=.107*np.sin(x*9-i)*x**4+.105*np.sin(3*u+i)*x**3
    y=D*u*(1-.081*x*x)+lean(i)*high+.041*np.sin(x*4+i*2)
    return W*x,y,high


def tissues():
    skin=mottled(finish('Chicken • poached skin','#FAE8B9',.213,.59,.72,.084,22,
                        scatter=.035,coat_rough=.128,sss_tint=(1,.86,.62),trans=.145,ior=1.39),
                 [(.18,'#E4B383'),(.39,'#F1DAAC'),(.56,'#FFF0CF'),(.76,'#FFF8E8')],1.56,
                 grain=(.083,.009),detail=3)
    jelly=mottled(finish('Chicken • aspic','#FFEAC4',.176,.31,.25,.035,15,trans=.56,
                         ior=1.355,coat_rough=.124,scatter=.032),
                  [(.22,'#DFB479'),(.47,'#FFE7BA'),(.73,'#FFF5DC')],2.76,(1,1,2))
    meat=finish('Chicken • white meat','#FFF6EA',.197,.48,.56,.145,22,scatter=.041,
                sss_tint=(1,.73,.63),coat_rough=.143)
    # Feather follicles catch a broken reflection around a recessed pore.
    n=skin.node_tree.nodes
    L=skin.node_tree.links.new
    p=n['Principled BSDF']
    vor=n.new('ShaderNodeTexVoronoi')
    # Project onto the skin so follicles have an opening and a pale rim
    # even on the steep part of the breast. Let the coat pool inside each one.
    vor.voronoi_dimensions='2D'
    L(n.new('ShaderNodeTexCoord').outputs['Object'],vor.inputs[0])
    vor.inputs['Scale'].default_value=4.6
    vor.inputs['Randomness'].default_value=.71
    ramp=n.new('ShaderNodeValToRGB')
    e=ramp.color_ramp.elements
    e[0].color=(0,0,0,1)
    e[1].position=.305
    e[1].color=(.48,.48,.48,1)
    e.new(.062).color=(.19,.19,.19,1)
    e.new(.128).color=(.79,.79,.79,1)
    ramp.color_ramp.interpolation='EASE'
    L(vor.outputs[0],ramp.inputs[0])
    bump=n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.41
    bump.inputs['Distance'].default_value=.012
    pore=n.new('ShaderNodeMapRange')
    pore.inputs[1].default_value=.015
    pore.inputs[2].default_value=.103
    pore.inputs[3].default_value=.43
    pore.inputs[4].default_value=0.
    L(vor.outputs[0],pore.inputs[0])
    tint=n.new('ShaderNodeMixRGB')
    L(pore.outputs[0],tint.inputs[0])
    L(p.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
    tint.inputs[2].default_value=K.rgba('#C78F5A')
    L(tint.outputs[0],p.inputs['Base Color'])
    L(ramp.outputs[0],bump.inputs['Height'])
    L(p.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    L(bump.outputs[0],p.inputs['Normal'])
    L(bump.outputs[0],p.inputs['Coat Normal'])

    # The long bundles bend towards the narrow end of the breast. Wrinkle
    # two frequencies in the cut plane, with the occasional deeper split.
    n=meat.node_tree.nodes
    L=meat.node_tree.links.new
    p=n['Principled BSDF']
    co=n.new('ShaderNodeTexCoord').outputs['Object']
    xyz=n.new('ShaderNodeSeparateXYZ')
    L(co,xyz.inputs[0])
    x,y,z=xyz.outputs
    def op(kind,a,b):
        q=n.new('ShaderNodeMath')
        q.operation=kind
        L(a,q.inputs[0])
        if hasattr(b,'links'):
            L(b,q.inputs[1])
        else:
            q.inputs[1].default_value=b
        return q.outputs[0]
    def noise(vec,scale,detail):
        tex=n.new('ShaderNodeTexNoise')
        L(vec,tex.inputs[0])
        tex.inputs['Scale'].default_value=scale
        tex.inputs['Detail'].default_value=detail
        return tex.outputs[0]
    v=n.new('ShaderNodeCombineXYZ')
    height=op('ADD',z,op('MULTIPLY',x,op('ADD',op('MULTIPLY',x,.061),.149)))
    height=op('ADD',height,op('MULTIPLY',noise(co,1.25,2),.117))
    L(op('MULTIPLY',x,.083),v.inputs[0])
    L(op('MULTIPLY',y,.47),v.inputs[1])
    L(height,v.inputs[2])
    muscle=noise(v.outputs[0],3.05,2)
    strand=noise(v.outputs[0],28.1,3.1)
    fib=op('ADD',op('MULTIPLY',muscle,.42),op('MULTIPLY',strand,.58))
    fib=op('ADD',op('MULTIPLY',fib,.84),op('MULTIPLY',noise(co,2.36,4),.16))
    ramp=n.new('ShaderNodeValToRGB')
    e=ramp.color_ramp.elements
    e.remove(e[1])
    for k,(pos,c) in enumerate(((.25,'#AE7561'),(.342,'#E4BAA8'),(.444,'#F2D9C9'),
                                 (.52,'#FFF2EB'),(.664,'#FFFAF4'))):
        el=e.new(pos) if k else e[0]
        el.position,el.color=pos,K.rgba(c)
    L(fib,ramp.inputs[0])
    L(ramp.outputs[0],p.inputs['Base Color'])
    b=n.new('ShaderNodeBump')
    b.inputs['Strength'].default_value=.57
    b.inputs['Distance'].default_value=.019
    L(fib,b.inputs['Height'])
    L(p.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
    L(b.outputs[0],p.inputs['Normal'])
    L(b.outputs[0],p.inputs['Coat Normal'])
    from models.jasmine import tabletop
    tabletop(skin,'#FFE9BF',.079,.146)
    tabletop(jelly,'#E4C289',.095,.121)
    tabletop(meat,'#FFEFE3',.046,.23)
    return meat,jelly,skin


def blade(i,x,u,h):
    """Profile of the meat at relative height h. A slight seam separates
    the tenderloin from the larger muscle above the rib."""
    W=section(i)[4]
    _,y,z=contour(i,x,u)
    bottom=-.475+.184*x*x+.176*x**3+.047*np.sin(11*x+i)+.021*np.cos(x*29+u)
    thick=.159+.042*np.sin(6*x+i)+.024*np.cos(11*x+2*u+i)
    high=bottom+(z-thick-bottom)*h
    seam=.296+.07*np.cos(3*x+i)-.141*x
    relief=.041*np.sin(h*12+3*x+i)*np.sin(h*pi)+.02*np.cos(18*h+4*x+i)
    relief-=.178*np.exp(-((h-seam)/.031)**2)*np.maximum(0,1.-.92*x*x)
    relief+=.058*np.sin(h*17+3*x+i)*np.sin(h*pi)**2
    relief+=.048*np.cos(11*x-i)*np.exp(-((h-.12)/.113)**2)
    high+=(.033*np.cos(38*x+3*u+i)+.013*np.sin(64*x+4*i))*(1-h)**7
    relief+=.02*np.sin(23*x+13*h)*np.cos(7*x-28*h)
    y+=lean(i)*(high-z)+u*relief
    return W*x,y,high


def rib(slice_,i):
    """A small section of the rib at the bottom of the first two cuts."""
    bone=mottled(finish('Chicken • rib','#E4C1A1',.32,.38,.29,.27,14),
                 [(.24,'#C98D72'),(.55,'#EFD3B7'),(.72,'#FFEFCA')],8)
    marrow=mottled(finish('Chicken • marrow','#955144',.34,.27,.19,.35,18),
                   [(.3,'#764331'),(.55,'#AD7963'),(.67,'#D0937F')],9,grain=(.38,.024))
    a=np.arange(48)*tau/48
    def ring_at(r,d):
        size=r*(1+.105*np.sin(3*a+.7)+.069*np.cos(5*a+i)+.035*np.sin(11*a))
        x=-.59+.146*np.cos(a)*size
        X,Y,Z=blade(i,x,-1.,.145+.093*np.sin(a)*size)
        return np.c_[X,Y-d,Z]
    grid('Chicken • ivory rib',slice_,[ring_at(r,d) for r,d in
         ((.8,-.18),(1.13,-.009),(1.,.046),(.9,.054),(.65,.056),(.6,.037),(.55,-.01))],bone)
    grid('Chicken • cleaved rib',slice_,[ring_at(r,d) for r,d in
         ((.72,.023),(.5,.045),(.19,.027),(.01,.029))],marrow,True)


def juices(piece,i,meat):
    """Stock along the knife marks and small tears in the bottom edge."""
    rng=np.random.default_rng(i+1389)
    wet=dew('Chicken • beads of stock','#FFF8E8')
    n=65 if not i else 31
    x=rng.uniform(-.84,.82,n)
    h=rng.uniform(.071,.96,n)
    X,Y,Z=blade(i,x,-1.,h)
    size=.011+.044*rng.random(n)**3
    ellipses('Chicken • juice',piece,wet,np.c_[X,Y+.003,Z],
             np.c_[size*1.35,size*.58,size*.84],n=9,rings=5)
    # Short shreds curve away from the cut. Vary the length, with both
    # ends still seated in the meat except at the bottom of the slice.
    for j in range(14 if i==0 else 4):
        x0=rng.uniform(-.38,.85)
        h0=rng.uniform(.012,.26)
        t=np.linspace(-1,1,14)[:,None]
        a=np.arange(6)*tau/6
        x=x0+t*rng.uniform(.034,.142)
        h=h0-t*rng.uniform(.013,.073)+.014*np.sin(t*2+j)
        X,Y,Z=blade(i,x,-1.,h)
        r=rng.uniform(.009,.024)*np.sqrt(1.-t**2)
        y=Y+.013-.042*(1-t*t)
        grid('Chicken • torn fibre',piece,np.stack((X+0*a,y+r*np.cos(a),Z+r*np.sin(a)),-1),meat,True)


def cuts(parent):
    meat,jelly,skin=tissues()
    for i in range(7):
        X,Y,Z,yaw,W,H,D=section(i)
        piece=tag(root('Chicken • cut %02d'%(i+1),parent,(X,Y,Z),yaw),'cut'+str(i))
        # Rings run across the cut, perpendicular to the blade. Close the
        # tips separately to keep the vertical knife edge crisp.
        x=np.linspace(-1,1,116)[:,None]
        v=np.linspace(.034,.97,43)
        h=np.r_[v[::-1],.011,0,.001,.009,v,.991,1.,1.,.99]
        u=np.r_[-np.ones_like(v),-.91,-.68,.72,.92,np.ones_like(v),.92,.73,-.67,-.94]
        end=1-.39*x**8-.022*x**2
        xx=x*(.99-.291*(h-.51)**2+.039*np.sin(8*h+i+u)*x**4-.041*x**6*u**4+.012*np.sin(24*h+i)*x**6)
        flesh=np.stack(blade(i,xx,u*end,h),-1)
        grid('Chicken • cleaver face',piece,flesh,meat,True)
        if i in (0,1):
            rib(piece,i)
        juices(piece,i,meat)
        # Translucent jelly follows the irregular fat line. Skin extends
        # past it at alternating ends, turning down over the meat.
        for fat in (True,False):
            x=np.linspace(-1,1,127)[:,None]
            u=np.r_[np.linspace(-.96,.96,13),1.,1.012,1.,np.linspace(.96,-.96,26),-1.,-1.012,-1.]
            h=np.r_[np.zeros(13),.08,.45,.87,np.ones(26),.87,.45,.08]
            xx=x*(.926 if fat else .948)+(.022 if fat else .036)*x**6*np.sin(i*2.7+2*u)+.033*x**6*cos(i*2.3)-.059*x**7*u**4
            uu=u*(1-.131*x**8)
            if not fat:
                uu+=.021*np.sin(6*x+i)+.014*np.sin(23*x+u+i)+.008*np.sin(56*x+u)
            px,py,pz=contour(i,xx,uu)
            depth=.069+.014*np.sin(7*x+i+.6*u)
            delta=-depth-(1-h)*(.12+.038*np.sin(6*x+i)+.029*np.cos(11*x+2*u+i)) if fat else -(1-h)*depth
            delta-=.051*x**8*(1-.68*np.sin(i+u)) if not fat else 0.
            grid('Chicken • '+('jelly' if fat else 'poached skin'),piece,
                 np.stack((px,py+lean(i)*delta,pz+delta),-1),jelly if fat else skin,True)


def coriander(parent):
    rng=np.random.default_rng(990)
    leaves=[mottled(finish('Coriander • leaflet '+str(i),c,.41,.25,.25,.074,18),
                    [(.22,'#28551A'),(.5,c),(.76,'#98CB36')],4) for i,c in enumerate(('#38851F','#59A425','#23721C'))]
    midrib=finish('Coriander • rib','#86BA33',.42,.27,.19)
    for i,(a,length,z) in enumerate(((2.72,1.65,2.46),(.83,1.97,2.72),(1.59,2.13,2.73),(-1.57,1.35,2.43))):
        x,y=-1.71,1.84
        b=(x+length*cos(a)*.5,y+length*sin(a)*.5,z)
        place(K.tube([(x-.85,y+1.6,2.01),(x-.16,y+.54,2.53),(x,y,z-.05),b],.033,midrib,name='Coriander • stem'),parent)
        for j in range(-1,2):
            angle=a+j*.88
            l=(1.48 if j==0 else 1.08)*rng.uniform(.76,1.17)
            leaf=root('Coriander • fan',parent,b,angle)
            leaf.rotation_euler.y=rng.uniform(-.30,.30)
            leaf.rotation_euler.x=rng.uniform(-.32,.45)
            v=np.linspace(.015,.993,40)[:,None]
            u=np.linspace(-1.,1.,17)[None,:]
            width=(np.sin(v*pi)**.53)*(.19+.49*v)*(.83+.17*np.sin(v*35+.4))
            xx=l*(v-.113*u*u*v+.061*v**4*np.cos(12*u))
            yy=l*width*u
            zz=l*(.14*np.sin(v*pi)-.10*v**3+.108*abs(u)*np.sin(v*pi)+.027*np.sin(v*16+2*u))
            grid('Coriander • scalloped blade',leaf,np.stack((xx,yy,zz),-1)[:,::-1],leaves[(i+j)%3],loop=False)
            place(K.tube([(float(x),0,float(z)+.007) for x,z in zip(xx[:-3:4,8],zz[:-3:4,8])],
                         .013,midrib,name='Coriander • midrib'),leaf)


def dressing(kind='pour'):
    """A thick spoonful, a shallow pool and a film on the skin have very
    different optical depths. Let the colour underneath show through."""
    name='Dressing • '+kind
    if kind=='pour':
        return finish(name,'#B46928',.074,.54,trans=.845,ior=1.343,coat_rough=.048)
    pool=kind=='pool'
    m=finish(name,'#98572E' if pool else '#915129',.085,.52,trans=.21,ior=1.36,
             coat_rough=.053,bump=.016,freq=6)
    tree=m.node_tree
    if tree.nodes.get('Clear stock'):
        return m
    N,L=tree.nodes.new,tree.links.new
    clear=N('ShaderNodeBsdfTransparent')
    clear.name='Clear stock'
    clear.inputs[0].default_value=K.rgba('#E7B477' if pool else '#F2D3A2')
    mix=N('ShaderNodeMixShader')
    mix.inputs[0].default_value=.61 if pool else .83
    L(tree.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
    L(clear.outputs[0],mix.inputs[2])
    result=mix.outputs[0]
    if not pool:
        # Runnels thin from the edges inward. Density is stored with the
        # live mesh so the wet trail can recede without a material jump.
        attr=N('ShaderNodeAttribute')
        attr.attribute_name='stock'
        sheen=N('ShaderNodeMixShader')
        L(attr.outputs['Fac'],sheen.inputs[0])
        L(N('ShaderNodeBsdfTransparent').outputs[0],sheen.inputs[1])
        L(result,sheen.inputs[2])
        result=sheen.outputs[0]
    L(result,tree.nodes['Material Output'].inputs['Surface'])
    return m


def sauce_pool(group):
    rng=np.random.default_rng(251)
    m=dressing('pool')
    a=np.arange(216)*tau/216
    def layer(r,z):
        wobble=1+.054*np.sin(5*a+.4)+.031*np.cos(9*a)+.009*np.cos(19*a)
        return np.c_[r*4.50*wobble*np.cos(a)+.24,r*6.48*wobble*np.sin(a)-.14,z+0*a]
    grid('Dressing • shallow pool',group,[layer(r,z) for r,z in
        ((.86,.002),(.991,.005),(1,.011),(.995,.046),(.978,.057),(.83,.059),(.5,.059),(.015,.059))],m,True)
    oil=finish('Dressing • sesame oil','#F6C05B',.063,.49,.048,.012,7,trans=.74,ior=1.41,coat_rough=.054)
    a=rng.uniform(0,tau,167)
    r=rng.uniform(.74,.99,len(a))
    size=.009+.142*rng.random(len(a))**4
    P=layer(r,.057)
    ellipses('Dressing • sesame oil',group,oil,P,np.c_[size,size*1.08,size*.164],n=12)
    drips=np.array([(.84,-6.41,.009),(-1.12,-6.62,.011),(-.93,-6.81,.009),
                    (-2.07,-6.15,.013),(-2.21,-6.09,.009),(1.33,-6.73,.012)])
    s=np.array([.112,.087,.034,.095,.034,.056])
    ellipses('Dressing • spatter',group,m,drips,np.c_[s*1.19,s,s*.31],n=14,rings=6)


def condiments():
    white=finish('Condiments • white melamine',WHITE,.26,.36,.1)
    chilli=mottled(finish('Chilli • garlic and lime','#FA3616',.23,.31,.15,.29,9),
                    [(.28,'#931202'),(.49,'#CD2402'),(.66,'#FE5103')],4.,grain=(.21,.036))
    ginger=mottled(finish('Ginger • crushed','#E7BA4C',.36,.24,.3,.39,11),
                    [(.29,'#B09733'),(.49,'#ECD879'),(.64,'#FFF2B1')],5.,grain=(.48,.06))
    soy=finish('Soy • thick black','#230E0A',.13,.47,.14,.011,6,coat_rough=.05)
    garlic=finish('Chilli • garlic pulp','#FFD191',.28,.45,.26,.15,16,var=.39)
    seeds=finish('Chilli • seeds','#FFDD88',.18,.51,.36,.071,14,var=.23)
    green=finish('Ginger • scallion','#669A2F',.26,.41,.35,.12,15,var=.52)
    rng=np.random.default_rng(942)
    for i,(x,y,m,title) in enumerate(((-12.22,9.35,chilli,'Chilli'),(-7.81,13.74,soy,'Black soy'),(-2.17,15.67,ginger,'Ginger'))):
        cup=root(title+' • dip',xyz=(x,y,.405))
        profile=[(0,.05),(1.7,.05),(1.78,0),(1.93,0),(2.05,.16),(2.53,1.44),(2.77,1.72),
                 (2.78,1.81),(2.73,1.88),(2.59,1.88),(2.53,1.83),(2.32,1.51),(1.93,.54),(1.76,.35),(0,.35)]
        place(K.lathe(profile,white,96,name=title+' • melamine bowl'),cup)
        place(K.lathe([(0,.33),(1.85,.33),(2.29,1.397),(2.28,1.45),(2.19,1.39),(1.95,1.37),(0,1.37)],
                      m,96,name=title+' • sauce'),cup)
        if i!=1:
            n=162 if i==0 else 744
            a=rng.uniform(0,tau,n)
            r=np.sqrt(rng.random(n))*2.14
            size=rng.uniform(.02,.066 if i==0 else .159,n)
            z=1.375+rng.uniform(-.042,.014,n)+(i==2)*.55*np.maximum(0,1-r/2.13)**1.37
            ellipses(title+' • chopped aromatics',cup,garlic if i==0 else ginger,
                     np.c_[r*np.cos(a),r*np.sin(a),z],np.c_[size,size*.72,size*.52],
                     [Euler(tuple(rng.uniform(-.38,.38,2))+(b,)).to_matrix() for b in a],n=6,rings=4,power=.64)
            count=29 if i==0 else 89
            side=.072 if i==0 else .108
            ellipses(title+' • '+('seeds' if i==0 else 'scallion'),cup,seeds if i==0 else green,
                     np.c_[r*np.cos(a),r*np.sin(a),z][:count]+[0,0,.024 if i==0 else .075],
                     rng.uniform([.84*side,.5*side,.21*side],[side*1.46,side,side*(.42 if i==0 else .71)],(count,3)),
                     [Euler(tuple(rng.uniform(-.58,.58,2))+(b,)).to_matrix() for b in a[:count]],
                     n=8,rings=4,power=.82 if i==0 else .39)


def broth():
    soup=tag(root('Soup • clear stock',xyz=SOUP),'soup')
    white=finish('Soup • white melamine',WHITE,.23,.41,.16)
    place(K.lathe([(0,.24),(2.38,.22),(2.5,.07),(2.58,0),(2.82,0),(2.96,.15),(3.02,.35),(3.47,.5),
                   (4.14,1.24),(4.76,2.43),(5.12,3.72),(5.25,4.71),(5.24,4.88),(5.14,4.97),
                   (5.02,4.98),(4.92,4.89),(4.88,4.29),(4.72,3.31),(4.27,1.99),(3.68,1.18),
                   (3.09,.76),(2.43,.6),(0,.6)],white,144,name='Soup • bowl'),soup)
    soup_mat=finish('Soup • consommé','#FFDB8D',.087,.24,.038,.015,9,trans=.81,ior=1.337,coat_rough=.06)
    place(K.lathe([(0,.57),(2.7,.57),(3.78,1.16),(4.39,2.04),(4.84,3.52),(4.90,4.22),
                   (4.78,4.14),(4.64,4.12),(0,4.12)],soup_mat,144,name='Soup • broth'),soup)
    onion=[finish('Spring onion • leaf '+str(i),c,.36,.31,.27,.06,13) for i,c in enumerate(('#4B9A1F','#96C53F','#36751C'))]
    rng=np.random.default_rng(610)
    for i in range(17):
        r=rng.uniform(.132,.248)
        a=rng.uniform(0,tau)
        rad=rng.uniform(.41,3.88)
        o=place(K.lathe([(.61*r,0),(.92*r,0),(r,.019),(r,.17),(.94*r,.204),(.73*r,.204),(.62*r,.17)],
                        onion[i%3],24,loc=(rad*cos(a),rad*sin(a),4.06),name='Soup • spring onion'),soup)
        o.rotation_euler=(rng.uniform(-.42,.44),rng.uniform(-.13,.39),a)
        o.scale=(1.29,1.,rng.uniform(.63,1.22))
    oil=finish('Stock • chicken fat','#FFE487',.082,.67,.075,.015,5,trans=.78,ior=1.46,coat_rough=.048)
    # Flat floating lenses with steep contact angles and little satellites.
    centres=[]
    for _ in range(540):
        a=rng.uniform(0,tau)
        d=np.sqrt(rng.random())*4.63
        x,y=d*cos(a),d*sin(a)
        s=min(.019+.373*rng.random()**6,4.73-d)
        if all((x-X)**2+(y-Y)**2>(s+S+.013)**2 for X,Y,S in centres):
            centres.append((x,y,s))
    x,y,s=np.asarray(centres).T
    ellipses('Soup • fat eyes',soup,oil,np.c_[x,y,4.118+0*x],np.c_[s,s,s*.19],n=14,rings=6,power=.84)


def spoon(parent,m):
    spoon=root('Chinese soup spoon',parent)
    a=np.arange(76)*tau/76
    rows=[np.c_[1.88*r*np.cos(a)*(1.-.26*np.sin(a)),r*2.73*np.sin(a),z+.22*r*np.sin(a)] for r,z in
          ((.02,0),(.45,.024),(.65,.17),(.8,.42),(.97,1.23),(1.,1.39),(.99,1.48),(.95,1.52),
           (.913,1.47),(.874,1.32),(.736,.622),(.60,.413),(.44,.32),(.01,.29))]
    grid('Spoon • bowl',spoon,rows,m,True)
    sections=[(1.69,1.4,.78),(2.12,1.61,.84),(2.47,1.65,.86),(3.39,1.92,.8),
              (5.76,2.31,.74),(9.1,2.75,.91),(10.03,2.8,.94),(10.46,2.81,.77),(10.83,2.78,.36),(10.89,2.74,.01)]
    handle=[[ (w*cos(t),y,z-.15*sin(t)+.08*cos(t)**2) for t in np.arange(28)*tau/28] for y,z,w in sections]
    K.subsurf(grid('Spoon • handle',spoon,handle,m,True),2)
    return spoon


def utensils():
    pair=root('Hawker • chopsticks',xyz=(13.97,-10.93,.69),turn=-.016)
    sticks=finish('Chopsticks • oxblood','#732312',.24,.52,bump=.025,freq=19)
    for side in (-1,1):
        stick=place(K.lathe([(0,0),(.122,0),(.15,.042),(.184,4.11),(.282,19.96),(.283,21.16),(.22,21.25),(0,21.25)],
                            sticks,36,name='Hawker • chopstick'),pair,(side*.44,0,-.13))
        stick.rotation_euler=(-pi/2+.006,0,-side*.008)
    m=finish('Spoon • red melamine','#C31A11',.237,.41,.115)
    sp=spoon(None,m)
    sp.location=(-13.61,-6.71,.487)
    sp.rotation_euler=(-.137,.064,-.003)


def build():
    height=table()
    fragrant_rice()
    bed=root('Chicken • bed',xyz=(CHICKEN[0],CHICKEN[1],height),turn=TURN)
    sauce_pool(bed)
    cucumber(bed)
    fan=tag(root('Chicken • fanned breast',xyz=CHICKEN,turn=TURN),'fan')
    cuts(fan)
    coriander(tag(root('Coriander • sprig',fan),'sprig'))
    condiments()
    broth()
    utensils()
    return K.alive()
