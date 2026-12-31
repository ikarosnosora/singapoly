"""Katong laksa. Short bee hoon in coconut milk, chilli oil above the emulsion."""
from math import tau
import numpy as np
from numpy import sin, cos, exp, pi
from fx import food as F
from fx.food_1 import (K, base, pose, batch, spice, surface, sweep, tube, pillow,
                       wrinkle, beads, uv_finish, xyz, ramp, smooth, tint, mix, garnish_bed, sponge)
from models.chickenrice import spoon

Z=5.66


def enamel(root):
    milk=F.finish('Tiffin • rice white','#fff6df',.22,.45)
    blue=F.finish('Tiffin • peacock blue','#075966',.23,.4)
    leaf=F.finish('Tiffin • jade','#218d80',.25,.44)
    red=F.finish('Tiffin • vermilion','#c83324',.23,.42)
    yellow=F.finish('Tiffin • pollen','#f7ae29',.29,.24)
    profile=[(0,.34),(3.22,.34),(3.34,.09),(3.4,0),(3.76,0),(3.86,.12),(3.91,.5),
             (4.38,.66),(5.2,1.03),(6,1.57),(6.86,2.46),(7.55,3.55),(8.06,4.83),
             (8.4,6.12),(8.5,6.49),(8.61,6.63),(8.59,6.73),(8.43,6.77),
             (8.32,6.67),(8.1,6.02),(7.82,4.93),(7.29,3.7),(6.52,2.56),
             (5.5,1.61),(4.23,1.03),(3,.89),(0,.89)]
    F.place(K.lathe(profile,milk,192,name='Enamel • flared bowl',sm=62),root)
    for radius,z,thick in [(8.5,6.689,.157),(8.39,6.04,.035),(8.33,5.86,.018),(3.822,.086,.044)]:
        F.ring(root,'Enamel • rolled rim',radius,z,thick,blue)
    # Transfer print follows the taper of the bowl. Each brush mark has a
    # backing just inside the glaze, so the print works from all angles.
    def mark(a,x,z,rx,ry,turn,m):
        q=pillow((rx,ry,.015),.92,18,7)
        u,v,d=q.transpose(2,0,1)
        h=z+sin(turn)*u+cos(turn)*v
        r=np.interp(h,*reversed(list(zip(*profile[7:16]))))+.022+d
        t=a+(x+cos(turn)*u-sin(turn)*v)/r
        surface(root,'Enamel • brush',xyz(r*sin(t),-r*cos(t),h),m)
    for i in range(8):
        a=i*pi/4
        for side in [-1,1]:
            for j in range(3):
                mark(a,side*(1.06+.39*j),4.47+.18*j,.51-.047*j,.134,side*(1.08 if j==1 else .22),leaf if j else blue)
            mark(a,side*2.34,5.07,.19,.14,side*.47,red)
        for j in range(6):
            t=j*tau/6+.27
            mark(a,.46*cos(t),4.55+.45*sin(t),.48,.29,t,red)
        mark(a,0,4.55,.295,.27,0,yellow)
    ladle=spoon(root,F.finish('Soup spoon • persimmon','#e83913',.216,.47))
    pose(ladle,(3.57,3.39,Z-1.91),(.29,0,-.56))


def broth(root,rng,study):
    hot=spice('Laksa • coconut and rempah',['#bc4308','#ec7615','#ffb641','#ffce75','#ffe2af'],2.21,.127,.22,.45,.17)
    profile=[(0,1.14),(4,1.14),(5.43,1.62),(6.47,2.56),(7.3,3.8),(7.81,4.96),
             (8.01,Z+.074),(7.97,Z+.04),(7.89,Z+.009),(7.6,Z),(0,Z)]
    F.place(K.lathe(profile,hot,208,name='Laksa • opaque stock',sm=54),root)
    oil=F.finish('Laksa • clear chilli oil','#fff3d9' if study==3 else '#ffefcd',.113,.37,trans=.98,ior=1.413,coat_rough=.068)
    # A film with its own lower interface and raised, irregular lenses.
    F.place(K.lathe([(0,Z+.001),(7.71,Z+.001),(7.92,Z+.021),(7.94,Z+.043),
                     (7.77,Z+.027),(7.54,Z+.017),(0,Z+.017)],oil,192,name='Laksa • oil film',sm=48),root).visible_shadow=False
    slick=F.finish('Laksa • separated fat','#eb3c04',.137,.61,trans=.57,ior=1.444,coat_rough=.061)
    for i in range(59):
        a=rng.uniform(0,tau)
        w=rng.uniform(.081,.46)
        d=rng.uniform(4,7.91-w)
        p=pillow((w,w*rng.uniform(.35,.99),rng.uniform(.017,.032)),.8,30,8)
        x,y,z=p.transpose(2,0,1)
        s=1+.236*sin(x*8+i)*cos(y*9)+.083*sin(y*13+2*i)
        pose(surface(root,'Laksa • oil island',xyz(x*s,y*s,z),slick),
             (d*cos(a),d*sin(a),Z+.026),(0,0,a+1.14))
    beads(root,rng,slick,Z+.026,7.98,1730,'Laksa • pepper oil',2.06)
    dust=F.finish('Rempah • toasted prawn','#852507',.28,.43)
    beads(root,rng,dust,Z+.024,7.96,1580,'Laksa • hae bee',.89)
    if study!=3:
        cream=F.finish('Laksa • split coconut','#ffce78',.154,.57,.27)
        beads(root,np.random.default_rng(62),cream,Z+.025,7.95,2040,'Laksa • milk curds',1.33)
    foam=F.finish('Laksa • foam','#ffe0a0',.135,.64,trans=.46,ior=1.35)
    bubbles=[]
    for i in range(800):
        a=rng.uniform(0,tau)
        r=.017+.113*rng.random()**3
        d=7.97-r-rng.uniform(.01,max(.042,.26+.21*cos(a*7)+.13*sin(a*13)))
        bubbles.append(((d*cos(a),d*sin(a),Z+.034),(r,r,r*.69),(0,0,0)))
    batch(root,'Laksa • coconut froth',foam,bubbles,9,5)


