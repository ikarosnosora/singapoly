"""Two personal pieces. Both face -Y. Call pose() without disturbing placement on the board.

From the blender directory:
    ./go models/pieces.py             # library and review angles

Notes from photographs of the real shoe:
* Left last. The big toe is on the pale medial side. Citron wraps much farther back on the lateral side.
* A dark hairline climbs through the arch, then separates two distinct shelves at the projecting heel.
* Round, turned-up yellow toe above an ivory lip. A narrow waist and pinched peach heel counter.
* Tangerine eyelet fans, five crossings, a paper-thin tongue, warm white cord, open padded collar.
* The orange clip and black timing pod belong on the left shoe only. Plain tapered slashes, no lettering.
Notes from photographs of the real bag:
* Full denim sack with a pinched mouth and oblique folds starting at the lower corners.
* Oversize flap folds over the ears. Two low scallops and a raised centre with a small leather tab.
* Narrow saddle-coloured binding, cream topstitch and a continuous loop handle that spreads into two stays.
* Two flat folding brass clasps with clipped leather tongues below. No front patch pockets.
* Russet woven shoulder straps, rectangular adjusters, stitched leather ends and brass swivel hooks.
"""
import math
from math import sin, cos, pi, exp, sqrt
from functools import lru_cache

import bpy
from mathutils import Vector as V, Matrix
import kit as K

TAU = 2*pi
DEG = pi/180
ZERO = (0., 0., 0.)
PLINTH = .052
PITCH = 21.5*DEG


def seq(n):
    return [i/n for i in range(n+1)]


def clamp(t):
    return max(0., min(1., t))


def ease(a, b, x):
    t = clamp((x-a)/(b-a))
    return t*t*(3-2*t)


def signed(x, p):
    return math.copysign(abs(x)**p, x)


def blend(a, b, t):
    return a+(b-a)*t


def bell(x, width):
    return exp(-(x/width)**2)


def spline(rows):
    """Interpolating Hermite spline with a separate knot spacing in each interval."""
    xs, *channels = zip(*rows)
    slopes = []
    for y in channels:
        d = [(b-a)/(t-s) for a,b,s,t in zip(y,y[1:],xs,xs[1:])]
        slopes.append([d[0]] + [2*a*b/(a+b) if a*b > 0 else 0 for a,b in zip(d,d[1:])] + [d[-1]])

    @lru_cache(maxsize=4096)
    def at(x):
        i = 0
        while i < len(xs)-2 and x > xs[i+1]:
            i += 1
        h = xs[i+1]-xs[i]
        t = clamp((x-xs[i])/h)
        return tuple(blend(y[i], y[i+1], t*t*(3-2*t)) +
                     h*t*(1-t)*((1-t)*m[i]-t*m[i+1]) for y,m in zip(channels, slopes))
    return at


def path(points, div=6):
    """Catmull-Rom, through the knots (also used for swept leather ribbons)."""
    pts = [V(p) for p in points]
    pts = [2*pts[0]-pts[1]] + pts + [2*pts[-1]-pts[-2]]
    out = []
    for a,b,c,d in zip(pts,pts[1:],pts[2:],pts[3:]):
        for j in range(div):
            t = j/div
            out.append(b.lerp(c, t*t*(3-2*t)) + .5*t*(1-t)*((1-t)*(c-a)-t*(d-b)))
    return out + [pts[-2]]


def part(o, parent, pivot=ZERO, role=None):
    o.parent = parent
    if pivot != ZERO:
        o.data.transform(Matrix.Translation(-V(pivot)))
        o.location = ZERO if parent.get('piece_part') == 'flap' else pivot
    if role:
        o['piece_part'] = role
    return o


def node(name, parent=None, loc=ZERO):
    o = K.group([], name, loc)
    o.parent = parent
    o.empty_display_size = .035
    return o


