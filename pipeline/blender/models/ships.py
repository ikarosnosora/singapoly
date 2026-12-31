"""Three ships of the strait, alongside boats.py's box ship. Run LOW=1 ./go models/ships.
As in boats.py, +x is the bow, z=0 the waterline. The offsets are
only for the model sheet. The film instances the meshes at their origins.
"""
from math import cos, pi, sin
from pathlib import Path

import bpy
from kit import OUT, Vector, link, mat, paint, glass
from boats import Hull, twotone
from south_parts import ss, steel, lamp
from facade_soup import Soup, Outline, rect
from citylife import oval

REVIEW = dict(views=((11, 38), (-4, 65)), close=[(-32, 18, .39, (.3, .36, .56))],
              res=(880, 792), samples=24, night=False)


def enamel(col):
    return mat('Marine '+col, col, rough=.36, metal=.16, coat=.48, coat_rough=.18,
               ao=.45, ao_dist=.04, var=.055, bump=.023, bump_scale=170)


def fittings(s, deck, colour, beam, length):
    """A full midship section drawn out to a fine raked stem. Turn the rail
    around the actual edge of the sheer, above the crown of the deck."""
    D, W, L = deck, beam, length
    half = lambda t: W*(1-.19*ss(.14,0,t))*(1-.984*max(0,(t-.765)/.235)**2.35)
    sheer = lambda t: D + .017*ss(.14,0,t) + .013*ss(.74,.89,t) + .048*ss(.863,.9,t) + .022*ss(.9,1,t)
    keel = lambda t: -.091 + .107*ss(.17,0,t)**1.7
    h = Hull(L, half, sheer, keel, lambda t: 5.8-3.5*ss(.22,0,t)-4.45*ss(.64,1,t),
             lambda t,q: .139*ss(.80,1,t)*(q**1.75-.35) + .032*ss(.12,0,t)*(1-q))
    skin = twotone('Bootstripe '+colour, colour, '#9D493F', .032, '#F0DFBB', .005,
                   rough=.38, coat=.46, coat_rough=.19, bump=.018, bump_scale=155)
    lip = enamel(colour)
    previous = None
    for i in range(81):
        t = i/80
        pts, normals = [], []
        for k in range(-12,13):
            side = -1 if k<0 else 1
            q = abs(k)/12
            p = h.p(t,q,side)
            pts.append(tuple(p))
            normals.append(tuple((h.p(t,q,side,.02)-p).normalized()) if k else (0,0,-1))
        w = half(t)-.0025
        row = [(pts[-1][0],w*f,sheer(t)-.009+.003*(1-f*f)) for f in (-1,0,1)]
        if previous:
            P,N,R = previous
            s.strip(P,pts,N,normals,skin)
            s.strip(R,row,[(0,0,1)]*3,[(0,0,1)]*3,s.deck)
        if i in (0,80): s.poly(pts, skin, (1 if i else -1,0,0))
        previous = pts,normals,row
    oval(s, (L/2-.02,0,-.022), (.15,.045,.053), enamel('#9D493F'))
    s.box((.014, 2*half(0), .014), (-L/2,0,sheer(0)-.011), lip)
    for side in (-1,1):
        P = [h.p(i/80,1,side) for i in range(81)]
        s.sweep(P, [(0,0,1)]*81, .011, .008, lip, .002)
        # Rails, fairleads and a recessed hawse with the shank and flukes.
        for i in range(0,78,2):
            a,b = P[i],P[i+2]
            s.rod(a,a+Vector((0,0,.025)),.0016,s.trim,6)
            for z in (.013,.025):
                v = Vector((0,0,z))
                s.rod(a+v,b+v,.00125,s.trim,5)
        p = h.p(.94,.78,side,.002)
        n = (h.p(.94,.78,side,.1)-p).normalized()
        s.rod(p-n*.003,p+n*.002,.022,s.black,16)
        a = p+n*.005
        s.rod(a+Vector((0,0,.012)),a-Vector((0,0,.014)),.0037,s.steel)
        for sign in (-1,1):
            s.rod(a-Vector((0,0,.014)),a+Vector((n.y,-n.x,0))*sign*.014,.003,s.steel)
        for i in range(7):
            s.box((.012 if i%2==0 else .006,.002,.0016),(-.69,W*side,.047+.009*i),s.white,.0005)
        for t in (.034,.925):
            x = (t-.5)*L
            z = sheer(t)-.007
            s.box((.085,.052,.011),(x,side*.066,z),s.trim)
            for d in (-.023,.023):
                s.rod((x+d,side*.066,z+.008),(x+d,side*.066,z+.033),.0095,s.black,10)
                s.rod((x+d,side*.066,z+.032),(x+d,side*.066,z+.036),.012,s.steel,10)
        for t in (.07,.91):
            x = (t-.5)*L
            z = sheer(t)
            s.box((.052,.067,.019),(x,side*.056,z-.007),s.deck)
            s.rod((x,side*.031,z+.023),(x,side*.081,z+.023),.015,s.steel,12)
            for y in (.032,.056,.08):
                s.rod((x,side*y,z+.023),(x,side*(y+.004),z+.023),.02,s.trim,12)
    fore = L*.46
    s.rod((fore,0,D+.05),(fore,0,D+.219),.006,s.white,10,.0032)
    s.rod((fore,-.031,D+.183),(fore,.031,D+.183),.0022,s.white)
    oval(s,(fore,0,D+.222),(.006,)*3,s.warm)
    s.box((.009,.29,.03),(-L*.485,0,D+.01),s.trim,.002)
    s.box((.009,.295,.007),(-L*.485,0,D+.04),s.white,.001)
    s.rod((-L*.485,0,D+.042),(-L*.485,0,D+.066),.003,s.steel)
    oval(s,(-L*.485,0,D+.066),(.006,)*3,s.warm)


