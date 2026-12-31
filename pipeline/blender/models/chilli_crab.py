"""A dressed mud crab for two. The lid sits on the cut shoulders.
Local centimetres. The side plate travels with the single dish root.
"""
from math import tau
import numpy as np
from numpy import sin, cos, exp, pi
from fx import food as F
from fx.food_1 import (K, base, pose, batch, spice, surface, sweep, tube, pillow, spow,
                       wrinkle, beads, uv_finish, xyz, ramp, smooth, tint, mix, sponge,
                       spline, garnish_bed)

SOUP=1.87
BUN=(5.1,-18.94,0)


def skin():
    return spice('Crab • boiled cuticle',['#73301a','#f6a262','#fff0d4','#fff6dc','#fffaf3'],
                 8.6,.22,.246,.65,.052,coat_rough=.104)


def shell(root,rng,m):
    lid=F.root('Carapace • lifted free',root,(-.41,.32,4.36),-.38)
    lid.rotation_euler.x=.152
    lid.rotation_euler.y=.105
    u=np.arange(384)[None,:]*tau/384
    d=np.r_[.026,.42,.87,.969,1,np.linspace(.998,.021,76)][:,None]
    # Nine anterolateral teeth on each side. The back is narrower than
    # the shoulders. Shallow channels separate the gastric and gill fields.
    a=np.arccos(np.clip(-sin(u),-1,1))
    saw=(a-.47)*9/1.22
    tooth=np.where((saw>=0)&(saw<=9),np.mod(saw,1)**2,0)
    front=(.123*cos(16*a)+.067*cos(28*a))*exp(-(a/.44)**4)
    radius=d+(tooth*.089+front*.38)*d**22
    x=6.14*cos(u)*radius*(1-.075*sin(u))
    y=4.38*sin(u)*radius*(1+.09*sin(u))-.33*cos(2*u)*d
    v=np.abs(x)
    h=(1-d*d).clip(0,1)**.6
    furrow=exp(-((v-1.48-.25*y-.133*y*y)/.177)**2)*exp(-((y-.45)/2.17)**2)
    furrow+=exp(-((y-.68-.17*v*v)/.18)**2)*exp(-(v/2.93)**2)
    z=.21+2.18*h-.13*furrow+.056*sin(x*2.91)*sin(2.2*y)*h
    z+=d**4*(.13*cos(6*u)+.106*tooth+.093*sin(10*u))
    z[:5]=np.array([-.45,-.39,-.22,-.061,.11])[:,None]+.08*cos(6*u)*d[:5]
    p=xyz(x,y,z)
    p,spots=sponge(p,rng,1420,.028,.52)
    pigment=.43+.21*h+.125*sin(x*1.5+y)*sin(y*2.46)+.072*sin(x*6-y*4)
    pigment+=tooth*d**8*.24-.31*spots-.18*furrow
    col=ramp(pigment,(0,'#711204'),(.34,'#bc2708'),(.58,'#ec4110'),(.81,'#ff6719'),(1,'#ffaf53'))
    col[:4]=tint('#ec781e')
    surface(lid,'Shell • nine teeth per side',p,m,col)
    fleck=F.finish('Crab • chestnut freckles','#7e1d09',.265,.56)
    dots=[]
    for i in range(480):
        j=rng.integers(6,59)
        k=rng.integers(384)
        r=rng.uniform(.012,.041)
        dots.append((p[j,k],(r,r*.8,.014),(0,0,k)))
    batch(lid,'Carapace • mottling',fleck,dots,6,3)
    edge=F.finish('Crab • underside','#b14410',.29,.53,.11)
    dark=F.finish('Crab • orbital fossae','#51230f',.23,.69)
    for side in (-1,1):
        loc=(side*2.52,-3.82,.145)
        batch(lid,'Shell • eye socket',edge,[(loc,(.41,.228,.184),(.16,0,side*.35))],16,9)
        batch(lid,'Shell • eye',dark,[((side*2.56,-4.016,.154),(.171,.12,.142),(.13,0,side*.39))],16,9)
        for i in range(2):
            p=pillow((2.52,2.11,1.24),.67,42,22)
            p=wrinkle(wrinkle(p,i,.27,4.7),i,.088,11)
            c=ramp(p[:,:,2]+.4*sin(3*p[:,:,1]),(-1,'#fcad62'),(-.26,'#ffe0ae'),(.29,'#ffb559'),(.54,'#e4380b'))
            pose(surface(root,'Section • broken shoulder',p,m,c),(side*(2+i*.67),-.5+i*3.12,3.05),(.19,.2*side,.17*side))
    return lid


