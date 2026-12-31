"""The strand. Distances are measured from the actual coast (including
its small islands), not the edge of the board. Everything is stationary in
board space. Keep the bay's stone walls, the sand bank and the deep bed."""
import math
import numpy as np
import bpy
from mathutils import Vector
from kit import link, lin
from plants import Plant, STOPS, ramped, unit, UP
from lawn import wire, dice, ss, cloud


class Finish:
    """Layers on the existing surface. Soften detail as it approaches
    a pixel, accounting for the footprint of a glancing ray on the ground."""
    def __init__(self, material, pixel):
        self.m = material
        self.q = q = wire(material)
        self.link = material.node_tree.links.new
        self.bs = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        self.p = q('TexCoord', out='Object')
        self.geo = q('NewGeometry', out='Normal')
        cos = q('VectorMath', 'DOT_PRODUCT', self.geo, q('NewGeometry', out='Incoming'), out='Value')
        incidence = self.op('SQRT', self.op('MAXIMUM', self.op('ABSOLUTE', cos), .025))
        self.pixel = self.mul(q('CameraData', out='View Distance'), self.op('DIVIDE', pixel, incidence))
    def op(self, kind, *args): return self.q('Math', kind, *args)
    def mul(self, a, b): return self.op('MULTIPLY', a, b)
    def add(self, a, b): return self.op('ADD', a, b)
    def mad(self, a, b, c): return self.op('MULTIPLY_ADD', a, b, c)
    def noise(self, scale, detail=1., p=None):
        t = self.q('TexNoise', None, p if p is not None else self.p)
        t.node.inputs['Scale'].default_value = scale
        t.node.inputs['Detail'].default_value = detail
        return t
    def range(self, x, a, b, u=0., v=1.):
        return self.q('MapRange', None, x, a, b, u, v, interpolation_type='SMOOTHSTEP')
    def fade(self, a, b): return self.range(self.pixel, a, b, 1., 0.)
    def attribute(self, name): return self.q('Attribute', attribute_name=name, out='Fac')
    def mix(self, weight, a, b, kind='RGBA'):
        rgba = lambda v: (*lin(v), 1.) if isinstance(v, str) else v
        return self.q('Mix', None, weight, rgba(a), rgba(b), data_type=kind)
    def tint(self, c, light):
        out = self.q('VectorMath', 'SCALE', c)
        self.link(light, out.node.inputs['Scale'])
        return out
    def layer(self, mask, color, rough, bump, scale):
        n = self.q('Bump')
        n.node.inputs['Distance'].default_value = scale
        n.node.inputs['Strength'].default_value = .48
        self.link(bump, n.node.inputs['Height'])
        for name, value, kind in (('Base Color', color, 'RGBA'), ('Roughness', rough, 'FLOAT'), ('Normal', n, 'VECTOR')):
            socket = self.bs.inputs[name]
            old = socket.links[0].from_socket if socket.links else self.geo if name == 'Normal' else socket.default_value
            self.link(self.mix(mask, old, value, kind), socket)


def trail(F, shore):
    """Six faint depressions receding into the wash. A small, prefiltered
    height field in shore coordinates, with the rim pressed up at the heel."""
    w, h = 1024, 192
    x, y = np.meshgrid(np.arange(w, dtype='f4') * (2.54/w), np.arange(h, dtype='f4') * (.54/h))
    d = np.zeros_like(x)
    for i, (u, v, weight) in enumerate(((.22,.12,.30),(.39,.21,.62),(.57,.21,.78),
                                          (.74,.31,.94),(.91,.28,.84),(1.09,.355,.39))):
        s = (-1)**i
        a, b = x-u, y-v
        a, b = a + (.32+.13*s)*b, s*(b - (.32+.13*s)*a)
        def oval(cx, cy, rx, ry): return ((a-cx)/rx)**2 + ((b-cy)/ry)**2
        p = np.minimum(oval(-.022, .003, .019, .014), oval(.008, 0., .021, .019))
        p = np.minimum(p, oval(-.008, -.005, .021, .011))
        for j in range(4):
            p = np.minimum(p, oval(.034-.001*j*j,.012-.008*j,.006-.0006*j,.005-.0004*j))
        d += weight * (ss(1.55,.35,p) - .26*np.exp(-((p-1.64)/.52)**2))
    im = bpy.data.images.new('Strand • impressions', w, h, float_buffer=True, is_data=True)
    pixels = np.ones((h,w,4), 'f4')
    pixels[:,:,:3] = .20 + .74*d[:,:,None]
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    a = F.q('VectorMath', 'DOT_PRODUCT', F.p, (1., .78, 0.), out='Value')
    uv = F.q('CombineXYZ', None, F.mad(a, 1/2.54, .41), F.mul(shore, 1/.54), 0.)
    t = F.q('TexImage', None, uv, interpolation='Cubic')
    t.node.image = im
    return F.mul(F.mad(t, 1.35, -.27), F.mul(F.fade(.004, .015), F.range(shore, .48, .4)))


