"""Mother and infant. The hanging arm and the loaded rope share a grip point.
The other hand and both feet land before the weight settles on the deck.
"""
from math import sin,cos,pi,atan2,asin
import numpy as np
from mathutils import Vector as V
from models.zoo_coat import (joint,mat,sculpt,oval,stroke,eye,comb,ramp,SIDES)


def russet(baby=False):
    return mat('Underfur','#A84919' if baby else '#783016',.67,sheen=.20,bump=.12,bump_scale=80)


def hair(o,n,l,guide=(0,0,-1),baby=False,mask=None,seed=52,drop=.20):
    m = mat('Copper silk','#DC7432' if baby else '#B44B1E',.53,
            spec=.34,sheen=.18)
    comb(o,n,l,.00235,guide,lock=5,seed=seed,spread=.105,lift=.32,curl=.082,drop=drop,
         mask=mask,material=m)
    fine = mat('Auburn tips','#F5A14B' if baby else '#C86529',.56,spec=.24)
    comb(o,n//2,l*1.18,.0013,guide,lock=2,seed=seed+118,spread=.16,lift=.4,curl=.085,
         drop=drop,mask=mask,material=fine)


def skin(baby=False):
    return mat('Palm lines','#945F4D' if baby else '#493437',.57,bump=.083,bump_scale=143)


def face(parent,baby=False):
    h = joint(parent,'Young | head' if baby else 'Mother | head')
    hull = oval(h,'Crown',russet(baby),(-.026,0,.021),(.202,.207,.222),sub=4)
    hair(hull,4700,.076,(-.52,0,-1),baby,lambda x,y,z:(x<.067-.046*z)&(z<.195))
    hair(hull,2450,.073 if baby else .058,(-1,0,.4),baby,lambda x,y,z:z>.135,seed=18,drop=.12)
    m = mat('Bare temple','#A57254' if baby else '#4C3938',.62,bump=.084,bump_scale=127)
    nose = mat('Septum','#845544' if baby else '#4C3633',.48,bump=.08,bump_scale=145)
    snout = mat('Long upper lip','#DEA780' if baby else '#684741',.56,bump=.066,bump_scale=93)
    shade = mat('Orbital fold','#7E503D' if baby else '#322024',.67)
    slit = mat('Lip seam','#3F241F' if baby else '#251417',.64)
    oval(h,'Face',m,(.074,0,.021),(.12,.179,.191),sub=4)
    # Low, wide mouth. A restrained seam across the prognathic upper lip.
    muzzle = sculpt(h,'Muzzle',snout,[
        (-.185,.008,.008,.154),(-.174,.074,.043,.159),
        (-.15,.116,.067,.156),(-.106,.142,.085,.156),
        (-.067,.140,.081,.157),(-.02,.106,.055,.155),(.018,.043,.015,.149)
    ],axis='Z')
    stroke(h,'Lip seam',slit,[(.240-.039*(i/6)**2,i*.020,-.112-.004*(i/6)**2) for i in range(-6,7)],
           [.001,.002,.003,.003,.003,.0035,.0035,.0035,.003,.003,.003,.002,.001])
    oval(h,'Flat nose',nose,(.202,0,-.035),(.031,.046,.031),sub=4)
    for s in SIDES:
        oval(h,'Nostril wing',nose,(.214,s*.031,-.042),(.020,.026,.019))
        oval(h,'Naris',slit,(.234,s*.026,-.043),(.006,.016,.006),(s*.47,0,0))
        oval(h,'Orbit',shade,(.154,s*.075,.051),(.028,.054,.043),(0,0,s*.35))
        r = .034 if baby else .027
        eye(h,(.172,s*.074,.052),r,s,.22,'#472413','#592E24' if baby else '#392226')
        stroke(h,'Lower lid',m,[(.183-.010*t*t,s*(.076+.041*t),.048-.030*(1-t*t))
                                 for t in (-1,-.5,0,.5,1)],[.002,.005,.006,.005,.002])
        oval(h,'Auricle',skin(baby),(-.016,s*.198,.016),(.038,.027,.051))
        oval(h,'Concha',shade,(-.004,s*.218,.016),(.021,.010,.032))
        # Hair flowing forward from the temples, clear of the eyelids.
        cheek = oval(h,'Ruff',russet(baby),(.043,s*.156,-.025),(.077,.043,.137))
        hair(cheek,650,.069,(-.15,.18*s,-1),baby,seed=33+s)
    return h


