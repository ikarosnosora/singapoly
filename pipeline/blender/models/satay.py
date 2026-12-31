"""Ten chicken satays. +X along each bamboo stick towards the diner.
The top stick rotates about the end held in the hand over two beats.
"""
from math import tau
import numpy as np
from numpy import sin, cos, pi, exp
from fx import food as F
from fx.food_1 import (K, base, batch, spice, surface, pillow,
                       wrinkle, beads, uv_finish, xyz, ramp, smooth, tint, mix, spow)


def leaf_height(x,y):
    d=np.hypot(x,y)
    t=(y-.196*sin(.49*x)-.014*x)/8.88
    return (.757+.933*smooth(7.25,11.6,d)+.085*sin(x*.76+y*.37)
            +.092*smooth(8.1,10.9,d)*cos(3.3*y)+.015*cos(27*t*pi)+.12*exp(-((x+6)/.29)**2))


def leaf(root):
    """Cut lamina, ribbed across a long midvein, following the melamine rim."""
    m=spice('Banana leaf • satin',['#6c8b45','#d0e485','#fbffc9'],.89,.17,.365,.25,.12,stretch=(1,17,1))
    t=np.linspace(-1,1,231)[:,None]
    a=np.arange(148)[None,:]*tau/148
    y=8.88*t
    r=np.minimum(9.93,np.sqrt(11.31**2-y*y))
    x=r*spow(cos(a),.63)
    y=y+.196*sin(.49*x)+.014*x
    x=x*(1-.085*exp(-((t-.61)/.022)**2)*smooth(6,10,x)
          -.054*exp(-((t+.45)/.015)**2)*smooth(7,9,-x))
    z=leaf_height(x,y)+.038*spow(sin(a),.35)
    c=ramp(.43+.14*cos(y*14-x*.23)+.13*sin(x*.46)+.098*cos(26*y),
           (.1,'#184e1d'),(.46,'#377530'),(.74,'#63973b'),(1,'#aabe58'))
    c=mix(c,tint('#afc853'),.9*exp(-((x+6)/.25)**2))
    # Increasing azimuth travels from +X towards +Z, so rows run towards -Y.
    surface(root,'Banana leaf • trimmed',xyz(x,y,z)[::-1],m,c[::-1])
    # Caramel crumbs and oil left by the hot skewers on the waxy leaf.
    oil=F.finish('Satay • spiced drippings','#bb5307',.17,.51,trans=.39)
    burnt=spice('Satay • crumbs',['#1c0905','#752509','#b14b0e'],13,.29,.4)
    rng=np.random.default_rng(1401)
    drops,crumbs=[],[]
    for i in range(95):
        if i<52:
            x,y=rng.normal(3.62,.93),rng.uniform(-6.18,2.57)
        else:
            x,y=rng.uniform(-5.3,3.53),rng.normal(-6.71,.37)
        z=leaf_height(x,y)+.034
        r=rng.uniform(.011,.091)
        drops.append(((x,y,z),(r*2.23,r*1.51,r*.23),(0,0,i)))
        if i%3:
            crumbs.append(((x,y,z+.017),(r*1.22,r*.91,r*.64),(0,.28,i)))
    batch(root,'Leaf • beads of oil',oil,drops,8,4)
    batch(root,'Leaf • fallen spices',burnt,crumbs,7,4,.59)


def stick(parent,bamboo):
    x=np.linspace(-5.32,14.48,72)[:,None]
    a=np.arange(12)[None,:]*tau/12
    r=.104*np.interp(x,[-5.32,-4.68,14.39,14.48],[.063,1,1,.92])
    p=xyz(x-14.48,r*cos(a),r*sin(a))
    tone=.53+.16*sin(7*x+sin(4*a))+.15*cos(2.4*x+a)+.027*sin(7*a)
    c=ramp(tone,(.18,'#552006'),(.32,'#9a4110'),(.44,'#e28b1c'),(.63,'#f8c355'))
    c=mix(c,tint('#ffe3a5'),smooth(3.24,7.68,x+.21*sin(4*a)))
    surface(parent,'Bamboo • singed stick',p,bamboo,c)


