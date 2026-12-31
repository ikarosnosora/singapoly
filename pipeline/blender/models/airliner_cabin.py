"""Flying version of airport.plane. Keep its wings, fans, cockpit and tail.
Replace the entire painted skin and the little opaque window patches with a
loft through 13 pairs of real openings. Local origin at the centre of the tube,
nose towards -Y. All dimensions here are in airport.py units.
"""
import math
from math import sin, cos, pi
import time
import bpy, bmesh
from mathutils import Vector
from kit import mat, mesh, box, tube, light, group, link
from airport import _hull, PL, PR
from transit_parts import pane, rrect

H, Y, Z = .262, -.188, .034
PITCH = .051
A = math.asin(Z / (PR * 1.02))
EXT = .042 / PR
BAYS = range(-4, 9)
LEFT, RIGHT = Y + (min(BAYS)-.5)*PITCH, Y + (max(BAYS)+.5)*PITCH


def strip_skin(body):
    # The library is shared with Changi. Only change our local copy.
    bm = bmesh.new()
    bm.from_mesh(body.data)
    stack = [min(bm.verts, key=lambda v: v.co.y)]
    kill = set(stack)
    while stack:
        v = stack.pop()
        for e in v.link_edges:
            q = e.other_vert(v)
            if q not in kill:
                kill.add(q)
                stack.append(q)
    assert len(kill) > 5000, 'airliner hull topology changed'
    for f in bm.faces:
        if f.material_index not in (4, 5, 6): continue
        p = f.calc_center_median()
        if -.449 < p.y < .235 and p.z > H-.004 and abs(p.x) < .159:
            kill.update(f.verts)
    bmesh.ops.delete(bm, geom=list(kill), context='VERTS')
    # The egg-shaped wing fairing on the distant model pokes up through
    # the aisle. Flatten only its hidden crown below the carpet.
    for v in bm.verts:
        if abs(v.co.x)<.119 and -.287<v.co.y<.35 and H-.083<v.co.z<H-.030:
            v.co.z = H-.083
    bm.to_mesh(body.data)
    bm.free()


def surface(y, a, side=1, d=0.):
    z, r = _hull(.5 + y / PL)
    return (side*(r+d)*cos(a), y, z+(r+d)*1.02*sin(a))


class Sheet:
    """Many adjacent strips in one mesh, with a different finish on each strip."""
    def __init__(self):
        self.v, self.f, self.m, self.idx = [], [], [], []

    def band(self, rings, finish, closed=True, reverse=False):
        n, first = len(rings[0]), len(self.v)
        for ring in rings: self.v.extend(ring)
        for i in range(len(rings)-1):
            m = finish[i] if isinstance(finish,list) else finish
            if m not in self.m: self.m.append(m)
            for j in range(n if closed else n-1):
                a, b = first + i*n+j, first + i*n+(j+1)%n
                self.f.append((a, b, b+n, a+n) if not reverse else (b, a, a+n, b+n))
                self.idx.append(self.m.index(m))

    def finish(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.m: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.idx)
        me.polygons.foreach_set('use_smooth', [True]*len(self.f))
        me.update()
        return link(bpy.data.objects.new(name, me))


# The row on our side: how far each blind is drawn (its lower edge above the
# middle of the pane, which reaches from -.023 to .023) and how much of the
# dark mirror gives way. Clear beside the one we enter, duller farther off.
ROW = {-4:(-.004,.35),-3:(.0092,.55),-2:(.0128,.75),-1:(.0012,.92),
       1:(.0126,1.),2:(.0006,1.),3:(-.0158,.92),4:(.0098,.92),5:(.0030,.85),
       6:(.0135,.75),7:(.0108,.62),8:(.0010,.5)}


