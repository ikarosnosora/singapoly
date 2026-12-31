"""The ordinary city between the landmarks: streets with kerbs and lane lines, small blocks, cars, street trees.
Nothing here should draw attention; it is what makes the famous buildings feel like they stand in a real place."""
from kit import *
import numpy as np, sys
sys.path.insert(0, HERE); import layout as L
ROADS = [  # (points, half width)
    ([(-8.9, .1), (-7.0, .25), (-5.4, .55), (-3.6, .72), (-1.9, .42), (-.5, .35), (.9, .95), (2.4, 1.05), (3.9, 1.25), (5.3, 2.35), (6.0, 2.9)], .17),
    ([(-1.9, .42), (-1.7, 1.6), (-1.55, 2.7), (-1.35, 4.35), (-.6, 5.9)], .13), ([(-8.6, 4.85), (-6.8, 4.9), (-4.6, 4.62), (-1.35, 4.35), (1.4, 4.3), (4.2, 4.25), (6.4, 4.75), (8.6, 5.15)], .15),
    ([(-5.4, .55), (-6.1, 1.8), (-6.2, 3.1), (-5.6, 4.72)], .12), ([(6.0, 2.9), (5.7, 3.7), (5.0, 4.4)], .12), ([(-5.2, .5), (-5.35, -.9), (-5.45, -2.5)], .11), ([(-1.0, .32), (-1.15, -.4)], .10), ([(-1.35, -1.05), (-2.45, -1.7), (-2.9, -2.4), (-3.95, -3.2)], .11),
    ([(5.3, 2.35), (6.35, 1.3), (6.6, -.2), (6.55, -1.5), (6.9, -3.0)], .13), ([(.9, .95), (.75, 2.0), (.6, 2.85)], .10), ([(3.9, 1.25), (3.9, 2.8)], .10) ]
def ribbon(P):
    P = L.spline(P, 14, closed=False); N = []
    for i in range(len(P)): a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; d = math.dist(a, b); N.append(((b[1] - a[1]) / d, -(b[0] - a[0]) / d))
    return P, N
def road_dist(X, Y):
    D = np.full(np.shape(X), 9.)
    for P, w in ROADS:
        P = np.array(L.spline(P, 6, closed=False))
        for a, b in zip(P, P[1:]): e = b - a; t = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / (e @ e), 0, 1); D = np.minimum(D, np.hypot(X - a[0] - e[0] * t, Y - a[1] - e[1] * t) - w)
    return D
def track_dist(X, Y):
    P = np.array(L.spline(L.TRACK, 8)); D = np.full(np.shape(X), 9.)
    for a, b in zip(P, np.roll(P, -1, 0)): e = b - a; t = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / (e @ e), 0, 1); D = np.minimum(D, np.hypot(X - a[0] - e[0] * t, Y - a[1] - e[1] * t))
    return D
TOWN = [(-1.7, -2.2, 3.1, 1.9), (-4.6, -1.6, 2.2, 1.7), (-3.4, 1.4, 2.6, 1.5), (1.9, .9, 2.6, 1.5), (4.9, -1.9, 1.9, 1.8), (.2, 1.6, 2.2, 1.2), (4.9, 1.0, 1.4, 1.1)]
PARK = [(-7.9, .95, 1.5, 1.3), (7.45, -1.7, 1.6, 1.4), (-1.0, .95, .55, .35), (1.2, -.35, .5, .3)]
def paved(X, Y, d, bay):
    f = np.zeros(np.shape(X)); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); wob = .16 * np.sin(X * 2.3 + 1.7 * np.sin(Y * 1.9)) + .12 * np.sin(Y * 3.1 + X)
    for x, y, a, b in TOWN: f = np.maximum(f, 1 - ss(.90, 1.02, np.hypot((X - x) / a, (Y - y) / b) + wob * .5))
    for x, y, a, b in PARK: f = f * ss(.92, 1.04, np.hypot((X - x) / a, (Y - y) / b))
    return f * ss(.7, .95, d) * (track_dist(X, Y) > .40)
# ---------- small buildings (masters)
from facade_soup import Soup, Outline, rect, spans

