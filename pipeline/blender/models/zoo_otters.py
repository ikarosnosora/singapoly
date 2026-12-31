"""Smooth-coated otters on the causeway. See refs/claude/zoo/otters.webm.
One linked family. The cycle is measured in distance between successive
footprints. Stopping and standing both end on the same pair of hind prints.
"""
from math import pi, tau, sin, cos
import numpy as np
from mathutils import Vector as V
from models.zoo_coat import (joint,place,mat,oval,eye,sculpt,stroke,leg,beam,
                              paint,comb,ramp,clone,SIDES)

COLOURS = ('#372522','#594039','#987360','#DAC3A6','#F6E4C8')
# (hip position at the stop, relative size, stride length, turn toward the shoe)
FAMILY = ((1.27,-.116,1.,1.19,-2.24),(.525,.097,.81,1.16,-1.91),
          (-.028,-.09,.66,1.25,-1.58),(-.642,.108,.74,1.24,-1.40),
          (-1.400,-.094,.93,1.29,-1.12))


def make_one(group):
    root = joint(group,'Lutrogale')
    spine = joint(root,'Haunches')
    head = joint(root,'Atlas')
    m = mat('Wet sable',COLOURS[0],.37,coat=.18,coat_rough=.28,bump= .064,
            bump_scale=89,sheen=.08,spec=.36)
    dark = mat('Chestnut','#402F2C',.39,coat=.13,coat_rough=.25,bump=.09,bump_scale=95)
    pad = mat('Otter palms','#342424',.46,bump=.09,bump_scale=78)
    body = sculpt(spine,'Mantle',m,[
        (-.190,.012,.014),(-.171,.084,.083),(-.116,.138,.14),
        (.02,.169,.173,.009),(.18,.165,.159,.004),(.335,.15,.14,-.003),
        (.441,.141,.135,.002),(.532,.124,.12,.030),(.635,.115,.105,.063),
        (.71,.06,.056,.08),(.728,.007,.006,.08)])
    def bib(x,y,z):
        edge = .072-.080*np.clip((x-.24)*3.4,0,1)
        return .50 + .36*np.cos(9*x) + .48*z + (2.2+1.1*x)*np.clip((x*.104-z-edge-.072)*15,0,1)
    dye = paint(body,COLOURS,bib)
    comb(body,5700,.052,.0023,(-1,0,-.17),lift=.235,drop=.015,dye=dye,spread=.118)
    skull = sculpt(head,'Broad crown',m,[
        (-.155,.007,.01),(-.14,.09,.065),(-.10,.151,.109),
        (-.03,.190,.141),(.044,.187,.145),(.102,.161,.119,-.006),
        (.155,.116,.084,-.02),(.2,.078,.061,-.035),(.219,.01,.008,-.035)])
    def cheeks(x,y,z):
        return .82+2.91*np.clip((.028-z-.085+.28*x+abs(y)*.125)*23,0,1)
    dye = paint(skull,COLOURS,cheeks)
    comb(skull,3800,.027,.00165,(-1,0,-.23),lift=.305,drop=.025,dye=dye,seed=98)
    ivory = mat('Vibrissae pads','#DEC3A3',.61,sheen=.22,bump=.085,bump_scale=160)
    nose = mat('Otter nose','#281B1C',.24,coat=.61,bump=.11,bump_scale=145)
    hole = mat('Nares','#0E0A0B',.65)
    oval(head,'Throat',ivory,(.125,0,-.075),(.093,.107,.055))
    oval(head,'Rhinarium',nose,(.222,0,.004),(.037, .064,.037),sub=4)
    whisker = mat('Vibrissa','#EADBBC',.51)
    for s in SIDES:
        oval(head,'Muzzle',ivory,(.168,s*.046,-.034),(.066,.068,.055))
        oval(head,'Nostril',hole,(.251,s*.034,.009),(.006,.014,.008),(s*.24,0,s*.54))
        eye(head,(.126,s*.118,.037),.026,s,.82)
        oval(head,'Pinna',dark,(-.06,s*.172,.041),(.043,.027,.048),(s*.3,0,s*.25))
        oval(head,'Ear canal',pad,(-.052,s*.194,.042),(.028,.012,.03))
        arc = [(-.052+.033*cos(t),s*.199,.042+.034*sin(t))
               for t in [.18,.81,1.57,2.32,3.14,4,4.8]]
        stroke(head,'Helix',m_ear(),arc,[.004,.010,.011,.011,.009,.007,.003])
        for j in range(10):
            z = -.014-.012*(j%4)
            u = (j//4)*.011
            x = .205-u-.006*(j%3)
            oval(head,'Follicle',dark,(x,s*(.094+u*.58),z),(.004,.004,.004),sub=2)
            stroke(head,'Mystacial whisker',whisker,[(x,s*.085,z),(x+.033,s*.14,z+.01),
                    (x+.015-j*.004,s*(.207+j*.004),z+.027-.007*j),
                    (x-.067-j*.002,s*(.227+.032*cos(j*1.7)),z+.023-.009*j)],
                   [.0022,.0017,.0012,.0003])
    tail = joint(root,'Rudder')
    sculpt(tail,'Tapered tail',dark,[(-.728,.006,.006,-.183,.055),(-.694,.022,.014,-.178,.075),
        (-.60,.035,.022,-.185,.106),(-.41,.052,.040,-.164,.086),
        (-.24,.066,.056,-.105,.016),(-.105,.087,.079,-.023),(.012,.065,.053)])
    moving = [root,spine,head,tail]
    claw = mat('Otter nails','#816958',.32)
    limb = mat('Mink','#4B3329',.50,sheen=.14,bump=.13,bump_scale=94)
    for front in (False,True):
        for s in SIDES:
            thigh = leg(root,limb,.077 if front else .087,'Brachium' if front else 'Haunch')
            shin = leg(root,limb,.053 if front else .066)
            oval(shin,"Elbow",limb,(0,0,.08),(.054,.054,.39))
            paw = joint(root,'Webbed forepaw' if front else 'Webbed hindpaw')
            oval(paw,'Metacarpus',pad,(.012,0,.032),(.068,.052,.033))
            for j in range(-2,3):
                x = .073-.007*j*j
                y = .022*j
                oval(paw,'Toe',dark,(x,y,.021),(.037,.016,.020),(0,0,.14*j),sub=2)
                oval(paw,'Nail',claw,(x+.031,y+.003*j,.015),(.013,.006,.006),(0,.22,.13*j),sub=2)
            moving.extend((thigh,shin,paw))
    return moving


def m_ear():
    return mat('Concha','#745245',.46)


def footfall(x,period,phase,front):
    # One anchor before and after the brake are shortened independently.
    # All other contacts are spaced by period. Foot x is fixed during support.
    y = x/period
    k = int(np.floor(y-phase))
    anchors = [j+phase for j in range(k-2,k+4) if abs(j+phase)>.53] + [0.]
    a,b = max(v for v in anchors if v<=y),min(v for v in anchors if v>y)
    t = ramp((y-a)/(b-a),.187,.813)
    return (a+(b-a)*t-y)*period, sin(pi*t)*(.10 if front else .126)


def pose(parts,params,f,action):
    root,spine,head,tail,*limbs = parts
    x,y,size,period,look = params
    # Integrate a four-frame linear deceleration, with a true dwell between.
    def coast(v):
        return v-2 if v>4 else max(0,v)**2/8
    dx = .245*coast(f-36) - .233*coast(14-f)
    dx += .71*x*ramp(abs(dx),0,1.80)
    lag = (1-size)*4
    rise = ramp(f,14+lag,22+lag)-ramp(f,30+lag,38+lag)
    turn = ramp(f,17+lag,25+lag)-ramp(f,30+lag,36+lag)
    if action=='run':
        rise = turn = 0
        dx = .176*f
    elif action=='look':
        dx = 0
        rise = turn = 1
    dist = dx/size
    root.location = (x+dx,y,0)
    root.scale = (size,)*3
    wave = tau*(dist/period-.045*x-.46)
    run = ramp(abs(dx),0,.36)
    flex = cos(wave)*run
    hip = .226+.041*flex+.014*run-.014*rise
    spine.location = (0,0,hip)
    pitch = .055+rise*(1.275+.087*x)-.114*flex+.026*sin(wave)*run
    spine.rotation_euler.y = -pitch
    stretch = 1-.10*sin(wave)*run+.017*rise
    spine.scale.x = stretch
    def point(u,v,w):
        return V((u*stretch*cos(pitch)-w*sin(pitch),v,hip+u*stretch*sin(pitch)+w*cos(pitch)))
    head.location = point(.636,0,.065)
    head.rotation_euler = (.065*turn*x,-.024-.103*rise-.04*flex-.053*sin(.78*f+x)*turn,look*turn)
    tail.location = (0,0,hip)
    tail.rotation_euler = (0,.020-(hip-.226)*.62+.058*run*(.5+.5*cos(wave-.57)),.165*sin(wave-.68)*run+-.20*x+.055*rise)
    for i in range(4):
        fore = i>=2
        s = SIDES[i%2]
        thigh,shin,paw = limbs[3*i:3*i+3]
        offset,lift = footfall(dist,period,(.45 if fore else 0)+.06*s+.045*x,fore)
        shoulder = point(.423 if fore else 0,s*(.100 if fore else .102),-.01)
        contact = V(((.456 if fore else 0)+offset,s*.112,lift))
        tuck = ramp(rise,.025,.88) if fore else 0
        rest = point(.330+.018*s*x,s*.079,-.179)
        paw.location = contact.lerp(rest,tuck)
        paw.rotation_euler = (0,1.25*tuck+.38*lift,s*(.11-.48*tuck))
        ankle = paw.location + V((0,0,.037))
        elbow = shoulder.lerp(ankle,.52)
        elbow.x += (-.043 if fore else .066)*(1-.52*tuck)
        elbow.z += .028*tuck
        beam(thigh,shoulder,elbow)
        beam(shin,elbow,ankle)


def rig(group,action):
    first = make_one(group)
    family = [first]
    for _ in FAMILY[1:]:
        copies = clone(first[0])
        family.append([copies[o] for o in first])
    def at(f):
        for parts,params in zip(family,FAMILY):
            pose(parts,params,f,action)
    return [o for animal in family for o in animal],at


def build():
    root = joint(None,'Otters')
    rig(root,'look')[1](26)
    return [root,*root.children_recursive]

