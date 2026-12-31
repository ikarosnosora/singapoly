"""Manis javanica. Ground origin, facing -Y. Three beats of scenting.

refs/claude/pangolin/wild-00 for the striations and lateral pinna, 02 for
the bare cheek, 03 and 07 for the nails, 06 for the tail and stagger.
"""
import numpy as np
from numpy import cos, sin, pi
from fx.night_safari import (X, Y, Z, tau, xyz, col, unit, smooth, mix, spline,
                             bell, ramp, tint, surface, Chart, joint, shell, oval,
                             wire, swept, stroke, eye, finish, key, origin)

# Station, centre X, ventral Y Z, dorsal Y Z, width, heading of tail.
SPINE = [
    (0,0,-362,491,-362,495,3,0),(8,0,-355,480,-355,504,15,0),
    (28,0,-337,476,-338,513,22,0),(58,0,-306,471,-313,533,34,0),
    (89,0,-278,464,-290,552,46,0),(120,0,-261,451,-249,563,53,0),
    (156,0,-253,432,-202,563,62,0),(204,0,-243,399,-129,552,80,0),
    (263,0,-232,350,-41,523,104,0),(327,0,-214,289,49,474,126,0),
    (396,0,-157,219,133,407,144,0),(477,0,-78,149,196,319,148,0),
    (536,0,-23,103,228,267,137,0),(597,0,71,56,257,213,117,0),
    (666,0,190,19,301,156,94,0),(738,-5,312,12,363,115,75,4),
    (820,-17,420,12,429,93,63,13),(913,-52,513,12,515,77,51,34),
    (995,-120,562,11,562,65,42,73),(1069,-194,562,10,561,55,34,106),
    (1139,-253,521,9,521,44,27,142),(1200,-275,469,9,469,36,20,170),
    (1240,-273,431,10,431,30,13,196),(1264,-261,412,17,412,21,2,213)
]


def anatomy():
    s = np.linspace(0,1264,380)[:,None]
    a = np.arange(100)*tau/100
    x,lo,b,hi,t,w,yaw = np.moveaxis(spline(SPINE,s),-1,0)
    yaw = np.radians(yaw)
    side = sin(a)*w
    ca = cos(a)
    z = (b+t)/2+(t-b)/2*ca
    z += (1.1*sin(s*.34+sin(a*6))+.32*sin(s*1.5))*smooth(-.4,-1,ca)*bell(s-260,130)
    p = xyz(x+side*cos(yaw),(lo+hi)/2+ca*(hi-lo)/2+side*sin(yaw),z)
    return Chart(p,1264)


def horn():
    m = surface('striated keratin',.36,.41,.18,920,coat=.086)
    n,l = m.node_tree.nodes,m.node_tree.links
    if not n.get('Fibrils'):
        attr = n.new('ShaderNodeAttribute')
        attr.attribute_name = 'Fibrils'
        attr.name = 'Fibrils'
        noise = n.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1.
        noise.inputs['Detail'].default_value = 2.8
        l.new(attr.outputs['Vector'],noise.inputs['Vector'])
        bump = n.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .27
        bump.inputs['Distance'].default_value = .0007
        l.new(noise.outputs[0],bump.inputs['Height'])
        l.new(next(q for q in n if q.type=='BUMP' and q!=bump).outputs[0],bump.inputs['Normal'])
        l.new(bump.outputs[0],n['Principled BSDF'].inputs['Normal'])
        mottling = n.new('ShaderNodeTexNoise')
        mottling.inputs['Scale'].default_value = 122.
        mottling.inputs['Detail'].default_value = 4.
        coords = n.new('ShaderNodeTexCoord')
        l.new(coords.outputs['Object'],mottling.inputs[0])
        contrast = n.new('ShaderNodeMapRange')
        contrast.inputs[1].default_value = .28
        contrast.inputs[2].default_value = .73
        contrast.inputs[3].default_value = .46
        contrast.inputs[4].default_value = 1.38
        l.new(mottling.outputs[0],contrast.inputs[0])
        value = n.new('ShaderNodeHueSaturation')
        l.new(contrast.outputs[0],value.inputs['Value'])
        value.inputs['Saturation'].default_value = .76
        bsdf = n['Principled BSDF'].inputs['Base Color']
        l.new(bsdf.links[0].from_socket,value.inputs['Color'])
        l.new(value.outputs[0],bsdf)
    return m