def noodles(root,rng,study):
    m=spice('Bee hoon • coconut stain',['#ffca74','#fff3c7','#fffbe6'],1,.021,.22,.55,.31,scatter=.069)
    for i in range(64):
        a=rng.uniform(0,tau)
        d=rng.uniform(1.8,5.12) if study==1 else rng.uniform(2.74,5.94)
        arc=rng.uniform(3.5,6.5)
        t=np.linspace(-1,1,32)
        phase=rng.uniform(0,tau)
        x=t*arc*.5
        y=.65*sin(3*t+phase)+rng.uniform(-.89,.89)*t*t
        z=Z+rng.uniform(-.16,.249)+.16*cos(t*4+phase)-.57*t*t
        p=xyz((d-y)*cos(a)-x*sin(a),(d-y)*sin(a)+x*cos(a),z)
        r=rng.uniform(.116,.154)*(1-.09*t**18)
        tube(root,'Bee hoon • cut rice noodle',m,p,r,n=12)


def prawns(root,study):
    mat=spice('Prawn • poached',['#d28e66','#fff5e8','#ffffff'],8,.114,.27,.52,.19,stretch=(1,1,2))
    t=np.linspace(0,1,114)[:,None]
    u=np.arange(44)[None,:]*tau/44
    for i,(pos,rotation,scale) in enumerate([
            ((-2.63,-2.28,Z+.23),(.22,.24,-.46),1.05),
            ((1.11,-2.84,Z+.27),(-.24,-.23,1.53),1),
            ((-1.81,1.36,Z+.27),(.04,-.32,-1.55),.92)]):
        # Six curved myotomes, transverse folds inside the curl and a
        # blanched dorsal stripe on the outside. The tail tapers sharply.
        a=4.55*t-2.31
        b=1.218-.28*t**3+.07*sin(7*t+i)
        phase=6.08*t-.12*cos(u)+.063*sin(2*u+.6)+.026*sin(5*u+i+28*t)
        fold=exp(-(sin(pi*phase)/.25)**2)
        radius=np.interp(t,[0,.023,.09,.3,.57,.83,.98,1],[.36,.64,.78,.817,.665,.495,.26,.07])
        r=radius*(1-.115*fold+.023*sin(6*u+16*t)+.018*sin(12*u+42*t))
        r*=1-.124*exp(-((np.minimum(u,tau-u)/.19)**2))
        d=b+r*cos(u)
        p=xyz(d*cos(a),d*sin(a),-r*sin(u)*.93+.07*sin(t*11+i))
        band=(.41+.36*cos(u)+.32*sin(tau*phase-.38)+.07*sin(u*3-31*t)
              +.058*cos(14*u+61*t)-.18*fold-.25*exp(-(sin(u/2)/.12)**2))
        col=ramp(band,(.12,'#fff4dd'),(.34,'#ffdac1'),(.49,'#ff946b'),(.78,'#f65728'),(1.1,'#de3f11'))
        if study!=1:
            tooth=.04*sin(8*u+43*t)+.055*cos(16*u+87*t)+.095*sin(11*u-66*t)
            col=ramp(band+tooth,(.08,'#fff4d6'),(.33,'#ffe9c8'),(.51,'#ffad68'),(.84,'#f8742d'),(1.11,'#dc4112'))
            p=wrinkle(p,i,.024,16)
        pose(surface(root,'Prawn • curled tail',p*scale,mat,col),pos,rotation)