def cloth(m,kind):
    """Repeating yarn height and dye. Pack both maps in the library, no external texture paths."""
    import numpy as np
    tree = m.node_tree
    if tree.nodes.get('Weft'):
        return m
    n,l = tree.nodes,tree.links
    size = 768
    y,x = np.mgrid[:size,:size]/size
    rng = np.random.default_rng(78)

    def fleck(count):
        a = rng.normal(size=(count,count))
        ix = np.arange(size)*count/size
        i = ix.astype(int)
        r = ix-i
        a = a[:,i]*(1-r)+a[:,(i+1)%count]*r
        return a[i]*(1-r[:,None])+a[(i+1)%count]*r[:,None]

    slub = fleck(24)*.35+fleck(64)*.22+fleck(192)*.17
    grain = fleck(384)*.068
    x += slub*.0014
    y += slub*.0007
    def wave(t):
        return np.cos(TAU*t)
    if kind == 'denim':
        twill = wave(66*x-44*y+.048*slub)
        warp = wave(x*132)
        fill = wave(y*132)
        height = .50+.19*twill+.12*warp+.058*fill+grain
        wash = .368+.194*twill+.082*warp+.086*fill+slub*.197+fleck(6)*.029+grain*1.39
        tint = '#C1DAE7'
        repeat,gain,depth = 3.8,.38,.00165
    elif kind == 'air':
        eye = np.clip((wave(30*x+15*y)+wave(30*x-15*y))*.5,0,1)**1.8
        filament = wave(120*x+.23*wave(30*y))
        height = .62-.49*eye+.115*filament+.08*wave(150*y)+grain
        wash = .059+.73*eye-.07*filament+slub*.04
        tint = '#4A3926'
        repeat,gain,depth = 2.75,.68,.0017
    else:
        height = .55+.27*wave(y*100)+.09*wave(x*140)+grain
        wash = .33+.16*wave(y*100)+.094*wave(x*140)+slub*.051
        tint = '#582A20'
        repeat,gain,depth = 4,.45,.0013
    name = 'Piece • '+kind
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name,width=size,height=size,alpha=False)
        img.colorspace_settings.name = 'Non-Color'
        field = np.stack([wash,height,height,np.ones_like(wash)],axis=2)
        img.pixels.foreach_set(np.clip(field,0,1).astype('f').ravel())
        img.pack()
    uv = n.new('ShaderNodeUVMap')
    scale = n.new('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    scale.inputs['Scale'].default_value = repeat
    l.new(uv.outputs[0],scale.inputs[0])
    tile = n.new('ShaderNodeTexImage')
    tile.name = 'Weft'
    tile.image = img
    l.new(scale.outputs[0],tile.inputs[0])
    split = n.new('ShaderNodeSeparateColor')
    l.new(tile.outputs[0],split.inputs[0])
    strength = n.new('ShaderNodeMath')
    strength.operation = 'MULTIPLY'
    strength.inputs[1].default_value = gain
    l.new(split.outputs[0],strength.inputs[0])
    mix = n.new('ShaderNodeMixRGB')
    l.new(strength.outputs[0],mix.inputs[0])
    mix.inputs[2].default_value = K.rgba(tint)
    bs = n.get('Principled BSDF').inputs
    basecol = bs['Base Color']
    l.new(basecol.links[0].from_socket,mix.inputs[1])
    l.new(mix.outputs[0],basecol)
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .38
    bump.inputs['Distance'].default_value = depth
    l.new(split.outputs[1],bump.inputs['Height'])
    l.new(bump.outputs[0],bs['Normal'])
    if kind == 'air':
        alpha = n.new('ShaderNodeMath')
        alpha.operation = 'MULTIPLY_ADD'
        l.new(split.outputs[0],alpha.inputs[0])
        alpha.inputs[1].default_value = -.31
        alpha.inputs[2].default_value = 1
        l.new(alpha.outputs[0],bs['Alpha'])
    return m


def measure(o,rows,wrap):
    """Arc length in both directions on the middle grain lines, in board units."""
    from itertools import accumulate
    def distance(pts):
        return list(accumulate(((V(q)-V(p)).length for p,q in zip(pts,pts[1:])),initial=0))
    row = rows[len(rows)//2]
    u = distance(row+[row[0]] if wrap else row)
    v = distance([r[len(row)//2] for r in rows])
    uv = o.data.uv_layers.active.data
    for d in uv:
        a,b = d.uv
        d.uv = (u[round(a*(len(u)-1))],v[round(b*(len(v)-1))])


def grid(name, rows, material, wrap=False, caps=False, solid=0):
    o = K.loft(rows, material, closed=wrap, caps=caps, name=name, sm=72, uv=True)
    if material.node_tree.nodes.get('Weft'):
        measure(o,rows,wrap)
    if solid:
        mod = o.modifiers.new('Double cloth', 'SOLIDIFY')
        mod.thickness = solid
        mod.offset = 0
        K.rounded(o, solid*.43, 3, 36)
    return o


def welt(name, line, r, m, loop=False, n=12):
    pts = list(map(V,line))
    rows = []
    up = None
    for i,p in enumerate(pts):
        a = pts[(i-1)%len(pts)] if loop or i else p
        b = pts[(i+1)%len(pts)] if loop or i<len(pts)-1 else p
        t = (b-a).normalized()
        if up is None:
            up = t.orthogonal()
        side = t.cross(up).normalized()
        up = side.cross(t)
        rows.append([p + r*(side*cos(j*TAU/n)+up*sin(j*TAU/n)) for j in range(n)])
    if loop:
        rows.append(rows[0])
    return grid(name,rows,m,True,not loop)


def ribbon(name, line, width, thick, m, side=(1,0,0)):
    rows = []
    for i,p in enumerate(line):
        p = V(p)
        t = (V(line[min(i+1,len(line)-1)])-V(line[max(i-1,0)])).normalized()
        w = V(side(i/(len(line)-1)) if callable(side) else side)
        u = (w-t*w.dot(t)).normalized()
        v = t.cross(u)
        hw = .5*(width(i/(len(line)-1)) if callable(width) else width)
        r = thick*.5
        rows.append([p + u*(s*(hw-r)+s*r*cos(a))+v*r*sin(a)
                     for s in (1,-1) for a in [s*pi*(j/6-.5) for j in range(7)]])
    return grid(name, rows, m, True, True)


def base():
    """One hideable mesh, common to all three tokens. The top surface is z = .052."""
    if K.FINE:
        import turning
        o = K.link(bpy.data.objects.new('Base • brass and ivory', turning.foot()))
        o['piece_part'] = 'base'
        return o
    brass = K.metal('#CD9853', rough=.295, bump=.026, bump_scale=410)
    tree = brass.node_tree
    if not tree.nodes.get('Turning'):
        grain = tree.nodes.new('ShaderNodeVectorMath')
        grain.name = 'Turning'
        grain.operation = 'MULTIPLY'
        grain.inputs[1].default_value = (.012,.012,1.8)
        tex = next(n for n in tree.nodes if n.type == 'TEX_NOISE')
        tree.links.new(tex.inputs[0].links[0].from_socket,grain.inputs[0])
        tree.links.new(grain.outputs[0],tex.inputs[0])
        for socket in tree.nodes.get('Principled BSDF').inputs:
            if socket.name in ('Anisotropic','Anisotropic IOR Level'):
                socket.default_value = .30
    cream = K.mat('Piece | porcelain enamel', '#FFF4D9', rough=.24, coat=.52, coat_rough=.13)
    edge = K.lathe([(0,0),(.289,0),(.297,.001),(.305,.005),(.309,.010),(.31,.015),
                    (.31,.035),(.309,.040),(.306,.044),(.30,.047),(.289,.047),(.286,.043),
                    (.283,.032),(0,.032)], brass, 160, name='Base • spun rim')
    top = K.lathe([(0,.030),(.29,.03),(.29,.042),(.289,.046),(.286,.050),
                   (.281,.052),(0,.052)], cream, 160, name='Base • enamel')
    o = K.bake([edge,top], 'Base • brass and ivory')
    o['piece_part'] = 'base'
    return o


def token(kind):
    root = node('Piece • '+kind)
    root['piece'] = kind
    o = base()
    o.parent = root
    lift = node('Action • '+kind, root, (0,0,PLINTH))
    lift['piece_part'] = 'action'
    return root,lift


# The same stations drive the lasted upper, both foam layers and the outsole.
# y, half width before rounding the ends, centre, ground, split, feather line, crown
station = spline([
    (-.60,.209,-.046,.141,.166,.213,.222),
    (-.54,.215,-.038,.087,.112,.184,.273),
    (-.44,.232,-.022,.027,.056,.157,.284),
    (-.30,.249,-.004,.000,.038,.148,.299),
    (-.21,.247,.009,.000,.041,.153,.318),
    (-.10,.223,.023,.012,.064,.176,.374),
    ( .04,.186,.034,.034,.120,.202,.454),
    ( .16,.175,.022,.023,.156,.211,.501),
    ( .28,.186,.005,.008,.168,.220,.467),
    ( .39,.191,.000,.007,.176,.230,.485),
    ( .50,.183,.000,.044,.188,.238,.501),
    ( .59,.166,.000,.131,.210,.245,.518)])


def span(y, front, rear):
    return sqrt(max(0,1-clamp((-.354-y)/(-.354-front))**2.18 -
                    clamp((y-.332)/(rear-.332))**2.25))


def foot(y, s, front=-.60, rear=.59):
    w,c,*_ = station(y)
    if s < 0:
        w -= .026*bell(y-.065,.126)
    return c+s*w*span(y,front,rear)


def dyed(m):
    tree = m.node_tree
    if not tree.nodes.get('Dye'):
        ink = tree.nodes.new('ShaderNodeVertexColor')
        ink.name = 'Dye'
        ink.layer_name = 'Dye'
        rgb = next(a for a in tree.nodes if a.type == 'RGB')
        for wire in list(rgb.outputs[0].links):
            tree.links.new(ink.outputs[0],wire.to_socket)
    return m


def dye(o,fn):
    attr = o.data.color_attributes.new(name='Dye',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',[c for p in o.data.vertices for c in (*fn(*p.co),1)])
    return o


def foam(parent):
    bottom = K.mat('Sole | cold foam', '#FFF9ED', rough=.62,bump=.063,bump_scale=254)
    citron = dyed(K.mat('Sole | saffron', '#FFCA0C', rough=.54,bump=.059,bump_scale=254))
    slit = K.mat('Sole | plate edge', '#312D39', rough=.42)
    tread = K.mat('Sole | road rubber', '#44343A', rough=.66)
    # z segment, height in segment, width scale, toe inset, heel inset
    def ring(seg,k,scale,tip,tail):
        row = []
        for i in range(192):
            a = i*TAU/192
            front,rear = -.60+tip,.59-tail
            y = blend(front,rear,.5-.5*cos(a))
            _,c,g,d,h,_ = station(y)
            x = blend(c,foot(y,1 if sin(a)>0 else -1,front,rear),scale)
            z = blend([g,d][seg],[d,h][seg],k)
            # The medial arch exposes a short wedge of the dark plate.
            if seg==0 and k>1:
                z = min(z,d+.008)
            if seg == 0 and k>.53:
                z -= (.011*bell(y-.075,.094)+.006*bell(y-.135,.053))*ease(.005,-.082,x)*(k-.53)*2.5
            row.append((x,y,z))
        return row
    def layer(name,m,seg,r):
        rows = [ring(seg,*p) for p in r]
        # Fans across a non-planar rocker would create spurious planes through the toe.
        # Join equal-y stations across each face so the actual underside rolls continuously.
        count = len(rows[0])
        faces = []
        for i in range(len(rows)-1):
            for j in range(count):
                a,b = i*count+j,i*count+(j+1)%count
                faces.append((a,b,b+count,a+count))
        for r0 in (0,(len(rows)-1)*count):
            for j in range(count//2):
                ids = (j,j+1,(-j-1)%count,(-j)%count)
                faces.append(tuple(dict.fromkeys(r0+k for k in ids)))
        o = K.mesh(name,[p for row in rows for p in row],faces,m,sm=56)
        part(o,parent)
        return o
    layer('Road • outsole',tread,0,[(0,.905,.018,.096),(.023,.944,.015,.091),
          (.078,.953,.012,.087),(.125,.951,.011,.084)])
    layer('Rocker • lower foam',bottom,0,[(.064,.94,.014,.091),(.097,.975,.008,.086),
          (.17,.992,.005,.078),(.27,1,.003,.070),(.52,1.005,.002,.052),
          (.83,1,.002,.026),(.93,.994,.004,.020),(.967,.976,.007,.019)])
    layer('Waist • recessed plate',slit,0,[(.88,.965,.009,.028),(1.0,.987,.006,.019),
          (1.115,.957,.011,.023)])
    o = layer('Spring • upper foam',citron,1,[(.029,.963,.007,.019),(.064,.99,.003,.010),
          (.15,1.,.001,.003),(.32,1.,0,0),(.56,.992,.001,.010),
          (.78,.973,.004,.015),(.94,.951,.008,.029),(1,.919,.012,.047)])
    white, yellow = V(K.lin('#FFF8E4')), V(K.lin('#FFCA00'))
    dye(o,lambda x,y,z:white.lerp(yellow,ease(.13,-.062,y+.375-.595*ease(-.085,.178,x))))

def ground_pads(body):
    gum = K.mat('Sole | amber rubber','#D9941E',rough=.61,bump=.046,bump_scale=218)
    merlot = K.mat('Sole | toe insert','#383847',rough=.53,bump=.06,bump_scale=277)
    heel = K.mat('Sole | heel rubber','#383847',rough=.66,bump=.057,bump_scale=310)
    def pad(t0,t1,side,x0,x1,m):
        rows = []
        for t in seq(16):
            row = []
            for u in seq(15):
                y = blend(t0,t1,t)+.038*u*(1-ease(-.51,-.58,t0))
                c = station(y)[1]
                w = foot(y,side,-.58,.485)-c
                q = blend(x0,x1,u)
                r = ease(0,.10,u)*ease(1,.90,u)*ease(0,.16,t)*ease(1,.84,t)
                row.append((c+w*q,y,station(y)[2]-.0024-.002*r))
            rows.append(row)
        part(grid('Road • grip',rows,m,solid=.003),body)
    for s in (-1,1):
        for a,b in ((-.573,-.449),(-.441,-.363),(-.355,-.273),(-.265,-.183),(-.175,-.096)):
            pad(a,b,s,.045,.84,gum if s==1 or a>-.35 else merlot)
        pad(.158,.43,s,.49,.817,heel)


def last(y,s,t):
    """t is the fractional arc from the lasting margin to the centre of the vamp."""
    w,c,g,d,h,top = station(y)
    r = foot(y,s,-.58,.511)-c
    a = t*pi*.5
    heel = ease(.12,.40,y)
    x = c+r*(.916-.062*heel*sin(a)**3+.024*sin(3*a))*max(0,cos(a))**.74
    z = blend(h-.009,top,max(0,sin(a))**.91)
    return V((x,y,z))


def rim_t(y,s):
    # U opening for the tongue, widening into the ankle.
    w,c,*_ = station(y)
    hole = (.085+.031*ease(.025,.20,y)+.006*bell(y-.28,.09))
    hole *= sqrt(ease(-.348,-.277,y)*max(0,1-clamp((y-.32)/.148)**2))
    r = abs(foot(y,s,-.58,.511)-c)
    return 2/pi*math.acos(clamp(hole/max(.001,r*.877))**(1/.74))


def upper(parent):
    sail = dyed(K.mat('Vamp | sail', '#F8EFDD', rough=.66, sheen=.16))
    cloth(sail,'air')
    cream,gold,blush = [V(K.lin(c)) for c in ('#F6EBD1','#FFCF00','#F7B689')]

    def colour(x,y,z):
        fade = ease(.066,-.131,y+.356-.59*ease(.022,.212,x)+.21*(z-.26))
        return cream.lerp(gold,fade).lerp(blush,ease(.09,.26,y)*ease(.31,.465,z))

    bone = K.mat('Lining | sock', '#FFF6E4', rough=.7)
    inside = K.mat('Inside | footbed', '#9E7260', rough=.78)


    for s in (-1,1):
        ys = [blend(-.58,.511,.5-.5*cos(pi*t)) for t in seq(136)]
        rows = [[last(y,s,k*rim_t(y,s)) for k in seq(28)] for y in ys]
        o = grid('Vamp • knit',rows,sail)
        dye(o,colour)

        part(o,parent)
        collar = [last(y,s,rim_t(y,s)) for y in ys if -.335<y<.479]
        part(welt('Sock • roll',collar,.010,bone),parent)
        lining = [[p+V((-s*.009,0,-.005)),p+V((-s*.014,.002,-.038)),
                   V((p.x*.90,p.y*.94,.218))] for p in collar]
        part(grid('Sock • inside',lining,bone),parent)
    part(K.blob(.15,inside,rough=0,sub=4,squash=(.92,1.64,.20),loc=(.01,.233,.217)),parent)
    # Folded heel seam and a short reflective welt, following the counter.
    for s in (-1,1):
        lines = []
        for q in (.228,.276):
            curve = []
            for t in seq(38):
                y = .511-.179*(q*.16+.43*t)**2
                a = .046+.68*t
                curve.append(last(y,s,a)+V((s*.0013,.0024,.001)))
            lines.append(curve)
        part(welt('Counter • folded seam',lines[0],.0037,bone),parent)
        stitches(parent,[lines[1]],step=.008,r=.0009,colour='#FFDAA0')
    heel = K.mat('Counter | piping','#FED499',rough=.43,coat=.18)
    line = [last(.511-.045*q*q,1 if q>0 else -1,.054+.031*(1-abs(q)))+V((0,.002,0))
            for q in [2*k-1 for k in seq(48)]]
    part(welt('Counter • reflective welt',line,.0046,heel),parent)
    tongue = []
    for t in seq(44):
        row = []
        for u in seq(20):
            q = 2*u-1
            y = blend(-.355,.142,t)-.016*q**6*t
            w,c,g,d,h,z = station(y)
            row.append((c+q*(.098+.020*t),y,z+.008-.053*q*q+.017*t**8))
        tongue.append(row)
    part(grid('Tongue • folded edge',tongue,bone,solid=.012),parent,(0,-.33,.294),'tongue')


def lacing(body):
    cord = K.mat('Lace | cotton', '#FFFCF2',bump=.068,bump_scale=610,rough=.75,sheen=.19,ao=.5,ao_dist=.022)
    stay = K.mat('Lace | tape','#FFEDD3',rough=.56)
    amber = K.mat('Lace | calendula','#FFA014',rough=.49,coat=.15)
    seal = K.mat('Lace | heat seal','#ECD3AB',rough=.3,coat=.45)
    shoe_y = [-.314,-.227,-.137,-.052,.034,.115]
    def eye(y,s):
        return last(y,s,rim_t(y,s)-.033)+V((.004*s,0,.008))
    laces = node('Laces • threaded',body)
    for s in (-1,1):
        edge = []
        for t in seq(65):
            y = blend(-.337,.154,t)
            v = rim_t(y,s)
            edge.append([last(y,s,v-u*.168)+V((s*.002,0,.003)) for u in seq(8)])
        part(grid('Eyestay • bonded tape',edge,stay,solid=.004),body)
        for i,y in enumerate(shoe_y):
            pts = []
            for a in [TAU*t for t in seq(38)]:
                yp = y + (.019 if i<5 else .025)*cos(a)
                angle = rim_t(yp,s)-.045-.055*sin(a)
                pts.append(last(yp,s,angle)+V((s*.006,0,.008)))
            part(welt('Eyelet • orange',pts,.007,amber),body)
    def cross(y0,y1,s,z):
        a,b = eye(y0,s),eye(y1,-s)
        mid = (a+b)/2
        h = station(mid.y)[-1]+z
        return path([a-V((0,0,.013)),a+V((-s*.007,-.005,.009)),
                     a.lerp(mid,.48)+V((0,-.005,(h-a.z)*.75)),
                     (mid.x,mid.y-.006,h),
                     b.lerp(mid,.48)+V((0,-.005,(h-b.z)*.75)),
                     b+V((s*.007,-.004,.009)),b-V((0,0,.013))])
    part(welt('Lace • bottom bar',cross(shoe_y[0],shoe_y[0],1,.018),.009,cord),laces)
    for i,(a,b) in enumerate(zip(shoe_y,shoe_y[1:])):
        for s in (-1,1):
            part(welt('Lace • cross',cross(a,b,s,.020 if s==1 else .041),.0095,cord),laces)
    centre = V((.028,.072,.527))
    bow = node('Bow • knot',laces,centre)
    bow['piece_part'] = 'bow'
    for s in (-1,1):
        a=eye(shoe_y[-1],s)
        bridge = path([a,a+V((-s*.009,-.01,.014)),centre+V((s*.046,.005,-.005)),centre])
        part(welt('Lace • tie',bridge,.010,cord),laces)
        loop = path([(0,0,0),(.06*s,-.009,.03),(.138*s,-.003,.043),(.193*s,.018,.028),
                     (.205*s,.039,.01),(.179*s,.054,.000),(.116*s,.048,.004),
                     (.058*s,.028,.004),(.0,.002,.007)])
        part(welt('Bow • loop',loop,.0098,cord),bow)
        tip = path([(0,0,.008),(.059*s,-.037,.008),(.132*s,-.072,-.024),
                    (.177*s,-.088,-.072),(.196*s,-.113+s*.026,-.136),
                    (.204*s,-.143+s*.028,-.159)])
        part(welt('Bow • ends',tip,.0091,cord),bow)
        part(welt('Bow • aglet',tip[-7:],.0098,seal),bow)
    part(K.blob(.023,cord,rough=0,sub=4,squash=(1.12,.82,1),loc=(0,.004,.011),name='Bow • cinch'),bow)
    coral = K.paint('#FE5824',coat=.21)
    black = K.mat('Timer | rubber','#2F2B31',rough=.58)
    tag = node('Timing chip • removable',laces,(-.015,-.357,.316))
    tag.rotation_euler.x = .16
    tag['piece_part'] = 'timer'
    part(K.box((.069,.112,.019),(0,0,-.012),black,r=.008,seg=5,name='Timer • clip'),tag)
    part(K.cyl(.047,.022,(0,0,.006),black,r=.009,name='Timer • disc'),tag)
    part(K.cyl(.033,.005,(0,0,.026),black,r=.002,name='Timer • cover'),tag)


def shoe():
    root,lift = token('shoe')
    body = node('Shoe • left last',lift)
    body['piece_part'] = 'shoe'
    foam(body)
    ground_pads(body)
    upper(body)
    lacing(body)
    for s in (-1,1):
        slash = K.mat('Vamp | graphite','#51525C',rough=.42,metal=.25) if s>0 else K.mat('Vamp | fused shell','#FFFCF0',rough=.51)
        for i in range(3):
            start = [-.415,-.283,-.148][i]
            end = [-.212,-.009,.231][i]
            rows = []
            for t in seq(36):
                row = []
                for u in seq(10):
                    q = 2*u-1
                    a = blend(.726-.018*i,.024,t)+.01*q
                    y = blend(start,end,t)+q*(.032+.019*sin(pi*t))*(1-.074*i)
                    p = last(y,s,a)+V((s*.0035,0,.002))
                    row.append(p)
                rows.append(row)
            part(grid('Vamp • diagonal',rows,slash,solid=.002),body)
    body.rotation_euler.x = PITCH
    contact = min((body.rotation_euler.to_matrix() @ p.co).z for p in
                  next(o for o in body.children if o.name.startswith('Road')).data.vertices)
    body.location = (0,.254,-contact+.004)
    return root


# Canvas sack. Cross-sections pinch at the mouth. The flap is cut wider than the mouth.
sack = spline([
    (.000,.225,.102,-.006),(.016,.286,.148,-.005),(.067,.326,.181,-.008),
    (.145,.351,.195,-.007),(.270,.331,.197,-.004),(.430,.308,.180,.003),
    (.530,.292,.138,.015),(.597,.263,.093,.024),(.636,.223,.052,.031),
    (.65,.162,.021,.032)])


def bag_point(a,z):
    w,d,c = sack(z)
    u,b = signed(sin(a),.535),signed(cos(a),.57)
    # Diagonal tension creases across the front. Looser, squeezed gussets at the sides.
    e = sin(pi*clamp(z/.65))**.45
    folds = (.012*sin(11*u+7*z)+.006*sin(9*u+37*z)*bell(z-.19,.23)+.0035*sin(30*u-21*z)+.008*sin(26*u+19*z)*bell(z-.09,.10) + .007*sin(18*u-11*z+.6)
             - .024*bell(u+.76-.42*z,.086)*bell(z-.15,.15)
             - .022*bell(u-.81+.28*z,.065)*bell(z-.23,.21)
             - .017*bell(z-.047-(.88+u)*.4,.034)*bell(u+.73,.24))
    pinch = .048*bell(z-.44+.106*b,.088)+.028*bell(z-.20-.12*b,.059)
    return V((u*w-u*pinch*e*abs(u)**5+.009*sin(z*10),
              c-b*(d+e*folds)+.03*b*abs(u)**3*bell(z-.46,.092),
              z+e*.013*sin(5*u+z*14)*bell(z-.08,.11)))


fold = spline([(0,.096,.564, .247),(.1,.071,.637,.270),(.22,.003,.667,.275),
               (.39,-.092,.637,.298),(.64,-.181,.549,.352),(.87,-.216,.433,.375),
               (1,-.221,.356,.343)])


def bib(q,t):
    """Pattern coordinates across the spread flap and from its hinge to its bound edge."""
    y,z,w = fold(t)
    x = q*w+.008*sin(t*7)*abs(q)
    f = .019*sin(8*q+.52+2*t)+.009*sin(15*q+1.7*t)+.004*sin(23*q+2*t)
    y += (.097*q**4+.034*q**8)*ease(.11,.77,t)+f*ease(.11,.70,t)
    z += (.054*bell(q,.205)+.068*q**6-.027*bell(abs(q)-.68,.18))*t**3
    z -= .069*q**4*bell(t-.24,.3)+f*.56
    return V((x,y,z))


def fold_normal(q,t):
    return ((bib(q+.001,t)-bib(q-.001,t)).cross(bib(q,t+.001)-bib(q,t-.001))).normalized()*-1


def stay(s,t):
    q = s*(.258+.19*t)
    return bib(q,t)+fold_normal(q,t)*.012


def stitches(parent,lines,loc=ZERO,step=.009,r=.00104,colour='#FFE2B8'):
    """Individual lenticular saddle stitches batched into one mesh per moving part."""
    from bisect import bisect_right
    from itertools import accumulate
    verts,faces = [],[]
    for line in lines:
        pp = list(map(V,line))
        dist = list(accumulate(((a-b).length for a,b in zip(pp,pp[1:])),initial=0))
        count = max(1,round(dist[-1]/step))
        step0 = dist[-1]/count
        for i in range(count):
            at = step0*(i+.5)
            j = bisect_right(dist,at)
            p0,p1 = pp[j-1:j+1]
            axis = (p1-p0).normalized()
            u = axis.orthogonal().normalized()
            v = axis.cross(u)
            c = p0+axis*(at-dist[j-1])
            start = len(verts)
            for h,g in [(-.39,.43),(-.29,1),(.29,1),(.39,.43)]:
                verts.extend([c+axis*(h*step0)+r*g*(u*cos(k*TAU/6)+v*sin(k*TAU/6)) for k in range(6)])
            for j in range(3):
                a = start+j*6
                faces.extend([(a+k,a+(k+1)%6,a+(k+1)%6+6,a+k+6) for k in range(6)])
            faces.extend([tuple(range(start+5,start-1,-1)),tuple(range(start+18,start+24))])
    m = K.mat('Thread | '+colour,colour,rough=.68,sheen=.19,ao=.18)
    me = bpy.data.meshes.new('Hand stitching')
    me.from_pydata(verts,[],faces)
    me.materials.append(m)
    me.polygons.foreach_set('use_smooth',[True]*len(faces))
    o = K.link(bpy.data.objects.new('Thread • lockstitch',me))
    return part(o,parent,loc)


def edge_lines(o,top=True):
    points = o.data.vertices
    a,b = (6,7) if top else (0,13)
    return [[points[i+k].co.lerp(points[i+j].co,.095) for i in range(0,len(points),14)]
            for k,j in ((a,b),(b,a))]


def shoulder(body,s,hide):
    """The padded anchors stay fixed. Only the free loop and adjuster follow through."""
    web = cloth(K.mat('Bag | russet webbing','#9A4D2C',rough=.71,sheen=.14),'web')
    metal = K.metal('#EAC17D',rough=.21,bump=.012,bump_scale=421)
    anchor = V((s*.125,.112,.603))
    lower = V((s*.257,.158,.101))
    arm = path([anchor,(s*.138,.157,.633),(s*.19,.237,.590),(s*.247,.288,.429),
                (s*.306,.308,.212),(s*.340,.262,.082),(s*.324,.197,.054),lower],10)
    # Use a smooth twist to carry the strap out to the side.
    def side(t):
        return (1,-s*.34*sin(t*pi),-.55*s*ease(.74,1,t))
    strap = ribbon('Strap • shoulder',arm,.079,.010,web,side)
    pieces = [strap]
    def link(x,y,z,rx,rz,r=.004):
        return welt('Hardware • loop',[(x+rx*signed(cos(a),.38),y,z+rz*signed(sin(a),.38))
                                       for a in [TAU*i/64 for i in range(64)]],r,metal,True)
    for h,p in ((1,anchor),(-1,lower)):
        part(link(*p,.022,.022,.004),body)
        tab = path([p+V((0,-.052,-.063*h)),p+V((0,-.009,-.035*h)),p+V((0,0,-.014*h))])
        tie = ribbon('Anchor • reinforcement',tab,.054,.012,hide)
        part(tie,body)
        stitches(body,edge_lines(tie),step=.008)
        part(welt('Hardware • swivel',[p+V((.012*s+.01*cos(a),.016+.021*sin(a),.024*h*sin(a)))
                                      for a in [TAU*i/64 for i in range(64)]],.0046,metal,True),body)
    for i in (1,58):
        line = arm[i:i+12]
        tab = ribbon('Strap • leather ends',line,.082,.015,hide,lambda q:side((i+q*11)/70))
        pieces.append(tab)
        pieces.append(stitches(None,edge_lines(tab)+edge_lines(tab,False),step=.0076))
    # Brass ladder lock straddling the webbing.
    c = arm[38]
    tangent = (arm[39]-arm[37]).normalized()
    u = V(side(38/70))
    u = (u-tangent*u.dot(tangent)).normalized()
    v = tangent.cross(u)
    loop = [c+u*(.046*signed(cos(a),.28))+tangent*(.026*signed(sin(a),.31))+v*.008
            for a in [TAU*i/80 for i in range(80)]]
    pieces.append(welt('Slider • frame',loop,.004,metal,True))
    pieces.append(welt('Slider • spindle',[c+u*t+v*.009 for t in (-.045,.045)],.0048,metal))
    pieces.append(ribbon('Slider • keeper',arm[28:30],.083,.018,hide,side(.405)))
    # Geometry is built in model coordinates before the root is placed.
    mesh = K.bake(pieces,'Strap • left' if s<0 else 'Strap • right')
    part(mesh,body,tuple(anchor),'strap'+str(s))
    mesh.shape_key_add(name='Rest')
    swing = mesh.shape_key_add(name='Swing')
    swing.slider_min = -1
    for point in swing.data:
        x,y,z = point.co+anchor
        f = ease(.164,.272,y)
        point.co += V((s*.033*f,.067*f,.052*f*(.62-z)))


def bag_trim(body,hide):
    # Top yoke spreads the load across both brass mounts.
    line = [bag_point(pi+.67*(2*k-1),.54-.014*sin(pi*k))+V((0,.004,0)) for k in seq(48)]
    patch = ribbon('Yoke • saddle',line,.046,.008,hide,(0,0,1))
    stitches(body,edge_lines(patch)+edge_lines(patch,False),step=.0075)
    part(patch,body)
    for s in (-1,1):
        line = path([bag_point(s*2.47,.609),bag_point(s*2.52,.612),
                     bag_point(s*2.65,.586),bag_point(s*2.75,.541)])
        part(welt('Yoke • return',line,.0078,hide),body)

    for s in (-1,1):
        edge = [bag_point(s*2.47,.609-.567*t) for t in seq(60)]
        edge += [bag_point(s*(2.47-1.66*t),.042-.023*sin(t*pi)) for t in seq(48)[1:]]
        part(welt('Bag • gusset binding',edge,.008,hide),body)
        seam = [bag_point(s*.875,.025+.475*t) for t in seq(64)]
        part(welt('Bag • felled seam',seam,.0029,K.mat('Denim | seam','#547CA1',rough=.67)),body)
        stitches(body,[[bag_point(s*q,.024+.451*t) for t in seq(72)] for q in (.858,.904)],
                 step=.007,r=.00085,colour='#AEC0C7')
        shoulder(body,s,hide)


def fastening(flap,s,hide):
    brass = K.metal('#E8BB70',rough=.23,bump=.009,bump_scale=392)
    p = stay(s,1)
    hinge = node('Fastener • brass',flap,p-flap.location+V((s*.003,-.003,-.035)))
    hinge.rotation_euler.y = -s*.093
    part(K.box((.050,.014,.055),(0,-.008,-.040),brass,r=.006,seg=5,name='Clasp • face'),hinge)
    part(K.box((.045,.016,.018),(0,-.009,.004),brass,r=.005,seg=5,name='Clasp • leaf'),hinge)
    part(K.cyl(.0056,.057,(-.0285,-.002,.016),brass,r=.002,name='Clasp • pin'),hinge).rotation_euler.y = pi*.5
    for h in (-1,1):
        part(K.box((.005,.013,.034),(.024*h,.000,-.012),brass,r=.002,name='Clasp • cheek'),hinge)
    part(K.box((.040,.015,.019),(0,0,.018),hide,r=.005,name='Stay • turn'),hinge)


def backpack():
    root,lift = token('backpack')
    body = node('Backpack • washed indigo',lift)
    body['piece_part'] = 'bag'
    blue = K.mat('Bag | denim', '#365E88', rough=.78, sheen=.13)
    cloth(blue,'denim')
    hide = K.mat('Bag | saddle', '#C67A52', rough=.44, coat=.16,coat_rough=.31,bump=.085,bump_scale=290)
    bag = [[bag_point(i*TAU/144,.65*t) for i in range(144)] for t in seq(84)]
    part(grid('Bag • gussets',bag,blue,True,True),body)
    flap = node('Flap • hinge',body,(0,.087,.590))
    flap['piece_part'] = 'flap'
    p = tuple(flap.location)
    rows = [[bib(2*u-1,t) for u in seq(90)] for t in seq(52)]
    part(grid('Flap • denim',rows,blue,solid=.011),flap,p)
    binding = [row[0] for row in rows[:-1]]+rows[-1]+[row[-1] for row in rows[-2::-1]]
    part(welt('Flap • piping',binding,.009,hide),flap,p)
    for s in (-1,1):
        line = [stay(s,.22+.78*i/44) for i in range(45)]
        line += path([line[-1],(s*.154,-.236,.316),(s*.164,-.226,.238),(s*.171,-.216,.156)])[1:]
        leather = ribbon('Strap • stay',line,lambda t:.040*(1-.44*ease(.965,1,t)),.008,hide)
        stitches(flap,edge_lines(leather),p,step=.0075)
        part(leather,flap,p)
        fastening(flap,s,hide)
    stitch = [bib(q,.992)+fold_normal(q,.992)*.008 for q in [2*i-1 for i in seq(160)]]
    stitches(flap,[stitch],p,step=.0076)
    tab = K.box((.047,.011,.028),bib(0,1)+V((0,-.007,-.002))-V(p),hide,r=.005,name='Flap • tab')
    part(tab,flap)
    bag_trim(body,hide)

    handle = path([stay(-1,.25),(-.085,-.009,.709),(-.053,.018,.769),
                   (.017,.024,.783),(.074,.017,.745),(.083,-.008,.705),stay(1,.25)])
    loop = ribbon('Loop • handle',handle,.037,.009,hide,(0,1,0))
    part(loop,body)
    stitches(body,edge_lines(loop)+edge_lines(loop,False),step=.007)
    return root


# Follow-through is sampled analytically. No state, frame handlers or keyframe order required.
# Time, vertical scale, fore-aft rotation, sideways rotation, delayed secondary swing.
hop_beat = spline([(0,1,0,0,0),(.10,.805,5,-3, .12),(.155,.853,4,-3,-.12),
                   (.235,1.18,-5,1,-.47),(.33,1.085,-11,5,-.90),
                   (.49,1.0,-9,7,.21),(.62,1.05,2,2,1),(.715,1.15,6,-3,.46),
                   (.772,.735,5,-5,-.28),(.827,.933,-1,-2,-.95),
                   (.88,1.082,-3,2,.02),(.934,.979,.5,1,.38),(1,1,0,0,0)])


@lru_cache(maxsize=2)
def _support(kind):
    """Sample the rocker and the rounded seams. Tangency is relative to the moving disc."""
    if kind == 'backpack':
        return [bag_point(i*TAU/52,z) for i in range(52) for z in (0,.005,.014,.025,.044,.07)]
    rot = Matrix.Rotation(PITCH,3,'X')
    pts = []
    for u in seq(112):
        y = blend(-.579,.487,u)
        c,g = station(y)[1:3]
        for s in (-1,1):
            x = blend(c,foot(y,s,-.58,.485),.85)
            pts.append(rot @ V((x,y,g)) + V((0,.254,0)))
    floor = min(p.z for p in pts)
    return [p-V((0,0,floor)) for p in pts]


def _seat(base_obj,act,kind):
    up = base_obj.rotation_euler.to_matrix() @ V((0,0,1))
    n = act.rotation_euler.to_matrix().transposed() @ up
    n = V(tuple(a*b for a,b in zip(n,act.scale)))
    low = min(p.dot(n) for p in _support(kind))
    act.location = base_obj.location + up*(PLINTH-low)


def pose(root,name='stand',t=0):
    """Pose in place. Hop is one beat, run repeats each cycle, tilt and surprised hold.
    Set the board position / heading on root. Animate the action node, rigid base,
    bow, flap and strap Swing key values when baking into an external timeline.
    """
    parts = {o.get('piece_part'):o for o in root.children_recursive if 'piece_part' in o}
    base_obj,act = parts['base'],parts['action']
    high = fore = lean = turn = swing = 0.
    stretch = 1.
    if name == 'hop':
        t = clamp(t)
        stretch,fore,lean,swing = hop_beat(t)
        u = clamp((t-.205)/.534)
        high = 1.80*u*(1-u)
        turn = 9*sin(pi*u)
    elif name == 'run':
        a = TAU*(t%1)
        high = .118*(1-cos(a))*.5
        stretch = 1-.104*cos(a+.76)
        fore = 4.+9.*sin(a-.47)
        lean = 5.4*sin(a)
        turn = -7*cos(a)
        swing = .83*sin(a-2.25)
    elif name in ('tilt','surprised'):
        t = clamp(t)
        look = ease(.12,.64,t) + .13*bell(t-.57,.12)*ease(.09,.48,t)
        if name == 'surprised':
            look = ease(.21,.46,t) + .18*bell(t-.46,.11)*ease(.18,.35,t)
            fore = -19*look
            stretch = 1+.062*look-.115*bell(t-.21,.067)*ease(0,.16,t)
            swing = (.86*bell(t-.54,.114)-.25*bell(t-.75,.105))*ease(.17,.39,t)
        else:
            lean,turn,fore = 15*look,8*look,3*look
            swing = .36*bell(t-.64,.164)*ease(.05,.39,t)
    elif name != 'stand':
        raise ValueError('Unknown game piece pose: '+str(name))

    # The metal foot cannot squash. Its small airborne bank returns to zero before impact.
    bank = min(1,high/.14)
    base_obj.rotation_euler = (fore*DEG*.44*bank,lean*DEG*.48*bank,0)
    base_obj.location.z = high
    act.rotation_euler = (fore*DEG,lean*DEG,turn*DEG)
    wide = stretch**(-.46)
    act.scale = (wide,wide,stretch)
    _seat(base_obj,act,root['piece'])

    if 'bow' in parts:
        parts['bow'].rotation_euler = (-swing*.50,swing*.25,-swing*.32)
        parts['tongue'].rotation_euler.x = swing*.034
    if 'flap' in parts:
        parts['flap'].rotation_euler.x = -.054*max(0,swing)
        for s in (-1,1):
            key = parts['strap'+str(s)].data.shape_keys.key_blocks['Swing']
            key.value = max(-.65,min(1,swing*(.92+.08*s)+s*lean*.01))
    return root


def build():
    a,b = shoe(),backpack()
    a.location.x, b.location.x = -.57,.61
    a.rotation_euler.z, b.rotation_euler.z = -57*DEG,30*DEG
    return [a,b]


REVIEW = dict(
    views=((0,16),),
    close=[
        (33,9,.574,(.298,.473,.511)),    # lateral profile
        (-26,18,.533,(.293,.473,.504)), # toe
        (148,27,.572,(.289,.457,.501)), # heel and open collar
        (30,10,.486,(.784,.414,.507)),  # flap
        (119,15,.494,(.782,.439,.510)), # gusset and rear suspension
        (-7,39,.277,(.270,.423,.57)),   # mesh, eyelets, timer
        (5,19,.247,(.79,.255,.491)),    # saddle stitching, brass and twill
    ],res=(960,800),samples=40,night=True,lens=86)
