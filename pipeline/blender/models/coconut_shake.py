"""Coconut shake, 24 cm per board unit. The cup and the fruit share a ground
point. Study photographs in refs/claude/coconut_shake, particularly the
smooth lower band on the original drink and the whipped top at Coco.Cado.
"""
import numpy as np
from numpy import pi, sin, cos, exp, sqrt
from fx import food as F, food_2 as G
from fx.food_2 import TAU, xyz, smooth, fractal, tint, ramp, mix
import kit as K

CUP=(-3.38,1.52,0)
NUT=(4.59,-4.26,5.16)
SLOPE=.086
TOP=16.08


def radius(z):
    return 3.245+z*SLOPE


def wall(z,a,offset=0):
    r=radius(z)+offset
    return xyz(r*cos(a),r*sin(a),z)


def water():
    return F.finish('Shake • cold water','#F3FDFF',.052,.49,trans=.975,
                    ior=1.333,coat_rough=.043)


def vessel(cup):
    # A shallow punt, narrow skirt, blown wall and the rolled upper lip.
    pet=F.finish('Shake • cold PET','#E5F6FA',.136,.27,bump=.024,freq=27,
                 trans=.974,ior=1.459,coat_rough=.096,alpha=.88)
    cap=F.finish('Shake • clear PET','#F4FCFF',.05,.24,trans=.995,
                 ior=1.457,coat_rough=.047,alpha=.91)
    side=[(0,.296),(2.32,.296),(2.78,.232),(2.97,.05),(3.04,0),
          (3.19,0),(3.23,.04),(3.28,.42),(3.31,.67),(3.318,.84),
          (radius(15.62),15.62),(4.623,15.73),(4.664,15.82),
          (4.733,15.86),(4.74,15.97),(4.653,16.012),(4.584,15.92),
          (radius(15.6)-.051,15.6),(radius(.8)-.051,.8),(3.16,.45),
          (3.01,.33),(2.51,.354),(0,.354)]
    F.place(K.lathe(side,pet,144,name='Cup • drawn wall',sm=67),cup)
    for h,r in [(.7,.032),(.88,.019),(15.06,.03),(15.34,.018)]:
        F.ring(cup,'Cup • mould line',radius(h),h,r,cap)
    F.ring(cup,'Cup • rolled mouth',4.67,15.92,.108,cap)
    lock=[(4.92,15.68),(4.973,15.728),(4.973,15.956),(4.935,16.084),
          (4.872,16.14),(4.57,16.14),(4.57,16.07),(4.814,16.07),
          (4.88,16.02),(4.882,15.763),(4.83,15.71),(4.85,15.665)]
    F.place(K.lathe(lock,cap,160,name='Dome • snap bead',sm=65),cup)
    # The dispensing hole goes all the way through the formed sheet.
    a=np.linspace(.026,1.096,40)
    outer=[(4.561*cos(t),16.008+4.29*sin(t)) for t in a]
    inner=[(4.518*cos(t),16.008+4.247*sin(t)) for t in a[::-1]]
    F.place(K.lathe(outer+inner,cap,160,name='Dome • pierced lid',sm=60),cup)
    F.ring(cup,'Dome • punched lip',outer[-1][0],outer[-1][1],.037,cap)
    straw=F.finish('Straw • sea glass','#3AADA1',.244,.23,.114,.035,22,
                   trans=.186,scatter=.042)
    profile=[(.594,0),(.6,.032),(.6,15.27),(.598,15.285),(.546,15.285),
             (.543,15.265),(.543,.032),(.548,0)]
    o=K.lathe(profile,straw,84,name='Straw • wide bore',sm=33)
    F.place(o,cup,(2.21,.779,10.48))
    o.rotation_euler=(.004,-.12,.023)


