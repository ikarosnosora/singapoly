"""SkyHelix Sentosa. Photo keys in refs/skyhelix.
1. Three tall white tracks and a slim central spindle, with daylight through the entire structure (day08).
2. Opposing white tube helices meet in large diamonds and continue as three free tips above the guides.
3. A three-armed lift carries the rotating open ring at its centre, with no enclosing gondola walls (day06).
4. A necklace of individual slate bucket seats with a pair of openings under each headrest (photos00).
5. Lighter-than-air, flattened white canopy, tensioned to the hub with stays (day09).
6. Lavender-lit envelope over a cool blue helix at night (helix02, day07).
The seats face out as requested. ride(t) places both moving parts for a normalized ascent, then a summit turn.
"""
from kit import *
from math import sin, cos, pi

R = .335
LOW, HIGH = .132, 1.508
ANGLES = [pi / 2 + i * TAU / 3 for i in range(3)]
N = 16

def point(r, a, z):
    return Vector((r * cos(a), r * sin(a), z))

def wire(path, radius, material):
    return tube(path, radius, material, smooth_path=False, seg=12)

def ring(inner, outer, z, height, m, bevel=.003):
    b = min(bevel, .45 * height, (outer - inner) * .45)
    profile = []
    for r, h, a0 in [(outer-b,z+b,-pi/2),(outer-b,z+height-b,0),
                     (inner+b,z+height-b,pi/2),(inner+b,z+b,pi)]:
        profile.extend((r+b*cos(a0+pi*k/6),h+b*sin(a0+pi*k/6)) for k in range(4))
    return lathe(profile, m, 96)

def repeat(part, angles):
    return [part] + copies(part, [((0,0,0),a,1) for a in angles])

def helix(a, sign, m):
    end = 2.30 if sign == 1 else 2
    # A thin diffuser on the outside of each bent tube carries the bright centre
    # of the blue strip. Keep the paint underneath dimmer so the tubes read as round.
    led = lamp('#779BFF',glow_k=.025,night_glow=1.9)
    sections, diffuser = [], []
    for i in range(round(136 * end)+1):
        t = i / 136
        angle = a + sign * TAU / 3 * t
        z = .082 + .786 * t
        p = point(R, angle, z)
        side = point(1, angle, 0)
        normal = point(sign * R * TAU / 3, angle + pi / 2, .786).cross(side).normalized()
        r = .0125 * (1 - .35 * max(0, (t-2)/.30)**2)
        diffuser.append(p + side * (r-.00125))
        sections.append([p + r * (side*cos(TAU*j/64) + normal*sin(TAU*j/64)) for j in range(64)])
        if sign>0 and i == round(136*end):
            # A short turned cap at the exposed end.
            tangent = side.cross(normal).normalized()
            for k in range(1,7):
                b = k*pi/14
                sections.append([p + tangent*(r*sin(b)) + r*cos(b)*(side*cos(TAU*j/64)+normal*sin(TAU*j/64))
                                 for j in range(64)])
    return [loft(sections, m, name='spiral tube'),wire(diffuser,.0024,led)]

def guide(white):
    """H-section runway with a bright inner wear strip and a hood over the top roller."""
    track = metal('#A7B2B6',rough=.29)
    shade = paint('#A1AEB3')
    L = [box((.026,.026,1.565),(R,0,.07),white,.003),
         box((.004,.016,1.54),(R-.014,0,.083),track,.001),
         box((.044,.057,.045),(R-.004,0,1.621),white,.008),
         box((.026,.015,.016),(R-.02,0,1.622),shade,.002),
         box((.067,.066,.012),(R,0,.07),white,.004)]
    for s in (-1,1):
        L.extend([box((.038,.005,1.55),(R,s*.017,.074),white,.0018),
                  box((.006,.009,1.49),(R-.016,s*.010,.090),shade,.002)])
    return bake(L,'guide rail')

def fitting(white):
    """Collar and a small dual projector on the outside of a spiral crossing."""
    silver = metal('#CAD0D1')
    lens = lamp('#89BFFF',glow_k=.15,night_glow=9)
    L = [at(cyl(.020,.034,m=white,r=.003),(R-.017,0,0),(0,pi/2,0)),
         at(cyl(.017,.005,m=silver,r=.001),(R+.017,0,0),(0,pi/2,0)),
         box((.025,.009,.010),(R+.024,0,-.005),white,.002),
         cyl(.010,.026,(R+.038,0,-.013),white,.003)]
    for z in (-.014,.012):
        L.append(cyl(.008,.003,(R+.038,0,z),lens,r=.001))
    return bake(L,'light bracket')