def plates(parent,label,chart,settings,rng,dim=1.):
    """Offset rows of individually cupped plates. Rounded free edge and a
    darker return on the underside. Horn grows from a buried proximal bed."""
    s,a,L,width,lift = (u[:,None,None] for u in np.array(settings).T)
    phase = rng.uniform(0,tau,s.shape)
    v = np.array([0,.18,.37,.57,.73,.84,.927,.977,1])[None,:,None]
    # Dorsal surface from left to right, then a thinner convex return.
    u = np.array([-.99,-.92,-.7,-.47,-.24,0,.24,.47,.7,.92,.99,.94,.57,0,-.57,-.94])
    y = np.array([.18,.72,.93,1,1,1,1,1,.93,.72,.18,-.15,-.21,-.27,-.21,-.15])
    arc = np.interp(v,[0,.18,.37,.57,.73,.84,.927,.977,1],[.60,.84,.96,1,.91,.71,.49,.235,.065])
    across = u*arc
    angle = a+width*(across+.05*v*sin(phase)+.025*sin(phase+6*v))
    pos = s+L*(v+.022*sin(phase+9*u)*v**4)
    bed,normal = chart.sample(np.minimum(pos,chart.end-.05),angle)
    level = lift*(-.42+1.35*v+.32*(1-across**2)*sin(pi*v)+
                  (.60-.41*v)*y+.034*cos(21*across+phase)+.026*sin(23*v+phase))
    p = bed+normal*col(level)
    if label=='leg scutes':
        z = p[...,2]
        p[...,2] = np.where(z<4,4*np.exp(np.minimum(0,(z-4)*.25)),z)
    value = (.95+.18*sin(phase)+.06*cos(3*phase)+.048*cos(18*across+phase)
             +.04*cos(17*v+phase)+.03*sin(9*v+23*across))
    tone = ramp(v,(0,'241912'),(.45,'4F382B'),(.72,'655042'),(.92,'876952'),
                (.977,'987B5E'),(1,'C7AD84'))
    color = tone*col(value*dim*(.48+.52*smooth(-.03,.73,y)))
    # Clockwise profile seen from the tail, along -Y.
    o = shell(parent,label,p,horn(),color)
    vec = xyz((across+.04*across*v*v)*L*.64,v*L*.055,phase+u*0)
    attr = o.data.attributes.new('Fibrils','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',np.asarray(vec,'f').ravel())
    o['plates'] = len(s)
    return o,p


def mantle(hip,head,chart,rng):
    head_rows,body_rows = [],[]
    s,j = 15.,0
    while s<1250:
        pitch = np.interp(s,[0,85,150,270,431,610,830,1100,1250],[7,11,17,32,37,32,27,20,9])
        sectors = np.interp(s,[0,100,220,420,720,1200],[16,19,18,20,14,10])
        extent = np.interp(s,[0,65,90,143,198,370,510,665,940],[.45,.81,.92,1.23,1.82,2,2.1,2.8,pi])
        step = tau/round(sectors)
        for i in range(-12,13):
            angle = (i+.5*(j%2))*step
            if not -extent<angle<=extent: continue
            shift = (abs(angle)*.27+rng.uniform(-.055,.055))*pitch
            length = pitch*rng.uniform(1.77,2.01)
            start = s+shift
            if start>1254: continue
            length = min(length,(1263-start)*.98)
            rows = head_rows if s<119 else body_rows
            rows.append((start,angle+rng.normal(0,.012),length,
                         step*rng.uniform(.569,.65),pitch*.205))
        s += pitch
        j += 1
    plates(head,'brow shields',chart,head_rows,rng,.85)
    return plates(hip,'mantle',chart,body_rows,rng)


