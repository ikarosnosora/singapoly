"""Panthera tigris, Malayan population. Ground at zero, face towards -Y.
Four beats. Two weighted steps, a pause and an oblique look.

The silhouette, hanging flank and broken vs continuous stripes follow
refs/claude/tiger/study-04. The facial map follows 03/05/06 and the cat at
Zoo Negara in field-0. Stripes are laid out individually in skin coordinates.
"""
import numpy as np
from numpy import sin,cos,pi,exp,sqrt
from fx.night_safari import (X,Y,Z,tau,col,xyz,unit,mix,tint,spline,smooth,bell,
    ramp,Chart,surface,origin,key,joint,shell,wire,stroke,oval,capsule,swept,eye,finish)

INK = tint('151315')
CREAM = tint('F4EDD8')
GINGER = tint('C27634')


def pelt():
    return surface('sable undercoat',.68,.23,.29,1650,sheen=.095)


def groom(parent,name,p,c,rng,count,direction,length=8,radius=.69):
    """Roots are sampled from the coloured skin, including both edges of
    every stripe. A dense layer of tapered, closed guard hairs follows it."""
    q = Chart(p,1.)
    s = rng.uniform(0.,.999,count)
    a = rng.uniform(0,tau,count)
    pt,n = q.sample(s,a)
    q.points = np.broadcast_to(c,p.shape)
    dye = q.sample(s,a)[0]
    if callable(direction):
        direction = direction(pt)
    tangent = unit(direction-col((direction*n).sum(1))*n)
    if callable(length):
        length = length(pt)
    L = col(length*rng.uniform(.63,1.37,count))
    fuzz = rng.normal(0,.138,pt.shape)
    end = pt+L*(tangent*.93+fuzz+n*.43)
    base = pt-n*.82
    across = unit(np.cross(end-base,n)+rng.normal(0,.14,pt.shape))
    width = col(radius*rng.uniform(.56,1.18,count))
    a = (np.arange(3)*tau/3)[None,:,None]
    d = (cos(a)*across[:,None,:]+sin(a)*unit(np.cross(end-base,across))[:,None,:])*width[:,None,:]
    locks = np.stack((base[:,None,:]+d,end[:,None,:]+.047*d),axis=1)
    colour = dye*col(np.clip(rng.normal(1.,.257,count),.36,1.84))
    return shell(parent,name,locks,surface('guard hairs',.62,.19,0,sheen=.095),
                 colour[:,None,None,:]*np.array([.69,1.19])[None,:,None,None])


def outline(data,n=198,k=160):
    u = np.linspace(data[0][0],data[-1][0],n)[:,None]
    lo,hi,w = np.moveaxis(spline(data,u),-1,0)
    a = np.arange(k)*tau/k
    return xyz(w*sin(a),u,(lo+hi)/2+(hi-lo)*cos(a)/2),u,a


def band(x,y,rows):
    """A pointed stroke with a drawn centre line and variable width."""
    u,c,w = zip(*rows)
    mid = np.interp(y,u,c)
    radius = np.interp(y,u,w,left=0,right=0)
    return smooth(1.3,-1.3,abs(x-mid)-radius)*(radius>0)


# Longitudinal station, underside, spine, half breadth
TORSO = [(-452,357,409,30),(-416,301,454,97),(-370,273,481,112),
         (-307,226,506,126),(-261,204,528,132),(-205,194,537,140),
         (-141,196,511,134),(-72,189,500,124),(13,183,496,127),
         (85,180,492,129),(124,187,488,121),(176,202,484,110),
         (214,207,478,112),(281,236,477,116),(344,266,459,94),
         (383,314,427,68),(405,346,386,32),(409,359,372,8)]