def footing(white):
    concrete = clay('#D9CFC0')
    terra = mat('helix terracotta','#CC8057',rough=.64,bump=.15,bump_scale=85)
    L = [cyl(.451,.036,m=concrete,r=.011,seg=128),
         cyl(.428,.028,(0,0,.032),terra,r=.007,seg=128),
         cyl(.309,.012,(0,0,.058),paint('#D6966C'),r=.004,seg=128),
         ring(.387,.392,.06,.002,white,.0006),
         ring(.236,.241,.07,.002,white,.0006),
         ring(.024,.104,.068,.009,white)]
    rail = metal('#96A3A9',rough=.37)
    for j in range(3):
        mid = ANGLES[j]
        for z,r in ((.071,.002),(.140,.003)):
            L.append(wire([point(.407,mid+.85*(i/36-1),z) for i in range(73)],r,rail))
        for k in range(37):
            a = mid+.85*(k/18-1)
            L.append(wire([point(.407,a,.060),point(.407,a,.14)],.0026 if k%6==0 else .0012,rail))
    # The three breaks in the fence are the loading gates. Small inset guide
    # lights differentiate them from the surrounding warm terracotta.
    step_lamp = lamp('#FFD099',glow_k=.13,night_glow=3.4)
    for a in ANGLES:
        entry = a+pi/3
        for s in (-1,1):
            b = entry+s*(pi/3-.85)
            L.append(cyl(.006,.084,point(.407,b,.060),white,r=.002))
            L.append(cyl(.005,.005,point(.407,b,.143),step_lamp,r=.002))
        for i in range(5):
            g = entry+.056*(i-2)
            L.append(box((.039,.007,.002),point(.360,g,.060),concrete,.001,rot=(0,0,g)))
        for s in (-1,1):
            for j in (-1,1):
                p = point(R+.025*j,a,.082)+point(.024*s,a+pi/2,0)
                L.append(cyl(.004,.004,p,rail,r=.0008,seg=6))
    L.append(ring(.017,.026,.074,.003,rail,.0008))
    return L

def structure(white):
    spiral = mat('helix enamel', '#E3E9ED', rough=.32, metal=.19, coat=.42, glow='#6484FF', night_glow=.47)
    pieces = footing(white)
    pieces.append(cyl(.016,HIGH+.074,(0,0,.07),mat('helix brushed mast','#BAC5CA',metal=.72,rough=.32),r=.003))
    track, lamp_head = guide(white), fitting(white)
    for a in ANGLES:
        pieces.extend(copies(track,[((0,0,0),a,1)]))
        for direction in (-1,1):
            pieces.extend(helix(a,direction,spiral))
        for i in range(1,5):
            pieces.extend(copies(lamp_head,[((0,0,.082+.393*i),a+(i%2)*pi/3,1)]))
    retire(track)
    retire(lamp_head)
    return bake(pieces,'SkyHelix')

def carriage(white):
    """Non-spinning three-point yoke. The shoes translate along the guide faces."""
    steel = metal('#B2BCC5',rough=.31,bump=0)
    trim = mat('helix wheel','#4A555F',rough=.57)
    parts = [ring(.017,.097,-.048,.044,white,.006),ring(.022,.092,-.005,.008,steel,.001),
             ring(.017,.041,-.050,.006,steel,.001)]
    for a in ANGLES:
        # Flanged web tapers towards the outer track.
        edge = [(.075,-.045),(.118,-.045),(.228,-.033),(.302,-.031),
                (.302,-.013),(.165,-.013),(.108,-.009),(.075,-.009)]
        beam = prism(edge,.029,white,r=.0025)
        parts.append(at(beam,point(.0,a,0)+point(.0145,a+pi/2,0),(pi/2,0,a)))
        parts.extend([box((.215,.034,.004),point(.197,a,-.014),steel,.0015,rot=(0,0,a)),
                      box((.023,.034,.070),point(.304,a,-.047),white,.004,rot=(0,0,a)),
                      box((.011,.031,.024),point(.290,a,-.020),white,.003,rot=(0,0,a))])
        for z in (.011,-.036):
            parts.append(at(cyl(.009,.034,m=trim,r=.0015),point(.309,a,z)+point(.017,a+pi/2,0),(pi/2,0,a)))
            parts.append(at(cyl(.004,.040,m=steel,r=.001),point(.309,a,z)+point(.020,a+pi/2,0),(pi/2,0,a)))
    for i in range(N):
        a = TAU*(i+.5)/N
        parts.append(at(cyl(.0024,.004,m=steel,r=.0007),point(.096,a,-.024),(0,pi/2,a)))
    return bake(parts,'lift')