def chicken(parent,rng,index,mat,fat,study):
    # Four folded morsels, dark sugar blisters along creases and exposed lips.
    P=np.r_[-5.18,[-3.11,-1.09,1.14]+rng.uniform(-.33,.33,3),rng.uniform(2.71,3.62)]
    points=[]
    for j,(lo,hi) in enumerate(zip(P,P[1:])):
        half=(hi-lo)*.5
        w=rng.uniform(.673,.971)
        h=rng.uniform(.47,.71)
        u=np.linspace(-1.557,1.557,41)[:,None]
        a=tau*np.arange(48)[None,:]/48
        x=spow(sin(u),.62)
        d=cos(u)**.57
        phase=rng.uniform(-3,3)
        folds=.212*cos(3*a+2*u+phase)+.104*sin(6*a-3*u)+.096*cos(9*u-3*a+phase)
        y=w*d*spow(cos(a),.74)*(1+folds)+.13*sin(3*x+phase)
        z=h*d*spow(sin(a),.74)*(1+folds)+.104*cos(x*4+phase)+.107*y*sin(phase)
        x=x*(half+.17)+.135*cos(2*a+phase)*d
        p=wrinkle(wrinkle(xyz(x,y,z),phase,.102,6),j,.053,16)
        p=wrinkle(p,phase,.032,28)
        p[:,:,1]+=.108*sin(phase*4+2*x)
        p[:,:,2]+=.093*x*cos(phase*2.2)
        x,y,z=p.transpose(2,0,1)
        fire=(.35*abs(x)/half+.31*abs(y)/w+.135*sin(4*x+phase)*sin(y*3-z*6)+
              .103*cos(6*y+phase+z*4)+.058*sin(11*z-9*x)*cos(11*y+phase)+.31*folds)
        fire+=.115*cos(index*4+2*j)+(.181 if study==3 else .146 if study==4 else .139)
        high=abs(y)/w+.48*abs(z)/h
        fire+=.212*smooth(.95,1.38,high)+.142*exp(-((x-.43*sin(phase))/.17)**2)
        fire+=.1*np.sin(14*x-13*y)*cos(17*z-8*y)+.05*sin(30*z+phase)*sin(28*y)
        c=ramp(fire,(0,'#ffcc5a'),(.23,'#f69927'),(.42,'#df7c1b'),(.56,'#b65710'),
               (.68,'#922e0a'),(.777,'#4b1608'),(.824,'#2b0d04'),(.912,'#110908'))
        p[:,:,0]+=(lo+hi)*.5-14.48
        p[:,:,1]+=rng.uniform(-.082,.082)
        p[:,:,2]+=rng.uniform(-.058,.058)
        surface(parent,'Satay • caramelised fold',p,mat,c)
        for k in range(23):
            q=p[rng.integers(4,37),rng.integers(1,24)]
            b=rng.uniform(.017,.055)
            points.append((q,(b*1.31,b,b*.74),(0,phase,k)))
    batch(parent,'Satay • rendered fat',fat,points,7,4,.88)


def grill(root,rng,study):
    meat=spice('Satay • palm sugar and turmeric',['#6d3010','#bc6117','#ffe2ac','#fff4d9','#fffaf0'],
               8.93,.53,.351,.39,.09,stretch=(1.2,2.69,1.45),coat_rough=.205)
    bamboo=spice('Bamboo • fine fibres',['#bb884f','#fffafa','#fffde7'],3.1,.08,.54,.12,.19,stretch=(.14,4,4))
    fat=F.finish('Satay • glints of fat','#f39c35',.158,.53,.14,trans=.47)
    rows=[(-5.87,1.61,-.126),(-4.14,1.57,-.069),(-2.53,1.54,-.02),(-.88,1.49,.027),
          (.8,1.46,.066),(2.43,1.53,.112),(-4.95,2.71,-.039),(-3.26,2.67,.013),
          (.07,2.66,.11),(-1.58,3.39,.039)]
    for i,(y,z,yaw) in enumerate(rows):
        x=rng.uniform(-.77,.97)-(.48 if i==5 else 0)
        angle=yaw+rng.uniform(-.018,.018)
        pitch=(z-1.97)/12 if i<6 else (z-2.16)/13
        v=xyz(cos(angle)*cos(pitch),sin(angle)*cos(pitch),-sin(pitch))
        pivot=np.array([x,y,z])+14.48*v
        g=F.root(f'Satay • {i+1:02}',root,tuple(pivot),angle)
        g.rotation_euler.y=pitch
        g['skewer']=i+1
        stick(g,bamboo)
        chicken(g,rng,i,meat,fat,study)
        if i==9:
            g['piece_part']='lift'
            g['rest']=tuple(pivot)
            g['angles']=(pitch,angle)