def bridge(s, x, z, tiers):
    """Tiered wheelhouse, wing screens, after stack, two enclosed launches."""
    white, black = s.white, s.black
    pane = glass('#244651', rough=.16, night_glow=1.35)
    for i in range(tiers):
        w = .35 if i<2 else .29
        h = z+i*.046
        s.box((.202,w,.046),(x,0,h),white,.006)
        s.box((.224,w+.024,.007),(x,0,h+.042),white,.002)
        for side in (-1,1):
            for j in range(7):
                s.box((.004,.019,.014),(x+side*.101,(j-3)*.036,h+.016),pane,.001)
            for j in range(4):
                s.box((.022,.003,.014),(x+(j-1.5)*.041,side*w/2,h+.016),pane,.001)
            if i>1:
                s.rod((x-.109,side*(w/2+.009),h+.017),(x+.109,side*(w/2+.009),h+.017),.0017,white)
                for k in (-1,0,1):
                    s.rod((x+.105*k,side*(w/2+.009),h),(x+.105*k,side*(w/2+.009),h+.017),.0016,white)
    roof = z+tiers*.046
    for width, depth, dz, height, finish in [(.465,.19,0,.024,white),(.456,.193,.023,.025,pane),
                                               (.482,.214,.048,.01,white),(.283,.163,.058,.006,s.trim)]:
        s.prism(Outline(rect(depth,width,x+.012),.014),roof+dz,roof+dz+height,finish,.003,floor=True)
    for i in range(-6,7):
        s.box((.196,.004,.027),(x+.012,i*.034,roof+.022),white,.001)
    top = roof+.064
    s.rod((x,0,top),(x,0,top+.133),.007,white,12,.0034)
    for i in range(3):
        h = top+.047+.027*i
        span = .068-.013*i
        s.box((.013,span*2,.005),(x,0,h),white,.001)
    for side in (-1,1):
        oval(s,(x+.04,side*.08,top+.014),(.017,)*3,white)
        # A small black baffle around the port and starboard lamps.
        s.box((.033,.012,.018),(x+.066,side*.232,roof+.002),black,.002)
        oval(s,(x+.07,side*.235,roof+.022),(.0065,)*3,s.red if side==1 else s.green)
        p = Vector((x,side*.201,z+.113))
        oval(s,p,(.086,.024,.025),s.orange)
        oval(s,p-Vector((0,0,.009)),(.0865,.0245,.009),white)
        for a in (-.061,.061):
            s.rod(p+Vector((a,0,0)),p+Vector((a,0,.041)),.003,white)
            s.rod(p+Vector((a,0,.041)),p+Vector((a,-side*.057,.041)),.003,white)
    oval(s,(x,0,top+.136),(.006,)*3,s.warm)
    # A raked enamel stack with an unmarked cream collar and dark exhausts.
    ax = x-.186
    s.box((.17,.225,.099),(ax,0,z),white,.007)
    s.box((.178,.236,.008),(ax,0,z+.099),s.trim)
    for i in range(5):
        for side in (-1,1):
            s.box((.072,.003,.005),(ax,side*.113,z+.03+.01*i),s.steel,.001)
    for lo,hi,r,m in [(0,.155,.055,s.trim),(.155,.18,.056,white),(.18,.209,.054,black)]:
        s.rod((ax-.12*lo,0,z+.103+lo),(ax-.12*hi,0,z+.103+hi),r,m,24)
    for dy in (-.021,.021):
        s.rod((ax-.026,dy,z+.302),(ax-.031,dy,z+.346),.012,s.steel,12)
        s.rod((ax-.031,dy,z+.345),(ax-.031,dy,z+.348),.0085,black,12)


def pipe(s, points, radius, finish):
    for a,b in zip(points,points[1:]):
        s.rod(a,b,radius,finish,10,caps=False)
    for p in points[1:-1]:
        oval(s,p,(radius,)*3,finish)