def chair(white):
    """A cupped back built with open shoulder slots. Local +X faces out from the tower."""
    shell = paint('#354C60',rough=.36,coat=.35)
    pad = mat('helix upholstery','#526F80',rough=.58,sheen=.30,bump=.11,bump_scale=240)
    edging = paint('#25394B')
    buckle = paint('#EB8D49')
    xs = [-1,-.9,-.76,-.68,-.55,-.25,-.15,0,.15,.25,.55,.68,.76,.9,1]
    # Heights, half widths and wrap of the outer wings.
    rows = [(.052,.024,.012),(.063,.028,.023),(.080,.029,.029),(.088,.029,.021),
            (.097,.028,.013),(.099,.028,.012),(.103,.027,.011),(.119,.024,.008),
            (.122,.023,.007),(.124,.022,.007),(.130,.017,.004),(.137,.016,.003),
            (.144,.014,.003),(.147,.010,.002),(.148,.006,.001)]
    verts, faces = [], []
    for j,(h,w,bend) in enumerate(rows):
        for i,u in enumerate(xs):
            cut = j in (5,8) and abs(u) in (.15,.68)
            z = h + (.002 if j==5 else -.002) * cut
            verts.append((.152-.145*(h-.052)+bend*abs(u)**2.7,u*w,z))
            if not i or not j: continue
            if 5 < j <= 8 and .15 < abs((xs[i-1]+u)/2) < .68: continue
            b = j*len(xs)+i
            faces.append((b-len(xs)-1,b-len(xs),b,b-1))
    back = mesh('bucket with shoulder slots',verts,faces,shell,sm=75)
    subsurf(back,1)
    sk = back.modifiers.new('shell','SOLIDIFY')
    sk.thickness = .004
    sk.offset = 0
    rounded(back,.0015,2,42)
    L = [back,box((.062,.055,.013),(.180,0,.045),edging,.006,4),
         box((.051,.049,.012),(.181,0,.054),pad,.0058,4),
         box((.011,.039,.033),(.155,0,.063),pad,.005,4,rot=(0,-.14,0)),
         box((.006,.027,.014),(.144,0,.13),pad,.003,4,rot=(0,-.14,0)),
         box((.092,.017,.011),(.154,0,.036),white,.003),
         box((.019,.024,.013),(.19,0,.032),white,.003)]
    for sign in (-1,1):
        L.extend([wire([(.178,.026*sign,.055),(.182,.027*sign,.079),
                        (.189,.027*sign,.084),(.203,.028*sign,.085)],.0025,edging),
                  box((.021,.008,.008),(.196,.027*sign,.081),pad,.0037,3)])
    # Clasp and webbing across the lap.
    L.append(wire([(.162+.02*cos(pi*k/20),.025*sin(pi*k/20),.069+.003*cos(pi*k/20))
                   for k in range(-10,11)],.0032,edging))
    L.append(box((.009,.011,.008),(.183,0,.068),buckle,.0025))
    return bake(L,'individual seat')