def face(head,chart,rng,skin):
    nose = joint(head,'rhinarium',(0,-349,492))
    oval(nose,'nose pad',(0,-355,494),(15.7,11,10.1),surface('sensitive nose',.34,.38,.2,1650),'674339')
    for d in [-1,1]:
        # Orbit and auditory meatus sit in the unplated strip below the temple.
        oval(nose,'nostril',(d*9,-363.6,495),(4.2,2.4,2.4),skin,'1F1210')
        stroke(nose,'alar fold',[(d*x,y,z) for x,y,z in [(5,-365,494),(9,-364,499),
               (13,-362,498),(15,-359,494),(14,-359,492)]],[.3,1.5,1.4,.6,.25],skin,'8D6457',ref=Y)
        stroke(head,'mouth',[(d*x,y,z) for x,y,z in [(2,-360,486),(14,-357,486),
               (20,-340,486),(26,-322,487),(31,-308,489)]],[.2,1.15,1.,.8,.15],skin,'39241E',ref=Z)
        point,n = chart.sample(np.array(83.),np.array(d*1.46))
        oval(head,'orbital fold',point-n*1.7,(4.6,15.4,14.4),skin,'715144')
        eye(head,'pangolin',point+n*4.6,[d,-.31,.15],10.7,9.8,('402B25','694431'),'5C4036',d*.05,.79)
        point,n = chart.sample(np.array(123.),np.array(d*1.59))
        oval(head,'ear canal',point,(3.4,7.3,9.8),skin,'422C23')
        a = np.linspace(-1.4,2.55,32)
        wire(head,'folded pinna',point+xyz(d*(3+2*cos(a)),7*cos(a)-3*sin(a),10*sin(a)),
             1.96+1.28*sin(a),skin,'805741',10)
    s,a = rng.uniform(19,159,(840,1)),rng.uniform(1.32,4.95,(840,1))
    p,n = chart.sample(s,a)
    t = np.array([0,.6,1])[None,:,None]
    line = p-.55*n+t*((3+3*rng.random(p.shape))*n+Y*6-Z*2)-1.6*t*t*Z
    wire(head,'chin bristles',line,[.29,.20,.018],surface('bristles',.59,.21,0),
         ramp(rng.random((840,1,1)),(0,'4F3725'),(1,'D4AF84')),4)


def leg(parent,d,front,rng,skin):
    if front:
        row = [(87,-119,395,17),(108,-127,375,47),(126,-142,340,45),
               (130,-169,318,38),(117,-198,310,33),(94,-222,303,27),(82,-237,288,28),(80,-242,278,20)]
    else:
        row = [(92,42,265,26),(120,43,225,70),(126,24,171,72),(135,5,130,60),
               (133,24,89,42),(130,45,55,34),(131,39,31,33),(131,19,23,21)]
    data = np.asarray(row,float)
    data[:,0] *= d
    limb = joint(parent,('arm ' if front else 'haunch ')+str(d),data[0,:3])
    s = np.linspace(0,7,56)
    path = spline(np.column_stack((np.arange(8),data)),s)
    rad = path[:,3]
    p = swept(path[:,:3],rad,44,ref=Y if front else X)
    p[...,2] = np.maximum(p[...,2],3)
    shell(limb,'flexors',p,skin,mix(tint('674737'),tint('A97B60'),(s[:,None]/7)**2))
    chart = Chart(p,7)
    patches = []
    for j in range(13):
        for i in range(13):
            a = (i+.5*(j%2))*tau/13
            s0 = .4+j*.455
            pt,n = chart.sample(np.array(s0),np.array(a))
            if n[0]*d<-.45 or n[2]<-.85: continue
            patches.append((s0,a,.84,.32,2.94 if front else 4.27))
    plates(limb,'leg scutes',chart,patches,rng,.84)
    hoof = surface('digging nails',.39,.31,.105,1140,sss=.065)
    if not front:
        p = swept(xyz(d*131,np.linspace(47,-54,22),23),np.interp(np.linspace(0,1,22),
                  [0,.24,.64,1],[27,36,43,36]),32,ref=X,depth=22.95)
        shell(limb,'heel',p,skin,'674737')
        # A final apron of little scales over the metatarsals.
        pads = [(j*.19,.5*pi+k*.51+.255*(j%2),.32,.36,2.5)
                for j in range(4) for k in range(-2,3)]
        plates(limb,'instep',Chart(p,1),pads,rng,.78)
    for i in range(-2,3):
        if front:
            x = d*(81+i*12)
            L = [22,41,59,44,27][i+2]
            y,z = -245+abs(i)*3,275+abs(i)*3
            oval(limb,'digit',(x,y,z),(8,13,13),skin,'765341')
            a = np.linspace(0,1,18)
            line = xyz(x-d*a*(9-i*2),y-L*(.71*a-.49*a*a),z-L*a+6)
            r = (10.7-abs(i)*1.9)*(1-a**1.7)+.36
        else:
            x = d*(131+i*16)
            y,z = -59+abs(i)*6,14
            oval(limb,'digit',(x,y+13,z),(10,25,13.4),skin,'72503A')
            a = np.linspace(0,1,16)
            line = xyz(x+i*a*3,y-(39-abs(i)*6)*a,z-11*a*a)
            r = (10-abs(i))*(1-a**1.5)+.45
        wire(limb,'claw',line,r*.74,hoof,ramp(a,(0,'5E4235'),(.35,'A77A53'),(.81,'D6B481'),(1,'806047')),
             12,depth=r)
    return limb