def hair(parent,rng,points,material):
    """Short tapered setae on the underside of a joint."""
    for a,b in points:
        t=np.linspace(0,1,5)
        p=xyz(t*rng.uniform(.018,.12)+a,-.14*sin(t*1.4)-b,t*-.22-.43)
        tube(parent,'Crab • fine bristle',material,p,.0054*(1.02-t),n=4)


def claw(root,rng,side,m,ivory,setae):
    # In the palm's frame +X points to the two horn tips, Z to the hinge.
    left=side<0
    palm=F.root('Claw • crusher' if left else 'Claw • cutter',root,
                (5.21*side,-4.37 if left else -3.77,3.22 if left else 3.16),
                -.83 if left else -2.26)
    palm.rotation_euler.x=-1.01 if left else .88
    palm.rotation_euler.y=.143 if left else .193
    palm.scale=(1.062,)*3 if left else (.96,)*3
    t=np.linspace(0,1,74)
    def piece(name,stations):
        x,z,w,h=spline(stations,t).T
        path=xyz(x,.12*sin(t*pi),z)
        p=sweep(path,w,h,48,power=.84)
        p=wrinkle(p,side,.035,5)
        p,holes=sponge(p,rng,142,.031,.66)
        f=(p[:,:,2]-.16)*.32+.49+.1*sin(p[:,:,0]*4)-.38*holes
        c=ramp(f,(-.29,'#fcca80'),(.05,'#f97c24'),(.4,'#f65213'),(.79,'#dc2b07'),(1.17,'#9a1806'))
        c=mix(c,tint('#461909'),smooth(3.84,5.34,p[:,:,0]+.07*cos(p[:,:,1]*14)))
        surface(palm,name,p,m,c)
    piece('Claw • palm and fixed finger',[
        (0,-2.65,.07,.23,.4),(.052,-2.34,.04,.91,1.13),(.14,-1.56,.02,1.34,1.56),
        (.31,-.28,0,1.42,1.62),(.43,.67,-.04,1.21,1.4),(.53,1.32,-.26,.91,.95),
        (.62,1.92,-.63,.61,.488),(.8,3.66,-.72,.39,.35),(.93,4.78,-.45,.21,.22),(1,5.35,-.11,.024,.029)])
    piece('Claw • movable finger',[
        (0,.43,.68,.35,.4),(.09,1.15,.97,.884,.835),(.26,2.12,1.14,.735,.7),
        (.53,3.62,1.21,.49,.52),(.81,4.75,.74,.288,.29),(1,5.27,-.055,.035,.039)])
    # Continuous crushing ridges, ivory only at the worn tips. The bases
    # overlap the cuticle along the entire jaw, including between the teeth.
    for sign in (-1,1):
        x=np.linspace(1.58,5.06,92)
        f=(x-1.58)/(5.06-1.58)
        z=(np.interp(x,[1.58,2.1,3.62,4.75,5.06],[.53,.5,.74,.5,.27]) if sign>0 else
           np.interp(x,[1.58,2,3.66,4.78,5.06],[-.15,-.22,-.32,-.21,-.13]))
        w=.234*(1-.6*f)
        profile=.53+.47*cos(tau*(8.2*f+.08*sin(19*f)+.08*sign))
        p=sweep(xyz(x,.12*sin(pi*f),z),w*1.25,w*(.72+.79*profile),18,power=.83)
        col=mix(tint('#bb410a'),tint('#ffcd82'),smooth(-.025,.17,sign*(z[:,None]-p[:,:,2])))
        surface(palm,'Claw • dentate ridge',p,m,col)
    rng.uniform(.7,1.13,16)  # preserve the scattering seed of the second claw

    for j in range(4):
        x=-1.88+j*.72
        p=xyz(x+np.array([0,-.12,-.3]),0,np.array([1.29,1.56,1.91])-.12*cos(j))
        tube(palm,'Claw • dorsal spine',ivory,p,[.245,.17,.012],n=10,ref=(0,1,0))
    # Fractures from the back of the cleaver, short and irregular.
    crack=F.finish('Crab • fissure','#781805',.32,.59)
    pts=[]
    for j in range(16):
        u=-1.31+j*.14
        pts.append((-.78+rng.uniform(-.129,.129),side*-1.389*cos(u)*(-1 if left else 1),1.59*sin(u)))
    tube(palm,'Claw • hairline crack',crack,pts,.024,n=5,ref=(1,0,0))
    hair(palm,rng,[(rng.uniform(-1.67,.46),rng.uniform(1.12,1.332)) for _ in range(39)],setae)