def envelope():
    """Radial gores and a thin skirt. A subtle scallop lets the seams catch the light."""
    silk = mat('helix silk', '#F7F4EF', rough=.5, sheen=.35, bump=.06, bump_scale=145,
               glow='#DFA2FF',night_glow=1.5)
    # The inflated canopy is violet from above and cool white from below.
    if not silk.get('vertical tint'):
        nodes, links = silk.node_tree.nodes, silk.node_tree.links
        xyz = nodes.new('ShaderNodeSeparateXYZ')
        links.new(nodes.new('ShaderNodeTexCoord').outputs['Generated'],xyz.inputs[0])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = .54
        ramp.color_ramp.elements[0].color = rgba('#98C6FF')
        ramp.color_ramp.elements[1].position = .99
        ramp.color_ramp.elements[1].color = rgba('#DF87F5')
        links.new(xyz.outputs['Z'],ramp.inputs[0])
        links.new(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Emission Color'])
        silk['vertical tint'] = True
    ribs = paint('#DFD8D9')
    def surface(a,b):
        r = .243*cos(b)*(1-.012*math.cos(18*a)**8)
        return point(r,a,.286+.088*sin(b))
    rings = [[surface(TAU*i/288,-1.20+2.681*j/44) for i in range(288)] for j in range(45)]
    rings += [[point(.021,a,.373) for a in [i*TAU/288 for i in range(288)]],
              [point(.021,a,.202) for a in [i*TAU/288 for i in range(288)]],rings[0]]
    skin = loft(rings,silk,caps=False,name='balloon',sm=56)
    L = [skin,ring(.019,.025,.371,.004,ribs,.001)]
    for k in range(18):
        a = k * TAU / 18
        L.append(wire([surface(a,-1.20+2.67*j/48) for j in range(49)],.00076,ribs))
    return L

def gondola(white):
    chrome = metal('#C5D0D6')
    pod = chair(white)
    parts = [ring(.022,.109,0,.041,white),ring(.085,.164,.036,.009,white),
             ring(.022,.059,.039,.050,white),ring(.057,.063,.080,.006,chrome,.0015),
             ring(.025,.125,.087,.012,white),ring(.119,.126,.093,.005,chrome,.001),
             ring(.106,.111,.010,.005,lamp('#A6CEFF',glow_k=.05,night_glow=4.8)),
             ring(.075,.094,.194,.005,lamp('#D9E9FF',glow_k=.03,night_glow=3.2)),
             ring(.07,.10,.196,.009,white)]
    parts.extend(repeat(pod,[TAU*i/N for i in range(1,N)]))
    # Recesses for cups in the ring table.
    inset = mat('helix inset','#455461',metal=.44,rough=.37)
    cup_rim = at(ring(.007,.009,.098,.002,chrome,.0005),(.106,0,0))
    cup = cyl(.007,.002,(.106,0,.098),inset,r=.0005)
    parts.extend(repeat(bake([cup_rim,cup],'cup rim'),[TAU*i/N for i in range(1,N)]))
    for i in range(4):
        a = TAU*(i+.5)/4
        parts.append(wire([point(.060,a,.09),point(.088,a,.204)],.005,white))
        for shift in (-pi/N,pi/N):
            parts.append(wire([point(.194,a+shift,.042),point(.232,a+shift,.265)],.0009,chrome))
            # Tiny radial outrigger between seats, and a ferrule under the canopy.
            b = a+shift
            parts.append(box((.043,.009,.006),point(.176,b,.037),white,.002,rot=(0,0,b)))
            parts.append(box((.007,.008,.009),point(.194,b,.040),chrome,.002,rot=(0,0,b)))
            parts.append(wire([point(.230,b,.252),point(.233,b,.266)],.0021,white))
        parts.append(cyl(.008,.008,point(.080,a+.23,.191),chrome,r=.002))
        parts.append(cyl(.006,.002,point(.080,a+.23,.190),lamp('#FFE5BA',night_glow=5),r=.0006))
    parts.extend(envelope())
    return bake(parts,'cabin')

def _moving_part(name):
    # assemble.bring() links the library to an instanced collection, whose
    # contents are not in scene.objects. Imported object names may gain .001.
    group = bpy.data.collections.get('skyhelix')
    if group is not None:
        for part in group.objects:
            if part.name.split('.')[0] == name:
                return part
    return bpy.context.scene.objects[name]

def ride(t, cabin=None, lift=None):
    """Set local transforms, returning cabin. Pass both objects for multiple instances.

    t in [0, 1] spans one revolution, reaching the summit at .75 with zero
    vertical velocity. Parent all three parts to the same placement transform.
    Sample this function on the shot timeline to drive the two moving meshes.
    """
    if cabin is None: cabin = _moving_part('cabin')
    if lift is None: lift = _moving_part('lift')
    t = min(1.,max(0.,t))
    u = min(1.,t/.75)
    h = LOW + (HIGH-LOW) * u*u*(3-2*u)
    cabin.location.z = lift.location.z = h
    cabin.rotation_euler.z = TAU*t
    return cabin

def build():
    white = mat('helix pearl','#DFE3E4',rough=.3,coat=.4,glow='#90B0FF',night_glow=.13)
    tower, lift, cabin = structure(white), carriage(white), gondola(white)
    ride(1, cabin, lift)
    return [tower,lift,cabin]

REVIEW = dict(views=((-12,10),(39,20),(160,6),(-30,55)), res=(840,1060), samples=48,
              close=[(-3,4,.355,(.5,.5,.862))])