def flank(y,a,rng):
    # Five slender neck stripes, two open forks over the blade, twelve
    # broken bars down the ribs. Shorter wedges come up from the belly.
    strips = [
        (-390,36,6,2.84,.2),(-345,67,4,2.65,.0),(-315,55,4,2.28,.0),
        (-287,73,8,1.84,.0),(-255,64,5,2.15,.0),(-226,56,4,1.67,.03),
        (-183,63,7,1.88,0),(-148,21,6,1.77,.15),(-105,14,8,1.45,.0),
        (-76,22,7,1.93,.32),(-50,50,7,2.54,.0),(-17,32,8,1.95,.0),
        (11,58,8,2.14,.31),(40,55,9,1.70,.0),(78,57,10,1.77,.0),
        (114,40,7,1.19,.0),(146,37,6,2.38,.16),(176,25,9,2.83,.0),
        (205,30,5,1.43,.0),(229,28,10,1.89,.0),(266,36,6,1.53,.0),
        (290,52,6,1.93,.04),(321,38,11,1.52,.0),(350,43,7,1.74,.0)]
    h = abs((a+pi)%tau-pi)
    side = np.sign(sin(a))
    mask = np.zeros_like(y+h)
    yp = y+1.31*sin(18*h+y*.17)+rng.normal(0,.92,mask.shape)
    for i,(u,advance,w,end,start) in enumerate(strips):
        f = (h-start)/(end-start)
        mid = u+advance*sin(f*1.57)+sin(f*5+i)*15*f+side*f*cos(i*6.7)*12+5*sin(8*f+i)*f
        width = w*(.80+.22*sin(9*f+i)+.18*cos(5*f+i))*(1+.55*bell(f-.66,.22))
        width *= smooth(1,.77,f)*(smooth(0,.23,f) if start else 1)
        mask = np.maximum(mask,smooth(1.9,-1.8,abs(yp-mid)-width)*(width>.05))
        if i in (3,7,11,13,14,17,20):
            split = mid-32*(.89-f)
            width = 4.2*smooth(.23,.54,f)*smooth(.87,.77,f)
            mask = np.maximum(mask,smooth(1.6,-1.7,abs(yp-split)-width)*(width>.05))
    for i,(u,start,drift,width) in enumerate([(-196,1.41,-31,7),(-108,1.13,-43,12),
            (-52,.95,-28,16),(-20,1.59,-26,6),(16,1.36,-38,11),(57,1.13,-29,14),
            (104,1.18,-39,9),(138,1.55,-9,7),(230,1.54,-31,8),(300,1.2,-14,6)]):
        f = (h-start)/(2.84-start)
        mid = u+drift*f+6*sin(7*f+i)
        width = width*smooth(-.03,.49,f)*smooth(1,.78,f)
        mask = np.maximum(mask,smooth(2,-1.8,abs(yp-mid)-width)*(width>.01))
    tone = ramp(h,(0,'B96528'),(.55,'BE6929'),(1.4,'CE7D33'),(1.95,'E29E62'),(2.31,'F0E3D3'))
    bib = smooth(-238,-420,y)*smooth(1.32,2.16,h)
    return mix(mix(tone,CREAM,bib),INK,mask)


def torso(parent,rng):
    p,y,a = outline(TORSO,326,168)
    x = p[...,0]
    z = p[...,2]
    # Scapular ridge, ribcage, the flank hollow and loose ventral fold.
    x *= 1+.085*bell(y+222+(z-354)*.25,55)*bell(z-384,113)-.066*bell(y-157,49)*bell(z-305,69)
    z -= (15*bell(y-96,82)+6*bell(y+35,64))*bell(abs(x)-52,26)*smooth(265,192,z)
    z += 2*sin(y*.116+.069*x)*smooth(267,169,z)
    c = flank(y,a,rng)*col(rng.normal(.96,.088,x.shape))
    shell(parent,'barrel',p,pelt(),c)
    groom(parent,'flank coat',p,c,rng,50200,Y-.56*Z,9.2,.84)


# The nose bridge slopes back to a broad flat frontal plane. The skull
# broadens again below the zygomatic arches and tapers in behind the jaw.
SKULL = [(-612,341,356,16),(-596,316,373,38),(-572,304,393,55),
         (-548,305,425,67),(-528,298,461,81),(-511,299,483,95),
         (-477,293,502,110),(-435,292,508,113),(-398,303,495,101),
         (-363,334,473,76),(-348,363,436,47),(-340,391,417,22)]