def toppings(root,rng,study):
    cake=spice('Fish cake • golden rim',['#f0a538','#fff7db','#fffce7'],5,.085,.25,.51,.14)
    for i in range(5):
        p=pillow((2.23,.551,.184),.59,52,24)
        x,y,z=p.transpose(2,0,1)
        p[:,:,2]+=.039*x*x+.074*sin(3*y+i)
        c=mix(tint('#fff4d5'),tint('#d28530'),smooth(.434,.548,abs(y)))
        pose(surface(root,'Fish cake • thin slice',p,cake,c),
             (2.24+i*.522,-.34+i*.57,Z+.08+i*.097),(.65+.12*sin(i),.08+.096*cos(i),-1.13+i*.164+.16*cos(2*i)))
    tofu=spice('Tau pok • sponge',['#8b3d05','#d17a15','#ffd259','#ffe299'],5.8,.52,.39,.44,.12)
    for i,(x,y,a) in enumerate([(-4.92,1.16,.4),(-3.8,3.28,-.57),(-.98,4.73,.29)]):
        p=pillow((1.49,1.06,.94),.43,61,36) if study==1 else pillow((1.53,.964,.81),.43,84,53)
        p=wrinkle(wrinkle(p,i,.16,4),i+3,.086,12)
        col=mix(tint('#e38321'),tint('#fffde7'),smooth(-.34,.421,p[:,:,2]))
        if study!=1:
            p,pores=sponge(p,np.random.default_rng(i+84),380,.079,.68)
            col*=1-.58*pores[:,:,None]
        pose(surface(root,'Tau pok • soaked puff',p,tofu,col),(x,y,Z+.13),(.34,.23,a))
    paste=spice('Sambal • belacan',['#200700','#520f02','#902007','#d54004'],6.2,.48,.26,.7,.04)
    p=wrinkle(wrinkle(pillow((1.65,1.23,.69),.8,55,26),6,.181,4),8,.107,12)
    pose(surface(root,'Sambal • spoonful',p,paste),(.82,3.31,Z+.32),(.14,.02,.36))
    chunks=[]
    for i in range(190):
        a=rng.uniform(0,tau)
        d=rng.random()**.55
        x,y=d*cos(a)*1.61,d*sin(a)*1.21
        z=.23+.65*(1-d*d)**.5+.21*y+rng.uniform(-.05,.22)
        b=rng.uniform(.038,.17)
        chunks.append(((x+.82,y+3.31,Z+z),(b,b*.79,b*.71),(a,a,d)))
    batch(root,'Sambal • crushed chillies',paste,chunks,7,4,.72)
    if study!=1:
        return chiffonade(root,rng)
    for i,c in enumerate(('#224211','#386917','#71912b')):
        m=F.finish('Daun kesum • chiffonade',c,.31,.44,.11)
        leaves=[]
        for _ in range(67-17*i):
            a=rng.uniform(0,tau)
            d=rng.random()**.61
            x,y=1.63*d*cos(a),1.29*d*sin(a)
            z=Z+.32+1.02*(1-d*d)**.56+rng.uniform(-.09,.17)
            if rng.random()<.24:
                x*=3.7
                y*=3.98
                z=Z+.045
            leaves.append(((x+.06,y+.17,z),(rng.uniform(.13,.48),rng.uniform(.033,.092),.019),
                           (rng.uniform(-.56,.56),rng.uniform(-.48,.48),rng.uniform(0,tau))))
        batch(root,'Daun kesum • slivers',m,leaves,9,5,.52,2.4)


def chiffonade(root,rng):
    height=garnish_bed(root,('Prawn •','Fish cake •','Bee hoon •','Tau pok •','Sambal •'),Z+.043)
    for i,c in enumerate(('#143816','#275125','#4a7029')):
        m=F.finish('Daun kesum • chiffonade',c,.32,.4,.15)
        leaves=[]
        for _ in range(89-23*i):
            a=rng.uniform(0,tau)
            d=rng.random()**.61
            x,y=1.48*d*cos(a),1.12*d*sin(a)
            fall=rng.random()<.29
            if fall:
                x*=3.4
                y*=4.08
            x+=.26
            y+=.23
            w=rng.uniform(.128,.474)
            yaw=rng.uniform(0,tau)
            h=[height(x+s*w*cos(yaw),y+s*w*sin(yaw)) for s in (-.84,0,.84)]
            z=max(h[1],(h[0]+h[2])*.5)+.015
            lift=.01 if fall else (1-d*d)*rng.uniform(.04,.45)
            pitch=np.clip(np.arctan2(h[0]-h[2],1.68*w),-.82,.82)
            leaves.append(((x,y,z+lift),(w,rng.uniform(.035,.082),.017),
                           (rng.uniform(-.42,.42),pitch,yaw)))
        batch(root,'Daun kesum • slivers',m,leaves,10,5,.48,2.56)


def build(study=0):
    root=base('Katong laksa')
    rng=np.random.default_rng(328)
    enamel(root)
    if study!=1:
        next(o for o in root.children if o.name.startswith('Chinese soup spoon')).location.z+=.29
    broth(root,rng,study)
    noodles(root,rng,study)
    prawns(root,study)
    toppings(root,rng,study)
    for o in root.children_recursive:
        if o.name.startswith('Laksa • oil island'):
            o['piece_part']='oil'
            o['rest']=o.location[:2]
    return uv_finish(root)


def move(root,t):
    """Two beats of convection carrying the tiny lenses over the stock."""
    for i,o in enumerate(x for x in root.children_recursive if x.get('piece_part')=='oil'):
        dx,dy=o['rest']
        o.location.x=dx+.155*(sin(i*2.4+t*2.8)-sin(i*2.4))
        o.location.y=dy+.12*(cos(i+t*2.35)-cos(i))