# 8 columns of hand-drawn room types. Seven rows are lit and two rooms on the eighth have a low lamp.
# Each linked copy shifts the rows together, so the lamp and its walls always agree.
def _rooms():
    m = mat('Neighbourhood rooms', '#42545C', rough=.72, ao=0, spec=.18,
            glow='#FFFFFF', night_glow=2.83)
    n, l = m.node_tree.nodes, m.node_tree.links
    if 'Flats' in n: return m
    m.cycles.emission_sampling = 'NONE'
    q = random.Random(583)
    side = 64
    tex = np.ones((16*side, 8*side, 4), 'f4')
    y, x = (np.indices((side,side))+.5)/side
    for j in range(16):
        for i in range(8):
            # Warm pools on the back wall, cooler at floor level. Small pendant or tube.
            cx = q.uniform(.28,.72)
            u = x if q.random() < .5 else 1.-x
            dx = u-cx
            glow = np.exp(-9*dx**2-5*(y-.82)**2)
            v = (.15+.28*y+.70*glow)*(.70+.30*np.sin(x*math.pi))
            v[y>.94] *= .66
            v[(abs(dx)<.012)&(y>.84)] *= .18
            v[(abs(dx)<q.uniform(.052,.19)) & (abs(y-.83)<.031)] = 3.3
            # Books, sideboard and a pot with five leaves.
            if i in (0,2,4,6,7):
                v[(u<.65)&(y<.19)] *= .20
                v[(u<.69)&(abs(y-.20)<.016)] *= .10
                for a in range(4):
                    v[(abs(u-.12-.045*a)<.019)&(y>.2)&(y<q.uniform(.27,.39))] *= q.uniform(.08,.46)
            if i in (2,6):
                X,Y = u-(.27+.31*cx),y-.43
                v[(abs(X)<.05+.16*(y-.20))&(y>.2)&(y<.32)] *= .13
                v[(abs(X)<.011)&(abs(Y)<.12)] *= .1
                for angle in (-1.37,-.7,0,.7,1.37):
                    a,b = math.cos(angle),math.sin(angle)
                    v[((X*a-Y*b)/.03)**2+((Y*a+X*b-.08)/.10)**2<1] *= .13
            if i in (1,2,5,7):
                h = q.uniform(.43,.89)
                v[y>h] *= (.32+.22*np.cos(y*122))[y>h]
                v[abs(y-h)<.014] *= .26
            if i in (0,3,4,5,6):
                f = u < q.uniform(.14,.36)+.055*np.cos(y*6)
                v[f] *= (.50+.21*np.cos(u*98))[f]
            # Approximate warm-to-neutral lamp colours, 2700–4200 K.
            a = q.random()**1.35
            rgb = np.array((1.,.39+.31*a,.124+.32*a))
            if a>.80: rgb = np.array((.87,.78,.65))
            if j==7 and i in (0,4): rgb *= .60
            elif j>=7: rgb = np.array((.025,.047,.073))
            tex[j*side:(j+1)*side,i*side:(i+1)*side,:3] = v[:,:,None]*rgb*q.uniform(.48,1.35)
    im = bpy.data.images.new('Flats',width=8*side,height=16*side,float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(tex.ravel())
    im.update()
    a = n.new('ShaderNodeTexImage'); a.name = 'Flats'; a.image = im
    uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    rnd = n.new('ShaderNodeObjectInfo')
    k = n.new('ShaderNodeMath'); k.operation = 'SNAP'; k.inputs[1].default_value = 1/16
    move = n.new('ShaderNodeCombineXYZ')
    add = n.new('ShaderNodeVectorMath'); add.operation = 'ADD'
    l.new(rnd.outputs['Random'], k.inputs[0]); l.new(k.outputs[0], move.inputs['Y'])
    l.new(uv.outputs[0], add.inputs[0]); l.new(move.outputs[0], add.inputs[1])
    l.new(add.outputs[0], a.inputs[0])
    p = n['Principled BSDF'].inputs
    l.new(a.outputs[0], p['Emission Color'])
    tint = n.new('ShaderNodeMixRGB'); tint.inputs[0].default_value = .12
    tint.inputs[1].default_value = rgba('#334854')
    l.new(a.outputs[0], tint.inputs[2]); l.new(tint.outputs[0], p['Base Color'])
    return m

def _plaster(colour):
    m = mat('Limewash '+colour, colour, rough=.64, bump=.036, bump_scale=175, ao=0, spec=.32)
    n,l = m.node_tree.nodes, m.node_tree.links
    if 'Runoff' not in n:
        v = n.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'
        v.inputs[1].default_value = (105.,105.,9.)
        l.new(n.get('Texture Coordinate').outputs['Object'], v.inputs[0])
        noise = n.new('ShaderNodeTexNoise'); noise.name = 'Runoff'
        noise.inputs['Scale'].default_value = 1.; noise.inputs['Detail'].default_value = 2.
        l.new(v.outputs[0],noise.inputs[0])
        r = n.new('ShaderNodeMapRange')
        for i,f in enumerate((.24,.68,.83,1.01),1): r.inputs[i].default_value = f
        l.new(noise.outputs[0],r.inputs[0])
        base = n['Principled BSDF'].inputs['Base Color']
        h = n.new('ShaderNodeHueSaturation')
        l.new(base.links[0].from_socket,h.inputs['Color'])
        l.new(r.outputs[0],h.inputs['Value']); l.new(h.outputs[0],base)
    return m

class _Block(Soup):
    def __init__(s, style, wall):
        super().__init__(117+style*43)
        s.style = style
        s.wall = _plaster(wall)
        s.cream = _plaster('#E1DBCD')
        s.band = _plaster(['#9DB7AC','#D6BA9B','#CC9179','#B8C8BE','#90B2B0',
                           '#CE9789','#91A8B2','#B97658','#A2B99F','#D1AC7C'][style])
        s.tile = mat('Oxide tile', '#B36C51', rough=.49, coat=.13, ao=0)
        s.metal = mat('Satin aluminium','#B8C1C2',rough=.32,metal=.58,ao=0)
        s.frame = mat('Bronze sash','#475154', rough=.32, metal=.46, ao=0)
        s.fascia = mat('Spandrel','#46626B', rough=.25, metal=.27, coat=.32, ao=0)
        s.roof = mat('Mineral deck','#ACA89C',rough=.78,ao=0,bump=.06,bump_scale=115)
        s.solar = mat('PV cell','#324962',rough=.18,metal=.4,coat=.4,ao=0)
        s.leaves = [mat('Courtyard '+c,c,rough=.6,ao=0) for c in ('#567B48','#729857','#98AA52')]
        s.glass = mat('Float glass','#BDDFED',metal=.96,rough=.107,alpha=.21,ao=0)
        s.rooms = _rooms()
        s.slots = []

    def lath(s,f,x,X,z,Z,d,D,m):
        # The narrowest sections are only one pixel wide. Leave out the embedded back face.
        p = f.p
        a,b,c,e = [p(u,v,D) for u,v in ((x,z),(X,z),(X,Z),(x,Z))]
        g,h,i,j = [p(u,v,d) for u,v in ((x,z),(X,z),(X,Z),(x,Z))]
        s.poly((a,b,c,e),m,f.n)
        s.poly((g,h,b,a),m,(0,0,-1)); s.poly((e,c,i,j),m,(0,0,1))
        s.poly((a,e,j,g),m,tuple(-k for k in f.u)); s.poly((b,h,i,c),m,f.u)

    def room(s,f,x,X,z,Z,dep,skin,tall=False):
        # Window() supplies the eased plaster reveal and a single thin reflective sheet.
        s.window(f,x,X,z,Z,dep,skin,s.glass,ch=.0022,sill=s.metal,wob=.023)
        if not s.slots:
            s.slots = list(range(16)); s.q.shuffle(s.slots)
        i,j = s.q.randrange(8),s.slots.pop()
        back = dep + min(.013,(X-x)*.19)
        corners = ((x,z),(X,z),(X,Z),(x,Z))
        def layer(depth): return [f.p(a,b,-depth) for a,b in corners]
        a,b = layer(dep),layer(back)
        def uv(margin):
            return [((i+u)/8,(j+v)/16) for u,v in
                    ((margin,margin),(1-margin,margin),(1-margin,1-margin),(margin,1-margin))]
        inner,outer = uv(.115),uv(.025)
        s.poly(b,s.rooms,f.n,inner)
        for u in range(4):
            v = (u+1)%4
            s.poly([a[u],a[v],b[v],b[u]],s.rooms,uv=[outer[u],outer[v],inner[v],inner[u]])
        frame = s.frame if tall or s.style in (0,1,7) else s.metal
        for u in (x, .5*(x+X), X):
            s.lath(f,u-.00165,u+.00165,z,Z,-dep,-dep+.0036,frame)
        for v in (z,Z,Z-(Z-z)*.23):
            s.lath(f,x,X,v-.0012,v+.0012,-dep,-dep+.003,frame)

    def ac(s,f,x,z):
        s.bar(f,x-.026,x+.026,z,z+.004,-.002,.025,s.cream,.001)
        s.bar(f,x-.020,x+.020,z+.004,z+.030,.003,.021,s.metal,.0015)
        s.rod(f.p(x-.004,z+.017,.020),f.p(x-.004,z+.017,.022),.010,s.frame,12)
        s.rod(f.p(x-.004,z+.017,.022),f.p(x-.004,z+.017,.023),.0028,s.metal,7)
        for v in (.012,.017,.022):
            s.lath(f,x-.013,x+.005,z+v-.0007,z+v+.0007,.022,.0224,s.metal)
        s.rod(f.p(x+.023,z+.015,0),f.p(x+.023,z+.015,.014),.0016,s.frame,6)

    def pot(s,f,x,X,z,d=.020):
        s.bar(f,x,X,z,z+.014,d-.016,d+.004,s.tile if s.style in (2,4,5) else s.band)
        for u in np.linspace(x+.009,X-.009,max(2,round((X-x)/.017))):
            p = f.p(float(u),z+.012,d-.008)
            for j in range(8):
                a = j*2.4
                s.leaf(p,(.43*math.cos(a),.43*math.sin(a),.903),(0,0,1),
                       s.q.uniform(.012,.032),s.q.uniform(.007,.016),s.pick(s.leaves),'broad',.18)

    def gallery(s,f,x,X,z,plant):
        s.bar(f,x,X,z-.006,z+.005,-.002,.030,s.cream)
        s.bar(f,x,X,z+.005,z+.024,.018,.028,s.band,.0015)
        s.bar(f,x,X,z+.031,z+.034,.021,.027,s.metal,.001)
        for j in range(4):
            u = x+.005+(X-x-.010)*j/3
            s.lath(f,u-.0015,u+.0015,z+.024,z+.032,.022,.025,s.frame)
        for u in (x,X-.005):
            s.bar(f,u,u+.005,z,z+.031,0,.027,s.cream,.001)
        if plant: s.pot(f,x+.007,min(X-.007,x+.079),z+.016,.013)

    def stair(s,f,x,X,z,H):
        # A breezeblock screen over the landings, with a rail visible through the slots.
        s.plain(f,s.frame,x,X,z,z+H)
        s.lath(f,x,X,z+.48*H,z+.53*H,.001,.010,s.cream)
        for i in range(5):
            u = x+(X-x)*i/4
            s.lath(f,u-.003,u+.003,z,z+H,.012,.022,s.band)
        for i in range(7):
            a = z+i*H/7
            s.lath(f,x,X,a,a+.004,.011,.021,s.band)

    def facade(s,f,side,n):
        st = s.style
        W = f.w
        high = st in (1,3,6)
        front = (side%2==0) if st!=9 else side%2==1
        school = st==4 and front
        stop = st in (4,5,8) and (front or st==5)
        stair = .066 if stop else 0
        u0,u1 = .008, W-.008-stair
        bays = max(2,round((u1-u0)/(.099 if high else .12)))
        q = (u1-u0)/bays
        floor = f.h/(n+.19)
        for k in range(n):
            z = 0. if not k else (k+.19)*floor
            H = floor*(1.19 if k==0 else 1)
            end = z+H
            tall = high or not k or st==7
            deck = k and ((st==3 and k in (3,7)) or (st==6 and k%5==0) or (st==7 and k==n-1))
            # The upper rooms open onto a common gallery or private recessed balconies.
            fill = .93 if tall else (.84 if st in (0,4,9) else .71)
            low = z + H*(.085 if tall or school else .285)
            top = z + H*(.90 if tall else .82)
            skin = s.fascia if high or not k else (s.band if st in (0,5) else s.wall)
            if deck: skin = s.frame
            s.plain(f,skin,0,W,z,low-.0022)
            s.plain(f,skin,0,W,top+.0022,end)
            left = 0.
            for i,(x,X) in enumerate(spans(u0,u1,bays,fill)):
                s.plain(f,skin,left,x-.0022,low-.0022,top+.0022)
                s.room(f,x,X,low,top,.014 if not k or deck or school else .0075,skin,tall)
                left = X+.0022
                a,b = u0+i*q,u0+(i+1)*q
                if k==0:
                    s.bar(f,a-.007,a+.007,z,end,-.002,.023,s.cream)
                    if st in (0,2,5,7,9) and (front or i%2):
                        s.beam(f.p((a+b)/2,end-.012,.001),f.p((a+b)/2,end-.030,.030),
                               q-.003,.004,s.tile if i%3!=1 else s.band,.001)
                        s.lath(f,a,b,end-.038,end-.029,.029,.031,s.tile if i%3!=1 else s.band)
                elif deck:
                    s.bar(f,a-.004,a+.004,z,end,.001,.018,s.metal,.001)
                    s.gallery(f,a,b,z,True)
                elif school:
                    s.gallery(f,a,b,z,i==1 and k%2==0)
                    s.bar(f,a-.005,a+.005,z,end,.016,.026,s.cream)
                elif st in (2,8) and (i==0 or (front and i==bays-1)):
                    s.gallery(f,a,b,z,(i+k+side)%3==1)
                elif high:
                    if st==1 or (st==3 and i==0) or (st==6 and i%2==0):
                        s.bar(f,a-.005,a+.005,z,end,-.003,.020,s.band if st==1 else s.cream)
                    if st==1:
                        s.lath(f,a+.5*q-.0025,a+.5*q+.0025,z,end,-.005,.016,s.metal)
                else:
                    s.bar(f,x-.006,X+.006,top+.002,top+.008,-.002,.016,
                          s.tile if st==5 else s.cream,.0015)
                    if st==9 and front and i==1:
                        s.pot(f,a,b,low-.012)
                    elif (i+k+side)%3==0 and st!=7:
                        s.ac(f,(x+X)/2,z+.002)
                    if st in (0,9):
                        s.bar(f,a-.005,a+.005,z,end,-.001,.015,s.cream)
            s.plain(f,skin,left,W,low-.0022,top+.0022)
            if stop:
                s.stair(f,u1+.003,W-.005,z,H)
            if not high or deck or k==0:
                s.bar(f,-.012,W+.012,end-.009,end+.002,-.001,.024 if not k else .014,
                      s.band if st==7 else s.cream)
                s.lath(f,0,W,end-.012,end-.009,.001,.009,s.roof)
            else:
                s.lath(f,0,W,end-.005,end+.002,-.002,.008,s.metal)
        if high:
            # Continuous piers through the cut-outs of the office terraces.
            for x in ((.002,W-.002) if st!=3 else (.002,W-.004,u0+q)):
                s.bar(f,x-.008,x+.008,0,f.h,-.006,.026,s.cream)
            if st==3:
                for i in range(3):
                    x = u0+q+.011+i*.010
                    s.bar(f,x-.0025,x+.0025,floor*1.19,f.h,-.004,.021,s.band,.001)
        if st in (0,2,4,5,8,9):
            x = W-.001
            s.rod(f.p(x,.014,.011),f.p(x,f.h,.011),.003,s.metal,8)

    def services(s,w,d,h):
        st = s.style
        x = w*(.19 if st%2 else -.18)
        y = d*.13
        # The lift overrun, its coping and an open exhaust louvre.
        s.box((.115,.097,.060),(x,y,h),s.wall,.003)
        s.box((.125,.107,.007),(x,y,h+.059),s.cream,.002)
        s.box((.050,.004,.035),(x,y-.049,h+.012),s.frame,.001)
        for i in range(5):
            s.box((.052,.006,.002),(x,y-.051,h+.016+i*.006),s.metal,.0006)
        if st in (0,2,4,5,8,9):
            # Ribbed header tank, inlet and two downpipes.
            tx = -x
            s.box((.084,.079,.010),(tx,y,h),s.roof)
            s.rod((tx,y,h+.010),(tx,y,h+.053),.032,s.metal,18)
            for z in (.014,.027,.040,.052):
                s.rod((tx,y,h+z),(tx,y,h+z+.003),.034,s.cream,18)
            s.rod((tx,y,h+.055),(tx,y,h+.061),.014,s.metal,16)
            for v in (y-.012,y+.012):
                s.rod((tx,v,h+.009),(x,v,h+.009),.003,s.metal)
                s.rod((tx+.037,v,h+.009),(tx+.037,v,h+.042),.002,s.metal)
        else:
            for j in range(2):
                u=-x+(j-.5)*.059
                s.box((.054,.067,.031),(u,y,h),s.metal,.002)
                s.rod((u,y,h+.030),(u,y,h+.033),.020,s.frame,16)
                s.rod((u,y,h+.033),(u,y,h+.036),.006,s.roof,8)
                for k in range(-2,3):
                    s.box((.003,.034,.002),(u+k*.005,y,h+.033),s.metal,.0005)
        if st in (1,3,4,6,7):
            for j in range(4):
                u = (j-1.5)*.057
                for k in range(2):
                    v = -d*.21+(k-.5)*.039
                    s.box((.057,.039,.011),(u,v,h),s.metal,.001)
                    s.box((.054,.036,.003),(u,v,h+.011),s.solar,.0008)
        else:
            for i in range(2):
                u = x+i*.039
                v = -d*.20
                s.rod((u,v,h),(u,v,h+.025),.009,s.metal,10)
                s.rod((u,v,h+.025),(u,v,h+.030),.013,s.frame,10)
                s.rod((u,v,h+.030),(u,v,h+.032),.014,s.cream,10)
            s.box((.018,d*.26,.012),(x,-d*.07,h),s.roof)
        if st in (0,2,5,9):
            # Warm quarry-tile walk from the lift to the perimeter service strip.
            for i in range(4):
                for j in range(3):
                    u,v = .037*(i-1.5),.037*(j-1)-d*.205
                    s.box((.036,.036,.0025),(u,v,h),s.band,.0006)
        if st in (5,9):
            # One line of light cottons. The folds and the slack in the line catch the low sun.
            v = -d*.24
            left,right = -.139,.045
            for u in (left,right):
                s.rod((u,v,h),(u,v,h+.060),.0018,s.frame,6)
            def height(u): return h+.060-.007*math.sin(math.pi*(u-left)/(right-left))
            for j in range(8):
                a,b = left+j*.023,left+(j+1)*.023
                s.rod((a,v,height(a)),(b,v,height(b)),.0008,s.metal,5)
            for i,c in enumerate(('#B9CDCA','#D6C1AA','#E0D8CB')):
                m = mat('Cotton '+c,c,rough=.82,sheen=.15,ao=0)
                lo = left+.018+i*.048
                for j in range(6):
                    a,b = lo+j*.006,lo+(j+1)*.006
                    def corner(u,t):
                        return (u+.004*t,v+.0019*math.cos((u-lo)*505)-t*.005,
                                height(u)-t*(.034+.006*(i%2)))
                    s.poly([corner(a,0),corner(a,1),corner(b,1),corner(b,0)],m)
        if st in (3,7,9):
            x = w*.36
            s.box((.033,d*.64,.018),(x,0,h),s.band)
            for j in range(8):
                s.fern((x,d*(j-3.5)*.079,h+.018),.026,s.leaves,8,.25,1.6)

# The original ten lots had four different amounts of overhang. Keep the exact
# outside dimensions, including the coping, plus the .070 lift overrun.
WALL = ['#DBD4BC','#DAD6C8','#E0D7C8','#D7D5CC','#D1D9CF',
        '#E1CDBE','#CED4D7','#DCD0BA','#DDD5C5','#D8CDB8']
_LOTS = [(.55,.40,.55,.019,5), (.42,.42,.85,.023,7), (.50,.36,.45,.007,4),
         (.40,.40,1.10,.019,9), (.62,.34,.62,.0405,5), (.44,.38,.72,.007,6),
         (.38,.38,1.35,.023,11), (.52,.44,.38,.0405,3), (.46,.34,.95,.0405,8),
         (.36,.50,.58,.019,5)]

def block(w, d, h, wall, style, rnd):
    s = _Block(style,wall)
    over,n = _LOTS[style][3:]
    w,d = w+over*2,d+over*2
    r = .036 if style in (0,2,7) else .015
    out = Outline(rect(w-.064,d-.064),r,5)
    s.shell(out,0,h,s.wall,lambda f,i:s.facade(f,i,n))
    s.prism(Outline(rect(w,d),r+.012,5),0,.015,s.roof,.003, floor=True)
    eaves = Outline(rect(w,d),r+.009,5)
    s.prism(eaves,h-.007,h+.001,s.cream,.003,floor=True)
    s.parapet(Outline(rect(w-.027,d-.027),r,5),h+.001,.024,.010,s.wall,s.roof,.002,drop=-.003)
    s.services(w,d,h+.004)
    return [s.done(f'block{style}')]

def terrace(n, rnd):
    """Two-storey shophouses. The shop is set back under a continuous five-foot way."""
    from facade_soup import frame
    s = _Block(2,WALL[2])
    s.q.seed(240+n)
    w = .19
    L = n*w
    e = L/2
    cols = rnd.sample(['#DCB7A4','#DECE9F','#BDD3C5','#C6B8D0','#E0DACE','#DDBF9F','#B8C9D4','#DBBBC0'], n)
    shutters = ['#35796B','#59787A','#99564A','#60839A','#487165','#746865']
    roofs = [mat('Baked clay '+c,c,rough=.59,ao=0) for c in ('#BE654B','#AE5542','#C57255')]
    cream = s.cream
    def opening(f,x,X,z,Z,m,wood,openleaf):
        s.plain(f,m,x,X,0,z-.0022)
        s.plain(f,m,x,X,Z+.0022,f.h)
        a,b = x+.013,X-.013
        for u,v in ((x,a-.0022),(b+.0022,X)):
            s.plain(f,m,u,v,z-.0022,Z+.0022)
        s.room(f,a,b,z,Z,.005,m)
        s.bar(f,a-.007,b+.007,z-.008,z-.001,-.001,.012,cream,.0014)
        s.bar(f,a-.006,b+.006,Z-.001,Z+.006,-.001,.008,cream,.0015)
        if not wood: return
        # Two enamel shutter leaves with a glazed fanlight above.
        for side in (-1,1):
            centre = (x+X)/2+side*(b-a)*(.45 if openleaf else .24)
            half = (b-a)*(.142 if openleaf else .23)
            lo,hi = centre-half,centre+half
            top = Z-(Z-z)*.205
            s.bar(f,lo,hi,z,top,.001,.006,wood,.001)
            for j in range(7):
                v = z+(j+.9)*(top-z)/8
                s.lath(f,lo+.001,hi-.001,v,v+.0034,.006,.0086,wood)
        s.lath(f,a-.002,b+.002,top,top+.004,.001,.008,cream)

    def face(f,m,wood,upper,count=2):
        for i in range(count):
            x,X = f.w*i/count, f.w*(i+1)/count
            opening(f,x,X,.022 if upper else .012,f.h-.022 if upper else f.h-.009,
                    m,wood if upper else None,s.q.random()<.73)
        if upper:
            for u in (.0065,f.w-.0065):
                s.bar(f,u-.004,u+.004,0,f.h,-.001,.007,cream,.001)
                s.bar(f,u-.006,u+.006,f.h-.021,f.h-.014,-.001,.010,cream,.001)
    for i,c in enumerate(cols):
        x = (i-(n-1)/2)*w
        a,b = x-w/2,x+w/2
        m = _plaster(c)
        wood = mat('Shutter',shutters[(n+i*5)%len(shutters)],rough=.41,coat=.16,ao=0)
        # Preserve the old palette draw count for the following row.
        for j in range(3): rnd.choice(range(4))
        for y,sign in ((-.110,1),(.169,-1)):
            start,stop = x-sign*w/2,x+sign*w/2
            face(frame((start,y),(stop,y),.007,.119),m,wood,False)
            v = y-.032 if sign==1 else y
            face(frame((start,v),(stop,v),.127,.265),m,wood,True,2 if (i+n)%3 else 3)
            s.box((w-.001,.031,.012),(x,v,.116),cream,.002)
            s.box((w-.001,.022,.007),(x,v,.252),cream,.001)
        s.box((w-.001,.078,.014),(x,-.150,.112),m,.002)
        s.box((w-.001,.376,.009),(x,-.002,0),s.roof,.001)
        for sign in (-1,1):
            u=x+sign*(w/2-.013)
            s.box((.015,.016,.111),(u,-.176,.006),m,.0015)
            for z,width,h in ((.009,.022,.023),(.031,.024,.005),(.101,.020,.008),(.108,.025,.006)):
                s.box((width,.022,h),(u,-.176,z),cream,.001)
        if i%2==0:
            for k in range(9):
                u = x+(k-4)*.0185
                s.beam((u,-.146,.136),(u,-.186,.113),.0183,.004,
                       wood if k%2==0 else cream,.0008)
        if i:
            s.rod((a,-.158,.015),(a,-.158,.261),.0028,s.metal,7)
    # Full return elevations and gable vents. The end rooms share the same interior atlas.
    for sign,col in ((1,cols[-1]),(-1,cols[0])):
        x = sign*(e-.015)
        wall = _plaster(col)
        wood = mat('Shutter','#4B746D',rough=.39,ao=0)
        for bottom,top,y0 in ((.006,.122,-.11),(.122,.265,-.142)):
            a,b = (y0,.169) if sign>0 else (.169,y0)
            f=frame((x,a),(x,b),bottom,top)
            face(f,wall,wood,True,3)
            s.bar(f,0,f.w,-.004,.008,-.001,.013,cream,.0015)
            if bottom<.01: s.bar(f,0,f.w,0,.025,0,.010,s.band,.0015)
        s.poly([(x,-.169,.262),(x,.209,.262),(x,.020,.384)],wall,(sign,0,0))
        s.box((.018,.366,.010),(x,.02,.258),cream,.002)
        s.box((.009,.069,.037),(x+sign*.002,.02,.283),s.frame,.002)
        for j in range(5): s.box((.012,.073,.003),(x+sign*.006,.02,.284+j*.008),wood,.0008)
        for side in (-1,1):
            s.beam((x,.02,.376),(x,.02+side*.189,.261),.022,.011,cream,.002)
    # Overlapping courses of S tiles. The trough and roll meet on every course.
    for sign in (-1,1):
        gutter = -.176 if sign<0 else .20947861
        s.rod((-e,gutter,.266),(e,gutter,.266),.005,s.metal,10)
        s.beam((-e,.02+sign*.185,.264),(e,.02+sign*.185,.264),.012,.011,cream,.002)
        s.poly([(-e,.02,.383),(e,.02,.383),(e,.02+sign*.19,.264),(-e,.02+sign*.19,.264)],roofs[1],(0,.516*sign,.857))
        for j in range(7):
            for i in range(10*n):
                x = -e+i*.019
                mt = s.q.choices(roofs,(6,2,2))[0]
                A,B,N = [],[],[]
                for u in range(6):
                    a=math.tau*u/5
                    dz=.0027*math.cos(a)
                    dx=x+.019*u/5
                    for row,k in ((A,j+1),(B,j)):
                        row.append((dx,.02+sign*.19*k/7,.390-.116*k/7+dz+(.002 if row is A else 0)))
                    N.append((.58*math.sin(a),.50*sign,.85))
                s.strip(A,B,N,N,mt)
                s.strip([(x,y,z-.004) for x,y,z in A],A,[(0,sign,0)]*6,[(0,sign,0)]*6,mt)
    s.rod((-e,.02,.392),(e,.02,.392),.012,roofs[1],12)
    return [s.done(f'terrace{n-4}')]

def masters():
    r = random.Random(11); M = []
    for i,(w,d,h,_,_) in enumerate(_LOTS):
        o, = block(w,d,h,WALL[i],i,r)
        M.append((o,math.hypot(w,d)/2,h,'mid' if h<.7 else 'high'))
    for n in (4,5,6):
        o, = terrace(n,r)
        M.append((o,n*.19/2+.05,.38,'row'))
    return M
# ---------- streets
def roads():
    """Unite the streets before cutting the kerbs. Rolling a disc around
    that outline gives tangent returns on both sides of every branch."""
    from mathutils.geometry import delaunay_2d_cdt
    tar = mat('asphalt', '#6B6D74', rough=.9, bump=.12, bump_scale=140, ao=.3, spec=.25)
    kerb = clay('#E9E2D4', bump=.04)
    line = mat('roadline', '#F4EFE4', rough=.7, ao=0)
    z = L.GROUND
    radius = .115
    def unit(a):
        return Vector((math.cos(a), math.sin(a)))
    def arc(p, n, r):
        a = math.atan2(n.y, n.x)
        return [p + unit(a + math.pi*i/20)*r for i in range(1,20)]
    def triangulate(polys):
        verts, faces = [], []
        for poly in polys:
            faces.append(list(range(len(verts), len(verts)+len(poly))))
            verts.extend(poly)
        v, _, f, _, _, ids = delaunay_2d_cdt(verts, [], faces, 0, 1e-6)
        return v, zip(f, ids)

    # The eastern end disappears into the hill well before its last
    # control point. Finish on the last level stretch with a turning head.
    paths, outlines, lead = [], [], {}
    for j,(control,w) in enumerate(ROADS):
        P, N = (list(map(Vector,points)) for points in ribbon(control))
        if j == 2:
            stop = next(i for i,p in enumerate(P) if p.x > 5.6)
            P, N = P[:stop+1], N[:stop+1]
            # Its western end runs into the northern hill. Finish there in
            # the same way, on the last stretch clear of the slope.
            start = next(i for i,p in enumerate(P) if p.x > 1.2)
            lead[j] = sum(math.dist(a,b) for a,b in zip(P[:start],P[1:start+1]))      # the stripes stay where they are
            P, N = P[start:], N[start:]
            heads = ((P[0],.235),(P[-1],.285))
            for head,size in heads:
                outlines.append([head + unit(TAU*i/64)*(size+radius) for i in range(64)])
        paths.append((np.array(P),w))
        r = w + radius
        outlines.append([p+n*r for p,n in zip(P,N)] + arc(P[-1],N[-1],r)
                       + [p-n*r for p,n in zip(P,N)][::-1] + arc(P[0],-N[0],r))

    # Internal edges occur in opposite pairs. The surviving directed
    # edges bound one or more blocks, with asphalt always to the left.
    points, tris = triangulate(outlines)
    edges = set()
    for tri, owners in tris:
        if owners:
            for a,b in zip(tri,tri[1:]+tri[:1]):
                if (b,a) in edges: edges.remove((b,a))
                else: edges.add((a,b))
    following = dict(sorted(edges))
    loops = []
    while following:
        i = next(iter(following))
        rim = []
        while i in following:
            rim.append(points[i])
            i = following.pop(i)
        loop = []
        for i,p in enumerate(rim):
            a = (p-rim[i-1]).normalized()
            b = (rim[(i+1)%len(rim)]-p).normalized()
            turn = math.atan2(a.cross(b),a.dot(b))
            normal = Vector((-a.y,a.x))
            if turn < -.06:
                n = math.ceil(-turn/.115)
                start = math.atan2(normal.y,normal.x)
                normals = [unit(start+turn*k/n) for k in range(n+1)]
            else:
                normals = [(normal+Vector((-b.y,b.x)))/(1+a.dot(b))]
            loop.extend((p+inward*radius, inward) for inward in normals)
        loops.append(loop)

    # Pave the same outline, including the cheeks of the junction. Holes
    # inside a city block are covered twice and remain open to the grass.
    def level(x,y):
        rise = max(0.,min(1.,(x-5.22)/.43,(y-4.)/.29))
        return z+.036 + .014*rise
    polys = []
    for loop in loops:
        poly = [p for p,n in loop]
        if sum(a.cross(b) for a,b in zip(poly,poly[1:]+poly[:1])) < 0: poly.reverse()
        polys.append(poly)
    verts, tris = triangulate(polys)
    faces = [tri for tri,owners in tris if len(owners)%2]
    O = [mesh('road', [(x,y,level(x,y)) for x,y in verts], faces, tar, sm=60)]

    # Check both lips against the track, then sweep each surviving run
    # separately. A small ramp buries the cut end in the verge.
    profile = ((-.004,-.086),(-.004,.010),(.004,.016),(.066,.016),(.072,.010),(.072,-.086))
    for loop in loops:
        xy = np.array([[p-n*k for k in (-.004,.072)] for p,n in loop])
        clear = track_dist(xy[:,:,0],xy[:,:,1]).min(axis=1) > .49
        closed = clear.all()
        first = 0 if closed else int(clear.argmin())
        run = []
        for i in range(first,first+len(loop)+1):
            j = i%len(loop)
            if clear[j]: run.append(loop[j])
            if run and (not clear[j] or i == first+len(loop)):
                if len(run)>1:
                    sections = []
                    for k,(p,n) in enumerate(run):
                        drop = .014 if not closed and k in (0,len(run)-1) else 0.
                        sections.append([(x,y,level(x,y)+h-drop)
                                         for d,h in profile for x,y in [p-n*d]])
                    O.append(loft(sections,kerb,caps=not closed,name='pave',sm=50))
                run = []

    # Measure the stripes along each centreline. Leave the mouth of each
    # junction clear, even where two lanes meet at an oblique angle.
    V, F = [], []
    for j,(P,w) in enumerate(paths):
        along = np.r_[0.,np.linalg.norm(np.diff(P,axis=0),axis=1).cumsum()]
        s = np.arange(.16-lead.get(j,0.),along[-1]-.12,.22); s = s[s > .16]
        pos = lambda t: np.stack([np.interp(t,along,q) for q in P.T],axis=1)
        centres = pos(s)
        keep = np.ones(len(s),bool)
        for head,size in heads:
            keep &= np.linalg.norm(centres-np.array(head),axis=1) > size+.095
        for Q,r in paths:
            if Q is not P:
                keep &= (np.linalg.norm(centres[:,None,:]-Q,axis=2).min(axis=1) > r+.10)
        for a,b in zip(pos(s[keep]-.052),pos(s[keep]+.052)):
            n = (b-a)[::-1]*np.array([1.,-1.])*(.006/math.dist(a,b))
            F.append(tuple(range(len(V),len(V)+4)))
            V.extend((x,y,level(x,y)+.0015) for x,y in (a+n,b+n,b-n,a-n))
    # A clipped verge fills the old roadbed on the hillside beyond the
    # turning circle. Use linked shrubs in two staggered rows.
    import plants
    for i,(x,y,h,size) in enumerate((
            (6.03,4.49,.032,1.12),(6.07,4.69,.034,1.24),(5.98,4.84,.038,1.06),
            (6.22,4.57,.032,1.28),(6.25,4.78,.038,1.19),(6.16,4.94,.046,1.10),
            (6.41,4.61,.030,1.05),(6.44,4.78,.041,1.21),(6.38,4.96,.053,1.18),
            (6.58,4.68,.034,1.20),(6.63,4.86,.051,1.24),(6.78,4.79,.051,1.13),
            (6.92,4.76,.053,1.),(7.06,4.74,.061,.96),
            (.80,4.13,.040,.70),(.76,4.28,.042,.80),(.80,4.43,.038,.72),
            (.64,4.07,.046,.66),(.61,4.21,.048,.76),(.63,4.37,.046,.70))):
        shrub = plants.shrub(0)
        shrub.name = 'verge'
        O.append(at(shrub,(x,y,z+h),(0,0,i*2.4),(size,size,.71*size)))
    return O + [mesh('dashes',V,F,line,sm=0)]
def plot(X, Y, Z):
    """the hill is cut level where the hawker centre stands, for its covered way too; behind it the slope is filled up. The lawn runs up to its kerb, and in front there is a green step down to the path. Works on arrays and on single numbers"""
    x, y, h, s = L.PLACE['hawker']; b = L.BASE['hawker'] + .004; a = math.radians(h); ss = lambda p, q, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - p) / (q - p), 0, 1)); dx, dy = X - x, Y - y; u, v = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
    u0, u1, v0, v1 = -.96 * s, 1.40 * s, -.665 * s, .64 * s; f = np.maximum(v0 - v, 0); k = .04; cap = b - .115 * ss(0, .22, f); low = np.minimum(Z, cap) - np.maximum(k - abs(Z - cap), 0) ** 2 / (4 * k) * ss(0, .1, f)      # f = how far in front of the kerb
    d = np.hypot(np.maximum(np.maximum(u0 - u, u - u1), 0), np.maximum(v - v1, 0)); w = ss(0, .30, d)
    bank = np.where(f > 0, low, b) * (1 - w) + Z * w
    # The ten entrance treads in hawker.hall drop .015 every .030.
    # Follow the stair pitch between its stone cheeks. The rounded bank
    # on either side would otherwise bury the upper four treads.
    run = -v / s - .651
    stairs = (1 - ss(.133, .218, abs(u / s - .05))) * ss(-.062, 0, run) * (1 - ss(.285, .397, run))
    grade = L.BASE['hawker'] + s * (.0182 - .5 * run - .016)
    return bank + stairs * (grade - bank)