def blind(cy,h,cloth,lip,grip):
    """The blind of the open window, for any height: it follows the hull."""
    a, b = (Vector(surface(cy,A+v/PR,-1,d)) for v,d in ((h,-.0100),(.0266,-.0085)))
    lean = math.atan2(b.x-a.x,b.z-a.z)
    up, out = Vector((sin(lean),0,cos(lean))), Vector((-cos(lean),0,sin(lean)))
    at = lambda u,o: tuple(a+up*u+out*o)
    turn = (0,lean,0)
    parts = [box((.00165,.032,(b-a).length),at(0,0),cloth,.0007,4,rot=turn),
             box((.003,.030,.0021),at(-.0006,0),lip,.001,5,rot=turn),
             box((.002,.010,.0011),at(-.0004,.0014),grip,.0005,5,rot=turn),
             box((.002,.011,.0015),at(.0002,.0011),grip,.0007,5,rot=turn)]
    return parts+[box((.00043,.022,.0004),at(u,.00081),lip,.00019,4,rot=turn) for u in (.0035,.0051)]


def near_only(m,name):
    """What the glass and the drawn shade of a neighbour are to every ray but
    the lens': the same as ever for the rest of the cabin, open to whatever
    stands right behind them, so that the sky lights that window alone."""
    m = m.copy()
    m.name = name
    n, l = m.node_tree.nodes, m.node_tree.links
    out = n['Material Output'].inputs[0]
    ray, far, clear, mx = (n.new('ShaderNode'+q) for q in ('LightPath','MapRange','BsdfTransparent','MixShader'))
    l.new(ray.outputs['Ray Length'],far.inputs[0])
    l.new(far.outputs[0],mx.inputs[0])
    l.new(clear.outputs[0],mx.inputs[1])
    l.new(out.links[0].from_socket,mx.inputs[2])
    l.new(mx.outputs[0],out)
    def reach(k): far.inputs[1].default_value, far.inputs[2].default_value = .025*k, .04*k
    return m, reach


def veil(glass):
    """From the dark mirror to clear glass that still carries the sky."""
    m = glass.copy()
    m.name = 'P • neighbour glass'
    n, l = m.node_tree.nodes, m.node_tree.links
    out = n['Material Output'].inputs[0]
    clear = pane('P • neighbour reflection',(.60,.64,.70),base=.07,power=2.5,k=.80,rough=.10)
    q = {a: n.new(a.bl_idname) for a in clear.node_tree.nodes if a.type!='OUTPUT_MATERIAL'}
    for a,b in q.items():
        if hasattr(a,'operation'): b.operation = a.operation
        for i,o in zip(b.inputs,a.inputs):
            if hasattr(o,'default_value'): i.default_value = o.default_value
    for k in clear.node_tree.links:
        if k.to_node in q: l.new(q[k.from_node].outputs[k.from_socket.name],q[k.to_node].inputs[list(k.to_node.inputs).index(k.to_socket)])
    last = next(q[a] for a in q if a.type=='MIX_SHADER')
    mx = n.new('ShaderNodeMixShader')
    l.new(out.links[0].from_socket,mx.inputs[1])
    l.new(last.outputs[0],mx.inputs[2])
    l.new(mx.outputs[0],out)
    share, gain = n.new('ShaderNodeAttribute'), n.new('ShaderNodeMath')
    share.attribute_name, gain.operation = 'share', 'MULTIPLY'
    l.new(share.outputs['Fac'],gain.inputs[0])
    l.new(gain.outputs[0],mx.inputs[0])
    return m, gain.inputs[1]