def limbs(root,rng,m,ivory):
    setae=F.finish('Crab • setae','#833f16',.4,.35)
    t=np.linspace(0,1,23)
    for side in (-1,1):
        claw(root,rng,side,m,ivory,setae)
        for j in range(5):
            a=-.78+.497*j+side*.09
            elbow=np.array([side*(7.54+.78*cos(a)-.25*j),2.02+5.71*sin(a),3.1+.26*cos(7*j)])
            basepoint=np.array([side*(2.7+.43*j),-1.34+1.01*j,3.24])
            wrist=elbow+[side*(1.76-.29*j),-2.33+.46*j,-.56]
            tip=wrist+[-side*(.95+.29*j),-2.28+.28*j,-.63]
            if j==0:
                elbow=np.array([side*7.06,-1.99,3.36])
                wrist=np.array([side*6.44,-3.5,3.25])
            if j==4:
                wrist=elbow+[side*1.47,.2,-.92]
                tip=wrist+[side*.2,-2.11,-.14]
            chain=[basepoint,elbow,wrist]+([tip] if j else [])
            for k,(a0,a1) in enumerate(zip(chain,chain[1:])):
                path=mix(a0,a1,t)+xyz(0,0,.19*sin(t*pi))
                width=(.78-.153*k)*(.68+.36*sin(t*pi)**.67)*(1.47 if not j else 1.)
                if k==2:
                    width*=1.3*(1-.59*t) if j==4 else 1.18*(1-.97*t)
                h=width*(.48 if j==4 and k==2 else 1.06)
                p=wrinkle(sweep(path,width,h,24,power=.79),j+k,.047,6)
                v=p[:,:,2]-path[:,2:3]+.15*sin(p[:,:,0]*6)
                col=ramp(v,(-.72,'#ffbf5e'),(-.29,'#ff8626'),(.25,'#f04a0e'),(.7,'#ce2903'))
                col=mix(col,tint('#ffe4af'),np.broadcast_to(exp(-(t[:,None]/.078)**2),v.shape))
                surface(root,'Segment • swimming leg' if j==4 else 'Segment • joint',p,m,col)
            batch(root,'Leg • broken knuckle',ivory,[(elbow,(.57,.57,.56),(.1,.1,.12))],14,8)