def link(parent,name,length,radius,seed,reverse=False):
    limb = joint(parent,name)
    fore = sculpt(limb,name+' | coat',russet(),[
        (-.14,.06,.06),(-.085,.78,.78),(.12,1.02,1),(.44,.96,.97),
        (.8,.83,.84),(1,.72,.72),(1.10,.12,.12)
    ],axis='Z',steps=3,seg=24,warp=lambda x,y,z:(x*radius,y*radius,z*length))
    hair(fore,1360,.103 if radius<.1 else .146,(.18,.24,-1 if reverse else 1),
         seed=seed,mask=lambda x,y,z:(z>-.01)&(z<length*.96),drop=.06)
    return limb


def align(o,p,q,length):
    v = V(q)-V(p)
    angle = atan2(v.x,v.z)
    if v.z<0 and angle<0:
        angle += 2*pi
    o.location = p
    o.scale.z = v.length/length
    o.rotation_euler = (-asin(v.y/v.length),angle,0)


def hand(parent,s,grip=False,baby=False):
    palm = joint(parent,'Grip' if grip else 'Knuckles')
    m = skin(baby)
    oval(palm,'Palm',m,(0,0,0),(.064,.05,.077),sub=3)
    nail = mat('Horn','#795347',.40)
    for j in range(4):
        z = .045-.029*j
        x = s*(.046+.007*sin(j))
        if grip:
            p = [(x,0,z),(1.5*x,-.042,z),(.82*x,-.087,z),
                 (-.48*x,-.082,z),(-.8*x,-.054,z)]
        else:
            x = (j-1.5)*.026
            p = [(x,0,-.024),(x,-.031,-.069),(x,-.032,-.107+.007*abs(j-1.4)),
                 (x,-.015,-.117+.007*abs(j-1.4)),(x,.008,-.110+.007*abs(j-1.4))]
            oval(palm,'Nail',nail,(x,-.043,-.091+.007*abs(j-1.4)),(.009,.004,.012),sub=2)
        stroke(palm,'Finger',m,p,[.017,.017,.015,.014,.010])
    stroke(palm,'Thumb',m,[(-s*.035,0,.025),(-s*.08,-.04,.002),
           (-s*.055,-.066,-.009),(-s*.03,-.059,-.026)],[.025,.022,.019,.013])
    return palm


def infant(back):
    rider = joint(back,'Infant',(.248,.073,.443))
    rider.scale = (.58,)*3
    belly = oval(rider,'Infant | belly',russet(True),(0,0,.015),(.17,.157,.279))
    hair(belly,1100,.103,baby=True)
    head = face(rider,True)
    head.location = (.179,-.21,.432)
    for s in SIDES:
        stroke(rider,'Clasp',russet(True),[(0,0,.156),(.198*s,-.115,.195),
               (.22*s,-.25,.16),(.19*s,-.39,.122)],[.063,.059,.048,.043])
        p = hand(rider,s,baby=True)
        p.location = (.19*s,-.39,.122)
        p.scale = (.65,)*3
        stroke(rider,'Infant | leg',russet(True),[(0,0,-.10),(.2*s,-.04,-.208),
               (.24*s,-.226,-.148)],[.081,.074,.048])
        oval(rider,'Infant | foot',skin(True),(.237*s,-.248,-.163),(.054,.044,.073))
    return rider,head