def map_sand(F, close):
    """The established bed of the opening and the end of the Changi shot."""
    d = F.attribute('shore')
    coast = F.mul(F.range(d, -.10, .012), F.range(d, .50, .62, 1., 0.))
    coast = F.mul(coast, F.range(F.attribute('quay'), .09, .18))
    sweep = F.noise(3.0, 2.)
    strand = F.mad(sweep, .15, F.add(d, -.075))
    wet = F.range(strand, .045, .184, 1., 0.)
    warp = F.mad(F.noise(6., 2.), 2.8, F.mul(strand, 62.))
    wave = F.mul(F.fade(.012, .038), F.op('SINE', warp))
    grain = F.mul(F.fade(.0014, .0065), F.mad(F.noise(129., .55), 1., -.5))
    fleck = F.mul(F.fade(.005, .023), F.mad(F.noise(27., 1.), 1., -.5))
    marks = trail(F, d) if close else 0.
    tone = F.mix(F.range(sweep,.21,.8), '#DFC18C', '#F9E6BF')
    tone = F.mix(wet, tone, '#B09570')
    light = F.mad(marks, -.34, F.mad(wave, .065, F.mad(grain,.50,F.mad(fleck,.33,1.))))
    relief = F.mad(marks,-1.7,F.mad(wave,.64,F.mad(fleck,.42,F.mul(grain, .15))))
    F.layer(coast, F.tint(tone, light), F.mad(wet, -.51, .83), relief, .0046)
    return marks


def wind(F):
    """Stationary relief in board XY. Several trains of asymmetric low
    ripples merge and fork. Pack the finer shell grit separately so it can
    disappear before the ridges do. Every channel wraps at the tile edge."""
    n = 768
    x = (np.arange(n, dtype='f')+.5) * (math.tau/n)
    y = x[:,None]
    u = x + .085*np.sin(y*2+x) + .022*np.sin(4*y-3*x)
    v = y + .082*np.sin(2*x-y) + .025*np.sin(5*x+3*y)
    a = 12*u + 26*v + .39*np.sin(8*x+3*y)
    b = 6*u + 31*v + .42*np.cos(7*y-6*x)
    drift = .45 + .27*np.sin(3*u+2*v) + .19*np.cos(4*v-u)
    def train(t): return np.sin(t) - .19*np.sin(2*t+.65)
    relief = (1.-drift)*train(a) + drift*train(b)
    relief *= .81 + .19*np.cos(4*u-3*v)*np.sin(2*u+3*v)
    rng = np.random.default_rng(773)
    grit = rng.standard_normal((n,n),dtype='f')
    coarse = sum(np.roll(grit,k,axis) for axis in (0,1) for k in (-1,1))*.5
    data = np.empty((n,n,4),'f')
    data[:,:,0] = .5+.40*relief
    data[:,:,1] = np.clip(.5+.24*coarse,0.,1.)
    data[:,:,2] = np.clip(.5+.24*grit,0.,1.)
    data[:,:,3] = np.clip((grit-1.5)*1.7,0.,1.)
    im = bpy.data.images.new('Strand • wind and quartz',n,n,float_buffer=True,is_data=True)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.use_half_precision = True
    im.pixels.foreach_set(data.ravel())
    im.update()
    # A little shear following the watercourse breaks up repeating crests.
    shift = F.q('CombineXYZ',None,0.,F.mul(F.attribute('shore'),.32),0.)
    p = F.q('VectorMath','ADD',F.p,shift)
    t = F.q('TexImage',None,F.q('VectorMath','MULTIPLY',p,(.48,.48,0.)))
    t.node.image = im
    return (*F.q('SeparateXYZ',None,t).node.outputs,t.node.outputs['Alpha'])