def build():
    root = joint(None,'Sunda pangolin')
    root['piece'] = 'pangolin'
    rng = np.random.default_rng(76)
    hip = joint(root,'spine',(0,48,226))
    head = joint(hip,'head',(0,-230,506))
    chart = anatomy()
    skin = surface('pangolin skin',.6,.28,.13,1070,sss=.085)
    p = chart.points
    a = np.arange(100)*tau/100
    s = np.linspace(0,1264,len(p))[:,None]
    hue = mix(tint('432F27'),tint('A88168'),smooth(.48,-.86,cos(a))*smooth(660,400,s))
    hue *= col(.88+rng.normal(0,.105,p.shape[:-1]))
    o = shell(hip,'neck and belly',p,skin,hue)
    # Transition from the rigid skull to the flexing throat over 82 mm.
    weight = smooth(174,92,s)
    x,y,z = np.moveaxis(p-origin(head),-1,0)
    for label,b,axis in [('nose up',-.2,0),('nose left',.15,2),('cant',.04,1)]:
        c,k = cos(b*weight),sin(b*weight)
        rotated = (xyz(x,c*y-k*z,k*y+c*z) if axis==0 else
                   xyz(x*c-y*k,x*k+y*c,z) if axis==2 else xyz(c*x+k*z,y,c*z-k*x))
        key(o,label,rotated+origin(head)-origin(hip))
    u = rng.uniform(144,570,(4300,1))
    a = rng.uniform(1.97,4.31,(4300,1))
    pt,normal = chart.sample(u,a)
    t = np.array([0,.55,1])[None,:,None]
    line = pt-.81*normal+t*((3+5*rng.random(pt.shape))*normal+3*Y-6*Z)-2*t*t*Z
    wire(hip,'down',line,[.225,.135,.02],surface('belly down',.62,.22,0),
         ramp(rng.random((4300,1,1)),(0,'39271A'),(1,'D8B088')),3)
    coat,points = mantle(hip,head,chart,rng)
    # Inverse counter-rotation on the lower spine keeps the long tail on
    # the soil while the shoulders come up. Both keys are absolute poses.
    for obj,pts in [(coat,points),(o,p)]:
        local = pts-origin(hip)
        for name,angle in [('raise',.116),('lower',-.071)]:
            b = angle*smooth(-67,86,pts[...,1])*smooth(430,167,pts[...,2])
            x,y,z = np.moveaxis(local,-1,0)
            key(obj,name,xyz(x,y*cos(b)-z*sin(b),y*sin(b)+z*cos(b)))
    face(head,chart,rng,skin)
    for d in [-1,1]:
        leg(hip,d,True,rng,skin)
        leg(root,d,False,rng,skin)
    look(root,0.)
    return finish(root)


def look(root,beat):
    t = np.clip(beat,0,3)
    rise = smooth(.09,1.34,t)-.46*smooth(2.13,2.97,t)
    up = .116*rise-.071*(1-rise)
    sniff = bell(t-1.39,.141)+.76*bell(t-1.94,.125)
    pitch = .11-.214*rise-.062*sniff
    yaw = .22*smooth(.68,2.30,t)-.09
    for o in root.children_recursive:
        tag = o.get('piece_part')
        if tag=='spine':
            o.rotation_euler.x = -up
        elif tag=='head':
            o.rotation_euler = (pitch,.04*rise,yaw)
        elif tag=='rhinarium':
            o.rotation_euler.x = -.105*sniff
        elif tag in ('arm 1','arm -1'):
            o.rotation_euler.x = .10*rise+(.024 if tag=='arm 1' else -.035)
        elif tag in ('mantle','neck and belly'):
            keys = o.data.shape_keys.key_blocks
            if tag=='neck and belly':
                keys['nose up'].value = pitch/-.2
                keys['nose left'].value = yaw/.15
                keys['cant'].value = rise
            keys['raise'].value = max(0,up/.116)
            keys['lower'].value = max(0,-up/.071)