def markings(p,rng):
    x,y,z = np.moveaxis(p,-1,0)
    X0 = abs(x)+rng.normal(0,.63,x.shape)
    u = X0+.76*sin(z*.25+y*.17)
    v = z+.68*sin(x*.17+y*.13)
    left = np.sign(x)
    front = smooth(-438,-505,y)
    white = np.maximum.reduce([bell(u-61,29)*bell(v-440,27)*front,
        smooth(370,322,v),smooth(-525,-477,y)*smooth(449,392,v)*smooth(-357,-420,y),
        bell(v-393,11)*bell(u-58,27)*front, bell(u-106,19)*bell(v-377,45)])
    base = mix(ramp(z,(300,'DC9E60'),(380,'C78241'),(480,'BA6829')),CREAM,smooth(.21,.74,white))
    # Tear track, eye surround, upper split, masseter bars.
    mask = np.zeros_like(z)
    for line in [
        [(368,37,0),(387,35,2),(404,41,4),(415,55,5),(421,82,4),(435,90,0)],
        [(410,73,2),(423,77,5),(438,70,3),(448,55,0)],
        [(416,40,0),(427,40,3),(438,47,2),(451,42,0)],
        [(433,39,1),(442,47,4),(448,64,4),(451,69,0)],
        [(450,67,0),(457,57,9),(467,45,11),(474,36,4),(478,32,0)],
        [(330,48,0),(343,58,3),(352,60,5),(359,78,4),(365,86,5),
         (377,89,5),(393,80,3),(411,86,7),(438,91,2),(448,86,0)],
        [(359,48,0),(370,63,3),(383,66,3),(389,75,0)],
        [(400,7,0),(421,11,1.7),(435,16,2.4),(451,10,3.5),(461,6,0)]]:
        mask = np.maximum(mask,band(u,v,line)*smooth(-460,-495,y))
    # A central dagger and several branching bars around the temples.
    for j,(y0,bow,w) in enumerate([(-523,60,5),(-501,38,6),(-477,29,5),(-455,19,4),(-426,20,6),(-394,30,4)]):
        q = np.clip(u/103,0,1)
        mid = y0+bow*q*q+3*sin(5*q+j)+left*2*q
        width = w*(1+.26*sin(11*q+j))
        mask = np.maximum(mask,smooth(1.6,-1.5,abs(y-mid)-width)*smooth(430,465,z))
    mask = np.maximum(mask,smooth(2,-1,u-4-2*sin(y*.2))*smooth(-550,-501,y)*smooth(452,490,z))
    for j,line in enumerate([
        [(308,-512,0),(337,-504,6),(363,-489,5),(367,-464,6),(384,-470,6),
         (408,-489,8),(431,-487,10),(458,-467,3),(472,-468,0)],
        [(297,-487,1),(331,-470,7),(365,-438,9),(410,-449,6),(435,-456,5),(465,-435,0)],
        [(299,-448,1),(329,-408,9),(370,-394,7),(412,-412,4),(451,-410,0)]]):
        mask = np.maximum(mask,band(y+2*sin(v*.16)+left*j,v,line)*smooth(67,98,u))
    rim = np.hypot((u-55)/22,(v-412-(u-55)*.25)/13)
    mask = np.maximum(mask,smooth(1.29,.94,rim)*front)
    return mix(base,INK,mask)*col(rng.normal(.97,.098,x.shape))


def ears(head,d,rng):
    base = np.array([d*88,-431,471])
    ear = joint(head,'pinna '+str(d),base)
    v = np.linspace(-1.53,1.53,55)[:,None]
    a = np.arange(76)*tau/76
    z = 28+39*sin(v)
    r = 31*cos(v)**.72
    p = base+xyz(d*(z*.31)+r*cos(a),.11*z+14*cos(v)*sin(a)+d*9*cos(a)*cos(v),z)
    c = mix(tint('1E1919'),tint('A1795E'),smooth(-.45,-.78,sin(a))*bell(z-27,23))
    spot = np.hypot((r*cos(a))/20,(z-43)/13.5)
    c = mix(c,CREAM,smooth(1.16,.82,spot)*smooth(.2,.59,sin(a)))
    shell(ear,'ocellus',p,pelt(),c)
    groom(ear,'ear velvet',p,c,rng,1350,Z,4,.59)
    a = np.linspace(0,pi,29)
    line = base+xyz(d*(9+12*sin(a))+30*cos(a),-2+9*d*cos(a),26+39*sin(a))
    wire(ear,'ear margin',line,3.5,pelt(),'A37141',ref=Y)
    t = np.linspace(0,1,4)[None,:,None]
    x = rng.uniform(-20,20,(65,1))
    path = base+xyz(d*7+x,-9+d*x*.31,17+rng.uniform(-6,12,(65,1)))+t*xyz(-x*.62,-8,23+sin(x)*9)
    wire(ear,'ear guard tufts',path,[.68,.5,.27,.02],pelt(),'E9D4B2',3,ref=X)