def surface(F, close, shot=None):
    # C opens on exactly A3's last view. Keep the few metres of beach
    # already in that cut, then feather into the new coast in board space.
    # P and the opening use the same existing map for their shared view.
    if shot == 'P': F.m['strand_join'] = shot
    if not close or shot == 'P': return map_sand(F, close)
    d = F.attribute('shore')
    coast = F.mul(F.range(d,-.10,.005),F.range(d,.50,.62,1.,0.))
    coast = F.mul(coast,F.range(F.attribute('quay'),.09,.18))
    swell = F.noise(2.6,1.25)
    strand = F.mad(swell,.092,F.add(d,-.046))
    wet = F.range(strand,.062,.145,1.,0.)
    gloss = F.range(strand,.025,.098,1.,0.)
    h, grit, fine, quartz = wind(F)
    dry = F.mad(wet,-.90,1.)
    wave = F.mul(F.mul(dry,F.fade(.021,.066)), F.mad(h,2.5,-1.25))
    fleck = F.mul(F.fade(.005,.019),F.add(grit,-.5))
    near = F.mul(F.fade(.0028,.011),F.mad(wet,-.77,1.))
    grain = F.mul(near,F.add(fine,-.5))
    spark = F.mul(near,quartz)
    marks = F.mul(trail(F,d),dry)
    tone = F.mix(F.range(swell,.19,.81),'#EBD1A0','#F6E2BA')
    tone = F.mix(wet,tone,'#C3A374')
    # The saturated toe just above the froth picks up the sky, leaving a
    # darker damp band inland. Keep the boundary in the sand's coordinates.
    toe = F.range(F.mad(swell,.032,F.add(d,-.016)),.007,.050,1.,0.)
    facing = F.q('LayerWeight',out='Facing')
    tone = F.mix(F.mul(toe,F.mad(facing,.38,.16)),tone,'#C5E2EF')
    light = F.mad(marks,-.115,F.mad(wave,.054,F.mad(grain,.56,F.mad(fleck,.13,1.))))
    light = F.mad(spark,.37,light)
    relief = F.mad(marks,-1.12,F.mad(wave,.63,F.mad(fleck,.074,F.mul(grain,.090))))
    rough = F.mad(spark,-.34,F.mad(gloss,-.35,F.mad(wet,-.29,.755)))
    F.layer(coast,F.tint(tone,light),rough,relief,.0058)
    # The topmost film of water has sky reflections. A dry grain still
    # uses the matte response of the ground it rests on.
    spec = F.bs.inputs['Specular IOR Level']
    F.link(F.mix(F.mul(gloss,coast),spec.default_value,.62,'FLOAT'),spec)


def spill(S, ground):
    """Only the lap has emissive tiles. Integrate their soft footprints
    once in the plane of the sand. Sample the actual level and colour of
    each tile after the runner has stepped, without relighting the city."""
    from fx.night import tile_objects
    from fx.lagoon import Map
    import layout
    m = ground.data.materials[0]
    F = Finish(m,1/1920)
    w,h = 560,340
    xy = np.arange(-27,27,dtype='f')
    centres,step = layout.tiles()
    kernels = []
    for i,o in tile_objects():
        x,y,a = centres[i]
        u,v = int(x*20+w/2), int(y*20+h/2)
        dx = (xy+u+.5-w/2)/20-x
        dy = (xy[:,None]+v+.5-h/2)/20-y
        along = dx*math.cos(a)+dy*math.sin(a)
        across = dy*math.cos(a)-dx*math.sin(a)-.38
        r2 = np.maximum(np.abs(along)-.32*step,0.)**2
        halo = np.exp(-r2/.042 - (across/.235)**2)
        kernels.append((o,slice(v-27,v+27),slice(u-27,u+27),halo))
    atlas = Map('tile bounce')
    uv = F.q('VectorMath','MULTIPLY_ADD',F.p,(1/28,1/17,0.),(.5,.5,0.))
    light = F.q('TexImage',None,uv,extension='CLIP')
    atlas.bind(light.node)
    d = F.attribute('shore')
    coast = F.mul(F.range(d,-.006,.018),F.range(d,.47,.56,1.,0.))
    coast = F.mul(coast,F.range(F.attribute('quay'),.10,.18))
    I = F.bs.inputs
    strength = I['Emission Strength']
    base = F.tint(I['Emission Color'].default_value[:3],strength.links[0].from_socket)
    bounce = F.mul(coast,F.range(d,.015,.165,.45,1.))
    lit = F.q('VectorMath','ADD',base,F.tint(light,bounce))
    F.link(lit,I['Emission Color'])
    F.m.node_tree.links.remove(strength.links[0])
    strength.default_value = 1.
    m.cycles.emission_sampling = 'NONE'
    data = np.ones((h,w,4),'f')
    wrack = bpy.data.objects.get('strand.wrack')
    previous = retired = None
    def update(t):
        nonlocal previous, retired
        values = [(o.color[0],o.color[1]) for o,*_ in kernels]
        moon = bpy.data.node_groups['Night'].nodes['Night'].outputs[0].default_value
        if (values,moon) == previous: return
        previous = values,moon
        # In the wide night pass the few shells would resolve to dark
        # points. The lap is inland when the dawn transition ends.
        if wrack: wrack.hide_render = moon > .45
        data[:,:,:3] = 0.
        for (_,ys,xs,halo),(power,flash) in zip(kernels,values):
            if power <= .001: continue
            color = np.array((1.,.32+.32*flash,.04+.23*flash),'f') * (.235*power)
            data[ys,xs,:3] += halo[:,:,None]*color
        data[:,:,:3] += np.array((.006,.020,.051),'f') * ss(.5,.91,moon)
        # The lagoon uploads other images later in this same exposure.
        # Keep the outgoing map alive until Cycles has synced all of them.
        if retired and not retired.users: bpy.data.images.remove(retired)
        retired = atlas.current
        atlas.upload(data)
    S.live(update)