def pool(root,rng,sauce,egg,study):
    a=np.arange(220)[None,:]*tau/220
    d=np.r_[.01,.73,.88,.94,.989,1,.998,np.linspace(.99,.005,58)][:,None]
    r=11.46*d*(1+(.009*sin(7*a)+.013*sin(11*a+1)+.003*sin(27*a))*d**6)
    x,y=r*cos(a),r*sin(a)
    z=SOUP+.034*sin(3*x+y)*cos(4*y-x)+.019*sin(9*x+3*y)*sin(8*y)+.036*cos(2*x-2*y)
    z+=.235*exp(-((d-.68)/.13)**2)
    z[:7]=np.array([1.22,1.22,1.27,1.34,1.5,1.78,1.84])[:,None]
    surface(root,'Gravy • glossy pool',xyz(x,y,z),sauce)
    beads(root,rng,F.finish('Chilli • red oil','#de4208',.106,.7,trans=.24),SOUP+.034,11.32,700,'Gravy • oil',2.32)
    flakes=[]
    for i in range(258 if study!=3 else 213):
        a=rng.uniform(0,tau)
        d=rng.uniform(6.4,11.09)
        x,y=d*cos(a),d*sin(a)
        z=SOUP+.22*exp(-((d/11.46-.68)/.13)**2)
        w=rng.uniform(.095,.71)
        t=np.linspace(-1,1,14)
        path=xyz(t*w,.089*sin(t*3+i)+.03*cos(t*6+i),.038*sin(t*5+i))
        width=rng.uniform(.061,.21)*(1-.8*t**4)*(.91+.23*cos(t*9))
        pose(tube(root,'Egg • silky ribbon',egg,path,width,.055,n=7), (x,y,z+.008),(0,.05,a+1.3))
        for _ in range(3):
            b=rng.uniform(.04,.168)
            flakes.append(((x+rng.uniform(-.36,.36),y+rng.uniform(-.36,.36),z+.002),
                           (b,b*.71,b*.58),(0,.23,a)))
    batch(root,'Egg • beaten curds',egg,flakes,7,4,.69)