def muzzle(head,d,rng):
    p = capsule((d*29,-572,334),(34,40,26),39,56)
    x,y,z = np.moveaxis(p,-1,0)
    q = z-.12*abs(x)-.25*(y+590)
    dye = mix(CREAM,GINGER,smooth(330,350,q))
    dye = mix(dye,INK,bell(q-321,2.2)*smooth(13,37,abs(x)))
    shell(head,'vibrissa pad',p,pelt(),dye)
    groom(head,'muzzle coat',p,dye,rng,1200,d*X-.56*Z,3.6,.53)
    line = [(d*x,y,z) for x,y,z in [(0,-607,319),(18,-604,314),(42,-595,312),
                                      (56,-573,316),(63,-548,326),(71,-528,332)]]
    stroke(head,'lip line',line,[1,2.2,3.3,3.5,2,.4],surface('black lip',.41),'1F181B',n=29,ref=Z)
    t = np.linspace(0,1,13)[None,:,None]
    roots = []
    for i in range(3):
        for j in range(6):
            a = .16+.227*j+.06*i
            z = 329+i*5-1.2*j
            r = sqrt(1-((z-334)/26)**2)
            roots.append((d*(29+34*r*sin(a)),-572-40*r*cos(a),z))
    roots = np.array(roots)
    oval(head,'follicles',roots,np.tile((1.8,1.9,1.74),(18,1)),pelt(),'33231E',n=6,k=8)
    path = roots[:,None,:]+t*xyz(d*rng.uniform(65,114,(18,1)),rng.uniform(-89,17,(18,1)),rng.uniform(-8,38,(18,1)))
    path += t*t*xyz(-d*8,9,rng.uniform(-51,-8,(18,1)))
    wire(head,'whiskers',path,.055+.64*(1-t[0,:,0])**1.25,
         surface('ivory whisker',.35,.32,0),'E7DECB',5,ref=Z)


def head_model(parent,rng):
    head = joint(parent,'head',(0,-381,402))
    p,y,a = outline(SKULL,170,204)
    x,_,z = np.moveaxis(p,-1,0)
    sock = bell(abs(x)-54,21)*bell(z-412,15)*smooth(-476,-524,y)
    p[...,1] += 6*sock-7*bell(z-435,15)*bell(abs(x)-56,25)*smooth(-485,-530,y)
    x *= 1+.105*bell(z-357,39)*bell(y+462,58)
    c = markings(p,rng)
    shell(head,'skull',p,pelt(),c)
    groom(head,'cheek ruff',p,c,rng,23100,lambda p:Y+col(smooth(-545,-449,p[:,1]))*(-1.65*Z),
          lambda p:4+21*bell(p[:,1]+446,48)*bell(p[:,2]-344,43),.72)
    oval(head,'mandible',(0,-527,307),(52,70,14),pelt(),'302124')
    chin = capsule((0,-555,299),(51,49,19),24,38)
    shell(head,'chin',chin,pelt(),'E7D9BE')
    groom(head,'chin fluff',chin,tint('F4E8D4'),rng,1300,-Z+Y*.3,9,.62)
    for d in (-1,1):
        ears(head,d,rng)
        muzzle(head,d,rng)
        center = np.array([d*54,-540.4,412])
        eye(head,'amber',center,(d*.612,-1,.29),13.9,9.92,('87682C','B2AD6A'),'191317',.192*d,.59)
        stroke(head,'brow',[(d*x,y,z) for x,y,z in [(36,-548,412),(45,-542,423),
               (60,-536,425),(76,-526,427),(86,-512,431)]],[.6,3.1,3.4,2.4,.54],pelt(),'221918',ref=Z)
    nose = surface('rose leather',.38,.37,.24,1170)
    a = np.arange(50)*tau/50
    z = np.linspace(0,1,24)[:,None]
    p = xyz((3+24*sin(1.9*z)**1.4)*cos(a),-609+9*sin(a)-3*z,333+23*z+4*cos(a)**2*z)
    shell(head,'rhinarium',p,nose,mix(tint('221619'),tint('BB7464'),smooth(.3,.52,z)*smooth(.98,.83,abs(cos(a)))))
    for d in [-1,1]:
        stroke(head,'nostril',[(d*3,-619,336),(d*11,-619,343),(d*19,-618,347),
               (d*24,-616,353),(d*25,-613,357)],[.8,2.3,2.9,2.4,.45],nose,'28171A',ref=Y)
    stroke(head,'philtrum',[(0,-616,336),(0,-612,327),(0,-608,319)],[1.8,1.2,.8],nose,'25191A')
    return head