def wrack(G, eyes, roads, host):
    """Sparse pearl and pink cockles. The hinge and rolled lip sit just
    in the sand. Fluting is modelled so it can cast its own small shadows."""
    join = host.data.materials[0].get('strand_join')
    if join: map_wrack(G, eyes, roads, host, join)
    if join == 'P': return
    step = .175
    i,j = np.meshgrid(np.arange(-74,75),np.arange(-46,42))
    i,j = i.ravel(),j.ravel()
    x,y = [(v+.17+.66*dice(i,j,seed))*step for v,seed in ((i,122),(j,123))]
    d = G('shore',x,y)
    keep = ((d>.117)&(d<.446)&(G('quay',x,y)>.18)&
            (roads('track',x,y)>.515)&(dice(i,j,124)<.082))
    if join: keep &= (x<10.)|(y<.24)
    i,j,x,y = [a[keep] for a in (i,j,x,y)]
    z = G('z',x,y)
    seen = eyes(x,y,z,.15)*eyes.pixel < .007
    if not seen.any(): return
    P = Plant()
    STOPS['cockle'] = ['#CB8260','#E6AB88','#F9D2AB','#FFF1DA','#FFFFF5']
    shell = P.m(ramped('cockle','petal',rough=.39,ao=.26,ao_dist=.014,var=.03))
    def slope(a,b): return (G('z',x+a,y+b)-G('z',x-a,y-b))/.026
    gx,gy = slope(.013,0),slope(0,.013)
    for k in np.flatnonzero(seen):
        r = P.r
        r.seed(int(i[k])*503 + int(j[k]))
        p = Vector((x[k],y[k],z[k]-.0016))
        n = unit((-gx[k],-gy[k],1.))
        angle = r.uniform(0.,math.tau)
        u = unit(n.cross(Vector((math.sin(angle),math.cos(angle),0.))))
        v = n.cross(u)
        size = r.uniform(.82,1.22)
        tone = r.uniform(.31,.66)
        last = None
        for t,h in ((.03,.002),(.22,.010),(.52,.016),(.78,.013),(.94,.008),(1.,.004),(.97,-.005)):
            row = []
            for a in range(25):
                theta = (a-12)*.089
                rib = a%2
                radius = (.050+.0028*rib)*t
                w = 1.-.67*theta**2
                xyz = u*(radius*math.cos(theta)-.025)+v*(radius*math.sin(theta)*.82)
                pos = p+size*(xyz+n*(w*h+.0024*t*rib))
                row.append(P.v(pos,tone+.34*t-.16*(1-rib)))
            if last:
                for a in range(24):
                    P.f(last[a],row[a],row[a+1],last[a+1],m=shell)
            last = row
    o = link(bpy.data.objects.new('strand.wrack',P.done('strand.wrack')))
    o.is_holdout = host.is_holdout