def blend(cup,rng):
    milk=G.paint(F.finish('Shake • blended flesh','#F7F9F3',.351,.12,.48,.16,14,
                          scatter=.19,sss_tint=(.77,.93,1.),trans=.119,ior=1.342))
    tree=milk.node_tree
    trace=tree.nodes.new('ShaderNodeAttribute')
    trace.attribute_name='Meltwater'
    tree.links.new(trace.outputs['Fac'],tree.nodes['Principled BSDF'].inputs['Transmission Weight'])
    z=np.linspace(.837,15.946,166)[:,None]
    a=np.arange(148)*TAU/148
    x,y,_=np.moveaxis(wall(z,a,-.06),-1,0)
    swirls=fractal(x,y,z*1.75,.92,274)
    crystals=fractal(x,y,z,6.4,83,3)
    light=.51+.18*swirls+.13*crystals+.092*cos(1.64*z+1.38*swirls)
    light+=.184*smooth(11.4,15.7,z)-.19*exp(-((z-2.6+.46*swirls)/.85)**2)
    side=wall(z,a,-.066-.02*abs(crystals))
    a0=np.array([.015,2.42,2.97,3.12,3.176])[:,None]
    z0=np.array([.385,.385,.402,.542,.72])[:,None]
    base=xyz(a0*cos(a),a0*sin(a),z0)
    r=np.linspace(4.548,.015,50)[:,None]
    x,y=r*cos(a),r*sin(a)
    h=TOP-.117+.08*fractal(x,y,0,3.84,701)+.19*smooth(4.5,3.46,r)
    foam=xyz(x,y,h)
    p=np.concatenate((base,side,foam))
    light=np.vstack([np.full(base.shape[:2],.52),light,np.full(h.shape,.81)])
    c=ramp(light,(.08,'#AECFD3'),(.32,'#D5E6E4'),(.56,'#EBF3EC'),
           (.74,'#FFFDF3'),(1,'#FFFFFF'))
    o=G.tube(cup,'Shake • churned coconut and ice',p,milk,c)
    wet=o.data.attributes.new('Meltwater','FLOAT','POINT')
    wet.data.foreach_set('value',np.clip(.398-.49*light,.034,.363).astype('f').ravel())

    ice=G.paint(F.finish('Shake • broken ice','#D6F6FF',.182,.35,.181,.144,13,
                         trans=.61,ior=1.314,scatter=.052,sss_tint=(.79,.96,1)))
    n=2140
    a=rng.uniform(-pi,pi,n)
    z=rng.uniform(.99,15.77,n)
    s=.025+.147*rng.random(n)**2.4
    offset=-.075-.8*s
    G.shavings(cup,'Shake • crystals at wall',wall(z,a,offset),
               xyz(.97*s,.76*s,.79*s),ice,rng,
               mix(tint('#C3DBDF'),tint('#F4FCFF'),rng.random(n)),.19)
    foam=F.finish('Shake • trapped air','#FFFFFF',.18,.3,.13,trans=.23,ior=1.19)
    n=1840
    a=rng.uniform(-pi,pi,n)
    z=15.91-14.7*rng.random(n)**2.83
    s=.012+.07*rng.random(n)**3
    F.ellipses('Shake • pin bubbles',cup,foam,wall(z,a,-.061-.54*s),
               xyz(s,s,s*.93),n=7,rings=4)
    n=402
    a=rng.uniform(-pi,pi,n)
    r=rng.uniform(2.48,4.43,n)
    s=rng.uniform(.032,.109,n)
    F.ellipses('Shake • froth at rim',cup,foam,
               xyz(r*cos(a),r*sin(a),15.968+.161*smooth(4.5,3.46,r)),
               xyz(s,s,.74*s),n=8,rings=4)