def tanker(s, d):
    # Separate intake lines, expansion loops, saddle clamps, tank lids and
    # ventilators. Both sets of loading arms end at the same midship rack.
    zinc = enamel('#B7C6BE')
    for i in range(11):
        x = -.73+.166*i
        s.box((.018,.192,.036),(x,0,d-.01),s.trim,.002)
        if i in (5,6): continue
        for sign in (-1,1):
            s.lathe([(.039,0),(.039,.009),(.034,.014),(.034,.021),(.031,.023),(.001,.023)],
                    s.trim,(x,.154*sign,d-.008),16)
            s.box((.042,.006,.006),(x,.154*sign,d+.014),s.deck,.001)
            s.rod((x+.055,.16*sign,d-.008),(x+.055,.16*sign,d+.032),.006,s.steel)
            s.rod((x+.055,.16*sign,d+.032),(x+.055,.16*sign,d+.041),.009,s.white)
    for i in range(-2,3):
        y = .034*i
        h = d+.034
        r = .009 if abs(i)==2 else .012
        shift = i*.013
        p = [(-.77,y,d-.01),(-.77,y,h)]
        for x in (-.53+shift,.52+shift):
            p.extend([(x-.034,y,h),(x-.024,y,h+.026),(x+.024,y,h+.026),(x+.034,y,h)])
        p.extend([(.984,y,h),(.984,y,d-.012)])
        pipe(s,p,r,s.white if i in (-2,1) else zinc)
        for x in (-.64,-.33,-.04,.366,.698,.901):
            s.rod((x-.004,y,h),(x+.004,y,h),r+.003,s.trim,10)
    for sign in (-1,1):
        s.box((.31,.126,.016),(.161,.17*sign,d+.025),s.trim)
        s.box((.31,.139,.005),(.161,.17*sign,d+.041),s.deck)
        for i in range(4):
            x,y = .056+.07*i, sign*(.02+.012*i)
            h = d+.084+.009*(i%2)
            pipe(s,[(x,y,d+.029),(x,y,h),(x,sign*.235,h)],.014,zinc)
            for v in (.155,.23):
                s.rod((x,sign*(v-.006),h),(x,sign*(v+.006),h),.021,s.trim,14)
            s.rod((x,sign*.237,h),(x,sign*.24,h),.016,s.black,12)
            s.rod((x,sign*.158,h),(x,sign*.158,h+.032),.003,s.steel)
            s.rod((x,sign*.158,h+.031),(x,sign*.158,h+.036),.011,s.orange,12)
        # Twin cargo derricks park on the far side of the manifold.
        x, y = .366, .17*sign
        s.rod((x,y,d-.008),(x,y,d+.168),.017,s.white,14,.014)
        s.rod((x,y,d+.109),(x+.168,y,d+.131),.011,s.gold,10,.006)
        s.rod((x,y,d+.165),(x+.168,y,d+.131),.0016,s.black)


def carrier(s, d):
    # Four Moss tanks, green skirts with a rolled rim, equatorial bands,
    # ivory enamel insulation, service caps and the narrow top walk.
    shell = mat('Porcelain insulation','#F5F1E6',rough=.33,coat=.53,coat_rough=.20,
                metal=.08,bump=.035,bump_scale=132,ao=.35,ao_dist=.03)
    seam = enamel('#C9D6CE')
    r = .205
    for i in range(4):
        x = -.571+.446*i
        s.lathe([(.218,-.009),(.218,.053),(.222,.055),(.222,.063),(.217,.065),(.193,.065)],
                s.trim,(x,0,d),40)
        z = d+.066
        profile = [(r*cos(a),r*sin(a)) for a in [j*pi/40 for j in range(-2,20)]]
        s.lathe(profile+[(.001,r)],shell,(x,0,z),48)
        for h in (.015,.111):
            w = (r*r-h*h)**.5
            s.lathe([(w,h-.003),(w+.001,h-.001),(w+.001,h+.001),(w-.003,h+.003)],seam,(x,0,z),48)
        s.lathe([(.042,-.008),(.042,.008),(.047,.01),(.047,.014),(.042,.016),(.001,.016)],
                s.trim,(x,0,z+r),20)
        for sign in (-1,1):
            s.rod((x,sign*.026,z+r+.011),(x,sign*.026,z+r+.037),.004,s.steel)
        if i<3:
            for sign in (-1,1):
                s.box((.046,.093,.043),(x+.223,.151*sign,d-.007),s.white,.004)
                s.box((.051,.099,.009),(x+.223,.151*sign,d+.036),s.gold,.002)
    height = d+.303
    s.box((1.595,.063,.007),(.102,0,height),seam,.002)
    for sign in (-1,1):
        y = sign*.028
        s.rod((-.686,y,height+.029),(.891,y,height+.029),.0018,s.gold)
        for i in range(24):
            x = -.685+i*.0685
            s.rod((x,y,height),(x,y,height+.029),.0014,s.gold,6)
        pipe(s,[(-.697,y*.42,d),(-.697,y*.42,height+.013),(.967,y*.42,height+.013),
                (.967,y*.42,d)],.008,s.steel)
        # Downcomers at the forward end and a small sloping pipe rack.
        s.beam((.98,y,d),(.861,y,height),.008,.014,s.trim)
    for i in range(7):
        s.box((.029,.063,.005),(.975-.016*i,0,d+.02+.037*i),s.trim,.001)