def tail(parent,rng):
    pivot = joint(parent,'tail',(0,343,396))
    knots = [(0,334,402,33),(13,396,379,32),(34,438,315,29),(72,478,218,26),
             (129,525,137,24),(205,563,105,21),(273,565,114,19),
             (322,552,138,18),(350,526,164,17),(350,508,179,11),(349,501,186,2)]
    u = np.linspace(0,10,160)
    data = spline(np.column_stack((range(11),knots)),u)
    p = swept(data[:,:3],data[:,3],46,X)
    a = np.arange(46)*tau/46
    y = u[:,None]+.072*sin(3*a+u[:,None]*1.3)
    c = mix(GINGER,CREAM,smooth(2.8,6.6,y))
    stripes = smooth(.03,-.03,sin(y*8.83+1.4*sin(y*1.64))-.23)
    c = mix(c,INK,np.maximum(stripes,smooth(8.9,9.0,y)))
    shell(pivot,'ringed tail',p,pelt(),c)
    groom(pivot,'tail pile',p,c,rng,4700,Y-Z,6.5,.65)


def bend(obj):
    # Additive longitudinal reach and flexion. Below the hock the skin,
    # toes and hairs follow the same planted point.
    v = np.empty(len(obj.data.vertices)*3,'f')
    obj.data.vertices.foreach_get('co',v)
    v = v.reshape(-1,3)*1000.
    z = v[:,2]+origin(obj.parent)[2]
    up = smooth(337,67,z)
    key(obj,'reach',v+col(up*180)*Y)
    key(obj,'flex',v+col(smooth(291,85,z))*Z*58+col(bell(z-177,76))*Y*27)
    obj['stride'] = obj.parent['piece_part']


def leg(root,d,front,rng):
    leg_name = ('fore' if front else 'hind')+str(d)
    if front:
        stations = [(0,76,-219,468,34,46),(1,89,-218,417,58,89),(2,93,-229,349,61,81),
                    (3,99,-215,276,54,70),(4,101,-196,219,48,56),(5,101,-222,164,38,46),
                    (6,99,-241,90,30,32),(7,99,-248,50,31,32),(8,99,-257,27,33,32)]
    else:
        stations = [(0,55,267,454,27,46),(1,66,270,402,57,89),(2,80,267,322,66,110),
                    (3,85,231,256,66,85),(4,90,235,207,54,65),(5,96,286,146,40,48),
                    (6,96,321,104,31,35),(7,96,307,61,25,27),(8,96,286,28,28,29)]
    joint_pos = (86*d,-228 if front else 266,378)
    o = joint(root,leg_name,joint_pos)
    s = np.linspace(0,8,97)[:,None]
    a = np.arange(90)*tau/90
    x,y,z,w,h = np.moveaxis(spline(stations,s),-1,0)
    bias = -d*(34 if front else -35)
    y = y+bias*smooth(380,40,z)
    p = xyz(d*x+w*cos(a),y-h*sin(a),z)
    angle = np.arctan2(sin(a),d*cos(a))
    stripe = np.zeros_like(p[...,0])
    if front:
        bars = [(404,37,6,1.79),(358,39,7,1.94),(306,29,6,1.47),(261,17,5,1.71),
                (213,22,4,1.14),(156,14,4,1.12),(108,9,3,.87)]
    else:
        bars = [(410,47,8,1.86),(362,60,9,1.99),(324,49,6,1.75),(288,51,9,2.12),
                (252,34,9,2.66),(215,27,8,2.93),(179,24,7,2.92),(148,11,6,2.8),(113,8,4,2.7)]
    for i,(z0,rise,w,extent) in enumerate(bars):
        f = (angle+1.54)/extent
        mid = z0+rise*sin(angle+.21)+4*sin(4*angle+.72*i)+rng.normal(0,.78,angle.shape)
        thick = w*smooth(1.43,.82,f)*smooth(-.84,-.22,f)
        stripe = np.maximum(stripe,smooth(2,-1.7,abs(z-mid)-thick)*(thick>.07))
    c = mix(GINGER,CREAM,np.maximum(smooth(125,21,z)*.49,smooth(.08,-.85,cos(angle))))
    c = mix(c,INK,stripe)
    bend(shell(o,leg_name+' muscle',p,pelt(),c))
    bend(groom(o,leg_name+' fur',p,c,rng,10200,-Z,7,.79))
    cx,cy = d*x[-1,0],y[-1,0]
    paw = joint(o,'paw '+leg_name,(cx,cy,34))
    base = capsule((cx,cy-16,27),(39,49,26.79),26,38)
    # The heel sweeps up the back of the wrist. Hair covers both the
    # dorsal curve and the toes, ending in the same buff as the pastern.
    base[...,2] += 9*smooth(28,54,base[...,2])*smooth(cy-51,cy,base[...,1])
    tone = mix(tint('D9B588'),tint('C08A58'),smooth(4,52,base[...,2]))
    shell(paw,'metacarpus',base,pelt(),tone)
    groom(paw,'pastern coat',base,tone,rng,1590,-Y-.86*Z,lambda p:5.2*smooth(1,9,p[:,2])+.1,.7)
    # Creases disappear between the toes when the foot takes the load.
    for offset in (-19,0,19):
        line = [(cx+offset,cy-80+abs(offset)*.22,15),
                (cx+offset,cy-69,24),(cx+offset,cy-54,28),
                (cx+offset*.95,cy-40,33)]
        stroke(paw,'toe division',line,[.15,.86,1.04,.16],pelt(),'634536',n=11)
    for j in [-1.5,-.5,.5,1.5]:
        pos = (cx+j*19,cy-58+7*abs(j),16.44)
        p = capsule(pos,(12.7,25,16.4),16,25)
        c = mix(CREAM,tint('B98451'),smooth(2,32,p[...,2]))
        shell(paw,'digit',p,pelt(),c)
        # Tip fur lies forward, flush with the ground.
        r = rng.uniform(-.85,1.3,222)
        a = rng.uniform(-pi,0,222)
        from_pad = xyz(12.7*cos(a)*cos(r),25*sin(a)*cos(r),16.4*sin(r))
        starts = pos+from_pad*.967
        end = starts+xyz(1.58*cos(a),-4.6,1.9*sin(r)-2.38)
        wire(paw,'toe velvet',np.stack([starts,end],1),[.63,.04],pelt(),
             ramp(r[:,None,None],(-.85,'E5CDA8'),(.82,'B67B42')),3)
    return o