def scoop(cup,rng):
    ivory=G.paint(F.finish('Scoop • coconut cream','#FFF8DF',.43,.124,.41,.43,18,
                           scatter=.09,sss_tint=(1,.9,.72),coat_rough=.24))
    melt=F.mottled(F.finish('Scoop • melting edge','#FFFBEA',.211,.35,.32,.112,8,
                           scatter=.111,coat_rough=.095),
                   [(.23,'#ECE9D5'),(.75,'#FFFDF2')],1.63)
    # The scoop has fine comb marks and an uneven skirt where the disher
    # left the tub. Keep it clear of the straw and inside the dome.
    group=F.root('Scoop • disher',cup,(-1.46,-.86,16.61))
    group.scale=(.895,.895,.979)
    a=np.arange(182)*TAU/182
    t=np.linspace(-.49,1.562,90)[:,None]
    r=2.51*cos(t)
    x,y,z=r*cos(a),r*sin(a),2.555*sin(t)
    n=fractal(x,y,z,2.82,61)
    g=fractal(x,y,z,13.1,522)
    curl=exp(-((z-.18)/.48)**2)
    ridge=.036*sin(31*z+.92*x+.54*y+1.78*n)
    d=.137*n+.062*g+ridge+.15*curl*(.68+sin(14*a+.57*cos(7*a)))
    p=xyz((r+d*cos(t))*cos(a),(r+d*cos(t))*sin(a),z+d*sin(t))
    c=ramp(.55+.23*n+.14*g,(.13,'#DEDAC7'),(.47,'#F7F5E7'),(.76,'#FFFDF4'))
    G.tube(group,'Scoop • raked surface',p,ivory,c)
    j=rng.integers(8,77,1740)
    i=rng.integers(0,len(a),len(j))
    s=.024+rng.random(len(j))**2*.089
    G.shavings(group,'Scoop • loose curds',p[j,i],xyz(1.12*s,.63*s,.58*s),
               ivory,rng,c[j,i],.26)
    a=np.arange(116)*TAU/116
    t=np.linspace(-1.45,1.49,17)[:,None]
    r=(.19+.11*sin(a*7)+.081*cos(16*a)+.24*exp(-((a-4.06)/.44)**2))
    b=(2.36+r*cos(t))
    # A single low irregular puddle around the foot of the scoop.
    v=xyz(b*cos(a),b*sin(a),-.465+.274*sin(t)+.082*cos(9*a)+.045*sin(27*a))
    o=G.moving(G.tube(group,'Scoop • weeping skirt',v,melt),'cream')
    o.scale=(1,1,1)
    for i,(a,length) in enumerate([(-1.63,.69),(-.83,.51),(-2.19,.43)]):
        z=np.linspace(-length,.385,27)[:,None]
        b=np.arange(16)*TAU/16
        w=.073+.119*exp(-((z+length-.088)/.15)**2)+.181*smooth(.045,.38,z)
        w*=.08+.92*smooth(-length,-length+.112,z)
        r=sqrt(2.505**2-z*z)+.026+w*cos(b)
        q=a+.019*sin(z*8)+w*sin(b)/r
        G.tube(group,'Scoop • soft rivulet',xyz(r*cos(q),r*sin(q),z),melt)


def track(z):
    return -1.331+.008*sin(3.53*z)+.011*cos(z*1.62)


def dew(cup,rng):
    drop=water()
    # Small beads gather in colder patches. Leave the path of the large
    # moving drop free except for the two drops that merge into it.
    n=2135
    z=rng.uniform(1.,14.93,n)
    a=rng.uniform(-pi,pi,n)
    ok=(abs(a-track(z))>.062)|(z<7.45)|(z>13.59)
    z,a=z[ok],a[ok]
    s=(.011+.119*rng.random(len(z))**5)*(.82+.32*cos(3*a+z*.88)**2)
    rot=G.matrix(np.c_[0*z,np.full_like(z,np.arctan(SLOPE)),a])
    F.ellipses('Cup • condensation',cup,drop,wall(z,a,.08*s),
               xyz(.657*s,s,s*(1+2.13*s)),rot,n=8,rings=4)
    for i,h in enumerate([13.25,12.02,10.32]):
        o=G.moving(F.ellipses('Cup • coalescing bead',cup,drop,[(0,0,0)],
                              [(.106,.166,.204)],n=19,rings=12),'dew'+str(i))
        o['height']=h
    # Discrete lengths of a very thin wet trail. Each grows only after the
    # bead has touched that point, so the action also works when scrubbed.
    for i,h in enumerate(np.linspace(13.16,8.08,12)):
        t=np.linspace(-1.52,1.52,14)[:,None]
        a=np.arange(10)*TAU/10
        p=xyz(.033*cos(t)*cos(a),.075*cos(t)*sin(a),.324*sin(t))
        o=G.moving(G.tube(cup,'Cup • runnel',p,drop),'trail'+str(i))
        o.location=wall(h,track(h),.004)
        o.rotation_euler=(0,np.arctan(SLOPE),track(h))
        o['height']=float(h)
    # A ring of water, thickened where the drops landed on the near side.
    a=np.arange(213)*TAU/213
    t=np.arange(16)[:,None]*TAU/16
    w=.17+.059*sin(a*7+.42*cos(11*a))+.03*cos(23*a)+.34*exp(-((a-4.92)/.51)**2)
    r=3.26+.08*sin(6*a)+.34*w+w*cos(t)
    q=xyz(r*cos(a),r*sin(a),.024+.022*sin(t))
    faces=ring_faces(q)
    G.solid(cup,'Cup • wet halo',q,[faces],drop)
    a=rng.uniform(-pi,pi,39)
    r=rng.uniform(3.51,4.48,len(a))
    s=.035+.16*rng.random(len(a))**3
    F.ellipses('Cup • stray splashes',cup,drop,xyz(r*cos(a),r*sin(a),.213*s),
               xyz(s,1.33*s,.213*s),n=10,rings=5)