def dress(root,rng,sauce,egg,study):
    bed=garnish_bed(root,('Claw •','Shell •','Section •','Segment •'),SOUP+.01)
    # Irregular sheets of thickened sauce, sampled onto the actual shell.
    a=np.arange(32)[None,:]*tau/32
    d=np.r_[.03,.78,1,.97,np.linspace(.91,.02,8)][:,None]
    patches=[]
    for i in range(71 if study!=3 else 53):
        t=rng.uniform(0,tau)
        rad=rng.uniform(.55,1.01)
        x,y=rad*5.47*cos(t),rad*3.97*sin(t)+1
        if i%3==0:
            x,y=rng.choice((-1,1))*rng.uniform(3.7,7.7),rng.uniform(-5.2,-2.05)
        patches.append((x,y,rng.uniform(.44,1.41),rng.uniform(.34,1.12)))
    chips=[]
    for i,(x,y,w,h) in enumerate(patches):
        r=d*(1+.14*sin(5*a+i)+.145*sin(3*a-2*i)+.057*sin(8*a))
        X,Y=x+w*r*cos(a),y+h*r*sin(a)
        centre=bed(x,y)
        if centre<2.48:
            continue
        z=np.array([[bed(u,v) for u,v in zip(xx,yy)] for xx,yy in zip(X,Y)])
        z=np.maximum(z,centre-1.66)
        if z.max()>centre+1.62 or z.min()<centre-1.25:
            continue
        z+=-.048+.211*(1-d*d)+.047*sin(8*X)*sin(9*Y)
        z[:3]-=np.array([.45,.32,.124])[:,None]
        surface(root,'Gravy • clinging glaze',xyz(X,Y,z),sauce)
        for j in range(12):
            u,v=x+w*rng.uniform(-.78,.78),y+h*rng.uniform(-.72,.72)
            height=bed(u,v)
            b=rng.uniform(.041,.2)
            chips.append(((u,v,height+.042),(b*1.21,b*.63,b*.46),(.21,.16,j)))
    batch(root,'Gravy • suspended egg',egg,chips,9,4,.79)
    for i in range(16 if study!=3 else 12):
        m=F.finish('Scallion • silk',['#225914','#428219','#83ab26'][i%3],.31,.41,.11)
        a=rng.uniform(0,tau)
        t=np.linspace(-1,1,35)
        q=1.61*sin(2.41*t)+rng.uniform(-.91,.91)
        s=.55*cos(3.38*t+i)+.29*sin(5*t+i)
        x,y=q*cos(a)-s*sin(a),.72+q*sin(a)+s*cos(a)
        h=np.array([bed(u,v) for u,v in zip(x,y)])
        h=.052+h+.19*exp(-(t/.8)**2)+.224*(.5+.5*sin(4*t+i))
        tube(root,'Scallion • curled strip',m,xyz(x,y,h),.094*(1-.65*t**6),.022,n=8,power=.54)
    # Torn flakes of meat and thick threads of egg near the cut.
    ribbon_mat=spice('Egg • lightly set',['#bd460d','#ffa72a','#ffd071'],6,.24,.254,.56,.14)
    for i in range(68 if study!=3 else 38):
        u=rng.uniform(-5.72,5.72)
        v=rng.uniform(-4.37,2.51)
        a=rng.uniform(-2.78,2.78)
        t=np.linspace(-1,1,17)
        s=rng.uniform(.35,1.17)*t
        x=u+s*cos(a)-.12*sin(a)*sin(5*t+i)
        y=v+s*sin(a)+.12*cos(a)*sin(5*t+i)
        z=np.array([bed(X,Y) for X,Y in zip(x,y)])
        if z.min()<2.14 or abs(np.diff(z)).max()>.49:
            continue
        w=rng.uniform(.083,.33)*(1-.9*t**4)*(1+.22*sin(t*8+i))
        tube(root,'Gravy • egg wash',ribbon_mat if i%3==0 else sauce,
             xyz(x,y,z+.031),w,w*.52,9)
    for j,(x,y,z,len_) in enumerate([(-4.24,-2.13,4.55,.97),(-3.6,-2.33,4.55,.54),
                                     (-2.12,-3.19,4.16,1.32),(-1.34,-3.38,4.16,.77),
                                     (-.24,-3.67,4.14,.56),(1.1,-4.16,4.01,1.11)]):
        t=np.linspace(0,1,19)
        path=xyz(x+.14*sin(5*t),y+.76*(1-t)**2+.15*t,z-len_*t)
        w=(.117+.35*(1-t)**3+.068*exp(-((t-.81)/.12)**2))*(1-.86*t**13)
        tube(root,'Gravy • running edge',sauce,path,w,w*1.36,16,ref=(1,0,0))
    # A gather of sauce rolls off the middle of the apron.
    x,y=-.26,-3.65
    t=np.linspace(0,1,18)
    p=xyz(.08*sin(pi*t),.07*t,t)
    drip=tube(root,'Gravy • slow drop',sauce,p,.105+.064*cos(5*t)-.096*t**7,n=14,ref=(1,0,0))
    drip['piece_part']='drop'
    drip.location=(x,y,3.78)
    tip=batch(root,'Gravy • bead',sauce,[((0,0,0),(.19,.175,.194),(0,0,0))],16,9)
    tip.location=(x,y,3.78)
    tip['piece_part']='bead'