def dip(root,rng,bowl,study):
    dish=F.root('Satay • kuah kacang',root,(-2.41,6.42,.806))
    profile=[(0,.145),(1.91,.145),(1.97,0),(2.13,0),(2.22,.14),(2.3,.33),(2.62,.85),
             (2.89,1.59),(3.15,2.72),(3.17,2.86),(3.11,2.94),(3.02,2.94),(2.96,2.85),
             (2.89,2.44),(2.53,1.17),(2.02,.58),(1.66,.46),(0,.46)]
    F.place(K.lathe(profile,bowl,132,name='Dip • hawker saucer',sm=60),dish)
    kuah=spice('Kuah • ground peanuts',['#742004','#ae4105','#cd5a0d','#ec8622','#fac052'],
               4.59,.36,.31,.53,.098)
    oil=F.finish('Kuah • peanut oil','#ffcb6a',.148,.53,trans=.92,ior=1.409)
    a=np.arange(116)[None,:]*tau/116
    d=np.r_[.02,.69,.86,.971,1,.99,np.linspace(.96,.01,42)][:,None]
    x,y=2.856*d*cos(a),2.856*d*sin(a)
    z=2.363+.053*sin(6*x+cos(y*7))*cos(7*y)+.036*cos(13*y-x)*sin(11*x)+.083*exp(-2*d)
    z[:6]=np.array([.45,.51,1.24,1.93,2.411,2.373])[:,None]
    surface(dish,'Dip • ground paste',xyz(x,y,z),kuah)
    F.place(K.lathe([(0,2.32),(2.84,2.32),(2.88,2.436),(2.74,2.415),(0,2.417)],
                    oil,144,name='Dip • floating oil film'),dish).visible_shadow=False
    beads(dish,rng,F.finish('Kuah • chilli oil','#d63d05',.14,.68,trans=.38),2.42,2.833,251,'Dip • oil',1.64)
    nut=spice('Kuah • roasted nuts',['#96350b','#ea8520','#ffbc49','#ffe39a'],7,.2,.279,.49,.096)
    data=[]
    for i in range(285 if study!=1 else 114):
        t=rng.uniform(0,tau)
        d=2.72*rng.random()**.56
        b=rng.uniform(.026,.124)
        data.append(((d*cos(t),d*sin(t),2.378+.088*exp(-d)+rng.uniform(-.054,.046)),
                     (b*1.41,b,b*.72),(t,i,d)))
    batch(dish,'Dip • coarse peanut bits',nut,data,8,5,.69)


def ketupat(root,rng):
    rice=spice('Ketupat • compressed rice',['#cebd8c','#f8edcb','#fffbea','#fffdf4'],5,.227,.425,.14,.392,scatter=.082)
    grain=F.finish('Ketupat • grains','#fffade',.365,.18,.4,scatter=.065)
    for i,(x,y,z,a,b) in enumerate([(2.13,5.83,2.01,.17,.03),(4.73,5.25,1.99,-.18,-.05),
                                 (7.58,5.67,2.43,.33,-.176),(4.84,7.89,2.26,.37,.21),(3.79,5.94,4.13,.68,.11)]):
        g=F.root('Ketupat • cut cube',root,(x,y,z),a)
        g.rotation_euler.y=b
        p=wrinkle(pillow((1.23,1.21,1.08),.248,48,28),i,.046,9)
        surface(g,'Ketupat • pressed cake',p,rice)
        data=[]
        for j in range(139):
            axis=rng.integers(3)
            u=rng.uniform(-1,1,3)
            u[axis]=rng.choice((-1,1))
            q=u/np.sum(abs(u)**8)**.125
            v=q*(1.204,1.174,1.034)
            t=rng.uniform(0,tau)
            data.append((v,(rng.uniform(.12,.213),.071,.056),
                         [(t,pi*.5,.02),(.01,t,0),(0,0,t)][axis]))
        batch(g,'Ketupat • broken grains',grain,data,7,4,.83)