def build():
    root = joint(None,'Malayan tiger')
    root['piece'] = 'tiger'
    rng = np.random.default_rng(423)
    travel = joint(root,'travel')
    body = joint(travel,'thorax',(0,5,340))
    torso(body,rng)
    head_model(body,rng)
    tail(body,rng)
    for d in [-1,1]:
        leg(travel,d,True,rng)
        leg(travel,d,False,rng)
    look(root,0)
    return finish(root)


def look(root,beat):
    t = np.clip(beat,0,4)
    stride = .5*smooth(0,1.42,t)+.5*smooth(1.03,2.52,t)
    shift = 176*stride
    turn = smooth(2.49,3.68,t)-.06*smooth(3.69,3.98,t)
    sway = sin(tau*stride)
    lift = sin(tau*stride)**2
    steps = {}
    # A hind paw leads each step. Its toes are taking weight as the
    # forepaw on that side leaves the ground.
    for label,start,end in [('hind1',0,.62),('fore1',.51,1.28),
                            ('hind-1',1.11,1.76),('fore-1',1.64,2.47)]:
        phase = float(np.clip((t-start)/(end-start),0,1))
        height = (.72 if label.startswith('hind') else .96)*sin(pi*phase)**1.6
        steps[label] = (shift-176*smooth(0,1,phase),height)
    for o in root.children_recursive:
        label = o['piece_part']
        if label=='travel':
            o.location.y = -shift*.001
        elif label=='thorax':
            o.location = (-.008*sway,.005,.340+.008*lift+.002*sin(2*t))
            o.rotation_euler = (.013*sway,.025*sway,.016*sway)
        elif label=='head':
            o.rotation_euler = (.065+.024*sway-.066*turn,-.033*turn,root.get('turn_side',1)*(.68*turn-.075+.026*sway))
        elif label=='tail':
            o.rotation_euler = (.076*sin(1.6*t),0,.21*sin(1.9*t-.89))
        elif label.startswith('pinna '):
            d = int(label.split()[1])
            o.rotation_euler.z = d*.20*bell(t-2.51-d*.13,.31)
        elif label.startswith('paw '):
            dy,h = steps[label.split()[1]]
            o.location = .001*(origin(o)-origin(o.parent)+dy*Y+58*h*Z)
            o.rotation_euler.x = .075*h
        elif 'stride' in o:
            dy,h = steps[o['stride']]
            k = o.data.shape_keys.key_blocks
            k['reach'].value = dy/180
            k['flex'].value = h