def rig(group,action):
    from fx.zoo_a import manila
    body = joint(group,'Mother | sacrum')
    fur = russet()
    trunk = sculpt(body,'Mother | shawl',fur,[
        (-.179,.045,.06),(-.145,.17,.193),(-.048,.248,.228),
        (.135,.267,.224),(.273,.229,.209),(.39,.213,.23),
        (.467,.194,.225),(.525,.116,.122),(.548,.033,.039)
    ],axis='Z')
    hair(trunk,4950,.165,(0,.15,-1),mask=lambda x,y,z:z>-.035)
    head = face(body)
    head.location = (-.041,-.126,.562)
    baby,small = infant(body)
    rope = joint(group,'Suspension',(-.266,-.014,2.43))
    manila(rope,[(0,0,0),(0,0,-1.066)],.026,11)
    for z in (-.973,-.988,-1.003):
        oval(rope,'Whipping',mat('Hemp','#A17545',.62),(0,0,z),(.036,.036,.012))
    k = [body,head,baby,small,rope]
    arms,legs = [],[]
    for s in SIDES:
        arm = (link(group,'Upper arm',.402,.103,6+s),link(group,'Forearm',.385,.086,37+s,True),
               hand(group,s,s<0))
        arms.append(arm)
        foot = hand(group,-s)
        foot.scale = (1.13,1.04,.98)
        leg = (link(group,'Thigh',.25,.103,100+s),link(group,'Shin',.203,.074,200+s,True),foot)
        legs.append(leg)
        k.extend([*arm,*leg])

    def pose(f):
        if action=='sit':
            f = max(f,29)
        flight = ramp(f,-9,24)
        seat = ramp(f,14,28)
        land = ramp(f,13,23)
        recover = ramp(f,28,36)
        watch = ramp(f,33,43)
        arc = -.362*cos(pi*flight)-.213
        arc = arc*(1-seat)-.026*seat+.024*sin((f-27)*.38)*seat*(1-recover)
        rope.rotation_euler.y = -arc
        grip = rope.location+V((.91*sin(arc),.042,-.91*cos(arc)))
        x = (.12+1.57*sin(arc))*(1-land)+.073*land
        z = (.354+.90*(1-cos(arc)))*(1-seat)+.171*seat+.018*recover
        body.location = (x,0,z)
        body.rotation_euler = (.054+.105*seat,.12*(1-seat)*sin(.194*f),-.11+.065*seat)
        head.rotation_euler = (-.056*watch,.025+.189*seat-.32*watch,
                                 -1.02-.35*seat-.51*watch)
        baby.rotation_euler = (.046,-.084-.094*sin(.24*f)*(1-recover),.04)
        small.rotation_euler = (.045,-.026,-1.48-.34*ramp(f,38,49))
        def local(x,y,z):
            return body.location + body.rotation_euler.to_matrix()@V((x,y,z))
        for j,s in enumerate(SIDES):
            upper,fore,palm = arms[j]
            sh = local(s*.216,-.019,.411)
            if s<0:
                palm.location = grip
                elbow = sh.lerp(grip,.516)+V((-.093-.106*seat,-.042,.022))
            else:
                palm.location = local(.462,-.27,-.053).lerp(V((.54,-.268,.120)),land)
                elbow = sh.lerp(palm.location,.50)+V((.130,.104,-.067))
                palm.rotation_euler = (.04,0,.23)
            align(upper,sh,elbow,.402)
            align(fore,elbow,palm.location,.385)
            thigh,shin,foot = legs[j]
            hip = local(.131*s,-.022,.006)
            knee = local(.217*s,-.188,.015+.125*seat+s*.037*(1-seat))
            foot.location = local(.118*s,-.28,-.126+.045*s).lerp(V((.133*s,-.316,.044)),land)
            foot.rotation_euler = (-1.44,0,s*.41)
            align(thigh,hip,knee,.25)
            align(shin,knee,foot.location,.203)
    return k,pose


def build():
    root = joint(None,'Mother and rider')
    rig(root,'swing')[1](42)
    return [root,*root.children_recursive]

