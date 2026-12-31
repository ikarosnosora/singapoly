"""Choeropsis liberiensis. A steep poll, eyes well down the sides of the
face, broad damp lips and two folds of skin at the neck. Feet in world space.
"""
from math import pi,sin,cos,asin,atan2
import numpy as np
from mathutils import Vector as V
from models.zoo_coat import joint,sculpt,mat,oval,eye,stroke,paint,ramp,SIDES


def hide():
    return mat('Hippo hide','#554953',.34,coat=.46,coat_rough=.194,bump=.131,
               bump_scale=103,sss=.026,spec=.39)


def jaws(body):
    h = joint(body,'Occiput',(.412,0,-.046))
    jaw = joint(h,'Mandible',(.047,0,-.031))
    wet = hide()
    lip = mat('Mauve','#63515A',.34,coat=.45,coat_rough=.164,bump=.10,bump_scale=123)
    flesh = mat('Gingiva','#A7525B',.4,coat=.48,coat_rough=.19,sss=.06)
    tongue = mat('Tongue','#D47478',.42,bump=.12,bump_scale=76,coat=.4,sss=.062)
    mouth = mat('Buccal cavity','#612933',.49,coat=.27)
    horn = mat('Canines','#EED8B1',.34,coat=.6)
    pore = mat('Pore','#342331',.45,bump=.08)
    skull = sculpt(h,'Temple',wet,[(-.160,.015,.015,.036),(-.12,.119,.12,.045),
        (-.042,.195,.177,.053),(.03,.204,.186,.053),(.095,.19,.166,.063),
        (.153,.176,.149,.047),(.234,.158,.108,.03),(.32,.13,.078,.037),
        (.413,.012,.011,.030)])
    # The upper and lower lips close against two near-flat mucosal surfaces.
    sculpt(h,'Broad muzzle',wet,[(.104,.045,.021,.039),(.185,.158,.080,.008),
            (.265,.183,.108,.028),(.334,.196,.117,.031),(.407,.178,.10,.032),
            (.458,.115,.056,.03),(.476,.026,.015,.019)],
           warp=lambda x,y,z:(x,y,z if z>=-.024 else -.024+.43*(z+.024)))
    sculpt(jaw,'Chin',lip,[(-.113,.014,.014,-.004),(-.08,.136,.067,-.009),
            (.006,.192,.116,-.017),(.124,.17,.09,-.044),(.262,.163,.069,-.043),
            (.346,.147,.048,-.034),(.393,.097,.035,-.033),(.407,.019,.011,-.029)],
           warp=lambda x,y,z:(x,y,z if z<=0 else z*.23))
    oval(h,'Roof of mouth',mouth,(.256,0,-.023),(.189,.14,.028),sub=4)
    oval(jaw,'Floor of mouth',flesh,(.211,0,.004),(.193,.149,.023),sub=4)
    oval(jaw,'Tongue',tongue,(.18,0,.031),(.155,.113,.039),sub=4)
    oval(h,'Throat',mouth,(.116,0,-.059),(.093,.144,.112))
    # One incisor on each side of the lower midline, short rounded tusks.
    for s in SIDES:
        stroke(jaw,'Lower canine',horn,[(.290,s*.102,.000),(.33,s*.114,.048),
               (.334,s*.111,.088),(.314,s*.104,.125)],[.025,.021,.014,.003])
        oval(jaw,'Incisor',horn,(.35,s*.037,.028),(.019,.016,.026),(0,.47,0))
        oval(h,'Milk tooth',horn,(.373,s*.093,-.042),(.017,.021,.029))
        for i in range(3):
            oval(jaw,'Molar',horn,(.13+.038*i,s*.099,.021),(.019,.018,.013))
        # Glazed, asymmetrical nares rise just above the snout.
        oval(h,'Nasal pad',wet,(.385,.088*s,.098),(.064,.048,.040),(0,.34,s*.15))
        oval(h,'Nostril',pore,(.402,.087*s,.133),(.024,.014,.006),(0,.49,s*-.36))
        for j in range(11):
            a = .31+.069*j
            p = (.334+.131*cos(a),s*.179*sin(a),.022+.019*sin(4*j))
            oval(h,'Follicle',lip,p,(.005,.005,.005),sub=2)
            if j%2:
                stroke(h,'Bristle',lip,[p,(p[0]+.01,p[1]+s*.008,p[2]-.004),
                        (p[0]+.016,p[1]+s*.018,p[2]-.014)], [.00135,.001,.0002])
    eyes,ears = [],[]
    for s in SIDES:
        oval(h,'Eyelid',wet,(.122,s*.138,.114),(.070,.043,.060),(0,.17,s*.26))
        eyes.append(eye(h,(.150,s*.163,.120),.026,s,.895,'#553423','#604451'))
        ear = joint(h,'Ear',(-.047,s*.136,.181))
        ears.append(ear)
        oval(ear,'Shell',wet,(0,0,.036),(.026,.047,.060),(0,.096,.25*s))
        oval(ear,'Ear | hollow',lip,(.019,s*.006,.043),(.012,.034,.041),(0,.09,.25*s))
        oval(ear,'Ear | well',pore,(.027,s*.006,.039),(.007,.022,.03))
        stroke(ear,'Folded rim',wet,[(.025,.039*cos(a),.046+.043*sin(a))
                for a in [-.92,-.09,.68,1.45,2.22,2.99,3.78,4.54]],[.003,.009,.011,.011,.011,.008,.005,.003])
    return h,jaw,eyes,ears


