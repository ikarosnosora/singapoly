"""Models for fx.life. All sizes are in board units. Each return value is a
single mesh to instance. No operators or scene evaluation during construction."""
from math import cos, sin, pi
from facade_soup import Soup, Outline, rect
from kit import mat, paint, metal, glass, lamp, clay


def oval(s, p, radii, m):
    """A tiny moulded shape, with a continuous highlight around the edge."""
    x, y, z = p
    a, b, c = radii
    def ring(t):
        out = [(cos(t)*cos(j*pi/6), cos(t)*sin(j*pi/6), sin(t)) for j in range(12)]
        return [(x+a*i, y+b*j, z+c*k) for i,j,k in out], out
    P, N = ring(-1.54)
    for i in range(1, 9):
        Q, M = ring(-1.54 + 3.08*i/8)
        s.strip(P, Q, N, M, m, True)
        P, N = Q, M


def shopper(coat, complexion, tote):
    """Nose towards +X. A miniature painted figure with a shopping bag."""
    s = Soup()
    top = mat('poplin '+coat, coat, rough=.68, sheen=.14)
    face = mat('resin '+complexion, complexion, rough=.54)
    hair, trousers, shoes = paint('#422C25'), paint('navy'), paint('ivory')
    oval(s, (0,0,.049), (.009,.012,.017), top)
    s.rod((0,0,.035), (0,0,.052), .010, top, 12, .009)
    s.rod((0,0,.058), (0,0,.069), .004, face)
    oval(s, (.001,0,.071), (.008,.0075,.009), face)
    oval(s, (-.001,0,.075), (.0085,.008,.0065), hair)
    if tote: oval(s, (-.008,0,.071), (.005,.006,.007), hair)
    limbs = []
    if tote:
        start = len(s.V)
        s.box((.016,.007,.017), (.003,-.017,.014), paint('butter'), .0015)
        for x in (-.002,.008):
            s.rod((x,-.017,.030), (.003,-.017,.038), .0008, shoes)
        limbs.append((start,len(s.V),.055,.037,.006))
    for side in (-1,1):
        y = side*.005
        start = len(s.V)
        s.rod((0,y,.037), (0,y,.019), .0052, trousers, 10, .0043)
        s.rod((0,y,.020), (0,y,.003), .0042, trousers, 10, .003)
        oval(s, (.002,y,.003), (.006,.0036,.003), shoes)
        limbs.append((start,len(s.V),.037,.004,side*.013))
        start = len(s.V)
        s.rod((0,2*y,.055), (-.001,2.8*y,.046), .0043, top, 10, .0037)
        s.rod((-.001,2.8*y,.046), (.003,3*y,.037), .003, face, 10, .0022)
        oval(s, (.003,3*y,.037), (.0025,.0025,.003), face)
        limbs.append((start,len(s.V),.055,.037,-side*.006))
    return s.done('arcade shopper'), limbs