def rolls(root,rng,china,band):
    side=F.root('Mantou • side plate',root,BUN,-.15)
    F.plate(side,'Mantou • saucer',6.86,china,1.24,band)
    gold=spice('Mantou • fried skin',['#b3540a','#efa03e','#fff4cb','#fffdeb'],6.3,.112,.331,.26,.135)
    bread=spice('Mantou • steamed crumb',['#dfa964','#ffeba8','#fff7d9','#fffef5'],10,.45,.545,.08,.28)
    def bun(pos,turn,cut=0):
        a=np.arange(76)[None,:]*tau/76
        u=np.linspace(-1.56,1.56,47)[:,None]
        # Steamed roll cut from a log before frying. The cut faces stay
        # pale. A second, coarse fracture is torn out after frying.
        x=2.42*spow(sin(u),.42)+0*a
        d=cos(u)**.28
        y=1.85*spow(cos(a),.73)*d
        z=1.61*spow(sin(a),.72)*d
        z=np.maximum(z,-1.13+.043*z)
        z+=.086*cos(x*1.28)-.143*exp(-((abs(x)-1.93)/.14)**2)
        if cut:
            x=x*.59
        p=wrinkle(xyz(x,y,z),turn,.028,5)
        v=z-.75*(abs(x)/(1.44 if cut else 2.42))**6+.12*sin(3*y)*cos(x*4)
        col=ramp(v,(-1.6,'#f4c278'),(-.95,'#ffbd55'),(-.32,'#ffa832'),(.48,'#e98217'),(1.32,'#db690b'),(1.8,'#ee8920'))
        group=F.root('Mantou • torn' if cut else 'Mantou • whole',side,pos,turn)
        group.rotation_euler.y=-cut*.29
        surface(group,'Mantou • crust',p,gold,col)
        if cut:
            p=pillow((.48,1.71,1.23),.77,74,45)
            p=wrinkle(wrinkle(p,.95,.076,6.4),.32,.048,14)
            p,pores=sponge(p,rng,560,.046,.51)
            col=mix(tint('#fffde6'),tint('#9a601a'),.46*pores)
            pose(surface(group,'Mantou • broken open',p,bread,col),(cut*1.287,0,.1))
            fibre=[]
            for _ in range(96):
                a=rng.uniform(0,tau)
                u=rng.uniform(.12,.96)
                h=.37*(1-u*u)**.5
                fibre.append(((cut*(1.26+h),u*1.42*cos(a),.14+u*1.07*sin(a)),
                              (rng.uniform(.067,.23),.037,.038),(a,rng.uniform(-.68,.68),rng.uniform(-.68,.68))))
            batch(group,'Mantou • cottony fibres',bread,fibre,7,4)
    bun((-2.92,1.26,1.84),.94)
    bun((1.74,2.35,1.89),-.13)
    bun((-2.41,-2.68,2.09),-.39,1)
    bun((2.01,-1.72,2.05),.99,-1)
    crumb=[]
    for _ in range(49):
        a=rng.uniform(-2.18,-.79)
        d=rng.uniform(4.39,5.82)
        w=rng.uniform(.021,.102)
        crumb.append(((d*cos(a),d*sin(a),.575+.23*(d-4.4)),(w,w*.76,w*.61),(0,.13,a)))
    batch(side,'Mantou • golden crumbs',F.finish('Bun • flakes','#e18f35',.41,.13),crumb,7,4,.68)


def move(root,t):
    t=np.clip(t,0,2)
    fall=np.clip((t-.55)/.62,0,1)**2
    for o in root.children_recursive:
        part=o.get('piece_part')
        if part=='drop':
            o.location.z=3.81-.48*t-1.74*fall
            w=.97-.964*smooth(.748,1.02,t)
            o.scale=(w,w,4.21-o.location.z)
        elif part=='bead':
            o.location.z=3.81-.48*t-1.74*fall
            w=1-.99*smooth(1.09,1.25,t)
            o.scale=(w,w,w*(1+.41*sin(2.84*t)))


def build(study=0):
    root=base('Singapore chilli crab')
    rng=np.random.default_rng(315)
    china=F.finish('Seafood • ivory melamine','#fff9e9',.23,.37)
    band=F.finish('Seafood • bottle green','#0a695a',.217,.41)
    F.plate(root,'Seafood • deep plate',13.6,china,2.73,band)
    m=skin()
    egg=spice('Gravy • egg threads',['#c34a0b','#fa8e17','#ffca58','#ffe5a0'],4.7,.148,.297,.52,.13)
    sauce=spice('Gravy • garlic chilli and tomato',['#852402','#aa3306','#d94d09','#ef7017','#f39c34'],
                2.35,.297,.245,.63,.113,coat_rough=.176)
    ivory=spice('Crab • pearl joints',['#bf5511','#feb453','#fff0bb'],4,.082,.28,.54,.118)
    pool(root,rng,sauce,egg,study)
    shell(root,rng,m)
    limbs(root,rng,m,ivory)
    dress(root,rng,sauce,egg,study)
    rolls(root,rng,china,band)
    move(root,0)
    return uv_finish(root)