def terraces():
    """the same for the ground that models/island.py has built"""
    g = bpy.data.objects.get('ground')
    if not g: return
    n = len(g.data.vertices); co = np.empty(n * 3, 'f4'); g.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); q = (abs(co[:, 0] - L.PLACE['hawker'][0]) < 2.4) & (abs(co[:, 1] - L.PLACE['hawker'][1]) < 1.8) & (co[:, 2] > .05); co[q, 2] = plot(co[q, 0], co[q, 1], co[q, 2]); g.data.vertices.foreach_set('co', co.ravel()); g.data.update()
LATE = ('hawker',)      # came when the shots were framed: the town is dealt out as before, and only then its plot is cleared, so no other house or tree on the island moves
def make_room(O, k):
    """O = [(object, how much room it needs beside a landmark)]"""
    P = [(x, y, KEEP[n] * s * k) for n, (x, y, h, s) in L.PLACE.items() if n in LATE]; gone = [o for o, r in O if any(math.hypot(o.location[0] - x, o.location[1] - y) < c + r for x, y, c in P)]; [retire(o) for o in gone]; return [o for o, _ in O if o not in gone]
def places(seed=5):
    """where small buildings may stand: in town, clear of landmarks, streets, tiles, water"""
    import island; r = random.Random(seed); M = masters(); O = []; used = [(x, y, KEEP.get(k.split('.')[0], 1.0) * s) for k, (x, y, h, s) in L.PLACE.items() if k not in LATE] + OPEN; pts = [(r.uniform(-10.5, 10.5), r.uniform(-4., 6.)) for _ in range(9000)]; X = np.array([p[0] for p in pts]); Y = np.array([p[1] for p in pts]); land, bay = island.fields(X, Y); rd = road_dist(X, Y); tr = track_dist(X, Y); pv = paved(X, Y, -land, bay); put = []
    for i, (x, y) in enumerate(pts):
        if -land[i] < .8 or bay[i] < .36: continue
        kind = 'town' if pv[i] > .6 else 'north' if y > 2.2 and abs(x) < 9 and r.random() < .5 else None
        if not kind: continue
        near = min(max(abs(x + 1.75), 0) + max(abs(y + 2.6), 0), 9); pick = [m for m in M if (m[3] == 'row' and y > -3) or (m[3] == 'mid') or (m[3] == 'high' and (near < 2.6 or y > 3.2))]; o, R, h, k = r.choice(pick)
        if rd[i] < R * .55 + .07 or tr[i] < R * .7 + .42 or bay[i] < R * .7 + .16 or any(math.hypot(x - a, y - b) < R * .6 + c * .92 for a, b, c in used) or any(math.hypot(x - a, y - b) < (R + c) * .74 for a, b, c in put): continue
        # face the nearest street
        e = .02; gx, gy = road_dist(np.array([x + e]), np.array([y]))[0] - rd[i], road_dist(np.array([x]), np.array([y + e]))[0] - rd[i]; a = math.atan2(gy, gx) + math.pi / 2 if rd[i] < 1.4 else r.choice([0, .3, -.3]); a = a + math.pi if False else a; c = o.copy(); link(c); c.name = f'fab.{len(put):03d}'; at(c, (x, y, L.GROUND + .012), (0, 0, a - math.pi if math.cos(a) < 0 else a), 1); put.append((x, y, R)); O.append(c)
    [retire(m[0]) for m in M]; O = make_room([(o, p[2] * .6) for o, p in zip(O, put)], .92); print('fabric buildings', len(O), flush=True); return O, put