def lamplight():
    """Only the tiny patch of light caught by the road ahead of the car.
    One soft-edged mesh for the fleet. No extra light objects or shadows."""
    s = Soup()
    m = mat('Dipped beams','#FFE8BC',ao=0,rough=.95,spec=0,
            glow='#FFEBC6',night_glow=.76)
    n,l = m.node_tree.nodes, m.node_tree.links
    distance = n.new('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    uv = n.new('ShaderNodeTexCoord').outputs['UV']
    l.new(uv,distance.inputs[0])
    distance.inputs[1].default_value = (.5,.5,0.)
    falloff = n.new('ShaderNodeMapRange')
    falloff.interpolation_type = 'SMOOTHSTEP'
    falloff.inputs[1].default_value = .04
    falloff.inputs[2].default_value = .5
    falloff.inputs[3].default_value = .19
    falloff.inputs[4].default_value = 0.
    l.new(distance.outputs['Value'],falloff.inputs[0])
    l.new(falloff.outputs[0],n['Principled BSDF'].inputs['Alpha'])
    s.poly([(x,y,.001) for x,y in rect(.18,.117,.066)],m,(0,0,1),
           uv=[(0,0),(1,0),(1,1),(0,1)])
    return s.done('Headlight spill')


# Three linked cars in the livery of the cutaway MRT. From above, it is
# the roof vents, gaps and the air-con units which give away the scale.
PITCH = .407
MOUTH = 1.96


def coach(end):
    s = Soup()
    white, edge = paint('#F7F5ED'), metal('#BEC7C6', rough=.42)
    dark = paint('#273039')
    band = glass('#20343E', glow='#FFE4AD', night_glow=.28)
    red = paint('#CD4036')
    s.prism(Outline(rect(.394,.091),.013),.012,.108,white,.012,floor=True)
    s.prism(Outline(rect(.396,.092),.013),.05,.092,dark,.004)
    s.prism(Outline(rect(.396,.093),.013),.036,.051,red,.001)
    s.box((.37,.068,.013),(0,0,.006),dark)
    for side in (-1,1):
        for j in range(12):
            x = -.165+j*.03
            s.box((.026,.002,.029),(x,side*.046,.056),band,.001)
            if j in (1,4,7,10):
                s.box((.0016,.002,.075),(x,side*.046,.015),edge,.0005)
        for x in (-.131,.131):
            s.rod((x,.036*side,.011),(x,.041*side,.011),.011,dark,12)
            if side < 0: continue
            s.box((.069,.055,.005),(x,0,.107),edge,.002)
            for i in range(6):
                s.box((.002,.032,.0015),(x+.008*(i-2.5),0,.112),white,.0004)
        s.rod((-.17,side*.03,.107),(.17,side*.03,.107),.0015,edge)
    if end:
        s.box((.009,.074,.045),(.194,0,.047),band,.004)
        s.box((.003,.046,.010),(.198,0,.079),dark,.001)
        s.box((.015,.071,.012),(.192,0,.012),edge)
        for side in (-1,1):
            s.rod((.198,.026*side,.032),(.201,.026*side,.032),.0055,dark)
            s.rod((.201,.026*side,.032),(.202,.026*side,.032),.0038,lamp('#FFE9BA'))
    else:
        for x in (-.202,.202):
            s.box((.027,.077,.078),(x,0,.017),dark)
            for i in (-1,0,1):
                s.box((.002,.08,.081),(x+i*.006,0,.016),edge,.0005)
    return s.done('MRT driving car' if end else 'MRT trailer')


def grade(x):
    """Running surface above the south kerb of the northern avenue."""
    d = max(0., x-.11)
    return x, 4.058 - .017*x, .511 - .156*(d - .27 if d>.54 else d*d/1.08)


def viaduct():
    """Box girder, capped piers, twin railheads, parapets and a covered
    cutting. The roof of the cutting meets the ground behind the portal."""
    s = Soup()
    stone, trim, steel = clay('#B1AEA6'), paint('#E2DCD0'), metal('#808388')
    def girder(a,b,w,h,y,z,m):
        path = [grade(a+(b-a)*i/46) for i in range(47)]
        s.sweep([(x,u+y,v+z) for x,u,v in path], [(0,0,1)]*len(path), w,h,m,.001)
    girder(-1.19,MOUTH+.1,.136,.032,0,-.022,stone)
    for side in (-1,1):
        girder(-1.19,MOUTH+.1,.006,.006,.029*side,-.003,steel)
        girder(-1.19,MOUTH+.1,.009,.031,.065*side,.005,trim)
        girder(MOUTH,3.29,.018,.184,.07*side,.043,stone)
    girder(MOUTH,3.29,.166,.019,0,.132,trim)
    girder(MOUTH+.04,3.29,.141,.012,0,.142,clay('sage'))
    x,y,z = grade(MOUTH)
    s.box((.048,.182,.033),(x,y,z+.126),trim)
    for side in (-1,1):
        s.box((.048,.026,.173),(x,y+.076*side,z-.048),trim)
        s.box((.015,.015,.009),(x-.021,y+.049*side,z+.107),lamp('#FFD598'))
    # A dark throat a few centimetres back from the coping.
    s.box((.006,.135,.15),(x+.082,y,z-.039),mat('Tunnel shade','#141A1F',spec=.08))
    for i in range(7):
        x,y,z = grade(-1.13 + i*.403)
        s.rod((x,y,.20),(x,y,z-.044),.033,stone,12,.036)
        s.box((.065,.125,.023),(x,y,z-.056),trim)
    s.box((.018,.112,.044),(-1.17,grade(-1.17)[1],.502),steel)
    return s.done('North viaduct')


def wake(ship=False):
    """Broken hairlines with soft ends, not a solid white V. Model units
    match the existing boats, with zero at the waterline and bow towards +x."""
    s = Soup(231)
    surf = [mat('Spindrift '+str(i), '#D0F5EC', rough=.33, spec=.31, ao=0,
                alpha=a) for i,a in enumerate((.28,.46,.63))]
    half, beam = (1.23,.264) if ship else (.46,.128)
    for side in (-1,1):
        for j in range(3):
            d = .015*j
            for k in range(24):
                if j and s.q.random()<.36: continue
                a, b = k/24, (k+.85+.2*s.q.random())/24
                def P(t, sign):
                    y = beam*(.80 + .75*t + 1.32*t*t) + d + .006*sin(23*t+side)
                    w = (.0035 if j else .009)*max(0.,sin(pi*t))**.54
                    return half*(.64-2.94*t), side*(y+sign*w), .005+j*.0008
                s.poly([P(a,1),P(b,1),P(b,-1),P(a,-1)],surf[s.q.randrange(3)],(0,0,1))
        for i in range(64):
            t = s.q.random()
            x = -half*(.88 + t)
            y = side*(.018 + s.q.random()*.46*beam)*(1.+t*.65)
            w = s.q.uniform(.002,.013)*(1-t**2)
            s.poly([(x-.072,y,.006),(x,y-w,.006),(x+.072,y,.006),(x,y+w,.006)],
                   surf[i%2],(0,0,1))
    o = s.done('Ship foam' if ship else 'River foam')
    o.visible_shadow = False
    return o


def swimmer(cap):
    """Just a head, wet shoulders and a pair of broken menisci."""
    s = Soup()
    skin = paint('#AA6A48', rough=.36, coat=.3)
    oval(s, (0,0,.001),(.013,.011,.012),skin)
    oval(s, (0,.002,.006),(.013,.010,.010),paint(cap))
    oval(s, (0,.009,-.003),(.022,.011,.007),skin)
    water = mat('Pool ripple','#98E3E5',rough=.15,coat=.8)
    for i in (0,1,2):
        r = .029+.009*i
        p = [(r*cos(a),.74*r*sin(a),.0008) for a in
             [2.53*i+.12+j*.14 for j in range(11)]]
        for a,b in zip(p,p[1:]): s.rod(a,b,.00078,water,6)
    return s.done('SkyPark bather')


def curtains():
    """Folded muslin inside the recessed left-hand bays of hdb.pink_tower."""
    s = Soup()
    cloth = mat('Muslin','#E5DBBD',sheen=.48,rough=.81)
    for floor,col in ((16,1),(12,0),(13,2),(10,2)):
        x = (-.37,-.308,-.246)[col] + .014
        y = (-.075,-.10,-.125)[col] + .005
        z = .115 + floor*.0752 + .060
        for side in (-1,1):
            a = x if side==1 else x+.032
            def hem(i,h):
                return [(a+side*.011*j/10*(1-h*.28), y+.0014*sin(j*1.7+i*.25),
                         z-.032*h-.0005*h*cos(j*1.7)) for j in range(11)]
            for i in range(4):
                s.strip(hem(i,i/4),hem(i+1,(i+1)/4),[(0,-1,0)]*11,[(0,-1,0)]*11,cloth)
    return s.done('Voile')