def pickle(root,rng):
    skin=spice('Cucumber • striped rind',['#0e461c','#236526','#91bf55'],7,.144,.343,.46,.075,stretch=(1,1,.24))
    seed=F.finish('Cucumber • seeds','#fbffce',.18,.62,.35)
    flesh=spice('Cucumber • cut',['#b8dc78','#e4efa0','#fcffe2'],3.73,.098,.276,.46,.34)
    for i,(x,y,z,a,b) in enumerate([(-7.1,-4.64,1.45,.7,.22),(-7.74,-2.55,1.62,-.48,-.21),
                                   (-8.14,.03,1.61,.38,.1),(-7.42,2.28,1.67,1.01,.14),
                                   (-7.27,-1.19,2.69,-1.3,.46),(-7.34,1.29,2.83,.2,-.25)]):
        g=F.root('Cucumber • cut on bias',root,(x,y,z),a)
        g.rotation_euler.x=b
        u=np.linspace(0,pi,39)
        contour=xyz(1.61*cos(u),1.71*sin(u)-.71,0)
        q=np.array([contour*[r,r,1]+(0,0,h) for r,h in
                    [(.94,-.561),(1,-.496),(1,.471),(.96,.531),(.91,.55)]])
        o=surface(g,'Cucumber • half moon',q,flesh)
        o.data.materials.append(skin)
        for face in o.data.polygons:
            if face.index<(len(q)-1)*len(u) and face.index%len(u)!=len(u)-1:
                face.material_index=1
            else:
                face.use_smooth=False
        data=[]
        for k in range(8):
            t=.22+k*.38
            data.append(((.74*cos(t),-.57+.66*sin(t),.553),(.187,.087,.023),(0,0,t)))
        batch(g,'Cucumber • wet seeds',seed,data,10,5)
    onion=spice('Onion • red layers',['#e5b6bc','#fff4f1','#fffdf6'],4,.05,.294,.39,.217)
    for i,(x,y,z,a) in enumerate([(-6.39,4.58,1.74,.5),(-8.34,4.35,1.74,2.85),
                                 (-6.88,6.18,1.91,-1.2),(-6.16,3.19,2.89,.89),
                                 (-6.21,-3.37,2.69,-.44),(-7.52,-4.24,2.83,2.12)]):
        g=F.root('Onion • wedge',root,(x,y,z),a)
        g.rotation_euler.x=.61*cos(a)
        for j in range(4):
            t=np.linspace(-1,1,23)[:,None]
            u=np.arange(24)[None,:]*tau/24
            x=t*(1.03-.07*j)
            z=.781*(1-.18*t*t)*spow(sin(u),.51)
            y=.635-.285*j-.31*t*t-.58*z*z+.162*spow(cos(u),.72)+.066*cos(t*3+j*2)
            c=mix(tint('#fffcf3'),tint('#9a1857' if not j else '#ce699d'),smooth(.26,.99,cos(u))+.0*z)
            surface(g,'Onion • separated lamina',xyz(x,y,z),onion,c)


def build(study=0):
    root=base('Satay • ten sticks')
    melamine=F.finish('Satay • hawker ivory','#fff9e8',.26,.36)
    rim=F.finish('Satay • jade','#147568',.25,.31)
    F.plate(root,'Satay • melamine',12,melamine,1.56,rim)
    board=F.root('Satay • platter',root,(0,0,0),-.64)
    leaf(board)
    grill(board,np.random.default_rng(714),study)
    dip(board,np.random.default_rng(88),melamine,study)
    ketupat(board,np.random.default_rng(66))
    pickle(board,np.random.default_rng(218))
    return uv_finish(root)


def move(root,t):
    o=next(o for o in root.children_recursive if o.get('piece_part')=='lift')
    pitch,yaw=o['angles']
    rise=smooth(.18,1.89,t)
    o.location=np.array(o['rest'])+np.array([1.34,-.34,5.32])*rise
    o.rotation_euler=(.18*rise,pitch-.085*rise,yaw+.079*rise)