def crane(s, x, y, z, sign):
    """Jib folded lengthwise at sea. Sheaves, backstay, hook and cab."""
    g = s.gold
    s.rod((x,y,z-.012),(x,y,z+.141),.038,s.white,20,.033)
    s.rod((x,y,z+.113),(x,y,z+.131),.043,s.trim,20)
    s.prism(Outline(rect(.112,.105,x,y),.015),z+.138,z+.219,g,.006, floor=True)
    s.box((.067,.044,.05),(x+.012*sign,y-.06,z+.173),s.white,.005)
    s.box((.061,.046,.027),(x+.015*sign,y-.06,z+.194),s.window,.003)
    s.box((.074,.053,.006),(x+.012*sign,y-.06,z+.221),g,.001)
    a = (x+.035*sign,y,z+.176)
    b = (x+.346*sign,y,z+.222)
    c = (x-.022*sign,y,z+.332)
    s.beam(a,b,.029,.034,g,.005)
    s.beam((x-.028*sign,y,z+.202),c,.03,.027,g,.004)
    s.beam((x+.029*sign,y,z+.201),c,.028,.018,g,.003)
    for p in (a,b,c):
        s.rod((p[0],y-.021,p[2]),(p[0],y+.021,p[2]),.014,s.trim,12)
    for side in (-1,1):
        v = Vector((0,.012*side,0))
        s.rod(Vector(b)+v,Vector(c)+v,.0017,s.black,6)
        s.rod(Vector(c)+v,(x-.052*sign,y+.012*side,z+.174),.0016,s.black,6)
        s.rod((b[0],y+side*.006,b[2]),(b[0],y,z+.154),.0014,s.black,6)
    s.box((.021,.014,.025),(b[0],y,z+.132),s.orange,.004)
    s.rod((b[0],y,z+.11),(b[0],y,z+.132),.003,s.black)


def bulk(s, d):
    hatch = enamel('#A75742')
    batten = enamel('#C07152')
    for i in range(5):
        x = -.59+.357*i
        w = .32 if i<4 else .296
        s.box((.281,w+.023,.042),(x,0,d-.009),s.trim,.005)
        for side in (-1,1):
            s.box((.139,w,.023),(x+.071*side,0,d+.033),hatch,.004)
            for k in range(3):
                s.box((.009,w-.012,.006),(x+side*(.022+.048*k),0,d+.055),batten,.002)
            for k in (-1,0,1):
                s.box((.021,.012,.028),(x+k*.103,side*(w/2+.015),d+.015),s.gold,.002)
        if i<4:
            crane(s,x+.1785,(-1 if i%2 else 1)*.052,d,1 if i<2 else -1)


def build():
    result = []
    for name, length, width, deck, colour, top, trim, height, offset, outfit in [
        ('tanker',2.91,.238,.122,'#29394A','#BC493A','#7E3932',5,-.87,tanker),
        ('gas',2.86,.252,.164,'#2D736F','#7EABA1','#32746B',6,0,carrier),
        ('bulk',2.76,.229,.15,'#405472','#90988D','#405369',5,.87,bulk),
    ]:
        s = Soup()
        s.white, s.black, s.steel = paint('#F4F0E6',rough=.35,coat=.48), enamel('#283038'), steel('#A1AEAC',rough=.37)
        s.gold, s.orange = enamel('#E8AD32'), enamel('#E87038')
        s.deck, s.trim = enamel(top), enamel(trim)
        s.red, s.green, s.warm = [lamp(c,night_glow=12) for c in ('red','leaf','window_warm')]
        s.window = glass('#275563',night_glow=1.2)
        fittings(s,deck,colour,width,length)
        bridge(s,-.936,deck-.009,height)
        outfit(s,deck)
        result.append(s.done(name,(0,offset,0)))
    # Keep all four types in one library. A second append is expensive in
    # a fully dressed city, even if the library only supplies two meshes.
    with bpy.data.libraries.load(str(Path(OUT)/'boats.blend')) as (_, data):
        data.objects = ['container-ship', 'ship-cargo']
    for o in data.objects:
        o.location = (0, 1.74, 0)
        result.append(link(o))
    return result