def map_wrack(G, eyes, roads, host, join):
    """Scallops, washed-up twigs, ketapang leaves and curled sea lettuce.
    One mesh, no upright props in front of the game. Put each find in the
    tangent plane of its own patch of beach, including the sloping wet sand."""
    step = .122
    i, j = np.meshgrid(np.arange(-106,107), np.arange(-66,60))
    i, j = i.ravel(), j.ravel()
    x, y = [(v + dice(i,j,seed)) * step for v, seed in ((i,122),(j,123))]
    d = G('shore', x, y)
    keep = (d > .042) & (d < .475) & (G('quay',x,y) > .15) & (roads('track', x, y) > .49)
    i,j,x,y,d = [a[keep] for a in (i,j,x,y,d)]
    z = G('z',x,y)
    dist = eyes(x,y,z, .145)
    sand = cloud(x,y,.64,33,2)
    keep = (dist*eyes.pixel < .0065) & (dice(i,j,124) < .095 + .38*ss(.49,.78,sand))
    if join == 'C': keep &= (x>=10.)&(y>=.24)
    if not keep.any(): return
    P = Plant()
    STOPS['cockle'] = ['#995F42','#DDA881','#F0CFA6','#FFF1D9','#FFFFF2']
    STOPS['lettuce'] = ['#475625','#68802F','#8EAB3D','#A8C852','#DBDB79']
    shell, dry, wood, green = [P.m(ramped(n, k, ao=.35, ao_dist=.022, var=.06))
                               for n,k in [('cockle','petal'),('dry','leaf'),('palmbark','bark'),('lettuce','leaf')]]
    def slope(a, b): return (G('z',x+a,y+b) - G('z',x-a,y-b))/.026
    gx, gy = slope(.013,0), slope(0,.013)
    for k in np.flatnonzero(keep):
        r = P.r
        r.seed(int(i[k])*503 + int(j[k]))
        p = Vector((x[k],y[k],z[k]+.001))
        n = unit((-gx[k], -gy[k], 1.))
        angle = r.uniform(0., math.tau)
        u = unit(n.cross(Vector((math.sin(angle), math.cos(angle), 0.))))
        v = n.cross(u)
        size = r.uniform(.69,1.22)
        def at(a,b,h): return p + (a*u + b*v + h*n) * size
        f = r.random()
        if d[k] < .15 and f < .53:
            for _ in range(r.randrange(3,7)):
                t = r.uniform(0,math.tau)
                axis, side = math.cos(t)*u + math.sin(t)*v, math.sin(t)*u - math.cos(t)*v
                l = size*r.uniform(.025,.061)
                P.blade([p + l*(axis*t+n*(.045+.19*math.sin(4*t)**2)+side*.10*math.sin(t*8))
                         for t in (0., .2, .38, .55, .77, .88, 1.)],
                        [w*l for w in (.02,.12,.22,.18,.25,.19,.11)], n, r.uniform(.26,.58), green, .27)
        elif f < .11 and d[k] > .22:
            P.limb([at(a,b,h) for a,b,h in ((-.065,.0,.003),(-.016,-.006,.008),(.012,.002,.007),(.060,.005,.004))],
                   [size*w for w in (.003,.008,.009,.004)], wood, 8)
            P.limb([at(.012,.002,.007),at(.024,.021,.008),at(.057,.031,.013)], [.005,.004,.002], wood, 7)
        elif f < .32 and d[k] > .19:
            P.broad(at(-.042,0,.0), u+.14*n, n, .082*size, .038*size, r.uniform(.42,.79), dry, .12, .34)
            P.limb([at(-.057,0,.0),at(-.042,0,.001),at(.017,0,.006)], [.0015,.0012,.0008], wood, 5)
        elif f < .735:
            # Ribs radiate from one hinge. A rolled lip closes the open form.
            tone = r.uniform(.35,.75)
            last = None
            for t,h in ((.04,.001),(.36,.009),(.78,.010),(1.,.003),(.98,-.003)):
                row = []
                for a in range(19):
                    theta = (a-9)*.127
                    r0 = (.036 + .0018*(a%2))*t
                    row.append(P.v(at(r0*math.cos(theta)-.018,r0*math.sin(theta)*.77,
                                      h*(1-.34*(theta**2))+(.0015*t if a%2 else 0.)),
                                   tone+.18*t-.13*(a%2), n))
                if last:
                    for a in range(18): P.f(last[a],row[a],row[a+1],last[a+1],m=shell)
                last = row
        else:
            for _ in range(r.randrange(2,6)):
                P.ball(at(r.uniform(-.029,.029), r.uniform(-.021,.021), .001),
                       r.uniform(.004,.013)*size, r.uniform(.23,.82), shell, 8, 5, .58)
    if P.V:
        o = link(bpy.data.objects.new('strand.join', P.done('strand.join')))
        o.is_holdout = host.is_holdout