def fuselage(row=None):
    """row: a dict that takes the clear windows beside the one we enter."""
    pearl = mat('P • enamel','#FBF8EF',rough=.24,coat=.68,coat_rough=.085,ao=.13,ao_dist=.007)
    belly = mat('P • belly','#D2DCDF',rough=.28,coat=.62,ao=0.)
    rim = mat('P • polished lip','#DDE4E3',rough=.22,metal=.65,coat=.34,ao=.18,ao_dist=.002)
    rubber = mat('P • soft gasket','#293540',rough=.49,ao=.24,ao_dist=.002)
    chalk = mat('P • liner','#F6E8D4',rough=.44,coat=.16,ao=.26,ao_dist=.006)
    trim = mat('P • recessed trim','#96877A',rough=.38,ao=.2,ao_dist=.003)
    glass = mat('P • midnight glass','#203C50',rough=.14,coat=.76,coat_rough=.05,ao=0.)
    warm = mat('P • drawn shade','#F0CCA3',rough=.49,glow='#FFCA8A',glow_k=.24,ao=.24,ao_dist=.007)
    seam = mat('P • panel joint','#A7A29B',rough=.52,ao=.12)
    shell, windows, inner = Sheet(), Sheet(), Sheet()
    parts = []
    if row is not None:
        dark, still = Sheet(), Sheet()
        (night,r1), (shade,r2) = near_only(glass,'P • midnight glass, beside'), near_only(warm,'P • drawn shade, beside')
        front, row['clear'] = veil(glass)
        row['reach'], row['blinds'] = (r1,r2), []
    # Cylinder from chin to tail. Keep angular stations identical at the
    # edges of the strips and of the window blocks.
    def span(a,b,n): return [a+(b-a)*i/n for i in range(n+1)]
    lo, hi = A-EXT, A+EXT
    chin = -.516
    bottom = span(-pi/2,chin,34)
    shoulder = span(chin,lo,18)
    top = span(hi,pi/2,38)
    sides = span(lo,hi,20)
    nose = [-PL/2+PL*.24*(1-cos(pi/2*i/44)) for i in range(39)]
    ends = [nose+[LEFT],span(RIGHT,.71,45)]
    middle = span(LEFT,RIGHT,len(BAYS)*4)
    for s in (-1,1):
        for ys in [*ends,middle]:
            for angles, finish in ((top,pearl),(shoulder,pearl),(bottom,belly),(sides,pearl)):
                if ys is middle and angles is sides: continue
                shell.band([[surface(y,a,s) for a in angles] for y in ys], finish, False, s>0)
        # Contours start on the boundary of each rectangular bay, then
        # curl into a softer superellipse around the pressure window.
        border = [(1, v) for v in span(-1,1,20)[:-1]] + [(u,1) for u in span(1,-1,16)[:-1]]
        border += [(-x,-z) for x,z in border]
        for j in BAYS:
            cy = Y + PITCH*j
            def path(w,h,d,rect=False):
                result = []
                for u,v in border:
                    k = 1 if rect else (abs(u)**2.7+abs(v)**2.7)**(-1/2.7)
                    result.append(surface(cy+u*w*k,A+v*h*k/PR,s,d))
                return result
            edge = path(PITCH/2,.042,0,True)
            # Avoid faceting on the broad painted section of the shell.
            outline = path(.0195,.0275,0)
            rings = [edge]
            for k in (.35,.7):
                rings.append([surface(cy+u*((1-k)*PITCH/2+k*.0195*r),
                              A+v*((1-k)*.042+k*.0275*r)/PR,s) for u,v in border
                              for r in [(abs(u)**2.7+abs(v)**2.7)**(-1/2.7)]])
            rings += [outline,path(.0187,.0267,-.0001),path(.0182,.0262,-.00046)]
            windows.band(rings,pearl,reverse=s<0)
            profile = [(.0182,.0262,-.00046),(.0179,.0259,.00016),(.0175,.0255,.00047),
                       (.0168,.0248,.00047),(.0164,.0244,.00012),(.0162,.0242,-.00038),
                       (.0159,.0239,-.00019),(.0155,.0235,-.00014),(.0151,.0231,-.00035),
                       (.0148,.0228,-.00084),(.0148,.0228,-.0024)]
            windows.band([path(*p) for p in profile],[rim]*5+[rubber]*5,reverse=s<0)
            beside = row is not None and s<0 and j
            if beside:
                dome = lambda d: [path(.01485*r,.02285*r,d+.0009*(1-r*r)) for r in (1.,.84,.58,.32,.08,0.)]
                still.band(dome(-.00142),night,reverse=True)
                dark.band(dome(-.00132),front,reverse=True)
            elif j:
                windows.band([path(.01485*r,.02285*r,-.00142+.0009*(1-r*r))
                              for r in (1.,.84,.58,.32,.08,0.)],glass,reverse=s<0)
            # Stepped inner reveal and second, rolled pane frame.
            profile = [(.0148,.0228,-.0024),(.0144,.0225,-.0031),(.0144,.0225,-.0044),
                       (.0148,.0229,-.0051),(.0158,.0241,-.008),(.0164,.0248,-.009),
                       (.0166,.025,-.00915),(.01675,.02515,-.00865),(.0171,.0255,-.0086),
                       (.01735,.02575,-.0094),(.01775,.02615,-.0101),(.0184,.0268,-.0105),
                       (.0194,.0278,-.0106),(.0201,.0285,-.0104),(.0207,.0291,-.010)]
            windows.band([path(*p) for p in profile],[trim]*2+[chalk]*4+[trim]*2+[chalk]*6,reverse=s<0)
            windows.band([path(*profile[-1]),path(PITCH/2,.042,-.010,True)],chalk,reverse=s<0)
            if beside:
                still.band([path(.015*r,.023*r,-.0054) for r in (1,.7,.4,0)], shade)
                row['blinds'] += blind(cy,ROW[j][0],warm,chalk,trim)
            elif j:
                windows.band([path(.015*r,.023*r,-.0054) for r in (1,.7,.4,0)], warm, reverse=s>0)
            else:
                # A blind just above the line of sight. Small lip for a finger.
                h = .0074 if s<0 else .0168
                height = .026-h
                x = s*.134
                parts += [box((.00165,.032,height),(x,cy,Z+h),warm,.0007,4,rot=(0,-s*.26,0)),
                          box((.003,.030,.0021),(x,cy,Z+h-.0006),chalk,.001,5),
                          box((.002,.010,.0011),(x-s*.0014,cy,Z+h-.0004),trim,.0005,5)]
                if s<0:
                    # A thumb rest and two shallow embossed ribs on the
                    # outward face. Only the lower edge crosses our view.
                    parts.append(box((.002,.011,.0015),(x-.0011,cy,Z+h+.0002),trim,.0007,5))
                    for dh in (.0035,.0051):
                        parts.append(box((.00043,.022,.0004),(x-.00081+.26*dh,cy,Z+h+dh),
                                         chalk,.00019,4,rot=(0,.26,0)))
                    # A weak head-on reflection lets the seats show through
                    # the first glint, while the curved edges catch the sky.
                    coat = pane('P • dawn reflection',(.98,.99,1),base=.007,power=4.,k=.74,rough=.115)
                    windows.band([path(.01495*r,.02295*r,-.0014+.00085*(1-r*r))
                                  for r in (1,.78,.55,.33,.12,0.)],coat,reverse=s<0)
            if j in (-3,0,3,6):
                parts.append(tube([surface(cy+PITCH/2,a,s,-.000105) for a in span(-.5,pi/2,96)],
                                  .00016,seam,smooth_path=False,name='P • panel line'))
        for angles in (top,shoulder,bottom):
            inner.band([[surface(y,a,s,-.010) for a in angles] for y in middle],chalk,False,s<0)
    if row is not None:
        row['front'], row['still'] = dark.finish('P • neighbour panes'), still.finish('P • neighbours for the light')
        share = row['front'].data.attributes.new('share','FLOAT','POINT')
        share.data.foreach_set('value',[ROW[j][1] for j in BAYS if j for _ in range(len(dark.v)//len(ROW))])
    return parts + [shell.finish('P • hull'),windows.finish('P • portlights'),inner.finish('P • cabin lining')]


def seats(row=None):
    cloth = mat('P • wool','#37738D',rough=.81,sheen=.32,bump=.24,bump_scale=115,ao=.3,ao_dist=.009)
    navy = mat('P • bolster','#274B62',rough=.69,sheen=.22,bump=.18,bump_scale=130,ao=.26,ao_dist=.01)
    head = mat('P • linen','#F2B36E',rough=.72,sheen=.27,bump=.19,bump_scale=108,ao=.2,ao_dist=.008)
    thread = mat('P • binding','#92ADB1',rough=.72,ao=.28,ao_dist=.003)
    dark = mat('P • carpet','#35465C',rough=.92,bump=.22,bump_scale=210,ao=.3,ao_dist=.012)
    pearl = mat('P • arm caps','#CFC5B6',rough=.41,coat=.16,ao=.23,ao_dist=.01)
    tray = mat('P • tray','#667A84',rough=.5,ao=.32,ao_dist=.008)
    covelight = mat('P • cove light','#FFE5C0',glow='#FFCB85',glow_k=2.2,ao=0.)
    parts = [box((.22,.56,.009),(0,Y+.055,-.079),dark,.003)]
    # Build one upholstered chair, then instance the geometry, including
    # the piping, armrest and folded table on the back.
    back = -.105
    seat = []
    def pad(m,x,y,z,w,d,h,r,angle=0):
        ob = box((w,d,h),(x,y,z),m,r,6,rot=(angle,0,0),name='P • cushion')
        seat.append(ob)
    pad(navy,0,-.016,-.071,.03,.029,.029,.004)
    pad(cloth,0,-.019,-.046,.042,.047,.016,.007)
    pad(navy,0,0,-.039,.043,.014,.089,.0068,back)
    pad(cloth,0,-.007,-.034,.037,.012,.079,.0056,back)
    pad(tray,0,.010,-.020,.036,.0035,.039,.0017,back)
    pad(pearl,0,.012,-.018,.032,.003,.034,.0014,back)
    pad(navy,0,.016,.011,.007,.002,.003,.0008)
    pad(pearl,0,.017,.0116,.004,.00145,.0017,.00065)
    pad(head,0,.0004,.026,.041,.019,.026,.0088,back)
    # Small side cushions, resting against the main head roll.
    for s in (-1,1):
        pad(head,s*.0163,-.004,.027,.009,.016,.023,.00435,back)
    for s in (-1,1):
        pad(navy,s*.018,-.003,-.029,.0075,.016,.058,.0036,back)
        pad(navy,s*.021,-.016,-.036,.0048,.033,.022,.002)
        pad(pearl,s*.021,-.018,-.016,.0055,.042,.005,.0024)
        pad(navy,s*.021,-.018,-.012,.005,.040,.0035,.0016)
    for x,y,z,w,h,r,m in ((0,-.013,.004,.032,.068,.005,thread),(0,-.0092,.038,.029,.017,.004,head)):
        line = [(x+a,y+(z+b+.034)*.105 if m==thread else y+(z+b-.026)*.105,z+b) for a,b in rrect(w,h,r,8)]
        seat.append(tube(line,.00044,m,cyclic=True,smooth_path=False,name='P • welt'))
    # Short lengths of thread alternating with gaps on the seat back.
    stitches = Sheet()
    for s in (-1,1):
        for i in range(20):
            z = -.024+i*.0026
            stitches.band([[(s*.0142+.00017*cos(a),-.0131+(z+.034)*.105+.00017*sin(a),z+q)
                             for a in (0,pi*.5,pi,pi*1.5)] for q in (0,.00145)],thread)
    seat.append(stitches.finish('P • saddle stitch'))
    for i,y in enumerate((Y-.042,Y+.043,Y+.128)):
        for j,x in enumerate((-.091,-.045,.045,.091)):
            for ob in seat:
                q = ob if (i,j)==(2,3) else link(ob.copy())
                q.location += Vector((x,y,0))
                parts.append(q)
    if row is not None:
        row['seats'] = [link(ob.copy()) for y in (Y+.213,Y+.298,Y+.383) for x in (-.091,-.045,.045,.091) for ob in seat]
        for i,q in enumerate(row['seats']):
            j, x = divmod(i//len(seat),4)
            q.location += Vector(((-.091,-.045,.045,.091)[x]-.091,(j+1)*.085,0))      # seat itself stands in the last place
    for s in (-1,1):
        parts += [box((.050,.39,.029),(s*.073,Y+.02,.083),pearl,.012,6),
                  box((.0032,.38,.0025),(s*.05,Y+.02,.083),covelight,.0013,5),
                  box((.0024,.41,.003),(s*.117,Y+.02,.069),covelight,.0015,5)]
        for j in range(-2,3):
            parts.append(box((.034,.00049,.003),(s*.073,Y+(j+.5)*.076,.0828),tray,.0002))
            parts.append(box((.004,.018,.0015),(s*.067,Y+j*.076,.0820),tray,.00065))
            parts.append(box((.0024,.014,.0012),(s*.067,Y+j*.076,.0816),pearl,.00055))
    return parts


def build(S):
    t0 = time.perf_counter()
    model = S.bring('airliner')
    body = next(q for q in model.children_recursive if q.name.startswith('plane-body'))
    strip_skin(body)
    fans = []
    for q in model.children_recursive:
        if 'gear' in q.name: q.hide_render = True
        if 'fan' in q.name: fans.append(S.track(q))
    model.location.z = -H
    # The windows beside the one we enter: only where the lens comes close.
    row = {} if S.cfg['n']=='P' else None
    parts = [model,*fuselage(row),*seats(row)]
    if row:
        extra = [row['front'],*row['blinds'],*row['seats']]
        parts += [row['still'],*extra]
        for q in extra:
            q.visible_diffuse = q.visible_glossy = q.visible_transmission = q.visible_shadow = q.visible_volume_scatter = False
    def local_lamp(p,target,power,w,h,c):
        l = light('AREA',p,target,k=power,size=w,color=c,size_y=h)
        l.visible_glossy = False
        parts.append(l)
        return l
    local_lamp((-.044,Y,.077),(.05,Y,-.026),1.05,.032,.15,(1.,.73,.54))
    local_lamp(( .044,Y,.077),(-.04,Y,-.02),.82,.032,.14,(1.,.76,.54))
    rim = local_lamp((.133,Y,Z),(-.08,Y,-.005),.37,.026,.039,(1.,.76,.54))
    local_lamp((-.133,Y,Z),(.08,Y,.02),1.42,.028,.039,(.38,.64,1.))
    local_lamp((0.,Y,.093),(.03,Y+.026,.002),1.38,.11,.06,(.53,.71,1.))
    # A strip of bright dawn, seen in the curved enamel and the glass.
    strip = local_lamp((-.64,Y-.17,.56),(-.14,Y,.062),38.,1.35,.046,(1.,.86,.66))
    strip.visible_glossy,strip.visible_diffuse = True,False
    root = S.track(group(parts,'P • airplane'))
    S.track(rim)
    if row:
        def beside(t):
            """The bank turns the mirror out of the row while it is still far
            away. Before and after, everything is as it was."""
            on = 1.03<t<3.12
            row['still'].visible_camera = not on
            for q in extra: q.hide_render = not on
            u = max(0.,min(1.,(t-1.05)/1.))
            row['clear'].default_value = u*u*(3-2*u)
            for fn in row['reach']: fn(root.scale[0])
        S.live(beside)
    print('AIRLINER built in %.2fs'%(time.perf_counter()-t0), flush=True)
    return root,fans,rim