OPEN = [(.25, -3.75, .75), (1.2, -4.0, .5)]          # lawns kept free so the landmarks behind them are not hidden
KEEP = {'merlion': .75, 'fullerton': 1.05, 'cbd': 1.6, 'laupasat': .75, 'chinatown': 2.0, 'temple': .85, 'mbs': 1.9, 'artscience': 2.0, 'helix': .7, 'esplanade': 1.4, 'flyer': 1.35, 'gardens': 1.9, 'stadium': 1.65, 'mosque': .75, 'ion': 1.1, 'tangs': .7, 'orchard': 1.2, 'botanic': 1.2, 'hdb': 1.0, 'port': 1.1, 'airport': 1.7, 'mrt': 1.3, 'sentosa': 1.9, 'hawker': 1.05}
def build(): O, _ = places(); return roads() + O
# ---------- planting
def plant_masters():
    f = os.path.join(OUT, 'plants.blend')
    if not os.path.exists(f): return {}
    with bpy.data.libraries.load(f) as (a, b): b.objects = list(a.objects)
    P = {}
    for o in b.objects:
        if o and not o.get('retired') and o.type == 'MESH': P.setdefault(o.name.split('-')[0].split('.')[0], []).append(o)
    return P
def greens(put, seed=9):
    """rain trees along the streets, a real forest in the middle and west, coconut palms on every beach, bougainvillea along the kerbs"""
    import island; P = plant_masters(); r = random.Random(seed); O = []
    if not P: return O
    lm = [(x, y, KEEP.get(k.split('.')[0], 1.0) * s) for k, (x, y, h, s) in L.PLACE.items() if k not in LATE] + OPEN; done = []
    def test(pts): X = np.array([p[0] for p in pts]); Y = np.array([p[1] for p in pts]); land, bay = island.fields(X, Y); Z, _, _ = island.height(X[:, None], Y[:, None]) if False else (None, 0, 0); return -land, bay, road_dist(X, Y), track_dist(X, Y), paved(X, Y, -land, bay)
    def z(x, y): 
        d = 1.; hill = .55 * math.exp(-(((x + 3.4) / 2.6) ** 2 + ((y - 5.4) / .95) ** 2)) + .22 * math.exp(-(((x - 8.2) / 1.6) ** 2 + ((y - 5.3) / .5) ** 2)); return float(plot(x, y, L.GROUND + hill))
    def add(kind, x, y, s, gap, h=None):
        if any(abs(x - a) < gap + g and abs(y - b) < gap + g and math.hypot(x - a, y - b) < gap + g for a, b, g in done): return False
        c = r.choice(P[kind]).copy(); link(c); c.name = f'green.{len(O):04d}'; at(c, (x, y, (z(x, y) if h is None else h) - .005), (0, 0, r.uniform(0, TAU)), s * r.uniform(.88, 1.14)); done.append((x, y, gap)); O.append(c); return True
    clear = lambda x, y, k, m: all(math.hypot(x - a, y - b) > c * k + m for a, b, c in lm) and all(math.hypot(x - a, y - b) > c * .72 + m * .6 for a, b, c in put)
    # streets
    cand = []
    for Q, w in ROADS:
        pts, N = ribbon(Q); acc = 0
        for i in range(1, len(pts)):
            acc += math.dist(pts[i], pts[i - 1])
            if acc > .36: acc = 0; cand += [(pts[i][0] + N[i][0] * s * (w + .15), pts[i][1] + N[i][1] * s * (w + .15)) for s in (-1, 1)]
    d, b, rd, tr, pv = test(cand)
    for i, (x, y) in enumerate(cand):
        if d[i] > .5 and b[i] > .3 and rd[i] > .10 and tr[i] > .62 and clear(x, y, .82, .10): add('raintree', x, y, .40, .15)
    # forest, parks, everywhere green that is still empty
    cand = [(r.uniform(-12, 12.4), r.uniform(-5.2, 6.8)) for _ in range(15000)]; d, b, rd, tr, pv = test(cand)
    for i, (x, y) in enumerate(cand):
        if d[i] < .62 or b[i] < .32 or rd[i] < .20 or tr[i] < .62: continue
        wood = max(math.exp(-(((x + 3.4) / 3.4) ** 2 + ((y - 5.5) / 1.1) ** 2) * 1.2), math.exp(-(((x + 9.4) / 1.9) ** 2 + ((y - 1.8) / 2.6) ** 2)), math.exp(-(((x - 8.4) / 1.8) ** 2 + ((y - 5.2) / .7) ** 2)), .22 if pv[i] < .4 else .05)
        if r.random() > wood + .06 or not clear(x, y, .88, .16): continue
        k = r.random(); kind, s, g = ('raintree', .52, .20) if k < .66 else ('royalpalm', .46, .13) if k < .76 else ('fanpalm', .55, .13) if k < .86 else ('shrub', .60, .08) if k < .94 else ('travellers', .50, .15); add(kind, x, y, s, g)
    # beaches
    cand = [(r.uniform(-13, 13), r.uniform(-8, 7.2)) for _ in range(16000)]; d, b, rd, tr, pv = test(cand)
    for i, (x, y) in enumerate(cand):
        if .20 < d[i] < .56 and b[i] > .4 and tr[i] > .60 and clear(x, y, .9, .1) and r.random() < .55: add('coconut', x, y, .50, .17, L.GROUND * min(1, (d[i] / .42)) ** .8)
    # flowers along the ring of tiles
    T = L.spline(L.TRACK, 10); n = len(T); cand = []
    for i in range(0, n, 3): a, c = T[i - 1], T[(i + 1) % n]; q = math.dist(a, c); nx, ny = (c[1] - a[1]) / q, -(c[0] - a[0]) / q; cand += [(T[i][0] + nx * s * .56, T[i][1] + ny * s * .56) for s in (-1, 1)]
    d, b, rd, tr, pv = test(cand)
    for i, (x, y) in enumerate(cand):
        if d[i] > .45 and b[i] > .22 and rd[i] > .12 and clear(x, y, .75, .0) and r.random() < .62: add(r.choice(['bougainvillea', 'bougainvillea', 'shrub', 'grass']), x, y, .52, .07)
    O = make_room([(o, .16) for o in O], .88); print('greens', len(O), flush=True); return O
def build(): terraces(); O, put = places(); return roads() + O + greens(put)
