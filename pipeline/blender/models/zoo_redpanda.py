"""Ailurus on a rain tree. Keep the hip heavy and the forepaws hooked.
The rust tear marks, cream cheeks and rings are dyed into both skin and fur.
"""
from math import pi,sin,cos
import numpy as np
from models.zoo_coat import (joint,mat,sculpt,oval,stroke,eye,comb,paint,ramp,SIDES)

SABLE = '#251C22'
RUST = '#B54921'
OCHRE = '#D56D2D'
CREAM = '#FFEBCB'


def flock(o,n,l,d,seed,dye=None,lift=.41):
    comb(o,n,l,.00215,d,seed=seed,lift=lift,curl=.06,drop=.082,lock=4,spread=.18,dye=dye)
    comb(o,n//2,l*1.22,.00126,d,seed=seed+452,lift=lift+.15,curl=.05,drop=.064,lock=2,spread=.13,dye=dye)


def fibres(tag,c):
    return mat('Ailurus | '+tag,c,.6,spec=.25,sheen=.19,bump=.08,bump_scale=133)


def markings(x,y,z):
    """Pale cheek fringe and two tapering, oblique russet streaks."""
    u = np.abs(y)
    base = np.clip(1.20+2*z,1,1.73)
    zone = np.clip((x+.044)*15,0,1)
    cheek = np.clip((.133-.54*u-z)*21,0,1)
    ruff = np.clip((u-.135)*17,0,1)*np.clip((.150-z)*12,0,1)
    white = np.maximum(ruff,cheek)
    white = np.maximum(white,np.exp(-((u-.077)/.048)**2-((z-.061)/.054)**2))
    white = np.maximum(white,np.clip((.09-u)*21,0,1)*np.clip((.087-z)*18,0,1))
    trail = np.exp(-((u-.104+.31*z)/.026)**4)*np.clip((.044-z)*28,0,1)
    return (1-zone)*base + zone*((1-trail)*(base*(1-white)+3*white)+.21*trail)


def head_rig(group):
    head = joint(group,'Red panda | atlas')
    face = sculpt(head,'Mask',fibres('Cinnamon',RUST),[
        (-.185,.026,.01,.018),(-.159,.128,.095,.019),(-.10,.187,.149,.016),
        (-.027,.227,.17,.01),(.044,.227,.17,.003),(.106,.188,.145,-.002),
        (.151,.137,.116,-.012),(.179,.089,.081,-.028),(.196,.016,.014,-.042)],
        steps=6,seg=64)
    colour = paint(face,('#622716',RUST,OCHRE,CREAM),markings)
    def flow(p,n):
        return np.column_stack([-np.ones(len(p)),p[:,1]*4.4,p[:,2]*3.2-.31])
    # Grade into dense, very short velvet as the hairs approach the eye.
    def length(p):
        x,y,z = p.T
        return .011+.028*np.clip((.19-x)*7,0,1)*np.clip(
             (((np.abs(y)-.101)/.071)**2+((z-.014)/.072)**2-.24),0,1)
    comb(face,10500,length,.00154,flow,seed=188,lift=.36,drop=.048,dye=colour)
    comb(face,4000,lambda p:length(p)*1.17,.001,flow,seed=411,lift=.51,lock=2,dye=colour)
    white = fibres('Porcelain',CREAM)
    lining = fibres('Ear tufts','#503327')
    soot = mat('Bear nose','#1A141A',.26,coat=.49,coat_rough=.19,bump=.09,bump_scale=150)
    snout = oval(head,'Muzzle',white,(.144,0,-.05),(.081,.106,.075),sub=4)
    comb(snout,2630,.012,.00138,(-.82,0,-.4),seed=932,lift=.35)
    sculpt(head,'Nose',soot,[(-.067,.006,.004,.220),(-.058,.023,.016,.223),
                (-.04,.036,.025,.225),(-.023,.038,.026,.223),(-.011,.029,.019,.218),(-.006,.009,.007,.214)],axis='Z')
    stroke(head,'Philtrum',soot,[(.224,0,-.056),(.224,0,-.074),(.218,0,-.087)],[.0035,.0025,.001])
    ears,eyes = [],[]
    for s in SIDES:
        eyes.append(eye(head,(.167,.100*s,.015),.024,s,.41,'#5D341E','#46261C'))
        oval(head,'Nostril',mat('Black coffee','#080608',.51),(.245,s*.021,-.043),(.006,.010,.005),(.36*s,0,s*.45))
        ear = joint(head,'Auricle',(-.052,s*.148,.105))
        ears.append(ear)
        shape = [(-.036,.07,.047),(.009,.083,.052),(.058,.074,.043),
                 (.102,.064,.037),(.133,.041,.025),(.145,.009,.006)]
        pinna = sculpt(ear,'Cream fringe',white,shape,axis='Z',steps=3)
        flock(pinna,728,.020,(-1,0,.49),123+s)
        hollow = sculpt(ear,'Ear | umber',lining,[(-.005,.036,.024,.035),(.026,.057,.023,.035),
            (.068,.043,.020,.043),(.106,.023,.017,.031),(.120,.006,.003,.025)],axis='Z',steps=3)
        flock(hollow,324,.012,(0,0,-1),13+s)
        whisker = mat('Silk','#F8E4C1',.55)
        for j in range(6):
            z = -.05-.009*j
            stroke(head,'Whisker',whisker,[(.19,.068*s,z),(.207+.006*cos(j),.117*s,z+.004),
                (.21-.006*j,.179*s,z+.011-.003*j),(.155+.026*sin(j*2),s*(.218+.028*cos(j)),z+.017-.010*j+.014*sin(5*j))],
                [.00135,.001,.00067,.00016])
    return head,eyes,ears


def brush(trunk):
    root = joint(trunk,'Tail | balance',(-.268,-.044,.008))
    tail = sculpt(root,'Brush',fibres('Tail',RUST),[
        (-.807,.006,.008,-.237,-.296),(-.786,.057,.060,-.236,-.299),
        (-.723,.086,.077,-.253,-.305),(-.58,.102,.091,-.297,-.306),
        (-.381,.105,.096,-.319,-.31),(-.204,.103,.087,-.301,-.307),
        (-.102,.09,.088,-.253,-.29),(-.047,.101,.112,-.20,-.235),
        (.017,.124,.125,-.157,-.170),(.072,.103,.099,-.110,-.118),
        (.113,.012,.012,-.070,-.080)
    ],axis='Z',steps=5,seg=32)
    def rings(x,y,z):
        a = z+.032*np.sin(10*x)+.027*np.sin(8*y)
        return np.clip(1+1.6*np.cos((a+.022)*pi/.086),0,2)
    colour = paint(tail,('#8E351A','#BF5822','#F1AC60'),rings)
    def sweep(p,n):
        d = np.clip((p[:,2]+.173)*6,0,1)
        return np.column_stack([-.12-.65*d,-.11-.58*d,-1+.72*d])
    flock(tail,5500,.065,sweep,215,colour,.49)
    return root


def rig(group,action):
    body = joint(group,'Red panda | rib cage',(-.042,0,.185))
    fur = fibres('Rust',RUST)
    trunk = sculpt(body,'Saddle',fur,[
        (-.376,.02,.01),(-.343,.102,.111),(-.267,.169,.153),
        (-.105,.191,.176,.009),(.064,.181,.175,.011),
        (.178,.167,.167,.006),(.267,.15,.143,.03),(.35,.08,.088,.04),(.392,.005,.009,.055)])
    colour = paint(trunk,(SABLE,'#63281A',RUST,OCHRE),
            lambda x,y,z:np.clip((z-.047*np.cos(x*16)+.011)*23+.97,0,2.82))
    flock(trunk,5800,.061,(-1,0,-.42),344,colour)
    brush_root = brush(body)
    h,eyes,ears = head_rig(group)
    black = fibres('Stockings',SABLE)
    claw = mat('Claws','#AB8F6D',.42)
    for s in SIDES:
        haunch = oval(group,'Stocking',black,(-.301,.091*s,.117),(.163,.109,.139),(0,.29,0))
        flock(haunch,1290,.042,(-.34,-.10,-1),19+s)
        arm = oval(group,'Sleeve',black,(.196,.116*s,.096),(.114,.086,.158),(0,-.49,0))
        flock(arm,936,.041,(.44,0,-1),43+s)
        paw = joint(group,'Grasp',(.306,.108*s,0))
        mitten = oval(paw,'Paw',black,(.018,0,.031),(.095,.067,.052))
        flock(mitten,600,.029,(.11,0,-1),240+s)
        for j in range(4):
            y = (j-1.5)*.028
            x = .083-.007*(j-1.5)**2
            oval(paw,'Digit',black,(x,y,.022),(.038,.019,.029))
            stroke(paw,'Hook',claw,[(x+.019,y,.021),(x+.038,y,.017),(x+.041,y,-.001)],
                   [.007,.006,.001])

    def pose(f):
        # Ears catch the sound, then the chin clears the branch. A delayed
        # movement of the tail counters the weight shift. The paws stay put.
        if action=='rest':
            f = 0
        up = ramp(f,7,21)-.14*ramp(f,21,26)
        look = ramp(f,15,25)
        tip = ramp(f,26,33)-ramp(f,38,48)
        body.rotation_euler.y = -.144*up
        body.scale.z = 1+.024*sin(.186*f)
        h.location = (.315-.073*up,-.052-.067*look,.229+.124*up)
        h.rotation_euler = (-.208*tip,.312-.444*up+.017*sin(f*.35),-.215-1.088*look+.341*ramp(f,37,47))
        brush_root.rotation_euler = (-.036*sin(.101*f),-.053+.119*sin(.113*f-.76),-.044*look)
        for j,s in enumerate(SIDES):
            flick = ramp(f,2+j*2,5+j*2)-ramp(f,6+j*2,11+j*2)
            ears[j].rotation_euler = (-s*(.45-.19*up+.14*flick),-.12,.24*s+s*.37*flick)
            eyes[j].scale.z = 1-.91*(ramp(f,35,37)-ramp(f,37,40))
    return [body,brush_root,h,*ears,*eyes],pose


def build():
    root = joint(None,'Ailurus')
    rig(root,'listen')[1](30)
    return [root,*root.children_recursive]