def ring_faces(q):
    ids=np.arange(np.prod(q.shape[:2])).reshape(q.shape[:2])
    b=np.roll(ids,-1,1)
    return np.stack((ids,b,np.roll(b,-1,0),np.roll(ids,-1,0)),-1).reshape(-1,4)


def coconut(root,rng):
    nut=F.root('Coconut • half',root,NUT)
    shell=F.root('Coconut • cleaver cut',nut)
    shell.rotation_euler=(.371,-.097,-.11)
    skin=G.paint(F.finish('Coconut • young husk','#88A436',.447,.26,.085,.212,13,
                          scatter=.052,coat_rough=.21))
    white=G.paint(F.finish('Coconut • cut fibres','#F1DDA8',.66,.03,.21,.389,21))
    flesh=F.mottled(F.finish('Coconut • tender meat','#FFF9EB',.309,.28,.426,.083,10,
                             scatter=.117,coat_rough=.138),
                     [(.21,'#E9EAD9'),(.49,'#F9F8EC'),(.79,'#FFFEF9')],2.1)
    a=np.arange(184)*TAU/184
    t=np.linspace(-1.563,0,64)[:,None]
    r=5.46*cos(t)
    z=5.42*sin(t)
    x,y=r*cos(a),r*sin(a)
    vein=fractal(x,y,z*.28,3.1,726)
    mottling=fractal(x,y,z,1.32,722)
    ribs=.023*sin(29*a+z*.28)+.095*cos(a*3+.56)+.063*sin(5*a+.33)
    R=r+cos(t)*(ribs+.087*mottling+.045*vein)
    lip=.076*fractal(x[-1],y[-1],0,3.8,99)+.105*cos(3*a)+.06*cos(a*8)
    p=xyz(R*cos(a),R*sin(a),z+cos(t)**4*lip)
    # Retain a real foot after tipping the fruit towards the table edge.
    up=np.array(shell.rotation_euler.to_matrix())[2]
    h=p@up+NUT[2]
    p[...,2]+=np.maximum(0,-h)/up[2]
    c=ramp(.516+.254*mottling+.186*vein+.15*cos(a*3)+.037*sin(57*a),
           (.04,'#64421B'),(.19,'#6D7821'),(.39,'#87982A'),(.58,'#A4BE37'),
           (.77,'#B8D544'),(.94,'#C6DA67'))
    # Return just inside the dark skin. The fibre and meat each have their
    # own annular cut surface and bowl, leaving an actual cavity for water.
    inside=p[::-1].copy()
    inside[...,:2]*=.976
    inside[...,2]+=.16-.18*cos(t[::-1])**4
    skin_v=np.concatenate((p,inside))
    G.tube(shell,'Coconut • streaked green skin',skin_v,skin,np.concatenate((c,c[::-1])))
    outer=R[-1]-.082
    u=np.linspace(0,1,21)[:,None]
    rr=outer*(1-u)+4.37*u+.036*sin(21*a)*u
    cut=xyz(rr*cos(a),rr*sin(a),lip*(1-.74*u)+.019*sin(41*a)+.039*sin(4*u))
    inner=xyz(4.366*cos(t)*cos(a),4.366*cos(t)*sin(a),4.375*sin(t))
    # Lower rings of each volume describe its underside, upper rings the
    # cavity. Caps are tiny and at the pole, never across the water.
    fibre=np.concatenate((inside[::-1][:-1],cut,inner[-2::-1]))
    g=fractal(*np.moveaxis(fibre,-1,0),7.8,38)
    c=ramp(.54+.29*g,(.15,'#AD7741'),(.35,'#D8B379'),(.59,'#F2DCAA'),(.79,'#FFEDC4'))
    G.tube(shell,'Coconut • coir',fibre,white,c)
    n=540
    i=rng.integers(1,len(u)-1,n)
    j=rng.integers(0,len(a),n)
    s=rng.uniform(.019,.070,n)
    G.shavings(shell,'Coconut • severed coir',cut[i,j],xyz(s,s*.31,s*.19),white,
               rng,c[len(inside)-1+i,j])
    rim=xyz((4.392-.706*u)*cos(a),(4.392-.706*u)*sin(a),
            .033+.029*sin(a*4)+.055*sin(u*pi)+.013*cos(a*12))
    cavity=xyz(3.678*cos(t)*cos(a),3.678*cos(t)*sin(a),3.678*sin(t))
    G.tube(shell,'Coconut • white lining',np.concatenate((inner[:-1]*1.007,rim,cavity[-2::-1])),flesh)
    # Horizontal free surface intersects the spherical flesh below the low lip.
    level=-1.994
    t=np.linspace(-1.561,np.arcsin(level/3.688),37)[:,None]
    rr=3.688*cos(t)
    liquid=xyz(rr*cos(a),rr*sin(a),3.688*sin(t))
    r=np.linspace(rr[-1,0],.012,46)[:,None]
    h=level+.074*exp((r-rr[-1,0])/.082)+.009*sin(3*a+8*r)*r/3
    surface=xyz(r*cos(a),r*sin(a),h)
    w=F.finish('Coconut • fresh water','#DBF3E9',.062,.33,.026,trans=.92,ior=1.336)
    G.tube(nut,'Coconut • water line',np.concatenate((liquid,surface)),w)
    a=rng.uniform(0,TAU,46)
    r=rng.uniform(2.862,3.035,len(a))
    s=rng.uniform(.018,.06,len(a))
    F.ellipses('Coconut • trapped bubbles',nut,water(),xyz(r*cos(a),r*sin(a),level+.014),
               xyz(s,s,.63*s),n=7,rings=4)