def rig(group,action):
    wet = hide()
    body = joint(group,'Centre of mass')
    barrel = sculpt(body,'Barrel',mat('Slate','#504553',.37,coat=.49,coat_rough=.195,
              bump=.116,bump_scale=107,spec=.37),[
        (-.551,.009,.013,-.041),(-.529,.11,.106,-.032),(-.448,.217,.207,-.016),
        (-.314,.273,.251,.011),(-.107,.304,.298,.016),(.07,.291,.286,.02),
        (.222,.258,.257,.011),(.301,.233,.238,0),(.355,.205,.205,-.021),
        (.389,.215,.205,-.033),(.42,.2,.19,-.044),(.44,.17,.17,-.046),
        (.473,.134,.126,-.05),(.49,.043,.043,-.049)],seg=52)
    paint(barrel,('#504553','#564A55','#946A71'),lambda x,y,z:np.clip(.52-z*2,0,1)+np.clip((-z-.19)*12,0,1))
    tail = joint(body,'Tail',(-.505,0,.054))
    stroke(tail,'Switch',wet,[(0,0,0),(-.051,0,-.042),(-.066,0,-.133),
           (-.055,0,-.185)],[.027,.019,.012,.006])
    for j in range(8):
        stroke(tail,'Tail | wisp',wet,[(-.057,.004*cos(j),-.16),(-.065,.007*sin(j),-.184),
                (-.066+.021*sin(j),.014*cos(j),-.213+.011*sin(j))],[.003,.002,.0005])
    h,jaw,eyes,ears = jaws(body)
    feet = []
    nail = mat('Hoof','#9D8280',.37,coat=.22)
    for i in range(4):
        limb = sculpt(group,'Column',wet,[
           (-.15,.008,.008),(-.04,.056,.063),(.216,.099,.117),
           (.518,.091,.091),(.82,.064,.071),(.99,.069,.079),(1.06,.03,.033)],
           axis='Z',seg=28,warp=lambda x,y,z:(x+.026*sin(pi*z)*(-1 if i>=2 else 1),y,z))
        foot = joint(group,'Four toes')
        oval(foot,'Heel',wet,(0,0,.045),(.083,.073,.044))
        for j in (-1.5,-.5,.5,1.5):
            x = .069-.012*j*j
            oval(foot,'Toe',wet,(x,.034*j,.027),(.044,.025,.026),(0,0,.13*j))
            oval(foot,'Hoof',nail,(x+.033,.038*j,.021),(.015,.018,.015),(0,.26,.16*j))
        feet.append((limb,foot))

    def pose(f):
        u = f if action=='walk' else min(f,24)
        travel = .0265*(u-21) if u<18 or action=='walk' else -.0795*((24-u)/6)**2
        running = 1 if action=='walk' else 1-ramp(f,16,24)
        if action=='yawn':
            travel = running = 0
        wave = pi*u/10
        gape = 0 if action=='walk' else ramp(f,24,37)-ramp(f,41,52)
        preload = ramp(f,20,24)-ramp(f,24,28) if action!='walk' else 0
        body.location = (travel,.019*sin(wave)*running,.433-.014*cos(2*wave)*running+.027*gape)
        body.rotation_euler = (.04*sin(wave)*running,-.043*gape+.029*sin(wave)*running,0)
        h.rotation_euler = (0,.256+.058*sin(wave+.7)*running+.064*preload-.794*gape,-.048-.17*gape)
        jaw.rotation_euler.y = -.065+1.172*gape
        for i,s in enumerate(SIDES):
            eyes[i].scale.z = 1-.89*(ramp(gape,.4,.92))
            ears[i].location = (-.047+.062*gape,s*(.136+.008*gape),.181+.018*gape)
            ears[i].rotation_euler = (-s*(.31+.23*gape+.14*sin(f*.82+s)*running),.11,.26*s)
        tail.rotation_euler.x = .35*sin(.47*f)*running+.31*gape
        for i,(limb,foot) in enumerate(feet):
            front = i>=2
            x = .253 if front else -.324
            y = SIDES[i%2]*.143
            # A 20-frame lateral sequence, 13 frames of support. The last
            # landing is clipped to the resting footprint, never dragged.
            phase = (1,11,6,16)[i]
            # Finish the last short hind step at the stop, before the yawn.
            clock = u if action=='walk' else u+4*ramp(u,16,24)
            a = ((clock-phase)//20)*20+phase
            t = ramp(clock-a,0,7)
            def print_at(time):
                return .0265*(time+13.5-21) if action=='walk' or time+13.5<18 else 0
            p,q = print_at(a-20),print_at(a)
            lift = .072*sin(pi*t)*min(1,abs(q-p)/.29)
            if action=='yawn':
                p=q=lift=0
            foot.location = (x+p+(q-p)*t,y,lift)
            foot.rotation_euler.y = .22*sin(2*pi*t)*min(1,abs(q-p)/.29) if action!='yawn' else 0
            socket = body.location+body.rotation_euler.to_matrix()@V((x,y,0))
            delta = foot.location+V((0,0,.043))-socket
            limb.location = socket
            limb.rotation_euler = (-asin(delta.y/delta.length),pi-atan2(delta.x,-delta.z),0)
            limb.scale.z = delta.length
    return [body,h,jaw,tail,*eyes,*ears,*(o for pair in feet for o in pair)],pose


def build():
    root = joint(None,'Pygmy hippo')
    rig(root,'walk-yawn')[1](38)
    return [root,*root.children_recursive]