def move(root,t):
    f=np.clip(float(t)*14,0,28)
    parts={o.get('piece_part'):o for o in root.children_recursive if o.get('piece_part')}
    z=13.25-.28*smooth(0,6,f)-1.07*smooth(3,12,f)-4.16*smooth(10,27,f)
    k=1+.14*smooth(12.32,11.86,z)+.105*smooth(10.59,10.08,z)
    for i in range(3):
        o=parts['dew'+str(i)]
        h=o['height'] if i else z
        s=.81*smooth(h-.21,h+.24,z) if i else k
        o.location=wall(h,track(h),.014)
        o.rotation_euler=(0,np.arctan(SLOPE),track(h))
        o.scale=(max(.002,s),max(.002,s),max(.002,s*(1 if i else 1+.59*sin(pi*f/28)**2)))
        o.hide_render=bool(s<.004)
    for i in range(12):
        p=parts['trail'+str(i)]
        h=p['height']
        s=smooth(h+.21,h-.15,z)
        p.scale=(.01+.99*s,.01+.99*s,.01+.99*s)
        p.hide_render=bool(s<.02)
    m=smooth(0,28,f)
    parts['cream'].scale=(1+.034*m,1+.034*m,1-.12*m)


def build():
    root=G.root('Coconut • shake and fruit')
    rng=np.random.default_rng(7694)
    cup=F.root('Coconut • takeaway cup',root,CUP)
    vessel(cup)
    blend(cup,rng)
    scoop(cup,rng)
    dew(cup,rng)
    coconut(root,rng)
    move(root,0)
    return G.finish(root)
